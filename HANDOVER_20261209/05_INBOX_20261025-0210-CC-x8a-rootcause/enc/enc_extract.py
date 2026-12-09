"""CC 2026-10-26 (PREREG-ENC-STAGE1-20261026): candidate problem encodings from the frozen pure Gemma, features only.
For each train993/dev600 item the prompt is rendered with the SAME chat template as CTS (GemmaCTSBackbone.prompt_input_ids)
and passed once through the pure model with output_hidden_states. Candidates (64x2560 or pooled), per layer L in LAYERS:
  last64@L : hidden states of the last 64 prompt tokens at layer L (a drop-in 64x2560 latent shape)
  all@L    : all prompt tokens at layer L
Feature per candidate = [mean over tokens, std over tokens] (5120, float32), same featurisation as the latent probes.
Writes one FEAT file per candidate (exclusive) in the format read by info_probe_feat.py: {'train': {'ids','feat'}, 'dev': {...}}.
Read-only w.r.t. models and data; no training."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import torch

LAYERS = (10, 21, 31, 42)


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
    for k in ('evaluator', 'train_order', 'dev_order', 'out_dir'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--device', default='cuda:0')
    a = p.parse_args()
    if not a.out_dir.is_dir():
        raise ValueError('create a fresh output directory first')
    cands = [f'{kind}@{L}' for kind in ('last64', 'all') for L in LAYERS]
    outs = {c: a.out_dir / f"{c.replace('@', '_L')}.feat.pt" for c in cands}
    for o in outs.values():
        if o.exists():
            raise FileExistsError(o)
    inputs = {k: str(getattr(a, k)) for k in ('evaluator', 'train_order', 'dev_order')}
    in_sha = {k: sha(v) for k, v in inputs.items()}
    spec = importlib.util.spec_from_file_location('pinned_x8b_evaluator', a.evaluator)
    e = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e)
    splits = {'train': read_order(a.train_order), 'dev': read_order(a.dev_order)}
    recs = e.load_selected_records(e.DATA, splits['train'] + splits['dev'])
    gem, tok = e.load_gemma4_e4b(model_id=e.DEFAULT_PURE_GEMMA_SNAPSHOT, device_map=a.device, torch_dtype=torch.bfloat16, offload_vision_audio=True)
    gem.eval()
    dev = gem.get_input_embeddings().weight.device

    def render(text):
        """Verbatim copy of GemmaCTSBackbone.prompt_input_ids (cts/backbone/gemma_adapter.py:113-149), so the pure model is never wrapped."""
        if hasattr(tok, 'apply_chat_template') and getattr(tok, 'chat_template', None) is not None:
            raw = tok.apply_chat_template([{'role': 'user', 'content': text}], add_generation_prompt=True, enable_thinking=False, return_tensors='pt')
            ids = raw if isinstance(raw, torch.Tensor) else raw['input_ids']
            if ids.dim() == 1:
                ids = ids.unsqueeze(0)
            if ids.dim() != 2 or ids.shape[0] != 1:
                raise ValueError('prompt must render as one [1,S] sequence')
            ids = ids.to(dev)
            return ids, torch.ones_like(ids, dtype=torch.long)
        enc = tok(text, return_tensors='pt', truncation=True, max_length=2048)
        ids = enc['input_ids'].to(dev)
        m = enc.get('attention_mask')
        return ids, (m.to(dev) if m is not None else torch.ones_like(ids, dtype=torch.long))
    feats = {c: {s: [] for s in splits} for c in cands}
    n_layers = None
    with torch.no_grad():
        for s, ids in splits.items():
            for n, q in enumerate(ids):
                input_ids, attn = render(recs[q]['prompt'])
                out = gem(input_ids=input_ids, attention_mask=attn, output_hidden_states=True, return_dict=True)
                hs = out.hidden_states
                n_layers = len(hs) - 1
                for L in LAYERS:
                    h = hs[L][0].float()
                    for kind, part in (('last64', h[-64:]), ('all', h)):
                        feats[f'{kind}@{L}'][s].append(torch.cat([part.mean(0), part.std(0)]).cpu())
                if (n + 1) % 200 == 0:
                    print(f'[{s}] {n + 1}/{len(ids)} prompt_len {input_ids.shape[1]}', flush=True)
    if {k: sha(v) for k, v in inputs.items()} != in_sha:
        raise RuntimeError('input changed during run')
    meta = {'layers': LAYERS, 'n_hidden_states_minus_embed': n_layers, 'model': str(e.DEFAULT_PURE_GEMMA_SNAPSHOT),
            'render': 'verbatim copy of GemmaCTSBackbone.prompt_input_ids (chat template, add_generation_prompt, enable_thinking False)', 'input_sha256': in_sha,
            'own_sha256': sha(__file__), 'torch_version': torch.__version__}
    for c, o in outs.items():
        d = {'candidate': c, 'meta': meta, **{s: {'ids': splits[s], 'feat': torch.stack(feats[c][s])} for s in splits}}
        with o.open('xb') as f:
            torch.save(d, f)
        print('[SAVE]', c, o, flush=True)


if __name__ == '__main__':
    main()
