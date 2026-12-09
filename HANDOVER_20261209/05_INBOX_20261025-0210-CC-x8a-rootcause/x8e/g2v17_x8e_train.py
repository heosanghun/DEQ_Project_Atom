#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""g2v17_x8e_train.py (CC 2026-10-26) = g2v15_x8ds_train.py (0f9440cd...) + ONE added objective (X8E, PREREG-X8E-20261026):
auxiliary answer-property heads on the DEQ output z_out. feat = layer_norm([mean_slots(z_out), std_slots(z_out)]) (5120);
linear heads: answer_type(3: fraction/integer/other), answer_logmag(3: train tertiles of log10(|a|+1), integer answers only),
answer_parity(2, integer answers only). l_aux = mean CE over the heads defined for the item; loss += aux_lambda*l_aux/batch_size.
Heads have their OWN optimizer (AdamW lr aux_lr) so the DEQ-only optimizer guard is unchanged; heads are created inside
torch.random.fork_rng so the global RNG stream is untouched; aux_lambda=0 creates no heads and runs the g2v15 path unchanged.
Original docstring follows.
X8DS controlled FP-scale candidate (Codex; R2 base 137f9a6c): X8C trainer + frozen reader. --bridge_init loads a trained bridge (e.g. oracle bridge_X5O47.pt)
and --freeze_bridge excludes all bridge parameters from the optimizer, so only the DEQ (FP32 LoRA/routing/gamma) is trained
under the chosen read objective (use --repair_mode T for answer-span CE). Original X8C candidate text follows.
Controlled X8C candidate. Explicit repair_mode baseline/S/T; no auto-run.
Base recipe: joint training of the CTS DEQ (trainable LoRA/routing/gamma, as in M3) with the
cross-attention latent bridge under the X5 readout objective (CC 2026-10-23). Plan: shared/proposals/X8_READABLE_LATENT_DEQ_20261021.md §1-2, §7.

