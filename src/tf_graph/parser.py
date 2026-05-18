"""Parse terraform_remote_state dependencies from .tf files using python-hcl2."""

import logging
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import hcl2

log = logging.getLogger(__name__)

_RE_VAR = re.compile(r"\$\{var\.\w+\}")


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


def extract_backend_key(hcl_dict: dict) -> str | None:
    """Return canonical state key for S3 (key), GCS (prefix), or AzureRM (key) backends."""
    for tf_block in hcl_dict.get("terraform", []):
        for backend_entry in tf_block.get("backend", []):
            for backend_type_raw, cfg in backend_entry.items():
                if backend_type_raw == "__is_block__":
                    continue
                backend_type = _unq(backend_type_raw)
                if backend_type == "s3":
                    if raw := cfg.get("key"):
                        return _unq(raw)
                elif backend_type == "gcs":
                    if raw := cfg.get("prefix"):
                        return _unq(raw)
                elif backend_type == "azurerm":
                    if raw := cfg.get("key"):
                        return _unq(raw)
    return None


def extract_remote_state_refs(hcl_dict: dict) -> list[str]:
    """Return config keys from all terraform_remote_state data sources (skips var interpolations)."""
    keys: list[str] = []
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
                raw = config.get("key") or config.get("prefix")
                if raw is None:
                    continue
                key = _unq(raw)
                if _RE_VAR.search(key):
                    log.warning("unresolvable var in remote_state key, skipping: %s", key)
                    continue
                keys.append(key)
    return keys


def find_tf_files(root: Path) -> list[Path]:
    return [f for f in root.rglob("*.tf") if ".terraform" not in f.parts]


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


def build_graph(filter_str: str | None = None, tf_root: str | None = None) -> dict:
    root = Path(tf_root) if tf_root else get_tf_root()
    t0 = time.monotonic()
    tf_files = find_tf_files(root)
    log.info("scanning root=%s files=%d", root, len(tf_files))

    # Parse each file once; collect backend keys and remote-state refs together
    parsed: dict[Path, dict] = {}
    key_to_stack: dict[str, str] = {}
    basename_to_stacks: dict[str, list[str]] = defaultdict(list)

    for tf_file in tf_files:
        hcl = parse_tf_file(tf_file)
        if hcl is None:
            continue
        parsed[tf_file] = hcl
        raw_key = extract_backend_key(hcl)
        if not raw_key:
            continue
        stack_dir = str(tf_file.parent.relative_to(root))
        norm = normalize_key(raw_key)
        key_to_stack[norm] = stack_dir
        key_to_stack[raw_key] = stack_dir
        basename_to_stacks[basename_key(norm)].append(stack_dir)

    edges: set[tuple[str, str]] = set()
    for tf_file, hcl in parsed.items():
        source = str(tf_file.parent.relative_to(root))
        for ref_key in extract_remote_state_refs(hcl):
            resolved = None
            norm = normalize_key(ref_key)
            if norm in key_to_stack:
                resolved = key_to_stack[norm]
            elif ref_key in key_to_stack:
                resolved = key_to_stack[ref_key]
            else:
                bname = basename_key(norm)
                candidates = basename_to_stacks.get(bname, [])
                if len(candidates) == 1:
                    resolved = candidates[0]
            if resolved and resolved != source:
                edges.add((source, resolved))

    edges_list = sorted(edges)
    all_stacks = {s for s, t in edges_list} | {t for s, t in edges_list}
    log.info("stacks=%d edges=%d scan_duration=%.3fs", len(all_stacks), len(edges_list), time.monotonic() - t0)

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
