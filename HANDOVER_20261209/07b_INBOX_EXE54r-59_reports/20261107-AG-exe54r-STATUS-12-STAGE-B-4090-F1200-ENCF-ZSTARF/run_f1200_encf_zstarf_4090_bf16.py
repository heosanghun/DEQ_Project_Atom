#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Step 4 of CC 350577d & 357810d §2.4-2.5:
Generate encF.pt and zstarF.pt for all 1,200 items in F_ids.json on local RTX 4090
using the branch selected by 357810d §2.4 (2.4(a) v3_r3 fp32 E + v2 fp32 Z if 0 stop conditions,
or 2.4(b) v3_r2 bf16 E + bf16 Z if any stop condition), in a clean output directory so the halted
partial outputs in f1200/ remain untouched and unused per 357810d §2.1.
Includes 25-item chunk saving & resume (--chunk 25), live per-item logging of convergence,
residual, iteration count, and Z L2 norm (f1200_zstarF_per_item_live_log.jsonl),
and live stop-condition enforcement (non-finite > 0 or conv_fail >= 61).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

KST = timezone(timedelta(hours=9))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def main() -> None:
    here = Path(__file__).resolve().parent
    cts_file_root = here.parents[1]
    local_root = Path(r"D:\AI\cts_step3_local")
    prep_dir = cts_file_root / "INBOX" / "20261107-AG-exe54r-STATUS-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP"
    v2_dir = cts_file_root / "INBOX" / "20261107-AG-exe54r-STATUS-11B-STAGE-B-4090-DEV25-FP32-V2"
    v3r3_dir = cts_file_root / "INBOX" / "20261107-AG-exe54r-STATUS-11C-STAGE-B-4090-DEV25-E-FP32-V3R3"

    v3r3_summary_p = v3r3_dir / "dev25_v3r3_e_v2_z_comparison_summary.json"
    v2_summary_p = v2_dir / "dev25_v2_fp32_comparison_summary.json"

    if not v3r3_summary_p.is_file():
        raise FileNotFoundError(f"Missing 357810d §2.3 summary file: {v3r3_summary_p}")

    v3r3_sum = json.loads(v3r3_summary_p.read_text(encoding="utf-8"))
    selected_branch = v3r3_sum["branch_selection_357810d_s2_4"]["selected_branch"]
    selected_e_copy = v3r3_sum["branch_selection_357810d_s2_4"]["selected_e_copy_for_stage_f"]
    selected_z_copy = v3r3_sum["branch_selection_357810d_s2_4"]["selected_z_copy_for_stage_f"]
    v3r3_dev25_z_rel_l2_max = v3r3_sum["full_path_dev25_s2_3"]["z_rel_l2_max"]

    v2_dev25_z_rel_l2_max = None
    if v2_summary_p.is_file():
        v2_sum = json.loads(v2_summary_p.read_text(encoding="utf-8"))
        v2_dev25_z_rel_l2_max = v2_sum["decision_row_s2_2"]["z_rel_l2_max"]

    if selected_branch == "2.4(a)_v3r3_e_plus_v2_z_fp32":
        enc_script = v3r3_dir / "enc31_latents_exe54r_v3_r3.py"
        z_script = v2_dir / "g2v13_enc_zstar_run_r3_exe54r_v3_v2_fp32_layer31.py"
        harness_script = v2_dir / "harness_A_v1_exe54r_v2_fp32_layer31.py"
        out_dir = local_root / "exe54r_stage_b_4090" / "f1200_v3r3_v2_fp32"
        enc_log_p = here / "f1200_encF_4090_v3r3_fp32.log"
        z_log_p = here / "f1200_zstarF_4090_v2_fp32.log"
    else:
        enc_script = prep_dir / "enc31_latents_exe54r_v3_r2.py"
        z_script = prep_dir / "g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py"
        harness_script = prep_dir / "harness_A_v1_exe54r_bf16.py"
        out_dir = local_root / "exe54r_stage_b_4090" / "f1200_bf16_clean"
        enc_log_p = here / "f1200_encF_4090_v3r2_clean.log"
        z_log_p = here / "f1200_zstarF_4090_bf16_clean.log"

    print(
        f"[STAGE-F-SELECT] 357810d branch={selected_branch} e_copy={selected_e_copy} ({enc_script.name}) "
        f"z_copy={selected_z_copy} ({z_script.name}) out_dir={out_dir}",
        flush=True,
    )
    helper_p = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc_r2" / "enc_helpers.py"
    f_ids_p = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT" / "F_ids.json"

    out_dir.mkdir(parents=True, exist_ok=True)
    enc_out_p = out_dir / "encF.pt"
    enc_out_meta_p = out_dir / "encF.pt.meta.json"
    z_out_p = out_dir / "zstarF.pt"
    z_out_meta_p = out_dir / "zstarF.pt.meta.json"

    live_jsonl_p = here / "f1200_zstarF_per_item_live_log.jsonl"

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    env["CTS_STAGE_B_RUN_ID"] = f"r_{os.getpid()}"
    vmem_guard_dir = str(here / "win_vmem_guard")
    existing_py_path = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{vmem_guard_dir}{os.pathsep}{existing_py_path}" if existing_py_path else vmem_guard_dir

    # 1. Run encF.pt (1,200 items, --chunk 25, resume-capable via .part.pt)
    t0_e = time.time()
    e_start_kst = datetime.now(KST).isoformat()
    rc_e = 0
    if not enc_out_p.exists():
        cmd_e = [
            sys.executable,
            "-B",
            "-u",
            str(enc_script),
            "--helper",
            str(helper_p),
            "--ids_json",
            str(f_ids_p),
            "--f_ids_json",
            str(f_ids_p),
            "--out",
            str(enc_out_p),
            "--device",
            "cuda:0",
            "--chunk",
            "25",
            "--shard_id",
            f"f1200_encF_4090_{selected_e_copy}",
        ]
        with enc_log_p.open("a", encoding="utf-8", newline="\n") as lf:
            proc_e = subprocess.Popen(
                cmd_e,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            assert proc_e.stdout is not None
            for line in proc_e.stdout:
                lf.write(line)
                lf.flush()
                if "[PART]" in line or "[SAVE]" in line or "00/1200]" in line:
                    print(line, end="", flush=True)
            rc_e = proc_e.wait()
        t_e_elapsed = time.time() - t0_e
        e_end_kst = datetime.now(KST).isoformat()
    else:
        e_parts = sorted(out_dir.glob("encF.pt.part*.pt"))
        if e_parts:
            t_first = e_parts[0].stat().st_ctime
            t_last = enc_out_p.stat().st_mtime
            t_e_elapsed = max(1.0, t_last - t_first)
            e_start_kst = datetime.fromtimestamp(t_first, tz=KST).isoformat()
            e_end_kst = datetime.fromtimestamp(t_last, tz=KST).isoformat()
        else:
            t_e_elapsed = 0.0
            e_end_kst = datetime.now(KST).isoformat()

    if rc_e != 0:
        raise RuntimeError(f"f1200 E failed with rc={rc_e}; see {enc_log_p}")

    shutil.copyfile(enc_out_meta_p, here / enc_out_meta_p.name)

    # 2. Run zstarF.pt (1,200 items, --chunk 25, resume-capable via .part.pt)
    # Note: Do NOT import torch in parent process before launching proc_z so parent uses ~0 GiB Windows commit.
    t0_z = time.time()
    z_start_kst = datetime.now(KST).isoformat()
    rc_z = 0
    part_pat = re.compile(r"\[PART\]\s+(\S+)\s+items\s+\d+")
    logged_items: set[str] = set()
    if live_jsonl_p.is_file():
        for jline in live_jsonl_p.read_text(encoding="utf-8").splitlines():
            if jline.strip():
                try:
                    logged_items.add(json.loads(jline)["item"])
                except Exception:
                    pass
    live_non_finite_cnt = 0
    live_conv_fail_cnt = 0

    if not z_out_p.exists():
        cmd_z = [
            sys.executable,
            "-B",
            "-u",
            str(z_script),
            "--helper",
            str(helper_p),
            "--items",
            str(f_ids_p),
            "--f_ids_json",
            str(f_ids_p),
            "--enc",
            str(enc_out_p),
            "--out",
            str(z_out_p),
            "--max_nfe",
            "1000",
            "--device",
            "cuda:0",
            "--chunk",
            "25",
            "--shard_id",
            f"f1200_zstarF_4090_{selected_z_copy}",
        ]
        with z_log_p.open("a", encoding="utf-8", newline="\n") as lf, live_jsonl_p.open("a", encoding="utf-8", newline="\n") as jlf:
            proc_z = subprocess.Popen(
                cmd_z,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            assert proc_z.stdout is not None
            for line in proc_z.stdout:
                lf.write(line)
                lf.flush()
                if "[PART]" in line or "[SAVE]" in line or "00/1200]" in line or "25/1200]" in line or "50/1200]" in line or "75/1200]" in line:
                    print(line, end="", flush=True)
                mp = part_pat.search(line)
                if mp:
                    # Import torch lazily only after proc_z has already loaded its model on cuda:0
                    import torch  # noqa: PLC0415

                    part_file = Path(mp.group(1))
                    if part_file.is_file():
                        part_d = torch.load(part_file, map_location="cpu", weights_only=False, mmap=True)
                        for qk in sorted(part_d.keys()):
                            if qk in logged_items:
                                continue
                            logged_items.add(qk)
                            rec = part_d[qk]
                            tz = rec["z_star"].float()
                            r1000 = float(rec["r_1000"])
                            rlow = float(rec["r_lowest"])
                            kstar = int(rec["k_star"])
                            z_fin = bool(torch.isfinite(tz).all().item() and math.isfinite(r1000) and math.isfinite(rlow))
                            z_norm = float(torch.linalg.vector_norm(tz.double()).item()) if z_fin else float("nan")
                            conv_ok = bool(z_fin and (r1000 < 1e-2))
                            if not z_fin:
                                live_non_finite_cnt += 1
                            if not conv_ok:
                                live_conv_fail_cnt += 1
                            jlf.write(
                                json.dumps(
                                    {
                                        "item": qk,
                                        "converged_lt_1e2": conv_ok,
                                        "r_1000": r1000,
                                        "r_lowest": rlow,
                                        "k_star": kstar,
                                        "z_l2_norm": z_norm,
                                        "z_finite": z_fin,
                                        "part_file": part_file.name,
                                    }
                                )
                                + "\n"
                            )
                        jlf.flush()
                        del part_d
                        if live_non_finite_cnt > 0 or live_conv_fail_cnt >= 61:
                            stop_f = out_dir / "STOP"
                            stop_f.write_text(
                                f"STOP triggered by 357810d §2.5: non_finite={live_non_finite_cnt}, conv_fail={live_conv_fail_cnt}\n",
                                encoding="utf-8",
                            )
                            proc_z.terminate()
                            raise RuntimeError(
                                f"[STOP-357810d-2.5] Halted during Stage F Z: non_finite={live_non_finite_cnt}, conv_fail={live_conv_fail_cnt}"
                            )
            rc_z = proc_z.wait()
    t_z_elapsed = time.time() - t0_z
    z_end_kst = datetime.now(KST).isoformat()
    if rc_z != 0:
        raise RuntimeError(f"f1200 Z failed with rc={rc_z}; see {z_log_p}")

    shutil.copyfile(z_out_meta_p, here / z_out_meta_p.name)

    import torch  # noqa: PLC0415

    # Parse per-item times from z_log_p
    z_item_sec_map: dict[str, float] = {}
    pat = re.compile(r"\[\d+/\d+\]\s+(q\d{4})\s+r_1000\s+\S+\s+r_lowest\s+\S+\s+k\*\s+\d+\s+\(([0-9.]+)s\)")
    for line in z_log_p.read_text(encoding="utf-8").splitlines():
        m = pat.search(line)
        if m:
            z_item_sec_map[m.group(1)] = float(m.group(2))

    # 3. Verify 1,200-item parity, finite values, z_src == encF, and convergence statistics
    f_ids = [int(x) for x in json.loads(f_ids_p.read_text(encoding="utf-8"))]
    expected_keys = [f"q{q:04d}" for q in f_ids]

    enc_dict = torch.load(enc_out_p, map_location="cpu", weights_only=False, mmap=True)
    z_dict = torch.load(z_out_p, map_location="cpu", weights_only=False, mmap=True)

    enc_keys = list(enc_dict.keys())
    z_keys = list(z_dict.keys())
    enc_key_order_exact_match = int(enc_keys == expected_keys)
    z_key_order_exact_match = int(z_keys == expected_keys)
    enc_key_set_match = int(set(enc_keys) == set(expected_keys))
    z_key_set_match = int(set(z_keys) == set(expected_keys))

    e_finite_cnt = 0
    e_nonzero_cnt = 0
    e_shape_ok_cnt = 0
    z_finite_cnt = 0
    z_nonzero_cnt = 0
    z_shape_ok_cnt = 0
    z_src_eq_enc_cnt = 0
    conv_lt_1e2_cnt = 0
    conv_fail_ids: list[int] = []

    r1000_vals: list[float] = []
    rlow_vals: list[float] = []
    kstar_vals: list[int] = []
    e_l2_vals: list[float] = []
    z_l2_vals: list[float] = []

    for q, k in zip(f_ids, expected_keys):
        te = enc_dict[k]["z_src"].float()
        tz = z_dict[k]["z_star"].float()
        tz_src = z_dict[k]["z_src"].float()
        r1000 = float(z_dict[k]["r_1000"])
        rlow = float(z_dict[k]["r_lowest"])
        kstar = int(z_dict[k]["k_star"])

        if tuple(te.shape) == (64, 2560):
            e_shape_ok_cnt += 1
        if tuple(tz.shape) == (64, 2560):
            z_shape_ok_cnt += 1
        if bool(torch.isfinite(te).all().item()):
            e_finite_cnt += 1
        if bool(torch.isfinite(tz).all().item() and math.isfinite(r1000) and math.isfinite(rlow)):
            z_finite_cnt += 1
        e_norm = float(torch.linalg.vector_norm(te.double()).item())
        z_norm = float(torch.linalg.vector_norm(tz.double()).item())
        if e_norm > 0.0:
            e_nonzero_cnt += 1
        if z_norm > 0.0:
            z_nonzero_cnt += 1
        if bool(torch.equal(tz_src, te)):
            z_src_eq_enc_cnt += 1

        if r1000 < 1e-2:
            conv_lt_1e2_cnt += 1
        else:
            conv_fail_ids.append(q)

        r1000_vals.append(r1000)
        rlow_vals.append(rlow)
        kstar_vals.append(kstar)
        e_l2_vals.append(e_norm)
        z_l2_vals.append(z_norm)

    r1000_s = sorted(r1000_vals)
    rlow_s = sorted(rlow_vals)
    kstar_s = sorted(kstar_vals)
    e_l2_s = sorted(e_l2_vals)
    z_l2_s = sorted(z_l2_vals)
    z_secs = sorted(z_item_sec_map.get(k, 0.0) for k in expected_keys)

    enc_sha = sha256_file(enc_out_p)
    z_sha = sha256_file(z_out_p)

    # Also copy encF.pt and zstarF.pt to canonical path D:\AI\cts_step3_local\exe54r_stage_b_4090\f1200_canonical\
    canon_dir = local_root / "exe54r_stage_b_4090" / "f1200_canonical"
    canon_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(enc_out_p, canon_dir / "encF.pt")
    shutil.copyfile(enc_out_meta_p, canon_dir / "encF.pt.meta.json")
    shutil.copyfile(z_out_p, canon_dir / "zstarF.pt")
    shutil.copyfile(z_out_meta_p, canon_dir / "zstarF.pt.meta.json")

    manifest = {
        "report_id": "STATUS-EXE54R-12",
        "cc_decision_commit": "357810d0a7f7fd10ebdea7a4a06090ffbb324df5",
        "selected_branch_357810d": selected_branch,
        "selected_e_copy_for_stage_f": selected_e_copy,
        "selected_z_copy_for_stage_f": selected_z_copy,
        "dev25_bf16_z_rel_l2_max": 0.20224487,
        "dev25_v2_fp32_z_rel_l2_max": v2_dev25_z_rel_l2_max,
        "dev25_v3r3_e_v2_z_rel_l2_max": v3r3_dev25_z_rel_l2_max,
        "stop_f_non_finite": int(e_finite_cnt < 1200 or z_finite_cnt < 1200),
        "stop_f_conv_fail_ge_61": int(len(conv_fail_ids) >= 61),
        "generated_at_kst": datetime.now(KST).isoformat(),
        "scripts": {
            "enc_script_sha256": sha256_file(enc_script),
            "z_script_sha256": sha256_file(z_script),
            "harness_sha256": sha256_file(harness_script),
            "helper_sha256": sha256_file(helper_p),
            "f_ids_sha256": sha256_file(f_ids_p),
        },
        "encF": {
            "path": str(enc_out_p),
            "sha256": enc_sha,
            "bytes": enc_out_p.stat().st_size,
            "meta_file": enc_out_meta_p.name,
            "meta_sha256": sha256_file(enc_out_meta_p),
            "log_file": enc_log_p.name,
            "log_sha256": sha256_file(enc_log_p),
            "returncode": rc_e,
            "start_kst": e_start_kst,
            "end_kst": e_end_kst,
            "elapsed_seconds": round(t_e_elapsed, 2),
            "mean_seconds_per_item": round(t_e_elapsed / 1200.0, 4),
            "n_keys": len(enc_keys),
            "key_order_exact_match_f_ids": enc_key_order_exact_match,
            "key_set_match_f_ids": enc_key_set_match,
            "shape_64x2560_count": e_shape_ok_cnt,
            "finite_count": e_finite_cnt,
            "nonzero_count": e_nonzero_cnt,
            "l2_min": round(e_l2_s[0], 6),
            "l2_median": round(e_l2_s[600], 6),
            "l2_mean": round(sum(e_l2_s) / len(e_l2_s), 6),
            "l2_max": round(e_l2_s[-1], 6),
        },
        "zstarF": {
            "path": str(z_out_p),
            "sha256": z_sha,
            "bytes": z_out_p.stat().st_size,
            "meta_file": z_out_meta_p.name,
            "meta_sha256": sha256_file(z_out_meta_p),
            "log_file": z_log_p.name,
            "log_sha256": sha256_file(z_log_p),
            "live_per_item_log_file": live_jsonl_p.name,
            "live_per_item_log_sha256": sha256_file(live_jsonl_p) if live_jsonl_p.is_file() else "",
            "returncode": rc_z,
            "start_kst": z_start_kst,
            "end_kst": z_end_kst,
            "elapsed_seconds": round(t_z_elapsed, 2),
            "mean_seconds_per_item_wall": round(t_z_elapsed / 1200.0, 2),
            "item_seconds_min": round(z_secs[0], 2),
            "item_seconds_median": round(z_secs[600], 2),
            "item_seconds_mean": round(sum(z_secs) / len(z_secs), 2),
            "item_seconds_max": round(z_secs[-1], 2),
            "n_keys": len(z_keys),
            "key_order_exact_match_f_ids": z_key_order_exact_match,
            "key_set_match_f_ids": z_key_set_match,
            "shape_64x2560_count": z_shape_ok_cnt,
            "finite_count": z_finite_cnt,
            "nonzero_count": z_nonzero_cnt,
            "z_src_equals_encF_count": z_src_eq_enc_cnt,
            "l2_min": round(z_l2_s[0], 6),
            "l2_median": round(z_l2_s[600], 6),
            "l2_mean": round(sum(z_l2_s) / len(z_l2_s), 6),
            "l2_max": round(z_l2_s[-1], 6),
            "conv_lt_1e2_count": conv_lt_1e2_cnt,
            "conv_lt_1e2_pct": round(conv_lt_1e2_cnt * 100.0 / 1200.0, 2),
            "conv_failure_count": len(conv_fail_ids),
            "conv_failure_ids": conv_fail_ids,
            "r_1000_min": round(r1000_s[0], 8),
            "r_1000_median": round(r1000_s[600], 8),
            "r_1000_mean": round(sum(r1000_s) / len(r1000_s), 8),
            "r_1000_max": round(r1000_s[-1], 8),
            "r_lowest_min": round(rlow_s[0], 8),
            "r_lowest_median": round(rlow_s[600], 8),
            "r_lowest_mean": round(sum(rlow_s) / len(rlow_s), 8),
            "r_lowest_max": round(rlow_s[-1], 8),
            "k_star_min": kstar_s[0],
            "k_star_median": kstar_s[600],
            "k_star_max": kstar_s[-1],
        },
    }

    man_p = here / "status12_f1200_encf_zstarf_4090_bf16_manifest.json"
    man_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(
        f"[F1200-STAGE-B-DONE] branch={selected_branch} encF_sha={enc_sha[:16]} zstarF_sha={z_sha[:16]} conv={conv_lt_1e2_cnt}/1200 z_src_eq={z_src_eq_enc_cnt}/1200",
        flush=True,
    )


if __name__ == "__main__":
    main()
