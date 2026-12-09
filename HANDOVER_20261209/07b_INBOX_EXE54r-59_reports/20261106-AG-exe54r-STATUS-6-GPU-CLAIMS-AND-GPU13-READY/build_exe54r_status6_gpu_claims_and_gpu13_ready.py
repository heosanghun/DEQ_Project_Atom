from __future__ import annotations

import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(r"D:\AI\CTS_file")
CTS_ROOT = Path(r"D:\AI\cts")
OUT_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-6-GPU-CLAIMS-AND-GPU13-READY"
STATUS5_STAGE_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25" / "server_stage"
CC_DIR = REPO_ROOT / "INBOX" / "20261025-0210-CC-x8a-rootcause"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


RAW_SSH_CHECK_OUTPUT = """===GPU_CLAIMS===
# GPU 점유 등록부

규칙: 잡기 전에 적고, 놓으면 지운다. 남의 claim 이 있는 GPU 는 건드리지 않는다.
주의: claim 이 없다는 것이 "비어 있다"는 증거는 아니다. nvidia-smi 확인을 대체하지 못한다.

## claim
gpu: 0
owner: system3
container: system3_gpu0
job: E4-diag EWC targeting (2 streams, ~10min)
started: 2026-07-25T16:20+09:00
release_when: CTS 요청 시 즉시. 짧은 작업이라 중단해도 손실 없음.

## [S4] System 4 track - instrumented fairness audit (diagnostic)
- claimed_at: 2026-07-25T16:07:12+09:00
- gpu_index: 7  (uuid GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b) -- CORRECTED: container is pinned to exactly this one device (nvidia-smi -L inside container), earlier claim of 6 was wrong and never ran on GPU
- container: system4_controls_gpu7  (name is historical; container-local device 0 == host GPU 7, verified by UUID not by name)
- workspace: /home/shoon/shoon_system4_v3 -> /ws
- basis [M]: docker ps shows cts_eval_container running only "tail -f /dev/null";
  nvidia-smi compute-apps lists exactly one PID (3956601, sys15_deltaw_gpu3) on GPU 3.
  GPU 6 = 19 MiB / 0 %. No CTS GPU memory anywhere.
- expected duration: ~20 min, checkpointed by task

## [HRM_repro] HRM paper reproduction (sims via Antigravity)
- claimed_at: 2026-10-30T00:03+09:00
- gpu_index: 4,5,1,3,6,7  (GPU 2 excluded - thermal; GPU 0 not CUDA-usable; pinned by UUID)
- workspace: /home/shoon/HRM_repro (separate venv; does not touch system1_5/harness_gdec/SEALED)
- job: HRM Sudoku/Maze/ARC training (torchrun DDP), multi-day
- release_when: on request / after runs finish
===GPU13===
0, GPU-71be98b0-6b81-9257-c622-97dc97d46480, 00000000:6F:00.0, 30 MiB, 49140 MiB
1, GPU-9410691f-6857-1642-ec7c-7596970e2f48, 00000000:72:00.0, 19 MiB, 49140 MiB
2, GPU-c81311d8-d210-3857-843e-bb38d24771e1, 00000000:76:00.0, 19 MiB, 49140 MiB
3, GPU-a9fed959-7113-e747-dac4-a515ac50c160, 00000000:77:00.0, 19 MiB, 49140 MiB
4, GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5, 00000000:D1:00.0, 32402 MiB, 49140 MiB
5, GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a, 00000000:D2:00.0, 32418 MiB, 49140 MiB
6, GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c, 00000000:D5:00.0, 32418 MiB, 49140 MiB
7, GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b, 00000000:D6:00.0, 32402 MiB, 49140 MiB
===APPS13===
GPU-9410691f-6857-1642-ec7c-7596970e2f48, [N/A], [N/A], [N/A]
GPU-a9fed959-7113-e747-dac4-a515ac50c160, [N/A], [N/A], [N/A]
===OUT_DIR===
total 8
drwx------ 2 shoon shoon 4096 11월  6 13:04 .
drwxrwxr-x 4 shoon shoon 4096 11월  6 13:04 ..
"""

MERGE_V2_PY = """#!/usr/bin/env python3
# -*- coding: utf-8 -*-
\"\"\"merge_and_manifest_f1200_server_v2.py - Merges N shards (default 2 for GPU 1 & 3 per d29e254)
of zstarF_s{0..N-1}.pt into zstarF.pt, verifies 1,200 keys and finite non-zero (64, 2560) float32 tensors,
and writes zstarF.pt.meta.json and stage_b_server_manifest.json.\"\"\"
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
    for i in range(int(args.num_shards)):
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
        "num_shards": int(args.num_shards),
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
        "gpu13_decision_commit": "d29e254",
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
    if not man_p.exists():
        with man_p.open("x", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
    print(
        f"[MERGE_F1200_V2_OK] items={len(merged)} shards={args.num_shards} zstarF_sha={zstar_meta['zstarF_sha256']} "
        f"conv_r1000={conv_1000}/1200 median={zstar_meta['r_1000_median']:.3e}",
        flush=True,
    )


if __name__ == "__main__":
    main()
"""

