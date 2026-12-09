#!/usr/bin/env python3
"""CC D1 (read-only, CPU): routing coverage under base W_g and each X8-A trained W_g.
For train 992 (s7_train_993 minus skip) and dev 600 cached z*', compute top-3 module selection histogram,
plus the X8-A z_out (latdev) routing for dev. Also answers Codex item 5: resolved module files + SHA.
No model load, no GPU, writes only /tmp/cc_audit/d1_routing_x8b.json."""
import hashlib, importlib.util, json, os, sys, torch
sys.path.insert(0, "/home/shoon/cts_e1_s5"); sys.path.insert(0, "/home/shoon/cts_e1_s5/scripts"); sys.path.insert(0, "/tmp/cts_x_stage")
from cts.routing.sparse_moe_ref import routing_weights, sparse_module_weights, top_k_mask
from torch.nn.utils.parametrizations import spectral_norm
import torch.nn as nn

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

OUT = {"module_files": {}}
for mod in ("cts.train.lora_compat", "cts.backbone.gemma_adapter", "cts.deq.gemma_latent_forward", "cts.routing.sparse_moe_ref", "cts.model.module_partition", "g2v11_x8a_train", "g2v9_xattn", "g2v3_m3_full_train"):
    s = importlib.util.find_spec(mod)
    OUT["module_files"][mod] = {"file": s.origin if s else None, "sha256": sha(s.origin) if s and s.origin and os.path.exists(s.origin) else None}

# --- W_g reconstruction: routing_proj is a parametrized (spectral_norm) weight [19, 2560]
class RP(nn.Module):
    def __init__(self, w):
        super().__init__(); self.weight = nn.Parameter(w.clone().float())
    def forward(self): return self.weight

def build_wg(state, prefix="routing_proj"):
    orig = state[f"{prefix}.parametrizations.weight.original"].float()
    m = RP(orig); spectral_norm(m, name="weight")
    sd = {"parametrizations.weight.original": orig, "parametrizations.weight.0._u": state[f"{prefix}.parametrizations.weight.0._u"].float(), "parametrizations.weight.0._v": state[f"{prefix}.parametrizations.weight.0._v"].float()}
    m.load_state_dict(sd, strict=True); m.eval()
    with torch.no_grad(): return m.weight.detach().clone()

base_ck = torch.load("/home/shoon/checkpoints/m1_final_frozen.pt", map_location="cpu", mmap=True, weights_only=False)
bsd = base_ck.get("backbone_state_dict", base_ck)
bstate = {("routing_proj.parametrizations.weight.original" if k == "routing_proj" else k): v for k, v in bsd.items() if "routing_proj" in k}
WG = {"base": build_wg(bstate)}
for t in ("X8B47", "X8B49", "X8B50"):
    st = torch.load(f"/tmp/cts_x8b/deq_{t}.pt", map_location="cpu", weights_only=False)["state_dict"]
    WG[t] = build_wg(st)
OUT["wg_shapes"] = {k: list(v.shape) for k, v in WG.items()}
OUT["wg_delta_vs_base_fro"] = {k: float((v - WG["base"]).norm()) for k, v in WG.items()}

from g2v3_m3_eval_latents_v2 import extract_tensor
def hist(zdict, ids, wg, key="z_star"):
    cnt = torch.zeros(19, dtype=torch.long); n = 0; top1 = torch.zeros(19, dtype=torch.long)
    for q in ids:
        e = extract_tensor(zdict, q, key) if key != "z_star" else extract_tensor(zdict, q)
        if e is None: continue
        z = e.float().reshape(64, 2560)
        a = routing_weights(z, wg, 1.0); w = sparse_module_weights(a, 3)
        sel = (w.reshape(-1) > 0).nonzero().flatten(); cnt[sel] += 1; top1[int(a.reshape(-1).argmax())] += 1; n += 1
    return {"n": n, "top3_count": cnt.tolist(), "top1_count": top1.tolist(), "never_in_top3": [i for i in range(19) if cnt[i] == 0]}

tr_ids = [int(x) for x in (lambda j: j["indices"] if isinstance(j, dict) else j)(json.load(open("/home/shoon/cts_e1_s5/configs/s7_train_993.json")))]
dv_ids = [int(x) for x in (lambda j: j["indices"] if isinstance(j, dict) else j)(json.load(open("/home/shoon/cts_e1_s5/results_s7/p6_item_order.json")))]
ZTR = torch.load("/home/shoon/cts_e1_s5/results_s7/g2v2/zstar_zsrcinj_train1000.pt", map_location="cpu", mmap=True, weights_only=False)
ZDV = torch.load("/home/shoon/cts_e1_s5/results_s7/g2v2/zstar_zsrcinj_dev600.pt", map_location="cpu", mmap=True, weights_only=False)
OUT["routing"] = {}
for name, wg in WG.items():
    OUT["routing"][f"train_zstar0__{name}"] = hist(ZTR, tr_ids, wg)
    OUT["routing"][f"dev_zstar0__{name}"] = hist(ZDV, dv_ids, wg)
for t in ("X8B47", "X8B49", "X8B50"):
    LD = torch.load(f"/tmp/cts_x8b/latdev_{t}.pt", map_location="cpu", mmap=True, weights_only=False)
    OUT["routing"][f"dev_zout_{t}__{t}"] = hist(LD, dv_ids, WG[t])
    del LD
json.dump(OUT, open("/tmp/cc_audit/d1_routing_x8b.json", "w"), indent=1)
print(json.dumps(OUT, indent=1))
