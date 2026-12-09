#!/usr/bin/env python3
"""PREREG-X8E primary analysis from info_probe_feat per-item dev predictions.
Per item: mean over seeds of correctness (X8E47/49/50, X8D47/49/50); majority = train-majority class of each run's fit
(identical across runs because labels/cuts come from the same train items). Paired item bootstrap B=10000, Random(2026).
usage: python x8e_pooled.py x8e_info_probe.json"""
import json, random, sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
R, PI = d["results"], d["per_item"]
E, D = ["X8E47", "X8E49", "X8E50"], ["X8D47", "X8D49", "X8D50"]


def boot(v, nb=10000):
    rng = random.Random(2026); n = len(v); obs = sum(v) / n
    bs = sorted(sum(v[rng.randrange(n)] for _ in range(n)) / n for _ in range(nb))
    return round(obs, 4), round(bs[int(0.025 * nb)], 4), round(bs[int(0.975 * nb) - 1], 4)


def corr(tag, task, ids):
    m = PI[tag][task]
    return [int(m[i][0] == m[i][1]) for i in ids]


for task in d["tasks"]:
    ids = sorted(set.intersection(*[set(PI[t][task]) for t in E + D + ["X8D0"]]), key=int)
    # train-majority class: the class whose dev frequency equals the recorded acc_train_majority (same for all runs)
    maj_acc = R["X8D47"][task]["acc_train_majority"]
    e = [sum(x) / 3 for x in zip(*[corr(t, task, ids) for t in E])]
    dd = [sum(x) / 3 for x in zip(*[corr(t, task, ids) for t in D])]
    z0 = corr("X8D0", task, ids)
    # majority per item: the majority class label is the most frequent train label; reconstruct from X8D47 per-item gold + acc
    gold = [PI["X8D47"][task][i][1] for i in ids]
    classes = R["X8D47"][task]["classes"]
    best = max(classes, key=lambda c: abs(sum(g == c for g in gold) / len(gold) - maj_acc) < 1e-9)
    mj = [int(g == best) for g in gold]
    print(f"{task:18} n {len(ids)} | X8E acc {sum(e)/len(e):.3f} X8D {sum(dd)/len(dd):.3f} X8D0 {sum(z0)/len(z0):.3f} maj {sum(mj)/len(mj):.3f} | "
          f"X8E-maj {boot([a-b for a,b in zip(e,mj)])} X8D-maj {boot([a-b for a,b in zip(dd,mj)])} X8E-X8D {boot([a-b for a,b in zip(e,dd)])} "
          f"| per-seed X8E {[round(R[t][task]['acc'],3) for t in E]} X8D {[round(R[t][task]['acc'],3) for t in D]}")
