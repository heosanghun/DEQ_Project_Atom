"""CC 2026-10-26 (PREREG-X8E-20261026): per-item latent features + fresh output residual for a DEQ state, read-only, no_grad.
Same unroll as the registered FP32 evaluator g2v12_x8b_latents.py: z0 = cached z*', K/alpha/g0 from the state, eval mode,
frozen spectral buffers. Saves feat = [mean over 64 slots, std over 64 slots] (5120, float32) and fresh r(z_out) for the
train993 and dev600 locked orders. No full latent tensors are written (disk). Writes one new file (exclusive)."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import torch


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def read_order(path):
    j = json.loads(Path(path).read_text())
    return [int(x) for x in (j['indices'] if isinstance(j, dict) else j)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('evaluator', 'backbone', 'zstar_train', 'zsrc_train', 'zstar_dev', 'zsrc_dev', 'train_order', 'dev_order', 'state', 'out'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--device', default='cuda:0')
    a = p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    inputs = {k: str(getattr(a, k)) for k in ('evaluator', 'backbone', 'zstar_train', 'zsrc_train', 'zstar_dev', 'zsrc_dev', 'train_order', 'dev_order', 'state')}
    in_sha = {k: sha(v) for k, v in inputs.items()}
    spec = importlib.util.spec_from_file_location('pinned_x8b_evaluator', a.evaluator)
    e = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e)
    import x8b_runtime as rt
    splits = {'train': (read_order(a.train_order), a.zstar_train, a.zsrc_train), 'dev': (read_order(a.dev_order), a.zstar_dev, a.zsrc_dev)}
    recs = e.load_selected_records(e.DATA, [q for ids, _, _ in splits.values() for q in ids])
    m_base, tok = e.load_gemma4_e4b(model_id=e.DEFAULT_PURE_GEMMA_SNAPSHOT, device_map=a.device, torch_dtype=torch.bfloat16, offload_vision_audio=True)
    bb = e.GemmaCTSBackbone(m_base, tok)
    e.apply_paper_lora(bb, rank=8, target_modules=('q_proj', 'v_proj', 'o_proj'), dropout=0., require_match=False, verbose=False)
    ck = torch.load(a.backbone, map_location='cpu', weights_only=True)
    sd = ck.get('backbone_state_dict', ck)
    bb.load_state_dict({('routing_proj.parametrizations.weight.original' if k == 'routing_proj' else k): v for k, v in sd.items()}, strict=True)
    del ck, sd
    bb.to(device=a.device, dtype=torch.bfloat16)
    rt.configure_fp32_trainables(bb)
    state = torch.load(a.state, map_location='cpu', weights_only=False)
    k_unroll, alpha, g0 = int(state['k_unroll']), float(state['alpha']), float(state['g0'])
    rt.load_delta_strict(bb, state['state_dict'])
    bb.train(False)
    rt.freeze_spectral_updates(bb)
    out = {'scope': 'per-item mean/std features of K-step DEQ output from cached z*, plus fresh undamped output residual',
           'k_unroll': k_unroll, 'alpha': alpha, 'g0': g0, 'experiment': state.get('experiment'), 'inputs': inputs, 'input_sha256': in_sha,
           'own_sha256': sha(__file__), 'runtime_sha256': sha(rt.__file__), 'torch_version': torch.__version__}
    with torch.no_grad():
        wg = bb.routing_matrix().float()
        for split, (ids, zp, sp) in splits.items():
            Z = torch.load(zp, map_location='cpu', weights_only=False)
            ZS = torch.load(sp, map_location='cpu', weights_only=False)
            feats, rs = [], []
            for n, q in enumerate(ids):
                z0 = e.extract_tensor(Z, q).float().reshape(64, 2560).to(a.device)
                zs = e.extract_tensor(ZS, q).float().reshape(64, 2560).to(a.device)
                ctx = bb.encode_context(recs[q]['prompt'])
                z_out, _, _ = rt.deq_unroll(bb, z0, zs, ctx, wg, k_unroll, alpha, g0)
                rs.append(float(rt.output_residual(bb, z_out, zs, ctx, wg, g0)))
                zo = z_out.float()
                feats.append(torch.cat([zo.mean(0), zo.std(0)]).cpu())
                if (n + 1) % 200 == 0:
                    print(f'[{split}] {n + 1}/{len(ids)}', flush=True)
            out[split] = {'ids': ids, 'feat': torch.stack(feats), 'r_fresh': rs}
            print(f'[DONE-{split}] n {len(ids)} r_mean {sum(rs) / len(rs):.5f} r<0.01 {sum(r < 1e-2 for r in rs)}', flush=True)
            del Z, ZS
    if {k: sha(v) for k, v in inputs.items()} != in_sha:
        raise RuntimeError('input changed during run')
    with a.out.open('xb') as f:
        torch.save(out, f)
    print('[SAVE]', a.out, flush=True)


if __name__ == '__main__':
    main()
