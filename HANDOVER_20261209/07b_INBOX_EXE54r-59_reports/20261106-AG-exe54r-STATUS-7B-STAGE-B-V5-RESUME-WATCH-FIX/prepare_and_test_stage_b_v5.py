#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""prepare_and_test_stage_b_v5.py
Builds and tests the remediated Server Stage B v5 auto-start package (d6db558 / 122f783 / aea50ed):
  1. exe54r_stage_b_server_v5_auto.sh + v4_gpu13_to_v5_auto.diff
  2. merge_and_manifest_f1200_server_v4.py + merge_v3_to_v4.diff
  3. SHA256SUMS_stage_b_v5_auto.txt
  4. Copies step3_rgate_gradckpt_eval_memfix_exe54r_v4.py, exe54r_v3_to_exe54r_v4.diff,
     codex_grade_local_exe54r.py, codex_grade_local_to_exe54r.diff
  5. Runs comprehensive CPU self-tests (stdlib/AST/metadata only for Stage B v5 resume/merge/watch/sharding,
     plus 26-case metadata & pre-flight checks for local runner v4).
"""
from __future__ import annotations

import ast
import contextlib
import copy
import difflib
import fnmatch
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile

REPO_ROOT = Path(r"D:\AI\CTS_file")
OUT_DIR = Path(__file__).resolve().parent
STATUS5_STAGE = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25" / "server_stage"
STATUS7_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-7-SERVER-STAGE-B-LAUNCH-AND-DEV25"
STATUS8_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


LAUNCHER_V5_AUTO_SH = """#!/usr/bin/env bash
# EXE-261106-54R Stage B Auto-Start Launcher v5 (CC 122f783 / d6db558 / 8174d4b, Codex aea50ed fixes).
# Supports 1 to 3 allowed GPUs (nvidia-smi indices 1,3,4,5,6,7 by UUID; NEVER 0 or 2).
# Fixes B-RESUME-1 (nested input_hashes + per_item/IDs/order/token_ids_sha256 verification),
# B-RESUME-2 (merge_and_manifest_f1200_server_v4.py full meta/manifest key/order/SHA verification),
# B-WATCH-1 (watches all active Stage B GPUs, checks PID ancestry + out_dir cmdline, kills ONLY owned
# child PIDs without global process-name kill, treats watcher query failure/exit as Stage B abort including before
# STAGE_B_DONE.flag), and sec 3.6 (writes fresh run to new output directory exe54r_stage_b_out_v5).
set -uo pipefail
MODE=${1:-fresh}
GPU_UUID_CSV=${2:-"GPU-9410691f-6857-1642-ec7c-7596970e2f48,GPU-a9fed959-7113-e747-dac4-a515ac50c160"}
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5

A21=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027
ST21=$A21/enc21_stage
ENC_REF=$A21/enc21/enc31.pt
ZSTAR_REF=$A21/enc21b/zstar31.pt
PY=/home/shoon/system1_5/.venv/bin/python

B_ROOT=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106
STAGE=$B_ROOT/exe54r_stage_b_stage
OLD_FAILED_O=$B_ROOT/exe54r_stage_b_out
O=${3:-$B_ROOT/exe54r_stage_b_out_v5}
CLAIMS_FILE=/home/shoon/GPU_CLAIMS.md
LAUNCHER_PID=$$

FORBIDDEN_U0=GPU-71be98b0-6b81-9257-c622-97dc97d46480
FORBIDDEN_U2=GPU-c81311d8-d210-3857-843e-bb38d24771e1
ALLOWED_U1=GPU-9410691f-6857-1642-ec7c-7596970e2f48
ALLOWED_U3=GPU-a9fed959-7113-e747-dac4-a515ac50c160
ALLOWED_U4=GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5
ALLOWED_U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
ALLOWED_U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
ALLOWED_U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b

CLAIM_APPENDED=0
WATCHER_PID=""

pid_has_ancestor() {
  local target_pid="$1"
  local anc_pid="$2"
  local cur="$target_pid"
  local hops=0
  while [ "$hops" -lt 12 ] && [ -n "$cur" ] && [ "$cur" -gt 1 ] 2>/dev/null; do
    if [ "$cur" = "$anc_pid" ]; then
      return 0
    fi
    cur=$(awk '/^PPid:/ {print $2}' "/proc/$cur/status" 2>/dev/null || true)
    hops=$((hops + 1))
  done
  return 1
}

is_owned_stage_b_cmd_and_pid() {
  local pid="$1"
  local anc_pid="$2"
  local out_dir="$3"
  local stage_dir="$4"
  local st21_dir="$5"
  local cmdline="$6"
  [ -n "$cmdline" ] || return 1
  pid_has_ancestor "$pid" "$anc_pid" || return 1
  case "$cmdline" in
    *"$stage_dir/enc31_latents_exe54r.py"*"--out $out_dir/"*) return 0 ;;
    *"$st21_dir/g2v13_enc_zstar_run_r3.py"*"--out $out_dir/"*) return 0 ;;
    *) return 1 ;;
  esac
}

terminate_owned_children() {
  local p
  if [ -f "$O/owned_pids.list" ]; then
    for p in $(cat "$O/owned_pids.list" 2>/dev/null || true); do
      if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ]; then
        if pid_has_ancestor "$p" "$LAUNCHER_PID"; then
          kill -TERM "$p" 2>/dev/null || true
        fi
      fi
    done
  fi
  for s in /proc/[0-9]*/status; do
    p=$(echo "$s" | cut -d'/' -f3)
    if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ]; then
      if pid_has_ancestor "$p" "$LAUNCHER_PID"; then
        kill -TERM "$p" 2>/dev/null || true
      fi
    fi
  done
}

cleanup_and_release_claim() {
  if [ -n "$WATCHER_PID" ]; then
    kill "$WATCHER_PID" 2>/dev/null || true
  fi
  terminate_owned_children
  if [ "$CLAIM_APPENDED" -eq 1 ]; then
    REL_TS=$(date '+%Y-%m-%dT%H:%M:%S+09:00')
    echo "- released_at: $REL_TS" >> "$CLAIMS_FILE"
    echo "[GPU_CLAIMS_RELEASED] released_at=$REL_TS sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"
    CLAIM_APPENDED=0
  fi
}
trap cleanup_and_release_claim EXIT

fail() { echo "[FATAL] $*"; echo "=== EXE54R STAGE B FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== EXE54R STAGE B V5 AUTO $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) gpus=$GPU_UUID_CSV out=$O ==="

[ "$O" != "$OLD_FAILED_O" ] || fail "Refusing to reuse old failed output dir $OLD_FAILED_O (d6db558 sec 3.6)"

IFS=',' read -r -a TARGET_UUIDS <<< "$GPU_UUID_CSV"
NUM_SHARDS=${#TARGET_UUIDS[@]}
[ "$NUM_SHARDS" -ge 1 ] && [ "$NUM_SHARDS" -le 3 ] || fail "NUM_SHARDS must be 1..3, got $NUM_SHARDS"

SEEN_UUIDS=" "
for u in "${TARGET_UUIDS[@]}"; do
  [ -n "$u" ] || fail "Empty GPU UUID in GPU_UUID_CSV"
  if [ "$u" = "$FORBIDDEN_U0" ] || [ "$u" = "$FORBIDDEN_U2" ]; then
    fail "Forbidden GPU UUID (0 or 2) in target list: $u"
  fi
  case "$u" in
    "$ALLOWED_U1"|"$ALLOWED_U3"|"$ALLOWED_U4"|"$ALLOWED_U5"|"$ALLOWED_U6"|"$ALLOWED_U7") ;;
    *) fail "Unrecognized or disallowed GPU UUID: $u" ;;
  esac
  case "$SEEN_UUIDS" in
    *" $u "*) fail "Duplicate GPU UUID in target list: $u" ;;
  esac
  SEEN_UUIDS="$SEEN_UUIDS $u "
done
U_PRIMARY="${TARGET_UUIDS[0]}"

(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v5_auto.txt) || fail "stage_b_v5_auto SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing"

