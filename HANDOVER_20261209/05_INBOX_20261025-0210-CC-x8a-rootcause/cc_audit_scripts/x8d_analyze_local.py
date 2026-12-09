#!/usr/bin/env python3
"""CC local analysis for X8-D (same procedure as x8a/x8b: item-level bootstrap B=10000, random.Random(2026)).
usage: python x8d_analyze_local.py x8d_items.json x7_items.json x8a_items.json x8b_items.json [x8d0_items.json]
No torch. Pooled 3-seed contrasts with 95% CI, per-seed deltas, paired win/loss, seed agreement."""
import json, random, statistics as st, sys, itertools
IDX = {"strict": 0, "lenient": 1, "boxed": 2}
Dd = json.load(open(sys.argv[1], encoding="utf-8")); X7 = json.load(open(sys.argv[2], encoding="utf-8"))
A8 = json.load(open(sys.argv[3], encoding="utf-8")); B8 = json.load(open(sys.argv[4], encoding="utf-8"))
D0 = json.load(open(sys.argv[5], encoding="utf-8")) if len(sys.argv) > 5 else None
ids = list(Dd["C_fmt"]); m = len(ids); S = ["47", "49", "50"]
D = dict(Dd); D.update({k: v for k, v in X7.items() if k.startswith(("X7E", "shuf_X7E", "X5O", "shuf_X5O"))})
D.update({k: v for k, v in A8.items() if k != "C_fmt"}); D.update({k: v for k, v in B8.items() if k != "C_fmt"})
if D0: D.update({k: v for k, v in D0.items() if k != "C_fmt"})
assert all(set(D[c]) == set(ids) for c in D), "id sets differ"
def acc(c, k): return sum(D[c][i][IDX[k]] for i in ids)
def boot(pairs, k, nb=10000, seed=2026):
    idx = IDX[k]; rng = random.Random(seed)
    X = [[D[a][i][idx] for i in ids] for a, _ in pairs]; Y = [[D[b][i][idx] for i in ids] for _, b in pairs]
    obs = st.mean((sum(x) - sum(y)) / m for x, y in zip(X, Y)) * 100; bs = []
    for _ in range(nb):
        ix = [rng.randrange(m) for _ in range(m)]; bs.append(st.mean(sum(x[i] - y[i] for i in ix) / m for x, y in zip(X, Y)) * 100)
    bs.sort(); return round(obs, 4), round(bs[int(0.025 * nb)], 4), round(bs[int(0.975 * nb) - 1], 4)
def ps(pairs, k): return [round((acc(a, k) - acc(b, k)) / 6, 2) for a, b in pairs]
print("counts:", {c: [acc(c, k) for k in ("strict", "lenient", "boxed")] for c in sorted(D)})
C = [("X8D-shuf", [(f"X8D{s}", f"shuf_X8D{s}") for s in S]), ("X8D-C_fmt", [(f"X8D{s}", "C_fmt") for s in S]),
     ("shufX8D-C", [(f"shuf_X8D{s}", "C_fmt") for s in S]), ("X8D-X7E", [(f"X8D{s}", f"X7E{s}") for s in S]),
     ("X8D-X8A", [(f"X8D{s}", f"X8A{s}") for s in S]), ("X8D-X8B", [(f"X8D{s}", f"X8B{s}") for s in S])]
if "X5O47" in D: C.append(("X8D-X5O", [(f"X8D{s}", f"X5O{s}" if f"X5O{s}" in D else "X5O47") for s in S]))
if D0 and "X8D0" in D: C += [("X8D-X8D0", [(f"X8D{s}", "X8D0") for s in S]), ("X8D0-C_fmt", [("X8D0", "C_fmt")])]
if D0 and "shuf_X8D0" in D: C.append(("X8D0-shuf0", [("X8D0", "shuf_X8D0")]))
for k in ("lenient", "strict", "boxed"):
    for name, pairs in C: print(f"[{k}] {name:10} pooled {boot(pairs, k)} per-seed {ps(pairs, k)}")
w = l = 0
for s in S:
    for i in ids:
        a = D[f"X8D{s}"][i][1]; c = D["C_fmt"][i][1]; w += (a > c); l += (a < c)
print("lenient paired X8D vs C_fmt: X8D wins", w, "C wins", l, "of", 3 * m)
for a, b in itertools.combinations(S, 2): print(f"X8D{a} vs X8D{b} lenient same {sum(D[f'X8D{a}'][i][1] == D[f'X8D{b}'][i][1] for i in ids)}/{m}")
