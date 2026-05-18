import argparse
import logging
import sys
import time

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


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/graph")
def graph():
    filter_str = request.args.get("filter") or None
    tf_root = request.args.get("dir") or _tf_root
    log.info("graph request filter=%s dir=%s", filter_str, tf_root)
    t0 = time.monotonic()
    result = build_graph(filter_str, tf_root)
    elapsed = time.monotonic() - t0
    log.info(
        "graph built nodes=%d edges=%d duration=%.3fs",
        result["stats"]["node_count"],
        result["stats"]["edge_count"],
        elapsed,
    )
    return jsonify(result)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tf-root", default=None, help="Path to terraform directory")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    global _tf_root
    _tf_root = args.tf_root
    log.info("starting tf-graph port=%d tf_root=%s", args.port, _tf_root or "env/default")
    app.run(host="0.0.0.0", port=args.port, debug=False)


if __name__ == "__main__":
    main()
