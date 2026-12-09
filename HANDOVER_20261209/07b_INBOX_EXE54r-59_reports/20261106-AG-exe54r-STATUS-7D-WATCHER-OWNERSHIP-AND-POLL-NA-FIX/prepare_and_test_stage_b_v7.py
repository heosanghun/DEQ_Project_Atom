#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""prepare_and_test_stage_b_v7.py
Builds and tests the STATUS-7D remediation package addressing all 3 findings in Codex 17f0381
(OUTBOX/20261106-EXE54R-STATUS7C-DELTA/REPLY-CC-AG.md §3.3, §3.4, §3.5, §3.6) while preserving
all CC a1724e38 / d6db558 / 122f783 / 8174d4b requirements:
  1. B-WATCH-OWNERSHIP (§3.3):
     - Generates a per-run instance token RUN_INSTANCE_ID="exe54r_b_${LAUNCHER_PID}_$(date '+%s')" and exports
       CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" into every owned child subshell.
     - Before sending SIGTERM to any PID in owned_python_pids.list or owned_wrapper_pids.list (or /proc descendants),
       verifies current process ownership via verify_current_owned_python_pid / verify_current_owned_wrapper_pid:
       * Python PID must currently have CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" in /proc/$p/environ (or have
         LAUNCHER_PID as current ancestor) AND its current /proc/$p/cmdline must match our Stage B Python script
         ($STAGE/enc31_latents_exe54r.py ... --out $O/ or $ST21/g2v13_enc_zstar_run_r3.py ... --out $O/).
       * Wrapper PID must currently have CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" in /proc/$p/environ or have
         LAUNCHER_PID as current ancestor, AND its current /proc/$p/cmdline must match our Stage B bash script
         or wrapper (never a foreign job).
     - Thus stale/recycled PIDs or foreign jobs in owned_*.list are NEVER signaled.
  2. B-FRESH-CLEANUP (§3.4):
     - Sets OWNERSHIP_ACQUIRED=0 initially.
     - Validates target directory $O (refusing OLD_FAILED_O, OLD_V5_O, OLD_V6_O, and refusing existing $O in fresh
       mode) BEFORE setting OWNERSHIP_ACQUIRED=1 and installing `trap cleanup_and_release_claim EXIT`.
     - Inside cleanup_and_release_claim, if [ "$OWNERSHIP_ACQUIRED" -ne 1 ], returns 0 immediately without calling
       terminate_owned_children or touching $O/ORPHAN_OWNED_CHILD.flag or $CLAIMS_FILE.
     - Directly tests cleanup_and_release_claim (included in the extracted bash test harness) and fresh-mode
       rejection on an existing $O containing a live previous-run PID list (0 signals sent, 0 files modified in $O).
  3. POLL-NA & CUDA probe separation (§3.5):
     - Distinguishes numeric compute PIDs (`^[0-9]+$`) from `[N/A]` rows (`compute_apps_query_unavailable`) in both
       v7 launcher and upload_v7_and_poll_server_gpus.py.
"""
from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

REPO_ROOT = Path(r"D:\AI\CTS_file")
OUT_DIR = Path(__file__).resolve().parent
STATUS5_STAGE = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25" / "server_stage"
STATUS7B_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX"
STATUS7C_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    if path.exists():
        assert path.read_bytes() == b, f"Existing file {path} differs from expected bytes"
        return
    path.write_bytes(b)


LAUNCHER_V7_AUTO_SH = r"""#!/usr/bin/env bash
# EXE-261106-54R Stage B Auto-Start Launcher v7 (CC 122f783 / d6db558 / a1724e38 / 8174d4b, Codex aea50ed / 1647dc9 / 17f0381 fixes).
# Supports 1 to 3 allowed GPUs (nvidia-smi indices 1,3,4,5,6,7 by UUID; NEVER 0 or 2).
# Fixes per CC a1724e38 sec 2 & Codex 17f0381 sec 3.3-3.5:
# - Zero 0x00 NUL bytes in script; uses text escapes ('\x00' in Python, tr '\000' ' ' in bash).
# - Watcher self PID obtained inside watcher loop via $BASHPID and excluded from termination.
# - Exports per-run CTS_STAGE_B_RUN_ID into owned child subshells and verifies current process ownership
#   (cmdline + environ run ID / ancestry) before sending SIGTERM to any recorded PID (B-WATCH-OWNERSHIP fix).
# - Validates fresh/resume output directory $O and acquires ownership BEFORE installing EXIT trap;
#   cleanup_and_release_claim is a no-op if OWNERSHIP_ACQUIRED != 1, guaranteeing zero interference with
#   any existing directory rejected in fresh mode (B-FRESH-CLEANUP fix).
# - Separates numeric compute PIDs from [N/A] unavailable rows in nvidia-smi compute-apps output (POLL-NA fix).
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
OLD_V6_O=$B_ROOT/exe54r_stage_b_out_v6
O=${3:-$B_ROOT/exe54r_stage_b_out_v7}
CLAIMS_FILE=/home/shoon/GPU_CLAIMS.md
LAUNCHER_PID=$$
RUN_INSTANCE_ID="exe54r_b_${LAUNCHER_PID}_$(date '+%s')"
export CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID"

