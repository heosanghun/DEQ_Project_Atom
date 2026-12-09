#!/usr/bin/env bash
# CC 2026-10-25 (resume after /tmp ENOSPC): X8-D latents for 49/50 -> gen matched/shuffled x3 -> grade. Training outputs (bridge/deq) unchanged.
# latdev now written to /home (LATDIR); existing latdev_X8D47.pt on /tmp reused. GPUs 5/6/7.
set -uo pipefail
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
cd /home/shoon/cts_e1_s5
export PYTHONPATH=/tmp/cts_x8d_stage:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
PY=/home/shoon/system1_5/.venv/bin/python; S=/tmp/cts_x_stage; SBL=/tmp/cts_x8b_stage
ZA_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt; ZE_DEV=results_s7/zsrc_heldout600.pt
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
W=/tmp/cts_x8d; O=results_s7/p6r/g2v9x8d; LATDIR=/tmp/cts_x8d
echo "=== X8-D resume start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; df -h / /home | sed -n 2,3p
for u in $U5 $U6 $U7; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true); echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy $u"; exit 1; }; done
sha256sum $W/bridge_X8D*.pt $W/deq_X8D*.pt $W/latdev_X8D47.pt
run() { # tag gpu
  local T=$1 gpu=$2 LAT
  if [ "$T" = "X8D47" ]; then LAT=$W/latdev_X8D47.pt; else LAT=$LATDIR/latdev_$T.pt
    CUDA_VISIBLE_DEVICES=$gpu $PY $SBL/g2v12_x8b_latents.py --items results_s7/p6_item_order.json --allowed_items results_s7/p6_item_order.json --zstar $ZA_DEV --zsrc $ZE_DEV --deq_state $W/deq_$T.pt --out $LAT > $W/lat_${T}_resume.log 2>&1; rc=$?
    echo "[LAT-$T] rc=$rc $(date '+%T') $(grep -h 'SAVE' $W/lat_${T}_resume.log | cut -c1-160)"; [ "$rc" -eq 0 ] && [ -s $LAT ] || { tail -n 8 $W/lat_${T}_resume.log | cut -c1-240; echo 1 > $W/rc_$T; return 1; }
  fi
  CUDA_VISIBLE_DEVICES=$gpu $PY $S/g2v9_gen.py --ckpt $W/bridge_$T.pt --zfile $LAT --cond matched --out $O/gen_$T.jsonl > $W/gen_${T}_resume.log 2>&1; rc=$?
  echo "[GEN-$T] rc=$rc rows=$(wc -l < $O/gen_$T.jsonl) $(date '+%T')"; [ "$rc" -eq 0 ] || { tail -n 6 $W/gen_${T}_resume.log | cut -c1-240; echo 1 > $W/rc_$T; return 1; }
  CUDA_VISIBLE_DEVICES=$gpu $PY $S/g2v9_gen.py --ckpt $W/bridge_$T.pt --zfile $LAT --cond shuffled --out $O/genB1_$T.jsonl > $W/genB1_${T}_resume.log 2>&1; rc=$?
  echo "[GENS-$T] rc=$rc rows=$(wc -l < $O/genB1_$T.jsonl) $(date '+%T')"; echo $rc > $W/rc_$T
}
run X8D47 $U5 & run X8D49 $U6 & run X8D50 $U7 &
wait
ok=1
for T in X8D47 X8D49 X8D50; do rc=$(cat $W/rc_$T 2>/dev/null || echo 9); for f in gen genB1; do n=$(wc -l < $O/${f}_$T.jsonl 2>/dev/null || echo 0); u=$($PY -c "import json,sys;print(len({json.loads(l)['id'] for l in open(sys.argv[1]) if l.strip()}))" $O/${f}_$T.jsonl 2>/dev/null || echo 0); echo "[CHECK-$f-$T] rc=$rc rows=$n unique_ids=$u"; [ "$rc" -eq 0 ] && [ "$n" -eq 600 ] && [ "$u" -eq 600 ] || ok=0; done; done
[ "$ok" -eq 1 ] || { echo "[FATAL] incomplete; no DONE flag"; exit 1; }
$PY $S/make_s0spec_x.py $W/s0spec.json $O X8D47,X8D49,X8D50
nice -n 19 bash -c "ulimit -v 62914560; $PY scripts/g2v5_s0_grade.py $W/s0spec.json $W/x8d_items.json" > $W/grade.log 2>&1; rc=$?; grep "S0" $W/grade.log
[ "$rc" -eq 0 ] && [ "$(grep -c '^\[S0\] ' $W/grade.log)" -eq 7 ] && [ "$(grep -c 'n 600 ' $W/grade.log)" -eq 7 ] || { echo "[FATAL] grading rc=$rc"; exit 1; }
sha256sum $O/*.jsonl $W/x8d_items.json $W/manifest_*.json $W/bridge_*.pt $W/deq_*.pt $W/latdev_X8D47.pt $LATDIR/latdev_*.pt $LATDIR/*.res.json $W/latdev_X8D47.pt.res.json; df -h / /home | sed -n 2,3p
touch $W/X8D_DONE.flag; echo "=== X8-D resume end $(date '+%F %T') ==="
