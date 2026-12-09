#!/usr/bin/env bash
# EXE-261106-54R Stage B on Server GPUs 1 & 3 (CC 8174d4b / d29e254 / 3e30638 / 3a53787, Codex cbae12a/d1cbbf1 fixes).
# Strictly uses ONLY GPU 1 (GPU-9410691f-6857-1642-ec7c-7596970e2f48) and GPU 3 (GPU-a9fed959-7113-e747-dac4-a515ac50c160).
# Appends temporary claim to ~/GPU_CLAIMS.md and appends released_at on exit (8174d4b sec 2.2).
# Runs background non-CTS process watcher on GPUs 1 & 3 (8174d4b sec 2.3).
# Verifies existing dev25_repro_server.json and shard rc/outputs on resume (Codex cbae12a sec 3.1-3.2).
set -uo pipefail
MODE=${1:-fresh}
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5

A21=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027
ST21=$A21/enc21_stage
ENC_REF=$A21/enc21/enc31.pt
ZSTAR_REF=$A21/enc21b/zstar31.pt
PY=/home/shoon/system1_5/.venv/bin/python

B_ROOT=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106
STAGE=$B_ROOT/exe54r_stage_b_stage
O=$B_ROOT/exe54r_stage_b_out
CLAIMS_FILE=/home/shoon/GPU_CLAIMS.md

U1=GPU-9410691f-6857-1642-ec7c-7596970e2f48
U3=GPU-a9fed959-7113-e747-dac4-a515ac50c160
FORBIDDEN_U0=GPU-71be98b0-6b81-9257-c622-97dc97d46480
FORBIDDEN_U2=GPU-c81311d8-d210-3857-843e-bb38d24771e1
FORBIDDEN_U4=GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5

CLAIM_APPENDED=0
WATCHER_PID=""

cleanup_and_release_claim() {
  if [ -n "$WATCHER_PID" ]; then
    kill "$WATCHER_PID" 2>/dev/null || true
  fi
  if [ "$CLAIM_APPENDED" -eq 1 ]; then
    REL_TS=$(date '+%Y-%m-%dT%H:%M:%S+09:00')
    echo "- released_at: $REL_TS" >> "$CLAIMS_FILE"
    echo "[GPU_CLAIMS_RELEASED] released_at=$REL_TS sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"
    CLAIM_APPENDED=0
  fi
}
trap cleanup_and_release_claim EXIT

fail() { echo "[FATAL] $*"; echo "=== EXE54R STAGE B FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== EXE54R STAGE B GPU13 V4 $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="

for u in $U1 $U3; do
  if [ "$u" = "$FORBIDDEN_U0" ] || [ "$u" = "$FORBIDDEN_U2" ] || [ "$u" = "$FORBIDDEN_U4" ]; then
    fail "Forbidden GPU UUID in target list: $u"
  fi
done

(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v4_gpu13.txt) || fail "stage_b_v4_gpu13 SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing"

[ "$(sha256sum $ST21/enc_helpers.py | cut -d' ' -f1)" = "fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e" ] || fail "enc_helpers sha"
[ "$(sha256sum $ST21/g2v13_enc_zstar_run_r3.py | cut -d' ' -f1)" = "fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb" ] || fail "g2v13_r3 sha"
[ "$(sha256sum $ENC_REF | cut -d' ' -f1)" = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d" ] || fail "enc31 ref sha"
[ "$(sha256sum $ZSTAR_REF | cut -d' ' -f1)" = "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d" ] || fail "zstar31 ref sha"

if [ "$MODE" = resume ]; then
  [ -d "$O" ] || fail "resume without $O"
else
  if [ -d "$O" ] && [ -z "$(ls -A "$O")" ]; then
    echo "[OUT_DIR] reusing empty directory $O created prior to pre-flight stop"
  elif [ -e "$O" ]; then
    fail "non-empty output dir already exists: $O"
  else
    mkdir -m 700 -p "$O"
  fi
fi

AV=$(df -B1 --output=avail "$B_ROOT" | tail -n 1 | tr -d ' ')
echo "[DISK] avail_bytes=$AV min_required_bytes=10737418240"
[ "$AV" -ge 10737418240 ] || fail "disk avail < 10GiB (10737418240 bytes)"

check_gpus_and_log_pci() {
  for u in $U1 $U3; do
    bus=$(nvidia-smi --query-gpu=pci.bus_id --format=csv,noheader -i $u | tr -d ' ')
    idx=$(nvidia-smi --query-gpu=index --format=csv,noheader -i $u | tr -d ' ')
    m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' ')
    a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
    echo "[GPU_CHECK_PCI] index=$idx uuid=$u pci_bus_id=$bus mem_mib=$m apps=$a"
    [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "GPU busy: $u (pci=$bus, mem=$m, apps=$a)"
  done
}

check_gpus_and_log_pci

# Append temporary claim to ~/GPU_CLAIMS.md per CC 8174d4b sec 2.2
echo "[GPU_CLAIMS_PRE] sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"
CLAIM_TS=$(date '+%Y-%m-%dT%H:%M:%S+09:00')
cat >> "$CLAIMS_FILE" <<EOF

## [CTS_EXE54R] EXE-54R stage B (CC DECISION GPU13-CLAIM-RESOLVE)
- claimed_at: $CLAIM_TS
- gpu_index: 1,3  (uuid GPU-9410691f-6857-1642-ec7c-7596970e2f48, GPU-a9fed959-7113-e747-dac4-a515ac50c160)
- note: [HRM_repro] lists 1,3 but its running torchrun uses only 4-7; temporary use requested by CC on behalf of the same Principal
- expected duration: ~5 h
- release_when: stage B finished or failed
EOF
CLAIM_APPENDED=1
echo "[GPU_CLAIMS_CLAIMED] claimed_at=$CLAIM_TS sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"

# Background watcher: if any non-CTS process appears on GPU 1 or GPU 3, stop our Stage B children immediately (8174d4b sec 2.3)
(
  while true; do
    sleep 30
    for u in $U1 $U3; do
      for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u 2>/dev/null | tr -d ' ' | grep '^[0-9]' || true); do
        cmdline=$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null || true)
        if [ -n "$cmdline" ]; then
          case "$cmdline" in
            *enc31_latents_exe54r.py*|*g2v13_enc_zstar_run_r3.py*|*system1_5*) ;;
            *)
              echo "[INTRUSION_ABORT] Non-CTS process on $u: pid=$pid cmd=$cmdline" | tee "$O/NON_CTS_GPU_INTRUSION.flag"
              pkill -TERM -f "enc31_latents_exe54r.py" 2>/dev/null || true
              pkill -TERM -f "g2v13_enc_zstar_run_r3.py" 2>/dev/null || true
              exit 1
              ;;
          esac
        fi
      done
    done
  done
) &
WATCHER_PID=$!

