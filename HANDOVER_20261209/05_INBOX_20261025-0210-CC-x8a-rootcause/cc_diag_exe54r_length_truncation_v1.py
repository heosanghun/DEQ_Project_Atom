# CC exploratory diagnostic (not part of the EXE-54R contract): length / truncation profile per row
# Inputs: canonical server grade_out + 10 generation jsonl files. CPU only.
import json, glob, os, sys, hashlib, statistics as st
B = 'D:/AI/CTS_file/INBOX'
G = f'{B}/20261109-AG-exe54r-STATUS-14-STAGE-C-FINAL-CANONICAL-GRADING/grade_out_10rows_f1200_exe54r_server_linux_v1.json'
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
grade = json.load(open(G))
files = sorted(glob.glob(f'{B}/*exe54r*/gen_row*_f1200_exe54r_r*.jsonl'))
print('grade', sha(G)[:16])
gens = {}
for f in files:
    rows = [json.loads(l) for l in open(f, encoding='utf-8')]
    key = f"{rows[0]['row']}_seed{rows[0]['seed']}"
    gens[key] = {str(r['id']): r for r in rows}
    print(os.path.basename(f), sha(f)[:16], key, len(rows))
CAP = 512
def prof(key):
    g = gens[key]; d = grade[key]
    n = len(g); toks = [r['tokens'] for r in g.values()]
    trunc = {i for i, r in g.items() if r['tokens'] >= CAP}
    boxed = {i for i, r in g.items() if '\\boxed' in r['generation']}
    stops = {}
    for r in g.values(): stops[r['stop_id']] = stops.get(r['stop_id'], 0) + 1
    acc = 100 * sum(d[i][1] for i in g) / n
    nt = [i for i in g if i not in trunc]
    acc_nt = 100 * sum(d[i][1] for i in nt) / max(1, len(nt))
    acc_t = 100 * sum(d[i][1] for i in trunc) / max(1, len(trunc))
    return dict(row=key, mean_tok=round(st.mean(toks), 1), med_tok=st.median(toks), trunc=len(trunc), boxed=len(boxed),
                stops=stops, len_acc=round(acc, 2), n_nontrunc=len(nt), acc_nontrunc=round(acc_nt, 2), acc_trunc=round(acc_t, 2))
order = [k for k in grade if k in gens]
print('\n| row | mean tok | median | hit 512 | has boxed | stop_id | lenient | n non-trunc | acc non-trunc | acc trunc |')
P = {}
for k in order:
    p = prof(k); P[k] = p
    print(f"| {k} | {p['mean_tok']} | {p['med_tok']} | {p['trunc']} | {p['boxed']} | {p['stops']} | {p['len_acc']} | {p['n_nontrunc']} | {p['acc_nontrunc']} | {p['acc_trunc']} |")
# pure vs Z_matched seed-wise transition table
pure = 'row1_pure_seed2047'
print('\n| comparison | pure ok, R wrong | R ok, pure wrong | of pure-ok-R-wrong: R truncated | R non-truncated, pure non-truncated |')
for k in order:
    if k == pure: continue
    a = [i for i in gens[k] if grade[pure][i][1] and not grade[k][i][1]]
    b = [i for i in gens[k] if grade[k][i][1] and not grade[pure][i][1]]
    rt = sum(1 for i in a if gens[k][i]['tokens'] >= CAP)
    both_nt = sum(1 for i in a if gens[k][i]['tokens'] < CAP and gens[pure][i]['tokens'] < CAP)
    print(f'| {k} vs pure | {len(a)} | {len(b)} | {rt} | {both_nt} |')
