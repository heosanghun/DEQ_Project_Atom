#!/usr/bin/env python3
"""cc_m3b_zstar_run.py - EXE-59 M3b C1 (derived from g2v13_enc_zstar_run_r3.py; ONLY change: the Phi context text is
sources[q][--ctx_field] = problem + "\n\n" + self-solution part, and --enc is the E_cut file). Original docstring follows.
g2v13_enc_zstar_run.py - stage 2-1 (CC 2026-10-27, PREREG-ENC-STAGE2-1-20261027): canonical DEQ fixed point started from and
injected with the layer-31 encoding instead of the root warm start z_src.
Exactly the computation of scripts/g2v2_zstar_run.py --inject zsrc (compute_zstar_lowest_v2, M2' form, alpha 0.25, g0 0.25,
seed 2030, sigma 0.02, max_nfe 1000, tol 0, frozen canonical backbone m1_final_frozen.pt via harness_A_v1.get_model, float32),
with ONE change: backbone.root_fwdpass is replaced, per item, by a function returning that item's encoding (64x2560). Hence
z0 = enc + noise and the injection vector c_hat_0 = enc. The prompt context for Phi is the same encode_context(prompt) as before.
Records are read with load_selected_records (only the listed ids). Output {q{idx:04d}: {z_star (=z_1000), z_src (=enc), r_1000,
r_lowest, k_star, final_rho, checkpoints_100}} for the listed items.
r3 (10/28 07:2x): unreadable (e.g. 0-byte, cut by a reboot) part files are ignored, never deleted or overwritten.
r2 (10/28, after the server reboot at 02:28 killed the first full run): results are saved every --chunk items to <out>.partNNNN.pt
(new files only) and a rerun skips items already saved; the computation per item is unchanged."""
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
    ap.add_argument('--sources', required=True); ap.add_argument('--ctx_field', required=True, choices=['ctx_cut', 'ctx_full'])
    ap.add_argument('--chunk', type=int, default=25, help='r2: save every N items to <out>.partNNNN.pt (never overwritten); resume skips saved items')
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise FileExistsError(a.out)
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
    src = json.load(open(a.sources, encoding='utf-8'))  # EXE-59: m3b_sources.json (stage 0)
    assert all(f'q{q:04d}' in src for q in items), 'sources missing items'
    recs = {q: {'prompt': src[f'q{q:04d}'][a.ctx_field]} for q in items}  # EXE-59: context text replaces the problem text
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