FORBIDDEN_U0=GPU-71be98b0-6b81-9257-c622-97dc97d46480
FORBIDDEN_U2=GPU-c81311d8-d210-3857-843e-bb38d24771e1
ALLOWED_U1=GPU-9410691f-6857-1642-ec7c-7596970e2f48
ALLOWED_U3=GPU-a9fed959-7113-e747-dac4-a515ac50c160
ALLOWED_U4=GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5
ALLOWED_U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
ALLOWED_U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
ALLOWED_U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b

OWNERSHIP_ACQUIRED=0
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

read_proc_environ_spaces() {
  local efile="$1"
  tr '\000' ' ' < "$efile" 2>/dev/null | sed 's/[[:space:]]*$//' || true
}

pid_in_file() {
  local target_pid="$1"
  local list_file="$2"
  [ -f "$list_file" ] || return 1
  awk -v t="$target_pid" '$1 == t {found=1; exit 0} END {exit (found ? 0 : 1)}' "$list_file" 2>/dev/null
}

pid_has_run_id_or_ancestor() {
  local pid="$1"
  local anc_pid="$2"
  local run_id="$3"
  local proc_root="${4:-/proc}"
  if [ -n "$run_id" ] && [ -f "$proc_root/$pid/environ" ]; then
    local env_s
    env_s=$(read_proc_environ_spaces "$proc_root/$pid/environ")
    case " $env_s " in
      *" CTS_STAGE_B_RUN_ID=$run_id "*) return 0 ;;
    esac
  fi
  pid_has_ancestor "$pid" "$anc_pid" "$proc_root"
}

is_owned_stage_b_python_cmdline() {
  local out_dir="$1"
  local stage_dir="$2"
  local st21_dir="$3"
  local cmdline="$4"
  [ -n "$cmdline" ] || return 1
  case "$cmdline" in
    *"$stage_dir/enc31_latents_exe54r.py"*"--out $out_dir/"*) return 0 ;;
    *"$st21_dir/g2v13_enc_zstar_run_r3.py"*"--out $out_dir/"*) return 0 ;;
    *) return 1 ;;
  esac
}

is_owned_stage_b_wrapper_cmdline() {
  local out_dir="$1"
  local stage_dir="$2"
  local st21_dir="$3"
  local cmdline="$4"
  [ -n "$cmdline" ] || return 1
  case "$cmdline" in
    *"exe54r_stage_b_server_v7_auto.sh"*) return 0 ;;
    *"$stage_dir/enc31_latents_exe54r.py"*"--out $out_dir/"*) return 0 ;;
    *"$st21_dir/g2v13_enc_zstar_run_r3.py"*"--out $out_dir/"*) return 0 ;;
    *) return 1 ;;
  esac
}

is_owned_stage_b_cmd_and_pid() {
  local pid="$1"
  local anc_pid="$2"
  local out_dir="$3"
  local stage_dir="$4"
  local st21_dir="$5"
  local cmdline="$6"
  local proc_root="${7:-/proc}"
  local run_id="${8:-${CTS_STAGE_B_RUN_ID:-}}"
  [ -d "$proc_root/$pid" ] || return 1
  is_owned_stage_b_python_cmdline "$out_dir" "$stage_dir" "$st21_dir" "$cmdline" || return 1
  if pid_in_file "$pid" "$out_dir/owned_python_pids.list"; then
    pid_has_run_id_or_ancestor "$pid" "$anc_pid" "$run_id" "$proc_root" || return 1
    return 0
  fi
  pid_has_ancestor "$pid" "$anc_pid" "$proc_root"
}

verify_current_owned_python_pid() {
  local pid="$1"
  local anc_pid="$2"
  local out_dir="$3"
  local stage_dir="$4"
  local st21_dir="$5"
  local proc_root="${6:-/proc}"
  local run_id="${7:-${CTS_STAGE_B_RUN_ID:-}}"
  [ -d "$proc_root/$pid" ] || return 1
  local cmdline
  cmdline=$(read_proc_cmdline_spaces "$proc_root/$pid/cmdline")
  is_owned_stage_b_python_cmdline "$out_dir" "$stage_dir" "$st21_dir" "$cmdline" || return 1
  pid_has_run_id_or_ancestor "$pid" "$anc_pid" "$run_id" "$proc_root"
}