# ==============================================================================
# STEP 1: dev600 first 25 items E & Z reproduction check (Stop Point 1 on Server)
# ==============================================================================
if [ ! -e "$O/enc_dev25.pt" ]; then
  echo "[DEV25_E] start on U1 ($U1) $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES=$U1 nice -n 10 $PY -B $STAGE/enc31_latents_exe54r.py     --helper $ST21/enc_helpers.py     --ids_json $STAGE/dev25_ids.json     --out $O/enc_dev25.pt     --scale_s 2.513243087120274 > $O/enc_dev25.log 2>&1
  rc=$?
  echo "[DEV25_E] rc=$rc $(date '+%F %T') $(grep -h SAVE $O/enc_dev25.log | cut -c1-200)"
  [ ! -e "$O/NON_CTS_GPU_INTRUSION.flag" ] || fail "Aborted due to non-CTS GPU intrusion"
  [ $rc -eq 0 ] && [ -s "$O/enc_dev25.pt" ] || { tail -n 25 $O/enc_dev25.log; fail "enc_dev25 failed"; }
else
  echo "[DEV25_E] reuse existing $O/enc_dev25.pt"
fi

if [ ! -e "$O/zstar_dev25.pt" ]; then
  $PY - "$STAGE/dev25_ids.json" "$O" <<'PYEOF'
import json, os, sys
dv_p, out_d = sys.argv[1:3]
ids = [int(x) for x in json.load(open(dv_p))]
for i in range(2):
    sp = f"{out_d}/dev25_shard{i}.json"
    if not os.path.exists(sp):
        json.dump(ids[i::2], open(sp, "x"))