[ "$(sha256sum $ST21/enc_helpers.py | cut -d' ' -f1)" = "fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e" ] || fail "enc_helpers sha"
[ "$(sha256sum $ST21/g2v13_enc_zstar_run_r3.py | cut -d' ' -f1)" = "fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb" ] || fail "g2v13_r3 sha"
[ "$(sha256sum $ENC_REF | cut -d' ' -f1)" = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d" ] || fail "enc31 ref sha"
[ "$(sha256sum $ZSTAR_REF | cut -d' ' -f1)" = "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d" ] || fail "zstar31 ref sha"

if [ "$MODE" = resume ]; then
  [ -d "$O" ] || fail "resume without $O"
elif [ "$MODE" = fresh ]; then
  if [ -e "$O" ]; then
    fail "output dir already exists in fresh mode: $O"
  fi
  mkdir -m 700 -p "$O"
else
  fail "Unknown MODE=$MODE (expected fresh or resume)"
fi
touch "$O/owned_pids.list"

AV=$(df -B1 --output=avail "$B_ROOT" | tail -n 1 | tr -d ' ')
echo "[DISK] avail_bytes=$AV min_required_bytes=10737418240"
[ "$AV" -ge 10737418240 ] || fail "disk avail < 10GiB (10737418240 bytes)"

CLAIMED_INDICES_CSV=""
check_gpus_and_log_pci() {
  local idx_list=()
  for u in "${TARGET_UUIDS[@]}"; do
    bus=$(nvidia-smi --query-gpu=pci.bus_id --format=csv,noheader -i "$u" | tr -d ' ') || fail "nvidia-smi pci query failed for $u"
    idx=$(nvidia-smi --query-gpu=index --format=csv,noheader -i "$u" | tr -d ' ') || fail "nvidia-smi index query failed for $u"
    m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i "$u" | tr -d ' ') || fail "nvidia-smi mem query failed for $u"
    q_apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i "$u" 2>&1) || fail "nvidia-smi compute-apps query failed for $u"
    a=$(printf '%s\n' "$q_apps" | tr -d ' ' | grep -c '^[0-9]' || true)
    echo "[GPU_CHECK_PCI] index=$idx uuid=$u pci_bus_id=$bus mem_mib=$m apps=$a"
    [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "GPU busy: $u (pci=$bus, mem=$m, apps=$a)"
    $PY - "$u" "$LAUNCHER_PID" <<'PYEOF' || fail "Another running process references $u in CUDA_VISIBLE_DEVICES (CC 122f783 sec 2.1)"
import glob, os, sys
u, my_pid = sys.argv[1], int(sys.argv[2])
my_anc = {my_pid, os.getpid(), os.getppid()}
for env_p in glob.glob("/proc/[0-9]*/environ"):
    try:
        pid = int(env_p.split("/")[2])
        if pid in my_anc:
            continue
        raw = open(env_p, "rb").read().decode("utf-8", errors="ignore")
        for item in raw.split("\0"):
            if item.startswith("CUDA_VISIBLE_DEVICES=") and u in item:
                cmd = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode("utf-8", errors="ignore").strip()
                if "exe54r_stage_b_server_v5_auto.sh" in cmd:
                    continue
                print(f"[ENV_CONFLICT] pid={pid} uuid={u} cmd={cmd[:120]}")
                sys.exit(1)
    except Exception:
        continue
print(f"[ENV_CHECK_OK] uuid={u} no_other_job_environ=True")
PYEOF
    CUDA_VISIBLE_DEVICES="$u" $PY - "$u" <<'PYEOF' || fail "torch.cuda.is_available() is False on $u (CC 122f783 sec 2.1)"
import sys, torch
u = sys.argv[1]
ok = bool(torch.cuda.is_available())
print(f"[CUDA_AVAIL_CHECK] uuid={u} cuda_is_available={ok}")
sys.exit(0 if ok else 1)
PYEOF
    idx_list+=("$idx")
  done
  CLAIMED_INDICES_CSV=$(IFS=','; echo "${idx_list[*]}")
}

check_gpus_and_log_pci

# Append temporary claim to ~/GPU_CLAIMS.md per CC 8174d4b sec 2.2 & 122f783 sec 2.1
echo "[GPU_CLAIMS_PRE] sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"
CLAIM_TS=$(date '+%Y-%m-%dT%H:%M:%S+09:00')
cat >> "$CLAIMS_FILE" <<EOF

## [CTS_EXE54R] EXE-54R stage B (CC DECISION 122f783 / 8174d4b)
- claimed_at: $CLAIM_TS
- gpu_index: $CLAIMED_INDICES_CSV  (uuid $GPU_UUID_CSV)
- note: auto-started on idle allowed GPUs per CC 122f783 sec 2.1 and 8174d4b sec 2.2
- expected duration: ~5 h
- release_when: stage B finished or failed
EOF
CLAIM_APPENDED=1
echo "[GPU_CLAIMS_CLAIMED] claimed_at=$CLAIM_TS indices=$CLAIMED_INDICES_CSV uuids=$GPU_UUID_CSV sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"

# Background watcher covering all TARGET_UUIDS (CC d6db558 sec 2 / Codex aea50ed sec 3.4 B-WATCH-1)
(
  cycle=0
  while true; do
    sleep 30
    cycle=$((cycle + 1))
    echo "[WATCHER_CYCLE] cycle=$cycle ts=$(date '+%F %T')" >> "$O/watcher_heartbeat.log"
    for u in "${TARGET_UUIDS[@]}"; do
      q_out=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i "$u" 2>&1)
      q_rc=$?
      if [ "$q_rc" -ne 0 ]; then
        echo "[WATCHER_QUERY_FAIL] uuid=$u rc=$q_rc out=$q_out" | tee "$O/WATCHER_ERROR.flag"
        terminate_owned_children
        exit 1
      fi
      for pid in $(printf '%s\n' "$q_out" | tr -d ' ' | grep '^[0-9]' || true); do
        if [ ! -d "/proc/$pid" ]; then
          continue
        fi
        cmdline=$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)
        if ! is_owned_stage_b_cmd_and_pid "$pid" "$LAUNCHER_PID" "$O" "$STAGE" "$ST21" "$cmdline"; then
          echo "[INTRUSION_ABORT] Unowned or non-CTS process on $u: pid=$pid cmd=$cmdline" | tee "$O/NON_CTS_GPU_INTRUSION.flag"
          terminate_owned_children
          exit 1
        fi
      done
    done
  done
) &
WATCHER_PID=$!
echo "[WATCHER_STARTED] watcher_pid=$WATCHER_PID launcher_pid=$LAUNCHER_PID target_uuids=$GPU_UUID_CSV"

check_watcher_ok() {
  [ ! -e "$O/NON_CTS_GPU_INTRUSION.flag" ] || fail "Aborted due to non-CTS GPU intrusion ($(cat "$O/NON_CTS_GPU_INTRUSION.flag" 2>/dev/null))"
  [ ! -e "$O/WATCHER_ERROR.flag" ] || fail "Aborted due to GPU watcher query failure ($(cat "$O/WATCHER_ERROR.flag" 2>/dev/null))"
  if [ -z "$WATCHER_PID" ] || ! kill -0 "$WATCHER_PID" 2>/dev/null; then
    fail "GPU watcher process ($WATCHER_PID) is not alive"
  fi
}

# ==============================================================================
# STEP 1: dev600 first 25 items E & Z reproduction check (Stop Point 1 on Server)
# ==============================================================================
check_watcher_ok
if [ ! -e "$O/enc_dev25.pt" ]; then
  echo "[DEV25_E] start on U_PRIMARY ($U_PRIMARY) $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES="$U_PRIMARY" nice -n 10 $PY -B "$STAGE/enc31_latents_exe54r.py" \
    --helper "$ST21/enc_helpers.py" \
    --ids_json "$STAGE/dev25_ids.json" \
    --out "$O/enc_dev25.pt" \
    --scale_s 2.513243087120274 > "$O/enc_dev25.log" 2>&1 &
  PID_E25=$!
  echo "$PID_E25" >> "$O/owned_pids.list"
  wait "$PID_E25"
  rc=$?
  echo "[DEV25_E] rc=$rc $(date '+%F %T') $(grep -h SAVE "$O/enc_dev25.log" | cut -c1-200)"
  check_watcher_ok
  [ $rc -eq 0 ] && [ -s "$O/enc_dev25.pt" ] && [ -s "$O/enc_dev25.pt.meta.json" ] || { tail -n 25 "$O/enc_dev25.log"; fail "enc_dev25 failed"; }
else
  echo "[DEV25_E] reuse existing $O/enc_dev25.pt"
  [ -s "$O/enc_dev25.pt" ] && [ -s "$O/enc_dev25.pt.meta.json" ] || fail "existing enc_dev25.pt or meta missing/empty"
fi

if [ ! -e "$O/zstar_dev25.pt" ]; then
  $PY - "$STAGE/dev25_ids.json" "$O" "$NUM_SHARDS" <<'PYEOF' || fail "dev25 shard setup/check failed"
