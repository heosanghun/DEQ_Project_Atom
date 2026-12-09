"""info_probe_feat.py = info_probe.py (43079ad8...) + one input form: --set tag=FEAT:<file> reads precomputed
mean/std features written by feat_extract.py (PREREG-X8E-20261026). Everything else (labels, cuts, prep, read-out, bootstrap) is unchanged.
CC 2026-10-26: answer-relevant information read-out (PREREG-INFO-PROBE-20261026). CPU only, no model load.
Fit on TRAIN items only, evaluate on dev600. Deterministic: exact SVD-PCA (no random projection), CPU float64 LBFGS,
label permutation and bootstrap with random.Random(2026). Preprocessing is fit once per feature set on train features
(label-free) and shared by the real and permuted-label fits. Per-item dev predictions are saved.
Feature sets: latent files (mean+std over 64 slots -> 5120) and a prompt bag-of-words baseline (train vocabulary)."""
import argparse
import hashlib
import importlib.util
import json
import math
import random
import re
from collections import Counter
from pathlib import Path
import torch

SEED = 2026
NUM = re.compile(r'(?<![A-Za-z\\])-?\d+(?:\.\d+)?')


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
    j, depth, k = i + len('\\boxed{'), 1, i + len('\\boxed{')
    while k < len(s) and depth:
        depth += {'{': 1, '}': -1}.get(s[k], 0)
        k += 1
    return s[j:k - 1] if depth == 0 else None


def clean_answer(a):
    return a.replace('\\!', '').replace(',', '').replace(' ', '').replace('$', '').replace('^\\circ', '').replace('^{\\circ}', '')


def raw_labels(rec):
    ans = clean_answer(last_boxed(rec.get('solution', '')) or '')
    is_int = re.fullmatch(r'-?\d+', ans) is not None
    if is_int:
        atype = 'integer'
    elif '\\frac' in ans or '\\dfrac' in ans or re.fullmatch(r'-?\d+/\d+', ans):
        atype = 'fraction'
    else:
        atype = 'other'
    nums = [float(x) for x in NUM.findall(rec['prompt'])]
    return {'subject': rec['subject'], 'answer_type': atype,
            'answer_parity': (('even' if int(ans) % 2 == 0 else 'odd') if is_int else None),
            'answer_logmag': (math.log10(abs(int(ans)) + 1) if is_int else None),
            'prompt_maxnum_log': (math.log10(max(abs(v) for v in nums) + 1) if nums else None),
            'prompt_numcount': len(nums)}


def tertile_cut(train_vals):
    v = sorted(train_vals)
    return v[len(v) // 3], v[2 * len(v) // 3]


def tertile(x, cuts):
    return 't1' if x <= cuts[0] else ('t2' if x <= cuts[1] else 't3')


def latent_features(path, e, ids):
    store = torch.load(path, map_location='cpu', weights_only=False)
    out = []
    for q in ids:
        t = e.extract_tensor(store, q)
        if isinstance(t, dict):
            t = t['z_star']
        if t is None:
            raise KeyError(f'missing latent {q} in {path}')
        z = t.float().reshape(64, 2560)
        out.append(torch.cat([z.mean(0), z.std(0)]))
    return torch.stack(out).double()


def bow_features(recs, tr_ids, ids, vocab_size=4000):
    tok = lambda s: re.findall(r'[A-Za-z]+|\d+|\\[A-Za-z]+|[^\sA-Za-z\d]', s.lower())
    cnt = Counter(w for q in tr_ids for w in set(tok(recs[q]['prompt'])))
    vocab = {w: i for i, (w, _) in enumerate(sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:vocab_size])}
    X = torch.zeros(len(ids), len(vocab), dtype=torch.double)
    for r, q in enumerate(ids):
        for w in tok(recs[q]['prompt']):
            if w in vocab:
                X[r, vocab[w]] += 1
    return torch.log1p(X)


