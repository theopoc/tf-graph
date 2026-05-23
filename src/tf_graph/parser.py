"""Parse terraform_remote_state dependencies from .tf files using python-hcl2."""

import logging
import os
import re
import resource
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import hcl2

log = logging.getLogger(__name__)

_RE_VAR = re.compile(r"\$\{var\.(\w+)\}")
_MAX_WORKERS = max(1, (os.cpu_count() or 2))


def get_tf_root() -> Path:
    return Path(os.environ.get("TF_ROOT", "./terraform"))


def normalize_key(key: str) -> str:
    return re.sub(r"^env:/[^/]+/", "", key).strip("/")


def basename_key(key: str) -> str:
    return key.split("/")[-1]


def _unq(v: Any) -> str:
    """Strip outer double-quotes python-hcl2 wraps around string values."""
    if isinstance(v, str) and len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return v[1:-1]
    return str(v) if v is not None else ""


def parse_tf_file(path: Path) -> dict | None:
    try:
        with path.open(encoding="utf-8", errors="ignore") as f:
            return hcl2.load(f)
    except Exception as e:
        log.warning("hcl2 parse error file=%s err=%s", path, e)
        return None


def _parse_one(path_str: str) -> tuple[str, dict | None]:
    """Module-level helper for ProcessPoolExecutor (must be picklable)."""
    try:
        with open(path_str, encoding="utf-8", errors="ignore") as f:
            return path_str, hcl2.load(f)
    except Exception:
        return path_str, None


def parse_files_parallel(paths: list[Path]) -> dict[Path, dict]:
    """Parse .tf/.tfvars files in parallel; returns dict of successful parses."""
    if not paths:
        return {}
    if len(paths) < 16 or _MAX_WORKERS == 1:
        return {p: hcl for p in paths if (hcl := parse_tf_file(p)) is not None}

    parsed: dict[Path, dict] = {}
    with ProcessPoolExecutor(max_workers=_MAX_WORKERS) as ex:
        for path_str, hcl in ex.map(_parse_one, [str(p) for p in paths], chunksize=32):
            if hcl is not None:
                parsed[Path(path_str)] = hcl
    return parsed


def extract_backend_key(hcl_dict: dict) -> tuple[str | None, str] | None:
    """Return (container, key) tuple for S3/GCS/AzureRM backends.

    container is bucket (s3/gcs) or storage_account_name/container_name (azurerm).
    May be None when not declared in the backend block (partial config).
    """
    for tf_block in hcl_dict.get("terraform", []):
        for backend_entry in tf_block.get("backend", []):
            for backend_type_raw, cfg in backend_entry.items():
                if backend_type_raw == "__is_block__":
                    continue
                backend_type = _unq(backend_type_raw)
                if backend_type == "s3":
                    if raw := cfg.get("key"):
                        bucket = _unq(cfg["bucket"]) if cfg.get("bucket") else None
                        return (bucket, _unq(raw))
                elif backend_type == "gcs":
                    if raw := cfg.get("prefix"):
                        bucket = _unq(cfg["bucket"]) if cfg.get("bucket") else None
                        return (bucket, _unq(raw))
                elif backend_type == "azurerm":
                    if raw := cfg.get("key"):
                        sa = _unq(cfg["storage_account_name"]) if cfg.get("storage_account_name") else None
                        cn = _unq(cfg["container_name"]) if cfg.get("container_name") else None
                        container = f"{sa}/{cn}" if sa and cn else (sa or cn)
                        return (container, _unq(raw))
    return None


def extract_variable_defaults(hcl_dict: dict) -> dict[str, str]:
    """Return default values from variable blocks."""
    defaults: dict[str, str] = {}
    for var_block in hcl_dict.get("variable", []):
        for var_name, cfg in var_block.items():
            if var_name == "__is_block__" or not isinstance(cfg, dict):
                continue
            if "default" in cfg and cfg["default"] is not None:
                defaults[_unq(var_name)] = _unq(str(cfg["default"]))
    return defaults


def extract_tfvars_values(hcl_dict: dict) -> dict[str, str]:
    """Return key-value pairs from a parsed .tfvars file."""
    return {
        _unq(k): _unq(str(v))
        for k, v in hcl_dict.items()
        if k != "__is_block__" and v is not None
    }


def resolve_vars(key: str, var_map: dict[str, str]) -> str | None:
    """Replace ${var.xxx} with values from var_map. Returns None if any var unresolved."""
    def _sub(m: re.Match) -> str:
        name = m.group(1)
        if name not in var_map:
            raise KeyError(name)
        return var_map[name]
    try:
        return _RE_VAR.sub(_sub, key)
    except KeyError:
        return None


