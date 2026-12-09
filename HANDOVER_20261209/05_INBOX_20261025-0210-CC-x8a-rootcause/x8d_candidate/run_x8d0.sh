#!/usr/bin/env bash
# CC 2026-10-25: X8D0 control = frozen oracle reader (bridge_X5O47) + UNTRAINED DEQ (initial state reconstructed by Codex r2 --initial_only).
# initial_only for seeds 2047 and 2049 (equality check) -> dev600 latents (FP32 evaluator, written to /home) -> gen matched (-> shuffled) with the same reader -> grade. GPU 0 (idle, power-throttled). New paths only.
set -uo pipefail
cd /home/shoon/cts_e1_s5
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH=/tmp/cts_x8d_codex_review:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
PY=/home/shoon/system1_5/.venv/bin/python; PKG=/tmp/cts_x8d_codex_review; S=/tmp/cts_x_stage; SBL=/tmp/cts_x8b_stage
W=/tmp/cts_x8d0; LAT=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/x8d0; O=results_s7/p6r/g2v9x8d0; mkdir -p $LAT $O
ZA_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt; ZE_DEV=results_s7/zsrc_heldout600.pt
U0=$(nvidia-smi --query-gpu=uuid --format=csv,noheader -i 0 | tr -d ' ')
echo "=== X8D0 start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) GPU0=$U0 ==="; df -h / /home | sed -n 2,3p
m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i 0 | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i 0 | grep -c '^[0-9]' || true); echo "[CHECK] GPU0 mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] GPU0 busy"; exit 1; }
for seed in 2047 2049; do
  CUDA_VISIBLE_DEVICES=$U0 $PY -B $PKG/g2v14_x8d_r2_train.py --repair_mode T --bridge_init /tmp/cts_x5/bridge_X5O47.pt --freeze_bridge --targets results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl --seed $seed --max_steps 1500 --out_initial_deq $W/deq_initial$seed.pt --initial_only --out_bridge $W/unused_bridge$seed.pt --out_deq $W/unused_final$seed.pt --manifest $W/unused_manifest$seed.json > $W/initial$seed.log 2>&1
  echo "[INIT-$seed] rc=$? $(grep -h 'INITIAL-ONLY' $W/initial$seed.log | cut -c1-160)"
done
$PY - <<'PYEOF'
import torch
a=torch.load("/tmp/cts_x8d0/deq_initial2047.pt",map_location="cpu",weights_only=False)["state_dict"]; b=torch.load("/tmp/cts_x8d0/deq_initial2049.pt",map_location="cpu",weights_only=False)["state_dict"]
same=all(k in b and a[k].dtype==b[k].dtype and a[k].shape==b[k].shape and torch.equal(a[k],b[k]) for k in a) and set(a)==set(b)
print("[INIT-EQ] seeds 2047 vs 2049 identical:", same, "| tensors", len(a), "| dtypes", sorted({str(v.dtype) for v in a.values()}))
PYEOF
CUDA_VISIBLE_DEVICES=$U0 $PY $SBL/g2v12_x8b_latents.py --items results_s7/p6_item_order.json --allowed_items results_s7/p6_item_order.json --zstar $ZA_DEV --zsrc $ZE_DEV --deq_state $W/deq_initial2047.pt --out $LAT/latdev_X8D0.pt > $W/lat_X8D0.log 2>&1; rc=$?
echo "[LAT-X8D0] rc=$rc $(date '+%T') $(grep -h 'SAVE' $W/lat_X8D0.log | cut -c1-160)"; [ "$rc" -eq 0 ] || { tail -n 8 $W/lat_X8D0.log | cut -c1-240; exit 1; }
CUDA_VISIBLE_DEVICES=$U0 $PY $S/g2v9_gen.py --ckpt /tmp/cts_x5/bridge_X5O47.pt --zfile $LAT/latdev_X8D0.pt --cond matched --out $O/gen_X8D0.jsonl > $W/gen_X8D0.log 2>&1; rc=$?
echo "[GEN-X8D0] rc=$rc rows=$(wc -l < $O/gen_X8D0.jsonl) $(date '+%T')"; [ "$rc" -eq 0 ] || exit 1
$PY - <<'PYEOF'
import json; D="results_s7/p6_item_order.json"; json.dump({"C_fmt":["results_s7/p6r/g2v6s1/gen_C.jsonl",D],"X8D0":["results_s7/p6r/g2v9x8d0/gen_X8D0.jsonl",D]}, open("/tmp/cts_x8d0/s0spec_matched.json","w"))
PYEOF
nice -n 19 bash -c "ulimit -v 62914560; $PY scripts/g2v5_s0_grade.py $W/s0spec_matched.json $W/x8d0_matched_items.json" > $W/grade_matched.log 2>&1; grep S0 $W/grade_matched.log
touch $W/X8D0_MATCHED_DONE
CUDA_VISIBLE_DEVICES=$U0 $PY $S/g2v9_gen.py --ckpt /tmp/cts_x5/bridge_X5O47.pt --zfile $LAT/latdev_X8D0.pt --cond shuffled --out $O/genB1_X8D0.jsonl > $W/genB1_X8D0.log 2>&1; rc=$?
echo "[GENS-X8D0] rc=$rc rows=$(wc -l < $O/genB1_X8D0.jsonl) $(date '+%T')"
sha256sum $W/deq_initial*.pt $LAT/latdev_X8D0.pt $O/*.jsonl $W/x8d0_matched_items.json; df -h / /home | sed -n 2,3p
touch $W/X8D0_DONE; echo "=== X8D0 end $(date '+%F %T') ==="
