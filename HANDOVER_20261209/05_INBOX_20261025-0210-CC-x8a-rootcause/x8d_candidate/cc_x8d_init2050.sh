#!/usr/bin/env bash
# CC 2026-10-25: X8D0 supplement — seed 2050 initial-only DEQ snapshot (Codex r2 --initial_only), new path /tmp/cts_x8d0_extra, GPU 6.
set -uo pipefail
cd /home/shoon/cts_e1_s5
export PYTHONPATH=/tmp/cts_x8d_codex_review:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
PY=/home/shoon/system1_5/.venv/bin/python; PKG=/tmp/cts_x8d_codex_review; W=/tmp/cts_x8d0_extra; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
echo "=== init2050 start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="
[ -e $W ] && { echo "[FATAL] exists $W"; exit 1; }; mkdir -m 700 $W
m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $U6 | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $U6 | grep -c '^[0-9]' || true); echo "[CHECK] GPU6 mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] GPU6 busy"; exit 1; }
CUDA_VISIBLE_DEVICES=$U6 $PY -B $PKG/g2v14_x8d_r2_train.py --repair_mode T --bridge_init /tmp/cts_x5/bridge_X5O47.pt --freeze_bridge --targets results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl --seed 2050 --max_steps 1500 --out_initial_deq $W/deq_initial2050.pt --initial_only --out_bridge $W/unused_bridge2050.pt --out_deq $W/unused_final2050.pt --manifest $W/unused_manifest2050.json > $W/initial2050.log 2>&1
echo "[INIT-2050] rc=$? $(grep -h 'INITIAL-ONLY' $W/initial2050.log | cut -c1-200)"
CUDA_VISIBLE_DEVICES= $PY -B /tmp/cts_x8d_recovery/verify_artifacts.py initial --files /tmp/cts_x8d0/deq_initial2047.pt /tmp/cts_x8d0/deq_initial2049.pt $W/deq_initial2050.pt > $W/initial3_verify.json 2>&1; echo "[INIT3-VERIFY] rc=$? $(grep -hE 'status' $W/initial3_verify.json | head -1)"
sha256sum $W/deq_initial2050.pt /tmp/cts_x8d0/deq_initial2047.pt /tmp/cts_x8d0/deq_initial2049.pt
echo "=== init2050 end $(date '+%F %T') ==="
