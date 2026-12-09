#!/usr/bin/env bash
# scripts-equivalent cc_x8b.sh - X8-D (CC 2026-10-25): X8-B recipe + frozen oracle reader (bridge_X5O47) + DEQ-only training, answer-span CE (repair_mode T) (FP32 trainable DEQ params / optimizer state; Codex candidate
# g2v12_x8b_train.py + g2v12_x8b_latents.py, target_mode=style, spectral_policy=legacy). Everything else as cc_x8a.sh (4a5e4578...):
# seeds 2047/2049/2050 on GPUs 5/6/7: train -> dev latents with trained DEQ -> gen matched/shuffled (g2v9_gen.py) -> grade (g2v5_s0_grade.py).
# New paths only: /tmp/cts_x8b, results_s7/p6r/g2v9x8b. Prints its own SHA.
set -uo pipefail
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
cd /home/shoon/cts_e1_s5
export PYTHONPATH=/tmp/cts_x8d_stage:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
PY=/home/shoon/system1_5/.venv/bin/python
S=/tmp/cts_x_stage; SB=/tmp/cts_x8d_stage; SBL=/tmp/cts_x8b_stage; TGT=results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl
ZA_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZA_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt
ZE_TR=results_s7/zsrc_train1000_P4.pt; ZE_DEV=results_s7/zsrc_heldout600.pt
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
W=/tmp/cts_x8d; O=results_s7/p6r/g2v9x8d
echo "=== X8-D full start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="
for f in $W $O; do [ -e $f ] && { echo "[FATAL] exists $f"; exit 1; }; done
mkdir -m 700 $W; mkdir -p $O
sha256sum $SB/g2v14_x8d_train.py $SB/x8c_objectives.py $SB/x8b_runtime.py $SBL/g2v12_x8b_latents.py /tmp/cts_x5/bridge_X5O47.pt $S/g2v9_xattn.py $S/g2v10_train.py $S/g2v9_gen.py $S/make_s0spec_x.py $TGT $ZA_TR $ZA_DEV $ZE_TR $ZE_DEV /home/shoon/checkpoints/m1_final_frozen.pt
$PY $S/g2v9_xattn.py --selftest || { echo "[FATAL] selftest"; exit 1; }
for u in $U5 $U6 $U7; do
  m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' ')
  a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
  echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy $u"; exit 1; }
done
run() { # tag seed gpu
  local T=$1 seed=$2 gpu=$3
  CUDA_VISIBLE_DEVICES=$gpu $PY -B $SB/g2v14_x8d_train.py --repair_mode T --bridge_init /tmp/cts_x5/bridge_X5O47.pt --freeze_bridge --targets $TGT --seed $seed --max_steps 1500 --probe_every 25 --out_bridge $W/bridge_$T.pt --out_deq $W/deq_$T.pt --manifest $W/manifest_$T.json > $W/train_$T.log 2>&1
  local rc=$?; echo "[TR-$T] rc=$rc $(date '+%T') $(grep -h 'Step' $W/train_$T.log | tail -n 1 | cut -c1-140)"; grep -h 'DATA\]' $W/train_$T.log | cut -c1-230
  [ "$rc" -eq 0 ] && [ -s $W/bridge_$T.pt ] && [ -s $W/deq_$T.pt ] || { echo "[FATAL-$T] training rc=$rc"; tail -n 20 $W/train_$T.log | cut -c1-240; echo 1 > $W/rc_$T; return 1; }
  CUDA_VISIBLE_DEVICES=$gpu $PY $SBL/g2v12_x8b_latents.py --items results_s7/p6_item_order.json --allowed_items results_s7/p6_item_order.json --zstar $ZA_DEV --zsrc $ZE_DEV --deq_state $W/deq_$T.pt --out $W/latdev_$T.pt > $W/lat_$T.log 2>&1; rc=$?
  echo "[LAT-$T] rc=$rc $(date '+%T') $(grep -h 'SAVE' $W/lat_$T.log | cut -c1-160)"
  [ "$rc" -eq 0 ] && [ -s $W/latdev_$T.pt ] || { tail -n 20 $W/lat_$T.log | cut -c1-240; echo 1 > $W/rc_$T; return 1; }
  CUDA_VISIBLE_DEVICES=$gpu $PY $S/g2v9_gen.py --ckpt $W/bridge_$T.pt --zfile $W/latdev_$T.pt --cond matched --out $O/gen_$T.jsonl > $W/gen_$T.log 2>&1; rc=$?
  echo "[GEN-$T] rc=$rc rows=$(wc -l < $O/gen_$T.jsonl) $(date '+%T')"; [ "$rc" -eq 0 ] || { echo 1 > $W/rc_$T; return 1; }
  CUDA_VISIBLE_DEVICES=$gpu $PY $S/g2v9_gen.py --ckpt $W/bridge_$T.pt --zfile $W/latdev_$T.pt --cond shuffled --out $O/genB1_$T.jsonl > $W/genB1_$T.log 2>&1; rc=$?
  echo "[GENS-$T] rc=$rc rows=$(wc -l < $O/genB1_$T.jsonl) $(date '+%T')"; echo $rc > $W/rc_$T
}
run X8D47 2047 $U5 &
run X8D49 2049 $U6 &
run X8D50 2050 $U7 &
wait
ok=1
for T in X8D47 X8D49 X8D50; do
  rc=$(cat $W/rc_$T 2>/dev/null || echo 9)
  for f in gen genB1; do
    n=$(wc -l < $O/${f}_$T.jsonl 2>/dev/null || echo 0); u=$($PY -c "import json,sys;print(len({json.loads(l)['id'] for l in open(sys.argv[1]) if l.strip()}))" $O/${f}_$T.jsonl 2>/dev/null || echo 0)
    echo "[CHECK-$f-$T] rc=$rc rows=$n unique_ids=$u"; [ "$rc" -eq 0 ] && [ "$n" -eq 600 ] && [ "$u" -eq 600 ] || ok=0
  done
done
[ "$ok" -eq 1 ] || { echo "[FATAL] one or more runs incomplete; no DONE flag"; exit 1; }
$PY $S/make_s0spec_x.py $W/s0spec.json $O X8D47,X8D49,X8D50
nice -n 19 bash -c "ulimit -v 62914560; $PY scripts/g2v5_s0_grade.py $W/s0spec.json $W/x8d_items.json" > $W/grade.log 2>&1; rc=$?; grep "S0" $W/grade.log
[ "$rc" -eq 0 ] && [ "$(grep -c '^\[S0\] ' $W/grade.log)" -eq 7 ] && [ "$(grep -c 'n 600 ' $W/grade.log)" -eq 7 ] || { echo "[FATAL] grading rc=$rc"; exit 1; }
sha256sum $O/*.jsonl $W/x8d_items.json $W/manifest_*.json $W/bridge_*.pt $W/deq_*.pt $W/latdev_*.pt $W/latdev_*.res.json
touch $W/X8D_DONE.flag
echo "=== X8-D end $(date '+%F %T') ==="
