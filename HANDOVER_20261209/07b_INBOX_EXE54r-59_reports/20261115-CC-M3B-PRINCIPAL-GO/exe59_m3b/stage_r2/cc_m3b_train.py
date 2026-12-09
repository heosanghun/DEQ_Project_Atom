#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_m3b_train.py - EXE-59 M3b C2 (derived from cc_m3alite_train.py r2; changes: condition C2 = L1 recipe, --enc31 is the
E_cut file, Phi context text = sources[q][--ctx_field]). Original docstring follows.
cc_m3alite_train.py - EXE-58 M3a-lite (DECISION-CC-EXE58-M3ALITE-20261113.md). Derived from scripts/g2v11_x8a_train.py
(X8-A, 208eb131...): same CTS DEQ backbone, same trainable set (lora_A/B, routing_proj, gamma_param), same M2' step form.
Differences from X8-A: no bridge, no pure LM, no generation loss. Start and injection are the enc31 memo (2-1 memo, 576cb980...).

Per training item q (train 993 only, items with a \\boxed gold):
  e      = enc31[q]["z_src"]                                       [64, 2560] fixed (memo)
  z_0    = e (detached);  z_{k+1} = (1 - alpha) z_k + alpha (Phi_theta(z_k) + g0 * e),  k = 0..K-1
  z_out  = z_K
  aux    = 1 - cos(head(mean_slots(z_out) / s_e), y_q - mu_y)       (only if --aux_weight > 0)
           y_q = mean Gemma input embedding of norm_ans(gold) tokens (as D1v2), mu_y = mean of y over the training items
           s_e = mean slot L2 norm of e over the training items (fixed scalar); head = Linear(2560, 2560), trained jointly
  L_fp   = ||z_K - z_{K-1}||^2 / ||z_{K-1}||^2   (relative residual, as X8-A)
  L      = aux_weight * aux + lambda_fp * L_fp
Conditions (DECISION §2): L1 = K 4, aux 1.0;  L0 = K 4, aux 0.0;  L2 = K 1, aux 1.0. Everything else identical.
No dev data is read here. r2 (Codex 26198e4, before any run): DATA parsed for train ids only; saved trainable key list."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
import numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, "/home/shoon/cts_e1_s5"); sys.path.insert(0, "/home/shoon/cts_e1_s5/scripts")
for p in ["/home/shoon/cts_e1", "/home/shoon/cts_e1/scratch"]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)
from g2v3_m3_full_train import load_tokenizer, DEFAULT_PURE_GEMMA_SNAPSHOT, DEFAULT_FROZEN_BACKBONE_CKPT
from g2v9_train import DATA
from g2v10_train import gold_answer, sha256
from cts.model.gemma_loader import load_gemma4_e4b
from cts.backbone.gemma_adapter import GemmaCTSBackbone
from cts.train.lora_compat import apply_paper_lora
from cts.routing.sparse_moe_ref import routing_weights, sparse_module_weights

TRAINABLE_KEYS = ("lora_A", "lora_B", "routing_proj", "gamma_param")


