"""CC 2026-10-26: latent content-preservation probe (CPU only, no model load, no GPU).
Question: does a latent set carry problem content that a small linear read-out can recover on held-out items?
Labels come from the problem records (subject 5-way, level 5-way) and the reference solution (boxed answer is an integer).
Features: per-item 64x2560 latent -> [mean over slots, std over slots] (5120-d), standardized on the fit split, PCA to 128.
Read-out: multinomial logistic regression (L2), fit on fit split only.
Protocols: (A) 5-fold CV inside dev600 for every dev latent set; (B) train993 -> dev600 where a train latent set exists.
Controls: majority class; same features with permuted labels (fit) evaluated on true labels.
Writes one new JSON (exclusive). Dev/test labels are not used for fitting except inside protocol A's held-out folds."""
import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import torch

SEED = 2026


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def read_order(path):
    j = json.loads(Path(path).read_text())
    return [int(x) for x in (j['indices'] if isinstance(j, dict) else j)]


def last_boxed(s):
    i = s.rfind('\\boxed{')
    if i < 0:
        return None
    j, depth = i + len('\\boxed{'), 1
    k = j
    while k < len(s) and depth:
        depth += {'{': 1, '}': -1}.get(s[k], 0)
        k += 1
    return s[j:k - 1] if depth == 0 else None


def labels_for(rec):
    ans = last_boxed(rec.get('solution', '')) or ''
    clean = ans.replace('\\!', '').replace(',', '').replace(' ', '').replace('$', '')
    return {'subject': rec['subject'], 'level': rec['level'],
            'answer_integer': 'int' if re.fullmatch(r'-?\d+', clean) else 'other'}


def features(store, e, ids):
    out = []
    for q in ids:
        t = e.extract_tensor(store, q)
        if isinstance(t, dict):
            t = t['z_star']
        if t is None:
            raise KeyError(f'missing latent for {q}')
        z = t.float().reshape(64, 2560)
        out.append(torch.cat([z.mean(0), z.std(0)]))
    return torch.stack(out).double()


def fit_predict(Xf, yf, Xe, n_cls, pca_dim=128, l2=1e-2, iters=300):
    mu, sd = Xf.mean(0), Xf.std(0).clamp_min(1e-8)
    Xf, Xe = (Xf - mu) / sd, (Xe - mu) / sd
    q = min(pca_dim, Xf.shape[0] - 1, Xf.shape[1])
    U, S, V = torch.pca_lowrank(Xf, q=q, center=False, niter=4)
    Xf, Xe = Xf @ V, Xe @ V
    s = Xf.std(0).clamp_min(1e-8)
    Xf, Xe = Xf / s, Xe / s
    W = torch.zeros(Xf.shape[1], n_cls, dtype=torch.double, requires_grad=True)
    b = torch.zeros(n_cls, dtype=torch.double, requires_grad=True)
    opt = torch.optim.LBFGS([W, b], max_iter=iters, line_search_fn='strong_wolfe')

    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(Xf @ W + b, yf) + l2 * W.square().sum()
        loss.backward()
        return loss
    opt.step(closure)
    with torch.no_grad():
        return (Xe @ W + b).argmax(1)


def acc(p, y):
    return float((p == y).double().mean())


