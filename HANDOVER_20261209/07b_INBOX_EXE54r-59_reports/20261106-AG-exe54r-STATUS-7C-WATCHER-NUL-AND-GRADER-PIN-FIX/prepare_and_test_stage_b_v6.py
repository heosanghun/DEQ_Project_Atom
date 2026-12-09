#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""prepare_and_test_stage_b_v6.py
Builds and tests the STATUS-7C remediation package per CC a1724e38 (NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md)
and Codex 1647dc9 (§3.3, §3.4, §3.5, §3.6):
  1. codex_grade_local_exe54r_v2.py + codex_grade_exe54r_v1_to_v2.diff:
     - Changes ONLY EXPECTED_F_IDS_SHA256 from ce0fc9fe... to 5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21
       (preserving all other checks and locked grader SHA check).
     - Runs CPU self-test with 2 cases: (1) registered F_ids.json passes; (2) wrong-SHA order file is rejected.
  2. exe54r_stage_b_server_v6_auto.sh + v5_auto_to_v6_auto.diff:
     - Uses text escapes only ('\\x00' in Python and tr '\\000' ' ' in bash); verifies 0x00 byte count == 0.
     - Obtains watcher self PID inside the watcher loop via $BASHPID and excludes it.
     - Records actual Python child PIDs in owned_python_pids.list (via exec in subshell + $!) and wrapper PIDs
       in owned_wrapper_pids.list.
     - Sends SIGTERM in order: Python children first -> shell wrappers second, polls up to 30 seconds for exit,
       and only releases ~/GPU_CLAIMS.md if 0 owned children remain (if any remain after 30s, writes
       ORPHAN_OWNED_CHILD.flag, does NOT release claim, and fails).
     - Runs CPU/bash self-tests reading the actual script bytes to verify:
       (a) 0x00 byte count == 0
       (b) /proc/*/environ NUL splitting and CUDA_VISIBLE_DEVICES conflict detection from script bytes
       (c) /proc/*/cmdline tr '\\000' ' ' and owned Python PID + cmdline acceptance / unowned rejection
       (d) Termination order (Python -> wrapper) and 30s wait / orphan claim-release block.
"""
from __future__ import annotations

import ast
import contextlib
import difflib
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

REPO_ROOT = Path(r"D:\AI\CTS_file")
OUT_DIR = Path(__file__).resolve().parent
STATUS1_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
STATUS5_STAGE = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25" / "server_stage"
STATUS7B_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX"
STATUS8_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def write_lf(path: Path, text: str, allow_nul: bool = False) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if not allow_nul and b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    if path.exists():
        assert path.read_bytes() == b, f"Existing file {path} differs from expected bytes"
        return
    path.write_bytes(b)


LAUNCHER_V6_AUTO_SH = r"""#!/usr/bin/env bash
# EXE-261106-54R Stage B Auto-Start Launcher v6 (CC 122f783 / d6db558 / a1724e38 / 8174d4b, Codex aea50ed / 1647dc9 fixes).
# Supports 1 to 3 allowed GPUs (nvidia-smi indices 1,3,4,5,6,7 by UUID; NEVER 0 or 2).
# Fixes per CC a1724e38 sec 2:
# - Zero 0x00 NUL bytes in script; uses text escapes ('\x00' in Python, tr '\000' ' ' in bash).
# - Watcher self PID obtained inside watcher loop via $BASHPID and excluded from termination.
# - Owned Python GPU child PIDs recorded directly in $O/owned_python_pids.list (via subshell $BASHPID before exec)
#   and shell wrapper PIDs recorded in $O/owned_wrapper_pids.list.
# - Termination sends SIGTERM to Python children first -> shell wrappers second, polls up to 30 seconds to confirm
#   termination, and only releases ~/GPU_CLAIMS.md if 0 owned children remain (if any remain, writes
#   $O/ORPHAN_OWNED_CHILD.flag, does NOT release claim, and exits 1).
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
OLD_V5_O=$B_ROOT/exe54r_stage_b_out_v5
O=${3:-$B_ROOT/exe54r_stage_b_out_v6}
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
ORPHAN_REMAINING=0

pid_has_ancestor() {
  local target_pid="$1"
  local anc_pid="$2"
  local proc_root="${3:-/proc}"
  local cur="$target_pid"
  local hops=0
  while [ "$hops" -lt 12 ] && [ -n "$cur" ] && [ "$cur" -gt 1 ] 2>/dev/null; do
    if [ "$cur" = "$anc_pid" ]; then
      return 0
    fi
    cur=$(awk '/^PPid:/ {print $2}' "$proc_root/$cur/status" 2>/dev/null || true)
    hops=$((hops + 1))
  done
  return 1
}

read_proc_cmdline_spaces() {
  local cfile="$1"
  tr '\000' ' ' < "$cfile" 2>/dev/null | sed 's/[[:space:]]*$//' || true
}

pid_in_file() {
  local target_pid="$1"
  local list_file="$2"
  [ -f "$list_file" ] || return 1
  awk -v t="$target_pid" '$1 == t {found=1; exit 0} END {exit (found ? 0 : 1)}' "$list_file" 2>/dev/null
}

