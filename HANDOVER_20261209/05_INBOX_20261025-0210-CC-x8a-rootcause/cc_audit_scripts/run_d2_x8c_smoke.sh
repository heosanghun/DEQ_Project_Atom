#!/usr/bin/env bash
# CC 2026-10-25: D2 smoke (2 dev items, X8A47 & X8B47, own/empty) on GPU 5; X8C baseline/S smokes (5 steps x 16 items) on GPU 6/7. New paths only.
set -uo pipefail
cd /home/shoon/cts_e1_s5
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH=/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
PY=/home/shoon/system1_5/.venv/bin/python; D2=/tmp/cts_d2_stage; XC=/tmp/cts_x8c_stage; OD=/tmp/cts_d2_smoke; OC=/tmp/cts_x8c_smoke
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
echo "=== D2/X8C smoke start $(date '+%F %T') ==="; sha256sum $D2/*.py $D2/candidate/expected_sources.json $XC/*.py
for u in $U5 $U6 $U7; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true); echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy $u"; exit 1; }; done
ls -la data/stage2/math_train_prompts_5000.jsonl 2>&1 | head -1
d2run() { # tag ckpt lat mode
  local T=$1 ck=$2 lat=$3 mode=$4
  CUDA_VISIBLE_DEVICES=$U5 $PY -B $D2/d2_fixed_prefix_nll.py --source_root /home/shoon/cts_e1_s5 --stage_dir /tmp/cts_x_stage --split dev --prefix_mode $mode --max_items 2 --checkpoint $ck --latents $lat --targets results_s7/p6r/g2v6s1/gen_C.jsonl --out $OD/d2_${T}_dev2_${mode}.jsonl > $OD/d2_${T}_dev2_${mode}.log 2>&1
  echo "[D2-$T-$mode] rc=$? $(date '+%T')"; tail -n 4 $OD/d2_${T}_dev2_${mode}.log | cut -c1-300
}
( d2run X8A47 /tmp/cts_x8a/bridge_X8A47.pt /tmp/cts_x8a/latdev_X8A47.pt own; d2run X8A47 /tmp/cts_x8a/bridge_X8A47.pt /tmp/cts_x8a/latdev_X8A47.pt empty; d2run X8B47 /tmp/cts_x8b/bridge_X8B47.pt /tmp/cts_x8b/latdev_X8B47.pt own; d2run X8B47 /tmp/cts_x8b/bridge_X8B47.pt /tmp/cts_x8b/latdev_X8B47.pt empty ) &
xcrun() { # mode gpu
  local M=$1 gpu=$2
  CUDA_VISIBLE_DEVICES=$gpu $PY -B $XC/g2v13_x8c_train.py --repair_mode $M --targets results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl --seed 2047 --max_steps 5 --max_items 16 --probe_every 1 --out_bridge $OC/bridge_C$M.pt --out_deq $OC/deq_C$M.pt --manifest $OC/manifest_C$M.json > $OC/train_C$M.log 2>&1
  echo "[X8C-$M] rc=$? $(date '+%T')"; grep -hE "DEQ\]|Step|SAVE|Error|Traceback" $OC/train_C$M.log | cut -c1-220 | tail -n 8
}
xcrun baseline $U6 & xcrun S $U7 &
wait
$PY - <<'PYEOF'
import json
for m in ("baseline","S"):
    try:
        j=json.load(open(f"/tmp/cts_x8c_smoke/manifest_C{m}.json")); t=j["telemetry"]
        print(f"[X8C-{m}] contract {j['repair_contract']['fp_objective']} lam_eff {j['repair_contract']['lambda_effective_on_undamped_previous_r_squared']} | step0 loss {t[0]['loss']:.6f} l_fp {t[0]['l_fp']:.3e} | step4 loss {t[4]['loss']:.6f} l_fp {t[4]['l_fp']:.3e} | read_grad step1 {j['update_telemetry'][1]['task_gradient']['read']['l2']:.5f} fp_grad {j['update_telemetry'][1]['task_gradient']['fp']['l2']:.5f}")
    except Exception as e: print(f"[X8C-{m}] manifest read error: {e}")
PYEOF
echo "=== D2/X8C smoke end $(date '+%F %T') ==="; touch $OD/SMOKE_DONE
