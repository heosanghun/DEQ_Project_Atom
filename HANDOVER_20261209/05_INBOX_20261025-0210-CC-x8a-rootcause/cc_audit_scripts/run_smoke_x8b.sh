#!/usr/bin/env bash
# CC X8-B smoke (P1 only): Codex candidate, 5 steps x 16 items x bs2 on GPU 5, then latents on 8 train items. New paths only.
set -uo pipefail
cd /home/shoon/cts_e1_s5
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PYTHONPATH=/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
PY=/home/shoon/system1_5/.venv/bin/python; S=/tmp/cts_x8b_stage; W=/tmp/cts_x8b_smoke
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
echo "=== X8-B smoke start $(date '+%F %T') ==="; sha256sum $S/*.py
m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $U5 | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $U5 | grep -c '^[0-9]' || true)
echo "[CHECK] $U5 mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy"; exit 1; }
CUDA_VISIBLE_DEVICES=$U5 $PY $S/g2v12_x8b_train.py --targets results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl --seed 2047 --max_steps 5 --batch_size 2 --max_items 16 --probe_every 1 --out_bridge $W/bridge_S.pt --out_deq $W/deq_S.pt --manifest $W/manifest_S.json > $W/train_S.log 2>&1
rc=$?; echo "[TR-smoke] rc=$rc $(date '+%T')"; grep -h 'DATA\]\|DEQ\]\|BRIDGE\]\|Step\|SAVE\|Error\|error\|Traceback' $W/train_S.log | cut -c1-240 | tail -n 20
[ "$rc" -eq 0 ] || { tail -n 30 $W/train_S.log; echo "[FATAL] train"; exit 1; }
$PY - <<'PYEOF'
import json; j=json.load(open("configs/s7_train_993.json")); j=j["indices"] if isinstance(j,dict) else j; json.dump(j[:8], open("/tmp/cts_x8b_smoke/items8.json","w"))
PYEOF
CUDA_VISIBLE_DEVICES=$U5 $PY $S/g2v12_x8b_latents.py --items $W/items8.json --allowed_items configs/s7_train_993.json --zstar results_s7/g2v2/zstar_zsrcinj_train1000.pt --zsrc results_s7/zsrc_train1000_P4.pt --deq_state $W/deq_S.pt --out $W/lat_S.pt > $W/lat_S.log 2>&1
rc=$?; echo "[LAT-smoke] rc=$rc $(date '+%T') $(grep -h 'SAVE' $W/lat_S.log | cut -c1-200)"; [ "$rc" -eq 0 ] || tail -n 20 $W/lat_S.log
$PY - <<'PYEOF'
import json; m=json.load(open("/tmp/cts_x8b_smoke/manifest_S.json"))
print("[PROBE] torch", m["torch_version"], "policy", m["precision_policy"])
for u in m["update_telemetry"]:
    rows=u["updates"]; ch=sum(r["changed"] for r in rows); n=sum(r["numel"] for r in rows); nz=sum(1 for r in rows if r["changed"]>0)
    print(f"[PROBE] step {u['step']} changed_elems {ch}/{n} ({ch/n:.3f}) tensors_changed {nz}/{len(rows)} task_grad {u['task_gradient']}")
print("[PROBE] dtypes", sorted({r["dtype"] for r in m["update_telemetry"][-1]["updates"]}))
PYEOF
echo "=== X8-B smoke end $(date '+%F %T') ==="; touch $W/SMOKE_DONE