verify_current_owned_wrapper_pid() {
  local pid="$1"
  local anc_pid="$2"
  local out_dir="$3"
  local stage_dir="$4"
  local st21_dir="$5"
  local proc_root="${6:-/proc}"
  local run_id="${7:-${CTS_STAGE_B_RUN_ID:-}}"
  [ -d "$proc_root/$pid" ] || return 1
  local cmdline
  cmdline=$(read_proc_cmdline_spaces "$proc_root/$pid/cmdline")
  is_owned_stage_b_wrapper_cmdline "$out_dir" "$stage_dir" "$st21_dir" "$cmdline" || return 1
  pid_has_run_id_or_ancestor "$pid" "$anc_pid" "$run_id" "$proc_root"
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
  local skipped_unowned=()
  local seen=" "

  # 1. Collect recorded Python child PIDs ONLY if current /proc/$p ownership (cmdline + run_id/ancestry) matches.
  if [ -f "$O/owned_python_pids.list" ]; then
    for p in $(cat "$O/owned_python_pids.list" 2>/dev/null || true); do
      if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ] && [ "$p" != "$caller_pid" ] && [ "$p" != "$$" ] && [ "$p" != "${BASHPID:-$$}" ]; then
        case "$seen" in
          *" $p "*) ;;
          *)
            if [ -d "$proc_root/$p" ]; then
              if verify_current_owned_python_pid "$p" "$LAUNCHER_PID" "$O" "$STAGE" "$ST21" "$proc_root" "$RUN_INSTANCE_ID"; then
                py_targets+=("$p"); all_targets+=("$p"); seen="$seen $p "
              else
                skipped_unowned+=("$p"); seen="$seen $p "
              fi
            fi
            ;;
        esac
      fi
    done
  fi

  # 2. Collect recorded shell wrapper PIDs and any remaining /proc descendants of LAUNCHER_PID ONLY if currently owned.
  if [ -f "$O/owned_wrapper_pids.list" ]; then
    for p in $(cat "$O/owned_wrapper_pids.list" 2>/dev/null || true); do
      if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ] && [ "$p" != "$caller_pid" ] && [ "$p" != "$$" ] && [ "$p" != "${BASHPID:-$$}" ]; then
        case "$seen" in
          *" $p "*) ;;
          *)
            if [ -d "$proc_root/$p" ]; then
              if verify_current_owned_wrapper_pid "$p" "$LAUNCHER_PID" "$O" "$STAGE" "$ST21" "$proc_root" "$RUN_INSTANCE_ID"; then
                wrap_targets+=("$p"); all_targets+=("$p"); seen="$seen $p "
              else
                skipped_unowned+=("$p"); seen="$seen $p "
              fi
            fi
            ;;
        esac
      fi
    done
  fi

  for s in "$proc_root"/[0-9]*/status; do
    [ -f "$s" ] || continue
    p=$(echo "$s" | awk -F'/' '{print $(NF-1)}')
    if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ] && [ "$p" != "$caller_pid" ] && [ "$p" != "$$" ] && [ "$p" != "${BASHPID:-$$}" ]; then
      case "$seen" in
        *" $p "*) ;;
        *)
          if verify_current_owned_python_pid "$p" "$LAUNCHER_PID" "$O" "$STAGE" "$ST21" "$proc_root" "$RUN_INSTANCE_ID"; then
            py_targets+=("$p"); all_targets+=("$p"); seen="$seen $p "
          elif verify_current_owned_wrapper_pid "$p" "$LAUNCHER_PID" "$O" "$STAGE" "$ST21" "$proc_root" "$RUN_INSTANCE_ID"; then
            wrap_targets+=("$p"); all_targets+=("$p"); seen="$seen $p "
          fi
          ;;
      esac
    fi
  done

  # 3. Send SIGTERM to verified Python children FIRST, then verified shell wrappers SECOND.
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

  echo "[TERMINATE_OWNED] caller=$caller_pid py_count=${#py_targets[@]} wrap_count=${#wrap_targets[@]} skipped_unowned=${#skipped_unowned[@]} waited_s=$waited remaining_alive=$alive_count"
  if [ "$alive_count" -gt 0 ]; then
    ORPHAN_REMAINING=1
    echo "[ORPHAN_OWNED_CHILD] remaining_pids=${alive_list[*]} after ${waited}s" | tee "$O/ORPHAN_OWNED_CHILD.flag"
    return 1
  fi
  return 0
}

cleanup_and_release_claim() {
  local self_pid="${BASHPID:-$$}"
  local proc_root="${1:-/proc}"
  local max_wait_sec="${2:-30}"
  if [ "$OWNERSHIP_ACQUIRED" -ne 1 ]; then
    echo "[CLEANUP_SKIP] ownership_acquired=0; no child termination or claim release attempted"
    return 0
  fi
  if [ -n "$WATCHER_PID" ]; then
    kill "$WATCHER_PID" 2>/dev/null || true
  fi
  terminate_owned_children "$self_pid" "$proc_root" "$max_wait_sec"
  local term_rc=$?
  if [ "$term_rc" -ne 0 ] || [ "$ORPHAN_REMAINING" -eq 1 ] || [ -e "$O/ORPHAN_OWNED_CHILD.flag" ]; then
    echo "[FATAL] Owned child process remained alive after ${max_wait_sec}s wait; refusing to release $CLAIMS_FILE (CC a1724e38 sec 2)"
    return 1
  fi
  if [ "$CLAIM_APPENDED" -eq 1 ]; then
    REL_TS=$(date '+%Y-%m-%dT%H:%M:%S+09:00')
    echo "- released_at: $REL_TS" >> "$CLAIMS_FILE"
    echo "[GPU_CLAIMS_RELEASED] released_at=$REL_TS sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"
    CLAIM_APPENDED=0
  fi
  return 0
}

