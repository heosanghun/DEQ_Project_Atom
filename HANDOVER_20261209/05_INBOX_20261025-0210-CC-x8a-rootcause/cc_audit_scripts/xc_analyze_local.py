#!/usr/bin/env python3
"""CC local analysis for XC (same procedure as x8a/x8b/x8d: item-level bootstrap B=10000, random.Random(2026), 3 seeds pooled per item).
usage: python xc_analyze_local.py xc_items.json x7_items.json [--matched-only]
Prints counts, PREREG primary (XC matched-shuffled), XC-X7A (matched, same seed), XC-C_fmt, shuf_XC-C_fmt, DiD (XC M-S)-(X7A M-S)."""
import json, random, statistics as st, sys
IDX = {"strict": 0, "lenient": 1, "boxed": 2}
XC = json.load(open(sys.argv[1], encoding="utf-8")); X7 = json.load(open(sys.argv[2], encoding="utf-8"))
matched_only = "--matched-only" in sys.argv
ids = list(XC["C_fmt"]); m = len(ids); S = ["47", "49", "50"]
assert all(XC["C_fmt"][i] == X7["C_fmt"][i] for i in ids), "C_fmt flags differ between files"
D = dict(XC); D.update({k: v for k, v in X7.items() if k.startswith(("X7A", "shuf_X7A"))})
assert all(set(D[c]) == set(ids) for c in D), "id sets differ"


def acc(c, k): return sum(D[c][i][IDX[k]] for i in ids)


def boot(terms, k, nb=10000, seed=2026):
    """terms: list of (sign, cond_a, cond_b) per seed group; per item value = mean over seeds of sum(sign*(a-b))."""
    idx = IDX[k]; rng = random.Random(seed)
    vals = [st.mean(sum(sg * (D[a][i][idx] - D[b][i][idx]) for sg, a, b in grp) for grp in terms) for i in ids]
    obs = sum(vals) / m * 100; bs = []
    for _ in range(nb):
        bs.append(sum(vals[rng.randrange(m)] for _ in range(m)) / m * 100)
    bs.sort(); return round(obs, 4), round(bs[int(0.025 * nb)], 4), round(bs[int(0.975 * nb) - 1], 4)


def per_seed(terms, k): return [round(sum(sg * (acc(a, k) - acc(b, k)) for sg, a, b in grp) / 6, 2) for grp in terms]


print("counts:", {c: [acc(c, k) for k in ("strict", "lenient", "boxed")] for c in sorted(D)})
C = [("XC - C_fmt", [[(1, f"XC{s}", "C_fmt")] for s in S]),
     ("XC - X7A (matched)", [[(1, f"XC{s}", f"X7A{s}")] for s in S])]
if not matched_only:
    C = [("XC M-S (PRIMARY)", [[(1, f"XC{s}", f"shuf_XC{s}")] for s in S])] + C + [
        ("shuf_XC - C_fmt", [[(1, f"shuf_XC{s}", "C_fmt")] for s in S]),
        ("shuf_XC - shuf_X7A", [[(1, f"shuf_XC{s}", f"shuf_X7A{s}")] for s in S]),
        ("X7A M-S (baseline)", [[(1, f"X7A{s}", f"shuf_X7A{s}")] for s in S]),
        ("DiD (XC M-S)-(X7A M-S)", [[(1, f"XC{s}", f"shuf_XC{s}"), (-1, f"X7A{s}", f"shuf_X7A{s}")] for s in S])]
for k in ("lenient", "strict", "boxed"):
    for name, terms in C:
        print(f"[{k}] {name:24} pooled {boot(terms, k)} per-seed {per_seed(terms, k)}")
w = l = 0
for s in S:
    for i in ids:
        a = D[f"XC{s}"][i][1]; c = D["C_fmt"][i][1]; w += (a > c); l += (a < c)
print("lenient paired XC vs C_fmt: XC wins", w, "C wins", l, "of", 3 * m)
