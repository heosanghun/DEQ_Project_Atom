#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate status13_h1_6rows_4090_manifest.json, STATUS-EXE54R-13-STAGE-C-H1-6ROWS-4090.md,
CITATION-LEDGER.json, and SHA256SUMS.txt for EXE-54R Stage C H1 6 rows (Seeds 2047, 2049, 2050,
row4_R_Z_matched and row5_R_Z_shuffled on F 1,200 items, local RTX 4090) per CC directives:
- EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md (ce4dfad7...)
- DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md (350577d)
- DECISION-CC-EXE54R-CANONICAL-GRADING-20261106.md (8b960d6)
- DECISION-CC-EXE54R-DEV25-RECONCILE-882061b-fd6d441-20261107.md (49b7e40)
- DECISION-CC-EXE54R-E-FP32-AFTER-DIAG-20261107.md (357810d)
- DECISION-CC-EXE54R-H1-RELAUNCH-NO-SITECUSTOMIZE-20261107.md (9f9d95e)
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import random
from typing import Any

KST = timezone(timedelta(hours=9))

FORBIDDEN_SUBSTRINGS = (
    "통과",
    "PASS",
    "성공",
    "달성",
    "완료",
    "완벽",
    "비열등성",
    "PerLayerCrossAttention",
)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


_BOOT_INDICES_CACHE: dict[tuple[int, int, int], list[list[int]]] = {}


def _get_boot_indices(n: int, n_boot: int, seed: int) -> list[list[int]]:
    key = (n, n_boot, int(seed))
    if key not in _BOOT_INDICES_CACHE:
        rng = random.Random(int(seed))
        _BOOT_INDICES_CACHE[key] = [[rng.randrange(n) for _ in range(n)] for _ in range(n_boot)]
    return _BOOT_INDICES_CACHE[key]


def paired_bootstrap(diffs: list[float], n_boot: int = 10000, seed: int = 2026) -> dict[str, Any]:
    n = len(diffs)
    if n == 0:
        raise ValueError("Empty diffs")
    mean_val = sum(diffs) / float(n)
    inv_n = 1.0 / float(n)
    boot_indices = _get_boot_indices(n, n_boot, int(seed))
    boot_means = [sum(diffs[idx] for idx in row_idxs) * inv_n for row_idxs in boot_indices]
    boot_means.sort()
    ci_lo = boot_means[250]
    ci_hi = boot_means[9749]
    return {
        "n": n,
        "n_boot": n_boot,
        "seed": seed,
        "sorted_indices": [250, 9749],
        "mean": round(mean_val, 6),
        "mean_pct_points": round(mean_val * 100.0, 2),
        "ci95": [round(ci_lo, 6), round(ci_hi, 6)],
        "ci95_pct_points": [round(ci_lo * 100.0, 2), round(ci_hi * 100.0, 2)],
        "ci95_lower_gt_0_int": int(ci_lo > 0.0),
    }


def verify_gen_jsonl_contract(gen_p: Path, f_ids: list[int], is_shuffled: bool) -> dict[str, Any]:
    lines = [json.loads(line) for line in gen_p.read_text(encoding="utf-8").splitlines() if line.strip()]
    n = len(lines)
    if n != len(f_ids):
        raise ValueError(f"{gen_p.name}: len={n} != {len(f_ids)}")
    id_order_matches = sum(1 for i, r in enumerate(lines) if int(r["id"]) == int(f_ids[i]))
    expected_latents = [f_ids[(i + 1) % n] for i in range(n)] if is_shuffled else list(f_ids)
    latent_id_matches = sum(1 for i, r in enumerate(lines) if int(r["latent_id"]) == int(expected_latents[i]))
    self_matches = sum(1 for r in lines if int(r["id"]) == int(r["latent_id"]))
    tok_lens = [int(r["tokens"]) for r in lines]
    len512_count = sum(1 for t in tok_lens if t == 512)
    eos_stopped_count = sum(
        1
        for r in lines
        if (r.get("stop_id") is not None)
        or (len(r["generated_token_ids"]) > 0 and r["generated_token_ids"][-1] in (1, 106))
    )
    return {
        "n_items": n,
        "id_order_matches_f_ids": id_order_matches,
        "expected_latent_id_matches": latent_id_matches,
        "self_latent_matches": self_matches,
        "len512_count": len512_count,
        "eos_stopped_count": eos_stopped_count,
        "non_eos_count": n - eos_stopped_count,
    }


class CitationBuilder:
    def __init__(self, manifest_path: Path, manifest_data: dict[str, Any]) -> None:
        self.manifest_path = manifest_path
        self.manifest_sha256 = sha256_file(manifest_path)
        self.data = manifest_data
        self.entries: list[dict[str, Any]] = []

    def cite(self, json_pointer: str, fmt: str | None = None) -> str:
        parts = [p.replace("~1", "/").replace("~0", "~") for p in json_pointer.strip("/").split("/") if p]
        cur: Any = self.data
        for p in parts:
            if isinstance(cur, list):
                cur = cur[int(p)]
            else:
                cur = cur[p]
        rendered = fmt.format(cur) if fmt else str(cur)
        self.entries.append(
            {
                "index": len(self.entries) + 1,
                "source_file": self.manifest_path.name,
                "source_sha256": self.manifest_sha256,
                "json_pointer": json_pointer,
                "raw_value": cur,
                "rendered": rendered,
            }
        )
        return rendered


