#!/usr/bin/env python3
"""Execute CC 882061b & 49b7e40 §2.1-2.3 on local RTX 4090:
1. Generate unified diffs for harness_A_v1_exe54r_v2_fp32_layer31.py and g2v13_enc_zstar_run_r3_exe54r_v3_v2_fp32_layer31.py.
2. Decision Row (§2.2): Run dev25 Z once with v2 harness using STATUS-11's enc_dev25_4090_v3r2.pt (fe08ecfb...).
3. Diagnostic Row (§2.3): Run dev25 Z once with v2 harness using reference enc31.pt (576cb980...).
4. Compare both against reference zstar31.pt (698a5f32...) and record full per-item metrics, stop condition checks,
   module dtype audit, and checkpoint layer-31 dtype audit to dev25_v2_fp32_comparison_summary.json.
"""
import difflib
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
import torch

STATUS11B_DIR = Path(r"D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-11B-STAGE-B-4090-DEV25-FP32-V2")
STATUS9C_DIR = Path(r"D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP")
STATUS7_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7-STAGE-B-SHARDS-PREP")
OUT_DIR = Path(r"D:\AI\cts_step3_local\exe54r_stage_b_4090\dev25_v2_fp32")
REF_DIR = Path(r"D:\AI\cts_step3_local\ref_inputs")

ORIG_HARNESS_FP32 = Path(r"D:\AI\cts_step3_local\exe54r_inputs\harness_A_v1.py")
BF16_HARNESS = STATUS9C_DIR / "harness_A_v1_exe54r_bf16.py"
V2_HARNESS = STATUS11B_DIR / "harness_A_v1_exe54r_v2_fp32_layer31.py"

ORIG_Z_SCRIPT = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc21\g2v13_enc_zstar_run_r3.py")
BF16_Z_SCRIPT = STATUS9C_DIR / "g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py"
V2_Z_SCRIPT = STATUS11B_DIR / "g2v13_enc_zstar_run_r3_exe54r_v3_v2_fp32_layer31.py"

