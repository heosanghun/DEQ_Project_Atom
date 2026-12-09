"""EXE-56 D1 (DECISION 689bdf2): linear probe for answer information in E / Z vs prompt BoW.
CPU only. train993 -> dev600 answer retrieval. Prereg fixed in DECISION-CC-EXE56-D1-ANSWER-INFO-PROBE-20261113.md.
"""
import hashlib, importlib.util, json, random, sys, time
from pathlib import Path
import numpy as np
import torch
from safetensors import safe_open
from tokenizers import Tokenizer

OUT = Path(__file__).resolve().parent
INBOX = Path(r"D:\AI\CTS_file\INBOX")
P_SELF = INBOX / "20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP" / "self_v1.py"
P_TRAIN_IDS = Path(r"D:\AI\cts\configs\s7_train_993.json")
P_5000 = Path(r"D:\AI\cts\data\stage2\math_train_prompts_5000.jsonl")
P_DEV = INBOX / "20261020-0750-pkg-b" / "data" / "dev600_records.jsonl"
P_ENC = Path(r"D:\AI\cts_step3_local\inputs\raw_download\enc31_a.pt")
P_ZST = Path(r"D:\AI\cts_step3_local\inputs\raw_download\zstar31_a.pt")
SNAP = Path(r"D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377")
ALPHAS = [1e-1, 1.0, 10.0, 100.0, 1e3, 1e4]
N_PERM, B = 200, 10000
log_lines = []


def log(s):
    print(s, flush=True); log_lines.append(str(s))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


spec = importlib.util.spec_from_file_location("self_v1", P_SELF); self_v1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(self_v1)
gold_answer = self_v1.gold_answer


def norm_ans(s):
    s = "".join(s.split())
    for t in ("\\left", "\\right", "\\!", "\\,"):
        s = s.replace(t, "")
    return s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")


t0 = time.time()
inputs = {"self_v1.py": P_SELF, "s7_train_993.json": P_TRAIN_IDS, "dev600_records.jsonl": P_DEV, "enc31_a.pt": P_ENC, "zstar31_a.pt": P_ZST,
          "tokenizer.json": SNAP / "tokenizer.json", "model.safetensors": SNAP / "model.safetensors"}
in_sha = {k: sha(v) for k, v in inputs.items()}
in_sha["math_train_prompts_5000.jsonl (whole-file hash only; only train993 rows parsed)"] = sha(P_5000)
for k, v in in_sha.items():
    log(f"input {k} {v}")

# ---- data (train993 rows only from the 5000 file) ----
train_ids = [int(x) for x in json.load(open(P_TRAIN_IDS, encoding="utf-8"))]
tset = set(train_ids); train = {}
with open(P_5000, encoding="utf-8") as f:
    # id = 0-based line index (no id field in the file; verified on dev600 ids: 20/20 prompt matches 0-based, 0/20 1-based).
    # Only lines whose index is in train993 are parsed; all other lines are skipped unparsed.
    for i, line in enumerate(f):
        if i in tset:
            train[i] = json.loads(line)
assert set(train) == tset, "train993 rows missing"
dev = {}
for line in open(P_DEV, encoding="utf-8"):
    r = json.loads(line); dev[int(r["id"])] = r
assert len(dev) == 600

enc = torch.load(P_ENC, map_location="cpu", weights_only=False)
zst = torch.load(P_ZST, map_location="cpu", weights_only=False)
key = lambda i: f"q{i:04d}"
all_ids = set(train) | set(dev)
assert len(set(train) & set(dev)) == 0
assert {key(i) for i in all_ids} == set(enc) == set(zst), "latent keys != train993 U dev600"
log(f"latent keys match train993 U dev600: {len(all_ids)}")


def gold_of(rec):
    sol = rec.get("solution")
    g = gold_answer(sol) if isinstance(sol, str) else None
    return None if g is None else norm_ans(g)


def ok_ids(ids, recs):
    out = [i for i in ids if gold_of(recs[i]) not in (None, "")]
    return out


