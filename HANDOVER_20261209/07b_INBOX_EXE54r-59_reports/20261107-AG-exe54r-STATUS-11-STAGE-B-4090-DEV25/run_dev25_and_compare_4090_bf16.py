#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Step 3 of CC 350577d (DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107):
Run dev25 E and Z on local RTX 4090 using enc31_latents_exe54r_v3_r2.py and g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py,
compare against enc31.pt and zstar31.pt, evaluate the 3 explicit stop conditions:
  (1) non-finite values > 0
  (2) convergence failures (r_1000 >= 0.01) > 5 out of 25
  (3) Z relative L2 > 0.1
and write status11_dev25_4090_bf16_manifest.json.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

import torch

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

    enc_script = prep_dir / "enc31_latents_exe54r_v3_r2.py"
    z_script = prep_dir / "g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py"
    harness_script = prep_dir / "harness_A_v1_exe54r_bf16.py"
    helper_p = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc_r2" / "enc_helpers.py"
    dev25_ids_p = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25" / "dev25_ids.json"
    f_ids_p = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT" / "F_ids.json"

    enc31_ref_p = local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21" / "enc31.pt"
    enc31_ref_meta_p = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc21" / "result" / "enc31.pt.meta.json"
    zstar31_ref_p = local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21b" / "zstar31.pt"

    out_dir = local_root / "exe54r_stage_b_4090" / "dev25"
    out_dir.mkdir(parents=True, exist_ok=True)
    enc_out_p = out_dir / "enc_dev25_4090_v3r2.pt"
    enc_out_meta_p = out_dir / "enc_dev25_4090_v3r2.pt.meta.json"
    z_out_p = out_dir / "zstar_dev25_4090_bf16.pt"
    z_out_meta_p = out_dir / "zstar_dev25_4090_bf16.pt.meta.json"

    enc_log_p = here / "dev25_enc31_4090_v3r2.log"
    z_log_p = here / "dev25_zstar_4090_bf16.log"

    # 1. Run E on dev25
    cmd_e = [
        sys.executable,
        "-B",
        str(enc_script),
        "--helper",
        str(helper_p),
        "--ids_json",
        str(dev25_ids_p),
        "--f_ids_json",
        str(dev25_ids_p),
        "--out",
        str(enc_out_p),
        "--device",
        "cuda:0",
        "--chunk",
        "25",
        "--shard_id",
        "dev25_e_4090",
    ]
    t0_e = time.time()
    e_start_kst = datetime.now(KST).isoformat()
    with enc_log_p.open("w", encoding="utf-8", newline="\n") as lf:
        proc_e = subprocess.run(cmd_e, stdout=lf, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    t_e_elapsed = time.time() - t0_e
    e_end_kst = datetime.now(KST).isoformat()
    if proc_e.returncode != 0:
        raise RuntimeError(f"dev25 E failed with rc={proc_e.returncode}; see {enc_log_p}")

    shutil.copyfile(enc_out_meta_p, here / enc_out_meta_p.name)

    # 2. Run Z on dev25
    cmd_z = [
        sys.executable,
        "-B",
        str(z_script),
        "--helper",
        str(helper_p),
        "--items",
        str(dev25_ids_p),
        "--f_ids_json",
        str(dev25_ids_p),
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
        "dev25_z_4090",
    ]
    t0_z = time.time()
    z_start_kst = datetime.now(KST).isoformat()
    with z_log_p.open("w", encoding="utf-8", newline="\n") as lf:
        proc_z = subprocess.run(cmd_z, stdout=lf, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    t_z_elapsed = time.time() - t0_z
    z_end_kst = datetime.now(KST).isoformat()
    if proc_z.returncode != 0:
        raise RuntimeError(f"dev25 Z failed with rc={proc_z.returncode}; see {z_log_p}")

    shutil.copyfile(z_out_meta_p, here / z_out_meta_p.name)

    # Parse per-item times from dev25_zstar_4090_bf16.log
    # Format: [0001/0025] q0006 r_1000 6.993e-04 r_lowest 6.993e-04 k* 1000 (18.2s)
    z_item_sec_map: dict[str, float] = {}
    pat = re.compile(r"\[\d+/\d+\]\s+(q\d{4})\s+r_1000\s+\S+\s+r_lowest\s+\S+\s+k\*\s+\d+\s+\(([0-9.]+)s\)")
    for line in z_log_p.read_text(encoding="utf-8").splitlines():
        m = pat.search(line)
        if m:
            z_item_sec_map[m.group(1)] = float(m.group(2))

    # 3. Compare dev25 E and Z against enc31.pt and zstar31.pt
    dev25_ids = [int(x) for x in json.loads(dev25_ids_p.read_text(encoding="utf-8"))]
    e_ref = torch.load(enc31_ref_p, map_location="cpu", weights_only=False)
    e_new = torch.load(enc_out_p, map_location="cpu", weights_only=False)
    z_ref = torch.load(zstar31_ref_p, map_location="cpu", weights_only=False)
    z_new = torch.load(z_out_p, map_location="cpu", weights_only=False)

    m_ref = json.loads(enc31_ref_meta_p.read_text(encoding="utf-8"))
    m_new = json.loads(enc_out_meta_p.read_text(encoding="utf-8"))
    pf_ref = {int(str(k).lstrip("q")): v for k, v in m_ref["per_item"].items()}
    pf_new = {int(str(k).lstrip("q")): v for k, v in m_new["per_item"].items()}

    rows = []
    e_non_finite_count = 0
    z_non_finite_count = 0

    for rank, q in enumerate(dev25_ids, 1):
        k = f"q{q:04d}"
        te_ref = e_ref[k]["z_src"].float()
        te_new = e_new[k]["z_src"].float()
        e_fin = bool(torch.isfinite(te_new).all().item())
        if not e_fin:
            e_non_finite_count += 1

        de = (te_new - te_ref).double()
        re_d = te_ref.double()
        ne_d = te_new.double()
        e_ref_l2 = float(torch.linalg.vector_norm(re_d).item())
        e_new_l2 = float(torch.linalg.vector_norm(ne_d).item())
        e_diff_l2 = float(torch.linalg.vector_norm(de).item())
        e_rel_l2 = e_diff_l2 / max(e_ref_l2, 1e-12)
        e_cos = float(torch.dot(re_d.reshape(-1), ne_d.reshape(-1)).item() / max(e_ref_l2 * e_new_l2, 1e-12))

        tz_ref = z_ref[k]["z_star"].float()
        tz_new = z_new[k]["z_star"].float()
        r1000_ref = float(z_ref[k]["r_1000"])
        r1000_new = float(z_new[k]["r_1000"])
        rlow_ref = float(z_ref[k]["r_lowest"])
        rlow_new = float(z_new[k]["r_lowest"])
        kstar_ref = int(z_ref[k]["k_star"])
        kstar_new = int(z_new[k]["k_star"])

        z_fin = bool(torch.isfinite(tz_new).all().item() and math.isfinite(r1000_new) and math.isfinite(rlow_new))
        if not z_fin:
            z_non_finite_count += 1

        dz = (tz_new - tz_ref).double()
        rz_d = tz_ref.double()
        nz_d = tz_new.double()
        z_ref_l2 = float(torch.linalg.vector_norm(rz_d).item())
        z_new_l2 = float(torch.linalg.vector_norm(nz_d).item())
        z_diff_l2 = float(torch.linalg.vector_norm(dz).item())
        z_rel_l2 = z_diff_l2 / max(z_ref_l2, 1e-12)
        z_cos = float(torch.dot(rz_d.reshape(-1), nz_d.reshape(-1)).item() / max(z_ref_l2 * z_new_l2, 1e-12))

        conv_ref = bool(r1000_ref < 1e-2)
        conv_new = bool(r1000_new < 1e-2)
        conv_agree = bool(conv_ref == conv_new)
        z_src_eq_e = bool(torch.equal(z_new[k]["z_src"].float(), te_new))

        rows.append(
            {
                "rank": rank,
                "id": q,
                "key": k,
                "token_ids_sha256_match": int(pf_ref[q]["token_ids_sha256"] == pf_new[q]["token_ids_sha256"]),
                "e_finite": int(e_fin),
                "e_ref_l2": round(e_ref_l2, 6),
                "e_new_l2": round(e_new_l2, 6),
                "e_rel_l2": round(e_rel_l2, 8),
                "e_cosine": round(e_cos, 8),
                "z_finite": int(z_fin),
                "z_src_matches_e_new": int(z_src_eq_e),
                "z_ref_l2": round(z_ref_l2, 6),
                "z_new_l2": round(z_new_l2, 6),
                "z_rel_l2": round(z_rel_l2, 8),
                "z_cosine": round(z_cos, 8),
                "r_1000_ref": round(r1000_ref, 8),
                "r_1000_new": round(r1000_new, 8),
                "r_lowest_ref": round(rlow_ref, 8),
                "r_lowest_new": round(rlow_new, 8),
                "k_star_ref": kstar_ref,
                "k_star_new": kstar_new,
                "conv_ref_lt_1e2": int(conv_ref),
                "conv_new_lt_1e2": int(conv_new),
                "conv_agreement": int(conv_agree),
                "z_item_seconds": round(z_item_sec_map.get(k, 0.0), 2),
            }
        )

    e_rels = sorted(r["e_rel_l2"] for r in rows)
    e_coss = sorted(r["e_cosine"] for r in rows)
    z_rels = sorted(r["z_rel_l2"] for r in rows)
    z_coss = sorted(r["z_cosine"] for r in rows)
    z_secs = sorted(r["z_item_seconds"] for r in rows)

    conv_ref_cnt = sum(r["conv_ref_lt_1e2"] for r in rows)
    conv_new_cnt = sum(r["conv_new_lt_1e2"] for r in rows)
    conv_fail_new_cnt = len(rows) - conv_new_cnt
    conv_agree_cnt = sum(r["conv_agreement"] for r in rows)
    tok_match_cnt = sum(r["token_ids_sha256_match"] for r in rows)
    z_src_eq_cnt = sum(r["z_src_matches_e_new"] for r in rows)

    stop_non_finite = int((e_non_finite_count + z_non_finite_count) > 0)
    stop_conv_fail_gt_5 = int(conv_fail_new_cnt > 5)
    stop_z_rel_l2_gt_0p1 = int(z_rels[-1] > 0.1)
    any_stop_triggered = int(bool(stop_non_finite or stop_conv_fail_gt_5 or stop_z_rel_l2_gt_0p1))

    manifest = {
        "report_id": "STATUS-EXE54R-11",
        "cc_decision_commit": "350577d45145deb32b3f08801b12b8af2bf71012",
        "generated_at_kst": datetime.now(KST).isoformat(),
        "scripts": {
            "enc_script_sha256": sha256_file(enc_script),
            "z_script_sha256": sha256_file(z_script),
            "harness_bf16_sha256": sha256_file(harness_script),
            "helper_sha256": sha256_file(helper_p),
            "dev25_ids_sha256": sha256_file(dev25_ids_p),
            "enc31_ref_sha256": sha256_file(enc31_ref_p),
            "zstar31_ref_sha256": sha256_file(zstar31_ref_p),
        },
        "e_run": {
            "command": cmd_e,
            "returncode": proc_e.returncode,
            "start_kst": e_start_kst,
            "end_kst": e_end_kst,
            "elapsed_seconds": round(t_e_elapsed, 2),
            "mean_seconds_per_item": round(t_e_elapsed / 25.0, 4),
            "out_pt_path": str(enc_out_p),
            "out_pt_sha256": sha256_file(enc_out_p),
            "out_pt_bytes": enc_out_p.stat().st_size,
            "out_meta_sha256": sha256_file(enc_out_meta_p),
            "log_file": enc_log_p.name,
            "log_sha256": sha256_file(enc_log_p),
        },
        "z_run": {
            "command": cmd_z,
            "returncode": proc_z.returncode,
            "start_kst": z_start_kst,
            "end_kst": z_end_kst,
            "elapsed_seconds": round(t_z_elapsed, 2),
            "mean_seconds_per_item_wall": round(t_z_elapsed / 25.0, 2),
            "item_seconds_min": round(z_secs[0], 2),
            "item_seconds_median": round(z_secs[12], 2),
            "item_seconds_mean": round(sum(z_secs) / len(z_secs), 2),
            "item_seconds_max": round(z_secs[-1], 2),
            "out_pt_path": str(z_out_p),
            "out_pt_sha256": sha256_file(z_out_p),
            "out_pt_bytes": z_out_p.stat().st_size,
            "out_meta_sha256": sha256_file(z_out_meta_p),
            "log_file": z_log_p.name,
            "log_sha256": sha256_file(z_log_p),
        },
        "summary": {
            "n_items": len(rows),
            "token_ids_sha256_match_count": tok_match_cnt,
            "z_src_matches_e_new_count": z_src_eq_cnt,
            "e_non_finite_count": e_non_finite_count,
            "z_non_finite_count": z_non_finite_count,
            "e_rel_l2_min": round(e_rels[0], 8),
            "e_rel_l2_median": round(e_rels[12], 8),
            "e_rel_l2_mean": round(sum(e_rels) / len(e_rels), 8),
            "e_rel_l2_max": round(e_rels[-1], 8),
            "e_cosine_min": round(e_coss[0], 8),
            "e_cosine_median": round(e_coss[12], 8),
            "e_cosine_max": round(e_coss[-1], 8),
            "z_rel_l2_min": round(z_rels[0], 8),
            "z_rel_l2_median": round(z_rels[12], 8),
            "z_rel_l2_mean": round(sum(z_rels) / len(z_rels), 8),
            "z_rel_l2_max": round(z_rels[-1], 8),
            "z_cosine_min": round(z_coss[0], 8),
            "z_cosine_median": round(z_coss[12], 8),
            "z_cosine_max": round(z_coss[-1], 8),
            "conv_ref_lt_1e2_count": conv_ref_cnt,
            "conv_new_lt_1e2_count": conv_new_cnt,
            "conv_failure_new_count": conv_fail_new_cnt,
            "conv_agreement_count": conv_agree_cnt,
            "stop_non_finite": stop_non_finite,
            "stop_conv_fail_gt_5": stop_conv_fail_gt_5,
            "stop_z_rel_l2_gt_0p1": stop_z_rel_l2_gt_0p1,
            "any_stop_triggered": any_stop_triggered,
        },
        "per_item": rows,
    }

    man_p = here / "status11_dev25_4090_bf16_manifest.json"
    man_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(
        f"[DEV25-DONE] any_stop={any_stop_triggered} z_rel_l2_max={z_rels[-1]:.6f} conv_new={conv_new_cnt}/25 agree={conv_agree_cnt}/25 z_sec_mean={sum(z_secs)/len(z_secs):.2f}s",
        flush=True,
    )
    if any_stop_triggered:
        sys.exit(2)


if __name__ == "__main__":
    main()
