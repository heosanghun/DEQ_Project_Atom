#!/usr/bin/env python3
"""PREREG-ENC-STAGE1 primary analysis: per candidate, (acc - train majority) and paired (candidate - zsrc) on dev,
item bootstrap B=10000 Random(2026), from info_probe_feat per-item predictions.
usage: python enc_compare.py enc_info_probe.json"""
import json, random, sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
R, PI = d["results"], d["per_item"]


def boot(v, nb=10000):
    rng = random.Random(2026); n = len(v); obs = sum(v) / n
    bs = sorted(sum(v[rng.randrange(n)] for _ in range(n)) / n for _ in range(nb))
    return round(obs, 4), round(bs[int(0.025 * nb)], 4), round(bs[int(0.975 * nb) - 1], 4)


tags = [t for t in R if t not in ("BOW", "zsrc")]
for task in d["tasks"]:
    print(f"== {task} (majority {R['zsrc'][task]['acc_train_majority']:.3f}; BOW {R['BOW'][task]['acc']:.3f}; zsrc {R['zsrc'][task]['acc']:.3f})")
    for t in ["BOW"] + tags:
        ks = sorted(set(PI[t][task]) & set(PI["zsrc"][task]), key=int)
        a = [int(PI[t][task][k][0] == PI[t][task][k][1]) for k in ks]
        b = [int(PI["zsrc"][task][k][0] == PI["zsrc"][task][k][1]) for k in ks]
        print(f"  {t:10} acc {R[t][task]['acc']:.3f} real-maj {R[t][task]['real_minus_majority']} minus_zsrc {boot([x - y for x, y in zip(a, b)])}")
