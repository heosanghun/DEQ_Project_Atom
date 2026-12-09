"""EXE-56 D1v2 (DECISION 689bdf2 §6 version rule; ADDENDUM-CC-EXE56-D1V2-DEFECT-FIX-20261113.md).
Changes vs v1 (fixed before any v2 result): (1) targets centered (fold-train mean in CV, full-train mean in final fit,
candidates centered by the same full-train mean); (2) feature standardization per CV fold from fold-train rows only;
(3) alpha grid extended to 1e6; (4) candidates with byte-identical target embeddings merged into one class;
(5) validity asserts (finite scores/norms, rank >= 0). Algebraically identical ridge, computed via per-fold
eigenbasis precomputation. Everything else (data, features, folds, permutations, bootstrap, decision rule) unchanged.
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
ALPHAS = [1e-1, 1.0, 10.0, 100.0, 1e3, 1e4, 1e5, 1e6]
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


# ---- v2: candidate classes (byte-identical target embeddings are indistinguishable by construction) ----
Ytr = Ytr.astype(np.float64); Uemb = Uemb.astype(np.float64)
cls_of = {}; cls_emb = []; u2c = []
for j in range(len(U)):
    kb = Uemb[j].tobytes()
    if kb not in cls_of:
        cls_of[kb] = len(cls_emb); cls_emb.append(Uemb[j])
    u2c.append(cls_of[kb])
cls_emb = np.stack(cls_emb); u2c = np.array(u2c); gold_cls = u2c[gold_idx]
n_multi = int(sum(1 for c in range(len(cls_emb)) if (u2c == c).sum() > 1))
n_items_shared = int(sum(1 for c in gold_cls if (u2c == c).sum() > 1))
log(f"v2 candidate classes {len(cls_emb)} from U {len(U)}; classes with >1 answer string {n_multi}; dev items whose gold class is shared {n_items_shared}")
muY = Ytr.mean(0)
Cc = cls_emb - muY; Ccn = Cc / np.linalg.norm(Cc, axis=1, keepdims=True)
assert np.isfinite(Ccn).all()


def cos_rows(A, Bm):
    na = np.linalg.norm(A, axis=1, keepdims=True); nb = np.linalg.norm(Bm, axis=1, keepdims=True)
    assert np.isfinite(na).all() and np.isfinite(nb).all() and (na > 0).all() and (nb > 0).all(), "zero/non-finite norm"
    return ((A / na) * (Bm / nb)).sum(1)


def retrieval(P):
    # pessimistic tie rule (as v1) over candidate classes; centered prediction vs centered class embedding
    pn = np.linalg.norm(P, axis=1, keepdims=True)
    assert np.isfinite(P).all() and (pn > 0).all(), "non-finite or zero prediction"
    S = (P / pn) @ Ccn.T
    assert np.isfinite(S).all(), "non-finite score"
    g = S[np.arange(len(S)), gold_cls][:, None]
    rank = (S >= g).sum(1) - 1
    assert rank.min() >= 0 and rank.max() <= len(Ccn) - 1, "rank out of range"
    return (rank == 0).astype(float), (rank < 5).astype(float), 1.0 / (rank + 1)


def make_selector(Xraw):
    # Same fixed 5-fold split as v1 (Random(2026) shuffle, fold k = perm[k::5]); standardization from fold-train rows only.
    rng = random.Random(2026); perm = list(range(len(Xraw))); rng.shuffle(perm); folds = [perm[k::5] for k in range(5)]
    pre = []
    for k in range(5):
        te = folds[k]; tes = set(te); trn = [j for j in perm if j not in tes]
        mu, sd = Xraw[trn].mean(0), Xraw[trn].std(0) + 1e-8
        Xa = (Xraw[trn] - mu) / sd; Xb = (Xraw[te] - mu) / sd
        s, V = np.linalg.eigh(Xa.T @ Xa)
        pre.append((trn, te, s, V.T @ Xa.T, Xb @ V))
    def select(Y):
        cv = {a: 0.0 for a in ALPHAS}
        for trn, te, s, A, Bv in pre:
            m = Y[trn].mean(0); M = A @ (Y[trn] - m); Yte = Y[te] - m
            for a in ALPHAS:
                cv[a] += float(cos_rows(Bv @ (M / (s + a)[:, None]), Yte).mean()) / 5
        best = max(ALPHAS, key=lambda a: (cv[a], a))  # tie -> larger alpha (as v1)
        return best, cv
    return select


results = {"version": "D1v2", "inputs_sha256": in_sha, "n_train": len(tr), "n_dev": len(dv), "U": len(U),
           "n_classes": len(cls_emb), "classes_multi": n_multi, "dev_items_gold_class_shared": n_items_shared,
           "most_frequent": [mc[0], mc[1]], "features": {}}
per_item = {}
for name, fn in feats.items():
    Xraw = np.stack([fn(i) for i in tr]).astype(np.float64); Xdraw = np.stack([fn(i) for i in dv]).astype(np.float64)
    select = make_selector(Xraw)
    a_best, cv = select(Ytr)
    mu, sd = Xraw.mean(0), Xraw.std(0) + 1e-8; Xtr = (Xraw - mu) / sd; Xdv = (Xdraw - mu) / sd
    s, V = np.linalg.eigh(Xtr.T @ Xtr); A = V.T @ Xtr.T; Bd = Xdv @ V
    pred = lambda Y, a: Bd @ ((A @ (Y - Y.mean(0))) / (s + a)[:, None])
    t1, t5, rr = retrieval(pred(Ytr, a_best)); per_item[name] = t1
    prng = random.Random(2026); null = []; null_alpha = []
    for _ in range(N_PERM):
        p = list(range(len(tr))); prng.shuffle(p); Yp = Ytr[p]
        ap, _ = select(Yp); null_alpha.append(ap); null.append(retrieval(pred(Yp, ap))[0].mean())
    nulls = sorted(null)
    results["features"][name] = {"alpha_cv": {str(k): round(v, 6) for k, v in cv.items()}, "alpha": a_best,
                                 "alpha_at_grid_edge": a_best in (ALPHAS[0], ALPHAS[-1]),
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
json.dump(results, open(OUT / "cc_exe56_d1_result_v2.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
np.save(OUT / "cc_exe56_d1_per_item_top1_v2.npy", np.stack([per_item[k] for k in ("Z", "E", "BoW")]))
(OUT / "cc_exe56_d1_run_v2.log").write_text("\n".join(log_lines), encoding="utf-8")
