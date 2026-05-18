"""Parse terraform_remote_state dependencies from .tf files (static analysis)."""

import re
import os
from pathlib import Path
from collections import defaultdict

RE_BACKEND_KEY = re.compile(
    r'backend\s+"s3"\s*\{[^}]*?key\s*=\s*"([^"]+)"', re.DOTALL
)
RE_REMOTE_STATE_BLOCK = re.compile(
    r'data\s+"terraform_remote_state"\s+"(\w+)"\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}',
    re.DOTALL,
)
RE_KEY_LINE = re.compile(r'key\s*=\s*"([^"]+)"')


def get_tf_root() -> Path:
    return Path(os.environ.get("TF_ROOT", "./terraform"))


def normalize_key(key: str) -> str:
    return re.sub(r"^env:/[^/]+/", "", key).strip("/")


def basename_key(key: str) -> str:
    return key.split("/")[-1]


def expand_var_key(key: str) -> list[str]:
    if "${var." not in key:
        return [key]
    return [re.sub(r"\$\{var\.\w+\}", env, key) for env in ("dev", "staging", "prod", "stg")]


def find_tf_files(root: Path) -> list[Path]:
    return [f for f in root.rglob("*.tf") if ".terraform" not in f.parts]


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def build_graph(filter_str: str | None = None, tf_root: str | None = None) -> dict:
    root = Path(tf_root) if tf_root else get_tf_root()
    tf_files = find_tf_files(root)

    key_to_stack: dict[str, str] = {}
    basename_to_stacks: dict[str, list[str]] = defaultdict(list)

    for tf_file in tf_files:
        text = read_text(tf_file)
        m = RE_BACKEND_KEY.search(text)
        if not m:
            continue
        raw_key = m.group(1)
        stack_dir = str(tf_file.parent.relative_to(root))
        norm = normalize_key(raw_key)
        key_to_stack[norm] = stack_dir
        key_to_stack[raw_key] = stack_dir
        basename_to_stacks[basename_key(norm)].append(stack_dir)

    edges: set[tuple[str, str]] = set()
    for tf_file in tf_files:
        text = read_text(tf_file)
        source = str(tf_file.parent.relative_to(root))
        for block in RE_REMOTE_STATE_BLOCK.finditer(text):
            km = RE_KEY_LINE.search(block.group(2))
            if not km:
                continue
            resolved = None
            for dk in expand_var_key(km.group(1)):
                norm = normalize_key(dk)
                if norm in key_to_stack:
                    resolved = key_to_stack[norm]
                    break
                if dk in key_to_stack:
                    resolved = key_to_stack[dk]
                    break
                bname = basename_key(norm)
                candidates = basename_to_stacks.get(bname, [])
                if len(candidates) == 1:
                    resolved = candidates[0]
                    break
            if resolved and resolved != source:
                edges.add((source, resolved))

    edges_list = sorted(edges)
    all_stacks = {s for s, t in edges_list} | {t for s, t in edges_list}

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

    nodes = [
        {
            "id": s,
            "label": short_label(s),
            "group": get_group(s),
            "degree": degree[s],
        }
        for s in sorted(all_stacks)
    ]

    links = [{"source": s, "target": t} for s, t in edges_list]
    groups = sorted({n["group"] for n in nodes})

    return {
        "nodes": nodes,
        "links": links,
        "groups": groups,
        "stats": {"node_count": len(nodes), "edge_count": len(links)},
    }