tr = ok_ids(sorted(train), train); dv = ok_ids(sorted(dev), dev)
log(f"with gold: train {len(tr)}/{len(train)} dev {len(dv)}/{len(dev)}")

tok = Tokenizer.from_file(str(SNAP / "tokenizer.json"))
with safe_open(str(SNAP / "model.safetensors"), "pt") as f:
    Emb = f.get_tensor("model.language_model.embed_tokens.weight").float().numpy()
log(f"embed_tokens {Emb.shape}")


def bag(text):
    ids = tok.encode(text, add_special_tokens=False).ids
    assert ids, f"empty tokenization: {text!r}"
    return Emb[ids].mean(0)


def mean_slot(d, i, field=None):
    v = d[key(i)]
    t = v[field] if field else (v["z_src"] if isinstance(v, dict) and "z_src" in v else v)
    return t.float().mean(0).numpy()


# E check: enc31_a entries vs z_src inside zstar31_a
e0 = enc[key(tr[0])]
log(f"enc31_a entry type {type(e0).__name__} keys {list(e0.keys()) if isinstance(e0, dict) else '-'}")
def E_feat(i):
    v = enc[key(i)]
    t = v["z_src"] if isinstance(v, dict) else v
    return t.float().mean(0).numpy()
same_src = sum(bool(torch.equal((enc[key(i)]["z_src"] if isinstance(enc[key(i)], dict) else enc[key(i)]).float(), zst[key(i)]["z_src"].float())) for i in tr[:50])
log(f"enc31_a E == zstar31_a z_src on first 50 train items: {same_src}/50")

feats = {
    "Z": lambda i: zst[key(i)]["z_star"].float().mean(0).numpy(),
    "E": E_feat,
    "BoW": lambda i, R=None: bag((train.get(i) or dev.get(i))["prompt"]),
}
Ytr = np.stack([bag(gold_of(train[i])) for i in tr]); dev_gold = [gold_of(dev[i]) for i in dv]
U = sorted(set(dev_gold)); Uemb = np.stack([bag(u) for u in U]); Un = Uemb / np.linalg.norm(Uemb, axis=1, keepdims=True)
gold_idx = np.array([U.index(g) for g in dev_gold])
from collections import Counter
mc = Counter(dev_gold).most_common(1)[0]
log(f"U size {len(U)}; most frequent dev answer {mc[0]!r} x{mc[1]} ({mc[1]/len(dv):.4f})")


def fit_eig(X):
    G = X.T @ X; s, V = np.linalg.eigh(G); return s, V


def ridge_W(X, Y, s, V, a):
    return V @ ((V.T @ (X.T @ Y)) / (s + a)[:, None])


def cos_rows(A, Bm):
    A = A / np.linalg.norm(A, axis=1, keepdims=True); Bn = Bm / np.linalg.norm(Bm, axis=1, keepdims=True)
    return (A * Bn).sum(1)


def retrieval(P):
    # Tie rule (fixed before results, Codex 5b7dc13): pessimistic rank = number of OTHER candidates whose score >= gold score.
    Pn = P / np.linalg.norm(P, axis=1, keepdims=True); S = Pn @ Un.T
    g = S[np.arange(len(S)), gold_idx][:, None]
    rank = (S >= g).sum(1) - 1
    return (rank == 0).astype(float), (rank < 5).astype(float), 1.0 / (rank + 1)


def make_selector(Xtr):
    # Fixed 5-fold split: list(range(n)) shuffled once with Random(2026), fold k = perm[k::5]. Same split for real and permuted fits.
    rng = random.Random(2026); perm = list(range(len(Xtr))); rng.shuffle(perm); folds = [perm[k::5] for k in range(5)]
    pre = []
    for k in range(5):
        te = folds[k]; tes = set(te); trn = [j for j in perm if j not in tes]
        s, V = fit_eig(Xtr[trn]); pre.append((trn, te, s, V))
    def select(Y):
        cv = {}
        for a in ALPHAS:
            cv[a] = float(np.mean([cos_rows(Xtr[te] @ ridge_W(Xtr[trn], Y[trn], s, V, a), Y[te]).mean() for trn, te, s, V in pre]))
        # alpha tie rule: highest mean cosine; exact ties -> larger alpha (stronger shrinkage)
        best = max(ALPHAS, key=lambda a: (cv[a], a))
        return best, cv
    return select


