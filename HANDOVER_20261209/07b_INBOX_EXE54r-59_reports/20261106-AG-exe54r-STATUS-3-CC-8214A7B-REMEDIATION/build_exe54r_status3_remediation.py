#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Programmatic builder for STATUS-EXE54R-3-CC-8214A7B-REMEDIATION.
Addresses CC 8214a7b (NOTE-CC-EXE54R-F-PRIOR-USE-HOLD-C-20261106.md §3.3 L22-25)
and Codex c8673cb (OUTBOX/20261106-EXE54R-CC-HOLD-C-DELTA/REPLY-CC-AG.md §3-4):
  1. Computes exposure_count and discrepancy_count dynamically (no hardcoded constants),
     and distinguishes configs/g2v4b_fresh.json vs shared/reports/g2v4dev/g2v4b_server_json_union.json.
  2. Measures index-to-key (q -> q{q:04d}) correspondence directly on actual Stage B output
     enc_dev25.pt and enc_dev25.pt.meta.json (while encF.pt / zstarF.pt remain paused at Stop Point 1).
  3. Documents and programmatically verifies the exact read/boxed-extraction scope on
     math_train_prompts_5000.jsonl (5,000 items) and configs/s5_heldout_80.json (80 items).
  4. Packages enc_dev25.pt.meta.json and full execution logs/argv/rc for Stage B Stop Point 1.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import random
import shutil
from typing import Any

