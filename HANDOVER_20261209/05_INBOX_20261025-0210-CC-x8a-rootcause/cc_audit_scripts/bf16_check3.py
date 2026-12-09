#!/usr/bin/env python3
"""CC read-only audit 3: separate BF16-rounding stall from zero-gradient stall in X8-A DEQ weights.
Prediction under BF16 storage + AdamW (|step| ~ lr = 3e-5): an element can only change if half its BF16 ulp < ~3e-5,
i.e. |x| < 2^-7 = 0.0078125. Excludes spectral-norm power-iteration buffers (_u/_v). CPU only."""
import json, torch
TRAIN_KEYS = ("lora_A", "lora_B", "routing_proj", "gamma_param")
ck = torch.load("/home/shoon/checkpoints/m1_final_frozen.pt", map_location="cpu", mmap=True, weights_only=False)
sd = ck.get("backbone_state_dict", ck)
base = {("routing_proj.parametrizations.weight.original" if k == "routing_proj" else k): v for k, v in sd.items()}
TH = 2.0 ** -7
out = {"threshold_abs": TH}
for tag in ("X8A47", "X8A49", "X8A50"):
    st = torch.load(f"/tmp/cts_x8a/deq_{tag}.pt", map_location="cpu", weights_only=False)["state_dict"]
    acc = {}
    full_unchanged, partial, full_changed = [], 0, 0
    for k, v in st.items():
        if k.endswith("._u") or k.endswith("._v"):
            continue
        g = next(t for t in TRAIN_KEYS if t in k)
        b16 = base[k].to(torch.bfloat16)
        ch = (v.to(torch.bfloat16) != b16)
        big = b16.float().abs() >= TH
        A = acc.setdefault(g, {"n": 0, "changed": 0, "n_big": 0, "changed_big": 0, "n_small": 0, "changed_small": 0, "max_delta": 0.0})
        A["n"] += v.numel(); A["changed"] += int(ch.sum())
        A["n_big"] += int(big.sum()); A["changed_big"] += int((ch & big).sum())
        A["n_small"] += int((~big).sum()); A["changed_small"] += int((ch & ~big).sum())
        A["max_delta"] = max(A["max_delta"], float((v.float() - b16.float()).abs().max()))
        fr = float(ch.float().mean())
        if fr == 0.0: full_unchanged.append(k)
        elif fr == 1.0: full_changed += 1
        else: partial += 1
    for A in acc.values():
        A["frac_changed"] = round(A["changed"] / max(1, A["n"]), 6)
        A["frac_changed_big(|x|>=2^-7)"] = round(A["changed_big"] / max(1, A["n_big"]), 6)
        A["frac_changed_small(|x|<2^-7)"] = round(A["changed_small"] / max(1, A["n_small"]), 6)
    layers_unch = sorted({k.split(".layers.")[1].split(".")[0] for k in full_unchanged if ".layers." in k}, key=int)
    out[tag] = {"weights_only_groups": acc, "tensors_fully_unchanged": len(full_unchanged), "tensors_partially_changed": partial,
                "tensors_fully_changed": full_changed, "layers_with_fully_unchanged_tensors": layers_unch,
                "fully_unchanged_examples": full_unchanged[:6]}
print(json.dumps(out, indent=1))
