#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EXE-261106-54R Stage A — Fresh Item Set F Extraction & Exclusion Audit (CPU).

Implements CC directive `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` (`a9e89dd`) §2
and addresses Codex `20261106-EXE54R-REISSUE-DELTA/REPLY-CC-AG.md` (`e37d2ec`) §3:
  1. Source: `D:/AI/cts/data/stage2/math_train_prompts_5000.jsonl`
     (`SHA256: f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df`).
     Does NOT open MATH test split or sealed test (`held-out 80` + `MATH-500`).
  2. Exclusions: Enumerates all JSON files under `configs/` and `results_s7/`
     (both `D:/AI/cts/results_s7` and `D:/AI/cts_step3_local/source_root/results_s7`),
     plus `data/s5_items_400.json`, recording path, SHA256, ID count, marginal exclusion count,
     and cumulative union count.
  3. Eligibility: Uses the locked grader (`scripts/s5_eval_grader_v2.py`,
     `SHA256: 90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`)
     `_extract_boxed(solution)` function to verify that each candidate item's gold
     extracts as a single non-empty boxed answer, and cross-checks `answer_only_v2`
     and `solution_v1` evaluation eligibility. Records exclusion counts by reason.
  4. Selection: Sorts eligible candidate IDs ascending, shuffles with
     `random.Random(20261105)`, and selects the first `1,200` items (`N = min(1200, len(pool))`).
  5. Privacy & Boundary: Never prints or writes item prompt text or gold answers.
