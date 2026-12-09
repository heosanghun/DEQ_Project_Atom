#!/usr/bin/env bash
# CC 2026-10-25: X8-D smoke — frozen oracle reader (bridge_X5O47) + DEQ-only FP32 training, answer-span CE (repair_mode T). 5 steps x 16 items, GPU 5. New paths only.
set -uo pipefail
cd /home/shoon/cts_e1_s5
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH=/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
PY=/home/shoon/system1_5/.venv/bin/python; XD=/tmp/cts_x8d_stage; O=/tmp/cts_x8d_smoke
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
echo "=== X8-D smoke start $(date '+%F %T') ==="; sha256sum $XD/*.py /tmp/cts_x5/bridge_X5O47.pt
m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $U5 | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $U5 | grep -c '^[0-9]' || true); echo "[CHECK] $U5 mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy"; exit 1; }
CUDA_VISIBLE_DEVICES=$U5 $PY -B $XD/g2v14_x8d_train.py --repair_mode T --bridge_init /tmp/cts_x5/bridge_X5O47.pt --freeze_bridge --targets results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl --seed 2047 --max_steps 5 --max_items 16 --probe_every 1 --out_bridge $O/bridge_S.pt --out_deq $O/deq_S.pt --manifest $O/manifest_S.json > $O/train_S.log 2>&1
rc=$?; echo "[X8D-smoke] rc=$rc $(date '+%T')"; grep -hE "BRIDGE-INIT|X8D\]|DEQ\]|Step|SAVE|Error|Traceback" $O/train_S.log | cut -c1-240 | tail -n 14
[ "$rc" -eq 0 ] || { tail -n 30 $O/train_S.log | cut -c1-240; exit 1; }
$PY - <<'PYEOF'
import json, torch
m=json.load(open("/tmp/cts_x8d_smoke/manifest_S.json")); print("[X8D] contract", m["repair_contract"]["read_objective"], "| freeze", m["freeze_bridge"], "| bridge_init sha", str(m["bridge_init_sha256"])[:12])
for u in m["update_telemetry"]:
    rows=u["updates"]; ch=sum(r["changed"] for r in rows); n=sum(r["numel"] for r in rows); nz=sum(1 for r in rows if r["changed"]>0)
    print(f"[X8D] step {u['step']} deq changed {ch}/{n} tensors {nz}/{len(rows)} read_grad {u['task_gradient']['read']['l2']:.5f} fp_grad {u['task_gradient']['fp']['l2']:.5f} | loss {m['telemetry'][u['step']]['loss']:.5f} ans_ce {m['telemetry'][u['step']]['ans_ce']:.4f}")
b0=torch.load("/tmp/cts_x5/bridge_X5O47.pt",map_location="cpu")["bridge_state"]; b1=torch.load("/tmp/cts_x8d_smoke/bridge_S.pt",map_location="cpu")["bridge_state"]
print("[X8D] bridge params unchanged vs X5O47:", all(torch.equal(b0[k].float(), b1[k].float()) for k in b0), "| keys", len(b0))
PYEOF
echo "=== X8-D smoke end $(date '+%F %T') ==="; touch $O/SMOKE_DONE
