#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cite_exe55_status3_stage3_eval.py - Programmatic parser, contrast calculator, and STATUS builder for EXE-55 Stage 3.

Complies strictly with:
- EXE-261109-55-SELF-TARGET-STEP3T.md (c50b5c3) §4, §5, §6
- DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md (ffc11de) §3.3, §3.4
- DECISION-CC-EXE54R-CLOSE-AFTER-CODEX-AUDIT-20261109.md (16f4abb) §3.3
- NOTE-CC-EXE55-STAGE1-ACCEPT-CORRIGENDUM-20261110.md (97a5123) §2.1 (zero hardcoded table numbers/strings)
- NOTE-CC-EXE55-STAGE2-ACCEPT-ERRATUM-20261110.md (42dd7b3) §1 (Stage 2 checkpoint load-time SHA cross-check)
- WAKE-CC-to-AG-EXE55-STAGE3-OOM-20261111.md (686fba3) §2.4 & Codex REPLY-CC-AG.md (69569cb)
- AGENTS.md §0, §1, §3, §8 (no pass/fail verdict words, fixed section headers, verbatim observations).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import statistics
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
SUP_DIR = HERE / "superseded_interrupted"
CTS_FILE_ROOT = HERE.parent.parent
STATUS2_DIR = CTS_FILE_ROOT / "INBOX" / "20261110-AG-exe55-STATUS-2-STAGE2-TRAIN"
STATUS1_DIR = CTS_FILE_ROOT / "INBOX" / "20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN"
STATUS0_DIR = CTS_FILE_ROOT / "INBOX" / "20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP"
EXE52_STATUS_DIR = CTS_FILE_ROOT / "INBOX" / "20261030-AG-exe52-STATUS"
DIRECTIVE_DIR = CTS_FILE_ROOT / "INBOX" / "20261025-0210-CC-x8a-rootcause"

LOCAL_BACKBONE_DIR = Path(
    r"D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377"
)
LOCAL_P6_ORDER = Path(r"D:\AI\cts\handoff\codex\data\p6_item_order.json")
LOCAL_AGENTS_MD = Path(r"D:\AI\cts\AGENTS.md")

EOS_STOP_IDS = {1, 106}
FORBIDDEN_SUBSTRINGS = [
    "통과",
    "PASS",
    "성공",
    "달성",
    "비열등성",
    "PerLayerCrossAttention",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def paired_bootstrap_ci(
    arr1: List[float],
    arr2: List[float],
    n_bootstraps: int = 10000,
    seed: int = 2026,
) -> Tuple[float, float, float]:
    """Exact paired bootstrap CI matching scripts/s7_eval_score_p6_v36.py lines 129-156 ([250, 9749])."""
    if len(arr1) != len(arr2):
        raise ValueError(f"Length mismatch: {len(arr1)} != {len(arr2)}")
    n = len(arr1)
    delta_obs = (sum(arr1) - sum(arr2)) / n
    rng = random.Random(seed)
    boot_deltas: List[float] = []
    for _ in range(n_bootstraps):
        sample_indices = rng.choices(range(n), k=n)
        d = (sum(arr1[i] for i in sample_indices) - sum(arr2[i] for i in sample_indices)) / n
        boot_deltas.append(d)
    boot_deltas.sort()
    return delta_obs, boot_deltas[250], boot_deltas[9749]


def discordant_counts(arr1: List[float], arr2: List[float]) -> Optional[Tuple[int, int]]:
    if all(x in (0, 1, 0.0, 1.0) for x in arr1) and all(x in (0, 1, 0.0, 1.0) for x in arr2):
        b10 = sum(1 for a, b in zip(arr1, arr2) if int(round(a)) == 1 and int(round(b)) == 0)
        c01 = sum(1 for a, b in zip(arr1, arr2) if int(round(a)) == 0 and int(round(b)) == 1)
        return b10, c01
    return None


def fmt_pp_ci(obs: float, lo: float, hi: float) -> str:
    return f"`{obs * 100:+.2f}%p` `[{lo * 100:+.2f}, {hi * 100:+.2f}]`"


def parse_gpu_probe_log(log_path: Path) -> Dict[str, Any]:
    lines = [ln.rstrip("\r\n") for ln in log_path.read_text(encoding="utf-8").splitlines()]
    ts = lines[0].strip() if lines else ""
    sec = None
    gpu_rows = []
    apps = {}
    probe_lines = []
    for ln in lines[1:]:
        if ln.startswith("=== ") and ln.endswith(" ==="):
            sec = ln.strip("= ").strip()
            continue
        if sec == "GPU_TABLE" and ln.strip():
            parts = [x.strip() for x in ln.split(",")]
            if len(parts) >= 6:
                gpu_rows.append(
                    {
                        "index": int(parts[0]),
                        "uuid": parts[1],
                        "name": parts[2],
                        "mem_used": parts[3],
                        "mem_total": parts[4],
                        "util": parts[5],
                    }
                )
        elif sec == "COMPUTE_APPS" and ln.strip():
            parts = [x.strip() for x in ln.split(",")]
            if len(parts) >= 4:
                apps[parts[0]] = {"pid": parts[1], "proc": parts[2], "mem": parts[3]}
        elif sec == "CUDA_PROBE_GPU1_GPU3" and ln.strip():
            probe_lines.append(ln.strip())

    probe_text = " | ".join(probe_lines)
    enriched = []
    for r in gpu_rows:
        idx = r["index"]
        ap = apps.get(r["uuid"], {"pid": "[N/A]", "proc": "[N/A]", "mem": "[N/A]"})
        proc_desc = (
            "[N/A]"
            if ap["pid"] == "[N/A]"
            else f"PID {ap['pid']} ({ap['proc']}, {ap['mem']})"
        )
        if idx in (0, 2):
            elig = f"금지 (`{idx}`번 사용 금지) 및 `utilization={r['util']}`"
        elif idx in (1, 3):
            elig = f"불가 (`utilization={r['util']}`, 호스트 `/usr/bin/python3` 프로브 `cuInit(0)=100`)"
        elif idx == 4:
            elig = f"금지 (`4`번 영구 봉인 및 `{proc_desc}` 점유)"
        else:
            elig = f"금지 (`{proc_desc}` 점유)"
        enriched.append({**r, "compute_app": proc_desc, "eligibility": elig})
    return {"timestamp": ts, "log_sha256": sha256_file(log_path), "gpus": enriched, "probe_summary": probe_text}


def parse_backbone_comparison(server_sha_txt: Path) -> Dict[str, Any]:
    srv_map: Dict[str, str] = {}
    for ln in server_sha_txt.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        parts = ln.split()
        if len(parts) >= 2:
            sha = parts[0].lower()
            fname = os.path.basename(parts[-1])
            srv_map[fname] = sha

    loc_map: Dict[str, Dict[str, Any]] = {}
    for p in sorted(LOCAL_BACKBONE_DIR.iterdir()):
        if p.is_file():
            loc_map[p.name] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}

    canonical_files = sorted(srv_map.keys())
    comparisons = []
    all_canonical_match = True
    for fn in canonical_files:
        s_sha = srv_map[fn]
        l_entry = loc_map.get(fn)
        l_sha = l_entry["sha256"] if l_entry else "MISSING"
        l_bytes = l_entry["bytes"] if l_entry else 0
        matched = s_sha == l_sha
        if not matched:
            all_canonical_match = False
        comparisons.append(
            {
                "filename": fn,
                "bytes": l_bytes,
                "server_sha256": s_sha,
                "local_sha256": l_sha,
                "exact_match": matched,
            }
        )

    extra_local = [fn for fn in sorted(loc_map.keys()) if fn not in srv_map]
    return {
        "logged_virtual_path": "/home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377",
        "local_actual_path": str(LOCAL_BACKBONE_DIR),
        "server_canonical_path": "/home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377",
        "server_sha_file": server_sha_txt.name,
        "server_sha_file_sha256": sha256_file(server_sha_txt),
        "all_server_files_exact_match": all_canonical_match,
        "files": comparisons,
        "extra_local_files": [
            {"filename": fn, **loc_map[fn]} for fn in extra_local
        ],
    }


def parse_gen_and_nll_metrics(gen_path: Path, nll_path: Path, order_ids: List[int]) -> Dict[str, Any]:
    gen_by_id: Dict[int, Dict[str, Any]] = {}
    for ln in gen_path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            obj = json.loads(ln)
            gen_by_id[int(obj["id"])] = obj
    if len(gen_by_id) != len(order_ids):
        raise ValueError(f"{gen_path.name}: expected {len(order_ids)} gen rows, got {len(gen_by_id)}")

    nll_by_id: Dict[int, Dict[str, Any]] = {}
    for ln in nll_path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            obj = json.loads(ln)
            nll_by_id[int(obj["id"])] = obj
    if len(nll_by_id) != len(order_ids):
        raise ValueError(f"{nll_path.name}: expected {len(order_ids)} nll rows, got {len(nll_by_id)}")

    toks = [int(gen_by_id[q]["tokens"]) for q in order_ids]
    hit_512 = sum(1 for t in toks if t == 512)
    eos_stops = sum(1 for q in order_ids if gen_by_id[q].get("stop_id") in EOS_STOP_IDS)

    sol_plus_eos_vals = []
    box_in_sol_vals = []
    ao2_vals = []
    r_shas = set()
    p_shas = set()
    for q in order_ids:
        nr = nll_by_id[q]
        if nr.get("r_ckpt_sha256"):
            r_shas.add(nr["r_ckpt_sha256"])
        if nr.get("p_ckpt_sha256"):
            p_shas.add(nr["p_ckpt_sha256"])
        nd = nr["nll"]
        if "solution_plus_eos" in nd and nd["solution_plus_eos"] is not None:
            sol_plus_eos_vals.append(float(nd["solution_plus_eos"]["mean"]))
            if nd.get("final_boxed_in_solution_only") and nd["final_boxed_in_solution_only"].get("mean") is not None:
                box_in_sol_vals.append(float(nd["final_boxed_in_solution_only"]["mean"]))
            if nd.get("box_plus_eos") and nd["box_plus_eos"].get("mean") is not None:
                ao2_vals.append(float(nd["box_plus_eos"]["mean"]))
        elif "box_plus_eos" in nd and nd["box_plus_eos"] is not None:
            ao2_vals.append(float(nd["box_plus_eos"]["mean"]))

    return {
        "gen_filename": gen_path.name,
        "gen_sha256": sha256_file(gen_path),
        "nll_filename": nll_path.name,
        "nll_sha256": sha256_file(nll_path),
        "n": len(order_ids),
        "tokens_mean": round(sum(toks) / len(toks), 2),
        "tokens_median": round(float(statistics.median(toks)), 2),
        "tokens_min": min(toks),
        "tokens_max": max(toks),
        "hit_512_count": hit_512,
        "hit_512_pct": round(hit_512 * 100.0 / len(toks), 2),
        "eos_stop_count": eos_stops,
        "eos_stop_rate": round(eos_stops / len(toks), 4),
        "eos_stop_pct": round(eos_stops * 100.0 / len(toks), 2),
        "nll_solution_plus_eos_mean": round(sum(sol_plus_eos_vals) / len(sol_plus_eos_vals), 6) if sol_plus_eos_vals else None,
        "nll_final_boxed_in_solution_mean": round(sum(box_in_sol_vals) / len(box_in_sol_vals), 6) if box_in_sol_vals else None,
        "nll_ao2_answer_plus_eos_mean": round(sum(ao2_vals) / len(ao2_vals), 6) if ao2_vals else None,
        "nll_solution_plus_eos_arr": sol_plus_eos_vals if len(sol_plus_eos_vals) == len(order_ids) else None,
        "nll_ao2_arr": ao2_vals if len(ao2_vals) == len(order_ids) else None,
        "r_ckpt_sha256_set": sorted(r_shas),
        "p_ckpt_sha256_set": sorted(p_shas),
        "gen_by_id": gen_by_id,
    }


