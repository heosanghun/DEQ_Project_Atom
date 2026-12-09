"""EXE-58 M3a-lite direct contrasts (DECISION section 5): L1 - L0 and L1 - L2 on the same 600 dev items, paired bootstrap
B = 10,000, Random(2026) restarted per contrast (same draws as all D1/M1/Q contrasts), [250, 9749]. Report only (no gate).
Usage: python cc_m3alite_compare.py <q_out_dir>
r2 (Codex 26198e4, before any run): per-item arrays are taken only through each condition's Q JSON; the JSON condition, the
array SHA recorded in the JSON, and the dev id order hash must all agree, and the three latents SHAs must differ."""
import hashlib, json, random, sys
from pathlib import Path
import numpy as np

QOUT = Path(sys.argv[1])
J, P = {}, {}
for c in ("L0", "L1", "L2"):
    j = json.load(open(QOUT / f"cc_m3alite_q_{c}.json", encoding="utf-8"))
    assert j["condition"] == c, f"{c}: JSON condition {j['condition']}"
    f = QOUT / f"cc_m3alite_q_{c}.per_item.npy"
    assert hashlib.sha256(f.read_bytes()).hexdigest() == j["per_item_npy_sha256"], f"{c}: per-item array SHA mismatch"
    J[c] = j; P[c] = np.load(f)
assert len({J[c]["dev_order_sha256"] for c in J}) == 1, "dev id order differs between conditions"
assert len({J[c]["latents_sha256"] for c in J}) == 3, "two conditions share the same latents file"


def boot(a, b, B=10000):
    n = len(a); d = a - b; rng = random.Random(2026); bs = []
    for _ in range(B):
        idx = rng.choices(range(n), k=n); bs.append(d[idx].mean())
    bs.sort(); return float(d.mean()), float(bs[250]), float(bs[9749])


res = {nm: [round(x, 6) for x in boot(P[a], P[b])] for nm, a, b in (("L1 - L0", "L1", "L0"), ("L1 - L2", "L1", "L2"))}
res["counts"] = {c: int(v.sum()) for c, v in P.items()}
res["dev_order_sha256"] = J["L1"]["dev_order_sha256"]
res["latents_sha256"] = {c: J[c]["latents_sha256"] for c in J}
print(res)
json.dump(res, open(QOUT / "cc_m3alite_contrasts.json", "w"), indent=1)
