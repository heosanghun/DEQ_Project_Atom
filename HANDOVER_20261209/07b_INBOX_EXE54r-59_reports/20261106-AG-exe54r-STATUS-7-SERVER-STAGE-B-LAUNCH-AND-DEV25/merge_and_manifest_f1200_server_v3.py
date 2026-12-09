#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""merge_and_manifest_f1200_server_v3.py - Merges N shards (default 2 for GPU 1 & 3 per d29e254/8174d4b)
of zstarF_s{0..N-1}.pt into zstarF.pt, verifies 1,200 keys and finite non-zero (64, 2560) float32 tensors,
verifies existing files if present on resume (Codex cbae12a sec 3.2), and writes zstarF.pt.meta.json
and stage_b_server_manifest.json."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import torch


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def verify_existing_zstar_dict(existing_p: Path, expected_dict: dict) -> None:
    ex = torch.load(existing_p, map_location="cpu", weights_only=False)
    if list(ex.keys()) != list(expected_dict.keys()):
        raise ValueError(f"Existing {existing_p} key order/set mismatch against merged shards")
    for k, rec in expected_dict.items():
        ex_rec = ex[k]
        for tk in ("z_star", "z_src"):
            if not torch.equal(ex_rec[tk], rec[tk]):
                raise ValueError(f"Existing {existing_p} tensor mismatch on {k}[{tk}]")
        for fk in ("r_1000", "r_lowest", "k_star"):
            if ex_rec[fk] != rec[fk]:
                raise ValueError(f"Existing {existing_p} scalar mismatch on {k}[{fk}]")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out_dir", type=Path, required=True)
    ap.add_argument("--stage_dir", type=Path, required=True)
    ap.add_argument("--f_ids", type=Path, required=True)
    ap.add_argument("--enc_f", type=Path, required=True)
    ap.add_argument("--zstar_f", type=Path, required=True)
    ap.add_argument("--num_shards", type=int, default=2)
    args = ap.parse_args()

    f_ids = [int(x) for x in json.loads(args.f_ids.read_text(encoding="utf-8"))]
    if len(f_ids) != 1200 or len(set(f_ids)) != 1200:
        raise ValueError(f"Expected 1200 unique F_ids, got {len(f_ids)}")
    want_keys = [f"q{q:04d}" for q in f_ids]
    want_set = set(want_keys)

    enc_f = torch.load(args.enc_f, map_location="cpu", weights_only=False)
    if set(enc_f.keys()) != want_set:
        raise ValueError(f"encF.pt keys {len(enc_f)} != F_ids 1200")
    for k in want_keys:
        entry = enc_f[k]
        for tk in ("z_src", "z_star"):
            t = entry[tk]
            if tuple(t.shape) != (64, 2560) or t.dtype != torch.float32:
                raise ValueError(f"encF {k}[{tk}] invalid shape/dtype")
            if not bool(torch.isfinite(t).all().item()) or int(torch.count_nonzero(t).item()) == 0:
                raise ValueError(f"encF {k}[{tk}] non-finite or all-zero")

    merged_raw = {}
    shard_shas = {}
    shard_provenance = {}
    for i in range(int(args.num_shards)):
        sp = args.out_dir / f"zstarF_s{i}.pt"
        sj = args.out_dir / f"F_shard{i}.json"
        rc_p = args.out_dir / f"rc_F_s{i}"
        reused_p = args.out_dir / f"reused_F_s{i}"
        if not rc_p.exists() or rc_p.read_text(encoding="utf-8").strip() != "0":
            raise ValueError(f"Shard {i} missing or non-zero original exit code in {rc_p}")
        s_ids = [int(x) for x in json.loads(sj.read_text(encoding="utf-8"))]
        s_want = {f"q{q:04d}" for q in s_ids}
        d = torch.load(sp, map_location="cpu", weights_only=False)
        if set(d.keys()) != s_want:
            raise ValueError(f"Shard {i} keys {len(d)} != expected {len(s_want)}")
        if set(d.keys()) & set(merged_raw.keys()):
            raise ValueError(f"Duplicate keys in shard {i}")
        merged_raw.update(d)
        shard_shas[f"zstarF_s{i}.pt"] = sha256_file(sp)
        shard_shas[f"F_shard{i}.json"] = sha256_file(sj)
        shard_provenance[f"shard_{i}"] = {
            "original_rc": int(rc_p.read_text(encoding="utf-8").strip()),
            "reused_on_resume": bool(reused_p.exists() and reused_p.read_text(encoding="utf-8").strip() == "1"),
            "n_items": len(s_ids),
            "pt_sha256": shard_shas[f"zstarF_s{i}.pt"],
            "ids_json_sha256": shard_shas[f"F_shard{i}.json"],
        }

    if set(merged_raw.keys()) != want_set:
        raise ValueError(f"Merged zstarF keys {len(merged_raw)} != 1200")

    merged = {}
    r1000_list = []
    rlow_list = []
    kstar_list = []
    for q in f_ids:
        k = f"q{q:04d}"
        rec = merged_raw[k]
        for tk in ("z_star", "z_src"):
            t = rec[tk]
            if tuple(t.shape) != (64, 2560) or t.dtype != torch.float32:
                raise ValueError(f"zstarF {k}[{tk}] invalid shape/dtype")
            if not bool(torch.isfinite(t).all().item()) or int(torch.count_nonzero(t).item()) == 0:
                raise ValueError(f"zstarF {k}[{tk}] non-finite or all-zero")
        if not torch.equal(rec["z_src"], enc_f[k]["z_src"]):
            raise ValueError(f"zstarF {k} z_src != encF z_src")
        merged[k] = rec
        r1000_list.append(float(rec["r_1000"]))
        rlow_list.append(float(rec["r_lowest"]))
        kstar_list.append(int(rec["k_star"]))

    zstar_reused = False
    if args.zstar_f.exists():
        verify_existing_zstar_dict(args.zstar_f, merged)
        zstar_reused = True
    else:
        with args.zstar_f.open("xb") as fh:
            torch.save(merged, fh)

    r1000_sorted = sorted(r1000_list)
    rlow_sorted = sorted(rlow_list)
    conv_1000 = sum(x < 1e-2 for x in r1000_list)
    conv_low = sum(x < 1e-2 for x in rlow_list)

    zstar_meta = {
        "n_items": len(merged),
        "num_shards": int(args.num_shards),
        "zstar_f_reused_on_resume": zstar_reused,
        "f_ids_sha256": sha256_file(args.f_ids),
        "encF_sha256": sha256_file(args.enc_f),
        "encF_meta_sha256": sha256_file(Path(str(args.enc_f) + ".meta.json")),
        "zstarF_sha256": sha256_file(args.zstar_f),
        "shard_sha256": shard_shas,
        "shard_provenance": shard_provenance,
        "r_1000_lt_1e2_count": conv_1000,
        "r_1000_lt_1e2_rate": conv_1000 / len(merged),
        "r_1000_median": r1000_sorted[len(r1000_sorted) // 2],
        "r_1000_max": max(r1000_list),
        "r_lowest_lt_1e2_count": conv_low,
        "r_lowest_lt_1e2_rate": conv_low / len(merged),
        "r_lowest_median": rlow_sorted[len(rlow_sorted) // 2],
        "r_lowest_max": max(rlow_list),
        "torch_version": torch.__version__,
    }
    zstar_meta_p = Path(str(args.zstar_f) + ".meta.json")
    if zstar_meta_p.exists():
        ex_meta = json.loads(zstar_meta_p.read_text(encoding="utf-8"))
        for k in ("n_items", "f_ids_sha256", "encF_sha256", "zstarF_sha256", "shard_sha256", "r_1000_lt_1e2_count"):
            if ex_meta.get(k) != zstar_meta[k]:
                raise ValueError(f"Existing {zstar_meta_p} field {k} mismatch against current merge")
    else:
        with zstar_meta_p.open("x", encoding="utf-8") as fh:
            json.dump(zstar_meta, fh, indent=2)

    dev25_repro = json.loads((args.out_dir / "dev25_repro_server.json").read_text(encoding="utf-8"))
    if not dev25_repro.get("all_criteria_met"):
        raise ValueError("Refusing to write stage_b_server_manifest.json when dev25_repro.all_criteria_met is not True")

    manifest = {
        "directive_commit": "3e30638",
        "gpu13_decision_commit": "d29e254",
        "gpu13_claim_resolve_commit": "8174d4b",
        "option_a_commit": "3a53787",
        "gpus_used_uuids": [
            "GPU-9410691f-6857-1642-ec7c-7596970e2f48",
            "GPU-a9fed959-7113-e747-dac4-a515ac50c160",
        ],
        "out_dir": str(args.out_dir),
        "stage_dir": str(args.stage_dir),
        "dev25_repro_summary": {
            "all_criteria_met": dev25_repro["all_criteria_met"],
            "e_within_1e3_count": dev25_repro["e_within_1e3_count"],
            "e_rel_l2_max": dev25_repro["e_rel_l2_max"],
            "z_within_1e2_count": dev25_repro["z_within_1e2_count"],
            "z_rel_l2_max": dev25_repro["z_rel_l2_max"],
            "converged_match_count": dev25_repro["converged_match_count"],
            "token_ids_sha256_match_count": dev25_repro["token_ids_sha256_match_count"],
            "dev25_repro_server_json_sha256": sha256_file(args.out_dir / "dev25_repro_server.json"),
        },
        "f1200_outputs": zstar_meta,
        "zstarF_meta_sha256": sha256_file(zstar_meta_p),
    }
    man_p = args.out_dir / "stage_b_server_manifest.json"
    if man_p.exists():
        ex_man = json.loads(man_p.read_text(encoding="utf-8"))
        if ex_man.get("zstarF_meta_sha256") != manifest["zstarF_meta_sha256"]:
            raise ValueError(f"Existing {man_p} zstarF_meta_sha256 mismatch")
    else:
        with man_p.open("x", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
    print(
        f"[MERGE_F1200_V3_OK] items={len(merged)} shards={args.num_shards} zstarF_sha={zstar_meta['zstarF_sha256']} "
        f"conv_r1000={conv_1000}/1200 median={zstar_meta['r_1000_median']:.3e}",
        flush=True,
    )


if __name__ == "__main__":
    main()
