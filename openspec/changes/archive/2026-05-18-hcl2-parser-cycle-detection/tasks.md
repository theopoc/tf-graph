## 1. Dependencies

- [x] 1.1 Add `python-hcl2` to `requirements.txt`
- [x] 1.2 Rebuild Docker image and verify `import hcl2` works inside container

## 2. HCL2 Parser — Backend Key Extraction

- [x] 2.1 Write `parse_tf_file(path) -> dict` using `hcl2.load()` with per-file exception handling (log + skip on parse error)
- [x] 2.2 Write `extract_backend_key(hcl_dict) -> str | None` supporting S3 (`key`), GCS (`prefix`), AzureRM (`key`) backends; normalize with existing `normalize_key()`
- [x] 2.3 Replace `RE_BACKEND_KEY` regex usage in `build_graph` with new HCL2-based extraction
- [x] 2.4 Verify S3, GCS, AzureRM scenarios from `hcl2-parsing/spec.md` pass manually against fixture files

## 3. HCL2 Parser — Remote State Extraction

- [x] 3.1 Write `extract_remote_state_refs(hcl_dict) -> list[str]` to extract config keys from `data.terraform_remote_state` blocks
- [x] 3.2 Replace `RE_REMOTE_STATE_BLOCK` / `RE_KEY_LINE` regex usage in `build_graph` with new extractor
- [x] 3.3 Replace `expand_var_key` 4-env guess with log-and-skip for unresolvable `${var.*}` keys
- [x] 3.4 Verify edge resolution still correct on existing terraform root (compare node/edge counts vs. old parser)

## 4. Cycle Detection

- [x] 4.1 Implement `find_cycles(edges: list[tuple[str,str]]) -> list[list[str]]` using Tarjan SCC (return SCCs with len > 1)
- [x] 4.2 Call `find_cycles` in `build_graph` after edge resolution, add `cycles` field to return dict
- [x] 4.3 Include `cycle_count` in `stats` dict

## 5. Frontend — Cycle Visualization

- [x] 5.1 In `index.html` JS, build a `Set` of cycle edge keys from `data.cycles` after fetch
- [x] 5.2 Add CSS class `cycle` to link elements that appear in any cycle; style with `--red` color
- [x] 5.3 Add "Cycles" section to sidebar: hidden when `cycles.length === 0`, shows list of cycle paths using stack labels when present
- [x] 5.4 Add cycle count to stats display (e.g., `3 cycles`)

## 6. Validation

- [x] 6.1 Test with a terraform root containing no cycles — verify `cycles: []` and no red edges
- [x] 6.2 Test with a manually crafted cycle fixture — verify red edges and sidebar section appear
- [x] 6.3 Test with a GCS-backend terraform stack — verify stack registers correctly
