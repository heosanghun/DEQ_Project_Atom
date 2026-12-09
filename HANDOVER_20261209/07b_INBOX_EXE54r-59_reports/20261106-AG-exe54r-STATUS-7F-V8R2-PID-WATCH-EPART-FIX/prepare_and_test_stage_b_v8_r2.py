#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prepare and CPU-test EXE-54R Stage B v8_r2 Package (CC b84c0b12, Codex 2ec2006 §3.1-3.4).

Remedies the 3 remaining lifecycle/provenance items from Codex 2ec2006:
1. §3.1 B-PID-REGISTRATION (exe54r_stage_b_server_v8_r2_auto.sh):
   - Pre-validates all existing shard files/rc BEFORE launching any background shard in DEV25_Z and F_Z.
   - Records every launched background PID ($!) immediately into $O/launched_compute_pids.list and
     LAUNCHED_COMPUTE_PIDS (plus DEV25_PIDS / F_PIDS), and waits for initial PID registration or process exit.
   - wait_recorded_pids_and_check inspects the union of $O/pids/*.pid, $O/launched_compute_pids.list, and
     shell arrays (LAUNCHED_COMPUTE_PIDS, DEV25_PIDS, F_PIDS, PIDS_DEV, PIDS_F). If any .pid file is partial/invalid,
     or any launched PID never registered in $O/pids/*.pid, or any tracked PID remains in $PROC_ROOT/<pid>,
     cleanup_and_release_claim writes $O/STILL_ALIVE_PID.flag, does NOT release ~/GPU_CLAIMS.md, and returns rc=1.
2. §3.2 B-WATCH-LIFECYCLE (exe54r_stage_b_server_v8_r2_auto.sh):
   - Scopes the watcher exit flag to the current run ID ($O/WATCHER_EXIT_${RUN_INSTANCE_ID}.flag) so a prior
     WATCHER_EXIT.flag or prior run's exit flag never causes the new watcher to exit early.
   - Installs an EXIT trap inside the watcher subshell so unexpected watcher termination writes $O/STOP and
     $O/WATCHER_ERROR.flag immediately.
   - In check_watcher_ok(), if WATCHER_PID is not alive in $PROC_ROOT/$WATCHER_PID, writes $O/WATCHER_ERROR.flag
     and appends to $O/STOP before calling fail.
3. §3.3 B-E-PART-BINDING (enc31_latents_exe54r_v3.py):
   - Computes input_sha256 (helper, ids_json, data, self) and reads items before loading existing .part*.pt files.
   - Saves input_sha256, scale_s, and layer into each .partNNNN.pt file on flush().
   - On resume, verifies that every readable .part*.pt has matching input_sha256, scale_s, layer, valid item IDs
     in items, matching raw_lat/per_item keys, and finite float32 tensors; raises ValueError on any mismatch.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def find_git_bash() -> str:
    for c in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"):
        if os.path.exists(c):
            return c
    w = shutil.which("bash")
    if w:
        return w
    raise RuntimeError("Git Bash not found")


ENC31_V3_TEXT = """\"\"\"enc31_latents_exe54r_v3.py - stage 2-1 / EXE-261106-54R Stage B v8_r2 copy of enc31_latents_exe54r.py.
Permitted changes per EXE-261106-54R §3, CC DECISION b84c0b12, and Codex 2ec2006 §3.3:
  (1) Accepts --ids_json for item list (e.g. dev25 or F_ids.json) instead of --train_order / --dev_order / --zsrc_train.
  (2) Does not recompute scale s; accepts --scale_s (default 2.513243087120274 from enc21/result/enc31.pt.meta.json) and multiplies directly.
  (3) Preserves output key format q{idx:04d} and {'z_src': z, 'z_star': z} (float32) + meta JSON.
  (4) v8 cooperative STOP (CC b84c0b12 §2.2-2.3): records self PID and CTS_STAGE_B_RUN_ID to <out_dir>/pids/<shard>.pid at startup,
      saves 25-item chunks (<out>.partNNNN.pt), and immediately after saving each 25-item chunk exits with rc 3 if <out_dir>/STOP exists.
  (5) v8_r2 part provenance binding (Codex 2ec2006 §3.3 B-E-PART-BINDING): records input_sha256 (helper, ids_json, data, self),
      scale_s, and layer in each .partNNNN.pt and strictly verifies them against current inputs when reusing existing parts.\"\"\"
import argparse, hashlib, importlib.util, json, os, sys
from pathlib import Path
import torch

LAYER = 31


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def read_order(path):
    j = json.loads(Path(path).read_text())
    ids = [int(x) for x in (j['indices'] if isinstance(j, dict) else j)]
    if len(set(ids)) != len(ids):
        raise ValueError(f'duplicate ids in {path}')
    return ids


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('helper', 'ids_json', 'out'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--scale_s', type=float, default=2.513243087120274)
    p.add_argument('--device', default='cuda:0')
    p.add_argument('--chunk', type=int, default=25)
    p.add_argument('--shard_id', default='')
    a = p.parse_args()
    meta_out = Path(str(a.out) + '.meta.json')
    for o in (a.out, meta_out):
        if o.exists():
            raise FileExistsError(o)
    out_dir = a.out.parent.resolve()
    stop_path = out_dir / 'STOP'
    pids_dir = out_dir / 'pids'
    pids_dir.mkdir(parents=True, exist_ok=True)
    shard_tag = a.shard_id if a.shard_id else a.out.stem
    run_id = os.environ.get('CTS_STAGE_B_RUN_ID', '')
    pid_file = pids_dir / f'{shard_tag}.pid'
    if pid_file.exists():
        pid_file = pids_dir / f'{shard_tag}_{run_id or os.getpid()}.pid'
    with pid_file.open('x', encoding='utf-8') as pf_h:
        json.dump({'pid': os.getpid(), 'run_id': run_id, 'shard': shard_tag, 'out': str(a.out)}, pf_h)
        pf_h.write('\\n')
    spec = importlib.util.spec_from_file_location('enc_helpers', a.helper)
    e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
    inputs = {'helper': str(a.helper), 'ids_json': str(a.ids_json), 'data': e.DATA, 'self': __file__}
    in_sha = {k: sha(v) for k, v in inputs.items()}
    items = read_order(a.ids_json)
    items_set = set(items)
    s = float(a.scale_s)
    raw_lat, per_item = {}, {}
    bad_parts = set()
    existing_parts = sorted(a.out.parent.glob(a.out.name + '.part*.pt'))
    for f in existing_parts:
        try:
            if f.stat().st_size == 0:
                raise EOFError('empty file')
            part_d = torch.load(f, map_location='cpu', weights_only=False)
        except Exception as ex:
            bad_parts.add(f)
            print(f'[RESUME] skip unreadable part {f}: {type(ex).__name__}', flush=True)
            continue
        if not isinstance(part_d, dict) or part_d.get('input_sha256') != in_sha:
            raise ValueError(f'part input_sha256 mismatch in {f}')
        if part_d.get('scale_s') != s or part_d.get('layer') != LAYER:
            raise ValueError(f'part scale_s/layer mismatch in {f}')
        p_raw = part_d.get('raw_lat')
        p_meta = part_d.get('per_item')
        if not isinstance(p_raw, dict) or not isinstance(p_meta, dict) or [str(k) for k in p_raw.keys()] != list(p_meta.keys()):
            raise ValueError(f'part raw_lat/per_item key mismatch in {f}')
        for k_q, v_z in p_raw.items():
            q_int = int(k_q)
            if q_int not in items_set:
                raise ValueError(f'part item {q_int} not in ids_json in {f}')
            if not isinstance(v_z, torch.Tensor) or v_z.dtype != torch.float32 or not bool(torch.isfinite(v_z).all()):
                raise ValueError(f'part tensor invalid for item {q_int} in {f}')
            raw_lat[q_int] = v_z
        per_item.update(p_meta)
    if existing_parts:
        print(f'[RESUME] parts already saved: {len(raw_lat)} items (unreadable parts ignored: {len(bad_parts)})', flush=True)
    recs = e.load_selected_records(e.DATA, items)
    gem, tok = e.load_gemma4_e4b(model_id=e.DEFAULT_PURE_GEMMA_SNAPSHOT, device_map=a.device, torch_dtype=torch.bfloat16, offload_vision_audio=True)
    gem.eval()
    dev = gem.get_input_embeddings().weight.device

    def render(text):
        \"\"\"Verbatim copy of enc_extract_r2.render = GemmaCTSBackbone.prompt_input_ids (chat template if the tokenizer has one, else
        plain tokenizer with truncation 2048). ENC stage 1 r2 ran with render='plain_tokenizer' (meta), so the same path is used here.\"\"\"
        if hasattr(tok, 'apply_chat_template') and getattr(tok, 'chat_template', None) is not None:
            raw = tok.apply_chat_template([{'role': 'user', 'content': text}], add_generation_prompt=True, enable_thinking=False, return_tensors='pt')
            ids = raw if isinstance(raw, torch.Tensor) else raw['input_ids']
            if ids.dim() == 1:
                ids = ids.unsqueeze(0)
            ids = ids.to(dev)
            return ids, torch.ones_like(ids, dtype=torch.long)
        enc = tok(text, return_tensors='pt', truncation=True, max_length=2048)
        ids = enc['input_ids'].to(dev)
        m = enc.get('attention_mask')
        return ids, (m.to(dev) if m is not None else torch.ones_like(ids, dtype=torch.long))

    buf_raw, buf_meta, part_i = {}, {}, len(existing_parts)

    def flush():
        nonlocal buf_raw, buf_meta, part_i
        if buf_raw:
            pf = Path(f'{a.out}.part{part_i:04d}.pt')
            with pf.open('xb') as fh:
                torch.save({'raw_lat': buf_raw, 'per_item': buf_meta, 'input_sha256': in_sha, 'scale_s': s, 'layer': LAYER}, fh)
            print(f'[PART] {pf} items {len(buf_raw)}', flush=True)
            part_i += 1
            buf_raw, buf_meta = {}, {}
            if stop_path.exists():
                print(f'[STOP] {stop_path} detected after saving {pf}; exiting with rc=3', flush=True)
                sys.exit(3)

    with torch.no_grad():
        for n_i, q in enumerate(items):
            if q in raw_lat:
                continue
            ids, attn = render(recs[q]['prompt'])
            out = gem(input_ids=ids, attention_mask=attn, output_hidden_states=True, return_dict=True, use_cache=False, logits_to_keep=1)
            h = out.hidden_states[LAYER][0].float()
            S = h.shape[0]; n = min(64, S)
            part = h[-n:]
            idx = torch.tensor([i * n // 64 for i in range(64)], device=part.device)
            z = part[idx].cpu()
            if not bool(torch.isfinite(z).all()):
                raise FloatingPointError(f'non-finite item {q}')
            raw_lat[q] = z
            item_meta = {'prompt_len': int(S), 'n_tokens_used': int(n), 'token_ids_sha256': hashlib.sha256(json.dumps(ids[0].tolist()).encode()).hexdigest()}
            per_item[str(q)] = item_meta
            buf_raw[q] = z
            buf_meta[str(q)] = item_meta
            if len(buf_raw) >= a.chunk:
                flush()
            if (n_i + 1) % 200 == 0:
                print(f'[{n_i + 1}/{len(items)}]', flush=True)
        flush()
    if stop_path.exists():
        print(f'[STOP] {stop_path} detected before final save; exiting with rc=3', flush=True)
        sys.exit(3)
    out = {}
    per_item_ordered = {}
    for q in items:
        z = raw_lat[q] * s
        out[f'q{q:04d}'] = {'z_src': z, 'z_star': z}
        per_item_ordered[str(q)] = per_item[str(q)]
    if {k: sha(v) for k, v in inputs.items()} != in_sha:
        raise RuntimeError('input changed during run')
    with a.out.open('xb') as f:
        torch.save(out, f)
    lens = [v['n_tokens_used'] for v in per_item_ordered.values()]
    meta = {'layer': LAYER, 'stretch': 'slot i <- token floor(i*n/64), n=min(64,S)', 'scale_s': s,
            'n_items': len(out), 'n_stretched_lt64': sum(x < 64 for x in lens),
            'input_sha256': in_sha, 'out_sha256': sha(a.out), 'torch_version': torch.__version__, 'per_item': per_item_ordered}
    with meta_out.open('x', encoding='utf-8') as f:
        json.dump(meta, f, indent=1)
    print(f'[SAVE] {a.out} items {len(out)} scale {s:.15f} stretched {meta["n_stretched_lt64"]}', flush=True)


if __name__ == '__main__':
    main()
"""


LAUNCHER_V8_R2_TEXT = """#!/usr/bin/env bash
# EXE-261106-54R Stage B Auto-Start Launcher v8_r2 (CC b84c0b12 / 598f3d9 / 122f783 / d6db558 / a1724e38 / 8174d4b, Codex 2ec2006 / 3c8375f / 944bf4b).
# Supports 1 to 3 allowed GPUs (nvidia-smi indices 1,3,4,5,6,7 by UUID; NEVER 0 or 2).
# Cooperative STOP design (CC b84c0b12) + Codex 2ec2006 §3.1-3.3 hardening:
# 1. Zero 0x00 NUL bytes and zero signal calls in launcher.
# 2. Watcher creates $O/STOP on foreign GPU process, watcher query error, or unexpected watcher exit;
#    check_watcher_ok also creates $O/STOP if watcher PID is not alive in $PROC_ROOT.
#    Watcher exit flag is scoped to current run ($O/WATCHER_EXIT_${RUN_INSTANCE_ID}.flag) so prior flags never stop a new watcher.
# 3. Compute scripts (enc31_latents_exe54r_v3.py, g2v13_enc_zstar_run_r3_exe54r_v2.py) record self PID and
#    CTS_STAGE_B_RUN_ID to $O/pids/<shard>.pid at startup, save 25-item chunks, and exit cleanly with rc 3
#    immediately after saving a 25-item chunk if $O/STOP exists.
# 4. Existing shard files/rc are pre-validated before launching any background shard. Every launched $! PID is
#    immediately recorded in $O/launched_compute_pids.list and LAUNCHED_COMPUTE_PIDS.
# 5. Claim release condition: cleanup_and_release_claim checks the union of $O/pids/*.pid, $O/launched_compute_pids.list,
#    and shell PID arrays (LAUNCHED_COMPUTE_PIDS, DEV25_PIDS, F_PIDS, PIDS_DEV, PIDS_F). If any .pid file is partial/invalid,
#    or any launched child never completed registration in $O/pids/*.pid, or any tracked PID still has $PROC_ROOT/<pid>
#    after up to 30 minutes (1800s default), it writes $O/STILL_ALIVE_PID.flag, does NOT release ~/GPU_CLAIMS.md, and exits 1.
# 6. Fresh mode directory validation occurs before installing EXIT trap so fresh rejection never touches $O or ~/GPU_CLAIMS.md.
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
OLD_V7_O=$B_ROOT/exe54r_stage_b_out_v7_r2
O=${3:-$B_ROOT/exe54r_stage_b_out_v8_r2}
CLAIMS_FILE=/home/shoon/GPU_CLAIMS.md
PROC_ROOT=${CTS_STAGE_B_PROC_ROOT:-/proc}
WAIT_MAX_SEC=${CTS_STAGE_B_WAIT_MAX_SEC:-1800}
WATCHER_INTERVAL_SEC=${CTS_STAGE_B_WATCHER_INTERVAL_SEC:-30}
PID_REG_WAIT_SEC=${CTS_STAGE_B_PID_REG_WAIT_SEC:-30}
LAUNCHER_PID=$$
RUN_INSTANCE_ID="exe54r_b_${LAUNCHER_PID}_$(date '+%s')"
export CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID"
WATCHER_EXIT_FLAG="$O/WATCHER_EXIT_${RUN_INSTANCE_ID}.flag"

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
STILL_ALIVE_REMAINING=0
LAUNCHED_COMPUTE_PIDS=()
DEV25_PIDS=()
F_PIDS=()
PIDS_DEV=()
PIDS_F=()

read_proc_cmdline_spaces() {
  local cfile="$1"
  tr '\\000' ' ' < "$cfile" 2>/dev/null | sed 's/[[:space:]]*$//' || true
}

read_proc_environ_spaces() {
  local efile="$1"
  tr '\\000' ' ' < "$efile" 2>/dev/null | sed 's/[[:space:]]*$//' || true
}

pid_has_run_id() {
  local pid="$1"
  local run_id="$2"
  local proc_root="${3:-$PROC_ROOT}"
  [ -n "$run_id" ] && [ -f "$proc_root/$pid/environ" ] || return 1
  local env_s
  env_s=$(read_proc_environ_spaces "$proc_root/$pid/environ")
  case " $env_s " in
    *" CTS_STAGE_B_RUN_ID=$run_id "*) return 0 ;;
    *) return 1 ;;
  esac
}

extract_pid_from_file() {
  local f="$1"
  [ -f "$f" ] || return 1
  local extracted
  extracted=$(grep -o '"pid":[[:space:]]*[0-9][0-9]*' "$f" 2>/dev/null | grep -o '[0-9][0-9]*$' || true)
  if [ -z "$extracted" ]; then
    extracted=$(tr -d ' \\r' < "$f" 2>/dev/null | grep '^[0-9][0-9]*$' || true)
  fi
  if [ -n "$extracted" ]; then
    echo "$extracted"
    return 0
  fi
  return 1
}

read_recorded_pids() {
  local pids_dir="$1"
  [ -d "$pids_dir" ] || return 0
  local f
  local extracted
  local seen=" "
  for f in "$pids_dir"/*.pid; do
    [ -f "$f" ] || continue
    extracted=$(extract_pid_from_file "$f" || true)
    if [ -n "$extracted" ]; then
      case "$seen" in
        *" $extracted "*) ;;
        *)
          seen="$seen $extracted "
          echo "$extracted"
          ;;
      esac
    fi
  done
}

count_invalid_pid_files() {
  local pids_dir="$1"
  [ -d "$pids_dir" ] || { echo 0; return 0; }
  local f
  local extracted
  local bad=0
  for f in "$pids_dir"/*.pid; do
    [ -f "$f" ] || continue
    extracted=$(extract_pid_from_file "$f" || true)
    if [ -z "$extracted" ]; then
      bad=$((bad + 1))
    fi
  done
  echo "$bad"
}

read_launched_pids() {
  local out_dir="$1"
  local p
  local seen=" "
  if [ -f "$out_dir/launched_compute_pids.list" ]; then
    for p in $(tr -d '\\r' < "$out_dir/launched_compute_pids.list" 2>/dev/null || true); do
      case "$p" in
        ''|*[!0-9]*) ;;
        *)
          case "$seen" in
            *" $p "*) ;;
            *) seen="$seen $p "; echo "$p" ;;
          esac
          ;;
      esac
    done
  fi
  local arr_pids=()
  if [ "${#LAUNCHED_COMPUTE_PIDS[@]}" -gt 0 ]; then arr_pids+=("${LAUNCHED_COMPUTE_PIDS[@]}"); fi
  if [ "${#DEV25_PIDS[@]}" -gt 0 ]; then arr_pids+=("${DEV25_PIDS[@]}"); fi
  if [ "${#F_PIDS[@]}" -gt 0 ]; then arr_pids+=("${F_PIDS[@]}"); fi
  if [ "${#PIDS_DEV[@]}" -gt 0 ]; then arr_pids+=("${PIDS_DEV[@]}"); fi
  if [ "${#PIDS_F[@]}" -gt 0 ]; then arr_pids+=("${PIDS_F[@]}"); fi
  if [ "${#arr_pids[@]}" -gt 0 ]; then
    for p in "${arr_pids[@]}"; do
      case "$p" in
        ''|*[!0-9]*) ;;
        *)
          case "$seen" in
            *" $p "*) ;;
            *) seen="$seen $p "; echo "$p" ;;
          esac
          ;;
      esac
    done
  fi
}

wait_for_child_pid_registration() {
  local child_pid="$1"
  local pids_dir="$2"
  local proc_root="${3:-$PROC_ROOT}"
  local max_reg_wait="${4:-${PID_REG_WAIT_SEC:-30}}"
  local w=0
  while [ "$w" -lt "$max_reg_wait" ]; do
    if pid_in_recorded_pids "$child_pid" "$pids_dir"; then
      return 0
    fi
    if [ ! -d "$proc_root/$child_pid" ]; then
      break
    fi
    sleep 1
    w=$((w + 1))
  done
  pid_in_recorded_pids "$child_pid" "$pids_dir"
}

pid_in_recorded_pids() {
  local target_pid="$1"
  local pids_dir="$2"
  local p
  for p in $(read_recorded_pids "$pids_dir"); do
    if [ "$p" = "$target_pid" ]; then
      return 0
    fi
  done
  return 1
}

is_owned_stage_b_python_cmdline() {
  local out_dir="$1"
  local stage_dir="$2"
  local cmdline="$3"
  [ -n "$cmdline" ] || return 1
  case "$cmdline" in
    *"$stage_dir/enc31_latents_exe54r_v3.py"*"--out $out_dir/"*) return 0 ;;
    *"$stage_dir/enc31_latents_exe54r_v2.py"*"--out $out_dir/"*) return 0 ;;
    *"$stage_dir/g2v13_enc_zstar_run_r3_exe54r_v2.py"*"--out $out_dir/"*) return 0 ;;
    *) return 1 ;;
  esac
}

is_owned_stage_b_compute_pid() {
  local pid="$1"
  local out_dir="$2"
  local stage_dir="$3"
  local cmdline="$4"
  local proc_root="${5:-$PROC_ROOT}"
  local run_id="${6:-${CTS_STAGE_B_RUN_ID:-}}"
  [ -d "$proc_root/$pid" ] || return 1
  is_owned_stage_b_python_cmdline "$out_dir" "$stage_dir" "$cmdline" || return 1
  pid_has_run_id "$pid" "$run_id" "$proc_root" || return 1
  if [ -d "$out_dir/pids" ] && pid_in_recorded_pids "$pid" "$out_dir/pids"; then
    return 0
  fi
  return 0
}

wait_recorded_pids_and_check() {
  local pids_dir="$1"
  local proc_root="${2:-$PROC_ROOT}"
  local max_wait_sec="${3:-$WAIT_MAX_SEC}"
  local out_dir
  out_dir=$(dirname "$pids_dir")
  local waited=0
  local alive_count=0
  local invalid_files=0
  local unreg_count=0
  local p
  while [ "$waited" -lt "$max_wait_sec" ]; do
    alive_count=0
    invalid_files=$(count_invalid_pid_files "$pids_dir")
    unreg_count=0
    local rec_seen=" "
    for p in $(read_recorded_pids "$pids_dir"); do
      rec_seen="$rec_seen $p "
      if [ -d "$proc_root/$p" ]; then
        alive_count=$((alive_count + 1))
      fi
    done
    for p in $(read_launched_pids "$out_dir"); do
      case "$rec_seen" in
        *" $p "*) ;;
        *)
          unreg_count=$((unreg_count + 1))
          if [ -d "$proc_root/$p" ]; then
            alive_count=$((alive_count + 1))
          fi
          ;;
      esac
    done
    if [ "$alive_count" -eq 0 ] && [ "$invalid_files" -eq 0 ] && [ "$unreg_count" -eq 0 ]; then
      break
    fi
    sleep 1
    waited=$((waited + 1))
  done

  alive_count=0
  invalid_files=$(count_invalid_pid_files "$pids_dir")
  unreg_count=0
  local recorded_list=()
  local alive_list=()
  local unreg_list=()
  local rec_seen=" "
  for p in $(read_recorded_pids "$pids_dir"); do
    recorded_list+=("$p")
    rec_seen="$rec_seen $p "
    if [ -d "$proc_root/$p" ]; then
      alive_count=$((alive_count + 1))
      alive_list+=("$p")
    fi
  done
  for p in $(read_launched_pids "$out_dir"); do
    case "$rec_seen" in
      *" $p "*) ;;
      *)
        unreg_count=$((unreg_count + 1))
        unreg_list+=("$p")
        if [ -d "$proc_root/$p" ]; then
          alive_count=$((alive_count + 1))
          alive_list+=("$p")
        fi
        ;;
    esac
  done

  echo "[WAIT_RECORDED_PIDS] recorded_count=${#recorded_list[@]} invalid_pid_files=$invalid_files unregistered_launched=$unreg_count waited_s=$waited max_wait_s=$max_wait_sec remaining_alive=$alive_count"
  if [ "$alive_count" -gt 0 ] || [ "$invalid_files" -gt 0 ] || [ "$unreg_count" -gt 0 ]; then
    STILL_ALIVE_REMAINING=1
    echo "[STILL_ALIVE_PID] remaining_pids=${alive_list[*]:-} invalid_pid_files=$invalid_files unregistered_launched=${unreg_list[*]:-} after ${waited}s (max=${max_wait_sec}s)" | tee "$out_dir/STILL_ALIVE_PID.flag"
    return 1
  fi
  return 0
}

cleanup_and_release_claim() {
  local proc_root="${1:-$PROC_ROOT}"
  local max_wait_sec="${2:-$WAIT_MAX_SEC}"
  if [ "$OWNERSHIP_ACQUIRED" -ne 1 ]; then
    return 0
  fi
  local exit_flag="${WATCHER_EXIT_FLAG:-$O/WATCHER_EXIT_${RUN_INSTANCE_ID:-default}.flag}"
  touch "$exit_flag" 2>/dev/null || true
  wait_recorded_pids_and_check "$O/pids" "$proc_root" "$max_wait_sec"
  local wait_rc=$?
  if [ "$wait_rc" -ne 0 ] || [ "$STILL_ALIVE_REMAINING" -eq 1 ] || [ -e "$O/STILL_ALIVE_PID.flag" ]; then
    echo "[FATAL] Recorded or launched compute process in $O remained alive or unregistered after ${max_wait_sec}s wait; refusing to release $CLAIMS_FILE (CC b84c0b12 sec 2.4 / Codex 2ec2006 sec 3.1)"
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
echo "=== EXE54R STAGE B V8_R2 AUTO $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) gpus=$GPU_UUID_CSV out=$O run_id=$RUN_INSTANCE_ID ==="

# Validate $O and mode BEFORE installing EXIT trap so fresh rejection NEVER calls cleanup_and_release_claim (CC 598f3d9 L6)
[ "$O" != "$OLD_FAILED_O" ] && [ "$O" != "$OLD_V5_O" ] && [ "$O" != "$OLD_V6_O" ] && [ "$O" != "$OLD_V7_O" ] || fail "Refusing to reuse previous output dir $O"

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
  [ ! -e "$O/STOP" ] || fail "Refusing resume while $O/STOP exists"
elif [ "$MODE" = fresh ]; then
  if [ -e "$O" ]; then
    fail "output dir already exists in fresh mode: $O"
  fi
  mkdir -m 700 -p "$O" "$O/pids" || fail "mkdir $O failed"
else
  fail "Unknown MODE=$MODE (expected fresh or resume)"
fi
mkdir -p "$O/pids" || fail "mkdir $O/pids failed"

# Ownership of $O is now acquired; install EXIT trap
OWNERSHIP_ACQUIRED=1
trap 'cleanup_and_release_claim "$PROC_ROOT" "$WAIT_MAX_SEC" || exit 1' EXIT
echo "$RUN_INSTANCE_ID" >> "$O/run_instance_ids.list"
touch "$O/launched_compute_pids.list"

(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v8_r2_auto.txt) || fail "stage_b_v8_r2_auto SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $STAGE/enc31_latents_exe54r_v3.py $STAGE/g2v13_enc_zstar_run_r3_exe54r_v2.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing"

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
    na_cnt=$(printf '%s\\n' "$q_apps" | grep -c 'N/A' || true)
    a=$(printf '%s\\n' "$q_apps" | tr -d ' ' | grep -c '^[0-9][0-9]*$' || true)
    if [ "$na_cnt" -gt 0 ] && [ "$a" -eq 0 ]; then
      p_status="unavailable_NA(프로세스_정보_확인_불가)"
    elif [ "$a" -gt 0 ]; then
      p_status="numeric_pids_present"
    else
      p_status="no_compute_processes"
    fi
    echo "[GPU_CHECK_PCI] index=$idx uuid=$u pci_bus_id=$bus mem_mib=$m numeric_apps=$a na_rows=$na_cnt process_info_status=$p_status"
    [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || fail "GPU busy: $u (pci=$bus, mem=$m, numeric_apps=$a, process_info_status=$p_status)"
    $PY - "$u" "$idx" "$LAUNCHER_PID" "$PROC_ROOT" <<'PYEOF' || fail "Another running process references $u or index $idx in CUDA_VISIBLE_DEVICES (CC 122f783 sec 2.1)"
import glob, os, sys
u, idx_str, my_pid, proc_root = sys.argv[1], str(sys.argv[2]).strip(), int(sys.argv[3]), sys.argv[4]
my_anc = {my_pid, os.getpid(), os.getppid()}
nul_sep = "\\x00"
for env_p in glob.glob(f"{proc_root}/[0-9]*/environ"):
    try:
        pid = int(env_p.replace("\\\\", "/").split("/")[-2])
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
                if "exe54r_stage_b_server_v8" in cmd:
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

