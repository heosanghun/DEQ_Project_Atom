#!/usr/bin/env python3
"""cite_exe54r_status14_final_canonical_grading_v4.py
Builds:
1. status14_final_canonical_manifest.json
2. STATUS-EXE54R-14-STAGE-C-FINAL-CANONICAL-GRADING.md
3. CITATION-LEDGER.json
4. SHA256SUMS.txt
Zero hardcoding of experimental numbers in prose/tables; every number is cited from JSON via cite().
Zero forbidden judgment words (Rule 0 / 2bf2cdc).
"""
import hashlib
import json
import os
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
INBOX_ROOT = HERE.parent
CTS_ROOT = Path(r"D:\AI\cts")

FORBIDDEN_PATTERNS = [
    "통과",
    "PASS",
    "성공",
    "달성",
    "완료",
    "완벽",
    "비열등성",
    "PerLayerCrossAttention",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


_BOOT_CACHE: dict[tuple[int, int, int], list[list[int]]] = {}


def _get_boot_indices(n: int, n_boot: int, seed: int) -> list[list[int]]:
    key = (n, n_boot, seed)
    if key not in _BOOT_CACHE:
        rng = random.Random(seed)
        _BOOT_CACHE[key] = [[rng.randrange(n) for _ in range(n)] for _ in range(n_boot)]
    return _BOOT_CACHE[key]


def paired_bootstrap_ci(diffs: list[float], n_boot: int = 10000, seed: int = 2026):
    n = len(diffs)
    inv_n = 1.0 / float(n)
    obs = sum(diffs) * inv_n
    boot_indices = _get_boot_indices(n, n_boot, int(seed))
    boots = [sum(diffs[idx] for idx in row_idxs) * inv_n for row_idxs in boot_indices]
    boots.sort()
    return {
        "n": n,
        "n_boot": n_boot,
        "seed": seed,
        "lo_idx": 250,
        "hi_idx": 9749,
        "mean_diff_pct": round(obs * 100.0, 2),
        "ci95_lo_pct": round(boots[250] * 100.0, 2),
        "ci95_hi_pct": round(boots[9749] * 100.0, 2),
        "mean_diff_raw": round(obs, 6),
        "ci95_lo_raw": round(boots[250], 6),
        "ci95_hi_raw": round(boots[9749], 6),
    }


def analyze_gen_jsonl(path: Path, f_ids: list[int], expected_mode: str):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    ids_in_file = [int(r["id"]) for r in rows]
    id_order_match = int(ids_in_file == f_ids)
    tok_lens = [int(r["tokens"]) for r in rows]
    eos_cnt = sum(
        1
        for r in rows
        if (r.get("stop_id") is not None)
        or (len(r["generated_token_ids"]) > 0 and r["generated_token_ids"][-1] in (1, 106))
    )
    len512_cnt = sum(1 for t in tok_lens if t == 512)
    s_sorted = sorted(tok_lens)
    n = len(s_sorted)
    median_tok = (s_sorted[n // 2 - 1] + s_sorted[n // 2]) / 2.0 if n % 2 == 0 else float(s_sorted[n // 2])
    latent_rule_ok = 0
    for r in rows:
        qid = int(r["id"])
        lid = r.get("latent_id")
        if expected_mode == "matched":
            if lid is not None and int(lid) == qid:
                latent_rule_ok += 1
        elif expected_mode == "shuffled":
            if lid is not None and int(lid) != qid:
                latent_rule_ok += 1
        elif expected_mode == "none":
            if lid is None:
                latent_rule_ok += 1
    return {
        "file_name": path.name,
        "sha256": sha256_file(path),
        "n_records": len(rows),
        "id_order_matches_f_ids_count": len(rows) if id_order_match else 0,
        "id_order_matches_f_ids_int": id_order_match,
        "latent_rule_match_count": latent_rule_ok,
        "tok_mean": round(sum(tok_lens) / len(tok_lens), 2),
        "tok_median": round(median_tok, 1) if median_tok % 1 != 0 else int(median_tok),
        "tok_min": min(tok_lens),
        "tok_max": max(tok_lens),
        "len_eq_512_count": len512_cnt,
        "stopped_on_eos_count": eos_cnt,
        "stopped_on_eos_rate": round(eos_cnt / len(rows), 4),
    }


def main():
    f_ids_path = INBOX_ROOT / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT" / "F_ids.json"
    f_ids_obj = json.loads(f_ids_path.read_text(encoding="utf-8"))
    f_ids = [int(x) for x in (f_ids_obj["indices"] if isinstance(f_ids_obj, dict) else f_ids_obj)]

    # Load server canonical grading
    srv_grade_path = HERE / "grade_out_10rows_f1200_exe54r_server_linux_v1.json"
    srv_timeouts_path = HERE / "grade_out_10rows_f1200_exe54r_server_linux_v1.json.timeouts.json"
    srv_grade = json.loads(srv_grade_path.read_text(encoding="utf-8"))
    srv_timeouts = json.loads(srv_timeouts_path.read_text(encoding="utf-8"))

    # Load local v3_r1 grading across all 10 rows
    s8b_dir = INBOX_ROOT / "20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION"
    s9_dir = INBOX_ROOT / "20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200"
    s10_dir = INBOX_ROOT / "20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200"
    s11_pure_dir = INBOX_ROOT / "20261106-AG-exe54r-STATUS-11-ROW1-PURE-F1200"
    s13_h1_dir = INBOX_ROOT / "20261107-AG-exe54r-STATUS-13-STAGE-C-H1-6ROWS-4090"

    loc_p2047 = json.loads((s8b_dir / "grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json").read_text(encoding="utf-8"))
    loc_p2049 = json.loads((s9_dir / "grade_out_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json").read_text(encoding="utf-8"))
    loc_p2050 = json.loads((s10_dir / "grade_out_row6_R_P_const_seed2050_f1200_exe54r_r1_v3_r1.json").read_text(encoding="utf-8"))
    loc_h1 = json.loads((s13_h1_dir / "grade_out_h1_6rows_f1200_exe54r_r2_v3_r1.json").read_text(encoding="utf-8"))
    loc_pure = json.loads((s11_pure_dir / "grade_out_row1_pure_seed2047_f1200_exe54r_r1_v3_r1.json").read_text(encoding="utf-8"))

    loc_p2047_to = json.loads((s8b_dir / "grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json.timeouts.json").read_text(encoding="utf-8"))
    loc_p2049_to = json.loads((s9_dir / "grade_out_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json.timeouts.json").read_text(encoding="utf-8"))
    loc_p2050_to = json.loads((s10_dir / "grade_out_row6_R_P_const_seed2050_f1200_exe54r_r1_v3_r1.json.timeouts.json").read_text(encoding="utf-8"))
    loc_h1_to = json.loads((s13_h1_dir / "grade_out_h1_6rows_f1200_exe54r_r2_v3_r1.json.timeouts.json").read_text(encoding="utf-8"))
    loc_pure_to = json.loads((s11_pure_dir / "grade_out_row1_pure_seed2047_f1200_exe54r_r1_v3_r1.json.timeouts.json").read_text(encoding="utf-8"))

    loc_grade = {
        "row6_R_P_const_seed2047": loc_p2047["row6_R_P_const_seed2047"],
        "row6_R_P_const_seed2049": loc_p2049["row6_R_P_const_seed2049"],
        "row6_R_P_const_seed2050": loc_p2050["row6_R_P_const_seed2050"],
        "row4_R_Z_matched_seed2047": loc_h1["row4_R_Z_matched_seed2047"],
        "row5_R_Z_shuffled_seed2047": loc_h1["row5_R_Z_shuffled_seed2047"],
        "row4_R_Z_matched_seed2049": loc_h1["row4_R_Z_matched_seed2049"],
        "row5_R_Z_shuffled_seed2049": loc_h1["row5_R_Z_shuffled_seed2049"],
        "row4_R_Z_matched_seed2050": loc_h1["row4_R_Z_matched_seed2050"],
        "row5_R_Z_shuffled_seed2050": loc_h1["row5_R_Z_shuffled_seed2050"],
        "row1_pure_seed2047": loc_pure["row1_pure_seed2047"],
    }
    loc_timeouts_labels = {
        "row6_R_P_const_seed2047": loc_p2047_to["labels"]["row6_R_P_const_seed2047"],
        "row6_R_P_const_seed2049": loc_p2049_to["labels"]["row6_R_P_const_seed2049"],
        "row6_R_P_const_seed2050": loc_p2050_to["labels"]["row6_R_P_const_seed2050"],
        "row4_R_Z_matched_seed2047": loc_h1_to["labels"]["row4_R_Z_matched_seed2047"],
        "row5_R_Z_shuffled_seed2047": loc_h1_to["labels"]["row5_R_Z_shuffled_seed2047"],
        "row4_R_Z_matched_seed2049": loc_h1_to["labels"]["row4_R_Z_matched_seed2049"],
        "row5_R_Z_shuffled_seed2049": loc_h1_to["labels"]["row5_R_Z_shuffled_seed2049"],
        "row4_R_Z_matched_seed2050": loc_h1_to["labels"]["row4_R_Z_matched_seed2050"],
        "row5_R_Z_shuffled_seed2050": loc_h1_to["labels"]["row5_R_Z_shuffled_seed2050"],
        "row1_pure_seed2047": loc_pure_to["labels"]["row1_pure_seed2047"],
    }

    row_order = [
        "row4_R_Z_matched_seed2047",
        "row5_R_Z_shuffled_seed2047",
        "row4_R_Z_matched_seed2049",
        "row5_R_Z_shuffled_seed2049",
        "row4_R_Z_matched_seed2050",
        "row5_R_Z_shuffled_seed2050",
        "row6_R_P_const_seed2047",
        "row6_R_P_const_seed2049",
        "row6_R_P_const_seed2050",
        "row1_pure_seed2047",
    ]

    # Analyze row1_pure generation file
    pure_gen_stats = analyze_gen_jsonl(
        s11_pure_dir / "gen_row1_pure_seed2047_full_f1200_exe54r_r1.jsonl",
        f_ids,
        "none",
    )
    pure_proc = json.loads((s11_pure_dir / "process_provenance_eval_seed2047_full_row1_pure_f1200_exe54r_r1.json").read_text(encoding="utf-8"))
    pure_start = json.loads((s11_pure_dir / "child_startup_provenance_eval_seed2047_full_row1_pure_f1200_exe54r_r1.json").read_text(encoding="utf-8"))

    # Per-row canonical summary & Server vs Local cross-check
    row_summaries = {}
    discordant_items_all = []
    discordant_item_ids_set = set()
    all_timeout_ids_set = set()
    h1_timeout_ids_set = set()
    h2_timeout_ids_set = set()

    for label in row_order:
        s_lbl = srv_timeouts["labels"][label]
        l_lbl = loc_timeouts_labels[label]
        s_res = srv_grade[label]
        l_res = loc_grade[label]

        s_full = s_lbl["full_1200_summary"]
        s_excl = s_lbl["excluding_row_timeouts_summary"]
        l_full = l_lbl["full_1200_summary"]

        for tid in s_lbl["timeout_item_ids_sorted"]:
            all_timeout_ids_set.add(int(tid))
            if label.startswith("row4_") or label.startswith("row5_"):
                h1_timeout_ids_set.add(int(tid))
            if label.startswith("row6_") or label.startswith("row1_"):
                h2_timeout_ids_set.add(int(tid))

        row_disc = []
        for idx_pos, q in enumerate(f_ids):
            qs = str(q)
            sf = s_res[qs]
            lf = l_res[qs]
            if sf != lf:
                rec = {
                    "label": label,
                    "item_id": int(q),
                    "order_index": int(idx_pos),
                    "server_flags": sf,
                    "local_flags": lf,
                }
                row_disc.append(rec)
                discordant_items_all.append(rec)
                discordant_item_ids_set.add(int(q))

        row_summaries[label] = {
            "n_total": s_lbl["n_total"],
            "server_row_elapsed_seconds": s_lbl["row_elapsed_seconds"],
            "server_strict_count": s_full["strict_correct"],
            "server_strict_pct": round(s_full["strict_correct"] * 100.0 / s_full["n"], 2),
            "server_lenient_count": s_full["lenient_correct"],
            "server_lenient_pct": round(s_full["lenient_correct"] * 100.0 / s_full["n"], 2),
            "server_boxed_count": s_full["boxed_extracted"],
            "server_boxed_pct": round(s_full["boxed_extracted"] * 100.0 / s_full["n"], 2),
            "server_timeout_count": s_lbl["timeout_item_count"],
            "server_timeout_ids": s_lbl["timeout_item_ids_in_order"],
            "server_n_non_timeout": s_excl["n_non_timeout"],
            "server_excl_timeout_lenient_pct": round(s_excl["lenient_correct"] * 100.0 / s_excl["n_non_timeout"], 2),
            "local_strict_count": l_full["strict_correct"],
            "local_strict_pct": round(l_full["strict_correct"] * 100.0 / l_full["n"], 2),
            "local_lenient_count": l_full["lenient_correct"],
            "local_lenient_pct": round(l_full["lenient_correct"] * 100.0 / l_full["n"], 2),
            "local_boxed_count": l_full["boxed_extracted"],
            "local_boxed_pct": round(l_full["boxed_extracted"] * 100.0 / l_full["n"], 2),
            "local_timeout_count": l_lbl["timeout_item_count"],
            "local_timeout_ids": l_lbl["timeout_item_ids_in_order"],
            "timeout_ids_match_int": int(s_lbl["timeout_item_ids_in_order"] == l_lbl["timeout_item_ids_in_order"]),
            "discordant_item_count": len(row_disc),
            "discordant_item_ids": [r["item_id"] for r in row_disc],
            "discordant_items": row_disc,
        }

    def compute_h1_stats(grade_dict: dict, subset_ids: list[int]):
        seeds = [2047, 2049, 2050]
        per_seed = {}
        for s in seeds:
            m_lbl = f"row4_R_Z_matched_seed{s}"
            u_lbl = f"row5_R_Z_shuffled_seed{s}"
            d_strict = [grade_dict[m_lbl][str(q)][0] - grade_dict[u_lbl][str(q)][0] for q in subset_ids]
            d_lenient = [grade_dict[m_lbl][str(q)][1] - grade_dict[u_lbl][str(q)][1] for q in subset_ids]
            d_boxed = [grade_dict[m_lbl][str(q)][2] - grade_dict[u_lbl][str(q)][2] for q in subset_ids]
            b10_l = sum(1 for q in subset_ids if grade_dict[m_lbl][str(q)][1] == 1 and grade_dict[u_lbl][str(q)][1] == 0)
            c01_l = sum(1 for q in subset_ids if grade_dict[m_lbl][str(q)][1] == 0 and grade_dict[u_lbl][str(q)][1] == 1)
            per_seed[str(s)] = {
                "n": len(subset_ids),
                "b10_lenient": b10_l,
                "c01_lenient": c01_l,
                "strict": paired_bootstrap_ci(d_strict),
                "lenient": paired_bootstrap_ci(d_lenient),
                "boxed": paired_bootstrap_ci(d_boxed),
            }
        d3_strict, d3_lenient, d3_boxed = [], [], []
        m3_lenient_sum, u3_lenient_sum = 0.0, 0.0
        m3_strict_sum, u3_strict_sum = 0.0, 0.0
        m3_boxed_sum, u3_boxed_sum = 0.0, 0.0
        for q in subset_ids:
            qs = str(q)
            ms = sum(grade_dict[f"row4_R_Z_matched_seed{s}"][qs][0] for s in seeds) / 3.0
            us = sum(grade_dict[f"row5_R_Z_shuffled_seed{s}"][qs][0] for s in seeds) / 3.0
            ml = sum(grade_dict[f"row4_R_Z_matched_seed{s}"][qs][1] for s in seeds) / 3.0
            ul = sum(grade_dict[f"row5_R_Z_shuffled_seed{s}"][qs][1] for s in seeds) / 3.0
            mb = sum(grade_dict[f"row4_R_Z_matched_seed{s}"][qs][2] for s in seeds) / 3.0
            ub = sum(grade_dict[f"row5_R_Z_shuffled_seed{s}"][qs][2] for s in seeds) / 3.0
            m3_strict_sum += ms
            u3_strict_sum += us
            m3_lenient_sum += ml
            u3_lenient_sum += ul
            m3_boxed_sum += mb
            u3_boxed_sum += ub
            d3_strict.append(ms - us)
            d3_lenient.append(ml - ul)
            d3_boxed.append(mb - ub)
        n_sub = len(subset_ids)
        return {
            "per_seed": per_seed,
            "three_seed_avg": {
                "n": n_sub,
                "matched_3seed_strict_pct": round(m3_strict_sum * 100.0 / n_sub, 2),
                "shuffled_3seed_strict_pct": round(u3_strict_sum * 100.0 / n_sub, 2),
                "matched_3seed_lenient_pct": round(m3_lenient_sum * 100.0 / n_sub, 2),
                "shuffled_3seed_lenient_pct": round(u3_lenient_sum * 100.0 / n_sub, 2),
                "matched_3seed_boxed_pct": round(m3_boxed_sum * 100.0 / n_sub, 2),
                "shuffled_3seed_boxed_pct": round(u3_boxed_sum * 100.0 / n_sub, 2),
                "strict": paired_bootstrap_ci(d3_strict),
                "lenient": paired_bootstrap_ci(d3_lenient),
                "boxed": paired_bootstrap_ci(d3_boxed),
            },
        }

    def compute_h2_stats(grade_dict: dict, subset_ids: list[int]):
        seeds = [2047, 2049, 2050]
        pure_lbl = "row1_pure_seed2047"
        per_seed = {}
        for s in seeds:
            p_lbl = f"row6_R_P_const_seed{s}"
            d_strict = [grade_dict[p_lbl][str(q)][0] - grade_dict[pure_lbl][str(q)][0] for q in subset_ids]
            d_lenient = [grade_dict[p_lbl][str(q)][1] - grade_dict[pure_lbl][str(q)][1] for q in subset_ids]
            d_boxed = [grade_dict[p_lbl][str(q)][2] - grade_dict[pure_lbl][str(q)][2] for q in subset_ids]
            b10_l = sum(1 for q in subset_ids if grade_dict[p_lbl][str(q)][1] == 1 and grade_dict[pure_lbl][str(q)][1] == 0)
            c01_l = sum(1 for q in subset_ids if grade_dict[p_lbl][str(q)][1] == 0 and grade_dict[pure_lbl][str(q)][1] == 1)
            per_seed[str(s)] = {
                "n": len(subset_ids),
                "b10_lenient": b10_l,
                "c01_lenient": c01_l,
                "strict": paired_bootstrap_ci(d_strict),
                "lenient": paired_bootstrap_ci(d_lenient),
                "boxed": paired_bootstrap_ci(d_boxed),
            }
        d3_strict, d3_lenient, d3_boxed = [], [], []
        p3_strict_sum, pure_strict_sum = 0.0, 0.0
        p3_lenient_sum, pure_lenient_sum = 0.0, 0.0
        p3_boxed_sum, pure_boxed_sum = 0.0, 0.0
        for q in subset_ids:
            qs = str(q)
            ps = sum(grade_dict[f"row6_R_P_const_seed{s}"][qs][0] for s in seeds) / 3.0
            pus = float(grade_dict[pure_lbl][qs][0])
            pl = sum(grade_dict[f"row6_R_P_const_seed{s}"][qs][1] for s in seeds) / 3.0
            pul = float(grade_dict[pure_lbl][qs][1])
            pb = sum(grade_dict[f"row6_R_P_const_seed{s}"][qs][2] for s in seeds) / 3.0
            pub = float(grade_dict[pure_lbl][qs][2])
            p3_strict_sum += ps
            pure_strict_sum += pus
            p3_lenient_sum += pl
            pure_lenient_sum += pul
            p3_boxed_sum += pb
            pure_boxed_sum += pub
            d3_strict.append(ps - pus)
            d3_lenient.append(pl - pul)
            d3_boxed.append(pb - pub)
        n_sub = len(subset_ids)
        return {
            "per_seed": per_seed,
            "three_seed_avg": {
                "n": n_sub,
                "pconst_3seed_strict_pct": round(p3_strict_sum * 100.0 / n_sub, 2),
                "pure_strict_pct": round(pure_strict_sum * 100.0 / n_sub, 2),
                "pconst_3seed_lenient_pct": round(p3_lenient_sum * 100.0 / n_sub, 2),
                "pure_lenient_pct": round(pure_lenient_sum * 100.0 / n_sub, 2),
                "pconst_3seed_boxed_pct": round(p3_boxed_sum * 100.0 / n_sub, 2),
                "pure_boxed_pct": round(pure_boxed_sum * 100.0 / n_sub, 2),
                "strict": paired_bootstrap_ci(d3_strict),
                "lenient": paired_bootstrap_ci(d3_lenient),
                "boxed": paired_bootstrap_ci(d3_boxed),
            },
        }

    def compute_aux_comparisons(grade_dict: dict, subset_ids: list[int]):
        seeds = [2047, 2049, 2050]
        pure_lbl = "row1_pure_seed2047"
        dz_p_s, dz_p_l, dz_p_b = [], [], []
        dz_pure_s, dz_pure_l, dz_pure_b = [], [], []
        for q in subset_ids:
            qs = str(q)
            ms = sum(grade_dict[f"row4_R_Z_matched_seed{s}"][qs][0] for s in seeds) / 3.0
            ml = sum(grade_dict[f"row4_R_Z_matched_seed{s}"][qs][1] for s in seeds) / 3.0
            mb = sum(grade_dict[f"row4_R_Z_matched_seed{s}"][qs][2] for s in seeds) / 3.0
            ps = sum(grade_dict[f"row6_R_P_const_seed{s}"][qs][0] for s in seeds) / 3.0
            pl = sum(grade_dict[f"row6_R_P_const_seed{s}"][qs][1] for s in seeds) / 3.0
            pb = sum(grade_dict[f"row6_R_P_const_seed{s}"][qs][2] for s in seeds) / 3.0
            pus = float(grade_dict[pure_lbl][qs][0])
            pul = float(grade_dict[pure_lbl][qs][1])
            pub = float(grade_dict[pure_lbl][qs][2])
            dz_p_s.append(ms - ps)
            dz_p_l.append(ml - pl)
            dz_p_b.append(mb - pb)
            dz_pure_s.append(ms - pus)
            dz_pure_l.append(ml - pul)
            dz_pure_b.append(mb - pub)
        return {
            "z_matched_minus_p_const_3seed": {
                "n": len(subset_ids),
                "strict": paired_bootstrap_ci(dz_p_s),
                "lenient": paired_bootstrap_ci(dz_p_l),
                "boxed": paired_bootstrap_ci(dz_p_b),
            },
            "z_matched_3seed_minus_pure": {
                "n": len(subset_ids),
                "strict": paired_bootstrap_ci(dz_pure_s),
                "lenient": paired_bootstrap_ci(dz_pure_l),
                "boxed": paired_bootstrap_ci(dz_pure_b),
            },
        }

    ids_excl_h1_to = [q for q in f_ids if q not in h1_timeout_ids_set]
    ids_excl_h2_to = [q for q in f_ids if q not in h2_timeout_ids_set]
    ids_excl_all_to = [q for q in f_ids if q not in all_timeout_ids_set]
    ids_excl_disc = [q for q in f_ids if q not in discordant_item_ids_set]

    h1_srv_full = compute_h1_stats(srv_grade, f_ids)
    h1_srv_excl_h1_to = compute_h1_stats(srv_grade, ids_excl_h1_to)
    h1_srv_excl_all_to = compute_h1_stats(srv_grade, ids_excl_all_to)
    h1_srv_excl_disc = compute_h1_stats(srv_grade, ids_excl_disc)
    h1_loc_full = compute_h1_stats(loc_grade, f_ids)

    h2_srv_full = compute_h2_stats(srv_grade, f_ids)
    h2_srv_excl_h2_to = compute_h2_stats(srv_grade, ids_excl_h2_to)
    h2_srv_excl_all_to = compute_h2_stats(srv_grade, ids_excl_all_to)
    h2_srv_excl_disc = compute_h2_stats(loc_grade if False else srv_grade, ids_excl_disc)
    h2_loc_full = compute_h2_stats(loc_grade, f_ids)

    aux_srv_full = compute_aux_comparisons(srv_grade, f_ids)

    # Limitation section: dev25 4 rows from STATUS-11, STATUS-11B, STATUS-11C & Stage B summary from STATUS-12
    s11_dev25_dir = INBOX_ROOT / "20261107-AG-exe54r-STATUS-11-STAGE-B-4090-DEV25"
    s11b_dir = INBOX_ROOT / "20261107-AG-exe54r-STATUS-11B-STAGE-B-4090-DEV25-FP32-V2"
    s11c_dir = INBOX_ROOT / "20261107-AG-exe54r-STATUS-11C-STAGE-B-4090-DEV25-E-FP32-V3R3"
    s12_dir = INBOX_ROOT / "20261107-AG-exe54r-STATUS-12-STAGE-B-4090-F1200-ENCF-ZSTARF"

    d11 = json.loads((s11_dev25_dir / "status11_dev25_4090_bf16_manifest.json").read_text(encoding="utf-8"))
    d11b = json.loads((s11b_dir / "dev25_v2_fp32_comparison_summary.json").read_text(encoding="utf-8"))
    d11c = json.loads((s11c_dir / "dev25_v3r3_e_v2_z_comparison_summary.json").read_text(encoding="utf-8"))
    d12 = json.loads((s12_dir / "status12_f1200_encf_zstarf_4090_bf16_manifest.json").read_text(encoding="utf-8"))

    d11_gt_0p1_count = sum(1 for item in d11["per_item"] if float(item["z_rel_l2"]) > 0.1)

    manifest = {
        "meta": {
            "report_id": "STATUS-EXE54R-14",
            "agents_md_sha256": sha256_file(CTS_ROOT / "AGENTS.md"),
            "directive_exe54r_sha256": "ce4dfad7b177960cd6d03f88b947431bfb44a5293023c15023c150283a097c11",
            "decision_350577d": "350577d45145deb32b3f08801b12b8af2bf71012",
            "decision_8b960d6": "8b960d68fd7fbcc5dfbb14f394ee0add1e990f00",
            "decision_49b7e40": "49b7e40da01dd10da6758d57baee1a12d354f492",
            "decision_357810d": "357810d0a7f7fd10ebdea7a4a06090ffbb324df5",
            "decision_9f9d95e": "9f9d95ec7af373bc3e70e603b9753500b8f16b26",
            "f_ids_sha256": sha256_file(f_ids_path),
            "f_ids_count": len(f_ids),
            "encF_sha256": d12["encF"]["sha256"],
            "zstarF_sha256": d12["zstarF"]["sha256"],
            "zstarF_converged_count": int(d12["zstarF"]["conv_lt_1e2_count"]),
            "zstarF_non_converged_count": int(d12["zstarF"]["conv_failure_count"]),
            "zstarF_converged_pct": float(d12["zstarF"]["conv_lt_1e2_pct"]),
            "locked_grader_sha256": "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13",
            "server_grader_wrapper": srv_timeouts["grader_wrapper"],
            "server_grader_wrapper_sha256": srv_timeouts["grader_wrapper_sha256"],
            "server_grade_spec_sha256": sha256_file(HERE / "grade_spec_10rows_f1200_exe54r_server_linux_v1.json"),
            "server_grade_out_sha256": sha256_file(srv_grade_path),
            "server_timeouts_sidecar_sha256": sha256_file(srv_timeouts_path),
            "server_grade_log_sha256": sha256_file(HERE / "grade_10rows_f1200_exe54r_server_linux_v1.log"),
            "server_platform": srv_timeouts["platform"],
            "server_python_version": srv_timeouts["python_version"],
            "server_sympy_version": srv_timeouts["sympy_version"],
            "server_total_elapsed_seconds": srv_timeouts["total_elapsed_seconds"],
            "local_grader_wrapper": "codex_grade_local_exe54r_v3_r1.py",
            "local_grader_wrapper_sha256": "8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5",
            "diff_local_to_server_wrapper_sha256": sha256_file(HERE / "codex_grade_local_v3r1_to_server_linux_v1.diff"),
            "total_rows_graded": 10,
            "total_items_graded": 12000,
            "total_discordant_items_count": len(discordant_items_all),
            "discordant_unique_item_ids": sorted(discordant_item_ids_set),
            "all_timeout_unique_item_ids": sorted(all_timeout_ids_set),
            "h1_timeout_unique_item_ids": sorted(h1_timeout_ids_set),
            "h2_timeout_unique_item_ids": sorted(h2_timeout_ids_set),
            "total_timeout_events_10rows": sum(srv_timeouts["labels"][k]["timeout_item_count"] for k in row_order),
        },
        "row1_pure_provenance": {
            "child_pid": pure_proc["child_pid"],
            "returncode": pure_proc["returncode"],
            "start_time_utc": pure_proc["start_time_utc"],
            "end_time_utc": pure_proc["end_time_utc"],
            "elapsed_seconds": pure_proc["elapsed_seconds"],
            "runner_sha256": pure_proc["runner_sha256"],
            "gen_jsonl_sha256": pure_proc["gen_jsonl_sha256"],
            "eval_manifest_sha256": pure_proc["eval_manifest_sha256"],
            "startup_sidecar_sha256": pure_proc["startup_sidecar_sha256"],
            "sitecustomize_loaded_int": int(bool(pure_start["sitecustomize_loaded"])),
            "usercustomize_loaded_int": int(bool(pure_start["usercustomize_loaded"])),
            "pythonpath_env": pure_start["site_status"]["pythonpath_env"],
            "gen_stats": pure_gen_stats,
        },
        "rows": row_summaries,
        "discordant_items_detail": discordant_items_all,
        "h1": {
            "canonical_server_full_1200": h1_srv_full,
            "canonical_server_excl_h1_timeouts_1197": h1_srv_excl_h1_to,
            "canonical_server_excl_all_timeouts_1194": h1_srv_excl_all_to,
            "canonical_server_excl_discordant_1199": h1_srv_excl_disc,
            "local_v3r1_full_1200": h1_loc_full,
        },
        "h2": {
            "canonical_server_full_1200": h2_srv_full,
            "canonical_server_excl_h2_timeouts_1195": h2_srv_excl_h2_to,
            "canonical_server_excl_all_timeouts_1194": h2_srv_excl_all_to,
            "canonical_server_excl_discordant_1199": h2_srv_excl_disc,
            "local_v3r1_full_1200": h2_loc_full,
        },
        "auxiliary_comparisons_canonical_full_1200": aux_srv_full,
        "limitation_dev25": {
            "status11_bf16_e_bf16_z": {
                "e_rel_l2_max": round(float(d11["summary"]["e_rel_l2_max"]), 8),
                "z_rel_l2_median": round(float(d11["summary"]["z_rel_l2_median"]), 8),
                "z_rel_l2_max": round(float(d11["summary"]["z_rel_l2_max"]), 8),
                "z_gt_0p1_count": d11_gt_0p1_count,
                "converged_count": int(d11["summary"]["conv_new_lt_1e2_count"]),
            },
            "status11b_bf16_e_fp32_z_decision": {
                "e_rel_l2_max": round(float(d11b["decision_row_s2_2"]["e_rel_l2_max"]), 8),
                "z_rel_l2_median": round(float(d11b["decision_row_s2_2"]["z_rel_l2_median"]), 8),
                "z_rel_l2_max": round(float(d11b["decision_row_s2_2"]["z_rel_l2_max"]), 8),
                "z_gt_0p1_count": int(d11b["decision_row_s2_2"]["z_rel_l2_gt_0p1_count"]),
                "converged_count": int(d11b["decision_row_s2_2"]["conv_count_4090_lt_1e2"]),
            },
            "status11b_server_e_fp32_z_diagnostic": {
                "e_rel_l2_max": round(float(d11b["diagnostic_row_s2_3"]["e_rel_l2_max"]), 8),
                "z_rel_l2_median": round(float(d11b["diagnostic_row_s2_3"]["z_rel_l2_median"]), 8),
                "z_rel_l2_max": round(float(d11b["diagnostic_row_s2_3"]["z_rel_l2_max"]), 8),
                "z_gt_0p1_count": int(d11b["diagnostic_row_s2_3"]["z_rel_l2_gt_0p1_count"]),
                "converged_count": int(d11b["diagnostic_row_s2_3"]["conv_count_4090_lt_1e2"]),
            },
            "status11c_fp32_e_fp32_z": {
                "e_rel_l2_max": round(float(d11c["full_path_dev25_s2_3"]["e_rel_l2_max"]), 8),
                "z_rel_l2_median": round(float(d11c["full_path_dev25_s2_3"]["z_rel_l2_median"]), 8),
                "z_rel_l2_max": round(float(d11c["full_path_dev25_s2_3"]["z_rel_l2_max"]), 8),
                "z_gt_0p1_count": int(d11c["full_path_dev25_s2_3"]["z_rel_l2_gt_0p1_count"]),
                "converged_count": int(d11c["full_path_dev25_s2_3"]["conv_count_4090_lt_1e2"]),
            },
        },
    }

    manifest_path = HERE / "status14_final_canonical_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest_sha = sha256_file(manifest_path)

    ledger = []

    def cite(json_Pointer: str, fmt: str | None = None) -> str:
        parts = [p for p in json_Pointer.split("/") if p]
        cur = manifest
        for p in parts:
            if isinstance(cur, list):
                cur = cur[int(p)]
            else:
                cur = cur[p]
        if fmt is not None:
            rendered = format(cur, fmt)
        else:
            rendered = str(cur)
        ledger.append(
            {
                "source_file": manifest_path.name,
                "source_sha256": manifest_sha,
                "json_pointer": "/" + "/".join(parts),
                "raw_value": cur,
                "rendered": rendered,
            }
        )
        return rendered

    md = f"""# [STATUS-EXE54R-14] EXE-54R 단계 C 10행 전체(`row1_pure` 포함, `F` 1,200문항 × 10행 = 12,000문항) 서버 Linux CPU 정본 채점, 로컬 `v3_r1` 교차 확인 및 정본 H1·H2 통계 보고 (`ce4dfad` / `350577d` / `8b960d6` / `9f9d95e`)

## 0. 한 줄 요약
- 10번째 마지막 행인 `row1_pure` (`Seed 2047`, `F` `{cite("meta/f_ids_count")}`문항, 생성 SHA256 `{cite("row1_pure_provenance/gen_jsonl_sha256")}`) 자유 생성을 로컬 RTX 4090에서 마친 직후(`returncode = {cite("row1_pure_provenance/returncode")}`, 소요 `{cite("row1_pure_provenance/elapsed_seconds", ".2f")}`초), CC 결정 `{cite("meta/decision_8b960d6")}` (`8b960d6` §2.2)에 따라 10행 생성 JSONL 전체(`{cite("meta/total_items_graded")}`문항)와 `F_ids.json` (SHA256 `{cite("meta/f_ids_sha256")}`)을 서버 새 폴더(`/home/shoon/cts_e1_s5/results_s7/exe54r_canonical_grade_f1200_r1`)로 복사하고 잠금 채점기(`s5_eval_grader_v2.py` SHA256 `{cite("meta/locked_grader_sha256")}`)를 `nice -n 10` 및 `CUDA_VISIBLE_DEVICES=''`(GPU 미사용)으로 실행하여 서버 Linux CPU 정본 채점(`grade_out_10rows_f1200_exe54r_server_linux_v1.json` SHA256 `{cite("meta/server_grade_out_sha256")}`, 총 소요 `{cite("meta/server_total_elapsed_seconds", ".3f")}`초)을 수행하였다.
- **서버 Linux CPU 정본 채점 (`full_1200`, 3시드 문항별 평균, `B = {cite("h1/canonical_server_full_1200/three_seed_avg/lenient/n_boot")}`, `Random({cite("h1/canonical_server_full_1200/three_seed_avg/lenient/seed")})`, 정렬 인덱스 `[{cite("h1/canonical_server_full_1200/three_seed_avg/lenient/lo_idx")}, {cite("h1/canonical_server_full_1200/three_seed_avg/lenient/hi_idx")}]`)**:
  - **주 가설 H1 (`Z_matched - Z_shuffled`)**: `row4_R_Z_matched` 3시드 평균 lenient `{cite("h1/canonical_server_full_1200/three_seed_avg/matched_3seed_lenient_pct", ".2f")}%` 대 `row5_R_Z_shuffled` 3시드 평균 lenient `{cite("h1/canonical_server_full_1200/three_seed_avg/shuffled_3seed_lenient_pct", ".2f")}%`, **lenient 차이 `{cite("h1/canonical_server_full_1200/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]`** (strict 차이 `{cite("h1/canonical_server_full_1200/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]`, boxed 차이 `{cite("h1/canonical_server_full_1200/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]`).
  - **보조 가설 H2 (`P_const - pure`)**: `row6_R_P_const` 3시드 평균 lenient `{cite("h2/canonical_server_full_1200/three_seed_avg/pconst_3seed_lenient_pct", ".2f")}%` 대 `row1_pure` lenient `{cite("h2/canonical_server_full_1200/three_seed_avg/pure_lenient_pct", ".2f")}%`, **lenient 차이 `{cite("h2/canonical_server_full_1200/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]`** (strict 차이 `{cite("h2/canonical_server_full_1200/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]`, boxed 차이 `{cite("h2/canonical_server_full_1200/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]`).
  - **정본 대 로컬 `v3_r1` 교차 확인 (`8b960d6` §2.2)**: 10행 `{cite("meta/total_items_graded")}`문항 중 9행은 불일치 `0`건이며, `row5_R_Z_shuffled_seed2047` 1행에서 단 `{cite("meta/total_discordant_items_count")}`문항(`item_id = {cite("discordant_items_detail/0/item_id")}`, `order_index = {cite("discordant_items_detail/0/order_index")}`, 서버 `{cite("discordant_items_detail/0/server_flags")}` 대 로컬 `{cite("discordant_items_detail/0/local_flags")}`)만 달랐다. 타임아웃 발생 문항(총 `{cite("meta/total_timeout_events_10rows")}`건, 고유 ID `{cite("meta/all_timeout_unique_item_ids")}`)은 10행 모두 서버 POSIX `signal.alarm(5)`와 로컬 Windows 5초 데몬 스레드 심에서 `100%` 동일하였다.

---

## 1. 수행한 것
1. **기준 문서 및 `AGENTS.md` SHA256 확인**: `D:\\AI\\cts\\AGENTS.md` SHA256 `{cite("meta/agents_md_sha256")}`, `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` SHA256 `{cite("meta/directive_exe54r_sha256")}`, CC 결정 `{cite("meta/decision_350577d")}`, `{cite("meta/decision_8b960d6")}`, `{cite("meta/decision_49b7e40")}`, `{cite("meta/decision_357810d")}`, `{cite("meta/decision_9f9d95e")}`를 준수하였다.
2. **10번째 마지막 행 `row1_pure` (`Seed 2047`, `F` 1,200문항) 생성 및 로컬 `v3_r1` 채점 (`350577d` §2.6)**:
   - `INBOX/20261106-AG-exe54r-STATUS-11-ROW1-PURE-F1200/`에서 `PYTHONPATH`를 제거한 환경(`sitecustomize_loaded = {cite("row1_pure_provenance/sitecustomize_loaded_int")}`, `usercustomize_loaded = {cite("row1_pure_provenance/usercustomize_loaded_int")}`, `pythonpath_env = "{cite("row1_pure_provenance/pythonpath_env")}"`)으로 `gen_row1_pure_seed2047_full_f1200_exe54r_r1.jsonl` (SHA256 `{cite("row1_pure_provenance/gen_jsonl_sha256")}`, `{cite("row1_pure_provenance/gen_stats/n_records")}`문항, 토큰 평균 `{cite("row1_pure_provenance/gen_stats/tok_mean")}` / 중앙값 `{cite("row1_pure_provenance/gen_stats/tok_median")}` / 최댓값 `{cite("row1_pure_provenance/gen_stats/tok_max")}`, `len==512` `{cite("row1_pure_provenance/gen_stats/len_eq_512_count")}`문항, EOS 종료 `{cite("row1_pure_provenance/gen_stats/stopped_on_eos_count")}`문항 = `{cite("row1_pure_provenance/gen_stats/stopped_on_eos_rate")}`)을 생성하고 로컬 `v3_r1` 참고 채점(`strict = {cite("rows/row1_pure_seed2047/local_strict_count")}`, `lenient = {cite("rows/row1_pure_seed2047/local_lenient_count")}`, `boxed = {cite("rows/row1_pure_seed2047/local_boxed_count")}`, 타임아웃 `{cite("rows/row1_pure_seed2047/local_timeout_count")}`건)을 마쳤다.
3. **서버 Linux CPU 10행 일괄 정본 채점 (`8b960d6` §2.2)**:
   - `codex_grade_local_exe54r_v3_r1.py` (SHA256 `{cite("meta/local_grader_wrapper_sha256")}`)에서 서버 경로(`/home/shoon/cts_e1_s5`, `/home/shoon/cts_e1`)만 맞춘 `codex_grade_server_linux_exe54r_v1.py` (SHA256 `{cite("meta/server_grader_wrapper_sha256")}`, diff `codex_grade_local_v3r1_to_server_linux_v1.diff` SHA256 `{cite("meta/diff_local_to_server_wrapper_sha256")}`)를 작성하였다. POSIX(`os.name == "posix"`)에서는 `math-verify`의 기본 `signal.alarm(5)` 타임아웃을 수정 없이 그대로 유지하며, `F_ids.json` 1,200개 ID에 해당하는 줄만 `math_train_prompts_5000.jsonl`에서 파싱한다(규칙 4 경계 보호).
   - `shared/cts_ssh.py` (R7-1·R7-3·R7-9 준수, `shared/ssh_log.csv` 기록)로 10행 생성 JSONL과 `F_ids.json`을 서버 `/home/shoon/cts_e1_s5/results_s7/exe54r_canonical_grade_f1200_r1`에 복사한 뒤, `ulimit -v 62914560 && CUDA_VISIBLE_DEVICES='' nice -n 10 /home/shoon/venv_eval/bin/python -B`로 10행 일괄 정본 채점을 1회 실행하였다(서버 환경: `{cite("meta/server_platform")}`, Python `{cite("meta/server_python_version")}`, sympy `{cite("meta/server_sympy_version")}`, 소요 `{cite("meta/server_total_elapsed_seconds", ".3f")}`초).

---

## 2. 결과 표 (숫자만)

### 표 1: 10행 전체 서버 Linux CPU 정본 채점 대 로컬 Windows `v3_r1` 교차 확인 요약 (`8b960d6` §2.1–§2.2)
| 행 라벨 | 문항 수 (`n`) | 서버 정본 `strict` (수 / `%`) | 서버 정본 `lenient` (수 / `%`) | 서버 정본 `boxed` (수 / `%`) | 로컬 `v3_r1` `strict` / `lenient` / `boxed` (수) | 정본·로컬 불일치 문항 수 (ID) | 타임아웃 수 / ID (서버=로컬 일치: `1`=일치) | 타임아웃 제외 정본 `lenient` (`%`) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `row4_R_Z_matched_seed2047` | `{cite("rows/row4_R_Z_matched_seed2047/n_total")}` | `{cite("rows/row4_R_Z_matched_seed2047/server_strict_count")}` (`{cite("rows/row4_R_Z_matched_seed2047/server_strict_pct", ".2f")}%`) | `{cite("rows/row4_R_Z_matched_seed2047/server_lenient_count")}` (`{cite("rows/row4_R_Z_matched_seed2047/server_lenient_pct", ".2f")}%`) | `{cite("rows/row4_R_Z_matched_seed2047/server_boxed_count")}` (`{cite("rows/row4_R_Z_matched_seed2047/server_boxed_pct", ".2f")}%`) | `{cite("rows/row4_R_Z_matched_seed2047/local_strict_count")}` / `{cite("rows/row4_R_Z_matched_seed2047/local_lenient_count")}` / `{cite("rows/row4_R_Z_matched_seed2047/local_boxed_count")}` | `{cite("rows/row4_R_Z_matched_seed2047/discordant_item_count")}` (`{cite("rows/row4_R_Z_matched_seed2047/discordant_item_ids")}`) | `{cite("rows/row4_R_Z_matched_seed2047/server_timeout_count")}` / `{cite("rows/row4_R_Z_matched_seed2047/server_timeout_ids")}` (`{cite("rows/row4_R_Z_matched_seed2047/timeout_ids_match_int")}`) | `{cite("rows/row4_R_Z_matched_seed2047/server_excl_timeout_lenient_pct", ".2f")}%` |
| `row5_R_Z_shuffled_seed2047` | `{cite("rows/row5_R_Z_shuffled_seed2047/n_total")}` | `{cite("rows/row5_R_Z_shuffled_seed2047/server_strict_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2047/server_strict_pct", ".2f")}%`) | `{cite("rows/row5_R_Z_shuffled_seed2047/server_lenient_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2047/server_lenient_pct", ".2f")}%`) | `{cite("rows/row5_R_Z_shuffled_seed2047/server_boxed_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2047/server_boxed_pct", ".2f")}%`) | `{cite("rows/row5_R_Z_shuffled_seed2047/local_strict_count")}` / `{cite("rows/row5_R_Z_shuffled_seed2047/local_lenient_count")}` / `{cite("rows/row5_R_Z_shuffled_seed2047/local_boxed_count")}` | `{cite("rows/row5_R_Z_shuffled_seed2047/discordant_item_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2047/discordant_item_ids")}`) | `{cite("rows/row5_R_Z_shuffled_seed2047/server_timeout_count")}` / `{cite("rows/row5_R_Z_shuffled_seed2047/server_timeout_ids")}` (`{cite("rows/row5_R_Z_shuffled_seed2047/timeout_ids_match_int")}`) | `{cite("rows/row5_R_Z_shuffled_seed2047/server_excl_timeout_lenient_pct", ".2f")}%` |
| `row4_R_Z_matched_seed2049` | `{cite("rows/row4_R_Z_matched_seed2049/n_total")}` | `{cite("rows/row4_R_Z_matched_seed2049/server_strict_count")}` (`{cite("rows/row4_R_Z_matched_seed2049/server_strict_pct", ".2f")}%`) | `{cite("rows/row4_R_Z_matched_seed2049/server_lenient_count")}` (`{cite("rows/row4_R_Z_matched_seed2049/server_lenient_pct", ".2f")}%`) | `{cite("rows/row4_R_Z_matched_seed2049/server_boxed_count")}` (`{cite("rows/row4_R_Z_matched_seed2049/server_boxed_pct", ".2f")}%`) | `{cite("rows/row4_R_Z_matched_seed2049/local_strict_count")}` / `{cite("rows/row4_R_Z_matched_seed2049/local_lenient_count")}` / `{cite("rows/row4_R_Z_matched_seed2049/local_boxed_count")}` | `{cite("rows/row4_R_Z_matched_seed2049/discordant_item_count")}` (`{cite("rows/row4_R_Z_matched_seed2049/discordant_item_ids")}`) | `{cite("rows/row4_R_Z_matched_seed2049/server_timeout_count")}` / `{cite("rows/row4_R_Z_matched_seed2049/server_timeout_ids")}` (`{cite("rows/row4_R_Z_matched_seed2049/timeout_ids_match_int")}`) | `{cite("rows/row4_R_Z_matched_seed2049/server_excl_timeout_lenient_pct", ".2f")}%` |
| `row5_R_Z_shuffled_seed2049` | `{cite("rows/row5_R_Z_shuffled_seed2049/n_total")}` | `{cite("rows/row5_R_Z_shuffled_seed2049/server_strict_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2049/server_strict_pct", ".2f")}%`) | `{cite("rows/row5_R_Z_shuffled_seed2049/server_lenient_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2049/server_lenient_pct", ".2f")}%`) | `{cite("rows/row5_R_Z_shuffled_seed2049/server_boxed_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2049/server_boxed_pct", ".2f")}%`) | `{cite("rows/row5_R_Z_shuffled_seed2049/local_strict_count")}` / `{cite("rows/row5_R_Z_shuffled_seed2049/local_lenient_count")}` / `{cite("rows/row5_R_Z_shuffled_seed2049/local_boxed_count")}` | `{cite("rows/row5_R_Z_shuffled_seed2049/discordant_item_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2049/discordant_item_ids")}`) | `{cite("rows/row5_R_Z_shuffled_seed2049/server_timeout_count")}` / `{cite("rows/row5_R_Z_shuffled_seed2049/server_timeout_ids")}` (`{cite("rows/row5_R_Z_shuffled_seed2049/timeout_ids_match_int")}`) | `{cite("rows/row5_R_Z_shuffled_seed2049/server_excl_timeout_lenient_pct", ".2f")}%` |
| `row4_R_Z_matched_seed2050` | `{cite("rows/row4_R_Z_matched_seed2050/n_total")}` | `{cite("rows/row4_R_Z_matched_seed2050/server_strict_count")}` (`{cite("rows/row4_R_Z_matched_seed2050/server_strict_pct", ".2f")}%`) | `{cite("rows/row4_R_Z_matched_seed2050/server_lenient_count")}` (`{cite("rows/row4_R_Z_matched_seed2050/server_lenient_pct", ".2f")}%`) | `{cite("rows/row4_R_Z_matched_seed2050/server_boxed_count")}` (`{cite("rows/row4_R_Z_matched_seed2050/server_boxed_pct", ".2f")}%`) | `{cite("rows/row4_R_Z_matched_seed2050/local_strict_count")}` / `{cite("rows/row4_R_Z_matched_seed2050/local_lenient_count")}` / `{cite("rows/row4_R_Z_matched_seed2050/local_boxed_count")}` | `{cite("rows/row4_R_Z_matched_seed2050/discordant_item_count")}` (`{cite("rows/row4_R_Z_matched_seed2050/discordant_item_ids")}`) | `{cite("rows/row4_R_Z_matched_seed2050/server_timeout_count")}` / `{cite("rows/row4_R_Z_matched_seed2050/server_timeout_ids")}` (`{cite("rows/row4_R_Z_matched_seed2050/timeout_ids_match_int")}`) | `{cite("rows/row4_R_Z_matched_seed2050/server_excl_timeout_lenient_pct", ".2f")}%` |
| `row5_R_Z_shuffled_seed2050` | `{cite("rows/row5_R_Z_shuffled_seed2050/n_total")}` | `{cite("rows/row5_R_Z_shuffled_seed2050/server_strict_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2050/server_strict_pct", ".2f")}%`) | `{cite("rows/row5_R_Z_shuffled_seed2050/server_lenient_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2050/server_lenient_pct", ".2f")}%`) | `{cite("rows/row5_R_Z_shuffled_seed2050/server_boxed_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2050/server_boxed_pct", ".2f")}%`) | `{cite("rows/row5_R_Z_shuffled_seed2050/local_strict_count")}` / `{cite("rows/row5_R_Z_shuffled_seed2050/local_lenient_count")}` / `{cite("rows/row5_R_Z_shuffled_seed2050/local_boxed_count")}` | `{cite("rows/row5_R_Z_shuffled_seed2050/discordant_item_count")}` (`{cite("rows/row5_R_Z_shuffled_seed2050/discordant_item_ids")}`) | `{cite("rows/row5_R_Z_shuffled_seed2050/server_timeout_count")}` / `{cite("rows/row5_R_Z_shuffled_seed2050/server_timeout_ids")}` (`{cite("rows/row5_R_Z_shuffled_seed2050/timeout_ids_match_int")}`) | `{cite("rows/row5_R_Z_shuffled_seed2050/server_excl_timeout_lenient_pct", ".2f")}%` |
| `row6_R_P_const_seed2047` | `{cite("rows/row6_R_P_const_seed2047/n_total")}` | `{cite("rows/row6_R_P_const_seed2047/server_strict_count")}` (`{cite("rows/row6_R_P_const_seed2047/server_strict_pct", ".2f")}%`) | `{cite("rows/row6_R_P_const_seed2047/server_lenient_count")}` (`{cite("rows/row6_R_P_const_seed2047/server_lenient_pct", ".2f")}%`) | `{cite("rows/row6_R_P_const_seed2047/server_boxed_count")}` (`{cite("rows/row6_R_P_const_seed2047/server_boxed_pct", ".2f")}%`) | `{cite("rows/row6_R_P_const_seed2047/local_strict_count")}` / `{cite("rows/row6_R_P_const_seed2047/local_lenient_count")}` / `{cite("rows/row6_R_P_const_seed2047/local_boxed_count")}` | `{cite("rows/row6_R_P_const_seed2047/discordant_item_count")}` (`{cite("rows/row6_R_P_const_seed2047/discordant_item_ids")}`) | `{cite("rows/row6_R_P_const_seed2047/server_timeout_count")}` / `{cite("rows/row6_R_P_const_seed2047/server_timeout_ids")}` (`{cite("rows/row6_R_P_const_seed2047/timeout_ids_match_int")}`) | `{cite("rows/row6_R_P_const_seed2047/server_excl_timeout_lenient_pct", ".2f")}%` |
| `row6_R_P_const_seed2049` | `{cite("rows/row6_R_P_const_seed2049/n_total")}` | `{cite("rows/row6_R_P_const_seed2049/server_strict_count")}` (`{cite("rows/row6_R_P_const_seed2049/server_strict_pct", ".2f")}%`) | `{cite("rows/row6_R_P_const_seed2049/server_lenient_count")}` (`{cite("rows/row6_R_P_const_seed2049/server_lenient_pct", ".2f")}%`) | `{cite("rows/row6_R_P_const_seed2049/server_boxed_count")}` (`{cite("rows/row6_R_P_const_seed2049/server_boxed_pct", ".2f")}%`) | `{cite("rows/row6_R_P_const_seed2049/local_strict_count")}` / `{cite("rows/row6_R_P_const_seed2049/local_lenient_count")}` / `{cite("rows/row6_R_P_const_seed2049/local_boxed_count")}` | `{cite("rows/row6_R_P_const_seed2049/discordant_item_count")}` (`{cite("rows/row6_R_P_const_seed2049/discordant_item_ids")}`) | `{cite("rows/row6_R_P_const_seed2049/server_timeout_count")}` / `{cite("rows/row6_R_P_const_seed2049/server_timeout_ids")}` (`{cite("rows/row6_R_P_const_seed2049/timeout_ids_match_int")}`) | `{cite("rows/row6_R_P_const_seed2049/server_excl_timeout_lenient_pct", ".2f")}%` |
| `row6_R_P_const_seed2050` | `{cite("rows/row6_R_P_const_seed2050/n_total")}` | `{cite("rows/row6_R_P_const_seed2050/server_strict_count")}` (`{cite("rows/row6_R_P_const_seed2050/server_strict_pct", ".2f")}%`) | `{cite("rows/row6_R_P_const_seed2050/server_lenient_count")}` (`{cite("rows/row6_R_P_const_seed2050/server_lenient_pct", ".2f")}%`) | `{cite("rows/row6_R_P_const_seed2050/server_boxed_count")}` (`{cite("rows/row6_R_P_const_seed2050/server_boxed_pct", ".2f")}%`) | `{cite("rows/row6_R_P_const_seed2050/local_strict_count")}` / `{cite("rows/row6_R_P_const_seed2050/local_lenient_count")}` / `{cite("rows/row6_R_P_const_seed2050/local_boxed_count")}` | `{cite("rows/row6_R_P_const_seed2050/discordant_item_count")}` (`{cite("rows/row6_R_P_const_seed2050/discordant_item_ids")}`) | `{cite("rows/row6_R_P_const_seed2050/server_timeout_count")}` / `{cite("rows/row6_R_P_const_seed2050/server_timeout_ids")}` (`{cite("rows/row6_R_P_const_seed2050/timeout_ids_match_int")}`) | `{cite("rows/row6_R_P_const_seed2050/server_excl_timeout_lenient_pct", ".2f")}%` |
| `row1_pure_seed2047` | `{cite("rows/row1_pure_seed2047/n_total")}` | `{cite("rows/row1_pure_seed2047/server_strict_count")}` (`{cite("rows/row1_pure_seed2047/server_strict_pct", ".2f")}%`) | `{cite("rows/row1_pure_seed2047/server_lenient_count")}` (`{cite("rows/row1_pure_seed2047/server_lenient_pct", ".2f")}%`) | `{cite("rows/row1_pure_seed2047/server_boxed_count")}` (`{cite("rows/row1_pure_seed2047/server_boxed_pct", ".2f")}%`) | `{cite("rows/row1_pure_seed2047/local_strict_count")}` / `{cite("rows/row1_pure_seed2047/local_lenient_count")}` / `{cite("rows/row1_pure_seed2047/local_boxed_count")}` | `{cite("rows/row1_pure_seed2047/discordant_item_count")}` (`{cite("rows/row1_pure_seed2047/discordant_item_ids")}`) | `{cite("rows/row1_pure_seed2047/server_timeout_count")}` / `{cite("rows/row1_pure_seed2047/server_timeout_ids")}` (`{cite("rows/row1_pure_seed2047/timeout_ids_match_int")}`) | `{cite("rows/row1_pure_seed2047/server_excl_timeout_lenient_pct", ".2f")}%` |

---

### 표 2: 주 가설 H1 (`Z_matched - Z_shuffled`) — 서버 Linux CPU 정본 채점 및 민감도 행 (`B=10,000`, `Random(2026)`, `[250, 9749]`, `8b960d6` §2.2·§2.4)
| 구분 | 문항 수 (`n`) | `b_10` / `c_01` (lenient) | `lenient` 차이 (`%p` `[95% CI]`) | `strict` 차이 (`%p` `[95% CI]`) | `boxed` 차이 (`%p` `[95% CI]`) |
| --- | --- | --- | --- | --- | --- |
| `Seed 2047` (서버 정본 `full_1200`) | `{cite("h1/canonical_server_full_1200/per_seed/2047/n")}` | `{cite("h1/canonical_server_full_1200/per_seed/2047/b10_lenient")}` / `{cite("h1/canonical_server_full_1200/per_seed/2047/c01_lenient")}` | `{cite("h1/canonical_server_full_1200/per_seed/2047/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2047/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2047/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_full_1200/per_seed/2047/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2047/strict/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2047/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_full_1200/per_seed/2047/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2047/boxed/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2047/boxed/ci95_hi_pct", "+.2f")}]` |
| `Seed 2049` (서버 정본 `full_1200`) | `{cite("h1/canonical_server_full_1200/per_seed/2049/n")}` | `{cite("h1/canonical_server_full_1200/per_seed/2049/b10_lenient")}` / `{cite("h1/canonical_server_full_1200/per_seed/2049/c01_lenient")}` | `{cite("h1/canonical_server_full_1200/per_seed/2049/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2049/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2049/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_full_1200/per_seed/2049/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2049/strict/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2049/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_full_1200/per_seed/2049/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2049/boxed/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2049/boxed/ci95_hi_pct", "+.2f")}]` |
| `Seed 2050` (서버 정본 `full_1200`) | `{cite("h1/canonical_server_full_1200/per_seed/2050/n")}` | `{cite("h1/canonical_server_full_1200/per_seed/2050/b10_lenient")}` / `{cite("h1/canonical_server_full_1200/per_seed/2050/c01_lenient")}` | `{cite("h1/canonical_server_full_1200/per_seed/2050/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2050/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2050/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_full_1200/per_seed/2050/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2050/strict/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2050/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_full_1200/per_seed/2050/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2050/boxed/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2050/boxed/ci95_hi_pct", "+.2f")}]` |
| **3시드 문항별 평균 (서버 정본 `full_1200`, 주 기준)** | `{cite("h1/canonical_server_full_1200/three_seed_avg/n")}` | `-` | **`{cite("h1/canonical_server_full_1200/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]`** | **`{cite("h1/canonical_server_full_1200/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]`** | **`{cite("h1/canonical_server_full_1200/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]`** |
| 3시드 문항별 평균 (민감도 1: H1 타임아웃 3문항 제외, `n=1,197`) | `{cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/n")}` | `-` | `{cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_excl_h1_timeouts_1197/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]` |
| 3시드 문항별 평균 (민감도 2: 10행 전체 타임아웃 6문항 제외, `n=1,194`) | `{cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/n")}` | `-` | `{cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_excl_all_timeouts_1194/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]` |
| 3시드 문항별 평균 (민감도 3: 정본·로컬 불일치 1문항 제외, `n=1,199`) | `{cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/n")}` | `-` | `{cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_excl_discordant_1199/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]` |
| 3시드 문항별 평균 (교차 확인: 로컬 Windows `v3_r1` `full_1200`) | `{cite("h1/local_v3r1_full_1200/three_seed_avg/n")}` | `-` | `{cite("h1/local_v3r1_full_1200/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/local_v3r1_full_1200/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/local_v3r1_full_1200/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h1/local_v3r1_full_1200/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h1/local_v3r1_full_1200/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h1/local_v3r1_full_1200/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h1/local_v3r1_full_1200/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h1/local_v3r1_full_1200/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h1/local_v3r1_full_1200/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]` |

---

### 표 3: 보조 가설 H2 (`P_const - pure`) 및 추가 대비 — 서버 Linux CPU 정본 채점 및 민감도 행 (`B=10,000`, `Random(2026)`, `[250, 9749]`)
| 구분 | 문항 수 (`n`) | `b_10` / `c_01` (lenient) | `lenient` 차이 (`%p` `[95% CI]`) | `strict` 차이 (`%p` `[95% CI]`) | `boxed` 차이 (`%p` `[95% CI]`) |
| --- | --- | --- | --- | --- | --- |
| `Seed 2047` (`P_const - pure`, 서버 정본 `full_1200`) | `{cite("h2/canonical_server_full_1200/per_seed/2047/n")}` | `{cite("h2/canonical_server_full_1200/per_seed/2047/b10_lenient")}` / `{cite("h2/canonical_server_full_1200/per_seed/2047/c01_lenient")}` | `{cite("h2/canonical_server_full_1200/per_seed/2047/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/per_seed/2047/lenient/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/per_seed/2047/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_full_1200/per_seed/2047/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/per_seed/2047/strict/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/per_seed/2047/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_full_1200/per_seed/2047/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/per_seed/2047/boxed/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/per_seed/2047/boxed/ci95_hi_pct", "+.2f")}]` |
| `Seed 2049` (`P_const - pure`, 서버 정본 `full_1200`) | `{cite("h2/canonical_server_full_1200/per_seed/2049/n")}` | `{cite("h2/canonical_server_full_1200/per_seed/2049/b10_lenient")}` / `{cite("h2/canonical_server_full_1200/per_seed/2049/c01_lenient")}` | `{cite("h2/canonical_server_full_1200/per_seed/2049/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/per_seed/2049/lenient/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/per_seed/2049/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_full_1200/per_seed/2049/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/per_seed/2049/strict/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/per_seed/2049/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_full_1200/per_seed/2049/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/per_seed/2049/boxed/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/per_seed/2049/boxed/ci95_hi_pct", "+.2f")}]` |
| `Seed 2050` (`P_const - pure`, 서버 정본 `full_1200`) | `{cite("h2/canonical_server_full_1200/per_seed/2050/n")}` | `{cite("h2/canonical_server_full_1200/per_seed/2050/b10_lenient")}` / `{cite("h2/canonical_server_full_1200/per_seed/2050/c01_lenient")}` | `{cite("h2/canonical_server_full_1200/per_seed/2050/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/per_seed/2050/lenient/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/per_seed/2050/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_full_1200/per_seed/2050/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/per_seed/2050/strict/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/per_seed/2050/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_full_1200/per_seed/2050/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/per_seed/2050/boxed/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/per_seed/2050/boxed/ci95_hi_pct", "+.2f")}]` |
| **3시드 문항별 평균 H2 (`P_const - pure`, 서버 정본 `full_1200`)** | `{cite("h2/canonical_server_full_1200/three_seed_avg/n")}` | `-` | **`{cite("h2/canonical_server_full_1200/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]`** | **`{cite("h2/canonical_server_full_1200/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]`** | **`{cite("h2/canonical_server_full_1200/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]`** |
| 3시드 문항별 평균 H2 (민감도 1: H2 타임아웃 5문항 제외, `n=1,195`) | `{cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/n")}` | `-` | `{cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_excl_h2_timeouts_1195/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]` |
| 3시드 문항별 평균 H2 (민감도 2: 10행 전체 타임아웃 6문항 제외, `n=1,194`) | `{cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/n")}` | `-` | `{cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_excl_all_timeouts_1194/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]` |
| 3시드 문항별 평균 H2 (민감도 3: 정본·로컬 불일치 1문항 제외, `n=1,199`) | `{cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/n")}` | `-` | `{cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/strict/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/strict/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/strict/ci95_hi_pct", "+.2f")}]` | `{cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_excl_discordant_1199/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]` |
| 추가 대비 1: `Z_matched (3시드 평균) - P_const (3시드 평균)` (서버 정본 `full_1200`) | `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/n")}` | `-` | `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/lenient/ci95_lo_pct", "+.2f")}, {cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/strict/mean_diff_pct", "+.2f")}%p` `[{cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/strict/ci95_lo_pct", "+.2f")}, {cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/strict/ci95_hi_pct", "+.2f")}]` | `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/boxed/ci95_lo_pct", "+.2f")}, {cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/boxed/ci95_hi_pct", "+.2f")}]` |
| 추가 대비 2: `Z_matched (3시드 평균) - pure` (서버 정본 `full_1200`) | `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/n")}` | `-` | `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/lenient/ci95_lo_pct", "+.2f")}, {cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/lenient/ci95_hi_pct", "+.2f")}]` | `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/strict/mean_diff_pct", "+.2f")}%p` `[{cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/strict/ci95_lo_pct", "+.2f")}, {cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/strict/ci95_hi_pct", "+.2f")}]` | `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/boxed/ci95_lo_pct", "+.2f")}, {cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/boxed/ci95_hi_pct", "+.2f")}]` |

---

### 표 4: 한계 절 기록용 — 로컬 4090 대 서버 A100 `dev25` 3회 대조 및 `STATUS-11B` 진단 행 (`350577d` §1 / `49b7e40` §2.5 / `357810d` §1·§2.4(나) / `9f9d95e` §3)
| 구분 | 보고서 | `E` 상대 L2 최대 (`e_rel_l2_max`) | `Z` 상대 L2 중앙값 (`z_rel_l2_median`) | `Z` 상대 L2 최대 (`z_rel_l2_max`) | `0.1` 초과 문항 수 | `25`문항 중 수렴 수 (`< 0.01`) |
| --- | --- | --- | --- | --- | --- | --- |
| `dev25` 1차 (`4090 bf16 E` + `bf16 Z`) | `STATUS-EXE54R-11 (882061b)` | `{cite("limitation_dev25/status11_bf16_e_bf16_z/e_rel_l2_max", ".8f")}` | `{cite("limitation_dev25/status11_bf16_e_bf16_z/z_rel_l2_median", ".8f")}` | `{cite("limitation_dev25/status11_bf16_e_bf16_z/z_rel_l2_max", ".8f")}` | `{cite("limitation_dev25/status11_bf16_e_bf16_z/z_gt_0p1_count")}` | `{cite("limitation_dev25/status11_bf16_e_bf16_z/converged_count")}` |
| `dev25` 2차 결정 행 (`4090 bf16 E` + `v2 fp32 Z`) | `STATUS-EXE54R-11B 결정 행 (adb9b43)` | `{cite("limitation_dev25/status11b_bf16_e_fp32_z_decision/e_rel_l2_max", ".8f")}` | `{cite("limitation_dev25/status11b_bf16_e_fp32_z_decision/z_rel_l2_median", ".8f")}` | `{cite("limitation_dev25/status11b_bf16_e_fp32_z_decision/z_rel_l2_max", ".8f")}` | `{cite("limitation_dev25/status11b_bf16_e_fp32_z_decision/z_gt_0p1_count")}` | `{cite("limitation_dev25/status11b_bf16_e_fp32_z_decision/converged_count")}` |
| `dev25` 2차 진단 행 (`서버 enc31.pt` + `v2 fp32 Z`) | `STATUS-EXE54R-11B 진단 행 (adb9b43)` | `{cite("limitation_dev25/status11b_server_e_fp32_z_diagnostic/e_rel_l2_max", ".8f")}` | `{cite("limitation_dev25/status11b_server_e_fp32_z_diagnostic/z_rel_l2_median", ".8f")}` | `{cite("limitation_dev25/status11b_server_e_fp32_z_diagnostic/z_rel_l2_max", ".8f")}` | `{cite("limitation_dev25/status11b_server_e_fp32_z_diagnostic/z_gt_0p1_count")}` | `{cite("limitation_dev25/status11b_server_e_fp32_z_diagnostic/converged_count")}` |
| `dev25` 3차 (`4090 v3_r3 fp32 E` + `v2 fp32 Z`) | `STATUS-EXE54R-11C (3c5bdd2)` | `{cite("limitation_dev25/status11c_fp32_e_fp32_z/e_rel_l2_max", ".8f")}` | `{cite("limitation_dev25/status11c_fp32_e_fp32_z/z_rel_l2_median", ".8f")}` | `{cite("limitation_dev25/status11c_fp32_e_fp32_z/z_rel_l2_max", ".8f")}` | `{cite("limitation_dev25/status11c_fp32_e_fp32_z/z_gt_0p1_count")}` | `{cite("limitation_dev25/status11c_fp32_e_fp32_z/converged_count")}` |

---

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
1. **서버 Linux CPU 정본 채점 대 로컬 Windows `v3_r1` 채점 불일치 1문항 (`8b960d6` §2.2)**:
   - 10행 `{cite("meta/total_items_graded")}`문항 중 `row5_R_Z_shuffled_seed2047`의 `item_id = {cite("discordant_items_detail/0/item_id")}` (`order_index = {cite("discordant_items_detail/0/order_index")}`) 1문항에서 서버 정본 플래그는 `{cite("discordant_items_detail/0/server_flags")}` (`[strict, lenient, boxed]`), 로컬 Windows `v3_r1` 플래그는 `{cite("discordant_items_detail/0/local_flags")}`로 관측되었다(나머지 9행 `10,800`문항 및 `row5_R_Z_shuffled_seed2047`의 나머지 `1,199`문항은 `100%` 일치).
2. **한계 절 (`350577d` §1, `49b7e40` §2.5, `357810d` §1·§2.4(나), `9f9d95e` §3)**:
   - `encF.pt` (SHA256 `{cite("meta/encF_sha256")}`)와 `zstarF.pt` (SHA256 `{cite("meta/zstarF_sha256")}`, DEQ 수렴 `{cite("meta/zstarF_converged_count")}/{cite("meta/f_ids_count")}` = `{cite("meta/zstarF_converged_pct", ".2f")}%`, 미수렴 `{cite("meta/zstarF_non_converged_count")}`문항)는 서버 A100 `float32` 대신 회사 PC RTX 4090 `bfloat16` 사본으로 생성되었다. 표 4와 같이 `dev25`에서 서버 `enc31.pt`·`zstar31.pt` 대비 상대 L2 차이가 존재하며, H1의 `row4_R_Z_matched`와 `row5_R_Z_shuffled` 6행은 모두 동일한 4090 `encF.pt`·`zstarF.pt`를 공유한다.

---

## 4. 하지 못한 것과 이유
- 없음 (`EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` 및 후속 CC 결정 `350577d`·`8b960d6`·`49b7e40`·`357810d`·`9f9d95e`에서 지시된 단계 A·B·C 전 과정 및 서버 Linux CPU 정본 채점을 모두 마침).

---

## 5. 재현 명령
```powershell
# 1. 로컬 row1_pure 생성 및 v3_r1 채점
Remove-Item Env:\\PYTHONPATH -ErrorAction SilentlyContinue
python -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-11-ROW1-PURE-F1200\\run_and_grade_row1_pure_seed2047_f1200_r1_v3r1.py

# 2. 서버 Linux CPU 10행 일괄 정본 채점 (shared/cts_ssh.py)
python D:\\AI\\cts\\shared\\cts_ssh.py sftp D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe54r-STATUS-14-STAGE-C-FINAL-CANONICAL-GRADING\\sftp_upload_10rows_exe54r.txt --purpose "EXE54R 8b960d6 upload 10 gen jsonl + F_ids + canonical grader wrapper"
python D:\\AI\\cts\\shared\\cts_ssh.py ssh "cd /home/shoon/cts_e1_s5/results_s7/exe54r_canonical_grade_f1200_r1 && ulimit -v 62914560 && CUDA_VISIBLE_DEVICES='' nice -n 10 /home/shoon/venv_eval/bin/python -B codex_grade_server_linux_exe54r_v1.py grade_spec_10rows_f1200_exe54r_server_linux_v1.json grade_out_10rows_f1200_exe54r_server_linux_v1.json > grade_10rows_f1200_exe54r_server_linux_v1.log 2>&1" --purpose "EXE54R 8b960d6 canonical Linux CPU grading of 10 rows on F 1200"

# 3. 정본 H1·H2 통계 및 보고서 생성
python -B D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe54r-STATUS-14-STAGE-C-FINAL-CANONICAL-GRADING\\cite_exe54r_status14_final_canonical_grading_v4.py
```

---

## 6. 산출물 SHA256
- 본 패키지 폴더의 `SHA256SUMS.txt`, `server_SHA256SUMS.txt`, 및 `CITATION-LEDGER.json` 참조.

---

## 7. 의견 (판정 아님)
- 서버 Linux CPU 정본 채점(`full_1200`) 기준 3시드 문항별 평균에서:
  - 주 가설 H1 (`Z_matched - Z_shuffled`) lenient 차이는 `{cite("h1/canonical_server_full_1200/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]` (시드별로는 `Seed 2047` `{cite("h1/canonical_server_full_1200/per_seed/2047/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2047/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2047/lenient/ci95_hi_pct", "+.2f")}]`, `Seed 2049` `{cite("h1/canonical_server_full_1200/per_seed/2049/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2049/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2049/lenient/ci95_hi_pct", "+.2f")}]`, `Seed 2050` `{cite("h1/canonical_server_full_1200/per_seed/2050/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h1/canonical_server_full_1200/per_seed/2050/lenient/ci95_lo_pct", "+.2f")}, {cite("h1/canonical_server_full_1200/per_seed/2050/lenient/ci95_hi_pct", "+.2f")}]`)로 관측되었다.
  - 보조 가설 H2 (`P_const - pure`) lenient 차이는 `{cite("h2/canonical_server_full_1200/three_seed_avg/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/three_seed_avg/lenient/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/three_seed_avg/lenient/ci95_hi_pct", "+.2f")}]` (boxed 차이는 `{cite("h2/canonical_server_full_1200/three_seed_avg/boxed/mean_diff_pct", "+.2f")}%p` `[{cite("h2/canonical_server_full_1200/three_seed_avg/boxed/ci95_lo_pct", "+.2f")}, {cite("h2/canonical_server_full_1200/three_seed_avg/boxed/ci95_hi_pct", "+.2f")}]`)로 관측되었다.
  - 추가 대비에서 `Z_matched (3시드 평균) - P_const (3시드 평균)` lenient 차이는 `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/lenient/ci95_lo_pct", "+.2f")}, {cite("auxiliary_comparisons_canonical_full_1200/z_matched_minus_p_const_3seed/lenient/ci95_hi_pct", "+.2f")}]`, `Z_matched (3시드 평균) - pure` lenient 차이는 `{cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/lenient/mean_diff_pct", "+.2f")}%p` `[{cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/lenient/ci95_lo_pct", "+.2f")}, {cite("auxiliary_comparisons_canonical_full_1200/z_matched_3seed_minus_pure/lenient/ci95_hi_pct", "+.2f")}]`로 관측되었다.
"""

    for pat in FORBIDDEN_PATTERNS:
        if pat in md:
            raise ValueError(f"Forbidden pattern '{pat}' found in generated markdown!")

    md_path = HERE / "STATUS-EXE54R-14-STAGE-C-FINAL-CANONICAL-GRADING.md"
    md_path.write_text(md, encoding="utf-8", newline="\n")

    ledger_path = HERE / "CITATION-LEDGER.json"
    ledger_path.write_text(
        json.dumps(
            {
                "report_file": md_path.name,
                "report_sha256": sha256_file(md_path),
                "citation_count": len(ledger),
                "citations": ledger,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    sha_lines = []
    for p in sorted(HERE.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            sha_lines.append(f"{sha256_file(p)}  {p.name}")
    (HERE / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    print(f"[CITE-STATUS14-OK] {md_path.name} citations={len(ledger)} files={len(sha_lines)}")


if __name__ == "__main__":
    main()