def extract_remote_state_refs(hcl_dict: dict) -> list[tuple[str | None, str]]:
    """Return raw (container, key) tuples from terraform_remote_state data sources.

    container is bucket (s3/gcs) or storage_account_name/container_name (azurerm).
    Vars not yet resolved. May be None if absent in the config block.
    """
    refs: list[tuple[str | None, str]] = []
    for data_block in hcl_dict.get("data", []):
        for type_raw, instances in data_block.items():
            if type_raw == "__is_block__":
                continue
            if _unq(type_raw) != "terraform_remote_state":
                continue
            for name_raw, cfg in instances.items():
                if name_raw == "__is_block__":
                    continue
                config = cfg.get("config", {})
                raw_key = config.get("key") or config.get("prefix")
                if raw_key is None:
                    continue
                if config.get("bucket"):
                    container = _unq(config["bucket"])
                elif config.get("storage_account_name") and config.get("container_name"):
                    container = f"{_unq(config['storage_account_name'])}/{_unq(config['container_name'])}"
                elif config.get("storage_account_name"):
                    container = _unq(config["storage_account_name"])
                elif config.get("container_name"):
                    container = _unq(config["container_name"])
                else:
                    container = None
                refs.append((container, _unq(raw_key)))
    return refs


def _walk_tf_dirs(root: Path) -> tuple[list[Path], list[Path]]:
    """Single os.scandir walk, pruning .terraform dirs early (avoids scanning provider plugins)."""
    tf: list[Path] = []
    tfvars: list[Path] = []
    stack: list[str] = [str(root)]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    name = entry.name
                    if entry.is_dir(follow_symlinks=False):
                        if name == ".terraform" or name.startswith("."):
                            continue
                        stack.append(entry.path)
                    elif entry.is_file(follow_symlinks=False):
                        if name.endswith(".tf"):
                            tf.append(Path(entry.path))
                        elif name.endswith(".tfvars"):
                            tfvars.append(Path(entry.path))
        except (PermissionError, FileNotFoundError):
            continue
    return tf, tfvars


def find_tf_files(root: Path) -> list[Path]:
    return _walk_tf_dirs(root)[0]


def find_tfvars_files(root: Path) -> list[Path]:
    return _walk_tf_dirs(root)[1]


def find_cycles(edges: list[tuple[str, str]]) -> list[list[str]]:
    """Tarjan SCC — return SCCs with size > 1 (actual dependency cycles)."""
    graph: dict[str, list[str]] = defaultdict(list)
    nodes: set[str] = set()
    for s, t in edges:
        graph[s].append(t)
        nodes.add(s)
        nodes.add(t)

    prev_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(prev_limit, len(nodes) * 10 + 100))

    idx: dict[str, int] = {}
    low: dict[str, int] = {}
    counter = [0]
    stack: list[str] = []
    on_stack: set[str] = set()
    sccs: list[list[str]] = []

    def _scc(v: str) -> None:
        idx[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on_stack.add(v)
        for w in graph[v]:
            if w not in idx:
                _scc(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], idx[w])
        if low[v] == idx[v]:
            scc: list[str] = []
            while True:
                w = stack.pop()
                on_stack.discard(w)
                scc.append(w)
                if w == v:
                    break
            if len(scc) > 1:
                sccs.append(scc)

    for v in nodes:
        if v not in idx:
            _scc(v)

    sys.setrecursionlimit(prev_limit)
    return sccs


def _rss_mb() -> float:
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Linux: KB, macOS: bytes
    return rss / 1024 if sys.platform == "linux" else rss / 1024 / 1024


