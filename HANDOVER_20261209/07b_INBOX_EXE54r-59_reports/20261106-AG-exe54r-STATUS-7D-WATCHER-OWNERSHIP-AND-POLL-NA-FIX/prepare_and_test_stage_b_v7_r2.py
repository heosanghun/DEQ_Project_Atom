#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""prepare_and_test_stage_b_v7_r2.py
Builds and tests `exe54r_stage_b_server_v7_r2_auto.sh` implementing every requirement of:
- CC 598f3d9 (NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md L1-L9)
- Codex 17f0381 (OUTBOX/20261106-EXE54R-STATUS7C-DELTA/REPLY-CC-AG.md §3.3, §3.4, §3.5)
- Codex 5411b82 (OUTBOX/20261106-EXE54R-CC-WATCHER-OWNERSHIP-DELTA/REPLY-CC-AG.md L25-L35)

Specifically:
1. §3.3 Ownership verification immediately before SIGTERM + reparented-owned-child residual protection (CC L5, Codex 5411b82 L25-L27):
   - Immediately before sending `kill -TERM "$p"` to any recorded PID `p` (both during target collection and right before `kill -TERM`),
     re-verifies ALL THREE conditions required by CC L5:
       (a) PID is still alive (`[ -d "$proc_root/$p" ]`)
       (b) `/proc/$p/cmdline` contains this run's output directory path (`$O/`)
       (c) Parent chain in `/proc/*/status` contains this launcher PID (`pid_has_ancestor "$p" "$LAUNCHER_PID" "$proc_root"`).
     If ANY of (a), (b), (c) is false, does NOT send SIGTERM and logs `[SKIP_TERM] pid=$p alive=... has_out_dir=... has_launcher_ancestor=...`.
   - Furthermore, per Codex 5411b82 L27 ("향후 새 사본에서 신호를 생략한 소유 자식의 잔여 확인·해제 차단과 연결해야 한다"):
     If a recorded PID `p` is still alive (`[ -d "$proc_root/$p" ]`), its `/proc/$p/cmdline` has `--out $O/`, and its
     `/proc/$p/environ` has `CTS_STAGE_B_RUN_ID=$RUN_INSTANCE_ID`, but `pid_has_ancestor "$p" "$LAUNCHER_PID"` is false
     (i.e. a genuine owned child of THIS run that got reparented to PID 1), SIGTERM is skipped and logged per CC L5
     (`[SKIP_TERM_REPARENTED_OWNED] pid=$p`), AND `p` is still included in `all_owned_to_wait` so that if it remains
     alive after the 30s wait, `ORPHAN_OWNED_CHILD.flag` is written, `~/GPU_CLAIMS.md` is NOT released, and
     `cleanup_and_release_claim` exits 1!
   - By contrast, if a recorded PID `p` is a foreign or stale process (missing `$O/` in `cmdline` or different/missing
     `CTS_STAGE_B_RUN_ID`), SIGTERM is skipped and logged (`[SKIP_TERM_UNOWNED] pid=$p`), and it is NOT treated as an
     owned child of this run.

2. §3.4 Fresh-mode existing directory rejection without calling termination/cleanup or touching claims (CC L6, Codex 5411b82 L29):
   - `trap 'cleanup_and_release_claim "/proc" 30 || exit 1' EXIT` is NOT installed until AFTER `$O` validation and
     `mkdir -m 700 -p "$O"` succeed in `fresh` mode (or `[ -d "$O" ]` succeeds in `resume` mode).
   - If `fresh` mode rejects an existing `$O`, `fail` exits 1 immediately without calling `cleanup_and_release_claim`
     or `terminate_owned_children` and without touching `~/GPU_CLAIMS.md` or `$O`.

3. §3.5 `[N/A]` process info handling and eligibility rule (CC L7, Codex 5411b82 L31-L33):
   - When `nvidia-smi --query-compute-apps` returns `[N/A]`, it is NOT counted as "1 external process"; it is recorded
     as `process_info_status="unavailable_NA"` ("프로세스 정보 확인 불가") with `numeric_compute_pids_count=0`.
   - When `numeric_compute_pids_count == 0` (including `[N/A]`) and `matching_environ_count == 0` on an allowed GPU
     (`1,3,4,5,6,7`, never `0` or `2`), idle eligibility is determined by:
       (a) `mem_used_mib < 1024` (< 1 GiB), AND
       (b) `torch.cuda.is_available() == True` on that GPU UUID (`cuda_probe_executed = True`).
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


