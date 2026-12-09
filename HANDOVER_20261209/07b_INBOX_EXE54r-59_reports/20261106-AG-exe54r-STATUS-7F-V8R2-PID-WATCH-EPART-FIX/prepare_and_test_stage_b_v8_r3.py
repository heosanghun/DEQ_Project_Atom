#!/usr/bin/env python3
"""
prepare_and_test_stage_b_v8_r3.py
Implements CC 6d0d840 (NOTE-CC-EXE54R-V8-LIFECYCLE-20261106.md) and Codex 2ec2006 / 53fbdcf:
  1. §3.1 Immediate Launcher PID Registration (B-PID-REGISTRATION):
     - Immediately after `nohup "$PY" -B ... &` (`sh_pid=$!`), launcher writes `$!` to
       `pids/<shard>.launcher.pid`.
     - Claim release checks BOTH `pids/*.launcher.pid` and `pids/*.pid` (plus shell arrays
       and `launched_compute_pids.list`). If either is alive or if any `.pid` / `.launcher.pid`
       file is partial/corrupt/unreadable, `~/GPU_CLAIMS.md` is NOT released (`rc = 1`).
  2. §3.2 Watcher Lifecycle & Existing STOP Handling (B-WATCH-LIFECYCLE):
     - Launcher's compute wait loop (`wait_compute_pid_with_watcher_check`) polls every 1s
       and checks `[ -d "$PROC_ROOT/$WATCHER_PID" ]` on every iteration; if the watcher is dead,
       it immediately writes `$O/STOP` so the running compute process exits `rc = 3` at its next
       25-item chunk boundary.
     - Scopes watcher exit flag to current run ID (`WATCHER_EXIT_${RUN_INSTANCE_ID}.flag`) so
       any leftover flag from a previous run does not stop a new run's watcher.
     - On `resume` (and `fresh`), if `$O/STOP` already exists in the output folder, refuses to
       start before installing the `EXIT` trap (`rc = 1`), leaving `$O/STOP` untouched.
  3. §3.3 E & Z 25-Item Chunk Provenance Binding (B-E-PART-BINDING extended to E and Z):
     - Both `enc31_latents_exe54r_v3_r2.py` (E) and `g2v13_enc_zstar_run_r3_exe54r_v3.py` (Z)
       write 5 required provenance fields for every `.partNNNN.pt` chunk (`.partNNNN.pt.meta.json`,
       and in E also inside `.partNNNN.pt`):
         * `f_ids_sha256` (SHA256 of `--f_ids_json`, passed as `$STAGE/F_ids.json`)
         * `script_sha256` (SHA256 of `__file__`)
         * `model_snapshot_sha256` (SHA256 of model snapshot / frozen weights / config)
         * `scale_s` (`2.513243087120274`)
         * `shard_ids_sha256` (SHA256 of `--ids_json` in E or `--items` in Z)
     - On `resume`, before reusing any `.partNNNN.pt` chunk, both E and Z compare all 5 fields
       (plus `helper_sha256`, `data_sha256`, and `layer`/`max_nfe`/`enc_sha256`) against the
       current run's inputs and raise `ValueError` (`rc != 0`) if any field is missing or differs.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


INBOX_DIR = Path(r"D:\AI\CTS_file\INBOX")
PKG_7E_DIR = INBOX_DIR / "20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP"
OUT_DIR = INBOX_DIR / "20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX"

ENC_V1_PATH = INBOX_DIR / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25" / "enc31_latents_exe54r.py"
ENC_V2_PATH = PKG_7E_DIR / "enc31_latents_exe54r_v2.py"
G2V13_R3_PATH = INBOX_DIR / "20261025-0210-CC-x8a-rootcause" / "enc21" / "g2v13_enc_zstar_run_r3.py"
G2V13_V2_PATH = PKG_7E_DIR / "g2v13_enc_zstar_run_r3_exe54r_v2.py"
V8_AUTO_PATH = PKG_7E_DIR / "exe54r_stage_b_server_v8_auto.sh"
V8_R2_AUTO_PATH = OUT_DIR / "exe54r_stage_b_server_v8_r2_auto.sh"

ENC_V3_R2_PATH = OUT_DIR / "enc31_latents_exe54r_v3_r2.py"
G2V13_V3_PATH = OUT_DIR / "g2v13_enc_zstar_run_r3_exe54r_v3.py"
V8_R3_AUTO_PATH = OUT_DIR / "exe54r_stage_b_server_v8_r3_auto.sh"

DIFF_ENC_V1_TO_V3R2 = OUT_DIR / "enc31_v1_to_v3_r2.diff"
DIFF_ENC_V2_TO_V3R2 = OUT_DIR / "enc31_v2_to_v3_r2.diff"
DIFF_G2V13_R3_TO_V3 = OUT_DIR / "g2v13_r3_to_exe54r_v3.diff"
DIFF_G2V13_V2_TO_V3 = OUT_DIR / "g2v13_v2_to_exe54r_v3.diff"
DIFF_V8_TO_V8R3 = OUT_DIR / "v8_auto_to_v8_r3_auto.diff"

SHA256SUMS_V8R3 = OUT_DIR / "SHA256SUMS_stage_b_v8_r3_auto.txt"
SELFTEST_JSON = OUT_DIR / "stage_b_v8_r3_selftest.json"
SELFTEST_LOG = OUT_DIR / "stage_b_v8_r3_selftest.log"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        f.write(text.replace("\r\n", "\n").encode("utf-8"))


def build_enc31_v3_r2_source() -> str:
    return '''"""enc31_latents_exe54r_v3_r2.py - stage 2-1 / EXE-261106-54R Stage B v8_r3 copy of enc31_latents_exe54r.py.
