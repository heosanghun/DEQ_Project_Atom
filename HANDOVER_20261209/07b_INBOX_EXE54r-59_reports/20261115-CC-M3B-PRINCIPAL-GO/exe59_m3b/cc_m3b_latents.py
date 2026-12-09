#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_m3alite_latents.py - EXE-58 M3a-lite latent extraction (no training, no generation).
Loads the frozen CTS DEQ backbone + the trained DEQ state of one condition, and for every id in train993 U dev600 computes
z_out = K unrolled M2' steps from z_0 = e with injection e (e = enc31 memo), exactly as in cc_m3alite_train.py, under no_grad.
Output: {q%04d: {"z_star": z_out}} float32 (z_star field as in zstar31_a used by the D1 probe; z_src omitted) and a meta JSON
with per-item relative last-step residual r_K, non-finite count and input SHA256. Answer text is not read here.
r2 (Codex 26198e4, before any run): DATA parsed for the selected ids only (prompt field only); full trainable key set checked."""
from __future__ import annotations
import argparse, json, sys, time
import torch
from cc_m3b_train import deq_unroll, load_backbone, load_rows, expected_trainable_keys, TRAINABLE_KEYS, DATA, sha256, DEFAULT_FROZEN_BACKBONE_CKPT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deq_state", required=True); ap.add_argument("--out", required=True); ap.add_argument("--meta", required=True)
    ap.add_argument("--items", default="configs/s7_train_993.json"); ap.add_argument("--dev_order", default="results_s7/p6_item_order.json")
    ap.add_argument("--enc31", default="results_s7/cc_archive_20261027/enc21/enc31.pt"); ap.add_argument("--backbone_ckpt", default=DEFAULT_FROZEN_BACKBONE_CKPT)
    ap.add_argument("--device", default="cuda:0"); ap.add_argument("--max_items", type=int, default=0)
    ap.add_argument("--sources", required=True); ap.add_argument("--ctx_field", default="ctx_cut", choices=["ctx_cut"])
    a = ap.parse_args(); dev = torch.device(a.device)
    st = torch.load(a.deq_state, map_location="cpu", weights_only=False); K = int(st["k_unroll"])
    ids = []
    for f in (a.items, a.dev_order):
        j = json.load(open(f)); ids += [int(x) for x in (j["indices"] if isinstance(j, dict) else j)]
    assert len(set(ids)) == len(ids) == 1593, f"expected 1593 unique ids, got {len(set(ids))}/{len(ids)}"
    if a.max_items: ids = ids[: a.max_items]
    recs = load_rows(ids, ("prompt",))  # train993 U dev600 (or smoke subset) lines only, prompt only
    enc = torch.load(a.enc31, map_location="cpu", weights_only=False)
    src = json.load(open(a.sources, encoding="utf-8"))  # EXE-59 stage 0 sources
    bb, _ = load_backbone(a.backbone_ckpt, dev)
    exp = expected_trainable_keys(bb); got = sorted(st["state_dict"].keys())
    assert got == exp, f"trainable key set mismatch: missing {sorted(set(exp) - set(got))[:5]} extra {sorted(set(got) - set(exp))[:5]}"
    assert st.get("trainable_keys") == exp, "saved trainable_keys list differs from frozen-backbone selection"
    missing, unexpected = bb.load_state_dict({k: v for k, v in st["state_dict"].items()}, strict=False)
    assert not unexpected, f"unexpected keys {unexpected[:5]}"
    bb.to(device=dev, dtype=torch.bfloat16); bb.eval()
    w_g = bb.routing_matrix().to(device=dev, dtype=torch.float32)
    out, per, n_nonfinite, t0 = {}, {}, 0, time.time()
    with torch.no_grad():
        for n, q in enumerate(ids):
            e = enc[f"q{q:04d}"]["z_src"].float().reshape(64, 2560).to(dev)
            c = bb.encode_context(src[f"q{q:04d}"][a.ctx_field]); ctx = c.to(device=dev) if hasattr(c, "to") else c
            z_out, z_prev, res = deq_unroll(bb, e, e, ctx, w_g, K, float(st["alpha"]), float(st["g0"]))
            ok = bool(torch.isfinite(z_out).all()); n_nonfinite += int(not ok)
            out[f"q{q:04d}"] = {"z_star": z_out.float().cpu()}  # z_src omitted (= enc31 memo, already held by CC) to halve transfer size
            per[str(q)] = {"r_last": res[-1], "finite": ok}
            if n % 100 == 0: print(f"[LAT] {n}/{len(ids)} r_last {res[-1]:.4f} ({time.time()-t0:.0f}s)", flush=True)
    torch.save(out, a.out)
    rl = sorted(v["r_last"] for v in per.values())
    json.dump({"condition": st["condition"], "k_unroll": K, "n_items": len(out), "n_trainable_keys": len(exp), "n_nonfinite": n_nonfinite,
               "r_last_median": rl[len(rl) // 2], "r_last_max": rl[-1], "deq_state_sha256": sha256(a.deq_state), "enc31_sha256": sha256(a.enc31), "sources_sha256": sha256(a.sources), "ctx_field": a.ctx_field,
               "backbone_sha256": sha256(a.backbone_ckpt), "out_sha256": sha256(a.out), "script_sha256": sha256(__file__), "per_item": per},
              open(a.meta, "w"), indent=1)
    print(f"[SAVE] {a.out} items {len(out)} nonfinite {n_nonfinite} r_last median {rl[len(rl)//2]:.4f} max {rl[-1]:.4f}", flush=True)


if __name__ == "__main__":
    main()
