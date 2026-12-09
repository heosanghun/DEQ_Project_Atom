import json, random, sys, hashlib
g, fids = sys.argv[1], sys.argv[2]
print('grade sha', hashlib.sha256(open(g,'rb').read()).hexdigest())
print('F sha', hashlib.sha256(open(fids,'rb').read()).hexdigest())
d = json.load(open(g)); F = json.load(open(fids))
if isinstance(F, dict): F = F.get('ids') or F.get('F_ids') or list(F.values())[0]
F = [str(x) for x in F]
for k,v in d.items(): assert set(v)==set(F), k
print('rows', len(d), 'n', len(F), 'idsets equal F')
S=[2047,2049,2050]
def m(row, it, j): return sum(d[f'{row}_seed{s}'][it][j] for s in S)/3
def ci(diffs, seed=2026, B=10000):
    n=len(diffs); r=random.Random(seed)
    bs=sorted(sum(diffs[r.randrange(n)] for _ in range(n))/n for _ in range(B))
    return round(100*sum(diffs)/n,2), round(100*bs[250],2), round(100*bs[9749],2)
for order_name, order in [('F order', F), ('sorted int', sorted(F, key=int))]:
    for j,name in [(1,'lenient'),(0,'strict')]:
        h1=[m('row4_R_Z_matched',i,j)-m('row5_R_Z_shuffled',i,j) for i in order]
        h2=[m('row6_R_P_const',i,j)-d['row1_pure_seed2047'][i][j] for i in order]
        print(order_name, name, 'H1', ci(h1), 'H2', ci(h2))
