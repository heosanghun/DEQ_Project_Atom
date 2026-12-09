#!/usr/bin/env bash
# CC 2026-10-26: latent content-preservation probe, CPU only (CUDA hidden), nice 19. Dev latent sets: z_src, z*' (cached), X8D0, X8D47.
# Train->dev for z_src and z*' (train993 caches exist). No model load, no GPU. New output path only.
set -euo pipefail
cd /home/shoon/cts_e1_s5
export PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8
PY=/home/shoon/system1_5/.venv/bin/python; ST=/tmp/cts_content_stage; O=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/content_probe
A=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025
echo "=== content probe start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; free -g | sed -n 2p
(cd $ST && sha256sum -c SHA256SUMS.txt)
[ -e $O ] && { echo "[FATAL] exists $O"; exit 1; }; mkdir -m 700 $O
rc=0
PYTHONPATH=$ST:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts nice -n 19 $PY -B $ST/content_probe.py \
  --evaluator /tmp/cts_x8b_stage/g2v12_x8b_latents.py --train_order configs/s7_train_993.json --dev_order results_s7/p6_item_order.json \
  --dev zsrc=results_s7/zsrc_heldout600.pt --dev zstar=results_s7/g2v2/zstar_zsrcinj_dev600.pt \
  --dev X8D0=$A/x8d0/latdev_X8D0.pt --dev X8D47=/tmp/cts_x8d/latdev_X8D47.pt \
  --train zsrc=results_s7/zsrc_train1000_P4.pt --train zstar=results_s7/g2v2/zstar_zsrcinj_train1000.pt \
  --out $O/content_probe.json > $O/content_probe.log 2>&1 || rc=$?
echo "[CONTENT-PROBE] rc=$rc $(date '+%T')"; grep -hE "^\[(A|B|SAVE)\]" $O/content_probe.log || true
[ $rc -eq 0 ] || tail -n 25 $O/content_probe.log | cut -c1-240
sha256sum $ST/*.py $O/content_probe.json 2>/dev/null || true
echo "=== content probe end $(date '+%F %T') ==="
