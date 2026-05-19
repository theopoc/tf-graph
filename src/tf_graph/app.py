import argparse
import hashlib
import json
import logging
import os
import sys
import threading
import time
from pathlib import Path

# Must be configured before Flask/Werkzeug import
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
    stream=sys.stdout,
    force=True,
)
log = logging.getLogger(__name__)

from flask import Flask, jsonify, render_template, request

from .parser import build_graph

app = Flask(__name__)
_tf_root: str | None = None

CACHE_DIR = Path(os.environ.get("CACHE_DIR", "/cache"))
_key_locks: dict[tuple, threading.Lock] = {}
_key_locks_mu = threading.Lock()

_status_mu = threading.Lock()
_status: dict = {"state": "idle", "started_at": None, "finished_at": None, "duration_s": None, "error": None}


def _set_status(**kwargs) -> None:
    with _status_mu:
        _status.update(kwargs)


def _get_status() -> dict:
    with _status_mu:
        return dict(_status)


def _lock_for(key: tuple) -> threading.Lock:
    with _key_locks_mu:
        if key not in _key_locks:
            _key_locks[key] = threading.Lock()
        return _key_locks[key]


def _cache_path(filter_str: str | None, tf_root: str | None) -> Path:
    raw = f"{filter_str or ''}|{tf_root or ''}"
    h = hashlib.sha1(raw.encode()).hexdigest()[:12]
    label = (filter_str or "all").replace("/", "_")
    return CACHE_DIR / f"{label}_{h}.json"


def get_graph(filter_str: str | None, tf_root: str | None) -> dict:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = _cache_path(filter_str, tf_root)
    key = (filter_str, tf_root)

    with _lock_for(key):
        if cache_file.exists():
            try:
                result = json.loads(cache_file.read_text())
                log.info("cache hit filter=%s file=%s", filter_str, cache_file.name)
                return result
            except Exception as e:
                log.warning("cache read error file=%s err=%s", cache_file, e)

        log.info("cache miss filter=%s, building graph", filter_str)
        t0 = time.monotonic()
        _set_status(state="building", started_at=time.time(), finished_at=None, duration_s=None, error=None)
        try:
            result = build_graph(filter_str, tf_root)
        except Exception as e:
            _set_status(state="error", finished_at=time.time(), duration_s=time.monotonic() - t0, error=str(e))
            raise
        tmp = cache_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(result))
        tmp.rename(cache_file)
        log.info("cache written file=%s", cache_file.name)
        _set_status(state="ready", finished_at=time.time(), duration_s=time.monotonic() - t0, error=None)
        return result


def _cache_has(filter_str: str | None, tf_root: str | None) -> bool:
    return _cache_path(filter_str, tf_root).exists()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/status")
def status():
    filter_str = request.args.get("filter") or None
    tf_root = request.args.get("dir") or _tf_root
    s = _get_status()
    s["cached"] = _cache_has(filter_str, tf_root)
    return jsonify(s)


@app.route("/api/graph")
def graph():
    filter_str = request.args.get("filter") or None
    tf_root = request.args.get("dir") or _tf_root
    log.info("graph request filter=%s dir=%s", filter_str, tf_root)
    t0 = time.monotonic()
    result = get_graph(filter_str, tf_root)
    elapsed = time.monotonic() - t0
    log.info(
        "graph served nodes=%d edges=%d duration=%.3fs",
        result["stats"]["node_count"],
        result["stats"]["edge_count"],
        elapsed,
    )
    return jsonify(result)


@app.route("/api/cache/invalidate", methods=["POST"])
def invalidate_cache():
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    deleted = [f for f in CACHE_DIR.glob("*.json")]
    for f in deleted:
        f.unlink(missing_ok=True)
    log.info("cache invalidated files=%d", len(deleted))
    _set_status(state="idle", started_at=None, finished_at=None, duration_s=None, error=None)
    return jsonify({"invalidated": len(deleted)})


def _prewarm() -> None:
    log.info("prewarm start")
    try:
        get_graph(None, _tf_root)
        log.info("prewarm done")
    except Exception as e:
        log.warning("prewarm failed err=%s", e)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tf-root", default=None, help="Path to terraform directory")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    global _tf_root
    _tf_root = args.tf_root
    tf_root_eff = _tf_root or os.environ.get("TF_ROOT", "./terraform")

    debug_mode = os.environ.get("FLASK_DEBUG", "").lower() in ("1", "true", "yes")
    # Werkzeug reloader runs main() twice: once in the watcher parent, once in the
    # serving child. Skip expensive work (file enumeration, prewarm) in the parent.
    is_reloader_child = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    should_warm = (not debug_mode) or is_reloader_child

    if should_warm:
        try:
            tf_count = sum(1 for f in Path(tf_root_eff).rglob("*.tf") if ".terraform" not in f.parts)
        except Exception:
            tf_count = -1
        log.info("starting terraform graph port=%d tf_root=%s tf_files=%s pid=%d debug=%s",
                 args.port, tf_root_eff, tf_count, os.getpid(), debug_mode)
        threading.Thread(target=_prewarm, daemon=True).start()
    else:
        log.info("reloader watcher pid=%d (child will serve)", os.getpid())

    extra_files = []
    if debug_mode:
        tpl_dir = Path(__file__).parent / "templates"
        if tpl_dir.is_dir():
            extra_files = [str(p) for p in tpl_dir.rglob("*.html")]

    app.run(
        host="0.0.0.0",
        port=args.port,
        debug=debug_mode,
        use_reloader=debug_mode,
        extra_files=extra_files or None,
    )


if __name__ == "__main__":
    main()
