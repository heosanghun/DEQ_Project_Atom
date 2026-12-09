"""cc_m3b_enc.py - EXE-59 M3b stage 1 (GPU, server; derived from enc21/enc31_latents.py, same computation, input ids changed).
For every item of m3b_sources.json (train993 + dev600) and for VARIANT in {cut, full}:
  ids = prompt_ids + gen_ids[:k]   (k = k_cut for 'cut', n_gen for 'full'; generation-time chat-templated prompt from stage 0)
  h   = hidden_states[31] of frozen pure Gemma (bf16 forward, float32 states), last n = min(64, S) tokens,
        64 slots by nearest-index stretch slot i <- token floor(i*n/64)
  global scale s_VARIANT = mean slot L2 norm of z_src over the 993 TRAIN items / mean slot L2 norm of the stretched states over
        the same TRAIN items (same rule as enc31_latents.py, computed separately per variant); every item multiplied by s.
Output (new files only): e_cut.pt / e_full.pt {q%04d: {"z_src": z, "z_star": z}} + .meta.json. No training, no gold answers."""
import argparse, hashlib, importlib.util, json
from pathlib import Path
import torch

LAYER = 31


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('helper', 'sources', 'zsrc_train', 'out_dir'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--device', default='cuda:0'); p.add_argument('--only_ids', default='', help='smoke only: comma-separated ids')
    a = p.parse_args()
    outs = {v: (a.out_dir / f'e_{v}.pt', a.out_dir / f'e_{v}.pt.meta.json') for v in ('cut', 'full')}
    for o in [x for pair in outs.values() for x in pair]:
        if o.exists():
            raise FileExistsError(o)
    spec = importlib.util.spec_from_file_location('enc_helpers', a.helper)
    e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
    inputs = {'helper': str(a.helper), 'sources': str(a.sources), 'zsrc_train': str(a.zsrc_train), 'self': __file__}
    in_sha = {k: sha(v) for k, v in inputs.items()}
    src = json.load(open(a.sources, encoding='utf-8'))
    keys = sorted(src)
    if a.only_ids:
        keys = sorted(f'q{int(x):04d}' for x in a.only_ids.split(','))
        assert all(k in src for k in keys)
    tr_keys = [k for k in keys if src[k]['split'] == 'train']
    assert tr_keys and (a.only_ids or (len(keys) == 1593 and len(tr_keys) == 993)), (len(keys), len(tr_keys))
    gem, tok = e.load_gemma4_e4b(model_id=e.DEFAULT_PURE_GEMMA_SNAPSHOT, device_map=a.device, torch_dtype=torch.bfloat16, offload_vision_audio=True)
    gem.eval()
    dev = gem.get_input_embeddings().weight.device
    raw = {'cut': {}, 'full': {}}; per = {'cut': {}, 'full': {}}
    with torch.no_grad():
        for n_i, k in enumerate(keys):
            r = src[k]
            for v, kk in (('cut', r['k_cut']), ('full', r['n_gen'])):
                ids_l = [int(x) for x in r['prompt_ids']] + [int(x) for x in r['gen_ids'][:kk]]
                ids = torch.tensor([ids_l], device=dev)
                out = gem(input_ids=ids, attention_mask=torch.ones_like(ids), output_hidden_states=True, return_dict=True, use_cache=False, logits_to_keep=1)
                h = out.hidden_states[LAYER][0].float()
                S = h.shape[0]; n = min(64, S)
                part = h[-n:]
                idx = torch.tensor([i * n // 64 for i in range(64)], device=part.device)
                z = part[idx].cpu()
                if not bool(torch.isfinite(z).all()):
                    raise FloatingPointError(f'non-finite {v} {k}')
                raw[v][k] = z
                per[v][k] = {'seq_len': int(S), 'n_tokens_used': int(n), 'token_ids_sha256': hashlib.sha256(json.dumps(ids_l).encode()).hexdigest()}
            if (n_i + 1) % 200 == 0:
                print(f'[{n_i + 1}/{len(keys)}]', flush=True)
    zs = torch.load(a.zsrc_train, map_location='cpu', weights_only=False)
    zsrc_norm = torch.stack([e.extract_tensor(zs, int(k[1:])).float().reshape(64, 2560).norm(dim=-1).mean() for k in tr_keys]).mean().item()
    if {kk: sha(vv) for kk, vv in inputs.items()} != in_sha:
        raise RuntimeError('input changed during run')
    for v, (po, pm) in outs.items():
        enc_norm = torch.stack([raw[v][k].norm(dim=-1).mean() for k in tr_keys]).mean().item()
        s = zsrc_norm / enc_norm
        out = {k: {'z_src': raw[v][k] * s, 'z_star': raw[v][k] * s} for k in keys}
        with po.open('xb') as f:
            torch.save(out, f)
        meta = {'variant': v, 'layer': LAYER, 'stretch': 'slot i <- token floor(i*n/64), n=min(64,S)', 'scale_s': s, 'zsrc_train_mean_slot_norm': zsrc_norm,
                'enc_train_mean_slot_norm_before_scale': enc_norm, 'n_items': len(out), 'input_sha256': in_sha, 'out_sha256': sha(po),
                'torch_version': torch.__version__, 'per_item': per[v]}
        with pm.open('x', encoding='utf-8') as f:
            json.dump(meta, f, indent=1)
        print(f'[SAVE] {po} items {len(out)} scale {s:.6f} zsrc_norm {zsrc_norm:.2f} enc_norm {enc_norm:.2f}', flush=True)


if __name__ == '__main__':
    main()