print("[DEV25_SHARDS_2GPU]", [len(ids[i::2]) for i in range(2)])
PYEOF

  run_dev25_deq() {
    if [ -s "$O/zstar_dev25_s$1.pt" ]; then
      [ -f "$O/rc_dev25_s$1" ] && [ "$(cat "$O/rc_dev25_s$1")" = "0" ] || return 1
      echo 1 > $O/reused_dev25_s$1
      return 0
    fi
    echo 0 > $O/reused_dev25_s$1
    CUDA_VISIBLE_DEVICES=$2 nice -n 10 $PY -B $ST21/g2v13_enc_zstar_run_r3.py       --items $O/dev25_shard$1.json       --enc $O/enc_dev25.pt       --helper $ST21/enc_helpers.py       --out $O/zstar_dev25_s$1.pt       --chunk 25 >> $O/zstar_dev25_s$1.log 2>&1
    echo $? > $O/rc_dev25_s$1
  }

  echo "[DEV25_Z] start 2 shards on U1/U3 $(date '+%F %T')"
  run_dev25_deq 0 $U1 &
  PID_S0=$!
  run_dev25_deq 1 $U3 &
  PID_S1=$!
  wait $PID_S0 $PID_S1

  [ ! -e "$O/NON_CTS_GPU_INTRUSION.flag" ] || fail "Aborted due to non-CTS GPU intrusion"
  for i in 0 1; do
    [ -f "$O/rc_dev25_s$i" ] || fail "Missing rc_dev25_s$i"
    r=$(cat $O/rc_dev25_s$i)
    echo "[DEV25_Z s$i] rc=$r $(grep -h SAVE $O/zstar_dev25_s$i.log | tail -n 1 | cut -c1-200)"
    [ "$r" -eq 0 ] && [ -s "$O/zstar_dev25_s$i.pt" ] || { tail -n 20 $O/zstar_dev25_s$i.log; fail "zstar_dev25 shard $i failed"; }
  done

  $PY - "$STAGE/dev25_ids.json" "$O" <<'PYEOF'
import json, sys, torch
dv_p, O = sys.argv[1:3]
ids = [int(x) for x in json.load(open(dv_p))]
raw = {}
for i in range(2):
    d = torch.load(f"{O}/zstar_dev25_s{i}.pt", map_location="cpu", weights_only=False)
    if set(d) & set(raw):
        raise SystemExit("[FATAL] duplicate keys in dev25 shards")
    raw.update(d)
ordered = {f"q{q:04d}": raw[f"q{q:04d}"] for q in ids}
with open(f"{O}/zstar_dev25.pt", "xb") as fh:
    torch.save(ordered, fh)
print("[DEV25_MERGE] items", len(ordered))
PYEOF
  [ -s "$O/zstar_dev25.pt" ] || fail "zstar_dev25 merge failed"
else
  echo "[DEV25_Z] reuse existing $O/zstar_dev25.pt"
fi

if [ ! -e "$O/dev25_repro_server.json" ]; then
  $PY -B $STAGE/compare_dev25_server.py     --dev25_ids $STAGE/dev25_ids.json     --enc_new $O/enc_dev25.pt     --enc_ref $ENC_REF     --zstar_new $O/zstar_dev25.pt     --zstar_ref $ZSTAR_REF     --out_json $O/dev25_repro_server.json > $O/compare_dev25_server.log 2>&1
  rc_cmp=$?
  cat $O/compare_dev25_server.log
  [ $rc_cmp -eq 0 ] && [ -s "$O/dev25_repro_server.json" ] || fail "Stop Point 1 failed on server (rc=$rc_cmp)"
else
  echo "[DEV25_CMP] verifying existing $O/dev25_repro_server.json before reuse (Codex cbae12a sec 3.1)"
  $PY - "$O/dev25_repro_server.json" "$O/enc_dev25.pt" "$O/zstar_dev25.pt" "$ENC_REF" "$ZSTAR_REF" <<'PYEOF'
import hashlib, json, sys
from pathlib import Path
j_p, e_new, z_new, e_ref, z_ref = [Path(x) for x in sys.argv[1:6]]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
d = json.loads(j_p.read_text(encoding="utf-8"))
assert d.get("all_criteria_met") is True, "all_criteria_met is not True"
assert d.get("n_items") == 25, "n_items != 25"
assert d.get("e_within_1e3_count") == 25, "e_within_1e3_count != 25"
assert d.get("z_within_1e2_count") == 25, "z_within_1e2_count != 25"
assert d.get("converged_match_count") == 25, "converged_match_count != 25"
assert d.get("token_ids_sha256_match_count") == 25, "token_ids_sha256_match_count != 25"
assert d.get("enc_new_sha256") == sha(e_new), "enc_new_sha256 mismatch"
assert d.get("zstar_new_sha256") == sha(z_new), "zstar_new_sha256 mismatch"
assert d.get("enc_ref_sha256") == sha(e_ref), "enc_ref_sha256 mismatch"
assert d.get("zstar_ref_sha256") == sha(z_ref), "zstar_ref_sha256 mismatch"
print("[DEV25_CMP_REUSE_VERIFIED] all_criteria_met=True shas_matched=True")
PYEOF
  [ $? -eq 0 ] || fail "Existing dev25_repro_server.json failed verification on resume"
  cat $O/compare_dev25_server.log
fi

