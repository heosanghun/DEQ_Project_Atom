"""enc_extract_r2.py - ENC stage 1, revision 2 (CC 2026-10-27; r1 = enc_extract.py da93eaa6..., PREREG-ENC-STAGE1-20261026).
Same candidates and featurisation as r1: frozen pure Gemma, prompt rendered with the CTS chat template (verbatim copy of
GemmaCTSBackbone.prompt_input_ids), one forward pass with output_hidden_states; per layer L in (10, 21, 31, 42):
  last64@L : last min(64, S) prompt tokens at layer L      all@L : all S prompt tokens at layer L
feature = [mean over tokens, std over tokens (unbiased, correction=1)] -> 5120 float32. Pooled features only.
Changes vs r1 (Codex OUTBOX/20261026-ENC-PREFLIGHT-SSH-HOLD items 3-5):
  * short-prompt policy fixed before the run: if S < 64, last64 uses all S tokens (n_selected recorded per item); S >= 2 required
    (std needs 2 tokens) else the run fails. These pooled features are NOT a validated drop-in 64x2560 latent.
  * per item: prompt length S, n_selected for last64, SHA256 of the token ids; global SHA256 of all token ids.
  * use_cache=False; logits_to_keep=1 when the model accepts it (only the last position's logits), else full logits (recorded).
  * provenance: SHA256 of dataset, helper, this file, train/dev orders, and the snapshot's config/tokenizer files; torch/transformers
    versions; hidden_states semantics recorded empirically (len(hidden_states), and whether hidden_states[-1] equals the
    final-normed state, via comparison with the model's own last_hidden_state when exposed).
  * checks: orders have no duplicates and train/dev are disjoint; every feature finite; shapes [n, 5120]; ids saved in order.
Read-only w.r.t. models and data; no training."""
import argparse, hashlib, importlib.util, json, os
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
    ids = [int(x) for x in (j['indices'] if isinstance(j, dict) else j)]
    if len(set(ids)) != len(ids):
        raise ValueError(f'duplicate ids in {path}')
    return ids


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('helper', 'train_order', 'dev_order', 'out_dir'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--device', default='cuda:0')
    a = p.parse_args()
    if not a.out_dir.is_dir():
        raise ValueError('create a fresh output directory first')
    cands = [f'{kind}@{L}' for kind in ('last64', 'all') for L in LAYERS]
    outs = {c: a.out_dir / f"{c.replace('@', '_L')}.feat.pt" for c in cands}
    meta_out = a.out_dir / 'enc_extract_meta.json'
    for o in list(outs.values()) + [meta_out]:
        if o.exists():
            raise FileExistsError(o)
    spec = importlib.util.spec_from_file_location('enc_helpers', a.helper)
    e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
    inputs = {'helper': str(a.helper), 'train_order': str(a.train_order), 'dev_order': str(a.dev_order), 'data': e.DATA, 'self': __file__}
    snap = Path(str(e.DEFAULT_PURE_GEMMA_SNAPSHOT))
    for fn in ('config.json', 'tokenizer.json', 'tokenizer_config.json', 'generation_config.json', 'special_tokens_map.json', 'chat_template.jinja'):
        if (snap / fn).exists():
            inputs['snapshot:' + fn] = str(snap / fn)
    in_sha = {k: sha(v) for k, v in inputs.items()}
    splits = {'train': read_order(a.train_order), 'dev': read_order(a.dev_order)}
    if set(splits['train']) & set(splits['dev']):
        raise ValueError('train/dev overlap')
    recs = e.load_selected_records(e.DATA, splits['train'] + splits['dev'])
    gem, tok = e.load_gemma4_e4b(model_id=e.DEFAULT_PURE_GEMMA_SNAPSHOT, device_map=a.device, torch_dtype=torch.bfloat16, offload_vision_audio=True)
    gem.eval()
    dev = gem.get_input_embeddings().weight.device

    def render(text):
        """Verbatim copy of GemmaCTSBackbone.prompt_input_ids (cts/backbone/gemma_adapter.py:113-149)."""
        if hasattr(tok, 'apply_chat_template') and getattr(tok, 'chat_template', None) is not None:
            raw = tok.apply_chat_template([{'role': 'user', 'content': text}], add_generation_prompt=True, enable_thinking=False, return_tensors='pt')
            ids = raw if isinstance(raw, torch.Tensor) else raw['input_ids']
            if ids.dim() == 1:
                ids = ids.unsqueeze(0)
            if ids.dim() != 2 or ids.shape[0] != 1:
                raise ValueError('prompt must render as one [1,S] sequence')
            ids = ids.to(dev)
            return ids, torch.ones_like(ids, dtype=torch.long), 'chat_template'
        enc = tok(text, return_tensors='pt', truncation=True, max_length=2048)
        ids = enc['input_ids'].to(dev)
        m = enc.get('attention_mask')
        return ids, (m.to(dev) if m is not None else torch.ones_like(ids, dtype=torch.long)), 'plain_tokenizer'

    feats = {c: {s: [] for s in splits} for c in cands}
    per_item, all_tok = {}, hashlib.sha256()
    semantics, logits_mode, render_mode = None, None, None
    with torch.no_grad():
        for s, ids in splits.items():
            for n, q in enumerate(ids):
                input_ids, attn, render_mode = render(recs[q]['prompt'])
                S = int(input_ids.shape[1])
                if S < 2:
                    raise ValueError(f'prompt {q} has {S} tokens (<2)')
                kw = dict(input_ids=input_ids, attention_mask=attn, output_hidden_states=True, return_dict=True, use_cache=False)
                if logits_mode in (None, 'logits_to_keep=1'):
                    try:
                        out = gem(**kw, logits_to_keep=1); logits_mode = 'logits_to_keep=1'
                    except TypeError:
                        out = gem(**kw); logits_mode = 'full_logits'
                else:
                    out = gem(**kw)
                hs = out.hidden_states
                if semantics is None:
                    semantics = {'len_hidden_states': len(hs), 'hidden_states_0': 'embedding output (HF convention)',
                                 'note': 'hidden_states[L] = output of decoder layer L (HF convention); see launcher log for the modeling-code lines'}
                    lhs = getattr(out, 'last_hidden_state', None)
                    if lhs is None:
                        try:
                            inner = gem.model.language_model(input_ids=input_ids, attention_mask=attn, use_cache=False, return_dict=True)
                            lhs = inner.last_hidden_state
                        except Exception as ex:  # record, do not fail
                            semantics['final_norm_check_error'] = repr(ex)[:200]
                    if lhs is not None:
                        semantics['hidden_states_last_equals_last_hidden_state'] = bool(torch.equal(hs[-1], lhs))
                        semantics['max_abs_diff_last_vs_last_hidden_state'] = float((hs[-1].float() - lhs.float()).abs().max())
                ids_list = input_ids[0].tolist()
                tsha = hashlib.sha256(json.dumps(ids_list).encode()).hexdigest()
                all_tok.update(f'{q}:{tsha};'.encode())
                per_item[str(q)] = {'split': s, 'prompt_len': S, 'last64_n_selected': min(64, S), 'token_ids_sha256': tsha}
                for L in LAYERS:
                    h = hs[L][0].float()
                    for kind, part in (('last64', h[-64:]), ('all', h)):
                        f = torch.cat([part.mean(0), part.std(0, unbiased=True)]).cpu()
                        if not bool(torch.isfinite(f).all()):
                            raise FloatingPointError(f'non-finite feature item {q} {kind}@{L}')
                        feats[f'{kind}@{L}'][s].append(f)
                if (n + 1) % 200 == 0:
                    print(f'[{s}] {n + 1}/{len(ids)} prompt_len {S}', flush=True)
    if {k: sha(v) for k, v in inputs.items()} != in_sha:
        raise RuntimeError('input changed during run')
    lens = [v['prompt_len'] for v in per_item.values()]
    import transformers
    meta = {'revision': 'r2', 'prereg': 'PREREG-ENC-STAGE1-20261026.md + ADDENDUM-r2', 'layers': LAYERS, 'candidates': cands,
            'model_snapshot': str(snap), 'render': render_mode, 'logits_mode': logits_mode, 'use_cache': False, 'std': 'unbiased (correction=1)',
            'short_prompt_policy': 'last64 uses min(64,S) tokens; S>=2 required', 'hidden_states_semantics': semantics,
            'input_sha256': in_sha, 'all_token_ids_sha256': all_tok.hexdigest(),
            'prompt_len_stats': {'min': min(lens), 'max': max(lens), 'mean': sum(lens) / len(lens), 'n_lt_64': sum(x < 64 for x in lens)},
            'torch_version': torch.__version__, 'transformers_version': transformers.__version__, 'per_item': per_item}
    for c, o in outs.items():
        d = {'candidate': c, 'meta': {k: v for k, v in meta.items() if k != 'per_item'},
             **{s: {'ids': splits[s], 'feat': torch.stack(feats[c][s])} for s in splits}}
        for s in splits:
            if tuple(d[s]['feat'].shape) != (len(splits[s]), 5120):
                raise ValueError(f'shape {c} {s} {tuple(d[s]["feat"].shape)}')
        with o.open('xb') as f:
            torch.save(d, f)
        print('[SAVE]', c, o, flush=True)
    with meta_out.open('x', encoding='utf-8') as f:
        json.dump(meta, f, indent=1)
    print('[SAVE] meta', meta_out, 'prompt_len', meta['prompt_len_stats'], 'logits', logits_mode, 'semantics', semantics, flush=True)


if __name__ == '__main__':
    main()
