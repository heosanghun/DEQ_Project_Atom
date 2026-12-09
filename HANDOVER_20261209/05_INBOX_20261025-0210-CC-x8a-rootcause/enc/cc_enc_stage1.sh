#!/usr/bin/env bash
# CC 2026-10-26 PREREG-ENC-STAGE1-20261026: candidate encodings (frozen pure Gemma hidden states of the prompt) -> same
# answer-information probe as PREREG-INFO-PROBE / X8E (info_probe_feat.py 8fc7e6d3...). GPU 5 for extraction, CPU for probe.
set -uo pipefail
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5
ST=/tmp/cts_enc_stage; PY=/home/shoon/system1_5/.venv/bin/python; EVP=$ST:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts
O=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/enc_stage1; U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
echo "=== ENC stage1 start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; df -B1 --output=target,avail / /home | tail -n 2
(cd $ST && sha256sum -c SHA256SUMS.txt) || { echo "[FATAL] stage SHA"; exit 1; }
m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $U5 | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $U5 | grep -c '^[0-9]' || true)
echo "[CHECK] GPU5 mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] GPU5 busy"; exit 1; }
[ -e $O ] && { echo "[FATAL] exists $O"; exit 1; }; mkdir -m 700 $O
CUDA_VISIBLE_DEVICES=$U5 PYTHONPATH=$EVP $PY -B $ST/enc_extract.py --evaluator /tmp/cts_x8b_stage/g2v12_x8b_latents.py \
  --train_order configs/s7_train_993.json --dev_order results_s7/p6_item_order.json --out_dir $O > $O/enc_extract.log 2>&1; rc=$?
echo "[EXTRACT] rc=$rc $(date '+%T')"; grep -hE "SAVE|Error|Traceback" $O/enc_extract.log | cut -c1-200; [ $rc -eq 0 ] || { tail -n 25 $O/enc_extract.log | cut -c1-240; exit 1; }
SETS="--set BOW=BOW --set zsrc=results_s7/zsrc_train1000_P4.pt,results_s7/zsrc_heldout600.pt"
for f in $O/*.feat.pt; do t=$(basename $f .feat.pt); SETS="$SETS --set $t=FEAT:$f"; done
CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 PYTHONPATH=$EVP nice -n 19 $PY -B $ST/info_probe_feat.py --evaluator /tmp/cts_x8b_stage/g2v12_x8b_latents.py \
  --train_order configs/s7_train_993.json --dev_order results_s7/p6_item_order.json $SETS --out $O/enc_info_probe.json > $O/enc_info_probe.log 2>&1; rc=$?
echo "[PROBE] rc=$rc $(date '+%T')"; grep -hE "^\[" $O/enc_info_probe.log | cut -c1-230
sha256sum $ST/*.py $O/*.feat.pt $O/enc_info_probe.json 2>/dev/null; df -B1 --output=target,avail / /home | tail -n 2
echo "=== ENC stage1 end $(date '+%F %T') ==="
