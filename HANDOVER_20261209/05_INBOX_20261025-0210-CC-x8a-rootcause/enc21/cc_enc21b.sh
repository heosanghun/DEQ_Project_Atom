#!/usr/bin/env bash
# CC 2026-10-28 stage 2-1 rerun (PREREG-ENC-STAGE2-1-20261027 + addendum 2). The first full run (cc_enc21.sh, 23:43) was killed by the
# server reboot at 02:28 after ~1,298/1,593 items (results were held in memory). Same computation; changes: (a) stage files live on
# /home (persistent) instead of /tmp, (b) the existing enc31.pt from the first run is reused after checking its SHA against its meta,
# (c) the DEQ runner saves every 25 items and resumes, (d) MODE=resume reuses an existing output dir. GPUs 5/6/7 + CPU probe.
set -uo pipefail
MODE=${1:-fresh}
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5
A=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027
ST=$A/enc21_stage; PY=/home/shoon/system1_5/.venv/bin/python
ENC=$A/enc21/enc31.pt; O=$A/enc21b
ZS_TR=results_s7/zsrc_train1000_P4.pt; ZS_DEV=results_s7/zsrc_heldout600.pt
ZC_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZC_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt
TR=configs/s7_train_993.json; DV=results_s7/p6_item_order.json
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
fail() { echo "[FATAL] $*"; echo "=== ENC21b FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== ENC21b $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="
(cd $ST && sha256sum -c SHA256SUMS.txt) || fail "stage SHA"
[ "$(sha256sum $ZS_TR | cut -d' ' -f1)" = "340ef5c2bfb718fc371c932746476555d8d5a2bcd54c7413acc40e35840e45a7" ] || fail "zsrc train sha"
[ "$(sha256sum $ZS_DEV | cut -d' ' -f1)" = "0da3748af2a3776c7fa91da50268a7829233939f56218d73f4b4511a6a8e5cff" ] || fail "zsrc dev sha"
ESHA=$($PY -c "import json;print(json.load(open('$ENC.meta.json'))['out_sha256'])"); [ "$(sha256sum $ENC | cut -d' ' -f1)" = "$ESHA" ] || fail "enc31 sha != meta"
echo "[ENC31] reuse $ENC sha $ESHA"
sha256sum /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml
if [ "$MODE" = resume ]; then [ -d $O ] || fail "resume without $O"; else [ -e $O ] && fail "exists $O"; mkdir -m 700 $O; fi
AV=$(df -B1 --output=avail $A | tail -n 1 | tr -d ' '); echo "[DISK] avail $AV"; [ "$AV" -ge 10000000000 ] || fail "disk (no deletion)"
for u in $U5 $U6 $U7; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
  echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "busy $u"; done
for i in 0 1 2; do [ -e $O/shard$i.json ] || cp $A/enc21/shard$i.json $O/shard$i.json; done
cmp -s $O/shard0.json $A/enc21/shard0.json && cmp -s $O/shard1.json $A/enc21/shard1.json && cmp -s $O/shard2.json $A/enc21/shard2.json || fail "shards differ"
run() { CUDA_VISIBLE_DEVICES=$2 $PY -B $ST/g2v13_enc_zstar_run.py --items $O/shard$1.json --enc $ENC --helper $ST/enc_helpers.py --out $O/zstar31_s$1.pt --chunk 25 >> $O/zstar31_s$1.log 2>&1; echo $? > $O/rc_s$1; }
run 0 $U5 & run 1 $U6 & run 2 $U7 & wait
for i in 0 1 2; do r=$(cat $O/rc_s$i); echo "[DEQ s$i] rc=$r $(grep -h SAVE $O/zstar31_s$i.log | tail -n 1 | cut -c1-200)"; [ "$r" -eq 0 ] || { tail -n 15 $O/zstar31_s$i.log; fail "deq s$i"; }; done
$PY - "$O" <<'PYEOF'
import torch, sys
O = sys.argv[1]; m = {}
for i in range(3):
    d = torch.load(f'{O}/zstar31_s{i}.pt', map_location='cpu', weights_only=False)
    if set(d) & set(m): raise SystemExit('[FATAL] duplicate keys')
    m.update(d)
with open(f'{O}/zstar31.pt', 'xb') as fh: torch.save(m, fh)
print('[MERGE] items', len(m))
PYEOF
[ -s $O/zstar31.pt ] || fail "merge"
CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 nice -n 19 $PY -B $ST/info_probe_feat.py --evaluator $ST/enc_helpers.py --train_order $TR --dev_order $DV \
  --set BOW=BOW --set zsrc=$ZS_TR,$ZS_DEV --set enc31=$ENC,$ENC --set zstar31=$O/zstar31.pt,$O/zstar31.pt --set zstar_canon=$ZC_TR,$ZC_DEV \
  --out $O/probe21.json > $O/probe21.log 2>&1; rc=$?
echo "[PROBE] rc=$rc $(date '+%T')"; grep -hE "^\[" $O/probe21.log | cut -c1-220; [ $rc -eq 0 ] && [ -s $O/probe21.json ] || fail "probe"
$PY -B $ST/c21_compare.py $O/probe21.json $O/zstar31.pt $DV $O/c21_compare.json > $O/c21_compare.out 2>&1; rc=$?
cat $O/c21_compare.out; [ $rc -eq 0 ] && [ -s $O/c21_compare.json ] || fail "compare"
sha256sum $ST/* $ENC $O/zstar31.pt $O/probe21.json $O/c21_compare.json || fail "hashes"
touch $O/ENC21_DONE.flag; echo "=== ENC21b end $(date '+%F %T') ==="