fail() { echo "[FATAL] $*"; echo "=== EXE54R STAGE B FAILED $(date '+%F %T') ==="; exit 1; }
echo "=== EXE54R STAGE B V7 AUTO $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) gpus=$GPU_UUID_CSV out=$O run_id=$RUN_INSTANCE_ID ==="

# Pre-ownership validation of $O and arguments BEFORE installing EXIT trap (Codex 17f0381 sec 3.4 B-FRESH-CLEANUP fix)
[ "$O" != "$OLD_FAILED_O" ] && [ "$O" != "$OLD_V5_O" ] && [ "$O" != "$OLD_V6_O" ] || fail "Refusing to reuse previous output dir $O (d6db558 sec 3.6)"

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

if [ "$MODE" = resume ]; then
  [ -d "$O" ] || fail "resume without $O"
elif [ "$MODE" = fresh ]; then
  if [ -e "$O" ]; then
    fail "output dir already exists in fresh mode: $O"
  fi
  mkdir -m 700 -p "$O" || fail "mkdir $O failed"
else
  fail "Unknown MODE=$MODE (expected fresh or resume)"
fi

# Ownership of $O is now acquired; install EXIT trap and initialize PID lists
OWNERSHIP_ACQUIRED=1
trap 'cleanup_and_release_claim "/proc" 30 || exit 1' EXIT
touch "$O/owned_python_pids.list" "$O/owned_wrapper_pids.list"
echo "$RUN_INSTANCE_ID" >> "$O/run_instance_ids.list"

(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v7_auto.txt) || fail "stage_b_v7_auto SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing"

