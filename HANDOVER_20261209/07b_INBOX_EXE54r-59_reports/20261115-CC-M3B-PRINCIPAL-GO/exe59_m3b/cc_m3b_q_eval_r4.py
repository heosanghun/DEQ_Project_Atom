"""EXE-59 r4 (Codex 2b08730, rule 4 read scope): train993 rows are read from the allowed-rows-only copy
r4/train993_records.jsonl (11ed91d4..., built once from the 993 allowed lines; its row hash 3bcbc642... equals stage 0 r2); the
5000-line file is not opened by this evaluator. Otherwise = r3.
EXE-59 r3 (Codex e1fc119): E_cut / E_full now REQUIRE their cc_m3b_enc.py meta; variant, out_sha256 and sources SHA are
checked against the command line, the features file and m3b_sources.json. Otherwise = r2.
EXE-59 r2 (Codex 4548f51 items 2/5): D1v2 per-item path made absolute (r1 REG attempt 1 stopped with FileNotFoundError before
any probe output); the 5000 file is hashed only over the parsed train993 rows (no whole-file read). Otherwise = r1.
EXE-59 M3b probe evaluation (PREREG EXE-261115-59 §5), derived from cc_m3alite_q_eval.py r3. Usage:
  python cc_m3b_q_eval.py <NAME> <features.pt|-> <meta.json|-> <out_dir> <m3b_sources.json>
  NAME C1 / C2 = candidates (latents z_star mean; meta required; 200 permutations for q1)
  NAME E_cut / E_full = memo files from cc_m3b_enc.py (z_star = z_src; no permutations)
  NAME BoW_cut / BoW_full = mean input embedding of sources ctx_cut / ctx_full text (features '-'; no permutations)
  NAME REG = zstar31_a regression (must reproduce D1v2 Z; 200 permutations)
Gate q1-q3 is computed by cc_m3b_gate.py from these per-item arrays. Original docstring follows.
EXE-58 M3a-lite gate Q evaluation (DECISION-CC-EXE58-M3ALITE-20261113.md section 4; gate Q = DECISION 670ae6f section 4).
Usage: python cc_m3alite_q_eval.py <COND> <latents.pt> <meta.json|-> <out_dir>   (COND L0/L1/L2; REG = D1v2 regression with meta '-')
r2 (Codex 26198e4, before any run): separate output dir with no-overwrite guard; meta condition / latents SHA / key set
checked against the command line and the file; dev id order hash and per-item array SHA recorded for cc_m3alite_compare.py.
r3 (before any Q result): embed_tokens rows read on demand with plain file IO (LazyEmb, no mmap) instead of the full
matrix - Windows access violations in the mmap paths (attempts 1-2 + fresh-process get_slice check); values identical
(conversion checked against torch by cc_m3alite_embed_equiv_check_r3.py; end-to-end by the REG regression rerun).
Reuses D1v2 code unchanged up to the results block (data, targets, centering, candidate classes, retrieval asserts, folds,
selector). Only the Z path is replaced by the condition's latents. Feature N = 64-slot mean of z_star. Comparators BoW and
E_ref = E_mean are the saved D1v2 per-item top-1 (same items, same classes, same bootstrap draws)."""
import hashlib, importlib.util, json, random, sys, time
from pathlib import Path
import numpy as np
import torch
from safetensors import safe_open
from tokenizers import Tokenizer

