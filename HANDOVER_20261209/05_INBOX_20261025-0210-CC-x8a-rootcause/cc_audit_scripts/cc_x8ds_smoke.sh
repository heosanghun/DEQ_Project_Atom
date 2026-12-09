#!/usr/bin/env bash
# CC 2026-10-25: X8DS paired smoke (Codex OUTBOX/20261025-X8DS-CANDIDATE): legacy vs undamped_previous FP-scale, frozen X5O47 reader, repair_mode T,
# seed 2047, 5 updates, first 16 registered train IDs, GPU 6. Then frozen-reader verify, initial state_dict equality, and fresh r(z_out) on train16
# for initial / legacy / treatment DEQ with the FP32 evaluator (g2v12_x8b_latents.py). New paths only; nothing existing is modified.
set -uo pipefail
cd /home/shoon/cts_e1_s5
STAGE=/tmp/cts_x8ds_stage; PY=/home/shoon/system1_5/.venv/bin/python
export PYTHONPATH=$STAGE:/tmp/cts_x8d_codex_review:/tmp/cts_x8b_stage:/tmp/cts_x_stage:/home/shoon/cts_e1_s5/scripts:${PYTHONPATH:-}
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1
U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
OUTROOT=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/x8ds_smoke
ZA_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZE_TR=results_s7/zsrc_train1000_P4.pt
echo "=== X8DS smoke start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; df -B1 --output=target,avail / /home | tail -n 2
(cd $STAGE && sha256sum -c SHA256SUMS.txt --ignore-missing) || { echo "[FATAL] stage SHA mismatch"; exit 1; }
m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $U6 | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $U6 | grep -c '^[0-9]' || true); echo "[CHECK] GPU6 mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] GPU6 busy"; exit 1; }
[ -e $OUTROOT ] && { echo "[FATAL] exists $OUTROOT"; exit 1; }; mkdir -m 700 $OUTROOT
$PY - <<PY
import json; j=json.load(open("configs/s7_train_993.json")); items=[int(x) for x in (j["indices"] if isinstance(j,dict) else j)][:16]
json.dump(items, open("$OUTROOT/train16.json","x")); print("[TRAIN16]", items)
PY
for mode in legacy undamped_previous; do
  O=$OUTROOT/$mode; mkdir -m 700 $O
  CUDA_VISIBLE_DEVICES=$U6 $PY -B $STAGE/g2v15_x8ds_train.py --repair_mode T --fp_scale_mode $mode --bridge_init /tmp/cts_x5/bridge_X5O47.pt --freeze_bridge --targets results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl --seed 2047 --max_steps 5 --max_items 16 --probe_every 1 --out_initial_deq $O/initial.pt --out_bridge $O/bridge.pt --out_deq $O/deq.pt --manifest $O/manifest.json > $O/train.log 2>&1
  echo "[TR-$mode] rc=$? $(date '+%T')"; grep -hE "Step|l_fp|INITIAL|DEQ\]|DATA\]|task_gradient|fp_grad" $O/train.log | cut -c1-220
  CUDA_VISIBLE_DEVICES= $PY -B /tmp/cts_x8d_codex_review/verify_frozen_reader.py --reader /tmp/cts_x5/bridge_X5O47.pt --bridge $O/bridge.pt --deq $O/deq.pt --manifest $O/manifest.json > $O/verify_reader.json 2>&1; echo "[READER-$mode] rc=$? $(grep -hE 'status|same_keys' $O/verify_reader.json | tr -d '\n ')"
done
CUDA_VISIBLE_DEVICES= $PY - <<PY
import torch
a=torch.load("$OUTROOT/legacy/initial.pt",map_location="cpu",weights_only=False)["state_dict"]; b=torch.load("$OUTROOT/undamped_previous/initial.pt",map_location="cpu",weights_only=False)["state_dict"]
same=set(a)==set(b) and all(a[k].dtype==b[k].dtype and a[k].shape==b[k].shape and torch.equal(a[k],b[k]) for k in a)
print("[INIT-EQ] legacy vs undamped_previous initial identical:", same, "| tensors", len(a), "| dtypes", sorted({str(v.dtype) for v in a.values()}))
PY
for tag in initial legacy undamped_previous; do
  case $tag in initial) D=$OUTROOT/legacy/initial.pt;; *) D=$OUTROOT/$tag/deq.pt;; esac
  CUDA_VISIBLE_DEVICES=$U6 $PY -B /tmp/cts_x8b_stage/g2v12_x8b_latents.py --items $OUTROOT/train16.json --allowed_items configs/s7_train_993.json --zstar $ZA_TR --zsrc $ZE_TR --deq_state $D --out $OUTROOT/lat_train16_$tag.pt > $OUTROOT/lat_$tag.log 2>&1
  echo "[LAT-$tag] rc=$? $(grep -h 'SAVE' $OUTROOT/lat_$tag.log | cut -c1-200)"
  $PY -c "import json,sys;d=json.load(open(sys.argv[1]));r=sorted(d['r_output_by_item'].values());print('[R-$tag] mean',round(d['r_output_mean'],6),'median',round(r[len(r)//2],6),'max',round(r[-1],6),'below_0p01',d['r_output_below_0p01'],'/',d['n_items'])" $OUTROOT/lat_train16_$tag.pt.res.json
done
sha256sum $STAGE/*.py $OUTROOT/train16.json $OUTROOT/*/initial.pt $OUTROOT/*/deq.pt $OUTROOT/*/bridge.pt $OUTROOT/*/manifest.json $OUTROOT/lat_train16_*.pt $OUTROOT/lat_train16_*.res.json $ZA_TR $ZE_TR
df -B1 --output=target,avail / /home | tail -n 2; echo "=== X8DS smoke end $(date '+%F %T') ==="
