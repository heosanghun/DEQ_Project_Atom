#!/usr/bin/env bash
# CC 2026-10-26: D2 (same-prefix answer-span NLL, matched/shuffled/none) for XC47 reader on cached z*' latents.
# dev200 own/empty on GPU 5, train200 own/empty on GPU 6. Same runner/stage as earlier D2 (d2_fixed_prefix_nll.py 1216fad9...).
# Baseline X7A47 D2 already exists (d2_full). New output path only.
set -euo pipefail
cd /home/shoon/cts_e1_s5
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
PY=/home/shoon/system1_5/.venv/bin/python; D2=/tmp/cts_d2_stage; O=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/d2_xc
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
ZA_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZA_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt
TGT_DEV=results_s7/p6r/g2v6s1/gen_C.jsonl; TGT_TR=results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl; N=200; CK=/tmp/cts_xc/bridge_XC47.pt
echo "=== D2-XC47 start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="
sha256sum $D2/d2_fixed_prefix_nll.py $D2/d2_helpers.py $CK $ZA_TR $ZA_DEV $TGT_DEV $TGT_TR
for u in $U5 $U6; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
  echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy $u"; exit 1; }; done
[ -e $O ] && { echo "[FATAL] exists $O"; exit 1; }; mkdir -m 700 $O
d2() { # gpu split mode lat tgt
  local gpu=$1 sp=$2 mode=$3 lat=$4 tgt=$5; local o=$O/d2_XC47_${sp}${N}_${mode}; local rc=0
  CUDA_VISIBLE_DEVICES=$gpu PYTHONPATH=/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts $PY -B $D2/d2_fixed_prefix_nll.py --source_root /home/shoon/cts_e1_s5 --stage_dir /tmp/cts_x_stage --split $sp --prefix_mode $mode --max_items $N --checkpoint $CK --latents $lat --targets $tgt --out $o.jsonl > $o.log 2>&1 || rc=$?
  echo "[D2-XC47-$sp-$mode] rc=$rc $(date '+%T') $(tail -n 1 $o.log | cut -c1-160)"; return 0
}
( d2 $U5 dev own $ZA_DEV $TGT_DEV; d2 $U5 dev empty $ZA_DEV $TGT_DEV ) &
( d2 $U6 train own $ZA_TR $TGT_TR; d2 $U6 train empty $ZA_TR $TGT_TR ) &
wait
sha256sum $O/*.jsonl $O/*.summary.json 2>/dev/null || true
echo "=== D2-XC47 end $(date '+%F %T') ==="