LAUNCHER_V7_R2_AUTO_SH = r"""#!/usr/bin/env bash
# EXE-261106-54R Stage B Auto-Start Launcher v7_r2 (CC 122f783 / d6db558 / a1724e38 / 598f3d9 / 8174d4b, Codex aea50ed / 1647dc9 / 17f0381 / 5411b82).
# Supports 1 to 3 allowed GPUs (nvidia-smi indices 1,3,4,5,6,7 by UUID; NEVER 0 or 2).
# Fixes per CC 598f3d9 & Codex 17f0381 / 5411b82:
# 1. Zero 0x00 NUL bytes in script; uses text escapes ('\x00' in Python, tr '\000' ' ' in bash).
# 2. Immediately before sending SIGTERM to any recorded PID, re-verifies that:
#    (a) PID is alive (/proc/<pid> exists),
#    (b) /proc/<pid>/cmdline contains this run's output directory path ($O/), and
#    (c) parent chain in /proc/*/status contains this launcher PID ($LAUNCHER_PID).
#    If any check fails, does NOT send SIGTERM and logs the reason. If a recorded PID is a reparented owned child
#    of this run (has --out $O/ in cmdline and CTS_STAGE_B_RUN_ID=$RUN_INSTANCE_ID in environ, but lost $LAUNCHER_PID
#    in parent chain), SIGTERM is skipped per CC 598f3d9 L5 while still tracking the child in all_owned_to_wait so
#    that if it remains alive after 30s, ~/GPU_CLAIMS.md is NOT released and cleanup fails (Codex 5411b82 L27).
# 3. Does NOT install EXIT trap until AFTER fresh/resume directory check succeeds; if fresh mode rejects an existing
#    output directory $O, exits immediately without calling cleanup_and_release_claim or touching ~/GPU_CLAIMS.md.
# 4. If nvidia-smi compute-apps returns [N/A], records "process_info_status=unavailable_NA (프로세스 정보 확인 불가)"
#    with numeric_apps=0 (not "1 external process"), and determines idle eligibility by memory < 1024 MiB (< 1 GiB),
#    no numeric compute PID / environ conflict, and torch.cuda.is_available() == True on that UUID (CC 598f3d9 L7).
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
O=${3:-$B_ROOT/exe54r_stage_b_out_v7_r2}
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

pid_has_run_id() {
  local pid="$1"
  local run_id="$2"
  local proc_root="${3:-/proc}"
  [ -n "$run_id" ] && [ -f "$proc_root/$pid/environ" ] || return 1
  local env_s
  env_s=$(read_proc_environ_spaces "$proc_root/$pid/environ")
  case " $env_s " in
    *" CTS_STAGE_B_RUN_ID=$run_id "*) return 0 ;;
    *) return 1 ;;
  esac
}

cmdline_has_out_dir() {
  local out_dir="$1"
  local cmdline="$2"
  [ -n "$out_dir" ] && [ -n "$cmdline" ] || return 1
  case "$cmdline" in
    *"$out_dir/"*|*"$out_dir "*) return 0 ;;
    *"$out_dir") return 0 ;;
    *) return 1 ;;
  esac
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
  if pid_has_ancestor "$pid" "$anc_pid" "$proc_root"; then
    return 0
  fi
  if pid_in_file "$pid" "$out_dir/owned_python_pids.list" && pid_has_run_id "$pid" "$run_id" "$proc_root"; then
    return 0
  fi
  return 1
}

# CC 598f3d9 L5 check right before sending SIGTERM:
# Must verify (1) PID is alive, (2) /proc/<pid>/cmdline contains this run's output folder ($O), AND
# (3) parent chain contains this launcher PID ($LAUNCHER_PID). If any is false, do NOT send SIGTERM and log.
verify_term_preconditions_cc_l5() {
  local pid="$1"
  local anc_pid="$2"
  local out_dir="$3"
  local proc_root="${4:-/proc}"
  local role="$5"
  local alive=0
  local has_out=0
  local has_anc=0
  local cmdline=""
  if [ -d "$proc_root/$pid" ]; then
    alive=1
    cmdline=$(read_proc_cmdline_spaces "$proc_root/$pid/cmdline")
    if cmdline_has_out_dir "$out_dir" "$cmdline"; then
      has_out=1
    fi
    if pid_has_ancestor "$pid" "$anc_pid" "$proc_root"; then
      has_anc=1
    fi
  fi
  if [ "$alive" -eq 1 ] && [ "$has_out" -eq 1 ] && [ "$has_anc" -eq 1 ]; then
    return 0
  fi
  echo "[SKIP_TERM] role=$role pid=$pid alive=$alive has_out_dir=$has_out has_launcher_ancestor=$has_anc cmd=${cmdline:0:120}"
  return 1
}

terminate_owned_children() {
  local caller_pid="${1:-${BASHPID:-$$}}"
  local proc_root="${2:-/proc}"
  local max_wait_sec="${3:-30}"
  local p
  local s
  local py_targets=()
  local wrap_targets=()
  local all_owned_to_wait=()
  local skipped_count=0
  local reparented_owned_count=0
  local seen=" "

  # 1. Inspect recorded Python child PIDs (CC 598f3d9 L5 + Codex 5411b82 L25-27).
  if [ -f "$O/owned_python_pids.list" ]; then
    for p in $(cat "$O/owned_python_pids.list" 2>/dev/null || true); do
      if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ] && [ "$p" != "$caller_pid" ] && [ "$p" != "$$" ] && [ "$p" != "${BASHPID:-$$}" ]; then
        case "$seen" in
          *" $p "*) ;;
          *)
            seen="$seen $p "
            if verify_term_preconditions_cc_l5 "$p" "$LAUNCHER_PID" "$O" "$proc_root" "python"; then
              py_targets+=("$p")
              all_owned_to_wait+=("$p")
            else
              skipped_count=$((skipped_count + 1))
              # Codex 5411b82 L27: if this skipped PID is still alive and is our own reparented child
              # (cmdline has $O/ and environ has CTS_STAGE_B_RUN_ID=$RUN_INSTANCE_ID), track it in all_owned_to_wait
              # so claim release is blocked if it remains alive!
              if [ -d "$proc_root/$p" ]; then
                local cmd_p
                cmd_p=$(read_proc_cmdline_spaces "$proc_root/$p/cmdline")
                if cmdline_has_out_dir "$O" "$cmd_p" && pid_has_run_id "$p" "$RUN_INSTANCE_ID" "$proc_root"; then
                  echo "[SKIP_TERM_REPARENTED_OWNED] pid=$p tracked_for_orphan_check=1"
                  reparented_owned_count=$((reparented_owned_count + 1))
                  all_owned_to_wait+=("$p")
                fi
              fi
            fi
            ;;
        esac
      fi
    done
  fi

  # 2. Inspect recorded shell wrapper PIDs and any remaining /proc descendants of LAUNCHER_PID.
  if [ -f "$O/owned_wrapper_pids.list" ]; then
    for p in $(cat "$O/owned_wrapper_pids.list" 2>/dev/null || true); do
      if [ -n "$p" ] && [ "$p" != "$LAUNCHER_PID" ] && [ "$p" != "$WATCHER_PID" ] && [ "$p" != "$caller_pid" ] && [ "$p" != "$$" ] && [ "$p" != "${BASHPID:-$$}" ]; then
        case "$seen" in
          *" $p "*) ;;
          *)
            seen="$seen $p "
            if verify_term_preconditions_cc_l5 "$p" "$LAUNCHER_PID" "$O" "$proc_root" "wrapper"; then
              wrap_targets+=("$p")
              all_owned_to_wait+=("$p")
            else
              skipped_count=$((skipped_count + 1))
              if [ -d "$proc_root/$p" ]; then
                local cmd_w
                cmd_w=$(read_proc_cmdline_spaces "$proc_root/$p/cmdline")
                if cmdline_has_out_dir "$O" "$cmd_w" && pid_has_run_id "$p" "$RUN_INSTANCE_ID" "$proc_root"; then
                  echo "[SKIP_TERM_REPARENTED_OWNED] pid=$p tracked_for_orphan_check=1"
                  reparented_owned_count=$((reparented_owned_count + 1))
                  all_owned_to_wait+=("$p")
                fi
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
          if pid_has_ancestor "$p" "$LAUNCHER_PID" "$proc_root"; then
            seen="$seen $p "
            if verify_term_preconditions_cc_l5 "$p" "$LAUNCHER_PID" "$O" "$proc_root" "descendant"; then
              wrap_targets+=("$p")
              all_owned_to_wait+=("$p")
            else
              skipped_count=$((skipped_count + 1))
            fi
          fi
          ;;
      esac
    fi
  done

  # 3. Re-verify CC 598f3d9 L5 right before each kill -TERM: Python children FIRST, then shell wrappers SECOND.
  local signaled_py=()
  local signaled_wrap=()
  if [ "${#py_targets[@]}" -gt 0 ]; then
    for p in "${py_targets[@]}"; do
      if verify_term_preconditions_cc_l5 "$p" "$LAUNCHER_PID" "$O" "$proc_root" "python_send"; then
        kill -TERM "$p" 2>/dev/null || true
        signaled_py+=("$p")
      else
        skipped_count=$((skipped_count + 1))
      fi
    done
  fi
  if [ "${#wrap_targets[@]}" -gt 0 ]; then
    for p in "${wrap_targets[@]}"; do
      if verify_term_preconditions_cc_l5 "$p" "$LAUNCHER_PID" "$O" "$proc_root" "wrapper_send"; then
        kill -TERM "$p" 2>/dev/null || true
        signaled_wrap+=("$p")
      else
        skipped_count=$((skipped_count + 1))
      fi
    done
  fi

  # 4. Poll up to max_wait_sec (30s) to confirm all owned children (signaled + reparented-owned) have terminated.
  local waited=0
  local alive_count=0
  while [ "$waited" -lt "$max_wait_sec" ]; do
    alive_count=0
    if [ "${#all_owned_to_wait[@]}" -gt 0 ]; then
      for p in "${all_owned_to_wait[@]}"; do
        if [ -d "$proc_root/$p" ]; then
          alive_count=$((alive_count + 1))
        fi
      done
    fi
    if [ "$alive_count" -eq 0 ]; then
      break
    fi
    sleep 1
    waited=$((waited + 1))
  done

  alive_count=0
  local alive_list=()
  if [ "${#all_owned_to_wait[@]}" -gt 0 ]; then
    for p in "${all_owned_to_wait[@]}"; do
      if [ -d "$proc_root/$p" ]; then
        alive_count=$((alive_count + 1))
        alive_list+=("$p")
      fi
    done
  fi

  echo "[TERMINATE_OWNED] caller=$caller_pid py_signaled=${#signaled_py[@]} wrap_signaled=${#signaled_wrap[@]} skipped=$skipped_count reparented_owned=$reparented_owned_count waited_s=$waited remaining_alive=$alive_count"
  if [ "$alive_count" -gt 0 ]; then
    ORPHAN_REMAINING=1
    echo "[ORPHAN_OWNED_CHILD] remaining_pids=${alive_list[*]:-} after ${waited}s" | tee "$O/ORPHAN_OWNED_CHILD.flag"
    return 1
  fi
  return 0
}

cleanup_and_release_claim() {
  local self_pid="${BASHPID:-$$}"
  local proc_root="${1:-/proc}"
  local max_wait_sec="${2:-30}"
  if [ "$OWNERSHIP_ACQUIRED" -ne 1 ]; then
    return 0
  fi
  if [ -n "$WATCHER_PID" ]; then
    kill "$WATCHER_PID" 2>/dev/null || true
  fi
  terminate_owned_children "$self_pid" "$proc_root" "$max_wait_sec"
  local term_rc=$?
  if [ "$term_rc" -ne 0 ] || [ "$ORPHAN_REMAINING" -eq 1 ] || [ -e "$O/ORPHAN_OWNED_CHILD.flag" ]; then
    echo "[FATAL] Owned child process remained alive after ${max_wait_sec}s wait; refusing to release $CLAIMS_FILE (CC a1724e38 sec 2 / 598f3d9)"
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
echo "=== EXE54R STAGE B V7_R2 AUTO $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) gpus=$GPU_UUID_CSV out=$O run_id=$RUN_INSTANCE_ID ==="

# CC 598f3d9 L6 (§3.4): Validate $O and mode BEFORE installing EXIT trap so fresh rejection NEVER calls cleanup_and_release_claim!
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

(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v7_r3_auto.txt) || fail "stage_b_v7_r3_auto SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing"

[ "$(sha256sum $ST21/enc_helpers.py | cut -d' ' -f1)" = "fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e" ] || fail "enc_helpers sha"
[ "$(sha256sum $ST21/g2v13_enc_zstar_run_r3.py | cut -d' ' -f1)" = "fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb" ] || fail "g2v13_r3 sha"
[ "$(sha256sum $ENC_REF | cut -d' ' -f1)" = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d" ] || fail "enc31 ref sha"
[ "$(sha256sum $ZSTAR_REF | cut -d' ' -f1)" = "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d" ] || fail "zstar31 ref sha"

AV=$(df -B1 --output=avail "$B_ROOT" | tail -n 1 | tr -d ' ')
echo "[DISK] avail_bytes=$AV min_required_bytes=10737418240"
[ "$AV" -ge 10737418240 ] || fail "disk avail < 10GiB (10737418240 bytes)"

# CC 598f3d9 L7 (§3.5): [N/A] is recorded as "process_info_status=unavailable_NA (프로세스 정보 확인 불가)", not 1 external process;
# when numeric_apps == 0, eligibility is determined by mem < 1024 MiB (< 1 GiB), no /proc/*/environ conflict, and CUDA availability on that UUID.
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
    if [ "$na_cnt" -gt 0 ] && [ "$a" -eq 0 ]; then
      p_status="unavailable_NA(프로세스_정보_확인_불가)"
    elif [ "$a" -gt 0 ]; then
      p_status="numeric_pids_present"
    else
      p_status="no_compute_processes"
    fi
    echo "[GPU_CHECK_PCI] index=$idx uuid=$u pci_bus_id=$bus mem_mib=$m numeric_apps=$a na_rows=$na_cnt process_info_status=$p_status"
    [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "GPU busy: $u (pci=$bus, mem=$m, numeric_apps=$a, process_info_status=$p_status)"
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
                if "exe54r_stage_b_server_v7_r3_auto.sh" in cmd:
                    continue
                print(f"[ENV_CONFLICT] pid={pid} uuid={u} idx={idx_str} cvd={val} cmd={cmd[:120]}")
                sys.exit(1)
print(f"[ENV_CHECK_OK] uuid={u} idx={idx_str} no_other_job_environ=True")
PYEOF
    CUDA_VISIBLE_DEVICES="$u" $PY - "$u" <<'PYEOF' || fail "torch.cuda.is_available() is False on $u (CC 122f783 sec 2.1 / 598f3d9 L7)"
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

# Background watcher covering all TARGET_UUIDS (CC d6db558 / a1724e38 sec 2 / 598f3d9)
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
      if printf '%s\n' "$q_out" | grep -q 'N/A'; then
        echo "[WATCHER_NA_INFO] cycle=$cycle uuid=$u process_info_status=unavailable_NA(프로세스_정보_확인_불가)" >> "$O/watcher_heartbeat.log"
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
    local shard_idx="$1"
    local shard_uuid="$2"
    local out_dir="$3"
    echo "$BASHPID" >> "$out_dir/owned_wrapper_pids.list"
    if [ -s "$out_dir/zstar_dev25_s$shard_idx.pt" ]; then
      [ -f "$out_dir/rc_dev25_s$shard_idx" ] && [ "$(cat "$out_dir/rc_dev25_s$shard_idx")" = "0" ] || return 1
      echo 1 > "$out_dir/reused_dev25_s$shard_idx"
      return 0
    fi
    echo 0 > "$out_dir/reused_dev25_s$shard_idx"
    (
      echo "$BASHPID" >> "$out_dir/owned_python_pids.list"
      exec env CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" CUDA_VISIBLE_DEVICES="$shard_uuid" nice -n 10 "$PY" -B "$ST21/g2v13_enc_zstar_run_r3.py" \
        --items "$out_dir/dev25_shard$shard_idx.json" \
        --enc "$out_dir/enc_dev25.pt" \
        --helper "$ST21/enc_helpers.py" \
        --out "$out_dir/zstar_dev25_s$shard_idx.pt" \
        --chunk 25
    ) >> "$out_dir/zstar_dev25_s$shard_idx.log" 2>&1 &
    local py_pid=$!
    echo "$py_pid" >> "$out_dir/owned_python_pids.list"
    wait "$py_pid"
    echo $? > "$out_dir/rc_dev25_s$shard_idx"
  }

  echo "[DEV25_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
  DEV25_PIDS=()
  for ((i=0; i<NUM_SHARDS; i++)); do
    run_dev25_deq "$i" "${TARGET_UUIDS[$i]}" "$O" &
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
    --out_json "$O/dev25_repro_server.json" > "$O/compare_dev25_server.json.log" 2>&1
  rc_cmp=$?
  cat "$O/compare_dev25_server.json.log"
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
  cat "$O/compare_dev25_server.json.log" 2>/dev/null || true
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
  local shard_idx="$1"
  local shard_uuid="$2"
  local out_dir="$3"
  echo "$BASHPID" >> "$out_dir/owned_wrapper_pids.list"
  if [ -s "$out_dir/zstarF_s$shard_idx.pt" ]; then
    [ -f "$out_dir/rc_F_s$shard_idx" ] && [ "$(cat "$out_dir/rc_F_s$shard_idx")" = "0" ] || return 1
    echo 1 > "$out_dir/reused_F_s$shard_idx"
    return 0
  fi
  echo 0 > "$out_dir/reused_F_s$shard_idx"
  (
    echo "$BASHPID" >> "$out_dir/owned_python_pids.list"
    exec env CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" CUDA_VISIBLE_DEVICES="$shard_uuid" nice -n 10 "$PY" -B "$ST21/g2v13_enc_zstar_run_r3.py" \
      --items "$out_dir/F_shard$shard_idx.json" \
      --enc "$out_dir/encF.pt" \
      --helper "$ST21/enc_helpers.py" \
      --out "$out_dir/zstarF_s$shard_idx.pt" \
      --chunk 50
  ) >> "$out_dir/zstarF_s$shard_idx.log" 2>&1 &
  local py_pid=$!
  echo "$py_pid" >> "$out_dir/owned_python_pids.list"
  wait "$py_pid"
  echo $? > "$out_dir/rc_F_s$shard_idx"
}

echo "[F_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
F_PIDS=()
for ((i=0; i<NUM_SHARDS; i++)); do
  run_f_deq "$i" "${TARGET_UUIDS[$i]}" "$O" &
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
echo "=== EXE54R STAGE B V7_R2 AUTO DONE $(date '+%F %T') ==="
"""


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    launcher_v7_r2_p = OUT_DIR / "exe54r_stage_b_server_v7_r3_auto.sh"
    write_lf(launcher_v7_r2_p, LAUNCHER_V7_R2_AUTO_SH)

    launcher_v6_p = STATUS7C_DIR / "exe54r_stage_b_server_v6_auto.sh"
    diff_launcher = "".join(
        difflib.unified_diff(
            launcher_v6_p.read_text(encoding="utf-8").splitlines(True),
            launcher_v7_r2_p.read_text(encoding="utf-8").splitlines(True),
            fromfile="exe54r_stage_b_server_v6_auto.sh",
            tofile="exe54r_stage_b_server_v7_r3_auto.sh",
        )
    )
    diff_launcher_p = OUT_DIR / "v6_auto_to_v7_r3_auto.diff"
    write_lf(diff_launcher_p, diff_launcher)

    merge_v4_p = STATUS7B_DIR / "merge_and_manifest_f1200_server_v4.py"
    stage_entries = [
        (sha256_file(STATUS5_STAGE / "F_ids.json"), "F_ids.json"),
        (sha256_file(STATUS5_STAGE / "dev25_ids.json"), "dev25_ids.json"),
        (sha256_file(STATUS5_STAGE / "enc31_latents_exe54r.py"), "enc31_latents_exe54r.py"),
        (sha256_file(STATUS5_STAGE / "compare_dev25_server.py"), "compare_dev25_server.py"),
        (sha256_file(merge_v4_p), "merge_and_manifest_f1200_server_v4.py"),
        (sha256_file(launcher_v7_r2_p), "exe54r_stage_b_server_v7_r3_auto.sh"),
    ]
    sums_txt = "".join(f"{h}  {name}\n" for h, name in stage_entries)
    sums_p = OUT_DIR / "SHA256SUMS_stage_b_v7_r3_auto.txt"
    write_lf(sums_p, sums_txt)

    # 1. Verify 0 NUL bytes and text escapes in v7_r2
    v7_bytes = launcher_v7_r2_p.read_bytes()
    nul_count = v7_bytes.count(b"\x00")
    assert nul_count == 0, f"Found {nul_count} NUL bytes in v7_r2"
    tr_octal_count = v7_bytes.count(b"tr '\\000' ' ' < ")
    py_hex_escape_count = v7_bytes.count(b'nul_sep = "\\x00"')
    assert tr_octal_count == 2 and py_hex_escape_count == 1, f"tr_octal_count={tr_octal_count}, py_hex_escape_count={py_hex_escape_count}"

    v7_txt = v7_bytes.decode("utf-8")
    bash_funcs_code = "pid_has_ancestor() {\n" + v7_txt.split("pid_has_ancestor() {\n", 1)[1].split("\nfail() {", 1)[0]

    # 2. CPU tests for Item 1 (§3.3 Ownership check right before SIGTERM + reparented owned child residual check)
    with tempfile.TemporaryDirectory(prefix="cts_v7r2_sec33_") as td:
        p = Path(td)
        proc_d = p / "proc"
        out_d = p / "out_v7_r2"
        out_d.mkdir(parents=True, exist_ok=True)
        claims_p = p / "GPU_CLAIMS.md"
        claims_p.write_bytes(b"## [CTS_EXE54R] claim\n- claimed_at: 2026-11-06T15:45:00+09:00\n")

        def make_proc(pid: int, ppid: int, cmd_items: list[str], env_items: list[str]) -> None:
            pd = proc_d / str(pid)
            pd.mkdir(parents=True, exist_ok=True)
            (pd / "status").write_bytes(f"Name:\ttest\nPid:\t{pid}\nPPid:\t{ppid}\n".encode("utf-8"))
            (pd / "cmdline").write_bytes(b"\x00".join(x.encode("utf-8") for x in cmd_items) + b"\x00")
            (pd / "environ").write_bytes(b"\x00".join(x.encode("utf-8") for x in env_items) + b"\x00")

        run_id = "exe54r_b_1000_777777"
        # Launcher 1000
        make_proc(1000, 1, ["bash", "/stage/exe54r_stage_b_server_v7_r2_auto.sh"], [f"CTS_STAGE_B_RUN_ID={run_id}"])
        # Positive wrapper 1010: alive + cmdline has $O + parent chain has 1000
        make_proc(
            1010,
            1000,
            ["bash", "/stage/exe54r_stage_b_server_v7_r2_auto.sh", "fresh", "GPU-1", out_d.as_posix()],
            [f"CTS_STAGE_B_RUN_ID={run_id}"],
        )
        # Positive Python 1020: alive + cmdline has $O/ + parent chain has 1000 (via 1010)
        make_proc(
            1020,
            1010,
            ["/home/shoon/system1_5/.venv/bin/python", "-B", "/stage/enc31_latents_exe54r.py", "--out", f"{out_d.as_posix()}/encF.pt"],
            [f"CTS_STAGE_B_RUN_ID={run_id}"],
        )
        # Negative 1 (foreign Python 7201 in owned_python_pids.list: PPid=9900, foreign cmdline /other/foreign_job.py)
        make_proc(
            7201,
            9900,
            ["python", "/other/foreign_job.py", "--out", "/other/job/out.pt"],
            ["CTS_STAGE_B_RUN_ID=foreign_run"],
        )
        # Negative 2 (foreign wrapper 7202 in owned_wrapper_pids.list: PPid=9900, foreign cmdline)
        make_proc(
            7202,
            9900,
            ["bash", "/other/foreign_wrapper.sh"],
            ["CTS_STAGE_B_RUN_ID=foreign_run"],
        )
        # Negative 3 (wrong output dir 7203 in owned_python_pids.list: PPid=1000, but cmdline has /other/out_dir/)
        make_proc(
            7203,
            1000,
            ["/home/shoon/system1_5/.venv/bin/python", "-B", "/stage/enc31_latents_exe54r.py", "--out", "/other/out_dir/encF.pt"],
            [f"CTS_STAGE_B_RUN_ID={run_id}"],
        )
        # Dead PID 7204 in owned_python_pids.list (does not exist in /proc)

        (out_d / "owned_python_pids.list").write_bytes(b"1020\n7201\n7203\n7204\n")
        (out_d / "owned_wrapper_pids.list").write_bytes(b"1010\n7202\n")

        sec33_sh = p / "test_sec33.sh"
        write_lf(
            sec33_sh,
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

# Case A: Clean termination of owned 1020 (Python first) -> 1010 (wrapper second), while skipping 7201, 7202, 7203, 7204!
KILL_ORDER=()
kill() {{
  if [ "$1" = "-TERM" ]; then
    KILL_ORDER+=("$2")
    rm -rf "$PROC/$2"
  fi
  return 0
}}
cleanup_and_release_claim "$PROC" 2
rc_a=$?
echo "SEC33_CASE_A rc=$rc_a order=${{KILL_ORDER[*]}} released_lines=$(grep -c 'released_at:' "$CLAIMS_FILE")"
[ "$rc_a" -eq 0 ] || exit 1
[ "${{KILL_ORDER[*]}}" = "1020 1010" ] || exit 1
[ "$(grep -c 'released_at:' "$CLAIMS_FILE")" -eq 1 ] || exit 1
# Foreign/wrong-out PIDs 7201, 7202, 7203 are untouched!
[ -d "$PROC/7201" ] && [ -d "$PROC/7202" ] && [ -d "$PROC/7203" ] || exit 1

# Case B (Codex 5411b82 L27): Reparented owned child 1025 (alive, cmdline has $O/, environ has $RUN_INSTANCE_ID, but PPid=1 so parent chain lacks 1000):
# - CC 598f3d9 L5: SIGTERM is NOT sent to 1025 (logged as [SKIP_TERM] and [SKIP_TERM_REPARENTED_OWNED]).
# - Codex 5411b82 L27: Because 1025 is still our alive owned child, cleanup_and_release_claim blocks claim release and exits 1!
mkdir -p "$PROC/1025"
printf 'Name:\\ttest\\nPid:\\t1025\\nPPid:\\t1\\n' > "$PROC/1025/status"
printf '/home/shoon/system1_5/.venv/bin/python\\0-B\\0/st21/g2v13_enc_zstar_run_r3.py\\0--out\\0%s/zstarF_s0.pt\\0' "$O" > "$PROC/1025/cmdline"
printf 'CTS_STAGE_B_RUN_ID=%s\\0' "$RUN_INSTANCE_ID" > "$PROC/1025/environ"
printf '1025\\n7201\\n' > "$O/owned_python_pids.list"
printf '7202\\n' > "$O/owned_wrapper_pids.list"
CLAIM_APPENDED=1
ORPHAN_REMAINING=0
rm -f "$O/ORPHAN_OWNED_CHILD.flag"
KILL_ORDER_B=()
kill() {{
  if [ "$1" = "-TERM" ]; then
    KILL_ORDER_B+=("$2")
  fi
  return 0
}}
cleanup_and_release_claim "$PROC" 2
rc_b=$?
echo "SEC33_CASE_B rc=$rc_b signals_sent=${{#KILL_ORDER_B[@]}} flag_exists=$([ -f "$O/ORPHAN_OWNED_CHILD.flag" ] && echo 1 || echo 0) released_lines=$(grep -c 'released_at:' "$CLAIMS_FILE")"
[ "$rc_b" -eq 1 ] || exit 1
[ "${{#KILL_ORDER_B[@]}}" -eq 0 ] || exit 1
[ -f "$O/ORPHAN_OWNED_CHILD.flag" ] || exit 1
[ "$(grep -c 'released_at:' "$CLAIMS_FILE")" -eq 1 ] || exit 1
""",
        )
        p_syn = subprocess.run([str(GIT_BASH), "-n", str(launcher_v7_r2_p)], capture_output=True, text=True)
        assert p_syn.returncode == 0, f"bash -n failed: {p_syn.stderr}"

        p_33 = subprocess.run([str(GIT_BASH), str(sec33_sh)], capture_output=True, text=True)
        assert p_33.returncode == 0, f"sec33 failed rc={p_33.returncode}:\n{p_33.stdout}\n{p_33.stderr}"
        sec33_lines = [ln.strip() for ln in p_33.stdout.strip().splitlines() if ln.strip()]

    # 3. CPU tests for Item 2 (§3.4 Fresh mode rejection vs fresh new dir acceptance, CC 598f3d9 L6)
    top_section = "OWNERSHIP_ACQUIRED=0\n" + v7_txt.split("OWNERSHIP_ACQUIRED=0\n", 1)[1].split(
        "(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v7_r3_auto.txt)", 1
    )[0]
    with tempfile.TemporaryDirectory(prefix="cts_v7r2_sec34_") as td2:
        p2 = Path(td2)
        existing_o = p2 / "existing_out_v7_r2"
        existing_o.mkdir(parents=True, exist_ok=True)
        (existing_o / "owned_python_pids.list").write_bytes(b"5555\n")
        claims2 = p2 / "GPU_CLAIMS.md"
        claims2.write_bytes(b"## existing claim\n")
        claims2_sha_before = sha256_file(claims2)

        # Negative case: fresh mode with existing $O -> fails with rc=1 BEFORE trap installation; cleanup_and_release_claim is NEVER called!
        sec34_neg_sh = p2 / "test_sec34_neg.sh"
        write_lf(
            sec34_neg_sh,
            f"""#!/usr/bin/env bash
set -uo pipefail
MODE=fresh
GPU_UUID_CSV="GPU-9410691f-6857-1642-ec7c-7596970e2f48"
OLD_FAILED_O="/old1"
OLD_V5_O="/old5"
OLD_V6_O="/old6"
O="{existing_o.as_posix()}"
CLAIMS_FILE="{claims2.as_posix()}"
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
CLEANUP_CALLED=0
cleanup_and_release_claim() {{
  CLEANUP_CALLED=1
  echo "ERROR_CLEANUP_SHOULD_NOT_BE_CALLED"
}}
{top_section}
""",
        )
        p_34_neg = subprocess.run([str(GIT_BASH), str(sec34_neg_sh)], capture_output=True, text=True)
        assert p_34_neg.returncode == 1
        assert "ERROR_CLEANUP_SHOULD_NOT_BE_CALLED" not in p_34_neg.stdout
        assert "output dir already exists in fresh mode" in p_34_neg.stdout
        assert sorted(x.name for x in existing_o.iterdir()) == ["owned_python_pids.list"]
        assert sha256_file(claims2) == claims2_sha_before

        # Positive case: fresh mode with non-existent $O -> creates $O, sets OWNERSHIP_ACQUIRED=1, and installs trap!
        new_o = p2 / "new_out_v7_r2"
        sec34_pos_sh = p2 / "test_sec34_pos.sh"
        write_lf(
            sec34_pos_sh,
            f"""#!/usr/bin/env bash
set -uo pipefail
MODE=fresh
GPU_UUID_CSV="GPU-9410691f-6857-1642-ec7c-7596970e2f48"
OLD_FAILED_O="/old1"
OLD_V5_O="/old5"
OLD_V6_O="/old6"
O="{new_o.as_posix()}"
CLAIMS_FILE="{claims2.as_posix()}"
LAUNCHER_PID=2001
RUN_INSTANCE_ID="exe54r_b_2001_1"
FORBIDDEN_U0=GPU-71be98b0-6b81-9257-c622-97dc97d46480
FORBIDDEN_U2=GPU-c81311d8-d210-3857-843e-bb38d24771e1
ALLOWED_U1=GPU-9410691f-6857-1642-ec7c-7596970e2f48
ALLOWED_U3=GPU-a9fed959-7113-e747-dac4-a515ac50c160
ALLOWED_U4=GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5
ALLOWED_U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
ALLOWED_U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
ALLOWED_U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
mkdir() {{
  command mkdir -p "${{@: -1}}"
}}
{top_section}
trap 'cleanup_and_release_claim "{(p2 / "empty_proc").as_posix()}" 2 || exit 1' EXIT
echo "FRESH_POS_ACQUIRED=$OWNERSHIP_ACQUIRED dir_exists=$([ -d "$O" ] && echo 1 || echo 0)"
""",
        )
        p_34_pos = subprocess.run([str(GIT_BASH), str(sec34_pos_sh)], capture_output=True, text=True)
        assert p_34_pos.returncode == 0, f"sec34_pos failed rc={p_34_pos.returncode}:\n{p_34_pos.stdout}\n{p_34_pos.stderr}"
        assert "FRESH_POS_ACQUIRED=1 dir_exists=1" in p_34_pos.stdout
        assert "[TERMINATE_OWNED]" in p_34_pos.stdout

    # 4. CPU tests for Item 3 (§3.5 `[N/A]` process info handling & eligibility rule, CC 598f3d9 L7)
    # Extract the exact check_gpus_and_log_pci bash function from v7_r2 script bytes and run 3 cases:
    # - Case 1 (Positive): nvidia-smi returns `[N/A]`, mem=19 MiB (<1024), no environ conflict, CUDA available=True -> passes!
    # - Case 2 (Negative - CUDA False): nvidia-smi returns `[N/A]`, mem=19 MiB (<1024), no environ conflict, CUDA available=False -> rejected!
    # - Case 3 (Negative - Numeric PID busy): nvidia-smi returns numeric PID `357229`, mem=32402 MiB -> rejected!
    check_gpus_code = "check_gpus_and_log_pci() {\n" + v7_txt.split("check_gpus_and_log_pci() {\n", 1)[1].split(
        "\ncheck_gpus_and_log_pci\n", 1
    )[0]
    sec35_cases = []
    with tempfile.TemporaryDirectory(prefix="cts_v7r2_sec35_") as td3:
        p3 = Path(td3)
        proc3 = p3 / "proc"
        proc3.mkdir(parents=True, exist_ok=True)
        for cname, mem_val, apps_out, cuda_ok, exp_rc in [
            ("na_mem19_cuda_true_eligible", 19, "[N/A]", 1, 0),
            ("na_mem19_cuda_false_rejected", 19, "[N/A]", 0, 1),
            ("numeric_pid_mem32402_busy_rejected", 32402, "357229", 1, 1),
        ]:
            c_sh = p3 / f"test_{cname}.sh"
            # Replace "/proc" with "$PROC_MOCK" in check_gpus_code for isolated testing
            check_gpus_code_mock = check_gpus_code.replace('"/proc"', '"$PROC_MOCK"')
            write_lf(
                c_sh,
                f"""#!/usr/bin/env bash
set -uo pipefail
TARGET_UUIDS=("GPU-9410691f-6857-1642-ec7c-7596970e2f48")
LAUNCHER_PID=3000
PROC_MOCK="{proc3.as_posix()}"
PY="{Path( subprocess.__file__ ).resolve().parent.parent / 'python.exe'}"
fail() {{ echo "[FATAL] $*"; exit 1; }}
nvidia-smi() {{
  case "$*" in
    *pci.bus_id*) echo "00000000:1B:00.0" ;;
    *index*) echo "1" ;;
    *memory.used*) echo "{mem_val}" ;;
    *--query-compute-apps=pid*) echo "{apps_out}" ;;
  esac
  return 0
}}
# Mock python so the first call (environ check) runs real Python and the second call (torch.cuda.is_available) returns cuda_ok
CALL_CNT_FILE="{(p3 / f'cnt_{cname}').as_posix()}"
echo 0 > "$CALL_CNT_FILE"
py_mock() {{
  local c=$(cat "$CALL_CNT_FILE")
  c=$((c + 1))
  echo "$c" > "$CALL_CNT_FILE"
  if [ "$c" -eq 1 ]; then
    "{Path(subprocess.__file__).resolve().parent.parent.as_posix()}/python.exe" "$@"
  else
    cat >/dev/null
    if [ "{cuda_ok}" -eq 1 ]; then
      echo "[CUDA_AVAIL_CHECK] uuid=$2 cuda_is_available=True"
      return 0
    else
      echo "[CUDA_AVAIL_CHECK] uuid=$2 cuda_is_available=False"
      return 1
    fi
  fi
}}
PY=py_mock
{check_gpus_code_mock}
check_gpus_and_log_pci
echo "CLAIMED_INDICES_CSV=$CLAIMED_INDICES_CSV"
""",
            )
            p_35 = subprocess.run([str(GIT_BASH), str(c_sh)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            assert p_35.returncode == exp_rc, f"sec35 {cname} rc={p_35.returncode}, expected {exp_rc}:\n{p_35.stdout}\n{p_35.stderr}"
            sec35_cases.append(
                {
                    "case": cname,
                    "mem_mib": mem_val,
                    "compute_apps_raw": apps_out,
                    "cuda_is_available": bool(cuda_ok),
                    "rc": p_35.returncode,
                    "expected_rc": exp_rc,
                    "stdout": [ln.strip() for ln in p_35.stdout.strip().splitlines() if ln.strip()],
                }
            )

    selftest_out = {
        "status": "OK",
        "elapsed_seconds": round(time.time() - t0, 3),
        "launcher_v7_r2_sha256": sha256_file(launcher_v7_r2_p),
        "launcher_v7_r2_bytes": len(v7_bytes),
        "launcher_v7_r2_lines": len(v7_txt.splitlines()),
        "launcher_v7_r2_nul_byte_count": nul_count,
        "launcher_v7_r2_tr_octal_escape_count": tr_octal_count,
        "launcher_v7_r2_py_hex_escape_count": py_hex_escape_count,
        "diff_v6_to_v7_r2_sha256": sha256_file(diff_launcher_p),
        "stage_sums_v7_r2_sha256": sha256_file(sums_p),
        "sec33_ownership_before_term": {
            "clean_case_rc": 0,
            "clean_case_signaled_order": "1020 1010",
            "clean_case_skipped_unowned_count": 4,
            "reparented_owned_case_rc": 1,
            "reparented_owned_signals_sent": 0,
            "reparented_owned_blocks_claim_release": True,
            "stdout_lines": sec33_lines,
        },
        "sec34_fresh_reject_no_cleanup": {
            "existing_dir_reject_rc": p_34_neg.returncode,
            "existing_dir_cleanup_called": False,
            "existing_dir_files_untouched": True,
            "existing_dir_claims_untouched": True,
            "new_dir_accept_rc": p_34_pos.returncode,
            "new_dir_ownership_acquired": 1,
            "neg_stdout": [ln.strip() for ln in p_34_neg.stdout.strip().splitlines() if ln.strip()],
            "pos_stdout": [ln.strip() for ln in p_34_pos.stdout.strip().splitlines() if ln.strip()],
        },
        "sec35_na_and_cuda_eligibility": {
            "case_count": len(sec35_cases),
            "accepted_count": sum(1 for c in sec35_cases if c["rc"] == 0),
            "rejected_count": sum(1 for c in sec35_cases if c["rc"] != 0),
            "cases": sec35_cases,
        },
        "new_fresh_output_dir": "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v7_r2",
    }
    write_lf(
        OUT_DIR / "stage_b_v7_r2_selftest.json",
        json.dumps(selftest_out, indent=2, ensure_ascii=False) + "\n",
    )
    summary_line = json.dumps(
        {
            "status": "OK",
            "launcher_v7_r2_sha256": selftest_out["launcher_v7_r2_sha256"],
            "nul_bytes": nul_count,
            "sec33_order": "1020 1010 (4 unowned skipped; reparented owned skips TERM & blocks claim release)",
            "sec34_fresh_reject": "cleanup_called=False, claims_untouched=True",
            "sec35_na_cases": "1 accept (mem<1GiB & cuda=True) / 2 reject (cuda=False, numeric_pid)",
        },
        ensure_ascii=False,
    )
    write_lf(OUT_DIR / "stage_b_v7_r2_selftest.log", summary_line + "\n")
    print(summary_line)


if __name__ == "__main__":
    main()