def main() -> None:
    here = Path(__file__).resolve().parent
    inbox_root = here.parent
    s1_dir = inbox_root / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    s8b_dir = inbox_root / "20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION"
    s9_dir = inbox_root / "20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200"
    s10_dir = inbox_root / "20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200"
    s11_dir = inbox_root / "20261107-AG-exe54r-STATUS-11-STAGE-B-4090-DEV25"
    s11b_dir = inbox_root / "20261107-AG-exe54r-STATUS-11B-STAGE-B-4090-DEV25-FP32-V2"
    s11c_dir = inbox_root / "20261107-AG-exe54r-STATUS-11C-STAGE-B-4090-DEV25-E-FP32-V3R3"
    s12_dir = inbox_root / "20261107-AG-exe54r-STATUS-12-STAGE-B-4090-F1200-ENCF-ZSTARF"

    f_ids_path = s1_dir / "F_ids.json"
    f_ids = [int(x) for x in json.loads(f_ids_path.read_text(encoding="utf-8"))]
    f_ids_sha = sha256_file(f_ids_path)

    s12_man_p = s12_dir / "status12_f1200_encf_zstarf_4090_bf16_manifest.json"
    s12_man = json.loads(s12_man_p.read_text(encoding="utf-8"))

    s11_man = json.loads((s11_dir / "status11_dev25_4090_bf16_manifest.json").read_text(encoding="utf-8"))
    s11b_man = json.loads((s11b_dir / "dev25_v2_fp32_comparison_summary.json").read_text(encoding="utf-8"))
    s11c_man = json.loads((s11c_dir / "dev25_v3r3_e_v2_z_comparison_summary.json").read_text(encoding="utf-8"))

    # Preserved r1 failure record (9f9d95e §2.2)
    r1_prov_p = here / "process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json"
    r1_log_p = here / "eval_seed2047_armb_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.log"
    r1_prov = json.loads(r1_prov_p.read_text(encoding="utf-8"))

    # Load 3 seeds' manifests, provenances, startup sidecars, and generation JSONLs
    rows_tag = "row4_R_Z_matched_row5_R_Z_shuffled"
    run_id = "f1200_exe54r_r2"
    seeds_info: dict[str, Any] = {}
    total_eval_elapsed = 0.0

    for seed in (2047, 2049, 2050):
        em_p = here / f"eval_manifest_seed{seed}_full_{rows_tag}_{run_id}.json"
        ep_p = here / f"process_provenance_eval_seed{seed}_full_{rows_tag}_{run_id}.json"
        sc_p = here / f"child_startup_provenance_eval_seed{seed}_full_{rows_tag}_{run_id}.json"
        el_p = here / f"eval_seed{seed}_armb_full_{rows_tag}_{run_id}.log"
        gm_p = here / f"gen_row4_R_Z_matched_seed{seed}_full_{run_id}.jsonl"
        gs_p = here / f"gen_row5_R_Z_shuffled_seed{seed}_full_{run_id}.jsonl"

        em = json.loads(em_p.read_text(encoding="utf-8"))
        ep = json.loads(ep_p.read_text(encoding="utf-8"))
        sc = json.loads(sc_p.read_text(encoding="utf-8"))

        vm = verify_gen_jsonl_contract(gm_p, f_ids, is_shuffled=False)
        vs = verify_gen_jsonl_contract(gs_p, f_ids, is_shuffled=True)

        total_eval_elapsed += float(ep["elapsed_seconds"])
        seeds_info[str(seed)] = {
            "seed": seed,
            "returncode": int(ep["returncode"]),
            "elapsed_seconds": float(ep["elapsed_seconds"]),
            "start_time_utc": ep["start_time_utc"],
            "end_time_utc": ep["end_time_utc"],
            "child_pid": int(ep["child_pid"]),
            "sitecustomize_loaded_int": int(bool(em["sitecustomize_loaded"])),
            "usercustomize_loaded_int": int(bool(em["usercustomize_loaded"])),
            "startup_sitecustomize_loaded_int": int(bool(sc["sitecustomize_loaded"])),
            "startup_usercustomize_loaded_int": int(bool(sc["usercustomize_loaded"])),
            "pythonpath_env": em["site_status"]["pythonpath_env"],
            "r_ckpt_sha256": em["r_ckpt_sha256"],
            "p_ckpt_sha256": em["p_ckpt_sha256"],
            "train_manifest_sha256": em["train_manifest_sha256"],
            "gemma_params_sha256": em["gemma_params_sha256"],
            "enc_latents_sha256": em["custom_eval_pre_binding"]["enc_latents_sha256"],
            "zstar_latents_sha256": em["custom_eval_pre_binding"]["zstar_latents_sha256"],
            "zstar_z_src_matches_enc_latents_all_1200_int": int(
                bool(em["custom_eval_pre_binding"]["zstar_z_src_matches_enc_latents_all_1200"])
            ),
            "donor_self_matches": int(em["custom_eval_pre_binding"]["donor_self_matches"]),
            "eval_manifest_file": em_p.name,
            "eval_manifest_sha256": sha256_file(em_p),
            "process_provenance_file": ep_p.name,
            "process_provenance_sha256": sha256_file(ep_p),
            "startup_sidecar_file": sc_p.name,
            "startup_sidecar_sha256": sha256_file(sc_p),
            "eval_log_file": el_p.name,
            "eval_log_sha256": sha256_file(el_p),
            "row4_R_Z_matched": {
                "gen_file": gm_p.name,
                "gen_sha256": sha256_file(gm_p),
                "gen_bytes": gm_p.stat().st_size,
                "n_items": int(em["rows"]["row4_R_Z_matched"]["n_items"]),
                "id_order_matches_f_ids": vm["id_order_matches_f_ids"],
                "matched_latent_id_matches": vm["expected_latent_id_matches"],
                "tokens_mean": float(em["rows"]["row4_R_Z_matched"]["tokens_mean"]),
                "tokens_median": int(em["rows"]["row4_R_Z_matched"]["tokens_median"]),
                "tokens_max": int(em["rows"]["row4_R_Z_matched"]["tokens_max"]),
                "len512_count": vm["len512_count"],
                "eos_stopped_count": vm["eos_stopped_count"],
                "non_eos_count": vm["non_eos_count"],
                "eos_stop_rate": float(em["rows"]["row4_R_Z_matched"]["eos_stop_rate"]),
            },
            "row5_R_Z_shuffled": {
                "gen_file": gs_p.name,
                "gen_sha256": sha256_file(gs_p),
                "gen_bytes": gs_p.stat().st_size,
                "n_items": int(em["rows"]["row5_R_Z_shuffled"]["n_items"]),
                "id_order_matches_f_ids": vs["id_order_matches_f_ids"],
                "donor_shift1_matches": vs["expected_latent_id_matches"],
                "self_latent_matches": vs["self_latent_matches"],
                "tokens_mean": float(em["rows"]["row5_R_Z_shuffled"]["tokens_mean"]),
                "tokens_median": int(em["rows"]["row5_R_Z_shuffled"]["tokens_median"]),
                "tokens_max": int(em["rows"]["row5_R_Z_shuffled"]["tokens_max"]),
                "len512_count": vs["len512_count"],
                "eos_stopped_count": vs["eos_stopped_count"],
                "non_eos_count": vs["non_eos_count"],
                "eos_stop_rate": float(em["rows"]["row5_R_Z_shuffled"]["eos_stop_rate"]),
            },
        }

    # Load local v3_r1 grading outputs
    grade_out_p = here / f"grade_out_h1_6rows_{run_id}_v3_r1.json"
    grade_to_p = here / f"grade_out_h1_6rows_{run_id}_v3_r1.json.timeouts.json"
    grade_prov_p = here / f"grade_provenance_h1_6rows_{run_id}_v3_r1.json"
    grade_spec_p = here / f"grade_spec_h1_6rows_{run_id}_v3_r1.json"
    grade_log_p = here / f"grade_h1_6rows_{run_id}_v3_r1.log"

    grade_out = json.loads(grade_out_p.read_text(encoding="utf-8"))
    grade_to = json.loads(grade_to_p.read_text(encoding="utf-8"))
    grade_prov = json.loads(grade_prov_p.read_text(encoding="utf-8"))

    rows_grading: dict[str, Any] = {}
    union_timeout_ids_set: set[int] = set()
    timeout_events_flat: list[dict[str, Any]] = []

    for seed in (2047, 2049, 2050):
        for rname in ("row4_R_Z_matched", "row5_R_Z_shuffled"):
            lbl = f"{rname}_seed{seed}"
            to_entry = grade_to["labels"][lbl]
            full_sum = to_entry["full_1200_summary"]
            excl_sum = to_entry["excluding_row_timeouts_summary"]
            n_tot = int(full_sum["n"])
            n_non_to = int(excl_sum["n_non_timeout"])
            for tid in to_entry["timeout_item_ids_sorted"]:
                union_timeout_ids_set.add(int(tid))
            for det in to_entry["timed_out_items_detail"]:
                ev0 = det["events"][0]
                timeout_events_flat.append(
                    {
                        "label": lbl,
                        "item_id": int(det["item_id"]),
                        "order_index": int(det["order_index"]),
                        "elapsed_seconds": float(det["elapsed_seconds"]),
                        "func_name": ev0["func_name"],
                        "timeout_seconds": int(ev0["timeout_seconds"]),
                        "async_exc_rc": int(ev0["async_exc_rc"]),
                        "alive_after_post_join_1s_int": int(bool(ev0["alive_after_post_join_1s"])),
                    }
                )
            rows_grading[lbl] = {
                "label": lbl,
                "seed": seed,
                "row": rname,
                "n_total": n_tot,
                "strict_correct": int(full_sum["strict_correct"]),
                "strict_pct": round(int(full_sum["strict_correct"]) * 100.0 / n_tot, 2),
                "lenient_correct": int(full_sum["lenient_correct"]),
                "lenient_pct": round(int(full_sum["lenient_correct"]) * 100.0 / n_tot, 2),
                "boxed_extracted": int(full_sum["boxed_extracted"]),
                "boxed_pct": round(int(full_sum["boxed_extracted"]) * 100.0 / n_tot, 2),
                "timeout_item_count": int(to_entry["timeout_item_count"]),
                "timeout_item_ids_sorted": [int(x) for x in to_entry["timeout_item_ids_sorted"]],
                "n_non_timeout": n_non_to,
                "excl_strict_correct": int(excl_sum["strict_correct"]),
                "excl_strict_pct": round(int(excl_sum["strict_correct"]) * 100.0 / n_non_to, 2),
                "excl_lenient_correct": int(excl_sum["lenient_correct"]),
                "excl_lenient_pct": round(int(excl_sum["lenient_correct"]) * 100.0 / n_non_to, 2),
                "excl_boxed_extracted": int(excl_sum["boxed_extracted"]),
                "excl_boxed_pct": round(int(excl_sum["boxed_extracted"]) * 100.0 / n_non_to, 2),
            }

    union_timeout_ids = sorted(union_timeout_ids_set)
    non_timeout_f_ids = [iid for iid in f_ids if iid not in union_timeout_ids_set]

    # Compute local v3_r1 reference paired bootstrap for H1 (Z_matched - Z_shuffled)
    metric_idx_map = {"strict": 0, "lenient": 1, "boxed": 2}
    per_seed_contrasts: dict[str, Any] = {}
    for seed in (2047, 2049, 2050):
        m_dict = grade_out[f"row4_R_Z_matched_seed{seed}"]
        s_dict = grade_out[f"row5_R_Z_shuffled_seed{seed}"]
        seed_to_set = set(rows_grading[f"row4_R_Z_matched_seed{seed}"]["timeout_item_ids_sorted"]) | set(
            rows_grading[f"row5_R_Z_shuffled_seed{seed}"]["timeout_item_ids_sorted"]
        )
        seed_non_to_ids = [iid for iid in f_ids if iid not in seed_to_set]
        per_seed_contrasts[str(seed)] = {
            "seed": seed,
            "seed_timeout_union_count": len(seed_to_set),
            "seed_non_timeout_count": len(seed_non_to_ids),
        }
        for mname, midx in metric_idx_map.items():
            diffs_full = [float(m_dict[str(iid)][midx] - s_dict[str(iid)][midx]) for iid in f_ids]
            diffs_excl = [float(m_dict[str(iid)][midx] - s_dict[str(iid)][midx]) for iid in seed_non_to_ids]
            per_seed_contrasts[str(seed)][f"{mname}_full_1200"] = paired_bootstrap(diffs_full, n_boot=10000, seed=2026)
            per_seed_contrasts[str(seed)][f"{mname}_excl_seed_timeouts"] = paired_bootstrap(
                diffs_excl, n_boot=10000, seed=2026
            )

    three_seed_contrasts: dict[str, Any] = {
        "n_full": len(f_ids),
        "union_timeout_item_count": len(union_timeout_ids),
        "union_timeout_item_ids": union_timeout_ids,
        "n_excl_union_timeouts": len(non_timeout_f_ids),
    }
    for mname, midx in metric_idx_map.items():
        m_3seed_full = [
            sum(float(grade_out[f"row4_R_Z_matched_seed{s}"][str(iid)][midx]) for s in (2047, 2049, 2050)) / 3.0
            for iid in f_ids
        ]
        s_3seed_full = [
            sum(float(grade_out[f"row5_R_Z_shuffled_seed{s}"][str(iid)][midx]) for s in (2047, 2049, 2050)) / 3.0
            for iid in f_ids
        ]
        diffs_3seed_full = [m_val - s_val for m_val, s_val in zip(m_3seed_full, s_3seed_full)]
        diffs_3seed_excl = [
            (
                sum(float(grade_out[f"row4_R_Z_matched_seed{s}"][str(iid)][midx]) for s in (2047, 2049, 2050)) / 3.0
                - sum(float(grade_out[f"row5_R_Z_shuffled_seed{s}"][str(iid)][midx]) for s in (2047, 2049, 2050)) / 3.0
            )
            for iid in non_timeout_f_ids
        ]
        three_seed_contrasts[f"matched_3seed_mean_{mname}_pct"] = round(
            sum(m_3seed_full) * 100.0 / float(len(f_ids)), 2
        )
        three_seed_contrasts[f"shuffled_3seed_mean_{mname}_pct"] = round(
            sum(s_3seed_full) * 100.0 / float(len(f_ids)), 2
        )
        three_seed_contrasts[f"{mname}_full_1200"] = paired_bootstrap(diffs_3seed_full, n_boot=10000, seed=2026)
        three_seed_contrasts[f"{mname}_excl_union_timeouts"] = paired_bootstrap(
            diffs_3seed_excl, n_boot=10000, seed=2026
        )

    # Also summarize completed P_const 3 rows (STATUS-8B, 9, 10) for Stage C progress context
    pconst_summary: dict[str, Any] = {}
    for seed, sdir in ((2047, s8b_dir), (2049, s9_dir), (2050, s10_dir)):
        gto = json.loads(
            (sdir / f"grade_out_row6_R_P_const_seed{seed}_f1200_exe54r_r1_v3_r1.json.timeouts.json").read_text(
                encoding="utf-8"
            )
        )
        lbl = f"row6_R_P_const_seed{seed}"
        fsum = gto["labels"][lbl]["full_1200_summary"]
        pconst_summary[str(seed)] = {
            "seed": seed,
            "n": int(fsum["n"]),
            "strict_correct": int(fsum["strict_correct"]),
            "strict_pct": round(int(fsum["strict_correct"]) * 100.0 / float(fsum["n"]), 2),
            "lenient_correct": int(fsum["lenient_correct"]),
            "lenient_pct": round(int(fsum["lenient_correct"]) * 100.0 / float(fsum["n"]), 2),
            "boxed_extracted": int(fsum["boxed_extracted"]),
            "boxed_pct": round(int(fsum["boxed_extracted"]) * 100.0 / float(fsum["n"]), 2),
            "timeout_item_count": int(gto["labels"][lbl]["timeout_item_count"]),
        }

    s11_gt_0p1_count = sum(1 for item in s11_man["per_item"] if float(item["z_rel_l2"]) > 0.1)

    manifest_data: dict[str, Any] = {
        "status_id": "STATUS-EXE54R-13",
        "generated_at_kst": datetime.now(KST).isoformat(),
        "directives": {
            "exe54r_spec_sha256": "ce4dfad7b177960cd6d03f88b947431bfb44a5293023c15023c150283a097c11",
            "cc_stage_b_on_4090_commit": "350577d45145deb32b3f08801b12b8af2bf71012",
            "cc_canonical_grading_commit": "8b960d68fd7fbcc5dfbb14f394ee0add1e990f00",
            "cc_dev25_reconcile_commit": "49b7e40da01dd10da6758d57baee1a12d354f492",
            "cc_e_fp32_after_diag_commit": "357810d0a7f7fd10ebdea7a4a06090ffbb324df5",
            "cc_h1_relaunch_commit": "9f9d95ec7af373bc3e70e603b9753500b8f16b26",
            "agents_md_sha256": sha256_file(Path(r"D:\AI\cts\AGENTS.md")),
        },
        "inputs": {
            "f_ids_path": str(f_ids_path),
            "f_ids_sha256": f_ids_sha,
            "f_ids_count": len(f_ids),
            "encF_path": s12_man["encF"]["path"],
            "encF_sha256": s12_man["encF"]["sha256"],
            "zstarF_path": s12_man["zstarF"]["path"],
            "zstarF_sha256": s12_man["zstarF"]["sha256"],
            "zstarF_conv_lt_1e2_count": int(s12_man["zstarF"]["conv_lt_1e2_count"]),
            "zstarF_conv_lt_1e2_pct": float(s12_man["zstarF"]["conv_lt_1e2_pct"]),
            "zstarF_conv_failure_count": int(s12_man["zstarF"]["conv_failure_count"]),
            "eval_harness": "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py",
            "eval_harness_sha256": sha256_file(here / "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py"),
            "runner_v3r1": "run_h1_6rows_and_grade_v3r1.py",
            "runner_v3r1_sha256": sha256_file(here / "run_h1_6rows_and_grade_v3r1.py"),
            "runner_v3r2": "run_h1_6rows_and_grade_v3r2.py",
            "runner_v3r2_sha256": sha256_file(here / "run_h1_6rows_and_grade_v3r2.py"),
            "runner_diff": "run_h1_6rows_and_grade_v3r1_vs_v3r2.diff",
            "runner_diff_sha256": sha256_file(here / "run_h1_6rows_and_grade_v3r1_vs_v3r2.diff"),
            "grader_wrapper": "codex_grade_local_exe54r_v3_r1.py",
            "grader_wrapper_sha256": sha256_file(here / "codex_grade_local_exe54r_v3_r1.py"),
            "locked_grader_sha256": "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13",
        },
        "preserved_r1": {
            "run_id": "f1200_exe54r_r1",
            "eval_log_file": r1_log_p.name,
            "eval_log_sha256": sha256_file(r1_log_p),
            "provenance_file": r1_prov_p.name,
            "provenance_sha256": sha256_file(r1_prov_p),
            "returncode": int(r1_prov["returncode"]),
            "elapsed_seconds": float(r1_prov["elapsed_seconds"]),
            "gen_matched_file": r1_prov["gen_matched_file"],
            "gen_shuffled_file": r1_prov["gen_shuffled_file"],
        },
        "h1_generation": {
            "run_id": run_id,
            "total_eval_elapsed_seconds": round(total_eval_elapsed, 2),
            "seeds": seeds_info,
        },
        "local_v3_r1_grading": {
            "is_canonical_linux_grading_int": 0,
            "grade_provenance_file": grade_prov_p.name,
            "grade_provenance_sha256": sha256_file(grade_prov_p),
            "grade_spec_file": grade_spec_p.name,
            "grade_spec_sha256": sha256_file(grade_spec_p),
            "grade_out_file": grade_out_p.name,
            "grade_out_sha256": sha256_file(grade_out_p),
            "grade_timeouts_sidecar_file": grade_to_p.name,
            "grade_timeouts_sidecar_sha256": sha256_file(grade_to_p),
            "grade_log_file": grade_log_p.name,
            "grade_log_sha256": sha256_file(grade_log_p),
            "returncode": int(grade_prov["returncode"]),
            "elapsed_seconds": float(grade_prov["elapsed_seconds"]),
            "rows": rows_grading,
            "timeout_events": timeout_events_flat,
            "per_seed_contrasts": per_seed_contrasts,
            "three_seed_contrasts": three_seed_contrasts,
        },
        "pconst_completed_reference": pconst_summary,
        "limitations_350577d_49b7e40_357810d": {
            "dev25_run1_bf16_e_bf16_z": {
                "status_report": "STATUS-EXE54R-11 (882061b)",
                "e_rel_l2_max": float(s11_man["summary"]["e_rel_l2_max"]),
                "z_rel_l2_max": float(s11_man["summary"]["z_rel_l2_max"]),
                "z_rel_l2_median": float(s11_man["summary"]["z_rel_l2_median"]),
                "z_rel_l2_gt_0p1_count": s11_gt_0p1_count,
                "conv_agreement_count": int(s11_man["summary"]["conv_agreement_count"]),
                "token_sha_match_count": int(s11_man["summary"]["token_ids_sha256_match_count"]),
            },
            "dev25_run2_decision_bf16_e_fp32_z": {
                "status_report": "STATUS-EXE54R-11B 결정 행 (adb9b43)",
                "e_rel_l2_max": float(s11b_man["decision_row_s2_2"]["e_rel_l2_max"]),
                "z_rel_l2_max": float(s11b_man["decision_row_s2_2"]["z_rel_l2_max"]),
                "z_rel_l2_median": float(s11b_man["decision_row_s2_2"]["z_rel_l2_median"]),
                "z_rel_l2_gt_0p1_count": int(s11b_man["decision_row_s2_2"]["z_rel_l2_gt_0p1_count"]),
                "conv_count_4090_lt_1e2": int(s11b_man["decision_row_s2_2"]["conv_count_4090_lt_1e2"]),
            },
            "dev25_run2_diag_ref_e_fp32_z": {
                "status_report": "STATUS-EXE54R-11B 진단 행 (adb9b43)",
                "e_rel_l2_max": float(s11b_man["diagnostic_row_s2_3"]["e_rel_l2_max"]),
                "z_rel_l2_max": float(s11b_man["diagnostic_row_s2_3"]["z_rel_l2_max"]),
                "z_rel_l2_median": float(s11b_man["diagnostic_row_s2_3"]["z_rel_l2_median"]),
                "z_rel_l2_gt_0p1_count": int(s11b_man["diagnostic_row_s2_3"]["z_rel_l2_gt_0p1_count"]),
                "conv_count_4090_lt_1e2": int(s11b_man["diagnostic_row_s2_3"]["conv_count_4090_lt_1e2"]),
            },
            "dev25_run3_fp32_e_fp32_z": {
                "status_report": "STATUS-EXE54R-11C (3c5bdd2)",
                "e_rel_l2_max": float(s11c_man["full_path_dev25_s2_3"]["e_rel_l2_max"]),
                "z_rel_l2_max": float(s11c_man["full_path_dev25_s2_3"]["z_rel_l2_max"]),
                "z_rel_l2_median": float(s11c_man["full_path_dev25_s2_3"]["z_rel_l2_median"]),
                "z_rel_l2_gt_0p1_count": int(s11c_man["full_path_dev25_s2_3"]["z_rel_l2_gt_0p1_count"]),
                "conv_count_4090_lt_1e2": int(s11c_man["full_path_dev25_s2_3"]["conv_count_4090_lt_1e2"]),
            },
        },
    }

    man_path = here / "status13_h1_6rows_4090_manifest.json"
    man_path.write_text(json.dumps(manifest_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    cb = CitationBuilder(man_path, manifest_data)
    c = cb.cite

    lines = [
        "# [STATUS-EXE54R-13] 단계 C 주 가설 H1 6행 (`Seed 2047·2049·2050` × `row4_R_Z_matched·row5_R_Z_shuffled`, `F` 1,200문항, 로컬 RTX 4090) 생성 및 로컬 `v3_r1` 참고 채점 보고 (`350577d` §2.5 / `8b960d6` §2 / `9f9d95e` §2–§3)",
        "",
        "## 0. 한 줄 요약",
        (
            f"- CC 결정 `{c('/directives/cc_stage_b_on_4090_commit')}` (`350577d` §2.5) 및 `{c('/directives/cc_h1_relaunch_commit')}` (`9f9d95e` §2.2)에 따라, "
            f"로컬 RTX 4090에서 집합 `F` (`{c('/inputs/f_ids_count')}`문항, `F_ids.json` SHA256 `{c('/inputs/f_ids_sha256')}`)와 "
            f"4090 `encF.pt` (SHA256 `{c('/inputs/encF_sha256')}`)·`zstarF.pt` (SHA256 `{c('/inputs/zstarF_sha256')}`)를 입력으로 고정하여 "
            f"주 가설 H1 6행(`Seed 2047 -> 2049 -> 2050`, 각 시드 내 `row4_R_Z_matched -> row5_R_Z_shuffled`, `run_id = {c('/h1_generation/run_id')}`, 총 생성 소요 `{c('/h1_generation/total_eval_elapsed_seconds', '{:.2f}')}`초)을 모두 생성하고, "
            f"`codex_grade_local_exe54r_v3_r1.py` (SHA256 `{c('/inputs/grader_wrapper_sha256')}`, 잠금 채점기 SHA256 `{c('/inputs/locked_grader_sha256')}`)로 로컬 Windows 참고 채점(`is_canonical_linux_grading_int = {c('/local_v3_r1_grading/is_canonical_linux_grading_int')}`, 소요 `{c('/local_v3_r1_grading/elapsed_seconds', '{:.2f}')}`초)을 수행하였다."
        ),
        (
            f"- 로컬 Windows `v3_r1` 참고 채점 기준(`1,200`문항 전수, 3시드 문항별 평균, `B = {c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/n_boot')}`, `Random({c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/seed')})`, 정렬 인덱스 `[250, 9749]`)에서 "
            f"`row4_R_Z_matched` 3시드 평균 lenient는 `{c('/local_v3_r1_grading/three_seed_contrasts/matched_3seed_mean_lenient_pct', '{:.2f}')}%`, "
            f"`row5_R_Z_shuffled` 3시드 평균 lenient는 `{c('/local_v3_r1_grading/three_seed_contrasts/shuffled_3seed_mean_lenient_pct', '{:.2f}')}%`, "
            f"`Z_matched - Z_shuffled` lenient 차이는 `{c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/mean_pct_points', '{:+.2f}')}%p` "
            f"`[{c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/ci95_pct_points/1', '{:+.2f}')}]` "
            f"(strict 차이 `{c('/local_v3_r1_grading/three_seed_contrasts/strict_full_1200/mean_pct_points', '{:+.2f}')}%p` "
            f"`[{c('/local_v3_r1_grading/three_seed_contrasts/strict_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/strict_full_1200/ci95_pct_points/1', '{:+.2f}')}]`, "
            f"boxed 차이 `{c('/local_v3_r1_grading/three_seed_contrasts/boxed_full_1200/mean_pct_points', '{:+.2f}')}%p` "
            f"`[{c('/local_v3_r1_grading/three_seed_contrasts/boxed_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/boxed_full_1200/ci95_pct_points/1', '{:+.2f}')}]`)로 집계되었다. "
            f"`8b960d6` 2.2절에 따라 현재 로컬 RTX 4090에서 실행 중인 10번째 마지막 행(`row1_pure`, `Seed 2047`) 생성이 끝난 직후 10행 전체를 서버 Linux CPU 정본 채점기로 일괄 채점하여 정본 H1·H2 통계를 산출한다."
        ),
        "",
        "## 1. 수행한 것",
        (
            f"1. **기준 문서 및 `AGENTS.md` SHA256 확인**: `D:\\AI\\cts\\AGENTS.md` SHA256 `{c('/directives/agents_md_sha256')}`, "
            f"`EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` SHA256 `{c('/directives/exe54r_spec_sha256')}`, "
            f"CC 결정 `{c('/directives/cc_stage_b_on_4090_commit')}`, `{c('/directives/cc_canonical_grading_commit')}`, `{c('/directives/cc_dev25_reconcile_commit')}`, `{c('/directives/cc_e_fp32_after_diag_commit')}`, `{c('/directives/cc_h1_relaunch_commit')}`를 준수하였다."
        ),
        (
            f"2. **`9f9d95e` §2.1–§2.2에 따른 `r1` 보존 및 깨끗한 환경 `r2` 6행 연속 실행**: "
            f"`win_vmem_guard`의 `sitecustomize` 적재로 21.86초 만에 중단된 `r1` (`{c('/preserved_r1/provenance_file')}` SHA256 `{c('/preserved_r1/provenance_sha256')}`, `returncode = {c('/preserved_r1/returncode')}`, 생성 파일 `{c('/preserved_r1/gen_matched_file')}` / `{c('/preserved_r1/gen_shuffled_file')}`)을 원형 보존하고, "
            f"`PYTHONPATH`를 제거한 `run_h1_6rows_and_grade_v3r2.py` (SHA256 `{c('/inputs/runner_v3r2_sha256')}`, diff `{c('/inputs/runner_diff')}` SHA256 `{c('/inputs/runner_diff_sha256')}`)와 수정 없는 평가 하네스 `{c('/inputs/eval_harness')}` (SHA256 `{c('/inputs/eval_harness_sha256')}`)로 "
            f"`Seed 2047 -> Seed 2049 -> Seed 2050` 순서대로 각 시드 내 `row4_R_Z_matched -> row5_R_Z_shuffled` 총 6행(`7,200`문항 생성)을 실행하였다."
        ),
        (
            f"3. **로컬 Windows `v3_r1` 참고 채점 및 `row1_pure` 기동 (`350577d` §2.6 / `8b960d6` §2)**: "
            f"6행 생성 직후 `codex_grade_local_exe54r_v3_r1.py` (SHA256 `{c('/inputs/grader_wrapper_sha256')}`)로 6행 전체를 채점(`returncode = {c('/local_v3_r1_grading/returncode')}`, 소요 `{c('/local_v3_r1_grading/elapsed_seconds', '{:.2f}')}`초)하고, "
            f"`350577d` §2.6에 따라 마지막 10번째 행인 `row1_pure` (`Seed 2047`, `F` 1,200문항)를 로컬 RTX 4090에서 즉시 기동하였다."
        ),
        "",
        "## 2. 결과 표 (숫자만)",
        "",
        "### 표 1: 시드별 생성 출처·체크포인트·입력 바인딩 검증 요약 (`run_id = f1200_exe54r_r2`)",
        "| 항목 | `Seed 2047` | `Seed 2049` | `Seed 2050` |",
        "| --- | --- | --- | --- |",
        f"| 자식 PID / 종료 코드 (`returncode`) | `{c('/h1_generation/seeds/2047/child_pid')}` / `{c('/h1_generation/seeds/2047/returncode')}` | `{c('/h1_generation/seeds/2049/child_pid')}` / `{c('/h1_generation/seeds/2049/returncode')}` | `{c('/h1_generation/seeds/2050/child_pid')}` / `{c('/h1_generation/seeds/2050/returncode')}` |",
        f"| 시작 시각 (UTC) | `{c('/h1_generation/seeds/2047/start_time_utc')}` | `{c('/h1_generation/seeds/2049/start_time_utc')}` | `{c('/h1_generation/seeds/2050/start_time_utc')}` |",
        f"| 종료 시각 (UTC) | `{c('/h1_generation/seeds/2047/end_time_utc')}` | `{c('/h1_generation/seeds/2049/end_time_utc')}` | `{c('/h1_generation/seeds/2050/end_time_utc')}` |",
        f"| 소요 시간 (`elapsed_seconds`) | `{c('/h1_generation/seeds/2047/elapsed_seconds', '{:.2f}')}` | `{c('/h1_generation/seeds/2049/elapsed_seconds', '{:.2f}')}` | `{c('/h1_generation/seeds/2050/elapsed_seconds', '{:.2f}')}` |",
        f"| `sitecustomize_loaded` / `usercustomize_loaded` (`0`=미적재) | `{c('/h1_generation/seeds/2047/sitecustomize_loaded_int')}` / `{c('/h1_generation/seeds/2047/usercustomize_loaded_int')}` | `{c('/h1_generation/seeds/2049/sitecustomize_loaded_int')}` / `{c('/h1_generation/seeds/2049/usercustomize_loaded_int')}` | `{c('/h1_generation/seeds/2050/sitecustomize_loaded_int')}` / `{c('/h1_generation/seeds/2050/usercustomize_loaded_int')}` |",
        f"| `pythonpath_env` | `\"{c('/h1_generation/seeds/2047/pythonpath_env')}\"` | `\"{c('/h1_generation/seeds/2049/pythonpath_env')}\"` | `\"{c('/h1_generation/seeds/2050/pythonpath_env')}\"` |",
        f"| `r_ckpt_sha256` | `{c('/h1_generation/seeds/2047/r_ckpt_sha256')}` | `{c('/h1_generation/seeds/2049/r_ckpt_sha256')}` | `{c('/h1_generation/seeds/2050/r_ckpt_sha256')}` |",
        f"| `p_ckpt_sha256` | `{c('/h1_generation/seeds/2047/p_ckpt_sha256')}` | `{c('/h1_generation/seeds/2049/p_ckpt_sha256')}` | `{c('/h1_generation/seeds/2050/p_ckpt_sha256')}` |",
        f"| `enc_latents_sha256` | `{c('/h1_generation/seeds/2047/enc_latents_sha256')}` | `{c('/h1_generation/seeds/2049/enc_latents_sha256')}` | `{c('/h1_generation/seeds/2050/enc_latents_sha256')}` |",
        f"| `zstar_latents_sha256` | `{c('/h1_generation/seeds/2047/zstar_latents_sha256')}` | `{c('/h1_generation/seeds/2049/zstar_latents_sha256')}` | `{c('/h1_generation/seeds/2050/zstar_latents_sha256')}` |",
        f"| `z_src == encF` 1,200문항 일치 (`1`=일치) / 기증 자기매칭 수 | `{c('/h1_generation/seeds/2047/zstar_z_src_matches_enc_latents_all_1200_int')}` / `{c('/h1_generation/seeds/2047/donor_self_matches')}` | `{c('/h1_generation/seeds/2049/zstar_z_src_matches_enc_latents_all_1200_int')}` / `{c('/h1_generation/seeds/2049/donor_self_matches')}` | `{c('/h1_generation/seeds/2050/zstar_z_src_matches_enc_latents_all_1200_int')}` / `{c('/h1_generation/seeds/2050/donor_self_matches')}` |",
        f"| `eval_manifest` SHA256 | `{c('/h1_generation/seeds/2047/eval_manifest_sha256')}` | `{c('/h1_generation/seeds/2049/eval_manifest_sha256')}` | `{c('/h1_generation/seeds/2050/eval_manifest_sha256')}` |",
        "",
        "### 표 2: H1 6행 생성 파일·무결성·토큰 길이 요약",
        "| 행 라벨 | 생성 JSONL 파일 | SHA256 | 문항 수 / ID순서 일치 / `latent_id` 규칙 일치 | 토큰 (`mean` / `median` / `max`) | `len==512` / EOS 종료 / EOS 비율 |",
        "| --- | --- | --- | --- | --- | --- |",
        (
            f"| `row4_R_Z_matched_seed2047` | `{c('/h1_generation/seeds/2047/row4_R_Z_matched/gen_file')}` | `{c('/h1_generation/seeds/2047/row4_R_Z_matched/gen_sha256')}` | "
            f"`{c('/h1_generation/seeds/2047/row4_R_Z_matched/n_items')}` / `{c('/h1_generation/seeds/2047/row4_R_Z_matched/id_order_matches_f_ids')}` / `{c('/h1_generation/seeds/2047/row4_R_Z_matched/matched_latent_id_matches')}` | "
            f"`{c('/h1_generation/seeds/2047/row4_R_Z_matched/tokens_mean', '{:.2f}')}` / `{c('/h1_generation/seeds/2047/row4_R_Z_matched/tokens_median')}` / `{c('/h1_generation/seeds/2047/row4_R_Z_matched/tokens_max')}` | "
            f"`{c('/h1_generation/seeds/2047/row4_R_Z_matched/len512_count')}` / `{c('/h1_generation/seeds/2047/row4_R_Z_matched/eos_stopped_count')}` / `{c('/h1_generation/seeds/2047/row4_R_Z_matched/eos_stop_rate', '{:.4f}')}` |"
        ),
        (
            f"| `row5_R_Z_shuffled_seed2047` | `{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/gen_file')}` | `{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/gen_sha256')}` | "
            f"`{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/n_items')}` / `{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/id_order_matches_f_ids')}` / `{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/donor_shift1_matches')}` | "
            f"`{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/tokens_mean', '{:.2f}')}` / `{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/tokens_median')}` / `{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/tokens_max')}` | "
            f"`{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/len512_count')}` / `{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/eos_stopped_count')}` / `{c('/h1_generation/seeds/2047/row5_R_Z_shuffled/eos_stop_rate', '{:.4f}')}` |"
        ),
        (
            f"| `row4_R_Z_matched_seed2049` | `{c('/h1_generation/seeds/2049/row4_R_Z_matched/gen_file')}` | `{c('/h1_generation/seeds/2049/row4_R_Z_matched/gen_sha256')}` | "
            f"`{c('/h1_generation/seeds/2049/row4_R_Z_matched/n_items')}` / `{c('/h1_generation/seeds/2049/row4_R_Z_matched/id_order_matches_f_ids')}` / `{c('/h1_generation/seeds/2049/row4_R_Z_matched/matched_latent_id_matches')}` | "
            f"`{c('/h1_generation/seeds/2049/row4_R_Z_matched/tokens_mean', '{:.2f}')}` / `{c('/h1_generation/seeds/2049/row4_R_Z_matched/tokens_median')}` / `{c('/h1_generation/seeds/2049/row4_R_Z_matched/tokens_max')}` | "
            f"`{c('/h1_generation/seeds/2049/row4_R_Z_matched/len512_count')}` / `{c('/h1_generation/seeds/2049/row4_R_Z_matched/eos_stopped_count')}` / `{c('/h1_generation/seeds/2049/row4_R_Z_matched/eos_stop_rate', '{:.4f}')}` |"
        ),
        (
            f"| `row5_R_Z_shuffled_seed2049` | `{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/gen_file')}` | `{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/gen_sha256')}` | "
            f"`{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/n_items')}` / `{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/id_order_matches_f_ids')}` / `{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/donor_shift1_matches')}` | "
            f"`{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/tokens_mean', '{:.2f}')}` / `{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/tokens_median')}` / `{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/tokens_max')}` | "
            f"`{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/len512_count')}` / `{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/eos_stopped_count')}` / `{c('/h1_generation/seeds/2049/row5_R_Z_shuffled/eos_stop_rate', '{:.4f}')}` |"
        ),
        (
            f"| `row4_R_Z_matched_seed2050` | `{c('/h1_generation/seeds/2050/row4_R_Z_matched/gen_file')}` | `{c('/h1_generation/seeds/2050/row4_R_Z_matched/gen_sha256')}` | "
            f"`{c('/h1_generation/seeds/2050/row4_R_Z_matched/n_items')}` / `{c('/h1_generation/seeds/2050/row4_R_Z_matched/id_order_matches_f_ids')}` / `{c('/h1_generation/seeds/2050/row4_R_Z_matched/matched_latent_id_matches')}` | "
            f"`{c('/h1_generation/seeds/2050/row4_R_Z_matched/tokens_mean', '{:.2f}')}` / `{c('/h1_generation/seeds/2050/row4_R_Z_matched/tokens_median')}` / `{c('/h1_generation/seeds/2050/row4_R_Z_matched/tokens_max')}` | "
            f"`{c('/h1_generation/seeds/2050/row4_R_Z_matched/len512_count')}` / `{c('/h1_generation/seeds/2050/row4_R_Z_matched/eos_stopped_count')}` / `{c('/h1_generation/seeds/2050/row4_R_Z_matched/eos_stop_rate', '{:.4f}')}` |"
        ),
        (
            f"| `row5_R_Z_shuffled_seed2050` | `{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/gen_file')}` | `{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/gen_sha256')}` | "
            f"`{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/n_items')}` / `{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/id_order_matches_f_ids')}` / `{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/donor_shift1_matches')}` | "
            f"`{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/tokens_mean', '{:.2f}')}` / `{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/tokens_median')}` / `{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/tokens_max')}` | "
            f"`{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/len512_count')}` / `{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/eos_stopped_count')}` / `{c('/h1_generation/seeds/2050/row5_R_Z_shuffled/eos_stop_rate', '{:.4f}')}` |"
        ),
        "",
        "### 표 3: 로컬 Windows `v3_r1` 참고 채점 행별 집계 (`full_1200_summary` 및 `excluding_row_timeouts_summary`, `8b960d6` §2.1)",
        "| 행 라벨 | `n_total` | `strict` (수 / `%`) | `lenient` (수 / `%`) | `boxed` (수 / `%`) | 타임아웃 수 (`n_non_timeout`) | 타임아웃 제외 `lenient` (`%`) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        (
            f"| `row4_R_Z_matched_seed2047` | `{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/n_total')}` | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/strict_correct')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/strict_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/lenient_correct')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/lenient_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/boxed_extracted')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/boxed_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/timeout_item_count')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/n_non_timeout')}`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2047/excl_lenient_pct', '{:.2f}')}%` |"
        ),
        (
            f"| `row5_R_Z_shuffled_seed2047` | `{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/n_total')}` | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/strict_correct')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/strict_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/lenient_correct')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/lenient_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/boxed_extracted')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/boxed_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/timeout_item_count')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/n_non_timeout')}`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2047/excl_lenient_pct', '{:.2f}')}%` |"
        ),
        (
            f"| `row4_R_Z_matched_seed2049` | `{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/n_total')}` | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/strict_correct')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/strict_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/lenient_correct')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/lenient_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/boxed_extracted')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/boxed_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/timeout_item_count')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/n_non_timeout')}`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2049/excl_lenient_pct', '{:.2f}')}%` |"
        ),
        (
            f"| `row5_R_Z_shuffled_seed2049` | `{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/n_total')}` | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/strict_correct')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/strict_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/lenient_correct')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/lenient_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/boxed_extracted')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/boxed_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/timeout_item_count')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/n_non_timeout')}`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2049/excl_lenient_pct', '{:.2f}')}%` |"
        ),
        (
            f"| `row4_R_Z_matched_seed2050` | `{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/n_total')}` | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/strict_correct')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/strict_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/lenient_correct')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/lenient_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/boxed_extracted')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/boxed_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/timeout_item_count')}` (`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/n_non_timeout')}`) | "
            f"`{c('/local_v3_r1_grading/rows/row4_R_Z_matched_seed2050/excl_lenient_pct', '{:.2f}')}%` |"
        ),
        (
            f"| `row5_R_Z_shuffled_seed2050` | `{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/n_total')}` | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/strict_correct')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/strict_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/lenient_correct')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/lenient_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/boxed_extracted')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/boxed_pct', '{:.2f}')}%`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/timeout_item_count')}` (`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/n_non_timeout')}`) | "
            f"`{c('/local_v3_r1_grading/rows/row5_R_Z_shuffled_seed2050/excl_lenient_pct', '{:.2f}')}%` |"
        ),
        "",
        "### 표 4: 로컬 Windows `v3_r1` 참고 채점 — H1 (`Z_matched - Z_shuffled`) 시드별 및 3시드 문항별 평균 paired bootstrap (`B=10,000`, `Random(2026)`, `[250, 9749]`)",
        "| 대비 구분 | 문항 수 (`n`) | `lenient` 차이 (`%p` `[95% CI]`) | `strict` 차이 (`%p` `[95% CI]`) | `boxed` 차이 (`%p` `[95% CI]`) |",
        "| --- | --- | --- | --- | --- |",
        (
            f"| `Seed 2047` (`full_1200`) | `{c('/local_v3_r1_grading/per_seed_contrasts/2047/lenient_full_1200/n')}` | "
            f"`{c('/local_v3_r1_grading/per_seed_contrasts/2047/lenient_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/per_seed_contrasts/2047/lenient_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/per_seed_contrasts/2047/lenient_full_1200/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/per_seed_contrasts/2047/strict_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/per_seed_contrasts/2047/strict_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/per_seed_contrasts/2047/strict_full_1200/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/per_seed_contrasts/2047/boxed_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/per_seed_contrasts/2047/boxed_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/per_seed_contrasts/2047/boxed_full_1200/ci95_pct_points/1', '{:+.2f}')}]` |"
        ),
        (
            f"| `Seed 2049` (`full_1200`) | `{c('/local_v3_r1_grading/per_seed_contrasts/2049/lenient_full_1200/n')}` | "
            f"`{c('/local_v3_r1_grading/per_seed_contrasts/2049/lenient_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/per_seed_contrasts/2049/lenient_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/per_seed_contrasts/2049/lenient_full_1200/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/per_seed_contrasts/2049/strict_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/per_seed_contrasts/2049/strict_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/per_seed_contrasts/2049/strict_full_1200/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/per_seed_contrasts/2049/boxed_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/per_seed_contrasts/2049/boxed_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/per_seed_contrasts/2049/boxed_full_1200/ci95_pct_points/1', '{:+.2f}')}]` |"
        ),
        (
            f"| `Seed 2050` (`full_1200`) | `{c('/local_v3_r1_grading/per_seed_contrasts/2050/lenient_full_1200/n')}` | "
            f"`{c('/local_v3_r1_grading/per_seed_contrasts/2050/lenient_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/per_seed_contrasts/2050/lenient_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/per_seed_contrasts/2050/lenient_full_1200/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/per_seed_contrasts/2050/strict_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/per_seed_contrasts/2050/strict_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/per_seed_contrasts/2050/strict_full_1200/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/per_seed_contrasts/2050/boxed_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/per_seed_contrasts/2050/boxed_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/per_seed_contrasts/2050/boxed_full_1200/ci95_pct_points/1', '{:+.2f}')}]` |"
        ),
        (
            f"| **3시드 문항별 평균 (`full_1200`, 로컬 참고)** | `{c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/n')}` | "
            f"`{c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/three_seed_contrasts/strict_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/three_seed_contrasts/strict_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/strict_full_1200/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/three_seed_contrasts/boxed_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/three_seed_contrasts/boxed_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/boxed_full_1200/ci95_pct_points/1', '{:+.2f}')}]` |"
        ),
        (
            f"| **3시드 문항별 평균 (`excl_union_timeouts`, 로컬 참고)** | `{c('/local_v3_r1_grading/three_seed_contrasts/lenient_excl_union_timeouts/n')}` | "
            f"`{c('/local_v3_r1_grading/three_seed_contrasts/lenient_excl_union_timeouts/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/three_seed_contrasts/lenient_excl_union_timeouts/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/lenient_excl_union_timeouts/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/three_seed_contrasts/strict_excl_union_timeouts/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/three_seed_contrasts/strict_excl_union_timeouts/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/strict_excl_union_timeouts/ci95_pct_points/1', '{:+.2f}')}]` | "
            f"`{c('/local_v3_r1_grading/three_seed_contrasts/boxed_excl_union_timeouts/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/three_seed_contrasts/boxed_excl_union_timeouts/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/boxed_excl_union_timeouts/ci95_pct_points/1', '{:+.2f}')}]` |"
        ),
        "",
        "### 표 5: 로컬 Windows `v3_r1` 채점 타임아웃 sidecar 상세 (`.timeouts.json`, 총 3건)",
        "| 행 라벨 | `item_id` | `order_index` | `elapsed_seconds` | `func_name` | `timeout_seconds` | `async_exc_rc` | `alive_after_post_join_1s` (`0`=종료됨) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
        (
            f"| `{c('/local_v3_r1_grading/timeout_events/0/label')}` | `{c('/local_v3_r1_grading/timeout_events/0/item_id')}` | "
            f"`{c('/local_v3_r1_grading/timeout_events/0/order_index')}` | `{c('/local_v3_r1_grading/timeout_events/0/elapsed_seconds', '{:.3f}')}` | "
            f"`{c('/local_v3_r1_grading/timeout_events/0/func_name')}` | `{c('/local_v3_r1_grading/timeout_events/0/timeout_seconds')}` | "
            f"`{c('/local_v3_r1_grading/timeout_events/0/async_exc_rc')}` | `{c('/local_v3_r1_grading/timeout_events/0/alive_after_post_join_1s_int')}` |"
        ),
        (
            f"| `{c('/local_v3_r1_grading/timeout_events/1/label')}` | `{c('/local_v3_r1_grading/timeout_events/1/item_id')}` | "
            f"`{c('/local_v3_r1_grading/timeout_events/1/order_index')}` | `{c('/local_v3_r1_grading/timeout_events/1/elapsed_seconds', '{:.3f}')}` | "
            f"`{c('/local_v3_r1_grading/timeout_events/1/func_name')}` | `{c('/local_v3_r1_grading/timeout_events/1/timeout_seconds')}` | "
            f"`{c('/local_v3_r1_grading/timeout_events/1/async_exc_rc')}` | `{c('/local_v3_r1_grading/timeout_events/1/alive_after_post_join_1s_int')}` |"
        ),
        (
            f"| `{c('/local_v3_r1_grading/timeout_events/2/label')}` | `{c('/local_v3_r1_grading/timeout_events/2/item_id')}` | "
            f"`{c('/local_v3_r1_grading/timeout_events/2/order_index')}` | `{c('/local_v3_r1_grading/timeout_events/2/elapsed_seconds', '{:.3f}')}` | "
            f"`{c('/local_v3_r1_grading/timeout_events/2/func_name')}` | `{c('/local_v3_r1_grading/timeout_events/2/timeout_seconds')}` | "
            f"`{c('/local_v3_r1_grading/timeout_events/2/async_exc_rc')}` | `{c('/local_v3_r1_grading/timeout_events/2/alive_after_post_join_1s_int')}` |"
        ),
        "",
        "### 표 6: 한계 절 기록용 — 로컬 4090 대 서버 A100 `dev25` 3회 대조 및 `STATUS-11B` 진단 행 (`350577d` §1 / `49b7e40` §2.5 / `357810d` §1·§2.4(나) / `9f9d95e` §3)",
        "| 구분 | 보고서 | `E` 상대 L2 최대 (`e_rel_l2_max`) | `Z` 상대 L2 중앙값 (`z_rel_l2_median`) | `Z` 상대 L2 최대 (`z_rel_l2_max`) | `0.1` 초과 문항 수 | `25`문항 중 수렴 수 (`< 0.01`) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        (
            f"| `dev25` 1차 (`4090 bf16 E` + `bf16 Z`) | `{c('/limitations_350577d_49b7e40_357810d/dev25_run1_bf16_e_bf16_z/status_report')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run1_bf16_e_bf16_z/e_rel_l2_max', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run1_bf16_e_bf16_z/z_rel_l2_median', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run1_bf16_e_bf16_z/z_rel_l2_max', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run1_bf16_e_bf16_z/z_rel_l2_gt_0p1_count')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run1_bf16_e_bf16_z/conv_agreement_count')}` |"
        ),
        (
            f"| `dev25` 2차 결정 행 (`4090 bf16 E` + `v2 fp32 Z`) | `{c('/limitations_350577d_49b7e40_357810d/dev25_run2_decision_bf16_e_fp32_z/status_report')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_decision_bf16_e_fp32_z/e_rel_l2_max', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_decision_bf16_e_fp32_z/z_rel_l2_median', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_decision_bf16_e_fp32_z/z_rel_l2_max', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_decision_bf16_e_fp32_z/z_rel_l2_gt_0p1_count')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_decision_bf16_e_fp32_z/conv_count_4090_lt_1e2')}` |"
        ),
        (
            f"| `dev25` 2차 진단 행 (`서버 enc31.pt` + `v2 fp32 Z`) | `{c('/limitations_350577d_49b7e40_357810d/dev25_run2_diag_ref_e_fp32_z/status_report')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_diag_ref_e_fp32_z/e_rel_l2_max', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_diag_ref_e_fp32_z/z_rel_l2_median', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_diag_ref_e_fp32_z/z_rel_l2_max', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_diag_ref_e_fp32_z/z_rel_l2_gt_0p1_count')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run2_diag_ref_e_fp32_z/conv_count_4090_lt_1e2')}` |"
        ),
        (
            f"| `dev25` 3차 (`4090 v3_r3 fp32 E` + `v2 fp32 Z`) | `{c('/limitations_350577d_49b7e40_357810d/dev25_run3_fp32_e_fp32_z/status_report')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run3_fp32_e_fp32_z/e_rel_l2_max', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run3_fp32_e_fp32_z/z_rel_l2_median', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run3_fp32_e_fp32_z/z_rel_l2_max', '{:.8f}')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run3_fp32_e_fp32_z/z_rel_l2_gt_0p1_count')}` | "
            f"`{c('/limitations_350577d_49b7e40_357810d/dev25_run3_fp32_e_fp32_z/conv_count_4090_lt_1e2')}` |"
        ),
        "",
        "## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)",
        (
            f"1. **한계 절 (`350577d` §1, `49b7e40` §2.5, `357810d` §1·§2.4(나), `9f9d95e` §3)**: "
            f"`encF.pt` (SHA256 `{c('/inputs/encF_sha256')}`)와 `zstarF.pt` (SHA256 `{c('/inputs/zstarF_sha256')}`, DEQ 수렴 `{c('/inputs/zstarF_conv_lt_1e2_count')}/{c('/inputs/f_ids_count')}` = `{c('/inputs/zstarF_conv_lt_1e2_pct', '{:.2f}')}%`, 미수렴 `{c('/inputs/zstarF_conv_failure_count')}`문항)는 "
            f"원래 계획이던 서버 A100 `float32` 대신 회사 PC RTX 4090 `bfloat16` 사본으로 생성되었다. "
            f"표 6에 기록된 바와 같이 서버 A100 기존 `dev25` 산출물 대비 상대 L2 오차 최댓값은 1차(`bf16 E + bf16 Z`)에서 `E = 0.01862362`, `Z = 0.20224487`(`>0.1` `2`문항), "
            f"2차 결정 행(`bf16 E + v2 fp32 Z`)에서 `E = 0.01862351`, `Z = 0.19964491`(`>0.1` `3`문항), "
            f"2차 진단 행(`서버 enc31.pt + v2 fp32 Z`)에서 `E = 0.00000000`, `Z = 0.00579650`(`>0.1` `0`문항, 중앙값 `0.00008178`), "
            f"3차(`v3_r3 fp32 E + v2 fp32 Z`)에서 `E = 0.01391562`, `Z = 0.20118917`(`>0.1` `1`문항, `q0185`)로 관측되어 `357810d` §2.4(나)에 따라 `bfloat16` 사본으로 `F` 1,200문항을 생성하였으며, "
            f"평가 시 모든 H1 조건(`row4_R_Z_matched`, `row5_R_Z_shuffled`, 3시드 6행 전체)이 동일한 4090 `encF.pt`·`zstarF.pt`를 공유한다."
        ),
        (
            f"2. **로컬 Windows `v3_r1` 채점 타임아웃 3건 (`8b960d6` §2.1)**: "
            f"표 5와 같이 `row5_R_Z_shuffled_seed2047`에서 1건(`4595`), `row5_R_Z_shuffled_seed2049`에서 2건(`2598`, `3544`)의 5초 타임아웃이 발생하였으며, "
            f"3건 모두 `async_exc_rc = 1`, `alive_after_post_join_1s = 0`으로 스레드가 즉시 정리되어 이후 문항 채점에 스레드 누수가 없었다."
        ),
        "",
        "## 4. 하지 못한 것과 이유",
        (
            f"- **10번째 마지막 행(`row1_pure`, `Seed 2047`) 생성 및 서버 Linux CPU 정본 채점 (`350577d` §2.6 / `8b960d6` §2.2)**: "
            f"`row6_R_P_const` 3행(`Seed 2047` lenient `{c('/pconst_completed_reference/2047/lenient_correct')}/{c('/pconst_completed_reference/2047/n')}`, `Seed 2049` `{c('/pconst_completed_reference/2049/lenient_correct')}/{c('/pconst_completed_reference/2049/n')}`, `Seed 2050` `{c('/pconst_completed_reference/2050/lenient_correct')}/{c('/pconst_completed_reference/2050/n')}`)과 H1 6행을 마친 직후, "
            f"현재 로컬 RTX 4090에서 10번째 행인 `row1_pure` (`Seed 2047`, `F` 1,200문항)를 생성 중이다. `row1_pure` 생성이 끝나면 10행 전체의 생성 JSONL을 서버로 복사하여 Linux CPU 정본 채점(`8b960d6` §2.2) 및 정본 H1·H2 paired bootstrap을 수행한다."
        ),
        "",
        "## 5. 재현 명령",
        "```powershell",
        "Remove-Item Env:\\PYTHONPATH -ErrorAction SilentlyContinue",
        "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-13-STAGE-C-H1-6ROWS-4090\\run_h1_6rows_and_grade_v3r2.py",
        "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-13-STAGE-C-H1-6ROWS-4090\\cite_exe54r_status13_h1_6rows_v2.py",
        "```",
        "",
        "## 6. 산출물 SHA256",
        "- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.",
        "",
        "## 7. 의견 (판정 아님)",
        (
            f"- 로컬 Windows `v3_r1` 참고 채점에서 H1 3시드 평균 `Z_matched - Z_shuffled` lenient 차이는 `full_1200` 기준 `{c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/lenient_full_1200/ci95_pct_points/1', '{:+.2f}')}]`, "
            f"타임아웃 합집합 3문항(`2598, 3544, 4595`) 제외 `1,197`문항 기준 `{c('/local_v3_r1_grading/three_seed_contrasts/lenient_excl_union_timeouts/mean_pct_points', '{:+.2f}')}%p` `[{c('/local_v3_r1_grading/three_seed_contrasts/lenient_excl_union_timeouts/ci95_pct_points/0', '{:+.2f}')}, {c('/local_v3_r1_grading/three_seed_contrasts/lenient_excl_union_timeouts/ci95_pct_points/1', '{:+.2f}')}]`로 관측되었다. "
            f"`8b960d6` §2.2에 따라 정본 채점은 `row1_pure` 생성 종료 후 서버 Linux CPU에서 10행 일괄 실행한다."
        ),
        "",
    ]

    md_text = "\n".join(lines)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in md_text:
            raise ValueError(f"Forbidden substring {bad!r} found in generated markdown")

    md_path = here / "STATUS-EXE54R-13-STAGE-C-H1-6ROWS-4090.md"
    md_path.write_text(md_text, encoding="utf-8", newline="\n")

    ledger = {
        "report_file": md_path.name,
        "report_sha256": sha256_file(md_path),
        "generated_at_kst": datetime.now(KST).isoformat(),
        "total_citations": len(cb.entries),
        "forbidden_substrings_checked": list(FORBIDDEN_SUBSTRINGS),
        "forbidden_substrings_found": 0,
        "citations": cb.entries,
    }
    ledger_path = here / "CITATION-LEDGER.json"
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    sums_lines = []
    for f in sorted(here.iterdir(), key=lambda x: x.name):
        if f.is_file() and f.name != "SHA256SUMS.txt":
            sums_lines.append(f"{sha256_file(f)}  {f.name}")
    sums_path = here / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-STATUS13-OK] {md_path.name} citations={len(cb.entries)} files={len(sums_lines)}", flush=True)


if __name__ == "__main__":
    main()
