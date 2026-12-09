#!/usr/bin/env python3
"""enc_compare_r2.py - PREREG-ENC-STAGE1 primary analysis, revision 2 (CC 2026-10-27; r1 enc_compare.py).
Changes (Codex ENC-PREFLIGHT item 2): before any statistic, verify that exactly 8 candidates + BOW + zsrc are present, and that for
every task the set of eligible dev ids AND the gold label of every id are identical across all 10 feature sets (fail otherwise).
Statistics use unrounded values; the pass rule is applied to unrounded CI bounds; full-precision results are written to JSON.
Rule (prereg, fixed before results): primary tasks answer_type, answer_logmag. A candidate passes if for at least one primary task
(acc - train-majority) CI lower > 0 AND (candidate - zsrc, paired per item) CI lower > 0. Among passing candidates the one with the
largest mean (acc - majority) over the two primary tasks is selected for stage 2. Item bootstrap B=10000, random.Random(2026),
same resampling procedure as info_probe_feat.boot_diff but without rounding. answer_parity reported only.
usage: python enc_compare_r2.py enc_info_probe.json out.json"""
import json, random, sys

EXPECTED = ['last64@10', 'last64@21', 'last64@31', 'last64@42', 'all@10', 'all@21', 'all@31', 'all@42']
PRIMARY = ['answer_type', 'answer_logmag']


def boot(d, nb=10000):
    rng = random.Random(2026); n = len(d); obs = sum(d) / n
    bs = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(nb))
    return [obs, bs[int(0.025 * nb)], bs[int(0.975 * nb) - 1]]


def main():
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src, encoding='utf-8'))
    R, PI = d['results'], d['per_item']
    tags = set(R)
    missing = (set(EXPECTED) | {'BOW', 'zsrc'}) - tags
    extra = tags - set(EXPECTED) - {'BOW', 'zsrc'}
    if missing or extra:
        raise SystemExit(f'[FATAL] feature sets mismatch: missing {sorted(missing)} extra {sorted(extra)}')
    res = {'source': src, 'rule': __doc__, 'tasks': {}, 'pass': {}, 'selected': None}
    for task in d['tasks']:
        ref = PI['zsrc'][task]
        ref_ids, ref_gold = set(ref), {k: v[1] for k, v in ref.items()}
        for t in tags:
            if set(PI[t][task]) != ref_ids:
                raise SystemExit(f'[FATAL] {task}: eligible id set of {t} differs from zsrc')
            bad = [k for k, v in PI[t][task].items() if v[1] != ref_gold[k]]
            if bad:
                raise SystemExit(f'[FATAL] {task}: gold labels of {t} differ on {len(bad)} items')
        ks = sorted(ref_ids, key=int)
        maj = R['zsrc'][task]['acc_train_majority']
        corr = {t: [int(PI[t][task][k][0] == PI[t][task][k][1]) for k in ks] for t in tags}
        res['tasks'][task] = {'n_dev': len(ks), 'acc_train_majority': maj, 'by_set': {}}
        for t in ['BOW', 'zsrc'] + EXPECTED:
            a = corr[t]
            rmm = R[t][task]['real_minus_majority']  # rounded in source; recompute unrounded below
            res['tasks'][task]['by_set'][t] = {'acc': sum(a) / len(a), 'real_minus_majority_rounded_src': rmm}
        # unrounded (acc - majority): need per-item majority correctness; majority class = argmax of train counts, same for all sets
        # recover it as the class whose dev frequency equals acc_train_majority (unique by construction is not guaranteed -> check)
        freq = {}
        for k in ks:
            freq[ref_gold[k]] = freq.get(ref_gold[k], 0) + 1
        cands_maj = [c for c, f in freq.items() if abs(f / len(ks) - maj) < 1e-12]
        if len(cands_maj) != 1:
            raise SystemExit(f'[FATAL] {task}: cannot identify majority class uniquely ({cands_maj})')
        mc = cands_maj[0]; cmaj = [int(ref_gold[k] == mc) for k in ks]
        res['tasks'][task]['majority_class'] = mc
        for t in ['BOW', 'zsrc'] + EXPECTED:
            a = corr[t]
            res['tasks'][task]['by_set'][t]['acc_minus_majority'] = boot([x - y for x, y in zip(a, cmaj)])
            if t != 'zsrc':
                res['tasks'][task]['by_set'][t]['minus_zsrc'] = boot([x - y for x, y in zip(a, corr['zsrc'])])
    for t in EXPECTED:
        ok = [task for task in PRIMARY
              if res['tasks'][task]['by_set'][t]['acc_minus_majority'][1] > 0 and res['tasks'][task]['by_set'][t]['minus_zsrc'][1] > 0]
        res['pass'][t] = {'pass': bool(ok), 'tasks_passed': ok,
                          'mean_primary_acc_minus_majority': sum(res['tasks'][task]['by_set'][t]['acc_minus_majority'][0] for task in PRIMARY) / len(PRIMARY)}
    passing = [t for t in EXPECTED if res['pass'][t]['pass']]
    if passing:
        res['selected'] = max(passing, key=lambda t: res['pass'][t]['mean_primary_acc_minus_majority'])
    with open(out, 'x', encoding='utf-8') as f:
        json.dump(res, f, indent=1)
    for task in d['tasks']:
        T = res['tasks'][task]
        print(f"== {task}  n_dev {T['n_dev']}  majority {T['majority_class']} {T['acc_train_majority']:.4f}")
        for t in ['BOW', 'zsrc'] + EXPECTED:
            b = T['by_set'][t]
            s = f"  {t:10} acc {b['acc']:.4f}  acc-maj {b['acc_minus_majority'][0]:+.4f} [{b['acc_minus_majority'][1]:+.4f}, {b['acc_minus_majority'][2]:+.4f}]"
            if 'minus_zsrc' in b:
                s += f"  -zsrc {b['minus_zsrc'][0]:+.4f} [{b['minus_zsrc'][1]:+.4f}, {b['minus_zsrc'][2]:+.4f}]"
            print(s)
    print('== PASS (prereg rule):', {t: res['pass'][t]['tasks_passed'] for t in EXPECTED})
    print('== SELECTED for stage 2:', res['selected'])


if __name__ == '__main__':
    main()
