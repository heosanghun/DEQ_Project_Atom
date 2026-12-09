#!/usr/bin/env bash
# CC 2026-10-28 stage 2-1 finalize (PREREG-ENC-STAGE2-1 addendum 3): after all three shard outputs exist (s0/s2 from cc_enc21b.sh resume,
# s1 from g2v13_enc_zstar_run_r3.py), merge -> probe (info_probe_feat 8fc7e6d3) -> compare (c21_compare 564ff93e) -> Codex verifier
# (verify_enc21_outputs.py 54593baa) -> hashes. Same steps/code as the tail of cc_enc21b.sh. CPU only. Fails closed.
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5
A=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027; ST=$A/enc21_stage; PY=/home/shoon/system1_5/.venv/bin/python
ENC=$A/enc21/enc31.pt; O=$A/enc21b
ZS_TR=results_s7/zsrc_train1000_P4.pt; ZS_DEV=results_s7/zsrc_heldout600.pt
ZC_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZC_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt
TR=configs/s7_train_993.json; DV=results_s7/p6_item_order.json
fail() { echo "[FATAL] $*"; echo "=== ENC21 finalize FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== ENC21 finalize start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="
(cd $ST && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt && sha256sum -c SHA256SUMS_verify.txt) || fail "stage SHA"
for i in 0 1 2; do [ -s $O/zstar31_s$i.pt ] || fail "missing shard output s$i"; done
$PY - "$O" "$TR" "$DV" <<'PYEOF'
import torch, sys, json
O, tr, dv = sys.argv[1:4]
r = lambda p: [int(x) for x in (lambda j: j['indices'] if isinstance(j, dict) else j)(json.load(open(p)))]
want = {f'q{q:04d}' for q in r(tr) + r(dv)}
m = {}
for i in range(3):
    d = torch.load(f'{O}/zstar31_s{i}.pt', map_location='cpu', weights_only=False)
    sh = {f'q{q:04d}' for q in json.load(open(f'{O}/shard{i}.json'))}
    if set(d) != sh: raise SystemExit(f'[FATAL] shard {i} keys != shard list')
    if set(d) & set(m): raise SystemExit('[FATAL] duplicate keys')
    m.update(d)
if set(m) != want: raise SystemExit(f'[FATAL] merged keys {len(m)} != expected {len(want)}')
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
ES=$(sha256sum $ENC | cut -d' ' -f1); SS=$(sha256sum $O/zstar31.pt | cut -d' ' -f1)
CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=2 $PY -B $ST/verify_enc21_outputs.py --encoding $ENC --state $O/zstar31.pt --encoding-sha $ES --state-sha $SS \
  --train-order $TR --dev-order $DV --out $O/codex_output_validation_r1.json > $O/codex_verify.log 2>&1; rc=$?
echo "[CODEX-VERIFY] rc=$rc"; tail -n 8 $O/codex_verify.log | cut -c1-200
sha256sum $ST/* $ENC $O/zstar31.pt $O/probe21.json $O/c21_compare.json $O/codex_output_validation_r1.json 2>/dev/null
touch $O/ENC21_DONE.flag; echo "=== ENC21 finalize end $(date '+%F %T') ==="
