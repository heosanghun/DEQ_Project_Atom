#!/usr/bin/env python3
"""c21_compare.py - PREREG-ENC-STAGE2-1-20261027 analysis (CC 2026-10-27). Input: info_probe_feat JSON with sets BOW, zsrc,
enc31 (layer-31 encoding, 64x2560 scaled), zstar31 (canonical DEQ fixed point from enc31), zstar_canon (existing z*' from z_src),
and the merged zstar31 file for convergence stats.
Checks (fail otherwise): exactly these 5 sets; per task identical eligible dev ids and gold labels across sets.
PRIMARY (prereg): for answer_type and answer_logmag, paired (zstar31 - enc31) on dev, item bootstrap B=10000 Random(2026), unrounded.
  "DEQ adds answer hint"  : at least one primary task has CI lower > 0
  "DEQ loses answer hint" : no task passes and both primary tasks have CI upper < 0
  otherwise               : "DEQ iteration does not add the answer hint (not distinguishable)"
PRECONDITION: dev convergence r_1000 < 1e-2 for >= 90% of dev items (G1 threshold); if not met the verdict is reported as "on hold".
SECONDARY (report): enc31 - zsrc (replicates ENC stage 1 in the 64-slot scaled form), zstar31 - zsrc, zstar_canon - zsrc, all tasks.
usage: python c21_compare.py probe.json zstar31.pt dev_order.json out.json"""
import json, random, sys
import torch

SETS = ['BOW', 'zsrc', 'enc31', 'zstar31', 'zstar_canon']
PRIMARY = ['answer_type', 'answer_logmag']
PAIRS = [('zstar31', 'enc31'), ('enc31', 'zsrc'), ('zstar31', 'zsrc'), ('zstar_canon', 'zsrc')]


def boot(d, nb=10000):
    rng = random.Random(2026); n = len(d); obs = sum(d) / n
    bs = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(nb))
    return [obs, bs[int(0.025 * nb)], bs[int(0.975 * nb) - 1]]


def main():
    src, zfile, dev_order, out = sys.argv[1:5]
    d = json.load(open(src, encoding='utf-8')); R, PI = d['results'], d['per_item']
    if set(R) != set(SETS):
        raise SystemExit(f'[FATAL] sets {sorted(R)} != {SETS}')
    z = torch.load(zfile, map_location='cpu', weights_only=False)
    j = json.load(open(dev_order)); dev_ids = [int(x) for x in (j['indices'] if isinstance(j, dict) else j)]
    r_dev = [z[f'q{q:04d}']['r_1000'] for q in dev_ids]
    conv = sum(x < 1e-2 for x in r_dev) / len(r_dev)
    r_all = [v['r_1000'] for v in z.values()]
    res = {'source': src, 'rule': __doc__, 'convergence': {'dev_frac_r1000_lt_1e-2': conv, 'dev_median_r1000': sorted(r_dev)[len(r_dev) // 2],
           'all_frac_r1000_lt_1e-2': sum(x < 1e-2 for x in r_all) / len(r_all), 'n_dev': len(r_dev), 'n_all': len(r_all),
           'dev_any_nonfinite': any(x != x for x in r_dev)}, 'tasks': {}}
    for task in d['tasks']:
        ref = PI['zsrc'][task]; ids = set(ref); gold = {k: v[1] for k, v in ref.items()}
        for t in SETS:
            if set(PI[t][task]) != ids or any(PI[t][task][k][1] != gold[k] for k in ids):
                raise SystemExit(f'[FATAL] {task}: ids/labels of {t} differ')
        ks = sorted(ids, key=int)
        c = {t: [int(PI[t][task][k][0] == PI[t][task][k][1]) for k in ks] for t in SETS}
        maj = R['zsrc'][task]['acc_train_majority']
        freq = {}
        for k in ks:
            freq[gold[k]] = freq.get(gold[k], 0) + 1
        mc = [g for g, f in freq.items() if abs(f / len(ks) - maj) < 1e-12]
        if len(mc) != 1:
            raise SystemExit(f'[FATAL] {task}: majority class not unique {mc}')
        cm = [int(gold[k] == mc[0]) for k in ks]
        T = {'n_dev': len(ks), 'majority': [mc[0], maj], 'acc': {t: sum(c[t]) / len(ks) for t in SETS},
             'acc_minus_majority': {t: boot([x - y for x, y in zip(c[t], cm)]) for t in SETS},
             'pairs': {f'{a}-{b}': boot([x - y for x, y in zip(c[a], c[b])]) for a, b in PAIRS}}
        res['tasks'][task] = T
    prim = {t: res['tasks'][t]['pairs']['zstar31-enc31'] for t in PRIMARY}
    if any(v[1] > 0 for v in prim.values()):
        verdict = 'DEQ adds answer hint'
    elif all(v[2] < 0 for v in prim.values()):
        verdict = 'DEQ loses answer hint'
    else:
        verdict = 'DEQ iteration does not add the answer hint (not distinguishable)'
    if conv < 0.90 or res['convergence']['dev_any_nonfinite']:
        verdict = 'ON HOLD (convergence precondition not met): ' + verdict
    res['verdict'] = verdict
    with open(out, 'x', encoding='utf-8') as f:
        json.dump(res, f, indent=1)
    print('== convergence', res['convergence'])
    for task, T in res['tasks'].items():
        print(f"== {task} n {T['n_dev']} majority {T['majority'][0]} {T['majority'][1]:.4f}")
        for t in SETS:
            a = T['acc_minus_majority'][t]
            print(f"  {t:12} acc {T['acc'][t]:.4f}  acc-maj {a[0]:+.4f} [{a[1]:+.4f}, {a[2]:+.4f}]")
        for k, v in T['pairs'].items():
            print(f"  {k:20} {v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}]")
    print('== VERDICT:', verdict)


if __name__ == '__main__':
    main()
