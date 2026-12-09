#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prepare server stage files for EXE-54R Stage B on server (CC 3e30638)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


COMPARE_DEV25_PY = """#!/usr/bin/env python3
# -*- coding: utf-8 -*-
\"\"\"compare_dev25_server.py - Server-side Stop Point 1 verification for EXE-261106-54R / CC 3e30638.
Compares dev600[:25] E (enc_dev25.pt vs enc31.pt) and Z (zstar_dev25.pt vs zstar31.pt).
Exits 0 iff all 4 preregistered criteria hold across all 25 items:
  1. E relative L2 < 1e-3 (25/25)
  2. Z relative L2 < 1e-2 (25/25)
  3. Convergence classification (r_1000 < 1e-2) parity (25/25)
  4. Prompt token_ids_sha256 parity (25/25)
\"\"\"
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
"""


MERGE_F1200_PY = """#!/usr/bin/env python3
# -*- coding: utf-8 -*-
\"\"\"merge_and_manifest_f1200_server.py - Merges 3 shards of zstarF_s{0,1,2}.pt into zstarF.pt,
verifies 1,200 keys and finite non-zero (64, 2560) float32 tensors, and writes zstarF.pt.meta.json
and stage_b_server_manifest.json.\"\"\"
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out_dir", type=Path, required=True)
    ap.add_argument("--stage_dir", type=Path, required=True)
    ap.add_argument("--f_ids", type=Path, required=True)
    ap.add_argument("--enc_f", type=Path, required=True)
    ap.add_argument("--zstar_f", type=Path, required=True)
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
    for i in range(3):
        sp = args.out_dir / f"zstarF_s{i}.pt"
        sj = args.out_dir / f"F_shard{i}.json"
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

    if set(merged_raw.keys()) != want_set:
        raise ValueError(f"Merged zstarF keys {len(merged_raw)} != 1200")

    # Preserve exact F_ids.json key order in zstarF.pt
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

    if not args.zstar_f.exists():
        with args.zstar_f.open("xb") as fh:
            torch.save(merged, fh)

    r1000_sorted = sorted(r1000_list)
    rlow_sorted = sorted(rlow_list)
    conv_1000 = sum(x < 1e-2 for x in r1000_list)
    conv_low = sum(x < 1e-2 for x in rlow_list)

    zstar_meta = {
        "n_items": len(merged),
        "f_ids_sha256": sha256_file(args.f_ids),
        "encF_sha256": sha256_file(args.enc_f),
        "encF_meta_sha256": sha256_file(Path(str(args.enc_f) + ".meta.json")),
        "zstarF_sha256": sha256_file(args.zstar_f),
        "shard_sha256": shard_shas,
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
    if not zstar_meta_p.exists():
        with zstar_meta_p.open("x", encoding="utf-8") as fh:
            json.dump(zstar_meta, fh, indent=2)

    dev25_repro = json.loads((args.out_dir / "dev25_repro_server.json").read_text(encoding="utf-8"))
    manifest = {
        "directive_commit": "3e30638",
        "option_a_commit": "3a53787",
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
    if not man_p.exists():
        with man_p.open("x", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
    print(
        f"[MERGE_F1200_OK] items={len(merged)} zstarF_sha={zstar_meta['zstarF_sha256']} "
        f"conv_r1000={conv_1000}/1200 median={zstar_meta['r_1000_median']:.3e}",
        flush=True,
    )


if __name__ == "__main__":
    main()
"""