HELPER_SCRIPT = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc_r2\enc_helpers.py")
DEV25_ITEMS = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\dev25_ids.json")
ENC_STATUS11 = Path(r"D:\AI\cts_step3_local\exe54r_stage_b_4090\dev25\enc_dev25_4090_v3r2.pt")
REF_ENC31 = Path(r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21\enc31.pt")
REF_ZSTAR31 = Path(r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21b\zstar31.pt")
BF16_ZSTAR_STATUS11 = Path(r"D:\AI\cts_step3_local\exe54r_stage_b_4090\dev25\zstar_dev25_4090_bf16.pt")

EXPECTED_ENC_STATUS11_SHA = "fe08ecfba579c6262d62a3e3ba77c12d211629c1dbc0dc785b0a0bfa8be2b588"
EXPECTED_REF_ENC31_SHA = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d"
EXPECTED_REF_ZSTAR31_SHA = "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d"
EXPECTED_BF16_ZSTAR_STATUS11_SHA = "de073ce511577101a7a7ba94de626c1d219abc9349ab2a59d1f208593ab300a8"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_unified_diff(src: Path, dst: Path, diff_out: Path) -> str:
    a_lines = src.read_text(encoding="utf-8").splitlines(keepends=True)
    b_lines = dst.read_text(encoding="utf-8").splitlines(keepends=True)
    diff_lines = list(
        difflib.unified_diff(
            a_lines,
            b_lines,
            fromfile=src.name,
            tofile=dst.name,
            n=3,
        )
    )
    diff_out.write_text("".join(diff_lines), encoding="utf-8")
    return sha256_file(diff_out)


def quantile(vals, q):
    s = sorted(vals)
    if not s:
        return 0.0
    pos = (len(s) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(s[lo])
    return float(s[lo] * (hi - pos) + s[hi] * (pos - lo))


def evaluate_z_against_ref(z_out_path: Path, ref_z: dict, ref_e: dict, enc_used: dict, items: list[int]) -> dict:
    z_new = torch.load(z_out_path, map_location="cpu", weights_only=False)
    meta_path = Path(str(z_out_path) + ".meta.json")
    meta_doc = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}

    per_item = []
    e_rel_l2_list = []
    z_rel_l2_list = []
    z_cos_list = []
    non_finite_e_count = 0
    non_finite_z_count = 0
    conv_count_4090 = 0
    conv_count_ref = 0
    z_rel_l2_gt_0p1_items = []

    for q in items:
        qk = f"q{q:04d}"
        e_4090 = enc_used[qk]["z_src"].float()
        e_ref = ref_e[qk]["z_src"].float()
        z_4090 = z_new[qk]["z_star"].float()
        z_ref = ref_z[qk]["z_star"].float()

        e_finite = bool(torch.isfinite(e_4090).all().item())
        z_finite = bool(torch.isfinite(z_4090).all().item())
        if not e_finite:
            non_finite_e_count += 1
        if not z_finite:
            non_finite_z_count += 1

        e_diff_norm = float(torch.norm(e_4090 - e_ref).item())
        e_ref_norm = float(torch.norm(e_ref).item())
        e_4090_norm = float(torch.norm(e_4090).item())
        e_rel_l2 = e_diff_norm / max(e_ref_norm, 1e-12)
        e_cos = float(
            torch.nn.functional.cosine_similarity(
                e_4090.reshape(1, -1), e_ref.reshape(1, -1)
            ).item()
        )

        z_diff_norm = float(torch.norm(z_4090 - z_ref).item())
        z_ref_norm = float(torch.norm(z_ref).item())
        z_4090_norm = float(torch.norm(z_4090).item())
        z_rel_l2 = z_diff_norm / max(z_ref_norm, 1e-12)
        z_cos = float(
            torch.nn.functional.cosine_similarity(
                z_4090.reshape(1, -1), z_ref.reshape(1, -1)
            ).item()
        )

        r_1000_4090 = float(z_new[qk]["r_1000"])
        r_lowest_4090 = float(z_new[qk]["r_lowest"])
        k_star_4090 = int(z_new[qk]["k_star"])

        r_1000_ref = float(ref_z[qk]["r_1000"])
        r_lowest_ref = float(ref_z[qk]["r_lowest"])
        k_star_ref = int(ref_z[qk]["k_star"])

        conv_4090 = bool(r_1000_4090 < 1e-2)
        conv_ref = bool(r_1000_ref < 1e-2)
        if conv_4090:
            conv_count_4090 += 1
        if conv_ref:
            conv_count_ref += 1

        if z_rel_l2 > 0.1:
            z_rel_l2_gt_0p1_items.append({"item": qk, "z_rel_l2": z_rel_l2})

        e_rel_l2_list.append(e_rel_l2)
        z_rel_l2_list.append(z_rel_l2)
        z_cos_list.append(z_cos)

        per_item.append(
            {
                "item": qk,
                "q_id": q,
                "e_finite": e_finite,
                "e_4090_norm": e_4090_norm,
                "e_ref_norm": e_ref_norm,
                "e_diff_norm": e_diff_norm,
                "e_rel_l2": e_rel_l2,
                "e_cos": e_cos,
                "z_finite": z_finite,
                "z_4090_norm": z_4090_norm,
                "z_ref_norm": z_ref_norm,
                "z_diff_norm": z_diff_norm,
                "z_rel_l2": z_rel_l2,
                "z_cos": z_cos,
                "r_1000_4090": r_1000_4090,
                "r_lowest_4090": r_lowest_4090,
                "k_star_4090": k_star_4090,
                "conv_4090_lt_1e2": conv_4090,
                "r_1000_ref": r_1000_ref,
                "r_lowest_ref": r_lowest_ref,
                "k_star_ref": k_star_ref,
                "conv_ref_lt_1e2": conv_ref,
            }
        )

    conv_fail_4090 = len(items) - conv_count_4090
    stop_non_finite = (non_finite_e_count > 0) or (non_finite_z_count > 0)
    stop_conv_fail = conv_fail_4090 > 5
    stop_z_rel_l2 = len(z_rel_l2_gt_0p1_items) > 0
    any_stop = stop_non_finite or stop_conv_fail or stop_z_rel_l2

    return {
        "out_pt": str(z_out_path),
        "out_sha256": sha256_file(z_out_path),
        "meta_json": str(meta_path),
        "meta_sha256": sha256_file(meta_path) if meta_path.is_file() else "",
        "n_items": len(items),
        "non_finite_e_count": non_finite_e_count,
        "non_finite_z_count": non_finite_z_count,
        "conv_count_4090_lt_1e2": conv_count_4090,
        "conv_fail_4090_ge_1e2": conv_fail_4090,
        "conv_count_ref_lt_1e2": conv_count_ref,
        "conv_fail_ref_ge_1e2": len(items) - conv_count_ref,
        "e_rel_l2_min": float(min(e_rel_l2_list)),
        "e_rel_l2_median": quantile(e_rel_l2_list, 0.5),
        "e_rel_l2_p95": quantile(e_rel_l2_list, 0.95),
        "e_rel_l2_max": float(max(e_rel_l2_list)),
        "e_rel_l2_mean": float(sum(e_rel_l2_list) / len(e_rel_l2_list)),
        "z_rel_l2_min": float(min(z_rel_l2_list)),
        "z_rel_l2_median": quantile(z_rel_l2_list, 0.5),
        "z_rel_l2_p95": quantile(z_rel_l2_list, 0.95),
        "z_rel_l2_max": float(max(z_rel_l2_list)),
        "z_rel_l2_mean": float(sum(z_rel_l2_list) / len(z_rel_l2_list)),
        "z_cos_min": float(min(z_cos_list)),
        "z_cos_median": quantile(z_cos_list, 0.5),
        "z_cos_max": float(max(z_cos_list)),
        "z_rel_l2_gt_0p1_count": len(z_rel_l2_gt_0p1_items),
        "z_rel_l2_gt_0p1_items": z_rel_l2_gt_0p1_items,
        "stop_conditions": {
            "stop_1_non_finite": stop_non_finite,
            "stop_2_conv_fail_gt_5": stop_conv_fail,
            "stop_3_z_rel_l2_gt_0p1": stop_z_rel_l2,
            "any_stop_triggered": any_stop,
        },
        "deq_fp32_module_audit": meta_doc.get("deq_fp32_module_audit", []),
        "checkpoint_layer31_dtype_audit": meta_doc.get("checkpoint_layer31_dtype_audit", {}),
        "per_item": per_item,
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    STATUS11B_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Verify input SHAs
    enc_s11_sha = sha256_file(ENC_STATUS11)
    ref_enc31_sha = sha256_file(REF_ENC31)
    ref_zstar31_sha = sha256_file(REF_ZSTAR31)
    bf16_z_sha = sha256_file(BF16_ZSTAR_STATUS11)
    if enc_s11_sha != EXPECTED_ENC_STATUS11_SHA:
        raise RuntimeError(f"ENC_STATUS11 SHA mismatch: {enc_s11_sha}")
    if ref_enc31_sha != EXPECTED_REF_ENC31_SHA:
        raise RuntimeError(f"REF_ENC31 SHA mismatch: {ref_enc31_sha}")
    if ref_zstar31_sha != EXPECTED_REF_ZSTAR31_SHA:
        raise RuntimeError(f"REF_ZSTAR31 SHA mismatch: {ref_zstar31_sha}")
    if bf16_z_sha != EXPECTED_BF16_ZSTAR_STATUS11_SHA:
        raise RuntimeError(f"BF16_ZSTAR_STATUS11 SHA mismatch: {bf16_z_sha}")

    # 2. Generate unified diffs
    diff1 = STATUS11B_DIR / "harness_A_v1_vs_v2_fp32_layer31.diff"
    diff2 = STATUS11B_DIR / "harness_bf16_vs_v2_fp32_layer31.diff"
    diff3 = STATUS11B_DIR / "g2v13_enc_zstar_run_r3_vs_v2_fp32_layer31.diff"
    diff4 = STATUS11B_DIR / "g2v13_bf16_vs_v2_fp32_layer31.diff"
    diff1_sha = write_unified_diff(ORIG_HARNESS_FP32, V2_HARNESS, diff1)
    diff2_sha = write_unified_diff(BF16_HARNESS, V2_HARNESS, diff2)
    diff3_sha = write_unified_diff(ORIG_Z_SCRIPT, V2_Z_SCRIPT, diff3)
    diff4_sha = write_unified_diff(BF16_Z_SCRIPT, V2_Z_SCRIPT, diff4)

    items_doc = json.loads(DEV25_ITEMS.read_text(encoding="utf-8"))
    items = [int(x) for x in (items_doc["indices"] if isinstance(items_doc, dict) else items_doc)]

    # 3. Decision Row (§2.2): Run dev25 Z once with v2 harness using STATUS-11's enc_dev25_4090_v3r2.pt
    z_decision_out = OUT_DIR / "zstar_dev25_4090_v2_fp32_decision.pt"
    z_decision_log = OUT_DIR / "zstar_dev25_4090_v2_fp32_decision_r5.log"
    t0_dec = time.time()
    if not z_decision_out.exists():
        cmd_dec = [
            sys.executable,
            str(V2_Z_SCRIPT),
            "--items",
            str(DEV25_ITEMS),
            "--f_ids_json",
            str(DEV25_ITEMS),
            "--enc",
            str(ENC_STATUS11),
            "--helper",
            str(HELPER_SCRIPT),
            "--out",
            str(z_decision_out),
            "--max_nfe",
            "1000",
            "--device",
            "cuda:0",
            "--chunk",
            "25",
            "--shard_id",
            "dev25_4090_v2_fp32_decision",
            "--scale_s",
            "2.513243087120274",
        ]
        print(f"[DECISION-ROW] Running: {' '.join(cmd_dec)}", flush=True)
        with z_decision_log.open("w", encoding="utf-8") as lf:
            proc = subprocess.run(cmd_dec, stdout=lf, stderr=subprocess.STDOUT, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"Decision row failed with rc={proc.returncode}")
    dec_elapsed = time.time() - t0_dec
    print(f"[DECISION-ROW] Done in {dec_elapsed:.2f}s", flush=True)

    # 4. Diagnostic Row (§2.3): Run dev25 Z once with v2 harness using reference enc31.pt
    z_diag_out = OUT_DIR / "zstar_dev25_4090_v2_fp32_diag_ref_enc31.pt"
    z_diag_log = OUT_DIR / "zstar_dev25_4090_v2_fp32_diag_ref_enc31.log"
    t0_diag = time.time()
    if not z_diag_out.exists():
        cmd_diag = [
            sys.executable,
            str(V2_Z_SCRIPT),
            "--items",
            str(DEV25_ITEMS),
            "--f_ids_json",
            str(DEV25_ITEMS),
            "--enc",
            str(REF_ENC31),
            "--helper",
            str(HELPER_SCRIPT),
            "--out",
            str(z_diag_out),
            "--max_nfe",
            "1000",
            "--device",
            "cuda:0",
            "--chunk",
            "25",
            "--shard_id",
            "dev25_4090_v2_fp32_diag_ref_enc31",
            "--scale_s",
            "2.513243087120274",
        ]
        print(f"[DIAG-ROW] Running: {' '.join(cmd_diag)}", flush=True)
        with z_diag_log.open("w", encoding="utf-8") as lf:
            proc = subprocess.run(cmd_diag, stdout=lf, stderr=subprocess.STDOUT, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"Diagnostic row failed with rc={proc.returncode}")
    diag_elapsed = time.time() - t0_diag
    print(f"[DIAG-ROW] Done in {diag_elapsed:.2f}s", flush=True)

    # 5. Evaluate both rows against reference zstar31.pt
    ref_e = torch.load(REF_ENC31, map_location="cpu", weights_only=False)
    ref_z = torch.load(REF_ZSTAR31, map_location="cpu", weights_only=False)
    enc_s11 = torch.load(ENC_STATUS11, map_location="cpu", weights_only=False)

    decision_eval = evaluate_z_against_ref(z_decision_out, ref_z, ref_e, enc_s11, items)
    decision_eval["elapsed_sec"] = dec_elapsed
    decision_eval["sec_per_item"] = dec_elapsed / len(items)
    decision_eval["log_path"] = str(z_decision_log)
    decision_eval["log_sha256"] = sha256_file(z_decision_log) if z_decision_log.is_file() else ""

    diag_eval = evaluate_z_against_ref(z_diag_out, ref_z, ref_e, ref_e, items)
    diag_eval["elapsed_sec"] = diag_elapsed
    diag_eval["sec_per_item"] = diag_elapsed / len(items)
    diag_eval["log_path"] = str(z_diag_log)
    diag_eval["log_sha256"] = sha256_file(z_diag_log) if z_diag_log.is_file() else ""

    selected_copy_for_stage_f = (
        "v2_fp32_layer31"
        if not decision_eval["stop_conditions"]["any_stop_triggered"]
        else "bf16"
    )
    selected_branch_49b7e40 = (
        "2.2(a)_v2_fp32"
        if not decision_eval["stop_conditions"]["any_stop_triggered"]
        else "2.2(b)_bf16_fallback"
    )

    summary = {
        "directive_commits": [
            "882061bf332c593fbdaee5dc8100a52ada38ebfc",
            "49b7e40da01dd10da6758d57baee1a12d354f492",
            "5add55b3bcfef2e850f7b65de84a9fd39f0df24f",
        ],
        "files_and_diffs": {
            "orig_harness_fp32_sha256": sha256_file(ORIG_HARNESS_FP32),
            "bf16_harness_sha256": sha256_file(BF16_HARNESS),
            "v2_harness_sha256": sha256_file(V2_HARNESS),
            "orig_z_script_sha256": sha256_file(ORIG_Z_SCRIPT),
            "bf16_z_script_sha256": sha256_file(BF16_Z_SCRIPT),
            "v2_z_script_sha256": sha256_file(V2_Z_SCRIPT),
            "diff_orig_vs_v2_harness_sha256": diff1_sha,
            "diff_bf16_vs_v2_harness_sha256": diff2_sha,
            "diff_orig_vs_v2_z_script_sha256": diff3_sha,
            "diff_bf16_vs_v2_z_script_sha256": diff4_sha,
            "preserved_status11_bf16_zstar_sha256": bf16_z_sha,
            "enc_status11_sha256": enc_s11_sha,
            "ref_enc31_sha256": ref_enc31_sha,
            "ref_zstar31_sha256": ref_zstar31_sha,
        },
        "decision_row_s2_2": decision_eval,
        "diagnostic_row_s2_3": diag_eval,
        "branch_selection_49b7e40": {
            "decision_row_any_stop_triggered": decision_eval["stop_conditions"]["any_stop_triggered"],
            "selected_branch": selected_branch_49b7e40,
            "selected_copy_for_stage_f": selected_copy_for_stage_f,
        },
    }

    summary_out1 = OUT_DIR / "dev25_v2_fp32_comparison_summary.json"
    summary_out2 = STATUS11B_DIR / "dev25_v2_fp32_comparison_summary.json"
    summary_txt = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    summary_out1.write_text(summary_txt, encoding="utf-8")
    summary_out2.write_text(summary_txt, encoding="utf-8")

    for p_copy in [
        z_decision_log,
        Path(str(z_decision_out) + ".meta.json"),
        z_diag_log,
        Path(str(z_diag_out) + ".meta.json"),
    ]:
        if p_copy.is_file():
            shutil.copyfile(p_copy, STATUS11B_DIR / p_copy.name)

    print(
        f"[SUMMARY] Decision Row: z_rel_l2_min={decision_eval['z_rel_l2_min']:.6f} "
        f"median={decision_eval['z_rel_l2_median']:.6f} max={decision_eval['z_rel_l2_max']:.6f} "
        f"gt_0p1={decision_eval['z_rel_l2_gt_0p1_count']} any_stop={decision_eval['stop_conditions']['any_stop_triggered']}",
        flush=True,
    )
    print(
        f"[SUMMARY] Diagnostic Row (ref enc31): z_rel_l2_min={diag_eval['z_rel_l2_min']:.6f} "
        f"median={diag_eval['z_rel_l2_median']:.6f} max={diag_eval['z_rel_l2_max']:.6f} "
        f"gt_0p1={diag_eval['z_rel_l2_gt_0p1_count']}",
        flush=True,
    )
    print(
        f"[BRANCH] 49b7e40 selected_branch={selected_branch_49b7e40} "
        f"selected_copy_for_stage_f={selected_copy_for_stage_f}",
        flush=True,
    )


if __name__ == "__main__":
    main()