is_owned_stage_b_cmd_and_pid() {
  local pid="$1"
  local anc_pid="$2"
  local out_dir="$3"
  local stage_dir="$4"
  local st21_dir="$5"
  local cmdline="$6"
  local proc_root="${7:-/proc}"
  [ -n "$cmdline" ] || return 1
  if ! pid_in_file "$pid" "$out_dir/owned_python_pids.list"; then
    pid_has_ancestor "$pid" "$anc_pid" "$proc_root" || return 1
  fi
  case "$cmdline" in
    *"$stage_dir/enc31_latents_exe54r.py"*"--out $out_dir/"*) return 0 ;;
    *"$st21_dir/g2v13_enc_zstar_run_r3.py"*"--out $out_dir/"*) return 0 ;;
    *) return 1 ;;
  esac
}

terminate_owned_children() {
  local caller_pid="${1:-${BASHPID:-$$}}"
  local proc_root="${2:-/proc}"
  local max_wait_sec="${3:-30}"
  local p
  local s
  local py_targets=()
  local wrap_targets=()
  local all_targets=()
  local seen=" "

  # 1. Collect recorded Python child PIDs first (CC a1724e38 sec 2: Python children -> shell wrappers).
  if [ -f "$O/owned_python_pids.list" ]; then
    for p in $(cat "$O/owned_python_pids.list" 2>/dev/null || true); do
      if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ] && [ "$p" != "$caller_pid" ] && [ "$p" != "$$" ] && [ "$p" != "${BASHPID:-$$}" ]; then
        case "$seen" in
          *" $p "*) ;;
          *) py_targets+=("$p"); all_targets+=("$p"); seen="$seen $p " ;;
        esac
      fi
    done
  fi

  # 2. Collect recorded shell wrapper PIDs and any remaining /proc descendants of LAUNCHER_PID before sending signals.
  if [ -f "$O/owned_wrapper_pids.list" ]; then
    for p in $(cat "$O/owned_wrapper_pids.list" 2>/dev/null || true); do
      if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ] && [ "$p" != "$caller_pid" ] && [ "$p" != "$$" ] && [ "$p" != "${BASHPID:-$$}" ]; then
        case "$seen" in
          *" $p "*) ;;
          *) wrap_targets+=("$p"); all_targets+=("$p"); seen="$seen $p " ;;
        esac
      fi
    done
  fi

  for s in "$proc_root"/[0-9]*/status; do
    [ -f "$s" ] || continue
    p=$(echo "$s" | awk -F'/' '{print $(NF-1)}')
    if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ] && [ "$p" != "$caller_pid" ] && [ "$p" != "$$" ] && [ "$p" != "${BASHPID:-$$}" ]; then
      if pid_has_ancestor "$p" "$LAUNCHER_PID" "$proc_root"; then
        case "$seen" in
          *" $p "*) ;;
          *) wrap_targets+=("$p"); all_targets+=("$p"); seen="$seen $p " ;;
        esac
      fi
    fi
  done

  # 3. Send SIGTERM to Python children FIRST, then shell wrappers SECOND.
  for p in "${py_targets[@]}"; do
    if [ -d "$proc_root/$p" ]; then
      kill -TERM "$p" 2>/dev/null || true
    fi
  done
  for p in "${wrap_targets[@]}"; do
    if [ -d "$proc_root/$p" ]; then
      kill -TERM "$p" 2>/dev/null || true
    fi
  done

  # 4. Poll up to max_wait_sec (30s) to confirm all owned children have terminated.
  local waited=0
  local alive_count=0
  while [ "$waited" -lt "$max_wait_sec" ]; do
    alive_count=0
    for p in "${all_targets[@]}"; do
      if [ -d "$proc_root/$p" ]; then
        alive_count=$((alive_count + 1))
      fi
    done
    if [ "$alive_count" -eq 0 ]; then
      break
    fi
    sleep 1
    waited=$((waited + 1))
  done

  alive_count=0
  local alive_list=()
  for p in "${all_targets[@]}"; do
    if [ -d "$proc_root/$p" ]; then
      alive_count=$((alive_count + 1))
      alive_list+=("$p")
    fi
  done

  echo "[TERMINATE_OWNED] caller=$caller_pid py_count=${#py_targets[@]} wrap_count=${#wrap_targets[@]} waited_s=$waited remaining_alive=$alive_count"
  if [ "$alive_count" -gt 0 ]; then
    ORPHAN_REMAINING=1
    echo "[ORPHAN_OWNED_CHILD] remaining_pids=${alive_list[*]} after ${waited}s" | tee "$O/ORPHAN_OWNED_CHILD.flag"
    return 1
  fi
  return 0
}

