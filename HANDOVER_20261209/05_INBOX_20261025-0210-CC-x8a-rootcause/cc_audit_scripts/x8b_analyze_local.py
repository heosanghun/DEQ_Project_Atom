#!/usr/bin/env python3
"""CC local analysis for X8-B (same procedure as x8a_analyze.py: item-level cluster bootstrap, B=10000, random.Random(2026)).
usage: python x8b_analyze_local.py x8b_items.json x7_items.json [x8a_items.json]
No torch. Prints pooled 3-seed contrasts with 95% CI, per-seed deltas, and paired win/loss vs C_fmt."""
import json, random, statistics as st, sys
IDX = {"strict": 0, "lenient": 1, "boxed": 2}
B = json.load(open(sys.argv[1], encoding="utf-8")); X7 = json.load(open(sys.argv[2], encoding="utf-8"))
A8 = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 else None
ids = list(B["C_fmt"]); m = len(ids); S = ["47", "49", "50"]
D = dict(B); D.update({k: v for k, v in X7.items() if k.startswith("X7E") or k.startswith("shuf_X7E")})
if A8: D.update({k: v for k, v in A8.items() if k != "C_fmt"})
assert all(set(D[c]) == set(ids) for c in D), "id sets differ"
def acc(c, k): return sum(D[c][i][IDX[k]] for i in ids)
def boot(pairs, k, nb=10000, seed=2026):
    idx = IDX[k]; rng = random.Random(seed)
    X = [[D[a][i][idx] for i in ids] for a, _ in pairs]; Y = [[D[b][i][idx] for i in ids] for _, b in pairs]
    obs = st.mean((sum(x) - sum(y)) / m for x, y in zip(X, Y)) * 100; bs = []
    for _ in range(nb):
        ix = [rng.randrange(m) for _ in range(m)]; bs.append(st.mean(sum(x[i] - y[i] for i in ix) / m for x, y in zip(X, Y)) * 100)
    bs.sort(); return round(obs, 4), round(bs[int(0.025 * nb)], 4), round(bs[int(0.975 * nb) - 1], 4)
print("counts:", {c: [acc(c, k) for k in ("strict", "lenient", "boxed")] for c in sorted(D)})
for k in ("lenient", "strict", "boxed"):
    print(f"[{k}] X8B-shuf   pooled {boot([(f'X8B{s}', f'shuf_X8B{s}') for s in S], k)} per-seed {[round((acc(f'X8B{s}', k) - acc(f'shuf_X8B{s}', k)) / 6, 2) for s in S]}")
    print(f"[{k}] X8B-X7E    pooled {boot([(f'X8B{s}', f'X7E{s}') for s in S], k)} per-seed {[round((acc(f'X8B{s}', k) - acc(f'X7E{s}', k)) / 6, 2) for s in S]}")
    print(f"[{k}] X8B-C_fmt  pooled {boot([(f'X8B{s}', 'C_fmt') for s in S], k)} | shuf-C {boot([(f'shuf_X8B{s}', 'C_fmt') for s in S], k)}")
    if A8: print(f"[{k}] X8B-X8A    pooled {boot([(f'X8B{s}', f'X8A{s}') for s in S], k)} per-seed {[round((acc(f'X8B{s}', k) - acc(f'X8A{s}', k)) / 6, 2) for s in S]}")
w = l = 0
for s in S:
    for i in ids:
        a = D[f"X8B{s}"][i][1]; c = D["C_fmt"][i][1]; w += (a > c); l += (a < c)
print("lenient paired X8B vs C_fmt: X8B wins", w, "C wins", l, "of", 3 * m)
