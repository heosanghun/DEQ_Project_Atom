#!/usr/bin/env python3
"""CC read-only audit follow-up: explain lora_A max delta ~1.07 (impossible for lr 3e-5 x 1500 Adam steps), key aliasing,
and repeat the full per-group table for X8A47. CPU only."""
import json, os, torch
TRAIN_KEYS = ("lora_A", "lora_B", "routing_proj", "gamma_param")
ck = torch.load("/home/shoon/checkpoints/m1_final_frozen.pt", map_location="cpu", mmap=True, weights_only=False)
sd = ck.get("backbone_state_dict", ck)
base = {("routing_proj.parametrizations.weight.original" if k == "routing_proj" else k): v for k, v in sd.items()}
out = {}
for tag in ("X8A47", "X8A49"):
    st = torch.load(f"/tmp/cts_x8a/deq_{tag}.pt", map_location="cpu", weights_only=False)["state_dict"]
    rows = []
    for k, v in st.items():
        b = base[k]; d = (v.float() - b.to(torch.bfloat16).float()).abs()
        rows.append((float(d.max()), k, list(v.shape), str(b.dtype), float(b.float().abs().max()), float((d > 0).float().mean())))
    rows.sort(reverse=True)
    # alias check: identical storage/values under different names
    names = sorted(st)
    pref = {}
    for k in names:
        p = k.split(".")[0]; pref[p] = pref.get(p, 0) + 1
    out[tag] = {"top_delta": rows[:8], "bottom_nonzero_frac": sorted(rows, key=lambda r: r[5])[:3],
                "name_prefix_counts": pref, "example_keys": names[:6] + names[-4:],
                "frac_changed_by_group": {g: round(sum(r[5] * 1 for r in rows if g in r[1]) / max(1, sum(1 for r in rows if g in r[1])), 4) for g in TRAIN_KEYS}}
m = json.load(open("/tmp/cts_x8a/manifest_X8A47.json"))
tel = m["telemetry"]
out["manifest_X8A47"] = {k: m.get(k) for k in ("deq_trainable_weights", "bridge_params", "n_updates", "lr_deq", "final_loss_last200", "final_ans_ce_last200", "final_lfp_last200", "final_res_last200")}
out["manifest_X8A47"]["tel_first"] = tel[:2]; out["manifest_X8A47"]["tel_last"] = tel[-2:]
print(json.dumps(out, indent=1, default=str))