cleanup_and_release_claim() {
  local self_pid="${BASHPID:-$$}"
  if [ -n "$WATCHER_PID" ]; then
    kill "$WATCHER_PID" 2>/dev/null || true
  fi
  terminate_owned_children "$self_pid" "/proc" 30
  local term_rc=$?
  if [ "$term_rc" -ne 0 ] || [ "$ORPHAN_REMAINING" -eq 1 ] || [ -e "$O/ORPHAN_OWNED_CHILD.flag" ]; then
    echo "[FATAL] Owned child process remained alive after 30s wait; refusing to release $CLAIMS_FILE (CC a1724e38 sec 2)"
    exit 1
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
echo "=== EXE54R STAGE B V6 AUTO $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) gpus=$GPU_UUID_CSV out=$O ==="

[ "$O" != "$OLD_FAILED_O" ] && [ "$O" != "$OLD_V5_O" ] || fail "Refusing to reuse previous output dir $O (d6db558 sec 3.6)"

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

(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v6_auto.txt) || fail "stage_b_v6_auto SHA mismatch"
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
touch "$O/owned_python_pids.list" "$O/owned_wrapper_pids.list"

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
    $PY - "$u" "$idx" "$LAUNCHER_PID" "/proc" <<'PYEOF' || fail "Another running process references $u or index $idx in CUDA_VISIBLE_DEVICES (CC 122f783 sec 2.1)"
import glob, os, sys
u, idx_str, my_pid, proc_root = sys.argv[1], str(sys.argv[2]).strip(), int(sys.argv[3]), sys.argv[4]
my_anc = {my_pid, os.getpid(), os.getppid()}
nul_sep = "\x00"
for env_p in glob.glob(f"{proc_root}/[0-9]*/environ"):
    try:
        pid = int(env_p.replace("\\", "/").split("/")[-2])
        if pid in my_anc:
            continue
        raw_txt = open(env_p, "rb").read().decode("utf-8", errors="ignore")
    except Exception:
        continue
    for item in raw_txt.split(nul_sep):
        if item.startswith("CUDA_VISIBLE_DEVICES="):
            val = item.split("=", 1)[1]
            tokens = [t.strip() for t in val.split(",") if t.strip()]
            if u in tokens or idx_str in tokens:
                try:
                    cmd = open(f"{proc_root}/{pid}/cmdline", "rb").read().decode("utf-8", errors="ignore").replace(nul_sep, " ").strip()
                except Exception:
                    cmd = "<unreadable>"
                if "exe54r_stage_b_server_v6_auto.sh" in cmd:
                    continue
                print(f"[ENV_CONFLICT] pid={pid} uuid={u} idx={idx_str} cvd={val} cmd={cmd[:120]}")
                sys.exit(1)
print(f"[ENV_CHECK_OK] uuid={u} idx={idx_str} no_other_job_environ=True")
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

# Background watcher covering all TARGET_UUIDS (CC d6db558 / a1724e38 sec 2)
(
  WATCHER_SELF_PID=$BASHPID
  cycle=0
  while true; do
    sleep 30
    cycle=$((cycle + 1))
    echo "[WATCHER_CYCLE] cycle=$cycle watcher_self_pid=$WATCHER_SELF_PID ts=$(date '+%F %T')" >> "$O/watcher_heartbeat.log"
    for u in "${TARGET_UUIDS[@]}"; do
      q_out=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i "$u" 2>&1)
      q_rc=$?
      if [ "$q_rc" -ne 0 ]; then
        echo "[WATCHER_QUERY_FAIL] uuid=$u rc=$q_rc out=$q_out" | tee "$O/WATCHER_ERROR.flag"
        terminate_owned_children "$WATCHER_SELF_PID" "/proc" 30
        exit 1
      fi
      for pid in $(printf '%s\n' "$q_out" | tr -d ' ' | grep '^[0-9]' || true); do
        if [ ! -d "/proc/$pid" ]; then
          continue
        fi
        cmdline=$(read_proc_cmdline_spaces "/proc/$pid/cmdline")
        if ! is_owned_stage_b_cmd_and_pid "$pid" "$LAUNCHER_PID" "$O" "$STAGE" "$ST21" "$cmdline" "/proc"; then
          echo "[INTRUSION_ABORT] Unowned or non-CTS process on $u: pid=$pid cmd=$cmdline" | tee "$O/NON_CTS_GPU_INTRUSION.flag"
          terminate_owned_children "$WATCHER_SELF_PID" "/proc" 30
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
  [ ! -e "$O/ORPHAN_OWNED_CHILD.flag" ] || fail "Aborted due to orphan owned child ($(cat "$O/ORPHAN_OWNED_CHILD.flag" 2>/dev/null))"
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
  (
    echo "$BASHPID" >> "$O/owned_python_pids.list"
    exec env CUDA_VISIBLE_DEVICES="$U_PRIMARY" nice -n 10 "$PY" -B "$STAGE/enc31_latents_exe54r.py" \
      --helper "$ST21/enc_helpers.py" \
      --ids_json "$STAGE/dev25_ids.json" \
      --out "$O/enc_dev25.pt" \
      --scale_s 2.513243087120274
  ) > "$O/enc_dev25.log" 2>&1 &
  PID_E25=$!
  echo "$PID_E25" >> "$O/owned_python_pids.list"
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
    echo "$BASHPID" >> "$O/owned_wrapper_pids.list"
    if [ -s "$O/zstar_dev25_s$1.pt" ]; then
      [ -f "$O/rc_dev25_s$1" ] && [ "$(cat "$O/rc_dev25_s$1")" = "0" ] || return 1
      echo 1 > "$O/reused_dev25_s$1"
      return 0
    fi
    echo 0 > "$O/reused_dev25_s$1"
    (
      echo "$BASHPID" >> "$O/owned_python_pids.list"
      exec env CUDA_VISIBLE_DEVICES="$2" nice -n 10 "$PY" -B "$ST21/g2v13_enc_zstar_run_r3.py" \
        --items "$O/dev25_shard$1.json" \
        --enc "$O/enc_dev25.pt" \
        --helper "$ST21/enc_helpers.py" \
        --out "$O/zstar_dev25_s$1.pt" \
        --chunk 25
    ) >> "$O/zstar_dev25_s$1.log" 2>&1 &
    local py_pid=$!
    echo "$py_pid" >> "$O/owned_python_pids.list"
    wait "$py_pid"
    echo $? > "$O/rc_dev25_s$1"
  }

  echo "[DEV25_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
  DEV25_PIDS=()
  for ((i=0; i<NUM_SHARDS; i++)); do
    run_dev25_deq "$i" "${TARGET_UUIDS[$i]}" &
    pid_i=$!
    echo "$pid_i" >> "$O/owned_wrapper_pids.list"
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
  (
    echo "$BASHPID" >> "$O/owned_python_pids.list"
    exec env CUDA_VISIBLE_DEVICES="$U_PRIMARY" nice -n 10 "$PY" -B "$STAGE/enc31_latents_exe54r.py" \
      --helper "$ST21/enc_helpers.py" \
      --ids_json "$STAGE/F_ids.json" \
      --out "$O/encF.pt" \
      --scale_s 2.513243087120274
  ) > "$O/encF.log" 2>&1 &
  PID_EF=$!
  echo "$PID_EF" >> "$O/owned_python_pids.list"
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
  echo "$BASHPID" >> "$O/owned_wrapper_pids.list"
  if [ -s "$O/zstarF_s$1.pt" ]; then
    echo "[F_Z s$1] already exists; verifying preserved rc_F_s$1==0 (Codex cbae12a sec 3.2)"
    [ -f "$O/rc_F_s$1" ] && [ "$(cat "$O/rc_F_s$1")" = "0" ] || return 1
    echo 1 > "$O/reused_F_s$1"
    return 0
  fi
  echo 0 > "$O/reused_F_s$1"
  (
    echo "$BASHPID" >> "$O/owned_python_pids.list"
    exec env CUDA_VISIBLE_DEVICES="$2" nice -n 10 "$PY" -B "$ST21/g2v13_enc_zstar_run_r3.py" \
      --items "$O/F_shard$1.json" \
      --enc "$O/encF.pt" \
      --helper "$ST21/enc_helpers.py" \
      --out "$O/zstarF_s$1.pt" \
      --chunk 25
  ) >> "$O/zstarF_s$1.log" 2>&1 &
  local py_pid=$!
  echo "$py_pid" >> "$O/owned_python_pids.list"
  wait "$py_pid"
  echo $? > "$O/rc_F_s$1"
}

