# CC independent recompute of EXE-55 stage 3 contrasts from the canonical server grade output.
# Input: grade_out_17rows_dev600_exe55_server_linux_v1.json (flags = [strict, lenient, boxed]).
# Per-item 3-seed mean, paired bootstrap B=10,000, random.Random(2026), rng.choices(range(n), k=n),
# sorted deltas, prereg indices [250, 9749] (EXE-55 line 33); [250, 9750] reported as sensitivity
# (s7_eval_score_p6_v36.py uses int(B*0.975)=9750).
import json, random, sys, hashlib
P = sys.argv[1]
raw = open(P, 'rb').read(); print('input sha256', hashlib.sha256(raw).hexdigest())
G = json.loads(raw)
ids = sorted(G['row1_pure_seed2047'], key=int)
assert len(ids) == 600 and all(set(G[k]) == set(ids) for k in G), 'id sets differ'
SEEDS = (2047, 2049, 2050)
def vec(row, m, seeds=SEEDS):
    if row == 'row1_pure':
        return [float(G['row1_pure_seed2047'][i][m]) for i in ids]
    return [sum(G[f'{row}_seed{s}'][i][m] for s in seeds) / len(seeds) for i in ids]
def boot(a, b, B=10000, seed=2026):
    n = len(a); d = [x - y for x, y in zip(a, b)]
    rng = random.Random(seed); bs = []
    for _ in range(B):
        idx = rng.choices(range(n), k=n); bs.append(sum(d[i] for i in idx) / n)
    bs.sort(); return 100 * sum(d) / n, 100 * bs[250], 100 * bs[9749], 100 * bs[9750]
C = [('T1/T3 Z matched - pure', 'row4_R_Z_matched', 'row1_pure'),
     ('T2 Z matched - Z shuffled', 'row4_R_Z_matched', 'row5_R_Z_shuffled'),
     ('T4 Z matched - E matched', 'row4_R_Z_matched', 'row2_R_E_matched'),
     ('Z matched - P_const', 'row4_R_Z_matched', 'row6_R_P_const'),
     ('E matched - E shuffled', 'row2_R_E_matched', 'row3_R_E_shuffled'),
     ('E matched - pure', 'row2_R_E_matched', 'row1_pure'),
     ('P_const - pure', 'row6_R_P_const', 'row1_pure')]
out = {}
for name, a, b in C:
    for mi, m in enumerate(('strict', 'lenient', 'boxed')):
        r = boot(vec(a, mi), vec(b, mi)); out[f'{name} | {m}'] = [round(x, 4) for x in r]
        print(f'{name:28s} {m:8s} {r[0]:+6.2f} [{r[1]:+6.2f}, {r[2]:+6.2f}]  (upper@9750 {r[3]:+6.2f})')
for row in ('row1_pure', 'row2_R_E_matched', 'row3_R_E_shuffled', 'row4_R_Z_matched', 'row5_R_Z_shuffled', 'row6_R_P_const'):
    print(row, ' '.join(f'{100*sum(vec(row,mi))/600:.2f}' for mi in range(3)))
r7 = [G['row7_R_none_seed2047'][i] == G['row1_pure_seed2047'][i] for i in ids]; print('row7 vs row1 flag-identical', sum(r7))
json.dump(out, open(sys.argv[2], 'w'), indent=1)