touch $O/DEV25_PASS.flag
echo "=== STEP 1 (DEV25 REPRO) PASSED $(date '+%F %T') ==="

# ==============================================================================
# STEP 2: F (1,200 items) encF.pt and zstarF.pt across GPUs 1 & 3 (600 items/shard)
# ==============================================================================
check_gpus_and_log_pci

if [ ! -e "$O/encF.pt" ]; then
  echo "[F_E] start on U1 ($U1) $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES=$U1 nice -n 10 $PY -B $STAGE/enc31_latents_exe54r.py     --helper $ST21/enc_helpers.py     --ids_json $STAGE/F_ids.json     --out $O/encF.pt     --scale_s 2.513243087120274 > $O/encF.log 2>&1
  rc=$?
  echo "[F_E] rc=$rc $(date '+%F %T') $(grep -h SAVE $O/encF.log | cut -c1-200)"
  [ ! -e "$O/NON_CTS_GPU_INTRUSION.flag" ] || fail "Aborted due to non-CTS GPU intrusion"
  [ $rc -eq 0 ] && [ -s "$O/encF.pt" ] || { tail -n 25 $O/encF.log; fail "encF failed"; }
else
  echo "[F_E] reuse existing $O/encF.pt"
fi

$PY - "$STAGE/F_ids.json" "$O" <<'PYEOF'
import json, os, sys
f_p, out_d = sys.argv[1:3]
ids = [int(x) for x in json.load(open(f_p))]
assert len(ids) == 1200
for i in range(2):
    sp = f"{out_d}/F_shard{i}.json"
    if not os.path.exists(sp):
        json.dump(ids[i::2], open(sp, "x"))
print("[F_SHARDS_2GPU]", [len(ids[i::2]) for i in range(2)])
PYEOF

run_f_deq() {
  if [ -s "$O/zstarF_s$1.pt" ]; then
    echo "[F_Z s$1] already exists; verifying preserved rc_F_s$1==0 (Codex cbae12a sec 3.2)"
    [ -f "$O/rc_F_s$1" ] && [ "$(cat "$O/rc_F_s$1")" = "0" ] || return 1
    echo 1 > $O/reused_F_s$1
    return 0
  fi
  echo 0 > $O/reused_F_s$1
  CUDA_VISIBLE_DEVICES=$2 nice -n 10 $PY -B $ST21/g2v13_enc_zstar_run_r3.py     --items $O/F_shard$1.json     --enc $O/encF.pt     --helper $ST21/enc_helpers.py     --out $O/zstarF_s$1.pt     --chunk 25 >> $O/zstarF_s$1.log 2>&1
  echo $? > $O/rc_F_s$1
}

echo "[F_Z] start 2 shards (600 items/shard) on U1/U3 $(date '+%F %T')"
run_f_deq 0 $U1 &
PID_F0=$!
run_f_deq 1 $U3 &
PID_F1=$!
wait $PID_F0 $PID_F1

[ ! -e "$O/NON_CTS_GPU_INTRUSION.flag" ] || fail "Aborted due to non-CTS GPU intrusion"
for i in 0 1; do
  [ -f "$O/rc_F_s$i" ] || fail "Missing rc_F_s$i"
  r=$(cat $O/rc_F_s$i)
  echo "[F_Z s$i] rc=$r $(grep -h SAVE $O/zstarF_s$i.log | tail -n 1 | cut -c1-200)"
  [ "$r" -eq 0 ] && [ -s "$O/zstarF_s$i.pt" ] || { tail -n 20 $O/zstarF_s$i.log; fail "zstarF shard $i failed"; }
done

$PY -B $STAGE/merge_and_manifest_f1200_server_v3.py   --out_dir $O   --stage_dir $STAGE   --f_ids $STAGE/F_ids.json   --enc_f $O/encF.pt   --zstar_f $O/zstarF.pt   --num_shards 2 > $O/merge_f1200.log 2>&1
rc_m=$?
cat $O/merge_f1200.log
[ $rc_m -eq 0 ] && [ -s "$O/zstarF.pt" ] && [ -s "$O/stage_b_server_manifest.json" ] || fail "merge_and_manifest_f1200_v3 failed"

sha256sum $STAGE/* $O/enc_dev25.pt $O/enc_dev25.pt.meta.json $O/zstar_dev25.pt $O/dev25_repro_server.json $O/encF.pt $O/encF.pt.meta.json $O/zstarF.pt $O/zstarF.pt.meta.json $O/stage_b_server_manifest.json > $O/SHA256SUMS_out.txt || fail "sha256sum out"
touch $O/STAGE_B_DONE.flag
echo "=== EXE54R STAGE B ALL DONE $(date '+%F %T') ==="
