"""EXE-56 D1 v1 validity check (Codex 60a4a03): re-run ONLY the v1 data/feature code (exec of v1 source up to the
results block, unchanged), refit the three real probes at the alpha recorded in the v1 result JSON (no permutations),
and check score/norm finiteness, rank range, gold ties, and reproduction of the saved per-item top-1.
Also records target-centering diagnostics (no decision use)."""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
src = (HERE / "cc_exe56_d1_probe_v1.py").read_text(encoding="utf-8").split("results = {")[0]
g = {"__file__": str(HERE / "cc_exe56_d1_probe_v1.py"), "__name__": "v1_exec"}
exec(compile(src, "cc_exe56_d1_probe_v1.py(prefix)", "exec"), g)
res = json.load(open(HERE / "cc_exe56_d1_result_v1.json", encoding="utf-8"))
saved = np.load(HERE / "cc_exe56_d1_per_item_top1_v1.npy")
np_ = g["np"]; Un = g["Un"]; gold_idx = g["gold_idx"]; Ytr = g["Ytr"]; Uemb = g["Uemb"]
out = {"n_train": len(g["tr"]), "n_dev": len(g["dv"]), "features": {}}
muY = Ytr.mean(0)
out["target_diag"] = {
    "norm_mean_Ytr": float(np.linalg.norm(muY)),
    "mean_row_norm_Ytr": float(np.linalg.norm(Ytr, axis=1).mean()),
    "mean_cos_Ytr_rows_to_meanY": float(g["cos_rows"](Ytr, np.tile(muY, (len(Ytr), 1))).mean()),
    "mean_cos_U_to_meanY": float(g["cos_rows"](Uemb, np.tile(muY, (len(Uemb), 1))).mean()),
}
for k, name in enumerate(("Z", "E", "BoW")):
    fn = g["feats"][name]
    Xtr = np.stack([fn(i) for i in g["tr"]]); Xdv = np.stack([fn(i) for i in g["dv"]])
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-8; Xtr = (Xtr - mu) / sd; Xdv = (Xdv - mu) / sd
    a = res["features"][name]["alpha"]
    s, V = g["fit_eig"](Xtr); W = g["ridge_W"](Xtr, Ytr, s, V, a); P = Xdv @ W
    pn = np.linalg.norm(P, axis=1); Pn = P / pn[:, None]; S = Pn @ Un.T
    gs = S[np.arange(len(S)), gold_idx][:, None]; rank = (S >= gs).sum(1) - 1
    ties = (S == gs).sum(1) - 1
    t1 = (rank == 0).astype(float)
    out["features"][name] = {
        "alpha": a, "P_norm_min": float(pn.min()), "P_norm_finite": bool(np.isfinite(pn).all()),
        "S_finite": bool(np.isfinite(S).all()), "S_min": float(S.min()), "S_max": float(S.max()),
        "rank_min": int(rank.min()), "rank_max": int(rank.max()), "n_items_with_gold_ties": int((ties > 0).sum()),
        "mrr_finite": bool(np.isfinite(1.0 / (rank + 1)).all()),
        "top1": float(t1.mean()), "top1_matches_saved_npy": bool((t1 == saved[k]).all()),
        "mean_cos_pred_to_meanY": float(g["cos_rows"](P, np.tile(muY, (len(P), 1))).mean()),
        "train_insample_mean_cos": float(g["cos_rows"](Xtr @ W, Ytr).mean()),
    }
    print(name, out["features"][name], flush=True)
print("target_diag", out["target_diag"])
json.dump(out, open(HERE / "cc_exe56_d1_validity_check_v1.json", "w", encoding="utf-8"), indent=1)