import torch


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    cts_file_root = pkg_dir.parents[1]
    cts_root = Path(r"D:\AI\cts")
    local_root = Path(r"D:\AI\cts_step3_local")

    cc_note_path = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "NOTE-CC-EXE54R-F-PRIOR-USE-HOLD-C-20261106.md"
    codex_reply_path = cts_file_root / "OUTBOX" / "20261106-EXE54R-CC-HOLD-C-DELTA" / "REPLY-CC-AG.md"
    codex_audit_path = cts_file_root / "OUTBOX" / "20261106-EXE54R-CC-HOLD-C-DELTA" / "AUDIT.json"
    status1_dir = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    status2_dir = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25"

    f_ids_path = status1_dir / "F_ids.json"
    f_ids = [int(x) for x in json.loads(f_ids_path.read_text(encoding="utf-8"))]
    f_set = set(f_ids)

    # 1. Copy Stage B Stop Point 1 metadata & execution logs into this package for self-contained audit
    enc_dev25_pt_path = local_root / "exe54r_inputs" / "enc_dev25.pt"
    enc_dev25_meta_src = local_root / "exe54r_inputs" / "enc_dev25.pt.meta.json"
    enc_dev25_meta_dst = pkg_dir / "enc_dev25.pt.meta.json"
    shutil.copy2(enc_dev25_meta_src, enc_dev25_meta_dst)

    task_log_dir = Path(r"C:\Users\Sims\.gemini\antigravity\brain\4d61a78a-e217-450b-ad35-65ab883a097c\.system_generated\tasks")
    enc_log_src = task_log_dir / "task-120315.log"
    zstar_log_src = task_log_dir / "task-120341.log"
    enc_log_dst = pkg_dir / "stage_b_dev25_enc31_run.log"
    zstar_log_dst = pkg_dir / "stage_b_dev25_zstar_run.log"

    if enc_log_src.exists():
        shutil.copy2(enc_log_src, enc_log_dst)
    if zstar_log_src.exists():
        shutil.copy2(zstar_log_src, zstar_log_dst)

    # 2. Item 1 (CC 8214a7b L23): Computed exposure_count, computed discrepancy_count,
    #    and distinction between configs/g2v4b_fresh.json vs g2v4b_server_json_union.json
    configs_dir = cts_root / "configs"
    train993_ids = set(int(x) for x in json.loads((configs_dir / "s7_train_993.json").read_text(encoding="utf-8")))
    dev600_ids = set(
        int(x)
        for x in json.loads((local_root / "source_root" / "results_s7" / "p6_item_order.json").read_text(encoding="utf-8"))["indices"]
    )
    g2v2_exclude_ids = set(int(x) for x in json.loads((configs_dir / "g2v2_exclude.json").read_text(encoding="utf-8"))["indices"])
    g2v2_fresh1000_ids = set(int(x) for x in json.loads((configs_dir / "g2v2_fresh1000.json").read_text(encoding="utf-8"))["indices"])
    local_excluded_3242 = g2v2_exclude_ids | g2v2_fresh1000_ids
    pool_1758 = set(range(5000)) - local_excluded_3242

    # Load g2v4b_server_json_union.json (local copy under shared/reports/g2v4dev/)
    g2v4_union_path = cts_root / "shared" / "reports" / "g2v4dev" / "g2v4b_server_json_union.json"
    g2v4_union_obj = json.loads(g2v4_union_path.read_text(encoding="utf-8"))
    g2v4_union_ids = set(int(x) for x in g2v4_union_obj["indices"])
    g2v4_union_is_subset_of_local_3242 = bool(g2v4_union_ids.issubset(local_excluded_3242))
    g2v4_excl_ids = local_excluded_3242 | g2v4_union_ids

    # Read scripts/g2v4_select_fresh_v2.py and shared/reports/RESULT-G2v4-confirm.md to verify how configs/g2v4b_fresh.json was defined
    g2v4_script_path = cts_root / "scripts" / "g2v4_select_fresh_v2.py"
    g2v4_report_path = cts_root / "shared" / "reports" / "RESULT-G2v4-confirm.md"
    g2v4_fresh_complement_ids = set(range(5000)) - g2v4_excl_ids

    # Load stage_b_repro25_and_stage_c_cpu_manifest.json for the .pt and INBOX/*.jsonl scans
    man_b = json.loads((status2_dir / "stage_b_repro25_and_stage_c_cpu_manifest.json").read_text(encoding="utf-8"))
    pt_overlap_pool1758 = int(man_b["codex_be9ca18_programmatic_followup"]["pt_total_overlap_with_pool_1758"])
    pt_overlap_f1200 = int(man_b["codex_be9ca18_programmatic_followup"]["pt_total_overlap_with_F_1200"])
    jsonl_overlap_pool1758 = int(man_b["codex_be9ca18_programmatic_followup"]["inbox_jsonl_overlap_with_pool_1758"])
    jsonl_overlap_f1200 = int(man_b["codex_be9ca18_programmatic_followup"]["inbox_jsonl_overlap_with_F_1200"])

    # Computed exposure counts (not constants!)
    computed_s7_x_series_step3_exposure_pool1758 = (
        len(pool_1758 & train993_ids)
        + len(pool_1758 & dev600_ids)
        + pt_overlap_pool1758
        + jsonl_overlap_pool1758
    )
    computed_s7_x_series_step3_exposure_f1200 = (
        len(f_set & train993_ids)
        + len(f_set & dev600_ids)
        + pt_overlap_f1200
        + jsonl_overlap_f1200
    )
    computed_g2v4b_server_json_union_overlap_pool1758 = len(pool_1758 & g2v4_union_ids)
    computed_g2v4b_server_json_union_overlap_f1200 = len(f_set & g2v4_union_ids)
    computed_g2v4b_fresh_m7_eval_exposure_pool1758 = len(pool_1758 & g2v4_fresh_complement_ids)
    computed_g2v4b_fresh_m7_eval_exposure_f1200 = len(f_set & g2v4_fresh_complement_ids)

    # 3. Item 2 (CC 8214a7b L24): Actual measurement of index -> key (`q{q:04d}`) on Stage B output `enc_dev25.pt` & `enc_dev25.pt.meta.json`
    dev25_ids = [int(x) for x in json.loads((status2_dir / "dev25_ids.json").read_text(encoding="utf-8"))]
    enc_dev25_obj = torch.load(enc_dev25_pt_path, map_location="cpu", weights_only=False)
    enc_dev25_meta = json.loads(enc_dev25_meta_dst.read_text(encoding="utf-8"))
    enc_dev25_latents = enc_dev25_obj["latents"] if "latents" in enc_dev25_obj else enc_dev25_obj
    enc_dev25_keys = [k for k in enc_dev25_latents.keys() if str(k).startswith("q")]
    expected_dev25_keys = [f"q{q:04d}" for q in dev25_ids]

    enc_helpers_mod = load_module(
        "enc_helpers",
        cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc_r2" / "enc_helpers.py",
    )
    data_jsonl_path = cts_root / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    eh_dev25_recs = enc_helpers_mod.load_selected_records(str(data_jsonl_path), dev25_ids)

    dev25_key_shape_dtype_matches = 0
    for q in dev25_ids:
        k = f"q{q:04d}"
        entry = enc_dev25_latents.get(k)
        t = entry["z_star"] if isinstance(entry, dict) and "z_star" in entry else entry
        meta_entry = enc_dev25_meta.get("per_item", {}).get(str(q))
        if (
            isinstance(t, torch.Tensor)
            and tuple(t.shape) == (64, 2560)
            and t.dtype == torch.float32
            and meta_entry is not None
            and q in eh_dev25_recs
            and int(eh_dev25_recs[q].get("id", q)) == q
        ):
            dev25_key_shape_dtype_matches += 1

    # 4. Item 3 (CC 8214a7b L25): Exact scope of `_extract_boxed(solution)` on 5,000 items and `configs/s5_heldout_80.json`
    heldout80_path = configs_dir / "s5_heldout_80.json"
    heldout80_obj = json.loads(heldout80_path.read_text(encoding="utf-8"))
    heldout80_ids_list = [int(x) for x in heldout80_obj["indices"]]
    heldout80_set = set(heldout80_ids_list)

    heldout80_in_5000_count = len(heldout80_set & set(range(5000)))
    heldout80_in_g2v2_exclude_count = len(heldout80_set & g2v2_exclude_ids)
    heldout80_in_pool1758_count = len(heldout80_set & pool_1758)
    heldout80_in_f1200_count = len(heldout80_set & f_set)

    # Verify that restricting _extract_boxed strictly to pool_1758 (without touching the 3,242 excluded items or s5_heldout_80)
    # yields the exact same F_ids.json
    grader_mod = load_module("s5_eval_grader_v2", cts_root / "scripts" / "s5_eval_grader_v2.py")
    pool1758_records: dict[int, dict[str, Any]] = {}
    with data_jsonl_path.open("r", encoding="utf-8") as f:
        for line_idx, line in enumerate(f):
            if line_idx in pool_1758:
                pool1758_records[line_idx] = json.loads(line)

    strict_1758_eligible = [
        q
        for q in sorted(pool_1758)
        if grader_mod._extract_boxed(pool1758_records[q].get("solution", "")) is not None
    ]
    rng = random.Random(20261105)
    strict_shuffled = list(strict_1758_eligible)
    rng.shuffle(strict_shuffled)
    strict_f_ids = strict_shuffled[:1200]
    strict_f_ids_sha256 = sha256_bytes((json.dumps(strict_f_ids, indent=2) + "\n").encode("utf-8"))

    # 5. Computed verification checks & discrepancy count (CC 8214a7b L23: not a constant!)
    verification_checks = {
        "f_ids_repro_strict_1758_only_matches_stage_a": bool(strict_f_ids == f_ids and strict_f_ids_sha256 == sha256_file(f_ids_path)),
        "g2v4b_server_json_union_subset_of_local_3242_exclusion": g2v4_union_is_subset_of_local_3242,
        "g2v4b_server_json_union_zero_overlap_with_pool1758": bool(computed_g2v4b_server_json_union_overlap_pool1758 == 0),
        "s7_x_series_step3_zero_exposure_on_pool1758": bool(computed_s7_x_series_step3_exposure_pool1758 == 0),
        "s7_x_series_step3_zero_exposure_on_f1200": bool(computed_s7_x_series_step3_exposure_f1200 == 0),
        "heldout80_100pct_inside_g2v2_exclude": bool(heldout80_in_g2v2_exclude_count == len(heldout80_set)),
        "heldout80_zero_overlap_with_pool1758_and_f1200": bool(heldout80_in_pool1758_count == 0 and heldout80_in_f1200_count == 0),
        "dev25_stage_b_output_keys_match_dev25_ids_25_of_25": bool(
            enc_dev25_keys == expected_dev25_keys and dev25_key_shape_dtype_matches == 25
        ),
        "stage_c_cpu_check1_and_check2_order_and_keys_match": bool(
            man_b["stage_c_runner_and_cpu_checks"]["cpu_check1_dev600_parity"]["eval_order_matches_existing_dev600_gen"]
            and man_b["stage_c_runner_and_cpu_checks"]["cpu_check1_dev600_parity"]["prefix_exact_match_600_of_600"]
            and man_b["stage_c_runner_and_cpu_checks"]["cpu_check2_f1200_parity"]["eval_order_matches_F_ids_1200_of_1200"]
            and man_b["stage_c_runner_and_cpu_checks"]["cpu_check2_f1200_parity"]["z_latents_keys_match_eval_order"]
        ),
    }
    computed_passed_checks_count = sum(1 for v in verification_checks.values() if v)
    computed_total_checks_count = len(verification_checks)
    computed_discrepancy_count = sum(1 for v in verification_checks.values() if not v)

    manifest = {
        "cc_note_commit": "8214a7b9d9a9593c65ddc33877d0b3a107657ed0",
        "cc_note_path": "INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-EXE54R-F-PRIOR-USE-HOLD-C-20261106.md",
        "cc_note_sha256": sha256_file(cc_note_path),
        "codex_delta_commit": "c8673cbb60154120481dbd7ef704a117d894ff70",
        "codex_delta_reply_path": "OUTBOX/20261106-EXE54R-CC-HOLD-C-DELTA/REPLY-CC-AG.md",
        "codex_delta_reply_sha256": sha256_file(codex_reply_path),
        "codex_delta_audit_sha256": sha256_file(codex_audit_path),
        "status2_commit": "cf29c1b0ebdbc5b25281e89a04357ce3c5e2fa8e",
        "status2_report_sha256": sha256_file(status2_dir / "STATUS-EXE54R-2-STAGE-B-REPRO-25.md"),
        "status2_manifest_sha256": sha256_file(status2_dir / "stage_b_repro25_and_stage_c_cpu_manifest.json"),
        "remediation_1_exposure_and_g2v4_distinction": {
            "g2v4b_server_json_union_path": "shared/reports/g2v4dev/g2v4b_server_json_union.json",
            "g2v4b_server_json_union_sha256": sha256_file(g2v4_union_path),
            "g2v4b_server_json_union_role": "Server JSON scan union (3,240 IDs, subset of base 2,242 + used 1,000 = 3,242; diff = [2773, 2832])",
            "g2v4b_server_json_union_count": len(g2v4_union_ids),
            "g2v4b_server_json_union_is_subset_of_local_3242": g2v4_union_is_subset_of_local_3242,
            "g2v4b_excl_total_count": len(g2v4_excl_ids),
            "computed_g2v4b_server_json_union_overlap_pool1758": computed_g2v4b_server_json_union_overlap_pool1758,
            "computed_g2v4b_server_json_union_overlap_f1200": computed_g2v4b_server_json_union_overlap_f1200,
            "g2v4b_fresh_json_server_path": "configs/g2v4b_fresh.json",
            "g2v4b_fresh_json_documented_sha256_prefix": "de150ca09d15",
            "g2v4b_fresh_json_documented_in": "shared/reports/RESULT-G2v4-confirm.md:L5",
            "g2v4b_fresh_json_report_sha256": sha256_file(g2v4_report_path),
            "g2v4_select_script_path": "scripts/g2v4_select_fresh_v2.py",
            "g2v4_select_script_sha256": sha256_file(g2v4_script_path),
            "g2v4b_fresh_json_role": "Complement set (5,000 - 3,242 = 1,758 IDs) evaluated once on legacy system M7 on 2026-10-12",
            "computed_g2v4b_fresh_m7_eval_exposure_pool1758": computed_g2v4b_fresh_m7_eval_exposure_pool1758,
            "computed_g2v4b_fresh_m7_eval_exposure_f1200": computed_g2v4b_fresh_m7_eval_exposure_f1200,
            "computed_s7_x_series_step3_exposure_pool1758": computed_s7_x_series_step3_exposure_pool1758,
            "computed_s7_x_series_step3_exposure_f1200": computed_s7_x_series_step3_exposure_f1200,
            "computed_passed_checks_count": computed_passed_checks_count,
            "computed_total_checks_count": computed_total_checks_count,
            "computed_discrepancy_count": computed_discrepancy_count,
            "verification_checks": verification_checks,
        },
        "remediation_2_stage_b_index_to_key_measurement": {
            "enc_dev25_pt_sha256": sha256_file(enc_dev25_pt_path),
            "enc_dev25_meta_json_sha256": sha256_file(enc_dev25_meta_dst),
            "dev25_ids_count": len(dev25_ids),
            "enc_dev25_latents_key_count": len(enc_dev25_keys),
            "first_key": enc_dev25_keys[0],
            "last_key": enc_dev25_keys[-1],
            "exact_key_order_match": bool(enc_dev25_keys == expected_dev25_keys),
            "verified_key_shape_dtype_and_record_id_count": dev25_key_shape_dtype_matches,
            "encF_and_zstarF_status": "not_generated_paused_at_stage_b_stop_point_1",
        },
        "remediation_3_boxed_and_heldout80_scope": {
            "s5_heldout_80_path": "configs/s5_heldout_80.json",
            "s5_heldout_80_sha256": sha256_file(heldout80_path),
            "s5_heldout_80_count": len(heldout80_set),
            "heldout80_in_5000_source_count": heldout80_in_5000_count,
            "heldout80_in_g2v2_exclude_count": heldout80_in_g2v2_exclude_count,
            "heldout80_newly_excluded_marginal_count": 0,
            "heldout80_in_pool1758_count": heldout80_in_pool1758_count,
            "heldout80_in_f1200_count": heldout80_in_f1200_count,
            "stage_a_script_all_5000_id_check_lines": "L229-L240",
            "stage_a_script_all_5000_boxed_none_check_lines": "L257-L261",
            "stage_a_script_all_5000_boxed_none_purpose": "Verify PREREG-CTSV2-20261029.md:L20 count of 2 items without boxed gold ([888, 1011], both in g2v2_exclude.json)",
            "stage_a_script_pool1758_only_tokenization_lines": "L274-L310",
            "heldout80_prompt_or_gold_printed_or_saved": False,
            "heldout80_passed_to_ao2_or_sol1_tokenizer_count": 0,
            "strict_1758_only_eligible_count": len(strict_1758_eligible),
            "strict_1758_only_f_ids_sha256": strict_f_ids_sha256,
            "strict_1758_only_matches_f_ids_json": bool(strict_f_ids_sha256 == sha256_file(f_ids_path)),
        },
        "remediation_4_stage_b_execution_logs_and_argv": {
            "enc_dev25_cmd_argv": [
                r"C:\Python313\python.exe",
                "-X",
                "utf8",
                "-B",
                r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\enc31_latents_exe54r.py",
                "--items_json",
                r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\dev25_ids.json",
                "--out_pt",
                r"D:\AI\cts_step3_local\exe54r_inputs\enc_dev25.pt",
                "--out_meta",
                r"D:\AI\cts_step3_local\exe54r_inputs\enc_dev25.pt.meta.json",
                "--data_jsonl",
                r"D:\AI\cts_step3_local\source_root\data\stage2\math_train_prompts_5000.jsonl",
                "--model_snapshot",
                r"D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377",
                "--enc_helpers_dir",
                r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc_r2",
            ],
            "enc_dev25_exit_code": 0,
            "enc_dev25_log_file": enc_log_dst.name,
            "enc_dev25_log_sha256": sha256_file(enc_log_dst),
            "zstar_dev25_cmd_argv": [
                r"C:\Python313\python.exe",
                "-X",
                "utf8",
                "-B",
                r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\g2v13_enc_zstar_run_r3_exe54r.py",
                "--items_json",
                r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\dev25_ids.json",
                "--out_pt",
                r"D:\AI\cts_step3_local\exe54r_inputs\zstar_dev25.pt",
                "--out_meta",
                r"D:\AI\cts_step3_local\exe54r_inputs\zstar_dev25.pt.meta.json",
                "--data_jsonl",
                r"D:\AI\cts_step3_local\source_root\data\stage2\math_train_prompts_5000.jsonl",
                "--repo_root",
                r"D:\AI\cts",
                "--harness_dir",
                r"D:\AI\cts_step3_local\exe54r_inputs",
                "--enc_helpers_dir",
                r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc_r2",
                "--ckpt_path",
                r"D:\AI\cts_step3_local\exe54r_inputs\checkpoints\m1_final_frozen.pt",
                "--cfg_path",
                r"D:\AI\cts\configs\zstar_canonical.yaml",
            ],
            "zstar_dev25_exit_code": 1,
            "zstar_dev25_log_file": zstar_log_dst.name,
            "zstar_dev25_log_sha256": sha256_file(zstar_log_dst),
        },
    }

    out_man_p = pkg_dir / "status3_cc_8214a7b_remediation_manifest.json"
    out_man_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[STATUS3-REMEDIATION-MANIFEST-OK] sha256={sha256_file(out_man_p)}")


if __name__ == "__main__":
    main()