STAGE_B_SH = """#!/usr/bin/env bash
# EXE-261106-54R Stage B on Server (CC 3e30638 / 3a53787, 2026-11-06).
# GPUs 5, 6, 7 only (GPU 4 forbidden). Checks < 1024 MiB & 0 apps before starting.
# Checks disk avail >= 10 GB. Never deletes or overwrites existing files.
# Step 1: dev600[:25] E (enc_dev25.pt) and Z (zstar_dev25.pt on 3 shards) -> compare_dev25_server.py.
# Step 2: If and only if compare_dev25_server.py exits 0, immediately compute F (1,200 items)
#         encF.pt (GPU 5) and zstarF.pt (3 shards on GPUs 5/6/7, chunk=25) -> merge_and_manifest_f1200_server.py.
set -uo pipefail
MODE=${1:-fresh}
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5

A21=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027
ST21=$A21/enc21_stage
ENC_REF=$A21/enc21/enc31.pt
ZSTAR_REF=$A21/enc21b/zstar31.pt
PY=/home/shoon/system1_5/.venv/bin/python

B_ROOT=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106
STAGE=$B_ROOT/exe54r_stage_b_stage
O=$B_ROOT/exe54r_stage_b_out

U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b

fail() { echo "[FATAL] $*"; echo "=== EXE54R STAGE B FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== EXE54R STAGE B $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="

(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v2.txt) || fail "stage_b SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing"

[ "$(sha256sum $ST21/enc_helpers.py | cut -d' ' -f1)" = "fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e" ] || fail "enc_helpers sha"
[ "$(sha256sum $ST21/g2v13_enc_zstar_run_r3.py | cut -d' ' -f1)" = "fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb" ] || fail "g2v13_r3 sha"
[ "$(sha256sum $ENC_REF | cut -d' ' -f1)" = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d" ] || fail "enc31 ref sha"
[ "$(sha256sum $ZSTAR_REF | cut -d' ' -f1)" = "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d" ] || fail "zstar31 ref sha"

if [ "$MODE" = resume ]; then
  [ -d "$O" ] || fail "resume without $O"
else
  [ -e "$O" ] && fail "output dir already exists: $O"
  mkdir -m 700 -p "$O"
fi

AV=$(df -B1 --output=avail "$B_ROOT" | tail -n 1 | tr -d ' ')
echo "[DISK] avail_bytes=$AV"
[ "$AV" -ge 10000000000 ] || fail "disk avail < 10GB"

check_gpus() {
  for u in $U5 $U6 $U7; do
    m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' ')
    a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
    echo "[GPU_CHECK] $u mem_mib=$m apps=$a"
    [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "GPU busy: $u (mem=$m, apps=$a)"
  done
}

check_gpus

# ==============================================================================
# STEP 1: dev600 first 25 items E & Z reproduction check (Stop Point 1 on Server)
# ==============================================================================
if [ ! -e "$O/enc_dev25.pt" ]; then
  echo "[DEV25_E] start $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES=$U5 nice -n 10 $PY -B $STAGE/enc31_latents_exe54r.py \
    --helper $ST21/enc_helpers.py \
    --ids_json $STAGE/dev25_ids.json \
    --out $O/enc_dev25.pt \
    --scale_s 2.513243087120274 > $O/enc_dev25.log 2>&1
  rc=$?
  echo "[DEV25_E] rc=$rc $(date '+%F %T') $(grep -h SAVE $O/enc_dev25.log | cut -c1-200)"
  [ $rc -eq 0 ] && [ -s "$O/enc_dev25.pt" ] || { tail -n 25 $O/enc_dev25.log; fail "enc_dev25 failed"; }
else
  echo "[DEV25_E] reuse existing $O/enc_dev25.pt"
fi

if [ ! -e "$O/zstar_dev25.pt" ]; then
  $PY - "$STAGE/dev25_ids.json" "$O" <<'PYEOF'
import json, os, sys
dv_p, out_d = sys.argv[1:3]
ids = [int(x) for x in json.load(open(dv_p))]
for i in range(3):
    sp = f"{out_d}/dev25_shard{i}.json"
    if not os.path.exists(sp):
        json.dump(ids[i::3], open(sp, "x"))
print("[DEV25_SHARDS]", [len(ids[i::3]) for i in range(3)])
PYEOF

  run_dev25_deq() {
    CUDA_VISIBLE_DEVICES=$2 nice -n 10 $PY -B $ST21/g2v13_enc_zstar_run_r3.py \
      --items $O/dev25_shard$1.json \
      --enc $O/enc_dev25.pt \
      --helper $ST21/enc_helpers.py \
      --out $O/zstar_dev25_s$1.pt \
      --chunk 25 >> $O/zstar_dev25_s$1.log 2>&1
    echo $? > $O/rc_dev25_s$1
  }

  echo "[DEV25_Z] start 3 shards $(date '+%F %T')"
  run_dev25_deq 0 $U5 &
  run_dev25_deq 1 $U6 &
  run_dev25_deq 2 $U7 &
  wait

  for i in 0 1 2; do
    r=$(cat $O/rc_dev25_s$i)
    echo "[DEV25_Z s$i] rc=$r $(grep -h SAVE $O/zstar_dev25_s$i.log | tail -n 1 | cut -c1-200)"
    [ "$r" -eq 0 ] || { tail -n 20 $O/zstar_dev25_s$i.log; fail "zstar_dev25 shard $i failed"; }
  done

  $PY - "$STAGE/dev25_ids.json" "$O" <<'PYEOF'
import json, sys, torch
dv_p, O = sys.argv[1:3]
ids = [int(x) for x in json.load(open(dv_p))]
raw = {}
for i in range(3):
    d = torch.load(f"{O}/zstar_dev25_s{i}.pt", map_location="cpu", weights_only=False)
    if set(d) & set(raw):
        raise SystemExit("[FATAL] duplicate keys in dev25 shards")
    raw.update(d)
ordered = {f"q{q:04d}": raw[f"q{q:04d}"] for q in ids}
with open(f"{O}/zstar_dev25.pt", "xb") as fh:
    torch.save(ordered, fh)
print("[DEV25_MERGE] items", len(ordered))
PYEOF
  [ -s "$O/zstar_dev25.pt" ] || fail "zstar_dev25 merge failed"
else
  echo "[DEV25_Z] reuse existing $O/zstar_dev25.pt"
fi

if [ ! -e "$O/dev25_repro_server.json" ]; then
  $PY -B $STAGE/compare_dev25_server.py \
    --dev25_ids $STAGE/dev25_ids.json \
    --enc_new $O/enc_dev25.pt \
    --enc_ref $ENC_REF \
    --zstar_new $O/zstar_dev25.pt \
    --zstar_ref $ZSTAR_REF \
    --out_json $O/dev25_repro_server.json > $O/compare_dev25_server.log 2>&1
  rc_cmp=$?
  cat $O/compare_dev25_server.log
  [ $rc_cmp -eq 0 ] && [ -s "$O/dev25_repro_server.json" ] || fail "Stop Point 1 failed on server (rc=$rc_cmp)"
else
  echo "[DEV25_CMP] reuse existing $O/dev25_repro_server.json"
  cat $O/compare_dev25_server.log
fi

touch $O/DEV25_PASS.flag
echo "=== STEP 1 (DEV25 REPRO) PASSED $(date '+%F %T') ==="

# ==============================================================================
# STEP 2: F (1,200 items) encF.pt and zstarF.pt across GPUs 5, 6, 7
# ==============================================================================
check_gpus

if [ ! -e "$O/encF.pt" ]; then
  echo "[F_E] start $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES=$U5 nice -n 10 $PY -B $STAGE/enc31_latents_exe54r.py \
    --helper $ST21/enc_helpers.py \
    --ids_json $STAGE/F_ids.json \
    --out $O/encF.pt \
    --scale_s 2.513243087120274 > $O/encF.log 2>&1
  rc=$?
  echo "[F_E] rc=$rc $(date '+%F %T') $(grep -h SAVE $O/encF.log | cut -c1-200)"
  [ $rc -eq 0 ] && [ -s "$O/encF.pt" ] || { tail -n 25 $O/encF.log; fail "encF failed"; }
else
  echo "[F_E] reuse existing $O/encF.pt"
fi

$PY - "$STAGE/F_ids.json" "$O" <<'PYEOF'
import json, os, sys
f_p, out_d = sys.argv[1:3]
ids = [int(x) for x in json.load(open(f_p))]
assert len(ids) == 1200
for i in range(3):
    sp = f"{out_d}/F_shard{i}.json"
    if not os.path.exists(sp):
        json.dump(ids[i::3], open(sp, "x"))
print("[F_SHARDS]", [len(ids[i::3]) for i in range(3)])
PYEOF

run_f_deq() {
  if [ -s "$O/zstarF_s$1.pt" ]; then
    echo "[F_Z s$1] already exists"
    echo 0 > $O/rc_F_s$1
    return 0
  fi
  CUDA_VISIBLE_DEVICES=$2 nice -n 10 $PY -B $ST21/g2v13_enc_zstar_run_r3.py \
    --items $O/F_shard$1.json \
    --enc $O/encF.pt \
    --helper $ST21/enc_helpers.py \
    --out $O/zstarF_s$1.pt \
    --chunk 25 >> $O/zstarF_s$1.log 2>&1
  echo $? > $O/rc_F_s$1
}

echo "[F_Z] start 3 shards (400 items/shard) $(date '+%F %T')"
run_f_deq 0 $U5 &
run_f_deq 1 $U6 &
run_f_deq 2 $U7 &
wait

for i in 0 1 2; do
  r=$(cat $O/rc_F_s$i)
  echo "[F_Z s$i] rc=$r $(grep -h SAVE $O/zstarF_s$i.log | tail -n 1 | cut -c1-200)"
  [ "$r" -eq 0 ] && [ -s "$O/zstarF_s$i.pt" ] || { tail -n 20 $O/zstarF_s$i.log; fail "zstarF shard $i failed"; }
done

$PY -B $STAGE/merge_and_manifest_f1200_server.py \
  --out_dir $O \
  --stage_dir $STAGE \
  --f_ids $STAGE/F_ids.json \
  --enc_f $O/encF.pt \
  --zstar_f $O/zstarF.pt > $O/merge_f1200.log 2>&1
rc_m=$?
cat $O/merge_f1200.log
[ $rc_m -eq 0 ] && [ -s "$O/zstarF.pt" ] && [ -s "$O/stage_b_server_manifest.json" ] || fail "merge_and_manifest_f1200 failed"

sha256sum $STAGE/* $O/enc_dev25.pt $O/enc_dev25.pt.meta.json $O/zstar_dev25.pt $O/dev25_repro_server.json $O/encF.pt $O/encF.pt.meta.json $O/zstarF.pt $O/zstarF.pt.meta.json $O/stage_b_server_manifest.json > $O/SHA256SUMS_out.txt || fail "sha256sum out"
touch $O/STAGE_B_DONE.flag
echo "=== EXE54R STAGE B ALL DONE $(date '+%F %T') ==="
"""


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    cts_file_root = pkg_dir.parents[1]
    stage_dir = pkg_dir / "server_stage"
    stage_dir.mkdir(parents=True, exist_ok=True)

    status1_dir = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    status2_dir = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25"

    shutil.copy2(status2_dir / "enc31_latents_exe54r.py", stage_dir / "enc31_latents_exe54r.py")
    shutil.copy2(status2_dir / "dev25_ids.json", stage_dir / "dev25_ids.json")
    shutil.copy2(status1_dir / "F_ids.json", stage_dir / "F_ids.json")

    (stage_dir / "compare_dev25_server.py").write_text(COMPARE_DEV25_PY, encoding="utf-8", newline="\n")
    (stage_dir / "merge_and_manifest_f1200_server.py").write_text(MERGE_F1200_PY, encoding="utf-8", newline="\n")
    (stage_dir / "exe54r_stage_b_server_v2.sh").write_text(STAGE_B_SH, encoding="utf-8", newline="\n")

    tracked_files = [
        "enc31_latents_exe54r.py",
        "dev25_ids.json",
        "F_ids.json",
        "compare_dev25_server.py",
        "merge_and_manifest_f1200_server.py",
        "exe54r_stage_b_server_v2.sh",
    ]
    sums_lines = [f"{sha256_file(stage_dir / fn)}  {fn}" for fn in tracked_files]
    (stage_dir / "SHA256SUMS_stage_b_v2.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")
    for ln in sums_lines:
        print(ln)


if __name__ == "__main__":
    main()
