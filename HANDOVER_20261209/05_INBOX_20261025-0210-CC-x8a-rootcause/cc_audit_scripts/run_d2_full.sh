#!/usr/bin/env bash
# CC 2026-10-25: D2 batch. (1) train latents for X8A47 (legacy evaluator) and X8B47 (g2v12) on train 993 -> /tmp/cts_d2_full/lat_train_*.pt
# (2) D2 teacher-forced answer NLL, dev 200 + train 200, prefix own+empty, checkpoints X8A47 X8B47 X7A47 X7E47 (+X5O47 if files exist). GPUs 5/6/7. New paths only.
set -uo pipefail
cd /home/shoon/cts_e1_s5
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH=/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
PY=/home/shoon/system1_5/.venv/bin/python; D2=/tmp/cts_d2_stage; O=/tmp/cts_d2_full
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
ZA_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZA_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt; ZE_TR=results_s7/zsrc_train1000_P4.pt; ZE_DEV=results_s7/zsrc_heldout600.pt
TGT_DEV=results_s7/p6r/g2v6s1/gen_C.jsonl; TGT_TR=results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl; N=200
echo "=== D2 full start $(date '+%F %T') ==="
for u in $U5 $U6 $U7; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true); echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy $u"; exit 1; }; done
# (1) train latents
CUDA_VISIBLE_DEVICES=$U6 $PY /tmp/cts_x_stage/g2v11_x8a_latents.py --items configs/s7_train_993.json --zstar $ZA_TR --zsrc $ZE_TR --deq_state /tmp/cts_x8a/deq_X8A47.pt --out $O/lat_train_X8A47.pt > $O/lat_train_X8A47.log 2>&1 & p1=$!
CUDA_VISIBLE_DEVICES=$U7 $PY /tmp/cts_x8b_stage/g2v12_x8b_latents.py --items configs/s7_train_993.json --allowed_items configs/s7_train_993.json --zstar $ZA_TR --zsrc $ZE_TR --deq_state /tmp/cts_x8b/deq_X8B47.pt --out $O/lat_train_X8B47.pt > $O/lat_train_X8B47.log 2>&1 & p2=$!
wait $p1; echo "[LAT-train-X8A47] rc=$? $(grep -h SAVE $O/lat_train_X8A47.log | cut -c1-160)"; wait $p2; echo "[LAT-train-X8B47] rc=$? $(grep -h SAVE $O/lat_train_X8B47.log | cut -c1-160)"
# (2) D2 runs
d2() { # gpu tag split mode ckpt lat tgt
  local gpu=$1 T=$2 sp=$3 mode=$4 ck=$5 lat=$6 tgt=$7; local o=$O/d2_${T}_${sp}${N}_${mode}
  [ -f "$ck" ] && [ -f "$lat" ] || { echo "[D2-$T-$sp-$mode] SKIP missing $ck or $lat"; return 0; }
  CUDA_VISIBLE_DEVICES=$gpu $PY -B $D2/d2_fixed_prefix_nll.py --source_root /home/shoon/cts_e1_s5 --stage_dir /tmp/cts_x_stage --split $sp --prefix_mode $mode --max_items $N --checkpoint $ck --latents $lat --targets $tgt --out $o.jsonl > $o.log 2>&1
  echo "[D2-$T-$sp-$mode] rc=$? $(date '+%T') $(tail -n 1 $o.log | cut -c1-120)"
}
X5B=$(ls /tmp/cts_x5/bridge_X5O47.pt 2>/dev/null || true); X5L=$(ls /tmp/cts_s2/oracle_latents.pt 2>/dev/null || true)
( d2 $U5 X8A47 dev own /tmp/cts_x8a/bridge_X8A47.pt /tmp/cts_x8a/latdev_X8A47.pt $TGT_DEV; d2 $U5 X8A47 dev empty /tmp/cts_x8a/bridge_X8A47.pt /tmp/cts_x8a/latdev_X8A47.pt $TGT_DEV; d2 $U5 X8A47 train own /tmp/cts_x8a/bridge_X8A47.pt $O/lat_train_X8A47.pt $TGT_TR; d2 $U5 X8A47 train empty /tmp/cts_x8a/bridge_X8A47.pt $O/lat_train_X8A47.pt $TGT_TR; d2 $U5 X7A47 dev own /tmp/cts_x7/bridge_X7A47.pt $ZA_DEV $TGT_DEV; d2 $U5 X7A47 dev empty /tmp/cts_x7/bridge_X7A47.pt $ZA_DEV $TGT_DEV; d2 $U5 X7A47 train own /tmp/cts_x7/bridge_X7A47.pt $ZA_TR $TGT_TR; d2 $U5 X7A47 train empty /tmp/cts_x7/bridge_X7A47.pt $ZA_TR $TGT_TR ) &
( d2 $U6 X8B47 dev own /tmp/cts_x8b/bridge_X8B47.pt /tmp/cts_x8b/latdev_X8B47.pt $TGT_DEV; d2 $U6 X8B47 dev empty /tmp/cts_x8b/bridge_X8B47.pt /tmp/cts_x8b/latdev_X8B47.pt $TGT_DEV; d2 $U6 X8B47 train own /tmp/cts_x8b/bridge_X8B47.pt $O/lat_train_X8B47.pt $TGT_TR; d2 $U6 X8B47 train empty /tmp/cts_x8b/bridge_X8B47.pt $O/lat_train_X8B47.pt $TGT_TR; d2 $U6 X7E47 dev own /tmp/cts_x7/bridge_X7E47.pt $ZE_DEV $TGT_DEV; d2 $U6 X7E47 dev empty /tmp/cts_x7/bridge_X7E47.pt $ZE_DEV $TGT_DEV; d2 $U6 X7E47 train own /tmp/cts_x7/bridge_X7E47.pt $ZE_TR $TGT_TR; d2 $U6 X7E47 train empty /tmp/cts_x7/bridge_X7E47.pt $ZE_TR $TGT_TR ) &
( if [ -n "$X5B" ] && [ -n "$X5L" ]; then d2 $U7 X5O47 dev own $X5B $X5L $TGT_DEV; d2 $U7 X5O47 dev empty $X5B $X5L $TGT_DEV; d2 $U7 X5O47 train own $X5B $X5L $TGT_TR; d2 $U7 X5O47 train empty $X5B $X5L $TGT_TR; else echo "[D2-X5O47] SKIP bridge=$X5B latents=$X5L"; fi ) &
wait
sha256sum $O/*.jsonl $O/*.summary.json $O/lat_train_*.pt 2>/dev/null
echo "=== D2 full end $(date '+%F %T') ==="; touch $O/D2_DONE
