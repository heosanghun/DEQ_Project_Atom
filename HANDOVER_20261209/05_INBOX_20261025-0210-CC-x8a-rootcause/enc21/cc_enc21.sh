#!/usr/bin/env bash
# CC 2026-10-27 stage 2-1 (PREREG-ENC-STAGE2-1-20261027). MODE=smoke: 2 dev items, max_nfe 20, GPU 5, no probe.
# MODE=full: enc31 latents (GPU 5) -> canonical DEQ from enc31 on 3 shards (GPUs 5/6/7) -> merge -> probe (CPU) -> compare.
set -uo pipefail
MODE=${1:-full}
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5
ST=/tmp/cts_enc21_stage; PY=/home/shoon/system1_5/.venv/bin/python
ZS_TR=results_s7/zsrc_train1000_P4.pt; ZS_DEV=results_s7/zsrc_heldout600.pt
ZC_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZC_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt
TR=configs/s7_train_993.json; DV=results_s7/p6_item_order.json
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
if [ "$MODE" = smoke ]; then O=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21_smoke_$(date +%H%M%S); else O=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21; fi
fail() { echo "[FATAL] $*"; echo "=== ENC21 $MODE FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== ENC21 $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="
(cd $ST && sha256sum -c SHA256SUMS.txt) || fail "stage SHA"
sha256sum $TR $DV $ZS_TR $ZS_DEV $ZC_TR $ZC_DEV data/stage2/math_train_prompts_5000.jsonl /home/shoon/cts_e1/data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml
[ "$(sha256sum $ZS_TR | cut -d' ' -f1)" = "340ef5c2bfb718fc371c932746476555d8d5a2bcd54c7413acc40e35840e45a7" ] || fail "zsrc train sha"
[ "$(sha256sum $ZS_DEV | cut -d' ' -f1)" = "0da3748af2a3776c7fa91da50268a7829233939f56218d73f4b4511a6a8e5cff" ] || fail "zsrc dev sha"
mkdir -p "$(dirname $O)"; [ -e $O ] && fail "exists $O"
AV=$(df -B1 --output=avail "$(dirname $O)" | tail -n 1 | tr -d ' '); echo "[DISK] avail $AV"; [ "$AV" -ge 10000000000 ] || fail "disk (no deletion)"
gpus="$U5 $U6 $U7"; [ "$MODE" = smoke ] && gpus="$U5"
for u in $gpus; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
  echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "busy $u"; done
mkdir -m 700 $O
# 1) enc31 latents
CUDA_VISIBLE_DEVICES=$U5 $PY -B $ST/enc31_latents.py --helper $ST/enc_helpers.py --train_order $TR --dev_order $DV --zsrc_train $ZS_TR --out $O/enc31.pt > $O/enc31.log 2>&1; rc=$?
echo "[ENC31] rc=$rc $(date '+%T') $(grep -h SAVE $O/enc31.log | cut -c1-200)"; [ $rc -eq 0 ] && [ -s $O/enc31.pt ] || { tail -n 20 $O/enc31.log; fail "enc31"; }
# 2) shards
$PY - "$TR" "$DV" "$O" "$MODE" <<'PYEOF'
import json, sys
tr, dv, O, mode = sys.argv[1:5]
r = lambda p: [int(x) for x in (lambda j: j['indices'] if isinstance(j, dict) else j)(json.load(open(p)))]
ids = r(dv) + r(tr)
if mode == 'smoke': ids = r(dv)[:2]
sh = [ids[i::3] for i in range(3)] if mode != 'smoke' else [ids]
for i, s in enumerate(sh): json.dump(s, open(f'{O}/shard{i}.json', 'w'))
print('[SHARDS]', [len(s) for s in sh])
PYEOF
NFE=1000; [ "$MODE" = smoke ] && NFE=20
run() { CUDA_VISIBLE_DEVICES=$2 $PY -B $ST/g2v13_enc_zstar_run.py --items $O/shard$1.json --enc $O/enc31.pt --helper $ST/enc_helpers.py --out $O/zstar31_s$1.pt --max_nfe $NFE > $O/zstar31_s$1.log 2>&1; echo $? > $O/rc_s$1; }
if [ "$MODE" = smoke ]; then run 0 $U5; else run 0 $U5 & run 1 $U6 & run 2 $U7 & wait; fi
for f in $O/rc_s*; do r=$(cat $f); echo "[DEQ $(basename $f)] rc=$r $(grep -h SAVE ${f/rc_s/zstar31_s}.log 2>/dev/null | cut -c1-200)"; [ "$r" -eq 0 ] || { tail -n 15 ${f/rc_s/zstar31_s}.log; fail "deq $f"; }; done
if [ "$MODE" = smoke ]; then grep -h "^\[0" $O/zstar31_s0.log | cut -c1-160; nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | sed -n 6p; echo "=== ENC21 smoke end $(date '+%F %T') ==="; exit 0; fi
# 3) merge
$PY - "$O" <<'PYEOF'
import torch, sys, glob
O = sys.argv[1]; m = {}
for f in sorted(glob.glob(f'{O}/zstar31_s*.pt')):
    d = torch.load(f, map_location='cpu', weights_only=False)
    if set(d) & set(m): raise SystemExit('[FATAL] duplicate keys')
    m.update(d)
with open(f'{O}/zstar31.pt', 'xb') as fh: torch.save(m, fh)
print('[MERGE] items', len(m))
PYEOF
[ -s $O/zstar31.pt ] || fail "merge"
# 4) probe + compare
CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 nice -n 19 $PY -B $ST/info_probe_feat.py --evaluator $ST/enc_helpers.py --train_order $TR --dev_order $DV \
  --set BOW=BOW --set zsrc=$ZS_TR,$ZS_DEV --set enc31=$O/enc31.pt,$O/enc31.pt --set zstar31=$O/zstar31.pt,$O/zstar31.pt --set zstar_canon=$ZC_TR,$ZC_DEV \
  --out $O/probe21.json > $O/probe21.log 2>&1; rc=$?
echo "[PROBE] rc=$rc $(date '+%T')"; grep -hE "^\[" $O/probe21.log | cut -c1-220; [ $rc -eq 0 ] && [ -s $O/probe21.json ] || fail "probe"
$PY -B $ST/c21_compare.py $O/probe21.json $O/zstar31.pt $DV $O/c21_compare.json > $O/c21_compare.out 2>&1; rc=$?
cat $O/c21_compare.out; [ $rc -eq 0 ] && [ -s $O/c21_compare.json ] || fail "compare"
sha256sum $ST/* $O/enc31.pt $O/enc31.pt.meta.json $O/zstar31.pt $O/probe21.json $O/c21_compare.json || fail "hashes"
touch $O/ENC21_DONE.flag; echo "=== ENC21 full end $(date '+%F %T') ==="