class Prep:
    """Label-free preprocessing fit on train features only: standardize -> exact PCA (SVD) -> rescale."""
    def __init__(self, Xtr, dim=128):
        self.mu, self.sd = Xtr.mean(0), Xtr.std(0).clamp_min(1e-8)
        Z = (Xtr - self.mu) / self.sd
        _, _, Vh = torch.linalg.svd(Z, full_matrices=False)
        self.V = Vh[:min(dim, Vh.shape[0])].T
        P = Z @ self.V
        self.s = P.std(0).clamp_min(1e-8)

    def __call__(self, X):
        return ((X - self.mu) / self.sd) @ self.V / self.s


def fit_predict(Ptr, ytr, Pev, n_cls, l2=1e-2, iters=300):
    W = torch.zeros(Ptr.shape[1], n_cls, dtype=torch.double, requires_grad=True)
    b = torch.zeros(n_cls, dtype=torch.double, requires_grad=True)
    opt = torch.optim.LBFGS([W, b], max_iter=iters, line_search_fn='strong_wolfe')

    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(Ptr @ W + b, ytr) + l2 * W.square().sum()
        loss.backward()
        return loss
    opt.step(closure)
    with torch.no_grad():
        return (Pev @ W + b).argmax(1)


def boot_diff(a, b, nb=10000):
    """paired item bootstrap of mean(a) - mean(b), a/b are 0/1 lists; returns (obs, lo, hi)."""
    rng = random.Random(SEED)
    n = len(a); d = [x - y for x, y in zip(a, b)]
    obs = sum(d) / n
    bs = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(nb))
    return round(obs, 4), round(bs[int(0.025 * nb)], 4), round(bs[int(0.975 * nb) - 1], 4)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evaluator', type=Path, required=True)
    p.add_argument('--train_order', type=Path, required=True)
    p.add_argument('--dev_order', type=Path, required=True)
    p.add_argument('--set', action='append', required=True, help='tag=TRAINPATH,DEVPATH[,TRAINIDS_JSON] or tag=BOW')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    spec = importlib.util.spec_from_file_location('pinned_x8b_evaluator', a.evaluator)
    e = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e)
    tr_all, dev_ids = read_order(a.train_order), read_order(a.dev_order)
    recs = e.load_selected_records(e.DATA, tr_all + dev_ids)
    raw = {q: raw_labels(recs[q]) for q in tr_all + dev_ids}
    # tertile cut points from TRAIN only
    cuts = {k: tertile_cut([raw[q][k] for q in tr_all if raw[q][k] is not None])
            for k in ('answer_logmag', 'prompt_maxnum_log', 'prompt_numcount')}
    def lab(q, task):
        r = raw[q]
        if task in ('subject', 'answer_type', 'answer_parity'):
            return r[task]
        v = r[task]
        return None if v is None else tertile(v, cuts[task])
    tasks = ['subject', 'answer_type', 'answer_parity', 'answer_logmag', 'prompt_maxnum_log', 'prompt_numcount']
    inputs = {'evaluator': str(a.evaluator), 'train_order': str(a.train_order), 'dev_order': str(a.dev_order), 'data': str(e.DATA)}
    sets = {}
    for s in a.set:
        tag, spec_s = s.split('=', 1)
        if spec_s == 'BOW':
            sets[tag] = None
            continue
        if spec_s.startswith('FEAT:'):
            sets[tag] = ['FEAT', spec_s[5:]]
            inputs['feat:' + tag] = spec_s[5:]
            continue
        parts = spec_s.split(',')
        sets[tag] = parts
        inputs['train:' + tag], inputs['dev:' + tag] = parts[0], parts[1]
        if len(parts) > 2:
            inputs['trainids:' + tag] = parts[2]
    in_sha = {k: sha(v) for k, v in inputs.items()}
    result = {'prereg': 'PREREG-INFO-PROBE-20261026.md', 'seed': SEED, 'cuts_from_train': cuts, 'tasks': tasks,
              'features': 'latent: mean+std over 64 slots (5120) | BOW: log1p counts over train top-4000 tokens',
              'prep': 'standardize + exact SVD PCA128 fit on train features only; shared by real and permuted fits',
              'readout': 'multinomial logistic, L2 1e-2, LBFGS float64 CPU', 'input_sha256': in_sha,
              'own_sha256': sha(__file__), 'torch_version': torch.__version__, 'results': {}, 'per_item': {}}
    dev_majority = {}
    for tag, parts in sets.items():
        tr_ids = read_order(parts[2]) if parts and parts[0] != 'FEAT' and len(parts) > 2 else tr_all
        if parts is None:
            Xtr, Xdev = bow_features(recs, tr_all, tr_all), bow_features(recs, tr_all, dev_ids)
        elif parts[0] == 'FEAT':
            fd = torch.load(parts[1], map_location='cpu', weights_only=False)
            itr = {q: i for i, q in enumerate(fd['train']['ids'])}; idv = {q: i for i, q in enumerate(fd['dev']['ids'])}
            Xtr = fd['train']['feat'][[itr[q] for q in tr_ids]].double(); Xdev = fd['dev']['feat'][[idv[q] for q in dev_ids]].double()
        else:
            Xtr, Xdev = latent_features(parts[0], e, tr_ids), latent_features(parts[1], e, dev_ids)
        prep = Prep(Xtr)
        Ptr, Pdev = prep(Xtr), prep(Xdev)
        result['results'][tag] = {'n_train_items': len(tr_ids)}
        result['per_item'][tag] = {}
        for task in tasks:
            trm = [i for i, q in enumerate(tr_ids) if lab(q, task) is not None]
            dvm = [i for i, q in enumerate(dev_ids) if lab(q, task) is not None]
            classes = sorted({lab(tr_ids[i], task) for i in trm})
            ytr = torch.tensor([classes.index(lab(tr_ids[i], task)) for i in trm])
            ydv_lab = [lab(dev_ids[i], task) for i in dvm]
            keep = [k for k, y in enumerate(ydv_lab) if y in classes]
            dvm = [dvm[k] for k in keep]
            ydv = torch.tensor([classes.index(ydv_lab[k]) for k in keep])
            pr = fit_predict(Ptr[trm], ytr, Pdev[dvm], len(classes))
            perm = list(range(len(trm)))
            random.Random(SEED).shuffle(perm)
            ps = fit_predict(Ptr[trm], ytr[perm], Pdev[dvm], len(classes))
            maj = int(torch.bincount(ytr, minlength=len(classes)).argmax())
            c_real = (pr == ydv).int().tolist(); c_perm = (ps == ydv).int().tolist(); c_maj = (ydv == maj).int().tolist()
            r = {'classes': classes, 'n_train': len(trm), 'n_dev': len(dvm),
                 'acc': sum(c_real) / len(c_real), 'acc_permuted': sum(c_perm) / len(c_perm), 'acc_train_majority': sum(c_maj) / len(c_maj),
                 'real_minus_majority': boot_diff(c_real, c_maj), 'real_minus_permuted': boot_diff(c_real, c_perm)}
            result['results'][tag][task] = r
            result['per_item'][tag][task] = {str(dev_ids[i]): [classes[int(pr[k])], classes[int(ydv[k])]] for k, i in enumerate(dvm)}
            dev_majority[task] = r['acc_train_majority']
            print(f"[{tag:8}] {task:18} n_tr {len(trm):4} n_dev {len(dvm):3} acc {r['acc']:.3f} perm {r['acc_permuted']:.3f} "
                  f"maj {r['acc_train_majority']:.3f} | real-maj {r['real_minus_majority']} real-perm {r['real_minus_permuted']}", flush=True)
    # paired difference zstar vs zsrc (same dev items) where both exist
    if 'zstar' in result['per_item'] and 'zsrc' in result['per_item']:
        result['zstar_minus_zsrc'] = {}
        for task in tasks:
            A, B = result['per_item']['zstar'][task], result['per_item']['zsrc'][task]
            ks = sorted(set(A) & set(B), key=int)
            result['zstar_minus_zsrc'][task] = boot_diff([int(A[k][0] == A[k][1]) for k in ks], [int(B[k][0] == B[k][1]) for k in ks])
            print(f"[zstar-zsrc] {task:18} {result['zstar_minus_zsrc'][task]}", flush=True)
    if {k: sha(v) for k, v in inputs.items()} != in_sha:
        raise RuntimeError('input changed during run')
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=1, allow_nan=False)
    print('[SAVE]', a.out, flush=True)


if __name__ == '__main__':
    main()