OUT = Path(__file__).resolve().parent
D1 = Path("D:/AI/CTS_file/INBOX/20261025-0210-CC-x8a-rootcause/exe56_d1")
INBOX = Path(r"D:\AI\CTS_file\INBOX")
P_SELF = INBOX / "20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP" / "self_v1.py"
P_TRAIN_IDS = Path(r"D:\AI\cts\configs\s7_train_993.json")
P_TRAIN_ROWS = Path(__file__).resolve().parent / "r4" / "train993_records.jsonl"; SHA_TRAIN_ROWS = "11ed91d457cffb26c2f0c62ea7cba6f5a80e0a864ec1b1b28e3e3b5f2c33b3e1"
ROWS_HASH = "3bcbc642d09d47ecf75577d84c08397af67915b6ffc7d6506bea0395845943d3"
P_DEV = INBOX / "20261020-0750-pkg-b" / "data" / "dev600_records.jsonl"
P_ENC = Path(r"D:\AI\cts_step3_local\inputs\raw_download\enc31_a.pt")
COND = sys.argv[1]; assert COND in ("C1", "C2", "REG", "E_cut", "E_full", "BoW_cut", "BoW_full")
IS_BOW = COND.startswith("BoW_"); P_ZST = None if IS_BOW else Path(sys.argv[2]); P_META = sys.argv[3]; QOUT = Path(sys.argv[4])
P_SRC = Path(sys.argv[5]); DO_PERM = COND in ("C1", "C2", "REG")
assert (sys.argv[2] == "-") == IS_BOW, "features file '-' only for BoW_*"
assert (COND in ("C1", "C2", "E_cut", "E_full")) == (P_META != "-"), "meta required for candidates and E memos only"
QOUT.mkdir(parents=True, exist_ok=True)
assert not any(QOUT.glob(f"cc_m3b_q_{COND}.*")), f"refusing to overwrite existing outputs for {COND} in {QOUT}"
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
inputs = {"self_v1.py": P_SELF, "s7_train_993.json": P_TRAIN_IDS, "dev600_records.jsonl": P_DEV, "enc31_a.pt": P_ENC, "features_file": (P_ZST if P_ZST else P_SRC), "m3b_sources.json": P_SRC,
          "tokenizer.json": SNAP / "tokenizer.json", "model.safetensors": SNAP / "model.safetensors"}
in_sha = {k: sha(v) for k, v in inputs.items()}
for k, v in in_sha.items():
    log(f"input {k} {v}")

# ---- data (train993 rows only from the 5000 file) ----
train_ids = [int(x) for x in json.load(open(P_TRAIN_IDS, encoding="utf-8"))]
tset = set(train_ids); train = {}
assert sha(P_TRAIN_ROWS) == SHA_TRAIN_ROWS, "train993 subset copy SHA"
for line in open(P_TRAIN_ROWS, encoding="utf-8"):
    r = json.loads(line); i = int(r.pop("line_index")); assert i in tset and i not in train; train[i] = r