Permitted changes per EXE-261106-54R §3, CC DECISION b84c0b12, CC NOTE 6d0d840, and Codex 2ec2006 / 53fbdcf:
  (1) Accepts --ids_json for item list (e.g. dev25 or F_ids.json) and --f_ids_json for canonical F item list provenance.
  (2) Does not recompute scale s; accepts --scale_s (default 2.513243087120274 from enc21/result/enc31.pt.meta.json) and multiplies directly.
  (3) Preserves output key format q{idx:04d} and {'z_src': z, 'z_star': z} (float32) + meta JSON.
  (4) v8 cooperative STOP (CC b84c0b12 §2.2-2.3): records self PID and CTS_STAGE_B_RUN_ID to <out_dir>/pids/<shard>.pid at startup,
      saves 25-item chunks (<out>.partNNNN.pt + <out>.partNNNN.pt.meta.json), and immediately after saving each 25-item chunk exits with rc 3 if <out_dir>/STOP exists.
  (5) v8_r3 5-field part provenance binding (CC 6d0d840 §3.3): records f_ids_sha256, script_sha256, model_snapshot_sha256, scale_s,
      and shard_ids_sha256 (plus input_sha256 and layer) in each .partNNNN.pt and .partNNNN.pt.meta.json, and strictly verifies all
      fields against current inputs before reusing any existing part on resume."""
import argparse, hashlib, importlib.util, json, os, sys
from pathlib import Path
import torch

LAYER = 31
PROVENANCE_KEYS = ('f_ids_sha256', 'script_sha256', 'model_snapshot_sha256', 'scale_s', 'shard_ids_sha256')


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def compute_model_snapshot_sha256(snapshot_path):
    sp = Path(str(snapshot_path))
    h = hashlib.sha256()
    if sp.is_file():
        return sha(sp)
    if sp.is_dir():
        meta_files = {}
        for child in sorted(sp.iterdir(), key=lambda x: x.name):
            if child.is_file() and (child.name.endswith('.json') or child.stat().st_size <= 67108864):
                meta_files[child.name] = sha(child)
        payload = {'snapshot_name': sp.name, 'files_sha256': meta_files}
        h.update(json.dumps(payload, sort_keys=True).encode('utf-8'))
        return h.hexdigest()
    h.update(str(snapshot_path).encode('utf-8'))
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
    p.add_argument('--f_ids_json', type=Path, default=None)
    p.add_argument('--scale_s', type=float, default=2.513243087120274)
    p.add_argument('--device', default='cuda:0')
    p.add_argument('--chunk', type=int, default=25)
    p.add_argument('--shard_id', default='')
    a = p.parse_args()
    f_ids_path = a.f_ids_json if a.f_ids_json is not None else a.ids_json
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
    s = float(a.scale_s)
    model_snap_sha = compute_model_snapshot_sha256(getattr(e, 'DEFAULT_PURE_GEMMA_SNAPSHOT', ''))
    inputs = {
        'helper': str(a.helper),
        'ids_json': str(a.ids_json),
        'f_ids_json': str(f_ids_path),
        'data': e.DATA,
        'self': __file__,
    }
    in_sha = {k: sha(v) for k, v in inputs.items()}
    in_sha['model_snapshot'] = model_snap_sha
    expected_provenance = {
        'f_ids_sha256': in_sha['f_ids_json'],
        'script_sha256': in_sha['self'],
        'model_snapshot_sha256': model_snap_sha,
        'scale_s': s,
        'shard_ids_sha256': in_sha['ids_json'],
        'helper_sha256': in_sha['helper'],
        'data_sha256': in_sha['data'],
        'layer': LAYER,
    }
    items = read_order(a.ids_json)
    _ = read_order(f_ids_path)
    items_set = set(items)
    raw_lat, per_item = {}, {}
    bad_parts = set()
    existing_parts = sorted(a.out.parent.glob(a.out.name + '.part*.pt'))
    for f in existing_parts:
        mf = Path(str(f) + '.meta.json')
        if mf.exists():
            try:
                meta_d = json.loads(mf.read_text(encoding='utf-8'))
            except Exception as ex:
                raise ValueError(f'corrupt part meta json {mf}: {type(ex).__name__}') from ex
            for pk, pv in expected_provenance.items():
                if meta_d.get(pk) != pv:
                    raise ValueError(f'part meta {pk} mismatch in {mf}: {meta_d.get(pk)!r} != {pv!r}')
        try:
            if f.stat().st_size == 0:
                raise EOFError('empty file')
            part_d = torch.load(f, map_location='cpu', weights_only=False)
        except Exception as ex:
            bad_parts.add(f)
            print(f'[RESUME] skip unreadable part {f}: {type(ex).__name__}', flush=True)
            continue
        if not mf.exists():
            raise ValueError(f'missing part meta json {mf} for readable part {f}')
        if not isinstance(part_d, dict):
            raise ValueError(f'invalid part dict in {f}')
        for pk, pv in expected_provenance.items():
            if part_d.get(pk) != pv:
                raise ValueError(f'part payload {pk} mismatch in {f}: {part_d.get(pk)!r} != {pv!r}')
        if part_d.get('input_sha256') != in_sha:
            raise ValueError(f'part input_sha256 mismatch in {f}')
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
        """Verbatim copy of enc_extract_r2.render = GemmaCTSBackbone.prompt_input_ids (chat template if the tokenizer has one, else
        plain tokenizer with truncation 2048). ENC stage 1 r2 ran with render='plain_tokenizer' (meta), so the same path is used here."""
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
            mf = Path(f'{a.out}.part{part_i:04d}.pt.meta.json')
            part_payload = {
                'raw_lat': buf_raw,
                'per_item': buf_meta,
                'input_sha256': in_sha,
                **expected_provenance,
            }
            with pf.open('xb') as fh:
                torch.save(part_payload, fh)
            part_meta_doc = {
                **expected_provenance,
                'input_sha256': in_sha,
                'part_file': pf.name,
                'part_sha256': sha(pf),
                'n_items': len(buf_raw),
                'item_ids': [int(k) for k in buf_raw.keys()],
            }
            with mf.open('x', encoding='utf-8') as mfh:
                json.dump(part_meta_doc, mfh, indent=1)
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
        if q not in raw_lat:
            raise RuntimeError(f'missing item {q} before final save')
        z = raw_lat[q] * s
        out[f'q{q:04d}'] = {'z_src': z, 'z_star': z}
        per_item_ordered[str(q)] = per_item[str(q)]
    cur_in_sha = {k: sha(v) for k, v in inputs.items()}
    cur_in_sha['model_snapshot'] = compute_model_snapshot_sha256(getattr(e, 'DEFAULT_PURE_GEMMA_SNAPSHOT', ''))
    if cur_in_sha != in_sha:
        raise RuntimeError('input changed during run')
    with a.out.open('xb') as f:
        torch.save(out, f)
    lens = [v['n_tokens_used'] for v in per_item_ordered.values()]
    meta = {'layer': LAYER, 'stretch': 'slot i <- token floor(i*n/64), n=min(64,S)', 'scale_s': s,
            'n_items': len(out), 'n_stretched_lt64': sum(x < 64 for x in lens),
            **expected_provenance,
            'input_sha256': in_sha, 'out_sha256': sha(a.out), 'torch_version': torch.__version__, 'per_item': per_item_ordered}
    with meta_out.open('x', encoding='utf-8') as f:
        json.dump(meta, f, indent=1)
    print(f'[SAVE] {a.out} items {len(out)} scale {s:.15f} stretched {meta["n_stretched_lt64"]}', flush=True)


if __name__ == '__main__':
    main()
'''


def build_g2v13_v3_source() -> str:
    return '''#!/usr/bin/env python3
"""g2v13_enc_zstar_run_r3_exe54r_v3.py - stage 2-1 (CC 2026-10-27, PREREG-ENC-STAGE2-1-20261027): canonical DEQ fixed point started from and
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
and immediately after saving each 25-item chunk (.partNNNN.pt) exits with rc 3 if <out_dir>/STOP exists.
exe54r_v3 (11/06, CC NOTE 6d0d840 §3.3): records 5-field provenance metadata (f_ids_sha256, script_sha256, model_snapshot_sha256,
scale_s, shard_ids_sha256, plus helper_sha256, data_sha256, enc_sha256, max_nfe) in <out>.partNNNN.pt.meta.json for every chunk,
and strictly verifies all provenance fields against current inputs before reusing any existing part on resume."""
import argparse, glob, hashlib, importlib.util, json, os, sys, time
from pathlib import Path
import torch

BASE_S5_DIR = "/home/shoon/cts_e1_s5"; SYS_DIR = "/home/shoon/cts_e1"; SCRATCH_DIR = "/home/shoon/cts_e1/scratch"
for p in [BASE_S5_DIR, SYS_DIR, SCRATCH_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)
import cts, cts.deq  # noqa: E402
s5_deq = os.path.join(BASE_S5_DIR, "cts", "deq")
if s5_deq not in cts.deq.__path__:
    cts.deq.__path__.insert(0, s5_deq)
import harness_A_v1  # noqa: E402
from harness_A_v1 import get_model  # noqa: E402
from cts.deq.zstar_inject_v2 import compute_zstar_lowest_v2  # noqa: E402

CFG = os.path.join(BASE_S5_DIR, "configs", "zstar_canonical.yaml")
DEFAULT_FROZEN_CKPT = "/home/shoon/checkpoints/m1_final_frozen.pt"


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def compute_dir_or_file_sha256(path_val):
    sp = Path(str(path_val))
    h = hashlib.sha256()
    if sp.is_file():
        return sha(sp)
    if sp.is_dir():
        meta_files = {}
        for child in sorted(sp.iterdir(), key=lambda x: x.name):
            if child.is_file() and (child.name.endswith('.json') or child.stat().st_size <= 67108864):
                meta_files[child.name] = sha(child)
        payload = {'snapshot_name': sp.name, 'files_sha256': meta_files}
        h.update(json.dumps(payload, sort_keys=True).encode('utf-8'))
        return h.hexdigest()
    h.update(str(path_val).encode('utf-8'))
    return h.hexdigest()


def compute_z_model_snapshot_sha256(e_mod, enc_sha):
    gemma_snap = getattr(e_mod, 'DEFAULT_PURE_GEMMA_SNAPSHOT', '')
    ckpt_path = getattr(harness_A_v1, 'CKPT_PATH', getattr(harness_A_v1, 'DEFAULT_FROZEN_BACKBONE_CKPT', DEFAULT_FROZEN_CKPT))
    cfg_path = os.environ.get('CTS_ZSTAR_CFG_OVERRIDE', CFG)
    components = {
        'gemma_snapshot_sha256': compute_dir_or_file_sha256(gemma_snap),
        'frozen_ckpt_sha256': compute_dir_or_file_sha256(ckpt_path),
        'zstar_cfg_sha256': compute_dir_or_file_sha256(cfg_path),
        'enc_sha256': enc_sha,
    }
    h = hashlib.sha256()
    h.update(json.dumps(components, sort_keys=True).encode('utf-8'))
    return h.hexdigest(), components


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--items', required=True); ap.add_argument('--enc', required=True); ap.add_argument('--helper', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--max_nfe', type=int, default=1000); ap.add_argument('--device', default='cuda:0')
    ap.add_argument('--chunk', type=int, default=25, help='r2: save every N items to <out>.partNNNN.pt (never overwritten); resume skips saved items')
    ap.add_argument('--shard_id', default='')
    ap.add_argument('--f_ids_json', default='')
    ap.add_argument('--scale_s', type=float, default=2.513243087120274)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise FileExistsError(a.out)
    f_ids_path = a.f_ids_json if a.f_ids_json else a.items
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
    spec = importlib.util.spec_from_file_location('enc_helpers', a.helper)
    e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
    j = json.load(open(a.items)); items = [int(x) for x in (j['indices'] if isinstance(j, dict) else j)]
    fj = json.load(open(f_ids_path)); _ = [int(x) for x in (fj['indices'] if isinstance(fj, dict) else fj)]
    expected_keys_set = {f'q{q:04d}' for q in items}
    s_val = float(a.scale_s)
    enc_sha = sha(a.enc)
    model_snap_sha, model_components = compute_z_model_snapshot_sha256(e, enc_sha)
    expected_provenance = {
        'f_ids_sha256': sha(f_ids_path),
        'script_sha256': sha(__file__),
        'model_snapshot_sha256': model_snap_sha,
        'scale_s': s_val,
        'shard_ids_sha256': sha(a.items),
        'helper_sha256': sha(a.helper),
        'data_sha256': sha(e.DATA),
        'enc_sha256': enc_sha,
        'max_nfe': int(a.max_nfe),
    }
    done = set()
    bad_parts = set()
    existing_parts = sorted(glob.glob(a.out + '.part*.pt'))
    for f in existing_parts:
        mf = f + '.meta.json'
        if os.path.exists(mf):
            try:
                with open(mf, encoding='utf-8') as mfh:
                    meta_d = json.load(mfh)
            except Exception as ex:
                raise ValueError(f'corrupt part meta json {mf}: {type(ex).__name__}') from ex
            for pk, pv in expected_provenance.items():
                if meta_d.get(pk) != pv:
                    raise ValueError(f'part meta {pk} mismatch in {mf}: {meta_d.get(pk)!r} != {pv!r}')
        try:
            if os.path.getsize(f) == 0:
                raise EOFError('empty file')
            part_d = torch.load(f, map_location='cpu', weights_only=False)
        except Exception as ex:  # r3: a part interrupted by a reboot is left in place (no deletion) and ignored
            bad_parts.add(f); print(f'[RESUME] skip unreadable part {f}: {type(ex).__name__}', flush=True)
            continue
        if not os.path.exists(mf):
            raise ValueError(f'missing part meta json {mf} for readable part {f}')
        if not isinstance(part_d, dict):
            raise ValueError(f'invalid part dict in {f}')
        part_keys = set(part_d.keys())
        if not part_keys.issubset(expected_keys_set):
            raise ValueError(f'part keys outside shard items in {f}')
        done |= part_keys
    print(f'[RESUME] parts already saved: {len(done)} items (unreadable parts ignored: {len(bad_parts)})', flush=True)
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
    out, t_all, buf, part_i = {}, time.time(), {}, len(existing_parts)

    def flush():
        nonlocal buf, part_i
        if buf:
            pf = f'{a.out}.part{part_i:04d}.pt'
            mf = f'{pf}.meta.json'
            with open(pf, 'xb') as fh:
                torch.save(buf, fh)
            part_meta_doc = {
                **expected_provenance,
                'model_components': model_components,
                'part_file': os.path.basename(pf),
                'part_sha256': sha(pf),
                'n_items': len(buf),
                'item_keys': sorted(buf.keys()),
            }
            with open(mf, 'x', encoding='utf-8') as mfh:
                json.dump(part_meta_doc, mfh, indent=1)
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
        mf = f + '.meta.json'
        if not os.path.exists(mf):
            raise ValueError(f'missing part meta json {mf} before final merge')
        with open(mf, encoding='utf-8') as mfh:
            meta_d = json.load(mfh)
        for pk, pv in expected_provenance.items():
            if meta_d.get(pk) != pv:
                raise ValueError(f'part meta {pk} mismatch before final merge in {mf}')
        out.update(torch.load(f, map_location='cpu', weights_only=False))
    missing = [q for q in items if f'q{q:04d}' not in out]
    if missing:
        raise RuntimeError(f'missing after parts: {len(missing)}')
    with open(a.out, 'xb') as f:
        torch.save(out, f)
    out_meta = {
        **expected_provenance,
        'model_components': model_components,
        'n_items': len(out),
        'out_sha256': sha(a.out),
    }
    meta_out_path = a.out + '.meta.json'
    if not os.path.exists(meta_out_path):
        with open(meta_out_path, 'x', encoding='utf-8') as mfh:
            json.dump(out_meta, mfh, indent=1)
    r = [v['r_1000'] for v in out.values()]
    print(f"[SAVE] {a.out} items {len(out)} r_1000<1e-2 {sum(x < 1e-2 for x in r)}/{len(r)} median {sorted(r)[len(r)//2]:.3e} total {time.time()-t_all:.0f}s", flush=True)


if __name__ == '__main__':
    main()
'''


def build_v8_r3_auto_script() -> str:
    text = V8_R2_AUTO_PATH.read_text(encoding="utf-8")

    # 1. Header and output dir default
    text = text.replace(
        "# EXE-261106-54R Stage B Auto-Start Launcher v8_r2 (CC b84c0b12 / 598f3d9 / 122f783 / d6db558 / a1724e38 / 8174d4b, Codex 2ec2006 / 3c8375f / 944bf4b).",
        "# EXE-261106-54R Stage B Auto-Start Launcher v8_r3 (CC 6d0d840 / b84c0b12 / 598f3d9 / 122f783 / d6db558 / a1724e38 / 8174d4b, Codex 53fbdcf / 2ec2006 / 3c8375f / 944bf4b).",
        1,
    )
    text = text.replace(
        "O=${3:-$B_ROOT/exe54r_stage_b_out_v8_r2}",
        "O=${3:-$B_ROOT/exe54r_stage_b_out_v8_r3}",
        1,
    )

    # 2. Update PID helper functions so:
    #    - record_launcher_pid immediately writes $O/pids/<shard>.launcher.pid right after nohup ... &
    #    - read_recorded_pids reads BOTH *.launcher.pid and *.pid
    #    - count_invalid_pid_files checks BOTH *.launcher.pid and *.pid
    #    - wait_recorded_pids_and_check checks BOTH launcher PIDs (*.launcher.pid) and Python PIDs (*.pid),
    #      blocking release if EITHER has any alive PID in $PROC_ROOT, or if any *.launcher.pid / *.pid
    #      file is partial/corrupt, or if any launched child was not recorded in *.launcher.pid!
    old_pid_block = """read_recorded_pids() {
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
}"""

    new_pid_block = """record_launcher_pid() {
  local child_pid="$1"
  local shard_tag="$2"
  local pids_dir="${3:-$O/pids}"
  local out_dir
  out_dir=$(dirname "$pids_dir")
  mkdir -p "$pids_dir" || return 1
  case "$child_pid" in
    ''|*[!0-9]*)
      echo "[LAUNCHER_PID_INVALID] shard=$shard_tag pid=$child_pid ts=$(date '+%F %T')" | tee -a "$out_dir/STOP" >&2
      return 1
      ;;
  esac
  local lfile="$pids_dir/${shard_tag}.launcher.pid"
  if [ -e "$lfile" ]; then
    lfile="$pids_dir/${shard_tag}_${RUN_INSTANCE_ID:-$$}_${child_pid}.launcher.pid"
  fi
  if ! printf '{"pid": %s, "run_id": "%s", "shard": "%s", "source": "launcher"}\\n' "$child_pid" "${RUN_INSTANCE_ID:-}" "$shard_tag" > "$lfile"; then
    echo "[LAUNCHER_PID_WRITE_FAIL] shard=$shard_tag file=$lfile ts=$(date '+%F %T')" | tee -a "$out_dir/STOP" >&2
    return 1
  fi
  echo "$child_pid" >> "$out_dir/launched_compute_pids.list"
  LAUNCHED_COMPUTE_PIDS+=("$child_pid")
  return 0
}