def load_rows(ids, fields):
    """Codex 26198e4: parse ONLY the DATA lines whose 0-based line index is in `ids` (no blank-line filtering, so indices
    never shift); every other line is skipped unparsed. Keeps only `fields` of each parsed row."""
    want = set(int(i) for i in ids); rows = {}
    with open(DATA, encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i in want:
                r = json.loads(line); rows[i] = {k: r[k] for k in fields}
    assert set(rows) == want, f"missing DATA rows: {sorted(want - set(rows))[:5]}"
    return rows


def expected_trainable_keys(bb):
    return sorted(k for k in bb.state_dict().keys() if any(t in k for t in TRAINABLE_KEYS))


def norm_ans(s):  # identical to EXE-56 D1 cc_exe56_d1_probe_v2.py
    s = "".join(s.split())
    for t in ("\\left", "\\right", "\\!", "\\,"):
        s = s.replace(t, "")
    return s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")


def deq_unroll(bb, z0, inj, ctx, w_g, k_unroll, alpha, g0, top_k=3):
    """Verbatim logic of g2v11_x8a_train.deq_unroll (injection vector passed as `inj`)."""
    z_cur = z0; z_prev = z0; res = []
    for _ in range(k_unroll):
        f_weights = sparse_module_weights(routing_weights(z_cur.float(), w_g, 1.0), top_k)
        sel_ids = torch.sort(torch.topk(f_weights.reshape(-1), top_k).indices.to(dtype=torch.long)).values
        r_ids = [int(x) for x in sel_ids.detach().cpu().tolist()]
        ex = {"top_k": top_k, "deq_map_mode": bb.deq_map_mode, "routing_module_ids": r_ids, "routing_module_ids_tensor": sel_ids}
        hook = getattr(bb, "prepare_deq_context", None)
        if callable(hook):
            ex["eq3_static_inputs"] = hook(z_cur, ctx, r_ids)
        phi = bb.deq_step(z_cur, ctx, f_weights, ex).float()
        z_next = (1.0 - alpha) * z_cur + alpha * (phi + g0 * inj)
        res.append(float(((z_next - z_cur).norm() / z_cur.norm().clamp_min(1e-6)).detach()))
        z_prev, z_cur = z_cur, z_next
    return z_cur, z_prev, res


def load_backbone(ckpt, dev):
    m_base, tok_base = load_gemma4_e4b(model_id=DEFAULT_PURE_GEMMA_SNAPSHOT, device_map=str(dev), torch_dtype=torch.bfloat16, offload_vision_audio=True)
    bb = GemmaCTSBackbone(m_base, tok_base)
    apply_paper_lora(bb, rank=8, target_modules=("q_proj", "v_proj", "o_proj"), dropout=0.0, require_match=False, verbose=False)
    ck = torch.load(ckpt, map_location="cpu"); sd = ck.get("backbone_state_dict", ck)
    bb.load_state_dict({("routing_proj.parametrizations.weight.original" if k == "routing_proj" else k): v for k, v in sd.items()}, strict=True)
    bb.to(device=dev, dtype=torch.bfloat16)
    return bb, m_base


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", required=True, choices=["C2"])
    ap.add_argument("--sources", required=True); ap.add_argument("--ctx_field", default="ctx_cut", choices=["ctx_cut"])
    ap.add_argument("--items", default="configs/s7_train_993.json"); ap.add_argument("--dev_order", default="results_s7/p6_item_order.json")
    ap.add_argument("--enc31", default="results_s7/cc_archive_20261027/enc21/enc31.pt"); ap.add_argument("--backbone_ckpt", default=DEFAULT_FROZEN_BACKBONE_CKPT)
    ap.add_argument("--out_deq", required=True); ap.add_argument("--manifest", required=True)
    ap.add_argument("--max_steps", type=int, default=1500); ap.add_argument("--batch_size", type=int, default=4)
    ap.add_argument("--lr_deq", type=float, default=3e-5); ap.add_argument("--lr_head", type=float, default=3e-4)
    ap.add_argument("--alpha", type=float, default=0.25); ap.add_argument("--g0", type=float, default=0.25); ap.add_argument("--lambda_fp", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=2047); ap.add_argument("--device", default="cuda:0"); ap.add_argument("--max_items", type=int, default=0)
    a = ap.parse_args()
    K, AUX = {"C2": (4, 1.0)}[a.condition]
    torch.manual_seed(a.seed); np.random.seed(a.seed); dev = torch.device(a.device)
    j = json.load(open(a.items)); items_all = [int(x) for x in (j["indices"] if isinstance(j, dict) else j)]
    if a.max_items: items_all = items_all[: a.max_items]
    assert len(set(items_all)) == len(items_all), "duplicate ids"
    jd = json.load(open(a.dev_order)); dev_ids = set(int(x) for x in (jd["indices"] if isinstance(jd, dict) else jd))
    assert not (set(items_all) & dev_ids), "training items overlap dev order"
    recs = load_rows(items_all, ("prompt", "solution"))  # train ids only
    src = json.load(open(a.sources, encoding="utf-8"))  # EXE-59 stage 0 sources
    enc = torch.load(a.enc31, map_location="cpu", weights_only=False)
    tok = load_tokenizer()
    bb, m_base = load_backbone(a.backbone_ckpt, dev)
    emb_w = m_base.model.language_model.embed_tokens.weight
    items, E, Y, skip = [], {}, {}, {"no_gold": 0, "no_memo": 0}
    for q in items_all:
        g = gold_answer(recs[q]["solution"]); g = None if g is None else norm_ans(g)
        if not g: skip["no_gold"] += 1; continue
        k = f"q{q:04d}"
        if k not in enc: skip["no_memo"] += 1; continue
        ids = tok.encode(g, add_special_tokens=False); assert ids, f"empty tokenization {q}"
        with torch.no_grad():
            Y[q] = emb_w[torch.tensor(ids, device=emb_w.device)].float().mean(0).cpu()
        E[q] = enc[k]["z_src"].float().reshape(64, 2560); items.append(q)
    mu_y = torch.stack([Y[q] for q in items]).mean(0)
    s_e = float(torch.stack([E[q].norm(dim=-1).mean() for q in items]).mean())
    print(f"[DATA] condition {a.condition} K {K} aux {AUX} items {len(items)} of {len(items_all)} skip {skip} s_e {s_e:.3f}", flush=True)
    deq_params = []
    for name, p in bb.named_parameters():
        p.requires_grad = any(t in name for t in TRAINABLE_KEYS)
        if p.requires_grad: deq_params.append(p)
    w_g_fn = lambda: bb.routing_matrix().to(device=dev, dtype=torch.float32)
    head = torch.nn.Linear(2560, 2560).to(dev).float()
    groups = [{"params": deq_params, "lr": a.lr_deq, "weight_decay": 0.001}]
    if AUX > 0: groups.append({"params": head.parameters(), "lr": a.lr_head, "weight_decay": 0.01})
    opt = torch.optim.AdamW(groups)
    ctx_by_q = {}
    with torch.no_grad():
        for q in items:
            c = bb.encode_context(src[f"q{q:04d}"][a.ctx_field]); ctx_by_q[q] = c.to(device=dev) if hasattr(c, "to") else c
    print(f"[DEQ] trainable {sum(p.numel() for p in deq_params):,} head {sum(p.numel() for p in head.parameters()) if AUX > 0 else 0:,} contexts {len(ctx_by_q)}", flush=True)
    rng = np.random.default_rng(a.seed); order = list(rng.permutation(len(items))); ptr = 0
    bb.train(); head.train(); tel, t0, n_upd = [], time.time(), 0
    for step in range(a.max_steps):
        opt.zero_grad(set_to_none=True); bl = bl_aux = bl_fp = 0.0; res_all = []
        for _ in range(a.batch_size):
            if ptr >= len(order): order = list(rng.permutation(len(items))); ptr = 0
            q = items[order[ptr]]; ptr += 1
            e = E[q].to(dev)
            z_out, z_prev, res = deq_unroll(bb, e, e, ctx_by_q[q], w_g_fn(), K, a.alpha, a.g0)
            l_fp = (z_out - z_prev).square().sum() / z_prev.detach().square().sum().clamp_min(1e-6)
            if AUX > 0:
                pred = head(z_out.mean(0) / s_e); yc = (Y[q] - mu_y).to(dev)
                l_aux = 1.0 - F.cosine_similarity(pred.unsqueeze(0), yc.unsqueeze(0)).squeeze()
            else:
                l_aux = torch.zeros((), device=dev)
            loss = (AUX * l_aux + a.lambda_fp * l_fp) / a.batch_size
            if not bool(torch.isfinite(loss)): raise RuntimeError(f"non-finite loss step {step} item {q}")
            loss.backward(); res_all.extend(res)
            bl += float(loss.detach()); bl_aux += float(l_aux.detach()) / a.batch_size; bl_fp += float(l_fp.detach()) / a.batch_size
        torch.nn.utils.clip_grad_norm_(deq_params + (list(head.parameters()) if AUX > 0 else []), 1.0); opt.step(); n_upd += 1
        tel.append({"step": step, "loss": bl, "aux": bl_aux, "l_fp": bl_fp, "res_last": res_all[-1] if res_all else None})
        if step % 25 == 0 or step == a.max_steps - 1:
            print(f"[Step {step:4d}] loss {bl:.4f} aux {bl_aux:.4f} l_fp {bl_fp:.5f} res_last {np.mean([t['res_last'] for t in tel[-25:]]):.4f} ({time.time()-t0:.0f}s)", flush=True)
        if torch.cuda.is_available(): torch.cuda.empty_cache()
    saved_keys = expected_trainable_keys(bb)
    torch.save({"state_dict": {k: v.detach().cpu() for k, v in bb.state_dict().items() if any(t in k for t in TRAINABLE_KEYS)}, "trainable_keys": saved_keys,
                "head_state": head.state_dict() if AUX > 0 else None, "condition": a.condition, "k_unroll": K, "aux_weight": AUX,
                "alpha": a.alpha, "g0": a.g0, "seed": a.seed, "steps": a.max_steps, "s_e": s_e}, a.out_deq)
    json.dump({"condition": a.condition, "k_unroll": K, "aux_weight": AUX, "items": a.items, "enc31": a.enc31, "enc31_sha256": sha256(a.enc31),
               "backbone_ckpt": a.backbone_ckpt, "backbone_sha256": sha256(a.backbone_ckpt), "script_sha256": sha256(__file__),
               "seed": a.seed, "steps": a.max_steps, "batch_size": a.batch_size, "lr_deq": a.lr_deq, "lr_head": a.lr_head, "alpha": a.alpha, "g0": a.g0,
               "lambda_fp": a.lambda_fp, "s_e": s_e, "n_items_trained": len(items), "skip": skip, "n_updates": n_upd,
               "deq_trainable_weights": int(sum(p.numel() for p in deq_params)),
               "final_aux_last200": float(np.mean([t["aux"] for t in tel[-200:]])), "final_lfp_last200": float(np.mean([t["l_fp"] for t in tel[-200:]])),
               "final_res_last200": float(np.mean([t["res_last"] for t in tel[-200:]])), "elapsed_s": round(time.time() - t0, 1), "telemetry": tel},
              open(a.manifest, "w"), indent=1)
    print(f"[SAVE] {a.out_deq} updates {n_upd}", flush=True)


if __name__ == "__main__":
    main()
