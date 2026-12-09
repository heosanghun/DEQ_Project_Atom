#!/usr/bin/env bash
# CC 2026-10-25 22:3x: (A) Codex ROOTCAUSE-STEPS step 2 read-only map probe (initial2047 vs X8D47, train ID 14) on GPU 6,
# then D2 X8D0 dev own/empty on GPU 6; (B) D2 X8D47 dev own/empty on GPU 5; (C) train201 subset (Codex prepare_d2_subset.py) ->
# train201 latents with trained X8D47 DEQ -> D2 X8D47 train own/empty on GPU 7. New paths only; nothing existing modified.
set -euo pipefail
cd /home/shoon/cts_e1_s5
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
PY=/home/shoon/system1_5/.venv/bin/python; ST=/tmp/cts_rc_stage; D2=/tmp/cts_d2_stage
O=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/d2_x8d
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
ZA_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZE_TR=results_s7/zsrc_train1000_P4.pt
TGT_DEV=results_s7/p6r/g2v6s1/gen_C.jsonl; TGT_TR=results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl; N=200
LATD0=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/x8d0/latdev_X8D0.pt
echo "=== D2-X8D + probe start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; df -B1 --output=target,avail / /home | tail -n 2
(cd $ST && sha256sum -c SHA256SUMS.rc.txt && sha256sum -c SHA256SUMS.d2s.txt)
for u in $U5 $U6 $U7; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true); echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy $u"; exit 1; }; done
[ -e $O ] && { echo "[FATAL] exists $O"; exit 1; }; mkdir -m 700 $O $O/probe
d2() { # gpu tag split mode ckpt lat tgt
  local gpu=$1 T=$2 sp=$3 mode=$4 ck=$5 lat=$6 tgt=$7; local o=$O/d2_${T}_${sp}${N}_${mode}; local rc=0
  CUDA_VISIBLE_DEVICES=$gpu PYTHONPATH=/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts $PY -B $D2/d2_fixed_prefix_nll.py --source_root /home/shoon/cts_e1_s5 --stage_dir /tmp/cts_x_stage --split $sp --prefix_mode $mode --max_items $N --checkpoint $ck --latents $lat --targets $tgt --out $o.jsonl > $o.log 2>&1 || rc=$?
  echo "[D2-$T-$sp-$mode] rc=$rc $(date '+%T') $(tail -n 1 $o.log | cut -c1-160)"; return $rc
}
A() {
  local rc=0
  CUDA_VISIBLE_DEVICES=$U6 PYTHONPATH=$ST:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts $PY -B $ST/probe_x8d_map.py --evaluator /tmp/cts_x8b_stage/g2v12_x8b_latents.py --initial /tmp/cts_x8d0/deq_initial2047.pt --trained /tmp/cts_x8d/deq_X8D47.pt --zstar $ZA_TR --zsrc $ZE_TR --backbone /home/shoon/checkpoints/m1_final_frozen.pt --order configs/s7_train_993.json --max-items 1 --out $O/probe/map_probe_X8D47_id14.json > $O/probe/probe.log 2>&1 || rc=$?
  echo "[PROBE] rc=$rc $(date '+%T') $(grep -h PROBE $O/probe/probe.log | tr '\n' ' ')"; [ $rc -eq 0 ] || tail -n 15 $O/probe/probe.log | cut -c1-240
  d2 $U6 X8D0 dev own /tmp/cts_x5/bridge_X5O47.pt $LATD0 $TGT_DEV || true
  d2 $U6 X8D0 dev empty /tmp/cts_x5/bridge_X5O47.pt $LATD0 $TGT_DEV || true
}
B() { d2 $U5 X8D47 dev own /tmp/cts_x8d/bridge_X8D47.pt /tmp/cts_x8d/latdev_X8D47.pt $TGT_DEV || true; d2 $U5 X8D47 dev empty /tmp/cts_x8d/bridge_X8D47.pt /tmp/cts_x8d/latdev_X8D47.pt $TGT_DEV || true; }
C() {
  local rc=0
  $PY -B $ST/prepare_d2_subset.py --order configs/s7_train_993.json --split train --max-items $N --out $O/train201.json > $O/train201.log 2>&1 || rc=$?
  echo "[SUBSET] rc=$rc $(cat $O/train201.log | cut -c1-200)"; [ $rc -eq 0 ] || return 1
  CUDA_VISIBLE_DEVICES=$U7 PYTHONPATH=/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts $PY -B /tmp/cts_x8b_stage/g2v12_x8b_latents.py --items $O/train201.json --allowed_items configs/s7_train_993.json --zstar $ZA_TR --zsrc $ZE_TR --deq_state /tmp/cts_x8d/deq_X8D47.pt --out $O/lat_train201_X8D47.pt > $O/lat_train201.log 2>&1 || rc=$?
  echo "[LAT-train201-X8D47] rc=$rc $(date '+%T') $(grep -h SAVE $O/lat_train201.log | cut -c1-200)"; [ $rc -eq 0 ] || { tail -n 10 $O/lat_train201.log | cut -c1-240; return 1; }
  d2 $U7 X8D47 train own /tmp/cts_x8d/bridge_X8D47.pt $O/lat_train201_X8D47.pt $TGT_TR || true
  d2 $U7 X8D47 train empty /tmp/cts_x8d/bridge_X8D47.pt $O/lat_train201_X8D47.pt $TGT_TR || true
}
A & pa=$!; B & pb=$!; C & pc=$!
ra=0; rb=0; rcc=0; wait $pa || ra=$?; wait $pb || rb=$?; wait $pc || rcc=$?
echo "[BRANCH-RC] A=$ra B=$rb C=$rcc"
sha256sum $ST/*.py $O/*.jsonl $O/*.summary.json $O/train201.json $O/train201.plan.json $O/lat_train201_X8D47.pt $O/lat_train201_X8D47.pt.res.json $O/probe/*.json 2>/dev/null || true
df -B1 --output=target,avail / /home | tail -n 2; echo "=== D2-X8D + probe end $(date '+%F %T') ==="