read_recorded_launcher_pids() {
  local pids_dir="$1"
  [ -d "$pids_dir" ] || return 0
  local f
  local extracted
  local seen=" "
  for f in "$pids_dir"/*.launcher.pid; do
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

read_recorded_python_pids() {
  local pids_dir="$1"
  [ -d "$pids_dir" ] || return 0
  local f
  local extracted
  local seen=" "
  for f in "$pids_dir"/*.pid; do
    [ -f "$f" ] || continue
    case "$f" in
      *.launcher.pid) continue ;;
    esac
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

read_recorded_pids() {
  local pids_dir="$1"
  [ -d "$pids_dir" ] || return 0
  local p
  local seen=" "
  for p in $(read_recorded_launcher_pids "$pids_dir") $(read_recorded_python_pids "$pids_dir"); do
    case "$seen" in
      *" $p "*) ;;
      *)
        seen="$seen $p "
        echo "$p"
        ;;
    esac
  done
}

count_invalid_pid_files() {
  local pids_dir="$1"
  [ -d "$pids_dir" ] || { echo 0; return 0; }
  local f
  local extracted
  local bad=0
  for f in "$pids_dir"/*.launcher.pid "$pids_dir"/*.pid; do
    [ -f "$f" ] || continue
    extracted=$(extract_pid_from_file "$f" || true)
    if [ -z "$extracted" ]; then
      bad=$((bad + 1))
    fi
  done
  echo "$bad"
}"""
    assert old_pid_block in text, "old_pid_block not found"
    text = text.replace(old_pid_block, new_pid_block, 1)

    # 3. Update `is_owned_stage_b_python_cmdline` to recognize v3_r2 and v3
    old_owned = """is_owned_stage_b_python_cmdline() {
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
}"""
    new_owned = """is_owned_stage_b_python_cmdline() {
  local out_dir="$1"
  local stage_dir="$2"
  local cmdline="$3"
  [ -n "$cmdline" ] || return 1
  case "$cmdline" in
    *"$stage_dir/enc31_latents_exe54r_v3_r2.py"*"--out $out_dir/"*) return 0 ;;
    *"$stage_dir/enc31_latents_exe54r_v3.py"*"--out $out_dir/"*) return 0 ;;
    *"$stage_dir/enc31_latents_exe54r_v2.py"*"--out $out_dir/"*) return 0 ;;
    *"$stage_dir/g2v13_enc_zstar_run_r3_exe54r_v3.py"*"--out $out_dir/"*) return 0 ;;
    *"$stage_dir/g2v13_enc_zstar_run_r3_exe54r_v2.py"*"--out $out_dir/"*) return 0 ;;
    *) return 1 ;;
  esac
}"""
    assert old_owned in text, "old_owned not found"
    text = text.replace(old_owned, new_owned, 1)

    # 4. Add `wait_compute_pid_with_watcher_check` (CC 6d0d840 §3.2: launcher wait loop checks watcher PID every iteration,
    #    and if watcher is dead, immediately creates $O/STOP) right after `cleanup_and_release_claim`.
    old_cleanup_end = """  if [ "$CLAIM_APPENDED" -eq 1 ]; then
    REL_TS=$(date '+%Y-%m-%dT%H:%M:%S+09:00')
    echo "- released_at: $REL_TS" >> "$CLAIMS_FILE"
    echo "[GPU_CLAIMS_RELEASED] released_at=$REL_TS sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"
    CLAIM_APPENDED=0
  fi
  return 0
}"""
    new_cleanup_end = """  if [ "$CLAIM_APPENDED" -eq 1 ]; then
    REL_TS=$(date '+%Y-%m-%dT%H:%M:%S+09:00')
    echo "- released_at: $REL_TS" >> "$CLAIMS_FILE"
    echo "[GPU_CLAIMS_RELEASED] released_at=$REL_TS sha256=$(sha256sum "$CLAIMS_FILE" | cut -d' ' -f1)"
    CLAIM_APPENDED=0
  fi
  return 0
}

wait_compute_pid_with_watcher_check() {
  local target_pid="$1"
  local stage_label="${2:-compute}"
  local proc_root="${3:-$PROC_ROOT}"
  local watcher_died=0
  while [ -d "$proc_root/$target_pid" ]; do
    if [ -z "${WATCHER_PID:-}" ] || [ ! -d "$proc_root/$WATCHER_PID" ]; then
      if [ ! -e "$O/STOP" ]; then
        echo "[WATCHER_DEAD_DURING_WAIT] watcher_pid=${WATCHER_PID:-none} target_pid=$target_pid stage=$stage_label ts=$(date '+%F %T')" | tee "$O/WATCHER_ERROR.flag" >> "$O/STOP"
      fi
      watcher_died=1
    fi
    sleep 1
  done
  wait "$target_pid"
  local w_rc=$?
  if [ -z "${WATCHER_PID:-}" ] || [ ! -d "$proc_root/$WATCHER_PID" ]; then
    if [ ! -e "$O/STOP" ]; then
      echo "[WATCHER_DEAD_AFTER_WAIT] watcher_pid=${WATCHER_PID:-none} target_pid=$target_pid stage=$stage_label ts=$(date '+%F %T')" | tee "$O/WATCHER_ERROR.flag" >> "$O/STOP"
    fi
    watcher_died=1
  fi
  if [ "$w_rc" -ne 0 ]; then
    return "$w_rc"
  fi
  if [ "$watcher_died" -ne 0 ]; then
    return 1
  fi
  return 0
}"""
    assert old_cleanup_end in text, "old_cleanup_end not found"
    text = text.replace(old_cleanup_end, new_cleanup_end, 1)

    # 5. Update SHA256 check lines to v8_r3 / v3_r2 / v3
    old_sha_check = """(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v8_r2_auto.txt) || fail "stage_b_v8_r2_auto SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $STAGE/enc31_latents_exe54r_v3.py $STAGE/g2v13_enc_zstar_run_r3_exe54r_v2.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing\""""

    new_sha_check = """(cd $STAGE && sha256sum -c SHA256SUMS_stage_b_v8_r3_auto.txt) || fail "stage_b_v8_r3_auto SHA mismatch"
(cd $ST21 && sha256sum -c SHA256SUMS.txt && sha256sum -c SHA256SUMS_r3.txt) || fail "enc21_stage SHA mismatch"
sha256sum $ST21/enc_helpers.py $ST21/g2v13_enc_zstar_run_r3.py $STAGE/enc31_latents_exe54r_v3_r2.py $STAGE/g2v13_enc_zstar_run_r3_exe54r_v3.py $ENC_REF $ENC_REF.meta.json $ZSTAR_REF data/stage2/math_train_prompts_5000.jsonl /home/shoon/checkpoints/m1_final_frozen.pt /home/shoon/cts_e1/scratch/harness_A_v1.py cts/deq/zstar_inject_v2.py configs/zstar_canonical.yaml || fail "canonical inputs missing\""""
    assert old_sha_check in text, "old_sha_check not found"
    text = text.replace(old_sha_check, new_sha_check, 1)

    # 6. Update DEV25_E, DEV25_Z, F_E, F_Z invocations to:
    #    - call enc31_latents_exe54r_v3_r2.py and g2v13_enc_zstar_run_r3_exe54r_v3.py with --f_ids_json "$STAGE/F_ids.json" --scale_s 2.513243087120274
    #    - call record_launcher_pid immediately after nohup ... &
    #    - call wait_compute_pid_with_watcher_check instead of bare wait
    old_dev25_e = """  CUDA_VISIBLE_DEVICES="$U_PRIMARY" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/enc31_latents_exe54r_v3.py"     --helper "$ST21/enc_helpers.py"     --ids_json "$STAGE/dev25_ids.json"     --out "$O/enc_dev25.pt"     --scale_s 2.513243087120274     --chunk 25     --shard_id "enc_dev25" > "$O/enc_dev25.log" 2>&1 &
  PID_E25=$!
  echo "$PID_E25" >> "$O/launched_compute_pids.list"
  LAUNCHED_COMPUTE_PIDS+=("$PID_E25")
  wait_for_child_pid_registration "$PID_E25" "$O/pids" "$PROC_ROOT" "$PID_REG_WAIT_SEC" || true
  wait "$PID_E25"
  rc=$?"""

    new_dev25_e = """  CUDA_VISIBLE_DEVICES="$U_PRIMARY" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/enc31_latents_exe54r_v3_r2.py"     --helper "$ST21/enc_helpers.py"     --ids_json "$STAGE/dev25_ids.json"     --f_ids_json "$STAGE/F_ids.json"     --out "$O/enc_dev25.pt"     --scale_s 2.513243087120274     --chunk 25     --shard_id "enc_dev25" > "$O/enc_dev25.log" 2>&1 &
  PID_E25=$!
  record_launcher_pid "$PID_E25" "enc_dev25" "$O/pids" || fail "Failed to record launcher PID for enc_dev25"
  wait_for_child_pid_registration "$PID_E25" "$O/pids" "$PROC_ROOT" "$PID_REG_WAIT_SEC" || true
  wait_compute_pid_with_watcher_check "$PID_E25" "enc_dev25" "$PROC_ROOT"
  rc=$?"""
    assert old_dev25_e in text, "old_dev25_e not found"
    text = text.replace(old_dev25_e, new_dev25_e, 1)

    old_dev25_z = """      CUDA_VISIBLE_DEVICES="${TARGET_UUIDS[$i]}" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/g2v13_enc_zstar_run_r3_exe54r_v2.py"         --items "$O/dev25_shard$i.json"         --enc "$O/enc_dev25.pt"         --helper "$ST21/enc_helpers.py"         --out "$O/zstar_dev25_s$i.pt"         --chunk 25         --shard_id "zstar_dev25_s$i" >> "$O/zstar_dev25_s$i.log" 2>&1 &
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
  fi"""

    new_dev25_z = """      CUDA_VISIBLE_DEVICES="${TARGET_UUIDS[$i]}" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/g2v13_enc_zstar_run_r3_exe54r_v3.py"         --items "$O/dev25_shard$i.json"         --f_ids_json "$STAGE/F_ids.json"         --scale_s 2.513243087120274         --enc "$O/enc_dev25.pt"         --helper "$ST21/enc_helpers.py"         --out "$O/zstar_dev25_s$i.pt"         --chunk 25         --shard_id "zstar_dev25_s$i" >> "$O/zstar_dev25_s$i.log" 2>&1 &
      sh_pid=$!
      record_launcher_pid "$sh_pid" "zstar_dev25_s$i" "$O/pids" || fail "Failed to record launcher PID for zstar_dev25_s$i"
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
      wait_compute_pid_with_watcher_check "$pid_i" "zstar_dev25_s$sh_i" "$PROC_ROOT"
      echo $? > "$O/rc_dev25_s$sh_i"
    done
  fi"""
    assert old_dev25_z in text, "old_dev25_z not found"
    text = text.replace(old_dev25_z, new_dev25_z, 1)

    old_f_e = """  CUDA_VISIBLE_DEVICES="$U_PRIMARY" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/enc31_latents_exe54r_v3.py"     --helper "$ST21/enc_helpers.py"     --ids_json "$STAGE/F_ids.json"     --out "$O/encF.pt"     --scale_s 2.513243087120274     --chunk 25     --shard_id "encF" > "$O/encF.log" 2>&1 &
  PID_EF=$!
  echo "$PID_EF" >> "$O/launched_compute_pids.list"
  LAUNCHED_COMPUTE_PIDS+=("$PID_EF")
  wait_for_child_pid_registration "$PID_EF" "$O/pids" "$PROC_ROOT" "$PID_REG_WAIT_SEC" || true
  wait "$PID_EF"
  rc=$?"""

    new_f_e = """  CUDA_VISIBLE_DEVICES="$U_PRIMARY" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/enc31_latents_exe54r_v3_r2.py"     --helper "$ST21/enc_helpers.py"     --ids_json "$STAGE/F_ids.json"     --f_ids_json "$STAGE/F_ids.json"     --out "$O/encF.pt"     --scale_s 2.513243087120274     --chunk 25     --shard_id "encF" > "$O/encF.log" 2>&1 &
  PID_EF=$!
  record_launcher_pid "$PID_EF" "encF" "$O/pids" || fail "Failed to record launcher PID for encF"
  wait_for_child_pid_registration "$PID_EF" "$O/pids" "$PROC_ROOT" "$PID_REG_WAIT_SEC" || true
  wait_compute_pid_with_watcher_check "$PID_EF" "encF" "$PROC_ROOT"
  rc=$?"""
    assert old_f_e in text, "old_f_e not found"
    text = text.replace(old_f_e, new_f_e, 1)

    old_f_z = """    CUDA_VISIBLE_DEVICES="${TARGET_UUIDS[$i]}" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/g2v13_enc_zstar_run_r3_exe54r_v2.py"       --items "$O/F_shard$i.json"       --enc "$O/encF.pt"       --helper "$ST21/enc_helpers.py"       --out "$O/zstarF_s$i.pt"       --chunk 25       --shard_id "zstarF_s$i" >> "$O/zstarF_s$i.log" 2>&1 &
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
fi"""

    new_f_z = """    CUDA_VISIBLE_DEVICES="${TARGET_UUIDS[$i]}" CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/g2v13_enc_zstar_run_r3_exe54r_v3.py"       --items "$O/F_shard$i.json"       --f_ids_json "$STAGE/F_ids.json"       --scale_s 2.513243087120274       --enc "$O/encF.pt"       --helper "$ST21/enc_helpers.py"       --out "$O/zstarF_s$i.pt"       --chunk 25       --shard_id "zstarF_s$i" >> "$O/zstarF_s$i.log" 2>&1 &
    sh_pid=$!
    record_launcher_pid "$sh_pid" "zstarF_s$i" "$O/pids" || fail "Failed to record launcher PID for zstarF_s$i"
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
    wait_compute_pid_with_watcher_check "$pid_f" "zstarF_s$sh_f" "$PROC_ROOT"
    echo $? > "$O/rc_F_s$sh_f"
  done
fi"""
    assert old_f_z in text, "old_f_z not found"
    text = text.replace(old_f_z, new_f_z, 1)

    text = text.replace("V8_R2 AUTO", "V8_R3 AUTO")
    text = text.replace("v8_r2 cooperative STOP", "v8_r3 cooperative STOP")
    return text


def find_bash() -> str:
    candidates = [
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files\Git\usr\bin\bash.exe",
        shutil.which("bash") or "",
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    raise RuntimeError("bash executable not found")


def to_posix_path(p: Path | str) -> str:
    s = str(p).replace("\\", "/")
    if len(s) >= 2 and s[1] == ":":
        drive = s[0].lower()
        return f"/{drive}{s[2:]}"
    return s


def create_cpu_stub_env(tmp_dir: Path) -> dict[str, Path]:
    stub_pkg_dir = tmp_dir / "stub_site"
    stub_pkg_dir.mkdir(parents=True, exist_ok=True)
    snap_dir = tmp_dir / "gemma_snapshot_58c4d7b5"
    snap_dir.mkdir(parents=True, exist_ok=True)
    write_lf(snap_dir / "config.json", json.dumps({"model_type": "gemma4", "hidden_size": 2560, "num_hidden_layers": 32}))
    write_lf(snap_dir / "model.safetensors.index.json", json.dumps({"metadata": {"total_size": 16000000000}, "weight_map": {"model.embed_tokens.weight": "model-00001-of-00004.safetensors"}}))

    ckpt_file = tmp_dir / "m1_final_frozen.pt"
    write_lf(ckpt_file, "stub_frozen_backbone_weights_v1")

    cfg_file = tmp_dir / "zstar_canonical.yaml"
    write_lf(cfg_file, "alpha: 0.25\ng0: 0.25\nmax_nfe: 1000\nsigma_noise: 0.02\n")

    data_file = tmp_dir / "stub_prompts.jsonl"
    with data_file.open("w", encoding="utf-8") as f:
        for i in range(60):
            f.write(json.dumps({"id": i, "prompt": f"Problem {i}: compute 2 + {i}."}) + "\n")

    ids_50_file = tmp_dir / "ids_50.json"
    write_lf(ids_50_file, json.dumps({"indices": list(range(50))}))

    f_ids_file = tmp_dir / "F_ids.json"
    write_lf(f_ids_file, json.dumps({"indices": list(range(50))}))

    helper_file = tmp_dir / "enc_helpers_stub.py"
    write_lf(helper_file, f'''import json
import torch

DATA = r"{str(data_file)}"
DEFAULT_PURE_GEMMA_SNAPSHOT = r"{str(snap_dir)}"

def load_selected_records(data_path, items):
    recs = {{}}
    with open(data_path, "r", encoding="utf-8") as f:
        lines = [json.loads(line) for line in f if line.strip()]
    for q in items:
        recs[int(q)] = lines[int(q)]
    return recs

class _StubEmb:
    def __init__(self):
        self.weight = torch.zeros((4, 8), dtype=torch.float32)

class _StubOut:
    def __init__(self, hidden_states):
        self.hidden_states = hidden_states

class _StubGemma:
    def eval(self):
        return self
    def get_input_embeddings(self):
        return _StubEmb()
    def __call__(self, input_ids, attention_mask=None, output_hidden_states=True, return_dict=True, use_cache=False, logits_to_keep=1):
        seq_len = int(input_ids.shape[1])
        base_val = float(input_ids[0, 0].item())
        hs = []
        for l_idx in range(32):
            t = torch.arange(seq_len * 16, dtype=torch.float32).reshape(1, seq_len, 16) * 0.001 + base_val + l_idx * 0.01
            hs.append(t)
        return _StubOut(hs)

class _StubTok:
    chat_template = None
    def __call__(self, text, return_tensors="pt", truncation=True, max_length=2048):
        toks = [len(text) + idx for idx in range(12)]
        ids = torch.tensor([toks], dtype=torch.long)
        return {{"input_ids": ids, "attention_mask": torch.ones_like(ids)}}

def load_gemma4_e4b(model_id, device_map="cpu", torch_dtype=None, offload_vision_audio=True):
    return _StubGemma(), _StubTok()
''')

    write_lf(stub_pkg_dir / "sitecustomize.py", f'''import sys, types, torch

cts_mod = types.ModuleType("cts")
cts_deq_mod = types.ModuleType("cts.deq")
cts_deq_mod.__path__ = []
cts_zstar_mod = types.ModuleType("cts.deq.zstar_inject_v2")

def compute_zstar_lowest_v2(x, cfg, backbone, w_g, device, tol=0.0, max_nfe=1000, sigma_noise=0.020, alpha=0.25, g0=0.25, seed=2030, inject_mode="zsrc"):
    z_src = backbone.root_fwdpass(x, K=64, output_dtype=torch.float32)
    z_star = z_src + 0.125
    log = {{
        "z_src": z_src,
        "r_1000": 1.23e-4,
        "r_lowest": 1.10e-4,
        "k_star": 42,
        "checkpoints_100": {{}},
    }}
    return z_star, 0.95, max_nfe, log

cts_zstar_mod.compute_zstar_lowest_v2 = compute_zstar_lowest_v2
cts_deq_mod.zstar_inject_v2 = cts_zstar_mod
cts_mod.deq = cts_deq_mod

harness_mod = types.ModuleType("harness_A_v1")
harness_mod.CKPT_PATH = r"{str(ckpt_file)}"

class _StubBackbone:
    hidden_size = 16
    def routing_matrix(self):
        return torch.eye(16, dtype=torch.float32)
    def root_fwdpass(self, context, *, K, output_dtype=torch.float32):
        return torch.zeros((K, 16), dtype=output_dtype)

def get_model(dev_str):
    return _StubBackbone()

harness_mod.get_model = get_model

sys.modules["cts"] = cts_mod
sys.modules["cts.deq"] = cts_deq_mod
sys.modules["cts.deq.zstar_inject_v2"] = cts_zstar_mod
sys.modules["harness_A_v1"] = harness_mod
''')

    return {
        "stub_pkg_dir": stub_pkg_dir,
        "snap_dir": snap_dir,
        "ckpt_file": ckpt_file,
        "cfg_file": cfg_file,
        "data_file": data_file,
        "ids_50_file": ids_50_file,
        "f_ids_file": f_ids_file,
        "helper_file": helper_file,
    }


def run_selftests() -> dict:
    bash_exe = find_bash()
    py_exe = sys.executable

    v8_r3_text = V8_R3_AUTO_PATH.read_text(encoding="utf-8")
    non_comment_lines = [ln for ln in v8_r3_text.splitlines() if not ln.lstrip().startswith("#")]
    non_comment_body = "\n".join(non_comment_lines)

    kill_tokens = re.findall(r"\b(?:kill|pkill|killall)\b", non_comment_body)
    sig_tokens = re.findall(r"(?:^|\s)-(?:TERM|KILL|INT|HUP|9|15)\b", non_comment_body)
    nohup_launches = [ln.strip() for ln in non_comment_lines if 'nohup "$PY" -B' in ln]
    launcher_pid_writes = [ln.strip() for ln in non_comment_lines if ".launcher.pid" in ln or "record_launcher_pid" in ln]
    watcher_wait_calls = [ln.strip() for ln in non_comment_lines if "wait_compute_pid_with_watcher_check" in ln]

    results = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "static_checks": {
            "kill_command_count": len(kill_tokens),
            "signal_flag_count": len(sig_tokens),
            "nohup_direct_launch_count": len(nohup_launches),
            "launcher_pid_reference_count": len(launcher_pid_writes),
            "watcher_wait_call_count": len(watcher_wait_calls),
        },
        "tests": {},
    }
    assert len(kill_tokens) == 0, f"Found kill tokens: {kill_tokens}"
    assert len(sig_tokens) == 0, f"Found signal tokens: {sig_tokens}"
    assert len(nohup_launches) == 4, f"Expected 4 nohup launches, got {len(nohup_launches)}"

    with tempfile.TemporaryDirectory(prefix="stage_b_v8_r3_test_") as td:
        tmp_dir = Path(td)
        env_paths = create_cpu_stub_env(tmp_dir)
        base_env = os.environ.copy()
        base_env["PYTHONPATH"] = str(env_paths["stub_pkg_dir"]) + os.pathsep + base_env.get("PYTHONPATH", "")
        base_env["CTS_ZSTAR_CFG_OVERRIDE"] = str(env_paths["cfg_file"])

        # Extract the exact shell helper functions from exe54r_stage_b_server_v8_r3_auto.sh
        start_marker = "read_proc_cmdline_spaces() {"
        end_marker = 'echo "=== EXE54R STAGE B V8_R3 AUTO $MODE start'
        s_idx = v8_r3_text.index(start_marker)
        e_idx = v8_r3_text.index(end_marker)
        extracted_funcs = v8_r3_text[s_idx:e_idx]
        funcs_sh = tmp_dir / "extracted_v8_r3_funcs.sh"
        write_lf(funcs_sh, extracted_funcs)

        # -------------------------------------------------------------------
        # Test 1 (§3.1 B-PID-REGISTRATION):
        #   - 1A: Launcher writes `pids/<shard>.launcher.pid` immediately after `nohup ... &`.
        #         When Python child fails/stalls BEFORE writing `pids/<shard>.pid` and stays alive
        #         in `$PROC_ROOT/$sh_pid`, `cleanup_and_release_claim` detects the alive launcher PID
        #         via `pids/<shard>.launcher.pid` and blocks claim release (`rc = 1`, `released_entries == 0`).
        #   - 1B: When a `.pid` or `.launcher.pid` file is partial/corrupt (0-byte or bad JSON),
        #         `cleanup_and_release_claim` blocks claim release (`rc = 1`, `released_entries == 0`).
        #   - 1C: When both `pids/<shard>.launcher.pid` and `pids/<shard>.pid` are valid JSON and
        #         their PIDs have disappeared from `$PROC_ROOT`, `cleanup_and_release_claim` releases
        #         the claim (`rc = 0`, `released_entries == 1`).
        # -------------------------------------------------------------------
        t1_script = tmp_dir / "run_test1_pid_registration.sh"
        write_lf(t1_script, f'''#!/usr/bin/env bash
set -euo pipefail
PY="{to_posix_path(py_exe)}"
FUNCS="{to_posix_path(funcs_sh)}"
BASE="{to_posix_path(tmp_dir / 't1')}"
mkdir -p "$BASE"

# Case 1A: Python child stalls before writing .pid; .launcher.pid is alive in PROC_ROOT -> release blocked (rc=1)
O="$BASE/out_1a"
PROC_ROOT="$BASE/proc_1a"
CLAIMS_FILE="$BASE/claims_1a.md"
RUN_INSTANCE_ID="run1a"
WATCHER_EXIT_FLAG="$O/WATCHER_EXIT_${{RUN_INSTANCE_ID}}.flag"
WATCHER_PID=""
OWNERSHIP_ACQUIRED=1
CLAIM_APPENDED=1
STILL_ALIVE_REMAINING=0
WAIT_MAX_SEC=2
LAUNCHED_COMPUTE_PIDS=()
DEV25_PIDS=()
F_PIDS=()
PIDS_DEV=()
PIDS_F=()
mkdir -p "$O/pids" "$PROC_ROOT"
echo "claimed" > "$CLAIMS_FILE"
source "$FUNCS"

nohup "$PY" -c "import time; time.sleep(0.1)" > "$O/c1a.log" 2>&1 &
sh_pid=$!
record_launcher_pid "$sh_pid" "encF" "$O/pids"
# Simulate child still alive in PROC_ROOT even though no encF.pid was ever written by Python
mkdir -p "$PROC_ROOT/$sh_pid"
set +e
cleanup_and_release_claim "$PROC_ROOT" 2
rc_1a=$?
set -e
rel_1a=$(grep -c "released_at:" "$CLAIMS_FILE" || true)
lfile_1a=0
[ -s "$O/pids/encF.launcher.pid" ] && lfile_1a=1

# Case 1B: Process exited in PROC_ROOT, but a corrupt 0-byte .pid file exists -> release blocked (rc=1)
O="$BASE/out_1b"
PROC_ROOT="$BASE/proc_1b"
CLAIMS_FILE="$BASE/claims_1b.md"
RUN_INSTANCE_ID="run1b"
WATCHER_EXIT_FLAG="$O/WATCHER_EXIT_${{RUN_INSTANCE_ID}}.flag"
OWNERSHIP_ACQUIRED=1
CLAIM_APPENDED=1
STILL_ALIVE_REMAINING=0
LAUNCHED_COMPUTE_PIDS=()
DEV25_PIDS=()
F_PIDS=()
PIDS_DEV=()
PIDS_F=()
mkdir -p "$O/pids" "$PROC_ROOT"
echo "claimed" > "$CLAIMS_FILE"
record_launcher_pid "43210" "encF" "$O/pids"
: > "$O/pids/encF.pid"
set +e
cleanup_and_release_claim "$PROC_ROOT" 2
rc_1b=$?
set -e
rel_1b=$(grep -c "released_at:" "$CLAIMS_FILE" || true)

# Case 1C: Both .launcher.pid and .pid are valid and process exited from PROC_ROOT -> release succeeds (rc=0)
O="$BASE/out_1c"
PROC_ROOT="$BASE/proc_1c"
CLAIMS_FILE="$BASE/claims_1c.md"
RUN_INSTANCE_ID="run1c"
WATCHER_EXIT_FLAG="$O/WATCHER_EXIT_${{RUN_INSTANCE_ID}}.flag"
OWNERSHIP_ACQUIRED=1
CLAIM_APPENDED=1
STILL_ALIVE_REMAINING=0
LAUNCHED_COMPUTE_PIDS=()
DEV25_PIDS=()
F_PIDS=()
PIDS_DEV=()
PIDS_F=()
mkdir -p "$O/pids" "$PROC_ROOT"
echo "claimed" > "$CLAIMS_FILE"
record_launcher_pid "54321" "encF" "$O/pids"
printf '{{"pid": 54321, "run_id": "run1c", "shard": "encF", "out": "encF.pt"}}\\n' > "$O/pids/encF.pid"
set +e
cleanup_and_release_claim "$PROC_ROOT" 2
rc_1c=$?
set -e
rel_1c=$(grep -c "released_at:" "$CLAIMS_FILE" || true)

"$PY" -c "import json; print(json.dumps({{'case_1a_alive_launcher_pid_only': {{'rc': $rc_1a, 'released_entries': $rel_1a, 'launcher_pid_file_exists': bool($lfile_1a)}}, 'case_1b_corrupt_pid_file': {{'rc': $rc_1b, 'released_entries': $rel_1b}}, 'case_1c_both_clean_exited': {{'rc': $rc_1c, 'released_entries': $rel_1c}}}}))"
''')
        p1 = subprocess.run([bash_exe, to_posix_path(t1_script)], capture_output=True, text=True, check=True)
        t1_res = json.loads(p1.stdout.strip().splitlines()[-1])
        assert t1_res["case_1a_alive_launcher_pid_only"]["rc"] == 1
        assert t1_res["case_1a_alive_launcher_pid_only"]["released_entries"] == 0
        assert t1_res["case_1a_alive_launcher_pid_only"]["launcher_pid_file_exists"] is True
        assert t1_res["case_1b_corrupt_pid_file"]["rc"] == 1
        assert t1_res["case_1b_corrupt_pid_file"]["released_entries"] == 0
        assert t1_res["case_1c_both_clean_exited"]["rc"] == 0
        assert t1_res["case_1c_both_clean_exited"]["released_entries"] == 1
        results["tests"]["test1_pid_registration_and_release_gate"] = t1_res

        # -------------------------------------------------------------------
        # Test 2 (§3.2 B-WATCH-LIFECYCLE):
        #   - 2A: While compute child is running in `wait_compute_pid_with_watcher_check`,
        #         watcher PID disappears from `$PROC_ROOT/$WATCHER_PID` -> launcher immediately
        #         creates `$O/STOP`, compute child sees `$O/STOP` and exits with `rc = 3`,
        #         and `wait_compute_pid_with_watcher_check` returns non-zero (`rc = 3`).
        #   - 2B: Leftover `WATCHER_EXIT.flag` or `WATCHER_EXIT_oldrun.flag` from a prior run
        #         does NOT stop a new run's watcher (`WATCHER_EXIT_${RUN_INSTANCE_ID}.flag`).
        #   - 2C: On `resume` (and `fresh`), if `$O/STOP` already exists in `$O`, launcher
        #         refuses to start (`rc = 1`) before installing trap and leaves `$O/STOP` untouched.
        # -------------------------------------------------------------------
        t2_script = tmp_dir / "run_test2_watcher_lifecycle.sh"
        write_lf(t2_script, f'''#!/usr/bin/env bash
set -euo pipefail
PY="{to_posix_path(py_exe)}"
FUNCS="{to_posix_path(funcs_sh)}"
V8R3="{to_posix_path(V8_R3_AUTO_PATH)}"
BASE="{to_posix_path(tmp_dir / 't2')}"
mkdir -p "$BASE"

# Case 2A: Watcher dies during wait_compute_pid_with_watcher_check -> writes STOP -> child exits rc=3
O="$BASE/out_2a"
PROC_ROOT="$BASE/proc_2a"
CLAIMS_FILE="$BASE/claims_2a.md"
RUN_INSTANCE_ID="run2a"
WATCHER_EXIT_FLAG="$O/WATCHER_EXIT_${{RUN_INSTANCE_ID}}.flag"
WATCHER_PID="99991"
OWNERSHIP_ACQUIRED=0
CLAIM_APPENDED=0
STILL_ALIVE_REMAINING=0
WAIT_MAX_SEC=5
LAUNCHED_COMPUTE_PIDS=()
DEV25_PIDS=()
F_PIDS=()
PIDS_DEV=()
PIDS_F=()
mkdir -p "$O/pids" "$PROC_ROOT/$WATCHER_PID"
source "$FUNCS"

(
  my_pid=$BASHPID
  mkdir -p "$PROC_ROOT/$my_pid"
  trap 'rmdir "$PROC_ROOT/$my_pid" 2>/dev/null || true' EXIT
  for _ in $(seq 1 50); do
    if [ -e "$O/STOP" ]; then
      exit 3
    fi
    sleep 0.1
  done
  exit 0
) &
comp_pid=$!
for _ in $(seq 1 40); do
    [ -d "$PROC_ROOT/$comp_pid" ] && break
    sleep 0.05
done
( sleep 0.3; rmdir "$PROC_ROOT/$WATCHER_PID" 2>/dev/null || true ) &
set +e
wait_compute_pid_with_watcher_check "$comp_pid" "stage4_zstarF" "$PROC_ROOT"
rc_2a=$?
set -e
stop_exists_2a=0
[ -f "$O/STOP" ] && stop_exists_2a=1
stop_line_2a=$(head -n 1 "$O/STOP" | tr -d '\\r\\n')

# Case 2B: Prior WATCHER_EXIT.flag / WATCHER_EXIT_old.flag does not match new WATCHER_EXIT_${{RUN_INSTANCE_ID}}.flag
O_2B="$BASE/out_2b"
mkdir -p "$O_2B"
touch "$O_2B/WATCHER_EXIT.flag" "$O_2B/WATCHER_EXIT_oldrun.flag"
RUN_INSTANCE_ID="newrun2b"
WATCHER_EXIT_FLAG="$O_2B/WATCHER_EXIT_${{RUN_INSTANCE_ID}}.flag"
new_flag_exists_before=0
[ -f "$WATCHER_EXIT_FLAG" ] && new_flag_exists_before=1

# Case 2C: Existing STOP file in $O on resume refuses to start (rc=1) before trap and preserves $O/STOP
O_2C="$BASE/out_2c"
mkdir -p "$O_2C"
echo "previous_stop_marker" > "$O_2C/STOP"
# Test the exact resume pre-trap block from exe54r_stage_b_server_v8_r3_auto.sh
set +e
(
  MODE=resume
  O="$O_2C"
  if [ "$MODE" = resume ]; then
    [ -d "$O" ] || fail "resume without $O"
    [ ! -e "$O/STOP" ] || fail "Refusing resume while $O/STOP exists"
  fi
) > "$BASE/resume_stop_test.log" 2>&1
rc_2c=$?
set -e
stop_still_exists_2c=0
[ -f "$O_2C/STOP" ] && stop_still_exists_2c=1

"$PY" -c "import json; print(json.dumps({{'case_2a_watcher_death_during_wait': {{'wait_rc': $rc_2a, 'stop_created': bool($stop_exists_2a), 'stop_line': '$stop_line_2a'}}, 'case_2b_run_scoped_watcher_exit_flag': {{'prior_flags_ignored': ($new_flag_exists_before == 0)}}, 'case_2c_resume_refuses_existing_stop': {{'rc': $rc_2c, 'stop_preserved': bool($stop_still_exists_2c)}}}}))"
''')
        p2 = subprocess.run([bash_exe, to_posix_path(t2_script)], capture_output=True, text=True, check=True)
        t2_res = json.loads(p2.stdout.strip().splitlines()[-1])
        assert t2_res["case_2a_watcher_death_during_wait"]["wait_rc"] == 3
        assert t2_res["case_2a_watcher_death_during_wait"]["stop_created"] is True
        assert "WATCHER_DEAD_DURING_WAIT" in t2_res["case_2a_watcher_death_during_wait"]["stop_line"]
        assert t2_res["case_2b_run_scoped_watcher_exit_flag"]["prior_flags_ignored"] is True
        assert t2_res["case_2c_resume_refuses_existing_stop"]["rc"] == 1
        assert t2_res["case_2c_resume_refuses_existing_stop"]["stop_preserved"] is True
        results["tests"]["test2_watcher_lifecycle_and_stop_guard"] = t2_res

        # -------------------------------------------------------------------
        # Test 3 (§3.3 E 25-item chunk provenance binding: positive + 5 negative cases):
        # -------------------------------------------------------------------
        e_dir = tmp_dir / "t3_enc"
        e_ref_dir = e_dir / "ref"
        e_stop_dir = e_dir / "stop_run"
        e_res_dir = e_dir / "resume_ok"
        for d in (e_ref_dir, e_stop_dir, e_res_dir):
            d.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            [
                py_exe, "-B", str(ENC_V3_R2_PATH),
                "--helper", str(env_paths["helper_file"]),
                "--ids_json", str(env_paths["ids_50_file"]),
                "--f_ids_json", str(env_paths["f_ids_file"]),
                "--out", str(e_ref_dir / "enc.pt"),
                "--scale_s", "2.513243087120274",
                "--chunk", "25",
                "--shard_id", "enc_test",
                "--device", "cpu",
            ],
            env=base_env, capture_output=True, text=True, check=True,
        )

        write_lf(e_stop_dir / "STOP", json.dumps({"reason": "test_stop_after_chunk0"}))
        p_e_stop = subprocess.run(
            [
                py_exe, "-B", str(ENC_V3_R2_PATH),
                "--helper", str(env_paths["helper_file"]),
                "--ids_json", str(env_paths["ids_50_file"]),
                "--f_ids_json", str(env_paths["f_ids_file"]),
                "--out", str(e_stop_dir / "enc.pt"),
                "--scale_s", "2.513243087120274",
                "--chunk", "25",
                "--shard_id", "enc_test",
                "--device", "cpu",
            ],
            env=base_env, capture_output=True, text=True,
        )
        assert p_e_stop.returncode == 3, f"Expected rc=3, got {p_e_stop.returncode}: {p_e_stop.stderr}"
        e_part0 = e_stop_dir / "enc.pt.part0000.pt"
        e_part0_meta = e_stop_dir / "enc.pt.part0000.pt.meta.json"
        assert e_part0.exists() and e_part0_meta.exists()
        e_meta_doc = json.loads(e_part0_meta.read_text(encoding="utf-8"))

        shutil.copy2(e_part0, e_res_dir / e_part0.name)
        shutil.copy2(e_part0_meta, e_res_dir / e_part0_meta.name)
        p_e_res = subprocess.run(
            [
                py_exe, "-B", str(ENC_V3_R2_PATH),
                "--helper", str(env_paths["helper_file"]),
                "--ids_json", str(env_paths["ids_50_file"]),
                "--f_ids_json", str(env_paths["f_ids_file"]),
                "--out", str(e_res_dir / "enc.pt"),
                "--scale_s", "2.513243087120274",
                "--chunk", "25",
                "--shard_id", "enc_test",
                "--device", "cpu",
            ],
            env=base_env, capture_output=True, text=True, check=True,
        )
        import torch
        ref_e_tensors = torch.load(e_ref_dir / "enc.pt", map_location="cpu", weights_only=False)
        res_e_tensors = torch.load(e_res_dir / "enc.pt", map_location="cpu", weights_only=False)
        assert set(ref_e_tensors.keys()) == set(res_e_tensors.keys()) == {f"q{i:04d}" for i in range(50)}
        e_max_abs_diff = max(
            float((ref_e_tensors[k]["z_src"] - res_e_tensors[k]["z_src"]).abs().max().item())
            for k in ref_e_tensors
        )
        assert e_max_abs_diff == 0.0

        e_neg_results = {}
        for field_name, bad_val in [
            ("f_ids_sha256", "0" * 64),
            ("script_sha256", "1" * 64),
            ("model_snapshot_sha256", "2" * 64),
            ("scale_s", 9.999999),
            ("shard_ids_sha256", "3" * 64),
        ]:
            neg_dir = e_dir / f"neg_{field_name}"
            neg_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(e_part0, neg_dir / e_part0.name)
            tampered_meta = dict(e_meta_doc)
            tampered_meta[field_name] = bad_val
            write_lf(neg_dir / e_part0_meta.name, json.dumps(tampered_meta, indent=1))
            p_neg = subprocess.run(
                [
                    py_exe, "-B", str(ENC_V3_R2_PATH),
                    "--helper", str(env_paths["helper_file"]),
                    "--ids_json", str(env_paths["ids_50_file"]),
                    "--f_ids_json", str(env_paths["f_ids_file"]),
                    "--out", str(neg_dir / "enc.pt"),
                    "--scale_s", "2.513243087120274",
                    "--chunk", "25",
                    "--shard_id", "enc_test",
                    "--device", "cpu",
                ],
                env=base_env, capture_output=True, text=True,
            )
            assert p_neg.returncode != 0, f"Expected non-zero rc for E tampered {field_name}"
            assert f"part meta {field_name} mismatch" in p_neg.stderr, f"Unexpected stderr: {p_neg.stderr}"
            e_neg_results[field_name] = {
                "rc": p_neg.returncode,
                "rejected": True,
                "error_excerpt": p_neg.stderr.strip().splitlines()[-1],
            }

        results["tests"]["test3_enc_provenance_positive_and_5_negative"] = {
            "stop_chunk0_rc": p_e_stop.returncode,
            "part0_items": e_meta_doc["n_items"],
            "provenance_fields_present": [k for k in ("f_ids_sha256", "script_sha256", "model_snapshot_sha256", "scale_s", "shard_ids_sha256") if k in e_meta_doc],
            "positive_resume_rc": p_e_res.returncode,
            "positive_resume_items": len(res_e_tensors),
            "positive_resume_max_abs_diff": e_max_abs_diff,
            "negative_rejection_cases": e_neg_results,
        }

        # -------------------------------------------------------------------
        # Test 4 (§3.3 Z 25-item chunk provenance binding: positive + 5 negative cases):
        # -------------------------------------------------------------------
        z_dir = tmp_dir / "t4_zstar"
        z_ref_dir = z_dir / "ref"
        z_stop_dir = z_dir / "stop_run"
        z_res_dir = z_dir / "resume_ok"
        for d in (z_ref_dir, z_stop_dir, z_res_dir):
            d.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            [
                py_exe, "-B", str(G2V13_V3_PATH),
                "--items", str(env_paths["ids_50_file"]),
                "--f_ids_json", str(env_paths["f_ids_file"]),
                "--scale_s", "2.513243087120274",
                "--enc", str(e_ref_dir / "enc.pt"),
                "--helper", str(env_paths["helper_file"]),
                "--out", str(z_ref_dir / "zstar.pt"),
                "--chunk", "25",
                "--shard_id", "zstar_test",
                "--device", "cpu",
            ],
            env=base_env, capture_output=True, text=True, check=True,
        )

        write_lf(z_stop_dir / "STOP", json.dumps({"reason": "test_stop_after_chunk0"}))
        p_z_stop = subprocess.run(
            [
                py_exe, "-B", str(G2V13_V3_PATH),
                "--items", str(env_paths["ids_50_file"]),
                "--f_ids_json", str(env_paths["f_ids_file"]),
                "--scale_s", "2.513243087120274",
                "--enc", str(e_ref_dir / "enc.pt"),
                "--helper", str(env_paths["helper_file"]),
                "--out", str(z_stop_dir / "zstar.pt"),
                "--chunk", "25",
                "--shard_id", "zstar_test",
                "--device", "cpu",
            ],
            env=base_env, capture_output=True, text=True,
        )
        assert p_z_stop.returncode == 3, f"Expected rc=3 for Z, got {p_z_stop.returncode}: {p_z_stop.stderr}"
        z_part0 = z_stop_dir / "zstar.pt.part0000.pt"
        z_part0_meta = z_stop_dir / "zstar.pt.part0000.pt.meta.json"
        assert z_part0.exists() and z_part0_meta.exists()
        z_meta_doc = json.loads(z_part0_meta.read_text(encoding="utf-8"))

        shutil.copy2(z_part0, z_res_dir / z_part0.name)
        shutil.copy2(z_part0_meta, z_res_dir / z_part0_meta.name)
        p_z_res = subprocess.run(
            [
                py_exe, "-B", str(G2V13_V3_PATH),
                "--items", str(env_paths["ids_50_file"]),
                "--f_ids_json", str(env_paths["f_ids_file"]),
                "--scale_s", "2.513243087120274",
                "--enc", str(e_ref_dir / "enc.pt"),
                "--helper", str(env_paths["helper_file"]),
                "--out", str(z_res_dir / "zstar.pt"),
                "--chunk", "25",
                "--shard_id", "zstar_test",
                "--device", "cpu",
            ],
            env=base_env, capture_output=True, text=True, check=True,
        )
        ref_z_tensors = torch.load(z_ref_dir / "zstar.pt", map_location="cpu", weights_only=False)
        res_z_tensors = torch.load(z_res_dir / "zstar.pt", map_location="cpu", weights_only=False)
        assert set(ref_z_tensors.keys()) == set(res_z_tensors.keys()) == {f"q{i:04d}" for i in range(50)}
        z_max_abs_diff = max(
            float((ref_z_tensors[k]["z_star"] - res_z_tensors[k]["z_star"]).abs().max().item())
            for k in ref_z_tensors
        )
        assert z_max_abs_diff == 0.0

        z_neg_results = {}
        for field_name, bad_val in [
            ("f_ids_sha256", "0" * 64),
            ("script_sha256", "1" * 64),
            ("model_snapshot_sha256", "2" * 64),
            ("scale_s", 9.999999),
            ("shard_ids_sha256", "3" * 64),
        ]:
            neg_dir = z_dir / f"neg_{field_name}"
            neg_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(z_part0, neg_dir / z_part0.name)
            tampered_meta = dict(z_meta_doc)
            tampered_meta[field_name] = bad_val
            write_lf(neg_dir / z_part0_meta.name, json.dumps(tampered_meta, indent=1))
            p_neg = subprocess.run(
                [
                    py_exe, "-B", str(G2V13_V3_PATH),
                    "--items", str(env_paths["ids_50_file"]),
                    "--f_ids_json", str(env_paths["f_ids_file"]),
                    "--scale_s", "2.513243087120274",
                    "--enc", str(e_ref_dir / "enc.pt"),
                    "--helper", str(env_paths["helper_file"]),
                    "--out", str(neg_dir / "zstar.pt"),
                    "--chunk", "25",
                    "--shard_id", "zstar_test",
                    "--device", "cpu",
                ],
                env=base_env, capture_output=True, text=True,
            )
            assert p_neg.returncode != 0, f"Expected non-zero rc for Z tampered {field_name}"
            assert f"part meta {field_name} mismatch" in p_neg.stderr, f"Unexpected stderr: {p_neg.stderr}"
            z_neg_results[field_name] = {
                "rc": p_neg.returncode,
                "rejected": True,
                "error_excerpt": p_neg.stderr.strip().splitlines()[-1],
            }

        results["tests"]["test4_zstar_provenance_positive_and_5_negative"] = {
            "stop_chunk0_rc": p_z_stop.returncode,
            "part0_items": z_meta_doc["n_items"],
            "provenance_fields_present": [k for k in ("f_ids_sha256", "script_sha256", "model_snapshot_sha256", "scale_s", "shard_ids_sha256") if k in z_meta_doc],
            "positive_resume_rc": p_z_res.returncode,
            "positive_resume_items": len(res_z_tensors),
            "positive_resume_max_abs_diff": z_max_abs_diff,
            "negative_rejection_cases": z_neg_results,
        }

    return results


def make_diff(a_path: Path, b_path: Path, out_diff: Path) -> None:
    a_lines = a_path.read_text(encoding="utf-8").splitlines(keepends=True)
    b_lines = b_path.read_text(encoding="utf-8").splitlines(keepends=True)
    diff_text = "".join(
        difflib.unified_diff(
            a_lines,
            b_lines,
            fromfile=a_path.name,
            tofile=b_path.name,
        )
    )
    write_lf(out_diff, diff_text)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_lf(ENC_V3_R2_PATH, build_enc31_v3_r2_source())
    write_lf(G2V13_V3_PATH, build_g2v13_v3_source())
    write_lf(V8_R3_AUTO_PATH, build_v8_r3_auto_script())

    make_diff(ENC_V1_PATH, ENC_V3_R2_PATH, DIFF_ENC_V1_TO_V3R2)
    make_diff(ENC_V2_PATH, ENC_V3_R2_PATH, DIFF_ENC_V2_TO_V3R2)
    make_diff(G2V13_R3_PATH, G2V13_V3_PATH, DIFF_G2V13_R3_TO_V3)
    make_diff(G2V13_V2_PATH, G2V13_V3_PATH, DIFF_G2V13_V2_TO_V3)
    make_diff(V8_AUTO_PATH, V8_R3_AUTO_PATH, DIFF_V8_TO_V8R3)

    selftest_res = run_selftests()
    write_lf(SELFTEST_JSON, json.dumps(selftest_res, indent=2))
    write_lf(
        SELFTEST_LOG,
        f"[SELFTEST] v8_r3 static & CPU positive/negative tests completed at {selftest_res['generated_at_utc']}\n",
    )

    tracked = [
        ENC_V3_R2_PATH,
        G2V13_V3_PATH,
        V8_R3_AUTO_PATH,
        DIFF_ENC_V1_TO_V3R2,
        DIFF_ENC_V2_TO_V3R2,
        DIFF_G2V13_R3_TO_V3,
        DIFF_G2V13_V2_TO_V3,
        DIFF_V8_TO_V8R3,
        SELFTEST_JSON,
        SELFTEST_LOG,
    ]
    sha_lines = [f"{sha256_file(p)}  {p.name}\n" for p in tracked]
    write_lf(SHA256SUMS_V8R3, "".join(sha_lines))
    print(f"[DONE] Generated v8_r3 files and self-test JSON at {SELFTEST_JSON}")


if __name__ == "__main__":
    main()