def build_graph(filter_str: str | None = None, tf_root: str | None = None) -> dict:
    root = Path(tf_root) if tf_root else get_tf_root()
    t0 = time.monotonic()
    log.info("build_graph start root=%s filter=%s rss=%.1fMB", root, filter_str, _rss_mb())

    t_scan = time.monotonic()
    tf_files, tfvars_files = _walk_tf_dirs(root)
    log.info("scan done tf=%d tfvars=%d duration=%.3fs rss=%.1fMB",
             len(tf_files), len(tfvars_files), time.monotonic() - t_scan, _rss_mb())

    t_parse = time.monotonic()
    parsed = parse_files_parallel(tf_files)
    parse_errors = len(tf_files) - len(parsed)
    log.info("tf parse done parsed=%d errors=%d duration=%.3fs workers=%d rss=%.1fMB",
             len(parsed), parse_errors, time.monotonic() - t_parse, _MAX_WORKERS, _rss_mb())

    # Indexed by (container, normalized_key) — container disambiguates same-key stacks
    # across separate buckets/accounts. Also keep a key-only fallback map.
    tuple_to_stack: dict[tuple[str | None, str], str] = {}
    key_to_stacks: dict[str, list[str]] = defaultdict(list)
    basename_to_stacks: dict[str, list[str]] = defaultdict(list)
    for tf_file, hcl in parsed.items():
        backend = extract_backend_key(hcl)
        if not backend:
            continue
        container, raw_key = backend
        stack_dir = str(tf_file.parent.relative_to(root))
        norm = normalize_key(raw_key)
        tuple_to_stack[(container, norm)] = stack_dir
        tuple_to_stack[(container, raw_key)] = stack_dir
        key_to_stacks[norm].append(stack_dir)
        if raw_key != norm:
            key_to_stacks[raw_key].append(stack_dir)
        basename_to_stacks[basename_key(norm)].append(stack_dir)
    log.info("stacks indexed=%d rss=%.1fMB", len({s for s in tuple_to_stack.values()}), _rss_mb())

    # Build per-stack variable maps: defaults from variables.tf + overrides from .tfvars
    dir_var_map: dict[Path, dict[str, str]] = defaultdict(dict)
    for tf_file, hcl in parsed.items():
        defaults = extract_variable_defaults(hcl)
        if defaults:
            dir_var_map[tf_file.parent].update(defaults)
    tfvars_parsed = parse_files_parallel(tfvars_files)
    for tfvars_file, hcl in tfvars_parsed.items():
        dir_var_map[tfvars_file.parent].update(extract_tfvars_values(hcl))

    def _resolve(raw: str | None, vm: dict[str, str]) -> str | None:
        if raw is None:
            return None
        if _RE_VAR.search(raw):
            return resolve_vars(raw, vm)
        return raw

    unresolved_keys: set[str] = set()
    edges: set[tuple[str, str]] = set()
    for tf_file, hcl in parsed.items():
        source = str(tf_file.parent.relative_to(root))
        var_map = dir_var_map.get(tf_file.parent, {})
        for raw_container, raw_key in extract_remote_state_refs(hcl):
            ref_container = _resolve(raw_container, var_map) if raw_container else None
            ref_key = _resolve(raw_key, var_map)
            if ref_key is None:
                unresolved_keys.add(raw_key)
                continue
            resolved: str | None = None
            norm = normalize_key(ref_key)
            # 1) exact (container, key) match — most specific
            if ref_container and (ref_container, norm) in tuple_to_stack:
                resolved = tuple_to_stack[(ref_container, norm)]
            elif ref_container and (ref_container, ref_key) in tuple_to_stack:
                resolved = tuple_to_stack[(ref_container, ref_key)]
            else:
                # 2) key-only fallback — only when unambiguous
                candidates = key_to_stacks.get(norm) or key_to_stacks.get(ref_key) or []
                unique = list(dict.fromkeys(candidates))
                if len(unique) == 1:
                    resolved = unique[0]
                elif len(unique) > 1:
                    log.warning("ambiguous remote_state key=%s candidates=%s source=%s",
                                ref_key, unique, source)
                else:
                    # 3) basename last resort
                    bname = basename_key(norm)
                    bn_unique = list(dict.fromkeys(basename_to_stacks.get(bname, [])))
                    if len(bn_unique) == 1:
                        resolved = bn_unique[0]
            if resolved and resolved != source:
                edges.add((source, resolved))

    for key in sorted(unresolved_keys):
        log.warning("unresolvable var in remote_state key, skipping: %s", key)

    edges_list = sorted(edges)
    all_stacks = {s for s, t in edges_list} | {t for s, t in edges_list}
    log.info("stacks=%d edges=%d scan_duration=%.3fs rss=%.1fMB",
             len(all_stacks), len(edges_list), time.monotonic() - t0, _rss_mb())

    if filter_str:
        matching = {s for s in all_stacks if filter_str in s}
        deps = {t for s, t in edges_list if s in matching}
        dependents = {s for s, t in edges_list if t in matching}
        relevant = matching | deps | dependents
        edges_list = [(s, t) for s, t in edges_list if s in relevant and t in relevant]
        all_stacks = {s for s, t in edges_list} | {t for s, t in edges_list}

    degree: dict[str, int] = defaultdict(int)
    for s, t in edges_list:
        degree[s] += 1
        degree[t] += 1

    def get_group(path: str) -> str:
        parts = path.split("/")
        return "/".join(parts[:2]) if len(parts) >= 2 else parts[0]

    def short_label(path: str) -> str:
        parts = path.split("/")
        return "/".join(parts[-2:]) if len(parts) >= 2 else path

    cycles = find_cycles(edges_list)

    nodes = [
        {"id": s, "label": short_label(s), "group": get_group(s), "degree": degree[s]}
        for s in sorted(all_stacks)
    ]
    links = [{"source": s, "target": t} for s, t in edges_list]
    groups = sorted({n["group"] for n in nodes})

    return {
        "nodes": nodes,
        "links": links,
        "groups": groups,
        "cycles": cycles,
        "stats": {
            "node_count": len(nodes),
            "edge_count": len(links),
            "cycle_count": len(cycles),
        },
    }