import json, os, sys
dv_p, out_d, n_sh = sys.argv[1], sys.argv[2], int(sys.argv[3])
ids = [int(x) for x in json.load(open(dv_p, encoding="utf-8"))]
assert len(ids) == 25, f"expected 25 dev25_ids, got {len(ids)}"
for extra in range(n_sh, 8):
    if os.path.exists(f"{out_d}/dev25_shard{extra}.json") or os.path.exists(f"{out_d}/zstar_dev25_s{extra}.pt"):
        raise SystemExit(f"[FATAL] unexpected extra dev25 shard {extra} for num_shards={n_sh}")
for i in range(n_sh):
    sp = f"{out_d}/dev25_shard{i}.json"
    want = ids[i::n_sh]
    if os.path.exists(sp):
        got = [int(x) for x in json.load(open(sp, encoding="utf-8"))]
        if got != want:
            raise SystemExit(f"[FATAL] existing {sp} mismatch against num_shards={n_sh}")
    else:
        with open(sp, "x", encoding="utf-8") as fh:
            json.dump(want, fh)
print(f"[DEV25_SHARDS_{n_sh}GPU]", [len(ids[i::n_sh]) for i in range(n_sh)])
PYEOF

  run_dev25_deq() {
    if [ -s "$O/zstar_dev25_s$1.pt" ]; then
      [ -f "$O/rc_dev25_s$1" ] && [ "$(cat "$O/rc_dev25_s$1")" = "0" ] || return 1
      echo 1 > "$O/reused_dev25_s$1"
      return 0
    fi
    echo 0 > "$O/reused_dev25_s$1"
    CUDA_VISIBLE_DEVICES="$2" nice -n 10 $PY -B "$ST21/g2v13_enc_zstar_run_r3.py" \
      --items "$O/dev25_shard$1.json" \
      --enc "$O/enc_dev25.pt" \
      --helper "$ST21/enc_helpers.py" \
      --out "$O/zstar_dev25_s$1.pt" \
      --chunk 25 >> "$O/zstar_dev25_s$1.log" 2>&1
    echo $? > "$O/rc_dev25_s$1"
  }

  echo "[DEV25_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
  DEV25_PIDS=()
  for ((i=0; i<NUM_SHARDS; i++)); do
    run_dev25_deq "$i" "${TARGET_UUIDS[$i]}" &
    pid_i=$!
    echo "$pid_i" >> "$O/owned_pids.list"
    DEV25_PIDS+=("$pid_i")
  done
  wait "${DEV25_PIDS[@]}"

  check_watcher_ok
  for ((i=0; i<NUM_SHARDS; i++)); do
    [ -f "$O/rc_dev25_s$i" ] || fail "Missing rc_dev25_s$i"
    r=$(cat "$O/rc_dev25_s$i")
    echo "[DEV25_Z s$i] rc=$r $(grep -h SAVE "$O/zstar_dev25_s$i.log" | tail -n 1 | cut -c1-200)"
    [ "$r" -eq 0 ] && [ -s "$O/zstar_dev25_s$i.pt" ] || { tail -n 20 "$O/zstar_dev25_s$i.log"; fail "zstar_dev25 shard $i failed"; }
  done

  $PY - "$STAGE/dev25_ids.json" "$O" "$NUM_SHARDS" <<'PYEOF'
import json, sys, torch
dv_p, O, n_sh = sys.argv[1], sys.argv[2], int(sys.argv[3])
ids = [int(x) for x in json.load(open(dv_p, encoding="utf-8"))]
raw = {}
for i in range(n_sh):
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

check_watcher_ok
if [ ! -e "$O/dev25_repro_server.json" ]; then
  $PY -B "$STAGE/compare_dev25_server.py" \
    --dev25_ids "$STAGE/dev25_ids.json" \
    --enc_new "$O/enc_dev25.pt" \
    --enc_ref "$ENC_REF" \
    --zstar_new "$O/zstar_dev25.pt" \
    --zstar_ref "$ZSTAR_REF" \
    --out_json "$O/dev25_repro_server.json" > "$O/compare_dev25_server.log" 2>&1
  rc_cmp=$?
  cat "$O/compare_dev25_server.log"
  [ $rc_cmp -eq 0 ] && [ -s "$O/dev25_repro_server.json" ] || fail "Stop Point 1 failed on server (rc=$rc_cmp)"
else
  echo "[DEV25_CMP] verifying existing $O/dev25_repro_server.json before reuse (Codex aea50ed sec 3.2 B-RESUME-1)"
  $PY - "$O/dev25_repro_server.json" "$STAGE/dev25_ids.json" "$O/enc_dev25.pt" "$O/enc_dev25.pt.meta.json" "$O/zstar_dev25.pt" "$ENC_REF" "$ENC_REF.meta.json" "$ZSTAR_REF" <<'PYEOF'
import hashlib, json, sys
from pathlib import Path
j_p, ids_p, e_new, e_new_m, z_new, e_ref, e_ref_m, z_ref = [Path(x) for x in sys.argv[1:9]]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
d = json.loads(j_p.read_text(encoding="utf-8"))
ids = [int(x) for x in json.loads(ids_p.read_text(encoding="utf-8"))]
assert len(ids) == 25, "dev25_ids length != 25"
assert d.get("all_criteria_met") is True, "all_criteria_met is not True"
assert d.get("n_items") == 25, "n_items != 25"
assert d.get("e_within_1e3_count") == 25, "e_within_1e3_count != 25"
assert d.get("z_within_1e2_count") == 25, "z_within_1e2_count != 25"
assert d.get("converged_match_count") == 25, "converged_match_count != 25"
assert d.get("token_ids_sha256_match_count") == 25, "token_ids_sha256_match_count != 25"
ih = d.get("input_hashes")
assert isinstance(ih, dict), "input_hashes missing or not a dict"
expected_ih_keys = [
    "dev25_ids_sha256",
    "enc_new_sha256",
    "enc_new_meta_sha256",
    "enc_ref_sha256",
    "enc_ref_meta_sha256",
    "zstar_new_sha256",
    "zstar_ref_sha256",
]
assert list(ih.keys()) == expected_ih_keys, "input_hashes keys/order mismatch"
assert ih.get("dev25_ids_sha256") == sha(ids_p), "dev25_ids_sha256 mismatch"
assert ih.get("enc_new_sha256") == sha(e_new), "enc_new_sha256 mismatch"
assert ih.get("enc_new_meta_sha256") == sha(e_new_m), "enc_new_meta_sha256 mismatch"
assert ih.get("enc_ref_sha256") == sha(e_ref), "enc_ref_sha256 mismatch"
assert ih.get("enc_ref_meta_sha256") == sha(e_ref_m), "enc_ref_meta_sha256 mismatch"
assert ih.get("zstar_new_sha256") == sha(z_new), "zstar_new_sha256 mismatch"
assert ih.get("zstar_ref_sha256") == sha(z_ref), "zstar_ref_sha256 mismatch"
en_meta = json.loads(e_new_m.read_text(encoding="utf-8"))
er_meta = json.loads(e_ref_m.read_text(encoding="utf-8"))
rows = d.get("per_item")
assert isinstance(rows, list) and len(rows) == 25, "per_item length != 25"
for idx_pos, q in enumerate(ids):
    r = rows[idx_pos]
    assert isinstance(r, dict), f"per_item[{idx_pos}] not a dict"
    assert r.get("pos") == idx_pos, f"per_item[{idx_pos}] pos mismatch"
    assert r.get("item_id") == q, f"per_item[{idx_pos}] item_id mismatch"
    assert r.get("key") == f"q{q:04d}", f"per_item[{idx_pos}] key mismatch"
    assert r.get("e_within_1e3") is True and 0.0 <= float(r.get("e_rel_l2", 1.0)) < 1e-3, f"per_item[{idx_pos}] e_rel_l2 invalid"
    assert r.get("z_within_1e2") is True and 0.0 <= float(r.get("z_rel_l2", 1.0)) < 1e-2, f"per_item[{idx_pos}] z_rel_l2 invalid"
    assert r.get("converged_match") is True and bool(r.get("converged_new")) == bool(r.get("converged_ref")), f"per_item[{idx_pos}] converged mismatch"
    assert r.get("token_ids_sha256_match") is True, f"per_item[{idx_pos}] token_ids_sha256_match not True"
    t_new = en_meta.get("per_item", {}).get(str(q), {}).get("token_ids_sha256")
    t_ref = er_meta.get("per_item", {}).get(str(q), {}).get("token_ids_sha256")
    assert isinstance(t_new, str) and len(t_new) == 64, f"enc_new_meta missing token_ids_sha256 for {q}"
    assert t_new == t_ref == r.get("token_ids_sha256_new") == r.get("token_ids_sha256_ref"), f"per_item[{idx_pos}] token hash mismatch against meta"
