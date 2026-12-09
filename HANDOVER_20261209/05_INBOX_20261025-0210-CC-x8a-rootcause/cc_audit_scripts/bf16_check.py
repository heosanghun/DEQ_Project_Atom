#!/usr/bin/env python3
"""CC read-only audit (2026-10-25): did X8-A DEQ params actually update under BF16 storage + AdamW lr_deq=3e-5?
Compares saved deq_X8A*.pt (trainable LoRA/routing/gamma) against m1_final_frozen.pt cast to BF16 exactly as the
trainer did (load -> bb.to(bfloat16)). CPU only, no model build, no writes outside /tmp/cc_audit."""
import glob, hashlib, json, os, sys, torch

TRAIN_KEYS = ("lora_A", "lora_B", "routing_proj", "gamma_param")
OUT = {}

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

stage = "/tmp/cts_x_stage/g2v11_x8a_train.py"
OUT["trainer_sha256"] = sha(stage) if os.path.exists(stage) else None
base_p = "/home/shoon/checkpoints/m1_final_frozen.pt"
OUT["base_sha256"] = sha(base_p)
ck = torch.load(base_p, map_location="cpu", mmap=True, weights_only=False)
sd = ck.get("backbone_state_dict", ck)
base = {}
for k, v in sd.items():
    k2 = "routing_proj.parametrizations.weight.original" if k == "routing_proj" else k
    if any(t in k2 for t in TRAIN_KEYS) and torch.is_tensor(v):
        base[k2] = v
OUT["base_trainable_tensors"] = len(base)
OUT["base_dtypes"] = sorted({str(v.dtype) for v in base.values()})

for p in sorted(glob.glob("/tmp/cts_x8a/deq_X8A*.pt")):
    st = torch.load(p, map_location="cpu", weights_only=False)["state_dict"]
    tag = os.path.basename(p)
    rows, tot_n, tot_same, tot_same_f32 = {}, 0, 0, 0
    groups = {}
    missing = []
    for k, v in st.items():
        if k not in base:
            missing.append(k); continue
        b32 = base[k].float(); b16 = base[k].to(torch.bfloat16)
        n = v.numel(); same = int((v.to(torch.bfloat16) == b16).sum())
        d = (v.float() - b16.float()).abs()
        g = next(t for t in TRAIN_KEYS if t in k)
        G = groups.setdefault(g, {"tensors": 0, "n": 0, "same_vs_bf16_base": 0, "max_abs_delta": 0.0, "sum_abs_delta": 0.0, "dtype": set()})
        G["tensors"] += 1; G["n"] += n; G["same_vs_bf16_base"] += same
        G["max_abs_delta"] = max(G["max_abs_delta"], float(d.max())); G["sum_abs_delta"] += float(d.sum()); G["dtype"].add(str(v.dtype))
        tot_n += n; tot_same += same
    for g in groups.values():
        g["frac_unchanged"] = round(g["same_vs_bf16_base"] / max(1, g["n"]), 6)
        g["mean_abs_delta"] = g["sum_abs_delta"] / max(1, g["n"]); g["dtype"] = sorted(g["dtype"])
    gam = {k: [float(x) for x in v.float().flatten()[:8]] for k, v in st.items() if "gamma_param" in k}
    gam_base = {k: [float(x) for x in base[k].float().flatten()[:8]] for k in gam if k in base}
    OUT[tag] = {"sha256": sha(p), "tensors": len(st), "n": tot_n, "frac_unchanged_total": round(tot_same / max(1, tot_n), 6),
                "groups": groups, "keys_not_in_base": missing[:10], "n_keys_not_in_base": len(missing),
                "gamma_saved": gam, "gamma_base": gam_base}

print(json.dumps(OUT, indent=1, default=str))