def evaluate(X, y, n_cls, folds=5):
    g = torch.Generator().manual_seed(SEED)
    perm = torch.randperm(len(y), generator=g)
    parts = [perm[i::folds] for i in range(folds)]
    real, shuf = [], []
    for i in range(folds):
        te = parts[i]
        tr = torch.cat([parts[j] for j in range(folds) if j != i])
        real.append(acc(fit_predict(X[tr], y[tr], X[te], n_cls), y[te]))
        ys = y[tr][torch.randperm(len(tr), generator=g)]
        shuf.append(acc(fit_predict(X[tr], ys, X[te], n_cls), y[te]))
    return sum(real) / folds, sum(shuf) / folds


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evaluator', type=Path, required=True)
    p.add_argument('--train_order', type=Path, required=True)
    p.add_argument('--dev_order', type=Path, required=True)
    p.add_argument('--dev', action='append', required=True, help='tag=path (dev600 latent set)')
    p.add_argument('--train', action='append', default=[], help='tag=path (train993 latent set; tag must match a dev tag)')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    spec = importlib.util.spec_from_file_location('pinned_x8b_evaluator', a.evaluator)
    e = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e)
    tr_ids, dev_ids = read_order(a.train_order), read_order(a.dev_order)
    recs = e.load_selected_records(e.DATA, tr_ids + dev_ids)
    lab = {q: labels_for(recs[q]) for q in tr_ids + dev_ids}
    tasks = {}
    for t in ('subject', 'level', 'answer_integer'):
        classes = sorted({lab[q][t] for q in tr_ids + dev_ids})
        tasks[t] = classes
    devs = dict(s.split('=', 1) for s in a.dev)
    trains = dict(s.split('=', 1) for s in a.train)
    inputs = {'evaluator': str(a.evaluator), 'train_order': str(a.train_order), 'dev_order': str(a.dev_order)}
    inputs.update({'dev:' + k: v for k, v in devs.items()})
    inputs.update({'train:' + k: v for k, v in trains.items()})
    in_sha = {k: sha(v) for k, v in inputs.items()}
    result = {'scope': 'linear read-out of latent content; diagnostic only, not accuracy of the CTS system',
              'seed': SEED, 'features': 'mean+std over 64 slots -> standardize -> PCA128', 'readout': 'multinomial logistic, L2 1e-2',
              'tasks': tasks, 'label_counts_dev': {t: {c: sum(lab[q][t] == c for q in dev_ids) for c in cl} for t, cl in tasks.items()},
              'input_sha256': in_sha, 'own_sha256': sha(__file__), 'protocol_A_dev_cv5': {}, 'protocol_B_train_to_dev': {}}
    Ydev = {t: torch.tensor([cl.index(lab[q][t]) for q in dev_ids]) for t, cl in tasks.items()}
    Ytr = {t: torch.tensor([cl.index(lab[q][t]) for q in tr_ids]) for t, cl in tasks.items()}
    result['majority_dev'] = {t: float(torch.bincount(y).max()) / len(y) for t, y in Ydev.items()}
    for tag, path in devs.items():
        X = features(torch.load(path, map_location='cpu', weights_only=False), e, dev_ids)
        result['protocol_A_dev_cv5'][tag] = {}
        for t, cl in tasks.items():
            r, s = evaluate(X, Ydev[t], len(cl))
            result['protocol_A_dev_cv5'][tag][t] = {'acc': r, 'acc_permuted_labels': s}
            print(f'[A] {tag:10} {t:15} acc {r:.3f}  permuted {s:.3f}  majority {result["majority_dev"][t]:.3f}', flush=True)
        if tag in trains:
            Xt = features(torch.load(trains[tag], map_location='cpu', weights_only=False), e, tr_ids)
            result['protocol_B_train_to_dev'][tag] = {}
            for t, cl in tasks.items():
                pr = fit_predict(Xt, Ytr[t], X, len(cl))
                g = torch.Generator().manual_seed(SEED)
                ps = fit_predict(Xt, Ytr[t][torch.randperm(len(tr_ids), generator=g)], X, len(cl))
                result['protocol_B_train_to_dev'][tag][t] = {'acc': acc(pr, Ydev[t]), 'acc_permuted_labels': acc(ps, Ydev[t])}
                print(f'[B] {tag:10} {t:15} acc {acc(pr, Ydev[t]):.3f}  permuted {acc(ps, Ydev[t]):.3f}', flush=True)
    if {k: sha(v) for k, v in inputs.items()} != in_sha:
        raise RuntimeError('input changed during run')
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=1, allow_nan=False)
    print('[SAVE]', a.out, flush=True)


if __name__ == '__main__':
    main()
