#!/usr/bin/env bash
# CC 2026-10-26: PREREG-INFO-PROBE-20261026 run. CPU only (CUDA hidden), nice 19, no model load. New output path only.
set -euo pipefail
cd /home/shoon/cts_e1_s5
export PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8
PY=/home/shoon/system1_5/.venv/bin/python; ST=/tmp/cts_info_stage; O=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/info_probe
A=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025
echo "=== info probe start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; free -g | sed -n 2p
(cd $ST && sha256sum -c SHA256SUMS.txt)
[ -e $O ] && { echo "[FATAL] exists $O"; exit 1; }; mkdir -m 700 $O
rc=0
PYTHONPATH=$ST:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts nice -n 19 $PY -B $ST/info_probe.py \
  --evaluator /tmp/cts_x8b_stage/g2v12_x8b_latents.py --train_order configs/s7_train_993.json --dev_order results_s7/p6_item_order.json \
  --set BOW=BOW \
  --set zsrc=results_s7/zsrc_train1000_P4.pt,results_s7/zsrc_heldout600.pt \
  --set zstar=results_s7/g2v2/zstar_zsrcinj_train1000.pt,results_s7/g2v2/zstar_zsrcinj_dev600.pt \
  --set X8D47=$A/d2_x8d/lat_train201_X8D47.pt,/tmp/cts_x8d/latdev_X8D47.pt,$A/d2_x8d/train201.json \
  --out $O/info_probe.json > $O/info_probe.log 2>&1 || rc=$?
echo "[INFO-PROBE] rc=$rc $(date '+%T')"; grep -hE "^\[" $O/info_probe.log | cut -c1-230 || true
[ $rc -eq 0 ] || tail -n 25 $O/info_probe.log | cut -c1-240
sha256sum $ST/*.py $O/info_probe.json 2>/dev/null || true
echo "=== info probe end $(date '+%F %T') ==="