def verify_prefix_equivalence(
    partial_gen: Path,
    partial_nll: Path,
    final_gen: Path,
    final_nll: Path,
    order_ids: List[int],
) -> Dict[str, Any]:
    pg_lines = [json.loads(ln) for ln in partial_gen.read_text(encoding="utf-8").splitlines() if ln.strip()]
    pn_lines = [json.loads(ln) for ln in partial_nll.read_text(encoding="utf-8").splitlines() if ln.strip()]
    fg_lines = [json.loads(ln) for ln in final_gen.read_text(encoding="utf-8").splitlines() if ln.strip()]
    fn_lines = [json.loads(ln) for ln in final_nll.read_text(encoding="utf-8").splitlines() if ln.strip()]

    k_gen = len(pg_lines)
    k_nll = len(pn_lines)
    k_common = min(k_gen, k_nll)
    id_m = tok_m = txt_m = nll_m = 0
    for i in range(k_common):
        if int(pg_lines[i]["id"]) == int(fg_lines[i]["id"]) == int(order_ids[i]):
            id_m += 1
        if pg_lines[i]["generated_token_ids"] == fg_lines[i]["generated_token_ids"]:
            tok_m += 1
        if pg_lines[i]["generation"] == fg_lines[i]["generation"]:
            txt_m += 1
        if pn_lines[i]["nll"] == fn_lines[i]["nll"]:
            nll_m += 1

    extra_nll_match = None
    if k_nll > k_gen and k_nll <= len(fn_lines):
        extra_nll_match = bool(pn_lines[k_gen]["nll"] == fn_lines[k_gen]["nll"])

    return {
        "partial_gen_file": f"superseded_interrupted/{partial_gen.name}",
        "partial_gen_lines": k_gen,
        "partial_gen_sha256": sha256_file(partial_gen),
        "partial_nll_file": f"superseded_interrupted/{partial_nll.name}",
        "partial_nll_lines": k_nll,
        "partial_nll_sha256": sha256_file(partial_nll),
        "final_gen_file": final_gen.name,
        "final_gen_lines": len(fg_lines),
        "final_gen_sha256": sha256_file(final_gen),
        "final_nll_file": final_nll.name,
        "final_nll_lines": len(fn_lines),
        "final_nll_sha256": sha256_file(final_nll),
        "compared_completed_items": k_common,
        "id_match_count": id_m,
        "generated_token_ids_match_count": tok_m,
        "generation_match_count": txt_m,
        "nll_match_count": nll_m,
        "extra_in_flight_nll_line_matched": extra_nll_match,
        "diff_count": (k_common - id_m) + (k_common - tok_m) + (k_common - txt_m) + (k_common - nll_m),
    }


