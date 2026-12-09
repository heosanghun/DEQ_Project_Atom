"""CC 2026-10-25 step-4 diagnostic (Codex ROOTCAUSE-STEPS sec.4): does the residual shrink when K grows, with NO parameter update?
Read-only, no_grad, eval mode + frozen spectral buffers (Codex step-2 showed train/eval parity exact under freeze).
For each DEQ state (initial, trained), each item (first N of train993 and dev600 locked orders), each damping alpha:
iterate z <- (1-a) z + a F(z) from the cached z*' for K steps; record undamped r_k=||F(z_k)-z_k||/||z_k|| per step,
drift ||z_k - z0||/||z0||, and finiteness. Writes one new JSON (exclusive)."""
import argparse
import hashlib
import importlib.util
import json
import statistics as st
from pathlib import Path
import torch
from map_probe_helpers import spectral_snapshot, restore_spectral, changed_buffers

PATH_ARGS = ('evaluator', 'backbone', 'zstar_train', 'zsrc_train', 'zstar_dev', 'zsrc_dev', 'train_order', 'dev_order')


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def rel(a, b):
    return float((a.double() - b.double()).norm() / b.double().norm())


def read_order(path):
    j = json.loads(Path(path).read_text())
    return [int(x) for x in (j['indices'] if isinstance(j, dict) else j)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in PATH_ARGS + ('out',):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--state', action='append', required=True, help='tag=path')
    p.add_argument('--n_items', type=int, default=4)
    p.add_argument('--K', type=int, default=32)
    p.add_argument('--alphas', default='0.25,0.1')
    p.add_argument('--device', default='cuda:0')
    a = p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    states = dict(s.split('=', 1) for s in a.state)
    inputs = {k: str(getattr(a, k)) for k in PATH_ARGS}
    inputs.update({'state:' + t: v for t, v in states.items()})
    in_sha = {k: sha(v) for k, v in inputs.items()}
    spec = importlib.util.spec_from_file_location('pinned_x8b_evaluator', a.evaluator)
    e = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e)
    import x8b_runtime as rt
    alphas = [float(x) for x in a.alphas.split(',')]
    splits = {'train': (read_order(a.train_order)[:a.n_items], a.zstar_train, a.zsrc_train),
              'dev': (read_order(a.dev_order)[:a.n_items], a.zstar_dev, a.zsrc_dev)}
    recs = e.load_selected_records(e.DATA, [q for ids, _, _ in splits.values() for q in ids])
    m_base, tok = e.load_gemma4_e4b(model_id=e.DEFAULT_PURE_GEMMA_SNAPSHOT, device_map=a.device,
                                    torch_dtype=torch.bfloat16, offload_vision_audio=True)
    bb = e.GemmaCTSBackbone(m_base, tok)
    e.apply_paper_lora(bb, rank=8, target_modules=('q_proj', 'v_proj', 'o_proj'), dropout=0., require_match=False, verbose=False)
    ck = torch.load(a.backbone, map_location='cpu', weights_only=True)
    sd = ck.get('backbone_state_dict', ck)
    bb.load_state_dict({('routing_proj.parametrizations.weight.original' if k == 'routing_proj' else k): v for k, v in sd.items()}, strict=True)
    del ck, sd
    bb.to(device=a.device, dtype=torch.bfloat16)
    rt.configure_fp32_trainables(bb)
    base_spec = spectral_snapshot(bb)
    caches = {s: (torch.load(zp, map_location='cpu', weights_only=True), torch.load(sp, map_location='cpu', weights_only=True))
              for s, (_, zp, sp) in splits.items()}
    rows = []
    for tag, path in states.items():
        state = torch.load(path, map_location='cpu', weights_only=True)
        g0 = float(state['g0'])
        restore_spectral(bb, base_spec)
        rt.load_delta_strict(bb, state['state_dict'])
        bb.train(False)
        rt.freeze_spectral_updates(bb)
        before = spectral_snapshot(bb)
        with torch.no_grad():
            wg = bb.routing_matrix().float()
            for split, (ids, _, _) in splits.items():
                Z, ZS = caches[split]
                for q in ids:
                    z0 = e.extract_tensor(Z, q).float().reshape(64, 2560).to(a.device)
                    zs = e.extract_tensor(ZS, q).float().reshape(64, 2560).to(a.device)
                    ctx = bb.encode_context(recs[q]['prompt'])
                    for al in alphas:
                        z = z0.clone()
                        r, drift, ok = [], [], True
                        for _ in range(a.K):
                            m = rt.deq_map(bb, z, zs, ctx, wg, g0)
                            if not bool(torch.isfinite(m).all()):
                                ok = False
                                break
                            r.append(rel(m, z))
                            drift.append(rel(z, z0))
                            z = (1 - al) * z + al * m
                        tail = r[-8:]
                        ratios = [tail[i + 1] / tail[i] for i in range(len(tail) - 1) if tail[i] > 0]
                        row = {'state': tag, 'split': split, 'id': q, 'alpha': al, 'finite': ok, 'r': r, 'drift': drift,
                               'r0': r[0] if r else None, 'r_last': r[-1] if r else None, 'r_min': min(r) if r else None,
                               'tail_ratio_median': st.median(ratios) if ratios else None,
                               'first_k_below_0p01': next((i for i, v in enumerate(r) if v < 1e-2), None)}
                        rows.append(row)
                        print(f"[ITER] {tag} {split} {q} a={al} finite={ok} r0={row['r0']:.5f} r_last={row['r_last']:.5f} "
                              f"min={row['r_min']:.5f} tail_ratio={row['tail_ratio_median']} k<0.01={row['first_k_below_0p01']} "
                              f"drift_last={drift[-1]:.4f}", flush=True)
        if changed_buffers(before, spectral_snapshot(bb)):
            raise RuntimeError('frozen spectral buffers changed')
    if {k: sha(v) for k, v in inputs.items()} != in_sha:
        raise RuntimeError('input changed during run')
    out = {'scope': 'read-only fixed-parameter iteration probe; no optimizer, no decoding; not a G1 verdict for unseen items',
           'K': a.K, 'alphas': alphas, 'mode': 'eval + frozen spectral', 'inputs': inputs, 'input_sha256': in_sha,
           'own_sha256': sha(__file__), 'runtime_path': rt.__file__, 'runtime_sha256': sha(rt.__file__),
           'evaluator_sources': getattr(e, 'SOURCE_OBSERVED', None), 'torch_version': torch.__version__, 'rows': rows}
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(out, f, indent=1, allow_nan=False)
    print('[SAVE]', a.out, flush=True)


if __name__ == '__main__':
    main()