print("[DEV25_CMP_REUSE_VERIFIED] all_criteria_met=True nested_input_hashes=True per_item_25=True")
PYEOF
  [ $? -eq 0 ] || fail "Existing dev25_repro_server.json failed verification on resume"
  cat "$O/compare_dev25_server.log" 2>/dev/null || true
fi

check_watcher_ok
touch "$O/DEV25_PASS.flag"
echo "=== STEP 1 (DEV25 REPRO) PASSED $(date '+%F %T') ==="

# ==============================================================================
# STEP 2: F (1,200 items) encF.pt and zstarF.pt across NUM_SHARDS GPUs
# ==============================================================================
check_watcher_ok

if [ ! -e "$O/encF.pt" ]; then
  echo "[F_E] start on U_PRIMARY ($U_PRIMARY) $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES="$U_PRIMARY" nice -n 10 $PY -B "$STAGE/enc31_latents_exe54r.py" \
    --helper "$ST21/enc_helpers.py" \
    --ids_json "$STAGE/F_ids.json" \
    --out "$O/encF.pt" \
    --scale_s 2.513243087120274 > "$O/encF.log" 2>&1 &
  PID_EF=$!
  echo "$PID_EF" >> "$O/owned_pids.list"
  wait "$PID_EF"
  rc=$?
  echo "[F_E] rc=$rc $(date '+%F %T') $(grep -h SAVE "$O/encF.log" | cut -c1-200)"
  check_watcher_ok
  [ $rc -eq 0 ] && [ -s "$O/encF.pt" ] && [ -s "$O/encF.pt.meta.json" ] || { tail -n 25 "$O/encF.log"; fail "encF failed"; }
else
  echo "[F_E] reuse existing $O/encF.pt"
  [ -s "$O/encF.pt" ] && [ -s "$O/encF.pt.meta.json" ] || fail "existing encF.pt or meta missing/empty"
fi

$PY - "$STAGE/F_ids.json" "$O" "$NUM_SHARDS" <<'PYEOF' || fail "F shard setup/check failed"
import json, os, sys
f_p, out_d, n_sh = sys.argv[1], sys.argv[2], int(sys.argv[3])
ids = [int(x) for x in json.load(open(f_p, encoding="utf-8"))]
assert len(ids) == 1200, f"expected 1200 F_ids, got {len(ids)}"
for extra in range(n_sh, 8):
    if os.path.exists(f"{out_d}/F_shard{extra}.json") or os.path.exists(f"{out_d}/zstarF_s{extra}.pt"):
        raise SystemExit(f"[FATAL] unexpected extra F shard {extra} for num_shards={n_sh}")
for i in range(n_sh):
    sp = f"{out_d}/F_shard{i}.json"
    want = ids[i::n_sh]
    if os.path.exists(sp):
        got = [int(x) for x in json.load(open(sp, encoding="utf-8"))]
        if got != want:
            raise SystemExit(f"[FATAL] existing {sp} mismatch against num_shards={n_sh}")
    else:
        with open(sp, "x", encoding="utf-8") as fh:
            json.dump(want, fh)
print(f"[F_SHARDS_{n_sh}GPU]", [len(ids[i::n_sh]) for i in range(n_sh)])
PYEOF

run_f_deq() {
  if [ -s "$O/zstarF_s$1.pt" ]; then
    echo "[F_Z s$1] already exists; verifying preserved rc_F_s$1==0 (Codex cbae12a sec 3.2)"
    [ -f "$O/rc_F_s$1" ] && [ "$(cat "$O/rc_F_s$1")" = "0" ] || return 1
    echo 1 > "$O/reused_F_s$1"
    return 0
  fi
  echo 0 > "$O/reused_F_s$1"
  CUDA_VISIBLE_DEVICES="$2" nice -n 10 $PY -B "$ST21/g2v13_enc_zstar_run_r3.py" \
    --items "$O/F_shard$1.json" \
    --enc "$O/encF.pt" \
    --helper "$ST21/enc_helpers.py" \
    --out "$O/zstarF_s$1.pt" \
    --chunk 25 >> "$O/zstarF_s$1.log" 2>&1
  echo $? > "$O/rc_F_s$1"
}

echo "[F_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
F_PIDS=()
for ((i=0; i<NUM_SHARDS; i++)); do
  run_f_deq "$i" "${TARGET_UUIDS[$i]}" &
  pid_i=$!
  echo "$pid_i" >> "$O/owned_pids.list"
  F_PIDS+=("$pid_i")
done
wait "${F_PIDS[@]}"

check_watcher_ok
for ((i=0; i<NUM_SHARDS; i++)); do
  [ -f "$O/rc_F_s$i" ] || fail "Missing rc_F_s$i"
  r=$(cat "$O/rc_F_s$i")
  echo "[F_Z s$i] rc=$r $(grep -h SAVE "$O/zstarF_s$i.log" | tail -n 1 | cut -c1-200)"
  [ "$r" -eq 0 ] && [ -s "$O/zstarF_s$i.pt" ] || { tail -n 20 "$O/zstarF_s$i.log"; fail "zstarF shard $i failed"; }
done

$PY -B "$STAGE/merge_and_manifest_f1200_server_v4.py" \
  --out_dir "$O" \
  --stage_dir "$STAGE" \
  --f_ids "$STAGE/F_ids.json" \
  --enc_f "$O/encF.pt" \
  --zstar_f "$O/zstarF.pt" \
  --num_shards "$NUM_SHARDS" \
  --gpus_used_csv "$GPU_UUID_CSV" > "$O/merge_f1200.log" 2>&1
rc_m=$?
cat "$O/merge_f1200.log"
check_watcher_ok
[ $rc_m -eq 0 ] && [ -s "$O/zstarF.pt" ] && [ -s "$O/stage_b_server_manifest.json" ] || fail "merge_and_manifest_f1200_v4 failed"

