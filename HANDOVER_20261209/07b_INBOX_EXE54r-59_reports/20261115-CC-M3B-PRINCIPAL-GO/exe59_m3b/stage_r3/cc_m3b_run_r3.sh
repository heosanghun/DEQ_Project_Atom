#!/usr/bin/env bash
# EXE-59 M3b server launcher r3 (Codex e1fc119: GPU query failures abort, distinct UUIDs, index 0/2/4 refused, mkdir failure aborts,
# every expected shard rc must exist and be 0, merged ids must equal the shard ids, merge exit code checked). Derived from r2.
# (r2 header follows) Server GPUs only for EXE-59: if no three free eligible GPUs, wait/report (no other device). MODE=smoke: 2 items, NFE 20, 20 train steps, 1 GPU. MODE=full: steps 1-3.
# Set before running: ST (stage dir with every file in SHA256SUMS incl. m3b_sources.json and enc_helpers.py), O (new output dir),
# UA UB UC (three free GPU UUIDs; never GPU 0/2/4; register in GPU_CLAIMS.md first). No deletion, no kill, no overwrite.
set -uo pipefail
MODE=${1:-full}
: "${ST:?}" "${O:?}" "${UA:?}" "${UB:?}" "${UC:?}"
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5
PY=/home/shoon/system1_5/.venv/bin/python
ZS_TR=results_s7/zsrc_train1000_P4.pt; TR=configs/s7_train_993.json; DV=results_s7/p6_item_order.json
fail() { echo "[FATAL] $*"; echo "=== EXE59 $MODE FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== EXE59 $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="
(cd "$ST" && sha256sum -c SHA256SUMS) || fail "stage SHA"
[ "$(sha256sum $ZS_TR | cut -d' ' -f1)" = "340ef5c2bfb718fc371c932746476555d8d5a2bcd54c7413acc40e35840e45a7" ] || fail "zsrc train sha"
sha256sum $TR $DV /home/shoon/checkpoints/m1_final_frozen.pt cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml
[ -e "$O" ] && fail "exists $O"
AV=$(df -B1 --output=avail "$(dirname "$O")" | tail -n 1 | tr -d ' '); echo "[DISK] avail $AV"; [ "$AV" -ge 20000000000 ] || fail "disk (no deletion)"
gpus="$UA $UB $UC"; [ "$MODE" = smoke ] && gpus="$UA"
[ "$(printf '%s
' $UA $UB $UC | sort -u | wc -l)" -eq 3 ] || fail "UA UB UC must be three different UUIDs"
for u in $gpus; do
  idx=$(nvidia-smi --query-gpu=index --format=csv,noheader -i "$u") || fail "index query $u"; idx=$(echo "$idx" | tr -d ' ')
  case "$idx" in 0|2|4) fail "GPU index $idx is forbidden ($u)";; ''|*[!0-9]*) fail "bad index '$idx' for $u";; esac
  m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i "$u") || fail "memory query $u"; m=$(echo "$m" | tr -d ' ')
  case "$m" in ''|*[!0-9]*) fail "bad memory value '$m' for $u";; esac
  pids=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i "$u") || fail "process query $u"
  a=$(printf '%s
' "$pids" | grep -c '^[0-9]' || true)
  echo "[CHECK] $u index=$idx mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "busy $u"; done
mkdir -m 700 "$O" || fail "mkdir $O (exists or not creatable)"
MAXI=0; NFE=1000; STEPS=1500; ONLY=""
if [ "$MODE" = smoke ]; then MAXI=2; NFE=20; STEPS=20; ONLY=$($PY -c "import json;j=json.load(open('$TR'));j=j['indices'] if isinstance(j,dict) else j;print(','.join(str(int(x)) for x in j[:2]))"); echo "[SMOKE] ids $ONLY"; fi
# 1) E_cut / E_full memos (GPU A)
CUDA_VISIBLE_DEVICES=$UA $PY -B "$ST/cc_m3b_enc.py" --helper "$ST/enc_helpers.py" --sources "$ST/m3b_sources.json" --zsrc_train $ZS_TR --out_dir "$O" --only_ids "$ONLY" > "$O/enc.log" 2>&1; rc=$?
echo "[ENC] rc=$rc $(date '+%T')"; grep -h SAVE "$O/enc.log" | cut -c1-200; [ $rc -eq 0 ] && [ -s "$O/e_cut.pt" ] || { tail -n 20 "$O/enc.log"; fail "enc"; }
# 2) C1 canonical DEQ from E_cut, Phi context ctx_cut, 3 shards (GPUs A/B/C); C2 training runs after the shards finish
$PY - "$TR" "$DV" "$O" "$MODE" <<'PYEOF'
import json, sys
tr, dv, O, mode = sys.argv[1:5]
r = lambda p: [int(x) for x in (lambda j: j['indices'] if isinstance(j, dict) else j)(json.load(open(p)))]
ids = r(dv) + r(tr)
if mode == 'smoke': ids = r(tr)[:2]
sh = [ids[i::3] for i in range(3)] if mode != 'smoke' else [ids]
for i, s in enumerate(sh): json.dump(s, open(f'{O}/shard{i}.json', 'w'))
print('[SHARDS]', [len(s) for s in sh])
PYEOF
run() { CUDA_VISIBLE_DEVICES=$2 $PY -B "$ST/cc_m3b_zstar_run.py" --items "$O/shard$1.json" --enc "$O/e_cut.pt" --helper "$ST/enc_helpers.py" --sources "$ST/m3b_sources.json" --ctx_field ctx_cut --out "$O/c1_s$1.pt" --max_nfe $NFE > "$O/c1_s$1.log" 2>&1; echo $? > "$O/rc_c1_s$1"; }
if [ "$MODE" = smoke ]; then run 0 $UA; else run 0 $UA & run 1 $UB & run 2 $UC & wait; fi
NSH=3; [ "$MODE" = smoke ] && NSH=1
for i in $(seq 0 $((NSH - 1))); do [ -s "$O/rc_c1_s$i" ] || fail "missing rc for shard $i"; done
for f in "$O"/rc_c1_s*; do r=$(cat "$f"); echo "[C1 $(basename "$f")] rc=$r $(grep -h SAVE "${f/rc_c1_s/c1_s}.log" 2>/dev/null | cut -c1-200)"; [ "$r" -eq 0 ] || { tail -n 15 "${f/rc_c1_s/c1_s}.log"; fail "c1 $f"; }; done
$PY - "$O" "$ST/m3b_sources.json" <<'PYEOF'
import torch, sys, glob, json, hashlib
O = sys.argv[1]; m = {}
expect = set()
for f in sorted(glob.glob(f'{O}/shard*.json')):
    expect |= {f'q{int(q):04d}' for q in json.load(open(f))}
for f in sorted(glob.glob(f'{O}/c1_s*.pt')):
    if '.part' in f: continue
    d = torch.load(f, map_location='cpu', weights_only=False)
    if set(d) & set(m): raise SystemExit('[FATAL] duplicate keys')
    m.update(d)
if set(m) != expect: raise SystemExit(f'[FATAL] merged ids != shard ids: missing {len(expect - set(m))} extra {len(set(m) - expect)}')
with open(f'{O}/latents_C1.pt', 'xb') as fh: torch.save(m, fh)
nf = sum(int(not bool(torch.isfinite(v['z_star']).all())) for v in m.values())
r = sorted(v['r_1000'] for v in m.values())
sha = hashlib.sha256(open(f'{O}/latents_C1.pt', 'rb').read()).hexdigest()
esha = hashlib.sha256(open(f'{O}/e_cut.pt', 'rb').read()).hexdigest(); ssha = hashlib.sha256(open(sys.argv[2], 'rb').read()).hexdigest()
json.dump({'condition': 'C1', 'e_cut_sha256': esha, 'sources_sha256': ssha, 'ctx_field': 'ctx_cut', 'n_items': len(m), 'n_nonfinite': nf, 'r_1000_median': r[len(r) // 2], 'r_1000_lt_1e-2': sum(x < 1e-2 for x in r),
           'out_sha256': sha}, open(f'{O}/meta_C1.json', 'x'), indent=1)
print('[MERGE C1] items', len(m), 'nonfinite', nf, 'sha', sha)
PYEOF
rc=$?; [ $rc -eq 0 ] && [ -s "$O/latents_C1.pt" ] && [ -s "$O/meta_C1.json" ] || fail "merge C1 (rc=$rc)"
# 3) C2 = EXE-58 L1 recipe on E_cut (GPU A), then latents for train993 U dev600
CUDA_VISIBLE_DEVICES=$UA $PY -B "$ST/cc_m3b_train.py" --condition C2 --enc31 "$O/e_cut.pt" --sources "$ST/m3b_sources.json" --out_deq "$O/deq_state_C2.pt" --manifest "$O/train_manifest_C2.json" --max_steps $STEPS --max_items $MAXI > "$O/train_C2.log" 2>&1; rc=$?
echo "[TRAIN C2] rc=$rc $(date '+%T')"; [ $rc -eq 0 ] && [ -s "$O/deq_state_C2.pt" ] || { tail -n 20 "$O/train_C2.log"; fail "train C2"; }
CUDA_VISIBLE_DEVICES=$UA $PY -B "$ST/cc_m3b_latents.py" --deq_state "$O/deq_state_C2.pt" --enc31 "$O/e_cut.pt" --sources "$ST/m3b_sources.json" --out "$O/latents_C2.pt" --meta "$O/meta_C2.json" --max_items $MAXI > "$O/latents_C2.log" 2>&1; rc=$?
echo "[LAT C2] rc=$rc $(date '+%T') $(grep -h SAVE "$O/latents_C2.log" | cut -c1-200)"; [ $rc -eq 0 ] && [ -s "$O/latents_C2.pt" ] || { tail -n 20 "$O/latents_C2.log"; fail "latents C2"; }
sha256sum "$ST"/* "$O"/e_cut.pt "$O"/e_full.pt "$O"/*.meta.json "$O"/latents_C1.pt "$O"/meta_C1.json "$O"/deq_state_C2.pt "$O"/latents_C2.pt "$O"/meta_C2.json "$O"/train_manifest_C2.json > "$O/SHA256SUMS_out" || fail "hashes"
touch "$O/EXE59_DONE.flag"; echo "=== EXE59 $MODE end $(date '+%F %T') ==="
