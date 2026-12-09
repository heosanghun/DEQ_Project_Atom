"""enc31_latents.py - stage 2-1 (CC 2026-10-27, PREREG-ENC-STAGE2-1-20261027): 64x2560 latents from the ENC-selected candidate
last64@31 (frozen pure Gemma, CTS prompt rendering = GemmaCTSBackbone.prompt_input_ids (plain tokenizer for this snapshot, as in ENC stage 1 r2), hidden_states[31] = output of decoder layer 31).
Per item: take the last n = min(64, S) prompt-token states (same tokens as the pooled ENC feature), then fill 64 slots by
nearest-index stretch slot i <- token floor(i*n/64) (n = 64: identity; n < 64: each token repeated ~64/n times).
Global scale (fixed rule): one scalar s = mean slot L2-norm of z_src over the 993 TRAIN items / mean slot L2-norm of the stretched
layer-31 states over the same TRAIN items; every item (train and dev) is multiplied by s, so the DEQ sees z_src-like magnitudes.
Output {q{idx:04d}: {"z_src": enc, "z_star": enc}} (float32) + meta JSON. Train 993 + dev 600 only. No training."""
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


def read_order(path):
    j = json.loads(Path(path).read_text())
    ids = [int(x) for x in (j['indices'] if isinstance(j, dict) else j)]
    if len(set(ids)) != len(ids):
        raise ValueError(f'duplicate ids in {path}')
    return ids


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('helper', 'train_order', 'dev_order', 'zsrc_train', 'out'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--device', default='cuda:0')
    a = p.parse_args()
    meta_out = Path(str(a.out) + '.meta.json')
    for o in (a.out, meta_out):
        if o.exists():
            raise FileExistsError(o)
    spec = importlib.util.spec_from_file_location('enc_helpers', a.helper)
    e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
    inputs = {'helper': str(a.helper), 'train_order': str(a.train_order), 'dev_order': str(a.dev_order), 'zsrc_train': str(a.zsrc_train), 'data': e.DATA, 'self': __file__}
    in_sha = {k: sha(v) for k, v in inputs.items()}
    tr, dv = read_order(a.train_order), read_order(a.dev_order)
    if set(tr) & set(dv):
        raise ValueError('train/dev overlap')
    recs = e.load_selected_records(e.DATA, tr + dv)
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

    raw_lat, per_item = {}, {}
    with torch.no_grad():
        for n_i, q in enumerate(tr + dv):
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
            per_item[str(q)] = {'prompt_len': int(S), 'n_tokens_used': int(n), 'token_ids_sha256': hashlib.sha256(json.dumps(ids[0].tolist()).encode()).hexdigest()}
            if (n_i + 1) % 200 == 0:
                print(f'[{n_i + 1}/{len(tr) + len(dv)}]', flush=True)
    zs = torch.load(a.zsrc_train, map_location='cpu', weights_only=False)
    zsrc_norm = torch.stack([e.extract_tensor(zs, q).float().reshape(64, 2560).norm(dim=-1).mean() for q in tr]).mean().item()
    enc_norm = torch.stack([raw_lat[q].norm(dim=-1).mean() for q in tr]).mean().item()
    s = zsrc_norm / enc_norm
    out = {}
    for q in tr + dv:
        z = raw_lat[q] * s
        out[f'q{q:04d}'] = {'z_src': z, 'z_star': z}
    if {k: sha(v) for k, v in inputs.items()} != in_sha:
        raise RuntimeError('input changed during run')
    with a.out.open('xb') as f:
        torch.save(out, f)
    lens = [v['n_tokens_used'] for v in per_item.values()]
    meta = {'layer': LAYER, 'stretch': 'slot i <- token floor(i*n/64), n=min(64,S)', 'scale_s': s, 'zsrc_train_mean_slot_norm': zsrc_norm,
            'enc_train_mean_slot_norm_before_scale': enc_norm, 'n_items': len(out), 'n_stretched_lt64': sum(x < 64 for x in lens),
            'input_sha256': in_sha, 'out_sha256': sha(a.out), 'torch_version': torch.__version__, 'per_item': per_item}
    with meta_out.open('x', encoding='utf-8') as f:
        json.dump(meta, f, indent=1)
    print(f'[SAVE] {a.out} items {len(out)} scale {s:.6f} zsrc_norm {zsrc_norm:.2f} enc_norm {enc_norm:.2f} stretched {meta["n_stretched_lt64"]}', flush=True)


if __name__ == '__main__':
    main()