Per training item q (train 993 only):
  z_src  = cached root warm start (results_s7/zsrc_train1000_P4.pt, field z_src)            [64, 2560], fixed
  z_0    = cached canonical fixed point z*' (results_s7/g2v2/zstar_zsrcinj_train1000.pt)      [64, 2560], start (detached)
  z_{k+1} = (1 - alpha) z_k + alpha (Phi_theta(z_k) + g0 * z_src),  k = 0..K_unroll-1  (M2' zsrc-injection form, alpha=g0=0.25)
  z_out  = z_{K_unroll}  -> bridge (LatentXAttnBridge rev2) -> frozen pure Gemma -> X5 readout loss
           (style-matched own generation + \\boxed{gold} answer span weighted answer_weight, gen_budget, exact span policy of g2v10 rev3)
  L = L_read + lambda_fp * L_fp,  L_fp = ||z_out - z_{K_unroll-1}||^2 / ||z_{K_unroll-1}||^2 (relative fixed-point residual, G1 guard)
Gradients flow into the bridge AND into the DEQ trainable parameters (lora_A/B, routing_proj, gamma_param) through the K_unroll
unrolled steps ("phantom gradient", same parameter set as scripts/g2v3_m3_full_train.py). The pure LM is frozen. The DEQ backbone's
other weights are frozen (m1_final_frozen.pt). Center of the bridge = mean of the cached z*' training latents (fixed; recorded).
Outputs: bridge ckpt (+center), DEQ trainable state dict, manifest with target counts, residual telemetry and input SHA256.
No dev/test data is read. Items without a \\boxed gold or without an own generation are skipped and counted (as g2v10)."""
from __future__ import annotations
import argparse, hashlib, json, os, re, sys, time
import numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, "/home/shoon/cts_e1_s5"); sys.path.insert(0, "/home/shoon/cts_e1_s5/scripts")
for p in ["/home/shoon/cts_e1", "/home/shoon/cts_e1/scratch"]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)

# New experiment candidate; old source and checkpoints are preserved.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from x8b_runtime import (configure_fp32_trainables, PRECISION_POLICY, freeze_spectral_updates, refresh_spectral_once, verify_module_sources, output_residual, trainable_snapshot, update_summary, check_optimizer_precision, load_delta_strict, reserve_outputs, save_new, load_selected_records, require_allowed_ids, task_gradient_norm)
from g2v3_m3_full_train import load_tokenizer, DEFAULT_PURE_GEMMA_SNAPSHOT, DEFAULT_FROZEN_BACKBONE_CKPT
from g2v3_m3_eval_latents_v2 import extract_tensor
from g2v9_xattn import LatentXAttnBridge
from g2v9_train import build_prompt_ids, DATA
from g2v10_train import gold_answer, build_target_text, sha256, BOX, CONNECTOR
from cts.model.gemma_loader import load_gemma4_e4b
from cts.backbone.gemma_adapter import GemmaCTSBackbone
from cts.train.lora_compat import apply_paper_lora
from cts.routing.sparse_moe_ref import routing_weights, sparse_module_weights

TRAINABLE_KEYS = ("lora_A", "lora_B", "routing_proj", "gamma_param")


from x8b_runtime import deq_unroll
from x8c_objectives import validate_contract, fp_objective, read_objective
from x8ds_objectives import controlled_fp_loss, extend_contract, experiment_tag
from x8d_guards import ReaderGuard, validate_x8d_args, verify_optimizer, READER_SHA256

SOURCE_EXPECTED = {'g2v9_xattn': 'ef3fbd5ed5d227c5b765fc01b95bcd920d4433b005e32e3057dcb479f2d1457d', 'g2v9_train': '524df1796848d6d435adbc742071244d7a3b9b0508102b9c77a6b6bea874acbc', 'g2v10_train': '48b71ffb94263284f611a35ce4a58bc9fb7609d9b74c18fe31cc95c8c3afe48f', 'g2v3_m3_full_train': '36e0f18addc8d46f6d8bf376cd95e89cf9eb75a1f15c4e8b714141efe5a49c99', 'g2v3_m3_eval_latents_v2': '73db9dafd33e49e963d48aad4797c6b0eb7856e5e8e847fbb3b8dc0e5109921b', 'cts.model.gemma_loader': 'dda80724c3607ba7c06ddf74a1d40c3080fa3287af31b900e0341fe2e620a78d', 'cts.backbone.gemma_adapter': '0a9a70c68b80de7fac75b6c129cb57985861a29d9eb962f3758200572e1ae903', 'cts.train.lora_compat': 'e3a32ea78fefefe1c381a8b0507236a1a754a61afd056cbd4e5231f555c23b04', 'cts.routing.sparse_moe_ref': '33028c0b292a8c88feb8b59bade110a4379eaa77504c1bdee53813f87e693b3b', 'cts.deq.gemma_latent_forward': 'f30de30846e5982f0a19356d9a0a09ce27c51bafad769ab93440dabc16ca2e90', 'cts.model.module_partition': '0b117db52c14dffedc4f18420a92db24ac2dd048b496522d0e96ee0076825b37'}
SOURCE_OBSERVED = verify_module_sources(sys.modules, SOURCE_EXPECTED)


def _last_boxed(s):
    i = s.rfind("\\boxed{")
    if i < 0:
        return None
    j = k = i + len("\\boxed{"); depth = 1
    while k < len(s) and depth:
        depth += {"{": 1, "}": -1}.get(s[k], 0); k += 1
    return s[j:k - 1] if depth == 0 else None


def aux_labels(recs, items):
    """Same definitions as info_probe.py (PREREG-INFO-PROBE): type fraction(0)/integer(1)/other(2); logmag tertiles with cuts
    from these TRAIN items; parity (integer answers only). -1 = undefined for this item."""
    raw = {}
    for q in items:
        ans = (_last_boxed(recs[q].get("solution", "")) or "")
        for t in ("\\!", ",", " ", "$", "^\\circ", "^{\\circ}"):
            ans = ans.replace(t, "")
        is_int = re.fullmatch(r"-?\d+", ans) is not None
        if is_int:
            typ = 1
        elif "\\frac" in ans or "\\dfrac" in ans or re.fullmatch(r"-?\d+/\d+", ans):
            typ = 0
        else:
            typ = 2
        raw[q] = (typ, (float(np.log10(abs(int(ans)) + 1)) if is_int else None), ((int(ans) % 2) if is_int else -1))
    mags = sorted(v[1] for v in raw.values() if v[1] is not None)
    cuts = (mags[len(mags) // 3], mags[2 * len(mags) // 3])
    out = {q: (t, (-1 if m is None else (0 if m <= cuts[0] else (1 if m <= cuts[1] else 2))), p) for q, (t, m, p) in raw.items()}
    return out, cuts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", default="configs/s7_train_993.json"); ap.add_argument("--dev_order", default="results_s7/p6_item_order.json")
    ap.add_argument("--zstar", default="results_s7/g2v2/zstar_zsrcinj_train1000.pt"); ap.add_argument("--zsrc", default="results_s7/zsrc_train1000_P4.pt")
    ap.add_argument("--targets", required=True); ap.add_argument("--backbone_ckpt", default=DEFAULT_FROZEN_BACKBONE_CKPT)
    ap.add_argument("--out_bridge", required=True); ap.add_argument("--out_deq", required=True); ap.add_argument("--manifest", required=True)
    ap.add_argument("--layers", default="10,20,30,40"); ap.add_argument("--max_steps", type=int, default=1500); ap.add_argument("--batch_size", type=int, default=4)
    ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--lr_deq", type=float, default=3e-5)
    ap.add_argument("--k_unroll", type=int, default=2); ap.add_argument("--alpha", type=float, default=0.25); ap.add_argument("--g0", type=float, default=0.25)
    ap.add_argument("--lambda_fp", type=float, default=0.1); ap.add_argument("--answer_weight", type=float, default=5.0); ap.add_argument("--gen_budget", type=int, default=480)
    ap.add_argument("--max_seq_len", type=int, default=1536); ap.add_argument("--seed", type=int, default=2047); ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--max_items", type=int, default=0, help="smoke: limit items"); ap.add_argument("--target_mode", choices=["style", "mask_prefix", "answer_only"], default="style"); ap.add_argument("--spectral_policy", choices=["legacy", "per_step"], default="legacy"); ap.add_argument("--probe_every", type=int, default=25)
    ap.add_argument("--repair_mode", choices=["baseline", "S", "T"], required=True)
    ap.add_argument("--bridge_init", default="", help="X8-D: path of a trained bridge checkpoint to load (bridge_state incl. center)")
    ap.add_argument("--freeze_bridge", action="store_true", help="X8-D: train DEQ only; bridge params excluded from optimizer")
    ap.add_argument("--out_initial_deq", required=True)
    ap.add_argument("--initial_only", action="store_true", help="export pre-update DEQ control; do not run the optimizer")
    ap.add_argument("--fp_scale_mode", choices=["legacy", "undamped_previous"], required=True)
    ap.add_argument("--aux_lambda", type=float, default=0.0); ap.add_argument("--aux_lr", type=float, default=1e-3)
    a = ap.parse_args()
    validate_x8d_args(a)
    repair_contract = extend_contract(validate_contract(a), a.fp_scale_mode)
    own_sources = {name: sha256(os.path.join(os.path.dirname(os.path.abspath(__file__)), name)) for name in ("g2v17_x8e_train.py", "x8c_objectives.py", "x8b_runtime.py", "x8d_guards.py", "x8ds_objectives.py")}
    reserve_outputs([a.out_initial_deq] if a.initial_only else [a.out_bridge, a.out_deq, a.manifest, a.out_initial_deq])
    torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed); dev = torch.device(a.device)
    j = json.load(open(a.items)); items_all = [int(x) for x in (j["indices"] if isinstance(j, dict) else j)]
    if a.max_items: items_all = items_all[: a.max_items]
    assert len(set(items_all)) == len(items_all), "duplicate ids"
    jd = json.load(open(a.dev_order)); dev_ids = set(int(x) for x in (jd["indices"] if isinstance(jd, dict) else jd))
    assert not (set(items_all) & dev_ids), "training items overlap dev order"
    require_allowed_ids(items_all, "configs/s7_train_993.json")
    recs = load_selected_records(DATA, items_all)
    # targets (same policy as g2v10 rev3)
    own, seen_raw, n_dup, n_empty, n_rows = {}, set(), 0, 0, 0
    for l in open(a.targets, encoding="utf-8"):
        if not l.strip(): continue
        r = json.loads(l); q = int(r["id"]); n_rows += 1; g = (r.get("generation") or "").strip()
        if not g: n_empty += 1
        if q in seen_raw: n_dup += 1; continue
        seen_raw.add(q)
        if g: own[q] = (g, r.get("stop_id") is not None)
    tok = load_tokenizer(); eos = tok.eos_token_id
    T, C = {}, {"replaced": 0, "appended": 0, "skip_no_gold": 0, "skip_no_target": 0, "budget_truncated": 0, "skip_answer_truncated": 0, "finished_own": 0}
    for q in items_all:
        if q not in own: C["skip_no_target"] += 1; continue
        g = gold_answer(recs[q]["solution"])
        if g is None: C["skip_no_gold"] += 1; continue
        own_txt, finished = own[q]; C["finished_own"] += int(finished)
        pre, box, post, mode = build_target_text(own_txt, g, finished)
        if a.target_mode == "answer_only": pre, post = "", ""
        ids_pre = tok.encode(pre, add_special_tokens=False); ids_box = tok.encode(box, add_special_tokens=False); ids_post = tok.encode(post, add_special_tokens=False) + [eos]
        if len(ids_pre) + len(ids_box) + len(ids_post) > a.gen_budget:
            keep = a.gen_budget - len(ids_box) - len(ids_post)
            if mode == "replaced":
                pre_txt = tok.decode(ids_pre[:max(1, keep - 16)], skip_special_tokens=True).rstrip() + CONNECTOR
                ids_pre = tok.encode(pre_txt, add_special_tokens=False); mode = "appended"; ids_post = tok.encode(".", add_special_tokens=False) + [eos]
                keep = a.gen_budget - len(ids_box) - len(ids_post); ids_pre = ids_pre[:max(1, keep)]
            else:
                conn = tok.encode(CONNECTOR, add_special_tokens=False); ids_pre = ids_pre[:max(1, keep - len(conn))] + conn
            C["budget_truncated"] += 1
        s_ids = ids_pre + ids_box + ids_post
        if len(s_ids) > a.gen_budget or len(ids_box) + len(ids_post) + 1 > a.gen_budget: C["skip_answer_truncated"] += 1; continue
        C[mode] += 1
        T[q] = (s_ids, [0.0 if a.target_mode == "mask_prefix" else 1.0] * len(ids_pre) + [a.answer_weight] * len(ids_box) + [1.0] * len(ids_post), [False] * len(ids_pre) + [True] * len(ids_box) + [False] * len(ids_post))
    zd_star = torch.load(a.zstar, map_location="cpu"); zd_src = torch.load(a.zsrc, map_location="cpu")
    Z0, ZS = {}, {}
    for q in list(T):
        zs, zr = extract_tensor(zd_star, q), extract_tensor(zd_src, q)
        if zs is None or zr is None: del T[q]; C["skip_no_target"] += 1; continue
        Z0[q] = zs.float().reshape(64, 2560); ZS[q] = zr.float().reshape(64, 2560)
    items = [q for q in items_all if q in T]
    AUX, aux_cuts = aux_labels(recs, items)
    print(f"[AUX] labels type {sum(v[0] >= 0 for v in AUX.values())} mag {sum(v[1] >= 0 for v in AUX.values())} par {sum(v[2] >= 0 for v in AUX.values())} cuts {aux_cuts}", flush=True)
    print(f"[DATA] items {len(items)} of {len(items_all)} | targets rows dup {n_dup} empty {n_empty} | {C} | answer_weight {a.answer_weight} gen_budget {a.gen_budget} k_unroll {a.k_unroll} lambda_fp {a.lambda_fp}", flush=True)
    # frozen pure LM (readout)
    gem, _ = load_gemma4_e4b(model_id=DEFAULT_PURE_GEMMA_SNAPSHOT, device_map=a.device, torch_dtype=torch.bfloat16, offload_vision_audio=True); gem.eval()
    for p in gem.parameters(): p.requires_grad = False
    lm, head, emb = gem.model.language_model, gem.lm_head, gem.model.language_model.embed_tokens
    # CTS DEQ backbone with trainable LoRA/routing/gamma (as M3)
    m_base, tok_base = load_gemma4_e4b(model_id=DEFAULT_PURE_GEMMA_SNAPSHOT, device_map=a.device, torch_dtype=torch.bfloat16, offload_vision_audio=True)
    bb = GemmaCTSBackbone(m_base, tok_base)
    apply_paper_lora(bb, rank=8, target_modules=("q_proj", "v_proj", "o_proj"), dropout=0.0, require_match=False, verbose=False)
    ck = torch.load(a.backbone_ckpt, map_location="cpu"); sd = ck.get("backbone_state_dict", ck)
    bb.load_state_dict({("routing_proj.parametrizations.weight.original" if k == "routing_proj" else k): v for k, v in sd.items()}, strict=True)
    bb.to(device=dev, dtype=torch.bfloat16)
    deq_params = []
    for name, p in bb.named_parameters():
        p.requires_grad = any(t in name for t in TRAINABLE_KEYS)
        if p.requires_grad: deq_params.append(p)
    deq_params = configure_fp32_trainables(bb)
    w_g_fn = lambda: bb.routing_matrix().to(device=dev, dtype=torch.float32)
    print(f"[DEQ] trainable tensors {len(deq_params)} ({sum(p.numel() for p in deq_params):,} weights), map_mode {bb.deq_map_mode}", flush=True)
    ctx_by_q = {}
    with torch.no_grad():
        for q in items:
            c = bb.encode_context(recs[q]["prompt"]); ctx_by_q[q] = c.to(device=dev) if hasattr(c, "to") else c
    print(f"[CACHE] contexts {len(ctx_by_q)}", flush=True)
    layers = [int(x) for x in a.layers.split(",")]
    br = LatentXAttnBridge(layers).to(dev).float()
    with torch.no_grad():
        br.center.copy_(torch.stack([Z0[q] for q in items]).mean(0).to(dev))
    bridge_init_sha = None
    if a.bridge_init:
        ckb = torch.load(a.bridge_init, map_location="cpu", weights_only=True)
        if sha256(a.bridge_init) != READER_SHA256: raise ValueError("reader file changed while loading")
        assert [int(x) for x in ckb["layers"]] == layers, ("bridge_init layers differ", ckb["layers"], layers)
        br.load_state_dict(ckb["bridge_state"], strict=True); br.to(dev).float(); bridge_init_sha = sha256(a.bridge_init)
        print(f"[BRIDGE-INIT] {a.bridge_init} sha {bridge_init_sha[:12]} gates {[round(float(torch.tanh(ad.gate)), 3) for ad in br.adapters.values()]} center norm/slot {float(br.center.norm(dim=-1).mean()):.1f}", flush=True)
    if a.freeze_bridge:
        for p in br.parameters(): p.requires_grad_(False)
        br.eval()
    else:
        br.train()
    reader_guard = ReaderGuard(br)
    br.attach(lm); bb.train()
    if a.spectral_policy == "per_step": freeze_spectral_updates(bb)
    groups = ([] if a.freeze_bridge else [{"params": br.adapters.parameters(), "lr": a.lr, "weight_decay": 0.01}]) + [{"params": deq_params, "lr": a.lr_deq, "weight_decay": 0.001}]
    opt = torch.optim.AdamW(groups)
    verify_optimizer(br, deq_params, opt)
    clip_params = ([] if a.freeze_bridge else list(br.adapters.parameters())) + deq_params
    print(f"[X8D] bridge_init {bool(a.bridge_init)} freeze_bridge {a.freeze_bridge} optimizer_groups {len(groups)} clip_params {len(clip_params)}", flush=True)
    print(f"[BRIDGE] layers {layers}, params {br.n_params():,}, center norm/slot {float(br.center.norm(dim=-1).mean()):.1f}", flush=True)
    tel, ptr, n_updates, n_visits, n_skip, contrib, t0 = [], 0, 0, 0, 0, set(), time.time()
    # Capture the actual loaded/cast initialization, including spectral buffers.
    # This is not cached zstar: the same K=2 evaluator must produce its z_out.
    save_new({"state_dict": {k: v.detach().cpu().clone() for k, v in bb.state_dict().items() if any(t in k for t in TRAINABLE_KEYS)},
              "k_unroll": a.k_unroll, "alpha": a.alpha, "g0": a.g0, "seed": a.seed, "steps": 0,
              "precision_policy": PRECISION_POLICY, "spectral_policy": a.spectral_policy,
              "experiment": "X8D0-T", "bridge_init_sha256": bridge_init_sha,
              "freeze_bridge": True, "repair_contract": repair_contract, "own_sources": own_sources,
              "backbone_sha256": sha256(a.backbone_ckpt), "sources": SOURCE_OBSERVED}, a.out_initial_deq)
    initial_deq_sha = sha256(a.out_initial_deq)
    if a.initial_only:
        reader_guard.verify(br); br.set_latent(None); br.detach()
        print(f"[INITIAL-ONLY] {a.out_initial_deq} sha256 {initial_deq_sha}; zero optimizer updates", flush=True)
        return
    update_telemetry = []
    aux_heads, opt_aux = None, None
    if a.aux_lambda > 0:
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(a.seed + 31337)
            aux_heads = torch.nn.ModuleDict({"atype": torch.nn.Linear(5120, 3), "amag": torch.nn.Linear(5120, 3), "apar": torch.nn.Linear(5120, 2)})
        aux_heads.to(dev).float()
        opt_aux = torch.optim.AdamW(aux_heads.parameters(), lr=a.aux_lr, weight_decay=0.01)
        print(f"[AUX] heads {sum(p.numel() for p in aux_heads.parameters()):,} params, lambda {a.aux_lambda}, lr {a.aux_lr}", flush=True)
    for step in range(a.max_steps):
        if a.spectral_policy == "per_step": refresh_spectral_once(bb)
        probing = a.probe_every > 0 and (step % a.probe_every == 0 or step == a.max_steps - 1)
        before = trainable_snapshot(bb) if probing else None
        task_probe = None
        opt.zero_grad(set_to_none=True); bl = 0.0; bl_fp = 0.0; ans_sum = 0.0; ans_n = 0; any_grad = False; res_all = []
        if opt_aux is not None: opt_aux.zero_grad(set_to_none=True)
        aux_sum, aux_n, aux_hit, aux_cnt = 0.0, 0, 0, 0
        for _ in range(a.batch_size):
            q = items[ptr % len(items)]; ptr += 1; n_visits += 1
            p_ids = build_prompt_ids(tok, recs[q]["prompt"]); s_ids, s_w, s_ans = T[q]
            ids = (p_ids + s_ids)[: a.max_seq_len]; wts = ([0.0] * len(p_ids) + s_w)[: a.max_seq_len]; ans = ([False] * len(p_ids) + s_ans)[: a.max_seq_len]
            if len(p_ids) + len(s_ids) > a.max_seq_len and (sum(ans) < sum(s_ans) or ids[-1] != eos): n_skip += 1; continue
            # DEQ unroll (differentiable) from cached z*' with cached z_src injection
            z0 = Z0[q].to(dev); zs = ZS[q].to(dev)
            z_out, z_prev, res = deq_unroll(bb, z0, zs, ctx_by_q[q], w_g_fn(), a.k_unroll, a.alpha, a.g0)
            l_fp = controlled_fp_loss(z_out, z_prev, a.alpha, a.fp_scale_mode)
            res_all.extend(res)
            br.set_latent(z_out)  # gradient flows through the bridge into the DEQ
            x = torch.tensor(ids, device=dev).unsqueeze(0); w = torch.tensor(wts[1:], device=dev, dtype=torch.float32); am = torch.tensor(ans[1:], device=dev)
            pli = lm.get_per_layer_inputs(x, None) if hasattr(lm, "get_per_layer_inputs") else None
            out = lm(inputs_embeds=emb(x), return_dict=True, **({"per_layer_inputs": pli} if pli is not None else {}))
            lg = head(out.last_hidden_state[:, :-1, :]).float()
            ce = F.cross_entropy(lg.reshape(-1, lg.size(-1)), x[:, 1:].reshape(-1), reduction="none")
            sup = w > 0
            if not bool(torch.isfinite(ce[sup]).all()): raise RuntimeError(f"non-finite CE step {step} item {q}")
            l_read = read_objective(ce, w, am, a.repair_mode)
            if probing and task_probe is None:
                task_probe = {"item": q, "read": task_gradient_norm(l_read, deq_params), "fp": task_gradient_norm(l_fp, deq_params)}
            loss = (l_read + a.lambda_fp * l_fp) / a.batch_size
            if aux_heads is not None:
                feat = F.layer_norm(torch.cat([z_out.float().mean(0), z_out.float().std(0)]), (5120,))
                terms = []
                for hk, yi in zip(("atype", "amag", "apar"), AUX[q]):
                    if yi >= 0:
                        lg_a = aux_heads[hk](feat).unsqueeze(0)
                        terms.append(F.cross_entropy(lg_a, torch.tensor([yi], device=dev)))
                        aux_hit += int(int(lg_a.argmax()) == yi); aux_cnt += 1
                if terms:
                    l_aux = torch.stack(terms).mean()
                    if not bool(torch.isfinite(l_aux)): raise RuntimeError(f"non-finite aux loss step {step} item {q}")
                    loss = loss + a.aux_lambda * l_aux / a.batch_size
                    aux_sum += float(l_aux.detach()); aux_n += 1
            if not bool(torch.isfinite(loss)): raise RuntimeError(f"non-finite loss step {step} item {q}")
            loss.backward(); any_grad = True; contrib.add(q)
            bl += float(loss.detach()); bl_fp += float(l_fp.detach()) / a.batch_size
            if bool(am.any()): ans_sum += float(ce.detach()[am].mean()); ans_n += 1
        if any_grad:
            torch.nn.utils.clip_grad_norm_(clip_params, 1.0); opt.step(); n_updates += 1
            if opt_aux is not None:
                torch.nn.utils.clip_grad_norm_(list(aux_heads.parameters()), 1.0); opt_aux.step()
        if probing:
            check_optimizer_precision(opt, deq_params)
            update_telemetry.append({"step": step, "task_gradient": task_probe, "updates": update_summary(bb, before)})
        bl_ans = ans_sum / ans_n if ans_n else float("nan")
        tel.append({"step": step, "loss": bl, "ans_ce": bl_ans, "l_fp": bl_fp, "res_mean": float(np.mean(res_all)) if res_all else None,
                    "aux_loss": aux_sum / aux_n if aux_n else None, "aux_acc": aux_hit / aux_cnt if aux_cnt else None})
        if step % 25 == 0 or step == a.max_steps - 1:
            gates = [round(float(torch.tanh(ad.gate)), 3) for ad in br.adapters.values()]
            print(f"[Step {step:4d}] aux {(aux_sum / aux_n) if aux_n else float('nan'):.4f} loss {bl:.4f} ans_ce {bl_ans:.4f} l_fp {bl_fp:.5f} res {np.mean(res_all) if res_all else float('nan'):.4f} gates {gates} ({time.time()-t0:.0f}s)", flush=True)
        if torch.cuda.is_available(): torch.cuda.empty_cache()
    br.set_latent(None); br.detach()
    frozen_reader_check = reader_guard.verify(br)
    verify_optimizer(br, deq_params, opt)
    if a.spectral_policy == "per_step": refresh_spectral_once(bb)
    save_new({"bridge_state": br.state_dict(), "layers": layers, "k_latent": 64, "d_model": 2560, "zfile": a.zstar, "seed": a.seed, "steps": a.max_steps, "x8a": False, "experiment": experiment_tag(a.fp_scale_mode), "bridge_init": a.bridge_init, "bridge_init_sha256": bridge_init_sha, "freeze_bridge": a.freeze_bridge, "repair_contract": repair_contract, "own_sources": own_sources, "precision_policy": PRECISION_POLICY, "spectral_policy": a.spectral_policy, "target_mode": a.target_mode}, a.out_bridge)
    save_new({"state_dict": {k: v.detach().cpu() for k, v in bb.state_dict().items() if any(t in k for t in TRAINABLE_KEYS)}, "k_unroll": a.k_unroll, "alpha": a.alpha, "g0": a.g0, "seed": a.seed, "steps": a.max_steps, "precision_policy": PRECISION_POLICY, "spectral_policy": a.spectral_policy, "experiment": ("X8E-T" if a.aux_lambda > 0 else experiment_tag(a.fp_scale_mode)), "bridge_init": a.bridge_init, "bridge_init_sha256": bridge_init_sha, "freeze_bridge": a.freeze_bridge, "repair_contract": repair_contract, "own_sources": own_sources, "aux_lambda": a.aux_lambda, "aux_lr": a.aux_lr, "aux_cuts": aux_cuts, "aux_heads_state": ({k: v.detach().cpu() for k, v in aux_heads.state_dict().items()} if aux_heads is not None else None)}, a.out_deq)
    json.dump({"items": a.items, "zstar": a.zstar, "zstar_sha256": sha256(a.zstar), "zsrc": a.zsrc, "zsrc_sha256": sha256(a.zsrc), "targets": a.targets, "targets_sha256": sha256(a.targets),
               "backbone_ckpt": a.backbone_ckpt, "backbone_sha256": sha256(a.backbone_ckpt), "seed": a.seed, "steps": a.max_steps, "batch_size": a.batch_size, "lr": a.lr, "lr_deq": a.lr_deq,
               "k_unroll": a.k_unroll, "alpha": a.alpha, "g0": a.g0, "lambda_fp": a.lambda_fp, "answer_weight": a.answer_weight, "gen_budget": a.gen_budget, "layers": layers,
               "deq_trainable_weights": int(sum(p.numel() for p in deq_params)), "bridge_params": br.n_params(), "n_items_trained": len(items), "target_counts": C, "targets_rows": n_rows,
               "n_updates": n_updates, "n_sample_visits": n_visits, "n_samples_skipped": n_skip, "n_unique_ids_contributing_grad": len(contrib),
               "final_loss_last200": float(np.mean([t["loss"] for t in tel[-200:]])), "final_ans_ce_last200": float(np.nanmean([t["ans_ce"] for t in tel[-200:]])),
               "final_lfp_last200": float(np.mean([t["l_fp"] for t in tel[-200:]])), "final_res_last200": float(np.mean([t["res_mean"] for t in tel[-200:] if t["res_mean"] is not None])),
               "telemetry": tel, "aux_lambda": a.aux_lambda, "aux_lr": a.aux_lr, "aux_cuts": aux_cuts, "frozen_reader_check": frozen_reader_check, "initial_deq": a.out_initial_deq, "initial_deq_sha256": initial_deq_sha, "bridge_init": a.bridge_init, "bridge_init_sha256": bridge_init_sha, "freeze_bridge": a.freeze_bridge, "repair_contract": repair_contract, "own_sources": own_sources, "precision_policy": PRECISION_POLICY, "spectral_policy": a.spectral_policy, "target_mode": a.target_mode, "update_telemetry": update_telemetry, "sources": SOURCE_OBSERVED, "torch_version": torch.__version__}, open(a.manifest, "x"), indent=1)
    print(f"[SAVE] {a.out_bridge} {a.out_deq} updates {n_updates} skipped {n_skip}", flush=True)


if __name__ == "__main__":
    main()