"""
from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import re
import subprocess
import sys
from typing import Any

EXPECTED_AGENTS_MD_SHA256 = "2c400faf464ba16a376c2de94e7c3e4198aeadb91b2014dbf101d6d3952b4586"
EXPECTED_EXE54R_MD_SHA256 = "ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11"
EXPECTED_DATA_JSONL_SHA256 = "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df"
EXPECTED_GRADER_SHA256 = "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13"
EXPECTED_TRAIN993_SHA256 = "3088a153f1d7ffabf77423a9354cd97795b9dae2daa7f429255bacfd4293784c"
EXPECTED_DEV600_SHA256 = "6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c"
EXPECTED_G2V2_EXCLUDE_SHA256 = "1c63770e08ae1e9990ea959be206eb21d76d8280fe7138accff00bea4e38a8b2"

SHUFFLE_SEED = 20261105
TARGET_F_COUNT = 1200
Q_KEY_PAT = re.compile(r"^q(\d{4})$")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def extract_item_ids_from_json_obj(obj: Any) -> tuple[list[int], str]:
    """Extract item IDs (0..4999) from a JSON object if it represents an item list/order/dict."""
    if isinstance(obj, list):
        if obj and all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 5000 for x in obj):
            return [int(x) for x in obj], "json_int_list"
        return [], "non_id_list"

    if isinstance(obj, dict):
        # 1. Explicit list keys used in configs/ and data/
        id_keys = [
            "indices",
            "items",
            "valid_indices",
            "q_idx",
            "canonical_20_indices",
            "train_indices",
            "heldout_indices",
            "anchors",
        ]
        found_keys = []
        ids_out: list[int] = []
        for k in id_keys:
            v = obj.get(k)
            if isinstance(v, list) and v and all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 5000 for x in v):
                found_keys.append(k)
                ids_out.extend(int(x) for x in v)
        if found_keys:
            return ids_out, "dict_keys:" + "+".join(found_keys)

        # 2. per_item dict (e.g., enc31.pt.meta.json)
        if isinstance(obj.get("per_item"), dict):
            pi = obj["per_item"]
            if pi and all(str(k).isdigit() and 0 <= int(k) < 5000 for k in pi.keys()):
                return [int(k) for k in pi.keys()], "dict_per_item_keys"

        # 3. q0000..q4999 keys (e.g., *.res.json)
        q_matches = [Q_KEY_PAT.match(str(k)) for k in obj.keys()]
        if q_matches and all(m is not None for m in q_matches):
            return [int(m.group(1)) for m in q_matches if m is not None], "dict_q_keys"

    return [], "no_id_list"


def main() -> None:
    start_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    pkg_dir = Path(__file__).resolve().parent
    cts_file_root = Path(r"D:\AI\CTS_file")
    cts_root = Path(r"D:\AI\cts")
    step3_source_root = Path(r"D:\AI\cts_step3_local\source_root")

    agents_md_path = cts_root / "AGENTS.md"
    exe54r_md_path = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md"
    data_jsonl_path = cts_root / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    grader_path = cts_root / "scripts" / "s5_eval_grader_v2.py"

    agents_sha = sha256_file(agents_md_path)
    exe54r_sha = sha256_file(exe54r_md_path)
    data_sha = sha256_file(data_jsonl_path)
    grader_sha = sha256_file(grader_path)

    if agents_sha != EXPECTED_AGENTS_MD_SHA256:
        raise RuntimeError(f"AGENTS.md SHA256 mismatch: {agents_sha} != {EXPECTED_AGENTS_MD_SHA256}")
    if exe54r_sha != EXPECTED_EXE54R_MD_SHA256:
        raise RuntimeError(f"EXE-261106-54R SHA256 mismatch: {exe54r_sha} != {EXPECTED_EXE54R_MD_SHA256}")
    if data_sha != EXPECTED_DATA_JSONL_SHA256:
        raise RuntimeError(f"math_train_prompts_5000.jsonl SHA256 mismatch: {data_sha} != {EXPECTED_DATA_JSONL_SHA256}")
    if grader_sha != EXPECTED_GRADER_SHA256:
        raise RuntimeError(f"s5_eval_grader_v2.py SHA256 mismatch: {grader_sha} != {EXPECTED_GRADER_SHA256}")

    grader = load_module("s5_eval_grader_v2", grader_path)

    # 1. Enumerate all JSON files under configs/ and results_s7/ (and data/s5_items_400.json)
    configs_dir = cts_root / "configs"
    results_s7_local_dir = cts_root / "results_s7"
    results_s7_mirror_dir = step3_source_root / "results_s7"
    s5_items_400_path = cts_root / "data" / "s5_items_400.json"

    # Prioritize canonical files mentioned in §2.2 first so marginal counts are transparent,
    # then all remaining configs/*.json sorted, then all results_s7/**/*.json sorted, then data/s5_items_400.json.
    priority_paths = [
        configs_dir / "s7_train_993.json",
        results_s7_mirror_dir / "p6_item_order.json",
        configs_dir / "g2v2_exclude.json",
        configs_dir / "g2v2_fresh1000.json",
    ]
    all_config_jsons = sorted(configs_dir.rglob("*.json"))
    all_results_s7_local_jsons = sorted(results_s7_local_dir.rglob("*.json")) if results_s7_local_dir.exists() else []
    all_results_s7_mirror_jsons = sorted(results_s7_mirror_dir.rglob("*.json")) if results_s7_mirror_dir.exists() else []

    ordered_scan_paths: list[tuple[str, Path]] = []
    seen_resolved: set[Path] = set()

    for p in priority_paths:
        rp = p.resolve()
        if rp not in seen_resolved:
            seen_resolved.add(rp)
            label = (
                f"configs/{p.name}"
                if p.parent == configs_dir
                else f"results_s7/{p.relative_to(results_s7_mirror_dir).as_posix()}"
            )
            ordered_scan_paths.append((label, p))

    for p in all_config_jsons:
        rp = p.resolve()
        if rp not in seen_resolved:
            seen_resolved.add(rp)
            ordered_scan_paths.append((f"configs/{p.relative_to(configs_dir).as_posix()}", p))

    for p in all_results_s7_local_jsons:
        rp = p.resolve()
        if rp not in seen_resolved:
            seen_resolved.add(rp)
            ordered_scan_paths.append((f"results_s7_local/{p.relative_to(results_s7_local_dir).as_posix()}", p))

    for p in all_results_s7_mirror_jsons:
        rp = p.resolve()
        if rp not in seen_resolved:
            seen_resolved.add(rp)
            ordered_scan_paths.append((f"results_s7/{p.relative_to(results_s7_mirror_dir).as_posix()}", p))

    if s5_items_400_path.exists() and s5_items_400_path.resolve() not in seen_resolved:
        seen_resolved.add(s5_items_400_path.resolve())
        ordered_scan_paths.append(("data/s5_items_400.json", s5_items_400_path))

    excluded_union: set[int] = set()
    exclusion_table: list[dict[str, Any]] = []

    for rel_label, p in ordered_scan_paths:
        f_sha = sha256_file(p)
        obj = json.loads(p.read_text(encoding="utf-8"))
        ids_raw, schema_kind = extract_item_ids_from_json_obj(obj)
        unique_ids = set(ids_raw)
        newly_excluded = unique_ids - excluded_union
        excluded_union |= unique_ids
        exclusion_table.append(
            {
                "label": rel_label,
                "abs_path": str(p.resolve()),
                "sha256": f_sha,
                "schema_kind": schema_kind,
                "contains_item_ids": bool(len(unique_ids) > 0),
                "raw_id_entries": len(ids_raw),
                "unique_id_count": len(unique_ids),
                "newly_excluded_count": len(newly_excluded),
                "cumulative_excluded_union_count": len(excluded_union),
            }
        )

    # Verify pinned SHA256s of core exclusion lists
    by_label = {row["label"]: row for row in exclusion_table}
    if by_label["configs/s7_train_993.json"]["sha256"] != EXPECTED_TRAIN993_SHA256:
        raise RuntimeError("s7_train_993.json SHA256 mismatch")
    if by_label["results_s7/p6_item_order.json"]["sha256"] != EXPECTED_DEV600_SHA256:
        raise RuntimeError("p6_item_order.json SHA256 mismatch")
    if by_label["configs/g2v2_exclude.json"]["sha256"] != EXPECTED_G2V2_EXCLUDE_SHA256:
        raise RuntimeError("g2v2_exclude.json SHA256 mismatch")

    # 2. Load source JSONL & verify index/ID correspondence
    source_rows: list[dict[str, Any]] = []
    with data_jsonl_path.open("r", encoding="utf-8") as f:
        for line_idx, line in enumerate(f):
            if not line.strip():
                continue
            rec = json.loads(line)
            rec_id = int(rec.get("id", len(source_rows)))
            if rec_id != len(source_rows):
                raise RuntimeError(f"Non-blank line index {len(source_rows)} != record id {rec_id}")
            source_rows.append(rec)

    total_source_items = len(source_rows)
    if total_source_items != 5000:
        raise RuntimeError(f"Expected 5000 items in {data_jsonl_path}, got {total_source_items}")

    all_source_ids = set(range(total_source_items))
    remaining_after_id_exclusion = sorted(all_source_ids - excluded_union)

    # 3. Eligibility check using locked grader `_extract_boxed(solution)`
    # Also cross-check `answer_only_v2` and `solution_v1` (eval mode: max_target_tokens=None, max_seq_len=4096)
    sys.path.insert(0, str(cts_file_root / "INBOX" / "20261101-AG-step3s-STATUS-ARMB-RUNNER-FIX-RESUME"))
    sys.path.insert(0, str(cts_file_root / "INBOX" / "20261030-AG-exe52-local"))
    import answer_only_v2 as ao2
    import solution_v1 as sol1

    tok = sol1.FastRustTokenizerAdapter(cts_root / "gemma-4-E4B-it")
    tok_meta = sol1.verify_tokenizer_and_eos(tok, cts_root / "gemma-4-E4B-it")

    full_pool_no_boxed_ids: list[int] = []
    for q in range(total_source_items):
        sol_txt = source_rows[q].get("solution", "")
        if grader._extract_boxed(sol_txt) is None:
            full_pool_no_boxed_ids.append(q)

    ineligible_by_reason: dict[str, list[int]] = {
        "empty_prompt_text": [],
        "empty_solution_text": [],
        "no_gold_box_grader_extract_boxed": [],
        "malformed_boxed_strict": [],
        "ao2_ineligible": [],
        "sol1_eval_ineligible": [],
    }
    eligible_pool_ids: list[int] = []
    multi_boxed_span_diagnostic_count = 0

    for q in remaining_after_id_exclusion:
        rec = source_rows[q]
        prompt_txt = rec.get("prompt", "")
        sol_txt = rec.get("solution", "")
        if not isinstance(prompt_txt, str) or not prompt_txt.strip():
            ineligible_by_reason["empty_prompt_text"].append(q)
            continue
        if not isinstance(sol_txt, str) or not sol_txt.strip():
            ineligible_by_reason["empty_solution_text"].append(q)
            continue
        boxed_gold = grader._extract_boxed(sol_txt)
        if boxed_gold is None or not boxed_gold.strip():
            ineligible_by_reason["no_gold_box_grader_extract_boxed"].append(q)
            continue
        try:
            sol1.parse_boxed_answer_strict(f"\\boxed{{{boxed_gold}}}")
        except Exception:
            ineligible_by_reason["malformed_boxed_strict"].append(q)
            continue

        ao2_item = ao2.build_answer_only_v2_item(
            tok, q, prompt_txt, sol_txt, prompt_mode="full", max_seq_len=4096, eos_token_id=1
        )
        if not ao2_item.get("eligible"):
            ineligible_by_reason["ao2_ineligible"].append(q)
            continue

        sol1_item = sol1.build_solution_v1_item(
            tok, q, prompt_txt, sol_txt, prompt_mode="full", max_target_tokens=None, max_seq_len=4096, eos_token_id=1
        )
        if not sol1_item.get("eligible"):
            ineligible_by_reason["sol1_eval_ineligible"].append(q)
            continue

        if len(sol1.all_boxed_spans(sol_txt)) > 1:
            multi_boxed_span_diagnostic_count += 1
        eligible_pool_ids.append(q)

    # 4. Sort ascending, shuffle with random.Random(20261105), and pick first min(1200, len(eligible_pool_ids))
    eligible_sorted = sorted(eligible_pool_ids)
    shuffled_pool = list(eligible_sorted)
    rng = random.Random(SHUFFLE_SEED)
    rng.shuffle(shuffled_pool)
    selected_n = min(TARGET_F_COUNT, len(shuffled_pool))
    f_ids = shuffled_pool[:selected_n]

    # Verify zero overlap with all excluded IDs and unique IDs
    if len(set(f_ids)) != len(f_ids):
        raise RuntimeError("Duplicate IDs in F_ids")
    if set(f_ids) & excluded_union:
        raise RuntimeError("Overlap detected between F_ids and excluded_union")

    # Verify index -> enc_helpers.load_selected_records(q) == answer_only_v2.load_authorized_records(q) -> q{idx:04d}
    ao2_recs = ao2.load_authorized_records(data_jsonl_path, f_ids)
    f_index_key_verified_count = 0
    for q in f_ids:
        if (
            0 <= q < total_source_items
            and q in ao2_recs
            and ao2_recs[q]["prompt"] == source_rows[q]["prompt"]
            and ao2_recs[q]["solution"] == source_rows[q]["solution"]
            and len(f"q{q:04d}") == 5
        ):
            f_index_key_verified_count += 1
    if f_index_key_verified_count != len(f_ids):
        raise RuntimeError(f"Index/key correspondence check failed: {f_index_key_verified_count} != {len(f_ids)}")

    # Historical exposure cross-check (`RESULT-G2v4-confirm.md` & `g2v4b_server_json_union.json`)
    g2v4_report_path = cts_root / "shared" / "reports" / "RESULT-G2v4-confirm.md"
    g2v4_script_path = cts_root / "scripts" / "g2v4_select_fresh_v2.py"
    g2v4_union_path = cts_root / "shared" / "reports" / "g2v4dev" / "g2v4b_server_json_union.json"
    g2v4_union_obj = json.loads(g2v4_union_path.read_text(encoding="utf-8"))
    g2v4_union_ids = set(int(x) for x in g2v4_union_obj.get("indices", []))
    g2v4_union_hits_on_cand = len(set(remaining_after_id_exclusion) & g2v4_union_ids)

    # Write F_ids.json (exact shuffled order)
    f_ids_path = pkg_dir / "F_ids.json"
    f_ids_path.write_text(json.dumps(f_ids, indent=2) + "\n", encoding="utf-8", newline="\n")
    f_ids_sha = sha256_file(f_ids_path)

    f_ids_sorted_sha = sha256_bytes(json.dumps(sorted(f_ids), separators=(",", ":")).encode("utf-8"))
    eligible_pool_sorted_sha = sha256_bytes(json.dumps(eligible_sorted, separators=(",", ":")).encode("utf-8"))

    # Builddonor map preview (shift=1 on F_ids order per §4)
    f_donors = {int(f_ids[i]): int(f_ids[(i + 1) % len(f_ids)]) for i in range(len(f_ids))}
    f_donor_map_sha = sha256_bytes(json.dumps(f_donors, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    donor_self_matches = sum(1 for k, v in f_donors.items() if k == v)

    git_head = subprocess.check_output(
        ["git", "-C", str(cts_file_root), "rev-parse", "HEAD"], text=True
    ).strip()

    end_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    manifest = {
        "git_commit": git_head,
        "script_path": str(Path(__file__).resolve()),
        "script_sha256": sha256_file(Path(__file__).resolve()),
        "start_time": start_time,
        "end_time": end_time,
        "agents_md_path": str(agents_md_path),
        "agents_md_sha256": agents_sha,
        "exe54r_directive_path": str(exe54r_md_path),
        "exe54r_directive_sha256": exe54r_sha,
        "source_data": {
            "path": "data/stage2/math_train_prompts_5000.jsonl",
            "abs_path": str(data_jsonl_path),
            "sha256": data_sha,
            "origin_split": "MATH train split (5,000 items)",
            "total_items": total_source_items,
            "line_index_equals_id_all_5000": True,
            "math_test_split_opened": False,
            "sealed_heldout80_or_math500_opened": False,
            "f_prompt_or_gold_printed": False,
        },
        "locked_grader": {
            "path": "scripts/s5_eval_grader_v2.py",
            "abs_path": str(grader_path),
            "sha256": grader_sha,
            "extraction_function": "_extract_boxed(solution)",
        },
        "tokenizer_verification": tok_meta,
        "exclusion_summary": {
            "total_json_files_scanned": len(exclusion_table),
            "json_files_with_item_ids_count": sum(1 for r in exclusion_table if r["contains_item_ids"]),
            "json_files_without_item_ids_count": sum(1 for r in exclusion_table if not r["contains_item_ids"]),
            "s7_train_993_count": by_label["configs/s7_train_993.json"]["unique_id_count"],
            "p6_item_order_dev600_count": by_label["results_s7/p6_item_order.json"]["unique_id_count"],
            "g2v2_exclude_count": by_label["configs/g2v2_exclude.json"]["unique_id_count"],
            "g2v2_fresh1000_count": by_label["configs/g2v2_fresh1000.json"]["unique_id_count"],
            "total_unique_excluded_ids": len(excluded_union),
            "remaining_after_id_exclusion": len(remaining_after_id_exclusion),
            "overlap_F_with_excluded_union": 0,
            "overlap_F_with_train993": len(set(f_ids) & set(json.loads((configs_dir / "s7_train_993.json").read_text(encoding="utf-8")))),
            "overlap_F_with_dev600": len(set(f_ids) & set(json.loads((results_s7_mirror_dir / "p6_item_order.json").read_text(encoding="utf-8"))["indices"])),
            "overlap_F_with_g2v2_exclude": len(set(f_ids) & set(json.loads((configs_dir / "g2v2_exclude.json").read_text(encoding="utf-8"))["indices"])),
            "overlap_F_with_g2v2_fresh1000": len(set(f_ids) & set(json.loads((configs_dir / "g2v2_fresh1000.json").read_text(encoding="utf-8"))["indices"])),
        },
        "eligibility_summary": {
            "candidate_pool_before_eligibility": len(remaining_after_id_exclusion),
            "full_5000_no_gold_box_ids": full_pool_no_boxed_ids,
            "full_5000_no_gold_box_count": len(full_pool_no_boxed_ids),
            "ineligible_counts_by_reason": {k: len(v) for k, v in ineligible_by_reason.items()},
            "ineligible_ids_by_reason": ineligible_by_reason,
            "total_ineligible_in_candidate_pool": sum(len(v) for v in ineligible_by_reason.values()),
            "eligible_pool_size": len(eligible_pool_ids),
            "eligible_pool_sorted_sha256": eligible_pool_sorted_sha,
            "multi_boxed_span_in_solution_diagnostic_count": multi_boxed_span_diagnostic_count,
        },
        "selection_summary": {
            "rng_class": "random.Random",
            "shuffle_seed": SHUFFLE_SEED,
            "pre_shuffle_order": "ascending (sorted)",
            "target_f_count_rule": "min(1200, eligible_pool_size)",
            "selected_f_count": len(f_ids),
            "f_ids_path": str(f_ids_path),
            "f_ids_sha256": f_ids_sha,
            "f_ids_sorted_sha256": f_ids_sorted_sha,
            "f_ids_min": min(f_ids),
            "f_ids_max": max(f_ids),
            "f_ids_first5": f_ids[:5],
            "f_ids_last5": f_ids[-5:],
            "f_index_and_q_key_verified_count": f_index_key_verified_count,
            "f_shift1_donor_map_sha256": f_donor_map_sha,
            "f_shift1_donor_self_matches": donor_self_matches,
        },
        "historical_exposure_note": {
            "step3_step3s_x_series_enc21_exposure_count": 0,
            "legacy_g2v4_confirm_report_path": "shared/reports/RESULT-G2v4-confirm.md",
            "legacy_g2v4_confirm_report_sha256": sha256_file(g2v4_report_path),
            "legacy_g2v4_select_script_path": "scripts/g2v4_select_fresh_v2.py",
            "legacy_g2v4_select_script_sha256": sha256_file(g2v4_script_path),
            "legacy_g2v4b_server_json_union_path": "shared/reports/g2v4dev/g2v4b_server_json_union.json",
            "legacy_g2v4b_server_json_union_sha256": sha256_file(g2v4_union_path),
            "legacy_g2v4b_server_json_union_hits_on_1758_pool": g2v4_union_hits_on_cand,
            "note": (
                "Per EXE-261106-54R §2.2 and PREREG-CTSV2-20261029.md:L20, excluding all local configs/*.json "
                "(g2v2_exclude 2,242 + g2v2_fresh1000 1,000 = 3,242) leaves 1,758 items. These 1,758 items have 0 overlap "
                "with s7_train_993, dev600 (p6_item_order.json), enc31.pt, zstar31.pt, and all X-series / Step 3 / Step 3S runs. "
                "For historical completeness (Codex §3.3), in legacy G2v4 confirm (2026-10-12, RESULT-G2v4-confirm.md:L5, "
                "scripts/g2v4_select_fresh_v2.py:L27-L51), the server-only list configs/g2v4b_fresh.json evaluated legacy M7 "
                "once on this 1,758-item complement."
            ),
        },
        "exclusion_table": exclusion_table,
    }

    manifest_path = pkg_dir / "stage_a_f_extraction_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(
        f"[STAGE-A-DONE] total={total_source_items} excluded={len(excluded_union)} "
        f"pool={len(eligible_pool_ids)} selected_F={len(f_ids)} F_sha256={f_ids_sha}",
        flush=True,
    )


if __name__ == "__main__":
    main()
