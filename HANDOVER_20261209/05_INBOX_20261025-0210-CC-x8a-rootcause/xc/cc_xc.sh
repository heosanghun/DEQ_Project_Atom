#!/usr/bin/env bash
# CC 2026-10-26: XC = X7A recipe (bridge-only training on cached fixed-point z*', frozen LM, g2v10 targets/hyperparameters)
# + ONE added term: latent-content contrast (lambda 0.5, margin 1.0 nats; preset, no sweep). Trainer g2v16_contrast_train.py.
# Phase S: smoke (seed 2047, 5 steps, 16 items, GPU 5) must pass. Phase F: seeds 2047/2049/2050 on GPUs 5/6/7, 1500 steps
# -> dev600 gen matched + shuffled (g2v9_gen.py, latents results_s7/g2v2/zstar_zsrcinj_dev600.pt) -> locked grading.
# Comparison baseline = existing X7A47/49/50 (same recipe, lambda=0). New paths only: /tmp/cts_xc, results_s7/p6r/g2v9xc.
set -uo pipefail
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5
ST=/tmp/cts_xc_stage; S=/tmp/cts_x_stage
export PYTHONPATH=$ST:$S:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
PY=/home/shoon/system1_5/.venv/bin/python
TGT=results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl; ZA_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZA_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
W=/tmp/cts_xc; O=results_s7/p6r/g2v9xc; LAM=0.5; MAR=1.0
echo "=== XC start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; df -B1 --output=target,avail / /home | tail -n 2
(cd $ST && sha256sum -c SHA256SUMS.txt) || { echo "[FATAL] stage SHA"; exit 1; }
for f in $W $O; do [ -e $f ] && { echo "[FATAL] exists $f"; exit 1; }; done
mkdir -m 700 $W; mkdir -p $O
sha256sum $ST/g2v16_contrast_train.py $S/g2v9_xattn.py $S/g2v9_train.py $S/g2v9_gen.py $S/make_s0spec_x.py $TGT $ZA_TR $ZA_DEV
for u in $U5 $U6 $U7; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
  echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy $u"; exit 1; }; done
# ---- Phase S: smoke
CUDA_VISIBLE_DEVICES=$U5 $PY -B $ST/g2v16_contrast_train.py --zfile $ZA_TR --targets $TGT --seed 2047 --max_steps 5 --max_items 16 \
  --contrast_lambda $LAM --contrast_margin $MAR --out $W/bridge_S.pt --manifest $W/manifest_S.json > $W/train_S.log 2>&1; rc=$?
echo "[SMOKE] rc=$rc $(date '+%T')"; grep -hE "DATA\]|BRIDGE\]|Step|SAVE" $W/train_S.log | cut -c1-230
[ $rc -eq 0 ] && [ -s $W/bridge_S.pt ] || { echo "[FATAL] smoke failed"; tail -n 25 $W/train_S.log | cut -c1-240; exit 1; }
$PY -c "import json,sys;m=json.load(open(sys.argv[1]));t=m['telemetry'];n=sum(x['contrast_n'] for x in t);print('[SMOKE-CHECK] contrast_n',n,'gap',[x['gap_mean'] for x in t]);sys.exit(0 if n>0 else 1)" $W/manifest_S.json || { echo "[FATAL] contrast term never active"; exit 1; }
# ---- Phase F
run() { # tag seed gpu
  local T=$1 seed=$2 gpu=$3 rc=0
  CUDA_VISIBLE_DEVICES=$gpu $PY -B $ST/g2v16_contrast_train.py --zfile $ZA_TR --targets $TGT --seed $seed --max_steps 1500 \
    --contrast_lambda $LAM --contrast_margin $MAR --out $W/bridge_$T.pt --manifest $W/manifest_$T.json > $W/train_$T.log 2>&1 || rc=$?
  echo "[TR-$T] rc=$rc $(date '+%T') $(grep -h 'Step' $W/train_$T.log | tail -n 1 | cut -c1-170)"
  [ "$rc" -eq 0 ] && [ -s $W/bridge_$T.pt ] || { tail -n 20 $W/train_$T.log | cut -c1-240; echo 1 > $W/rc_$T; return 1; }
  CUDA_VISIBLE_DEVICES=$gpu $PY $S/g2v9_gen.py --ckpt $W/bridge_$T.pt --zfile $ZA_DEV --cond matched --out $O/gen_$T.jsonl > $W/gen_$T.log 2>&1 || rc=$?
  echo "[GEN-$T] rc=$rc rows=$(wc -l < $O/gen_$T.jsonl) $(date '+%T')"; [ "$rc" -eq 0 ] || { echo 1 > $W/rc_$T; return 1; }
  CUDA_VISIBLE_DEVICES=$gpu $PY $S/g2v9_gen.py --ckpt $W/bridge_$T.pt --zfile $ZA_DEV --cond shuffled --out $O/genB1_$T.jsonl > $W/genB1_$T.log 2>&1 || rc=$?
  echo "[GENS-$T] rc=$rc rows=$(wc -l < $O/genB1_$T.jsonl) $(date '+%T')"; echo $rc > $W/rc_$T
}
run XC47 2047 $U5 &
run XC49 2049 $U6 &
run XC50 2050 $U7 &
wait
ok=1
for T in XC47 XC49 XC50; do
  rc=$(cat $W/rc_$T 2>/dev/null || echo 9)
  for f in gen genB1; do
    n=$(wc -l < $O/${f}_$T.jsonl 2>/dev/null || echo 0); u=$($PY -c "import json,sys;print(len({json.loads(l)['id'] for l in open(sys.argv[1]) if l.strip()}))" $O/${f}_$T.jsonl 2>/dev/null || echo 0)
    echo "[CHECK-$f-$T] rc=$rc rows=$n unique_ids=$u"; [ "$rc" -eq 0 ] && [ "$n" -eq 600 ] && [ "$u" -eq 600 ] || ok=0
  done
done
[ "$ok" -eq 1 ] || { echo "[FATAL] one or more runs incomplete; no DONE flag"; exit 1; }
$PY $S/make_s0spec_x.py $W/s0spec.json $O XC47,XC49,XC50
nice -n 19 bash -c "ulimit -v 62914560; $PY scripts/g2v5_s0_grade.py $W/s0spec.json $W/xc_items.json" > $W/grade.log 2>&1; rc=$?; grep "S0" $W/grade.log
[ "$rc" -eq 0 ] && [ "$(grep -c '^\[S0\] ' $W/grade.log)" -eq 7 ] && [ "$(grep -c 'n 600 ' $W/grade.log)" -eq 7 ] || { echo "[FATAL] grading rc=$rc"; exit 1; }
sha256sum $O/*.jsonl $W/xc_items.json $W/manifest_*.json $W/bridge_*.pt
touch $W/XC_DONE.flag; df -B1 --output=target,avail / /home | tail -n 2
echo "=== XC end $(date '+%F %T') ==="
