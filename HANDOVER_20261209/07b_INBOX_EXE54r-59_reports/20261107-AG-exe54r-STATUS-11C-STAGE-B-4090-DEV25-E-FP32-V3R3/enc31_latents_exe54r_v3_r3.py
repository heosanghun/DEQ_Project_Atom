"""enc31_latents_exe54r_v3_r3.py - stage 2-1 / EXE-261106-54R Stage B v3_r3 (float32 E path) copy of enc31_latents_exe54r_v3_r2.py.
Permitted changes per EXE-261106-54R §3, CC DECISION b84c0b12, CC NOTE 6d0d840, and CC DECISION 357810d §2.2:
  (1) Accepts --ids_json for item list (e.g. dev25 or F_ids.json) and --f_ids_json for canonical F item list provenance.
  (2) Does not recompute scale s; accepts --scale_s (default 2.513243087120274 from enc21/result/enc31.pt.meta.json) and multiplies directly.
  (3) Preserves output key format q{idx:04d} and {'z_src': z, 'z_star': z} (float32) + meta JSON.
  (4) v8 cooperative STOP (CC b84c0b12 §2.2-2.3): records self PID and CTS_STAGE_B_RUN_ID to <out_dir>/pids/<shard>.pid at startup,
      saves 25-item chunks (<out>.partNNNN.pt + <out>.partNNNN.pt.meta.json), and immediately after saving each 25-item chunk exits with rc 3 if <out_dir>/STOP exists.
  (5) v8_r3 5-field part provenance binding (CC 6d0d840 §3.3): records f_ids_sha256, script_sha256, model_snapshot_sha256, scale_s,
      and shard_ids_sha256 (plus input_sha256 and layer) in each .partNNNN.pt and .partNNNN.pt.meta.json, and strictly verifies all
      fields against current inputs before reusing any existing part on resume.
  (6) v3_r3 float32 E path (CC 357810d §2.2): after loading in bfloat16, moves embed_tokens_per_layer to CPU and wraps embed_tokens
      and embed_tokens_per_layer to return float32 on device, converts all language_model layers (0..41 including layer 31 and internal norms),
      rotary_emb, norm, per_layer_model_projection, and per_layer_projection_norm to torch.float32, verifies dtypes at runtime, and logs
      e_fp32_module_audit to stdout and <out>.meta.json."""
import argparse, gc, hashlib, importlib.util, json, os, sys
from pathlib import Path
import torch
import torch.nn.functional as F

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


def _wrap_fp32_scaled_embedding(emb_mod: torch.nn.Module) -> None:
    def _fwd(input_ids: torch.Tensor) -> torch.Tensor:
        orig_dev = input_ids.device
        w_dev = emb_mod.weight.device
        ids_lookup = input_ids if orig_dev == w_dev else input_ids.to(device=w_dev)
        looked_up = F.embedding(
            ids_lookup,
            emb_mod.weight,
            emb_mod.padding_idx,
            emb_mod.max_norm,
            emb_mod.norm_type,
            emb_mod.scale_grad_by_freq,
            emb_mod.sparse,
        ).to(device=orig_dev, dtype=torch.float32)
        return looked_up * emb_mod.embed_scale.to(device=orig_dev, dtype=torch.float32)

    emb_mod.forward = _fwd


