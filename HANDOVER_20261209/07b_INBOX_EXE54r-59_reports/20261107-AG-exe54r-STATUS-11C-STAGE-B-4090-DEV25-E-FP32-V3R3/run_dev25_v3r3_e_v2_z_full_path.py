#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Execute CC 357810d (DECISION-CC-EXE54R-E-FP32-AFTER-DIAG-20261107) §2.1-2.4 on local RTX 4090:
1. Record termination of bf16 Stage F PIDs 62332 and 43904 and verify preservation of partial outputs in f1200/.
2. Generate unified diffs and SHA256s for enc31_latents_exe54r_v3_r3.py (against enc31_latents.py and enc31_latents_exe54r_v3_r2.py).
3. Run dev25 full-path check once:
   (a) Generate enc_dev25_4090_v3r3_fp32.pt using enc31_latents_exe54r_v3_r3.py.
   (b) Generate zstar_dev25_4090_v3r3_e_v2_z_fp32.pt using g2v13_enc_zstar_run_r3_exe54r_v3_v2_fp32_layer31.py with enc_dev25_4090_v3r3_fp32.pt.
4. Compare both E and Z against reference enc31.pt and zstar31.pt item-by-item, check the 3 stop conditions of 350577d §2.3,
   and select the Stage F route per 357810d §2.4.
