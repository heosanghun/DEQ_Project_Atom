#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compare_dev25_server.py - Server-side Stop Point 1 verification for EXE-261106-54R / CC 3e30638.
Compares dev600[:25] E (enc_dev25.pt vs enc31.pt) and Z (zstar_dev25.pt vs zstar31.pt).
Exits 0 iff all 4 preregistered criteria hold across all 25 items:
  1. E relative L2 < 1e-3 (25/25)
  2. Z relative L2 < 1e-2 (25/25)
  3. Convergence classification (r_1000 < 1e-2) parity (25/25)
  4. Prompt token_ids_sha256 parity (25/25)
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import torch


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev25_ids", type=Path, required=True)
    ap.add_argument("--enc_new", type=Path, required=True)
    ap.add_argument("--enc_ref", type=Path, required=True)
    ap.add_argument("--zstar_new", type=Path, required=True)
    ap.add_argument("--zstar_ref", type=Path, required=True)
    ap.add_argument("--out_json", type=Path, required=True)
    args = ap.parse_args()

    if args.out_json.exists():
        raise FileExistsError(args.out_json)

    ids = [int(x) for x in json.loads(args.dev25_ids.read_text(encoding="utf-8"))]
    if len(ids) != 25:
        raise ValueError(f"Expected 25 items, got {len(ids)}")

    enc_new = torch.load(args.enc_new, map_location="cpu", weights_only=False)
    enc_ref = torch.load(args.enc_ref, map_location="cpu", weights_only=False)
    enc_new_meta_p = Path(str(args.enc_new) + ".meta.json")
    enc_ref_meta_p = Path(str(args.enc_ref) + ".meta.json")
    enc_new_meta = json.loads(enc_new_meta_p.read_text(encoding="utf-8"))
    enc_ref_meta = json.loads(enc_ref_meta_p.read_text(encoding="utf-8"))

    z_new = torch.load(args.zstar_new, map_location="cpu", weights_only=False)
    z_ref = torch.load(args.zstar_ref, map_location="cpu", weights_only=False)

    per_item = []
    e_rel_l2s = []
    z_rel_l2s = []
    e_pass_count = 0
    z_pass_count = 0
    conv_match_count = 0
    tok_match_count = 0
    new_conv_count = 0
    ref_conv_count = 0

    for idx_pos, q in enumerate(ids):
        k = f"q{q:04d}"
        if k not in enc_new or k not in enc_ref:
            raise KeyError(f"Missing key {k} in enc_new or enc_ref")
        if k not in z_new or k not in z_ref:
            raise KeyError(f"Missing key {k} in zstar_new or zstar_ref")

        t_e_new = enc_new[k]["z_src"].float()
        t_e_ref = enc_ref[k]["z_src"].float()
        e_diff = float(torch.linalg.vector_norm(t_e_new - t_e_ref).item())
        e_ref_norm = float(torch.linalg.vector_norm(t_e_ref).item())
        e_new_norm = float(torch.linalg.vector_norm(t_e_new).item())
        e_rel_l2 = e_diff / max(e_ref_norm, 1e-12)
        e_max_abs = float((t_e_new - t_e_ref).abs().max().item())
        e_ok = bool(e_rel_l2 < 1e-3)
        if e_ok:
            e_pass_count += 1
        e_rel_l2s.append(e_rel_l2)

        t_z_new = z_new[k]["z_star"].float()
        t_z_ref = z_ref[k]["z_star"].float()
        z_diff = float(torch.linalg.vector_norm(t_z_new - t_z_ref).item())
        z_ref_norm = float(torch.linalg.vector_norm(t_z_ref).item())
        z_new_norm = float(torch.linalg.vector_norm(t_z_new).item())
        z_rel_l2 = z_diff / max(z_ref_norm, 1e-12)
        z_max_abs = float((t_z_new - t_z_ref).abs().max().item())
        z_ok = bool(z_rel_l2 < 1e-2)
        if z_ok:
            z_pass_count += 1
        z_rel_l2s.append(z_rel_l2)

        r1000_new = float(z_new[k]["r_1000"])
        r1000_ref = float(z_ref[k]["r_1000"])
        rlow_new = float(z_new[k]["r_lowest"])
        rlow_ref = float(z_ref[k]["r_lowest"])
        kstar_new = int(z_new[k]["k_star"])
        kstar_ref = int(z_ref[k]["k_star"])

        conv_new = bool(r1000_new < 1e-2)
        conv_ref = bool(r1000_ref < 1e-2)
        if conv_new:
            new_conv_count += 1
        if conv_ref:
            ref_conv_count += 1
        conv_ok = bool(conv_new == conv_ref)
        if conv_ok:
            conv_match_count += 1

        tok_new = str(enc_new_meta["per_item"][str(q)]["token_ids_sha256"])
        tok_ref = str(enc_ref_meta["per_item"][str(q)]["token_ids_sha256"])
        tok_ok = bool(tok_new == tok_ref)
        if tok_ok:
            tok_match_count += 1

        per_item.append({
            "pos": idx_pos,
            "item_id": q,
            "key": k,
            "token_ids_sha256_new": tok_new,
            "token_ids_sha256_ref": tok_ref,
            "token_ids_sha256_match": tok_ok,
            "e_new_l2_norm": e_new_norm,
            "e_ref_l2_norm": e_ref_norm,
            "e_diff_l2_norm": e_diff,
            "e_rel_l2": e_rel_l2,
            "e_max_abs_diff": e_max_abs,
            "e_within_1e3": e_ok,
            "z_new_l2_norm": z_new_norm,
            "z_ref_l2_norm": z_ref_norm,
            "z_diff_l2_norm": z_diff,
            "z_rel_l2": z_rel_l2,
            "z_max_abs_diff": z_max_abs,
            "z_within_1e2": z_ok,
            "r_1000_new": r1000_new,
            "r_1000_ref": r1000_ref,
            "r_lowest_new": rlow_new,
            "r_lowest_ref": rlow_ref,
            "k_star_new": kstar_new,
            "k_star_ref": kstar_ref,
            "converged_new": conv_new,
            "converged_ref": conv_ref,
            "converged_match": conv_ok,
        })

    all_criteria_met = bool(
        e_pass_count == 25
        and z_pass_count == 25
        and conv_match_count == 25
        and tok_match_count == 25
    )

    payload = {
        "n_items": 25,
        "all_criteria_met": all_criteria_met,
        "e_within_1e3_count": e_pass_count,
        "e_rel_l2_max": max(e_rel_l2s),
        "e_rel_l2_mean": sum(e_rel_l2s) / len(e_rel_l2s),
        "e_rel_l2_min": min(e_rel_l2s),
        "z_within_1e2_count": z_pass_count,
        "z_rel_l2_max": max(z_rel_l2s),
        "z_rel_l2_mean": sum(z_rel_l2s) / len(z_rel_l2s),
        "z_rel_l2_min": min(z_rel_l2s),
        "converged_match_count": conv_match_count,
        "converged_new_count": new_conv_count,
        "converged_ref_count": ref_conv_count,
        "token_ids_sha256_match_count": tok_match_count,
        "input_hashes": {
            "dev25_ids_sha256": sha256_file(args.dev25_ids),
            "enc_new_sha256": sha256_file(args.enc_new),
            "enc_new_meta_sha256": sha256_file(enc_new_meta_p),
            "enc_ref_sha256": sha256_file(args.enc_ref),
            "enc_ref_meta_sha256": sha256_file(enc_ref_meta_p),
            "zstar_new_sha256": sha256_file(args.zstar_new),
            "zstar_ref_sha256": sha256_file(args.zstar_ref),
        },
        "torch_version": torch.__version__,
        "per_item": per_item,
    }
    with args.out_json.open("x", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(
        f"[COMPARE_DEV25] all_met={all_criteria_met} "
        f"e_max={payload['e_rel_l2_max']:.3e} ({e_pass_count}/25) "
        f"z_max={payload['z_rel_l2_max']:.3e} ({z_pass_count}/25) "
        f"conv={conv_match_count}/25 tok={tok_match_count}/25",
        flush=True,
    )
    sys.exit(0 if all_criteria_met else 1)


if __name__ == "__main__":
    main()
