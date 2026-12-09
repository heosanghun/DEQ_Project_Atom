#!/usr/bin/env bash
# CC 2026-10-25: step-4 iteration probe (no parameter update). initial2047 vs X8D47, 4 train + 4 dev items, K=32, alpha .25 and .1, GPU 6.
set -euo pipefail
cd /home/shoon/cts_e1_s5
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
PY=/home/shoon/system1_5/.venv/bin/python; ST=/tmp/cts_iter_stage; O=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/iter_probe
U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
echo "=== iter probe start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; df -B1 --output=target,avail / /home | tail -n 2
(cd $ST && sha256sum -c SHA256SUMS.txt)
m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $U6 | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $U6 | grep -c '^[0-9]' || true)
echo "[CHECK] GPU6 mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] GPU6 busy"; exit 1; }
[ -e $O ] && { echo "[FATAL] exists $O"; exit 1; }; mkdir -m 700 $O
rc=0
CUDA_VISIBLE_DEVICES=$U6 PYTHONPATH=$ST:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts $PY -B $ST/iter_probe_deq.py \
  --evaluator /tmp/cts_x8b_stage/g2v12_x8b_latents.py --backbone /home/shoon/checkpoints/m1_final_frozen.pt \
  --zstar_train results_s7/g2v2/zstar_zsrcinj_train1000.pt --zsrc_train results_s7/zsrc_train1000_P4.pt \
  --zstar_dev results_s7/g2v2/zstar_zsrcinj_dev600.pt --zsrc_dev results_s7/zsrc_heldout600.pt \
  --train_order configs/s7_train_993.json --dev_order results_s7/p6_item_order.json \
  --state initial=/tmp/cts_x8d0/deq_initial2047.pt --state X8D47=/tmp/cts_x8d/deq_X8D47.pt \
  --n_items 4 --K 32 --alphas 0.25,0.1 --out $O/iter_probe.json > $O/iter_probe.log 2>&1 || rc=$?
echo "[ITER-PROBE] rc=$rc $(date '+%T')"; grep -hE "^\[(ITER|SAVE)\]" $O/iter_probe.log | cut -c1-220 || true
[ $rc -eq 0 ] || tail -n 20 $O/iter_probe.log | cut -c1-240
sha256sum $ST/*.py $O/iter_probe.json 2>/dev/null || true
echo "=== iter probe end $(date '+%F %T') ==="