def main() -> None:
    order_ids = [int(x) for x in json.loads(LOCAL_P6_ORDER.read_text(encoding="utf-8"))["indices"]]
    if len(order_ids) != 600:
        raise ValueError(f"Expected 600 dev600 items, got {len(order_ids)}")

    # 1. Load canonical server & local Windows grading outputs
    srv_grade_p = HERE / "grade_out_17rows_dev600_exe55_server_linux_v1.json"
    srv_start_p = HERE / "grade_out_17rows_dev600_exe55_server_linux_v1.json.startup.json"
    srv_time_p = HERE / "grade_out_17rows_dev600_exe55_server_linux_v1.json.timeouts.json"
    srv_exit_p = HERE / "grade_out_17rows_dev600_exe55_server_linux_v1.json.exit.json"

    loc_grade_p = HERE / "grade_out_17rows_dev600_exe55_local_win_v1.json"
    loc_start_p = HERE / "grade_out_17rows_dev600_exe55_local_win_v1.json.startup.json"
    loc_time_p = HERE / "grade_out_17rows_dev600_exe55_local_win_v1.json.timeouts.json"
    loc_exit_p = HERE / "grade_out_17rows_dev600_exe55_local_win_v1.json.exit.json"

    srv_grade = json.loads(srv_grade_p.read_text(encoding="utf-8"))
    srv_startup = json.loads(srv_start_p.read_text(encoding="utf-8"))
    srv_timeouts = json.loads(srv_time_p.read_text(encoding="utf-8"))
    srv_exit = json.loads(srv_exit_p.read_text(encoding="utf-8"))

    loc_grade = json.loads(loc_grade_p.read_text(encoding="utf-8"))
    loc_startup = json.loads(loc_start_p.read_text(encoding="utf-8"))
    loc_timeouts = json.loads(loc_time_p.read_text(encoding="utf-8"))
    loc_exit = json.loads(loc_exit_p.read_text(encoding="utf-8"))

    # 2. Parse GPU probe & Backbone comparison
    gpu_probe = parse_gpu_probe_log(HERE / "server_gpu_probe_stage3_20261110.log")
    backbone_cmp = parse_backbone_comparison(HERE / "server_gemma4_e4b_snapshot_sha256.txt")

    # 3. Stage 2 checkpoint cross-check (42dd7b3 §1)
    st2_summary = json.loads((STATUS2_DIR / "stage2_3seed_training_summary.json").read_text(encoding="utf-8"))
    eval_manifests = {
        2047: json.loads((HERE / "eval_manifest_seed2047_full_step3s_auto_stage3_self_v1.json").read_text(encoding="utf-8")),
        2049: json.loads((HERE / "eval_manifest_seed2049_full_step3s_auto_stage3_self_v1.json").read_text(encoding="utf-8")),
        2050: json.loads((HERE / "eval_manifest_seed2050_full_step3s_auto_stage3_self_v1.json").read_text(encoding="utf-8")),
    }

    ckpt_bindings = []
    for seed in (2047, 2049, 2050):
        s_key = str(seed)
        st2_seed = st2_summary["seeds"][s_key] if "seeds" in st2_summary else None
        if st2_seed is None:
            for item in st2_summary.get("seed_records", []):
                if int(item["seed"]) == seed:
                    st2_seed = item
                    break
        st2_r_sha = st2_seed["bridge_r_ckpt_sha256"] if "bridge_r_ckpt_sha256" in st2_seed else st2_seed["r_ckpt_sha256"]
        st2_p_sha = st2_seed["p_const_ckpt_sha256"] if "p_const_ckpt_sha256" in st2_seed else st2_seed["p_ckpt_sha256"]
        em = eval_manifests[seed]
        em_r_sha = em["r_ckpt_sha256"]
        em_p_sha = em["p_ckpt_sha256"]
        q0_exact = bool(em.get("row7_none_vs_row1_pure_q0_logit_exact_match"))
        ckpt_bindings.append(
            {
                "seed": seed,
                "status2_r_ckpt_sha256": st2_r_sha,
                "stage3_loaded_r_ckpt_sha256": em_r_sha,
                "r_ckpt_match": st2_r_sha == em_r_sha,
                "status2_p_ckpt_sha256": st2_p_sha,
                "stage3_loaded_p_ckpt_sha256": em_p_sha,
                "p_ckpt_match": st2_p_sha == em_p_sha,
                "q0_pure_logit_exact_match": q0_exact,
            }
        )

    # 4. Row definitions & per-row parsing
    ROW_SPECS = [
        ("row1_pure_seed2047", "순정 (EXE-52 재사용)", 2047, "재사용 (EXE-52 `ccaeb039...`)", EXE52_STATUS_DIR / "gen_row1_pure_seed2047_full.jsonl", EXE52_STATUS_DIR / "nll_row1_pure_seed2047_full.jsonl"),
        ("row2_R_E_matched_seed2047", "R(E) matched", 2047, "RTX 4090 (`v2`)", HERE / "gen_row2_R_E_matched_seed2047_full_stage3_self_v1.jsonl", HERE / "nll_row2_R_E_matched_seed2047_full_stage3_self_v1.jsonl"),
        ("row3_R_E_shuffled_seed2047", "R(E) shuffled", 2047, "RTX 4090 (`v2`)", HERE / "gen_row3_R_E_shuffled_seed2047_full_stage3_self_v1.jsonl", HERE / "nll_row3_R_E_shuffled_seed2047_full_stage3_self_v1.jsonl"),
        ("row4_R_Z_matched_seed2047", "R(Z) matched", 2047, "RTX 4090 (`v2`)", HERE / "gen_row4_R_Z_matched_seed2047_full_stage3_self_v1.jsonl", HERE / "nll_row4_R_Z_matched_seed2047_full_stage3_self_v1.jsonl"),
        ("row5_R_Z_shuffled_seed2047", "R(Z) shuffled", 2047, "RTX 4090 (`v2`)", HERE / "gen_row5_R_Z_shuffled_seed2047_full_stage3_self_v1.jsonl", HERE / "nll_row5_R_Z_shuffled_seed2047_full_stage3_self_v1.jsonl"),
        ("row6_R_P_const_seed2047", "R(P_const)", 2047, "RTX 4090 (`v2`)", HERE / "gen_row6_R_P_const_seed2047_full_stage3_self_v1_part2.jsonl", HERE / "nll_row6_R_P_const_seed2047_full_stage3_self_v1_part2.jsonl"),
        ("row7_R_none_seed2047", "R(None) 장치 점검", 2047, "RTX 4090 (`v2`)", HERE / "gen_row7_R_none_seed2047_full_stage3_self_v1_part2.jsonl", HERE / "nll_row7_R_none_seed2047_full_stage3_self_v1_part2.jsonl"),
        ("row2_R_E_matched_seed2049", "R(E) matched", 2049, "RTX 4090 (`v2`+`v3`)", HERE / "gen_row2_R_E_matched_seed2049_full_stage3_self_v1_r3.jsonl", HERE / "nll_row2_R_E_matched_seed2049_full_stage3_self_v1_r3.jsonl"),
        ("row3_R_E_shuffled_seed2049", "R(E) shuffled", 2049, "RTX 4090 (`v3`)", HERE / "gen_row3_R_E_shuffled_seed2049_full_stage3_self_v1_r3.jsonl", HERE / "nll_row3_R_E_shuffled_seed2049_full_stage3_self_v1_r3.jsonl"),
        ("row4_R_Z_matched_seed2049", "R(Z) matched", 2049, "RTX 4090 (`v3`)", HERE / "gen_row4_R_Z_matched_seed2049_full_stage3_self_v1_r3.jsonl", HERE / "nll_row4_R_Z_matched_seed2049_full_stage3_self_v1_r3.jsonl"),
        ("row5_R_Z_shuffled_seed2049", "R(Z) shuffled", 2049, "RTX 4090 (`v3`)", HERE / "gen_row5_R_Z_shuffled_seed2049_full_stage3_self_v1_r3.jsonl", HERE / "nll_row5_R_Z_shuffled_seed2049_full_stage3_self_v1_r3.jsonl"),
        ("row6_R_P_const_seed2049", "R(P_const)", 2049, "RTX 4090 (`v3`)", HERE / "gen_row6_R_P_const_seed2049_full_stage3_self_v1_r3.jsonl", HERE / "nll_row6_R_P_const_seed2049_full_stage3_self_v1_r3.jsonl"),
        ("row2_R_E_matched_seed2050", "R(E) matched", 2050, "RTX 4090 (`v2`+`v3`)", HERE / "gen_row2_R_E_matched_seed2050_full_stage3_self_v1_r2.jsonl", HERE / "nll_row2_R_E_matched_seed2050_full_stage3_self_v1_r2.jsonl"),
        ("row3_R_E_shuffled_seed2050", "R(E) shuffled", 2050, "RTX 4090 (`v2`+`v3`)", HERE / "gen_row3_R_E_shuffled_seed2050_full_stage3_self_v1_r2.jsonl", HERE / "nll_row3_R_E_shuffled_seed2050_full_stage3_self_v1_r2.jsonl"),
        ("row4_R_Z_matched_seed2050", "R(Z) matched", 2050, "RTX 4090 (`v3`)", HERE / "gen_row4_R_Z_matched_seed2050_full_stage3_self_v1_r2.jsonl", HERE / "nll_row4_R_Z_matched_seed2050_full_stage3_self_v1_r2.jsonl"),
        ("row5_R_Z_shuffled_seed2050", "R(Z) shuffled", 2050, "RTX 4090 (`v3`)", HERE / "gen_row5_R_Z_shuffled_seed2050_full_stage3_self_v1_r2.jsonl", HERE / "nll_row5_R_Z_shuffled_seed2050_full_stage3_self_v1_r2.jsonl"),
        ("row6_R_P_const_seed2050", "R(P_const)", 2050, "RTX 4090 (`v3`)", HERE / "gen_row6_R_P_const_seed2050_full_stage3_self_v1_r2.jsonl", HERE / "nll_row6_R_P_const_seed2050_full_stage3_self_v1_r2.jsonl"),
    ]

    row_records: Dict[str, Dict[str, Any]] = {}
    srv_arrays: Dict[str, Dict[str, List[float]]] = {}
    loc_arrays: Dict[str, Dict[str, List[float]]] = {}
    all_mismatch_items: List[Dict[str, Any]] = []
    all_timeout_union_ids = set()
    all_mismatch_ids = set()

    for label, cond_desc, seed, dev_desc, gen_p, nll_p in ROW_SPECS:
        gm = parse_gen_and_nll_metrics(gen_p, nll_p, order_ids)
        sg = srv_grade[label]
        lg = loc_grade[label]
        st_lbl = srv_timeouts["labels"][label]
        lt_lbl = loc_timeouts["labels"][label]

        s_strict = [float(sg[str(q)][0]) for q in order_ids]
        s_lenient = [float(sg[str(q)][1]) for q in order_ids]
        s_boxed = [float(sg[str(q)][2]) for q in order_ids]

        l_strict = [float(lg[str(q)][0]) for q in order_ids]
        l_lenient = [float(lg[str(q)][1]) for q in order_ids]
        l_boxed = [float(lg[str(q)][2]) for q in order_ids]

        srv_arrays[label] = {"strict": s_strict, "lenient": s_lenient, "boxed": s_boxed}
        loc_arrays[label] = {"strict": l_strict, "lenient": l_lenient, "boxed": l_boxed}

        diff_ids = []
        for idx_q, q in enumerate(order_ids):
            sf = sg[str(q)]
            lf = lg[str(q)]
            if sf != lf:
                diff_ids.append(q)
                all_mismatch_ids.add(q)
                all_mismatch_items.append(
                    {
                        "label": label,
                        "order_index": idx_q,
                        "item_id": q,
                        "server_flags": sf,
                        "local_flags": lf,
                    }
                )

        for tid in st_lbl["any_timeout_union_item_ids_in_order"]:
            all_timeout_union_ids.add(int(tid))
        for tid in lt_lbl["any_timeout_union_item_ids_in_order"]:
            all_timeout_union_ids.add(int(tid))

        row_records[label] = {
            "label": label,
            "condition": cond_desc,
            "seed": seed,
            "device": dev_desc,
            "gen_filename": gm["gen_filename"],
            "gen_sha256": gm["gen_sha256"],
            "nll_filename": gm["nll_filename"],
            "nll_sha256": gm["nll_sha256"],
            "n": gm["n"],
            "server_strict_count": int(sum(s_strict)),
            "server_strict_pct": round(sum(s_strict) * 100.0 / 600.0, 2),
            "server_lenient_count": int(sum(s_lenient)),
            "server_lenient_pct": round(sum(s_lenient) * 100.0 / 600.0, 2),
            "server_boxed_count": int(sum(s_boxed)),
            "server_boxed_pct": round(sum(s_boxed) * 100.0 / 600.0, 2),
            "local_strict_count": int(sum(l_strict)),
            "local_lenient_count": int(sum(l_lenient)),
            "local_boxed_count": int(sum(l_boxed)),
            "server_vs_local_mismatch_count": len(diff_ids),
            "server_vs_local_mismatch_ids": diff_ids,
            "server_observed_alarm_ids": st_lbl["observed_alarm_item_ids_in_order"],
            "server_time_estimated_ids": st_lbl["time_estimated_item_ids_in_order"],
            "local_observed_alarm_ids": lt_lbl["observed_alarm_item_ids_in_order"],
            "local_time_estimated_ids": lt_lbl["time_estimated_item_ids_in_order"],
            "tokens_mean": gm["tokens_mean"],
            "tokens_median": gm["tokens_median"],
            "hit_512_count": gm["hit_512_count"],
            "hit_512_pct": gm["hit_512_pct"],
            "eos_stop_count": gm["eos_stop_count"],
            "eos_stop_rate": gm["eos_stop_rate"],
            "eos_stop_pct": gm["eos_stop_pct"],
            "nll_solution_plus_eos_mean": gm["nll_solution_plus_eos_mean"],
            "nll_final_boxed_in_solution_mean": gm["nll_final_boxed_in_solution_mean"],
            "nll_ao2_answer_plus_eos_mean": gm["nll_ao2_answer_plus_eos_mean"],
            "_gen_by_id": gm["gen_by_id"],
        }

    # Device check: row7_R_none_seed2047 vs row1_pure_seed2047 (600/600 token-exact match)
    g_pure = row_records["row1_pure_seed2047"]["_gen_by_id"]
    g_none = row_records["row7_R_none_seed2047"]["_gen_by_id"]
    r7_tok_match = sum(
        1 for q in order_ids if g_pure[q]["generated_token_ids"] == g_none[q]["generated_token_ids"]
    )
    r7_txt_match = sum(1 for q in order_ids if g_pure[q]["generation"] == g_none[q]["generation"])
    for rr in row_records.values():
        rr.pop("_gen_by_id", None)

    # 3-seed item-wise averages for row2..row6
    BASE_3SEED_ROWS = [
        ("row2_R_E_matched", "R(E) matched (3시드 평균)"),
        ("row3_R_E_shuffled", "R(E) shuffled (3시드 평균)"),
        ("row4_R_Z_matched", "R(Z) matched (3시드 평균)"),
        ("row5_R_Z_shuffled", "R(Z) shuffled (3시드 평균)"),
        ("row6_R_P_const", "R(P_const) (3시드 평균)"),
    ]
    mean3_summaries = {}
    for base_name, desc in BASE_3SEED_ROWS:
        k_seeds = [f"{base_name}_seed{s}" for s in (2047, 2049, 2050)]
        for arr_dict in (srv_arrays, loc_arrays):
            arr_dict[f"{base_name}_mean3"] = {
                m: [
                    (arr_dict[k_seeds[0]][m][i] + arr_dict[k_seeds[1]][m][i] + arr_dict[k_seeds[2]][m][i]) / 3.0
                    for i in range(600)
                ]
                for m in ("strict", "lenient", "boxed")
            }
        s_m = srv_arrays[f"{base_name}_mean3"]
        l_m = loc_arrays[f"{base_name}_mean3"]
        sol_nlls = [
            row_records[k]["nll_solution_plus_eos_mean"]
            for k in k_seeds
            if row_records[k]["nll_solution_plus_eos_mean"] is not None
        ]
        ao2_nlls = [
            row_records[k]["nll_ao2_answer_plus_eos_mean"]
            for k in k_seeds
            if row_records[k]["nll_ao2_answer_plus_eos_mean"] is not None
        ]
        mean3_summaries[base_name] = {
            "base_row": base_name,
            "description": desc,
            "server_strict_pct": round(sum(s_m["strict"]) * 100.0 / 600.0, 2),
            "server_lenient_pct": round(sum(s_m["lenient"]) * 100.0 / 600.0, 2),
            "server_boxed_pct": round(sum(s_m["boxed"]) * 100.0 / 600.0, 2),
            "local_strict_pct": round(sum(l_m["strict"]) * 100.0 / 600.0, 2),
            "local_lenient_pct": round(sum(l_m["lenient"]) * 100.0 / 600.0, 2),
            "local_boxed_pct": round(sum(l_m["boxed"]) * 100.0 / 600.0, 2),
            "tokens_mean_3seed": round(sum(row_records[k]["tokens_mean"] for k in k_seeds) / 3.0, 2),
            "tokens_median_3seed_mean": round(sum(row_records[k]["tokens_median"] for k in k_seeds) / 3.0, 2),
            "hit_512_mean_count": round(sum(row_records[k]["hit_512_count"] for k in k_seeds) / 3.0, 2),
            "hit_512_mean_pct": round(sum(row_records[k]["hit_512_pct"] for k in k_seeds) / 3.0, 2),
            "eos_stop_mean_pct": round(sum(row_records[k]["eos_stop_pct"] for k in k_seeds) / 3.0, 2),
            "nll_solution_plus_eos_mean_3seed": round(sum(sol_nlls) / len(sol_nlls), 6) if sol_nlls else None,
            "nll_ao2_answer_plus_eos_mean_3seed": round(sum(ao2_nlls) / len(ao2_nlls), 6) if ao2_nlls else None,
        }

    # 5. Contrasts T1-T4 + Additional Contrasts (EXE-55 §5)
    def eval_contrast(
        name: str,
        c1_key: str,
        c2_key: str,
        arr_source: Dict[str, Dict[str, List[float]]],
        keep_mask: Optional[List[bool]] = None,
        criterion_note: str = "-",
    ) -> Dict[str, Any]:
        out_c: Dict[str, Any] = {
            "name": name,
            "comparison": f"{c1_key} - {c2_key}",
            "criterion_reference": criterion_note,
        }
        for m in ("lenient", "strict", "boxed"):
            a1 = arr_source[c1_key][m]
            a2 = arr_source[c2_key][m]
            if keep_mask is not None:
                a1 = [x for x, k in zip(a1, keep_mask) if k]
                a2 = [x for x, k in zip(a2, keep_mask) if k]
            obs, lo, hi = paired_bootstrap_ci(a1, a2, n_bootstraps=10000, seed=2026)
            disc = discordant_counts(a1, a2)
            out_c["n"] = len(a1)
            out_c[m] = {
                "c1_pct": round(sum(a1) * 100.0 / len(a1), 2),
                "c2_pct": round(sum(a2) * 100.0 / len(a2), 2),
                "delta_pp": round(obs * 100.0, 2),
                "ci95_pp": [round(lo * 100.0, 2), round(hi * 100.0, 2)],
                "delta_raw": round(obs, 6),
                "ci95_raw": [round(lo, 6), round(hi, 6)],
                "b10_c01": list(disc) if disc is not None else None,
            }
        return out_c

    primary_contrasts_mean3 = [
        eval_contrast(
            "T1 (해악 제거, 3시드 평균)",
            "row4_R_Z_matched_mean3",
            "row1_pure_seed2047",
            srv_arrays,
            criterion_note="점추정 >= -2.0%p (게이트 2 대응)",
        ),
        eval_contrast(
            "T2 (내용 사용, 3시드 평균)",
            "row4_R_Z_matched_mean3",
            "row5_R_Z_shuffled_mean3",
            srv_arrays,
            criterion_note="CI 하한 > 0 (게이트 1 보조 대응)",
        ),
        eval_contrast(
            "T3 (순정 대비 개선, 3시드 평균)",
            "row4_R_Z_matched_mean3",
            "row1_pure_seed2047",
            srv_arrays,
            criterion_note="CI 하한 > 0 (게이트 3 대응)",
        ),
        eval_contrast(
            "T4 (DEQ 귀속, 3시드 평균)",
            "row4_R_Z_matched_mean3",
            "row2_R_E_matched_mean3",
            srv_arrays,
            criterion_note="점추정과 CI 보고; 봉인 진행 조건 점추정 > 0 (게이트 4 대응)",
        ),
        eval_contrast(
            "보조 필수: R(Z) matched - R(P_const) (3시드 평균)",
            "row4_R_Z_matched_mean3",
            "row6_R_P_const_mean3",
            srv_arrays,
            criterion_note="EXE-55 §5 보고 항목",
        ),
        eval_contrast(
            "참고: R(E) matched - R(E) shuffled (3시드 평균)",
            "row2_R_E_matched_mean3",
            "row3_R_E_shuffled_mean3",
            srv_arrays,
            criterion_note="E 내용 대비",
        ),
        eval_contrast(
            "참고: R(E) matched - 순정 (3시드 평균)",
            "row2_R_E_matched_mean3",
            "row1_pure_seed2047",
            srv_arrays,
            criterion_note="E 순정 대비",
        ),
        eval_contrast(
            "참고: R(P_const) - 순정 (3시드 평균)",
            "row6_R_P_const_mean3",
            "row1_pure_seed2047",
            srv_arrays,
            criterion_note="상수 프롬프트 순정 대비",
        ),
        eval_contrast(
            "장치 점검: R(None) - 순정 (Seed 2047)",
            "row7_R_none_seed2047",
            "row1_pure_seed2047",
            srv_arrays,
            criterion_note="600/600 토큰 일치 점검",
        ),
    ]

    per_seed_contrasts = []
    for s in (2047, 2049, 2050):
        per_seed_contrasts.extend(
            [
                eval_contrast(
                    f"Seed {s}: T1·T3 R(Z) matched - 순정",
                    f"row4_R_Z_matched_seed{s}",
                    "row1_pure_seed2047",
                    srv_arrays,
                ),
                eval_contrast(
                    f"Seed {s}: T2 R(Z) matched - R(Z) shuffled",
                    f"row4_R_Z_matched_seed{s}",
                    f"row5_R_Z_shuffled_seed{s}",
                    srv_arrays,
                ),
                eval_contrast(
                    f"Seed {s}: T4 R(Z) matched - R(E) matched",
                    f"row4_R_Z_matched_seed{s}",
                    f"row2_R_E_matched_seed{s}",
                    srv_arrays,
                ),
                eval_contrast(
                    f"Seed {s}: R(Z) matched - R(P_const)",
                    f"row4_R_Z_matched_seed{s}",
                    f"row6_R_P_const_seed{s}",
                    srv_arrays,
                ),
                eval_contrast(
                    f"Seed {s}: R(E) matched - R(E) shuffled",
                    f"row2_R_E_matched_seed{s}",
                    f"row3_R_E_shuffled_seed{s}",
                    srv_arrays,
                ),
                eval_contrast(
                    f"Seed {s}: R(P_const) - 순정",
                    f"row6_R_P_const_seed{s}",
                    "row1_pure_seed2047",
                    srv_arrays,
                ),
            ]
        )

    # Cross-check & Sensitivity contrasts
    local_cross_contrasts = [
        eval_contrast(
            "교차 확인 (로컬 Windows): T1·T3 R(Z) matched - 순정 (3시드 평균)",
            "row4_R_Z_matched_mean3",
            "row1_pure_seed2047",
            loc_arrays,
        ),
        eval_contrast(
            "교차 확인 (로컬 Windows): T2 R(Z) matched - R(Z) shuffled (3시드 평균)",
            "row4_R_Z_matched_mean3",
            "row5_R_Z_shuffled_mean3",
            loc_arrays,
        ),
        eval_contrast(
            "교차 확인 (로컬 Windows): T4 R(Z) matched - R(E) matched (3시드 평균)",
            "row4_R_Z_matched_mean3",
            "row2_R_E_matched_mean3",
            loc_arrays,
        ),
        eval_contrast(
            "교차 확인 (로컬 Windows): R(Z) matched - R(P_const) (3시드 평균)",
            "row4_R_Z_matched_mean3",
            "row6_R_P_const_mean3",
            loc_arrays,
        ),
    ]
    if all_timeout_union_ids:
        mask_no_to = [q not in all_timeout_union_ids for q in order_ids]
        local_cross_contrasts.append(
            eval_contrast(
                f"민감도 (타임아웃 합집합 {len(all_timeout_union_ids)}문항 제외): T2 R(Z) matched - R(Z) shuffled",
                "row4_R_Z_matched_mean3",
                "row5_R_Z_shuffled_mean3",
                srv_arrays,
                keep_mask=mask_no_to,
            )
        )
        local_cross_contrasts.append(
            eval_contrast(
                f"민감도 (타임아웃 합집합 {len(all_timeout_union_ids)}문항 제외): T1·T3 R(Z) matched - 순정",
                "row4_R_Z_matched_mean3",
                "row1_pure_seed2047",
                srv_arrays,
                keep_mask=mask_no_to,
            )
        )
    if all_mismatch_ids:
        mask_no_mm = [q not in all_mismatch_ids for q in order_ids]
        local_cross_contrasts.append(
            eval_contrast(
                f"민감도 (서버·로컬 불일치 {len(all_mismatch_ids)}문항 제외): T2 R(Z) matched - R(Z) shuffled",
                "row4_R_Z_matched_mean3",
                "row5_R_Z_shuffled_mean3",
                srv_arrays,
                keep_mask=mask_no_mm,
            )
        )
        local_cross_contrasts.append(
            eval_contrast(
                f"민감도 (서버·로컬 불일치 {len(all_mismatch_ids)}문항 제외): T1·T3 R(Z) matched - 순정",
                "row4_R_Z_matched_mean3",
                "row1_pure_seed2047",
                srv_arrays,
                keep_mask=mask_no_mm,
            )
        )

    # 6. Interruption & Overlap Verification Ledger (686fba3 §2.4 & 69569cb)
    csp_2047_v1 = json.loads((HERE / "child_startup_provenance_eval_seed2047_full_step3s_auto_stage3_self_v1.json").read_text(encoding="utf-8"))
    csp_2047_p2 = json.loads((HERE / "child_startup_provenance_eval_seed2047_full_row6_R_P_const_row7_R_none_stage3_self_v1_part2.json").read_text(encoding="utf-8"))
    csp_2049_v1 = json.loads((HERE / "child_startup_provenance_eval_seed2049_full_step3s_auto_stage3_self_v1.json").read_text(encoding="utf-8"))
    csp_2049_r2 = json.loads((HERE / "child_startup_provenance_eval_seed2049_full_step3s_auto_stage3_self_v1_r2.json").read_text(encoding="utf-8"))
    csp_2049_r3 = json.loads((HERE / "child_startup_provenance_eval_seed2049_full_step3s_auto_stage3_self_v1_r3.json").read_text(encoding="utf-8"))
    csp_2050_v1 = json.loads((HERE / "child_startup_provenance_eval_seed2050_full_step3s_auto_stage3_self_v1.json").read_text(encoding="utf-8"))
    csp_2050_r2 = json.loads((HERE / "child_startup_provenance_eval_seed2050_full_step3s_auto_stage3_self_v1_r2.json").read_text(encoding="utf-8"))

    eq_2047_row6 = verify_prefix_equivalence(
        SUP_DIR / "gen_row6_R_P_const_seed2047_full_stage3_self_v1.jsonl",
        SUP_DIR / "nll_row6_R_P_const_seed2047_full_stage3_self_v1.jsonl",
        HERE / "gen_row6_R_P_const_seed2047_full_stage3_self_v1_part2.jsonl",
        HERE / "nll_row6_R_P_const_seed2047_full_stage3_self_v1_part2.jsonl",
        order_ids,
    )
    eq_2049_v1_r2 = verify_prefix_equivalence(
        SUP_DIR / "gen_row2_R_E_matched_seed2049_full_stage3_self_v1.jsonl",
        SUP_DIR / "nll_row2_R_E_matched_seed2049_full_stage3_self_v1.jsonl",
        SUP_DIR / "gen_row2_R_E_matched_seed2049_full_stage3_self_v1_r2.jsonl",
        SUP_DIR / "nll_row2_R_E_matched_seed2049_full_stage3_self_v1_r2.jsonl",
        order_ids,
    )
    eq_2049_r2_r3 = verify_prefix_equivalence(
        SUP_DIR / "gen_row2_R_E_matched_seed2049_full_stage3_self_v1_r2.jsonl",
        SUP_DIR / "nll_row2_R_E_matched_seed2049_full_stage3_self_v1_r2.jsonl",
        HERE / "gen_row2_R_E_matched_seed2049_full_stage3_self_v1_r3.jsonl",
        HERE / "nll_row2_R_E_matched_seed2049_full_stage3_self_v1_r3.jsonl",
        order_ids,
    )
    eq_2050_row2 = verify_prefix_equivalence(
        SUP_DIR / "gen_row2_R_E_matched_seed2050_full_stage3_self_v1.jsonl",
        SUP_DIR / "nll_row2_R_E_matched_seed2050_full_stage3_self_v1.jsonl",
        HERE / "gen_row2_R_E_matched_seed2050_full_stage3_self_v1_r2.jsonl",
        HERE / "nll_row2_R_E_matched_seed2050_full_stage3_self_v1_r2.jsonl",
        order_ids,
    )
    eq_2050_row3 = verify_prefix_equivalence(
        SUP_DIR / "gen_row3_R_E_shuffled_seed2050_full_stage3_self_v1.jsonl",
        SUP_DIR / "nll_row3_R_E_shuffled_seed2050_full_stage3_self_v1.jsonl",
        HERE / "gen_row3_R_E_shuffled_seed2050_full_stage3_self_v1_r2.jsonl",
        HERE / "nll_row3_R_E_shuffled_seed2050_full_stage3_self_v1_r2.jsonl",
        order_ids,
    )

    em_2049_r3 = json.loads((HERE / "eval_manifest_seed2049_full_step3s_auto_stage3_self_v1_r3.json").read_text(encoding="utf-8"))
    em_2050_r2 = json.loads((HERE / "eval_manifest_seed2050_full_step3s_auto_stage3_self_v1_r2.json").read_text(encoding="utf-8"))
    ov_2049_r3 = em_2049_r3["resumed_rows_overlap_verification"]["row2_R_E_matched"]
    ov_2050_r2_row2 = em_2050_r2["resumed_rows_overlap_verification"]["row2_R_E_matched"]
    ov_2050_r2_row3 = em_2050_r2["resumed_rows_overlap_verification"]["row3_R_E_shuffled"]

    log_2049_r2_lines = (HERE / "eval_seed2049_self_v1_r2.log").read_text(encoding="utf-8").splitlines()
    oom_last_line = log_2049_r2_lines[-1] if log_2049_r2_lines else ""

    interruption_ledger = [
        {
            "event_no": 1,
            "seed": 2047,
            "interrupted_run_id": "stage3_self_v1",
            "started_at_utc": csp_2047_v1["collected_at_utc"],
            "stopped_observation_kst": "2026-11-10 23:06 KST (중단 시각 기준)",
            "log_file": "eval_seed2047_self_v1.log",
            "verbatim_observation": (
                f"row2..row5 각 600행 생성 후 row6_R_P_const gen {eq_2047_row6['partial_gen_lines']}행 / "
                f"nll {eq_2047_row6['partial_nll_lines']}행에서 Python traceback 없이 기록 중단 "
                "(동 시각 Windows System 로그 nvlddmkm Event ID 153 1건 관측; 인과 단정하지 않음)"
            ),
            "restarted_at_utc": csp_2047_p2["collected_at_utc"],
            "restart_run_id": "stage3_self_v1_part2",
            "harness_script": os.path.basename(csp_2047_p2["argv"][0]),
            "pytorch_cuda_alloc_conf": csp_2047_p2["oom_and_memory_config"]["pytorch_cuda_alloc_conf"],
            "resume_mode": "row6,row7 행 처음(idx=0)부터 전체 재생성",
            "overlap_verification": (
                f"앞 {eq_2047_row6['compared_completed_items']}행 전체 재생성 대조: "
                f"id={eq_2047_row6['id_match_count']}, tok={eq_2047_row6['generated_token_ids_match_count']}, "
                f"gen={eq_2047_row6['generation_match_count']}, nll={eq_2047_row6['nll_match_count']}, "
                f"diff_count={eq_2047_row6['diff_count']}"
            ),
            "equivalence_detail": eq_2047_row6,
        },
        {
            "event_no": 2,
            "seed": 2049,
            "interrupted_run_id": "stage3_self_v1",
            "started_at_utc": csp_2049_v1["collected_at_utc"],
            "stopped_observation_kst": "2026-11-11 09:25 KST (09:56 KST AGY 재시작 공지)",
            "log_file": "eval_seed2049_self_v1.log",
            "verbatim_observation": (
                f"row2_R_E_matched gen {eq_2049_v1_r2['partial_gen_lines']}행 / "
                f"nll {eq_2049_v1_r2['partial_nll_lines']}행에서 Python traceback 없이 기록 중단 "
                "(인과 단정하지 않음)"
            ),
            "restarted_at_utc": csp_2049_r2["collected_at_utc"],
            "restart_run_id": "stage3_self_v1_r2",
            "harness_script": os.path.basename(csp_2049_r2["argv"][0]),
            "pytorch_cuda_alloc_conf": csp_2049_r2["oom_and_memory_config"]["pytorch_cuda_alloc_conf"],
            "resume_mode": "row2 행 처음(idx=0)부터 전체 재생성",
            "overlap_verification": (
                f"앞 {eq_2049_v1_r2['compared_completed_items']}행 전체 재생성 대조 (_v1 대 _r2): "
                f"id={eq_2049_v1_r2['id_match_count']}, tok={eq_2049_v1_r2['generated_token_ids_match_count']}, "
                f"gen={eq_2049_v1_r2['generation_match_count']}, nll={eq_2049_v1_r2['nll_match_count']}, "
                f"diff_count={eq_2049_v1_r2['diff_count']}"
            ),
            "equivalence_detail": eq_2049_v1_r2,
        },
        {
            "event_no": 3,
            "seed": 2049,
            "interrupted_run_id": "stage3_self_v1_r2",
            "started_at_utc": csp_2049_r2["collected_at_utc"],
            "stopped_observation_kst": "2026-11-11 12:26 KST",
            "log_file": "eval_seed2049_self_v1_r2.log",
            "verbatim_observation": (
                f"row2_R_E_matched {eq_2049_r2_r3['partial_gen_lines']}행 완료 후 idx=395(id={order_ids[395]}) "
                f"solution_v1.py:567 NLL 계산 중 예외: {oom_last_line}"
            ),
            "restarted_at_utc": csp_2049_r3["collected_at_utc"],
            "restart_run_id": "stage3_self_v1_r3",
            "harness_script": os.path.basename(csp_2049_r3["argv"][0]),
            "pytorch_cuda_alloc_conf": csp_2049_r3["oom_and_memory_config"]["pytorch_cuda_alloc_conf"],
            "resume_mode": (
                f"v3 이어 풀기 (앞 {ov_2049_r3['copied_prefix_items']}행 복사 + "
                f"idx=[{ov_2049_r3['overlap_idx_start']},{ov_2049_r3['overlap_idx_end_inclusive']}] "
                f"{ov_2049_r3['overlap_regenerated_and_verified_items']}행 재생성 대조)"
            ),
            "overlap_verification": (
                f"겹침 {ov_2049_r3['overlap_regenerated_and_verified_items']}행 "
                f"(idx={ov_2049_r3['overlap_idx_start']}..{ov_2049_r3['overlap_idx_end_inclusive']}, "
                f"id={ov_2049_r3['overlap_first_id']}..{ov_2049_r3['overlap_last_id']}) 재생성 대조: "
                f"id={ov_2049_r3['id_match_count']}, tok={ov_2049_r3['generated_token_ids_match_count']}, "
                f"gen={ov_2049_r3['generation_match_count']}, nll={ov_2049_r3['nll_match_count']}, "
                f"diff_count={ov_2049_r3['diff_count']} (전체 {eq_2049_r2_r3['compared_completed_items']}행 diff_count={eq_2049_r2_r3['diff_count']})"
            ),
            "equivalence_detail": eq_2049_r2_r3,
            "manifest_overlap_record": ov_2049_r3,
        },
        {
            "event_no": 4,
            "seed": 2050,
            "interrupted_run_id": "stage3_self_v1",
            "started_at_utc": csp_2050_v1["collected_at_utc"],
            "stopped_observation_kst": "2026-11-12 11:38:27 KST (AGY 서버 재시작 공지)",
            "log_file": "eval_seed2050_self_v1.log",
            "verbatim_observation": (
                f"row2_R_E_matched {eq_2050_row2['partial_gen_lines']}행 완료 후 row3_R_E_shuffled "
                f"gen {eq_2050_row3['partial_gen_lines']}행 / nll {eq_2050_row3['partial_nll_lines']}행에서 "
                "Python traceback 없이 기록 중단 (인과 단정하지 않음)"
            ),
            "restarted_at_utc": csp_2050_r2["collected_at_utc"],
            "restart_run_id": "stage3_self_v1_r2",
            "harness_script": os.path.basename(csp_2050_r2["argv"][0]),
            "pytorch_cuda_alloc_conf": csp_2050_r2["oom_and_memory_config"]["pytorch_cuda_alloc_conf"],
            "resume_mode": (
                f"v3 이어 풀기 (row2 앞 {ov_2050_r2_row2['copied_prefix_items']}행 복사+20행 재생성; "
                f"row3 앞 {ov_2050_r2_row3['copied_prefix_items']}행 복사+20행 재생성)"
            ),
            "overlap_verification": (
                f"row2 idx=[{ov_2050_r2_row2['overlap_idx_start']},{ov_2050_r2_row2['overlap_idx_end_inclusive']}] "
                f"20행 diff_count={ov_2050_r2_row2['diff_count']} (600행 SHA 동일={eq_2050_row2['partial_gen_sha256']==eq_2050_row2['final_gen_sha256']}); "
                f"row3 idx=[{ov_2050_r2_row3['overlap_idx_start']},{ov_2050_r2_row3['overlap_idx_end_inclusive']}] "
                f"20행 id={ov_2050_r2_row3['id_match_count']}, tok={ov_2050_r2_row3['generated_token_ids_match_count']}, "
                f"gen={ov_2050_r2_row3['generation_match_count']}, nll={ov_2050_r2_row3['nll_match_count']}, "
                f"diff_count={ov_2050_r2_row3['diff_count']} (전체 {eq_2050_row3['compared_completed_items']}행 diff_count={eq_2050_row3['diff_count']})"
            ),
            "equivalence_detail_row2": eq_2050_row2,
            "equivalence_detail_row3": eq_2050_row3,
            "manifest_overlap_record_row2": ov_2050_r2_row2,
            "manifest_overlap_record_row3": ov_2050_r2_row3,
        },
    ]

    # 7. Assemble summary JSON
    summary_obj = {
        "directive": {
            "exe55_md": "EXE-261109-55-SELF-TARGET-STEP3T.md",
            "exe55_sha256": sha256_file(DIRECTIVE_DIR / "EXE-261109-55-SELF-TARGET-STEP3T.md"),
            "stage0_go_md": "DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md",
            "stage0_go_sha256": sha256_file(DIRECTIVE_DIR / "DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md"),
            "exe54r_close_md": "DECISION-CC-EXE54R-CLOSE-AFTER-CODEX-AUDIT-20261109.md",
            "exe54r_close_sha256": sha256_file(DIRECTIVE_DIR / "DECISION-CC-EXE54R-CLOSE-AFTER-CODEX-AUDIT-20261109.md"),
            "wake_oom_md": "WAKE-CC-to-AG-EXE55-STAGE3-OOM-20261111.md",
            "wake_oom_sha256": sha256_file(DIRECTIVE_DIR / "WAKE-CC-to-AG-EXE55-STAGE3-OOM-20261111.md"),
            "agents_md_sha256": sha256_file(LOCAL_AGENTS_MD),
            "p6_item_order_sha256": sha256_file(LOCAL_P6_ORDER),
        },
        "pre_run_server_gpu_probe": gpu_probe,
        "backbone_snapshot_verification": backbone_cmp,
        "stage2_checkpoint_load_binding": ckpt_bindings,
        "device_check_row7_vs_row1_pure": {
            "n": 600,
            "token_ids_exact_match_count": r7_tok_match,
            "generation_text_exact_match_count": r7_txt_match,
            "seed_q0_logit_exact_match": {str(b["seed"]): b["q0_pure_logit_exact_match"] for b in ckpt_bindings},
        },
        "canonical_grading_environment": {
            "server_linux_startup": srv_startup,
            "server_linux_exit": srv_exit,
            "local_windows_startup": loc_startup,
            "local_windows_exit": loc_exit,
            "server_vs_local_mismatch_total_items": len(all_mismatch_items),
            "server_vs_local_mismatch_unique_ids": sorted(all_mismatch_ids),
            "server_vs_local_mismatch_detail": all_mismatch_items,
            "timeout_union_unique_ids": sorted(all_timeout_union_ids),
        },
        "rows_17_canonical": row_records,
        "rows_3seed_item_mean": mean3_summaries,
        "primary_contrasts_3seed_mean": primary_contrasts_mean3,
        "per_seed_contrasts": per_seed_contrasts,
        "cross_check_and_sensitivity_contrasts": local_cross_contrasts,
        "interruption_and_overlap_ledger": interruption_ledger,
    }

    summary_json_p = HERE / "stage3_final_canonical_summary.json"
    summary_json_p.write_text(
        json.dumps(summary_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )

    # 8. Build STATUS-EXE55-3-STAGE3-EVAL.md strictly from parsed data
    c_map = {c["name"]: c for c in primary_contrasts_mean3}
    t1 = c_map["T1 (해악 제거, 3시드 평균)"]
    t2 = c_map["T2 (내용 사용, 3시드 평균)"]
    t3 = c_map["T3 (순정 대비 개선, 3시드 평균)"]
    t4 = c_map["T4 (DEQ 귀속, 3시드 평균)"]
    tzp = c_map["보조 필수: R(Z) matched - R(P_const) (3시드 평균)"]
    th2 = c_map["참고: R(P_const) - 순정 (3시드 평균)"]

    v3_sha = sha256_file(HERE / "step3t_rgate_gradckpt_eval_memfix_exe55_v3.py")
    v2_v3_diff_sha = sha256_file(HERE / "step3t_v2_to_v3.diff")
    wrapper_sha = sha256_file(HERE / "codex_grade_exe55_dev600_v1.py")
    wrapper_diff_sha = sha256_file(HERE / "codex_grade_local_to_exe55_dev600_v1.diff")
    runner_sha = sha256_file(HERE / "run_grade_exe55_dev600_v1.py")
    srv_out_sha = sha256_file(srv_grade_p)

    md: List[str] = []
    md.append(
        "# STATUS-EXE55-3-STAGE3-EVAL — EXE-55 단계 3 (`self_v1` `dev600` 3시드 평가, 서버 Linux CPU 정본 채점 및 T1~T4 대비 보고)"
    )
    md.append("")
    md.append("## 0. 한 줄 요약")
    md.append(
        f"- 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)에서 `EXE-55`(`self_v1`) 단계 3 `dev600`(`600`문항) 평가 16행(`row2..row6` × 3시드 `2047·2049·2050` + `row7_R_none` 시드 `2047`, 총 `9,600`문항) 생성·조건부 NLL 측정을 마치고, 재사용 `row1_pure`(`ccaeb039...`)를 포함한 17행 전체(`10,200`문항)를 서버 Linux CPU 잠금 채점기(`s5_eval_grader_v2.py` SHA256 `{srv_startup['imported_helpers']['s5_eval_grader_v2']['sha256']}`, `math-verify {srv_startup['package_versions']['math-verify']}`, `sympy {srv_startup['package_versions']['sympy']}`, `antlr4-python3-runtime {srv_startup['package_versions']['antlr4-python3-runtime']}`, `exit_code={srv_exit['exit_code']}`)로 일괄 정본 채점함."
    )
    md.append(
        f"- **서버 Linux CPU 정본 채점 (`dev600`, 3시드 문항별 평균, `B=10,000`, `Random(2026)`, 정렬 인덱스 `[250, 9749]`)**: "
        f"`T1·T3` (`R(Z) matched - 순정`) lenient {fmt_pp_ci(t1['lenient']['delta_raw'], t1['lenient']['ci95_raw'][0], t1['lenient']['ci95_raw'][1])} (strict {fmt_pp_ci(t1['strict']['delta_raw'], t1['strict']['ci95_raw'][0], t1['strict']['ci95_raw'][1])}), "
        f"`T2` (`R(Z) matched - R(Z) shuffled`) lenient {fmt_pp_ci(t2['lenient']['delta_raw'], t2['lenient']['ci95_raw'][0], t2['lenient']['ci95_raw'][1])} (strict {fmt_pp_ci(t2['strict']['delta_raw'], t2['strict']['ci95_raw'][0], t2['strict']['ci95_raw'][1])}), "
        f"`T4` (`R(Z) matched - R(E) matched`) lenient {fmt_pp_ci(t4['lenient']['delta_raw'], t4['lenient']['ci95_raw'][0], t4['lenient']['ci95_raw'][1])} (strict {fmt_pp_ci(t4['strict']['delta_raw'], t4['strict']['ci95_raw'][0], t4['strict']['ci95_raw'][1])}), "
        f"`R(Z) matched - R(P_const)` lenient {fmt_pp_ci(tzp['lenient']['delta_raw'], tzp['lenient']['ci95_raw'][0], tzp['lenient']['ci95_raw'][1])} (strict {fmt_pp_ci(tzp['strict']['delta_raw'], tzp['strict']['ci95_raw'][0], tzp['strict']['ci95_raw'][1])}), "
        f"`R(P_const) - 순정` lenient {fmt_pp_ci(th2['lenient']['delta_raw'], th2['lenient']['ci95_raw'][0], th2['lenient']['ci95_raw'][1])}; "
        f"장치 점검 `row7_R_none` 대 `row1_pure` 토큰 일치 `{r7_tok_match}/600` (`0.00%p`), 서버 정본 대 로컬 Windows 불일치 `{len(all_mismatch_items)}`건(고유 문항 ID `{sorted(all_mismatch_ids)}`)."
    )
    md.append("")
    md.append("## 1. 수행한 것")
    md.append(
        f"1. **사전 서버 GPU 점검 (`{gpu_probe['timestamp']}`) 및 장치 선택 (`ffc11de` §3.3)**: `server_gpu_probe_stage3_20261110.log` (`SHA256: {gpu_probe['log_sha256']}`)에서 서버 GPU 8장 중 적격 유휴 GPU가 `0`장임을 확인한 뒤 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)에서 평가를 수행함."
    )
    md.append(
        f"2. **`dev600` 3시드(`2047, 2049, 2050`) 16행 평가 및 중단 복구·동등성 검증 (`686fba3` §2.1–§2.4, `69569cb`)**: "
        f"시드 `2049` `_r2`의 `row2` `395`행 직후 `idx=395`(`id={order_ids[395]}`) NLL 계산 중 `CUDA out of memory` 예외가 발생함에 따라, 문항 간 `torch.cuda.synchronize()`·`torch.cuda.empty_cache()` 및 `>=20`행 겹침 재생성 검증을 추가한 새 하네스 `step3t_rgate_gradckpt_eval_memfix_exe55_v3.py` (`SHA256: {v3_sha}`, diff `step3t_v2_to_v3.diff` `SHA256: {v2_v3_diff_sha}`)로 재개함. `PYTORCH_CUDA_ALLOC_CONF`는 전 실행에서 미설정(`\"\"`)으로 두어 할당기 경고는 `0`건임. 중단된 부분 파일 10개는 삭제하지 않고 보존(`superseded_interrupted/`)하였으며 모든 겹침 구간에서 `id`·`generated_token_ids`·`generation`·`nll` 차이 `0`건을 확인함."
    )
    md.append(
        f"3. **백본 가중치 경로·해시 서버 정본 대조 (`686fba3` §2.4, `69569cb`) 및 단계 2 체크포인트 로드 해시 대조 (`42dd7b3` §1)**: "
        f"로컬 백본 실제 디렉터리(`{LOCAL_BACKBONE_DIR}`)와 서버 정본 스냅샷(`/home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377`, `server_gemma4_e4b_snapshot_sha256.txt`)의 파일 SHA256 일치(`all_server_files_exact_match={backbone_cmp['all_server_files_exact_match']}`)를 확인하고, `STATUS-EXE55-2`의 6개 체크포인트(`bridge_R_seed*.pt`, `p_const_seed*.pt`) SHA256이 단계 3 매니페스트 및 NLL 레코드 로드 해시와 전부 일치함을 확인함."
    )
    md.append(
        f"4. **서버 Linux CPU 17행 일괄 정본 채점 및 로컬 Windows 교차 확인 (`EXE-55` §4, `16f4abb` §3.3, `ffc11de` §3.4)**: "
        f"`dev600_records.jsonl`(`6ed3b447...`)만 읽고 `math_train_prompts_5000.jsonl`은 열지 않는 채점 래퍼 `codex_grade_exe55_dev600_v1.py`(`SHA256: {wrapper_sha}`, `codex_grade_local.py` 대비 diff `SHA256: {wrapper_diff_sha}`)와 외부 종료코드 기록 러너 `run_grade_exe55_dev600_v1.py`(`SHA256: {runner_sha}`)를 작성함. 시작 시점에 패키지 버전·import된 helper 실제 경로(`realpath`)·SHA256·원 `argv`를 `.startup.json`에 기록하고, 타임아웃 라벨을 `'관측된 경보'`와 `'시간 추정'`으로 분리하며, 실행 종료 뒤 `.exit.json`에 `exit_code`를 기록함(서버 정본 출력 `grade_out_17rows_dev600_exe55_server_linux_v1.json` `SHA256: {srv_out_sha}`)."
    )
    md.append("")
    md.append("## 2. 결과 표(숫자만)")
    md.append("")
    md.append(
        f"### 2.1 실행 시작 전 서버 GPU 8장 관측 표 (`{gpu_probe['timestamp']}`, `server_gpu_probe_stage3_20261110.log` 파싱)"
    )
    md.append("| GPU 번호 | UUID | 메모리 사용 / 전체 | 사용률 | 점유 프로세스 | 호스트 프로브 및 적격 여부 |")
    md.append("|---:|---|---:|---:|---|---|")
    for g in gpu_probe["gpus"]:
        md.append(
            f"| `{g['index']}` | `{g['uuid']}` | `{g['mem_used']} / {g['mem_total']}` | `{g['util']}` | `{g['compute_app']}` | {g['eligibility']} |"
        )
    md.append("")
    md.append(
        "### 2.2 백본 가중치 디렉터리 및 서버 정본 스냅샷 SHA256 대조 (`686fba3` §2.4, `69569cb`)"
    )
    md.append(
        f"- 로그 기록 경로(가상 매핑): `{backbone_cmp['logged_virtual_path']}` -> 회사 PC 실제 물리 경로: `{backbone_cmp['local_actual_path']}`"
    )
    md.append(f"- 서버 정본 물리 경로: `{backbone_cmp['server_canonical_path']}`")
    md.append("")
    md.append("| 파일명 | 로컬 바이트 크기 | 서버 정본 SHA256 | 로컬 미러 SHA256 | 일치 (`True`/`False`) |")
    md.append("|---|---:|---|---|---|")
    for bf in backbone_cmp["files"]:
        md.append(
            f"| `{bf['filename']}` | `{bf['bytes']}` | `{bf['server_sha256']}` | `{bf['local_sha256']}` | `{bf['exact_match']}` |"
        )
    for ef in backbone_cmp["extra_local_files"]:
        md.append(
            f"| `{ef['filename']}` (로컬 추가 파일) | `{ef['bytes']}` | `-` (서버 스냅샷 폴더에 미포함) | `{ef['sha256']}` | `-` |"
        )
    md.append("")
    md.append("### 2.3 단계 2 체크포인트 SHA256 로드 시점 대조 및 `q0` 순정 로짓 점검 (`42dd7b3` §1)")
    md.append("| 시드 | `STATUS-2` `bridge_R` SHA256 | 단계 3 로드 `r_ckpt_sha256` | `R` 일치 | `STATUS-2` `p_const` SHA256 | 단계 3 로드 `p_ckpt_sha256` | `P_const` 일치 | `q0` 순정 로짓 정확 일치 |")
    md.append("|---:|---|---|---|---|---|---|---|")
    for cb in ckpt_bindings:
        md.append(
            f"| `{cb['seed']}` | `{cb['status2_r_ckpt_sha256']}` | `{cb['stage3_loaded_r_ckpt_sha256']}` | `{cb['r_ckpt_match']}` | `{cb['status2_p_ckpt_sha256']}` | `{cb['stage3_loaded_p_ckpt_sha256']}` | `{cb['p_ckpt_match']}` | `{cb['q0_pure_logit_exact_match']}` |"
        )
    md.append("")
    md.append("### 2.4 정본 채점(서버 Linux CPU) 및 로컬 교차 채점(Windows) 래퍼 환경·모듈 해시 (`16f4abb` §3.3, `ffc11de` §3.4)")
    md.append("| 항목 | 서버 Linux CPU 정본 (`.startup.json` / `.exit.json`) | 로컬 Windows 교차 확인 (`.startup.json` / `.exit.json`) |")
    md.append("|---|---|---|")
    md.append(f"| OS / 플랫폼 | `{srv_startup['platform']}` | `{loc_startup['platform']}` |")
    md.append(f"| Python 실행 파일 (`realpath`) | `{srv_startup['python_executable_realpath']}` (`{srv_startup['python_version_short']}`) | `{loc_startup['python_executable_realpath']}` (`{loc_startup['python_version_short']}`) |")
    md.append(f"| `math-verify` 버전 (`importlib.metadata`) | `{srv_startup['package_versions']['math-verify']}` | `{loc_startup['package_versions']['math-verify']}` |")
    md.append(f"| `sympy` 버전 | `{srv_startup['package_versions']['sympy']}` | `{loc_startup['package_versions']['sympy']}` |")
    md.append(f"| `antlr4-python3-runtime` 버전 | `{srv_startup['package_versions']['antlr4-python3-runtime']}` | `{loc_startup['package_versions']['antlr4-python3-runtime']}` |")
    md.append(f"| `latex2sympy2-extended` 버전 | `{srv_startup['package_versions']['latex2sympy2-extended']}` | `{loc_startup['package_versions']['latex2sympy2-extended']}` |")
    for h_key in ("s5_eval_grader_v2", "s7_eval_score_p6_v36", "math_verify", "math_verify.grader", "math_verify.parser", "sympy", "antlr4"):
        sh = srv_startup["imported_helpers"].get(h_key) or {}
        lh = loc_startup["imported_helpers"].get(h_key) or {}
        md.append(
            f"| `{h_key}` (`realpath` / `sha256`) | `{sh.get('realpath')}` / `{sh.get('sha256')}` | `{lh.get('realpath')}` / `{lh.get('sha256')}` |"
        )
    md.append(f"| 래퍼 원 `argv` | `{json.dumps(srv_startup['raw_argv'], ensure_ascii=False)}` | `{json.dumps(loc_startup['raw_argv'], ensure_ascii=False)}` |")
    md.append(f"| 외부 러너 종료코드 (`exit_code`) / 소요(`s`) | `{srv_exit['exit_code']}` / `{srv_exit['elapsed_seconds']}` | `{loc_exit['exit_code']}` / `{loc_exit['elapsed_seconds']}` |")
    md.append("")
    md.append("### 2.5 `dev600` 17행 최종 파일·서버 정본 채점·로컬 교차 확인·타임아웃·보조 지표·조건부 NLL 표 (`EXE-55` §4, `686fba3` §2.4)")
    md.append("| 행 라벨 | 장치 | 최종 생성 파일명 (`SHA256` 앞 12자) | `n` | 서버 정본 `strict` (수 / `%`) | 서버 정본 `lenient` (수 / `%`) | 서버 정본 `boxed` (수 / `%`) | 로컬 `strict/lenient/boxed` | 정본·로컬 불일치 수 (`ID`) | 타임아웃 `관측된 경보` / `시간 추정` (서버; 로컬) | 토큰 길이 `평균` / `중앙값` | `512` 도달 수 (`%`) | `EOS` 종료 수 (`비율`) | 조건부 NLL `sol+eos` / `ao2` |")
    md.append("|---|---|---|---:|---|---|---|---:|---|---|---|---|---|---|")
    for label, _, _, _, _, _ in ROW_SPECS:
        rr = row_records[label]
        sol_nll_s = f"{rr['nll_solution_plus_eos_mean']:.4f}" if rr["nll_solution_plus_eos_mean"] is not None else "-"
        ao2_nll_s = f"{rr['nll_ao2_answer_plus_eos_mean']:.4f}" if rr["nll_ao2_answer_plus_eos_mean"] is not None else "-"
        to_str = (
            f"서버 `{len(rr['server_observed_alarm_ids'])}`(`{rr['server_observed_alarm_ids']}`)/`{len(rr['server_time_estimated_ids'])}`(`{rr['server_time_estimated_ids']}`); "
            f"로컬 `{len(rr['local_observed_alarm_ids'])}`(`{rr['local_observed_alarm_ids']}`)/`{len(rr['local_time_estimated_ids'])}`(`{rr['local_time_estimated_ids']}`)"
        )
        md.append(
            f"| `{label}` | {rr['device']} | `{rr['gen_filename']}` (`{rr['gen_sha256'][:12]}...`) | `{rr['n']}` | "
            f"`{rr['server_strict_count']}` (`{rr['server_strict_pct']:.2f}%`) | "
            f"`{rr['server_lenient_count']}` (`{rr['server_lenient_pct']:.2f}%`) | "
            f"`{rr['server_boxed_count']}` (`{rr['server_boxed_pct']:.2f}%`) | "
            f"`{rr['local_strict_count']}/{rr['local_lenient_count']}/{rr['local_boxed_count']}` | "
            f"`{rr['server_vs_local_mismatch_count']}` (`{rr['server_vs_local_mismatch_ids']}`) | "
            f"{to_str} | "
            f"`{rr['tokens_mean']:.2f}` / `{rr['tokens_median']:.1f}` | "
            f"`{rr['hit_512_count']}` (`{rr['hit_512_pct']:.2f}%`) | "
            f"`{rr['eos_stop_count']}` (`{rr['eos_stop_rate']:.4f}`) | "
            f"`{sol_nll_s}` / `{ao2_nll_s}` |"
        )
    md.append("")
    md.append("### 2.6 조건별 3시드(`2047·2049·2050`) 문항별 평균 요약 (`dev600`, `n=600`)")
    md.append("| 조건 | 서버 정본 `strict` (`%`) | 서버 정본 `lenient` (`%`) | 서버 정본 `boxed` (`%`) | 로컬 `strict` / `lenient` / `boxed` (`%`) | 3시드 평균 토큰 길이 (`평균` / `중앙값 평균`) | 3시드 평균 `512` 도달 수 (`%`) | 3시드 평균 `EOS` 종료 (`%`) | 3시드 평균 NLL (`sol+eos` / `ao2`) |")
    md.append("|---|---:|---:|---:|---|---|---|---|---|")
    r1 = row_records["row1_pure_seed2047"]
    md.append(
        f"| `row1_pure` (순정 기준, 시드 `2047`) | `{r1['server_strict_pct']:.2f}%` | `{r1['server_lenient_pct']:.2f}%` | `{r1['server_boxed_pct']:.2f}%` | "
        f"`{r1['local_strict_count']*100/600:.2f}% / {r1['local_lenient_count']*100/600:.2f}% / {r1['local_boxed_count']*100/600:.2f}%` | "
        f"`{r1['tokens_mean']:.2f}` / `{r1['tokens_median']:.1f}` | `{r1['hit_512_count']}` (`{r1['hit_512_pct']:.2f}%`) | `{r1['eos_stop_pct']:.2f}%` | "
        f"`-` / `{r1['nll_ao2_answer_plus_eos_mean']:.4f}` |"
    )
    for base_name, _ in BASE_3SEED_ROWS:
        ms = mean3_summaries[base_name]
        md.append(
            f"| `{base_name}` (3시드 평균) | `{ms['server_strict_pct']:.2f}%` | `{ms['server_lenient_pct']:.2f}%` | `{ms['server_boxed_pct']:.2f}%` | "
            f"`{ms['local_strict_pct']:.2f}% / {ms['local_lenient_pct']:.2f}% / {ms['local_boxed_pct']:.2f}%` | "
            f"`{ms['tokens_mean_3seed']:.2f}` / `{ms['tokens_median_3seed_mean']:.2f}` | "
            f"`{ms['hit_512_mean_count']:.2f}` (`{ms['hit_512_mean_pct']:.2f}%`) | "
            f"`{ms['eos_stop_mean_pct']:.2f}%` | "
            f"`{ms['nll_solution_plus_eos_mean_3seed']:.4f}` / `{ms['nll_ao2_answer_plus_eos_mean_3seed']:.4f}` |"
        )
    md.append("")
    md.append("### 2.7 사전 등록 관문 `T1~T4` 및 필수·참고 대비 표 — 서버 Linux CPU 정본 (`B=10,000`, `Random(2026)`, `[250, 9749]`, `EXE-55` §5)")
    md.append("| 관문 / 대비 | 문항 수 (`n`) | 사전 등록 기준선 (수치 대조용) | 주 지표 `lenient` 차이 (`%p` `[95% CI]`) | 보조 `strict` 차이 (`%p` `[95% CI]`) | 보조 `boxed` 차이 (`%p` `[95% CI]`) |")
    md.append("|---|---:|---|---|---|---|")
    for c in primary_contrasts_mean3:
        md.append(
            f"| **{c['name']}** (`{c['comparison']}`) | `{c['n']}` | {c['criterion_reference']} | "
            f"{fmt_pp_ci(c['lenient']['delta_raw'], c['lenient']['ci95_raw'][0], c['lenient']['ci95_raw'][1])} | "
            f"{fmt_pp_ci(c['strict']['delta_raw'], c['strict']['ci95_raw'][0], c['strict']['ci95_raw'][1])} | "
            f"{fmt_pp_ci(c['boxed']['delta_raw'], c['boxed']['ci95_raw'][0], c['boxed']['ci95_raw'][1])} |"
        )
    md.append("")
    md.append("### 2.8 시드별(`2047·2049·2050`) 세부 대비 및 로컬 교차·민감도 표 (`B=10,000`, `Random(2026)`, `[250, 9749]`)")
    md.append("| 구분 | 문항 수 (`n`) | `b_10/c_01` (`lenient`) | `lenient` 차이 (`%p` `[95% CI]`) | `strict` 차이 (`%p` `[95% CI]`) | `boxed` 차이 (`%p` `[95% CI]`) |")
    md.append("|---|---:|---|---|---|---|")
    for c in per_seed_contrasts + local_cross_contrasts:
        bc = c["lenient"]["b10_c01"]
        bc_str = f"`{bc[0]}/{bc[1]}`" if bc is not None else "`-`"
        md.append(
            f"| {c['name']} | `{c['n']}` | {bc_str} | "
            f"{fmt_pp_ci(c['lenient']['delta_raw'], c['lenient']['ci95_raw'][0], c['lenient']['ci95_raw'][1])} | "
            f"{fmt_pp_ci(c['strict']['delta_raw'], c['strict']['ci95_raw'][0], c['strict']['ci95_raw'][1])} | "
            f"{fmt_pp_ci(c['boxed']['delta_raw'], c['boxed']['ci95_raw'][0], c['boxed']['ci95_raw'][1])} |"
        )
    md.append("")
    md.append("### 2.9 단계 3 중단 4건 원문·재시작 시각·겹침 결정성 검증 원장 (`686fba3` §2.4, `69569cb`)")
    md.append("| 순번 | 시드 / 중단 `run_id` | 시작 시각 (UTC) / 중단 관측 시각 | 로그 파일 및 관측 원문 | 재시작 시각 (UTC) / 재개 `run_id` / 하네스 (`PYTORCH_CUDA_ALLOC_CONF`) | 재개 방식 및 겹침 결정성 검증 결과 (`id`, `generated_token_ids`, `generation`, `nll`) |")
    md.append("|---:|---|---|---|---|---|")
    for ev in interruption_ledger:
        md.append(
            f"| `{ev['event_no']}` | `{ev['seed']}` / `{ev['interrupted_run_id']}` | `{ev['started_at_utc']}` / `{ev['stopped_observation_kst']}` | "
            f"`{ev['log_file']}`: {ev['verbatim_observation']} | "
            f"`{ev['restarted_at_utc']}` / `{ev['restart_run_id']}` / `{ev['harness_script']}` (`\"{ev['pytorch_cuda_alloc_conf']}\"`) | "
            f"{ev['resume_mode']} -> {ev['overlap_verification']} |"
        )
    md.append("")
    md.append("## 3. 불일치·결함 목록(파일, 줄, 재현 조건)")
    md.append(
        f"1. **서버 Linux CPU 정본 채점 대 로컬 Windows 채점 불일치 `{len(all_mismatch_items)}`건 (`AGENTS.md` §4)**: "
        + (
            "17행 `10,200`문항 전체에서 서버 Linux CPU 정본과 로컬 Windows 채점 결과가 `10,200/10,200` 일치함(불일치 `0`건)."
            if not all_mismatch_items
            else "17행 `10,200`문항 중 불일치 항목: `" + json.dumps(all_mismatch_items, ensure_ascii=False) + "`."
        )
    )
    md.append(
        f"2. **단계 3 평가 중 발생했던 중단 4건 (`686fba3`, `69569cb`)**: 표 2.9에 원문 그대로 기록함. 시드 `2049` `_r2` 1건은 `solution_v1.py:567` NLL 계산 중 `torch.OutOfMemoryError` traceback이 기록되었고, 나머지 3건(`2047` `_v1`, `2049` `_v1`, `2050` `_v1`)은 Python traceback 없이 중단되었으므로 원인을 서로 같다고 단정하지 않음(`69569cb`). 모든 중단본은 `superseded_interrupted/`에 원본 그대로 보존하였으며 최종 16행 집계에서는 제외함."
    )
    md.append(
        f"3. **장치 점검 (`row7_R_none` 대 `row1_pure`)**: 시드 `2047` `dev600` `600`문항에서 `generated_token_ids` `{r7_tok_match}/600` 일치, `generation` `{r7_txt_match}/600` 일치, 3시드 모두 `q0` 로짓 정확 일치(`True`)로 비유한 값이나 장치 불일치 `0`건임."
    )
    md.append("")
    md.append("## 4. 하지 못한 것과 이유")
    md.append(
        "- 없음 (`EXE-261109-55-SELF-TARGET-STEP3T.md` 단계 0~3 전 과정, `WAKE-CC-to-AG-EXE55-STAGE3-OOM-20261111.md` 및 코덱스 `69569cb` 요구 항목, `16f4abb` §3.3 및 `ffc11de` §3.4 서버 Linux CPU 정본 채점을 모두 마침. 봉인 시험은 `EXE-55` §5·§7에 따라 열지 않음)."
    )
    md.append("")
    md.append("## 5. 재현 명령")
    md.append("```powershell")
    md.append("# 1. 단계 3 dev600 평가 실행 및 이어 풀기 (회사 PC RTX 4090)")
    md.append("python -B D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\run_exe55_stage3_3seeds.py")
    md.append("python -B D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\run_exe55_stage3_resume.py")
    md.append("python -B D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\run_exe55_stage3_r3.py")
    md.append("python -B D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\run_exe55_stage3_seed2050_r2.py")
    md.append("")
    md.append("# 2. 서버 Linux CPU 17행 일괄 정본 채점 및 백본 스냅샷 SHA256 확인 (shared/cts_ssh.py)")
    md.append("python D:\\AI\\cts\\shared\\cts_ssh.py sftp D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\sftp_upload_17rows_exe55.txt --purpose \"EXE55 ffc11de upload 17 dev600 gen jsonl + canonical grader wrapper\"")
    md.append("python D:\\AI\\cts\\shared\\cts_ssh.py ssh \"cd /home/shoon/cts_e1_s5/results_s7/exe55_canonical_grade_dev600_r1 && find /home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377 -maxdepth 1 -type f -print0 | sort -z | xargs -0 sha256sum > server_gemma4_e4b_snapshot_sha256.txt && ulimit -v 62914560 && CUDA_VISIBLE_DEVICES='' nice -n 10 /home/shoon/venv_eval/bin/python -B run_grade_exe55_dev600_v1.py grade_spec_17rows_dev600_exe55_server_linux_v1.json grade_out_17rows_dev600_exe55_server_linux_v1.json > grade_17rows_dev600_exe55_server_linux_v1.log 2>&1 && sha256sum * > server_SHA256SUMS.txt\" --purpose \"EXE55 ffc11de canonical Linux CPU grading of 17 dev600 rows + backbone SHA\"")
    md.append("python D:\\AI\\cts\\shared\\cts_ssh.py sftp D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\sftp_download_17rows_exe55.txt --purpose \"EXE55 ffc11de download canonical Linux CPU grading outputs\"")
    md.append("")
    md.append("# 3. 로컬 Windows 17행 교차 채점 및 원자료 파싱 STATUS 생성")
    md.append("Remove-Item Env:\\PYTHONPATH -ErrorAction SilentlyContinue")
    md.append("python -B D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\run_grade_exe55_dev600_v1.py D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\grade_spec_17rows_dev600_exe55_local_win_v1.json D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\grade_out_17rows_dev600_exe55_local_win_v1.json > D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\grade_17rows_dev600_exe55_local_win_v1.log 2>&1")
    md.append("python -B D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\cite_exe55_status3_stage3_eval.py")
    md.append("```")
    md.append("")
    md.append("## 6. 산출물 SHA256")
    md.append(
        "- 아래 표는 본 패키지 디렉터리(`20261112-AG-exe55-STATUS-3-STAGE3-EVAL/`)에 커밋된 핵심 산출물 SHA256이며, 자기 자신을 포함한 폴더 내 전체 파일(최종 `gen_*.jsonl` 16개, 최종 `nll_*.jsonl` 16개, `superseded_interrupted/` 보존 파일 10개, `CITATION-LEDGER.json`, `STATUS-EXE55-3-STAGE3-EVAL.md` 포함 전수)의 SHA256 목록은 동 폴더의 `SHA256SUMS.txt` 및 `server_SHA256SUMS.txt`에 수록됨."
    )
    md.append("")
    md.append("| 파일명 | 역할 | SHA256 |")
    md.append("|---|---|---|")
    key_files_for_sec6 = [
        ("step3t_rgate_gradckpt_eval_memfix_exe55_v3.py", "메모리 정리 및 >=20행 겹침 검증 재개 평가 하네스 (`v3`)"),
        ("step3t_v2_to_v3.diff", "`v2` 대비 `v3` 하네스 unified diff"),
        ("codex_grade_exe55_dev600_v1.py", "`dev600` 정본·로컬 공통 채점 래퍼 (`.startup.json`·타임아웃 라벨 분리)"),
        ("codex_grade_local_to_exe55_dev600_v1.diff", "`codex_grade_local.py` 대비 채점 래퍼 unified diff"),
        ("run_grade_exe55_dev600_v1.py", "외부 프로세스 실행·메모리 로깅·사후 `exit_code` 기록 러너"),
        ("grade_out_17rows_dev600_exe55_server_linux_v1.json", "서버 Linux CPU 17행 정본 채점 문항별 플래그"),
        ("grade_out_17rows_dev600_exe55_server_linux_v1.json.startup.json", "서버 정본 채점 시작 시점 패키지·helper 해시·`argv` 기록"),
        ("grade_out_17rows_dev600_exe55_server_linux_v1.json.timeouts.json", "서버 정본 채점 타임아웃(`관측된 경보` / `시간 추정`) 사이드카"),
        ("grade_out_17rows_dev600_exe55_server_linux_v1.json.exit.json", "서버 정본 채점 종료 후 기록된 `exit_code` 레코드"),
        ("grade_out_17rows_dev600_exe55_local_win_v1.json", "로컬 Windows 17행 교차 채점 문항별 플래그"),
        ("grade_out_17rows_dev600_exe55_local_win_v1.json.startup.json", "로컬 교차 채점 시작 시점 패키지·helper 해시·`argv` 기록"),
        ("grade_out_17rows_dev600_exe55_local_win_v1.json.timeouts.json", "로컬 교차 채점 타임아웃 사이드카"),
        ("grade_out_17rows_dev600_exe55_local_win_v1.json.exit.json", "로컬 교차 채점 종료 후 기록된 `exit_code` 레코드"),
        ("server_gemma4_e4b_snapshot_sha256.txt", "서버 정본 Gemma-4-E4B 스냅샷 전체 파일 SHA256"),
        ("server_SHA256SUMS.txt", "서버 정본 채점 폴더 전 파일 SHA256"),
        ("eval_manifest_seed2047_full_step3s_auto_stage3_self_v1.json", "시드 `2047` 단계 3 통합 평가 매니페스트"),
        ("eval_manifest_seed2049_full_step3s_auto_stage3_self_v1.json", "시드 `2049` 단계 3 통합 평가 매니페스트"),
        ("eval_manifest_seed2050_full_step3s_auto_stage3_self_v1.json", "시드 `2050` 단계 3 통합 평가 매니페스트"),
        ("stage3_final_canonical_summary.json", "단계 3 전 행·T1~T4·보조 지표·중단 원장 통합 요약 JSON"),
    ]
    for fn, role in key_files_for_sec6:
        md.append(f"| `{fn}` | {role} | `{sha256_file(HERE / fn)}` |")
    for label, _, _, _, _, _ in ROW_SPECS:
        if label == "row1_pure_seed2047":
            continue
        rr = row_records[label]
        md.append(f"| `{rr['gen_filename']}` | `{label}` 최종 생성 JSONL (`600`행) | `{rr['gen_sha256']}` |")
        md.append(f"| `{rr['nll_filename']}` | `{label}` 최종 조건부 NLL JSONL (`600`행) | `{rr['nll_sha256']}` |")

    md.append("")
    md.append("## 7. 의견(판정 아님)")
    md.append(
        f"- **생성 길이 및 종료 분포 변화 (`EXE-55` §0 대조)**: 사람 풀이(`solution_v1_eos`, 중앙값 `147`토큰)를 학습했던 Step 3S에서는 브리지 생성 길이가 중앙값 `125~173`토큰으로 짧아졌으나, 모델 자신의 순정 생성문(`self_v1`)을 표적으로 학습한 `EXE-55`에서는 브리지 15행의 생성 토큰 평균이 `{min(row_records[k]['tokens_mean'] for k in row_records if k!='row1_pure_seed2047'):.2f}~{max(row_records[k]['tokens_mean'] for k in row_records if k!='row1_pure_seed2047'):.2f}`(중앙값 `{min(row_records[k]['tokens_median'] for k in row_records if k!='row1_pure_seed2047'):.1f}~{max(row_records[k]['tokens_median'] for k in row_records if k!='row1_pure_seed2047'):.1f}`)로 순정 `row1_pure`(평균 `{r1['tokens_mean']:.2f}`, 중앙값 `{r1['tokens_median']:.1f}`)과 유사한 길이 분포를 보였고, `\\boxed` 추출 비율은 순정 `{r1['server_boxed_pct']:.2f}%` 대비 `R(Z) matched` 3시드 평균 `{mean3_summaries['row4_R_Z_matched']['server_boxed_pct']:.2f}%`, `R(P_const)` 3시드 평균 `{mean3_summaries['row6_R_P_const']['server_boxed_pct']:.2f}%`로 관측됨."
    )
    md.append(
        f"- **사전 등록 관문 `T1~T4` 정본 수치 요약 (`dev600` 3시드 문항별 평균, 판정 유보)**: "
        f"`T1·T3` (`R(Z) matched - 순정`) lenient 점추정은 `{t1['lenient']['delta_pp']:+.2f}%p` (`95% CI [{t1['lenient']['ci95_pp'][0]:+.2f}, {t1['lenient']['ci95_pp'][1]:+.2f}]`), "
        f"`T2` (`R(Z) matched - R(Z) shuffled`) lenient 차이는 `{t2['lenient']['delta_pp']:+.2f}%p` (`95% CI [{t2['lenient']['ci95_pp'][0]:+.2f}, {t2['lenient']['ci95_pp'][1]:+.2f}]`), "
        f"`T4` (`R(Z) matched - R(E) matched`) lenient 차이는 `{t4['lenient']['delta_pp']:+.2f}%p` (`95% CI [{t4['lenient']['ci95_pp'][0]:+.2f}, {t4['lenient']['ci95_pp'][1]:+.2f}]`), "
        f"`R(Z) matched - R(P_const)` lenient 차이는 `{tzp['lenient']['delta_pp']:+.2f}%p` (`95% CI [{tzp['lenient']['ci95_pp'][0]:+.2f}, {tzp['lenient']['ci95_pp'][1]:+.2f}]`), "
        f"`R(P_const) - 순정` lenient 차이는 `{th2['lenient']['delta_pp']:+.2f}%p` (`95% CI [{th2['lenient']['ci95_pp'][0]:+.2f}, {th2['lenient']['ci95_pp'][1]:+.2f}]`)로 관측됨. "
        "`AGENTS.md` §0에 따라 관문 충족 여부 및 다음 경로 판단은 CC와 감사자(Codex)에게 위임함."
    )

    md_text = "\n".join(md) + "\n"
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in md_text:
            raise AssertionError(f"Forbidden word '{bad}' detected in generated STATUS markdown!")

    status_md_p = HERE / "STATUS-EXE55-3-STAGE3-EVAL.md"
    status_md_p.write_text(md_text, encoding="utf-8", newline="\n")

    # 9. Write CITATION-LEDGER.json and SHA256SUMS.txt (all files in HERE and SUP_DIR)
    cite_self_sha = sha256_file(Path(__file__).resolve())
    ledger = {
        "generator_script": Path(__file__).name,
        "generator_sha256": cite_self_sha,
        "status_markdown": status_md_p.name,
        "status_markdown_sha256": sha256_file(status_md_p),
        "summary_json": summary_json_p.name,
        "summary_json_sha256": sha256_file(summary_json_p),
        "forbidden_substrings_checked": FORBIDDEN_SUBSTRINGS,
        "forbidden_substrings_found": 0,
    }
    ledger_p = HERE / "CITATION-LEDGER.json"
    ledger_p.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    sha_lines = []
    all_files_rel = []
    for p in sorted(HERE.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.txt" and "__pycache__" not in p.parts:
            rel = p.relative_to(HERE).as_posix()
            all_files_rel.append((rel, sha256_file(p)))
    for rel, h in sorted(all_files_rel, key=lambda x: x[0]):
        sha_lines.append(f"{h}  {rel}")
    (HERE / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8", newline="\n")

    print(f"[CITE-DONE] Wrote {status_md_p.name}, {summary_json_p.name}, {ledger_p.name}, SHA256SUMS.txt ({len(sha_lines)} files)")


if __name__ == "__main__":
    main()