results = {"inputs_sha256": in_sha, "n_train": len(tr), "n_dev": len(dv), "U": len(U), "most_frequent": [mc[0], mc[1]], "features": {}}
per_item = {}
for name, fn in feats.items():
    Xtr = np.stack([fn(i) for i in tr]); Xdv = np.stack([fn(i) for i in dv])
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-8; Xtr = (Xtr - mu) / sd; Xdv = (Xdv - mu) / sd
    select = make_selector(Xtr)
    a_best, cv = select(Ytr)
    s, V = fit_eig(Xtr); W = ridge_W(Xtr, Ytr, s, V, a_best)
    t1, t5, rr = retrieval(Xdv @ W); per_item[name] = t1
    # permutation null (Codex 5b7dc13): shuffle train (feature, target) pairing with Random(2026);
    # alpha is RE-SELECTED on each permuted target by the same 5-fold CV and tie rule, then refit on all train993.
    prng = random.Random(2026); null = []; null_alpha = []
    for _ in range(N_PERM):
        p = list(range(len(tr))); prng.shuffle(p); Yp = Ytr[p]
        ap, _ = select(Yp); null_alpha.append(ap)
        Wn = ridge_W(Xtr, Yp, s, V, ap); null.append(retrieval(Xdv @ Wn)[0].mean())
    nulls = sorted(null)
    results["features"][name] = {"alpha_cv": {str(k): round(v, 6) for k, v in cv.items()}, "alpha": a_best,
                                 "top1": float(t1.mean()), "top5": float(t5.mean()), "mrr": float(rr.mean()),
                                 "null_mean": float(np.mean(null)), "null_p95_idx189": float(nulls[189]), "null_max": float(nulls[-1]),
                                 "null_alpha_counts": {str(a): null_alpha.count(a) for a in ALPHAS}}
    log(f"{name}: alpha={a_best} cv={cv[a_best]:.4f} top1={t1.mean():.4f} top5={t5.mean():.4f} mrr={rr.mean():.4f} | null mean {np.mean(null):.4f} p95 {nulls[189]:.4f} max {nulls[-1]:.4f}")


def boot(a, b):
    n = len(a); d = a - b; rng = random.Random(2026); bs = []
    for _ in range(B):
        idx = rng.choices(range(n), k=n); bs.append(d[idx].mean())
    bs.sort(); return float(d.mean()), float(bs[250]), float(bs[9749])


results["contrasts"] = {}
for nm, a, b in (("Z - BoW", "Z", "BoW"), ("E - BoW", "E", "BoW"), ("Z - E", "Z", "E")):
    r = boot(per_item[a], per_item[b]); results["contrasts"][nm] = [round(x, 6) for x in r]
    log(f"{nm}: {100*r[0]:+.2f}%p [{100*r[1]:+.2f}, {100*r[2]:+.2f}]")

fz = results["features"]["Z"]; zb = results["contrasts"]["Z - BoW"]
if fz["top1"] > fz["null_p95_idx189"] and zb[1] > 0:
    case = "D1-a"
elif fz["top1"] > fz["null_p95_idx189"]:
    case = "D1-b"
else:
    case = "D1-c"
results["case"] = case; results["elapsed_s"] = round(time.time() - t0, 1)
log(f"CASE {case}  elapsed {results['elapsed_s']}s")
json.dump(results, open(OUT / "cc_exe56_d1_result_v1.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
np.save(OUT / "cc_exe56_d1_per_item_top1_v1.npy", np.stack([per_item[k] for k in ("Z", "E", "BoW")]))
(OUT / "cc_exe56_d1_run_v1.log").write_text("\n".join(log_lines), encoding="utf-8")
