#!/usr/bin/env bash
# CC 2026-10-27 ENC stage 1 r2 (PREREG-ENC-STAGE1-20261026 + ADDENDUM-r2). Fixes Codex ENC-PREFLIGHT items 1-5:
# every step's rc is checked and propagates, outputs/JSON existence and hashes are verified, disk space of the OUTPUT filesystem is
# checked before the run (no deletion), the hidden_states convention lines of the installed modeling code are logged, launcher/compare
# code are hashed into the log. GPU 5 for extraction, CPU for probe/compare. New paths only.
set -uo pipefail
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5
ST=/tmp/cts_enc_stage_r2; PY=/home/shoon/system1_5/.venv/bin/python
O=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc_stage1_r2; U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
ZSRC_TR=results_s7/zsrc_train1000_P4.pt; ZSRC_DEV=results_s7/zsrc_heldout600.pt
fail() { echo "[FATAL] $*"; echo "=== ENC stage1 r2 FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== ENC stage1 r2 start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="
(cd $ST && sha256sum -c SHA256SUMS.txt) || fail "stage SHA"
sha256sum $ST/* configs/s7_train_993.json results_s7/p6_item_order.json $ZSRC_TR $ZSRC_DEV data/stage2/math_train_prompts_5000.jsonl
[ "$(sha256sum $ZSRC_TR | cut -d' ' -f1)" = "340ef5c2bfb718fc371c932746476555d8d5a2bcd54c7413acc40e35840e45a7" ] || fail "zsrc train sha"
[ "$(sha256sum $ZSRC_DEV | cut -d' ' -f1)" = "0da3748af2a3776c7fa91da50268a7829233939f56218d73f4b4511a6a8e5cff" ] || fail "zsrc dev sha"
[ "$(sha256sum configs/s7_train_993.json | cut -d' ' -f1)" = "3088a153f1d7ffabf77423a9354cd97795b9dae2daa7f429255bacfd4293784c" ] || fail "train order sha"
[ "$(sha256sum results_s7/p6_item_order.json | cut -d' ' -f1)" = "6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c" ] || fail "dev order sha"
mkdir -p "$(dirname $O)"; [ -e $O ] && fail "exists $O"
AV=$(df -B1 --output=avail "$(dirname $O)" | tail -n 1 | tr -d ' '); echo "[DISK] output fs avail bytes $AV (need >= 2e9; ~0.26e9 features + metadata)"
[ "$AV" -ge 2000000000 ] || fail "insufficient space on output filesystem (no deletion performed)"
MF=$($PY - <<'PYEOF'
import transformers, os, glob
d = os.path.dirname(transformers.__file__)
c = sorted(glob.glob(os.path.join(d, 'models', 'gemma*', 'modeling_gemma*.py')))
print(' '.join(c))
PYEOF
)
echo "[HS-CONVENTION] transformers modeling files: $MF"
for f in $MF; do echo "--- $f"; grep -n "all_hidden_states\|hidden_states = self.norm\|self.norm(hidden_states)" "$f" | head -n 12; done
m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $U5 | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $U5 | grep -c '^[0-9]' || true)
echo "[CHECK] GPU5 mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "GPU5 busy"
mkdir -m 700 $O
CUDA_VISIBLE_DEVICES=$U5 $PY -B $ST/enc_extract_r2.py --helper $ST/enc_helpers.py \
  --train_order configs/s7_train_993.json --dev_order results_s7/p6_item_order.json --out_dir $O > $O/enc_extract.log 2>&1; rc=$?
echo "[EXTRACT] rc=$rc $(date '+%T')"; grep -hE "SAVE|Error|Traceback" $O/enc_extract.log | cut -c1-260
[ $rc -eq 0 ] || { tail -n 30 $O/enc_extract.log | cut -c1-240; fail "extract rc=$rc"; }
n=$(ls $O/*.feat.pt 2>/dev/null | wc -l); [ "$n" -eq 8 ] || fail "expected 8 feature files, got $n"; [ -s $O/enc_extract_meta.json ] || fail "meta missing"
SETS="--set BOW=BOW --set zsrc=$ZSRC_TR,$ZSRC_DEV"
for f in $O/*.feat.pt; do t=$(basename $f .feat.pt | sed 's/_L/@/'); SETS="$SETS --set $t=FEAT:$f"; done
CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 nice -n 19 $PY -B $ST/info_probe_feat.py --evaluator $ST/enc_helpers.py \
  --train_order configs/s7_train_993.json --dev_order results_s7/p6_item_order.json $SETS --out $O/enc_info_probe.json > $O/enc_info_probe.log 2>&1; rc=$?
echo "[PROBE] rc=$rc $(date '+%T')"; grep -hE "^\[" $O/enc_info_probe.log | cut -c1-230
[ $rc -eq 0 ] && [ -s $O/enc_info_probe.json ] || fail "probe rc=$rc or JSON missing"
$PY -B $ST/enc_compare_r2.py $O/enc_info_probe.json $O/enc_compare_r2.json > $O/enc_compare_r2.out 2>&1; rc=$?
cat $O/enc_compare_r2.out; [ $rc -eq 0 ] && [ -s $O/enc_compare_r2.json ] || fail "compare rc=$rc"
sha256sum $ST/* $O/*.feat.pt $O/enc_extract_meta.json $O/enc_info_probe.json $O/enc_compare_r2.json || fail "final hashes"
df -B1 --output=target,avail / /home | tail -n 2
touch $O/ENC_STAGE1_R2_DONE.flag
echo "=== ENC stage1 r2 end $(date '+%F %T') ==="