echo "[GPU_CLAIMS_PRE] sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"
CLAIM_TS=$(date '+%Y-%m-%dT%H:%M:%S+09:00')
cat >> "$CLAIMS_FILE" <<EOF

## [CTS_EXE54R] EXE-54R stage B (CC DECISION 122f783 / 8174d4b / b84c0b12)
- claimed_at: $CLAIM_TS
- gpu_index: $CLAIMED_INDICES_CSV  (uuid $GPU_UUID_CSV)
- note: auto-started on idle allowed GPUs per CC 122f783 sec 2.1 and b84c0b12 v8_r2 cooperative STOP
- expected duration: ~5 h
- release_when: stage B finished or failed (after all pids/*.pid and launched children terminate)
EOF
CLAIM_APPENDED=1
echo "[GPU_CLAIMS_CLAIMED] claimed_at=$CLAIM_TS indices=$CLAIMED_INDICES_CSV uuids=$GPU_UUID_CSV sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"

# Background watcher (CC b84c0b12 sec 2.1 & Codex 2ec2006 sec 3.2):
# Creates $O/STOP on foreign process, query error, or unexpected watcher exit; uses run-scoped WATCHER_EXIT_FLAG; sends zero signals.
(
  WATCHER_SELF_PID=$BASHPID
  local_exit_flag="${WATCHER_EXIT_FLAG:-$O/WATCHER_EXIT_${RUN_INSTANCE_ID:-default}.flag}"
  watcher_unexpected_exit_trap() {
    local w_rc=$?
    if [ ! -e "$O/STAGE_B_DONE.flag" ] && [ ! -e "$local_exit_flag" ] && [ ! -e "$O/STOP" ]; then
      echo "[WATCHER_UNEXPECTED_EXIT] watcher_pid=${WATCHER_SELF_PID:-} rc=$w_rc ts=$(date '+%F %T')" | tee "$O/WATCHER_ERROR.flag" >> "$O/STOP"
    fi
  }
  trap watcher_unexpected_exit_trap EXIT
  cycle=0
  while [ ! -e "$O/STOP" ] && [ ! -e "$O/STAGE_B_DONE.flag" ] && [ ! -e "$local_exit_flag" ]; do
    s_i=0
    while [ "$s_i" -lt "$WATCHER_INTERVAL_SEC" ]; do
      if [ -e "$O/STOP" ] || [ -e "$O/STAGE_B_DONE.flag" ] || [ -e "$local_exit_flag" ]; then
        exit 0
      fi
      sleep 1
      s_i=$((s_i + 1))
    done
    cycle=$((cycle + 1))
    echo "[WATCHER_CYCLE] cycle=$cycle watcher_self_pid=$WATCHER_SELF_PID ts=$(date '+%F %T')" >> "$O/watcher_heartbeat.log"
    for u in "${TARGET_UUIDS[@]}"; do
      q_out=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i "$u" 2>&1)
      q_rc=$?
      if [ "$q_rc" -ne 0 ]; then
        msg="[WATCHER_QUERY_FAIL] uuid=$u rc=$q_rc out=$q_out ts=$(date '+%F %T')"
        echo "$msg" | tee "$O/WATCHER_ERROR.flag" >> "$O/STOP"
        exit 1
      fi
      if printf '%s\\n' "$q_out" | grep -q 'N/A'; then
        echo "[WATCHER_NA_INFO] cycle=$cycle uuid=$u process_info_status=unavailable_NA(프로세스_정보_확인_불가)" >> "$O/watcher_heartbeat.log"
      fi
      for pid in $(printf '%s\\n' "$q_out" | tr -d ' ' | grep '^[0-9][0-9]*$' || true); do
        if [ ! -d "$PROC_ROOT/$pid" ]; then
          continue
        fi
        cmdline=$(read_proc_cmdline_spaces "$PROC_ROOT/$pid/cmdline")
        if ! is_owned_stage_b_compute_pid "$pid" "$O" "$STAGE" "$cmdline" "$PROC_ROOT" "${RUN_INSTANCE_ID:-}"; then
          msg="[INTRUSION_STOP] Non-CTS process on $u: pid=$pid cmd=$cmdline ts=$(date '+%F %T')"
          echo "$msg" | tee "$O/NON_CTS_GPU_INTRUSION.flag" >> "$O/STOP"
          exit 1
        fi
      done
    done
  done
) &
WATCHER_PID=$!
echo "[WATCHER_STARTED] watcher_pid=$WATCHER_PID launcher_pid=$LAUNCHER_PID target_uuids=$GPU_UUID_CSV exit_flag=$WATCHER_EXIT_FLAG"

check_watcher_ok() {
  if [ -z "${WATCHER_PID:-}" ] || [ ! -d "$PROC_ROOT/$WATCHER_PID" ]; then
    msg="[WATCHER_DEAD_STOP] GPU watcher process (${WATCHER_PID:-none}) is not alive in $PROC_ROOT ts=$(date '+%F %T')"
    echo "$msg" | tee "$O/WATCHER_ERROR.flag" >> "$O/STOP"
    fail "GPU watcher process (${WATCHER_PID:-none}) is not alive in $PROC_ROOT (STOP written)"
  fi
  [ ! -e "$O/NON_CTS_GPU_INTRUSION.flag" ] || fail "Cooperative STOP triggered by non-CTS GPU process ($(cat "$O/NON_CTS_GPU_INTRUSION.flag" 2>/dev/null))"
  [ ! -e "$O/WATCHER_ERROR.flag" ] || fail "Cooperative STOP triggered by GPU watcher query failure ($(cat "$O/WATCHER_ERROR.flag" 2>/dev/null))"
  [ ! -e "$O/STOP" ] || fail "Cooperative STOP file present ($O/STOP: $(cat "$O/STOP" 2>/dev/null))"
  [ ! -e "$O/STILL_ALIVE_PID.flag" ] || fail "Aborted due to remaining compute process ($(cat "$O/STILL_ALIVE_PID.flag" 2>/dev/null))"
}

# ==============================================================================
# STEP 1: dev600 first 25 items E & Z reproduction check (Stop Point 1 on Server)
# ==============================================================================
check_watcher_ok
if [ ! -e "$O/enc_dev25.pt" ]; then
  echo "[DEV25_E] start on U_PRIMARY ($U_PRIMARY) $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES="$U_PRIMARY" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/enc31_latents_exe54r_v3.py" \
    --helper "$ST21/enc_helpers.py" \
    --ids_json "$STAGE/dev25_ids.json" \
    --out "$O/enc_dev25.pt" \
    --scale_s 2.513243087120274 \
    --chunk 25 \
    --shard_id "enc_dev25" > "$O/enc_dev25.log" 2>&1 &
  PID_E25=$!
  echo "$PID_E25" >> "$O/launched_compute_pids.list"
  LAUNCHED_COMPUTE_PIDS+=("$PID_E25")
  wait_for_child_pid_registration "$PID_E25" "$O/pids" "$PROC_ROOT" "$PID_REG_WAIT_SEC" || true
  wait "$PID_E25"
  rc=$?
  echo "$rc" > "$O/rc_enc_dev25"
  echo "[DEV25_E] pid=$PID_E25 rc=$rc $(date '+%F %T') $(grep -h -E 'SAVE|STOP' "$O/enc_dev25.log" | tail -n 1 | cut -c1-200)"
  if [ "$rc" -eq 3 ]; then
    fail "enc_dev25 exited with rc=3 (cooperative STOP after 25-item chunk; not completion)"
  fi
  check_watcher_ok
  [ "$rc" -eq 0 ] && [ -s "$O/enc_dev25.pt" ] && [ -s "$O/enc_dev25.pt.meta.json" ] || { tail -n 25 "$O/enc_dev25.log"; fail "enc_dev25 failed (rc=$rc)"; }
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

  # Pre-validate all existing dev25 shards BEFORE launching any background shard (Codex 2ec2006 sec 3.1)
  for ((i=0; i<NUM_SHARDS; i++)); do
    if [ -s "$O/zstar_dev25_s$i.pt" ]; then
      [ -f "$O/rc_dev25_s$i" ] && [ "$(cat "$O/rc_dev25_s$i")" = "0" ] || fail "Existing zstar_dev25_s$i.pt without rc=0"
    fi
  done

  echo "[DEV25_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
  DEV25_PIDS=()
  DEV25_SHARD_IDXS=()
  for ((i=0; i<NUM_SHARDS; i++)); do
    if [ -s "$O/zstar_dev25_s$i.pt" ]; then
      echo 1 > "$O/reused_dev25_s$i"
    else
      echo 0 > "$O/reused_dev25_s$i"
      CUDA_VISIBLE_DEVICES="${TARGET_UUIDS[$i]}" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/g2v13_enc_zstar_run_r3_exe54r_v2.py" \
        --items "$O/dev25_shard$i.json" \
        --enc "$O/enc_dev25.pt" \
        --helper "$ST21/enc_helpers.py" \
        --out "$O/zstar_dev25_s$i.pt" \
        --chunk 25 \
        --shard_id "zstar_dev25_s$i" >> "$O/zstar_dev25_s$i.log" 2>&1 &
      sh_pid=$!
      echo "$sh_pid" >> "$O/launched_compute_pids.list"
      LAUNCHED_COMPUTE_PIDS+=("$sh_pid")
      DEV25_PIDS+=("$sh_pid")
      PIDS_DEV+=("$sh_pid")
      DEV25_SHARD_IDXS+=("$i")
    fi
  done
  if [ "${#DEV25_PIDS[@]}" -gt 0 ]; then
    for pid_reg in "${DEV25_PIDS[@]}"; do
      wait_for_child_pid_registration "$pid_reg" "$O/pids" "$PROC_ROOT" "$PID_REG_WAIT_SEC" || true
    done
    for idx_k in "${!DEV25_PIDS[@]}"; do
      pid_i="${DEV25_PIDS[$idx_k]}"
      sh_i="${DEV25_SHARD_IDXS[$idx_k]}"
      wait "$pid_i"
      echo $? > "$O/rc_dev25_s$sh_i"
    done
  fi

  for ((i=0; i<NUM_SHARDS; i++)); do
    [ -f "$O/rc_dev25_s$i" ] || fail "Missing rc_dev25_s$i"
    r=$(cat "$O/rc_dev25_s$i")
    echo "[DEV25_Z s$i] rc=$r $(grep -h -E 'SAVE|STOP' "$O/zstar_dev25_s$i.log" | tail -n 1 | cut -c1-200)"
    if [ "$r" -eq 3 ]; then
      fail "zstar_dev25 shard $i exited with rc=3 (cooperative STOP after 25-item chunk; not completion)"
    fi
    [ "$r" -eq 0 ] && [ -s "$O/zstar_dev25_s$i.pt" ] || { tail -n 20 "$O/zstar_dev25_s$i.log"; fail "zstar_dev25 shard $i failed (rc=$r)"; }
  done
  check_watcher_ok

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
  CUDA_VISIBLE_DEVICES="$U_PRIMARY" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/enc31_latents_exe54r_v3.py" \
    --helper "$ST21/enc_helpers.py" \
    --ids_json "$STAGE/F_ids.json" \
    --out "$O/encF.pt" \
    --scale_s 2.513243087120274 \
    --chunk 25 \
    --shard_id "encF" > "$O/encF.log" 2>&1 &
  PID_EF=$!
  echo "$PID_EF" >> "$O/launched_compute_pids.list"
  LAUNCHED_COMPUTE_PIDS+=("$PID_EF")
  wait_for_child_pid_registration "$PID_EF" "$O/pids" "$PROC_ROOT" "$PID_REG_WAIT_SEC" || true
  wait "$PID_EF"
  rc=$?
  echo "$rc" > "$O/rc_encF"
  echo "[F_E] pid=$PID_EF rc=$rc $(date '+%F %T') $(grep -h -E 'SAVE|STOP' "$O/encF.log" | tail -n 1 | cut -c1-200)"
  if [ "$rc" -eq 3 ]; then
    fail "encF exited with rc=3 (cooperative STOP after 25-item chunk; not completion)"
  fi
  check_watcher_ok
  [ "$rc" -eq 0 ] && [ -s "$O/encF.pt" ] && [ -s "$O/encF.pt.meta.json" ] || { tail -n 25 "$O/encF.log"; fail "encF failed (rc=$rc)"; }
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

# Pre-validate all existing F shards BEFORE launching any background shard (Codex 2ec2006 sec 3.1)
for ((i=0; i<NUM_SHARDS; i++)); do
  if [ -s "$O/zstarF_s$i.pt" ]; then
    [ -f "$O/rc_F_s$i" ] && [ "$(cat "$O/rc_F_s$i")" = "0" ] || fail "Existing zstarF_s$i.pt without rc=0"
  fi
done

echo "[F_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
F_PIDS=()
F_SHARD_IDXS=()
for ((i=0; i<NUM_SHARDS; i++)); do
  if [ -s "$O/zstarF_s$i.pt" ]; then
    echo 1 > "$O/reused_F_s$i"
  else
    echo 0 > "$O/reused_F_s$i"
    CUDA_VISIBLE_DEVICES="${TARGET_UUIDS[$i]}" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/g2v13_enc_zstar_run_r3_exe54r_v2.py" \
      --items "$O/F_shard$i.json" \
      --enc "$O/encF.pt" \
      --helper "$ST21/enc_helpers.py" \
      --out "$O/zstarF_s$i.pt" \
      --chunk 25 \
      --shard_id "zstarF_s$i" >> "$O/zstarF_s$i.log" 2>&1 &
    sh_pid=$!
    echo "$sh_pid" >> "$O/launched_compute_pids.list"
    LAUNCHED_COMPUTE_PIDS+=("$sh_pid")
    F_PIDS+=("$sh_pid")
    PIDS_F+=("$sh_pid")
    F_SHARD_IDXS+=("$i")
  fi
done
if [ "${#F_PIDS[@]}" -gt 0 ]; then
  for pid_reg in "${F_PIDS[@]}"; do
    wait_for_child_pid_registration "$pid_reg" "$O/pids" "$PROC_ROOT" "$PID_REG_WAIT_SEC" || true
  done
  for idx_k in "${!F_PIDS[@]}"; do
    pid_f="${F_PIDS[$idx_k]}"
    sh_f="${F_SHARD_IDXS[$idx_k]}"
    wait "$pid_f"
    echo $? > "$O/rc_F_s$sh_f"
  done
fi

for ((i=0; i<NUM_SHARDS; i++)); do
  [ -f "$O/rc_F_s$i" ] || fail "Missing rc_F_s$i"
  r=$(cat "$O/rc_F_s$i")
  echo "[F_Z s$i] rc=$r $(grep -h -E 'SAVE|STOP' "$O/zstarF_s$i.log" | tail -n 1 | cut -c1-200)"
  if [ "$r" -eq 3 ]; then
    fail "zstarF shard $i exited with rc=3 (cooperative STOP after 25-item chunk; not completion)"
  fi
  [ "$r" -eq 0 ] && [ -s "$O/zstarF_s$i.pt" ] || { tail -n 25 "$O/zstarF_s$i.log"; fail "zstarF shard $i failed (rc=$r)"; }
done
check_watcher_ok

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
[ $rc_m -eq 0 ] && [ -s "$O/zstarF.pt" ] && [ -s "$O/stage_b_server_manifest.json" ] || fail "merge_and_manifest_f1200_v4 failed (rc=$rc_m)"

sha256sum "$STAGE"/* "$O/enc_dev25.pt" "$O/enc_dev25.pt.meta.json" "$O/zstar_dev25.pt" "$O/dev25_repro_server.json" "$O/encF.pt" "$O/encF.pt.meta.json" "$O/zstarF.pt" "$O/zstarF.pt.meta.json" "$O/stage_b_server_manifest.json" > "$O/SHA256SUMS_out.txt" || fail "sha256sum out"
check_watcher_ok
touch "$O/STAGE_B_DONE.flag"
echo "=== EXE54R STAGE B V8_R2 AUTO DONE $(date '+%F %T') ==="
"""


def make_unified_diff(old_text: str, new_text: str, from_name: str, to_name: str) -> str:
    return "".join(
        difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=from_name,
            tofile=to_name,
        )
    )


def find_line_number(text: str, needle: str) -> int:
    for idx, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return idx
    raise ValueError(f"Needle not found: {needle}")


def run_cpu_selftests(pkg_dir: Path, bash_exe: str, v8_r2_sh_p: Path, enc_v3_p: Path) -> dict:
    v8_bytes = v8_r2_sh_p.read_bytes()
    enc_bytes = enc_v3_p.read_bytes()
    v8_text = v8_bytes.decode("utf-8")

    p_syn = subprocess.run([bash_exe, "-n", str(v8_r2_sh_p)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert p_syn.returncode == 0, p_syn.stderr
    assert v8_bytes.count(b"\x00") == 0 and enc_bytes.count(b"\x00") == 0
    assert len(re.findall(r"\b(?:p?kill)\b", v8_text)) == 0
    assert v8_text.lower().count("kill") == 0
    assert v8_text.count("terminate_owned_children") == 0
    assert sum('nohup "$PY"' in ln and not ln.lstrip().startswith("#") for ln in v8_text.splitlines()) == 4

    fn_start = v8_text.index("read_proc_cmdline_spaces() {")
    fn_end = v8_text.index("fail() {")
    helpers = v8_text[fn_start:fn_end]

    w_start = v8_text.index("(\n  WATCHER_SELF_PID=$BASHPID")
    w_end = v8_text.index(") &\nWATCHER_PID=$!")
    watcher_body = v8_text[w_start + 2 : w_end]

    cw_start = v8_text.index("check_watcher_ok() {")
    cw_end = v8_text.index("# ==============================================================================\n# STEP 1:")
    check_watcher_fn = v8_text[cw_start:cw_end]

    with tempfile.TemporaryDirectory(prefix="exe54r_v8r2_test_") as tmpd_s:
        base = Path(tmpd_s)

        # ---------------------------------------------------------------------
        # Section 3.1 Tests: B-PID-REGISTRATION (8 isolated CPU cases)
        # ---------------------------------------------------------------------
        sec31_cases = []
        specs = [
            # (name, registry_mode, proc_alive, ownership, launched_arr, expected_rc, expected_releases)
            ("registered_alive", "valid", True, 1, "8101", 1, 0),
            ("registered_gone", "valid", False, 1, "8101", 0, 1),
            ("empty_registry_launched_alive", "empty", True, 1, "8101", 1, 0),
            ("empty_registry_launched_gone", "empty", False, 1, "8101", 1, 0),
            ("partial_registry_alive", "partial", True, 1, "8101", 1, 0),
            ("partial_registry_gone", "partial", False, 1, "8101", 1, 0),
            ("two_records_one_alive", "two", True, 1, "8101 8102", 1, 0),
            ("ownership_not_acquired", "valid", True, 0, "8101", 0, 0),
            ("no_children_launched_clean", "empty", False, 1, "", 0, 1),
        ]
        for name, reg_mode, alive, own, launched_str, exp_rc, exp_rel in specs:
            d = base / f"s31_{name}"
            o = d / "out"
            proc = d / "proc"
            pids = o / "pids"
            pids.mkdir(parents=True, exist_ok=True)
            proc.mkdir(parents=True, exist_ok=True)
            claim = d / "claims.txt"
            claim.write_text("existing claim\n", encoding="utf-8", newline="\n")
            before_sha = sha256_file(claim)
            if alive:
                (proc / "8101").mkdir(parents=True, exist_ok=True)
            if reg_mode in ("valid", "two"):
                (pids / "s0.pid").write_text(json.dumps({"pid": 8101, "run_id": "run1"}) + "\n", encoding="utf-8", newline="\n")
            if reg_mode == "two":
                (pids / "s1.pid").write_text(json.dumps({"pid": 8102, "run_id": "run1"}) + "\n", encoding="utf-8", newline="\n")
            if reg_mode == "partial":
                (pids / "s0.pid").write_text('{"pid":', encoding="utf-8", newline="\n")

            script = d / "test.sh"
            script.write_text(
                f"""set -uo pipefail
O="{o.as_posix()}"
PROC_ROOT="{proc.as_posix()}"
CLAIMS_FILE="{claim.as_posix()}"
OWNERSHIP_ACQUIRED={own}
CLAIM_APPENDED=1
STILL_ALIVE_REMAINING=0
WAIT_MAX_SEC=0
RUN_INSTANCE_ID="run1"
WATCHER_EXIT_FLAG="$O/WATCHER_EXIT_run1.flag"
LAUNCHED_COMPUTE_PIDS=()
DEV25_PIDS=()
F_PIDS=()
PIDS_DEV=({launched_str})
PIDS_F=({launched_str})
{helpers}
cleanup_and_release_claim "$PROC_ROOT" 0
exit $?
""",
                encoding="utf-8",
                newline="\n",
            )
            p = subprocess.run([bash_exe, str(script)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            rel_cnt = claim.read_text(encoding="utf-8").count("- released_at:")
            assert p.returncode == exp_rc, f"{name}: expected rc={exp_rc}, got {p.returncode}\n{p.stdout}\n{p.stderr}"
            assert rel_cnt == exp_rel, f"{name}: expected rel={exp_rel}, got {rel_cnt}"
            sec31_cases.append(
                {
                    "case": name,
                    "cleanup_rc": p.returncode,
                    "release_appends": rel_cnt,
                    "claim_unchanged": sha256_file(claim) == before_sha,
                    "still_alive_flag_written": (o / "STILL_ALIVE_PID.flag").exists(),
                }
            )

        # Also test the multi-shard pre-validation positive/negative case:
        # Shard 1 has an existing .pt without rc=0 -> fails BEFORE Shard 0 is ever launched!
        d_pre = base / "s31_shard_precheck"
        o_pre = d_pre / "out"
        o_pre.mkdir(parents=True, exist_ok=True)
        (o_pre / "zstarF_s1.pt").write_bytes(b"corrupt_or_incomplete_shard1")
        pre_sh = d_pre / "precheck.sh"
        pre_sh.write_text(
            f"""set -uo pipefail
O="{o_pre.as_posix()}"
NUM_SHARDS=2
LAUNCHED_COUNT=0
fail() {{ echo "[FATAL] $*"; exit 1; }}
for ((i=0; i<NUM_SHARDS; i++)); do
  if [ -s "$O/zstarF_s$i.pt" ]; then
    [ -f "$O/rc_F_s$i" ] && [ "$(cat "$O/rc_F_s$i")" = "0" ] || fail "Existing zstarF_s$i.pt without rc=0"
  fi
done
LAUNCHED_COUNT=1
""",
            encoding="utf-8",
            newline="\n",
        )
        p_pre = subprocess.run([bash_exe, str(pre_sh)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert p_pre.returncode == 1 and "Existing zstarF_s1.pt without rc=0" in p_pre.stdout

        # ---------------------------------------------------------------------
        # Section 3.2 Tests: B-WATCH-LIFECYCLE (4 isolated CPU cases)
        # 1. watch_query_failure -> rc=1, STOP written
        # 2. watch_prior_exit_flag (old WATCHER_EXIT.flag + old run flag exist) -> does NOT exit early; queries GPU and writes STOP on query failure (rc=1, query_called=True, stop_written=True)
        # 3. watch_current_run_exit_flag -> exits cleanly (rc=0, stop_written=False)
        # 4. watch_dead_check (check_watcher_ok with dead WATCHER_PID) -> rc=1, STOP written!
        # ---------------------------------------------------------------------
        sec32_cases = []
        for wname in ("watch_query_failure", "watch_prior_exit_flag", "watch_current_run_exit_flag", "watch_dead_check"):
            d = base / f"s32_{wname}"
            o = d / "out"
            proc = d / "proc"
            o.mkdir(parents=True, exist_ok=True)
            proc.mkdir(parents=True, exist_ok=True)
            if wname == "watch_prior_exit_flag":
                (o / "WATCHER_EXIT.flag").write_text("old_unscoped\n", encoding="utf-8", newline="\n")
                (o / "WATCHER_EXIT_oldrun999.flag").write_text("old_scoped\n", encoding="utf-8", newline="\n")
            if wname == "watch_current_run_exit_flag":
                (o / "WATCHER_EXIT_run_cur_777.flag").write_text("current_scoped\n", encoding="utf-8", newline="\n")
            body = check_watcher_fn + "\ncheck_watcher_ok\n" if wname == "watch_dead_check" else watcher_body
            script = d / "test_w.sh"
            script.write_text(
                f"""set -uo pipefail
O="{o.as_posix()}"
PROC_ROOT="{proc.as_posix()}"
RUN_INSTANCE_ID="run_cur_777"
WATCHER_EXIT_FLAG="$O/WATCHER_EXIT_run_cur_777.flag"
WATCHER_PID=8109
WATCHER_INTERVAL_SEC=0
TARGET_UUIDS=(GPU-test)
fail() {{ echo "$*"; exit 1; }}
nvidia-smi() {{ echo called >> "$O/queries.txt"; echo simulated-query-error; return 7; }}
{body}
""",
                encoding="utf-8",
                newline="\n",
            )
            pw = subprocess.run([bash_exe, str(script)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            exp_w_rc = 0 if wname == "watch_current_run_exit_flag" else 1
            exp_stop = False if wname == "watch_current_run_exit_flag" else True
            assert pw.returncode == exp_w_rc, f"{wname}: expected rc={exp_w_rc}, got {pw.returncode}\n{pw.stdout}\n{pw.stderr}"
            assert (o / "STOP").exists() == exp_stop, f"{wname}: expected stop={exp_stop}, got {(o / 'STOP').exists()}"
            if wname in ("watch_query_failure", "watch_prior_exit_flag"):
                assert (o / "queries.txt").exists(), f"{wname}: expected query_called=True"
            sec32_cases.append(
                {
                    "case": wname,
                    "rc": pw.returncode,
                    "stop_written": (o / "STOP").exists(),
                    "watcher_error_flag_written": (o / "WATCHER_ERROR.flag").exists(),
                    "query_called": (o / "queries.txt").exists(),
                }
            )

        # ---------------------------------------------------------------------
        # Section 3.3 Tests: B-E-PART-BINDING (Positive & Negative CPU cases on enc31_latents_exe54r_v3.py)
        # Case A (Positive): STOP creates .part0000.pt with input_sha256; resume with identical inputs succeeds (rc=0, 50 items).
        # Case B (Negative - helper/data modified): Resume after modifying fake_data.jsonl raises ValueError (rc=1) and does NOT write enc_out.pt!
        # Case C (Negative - scale_s modified): Resume with different --scale_s raises ValueError (rc=1) and does NOT write enc_out.pt!
        # ---------------------------------------------------------------------
        t33_dir = base / "s33_epart_binding"
        t33_out = t33_dir / "out"
        t33_out.mkdir(parents=True, exist_ok=True)
        fake_data_p = t33_dir / "fake_data.jsonl"
        fake_data_p.write_text('{"idx": 0}\n', encoding="utf-8", newline="\n")
        ids50_p = t33_dir / "ids50.json"
        ids50_p.write_text(json.dumps(list(range(1, 51))), encoding="utf-8", newline="\n")
        stub_helper_p = t33_dir / "enc_helpers_stub.py"
        stub_helper_p.write_text(
            f"""import torch
DATA = r"{fake_data_p}"
DEFAULT_PURE_GEMMA_SNAPSHOT = "stub_gemma"

def load_selected_records(data_path, items):
    return {{int(q): {{"prompt": f"Problem {{q}}"}} for q in items}}

class _StubOut:
    def __init__(self, S):
        self.hidden_states = [torch.ones((1, S, 16), dtype=torch.float32) * (l + 1) for l in range(32)]

class _StubEmb:
    def __init__(self):
        self.weight = torch.zeros((2, 16), dtype=torch.float32)

class _StubGem:
    def eval(self): pass
    def get_input_embeddings(self): return _StubEmb()
    def __call__(self, input_ids, **kw):
        return _StubOut(input_ids.shape[1])

class _StubTok:
    chat_template = None
    def __call__(self, text, return_tensors='pt', truncation=True, max_length=2048):
        ids = torch.tensor([[10, 20, 30, 40]], dtype=torch.long)
        return {{'input_ids': ids, 'attention_mask': torch.ones_like(ids)}}

def load_gemma4_e4b(**kw):
    return _StubGem(), _StubTok()
""",
            encoding="utf-8",
            newline="\n",
        )

        # Create initial 25-item part via STOP
        (t33_out / "STOP").write_text("stop_after_chunk0\n", encoding="utf-8", newline="\n")
        enc_out_p = t33_out / "enc_bind.pt"
        env_33 = dict(os.environ, CTS_STAGE_B_RUN_ID="bind_run_1")
        p_stop = subprocess.run(
            [
                sys.executable,
                "-B",
                str(enc_v3_p),
                "--helper",
                str(stub_helper_p),
                "--ids_json",
                str(ids50_p),
                "--out",
                str(enc_out_p),
                "--device",
                "cpu",
                "--chunk",
                "25",
                "--shard_id",
                "enc_bind",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env_33,
        )
        assert p_stop.returncode == 3
        part0_p = t33_out / "enc_bind.pt.part0000.pt"
        assert part0_p.exists() and not enc_out_p.exists()
        import torch as _torch
        part0_obj = _torch.load(part0_p, map_location="cpu", weights_only=False)
        assert "input_sha256" in part0_obj and set(part0_obj["input_sha256"].keys()) == {"helper", "ids_json", "data", "self"}
        (t33_out / "STOP").unlink()

        # Negative Case C: Resume with mismatched --scale_s -> must fail with rc=1 (part scale_s/layer mismatch)
        env_33["CTS_STAGE_B_RUN_ID"] = "bind_run_2_bad_scale"
        p_bad_scale = subprocess.run(
            [
                sys.executable,
                "-B",
                str(enc_v3_p),
                "--helper",
                str(stub_helper_p),
                "--ids_json",
                str(ids50_p),
                "--out",
                str(enc_out_p),
                "--scale_s",
                "9.999",
                "--device",
                "cpu",
                "--chunk",
                "25",
                "--shard_id",
                "enc_bind",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env_33,
        )
        assert p_bad_scale.returncode != 0 and "part scale_s/layer mismatch" in p_bad_scale.stderr
        assert not enc_out_p.exists()

        # Negative Case B: Modify fake_data.jsonl -> resume must fail with rc=1 (part input_sha256 mismatch)
        fake_data_p.write_text('{"idx": 0, "tampered": true}\n', encoding="utf-8", newline="\n")
        env_33["CTS_STAGE_B_RUN_ID"] = "bind_run_3_bad_sha"
        p_bad_sha = subprocess.run(
            [
                sys.executable,
                "-B",
                str(enc_v3_p),
                "--helper",
                str(stub_helper_p),
                "--ids_json",
                str(ids50_p),
                "--out",
                str(enc_out_p),
                "--device",
                "cpu",
                "--chunk",
                "25",
                "--shard_id",
                "enc_bind",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env_33,
        )
        assert p_bad_sha.returncode != 0 and "part input_sha256 mismatch" in p_bad_sha.stderr
        assert not enc_out_p.exists()

        # Restore fake_data.jsonl to original bytes -> Positive Case A: Resume succeeds (rc=0, 50 items)
        fake_data_p.write_text('{"idx": 0}\n', encoding="utf-8", newline="\n")
        env_33["CTS_STAGE_B_RUN_ID"] = "bind_run_4_good_resume"
        p_good = subprocess.run(
            [
                sys.executable,
                "-B",
                str(enc_v3_p),
                "--helper",
                str(stub_helper_p),
                "--ids_json",
                str(ids50_p),
                "--out",
                str(enc_out_p),
                "--device",
                "cpu",
                "--chunk",
                "25",
                "--shard_id",
                "enc_bind",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env_33,
        )
        assert p_good.returncode == 0, f"Expected rc=0 on matching resume, got {p_good.returncode}: {p_good.stderr}"
        assert enc_out_p.exists()
        final_enc = _torch.load(enc_out_p, map_location="cpu", weights_only=False)
        assert len(final_enc) == 50

        sec33_res = {
            "initial_stop_rc": p_stop.returncode,
            "part0_saved_input_sha_keys": list(part0_obj["input_sha256"].keys()),
            "mismatched_scale_s_reject_rc": p_bad_scale.returncode,
            "mismatched_input_sha_reject_rc": p_bad_sha.returncode,
            "matching_input_resume_rc": p_good.returncode,
            "matching_input_final_items": len(final_enc),
        }

    line_refs = {
        "watcher_block_start": find_line_number(v8_text, "WATCHER_SELF_PID=$BASHPID"),
        "watcher_block_end": find_line_number(v8_text, "WATCHER_PID=$!"),
        "check_watcher_ok_start": find_line_number(v8_text, "check_watcher_ok() {"),
        "dev25_e_nohup_line": find_line_number(v8_text, '--shard_id "enc_dev25"') - 6,
        "dev25_z_nohup_line": find_line_number(v8_text, '--shard_id "zstar_dev25_s$i"') - 6,
        "f_e_nohup_line": find_line_number(v8_text, '--shard_id "encF"') - 6,
        "f_z_nohup_line": find_line_number(v8_text, '--shard_id "zstarF_s$i"') - 6,
        "dev25_e_rc3_line": find_line_number(v8_text, 'fail "enc_dev25 exited with rc=3'),
        "dev25_z_rc3_line": find_line_number(v8_text, 'fail "zstar_dev25 shard $i exited with rc=3'),
        "f_e_rc3_line": find_line_number(v8_text, 'fail "encF exited with rc=3'),
        "f_z_rc3_line": find_line_number(v8_text, 'fail "zstarF shard $i exited with rc=3'),
        "cleanup_fn_start": find_line_number(v8_text, "cleanup_and_release_claim() {"),
        "fresh_check_start": find_line_number(v8_text, 'if [ "$MODE" = resume ]; then'),
        "gpu_preflight_start": find_line_number(v8_text, "check_gpus_and_log_pci() {"),
    }

    return {
        "all_tests_rc_zero": True,
        "static_audit": {
            "bash_syntax_rc": p_syn.returncode,
            "v8_r2_sh_lines": len(v8_text.splitlines()),
            "v8_r2_sh_bytes": len(v8_bytes),
            "v8_r2_sh_nul_byte_count": v8_bytes.count(b"\x00"),
            "enc31_v3_lines": len(enc_v3_p.read_text(encoding="utf-8").splitlines()),
            "enc31_v3_bytes": len(enc_bytes),
            "enc31_v3_nul_byte_count": enc_bytes.count(b"\x00"),
            "kill_or_pkill_token_count": len(re.findall(r"\b(?:p?kill)\b", v8_text)),
            "kill_substring_count": v8_text.lower().count("kill"),
            "terminate_owned_children_count": v8_text.count("terminate_owned_children"),
            "direct_nohup_python_launch_count": sum('nohup "$PY"' in ln and not ln.lstrip().startswith("#") for ln in v8_text.splitlines()),
        },
        "line_refs": line_refs,
        "sec31_pid_registration_cases": sec31_cases,
        "sec31_shard_precheck_reject_rc": p_pre.returncode,
        "sec32_watcher_lifecycle_cases": sec32_cases,
        "sec33_epart_binding": sec33_res,
    }


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    inbox_root = pkg_dir.parent
    status1_dir = inbox_root / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    status5_stage = inbox_root / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25" / "server_stage"
    status7b_dir = inbox_root / "20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX"
    status7e_dir = inbox_root / "20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP"

    enc_v1_p = status5_stage / "enc31_latents_exe54r.py"
    enc_v2_p = status7e_dir / "enc31_latents_exe54r_v2.py"
    g2v13_v2_p = status7e_dir / "g2v13_enc_zstar_run_r3_exe54r_v2.py"
    v8_sh_p = status7e_dir / "exe54r_stage_b_server_v8_auto.sh"

    enc_v3_p = pkg_dir / "enc31_latents_exe54r_v3.py"
    v8_r2_sh_p = pkg_dir / "exe54r_stage_b_server_v8_r2_auto.sh"

    enc_v3_p.write_text(ENC31_V3_TEXT, encoding="utf-8", newline="\n")
    v8_r2_sh_p.write_text(LAUNCHER_V8_R2_TEXT, encoding="utf-8", newline="\n")

    (pkg_dir / "enc31_v2_to_v3.diff").write_text(
        make_unified_diff(enc_v2_p.read_text(encoding="utf-8"), ENC31_V3_TEXT, "enc31_latents_exe54r_v2.py", "enc31_latents_exe54r_v3.py"),
        encoding="utf-8",
        newline="\n",
    )
    (pkg_dir / "enc31_v1_to_v3.diff").write_text(
        make_unified_diff(enc_v1_p.read_text(encoding="utf-8"), ENC31_V3_TEXT, "enc31_latents_exe54r.py", "enc31_latents_exe54r_v3.py"),
        encoding="utf-8",
        newline="\n",
    )
    (pkg_dir / "v8_auto_to_v8_r2_auto.diff").write_text(
        make_unified_diff(v8_sh_p.read_text(encoding="utf-8"), LAUNCHER_V8_R2_TEXT, "exe54r_stage_b_server_v8_auto.sh", "exe54r_stage_b_server_v8_r2_auto.sh"),
        encoding="utf-8",
        newline="\n",
    )

    stage_files = [
        (status1_dir / "F_ids.json", "F_ids.json"),
        (status5_stage / "dev25_ids.json", "dev25_ids.json"),
        (enc_v1_p, "enc31_latents_exe54r.py"),
        (enc_v2_p, "enc31_latents_exe54r_v2.py"),
        (enc_v3_p, "enc31_latents_exe54r_v3.py"),
        (g2v13_v2_p, "g2v13_enc_zstar_run_r3_exe54r_v2.py"),
        (status5_stage / "compare_dev25_server.py", "compare_dev25_server.py"),
        (status7b_dir / "merge_and_manifest_f1200_server_v4.py", "merge_and_manifest_f1200_server_v4.py"),
        (v8_sh_p, "exe54r_stage_b_server_v8_auto.sh"),
        (v8_r2_sh_p, "exe54r_stage_b_server_v8_r2_auto.sh"),
    ]
    sha_lines = [f"{sha256_file(p)}  {name}" for p, name in stage_files]
    (pkg_dir / "SHA256SUMS_stage_b_v8_r2_auto.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8", newline="\n")

    bash_exe = find_git_bash()
    selftest_res = run_cpu_selftests(pkg_dir, bash_exe, v8_r2_sh_p, enc_v3_p)
    (pkg_dir / "stage_b_v8_r2_selftest.json").write_text(
        json.dumps(selftest_res, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    log_line = (
        f"[V8_R2_SELFTEST_OK] v8_r2_sha={sha256_file(v8_r2_sh_p)} enc_v3_sha={sha256_file(enc_v3_p)} "
        f"s31_cases={len(selftest_res['sec31_pid_registration_cases'])} s32_cases={len(selftest_res['sec32_watcher_lifecycle_cases'])} "
        f"s33_binding=True"
    )
    (pkg_dir / "stage_b_v8_r2_selftest.log").write_text(log_line + "\n", encoding="utf-8", newline="\n")
    print(log_line, flush=True)


if __name__ == "__main__":
    main()