sha256sum "$STAGE"/* "$O/enc_dev25.pt" "$O/enc_dev25.pt.meta.json" "$O/zstar_dev25.pt" "$O/dev25_repro_server.json" "$O/encF.pt" "$O/encF.pt.meta.json" "$O/zstarF.pt" "$O/zstarF.pt.meta.json" "$O/stage_b_server_manifest.json" > "$O/SHA256SUMS_out.txt" || fail "sha256sum out"
check_watcher_ok
touch "$O/STAGE_B_DONE.flag"
echo "=== EXE54R STAGE B ALL DONE $(date '+%F %T') ==="
"""


MERGE_V4_PY = """#!/usr/bin/env python3
# -*- coding: utf-8 -*-
\"\"\"merge_and_manifest_f1200_server_v4.py - Merges N shards (1..3 GPUs per CC 122f783 / d6db558)
of zstarF_s{0..N-1}.pt into zstarF.pt, verifies 1,200 keys and finite non-zero (64, 2560) float32 tensors,
verifies encF.pt.meta.json, dev25_repro_server.json, and on resume strictly verifies all SHA, key, order,
and summary fields of existing zstarF.pt.meta.json and stage_b_server_manifest.json (Codex aea50ed sec 3.3 B-RESUME-2).\"\"\"
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import torch

FORBIDDEN_UUIDS = {
    "GPU-71be98b0-6b81-9257-c622-97dc97d46480",  # GPU 0
    "GPU-c81311d8-d210-3857-843e-bb38d24771e1",  # GPU 2
}
ALLOWED_UUIDS = {
    "GPU-9410691f-6857-1642-ec7c-7596970e2f48",  # GPU 1
    "GPU-a9fed959-7113-e747-dac4-a515ac50c160",  # GPU 3
    "GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5",  # GPU 4
    "GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a",  # GPU 5
    "GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c",  # GPU 6
    "GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b",  # GPU 7
}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def verify_existing_zstar_dict(existing_p: Path, expected_dict: dict) -> None:
    ex = torch.load(existing_p, map_location="cpu", weights_only=False)
    if list(ex.keys()) != list(expected_dict.keys()):
        raise ValueError(f"Existing {existing_p} key order/set mismatch against merged shards")
    for k, rec in expected_dict.items():
        ex_rec = ex[k]
        for tk in ("z_star", "z_src"):
            if not torch.equal(ex_rec[tk], rec[tk]):
                raise ValueError(f"Existing {existing_p} tensor mismatch on {k}[{tk}]")
        for fk in ("r_1000", "r_lowest", "k_star"):
            if ex_rec[fk] != rec[fk]:
                raise ValueError(f"Existing {existing_p} scalar mismatch on {k}[{fk}]")


def verify_dict_strict_with_provenance(
    existing: dict,
    expected: dict,
    label: str,
) -> None:
    if not isinstance(existing, dict) or list(existing.keys()) != list(expected.keys()):
        raise ValueError(f"{label} top-level keys or key order mismatch")
    for k, exp_v in expected.items():
        if k == "zstar_f_reused_on_resume":
            if not isinstance(existing.get(k), bool):
                raise ValueError(f"{label}[{k}] not bool")
            continue
        if k == "shard_provenance" and isinstance(exp_v, dict):
            ex_sp = existing.get(k)
            if not isinstance(ex_sp, dict) or list(ex_sp.keys()) != list(exp_v.keys()):
                raise ValueError(f"{label}[shard_provenance] keys or key order mismatch")
            for sk, sv in exp_v.items():
                ex_sv = ex_sp.get(sk)
                if not isinstance(ex_sv, dict) or list(ex_sv.keys()) != list(sv.keys()):
                    raise ValueError(f"{label}[shard_provenance][{sk}] keys or key order mismatch")
                for fk, fv in sv.items():
                    if fk == "reused_on_resume":
                        if not isinstance(ex_sv.get(fk), bool):
                            raise ValueError(f"{label}[shard_provenance][{sk}][{fk}] not bool")
                        continue
                    if ex_sv.get(fk) != fv:
                        raise ValueError(f"{label}[shard_provenance][{sk}][{fk}] value mismatch")
            continue
        if k == "f1200_outputs" and isinstance(exp_v, dict):
            verify_dict_strict_with_provenance(existing.get(k), exp_v, f"{label}[f1200_outputs]")
            continue
        if isinstance(exp_v, dict):
            ex_v = existing.get(k)
            if not isinstance(ex_v, dict) or list(ex_v.keys()) != list(exp_v.keys()) or ex_v != exp_v:
                raise ValueError(f"{label}[{k}] dict keys/order/value mismatch")
        elif existing.get(k) != exp_v:
            raise ValueError(f"{label}[{k}] value mismatch against current merge")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out_dir", type=Path, required=True)
    ap.add_argument("--stage_dir", type=Path, required=True)
    ap.add_argument("--f_ids", type=Path, required=True)
    ap.add_argument("--enc_f", type=Path, required=True)
    ap.add_argument("--zstar_f", type=Path, required=True)
    ap.add_argument("--num_shards", type=int, default=2)
    ap.add_argument(
        "--gpus_used_csv",
        type=str,
        default="GPU-9410691f-6857-1642-ec7c-7596970e2f48,GPU-a9fed959-7113-e747-dac4-a515ac50c160",
    )
    args = ap.parse_args()

    gpus_used = [u.strip() for u in args.gpus_used_csv.split(",") if u.strip()]
    if not (1 <= int(args.num_shards) <= 3) or len(gpus_used) != int(args.num_shards) or len(set(gpus_used)) != len(gpus_used):
        raise ValueError(f"Invalid num_shards={args.num_shards} or gpus_used={gpus_used}")
    for u in gpus_used:
        if u in FORBIDDEN_UUIDS or u not in ALLOWED_UUIDS:
            raise ValueError(f"Forbidden or unrecognized GPU UUID in gpus_used: {u}")

    f_ids = [int(x) for x in json.loads(args.f_ids.read_text(encoding="utf-8"))]
    if len(f_ids) != 1200 or len(set(f_ids)) != 1200:
        raise ValueError(f"Expected 1200 unique F_ids, got {len(f_ids)}")
    want_keys = [f"q{q:04d}" for q in f_ids]
    want_set = set(want_keys)

    enc_f_meta_p = Path(str(args.enc_f) + ".meta.json")
    if not enc_f_meta_p.exists():
        raise FileNotFoundError(enc_f_meta_p)
    enc_f_meta = json.loads(enc_f_meta_p.read_text(encoding="utf-8"))
    if enc_f_meta.get("n_items") != 1200 or [int(x) for x in enc_f_meta.get("per_item", {}).keys()] != f_ids:
        raise ValueError("encF.pt.meta.json n_items or per_item key order mismatch against F_ids.json")

    enc_f = torch.load(args.enc_f, map_location="cpu", weights_only=False)
    if list(enc_f.keys()) != want_keys:
        raise ValueError(f"encF.pt keys/order mismatch against F_ids 1200")
    for k in want_keys:
        entry = enc_f[k]
        for tk in ("z_src", "z_star"):
            t = entry[tk]
            if tuple(t.shape) != (64, 2560) or t.dtype != torch.float32:
                raise ValueError(f"encF {k}[{tk}] invalid shape/dtype")
            if not bool(torch.isfinite(t).all().item()) or int(torch.count_nonzero(t).item()) == 0:
                raise ValueError(f"encF {k}[{tk}] non-finite or all-zero")

    merged_raw = {}
    shard_shas = {}
    shard_provenance = {}
    for i in range(int(args.num_shards)):
        sp = args.out_dir / f"zstarF_s{i}.pt"
        sj = args.out_dir / f"F_shard{i}.json"
        rc_p = args.out_dir / f"rc_F_s{i}"
        reused_p = args.out_dir / f"reused_F_s{i}"
        if not rc_p.exists() or rc_p.read_text(encoding="utf-8").strip() != "0":
            raise ValueError(f"Shard {i} missing or non-zero original exit code in {rc_p}")
        s_ids = [int(x) for x in json.loads(sj.read_text(encoding="utf-8"))]
        if s_ids != f_ids[i :: int(args.num_shards)]:
            raise ValueError(f"Shard {i} F_shard{i}.json IDs/order mismatch for num_shards={args.num_shards}")
        s_want = [f"q{q:04d}" for q in s_ids]
        d = torch.load(sp, map_location="cpu", weights_only=False)
        if list(d.keys()) != s_want:
            raise ValueError(f"Shard {i} keys/order mismatch against F_shard{i}.json")
        if set(d.keys()) & set(merged_raw.keys()):
            raise ValueError(f"Duplicate keys in shard {i}")
        merged_raw.update(d)
        shard_shas[f"zstarF_s{i}.pt"] = sha256_file(sp)
        shard_shas[f"F_shard{i}.json"] = sha256_file(sj)
        shard_provenance[f"shard_{i}"] = {
            "original_rc": int(rc_p.read_text(encoding="utf-8").strip()),
            "reused_on_resume": bool(reused_p.exists() and reused_p.read_text(encoding="utf-8").strip() == "1"),
            "n_items": len(s_ids),
            "pt_sha256": shard_shas[f"zstarF_s{i}.pt"],
            "ids_json_sha256": shard_shas[f"F_shard{i}.json"],
        }

    if set(merged_raw.keys()) != want_set:
        raise ValueError(f"Merged zstarF keys {len(merged_raw)} != 1200")

    merged = {}
    r1000_list = []
    rlow_list = []
    kstar_list = []
    for q in f_ids:
        k = f"q{q:04d}"
        rec = merged_raw[k]
        for tk in ("z_star", "z_src"):
            t = rec[tk]
            if tuple(t.shape) != (64, 2560) or t.dtype != torch.float32:
                raise ValueError(f"zstarF {k}[{tk}] invalid shape/dtype")
            if not bool(torch.isfinite(t).all().item()) or int(torch.count_nonzero(t).item()) == 0:
                raise ValueError(f"zstarF {k}[{tk}] non-finite or all-zero")
        if not torch.equal(rec["z_src"], enc_f[k]["z_src"]):
            raise ValueError(f"zstarF {k} z_src != encF z_src")
        merged[k] = rec
        r1000_list.append(float(rec["r_1000"]))
        rlow_list.append(float(rec["r_lowest"]))
        kstar_list.append(int(rec["k_star"]))

    zstar_reused = False
    if args.zstar_f.exists():
        verify_existing_zstar_dict(args.zstar_f, merged)
        zstar_reused = True
    else:
        with args.zstar_f.open("xb") as fh:
            torch.save(merged, fh)

    r1000_sorted = sorted(r1000_list)
    rlow_sorted = sorted(rlow_list)
    conv_1000 = sum(x < 1e-2 for x in r1000_list)
    conv_low = sum(x < 1e-2 for x in rlow_list)

    zstar_meta = {
        "n_items": len(merged),
        "num_shards": int(args.num_shards),
        "gpus_used_uuids": gpus_used,
        "zstar_f_reused_on_resume": zstar_reused,
        "f_ids_sha256": sha256_file(args.f_ids),
        "encF_sha256": sha256_file(args.enc_f),
        "encF_meta_sha256": sha256_file(enc_f_meta_p),
        "zstarF_sha256": sha256_file(args.zstar_f),
        "shard_sha256": shard_shas,
        "shard_provenance": shard_provenance,
        "r_1000_lt_1e2_count": conv_1000,
        "r_1000_lt_1e2_rate": conv_1000 / len(merged),
        "r_1000_median": r1000_sorted[len(r1000_sorted) // 2],
        "r_1000_max": max(r1000_list),
        "r_lowest_lt_1e2_count": conv_low,
        "r_lowest_lt_1e2_rate": conv_low / len(merged),
        "r_lowest_median": rlow_sorted[len(rlow_sorted) // 2],
        "r_lowest_max": max(rlow_list),
        "torch_version": torch.__version__,
    }
    zstar_meta_p = Path(str(args.zstar_f) + ".meta.json")
    if zstar_meta_p.exists():
        ex_meta = json.loads(zstar_meta_p.read_text(encoding="utf-8"))
        verify_dict_strict_with_provenance(ex_meta, zstar_meta, f"Existing {zstar_meta_p}")
    else:
        with zstar_meta_p.open("x", encoding="utf-8") as fh:
            json.dump(zstar_meta, fh, indent=2)

    dev25_repro_p = args.out_dir / "dev25_repro_server.json"
    dev25_repro = json.loads(dev25_repro_p.read_text(encoding="utf-8"))
    if (
        dev25_repro.get("all_criteria_met") is not True
        or dev25_repro.get("n_items") != 25
        or dev25_repro.get("e_within_1e3_count") != 25
        or dev25_repro.get("z_within_1e2_count") != 25
        or dev25_repro.get("converged_match_count") != 25
        or dev25_repro.get("token_ids_sha256_match_count") != 25
    ):
        raise ValueError("Refusing to write stage_b_server_manifest.json when dev25_repro criteria are not all 25/25 True")

    manifest = {
        "directive_commit": "3e30638",
        "gpu13_decision_commit": "d29e254",
        "gpu13_claim_resolve_commit": "8174d4b",
        "reorder_autostart_commit": "122f783",
        "resume_fix_note_commit": "d6db558",
        "option_a_commit": "3a53787",
        "gpus_used_uuids": gpus_used,
        "out_dir": str(args.out_dir),
        "stage_dir": str(args.stage_dir),
        "dev25_repro_summary": {
            "all_criteria_met": dev25_repro["all_criteria_met"],
            "e_within_1e3_count": dev25_repro["e_within_1e3_count"],
            "e_rel_l2_max": dev25_repro["e_rel_l2_max"],
            "z_within_1e2_count": dev25_repro["z_within_1e2_count"],
            "z_rel_l2_max": dev25_repro["z_rel_l2_max"],
            "converged_match_count": dev25_repro["converged_match_count"],
            "token_ids_sha256_match_count": dev25_repro["token_ids_sha256_match_count"],
            "dev25_repro_server_json_sha256": sha256_file(dev25_repro_p),
        },
        "f1200_outputs": zstar_meta,
        "zstarF_meta_sha256": sha256_file(zstar_meta_p),
    }
    man_p = args.out_dir / "stage_b_server_manifest.json"
    if man_p.exists():
        ex_man = json.loads(man_p.read_text(encoding="utf-8"))
        verify_dict_strict_with_provenance(ex_man, manifest, f"Existing {man_p}")
    else:
        with man_p.open("x", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
    print(
        f"[MERGE_F1200_V4_OK] items={len(merged)} shards={args.num_shards} gpus={len(gpus_used)} "
        f"zstarF_sha={zstar_meta['zstarF_sha256']} conv_r1000={conv_1000}/1200 median={zstar_meta['r_1000_median']:.3e}",
        flush=True,
    )


if __name__ == "__main__":
    main()
"""


def write_lf(path: Path, text: str) -> None:
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Write Stage B v5 auto launcher and merge v4
    launcher_v5_p = OUT_DIR / "exe54r_stage_b_server_v5_auto.sh"
    merge_v4_p = OUT_DIR / "merge_and_manifest_f1200_server_v4.py"
    write_lf(launcher_v5_p, LAUNCHER_V5_AUTO_SH)
    write_lf(merge_v4_p, MERGE_V4_PY)

    # 2. Generate exact unified diffs against v4 launcher and v3 merge
    launcher_v4_p = STATUS7_DIR / "exe54r_stage_b_server_v4_gpu13.sh"
    merge_v3_p = STATUS7_DIR / "merge_and_manifest_f1200_server_v3.py"

    diff_launcher = "".join(
        difflib.unified_diff(
            launcher_v4_p.read_text(encoding="utf-8").splitlines(True),
            launcher_v5_p.read_text(encoding="utf-8").splitlines(True),
            fromfile="exe54r_stage_b_server_v4_gpu13.sh",
            tofile="exe54r_stage_b_server_v5_auto.sh",
        )
    )
    diff_launcher_p = OUT_DIR / "v4_gpu13_to_v5_auto.diff"
    write_lf(diff_launcher_p, diff_launcher)

    diff_merge = "".join(
        difflib.unified_diff(
            merge_v3_p.read_text(encoding="utf-8").splitlines(True),
            merge_v4_p.read_text(encoding="utf-8").splitlines(True),
            fromfile="merge_and_manifest_f1200_server_v3.py",
            tofile="merge_and_manifest_f1200_server_v4.py",
        )
    )
    diff_merge_p = OUT_DIR / "merge_v3_to_v4.diff"
    write_lf(diff_merge_p, diff_merge)

    # 3. Build SHA256SUMS_stage_b_v5_auto.txt
    stage_entries = [
        (sha256_file(STATUS5_STAGE / "F_ids.json"), "F_ids.json"),
        (sha256_file(STATUS5_STAGE / "dev25_ids.json"), "dev25_ids.json"),
        (sha256_file(STATUS5_STAGE / "enc31_latents_exe54r.py"), "enc31_latents_exe54r.py"),
        (sha256_file(STATUS5_STAGE / "compare_dev25_server.py"), "compare_dev25_server.py"),
        (sha256_file(merge_v4_p), "merge_and_manifest_f1200_server_v4.py"),
        (sha256_file(launcher_v5_p), "exe54r_stage_b_server_v5_auto.sh"),
    ]
    sums_txt = "".join(f"{h}  {name}\n" for h, name in stage_entries)
    sums_p = OUT_DIR / "SHA256SUMS_stage_b_v5_auto.txt"
    write_lf(sums_p, sums_txt)

    # 4. Copy Runner v4 + diff + Grader + diff from STATUS8_DIR so CC/Codex have them in STATUS-7B immediately
    for fname in [
        "step3_rgate_gradckpt_eval_memfix_exe54r_v4.py",
        "exe54r_v3_to_exe54r_v4.diff",
        "codex_grade_local_exe54r.py",
        "codex_grade_local_to_exe54r.diff",
        "v4_cpu_preflight_row6_R_P_const_seed2047_f1200.json",
        "v4_cpu_preflight_row6_R_P_const_seed2049_f1200.json",
        "v4_cpu_preflight_row6_R_P_const_seed2050_f1200.json",
        "v4_cpu_preflight_row1_pure_seed2047_f1200.json",
    ]:
        shutil.copyfile(STATUS8_DIR / fname, OUT_DIR / fname)

    # 5. Run CPU self-tests on Stage B v5 (B-RESUME-1, B-RESUME-2, B-WATCH-1, sec 3.6, sharding)
    shell_txt = launcher_v5_p.read_text(encoding="utf-8")
    heredoc = shell_txt.split('"$ZSTAR_REF" <<\'PYEOF\'\n')[1].split("\nPYEOF")[0]
    assert "torch" not in heredoc and "subprocess" not in heredoc

    b_resume_1_cases = []
    with tempfile.TemporaryDirectory(prefix="cts_b_resume_1_") as td:
        p = Path(td)
        ids_list = list(range(100, 125))
        ids_p = p / "dev25_ids.json"
        ids_p.write_text(json.dumps(ids_list), encoding="utf-8")
        e_new = p / "enc_dev25.pt"
        e_new_m = p / "enc_dev25.pt.meta.json"
        z_new = p / "zstar_dev25.pt"
        e_ref = p / "enc31.pt"
        e_ref_m = p / "enc31.pt.meta.json"
        z_ref = p / "zstar31.pt"
        for i, fp in enumerate([e_new, z_new, e_ref, z_ref]):
            fp.write_bytes(f"marker-bytes-{i}".encode("utf-8"))

        meta_per_item = {
            str(q): {"token_ids_sha256": hashlib.sha256(f"tok-{q}".encode("utf-8")).hexdigest()}
            for q in ids_list
        }
        e_new_m.write_text(json.dumps({"n_items": 25, "per_item": meta_per_item}), encoding="utf-8")
        e_ref_m.write_text(json.dumps({"n_items": 25, "per_item": meta_per_item}), encoding="utf-8")

        valid_ih = {
            "dev25_ids_sha256": sha256_file(ids_p),
            "enc_new_sha256": sha256_file(e_new),
            "enc_new_meta_sha256": sha256_file(e_new_m),
            "enc_ref_sha256": sha256_file(e_ref),
            "enc_ref_meta_sha256": sha256_file(e_ref_m),
            "zstar_new_sha256": sha256_file(z_new),
            "zstar_ref_sha256": sha256_file(z_ref),
        }
        valid_rows = [
            {
                "pos": idx_pos,
                "item_id": q,
                "key": f"q{q:04d}",
                "token_ids_sha256_new": meta_per_item[str(q)]["token_ids_sha256"],
                "token_ids_sha256_ref": meta_per_item[str(q)]["token_ids_sha256"],
                "token_ids_sha256_match": True,
                "e_rel_l2": 1e-5,
                "e_within_1e3": True,
                "z_rel_l2": 1e-4,
                "z_within_1e2": True,
                "converged_new": True,
                "converged_ref": True,
                "converged_match": True,
            }
            for idx_pos, q in enumerate(ids_list)
        ]
        valid_base = {
            "n_items": 25,
            "all_criteria_met": True,
            "e_within_1e3_count": 25,
            "z_within_1e2_count": 25,
            "converged_match_count": 25,
            "token_ids_sha256_match_count": 25,
            "input_hashes": valid_ih,
            "per_item": valid_rows,
        }

        # Build test variants
        wrong_order_rows = copy.deepcopy(valid_rows)
        wrong_order_rows[0], wrong_order_rows[1] = wrong_order_rows[1], wrong_order_rows[0]

        wrong_tok_rows = copy.deepcopy(valid_rows)
        wrong_tok_rows[0]["token_ids_sha256_new"] = "0" * 64

        wrong_e_rows = copy.deepcopy(valid_rows)
        wrong_e_rows[0]["e_rel_l2"] = 0.05

        reordered_ih = {k: valid_ih[k] for k in reversed(list(valid_ih.keys()))}

        variants = [
            ("valid_producer_nested_schema", valid_base, None),
            ("false_all_criteria_met", dict(valid_base, all_criteria_met=False), "all_criteria_met is not True"),
            ("incomplete_n_items_24", dict(valid_base, n_items=24), "n_items != 25"),
            ("missing_input_hashes", {k: v for k, v in valid_base.items() if k != "input_hashes"}, "input_hashes missing or not a dict"),
            ("reordered_input_hashes_keys", dict(valid_base, input_hashes=reordered_ih), "input_hashes keys/order mismatch"),
            ("stale_dev25_ids_sha", dict(valid_base, input_hashes=dict(valid_ih, dev25_ids_sha256="stale")), "dev25_ids_sha256 mismatch"),
            ("stale_enc_new_sha", dict(valid_base, input_hashes=dict(valid_ih, enc_new_sha256="stale")), "enc_new_sha256 mismatch"),
            ("stale_enc_new_meta_sha", dict(valid_base, input_hashes=dict(valid_ih, enc_new_meta_sha256="stale")), "enc_new_meta_sha256 mismatch"),
            ("stale_enc_ref_meta_sha", dict(valid_base, input_hashes=dict(valid_ih, enc_ref_meta_sha256="stale")), "enc_ref_meta_sha256 mismatch"),
            ("empty_per_item", dict(valid_base, per_item=[]), "per_item length != 25"),
            ("wrong_per_item_order", dict(valid_base, per_item=wrong_order_rows), "per_item[0] pos mismatch"),
            ("wrong_per_item_token_sha", dict(valid_base, per_item=wrong_tok_rows), "per_item[0] token hash mismatch against meta"),
            ("wrong_per_item_e_rel_l2", dict(valid_base, per_item=wrong_e_rows), "per_item[0] e_rel_l2 invalid"),
        ]

        for name, payload, expected_err in variants:
            jp = p / "case.json"
            jp.write_text(json.dumps(payload), encoding="utf-8")
            prev_argv = sys.argv
            try:
                sys.argv = [
                    "b_resume_1_test",
                    str(jp),
                    str(ids_p),
                    str(e_new),
                    str(e_new_m),
                    str(z_new),
                    str(e_ref),
                    str(e_ref_m),
                    str(z_ref),
                ]
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        exec(compile(heredoc, "<b_resume_1_heredoc>", "exec"), {})
                    err = None
                except AssertionError as e:
                    err = str(e)
            finally:
                sys.argv = prev_argv
            assert err == expected_err, f"B-RESUME-1 case {name}: got {err!r}, expected {expected_err!r}"
            b_resume_1_cases.append({"case": name, "accepted": err is None, "error": err})

    # Test B-RESUME-2 using AST extraction from merge_and_manifest_f1200_server_v4.py
    merge_tree = ast.parse(merge_v4_p.read_text(encoding="utf-8"))
    verify_fn_node = next(
        n for n in merge_tree.body if isinstance(n, ast.FunctionDef) and n.name == "verify_dict_strict_with_provenance"
    )
    ns_merge: dict = {}
    exec(compile(ast.Module(body=[verify_fn_node], type_ignores=[]), "<verify_fn>", "exec"), ns_merge)
    verify_dict_fn = ns_merge["verify_dict_strict_with_provenance"]

    base_meta = {
        "n_items": 1200,
        "num_shards": 2,
        "gpus_used_uuids": [
            "GPU-9410691f-6857-1642-ec7c-7596970e2f48",
            "GPU-a9fed959-7113-e747-dac4-a515ac50c160",
        ],
        "zstar_f_reused_on_resume": True,
        "f_ids_sha256": "sha_f",
        "encF_sha256": "sha_encf",
        "encF_meta_sha256": "sha_encf_meta",
        "zstarF_sha256": "sha_zstarf",
        "shard_sha256": {
            "zstarF_s0.pt": "sha_s0",
            "F_shard0.json": "sha_j0",
            "zstarF_s1.pt": "sha_s1",
            "F_shard1.json": "sha_j1",
        },
        "shard_provenance": {
            "shard_0": {
                "original_rc": 0,
                "reused_on_resume": True,
                "n_items": 600,
                "pt_sha256": "sha_s0",
                "ids_json_sha256": "sha_j0",
            },
            "shard_1": {
                "original_rc": 0,
                "reused_on_resume": True,
                "n_items": 600,
                "pt_sha256": "sha_s1",
                "ids_json_sha256": "sha_j1",
            },
        },
        "r_1000_lt_1e2_count": 1150,
        "r_1000_lt_1e2_rate": 1150 / 1200,
        "r_1000_median": 0.002,
        "r_1000_max": 0.05,
        "r_lowest_lt_1e2_count": 1180,
        "r_lowest_lt_1e2_rate": 1180 / 1200,
        "r_lowest_median": 0.001,
        "r_lowest_max": 0.02,
        "torch_version": "2.6.0",
    }

    b_resume_2_cases = []
    # Valid resume where original had reused_on_resume=False
    orig_meta = copy.deepcopy(base_meta)
    orig_meta["zstar_f_reused_on_resume"] = False
    orig_meta["shard_provenance"]["shard_0"]["reused_on_resume"] = False
    orig_meta["shard_provenance"]["shard_1"]["reused_on_resume"] = False

    reordered_meta = {k: orig_meta[k] for k in reversed(list(orig_meta.keys()))}
    stale_encf_meta = copy.deepcopy(orig_meta)
    stale_encf_meta["encF_meta_sha256"] = "stale"
    stale_rlow_meta = copy.deepcopy(orig_meta)
    stale_rlow_meta["r_lowest_max"] = 999.0
    stale_shard_pt = copy.deepcopy(orig_meta)
    stale_shard_pt["shard_provenance"]["shard_0"]["pt_sha256"] = "stale"
    reordered_shard_sha = copy.deepcopy(orig_meta)
    reordered_shard_sha["shard_sha256"] = {
        k: orig_meta["shard_sha256"][k] for k in reversed(list(orig_meta["shard_sha256"].keys()))
    }

    for cname, cand, should_accept in [
        ("meta_valid_orig_to_resume", orig_meta, True),
        ("meta_reordered_keys", reordered_meta, False),
        ("meta_stale_encF_meta_sha256", stale_encf_meta, False),
        ("meta_stale_r_lowest_max", stale_rlow_meta, False),
        ("meta_stale_shard_provenance_pt_sha", stale_shard_pt, False),
        ("meta_reordered_shard_sha_keys", reordered_shard_sha, False),
    ]:
        try:
            verify_dict_fn(cand, base_meta, "zstar_meta")
            accepted = True
            err = None
        except ValueError as e:
            accepted = False
            err = str(e)
        assert accepted == should_accept, f"B-RESUME-2 {cname}: accepted={accepted}, expected={should_accept}"
        b_resume_2_cases.append({"case": cname, "accepted": accepted, "error": err})

    base_man = {
        "directive_commit": "3e30638",
        "gpu13_decision_commit": "d29e254",
        "gpu13_claim_resolve_commit": "8174d4b",
        "reorder_autostart_commit": "122f783",
        "resume_fix_note_commit": "d6db558",
        "option_a_commit": "3a53787",
        "gpus_used_uuids": base_meta["gpus_used_uuids"],
        "out_dir": "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v5",
        "stage_dir": "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage",
        "dev25_repro_summary": {
            "all_criteria_met": True,
            "e_within_1e3_count": 25,
            "e_rel_l2_max": 1e-4,
            "z_within_1e2_count": 25,
            "z_rel_l2_max": 1e-3,
            "converged_match_count": 25,
            "token_ids_sha256_match_count": 25,
            "dev25_repro_server_json_sha256": "sha_dev25_json",
        },
        "f1200_outputs": base_meta,
        "zstarF_meta_sha256": "sha_zstar_meta",
    }
    orig_man = copy.deepcopy(base_man)
    orig_man["f1200_outputs"] = orig_meta

    stale_dev25_man = copy.deepcopy(orig_man)
    stale_dev25_man["dev25_repro_summary"]["dev25_repro_server_json_sha256"] = "stale"
    stale_f1200_man = copy.deepcopy(orig_man)
    stale_f1200_man["f1200_outputs"]["encF_meta_sha256"] = "stale"
    reordered_man = {k: orig_man[k] for k in reversed(list(orig_man.keys()))}

    for cname, cand, should_accept in [
        ("manifest_valid_orig_to_resume", orig_man, True),
        ("manifest_stale_dev25_summary_sha", stale_dev25_man, False),
        ("manifest_stale_f1200_encF_meta_sha", stale_f1200_man, False),
        ("manifest_reordered_keys", reordered_man, False),
    ]:
        try:
            verify_dict_fn(cand, base_man, "manifest")
            accepted = True
            err = None
        except ValueError as e:
            accepted = False
            err = str(e)
        assert accepted == should_accept, f"B-RESUME-2 {cname}: accepted={accepted}, expected={should_accept}"
        b_resume_2_cases.append({"case": cname, "accepted": accepted, "error": err})

    # Test B-WATCH-1 semantics (PID ancestry + exact stage/st21 script + --out $O/ matching)
    out_v5 = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v5"
    stage_d = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage"
    st21_d = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21_stage"

    def sim_watcher_accept(has_ancestor: bool, cmdline: str) -> bool:
        if not cmdline or not has_ancestor:
            return False
        pat1 = f"*{stage_d}/enc31_latents_exe54r.py*--out {out_v5}/*"
        pat2 = f"*{st21_d}/g2v13_enc_zstar_run_r3.py*--out {out_v5}/*"
        return fnmatch.fnmatchcase(cmdline, pat1) or fnmatch.fnmatchcase(cmdline, pat2)

    b_watch_1_cases = []
    for cname, has_anc, cmd, expected_ok in [
        (
            "owned_enc31_in_out_v5",
            True,
            f"/home/shoon/system1_5/.venv/bin/python -B {stage_d}/enc31_latents_exe54r.py --out {out_v5}/encF.pt",
            True,
        ),
        (
            "owned_deq_in_out_v5",
            True,
            f"/home/shoon/system1_5/.venv/bin/python -B {st21_d}/g2v13_enc_zstar_run_r3.py --out {out_v5}/zstarF_s0.pt",
            True,
        ),
        (
            "unrelated_system1_5_venv_job",
            False,
            "/home/shoon/system1_5/.venv/bin/python unrelated_job.py",
            False,
        ),
        (
            "other_run_same_script_basename",
            False,
            "python /other/run/g2v13_enc_zstar_run_r3.py --out /other/out.pt",
            False,
        ),
        (
            "unowned_pid_even_with_matching_cmd",
            False,
            f"/home/shoon/system1_5/.venv/bin/python -B {stage_d}/enc31_latents_exe54r.py --out {out_v5}/encF.pt",
            False,
        ),
        (
            "hrm_repro_train",
            False,
            "python /home/shoon/HRM_repro/train.py",
            False,
        ),
    ]:
        got_ok = sim_watcher_accept(has_anc, cmd)
        assert got_ok == expected_ok, f"B-WATCH-1 {cname}: got {got_ok}, expected {expected_ok}"
        b_watch_1_cases.append({"case": cname, "has_ancestor": has_anc, "cmdline": cmd, "accepted": got_ok})

    # Verify global pkill -f is completely absent from v5 launcher
    assert "pkill -f" not in shell_txt and "pkill -TERM -f" not in shell_txt, "pkill -f still present in v5!"
    # Verify check_watcher_ok is called right before STAGE_B_DONE.flag
    assert "check_watcher_ok\ntouch \"$O/STAGE_B_DONE.flag\"" in shell_txt, "Missing final check_watcher_ok before STAGE_B_DONE.flag"

    selftest_summary = {
        "launcher_v5_sha256": sha256_file(launcher_v5_p),
        "merge_v4_sha256": sha256_file(merge_v4_p),
        "diff_launcher_sha256": sha256_file(diff_launcher_p),
        "diff_merge_sha256": sha256_file(diff_merge_p),
        "stage_sums_sha256": sha256_file(sums_p),
        "runner_v4_sha256": sha256_file(OUT_DIR / "step3_rgate_gradckpt_eval_memfix_exe54r_v4.py"),
        "runner_v4_diff_sha256": sha256_file(OUT_DIR / "exe54r_v3_to_exe54r_v4.diff"),
        "grader_exe54r_sha256": sha256_file(OUT_DIR / "codex_grade_local_exe54r.py"),
        "grader_exe54r_diff_sha256": sha256_file(OUT_DIR / "codex_grade_local_to_exe54r.diff"),
        "b_resume_1_case_count": len(b_resume_1_cases),
        "b_resume_1_accepted_count": sum(1 for c in b_resume_1_cases if c["accepted"]),
        "b_resume_1_rejected_count": sum(1 for c in b_resume_1_cases if not c["accepted"]),
        "b_resume_1_cases": b_resume_1_cases,
        "b_resume_2_case_count": len(b_resume_2_cases),
        "b_resume_2_accepted_count": sum(1 for c in b_resume_2_cases if c["accepted"]),
        "b_resume_2_rejected_count": sum(1 for c in b_resume_2_cases if not c["accepted"]),
        "b_resume_2_cases": b_resume_2_cases,
        "b_watch_1_case_count": len(b_watch_1_cases),
        "b_watch_1_accepted_count": sum(1 for c in b_watch_1_cases if c["accepted"]),
        "b_watch_1_rejected_count": sum(1 for c in b_watch_1_cases if not c["accepted"]),
        "b_watch_1_cases": b_watch_1_cases,
        "no_global_pkill_f": True,
        "final_watcher_check_before_done_flag": True,
        "new_fresh_output_dir": "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v5",
        "old_failed_output_dir_preserved": "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out",
    }
    write_lf(OUT_DIR / "stage_b_v5_cpu_selftest.json", json.dumps(selftest_summary, indent=2, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {
                "status": "OK",
                "launcher_v5_sha256": selftest_summary["launcher_v5_sha256"],
                "merge_v4_sha256": selftest_summary["merge_v4_sha256"],
                "b_resume_1": f"{selftest_summary['b_resume_1_accepted_count']} pass / {selftest_summary['b_resume_1_rejected_count']} reject",
                "b_resume_2": f"{selftest_summary['b_resume_2_accepted_count']} pass / {selftest_summary['b_resume_2_rejected_count']} reject",
                "b_watch_1": f"{selftest_summary['b_watch_1_accepted_count']} pass / {selftest_summary['b_watch_1_rejected_count']} reject",
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