"""
from __future__ import annotations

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

STATUS11C_DIR = Path(r"D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-11C-STAGE-B-4090-DEV25-E-FP32-V3R3")
STATUS11B_DIR = Path(r"D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-11B-STAGE-B-4090-DEV25-FP32-V2")
STATUS9C_DIR = Path(r"D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP")
STATUS12_DIR = Path(r"D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-12-STAGE-B-4090-F1200-ENCF-ZSTARF")
OUT_DIR = Path(r"D:\AI\cts_step3_local\exe54r_stage_b_4090\dev25_v3r3_fp32")
PRESERVED_BF16_F_DIR = Path(r"D:\AI\cts_step3_local\exe54r_stage_b_4090\f1200")

ORIG_E_SCRIPT = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc21\enc31_latents.py")
V3R2_E_SCRIPT = STATUS9C_DIR / "enc31_latents_exe54r_v3_r2.py"
V3R3_E_SCRIPT = STATUS11C_DIR / "enc31_latents_exe54r_v3_r3.py"

V2_Z_SCRIPT = STATUS11B_DIR / "g2v13_enc_zstar_run_r3_exe54r_v3_v2_fp32_layer31.py"
V2_HARNESS = STATUS11B_DIR / "harness_A_v1_exe54r_v2_fp32_layer31.py"

HELPER_SCRIPT = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc_r2\enc_helpers.py")
DEV25_ITEMS = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\dev25_ids.json")
REF_ENC31 = Path(r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21\enc31.pt")
REF_ZSTAR31 = Path(r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21b\zstar31.pt")

EXPECTED_V3R2_E_SHA = "76bd560a1866a1700399a039e923fd513ae23dbc42e250815294e7d2c1fe8cc0"
EXPECTED_REF_ENC31_SHA = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d"
EXPECTED_REF_ZSTAR31_SHA = "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d"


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


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    STATUS11C_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Verify preserved files and input SHAs
    v3r2_sha = sha256_file(V3R2_E_SCRIPT)
    ref_enc31_sha = sha256_file(REF_ENC31)
    ref_zstar31_sha = sha256_file(REF_ZSTAR31)
    if v3r2_sha != EXPECTED_V3R2_E_SHA:
        raise RuntimeError(f"V3R2_E_SCRIPT SHA mismatch: {v3r2_sha}")
    if ref_enc31_sha != EXPECTED_REF_ENC31_SHA:
        raise RuntimeError(f"REF_ENC31 SHA mismatch: {ref_enc31_sha}")
    if ref_zstar31_sha != EXPECTED_REF_ZSTAR31_SHA:
        raise RuntimeError(f"REF_ZSTAR31 SHA mismatch: {ref_zstar31_sha}")

    # Record preserved partial outputs from halted bf16 Stage F (357810d §2.1)
    preserved_f_parts = sorted(PRESERVED_BF16_F_DIR.glob("encF.pt.part*.pt")) if PRESERVED_BF16_F_DIR.is_dir() else []
    preserved_f_log = STATUS12_DIR / "f1200_encF_4090_v3r2.log"
    bf16_f_stop_record = {
        "stopped_parent_pid": 62332,
        "stopped_child_pid": 43904,
        "stopped_at_kst": "2026-11-07T05:28:28+09:00",
        "verified_gone_at_kst": "2026-11-07T05:28:32.501286+09:00",
        "preserved_dir": str(PRESERVED_BF16_F_DIR),
        "preserved_part_count": len(preserved_f_parts),
        "preserved_first_part": preserved_f_parts[0].name if preserved_f_parts else "",
        "preserved_last_part": preserved_f_parts[-1].name if preserved_f_parts else "",
        "preserved_log_file": preserved_f_log.name if preserved_f_log.is_file() else "",
        "preserved_log_sha256": sha256_file(preserved_f_log) if preserved_f_log.is_file() else "",
    }

    # 2. Generate unified diffs for enc31_latents_exe54r_v3_r3.py (357810d §2.2)
    diff_orig_e = STATUS11C_DIR / "enc31_latents_vs_v3_r3_fp32.diff"
    diff_v3r2_e = STATUS11C_DIR / "enc31_v3_r2_vs_v3_r3_fp32.diff"
    diff_orig_e_sha = write_unified_diff(ORIG_E_SCRIPT, V3R3_E_SCRIPT, diff_orig_e)
    diff_v3r2_e_sha = write_unified_diff(V3R2_E_SCRIPT, V3R3_E_SCRIPT, diff_v3r2_e)

    items_doc = json.loads(DEV25_ITEMS.read_text(encoding="utf-8"))
    items = [int(x) for x in (items_doc["indices"] if isinstance(items_doc, dict) else items_doc)]

    # 3(a). Generate dev25 E using enc31_latents_exe54r_v3_r3.py (357810d §2.3)
    e_out = OUT_DIR / "enc_dev25_4090_v3r3_fp32.pt"
    e_log = OUT_DIR / "enc_dev25_4090_v3r3_fp32.log"
    t0_e = time.time()
    if not e_out.exists():
        cmd_e = [
            sys.executable,
            "-B",
            "-u",
            str(V3R3_E_SCRIPT),
            "--helper",
            str(HELPER_SCRIPT),
            "--ids_json",
            str(DEV25_ITEMS),
            "--f_ids_json",
            str(DEV25_ITEMS),
            "--out",
            str(e_out),
            "--device",
            "cuda:0",
            "--chunk",
            "25",
            "--shard_id",
            "dev25_4090_v3r3_e_fp32",
            "--scale_s",
            "2.513243087120274",
        ]
        print(f"[DEV25-V3R3-E] Running: {' '.join(cmd_e)}", flush=True)
        with e_log.open("w", encoding="utf-8") as lf:
            proc_e = subprocess.run(cmd_e, stdout=lf, stderr=subprocess.STDOUT, text=True)
        if proc_e.returncode != 0:
            raise RuntimeError(f"dev25 v3_r3 E failed with rc={proc_e.returncode}")
    e_elapsed = time.time() - t0_e
    print(f"[DEV25-V3R3-E] Done in {e_elapsed:.2f}s", flush=True)

    # 3(b). Generate dev25 Z using v2 Z harness with enc_dev25_4090_v3r3_fp32.pt (357810d §2.3)
    z_out = OUT_DIR / "zstar_dev25_4090_v3r3_e_v2_z_fp32.pt"
    z_log = OUT_DIR / "zstar_dev25_4090_v3r3_e_v2_z_fp32.log"
    t0_z = time.time()
    if not z_out.exists():
        cmd_z = [
            sys.executable,
            "-B",
            "-u",
            str(V2_Z_SCRIPT),
            "--items",
            str(DEV25_ITEMS),
            "--f_ids_json",
            str(DEV25_ITEMS),
            "--enc",
            str(e_out),
            "--helper",
            str(HELPER_SCRIPT),
            "--out",
            str(z_out),
            "--max_nfe",
            "1000",
            "--device",
            "cuda:0",
            "--chunk",
            "25",
            "--shard_id",
            "dev25_4090_v3r3_e_v2_z_fp32",
            "--scale_s",
            "2.513243087120274",
        ]
        print(f"[DEV25-V3R3-Z] Running: {' '.join(cmd_z)}", flush=True)
        with z_log.open("w", encoding="utf-8") as lf:
            proc_z = subprocess.run(cmd_z, stdout=lf, stderr=subprocess.STDOUT, text=True)
        if proc_z.returncode != 0:
            raise RuntimeError(f"dev25 v3_r3 E + v2 Z failed with rc={proc_z.returncode}")
    z_elapsed = time.time() - t0_z
    print(f"[DEV25-V3R3-Z] Done in {z_elapsed:.2f}s", flush=True)

    # 4. Compare both E and Z against reference enc31.pt and zstar31.pt
    ref_e = torch.load(REF_ENC31, map_location="cpu", weights_only=False)
    ref_z = torch.load(REF_ZSTAR31, map_location="cpu", weights_only=False)
    e_new = torch.load(e_out, map_location="cpu", weights_only=False)
    z_new = torch.load(z_out, map_location="cpu", weights_only=False)

    e_meta_path = Path(str(e_out) + ".meta.json")
    z_meta_path = Path(str(z_out) + ".meta.json")
    e_meta_doc = json.loads(e_meta_path.read_text(encoding="utf-8")) if e_meta_path.is_file() else {}
    z_meta_doc = json.loads(z_meta_path.read_text(encoding="utf-8")) if z_meta_path.is_file() else {}

    per_item = []
    e_rel_l2_list = []
    e_cos_list = []
    z_rel_l2_list = []
    z_cos_list = []
    non_finite_e_count = 0
    non_finite_z_count = 0
    conv_count_4090 = 0
    conv_count_ref = 0
    z_rel_l2_gt_0p1_items = []

    for q in items:
        qk = f"q{q:04d}"
        e_4090 = e_new[qk]["z_src"].float()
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
        e_cos_list.append(e_cos)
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

    selected_branch = "2.4(a)_v3r3_e_plus_v2_z_fp32" if not any_stop else "2.4(b)_bf16_fallback"
    selected_e_copy = "v3_r3_fp32" if not any_stop else "v3_r2_bf16"
    selected_z_copy = "v2_fp32_layer31" if not any_stop else "bf16"

    summary = {
        "directive_commit": "357810d0a7f7fd10ebdea7a4a06090ffbb324df5",
        "codex_audit_commit": "99ba70c90a1e0c1a8d94416f172a32ac05616229",
        "bf16_f_stop_record_s2_1": bf16_f_stop_record,
        "files_and_diffs_s2_2": {
            "orig_e_script_sha256": sha256_file(ORIG_E_SCRIPT),
            "v3r2_e_script_sha256": v3r2_sha,
            "v3r3_e_script_sha256": sha256_file(V3R3_E_SCRIPT),
            "diff_orig_vs_v3r3_e_sha256": diff_orig_e_sha,
            "diff_v3r2_vs_v3r3_e_sha256": diff_v3r2_e_sha,
            "v2_z_script_sha256": sha256_file(V2_Z_SCRIPT),
            "v2_harness_sha256": sha256_file(V2_HARNESS),
            "ref_enc31_sha256": ref_enc31_sha,
            "ref_zstar31_sha256": ref_zstar31_sha,
        },
        "full_path_dev25_s2_3": {
            "e_out_pt": str(e_out),
            "e_out_sha256": sha256_file(e_out),
            "e_meta_json": str(e_meta_path),
            "e_meta_sha256": sha256_file(e_meta_path) if e_meta_path.is_file() else "",
            "e_log_sha256": sha256_file(e_log) if e_log.is_file() else "",
            "e_elapsed_sec": e_elapsed,
            "e_sec_per_item": e_elapsed / len(items),
            "z_out_pt": str(z_out),
            "z_out_sha256": sha256_file(z_out),
            "z_meta_json": str(z_meta_path),
            "z_meta_sha256": sha256_file(z_meta_path) if z_meta_path.is_file() else "",
            "z_log_sha256": sha256_file(z_log) if z_log.is_file() else "",
            "z_elapsed_sec": z_elapsed,
            "z_sec_per_item": z_elapsed / len(items),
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
            "e_cos_min": float(min(e_cos_list)),
            "e_cos_median": quantile(e_cos_list, 0.5),
            "e_cos_max": float(max(e_cos_list)),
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
            "e_fp32_module_audit": e_meta_doc.get("e_fp32_module_audit", []),
            "deq_fp32_module_audit": z_meta_doc.get("deq_fp32_module_audit", []),
            "per_item": per_item,
        },
        "branch_selection_357810d_s2_4": {
            "any_stop_triggered": any_stop,
            "selected_branch": selected_branch,
            "selected_e_copy_for_stage_f": selected_e_copy,
            "selected_z_copy_for_stage_f": selected_z_copy,
        },
    }

    summary_out1 = OUT_DIR / "dev25_v3r3_e_v2_z_comparison_summary.json"
    summary_out2 = STATUS11C_DIR / "dev25_v3r3_e_v2_z_comparison_summary.json"
    summary_txt = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    summary_out1.write_text(summary_txt, encoding="utf-8")
    summary_out2.write_text(summary_txt, encoding="utf-8")

    for p_copy in [e_log, e_meta_path, z_log, z_meta_path]:
        if p_copy.is_file():
            shutil.copyfile(p_copy, STATUS11C_DIR / p_copy.name)

    fp = summary["full_path_dev25_s2_3"]
    print(
        f"[SUMMARY-E] e_rel_l2_min={fp['e_rel_l2_min']:.8f} median={fp['e_rel_l2_median']:.8f} max={fp['e_rel_l2_max']:.8f}",
        flush=True,
    )
    print(
        f"[SUMMARY-Z] z_rel_l2_min={fp['z_rel_l2_min']:.8f} median={fp['z_rel_l2_median']:.8f} max={fp['z_rel_l2_max']:.8f} "
        f"gt_0p1={fp['z_rel_l2_gt_0p1_count']} any_stop={any_stop}",
        flush=True,
    )
    print(
        f"[BRANCH-357810d] selected_branch={selected_branch} e_copy={selected_e_copy} z_copy={selected_z_copy}",
        flush=True,
    )


if __name__ == "__main__":
    main()