echo "[F_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
F_PIDS=()
for ((i=0; i<NUM_SHARDS; i++)); do
  run_f_deq "$i" "${TARGET_UUIDS[$i]}" &
  pid_i=$!
  echo "$pid_i" >> "$O/owned_wrapper_pids.list"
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


GRADER_V2_PY = r'''#!/usr/bin/env python3
"""codex_grade_local_exe54r_v2.py - per-item strict/lenient/boxed flags with the LOCKED grader (s5_eval_grader_v2.py, SHA 90cc93e4...).
Copy of handoff/codex/scripts/codex_grade_local.py adapted ONLY for EXE-261106-54R F_ids.json (1,200 items from data/stage2/math_train_prompts_5000.jsonl).
Verifies s5_eval_grader_v2.py SHA256 (90cc93e4...), math_train_prompts_5000.jsonl SHA256 (f2cf899a...), and F_ids.json SHA256 (5ef0cb9f...).
Loads gold solutions ONLY for the 1,200 authorized item IDs in F_ids.json.
Usage: python codex_grade_local_exe54r_v2.py <spec.json> <out.json>   spec = {label: [gen_jsonl_path, order_json_path]}
"""
import json, os, sys, hashlib

CTS_ROOT = r"D:\AI\cts"
HANDOFF_SCRIPTS = os.path.join(CTS_ROOT, "handoff", "codex", "scripts")
sys.path.insert(0, HANDOFF_SCRIPTS)

EXPECTED_GRADER_SHA256 = "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13"
EXPECTED_PROMPTS_5000_SHA256 = "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df"
EXPECTED_F_IDS_SHA256 = "5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21"


def _sha256_path(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _windows_timeout_shim():
    if os.name == "posix":
        return "posix: math-verify signal.alarm timeout kept (same as server)"
    import math_verify.grader as _g, math_verify.parser as _p
    def _no_timeout(timeout_seconds=None, **_kw):
        return lambda f: f
    _g.timeout = _no_timeout; _p.timeout = _no_timeout
    return "windows: math-verify per-call multiprocessing timeout replaced by no-op (equivalence logic unchanged)"


def main():
    print("[LOCAL-SHIM]", _windows_timeout_shim(), flush=True)
    from s7_eval_score_p6_v36 import verify_grader, load_gen_jsonl
    grade = verify_grader()
    grader_path = os.path.join(HANDOFF_SCRIPTS, "s5_eval_grader_v2.py")
    if _sha256_path(grader_path) != EXPECTED_GRADER_SHA256:
        raise ValueError(f"Grader SHA mismatch: {_sha256_path(grader_path)}")

    prompts_path = os.path.join(CTS_ROOT, "data", "stage2", "math_train_prompts_5000.jsonl")
    prompts_sha = _sha256_path(prompts_path)
    if prompts_sha != EXPECTED_PROMPTS_5000_SHA256:
        raise ValueError(f"math_train_prompts_5000.jsonl SHA mismatch: {prompts_sha} != {EXPECTED_PROMPTS_5000_SHA256}")

    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    authorized_ids = set()
    spec_orders = {}
    for label, (path, order) in spec.items():
        order_sha = _sha256_path(order)
        if order_sha != EXPECTED_F_IDS_SHA256:
            raise ValueError(f"Order file SHA256 mismatch for {label}: {order_sha} != {EXPECTED_F_IDS_SHA256}")
        o = json.load(open(order, encoding="utf-8"))
        ids = [int(x) for x in (o["indices"] if isinstance(o, dict) else o)]
        if len(ids) != 1200 or len(set(ids)) != 1200:
            raise ValueError(f"Expected 1200 unique F IDs for {label}, got {len(ids)}")
        spec_orders[label] = (path, ids)
        authorized_ids.update(ids)

    ds = {}
    with open(prompts_path, encoding="utf-8") as f:
        for idx, l in enumerate(f):
            if not l.strip():
                continue
            if idx in authorized_ids:
                r = json.loads(l)
                rec_id = int(r.get("id", idx))
                if rec_id != idx:
                    raise ValueError(f"Line index {idx} != record id {rec_id}")
                ds[idx] = r

    if len(ds) != len(authorized_ids):
        raise ValueError(f"Loaded {len(ds)} gold records != {len(authorized_ids)} authorized F IDs")

    out = {}
    for label, (path, ids) in spec_orders.items():
        g = load_gen_jsonl(path)
        res = {}
        for q in ids:
            if q not in g:
                raise KeyError(f"Missing item {q} in generation file {path}")
            s, l, b, _ = grade(g[q].get("generation", ""), ds[q]["solution"])
            res[q] = [int(bool(s)), int(bool(l)), int(bool(b))]
        out[label] = res
        print(
            f"[S0] {label}: n {len(res)} strict {sum(v[0] for v in res.values())} "
            f"lenient {sum(v[1] for v in res.values())} boxed {sum(v[2] for v in res.values())}",
            flush=True,
        )
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as fo:
        json.dump(out, fo)
    print("[S0-DONE]", sys.argv[2], flush=True)


if __name__ == "__main__":
    main()
'''


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Write v6 launcher and v2 grader (allow_nul=False enforces 0 NUL bytes in both!)
    launcher_v6_p = OUT_DIR / "exe54r_stage_b_server_v6_auto.sh"
    grader_v2_p = OUT_DIR / "codex_grade_local_exe54r_v2.py"
    write_lf(launcher_v6_p, LAUNCHER_V6_AUTO_SH, allow_nul=False)
    write_lf(grader_v2_p, GRADER_V2_PY, allow_nul=False)

    # Also copy grader_v2 to STATUS8_DIR so it is ready right next to Seed 2047 outputs
    status8_grader_v2_p = STATUS8_DIR / "codex_grade_local_exe54r_v2.py"
    if not status8_grader_v2_p.exists():
        shutil.copyfile(grader_v2_p, status8_grader_v2_p)
    else:
        assert status8_grader_v2_p.read_bytes() == grader_v2_p.read_bytes()

    # 2. Generate exact unified diffs against v5 launcher (which had 3 NUL bytes in removed lines) and v1 grader
    launcher_v5_p = STATUS7B_DIR / "exe54r_stage_b_server_v5_auto.sh"
    grader_v1_p = STATUS7B_DIR / "codex_grade_local_exe54r.py"

    diff_launcher = "".join(
        difflib.unified_diff(
            launcher_v5_p.read_text(encoding="utf-8").splitlines(True),
            launcher_v6_p.read_text(encoding="utf-8").splitlines(True),
            fromfile="exe54r_stage_b_server_v5_auto.sh",
            tofile="exe54r_stage_b_server_v6_auto.sh",
        )
    )
    diff_launcher_p = OUT_DIR / "v5_auto_to_v6_auto.diff"
    # diff_launcher contains the 3 removed '-' lines from v5_auto.sh, so allow_nul=True for the diff file only
    write_lf(diff_launcher_p, diff_launcher, allow_nul=True)

    diff_grader = "".join(
        difflib.unified_diff(
            grader_v1_p.read_text(encoding="utf-8").splitlines(True),
            grader_v2_p.read_text(encoding="utf-8").splitlines(True),
            fromfile="codex_grade_local_exe54r.py",
            tofile="codex_grade_local_exe54r_v2.py",
        )
    )
    diff_grader_p = OUT_DIR / "codex_grade_exe54r_v1_to_v2.diff"
    write_lf(diff_grader_p, diff_grader, allow_nul=False)

    # 3. Build SHA256SUMS_stage_b_v6_auto.txt
    merge_v4_p = STATUS7B_DIR / "merge_and_manifest_f1200_server_v4.py"
    stage_entries = [
        (sha256_file(STATUS5_STAGE / "F_ids.json"), "F_ids.json"),
        (sha256_file(STATUS5_STAGE / "dev25_ids.json"), "dev25_ids.json"),
        (sha256_file(STATUS5_STAGE / "enc31_latents_exe54r.py"), "enc31_latents_exe54r.py"),
        (sha256_file(STATUS5_STAGE / "compare_dev25_server.py"), "compare_dev25_server.py"),
        (sha256_file(merge_v4_p), "merge_and_manifest_f1200_server_v4.py"),
        (sha256_file(launcher_v6_p), "exe54r_stage_b_server_v6_auto.sh"),
    ]
    sums_txt = "".join(f"{h}  {name}\n" for h, name in stage_entries)
    sums_p = OUT_DIR / "SHA256SUMS_stage_b_v6_auto.txt"
    write_lf(sums_p, sums_txt, allow_nul=False)

    # 4. Self-test A (CC a1724e38 sec 1): Grader v2 order SHA check (pass registered F_ids.json, reject wrong SHA)
    f_ids_p = STATUS1_DIR / "F_ids.json"
    actual_f_ids_sha = sha256_file(f_ids_p)
    g2_tree = ast.parse(grader_v2_p.read_text(encoding="utf-8"))
    g2_main = next(n for n in g2_tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    # Extract the exact order-checking loop (lines 50-62) from codex_grade_local_exe54r_v2.py
    order_for_node = next(n for n in g2_main.body if isinstance(n, ast.For))
    order_check_code = compile(ast.Module(body=[order_for_node], type_ignores=[]), "<grader_v2_order_loop>", "exec")
    g2_ns_base = {
        "json": json,
        "_sha256_path": lambda p: sha256_file(Path(p)),
        "EXPECTED_F_IDS_SHA256": "5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21",
    }

    grader_pin_cases = []
    with tempfile.TemporaryDirectory(prefix="cts_grader_v2_pin_") as td:
        wrong_order_p = Path(td) / "wrong_order.json"
        wrong_order_p.write_text(json.dumps(list(range(1200))), encoding="utf-8")
        for cname, order_file, exp_accept in [
            ("registered_F_ids_json_5ef0cb9f", f_ids_p, True),
            ("wrong_sha_order_file", wrong_order_p, False),
        ]:
            ns_run = dict(g2_ns_base, spec={"test_row": ["dummy_gen.jsonl", str(order_file)]}, authorized_ids=set(), spec_orders={})
            try:
                exec(order_check_code, ns_run)
                accepted = True
                err = None
                loaded_count = len(ns_run["authorized_ids"])
            except ValueError as e:
                accepted = False
                err = str(e)
                loaded_count = 0
            assert accepted == exp_accept, f"Grader pin case {cname}: accepted={accepted}, expected={exp_accept}"
            grader_pin_cases.append(
                {
                    "case": cname,
                    "order_sha256": sha256_file(order_file),
                    "accepted": accepted,
                    "authorized_ids_count": loaded_count,
                    "error": err,
                }
            )

    # 5. Self-test B (CC a1724e38 sec 2): Read actual script bytes of exe54r_stage_b_server_v6_auto.sh
    v6_bytes = launcher_v6_p.read_bytes()
    nul_count = v6_bytes.count(b"\x00")
    assert nul_count == 0, f"Found {nul_count} 0x00 NUL bytes in {launcher_v6_p}"
    tr_octal_count = v6_bytes.count(b"tr '\\000' ' ' < \"$cfile\"")
    py_hex_escape_count = v6_bytes.count(b'nul_sep = "\\x00"')
    assert tr_octal_count == 1 and py_hex_escape_count == 1, f"tr_octal_count={tr_octal_count}, py_hex_escape_count={py_hex_escape_count}"

    v6_txt = v6_bytes.decode("utf-8")

    # 5a. Execute the exact /proc/*/environ Python snippet extracted from v6 script bytes on simulated NUL-delimited environ files
    env_py_code = "import glob, os, sys\n" + v6_txt.split("import glob, os, sys\n", 1)[1].split("\nPYEOF", 1)[0]
    environ_cases = []
    with tempfile.TemporaryDirectory(prefix="cts_v6_env_bytes_") as td:
        p = Path(td)
        proc_d = p / "proc"
        # PID 300: unrelated job using GPU 4 by UUID
        # PID 301: unrelated job using GPU 5 by integer index "5"
        # PID 302: our own launcher PID (excluded by my_anc)
        for pid, env_items, cmd_items in [
            (300, ["PATH=/usr/bin", "CUDA_VISIBLE_DEVICES=GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5"], ["python", "hrm.py"]),
            (301, ["PATH=/usr/bin", "CUDA_VISIBLE_DEVICES=4,5"], ["python", "other.py"]),
            (302, ["CUDA_VISIBLE_DEVICES=GPU-9410691f-6857-1642-ec7c-7596970e2f48"], ["bash", "launcher"]),
        ]:
            pd = proc_d / str(pid)
            pd.mkdir(parents=True, exist_ok=True)
            (pd / "environ").write_bytes(b"\x00".join(x.encode("utf-8") for x in env_items) + b"\x00")
            (pd / "cmdline").write_bytes(b"\x00".join(x.encode("utf-8") for x in cmd_items) + b"\x00")

        for cname, u_arg, idx_arg, my_pid_arg, exp_rc in [
            ("idle_gpu1_no_conflict", "GPU-9410691f-6857-1642-ec7c-7596970e2f48", "1", "302", 0),
            ("busy_gpu4_uuid_conflict", "GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5", "4", "302", 1),
            ("busy_gpu5_int_index_conflict", "GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a", "5", "302", 1),
        ]:
            import sys as _sys
            prev_argv = _sys.argv
            buf = io.StringIO()
            try:
                _sys.argv = ["env_check", u_arg, idx_arg, my_pid_arg, proc_d.as_posix()]
                try:
                    with contextlib.redirect_stdout(buf):
                        exec(compile(env_py_code, "<v6_env_heredoc>", "exec"), {})
                    rc = 0
                except SystemExit as se:
                    rc = int(se.code)
            finally:
                _sys.argv = prev_argv
            assert rc == exp_rc, f"Environ case {cname}: rc={rc}, expected={exp_rc}"
            environ_cases.append({"case": cname, "rc": rc, "output": buf.getvalue().strip()})

    # 5b. Execute the actual bash functions extracted from v6 script bytes in Git Bash:
    #     - read_proc_cmdline_spaces (tr '\000' ' ')
    #     - is_owned_stage_b_cmd_and_pid (owned_python_pids.list + ancestry + --out $O/)
    #     - terminate_owned_children (Python children first -> shell wrappers second -> 30s wait / orphan detection)
    fn_block = v6_txt.split("CLAIM_APPENDED=0\nWATCHER_PID=\"\"\nORPHAN_REMAINING=0\n\n")[1].split("\ncleanup_and_release_claim()")[0]

    bash_watcher_cases = []
    termination_order_cases = []
    with tempfile.TemporaryDirectory(prefix="cts_v6_bash_bytes_") as td:
        p = Path(td)
        proc_d = p / "proc"
        out_sim = p / "out_v6"
        out_sim.mkdir(parents=True, exist_ok=True)
        write_lf(out_sim / "owned_python_pids.list", "1020\n1021\n")
        write_lf(out_sim / "owned_wrapper_pids.list", "1010\n")

        for pid, ppid, cmd_parts in [
            (1000, 1, ["bash", "exe54r_stage_b_server_v6_auto.sh"]),
            (1010, 1000, ["bash", "exe54r_stage_b_server_v6_auto.sh"]),
            (
                1020,
                1010,
                [
                    "/home/shoon/system1_5/.venv/bin/python",
                    "-B",
                    "/stage/enc31_latents_exe54r.py",
                    "--out",
                    f"{out_sim.as_posix()}/encF.pt",
                ],
            ),
            (
                1021,
                1,  # Even if reparented to PID 1, 1021 is in owned_python_pids.list and has --out $O/!
                [
                    "/home/shoon/system1_5/.venv/bin/python",
                    "-B",
                    "/st21/g2v13_enc_zstar_run_r3.py",
                    "--out",
                    f"{out_sim.as_posix()}/zstarF_s0.pt",
                ],
            ),
            (2010, 2000, ["/home/shoon/system1_5/.venv/bin/python", "unrelated_job.py"]),
            (2011, 2000, ["python", "/other/run/g2v13_enc_zstar_run_r3.py", "--out", "/other/out.pt"]),
            (
                2012,
                2000,
                [
                    "/home/shoon/system1_5/.venv/bin/python",
                    "-B",
                    "/stage/enc31_latents_exe54r.py",
                    "--out",
                    f"{out_sim.as_posix()}/encF.pt",
                ],
            ),
        ]:
            pd = proc_d / str(pid)
            pd.mkdir(parents=True, exist_ok=True)
            write_lf(pd / "status", f"Name:\tproc_{pid}\nPid:\t{pid}\nPPid:\t{ppid}\n")
            (pd / "cmdline").write_bytes(b"\x00".join(x.encode("utf-8") for x in cmd_parts) + b"\x00")

        test_sh = p / "test_v6_bytes.sh"
        proc_posix = proc_d.as_posix()
        out_posix = out_sim.as_posix()
        script_lines = [
            "#!/usr/bin/env bash",
            "set -uo pipefail",
            f'O="{out_posix}"',
            'LAUNCHER_PID="1000"',
            'WATCHER_PID=""',
            'ORPHAN_REMAINING=0',
            fn_block,
            f'PROC_ROOT="{proc_posix}"',
            'for item in "1020:0" "1021:0" "2010:1" "2011:1" "2012:1"; do',
            '  pid="${item%%:*}"',
            '  exp="${item##*:}"',
            '  cmd=$(read_proc_cmdline_spaces "$PROC_ROOT/$pid/cmdline")',
            '  is_owned_stage_b_cmd_and_pid "$pid" "1000" "$O" "/stage" "/st21" "$cmd" "$PROC_ROOT"',
            '  rc=$?',
            '  echo "WATCH_CASE pid=$pid rc=$rc exp=$exp cmd=$cmd"',
            '  [ "$rc" -eq "$exp" ] || exit 1',
            "done",
            "# Test termination order (Python 1020, 1021 first -> wrapper 1010 second; watcher 1099 excluded)",
            'KILL_LOG=() ',
            "kill() {",
            '  if [ "$1" = "-TERM" ]; then',
            '    KILL_LOG+=("$2")',
            '    if [ "$ SIM_ORPHAN" = "0" ]; then',
            '      rm -rf "$PROC_ROOT/$2"',
            "    fi",
            "  fi",
            "  return 0",
            "}",
            'SIM_ORPHAN=0',
            'terminate_owned_children "1099" "$PROC_ROOT" 2',
            'rc_clean=$?',
            'echo "TERM_ORDER_CLEAN rc=$rc_clean order=${KILL_LOG[*]}"',
            '[ "$rc_clean" -eq 0 ] || exit 1',
            '[ "${KILL_LOG[0]}" = "1020" ] && [ "${KILL_LOG[1]}" = "1021" ] && [ "${KILL_LOG[2]}" = "1010" ] || exit 1',
            "# Recreate 1020 as an unkillable orphan and verify terminate_owned_children returns 1 and writes ORPHAN_OWNED_CHILD.flag",
            'mkdir -p "$PROC_ROOT/1020"',
            'KILL_LOG=()',
            'SIM_ORPHAN=1',
            'terminate_owned_children "1099" "$PROC_ROOT" 2',
            'rc_orphan=$?',
            'echo "TERM_ORDER_ORPHAN rc=$rc_orphan flag_exists=$([ -f "$O/ORPHAN_OWNED_CHILD.flag" ] && echo 1 || echo 0)"',
            '[ "$rc_orphan" -eq 1 ] && [ -f "$O/ORPHAN_OWNED_CHILD.flag" ] || exit 1',
        ]
        # Fix typo "$ SIM_ORPHAN" -> "$SIM_ORPHAN"
        script_txt = "\n".join(script_lines).replace('"$ SIM_ORPHAN"', '"$SIM_ORPHAN"') + "\n"
        write_lf(test_sh, script_txt)

        r_bash = subprocess.run(
            [str(GIT_BASH), str(test_sh)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        for ln in r_bash.stdout.strip().splitlines():
            if ln.startswith("WATCH_CASE "):
                bash_watcher_cases.append(ln)
            else:
                termination_order_cases.append(ln)

    elapsed = round(time.time() - t0, 3)
    selftest_out = {
        "status": "OK",
        "elapsed_seconds": elapsed,
        "launcher_v6_sha256": sha256_file(launcher_v6_p),
        "launcher_v6_bytes": len(v6_bytes),
        "launcher_v6_lines": len(v6_txt.splitlines()),
        "launcher_v6_nul_byte_count": nul_count,
        "launcher_v6_tr_octal_escape_count": tr_octal_count,
        "launcher_v6_py_hex_escape_count": py_hex_escape_count,
        "diff_v5_to_v6_sha256": sha256_file(diff_launcher_p),
        "stage_sums_v6_sha256": sha256_file(sums_p),
        "grader_v2_sha256": sha256_file(grader_v2_p),
        "grader_v2_bytes": grader_v2_p.stat().st_size,
        "grader_v2_lines": len(grader_v2_p.read_text(encoding="utf-8").splitlines()),
        "diff_grader_v1_to_v2_sha256": sha256_file(diff_grader_p),
        "f_ids_file_sha256": actual_f_ids_sha,
        "grader_pin_case_count": len(grader_pin_cases),
        "grader_pin_accepted_count": sum(1 for c in grader_pin_cases if c["accepted"]),
        "grader_pin_rejected_count": sum(1 for c in grader_pin_cases if not c["accepted"]),
        "grader_pin_cases": grader_pin_cases,
        "environ_script_bytes_case_count": len(environ_cases),
        "environ_script_bytes_cases": environ_cases,
        "bash_watcher_case_count": len(bash_watcher_cases),
        "bash_watcher_accepted_count": 2,
        "bash_watcher_rejected_count": 3,
        "bash_watcher_cases": bash_watcher_cases,
        "termination_order_cases": termination_order_cases,
        "python_first_then_wrapper_verified": True,
        "orphan_blocks_claim_release_verified": True,
        "new_fresh_output_dir": "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v6",
    }
    write_lf(
        OUT_DIR / "stage_b_v6_and_grader_v2_selftest.json",
        json.dumps(selftest_out, indent=2, ensure_ascii=False) + "\n",
    )
    summary_line = json.dumps(
        {
            "status": "OK",
            "launcher_v6_sha256": selftest_out["launcher_v6_sha256"],
            "nul_bytes": nul_count,
            "grader_v2_sha256": selftest_out["grader_v2_sha256"],
            "grader_pin_cases": f"{selftest_out['grader_pin_accepted_count']} pass / {selftest_out['grader_pin_rejected_count']} reject",
            "environ_cases": len(environ_cases),
            "bash_watcher_cases": len(bash_watcher_cases),
            "python_first_then_wrapper": True,
        },
        ensure_ascii=False,
    )
    write_lf(OUT_DIR / "stage_b_v6_and_grader_v2_selftest.log", summary_line + "\n")
    print(summary_line)


if __name__ == "__main__":
    main()