assert set(train) == tset, "train993 rows missing"
in_sha["train993_rows_json_sha256 (parsed lines only)"] = hashlib.sha256(json.dumps([train[i] for i in sorted(train)], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
log(f"input train993 rows {in_sha['train993_rows_json_sha256 (parsed lines only)']}")
assert in_sha["train993_rows_json_sha256 (parsed lines only)"] == ROWS_HASH, "train rows differ from stage 0 r2"
dev = {}
for line in open(P_DEV, encoding="utf-8"):
    r = json.loads(line); dev[int(r["id"])] = r
assert len(dev) == 600

enc = torch.load(P_ENC, map_location="cpu", weights_only=False)
zst = torch.load(P_ZST, map_location="cpu", weights_only=False) if P_ZST else None
SRC = json.load(open(P_SRC, encoding="utf-8"))
key = lambda i: f"q{i:04d}"
all_ids = set(train) | set(dev)
assert len(set(train) & set(dev)) == 0
assert {key(i) for i in all_ids} == set(enc) == set(SRC) and (zst is None or set(zst) == set(enc)), "keys != train993 U dev600"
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
class LazyEmb:
    """r3 (Windows): rows of embed_tokens read on demand with plain file IO (no memory map) from the safetensors file and
    converted BF16 -> FP32 exactly (uint16 << 16), identical to torch bfloat16 .float(); cached per token id.
    Reason: the mmap-based paths (safe_open get_tensor / get_slice) hit Windows access violations on this PC (attempts 1-2,
    and a fresh-process get_slice check); plain reads of the same file work."""
    def __init__(self, path, name):
        import struct
        self._fh = open(path, "rb"); n = struct.unpack("<Q", self._fh.read(8))[0]; h = json.loads(self._fh.read(n))
        e = h[name]; assert e["dtype"] == "BF16", e["dtype"]
        self.shape = tuple(e["shape"]); self._base = 8 + n + e["data_offsets"][0]; self._row = self.shape[1] * 2; self._c = {}
        assert e["data_offsets"][1] - e["data_offsets"][0] == self.shape[0] * self._row
    def __getitem__(self, ids):
        out = []
        for t in ids:
            t = int(t); assert 0 <= t < self.shape[0]
            if t not in self._c:
                self._fh.seek(self._base + t * self._row); b = self._fh.read(self._row); assert len(b) == self._row
                self._c[t] = (np.frombuffer(b, dtype=np.uint16).astype(np.uint32) << 16).view(np.float32)
            out.append(self._c[t])
        return np.stack(out)


Emb = LazyEmb(str(SNAP / "model.safetensors"), "model.language_model.embed_tokens.weight")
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
has_src = zst is not None and isinstance(zst[key(tr[0])], dict) and "z_src" in zst[key(tr[0])]  # EXE-58 latents omit z_src
same_src = sum(bool(torch.equal((enc[key(i)]["z_src"] if isinstance(enc[key(i)], dict) else enc[key(i)]).float(), zst[key(i)]["z_src"].float())) for i in tr[:50]) if has_src else "n/a (z_src not in latents file)"
log(f"enc31_a E == zstar31_a z_src on first 50 train items: {same_src}/50")

feats = {
    "Z": (lambda i: bag(SRC[key(i)]["ctx_" + COND.split("_")[1]])) if IS_BOW else (lambda i: zst[key(i)]["z_star"].float().mean(0).numpy()),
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


lat_sha = sha(P_ZST) if P_ZST else "BoW:" + sha(P_SRC)
if P_META != "-":
    meta = json.load(open(P_META, encoding="utf-8"))
    if COND.startswith("E_"):
        assert meta["variant"] == COND.split("_")[1], f"meta variant {meta['variant']} != {COND}"
        assert meta["input_sha256"]["sources"] == sha(P_SRC), "E memo built from a different sources file"
        meta["n_nonfinite"] = 0  # cc_m3b_enc.py raises on any non-finite value
    else:
        assert meta["condition"] == COND, f"meta condition {meta['condition']} != {COND}"
    assert meta["out_sha256"] == lat_sha, "latents SHA != meta out_sha256"
    assert meta["n_items"] == 1593 and meta["n_nonfinite"] == 0, "meta item count / non-finite check failed"
    meta_sha = sha(Path(P_META))
else:
    meta_sha = None
dev_order_sha = hashlib.sha256(json.dumps([int(i) for i in dv]).encode()).hexdigest()
log(f"cond {COND} latents sha {lat_sha} meta sha {meta_sha} dev order sha {dev_order_sha}")
saved = np.load(D1 / "cc_exe56_d1_per_item_top1_v2.npy")
per_item = {"E_mean": saved[1], "BoW": saved[2]}
results = {"version": "EXE59-Qb-r4 (from EXE58 q_eval r3)", "condition": COND, "latents_sha256": lat_sha, "meta_sha256": meta_sha, "dev_order_sha256": dev_order_sha, "inputs_sha256": in_sha, "d1v2_per_item_sha256": sha(D1 / "cc_exe56_d1_per_item_top1_v2.npy"),
           "n_train": len(tr), "n_dev": len(dv), "n_classes": len(cls_emb), "features": {}}
fn = feats["Z"]
Xraw = np.stack([fn(i) for i in tr]).astype(np.float64); Xdraw = np.stack([fn(i) for i in dv]).astype(np.float64)
assert np.isfinite(Xraw).all() and np.isfinite(Xdraw).all(), "non-finite latent features"
select = make_selector(Xraw)
a_best, cv = select(Ytr)
mu, sd = Xraw.mean(0), Xraw.std(0) + 1e-8; Xtr = (Xraw - mu) / sd; Xdv = (Xdraw - mu) / sd
s, V = np.linalg.eigh(Xtr.T @ Xtr); A = V.T @ Xtr.T; Bd = Xdv @ V
pred = lambda Y, a: Bd @ ((A @ (Y - Y.mean(0))) / (s + a)[:, None])
P0 = pred(Ytr, a_best); pn = np.linalg.norm(P0, axis=1)
t1, t5, rr = retrieval(P0); per_item["N"] = t1
prng = random.Random(2026); null = []; null_alpha = []
for _ in range(N_PERM if DO_PERM else 0):
    p = list(range(len(tr))); prng.shuffle(p); Yp = Ytr[p]
    ap_, _ = select(Yp); null_alpha.append(ap_); null.append(retrieval(pred(Yp, ap_))[0].mean())
nulls = sorted(null) if null else [float("nan")] * 200
if not null: null = [float("nan")]
results["features"]["N"] = {"alpha_cv": {str(k): round(v, 6) for k, v in cv.items()}, "alpha": a_best, "alpha_at_grid_edge": a_best in (ALPHAS[0], ALPHAS[-1]),
                            "top1": float(t1.mean()), "top1_count": int(t1.sum()), "top5": float(t5.mean()), "mrr": float(rr.mean()),
                            "null_mean": float(np.mean(null)), "null_p95_idx189": float(nulls[189]), "null_max": float(nulls[-1]),
                            "null_alpha_counts": {str(a): null_alpha.count(a) for a in ALPHAS},
                            "real_pred_raw_norm_finite": bool(np.isfinite(pn).all()), "real_pred_raw_norm_min": float(pn.min()), "real_pred_raw_norm_max": float(pn.max())}
log(f"N[{COND}]: alpha={a_best} cv={cv[a_best]:.4f} top1={t1.mean():.4f} ({int(t1.sum())}/600) top5={t5.mean():.4f} mrr={rr.mean():.4f} | null mean {np.mean(null):.4f} p95 {nulls[189]:.4f} max {nulls[-1]:.4f}")


def boot(a, b):
    n = len(a); d = a - b; rng = random.Random(2026); bs = []
    for _ in range(B):
        idx = rng.choices(range(n), k=n); bs.append(d[idx].mean())
    bs.sort(); return float(d.mean()), float(bs[250]), float(bs[9749])


results["contrasts"] = {}
for nm, a, b in (("N - BoW", "N", "BoW"), ("N - E_ref", "N", "E_mean")):
    r = boot(per_item[a], per_item[b]); results["contrasts"][nm] = [round(x, 6) for x in r]
    log(f"{nm}: {100*r[0]:+.2f}%p [{100*r[1]:+.2f}, {100*r[2]:+.2f}]")
fN = results["features"]["N"]
q1 = fN["top1"] > fN["null_p95_idx189"]; q2 = results["contrasts"]["N - BoW"][1] > 0; q3 = results["contrasts"]["N - E_ref"][1] > 0
results["Q"] = {"q1_beats_own_null": bool(q1), "q2_lower_vs_BoW_gt0": bool(q2), "q3_lower_vs_Eref_gt0": bool(q3), "pass": bool(q1 and q2 and q3)}
results["elapsed_s"] = round(time.time() - t0, 1)
log(f"Q[{COND}] q1 {q1} q2 {q2} q3 {q3} PASS {results['Q']['pass']}  elapsed {results['elapsed_s']}s")
results["Q_vs_D1v2_prompt_baselines_REPORT_ONLY"] = results.pop("Q")
np.save(QOUT / f"cc_m3b_q_{COND}.per_item.npy", per_item["N"])
results["per_item_npy_sha256"] = sha(QOUT / f"cc_m3b_q_{COND}.per_item.npy")
json.dump(results, open(QOUT / f"cc_m3b_q_{COND}.json", "x", encoding="utf-8"), indent=1, ensure_ascii=False)
(QOUT / f"cc_m3b_q_{COND}.log").write_text("\n".join(log_lines), encoding="utf-8")