LAUNCHER_V3_GPU13_SH = """#!/usr/bin/env bash
# EXE-261106-54R Stage B on Server GPUs 1 & 3 (CC d29e254 / 3e30638 / 3a53787, 2026-11-06).
# Strictly uses ONLY GPU 1 (GPU-9410691f-6857-1642-ec7c-7596970e2f48) and GPU 3 (GPU-a9fed959-7113-e747-dac4-a515ac50c160).
# Forbids GPU 0, GPU 2, GPU 4, and GPUs 5-7 (HRM_repro).
# Logs PCI bus IDs at start, checks < 1024 MiB & 0 apps before Step 1 and Step 2, checks disk >= 10 GB.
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

U1=GPU-9410691f-6857-1642-ec7c-7596970e2f48
U3=GPU-a9fed959-7113-e747-dac4-a515ac50c160
FORBIDDEN_U0=GPU-71be98b0-6b81-9257-c622-97dc97d46480
FORBIDDEN_U2=GPU-c81311d8-d210-3857-843e-bb38d24771e1
FORBIDDEN_U4=GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5

fail() { echo "[FATAL] $*"; echo "=== EXE54R STAGE B FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== EXE54R STAGE B GPU13 $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="

for u in $U1 $U3; do
  if [ "$u" = "$FORBIDDEN_U0" ] || [ "$u" = "$FORBIDDEN_U2" ] || [ "$u" = "$FORBIDDEN_U4" ]; then
    fail "Forbidden GPU UUID in target list: $u"
  fi
done

(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v3_gpu13.txt) || fail "stage_b_v3_gpu13 SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing"

[ "$(sha256sum $ST21/enc_helpers.py | cut -d' ' -f1)" = "fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e" ] || fail "enc_helpers sha"
[ "$(sha256sum $ST21/g2v13_enc_zstar_run_r3.py | cut -d' ' -f1)" = "fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb" ] || fail "g2v13_r3 sha"
[ "$(sha256sum $ENC_REF | cut -d' ' -f1)" = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d" ] || fail "enc31 ref sha"
[ "$(sha256sum $ZSTAR_REF | cut -d' ' -f1)" = "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d" ] || fail "zstar31 ref sha"

if [ "$MODE" = resume ]; then
  [ -d "$O" ] || fail "resume without $O"
else
  if [ -d "$O" ] && [ -z "$(ls -A "$O")" ]; then
    echo "[OUT_DIR] reusing empty directory $O created prior to pre-flight stop"
  elif [ -e "$O" ]; then
    fail "non-empty output dir already exists: $O"
  else
    mkdir -m 700 -p "$O"
  fi
fi

AV=$(df -B1 --output=avail "$B_ROOT" | tail -n 1 | tr -d ' ')
echo "[DISK] avail_bytes=$AV"
[ "$AV" -ge 10000000000 ] || fail "disk avail < 10GB"

check_gpus_and_log_pci() {
  for u in $U1 $U3; do
    bus=$(nvidia-smi --query-gpu=pci.bus_id --format=csv,noheader -i $u | tr -d ' ')
    idx=$(nvidia-smi --query-gpu=index --format=csv,noheader -i $u | tr -d ' ')
    m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' ')
    a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
    echo "[GPU_CHECK_PCI] index=$idx uuid=$u pci_bus_id=$bus mem_mib=$m apps=$a"
    [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "GPU busy: $u (pci=$bus, mem=$m, apps=$a)"
  done
}

check_gpus_and_log_pci

# ==============================================================================
# STEP 1: dev600 first 25 items E & Z reproduction check (Stop Point 1 on Server)
# ==============================================================================
if [ ! -e "$O/enc_dev25.pt" ]; then
  echo "[DEV25_E] start on U1 ($U1) $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES=$U1 nice -n 10 $PY -B $STAGE/enc31_latents_exe54r.py \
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
for i in range(2):
    sp = f"{out_d}/dev25_shard{i}.json"
    if not os.path.exists(sp):
        json.dump(ids[i::2], open(sp, "x"))
print("[DEV25_SHARDS_2GPU]", [len(ids[i::2]) for i in range(2)])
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

  echo "[DEV25_Z] start 2 shards on U1/U3 $(date '+%F %T')"
  run_dev25_deq 0 $U1 &
  run_dev25_deq 1 $U3 &
  wait

  for i in 0 1; do
    r=$(cat $O/rc_dev25_s$i)
    echo "[DEV25_Z s$i] rc=$r $(grep -h SAVE $O/zstar_dev25_s$i.log | tail -n 1 | cut -c1-200)"
    [ "$r" -eq 0 ] || { tail -n 20 $O/zstar_dev25_s$i.log; fail "zstar_dev25 shard $i failed"; }
  done

  $PY - "$STAGE/dev25_ids.json" "$O" <<'PYEOF'
import json, sys, torch
dv_p, O = sys.argv[1:3]
ids = [int(x) for x in json.load(open(dv_p))]
raw = {}
for i in range(2):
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
# STEP 2: F (1,200 items) encF.pt and zstarF.pt across GPUs 1 & 3 (600 items/shard)
# ==============================================================================
check_gpus_and_log_pci

if [ ! -e "$O/encF.pt" ]; then
  echo "[F_E] start on U1 ($U1) $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES=$U1 nice -n 10 $PY -B $STAGE/enc31_latents_exe54r.py \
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
for i in range(2):
    sp = f"{out_d}/F_shard{i}.json"
    if not os.path.exists(sp):
        json.dump(ids[i::2], open(sp, "x"))
print("[F_SHARDS_2GPU]", [len(ids[i::2]) for i in range(2)])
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

echo "[F_Z] start 2 shards (600 items/shard) on U1/U3 $(date '+%F %T')"
run_f_deq 0 $U1 &
run_f_deq 1 $U3 &
wait

for i in 0 1; do
  r=$(cat $O/rc_F_s$i)
  echo "[F_Z s$i] rc=$r $(grep -h SAVE $O/zstarF_s$i.log | tail -n 1 | cut -c1-200)"
  [ "$r" -eq 0 ] && [ -s "$O/zstarF_s$i.pt" ] || { tail -n 20 $O/zstarF_s$i.log; fail "zstarF shard $i failed"; }
done

$PY -B $STAGE/merge_and_manifest_f1200_server_v2.py \
  --out_dir $O \
  --stage_dir $STAGE \
  --f_ids $STAGE/F_ids.json \
  --enc_f $O/encF.pt \
  --zstar_f $O/zstarF.pt \
  --num_shards 2 > $O/merge_f1200.log 2>&1
rc_m=$?
cat $O/merge_f1200.log
[ $rc_m -eq 0 ] && [ -s "$O/zstarF.pt" ] && [ -s "$O/stage_b_server_manifest.json" ] || fail "merge_and_manifest_f1200_v2 failed"

sha256sum $STAGE/* $O/enc_dev25.pt $O/enc_dev25.pt.meta.json $O/zstar_dev25.pt $O/dev25_repro_server.json $O/encF.pt $O/encF.pt.meta.json $O/zstarF.pt $O/zstarF.pt.meta.json $O/stage_b_server_manifest.json > $O/SHA256SUMS_out.txt || fail "sha256sum out"
touch $O/STAGE_B_DONE.flag
echo "=== EXE54R STAGE B ALL DONE $(date '+%F %T') ==="
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_check_path = OUT_DIR / "server_gpu_claims_and_gpu13_check.txt"
    raw_check_path.write_text(RAW_SSH_CHECK_OUTPUT, encoding="utf-8", newline="\n")

    merge_v2_path = OUT_DIR / "merge_and_manifest_f1200_server_v2.py"
    merge_v2_path.write_text(MERGE_V2_PY, encoding="utf-8", newline="\n")

    launcher_v3_path = OUT_DIR / "exe54r_stage_b_server_v3_gpu13.sh"
    launcher_v3_path.write_text(LAUNCHER_V3_GPU13_SH, encoding="utf-8", newline="\n")

    # Build SHA256SUMS_stage_b_v3_gpu13.txt covering existing staged files + new v2/v3 files
    staged_items = [
        ("enc31_latents_exe54r.py", sha256_file(STATUS5_STAGE_DIR / "enc31_latents_exe54r.py")),
        ("dev25_ids.json", sha256_file(STATUS5_STAGE_DIR / "dev25_ids.json")),
        ("F_ids.json", sha256_file(STATUS5_STAGE_DIR / "F_ids.json")),
        ("compare_dev25_server.py", sha256_file(STATUS5_STAGE_DIR / "compare_dev25_server.py")),
        ("merge_and_manifest_f1200_server_v2.py", sha256_file(merge_v2_path)),
        ("exe54r_stage_b_server_v3_gpu13.sh", sha256_file(launcher_v3_path)),
    ]
    sums_v3_path = OUT_DIR / "SHA256SUMS_stage_b_v3_gpu13.txt"
    sums_v3_text = "".join(f"{digest}  {name}\n" for name, digest in staged_items)
    sums_v3_path.write_text(sums_v3_text, encoding="utf-8", newline="\n")

    sftp_batch_path = OUT_DIR / "sftp_upload_stage_b_v3_gpu13.txt"
    sftp_lines = [
        "cd /home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage",
        f"put {merge_v2_path.as_posix()} merge_and_manifest_f1200_server_v2.py",
        f"put {launcher_v3_path.as_posix()} exe54r_stage_b_server_v3_gpu13.sh",
        f"put {sums_v3_path.as_posix()} SHA256SUMS_stage_b_v3_gpu13.txt",
        "ls -la",
    ]
    sftp_batch_path.write_text("\n".join(sftp_lines) + "\n", encoding="utf-8", newline="\n")

    # Upload via shared/cts_ssh.py sftp
    sftp_res = subprocess.run(
        [
            sys.executable,
            str(CTS_ROOT / "shared" / "cts_ssh.py"),
            "sftp",
            "-b",
            str(sftp_batch_path),
            "cts-server",
            "--purpose",
            "exe54r_upload_stage_b_v3_gpu13",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    sftp_log_path = OUT_DIR / "sftp_upload_stage_b_v3_gpu13.log"
    sftp_log_path.write_text((sftp_res.stdout or "") + (sftp_res.stderr or ""), encoding="utf-8", newline="\n")
    if sftp_res.returncode != 0:
        raise RuntimeError(f"SFTP upload failed: {sftp_res.stdout}\n{sftp_res.stderr}")

    cc_gpu13_doc = CC_DIR / "DECISION-CC-EXE54R-STAGE-B-GPU13-20261106.md"
    manifest = {
        "status_id": "STATUS-EXE54R-6-GPU-CLAIMS-CHECK-AND-GPU13-STAGE",
        "created_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "directive": {
            "commit": "d29e2548c38a0f05ab3e3184f21c8c812e87385d",
            "file": cc_gpu13_doc.relative_to(REPO_ROOT).as_posix(),
            "sha256": sha256_file(cc_gpu13_doc),
            "lines": len(cc_gpu13_doc.read_text(encoding="utf-8").splitlines()),
            "bytes": cc_gpu13_doc.stat().st_size,
        },
        "gpu_claims_inspection": {
            "check_output_file": raw_check_path.name,
            "check_output_sha256": sha256_file(raw_check_path),
            "claims_entries_count": 3,
            "gpu1_claimed_in_gpu_claims_md": True,
            "gpu3_claimed_in_gpu_claims_md": True,
            "conflicting_claim_section": "[HRM_repro] HRM paper reproduction (sims via Antigravity)",
            "conflicting_claim_claimed_at": "2026-10-30T00:03+09:00",
            "conflicting_claim_gpu_index_field": "4,5,1,3,6,7",
            "conflicting_claim_workspace": "/home/shoon/HRM_repro",
            "conflicting_claim_release_when": "on request / after runs finish",
            "stopped_before_gpu_start_per_d29e254_sec2_3": True,
        },
        "gpu_1_and_3_live_status": [
            {
                "gpu_index": 1,
                "gpu_uuid": "GPU-9410691f-6857-1642-ec7c-7596970e2f48",
                "pci_bus_id": "00000000:72:00.0",
                "memory_used_mib": 19,
                "memory_total_mib": 49140,
                "compute_apps_count": 0,
                "listed_in_gpu_claims_md": True,
            },
            {
                "gpu_index": 3,
                "gpu_uuid": "GPU-a9fed959-7113-e747-dac4-a515ac50c160",
                "pci_bus_id": "00000000:77:00.0",
                "memory_used_mib": 19,
                "memory_total_mib": 49140,
                "compute_apps_count": 0,
                "listed_in_gpu_claims_md": True,
            },
        ],
        "staged_v3_gpu13_files": {
            "merge_and_manifest_f1200_server_v2_sha256": sha256_file(merge_v2_path),
            "merge_and_manifest_f1200_server_v2_lines": len(MERGE_V2_PY.splitlines()),
            "exe54r_stage_b_server_v3_gpu13_sha256": sha256_file(launcher_v3_path),
            "exe54r_stage_b_server_v3_gpu13_lines": len(LAUNCHER_V3_GPU13_SH.splitlines()),
            "sha256sums_stage_b_v3_gpu13_sha256": sha256_file(sums_v3_path),
            "sftp_upload_exit_code": sftp_res.returncode,
            "num_shards": 2,
            "items_per_f_shard": 600,
            "dev25_shard0_items": 13,
            "dev25_shard1_items": 12,
        },
    }
    man_path = OUT_DIR / "status6_gpu_claims_and_gpu13_ready_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[BUILD-STATUS6-OK] manifest={man_path} sha256={sha256_file(man_path)}")


if __name__ == "__main__":
    main()