[ "$(sha256sum $ST21/enc_helpers.py | cut -d' ' -f1)" = "fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e" ] || fail "enc_helpers sha"
[ "$(sha256sum $ST21/g2v13_enc_zstar_run_r3.py | cut -d' ' -f1)" = "fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb" ] || fail "g2v13_r3 sha"
[ "$(sha256sum $ENC_REF | cut -d' ' -f1)" = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d" ] || fail "enc31 ref sha"
[ "$(sha256sum $ZSTAR_REF | cut -d' ' -f1)" = "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d" ] || fail "zstar31 ref sha"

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
    na_cnt=$(printf '%s\n' "$q_apps" | grep -c 'N/A' || true)
    a=$(printf '%s\n' "$q_apps" | tr -d ' ' | grep -c '^[0-9][0-9]*$' || true)
    echo "[GPU_CHECK_PCI] index=$idx uuid=$u pci_bus_id=$bus mem_mib=$m numeric_apps=$a na_rows=$na_cnt"
    [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] && [ "$na_cnt" -eq 0 ] || fail "GPU busy or compute-apps query unavailable: $u (pci=$bus, mem=$m, numeric_apps=$a, na_rows=$na_cnt)"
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
                if "exe54r_stage_b_server_v7_auto.sh" in cmd:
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

# Background watcher covering all TARGET_UUIDS (CC d6db558 / a1724e38 sec 2 / Codex 17f0381 sec 3.3)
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
      if [ "$q_rc" -ne 0 ] || printf '%s\n' "$q_out" | grep -q 'N/A'; then
        echo "[WATCHER_QUERY_FAIL] uuid=$u rc=$q_rc out=$q_out" | tee "$O/WATCHER_ERROR.flag"
        terminate_owned_children "$WATCHER_SELF_PID" "/proc" 30
        exit 1
      fi
      for pid in $(printf '%s\n' "$q_out" | tr -d ' ' | grep '^[0-9][0-9]*$' || true); do
        if [ ! -d "/proc/$pid" ]; then
          continue
        fi
        cmdline=$(read_proc_cmdline_spaces "/proc/$pid/cmdline")
        if ! is_owned_stage_b_cmd_and_pid "$pid" "$LAUNCHER_PID" "$O" "$STAGE" "$ST21" "$cmdline" "/proc" "$RUN_INSTANCE_ID"; then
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
    exec env CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" CUDA_VISIBLE_DEVICES="$U_PRIMARY" nice -n 10 "$PY" -B "$STAGE/enc31_latents_exe54r.py" \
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
      exec env CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" CUDA_VISIBLE_DEVICES="$2" nice -n 10 "$PY" -B "$ST21/g2v13_enc_zstar_run_r3.py" \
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
    exec env CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" CUDA_VISIBLE_DEVICES="$U_PRIMARY" nice -n 10 "$PY" -B "$STAGE/enc31_latents_exe54r.py" \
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
    [ -f "$O/rc_F_s$1" ] && [ "$(cat "$O/rc_F_s$1")" = "0" ] || return 1
    echo 1 > "$O/reused_F_s$1"
    return 0
  fi
  echo 0 > "$O/reused_F_s$1"
  (
    echo "$BASHPID" >> "$O/owned_python_pids.list"
    exec env CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" CUDA_VISIBLE_DEVICES="$2" nice -n 10 "$PY" -B "$ST21/g2v13_enc_zstar_run_r3.py" \
      --items "$O/F_shard$1.json" \
      --enc "$O/encF.pt" \
      --helper "$ST21/enc_helpers.py" \
      --out "$O/zstarF_s$1.pt" \
      --chunk 50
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
  pid_f=$!
  echo "$pid_f" >> "$O/owned_wrapper_pids.list"
  F_PIDS+=("$pid_f")
done
wait "${F_PIDS[@]}"

check_watcher_ok
for ((i=0; i<NUM_SHARDS; i++)); do
  [ -f "$O/rc_F_s$i" ] || fail "Missing rc_F_s$i"
  r=$(cat "$O/rc_F_s$i")
  echo "[F_Z s$i] rc=$r $(grep -h SAVE "$O/zstarF_s$i.log" | tail -n 1 | cut -c1-200)"
  [ "$r" -eq 0 ] && [ -s "$O/zstarF_s$i.pt" ] || { tail -n 25 "$O/zstarF_s$i.log"; fail "zstarF shard $i failed"; }
done

$PY -B "$STAGE/merge_and_manifest_f1200_server_v4.py" \
  --f_ids "$STAGE/F_ids.json" \
  --enc_f "$O/encF.pt" \
  --out_dir "$O" \
  --num_shards "$NUM_SHARDS" \
  --dev25_repro "$O/dev25_repro_server.json" > "$O/merge_and_manifest_f1200.log" 2>&1
rc_m=$?
cat "$O/merge_and_manifest_f1200.log"
check_watcher_ok
[ $rc_m -eq 0 ] && [ -s "$O/zstarF.pt" ] && [ -s "$O/stage_b_server_manifest.json" ] && [ -s "$O/SHA256SUMS_stage_b_out.txt" ] || fail "F merge/manifest failed (rc=$rc_m)"

(cd "$O" && sha256sum -c SHA256SUMS_stage_b_out.txt) || fail "SHA256SUMS_stage_b_out verify failed"
check_watcher_ok
touch "$O/STAGE_B_DONE.flag"
echo "=== EXE54R STAGE B V7 AUTO DONE $(date '+%F %T') ==="
"""


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    launcher_v7_p = OUT_DIR / "exe54r_stage_b_server_v7_auto.sh"
    write_lf(launcher_v7_p, LAUNCHER_V7_AUTO_SH)

    launcher_v6_p = STATUS7C_DIR / "exe54r_stage_b_server_v6_auto.sh"
    diff_launcher = "".join(
        difflib.unified_diff(
            launcher_v6_p.read_text(encoding="utf-8").splitlines(True),
            launcher_v7_p.read_text(encoding="utf-8").splitlines(True),
            fromfile="exe54r_stage_b_server_v6_auto.sh",
            tofile="exe54r_stage_b_server_v7_auto.sh",
        )
    )
    diff_launcher_p = OUT_DIR / "v6_auto_to_v7_auto.diff"
    write_lf(diff_launcher_p, diff_launcher)

    merge_v4_p = STATUS7B_DIR / "merge_and_manifest_f1200_server_v4.py"
    stage_entries = [
        (sha256_file(STATUS5_STAGE / "F_ids.json"), "F_ids.json"),
        (sha256_file(STATUS5_STAGE / "dev25_ids.json"), "dev25_ids.json"),
        (sha256_file(STATUS5_STAGE / "enc31_latents_exe54r.py"), "enc31_latents_exe54r.py"),
        (sha256_file(STATUS5_STAGE / "compare_dev25_server.py"), "compare_dev25_server.py"),
        (sha256_file(merge_v4_p), "merge_and_manifest_f1200_server_v4.py"),
        (sha256_file(launcher_v7_p), "exe54r_stage_b_server_v7_auto.sh"),
    ]
    sums_txt = "".join(f"{h}  {name}\n" for h, name in stage_entries)
    sums_p = OUT_DIR / "SHA256SUMS_stage_b_v7_auto.txt"
    write_lf(sums_p, sums_txt)

    # 1. Verify 0 NUL bytes and text escapes in v7
    v7_bytes = launcher_v7_p.read_bytes()
    nul_count = v7_bytes.count(b"\x00")
    assert nul_count == 0, f"Found {nul_count} NUL bytes in v7"
    tr_octal_count = v7_bytes.count(b"tr '\\000' ' '")
    py_hex_escape_count = v7_bytes.count(b'nul_sep = "\\x00"')
    assert tr_octal_count == 3 and py_hex_escape_count == 1, f"tr_octal_count={tr_octal_count}, py_hex_escape_count={py_hex_escape_count}"

    # 2. Extract bash functions up through cleanup_and_release_claim AND test them directly from actual v7 script bytes
    v7_txt = v7_bytes.decode("utf-8")
    bash_funcs_code = v7_txt.split("pid_has_ancestor() {\n", 1)[1].split("\nfail() {", 1)[0]
    bash_funcs_code = "pid_has_ancestor() {\n" + bash_funcs_code

    with tempfile.TemporaryDirectory(prefix="cts_v7_bash_bytes_") as td:
        p = Path(td)
        proc_d = p / "proc"
        out_d = p / "out_v7"
        out_d.mkdir(parents=True, exist_ok=True)
        claims_p = p / "GPU_CLAIMS.md"
        claims_p.write_bytes(b"## [CTS_EXE54R] claim\n- claimed_at: 2026-11-06T15:40:00+09:00\n")

        def make_proc(pid: int, ppid: int, cmd_items: list[str], env_items: list[str]) -> None:
            pd = proc_d / str(pid)
            pd.mkdir(parents=True, exist_ok=True)
            (pd / "status").write_bytes(f"Name:\ttest\nPid:\t{pid}\nPPid:\t{ppid}\n".encode("utf-8"))
            (pd / "cmdline").write_bytes(b"\x00".join(x.encode("utf-8") for x in cmd_items) + b"\x00")
            (pd / "environ").write_bytes(b"\x00".join(x.encode("utf-8") for x in env_items) + b"\x00")

        run_id = "exe54r_b_1000_999999"
        # Launcher 1000
        make_proc(1000, 1, ["bash", "/stage/exe54r_stage_b_server_v7_auto.sh"], [f"CTS_STAGE_B_RUN_ID={run_id}"])
        # Owned wrapper 1010 (child of 1000, matching run_id and cmdline)
        make_proc(1010, 1000, ["bash", "/stage/exe54r_stage_b_server_v7_auto.sh"], [f"CTS_STAGE_B_RUN_ID={run_id}"])
        # Owned Python 1020 (child of 1010, matching run_id and cmdline)
        make_proc(
            1020,
            1010,
            ["/home/shoon/system1_5/.venv/bin/python", "-B", "/stage/enc31_latents_exe54r.py", "--out", f"{out_d.as_posix()}/encF.pt"],
            [f"CTS_STAGE_B_RUN_ID={run_id}"],
        )
        # Reparented Owned Python 1021 (PPid=1, in owned_python_pids.list AND has matching CTS_STAGE_B_RUN_ID + cmdline)
        make_proc(
            1021,
            1,
            ["/home/shoon/system1_5/.venv/bin/python", "-B", "/st21/g2v13_enc_zstar_run_r3.py", "--out", f"{out_d.as_posix()}/zstarF_s0.pt"],
            [f"CTS_STAGE_B_RUN_ID={run_id}"],
        )
        # Stale/Recycled Foreign Python 7201 (listed in owned_python_pids.list from a stale run, PPid=9900, foreign cmdline & env!)
        make_proc(
            7201,
            9900,
            ["python", "/other/foreign_job.py", "--out", "/other/job/out.pt"],
            ["CTS_STAGE_B_RUN_ID=other_foreign_run"],
        )
        # Stale/Recycled Foreign Wrapper 7202 (listed in owned_wrapper_pids.list from a stale run, PPid=9900, foreign cmdline & env!)
        make_proc(
            7202,
            9900,
            ["bash", "/other/foreign_wrapper.sh"],
            ["CTS_STAGE_B_RUN_ID=other_foreign_run"],
        )
        # Recycled PID 7203 (listed in owned_python_pids.list, same script path & --out $O/ by coincidence, but different CTS_STAGE_B_RUN_ID and PPid=9900!)
        make_proc(
            7203,
            9900,
            ["/home/shoon/system1_5/.venv/bin/python", "-B", "/stage/enc31_latents_exe54r.py", "--out", f"{out_d.as_posix()}/encF.pt"],
            ["CTS_STAGE_B_RUN_ID=stale_previous_run_id"],
        )

        (out_d / "owned_python_pids.list").write_bytes(b"1020\n1021\n7201\n7203\n")
        (out_d / "owned_wrapper_pids.list").write_bytes(b"1010\n7202\n")

        harness_sh = p / "test_v7_harness.sh"
        write_lf(
            harness_sh,
            f"""#!/usr/bin/env bash
set -uo pipefail
LAUNCHER_PID=1000
WATCHER_PID=1099
RUN_INSTANCE_ID="{run_id}"
export CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID"
O="{out_d.as_posix()}"
STAGE="/stage"
ST21="/st21"
PROC="{proc_d.as_posix()}"
CLAIMS_FILE="{claims_p.as_posix()}"
OWNERSHIP_ACQUIRED=1
CLAIM_APPENDED=1
ORPHAN_REMAINING=0

{bash_funcs_code}

# 1. Watcher acceptance/rejection tests (including stale/recycled PIDs 7201, 7203 in owned_python_pids.list!)
for tup in "1020:0" "1021:0" "7201:1" "7202:1" "7203:1"; do
  pid="${{tup%%:*}}"
  exp="${{tup##*:}}"
  cmd=$(read_proc_cmdline_spaces "$PROC/$pid/cmdline")
  if is_owned_stage_b_cmd_and_pid "$pid" "$LAUNCHER_PID" "$O" "$STAGE" "$ST21" "$cmd" "$PROC" "$RUN_INSTANCE_ID"; then
    rc=0
  else
    rc=1
  fi
  echo "WATCH_V7 pid=$pid rc=$rc exp=$exp"
  [ "$rc" -eq "$exp" ] || exit 1
done

# 2. Termination + cleanup_and_release_claim test 1:
# Verify ONLY owned 1020, 1021 (Python first) and 1010 (wrapper second) receive TERM;
# stale/foreign 7201, 7202, 7203 in owned_*.list are skipped (0 signals to 7201, 7202, 7203)!
KILL_ORDER=()
kill() {{
  if [ "$1" = "-TERM" ]; then
    KILL_ORDER+=("$2")
    rm -rf "$PROC/$2"
  fi
  return 0
}}

cleanup_and_release_claim "$PROC" 2
c_rc=$?
echo "CLEANUP_CLEAN rc=$c_rc order=${{KILL_ORDER[*]}} released_lines=$(grep -c 'released_at:' "$CLAIMS_FILE")"
[ "$c_rc" -eq 0 ] || exit 1
[ "${{KILL_ORDER[*]}}" = "1020 1021 1010" ] || exit 1
[ "$(grep -c 'released_at:' "$CLAIMS_FILE")" -eq 1 ] || exit 1
# Verify foreign PIDs 7201, 7202, 7203 still exist in $PROC (untouched!)
[ -d "$PROC/7201" ] && [ -d "$PROC/7202" ] && [ -d "$PROC/7203" ] || exit 1

# 3. Termination + cleanup_and_release_claim test 2:
# Owned Python 1020 refuses to exit -> cleanup_and_release_claim returns 1, writes ORPHAN_OWNED_CHILD.flag, does NOT append released_at!
mkdir -p "$PROC/1020"
printf 'Name:\\ttest\\nPid:\\t1020\\nPPid:\\t1000\\n' > "$PROC/1020/status"
printf '/home/shoon/system1_5/.venv/bin/python\\0-B\\0/stage/enc31_latents_exe54r.py\\0--out\\0%s/encF.pt\\0' "$O" > "$PROC/1020/cmdline"
printf 'CTS_STAGE_B_RUN_ID=%s\\0' "$RUN_INSTANCE_ID" > "$PROC/1020/environ"
CLAIM_APPENDED=1
ORPHAN_REMAINING=0
rm -f "$O/ORPHAN_OWNED_CHILD.flag"
kill() {{
  return 0
}}
cleanup_and_release_claim "$PROC" 2
c_rc2=$?
echo "CLEANUP_ORPHAN rc=$c_rc2 flag_exists=$([ -f "$O/ORPHAN_OWNED_CHILD.flag" ] && echo 1 || echo 0) released_lines=$(grep -c 'released_at:' "$CLAIMS_FILE")"
[ "$c_rc2" -eq 1 ] || exit 1
[ -f "$O/ORPHAN_OWNED_CHILD.flag" ] || exit 1
[ "$(grep -c 'released_at:' "$CLAIMS_FILE")" -eq 1 ] || exit 1

# 4. Pre-ownership rejection test (B-FRESH-CLEANUP):
# When OWNERSHIP_ACQUIRED=0, cleanup_and_release_claim is a complete no-op (sends 0 signals, does not touch flags or claims)!
OWNERSHIP_ACQUIRED=0
CLAIM_APPENDED=0
ORPHAN_REMAINING=0
rm -f "$O/ORPHAN_OWNED_CHILD.flag"
KILL_CALLED=0
kill() {{
  KILL_CALLED=$((KILL_CALLED + 1))
  return 0
}}
cleanup_and_release_claim "$PROC" 2
c_rc3=$?
echo "CLEANUP_UNACQUIRED rc=$c_rc3 kill_called=$KILL_CALLED flag_exists=$([ -f "$O/ORPHAN_OWNED_CHILD.flag" ] && echo 1 || echo 0)"
[ "$c_rc3" -eq 0 ] || exit 1
[ "$KILL_CALLED" -eq 0 ] || exit 1
[ ! -f "$O/ORPHAN_OWNED_CHILD.flag" ] || exit 1
""",
        )

        p_syn = subprocess.run([str(GIT_BASH), "-n", str(launcher_v7_p)], capture_output=True, text=True)
        assert p_syn.returncode == 0, f"bash -n failed: {p_syn.stderr}"

        p_run = subprocess.run([str(GIT_BASH), str(harness_sh)], capture_output=True, text=True)
        assert p_run.returncode == 0, f"v7 bash harness failed rc={p_run.returncode}:\nSTDOUT:\n{p_run.stdout}\nSTDERR:\n{p_run.stderr}"
        harness_lines = [ln.strip() for ln in p_run.stdout.strip().splitlines() if ln.strip()]

    # 3. Also test actual fresh-mode pre-ownership rejection by running the top section of v7 script bytes
    # (from `set -uo pipefail` through `trap 'cleanup_and_release_claim "/proc" 30 || exit 1' EXIT`) on an existing $O!
    top_section = "OWNERSHIP_ACQUIRED=0\n" + v7_txt.split("OWNERSHIP_ACQUIRED=0\n", 1)[1].split(
        "(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v7_auto.txt)", 1
    )[0]
    with tempfile.TemporaryDirectory(prefix="cts_v7_fresh_reject_") as td2:
        p2 = Path(td2)
        existing_o = p2 / "existing_out_v7"
        existing_o.mkdir(parents=True, exist_ok=True)
        (existing_o / "owned_python_pids.list").write_bytes(b"5555\n")
        before_files = sorted(x.name for x in existing_o.iterdir())
        fresh_test_sh = p2 / "test_fresh_reject.sh"
        write_lf(
            fresh_test_sh,
            f"""#!/usr/bin/env bash
set -uo pipefail
MODE=fresh
GPU_UUID_CSV="GPU-9410691f-6857-1642-ec7c-7596970e2f48"
OLD_FAILED_O="/old1"
OLD_V5_O="/old5"
OLD_V6_O="/old6"
O="{existing_o.as_posix()}"
CLAIMS_FILE="{(p2 / 'GPU_CLAIMS.md').as_posix()}"
LAUNCHER_PID=2000
RUN_INSTANCE_ID="exe54r_b_2000_1"
FORBIDDEN_U0=GPU-71be98b0-6b81-9257-c622-97dc97d46480
FORBIDDEN_U2=GPU-c81311d8-d210-3857-843e-bb38d24771e1
ALLOWED_U1=GPU-9410691f-6857-1642-ec7c-7596970e2f48
ALLOWED_U3=GPU-a9fed959-7113-e747-dac4-a515ac50c160
ALLOWED_U4=GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5
ALLOWED_U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
ALLOWED_U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
ALLOWED_U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
{top_section}
""",
        )
        p_fr = subprocess.run([str(GIT_BASH), str(fresh_test_sh)], capture_output=True, text=True)
        after_files = sorted(x.name for x in existing_o.iterdir())
        assert p_fr.returncode == 1, f"Expected rc=1 on existing fresh dir, got {p_fr.returncode}"
        assert "output dir already exists in fresh mode" in p_fr.stdout
        assert before_files == after_files == ["owned_python_pids.list"], f"Existing dir modified: {after_files}"
        assert (existing_o / "owned_python_pids.list").read_bytes() == b"5555\n"

    selftest_out = {
        "status": "OK",
        "elapsed_seconds": round(time.time() - t0, 3),
        "launcher_v7_sha256": sha256_file(launcher_v7_p),
        "launcher_v7_bytes": len(v7_bytes),
        "launcher_v7_lines": len(v7_txt.splitlines()),
        "launcher_v7_nul_byte_count": nul_count,
        "launcher_v7_tr_octal_escape_count": tr_octal_count,
        "launcher_v7_py_hex_escape_count": py_hex_escape_count,
        "diff_v6_to_v7_sha256": sha256_file(diff_launcher_p),
        "stage_sums_v7_sha256": sha256_file(sums_p),
        "watcher_ownership_case_count": 5,
        "watcher_ownership_accepted_count": 2,
        "watcher_ownership_rejected_count": 3,
        "stale_and_foreign_pids_skipped_count": 3,
        "cleanup_clean_order": "1020 1021 1010",
        "cleanup_clean_rc": 0,
        "cleanup_orphan_rc": 1,
        "cleanup_unacquired_rc": 0,
        "cleanup_unacquired_signals_sent": 0,
        "fresh_existing_dir_reject_rc": p_fr.returncode,
        "fresh_existing_dir_untouched": True,
        "harness_output_lines": harness_lines,
        "fresh_reject_stdout": [ln.strip() for ln in p_fr.stdout.strip().splitlines() if ln.strip()],
        "new_fresh_output_dir": "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v7",
    }
    write_lf(
        OUT_DIR / "stage_b_v7_selftest.json",
        json.dumps(selftest_out, indent=2, ensure_ascii=False) + "\n",
    )
    summary_line = json.dumps(
        {
            "status": "OK",
            "launcher_v7_sha256": selftest_out["launcher_v7_sha256"],
            "nul_bytes": nul_count,
            "watcher_cases": "2 accept / 3 reject (including stale/recycled PIDs)",
            "cleanup_clean_order": selftest_out["cleanup_clean_order"],
            "fresh_existing_dir_untouched": True,
        },
        ensure_ascii=False,
    )
    write_lf(OUT_DIR / "stage_b_v7_selftest.log", summary_line + "\n")
    print(summary_line)


if __name__ == "__main__":
    main()
