"""EXE-56 D1v2 post-run validity check (Codex 2a5563c): exec v2 source up to the results block (unchanged), refit the
three real probes at the alpha in the v2 result JSON (no permutations). Checks RAW norm finiteness (not only normalized
values), score finiteness, rank range, remaining score ties at the gold class (distinct from byte-identical classes),
and reproduction of the saved per-item top-1."""
import json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
src = (HERE / "cc_exe56_d1_probe_v2.py").read_text(encoding="utf-8").split("results = {")[0]
g = {"__file__": str(HERE / "cc_exe56_d1_probe_v2.py"), "__name__": "v2_exec"}
exec(compile(src, "cc_exe56_d1_probe_v2.py(prefix)", "exec"), g)
res = json.load(open(HERE / "cc_exe56_d1_result_v2.json", encoding="utf-8"))
saved = np.load(HERE / "cc_exe56_d1_per_item_top1_v2.npy")
Ytr, Cc, Ccn, gold_cls = g["Ytr"], g["Cc"], g["Ccn"], g["gold_cls"]
cn = np.linalg.norm(Cc, axis=1)
out = {"candidate_class_raw_norm": {"finite": bool(np.isfinite(cn).all()), "min": float(cn.min()), "max": float(cn.max())},
       "n_classes": int(len(Ccn)), "dev_items_gold_class_shared_bytes": int(res["dev_items_gold_class_shared"]), "features": {}}
for k, name in enumerate(("Z", "E", "BoW")):
    fn = g["feats"][name]
    Xraw = np.stack([fn(i) for i in g["tr"]]).astype(np.float64); Xd = np.stack([fn(i) for i in g["dv"]]).astype(np.float64)
    mu, sd = Xraw.mean(0), Xraw.std(0) + 1e-8; Xtr = (Xraw - mu) / sd; Xdv = (Xd - mu) / sd
    a = res["features"][name]["alpha"]; s, V = np.linalg.eigh(Xtr.T @ Xtr)
    P = (Xdv @ V) @ ((V.T @ Xtr.T @ (Ytr - Ytr.mean(0))) / (s + a)[:, None])
    pn = np.linalg.norm(P, axis=1); S = (P / pn[:, None]) @ Ccn.T
    gs = S[np.arange(len(S)), gold_cls][:, None]; rank = (S >= gs).sum(1) - 1; ties = (S == gs).sum(1) - 1
    t1 = (rank == 0).astype(float)
    out["features"][name] = {"alpha": a, "P_raw_norm_finite": bool(np.isfinite(pn).all()), "P_raw_norm_min": float(pn.min()),
        "P_raw_norm_max": float(pn.max()), "P_abs_max": float(np.abs(P).max()), "S_finite": bool(np.isfinite(S).all()),
        "rank_min": int(rank.min()), "rank_max": int(rank.max()), "items_with_score_ties_at_gold_class": int((ties > 0).sum()),
        "top1": float(t1.mean()), "top1_matches_saved_npy": bool((t1 == saved[k]).all())}
    print(name, out["features"][name], flush=True)
print("classes", out["candidate_class_raw_norm"])
json.dump(out, open(HERE / "cc_exe56_d1_validity_check_v2.json", "w", encoding="utf-8"), indent=1)
