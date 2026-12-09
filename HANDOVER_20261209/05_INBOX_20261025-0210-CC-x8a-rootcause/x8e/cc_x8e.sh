#!/usr/bin/env bash
# CC 2026-10-26 PREREG-X8E-20261026: X8E = X8-D recipe (frozen X5O47 reader, DEQ-only FP32, answer-span T, K=2, legacy FP)
# + auxiliary answer-property heads on z_out (aux_lambda 1.0, aux_lr 1e-3; fixed). Control = existing X8D47/49/50 and X8D0.
# Phase S smoke (GPU5, 5 steps, 16 items) -> Phase T train X8E47/49/50 (GPU 5/6/7) -> Phase F features for 7 DEQ states
# (train993/dev600, K=2 from cached z*', fresh residual) -> Phase P info probe (CPU). New paths only.
set -uo pipefail
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5
ST=/tmp/cts_x8e2_stage; PY=/home/shoon/system1_5/.venv/bin/python
TRP=$ST:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts
EVP=$ST:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts
TGT=results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl; READER=/tmp/cts_x5/bridge_X5O47.pt
ZA_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZE_TR=results_s7/zsrc_train1000_P4.pt; ZA_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt; ZE_DEV=results_s7/zsrc_heldout600.pt
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
W=/tmp/cts_x8e2; FO=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/x8e2_feat; LAM=1.0
echo "=== X8E start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; df -B1 --output=target,avail / /home | tail -n 2
(cd $ST && sha256sum -c SHA256SUMS.txt) || { echo "[FATAL] stage SHA"; exit 1; }
for f in $W $FO; do [ -e $f ] && { echo "[FATAL] exists $f"; exit 1; }; done
mkdir -m 700 $W $FO
for u in $U5 $U6 $U7; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
  echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy $u"; exit 1; }; done
TR() { # tag seed gpu steps maxitems
  CUDA_VISIBLE_DEVICES=$3 PYTHONPATH=$TRP $PY -B $ST/g2v17_x8e_train.py --repair_mode T --fp_scale_mode legacy --bridge_init $READER --freeze_bridge \
    --targets $TGT --seed $2 --max_steps $4 --max_items $5 --probe_every 25 --aux_lambda $LAM --aux_lr 1e-3 \
    --out_initial_deq $W/initial_$1.pt --out_bridge $W/bridge_$1.pt --out_deq $W/deq_$1.pt --manifest $W/manifest_$1.json > $W/train_$1.log 2>&1
}
# ---- Phase S
TR S 2047 $U5 5 16; rc=$?; echo "[SMOKE] rc=$rc $(date '+%T')"; grep -hE "AUX\]|DATA\]|Step|SAVE" $W/train_S.log | cut -c1-220
[ $rc -eq 0 ] || { tail -n 25 $W/train_S.log | cut -c1-240; echo "[FATAL] smoke"; exit 1; }
$PY -c "import json,sys;t=json.load(open(sys.argv[1]))['telemetry'];n=sum(1 for x in t if x['aux_loss'] is not None);print('[SMOKE-CHECK] steps_with_aux',n,[x['aux_loss'] for x in t]);sys.exit(0 if n==len(t) else 1)" $W/manifest_S.json || { echo "[FATAL] aux term not active"; exit 1; }
# ---- Phase T
for spec in "X8E47 2047 $U5" "X8E49 2049 $U6" "X8E50 2050 $U7"; do set -- $spec
  ( TR $1 $2 $3 1500 0; rc=$?; echo "[TR-$1] rc=$rc $(date '+%T') $(grep -h 'Step' $W/train_$1.log | tail -n 1 | cut -c1-200)"; echo $rc > $W/rc_$1 ) &
done; wait
for T in X8E47 X8E49 X8E50; do [ "$(cat $W/rc_$T 2>/dev/null)" = 0 ] && [ -s $W/deq_$T.pt ] || { echo "[FATAL] training $T"; tail -n 20 $W/train_$T.log | cut -c1-240; exit 1; }; done
# ---- Phase F
FE() { # tag statefile gpu
  CUDA_VISIBLE_DEVICES=$3 PYTHONPATH=$EVP $PY -B $ST/feat_extract.py --evaluator /tmp/cts_x8b_stage/g2v12_x8b_latents.py --backbone /home/shoon/checkpoints/m1_final_frozen.pt \
    --zstar_train $ZA_TR --zsrc_train $ZE_TR --zstar_dev $ZA_DEV --zsrc_dev $ZE_DEV --train_order configs/s7_train_993.json --dev_order results_s7/p6_item_order.json \
    --state $2 --out $FO/$1.feat.pt > $FO/$1.log 2>&1; local rc=$?
  echo "[FEAT-$1] rc=$rc $(date '+%T') $(grep -hE 'DONE-' $FO/$1.log | tr '\n' ' ')"
}
( FE X8E47 $W/deq_X8E47.pt $U5; FE X8D47 /tmp/cts_x8d/deq_X8D47.pt $U5; FE X8D0 /tmp/cts_x8d0/deq_initial2047.pt $U5 ) &
( FE X8E49 $W/deq_X8E49.pt $U6; FE X8D49 /tmp/cts_x8d/deq_X8D49.pt $U6 ) &
( FE X8E50 $W/deq_X8E50.pt $U7; FE X8D50 /tmp/cts_x8d/deq_X8D50.pt $U7 ) &
wait
for T in X8E47 X8E49 X8E50 X8D47 X8D49 X8D50 X8D0; do [ -s $FO/$T.feat.pt ] || { echo "[FATAL] features $T"; exit 1; }; done
# ---- Phase P
SETS=""; for T in X8D0 X8D47 X8D49 X8D50 X8E47 X8E49 X8E50; do SETS="$SETS --set $T=FEAT:$FO/$T.feat.pt"; done
CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 PYTHONPATH=$EVP nice -n 19 $PY -B $ST/info_probe_feat.py --evaluator /tmp/cts_x8b_stage/g2v12_x8b_latents.py \
  --train_order configs/s7_train_993.json --dev_order results_s7/p6_item_order.json $SETS --out $FO/x8e_info_probe.json > $FO/x8e_info_probe.log 2>&1; rc=$?
echo "[PROBE] rc=$rc $(date '+%T')"; grep -hE "^\[" $FO/x8e_info_probe.log | cut -c1-230
sha256sum $ST/*.py $W/manifest_*.json $W/deq_*.pt $W/initial_*.pt $FO/*.feat.pt $FO/x8e_info_probe.json 2>/dev/null
df -B1 --output=target,avail / /home | tail -n 2; touch $W/X8E_DONE.flag; echo "=== X8E end $(date '+%F %T') ==="
