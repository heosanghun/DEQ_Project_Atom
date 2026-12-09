#!/usr/bin/env python3
"""g2v13_enc_zstar_run_r3_exe54r_v3_v2_fp32_layer31.py - stage 2-1 (CC 2026-10-27, PREREG-ENC-STAGE2-1-20261027): canonical DEQ fixed point started from and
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
and strictly verifies all provenance fields against current inputs before reusing any existing part on resume.
exe54r_v2_fp32_layer31 (11/07, CC DECISION 882061b §2.1 & 49b7e40 §2.1): uses harness_A_v1_exe54r_v2_fp32_layer31 and logs
deq_fp32_module_audit + checkpoint_layer31_dtype_audit in .meta.json."""
import argparse, glob, hashlib, importlib.util, json, os, sys, time
from pathlib import Path
import torch

BASE_S5_DIR = "/home/shoon/cts_e1_s5"; SYS_DIR = "/home/shoon/cts_e1"; HARNESS_DIR = os.path.dirname(os.path.abspath(__file__))
for p in [BASE_S5_DIR, SYS_DIR, HARNESS_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)
import cts, cts.deq  # noqa: E402
s5_deq = os.path.join(BASE_S5_DIR, "cts", "deq")
if s5_deq not in cts.deq.__path__:
    cts.deq.__path__.insert(0, s5_deq)
import harness_A_v1_exe54r_v2_fp32_layer31 as harness_A_v1  # noqa: E402
from harness_A_v1_exe54r_v2_fp32_layer31 import get_model  # noqa: E402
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
        'harness_sha256': compute_dir_or_file_sha256(getattr(harness_A_v1, '__file__', '')),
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
        pf_h.write('\n')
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
        'harness_sha256': sha(harness_A_v1.__file__),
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
    deq_fp32_module_audit = getattr(bb, '_deq_fp32_module_audit', [])
    checkpoint_layer31_dtype_audit = getattr(bb, '_checkpoint_layer31_dtype_audit', {})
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
                'deq_fp32_module_audit': deq_fp32_module_audit,
                'checkpoint_layer31_dtype_audit': checkpoint_layer31_dtype_audit,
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
        'deq_fp32_module_audit': deq_fp32_module_audit,
        'checkpoint_layer31_dtype_audit': checkpoint_layer31_dtype_audit,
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