def _convert_and_audit_e_fp32(gem: torch.nn.Module, device_str: str) -> list[dict]:
    lm = gem.model.language_model
    if hasattr(lm, 'embed_tokens_per_layer'):
        lm.embed_tokens_per_layer.to(device='cpu')
        gc.collect()
        torch.cuda.empty_cache()

    for li in range(len(lm.layers)):
        lm.layers[li].to(device=device_str, dtype=torch.float32)
    lm.rotary_emb.to(device=device_str, dtype=torch.float32)
    lm.norm.to(device=device_str, dtype=torch.float32)
    lm.per_layer_model_projection.to(device=device_str, dtype=torch.float32)
    lm.per_layer_projection_norm.to(device=device_str, dtype=torch.float32)

    if 'embed_tokens' in lm._modules:
        lm._modules['embed_tokens'] = lm._modules.pop('embed_tokens')
    if 'embed_tokens_per_layer' in lm._modules:
        lm._modules['embed_tokens_per_layer'] = lm._modules.pop('embed_tokens_per_layer')
    _wrap_fp32_scaled_embedding(lm.embed_tokens)
    if hasattr(lm, 'embed_tokens_per_layer'):
        _wrap_fp32_scaled_embedding(lm.embed_tokens_per_layer)

    if hasattr(gem, 'lm_head'):
        lm_head_mod = gem.lm_head
        lm_head_mod.forward = lambda x: F.linear(
            x.to(dtype=lm_head_mod.weight.dtype), lm_head_mod.weight, lm_head_mod.bias
        ).to(dtype=torch.float32)

    if next(lm.parameters()).dtype != torch.float32:
        raise RuntimeError(f'Expected next(lm.parameters()).dtype == torch.float32, got {next(lm.parameters()).dtype}')

    l31_norm_targets = [
        (f'lm.layers.31.{n}', sub)
        for n, sub in lm.layers[31].named_modules()
        if 'norm' in n
    ]
    audit_targets = [
        ('lm.layers.31', lm.layers[31]),
        *l31_norm_targets,
        ('lm.layers (all 0..41)', lm.layers),
        ('lm.rotary_emb', lm.rotary_emb),
        ('lm.norm', lm.norm),
        ('lm.per_layer_model_projection', lm.per_layer_model_projection),
        ('lm.per_layer_projection_norm', lm.per_layer_projection_norm),
    ]
    module_audit_records = []
    for mod_name, mod_obj in audit_targets:
        params = list(mod_obj.parameters())
        buffers = list(mod_obj.buffers())
        bad_p = [(p.dtype, p.shape) for p in params if p.dtype != torch.float32]
        bad_b = [(b.dtype, b.shape) for b in buffers if b.dtype.is_floating_point and b.dtype != torch.float32]
        if bad_p or bad_b:
            raise RuntimeError(f'Non-float32 tensor in {mod_name}: params={bad_p}, buffers={bad_b}')
        p_count = int(sum(p.numel() for p in params))
        b_count = int(sum(b.numel() for b in buffers))
        rec = {
            'module_name': mod_name,
            'dtype': 'torch.float32',
            'param_count': p_count,
            'buffer_count': b_count,
        }
        module_audit_records.append(rec)
        print(
            f'[FP32-E-V3R3-AUDIT] module={mod_name} dtype=torch.float32 '
            f'param_count={p_count} buffer_count={b_count}',
            flush=True,
        )
    torch.cuda.empty_cache()
    return module_audit_records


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
        pf_h.write('\n')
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
    e_fp32_module_audit = _convert_and_audit_e_fp32(gem, str(a.device))
    gem.eval()
    dev = torch.device(a.device)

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
                'e_fp32_module_audit': e_fp32_module_audit,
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
            h_raw = out.hidden_states[LAYER]
            if h_raw.dtype != torch.float32:
                raise RuntimeError(f'Expected hidden_states[{LAYER}] dtype torch.float32, got {h_raw.dtype}')
            h = h_raw[0].float()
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
            'e_fp32_module_audit': e_fp32_module_audit,
            'input_sha256': in_sha, 'out_sha256': sha(a.out), 'torch_version': torch.__version__, 'per_item': per_item_ordered}
    with meta_out.open('x', encoding='utf-8') as f:
        json.dump(meta, f, indent=1)
    print(f'[SAVE] {a.out} items {len(out)} scale {s:.15f} stretched {meta["n_stretched_lt64"]}', flush=True)


if __name__ == '__main__':
    main()
