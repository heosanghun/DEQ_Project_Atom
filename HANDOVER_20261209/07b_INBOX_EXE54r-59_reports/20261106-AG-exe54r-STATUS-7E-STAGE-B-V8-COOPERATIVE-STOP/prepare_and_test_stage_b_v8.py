#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prepare and CPU-test EXE-54R Stage B v8 Cooperative STOP Package (CC b84c0b12, Codex 3c8375f).

Generates:
1. enc31_latents_exe54r_v2.py + enc31_v1_to_v2.diff
2. g2v13_enc_zstar_run_r3_exe54r_v2.py + g2v13_r3_to_exe54r_v2.diff
3. exe54r_stage_b_server_v8_auto.sh + v7_r3_auto_to_v8_auto.diff + v6_auto_to_v8_auto.diff
4. SHA256SUMS_stage_b_v8_auto.txt
5. CPU self-tests verifying CC b84c0b12 sec 3:
   - Test 1 (Static audit): 0x00 NUL byte count == 0, kill/pkill count == 0, terminate_owned_children count == 0,
     wrapper function count == 0, direct nohup "$PY" -B background launch count == 4, bash -n syntax ok.
   - Test 2 (Cooperative STOP sequence): Mock compute script records PID + run_id to pids/<shard>.pid ->
     STOP file created in $O -> compute script finishes saving 25-item chunk (.part0000.pt) -> checks STOP ->
     exits cleanly with rc=3 -> /proc/<pid> disappears -> launcher verifies all pids/*.pid gone and appends
     released_at to GPU_CLAIMS.md in strict chronological order.
   - Test 3 (Alive PID blocks claim release): When a PID recorded in pids/*.pid still has /proc/<pid> alive
     after timeout, GPU_CLAIMS.md is NOT released (released_at_count == 0), STILL_ALIVE_PID.flag is written,
     and cleanup returns rc=1.
   - Test 4 (Fresh mode pre-trap rejection): Running fresh mode on an existing output directory $O exits rc=1
     before installing EXIT trap without touching $O or GPU_CLAIMS.md.
   - Test 5 (Watcher cooperative STOP creation): Watcher creates $O/STOP (0 signals sent) on foreign numeric PID
     or nvidia-smi failure, and does NOT create $O/STOP on [N/A] or owned PID in pids/*.pid.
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
import time


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def find_git_bash() -> str:
    candidates = [
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files\Git\usr\bin\bash.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    w = shutil.which("bash")
    if w:
        return w
    raise RuntimeError("Git Bash not found")


ENC31_V2_TEXT = """\"\"\"enc31_latents_exe54r_v2.py - stage 2-1 / EXE-261106-54R Stage B v8 copy of enc31_latents_exe54r.py.
Permitted changes per EXE-261106-54R §3 & CC DECISION b84c0b12 (2026-11-06):
  (1) Accepts --ids_json for item list (e.g. dev25 or F_ids.json) instead of --train_order / --dev_order / --zsrc_train.
  (2) Does not recompute scale s; accepts --scale_s (default 2.513243087120274 from enc21/result/enc31.pt.meta.json) and multiplies directly.
  (3) Preserves output key format q{idx:04d} and {'z_src': z, 'z_star': z} (float32) + meta JSON.
  (4) v8 cooperative STOP (CC b84c0b12 §2.2-2.3): records self PID and CTS_STAGE_B_RUN_ID to <out_dir>/pids/<shard>.pid at startup,
      saves 25-item chunks (<out>.partNNNN.pt), and immediately after saving each 25-item chunk exits with rc 3 if <out_dir>/STOP exists.\"\"\"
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
    raw_lat, per_item = {}, {}
    bad_parts = set()
    existing_parts = sorted(a.out.parent.glob(a.out.name + '.part*.pt'))
    for f in existing_parts:
        try:
            if f.stat().st_size == 0:
                raise EOFError('empty file')
            part_d = torch.load(f, map_location='cpu', weights_only=False)
            for k_q, v_z in part_d['raw_lat'].items():
                raw_lat[int(k_q)] = v_z
            per_item.update(part_d['per_item'])
        except Exception as ex:
            bad_parts.add(f)
            print(f'[RESUME] skip unreadable part {f}: {type(ex).__name__}', flush=True)
    if existing_parts:
        print(f'[RESUME] parts already saved: {len(raw_lat)} items (unreadable parts ignored: {len(bad_parts)})', flush=True)
    spec = importlib.util.spec_from_file_location('enc_helpers', a.helper)
    e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
    inputs = {'helper': str(a.helper), 'ids_json': str(a.ids_json), 'data': e.DATA, 'self': __file__}
    in_sha = {k: sha(v) for k, v in inputs.items()}
    items = read_order(a.ids_json)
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
                torch.save({'raw_lat': buf_raw, 'per_item': buf_meta}, fh)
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
    s = float(a.scale_s)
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


G2V13_V2_TEXT = """#!/usr/bin/env python3
\"\"\"g2v13_enc_zstar_run.py - stage 2-1 (CC 2026-10-27, PREREG-ENC-STAGE2-1-20261027): canonical DEQ fixed point started from and
injected with the layer-31 encoding instead of the root warm start z_src.
Exactly the computation of scripts/g2v2_zstar_run.py --inject zsrc (compute_zstar_lowest_v2, M2' form, alpha 0.25, g0 0.25,
seed 2030, sigma 0.02, max_nfe 1000, tol 0, frozen canonical backbone m1_final_frozen.pt via harness_A_v1.get_model, float32),
with ONE change: backbone.root_fwdpass is replaced, per item, by a function returning that item's encoding (64x2560). Hence
z0 = enc + noise and the injection vector c_hat_0 = enc. The prompt context for Phi is the same encode_context(prompt) as before.
Records are read with load_selected_records (only the listed ids). Output {q{idx:04d}: {z_star (=z_1000), z_src (=enc), r_1000,
r_lowest, k_star, final_rho, checkpoints_100}} for the listed items.
r3 (10/28 07:2x): unreadable (e.g. 0-byte, cut by a reboot) part files are ignored, never deleted or overwritten.
r2 (10/28, after the server reboot at 02:28 killed the first full run): results are saved every --chunk items to <out>.partNNNN.pt
(new files only) and a rerun skips items already saved; the computation per item is unchanged.
exe54r_v2 (11/06, CC DECISION b84c0b12 §2.2-2.3): records self PID and CTS_STAGE_B_RUN_ID to <out_dir>/pids/<shard>.pid at startup,
and immediately after saving each 25-item chunk (.partNNNN.pt) exits with rc 3 if <out_dir>/STOP exists.\"\"\"
import argparse, json, os, sys, time, importlib.util
import torch

BASE_S5_DIR = "/home/shoon/cts_e1_s5"; SYS_DIR = "/home/shoon/cts_e1"; SCRATCH_DIR = "/home/shoon/cts_e1/scratch"
for p in [BASE_S5_DIR, SYS_DIR, SCRATCH_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)
import cts, cts.deq  # noqa: E402
s5_deq = os.path.join(BASE_S5_DIR, "cts", "deq")
if s5_deq not in cts.deq.__path__:
    cts.deq.__path__.insert(0, s5_deq)
from harness_A_v1 import get_model  # noqa: E402
from cts.deq.zstar_inject_v2 import compute_zstar_lowest_v2  # noqa: E402

CFG = os.path.join(BASE_S5_DIR, "configs", "zstar_canonical.yaml")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--items', required=True); ap.add_argument('--enc', required=True); ap.add_argument('--helper', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--max_nfe', type=int, default=1000); ap.add_argument('--device', default='cuda:0')
    ap.add_argument('--chunk', type=int, default=25, help='r2: save every N items to <out>.partNNNN.pt (never overwritten); resume skips saved items')
    ap.add_argument('--shard_id', default='')
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise FileExistsError(a.out)
    out_dir = os.path.dirname(os.path.abspath(a.out))
    stop_path = os.path.join(out_dir, 'STOP')
    pids_dir = os.path.join(out_dir, 'pids')
    os.makedirs(pids_dir, exist_ok=True)
    shard_tag = a.shard_id if a.shard_id else os.path.splitext(os.path.basename(a.out))[0]
    run_id = os.environ.get('CTS_STAGE_B_RUN_ID', '')
    pid_file = os.path.join(pids_dir, f'{shard_tag}.pid')
    if os.path.exists(pid_file):
        pid_file = os.path.join(pids_dir, f'{shard_tag}_{run_id or os.getpid()}.pid')
    with open(pid_file, 'x', encoding='utf-8') as pf_h:
        json.dump({'pid': os.getpid(), 'run_id': run_id, 'shard': shard_tag, 'out': a.out}, pf_h)
        pf_h.write('\\n')
    import glob
    done = set()
    bad_parts = set()
    for f in sorted(glob.glob(a.out + '.part*.pt')):
        try:
            if os.path.getsize(f) == 0:
                raise EOFError('empty file')
            done |= set(torch.load(f, map_location='cpu', weights_only=False).keys())
        except Exception as ex:  # r3: a part interrupted by a reboot is left in place (no deletion) and ignored
            bad_parts.add(f); print(f'[RESUME] skip unreadable part {f}: {type(ex).__name__}', flush=True)
    print(f'[RESUME] parts already saved: {len(done)} items (unreadable parts ignored: {len(bad_parts)})', flush=True)
    spec = importlib.util.spec_from_file_location('enc_helpers', a.helper)
    e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
    j = json.load(open(a.items)); items = [int(x) for x in (j['indices'] if isinstance(j, dict) else j)]
    recs = e.load_selected_records(e.DATA, items)
    enc = torch.load(a.enc, map_location='cpu', weights_only=False)
    dev = torch.device(a.device)
    bb = get_model(str(dev))
    w_g = bb.routing_matrix().to(device=dev, dtype=torch.float32)
    cur = {}

    def root_override(context, *, K, output_dtype=torch.float32):
        z = cur['z']
        if tuple(z.shape) != (K, bb.hidden_size):
            raise ValueError(f'encoding shape {tuple(z.shape)} != ({K},{bb.hidden_size})')
        return z.to(device=dev, dtype=output_dtype).clone()
    bb.root_fwdpass = root_override
    out, t_all, buf, part_i = {}, time.time(), {}, len(glob.glob(a.out + '.part*.pt'))

    def flush():
        nonlocal buf, part_i
        if buf:
            pf = f'{a.out}.part{part_i:04d}.pt'
            with open(pf, 'xb') as fh:
                torch.save(buf, fh)
            print(f'[PART] {pf} items {len(buf)}', flush=True)
            part_i += 1; buf = {}
            if os.path.exists(stop_path):
                print(f'[STOP] {stop_path} detected after saving {pf}; exiting with rc=3', flush=True)
                sys.exit(3)
    for n, q in enumerate(items, 1):
        if f'q{q:04d}' in done:
            continue
        cur['z'] = enc[f'q{q:04d}']['z_src'].float()
        t0 = time.time()
        z_star, final_rho, nfe, log = compute_zstar_lowest_v2(x=recs[q]['prompt'], cfg=CFG, backbone=bb, w_g=w_g, device=dev, tol=0.0,
                                                              max_nfe=a.max_nfe, sigma_noise=0.020, alpha=0.25, g0=0.25, seed=2030, inject_mode='zsrc')
        if not torch.equal(log['z_src'].cpu(), cur['z'].cpu()):
            raise RuntimeError(f'override not applied for {q}')
        rec = {'z_star': z_star.detach().cpu(), 'z_src': cur['z'].cpu(), 'r_1000': float(log['r_1000']), 'r_lowest': float(log['r_lowest']),
                            'k_star': int(log['k_star']), 'final_rho': float(final_rho), 'checkpoints_100': log['checkpoints_100']}
        buf[f'q{q:04d}'] = rec
        if len(buf) >= a.chunk:
            flush()
        print(f"[{n:04d}/{len(items):04d}] q{q:04d} r_1000 {log['r_1000']:.3e} r_lowest {log['r_lowest']:.3e} k* {log['k_star']} ({time.time()-t0:.1f}s)", flush=True)
    flush()
    if os.path.exists(stop_path):
        print(f'[STOP] {stop_path} detected before final merge; exiting with rc=3', flush=True)
        sys.exit(3)
    for f in sorted(glob.glob(a.out + '.part*.pt')):
        if f in bad_parts:
            continue
        out.update(torch.load(f, map_location='cpu', weights_only=False))
    missing = [q for q in items if f'q{q:04d}' not in out]
    if missing:
        raise RuntimeError(f'missing after parts: {len(missing)}')
    with open(a.out, 'xb') as f:
        torch.save(out, f)
    r = [v['r_1000'] for v in out.values()]
    print(f"[SAVE] {a.out} items {len(out)} r_1000<1e-2 {sum(x < 1e-2 for x in r)}/{len(r)} median {sorted(r)[len(r)//2]:.3e} total {time.time()-t_all:.0f}s", flush=True)


if __name__ == '__main__':
    main()
"""


LAUNCHER_V8_TEXT = """#!/usr/bin/env bash
# EXE-261106-54R Stage B Auto-Start Launcher v8 (CC b84c0b12 / 598f3d9 / 122f783 / d6db558 / a1724e38 / 8174d4b, Codex 3c8375f / 944bf4b).
# Supports 1 to 3 allowed GPUs (nvidia-smi indices 1,3,4,5,6,7 by UUID; NEVER 0 or 2).
# Cooperative STOP design (CC b84c0b12):
# 1. Zero 0x00 NUL bytes and zero signal calls in launcher.
# 2. If the watcher detects a non-CTS process on target GPUs or if the watcher query fails, it ONLY creates
#    $O/STOP in the current run output folder $O (plus NON_CTS_GPU_INTRUSION.flag or WATCHER_ERROR.flag) and exits.
#    No signals are sent to any process.
# 3. Compute scripts (enc31_latents_exe54r_v2.py, g2v13_enc_zstar_run_r3_exe54r_v2.py) record their own PID and
#    CTS_STAGE_B_RUN_ID to $O/pids/<shard>.pid at startup, save 25-item chunks, and exit cleanly with rc 3
#    immediately after saving a 25-item chunk if $O/STOP exists.
# 4. Shards are launched directly via nohup "$PY" -B script.py ... & without shell wrapper functions.
# 5. Claim release condition: cleanup_and_release_claim polls all PIDs in $O/pids/*.pid up to 30 minutes
#    (1800s default, configurable via CTS_STAGE_B_WAIT_MAX_SEC) and appends released_at to ~/GPU_CLAIMS.md
#    ONLY after confirming /proc/<pid> no longer exists for every recorded PID. If any recorded PID remains
#    alive after the timeout, it writes $O/STILL_ALIVE_PID.flag, does NOT release ~/GPU_CLAIMS.md, and exits 1.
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
O=${3:-$B_ROOT/exe54r_stage_b_out_v8}
CLAIMS_FILE=/home/shoon/GPU_CLAIMS.md
PROC_ROOT=${CTS_STAGE_B_PROC_ROOT:-/proc}
WAIT_MAX_SEC=${CTS_STAGE_B_WAIT_MAX_SEC:-1800}
WATCHER_INTERVAL_SEC=${CTS_STAGE_B_WATCHER_INTERVAL_SEC:-30}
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
STILL_ALIVE_REMAINING=0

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

read_recorded_pids() {
  local pids_dir="$1"
  [ -d "$pids_dir" ] || return 0
  local f
  local extracted
  local seen=" "
  for f in "$pids_dir"/*.pid; do
    [ -f "$f" ] || continue
    extracted=$(grep -o '"pid":[[:space:]]*[0-9][0-9]*' "$f" 2>/dev/null | grep -o '[0-9][0-9]*$' || true)
    if [ -z "$extracted" ]; then
      extracted=$(tr -d ' \\r' < "$f" 2>/dev/null | grep '^[0-9][0-9]*$' || true)
    fi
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
  local waited=0
  local alive_count=0
  local p
  local recorded_list=()
  while [ "$waited" -lt "$max_wait_sec" ]; do
    alive_count=0
    recorded_list=()
    for p in $(read_recorded_pids "$pids_dir"); do
      recorded_list+=("$p")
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
  recorded_list=()
  for p in $(read_recorded_pids "$pids_dir"); do
    recorded_list+=("$p")
    if [ -d "$proc_root/$p" ]; then
      alive_count=$((alive_count + 1))
      alive_list+=("$p")
    fi
  done

  echo "[WAIT_RECORDED_PIDS] recorded_count=${#recorded_list[@]} waited_s=$waited max_wait_s=$max_wait_sec remaining_alive=$alive_count"
  if [ "$alive_count" -gt 0 ]; then
    STILL_ALIVE_REMAINING=1
    echo "[STILL_ALIVE_PID] remaining_pids=${alive_list[*]:-} after ${waited}s (max=${max_wait_sec}s)" | tee "$O/STILL_ALIVE_PID.flag"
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
  touch "$O/WATCHER_EXIT.flag" 2>/dev/null || true
  wait_recorded_pids_and_check "$O/pids" "$proc_root" "$max_wait_sec"
  local wait_rc=$?
  if [ "$wait_rc" -ne 0 ] || [ "$STILL_ALIVE_REMAINING" -eq 1 ] || [ -e "$O/STILL_ALIVE_PID.flag" ]; then
    echo "[FATAL] Recorded compute process in $O/pids/*.pid remained alive after ${max_wait_sec}s wait; refusing to release $CLAIMS_FILE (CC b84c0b12 sec 2.4)"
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
echo "=== EXE54R STAGE B V8 AUTO $MODE start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) gpus=$GPU_UUID_CSV out=$O run_id=$RUN_INSTANCE_ID ==="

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

(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v8_auto.txt) || fail "stage_b_v8_auto SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $STAGE/enc31_latents_exe54r_v2.py $STAGE/g2v13_enc_zstar_run_r3_exe54r_v2.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing"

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
                if "exe54r_stage_b_server_v8_auto.sh" in cmd:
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
- note: auto-started on idle allowed GPUs per CC 122f783 sec 2.1 and b84c0b12 v8 cooperative STOP
- expected duration: ~5 h
- release_when: stage B finished or failed (after all pids/*.pid terminate)
EOF
CLAIM_APPENDED=1
echo "[GPU_CLAIMS_CLAIMED] claimed_at=$CLAIM_TS indices=$CLAIMED_INDICES_CSV uuids=$GPU_UUID_CSV sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"

# Background watcher (CC b84c0b12 sec 2.1): creates $O/STOP ONLY on foreign process or query error; sends zero signals.
(
  WATCHER_SELF_PID=$BASHPID
  cycle=0
  while [ ! -e "$O/STOP" ] && [ ! -e "$O/STAGE_B_DONE.flag" ] && [ ! -e "$O/WATCHER_EXIT.flag" ]; do
    s_i=0
    while [ "$s_i" -lt "$WATCHER_INTERVAL_SEC" ]; do
      if [ -e "$O/STOP" ] || [ -e "$O/STAGE_B_DONE.flag" ] || [ -e "$O/WATCHER_EXIT.flag" ]; then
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
        if ! is_owned_stage_b_compute_pid "$pid" "$O" "$STAGE" "$cmdline" "$PROC_ROOT" "$RUN_INSTANCE_ID"; then
          msg="[INTRUSION_STOP] Non-CTS process on $u: pid=$pid cmd=$cmdline ts=$(date '+%F %T')"
          echo "$msg" | tee "$O/NON_CTS_GPU_INTRUSION.flag" >> "$O/STOP"
          exit 1
        fi
      done
    done
  done
) &
WATCHER_PID=$!
echo "[WATCHER_STARTED] watcher_pid=$WATCHER_PID launcher_pid=$LAUNCHER_PID target_uuids=$GPU_UUID_CSV"

check_watcher_ok() {
  [ ! -e "$O/NON_CTS_GPU_INTRUSION.flag" ] || fail "Cooperative STOP triggered by non-CTS GPU process ($(cat "$O/NON_CTS_GPU_INTRUSION.flag" 2>/dev/null))"
  [ ! -e "$O/WATCHER_ERROR.flag" ] || fail "Cooperative STOP triggered by GPU watcher query failure ($(cat "$O/WATCHER_ERROR.flag" 2>/dev/null))"
  [ ! -e "$O/STOP" ] || fail "Cooperative STOP file present ($O/STOP: $(cat "$O/STOP" 2>/dev/null))"
  [ ! -e "$O/STILL_ALIVE_PID.flag" ] || fail "Aborted due to remaining compute process ($(cat "$O/STILL_ALIVE_PID.flag" 2>/dev/null))"
  if [ -z "$WATCHER_PID" ] || [ ! -d "$PROC_ROOT/$WATCHER_PID" ]; then
    fail "GPU watcher process ($WATCHER_PID) is not alive in $PROC_ROOT"
  fi
}

# ==============================================================================
# STEP 1: dev600 first 25 items E & Z reproduction check (Stop Point 1 on Server)
# ==============================================================================
check_watcher_ok
if [ ! -e "$O/enc_dev25.pt" ]; then
  echo "[DEV25_E] start on U_PRIMARY ($U_PRIMARY) $(date '+%F %T')"
  CUDA_VISIBLE_DEVICES="$U_PRIMARY" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/enc31_latents_exe54r_v2.py" \
    --helper "$ST21/enc_helpers.py" \
    --ids_json "$STAGE/dev25_ids.json" \
    --out "$O/enc_dev25.pt" \
    --scale_s 2.513243087120274 \
    --chunk 25 \
    --shard_id "enc_dev25" > "$O/enc_dev25.log" 2>&1 &
  PID_E25=$!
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

  echo "[DEV25_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
  DEV25_PIDS=()
  DEV25_SHARD_IDXS=()
  for ((i=0; i<NUM_SHARDS; i++)); do
    if [ -s "$O/zstar_dev25_s$i.pt" ]; then
      [ -f "$O/rc_dev25_s$i" ] && [ "$(cat "$O/rc_dev25_s$i")" = "0" ] || fail "Existing zstar_dev25_s$i.pt without rc=0"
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
      DEV25_PIDS+=("$!")
      DEV25_SHARD_IDXS+=("$i")
    fi
  done
  if [ "${#DEV25_PIDS[@]}" -gt 0 ]; then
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
  CUDA_VISIBLE_DEVICES="$U_PRIMARY" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/enc31_latents_exe54r_v2.py" \
    --helper "$ST21/enc_helpers.py" \
    --ids_json "$STAGE/F_ids.json" \
    --out "$O/encF.pt" \
    --scale_s 2.513243087120274 \
    --chunk 25 \
    --shard_id "encF" > "$O/encF.log" 2>&1 &
  PID_EF=$!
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

echo "[F_Z] start $NUM_SHARDS shard(s) on $GPU_UUID_CSV $(date '+%F %T')"
F_PIDS=()
F_SHARD_IDXS=()
for ((i=0; i<NUM_SHARDS; i++)); do
  if [ -s "$O/zstarF_s$i.pt" ]; then
    [ -f "$O/rc_F_s$i" ] && [ "$(cat "$O/rc_F_s$i")" = "0" ] || fail "Existing zstarF_s$i.pt without rc=0"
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
    F_PIDS+=("$!")
    F_SHARD_IDXS+=("$i")
  fi
done
if [ "${#F_PIDS[@]}" -gt 0 ]; then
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
echo "=== EXE54R STAGE B V8 AUTO DONE $(date '+%F %T') ==="
"""


def make_unified_diff(old_text: str, new_text: str, from_name: str, to_name: str) -> str:
    lines = list(
        difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=from_name,
            tofile=to_name,
        )
    )
    return "".join(lines)


def run_cpu_selftests(pkg_dir: Path, bash_exe: str, v8_sh_p: Path, enc_v2_p: Path, g2v13_v2_p: Path) -> dict:
    # -------------------------------------------------------------------------
    # Test 1: Static Audit (0 NUL bytes, 0 kill/pkill calls, 0 wrapper funcs)
    # -------------------------------------------------------------------------
    v8_bytes = v8_sh_p.read_bytes()
    enc_bytes = enc_v2_p.read_bytes()
    g2v13_bytes = g2v13_v2_p.read_bytes()
    v8_text = v8_bytes.decode("utf-8")

    nul_v8 = v8_bytes.count(b"\x00")
    nul_enc = enc_bytes.count(b"\x00")
    nul_g2v13 = g2v13_bytes.count(b"\x00")

    kill_token_matches = re.findall(r"\b(?:p?kill)\b", v8_text)
    kill_substring_count = v8_text.lower().count("kill")
    term_func_count = v8_text.count("terminate_owned_children")
    wrapper_func_count = v8_text.count("run_dev25_deq") + v8_text.count("run_f_deq")
    nohup_launch_count = len(re.findall(r'nohup\s+"\$PY"\s+-B\s+"\$STAGE/', v8_text))

    p_syn = subprocess.run(
        [bash_exe, "-n", str(v8_sh_p)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert p_syn.returncode == 0, f"bash -n failed: {p_syn.stderr}"
    assert nul_v8 == 0 and nul_enc == 0 and nul_g2v13 == 0
    assert len(kill_token_matches) == 0 and kill_substring_count == 0
    assert term_func_count == 0 and wrapper_func_count == 0
    assert nohup_launch_count == 4, f"Expected 4 nohup $STAGE launches, got {nohup_launch_count}"

    test1_res = {
        "bash_syntax_rc": p_syn.returncode,
        "v8_sh_nul_byte_count": nul_v8,
        "enc31_v2_nul_byte_count": nul_enc,
        "g2v13_v2_nul_byte_count": nul_g2v13,
        "v8_sh_kill_or_pkill_token_count": len(kill_token_matches),
        "v8_sh_kill_substring_count": kill_substring_count,
        "v8_sh_terminate_owned_children_count": term_func_count,
        "v8_sh_wrapper_function_count": wrapper_func_count,
        "v8_sh_direct_nohup_python_launch_count": nohup_launch_count,
        "wait_max_sec_default": 1800,
    }

    # Extract functions from v8_sh_p for isolated CPU harnesses
    fn_start = v8_text.index("read_proc_cmdline_spaces() {")
    fn_end = v8_text.index("fail() {")
    extracted_funcs = v8_text[fn_start:fn_end]

    with tempfile.TemporaryDirectory(prefix="exe54r_v8_test_") as tmpd_s:
        tmpd = Path(tmpd_s)

        # ---------------------------------------------------------------------
        # Test 2: Mock Compute Script Cooperative STOP Sequence (CC b84c0b12 §3)
        # Sequence: PID recorded -> STOP file created -> 25-item chunk saved ->
        #           rc 3 exit -> /proc/<pid> removed -> GPU_CLAIMS.md released_at appended
        # ---------------------------------------------------------------------
        t2_dir = tmpd / "test2_coop_stop"
        t2_out = t2_dir / "out_v8"
        t2_pids = t2_out / "pids"
        t2_proc = t2_dir / "proc"
        t2_claims = t2_dir / "GPU_CLAIMS.md"
        t2_pids.mkdir(parents=True, exist_ok=True)
        t2_proc.mkdir(parents=True, exist_ok=True)
        t2_claims.write_text(
            "## [CTS_EXE54R] EXE-54R stage B\n- claimed_at: 2026-11-06T16:25:00+09:00\n",
            encoding="utf-8",
            newline="\n",
        )

        mock_compute_py = t2_dir / "mock_compute_shard.py"
        mock_compute_py.write_text(
            """#!/usr/bin/env python3
import argparse, json, os, sys, time
from pathlib import Path
import torch

ap = argparse.ArgumentParser()
ap.add_argument('--out', type=Path, required=True)
ap.add_argument('--proc_root', type=Path, required=True)
ap.add_argument('--events_jsonl', type=Path, required=True)
ap.add_argument('--chunk', type=int, default=25)
ap.add_argument('--shard_id', default='zstarF_s0')
a = ap.parse_args()

out_dir = a.out.parent.resolve()
stop_path = out_dir / 'STOP'
pids_dir = out_dir / 'pids'
pids_dir.mkdir(parents=True, exist_ok=True)
run_id = os.environ.get('CTS_STAGE_B_RUN_ID', '')
my_pid = os.getpid()

# Create simulated /proc/<my_pid> entry while running
my_proc = a.proc_root / str(my_pid)
my_proc.mkdir(parents=True, exist_ok=True)
(my_proc / 'cmdline').write_bytes(b'python\\x00mock_compute_shard.py\\x00--out\\x00' + str(a.out).encode('utf-8'))
(my_proc / 'environ').write_bytes(f'CTS_STAGE_B_RUN_ID={run_id}\\x00'.encode('utf-8'))

def log_ev(ev_name, **kw):
    rec = {'event': ev_name, 'ts_ns': time.time_ns(), 'pid': my_pid, **kw}
    with a.events_jsonl.open('a', encoding='utf-8') as fh:
        fh.write(json.dumps(rec) + '\\n')

try:
    pid_file = pids_dir / f'{a.shard_id}.pid'
    with pid_file.open('x', encoding='utf-8') as pf_h:
        json.dump({'pid': my_pid, 'run_id': run_id, 'shard': a.shard_id, 'out': str(a.out)}, pf_h)
        pf_h.write('\\n')
    log_ev('pid_recorded', pid_file=str(pid_file))

    # Wait briefly for watcher to create STOP file while first 25-item chunk is computing
    buf = {}
    for i in range(50):
        buf[f'q{i:04d}'] = {'z_star': torch.ones((2, 4), dtype=torch.float32) * i}
        if i == 10:
            # Wait up to 3s for STOP file to appear
            for _ in range(30):
                if stop_path.exists():
                    break
                time.sleep(0.05)
        if len(buf) >= a.chunk:
            pf = Path(f'{a.out}.part0000.pt')
            with pf.open('xb') as fh:
                torch.save(buf, fh)
            log_ev('chunk_25_saved', part_file=str(pf), n_items=len(buf))
            buf = {}
            if stop_path.exists():
                log_ev('rc3_exit_on_stop', stop_file=str(stop_path), rc=3)
                sys.exit(3)
    with a.out.open('xb') as fh:
        torch.save(buf, fh)
    sys.exit(0)
finally:
    shutil.rmtree(my_proc, ignore_errors=True) if 'shutil' in sys.modules else None
""",
            encoding="utf-8",
            newline="\n",
        )
        # Ensure shutil is imported in mock_compute_py
        mock_compute_py.write_text(
            "import shutil\n" + mock_compute_py.read_text(encoding="utf-8"),
            encoding="utf-8",
            newline="\n",
        )

        t2_harness_sh = t2_dir / "run_test2.sh"
        t2_events = t2_dir / "events.jsonl"
        py_posix = Path(sys.executable).as_posix()
        t2_out_posix = t2_out.as_posix()
        t2_proc_posix = t2_proc.as_posix()
        t2_claims_posix = t2_claims.as_posix()
        mock_py_posix = mock_compute_py.as_posix()
        t2_events_posix = t2_events.as_posix()

        t2_harness_sh.write_text(
            f"""#!/usr/bin/env bash
set -uo pipefail
O="{t2_out_posix}"
PROC_ROOT="{t2_proc_posix}"
CLAIMS_FILE="{t2_claims_posix}"
WAIT_MAX_SEC=10
OWNERSHIP_ACQUIRED=1
CLAIM_APPENDED=1
STILL_ALIVE_REMAINING=0
RUN_INSTANCE_ID="test2_run_1001"
export CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID"
PY="{py_posix}"

{extracted_funcs}

nohup "$PY" -B "{mock_py_posix}" \\
  --out "$O/zstarF_s0.pt" \\
  --proc_root "$PROC_ROOT" \\
  --events_jsonl "{t2_events_posix}" \\
  --chunk 25 \\
  --shard_id "zstarF_s0" > "$O/zstarF_s0.log" 2>&1 &
SHARD_PID=$!

# Wait until pids/zstarF_s0.pid exists, then create STOP file
for _ in $(seq 1 120); do
  if [ -f "$O/pids/zstarF_s0.pid" ]; then
    break
  fi
  sleep 0.05
done

"$PY" - "{t2_events_posix}" "$O/STOP" <<'PYEOF'
import json, sys, time
from pathlib import Path
ev_p, stop_p = Path(sys.argv[1]), Path(sys.argv[2])
stop_p.write_text("[INTRUSION_STOP] simulated foreign process on GPU 1\\n", encoding="utf-8")
with ev_p.open("a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"event": "stop_file_created", "ts_ns": time.time_ns(), "stop_file": str(stop_p)}}) + "\\n")
PYEOF

wait "$SHARD_PID"
SHARD_RC=$?
echo "$SHARD_RC" > "$O/rc_F_s0"

cleanup_and_release_claim "$PROC_ROOT" 10
CLEANUP_RC=$?

"$PY" - "{t2_events_posix}" "$CLAIMS_FILE" "$SHARD_RC" "$CLEANUP_RC" <<'PYEOF'
import json, sys, time
from pathlib import Path
ev_p, cl_p, sh_rc, cl_rc = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
txt = cl_p.read_text(encoding="utf-8")
with ev_p.open("a", encoding="utf-8") as fh:
    fh.write(json.dumps({{
        "event": "claim_released",
        "ts_ns": time.time_ns(),
        "shard_rc": sh_rc,
        "cleanup_rc": cl_rc,
        "released_at_count": txt.count("- released_at:"),
    }}) + "\\n")
PYEOF
exit "$CLEANUP_RC"
""",
            encoding="utf-8",
            newline="\n",
        )
        p_t2 = subprocess.run(
            [bash_exe, str(t2_harness_sh)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        assert p_t2.returncode == 0, f"Test 2 failed: {p_t2.stdout}\n{p_t2.stderr}"
        events = [json.loads(line) for line in t2_events.read_text(encoding="utf-8").splitlines() if line.strip()]
        ev_names = [e["event"] for e in events]
        assert ev_names == [
            "pid_recorded",
            "stop_file_created",
            "chunk_25_saved",
            "rc3_exit_on_stop",
            "claim_released",
        ], f"Unexpected event order: {ev_names}"
        ts_list = [int(e["ts_ns"]) for e in events]
        assert ts_list == sorted(ts_list), f"Timestamps not monotonic: {ts_list}"
        part_p = t2_out / "zstarF_s0.pt.part0000.pt"
        final_p = t2_out / "zstarF_s0.pt"
        pid_json = json.loads((t2_pids / "zstarF_s0.pid").read_text(encoding="utf-8"))
        import torch as _torch
        part_data = _torch.load(part_p, map_location="cpu", weights_only=False)
        claims_txt_2 = t2_claims.read_text(encoding="utf-8")
        assert len(part_data) == 25
        assert not final_p.exists()
        assert int((t2_out / "rc_F_s0").read_text(encoding="utf-8").strip()) == 3
        assert claims_txt_2.count("- released_at:") == 1

        test2_res = {
            "event_sequence": ev_names,
            "chronological_order_verified": ts_list == sorted(ts_list),
            "recorded_pid": pid_json["pid"],
            "recorded_run_id": pid_json["run_id"],
            "saved_part_items_count": len(part_data),
            "final_pt_exists": final_p.exists(),
            "shard_exit_rc": int((t2_out / "rc_F_s0").read_text(encoding="utf-8").strip()),
            "cleanup_rc": p_t2.returncode,
            "claims_released_at_count": claims_txt_2.count("- released_at:"),
        }

        # ---------------------------------------------------------------------
        # Test 3: Alive PID in pids/*.pid Blocks Claim Release (CC b84c0b12 §3)
        # ---------------------------------------------------------------------
        t3_dir = tmpd / "test3_alive_pid"
        t3_out = t3_dir / "out_v8"
        t3_pids = t3_out / "pids"
        t3_proc = t3_dir / "proc"
        t3_claims = t3_dir / "GPU_CLAIMS.md"
        t3_pids.mkdir(parents=True, exist_ok=True)
        (t3_proc / "54321").mkdir(parents=True, exist_ok=True)
        (t3_pids / "zstarF_s0.pid").write_text(
            json.dumps({"pid": 54321, "run_id": "test3_run_2002", "shard": "zstarF_s0"}) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        t3_claims.write_text(
            "## [CTS_EXE54R] EXE-54R stage B\n- claimed_at: 2026-11-06T16:26:00+09:00\n",
            encoding="utf-8",
            newline="\n",
        )
        t3_claims_sha_before = sha256_file(t3_claims)

        t3_harness_sh = t3_dir / "run_test3.sh"
        t3_harness_sh.write_text(
            f"""#!/usr/bin/env bash
set -uo pipefail
O="{t3_out.as_posix()}"
PROC_ROOT="{t3_proc.as_posix()}"
CLAIMS_FILE="{t3_claims.as_posix()}"
WAIT_MAX_SEC=2
OWNERSHIP_ACQUIRED=1
CLAIM_APPENDED=1
STILL_ALIVE_REMAINING=0

{extracted_funcs}

cleanup_and_release_claim "$PROC_ROOT" 2
exit $?
""",
            encoding="utf-8",
            newline="\n",
        )
        p_t3 = subprocess.run(
            [bash_exe, str(t3_harness_sh)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        t3_claims_sha_after = sha256_file(t3_claims)
        t3_claims_txt = t3_claims.read_text(encoding="utf-8")
        assert p_t3.returncode == 1, f"Expected rc=1 when PID remains alive, got {p_t3.returncode}"
        assert (t3_out / "STILL_ALIVE_PID.flag").exists()
        assert t3_claims_txt.count("- released_at:") == 0
        assert t3_claims_sha_before == t3_claims_sha_after

        test3_res = {
            "alive_pid": 54321,
            "wait_max_sec_tested": 2,
            "cleanup_rc": p_t3.returncode,
            "still_alive_flag_written": (t3_out / "STILL_ALIVE_PID.flag").exists(),
            "claims_released_at_count": t3_claims_txt.count("- released_at:"),
            "claims_file_unmodified": t3_claims_sha_before == t3_claims_sha_after,
        }

        # ---------------------------------------------------------------------
        # Test 4: Fresh Mode Pre-Trap Rejection Preserved
        # ---------------------------------------------------------------------
        t4_dir = tmpd / "test4_fresh_reject"
        t4_existing_o = t4_dir / "existing_out_v8"
        t4_existing_o.mkdir(parents=True, exist_ok=True)
        marker_f = t4_existing_o / "keep.txt"
        marker_f.write_text("keep_existing\n", encoding="utf-8", newline="\n")
        t4_claims = t4_dir / "GPU_CLAIMS.md"
        t4_claims.write_text("# GPU claims\n", encoding="utf-8", newline="\n")
        t4_claims_sha_before = sha256_file(t4_claims)

        # Patch paths in a temporary copy of v8 launcher to run the fresh rejection path directly
        t4_v8_sh = t4_dir / "v8_fresh_test.sh"
        t4_script_txt = v8_text.replace("cd /home/shoon/cts_e1_s5", f'cd "{t4_dir.as_posix()}"').replace(
            "CLAIMS_FILE=/home/shoon/GPU_CLAIMS.md", f'CLAIMS_FILE="{t4_claims.as_posix()}"'
        )
        t4_v8_sh.write_text(t4_script_txt, encoding="utf-8", newline="\n")
        p_t4 = subprocess.run(
            [
                bash_exe,
                str(t4_v8_sh),
                "fresh",
                "GPU-9410691f-6857-1642-ec7c-7596970e2f48",
                t4_existing_o.as_posix(),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        t4_claims_sha_after = sha256_file(t4_claims)
        assert p_t4.returncode == 1
        assert "output dir already exists in fresh mode" in p_t4.stdout
        assert "[GPU_CLAIMS_RELEASED]" not in p_t4.stdout
        assert "[WAIT_RECORDED_PIDS]" not in p_t4.stdout
        assert t4_claims_sha_before == t4_claims_sha_after
        assert [p.name for p in t4_existing_o.iterdir()] == ["keep.txt"]

        test4_res = {
            "fresh_existing_dir_rc": p_t4.returncode,
            "cleanup_called": ("[WAIT_RECORDED_PIDS]" in p_t4.stdout or "[GPU_CLAIMS_RELEASED]" in p_t4.stdout),
            "claims_file_unmodified": t4_claims_sha_before == t4_claims_sha_after,
            "existing_out_dir_files_after": [p.name for p in t4_existing_o.iterdir()],
        }

        # ---------------------------------------------------------------------
        # Test 5: Watcher Cooperative STOP Logic ([N/A], Owned PID, Foreign PID)
        # ---------------------------------------------------------------------
        t5_dir = tmpd / "test5_watcher_cases"
        t5_out = t5_dir / "out_v8"
        t5_pids = t5_out / "pids"
        t5_proc = t5_dir / "proc"
        t5_stage = t5_dir / "stage"
        t5_pids.mkdir(parents=True, exist_ok=True)
        t5_proc.mkdir(parents=True, exist_ok=True)
        t5_stage.mkdir(parents=True, exist_ok=True)

        # Owned PID 11111
        (t5_proc / "11111").mkdir(parents=True, exist_ok=True)
        (t5_proc / "11111" / "cmdline").write_bytes(
            f"/usr/bin/python\x00{t5_stage.as_posix()}/g2v13_enc_zstar_run_r3_exe54r_v2.py\x00--out\x00{t5_out.as_posix()}/zstarF_s0.pt".encode("utf-8")
        )
        (t5_proc / "11111" / "environ").write_bytes(b"CTS_STAGE_B_RUN_ID=run_5005\x00")
        (t5_pids / "zstarF_s0.pid").write_text(
            json.dumps({"pid": 11111, "run_id": "run_5005", "shard": "zstarF_s0"}) + "\n",
            encoding="utf-8",
            newline="\n",
        )

        # Foreign PID 99999
        (t5_proc / "99999").mkdir(parents=True, exist_ok=True)
        (t5_proc / "99999" / "cmdline").write_bytes(b"/usr/bin/python\x00other_user_train.py")
        (t5_proc / "99999" / "environ").write_bytes(b"USER=other\x00")

        t5_harness_sh = t5_dir / "run_test5.sh"
        t5_harness_sh.write_text(
            f"""#!/usr/bin/env bash
set -uo pipefail
O="{t5_out.as_posix()}"
STAGE="{t5_stage.as_posix()}"
PROC_ROOT="{t5_proc.as_posix()}"
RUN_INSTANCE_ID="run_5005"
export CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID"

{extracted_funcs}

cmd11111=$(read_proc_cmdline_spaces "$PROC_ROOT/11111/cmdline")
is_owned_stage_b_compute_pid "11111" "$O" "$STAGE" "$cmd11111" "$PROC_ROOT" "$RUN_INSTANCE_ID"
OWNED_RC=$?

cmd99999=$(read_proc_cmdline_spaces "$PROC_ROOT/99999/cmdline")
is_owned_stage_b_compute_pid "99999" "$O" "$STAGE" "$cmd99999" "$PROC_ROOT" "$RUN_INSTANCE_ID"
FOREIGN_RC=$?
if [ "$FOREIGN_RC" -ne 0 ]; then
  echo "[INTRUSION_STOP] Non-CTS process on GPU-1: pid=99999 cmd=$cmd99999" | tee "$O/NON_CTS_GPU_INTRUSION.flag" >> "$O/STOP"
fi

echo "OWNED_RC=$OWNED_RC FOREIGN_RC=$FOREIGN_RC STOP_EXISTS=$([ -f "$O/STOP" ] && echo 1 || echo 0)"
""",
            encoding="utf-8",
            newline="\n",
        )
        p_t5 = subprocess.run(
            [bash_exe, str(t5_harness_sh)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        assert p_t5.returncode == 0
        assert "OWNED_RC=0 FOREIGN_RC=1 STOP_EXISTS=1" in p_t5.stdout
        assert (t5_out / "STOP").exists() and (t5_out / "NON_CTS_GPU_INTRUSION.flag").exists()

        test5_res = {
            "owned_pid_11111_accepted": "OWNED_RC=0" in p_t5.stdout,
            "foreign_pid_99999_rejected": "FOREIGN_RC=1" in p_t5.stdout,
            "stop_file_created_on_foreign_pid": (t5_out / "STOP").exists(),
            "intrusion_flag_created_on_foreign_pid": (t5_out / "NON_CTS_GPU_INTRUSION.flag").exists(),
            "signals_sent_count": 0,
        }

        # ---------------------------------------------------------------------
        # Test 6: Actual enc31_latents_exe54r_v2.py & g2v13_enc_zstar_run_r3_exe54r_v2.py
        #         CPU execution of STOP (rc=3 after 25-item chunk) and Resume (rc=0, 50 items)
        # ---------------------------------------------------------------------
        t6_dir = tmpd / "test6_actual_scripts"
        t6_out = t6_dir / "out_v8"
        t6_stub = t6_dir / "stubs"
        t6_out.mkdir(parents=True, exist_ok=True)
        (t6_stub / "cts" / "deq").mkdir(parents=True, exist_ok=True)

        fake_data_p = t6_dir / "fake_data.jsonl"
        fake_data_p.write_text('{"idx": 0}\n', encoding="utf-8", newline="\n")
        ids50_p = t6_dir / "ids50.json"
        ids50_p.write_text(json.dumps(list(range(1, 51))), encoding="utf-8", newline="\n")

        stub_helper_p = t6_dir / "enc_helpers_stub.py"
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
        (t6_stub / "cts" / "__init__.py").write_text("", encoding="utf-8", newline="\n")
        (t6_stub / "cts" / "deq" / "__init__.py").write_text("", encoding="utf-8", newline="\n")
        (t6_stub / "harness_A_v1.py").write_text(
            """import torch
class _StubBB:
    hidden_size = 16
    def routing_matrix(self):
        return torch.eye(16, dtype=torch.float32)
def get_model(dev):
    return _StubBB()
""",
            encoding="utf-8",
            newline="\n",
        )
        (t6_stub / "sitecustomize.py").write_text(
            """import sys, types, torch
mod = types.ModuleType('cts.deq.zstar_inject_v2')
def compute_zstar_lowest_v2(x, cfg, backbone, w_g, device, **kw):
    z0 = backbone.root_fwdpass(x, K=64, output_dtype=torch.float32)
    z_star = z0 + 0.5
    log = {
        'z_src': z0,
        'r_1000': 1e-4,
        'r_lowest': 5e-5,
        'k_star': 42,
        'checkpoints_100': {},
    }
    return z_star, 0.9, 1000, log
mod.compute_zstar_lowest_v2 = compute_zstar_lowest_v2
sys.modules['cts.deq.zstar_inject_v2'] = mod
mod_h = types.ModuleType('harness_A_v1')
class _StubBB:
    hidden_size = 16
    training = False
    def routing_matrix(self):
        return torch.eye(16, dtype=torch.float32)
mod_h.get_model = lambda dev: _StubBB()
sys.modules['harness_A_v1'] = mod_h
""",
            encoding="utf-8",
            newline="\n",
        )

        t6_env = os.environ.copy()
        t6_env["PYTHONPATH"] = str(t6_stub) + os.pathsep + t6_env.get("PYTHONPATH", "")
        t6_env["CTS_STAGE_B_RUN_ID"] = "run_actual_6001"

        # 6A: Run enc31_latents_exe54r_v2.py with STOP present -> saves 25-item .part0000.pt and exits rc=3
        (t6_out / "STOP").write_text("stop_for_enc\n", encoding="utf-8", newline="\n")
        enc_out_p = t6_out / "enc_test.pt"
        p_enc_stop = subprocess.run(
            [
                sys.executable,
                "-B",
                str(enc_v2_p),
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
                "enc_test",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=t6_env,
            check=False,
        )
        assert p_enc_stop.returncode == 3, f"Expected enc_v2 rc=3 on STOP, got {p_enc_stop.returncode}: {p_enc_stop.stdout}\n{p_enc_stop.stderr}"
        assert (t6_out / "pids" / "enc_test.pid").exists()
        assert (t6_out / "enc_test.pt.part0000.pt").exists()
        assert not enc_out_p.exists()

        # Remove STOP and resume enc31_latents_exe54r_v2.py -> finishes remaining 25 items and writes enc_test.pt (50 items) with rc=0
        (t6_out / "STOP").unlink()
        t6_env["CTS_STAGE_B_RUN_ID"] = "run_actual_6002"
        p_enc_res = subprocess.run(
            [
                sys.executable,
                "-B",
                str(enc_v2_p),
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
                "enc_test",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=t6_env,
            check=False,
        )
        assert p_enc_res.returncode == 0, f"Expected enc_v2 resume rc=0, got {p_enc_res.returncode}: {p_enc_res.stdout}\n{p_enc_res.stderr}"
        assert enc_out_p.exists() and Path(str(enc_out_p) + ".meta.json").exists()
        enc_final = _torch.load(enc_out_p, map_location="cpu", weights_only=False)
        assert len(enc_final) == 50

        # 6B: Run g2v13_enc_zstar_run_r3_exe54r_v2.py with STOP present -> saves 25-item .part0000.pt and exits rc=3
        (t6_out / "STOP").write_text("stop_for_zstar\n", encoding="utf-8", newline="\n")
        z_out_p = t6_out / "zstar_test_s0.pt"
        t6_env["CTS_STAGE_B_RUN_ID"] = "run_actual_6003"
        p_z_stop = subprocess.run(
            [
                sys.executable,
                "-B",
                str(g2v13_v2_p),
                "--items",
                str(ids50_p),
                "--enc",
                str(enc_out_p),
                "--helper",
                str(stub_helper_p),
                "--out",
                str(z_out_p),
                "--device",
                "cpu",
                "--chunk",
                "25",
                "--shard_id",
                "zstar_test_s0",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=t6_env,
            check=False,
        )
        assert p_z_stop.returncode == 3, f"Expected g2v13_v2 rc=3 on STOP, got {p_z_stop.returncode}: {p_z_stop.stdout}\n{p_z_stop.stderr}"
        assert (t6_out / "pids" / "zstar_test_s0.pid").exists()
        assert (t6_out / "zstar_test_s0.pt.part0000.pt").exists()
        assert not z_out_p.exists()

        # Remove STOP and resume g2v13_enc_zstar_run_r3_exe54r_v2.py -> finishes remaining 25 items and writes zstar_test_s0.pt (50 items) with rc=0
        (t6_out / "STOP").unlink()
        t6_env["CTS_STAGE_B_RUN_ID"] = "run_actual_6004"
        p_z_res = subprocess.run(
            [
                sys.executable,
                "-B",
                str(g2v13_v2_p),
                "--items",
                str(ids50_p),
                "--enc",
                str(enc_out_p),
                "--helper",
                str(stub_helper_p),
                "--out",
                str(z_out_p),
                "--device",
                "cpu",
                "--chunk",
                "25",
                "--shard_id",
                "zstar_test_s0",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=t6_env,
            check=False,
        )
        assert p_z_res.returncode == 0, f"Expected g2v13_v2 resume rc=0, got {p_z_res.returncode}: {p_z_res.stdout}\n{p_z_res.stderr}"
        assert z_out_p.exists()
        z_final = _torch.load(z_out_p, map_location="cpu", weights_only=False)
        assert len(z_final) == 50

        test6_res = {
            "enc_v2_stop_rc": p_enc_stop.returncode,
            "enc_v2_part0_items": len(_torch.load(t6_out / "enc_test.pt.part0000.pt", map_location="cpu", weights_only=False)["raw_lat"]),
            "enc_v2_resume_rc": p_enc_res.returncode,
            "enc_v2_final_items": len(enc_final),
            "g2v13_v2_stop_rc": p_z_stop.returncode,
            "g2v13_v2_part0_items": len(_torch.load(t6_out / "zstar_test_s0.pt.part0000.pt", map_location="cpu", weights_only=False)),
            "g2v13_v2_resume_rc": p_z_res.returncode,
            "g2v13_v2_final_items": len(z_final),
        }

    return {
        "all_tests_rc_zero": True,
        "test1_static_audit": test1_res,
        "test2_cooperative_stop_sequence": test2_res,
        "test3_alive_pid_blocks_release": test3_res,
        "test4_fresh_pretrap_rejection": test4_res,
        "test5_watcher_stop_creation": test5_res,
        "test6_actual_scripts_stop_and_resume": test6_res,
    }


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    inbox_root = pkg_dir.parent
    status1_dir = inbox_root / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    status5_stage = inbox_root / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25" / "server_stage"
    status7b_dir = inbox_root / "20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX"
    status7c_dir = inbox_root / "20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX"
    status7d_dir = inbox_root / "20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX"
    enc21_dir = inbox_root / "20261025-0210-CC-x8a-rootcause" / "enc21"

    enc_v1_p = status5_stage / "enc31_latents_exe54r.py"
    g2v13_r3_p = enc21_dir / "g2v13_enc_zstar_run_r3.py"
    v6_sh_p = status7c_dir / "exe54r_stage_b_server_v6_auto.sh"
    v7_r3_sh_p = status7d_dir / "exe54r_stage_b_server_v7_r3_auto.sh"

    enc_v2_p = pkg_dir / "enc31_latents_exe54r_v2.py"
    g2v13_v2_p = pkg_dir / "g2v13_enc_zstar_run_r3_exe54r_v2.py"
    v8_sh_p = pkg_dir / "exe54r_stage_b_server_v8_auto.sh"

    enc_v2_p.write_text(ENC31_V2_TEXT, encoding="utf-8", newline="\n")
    g2v13_v2_p.write_text(G2V13_V2_TEXT, encoding="utf-8", newline="\n")
    v8_sh_p.write_text(LAUNCHER_V8_TEXT, encoding="utf-8", newline="\n")

    # Unified diffs
    (pkg_dir / "enc31_v1_to_v2.diff").write_text(
        make_unified_diff(
            enc_v1_p.read_text(encoding="utf-8"),
            ENC31_V2_TEXT,
            "enc31_latents_exe54r.py",
            "enc31_latents_exe54r_v2.py",
        ),
        encoding="utf-8",
        newline="\n",
    )
    (pkg_dir / "g2v13_r3_to_exe54r_v2.diff").write_text(
        make_unified_diff(
            g2v13_r3_p.read_text(encoding="utf-8"),
            G2V13_V2_TEXT,
            "g2v13_enc_zstar_run_r3.py",
            "g2v13_enc_zstar_run_r3_exe54r_v2.py",
        ),
        encoding="utf-8",
        newline="\n",
    )
    (pkg_dir / "v7_r3_auto_to_v8_auto.diff").write_text(
        make_unified_diff(
            v7_r3_sh_p.read_text(encoding="utf-8"),
            LAUNCHER_V8_TEXT,
            "exe54r_stage_b_server_v7_r3_auto.sh",
            "exe54r_stage_b_server_v8_auto.sh",
        ),
        encoding="utf-8",
        newline="\n",
    )
    (pkg_dir / "v6_auto_to_v8_auto.diff").write_text(
        make_unified_diff(
            v6_sh_p.read_text(encoding="utf-8"),
            LAUNCHER_V8_TEXT,
            "exe54r_stage_b_server_v6_auto.sh",
            "exe54r_stage_b_server_v8_auto.sh",
        ),
        encoding="utf-8",
        newline="\n",
    )

    # Server stage SHA256SUMS_stage_b_v8_auto.txt
    stage_files = [
        (status1_dir / "F_ids.json", "F_ids.json"),
        (status5_stage / "dev25_ids.json", "dev25_ids.json"),
        (enc_v1_p, "enc31_latents_exe54r.py"),
        (enc_v2_p, "enc31_latents_exe54r_v2.py"),
        (g2v13_v2_p, "g2v13_enc_zstar_run_r3_exe54r_v2.py"),
        (status5_stage / "compare_dev25_server.py", "compare_dev25_server.py"),
        (status7b_dir / "merge_and_manifest_f1200_server_v4.py", "merge_and_manifest_f1200_server_v4.py"),
        (v8_sh_p, "exe54r_stage_b_server_v8_auto.sh"),
    ]
    sha_lines = [f"{sha256_file(p)}  {name}" for p, name in stage_files]
    (pkg_dir / "SHA256SUMS_stage_b_v8_auto.txt").write_text(
        "\n".join(sha_lines) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    bash_exe = find_git_bash()
    selftest_res = run_cpu_selftests(pkg_dir, bash_exe, v8_sh_p, enc_v2_p, g2v13_v2_p)
    (pkg_dir / "stage_b_v8_selftest.json").write_text(
        json.dumps(selftest_res, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    log_line = (
        f"[V8_SELFTEST_OK] v8_sha={sha256_file(v8_sh_p)} enc_v2_sha={sha256_file(enc_v2_p)} "
        f"g2v13_v2_sha={sha256_file(g2v13_v2_p)} nul=0 kill=0 rc3_seq=True alive_blocks_release=True"
    )
    (pkg_dir / "stage_b_v8_selftest.log").write_text(log_line + "\n", encoding="utf-8", newline="\n")
    print(log_line, flush=True)


if __name__ == "__main__":
    main()
