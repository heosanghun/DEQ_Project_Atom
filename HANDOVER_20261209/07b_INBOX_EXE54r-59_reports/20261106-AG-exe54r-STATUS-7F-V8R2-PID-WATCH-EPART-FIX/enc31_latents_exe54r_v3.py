"""enc31_latents_exe54r_v3.py - stage 2-1 / EXE-261106-54R Stage B v8_r2 copy of enc31_latents_exe54r.py.
Permitted changes per EXE-261106-54R §3, CC DECISION b84c0b12, and Codex 2ec2006 §3.3:
  (1) Accepts --ids_json for item list (e.g. dev25 or F_ids.json) instead of --train_order / --dev_order / --zsrc_train.
  (2) Does not recompute scale s; accepts --scale_s (default 2.513243087120274 from enc21/result/enc31.pt.meta.json) and multiplies directly.
  (3) Preserves output key format q{idx:04d} and {'z_src': z, 'z_star': z} (float32) + meta JSON.
  (4) v8 cooperative STOP (CC b84c0b12 §2.2-2.3): records self PID and CTS_STAGE_B_RUN_ID to <out_dir>/pids/<shard>.pid at startup,
      saves 25-item chunks (<out>.partNNNN.pt), and immediately after saving each 25-item chunk exits with rc 3 if <out_dir>/STOP exists.
  (5) v8_r2 part provenance binding (Codex 2ec2006 §3.3 B-E-PART-BINDING): records input_sha256 (helper, ids_json, data, self),
      scale_s, and layer in each .partNNNN.pt and strictly verifies them against current inputs when reusing existing parts."""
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
        pf_h.write('\n')
    spec = importlib.util.spec_from_file_location('enc_helpers', a.helper)
    e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
    inputs = {'helper': str(a.helper), 'ids_json': str(a.ids_json), 'data': e.DATA, 'self': __file__}
    in_sha = {k: sha(v) for k, v in inputs.items()}
    items = read_order(a.ids_json)
    items_set = set(items)
    s = float(a.scale_s)
    raw_lat, per_item = {}, {}
    bad_parts = set()
    existing_parts = sorted(a.out.parent.glob(a.out.name + '.part*.pt'))
    for f in existing_parts:
        try:
            if f.stat().st_size == 0:
                raise EOFError('empty file')
            part_d = torch.load(f, map_location='cpu', weights_only=False)
        except Exception as ex:
            bad_parts.add(f)
            print(f'[RESUME] skip unreadable part {f}: {type(ex).__name__}', flush=True)
            continue
        if not isinstance(part_d, dict) or part_d.get('input_sha256') != in_sha:
            raise ValueError(f'part input_sha256 mismatch in {f}')
        if part_d.get('scale_s') != s or part_d.get('layer') != LAYER:
            raise ValueError(f'part scale_s/layer mismatch in {f}')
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
            with pf.open('xb') as fh:
                torch.save({'raw_lat': buf_raw, 'per_item': buf_meta, 'input_sha256': in_sha, 'scale_s': s, 'layer': LAYER}, fh)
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
