"""EXE-57 M1 post-run validity check (Codex 2eb8a9b): exec M1 source up to the per-item comparator load (unchanged),
check every latent entry has shape [64, 2560] for the used field, refit the two real slot probes at the recorded alpha
(no permutations), check RAW prediction norms finite/positive, scores finite, rank range, gold-class score ties,
reproduction of saved per-item top-1, and comparator array SHA vs the D1v2 record."""
import json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
src = (HERE / "cc_exe57_m1_slot_probe.py").read_text(encoding="utf-8").split("saved = np.load(")[0]
g = {"__file__": str(HERE / "cc_exe57_m1_slot_probe.py"), "__name__": "m1_exec"}
exec(compile(src, "cc_exe57_m1_slot_probe.py(prefix)", "exec"), g)
res = json.load(open(HERE / "cc_exe57_m1_result.json", encoding="utf-8"))
saved = np.load(HERE / "cc_exe57_m1_per_item_top1.npy")
d1sums = {l.split()[1].lstrip("*"): l.split()[0] for l in (HERE.parent / "exe56_d1" / "SHA256SUMS").read_text().splitlines() if l.strip()}
ids = g["tr"] + g["dv"]
out = {"comparator_sha_recorded_in_result": res["d1v2_per_item_sha256"],
       "comparator_sha_in_d1_SHA256SUMS": d1sums.get("cc_exe56_d1_per_item_top1_v2.npy"),
       "shape_check": {}, "features": {}}
out["comparator_sha_match"] = out["comparator_sha_recorded_in_result"] == out["comparator_sha_in_d1_SHA256SUMS"]
for name, field, d in (("Z_slot", "z_star", g["zst"]), ("E_slot", "z_src", g["enc"])):
    shapes = {tuple(d[g["key"](i)][field].shape) for i in ids}
    out["shape_check"][name] = [list(s) for s in shapes]
for k, (name, field) in enumerate((("Z_slot", "z_star"), ("E_slot", "z_src"))):
    Xraw = g["slot_raw"](g["tr"], field); Xd = g["slot_raw"](g["dv"], field)
    mu, sd = Xraw.mean(0), Xraw.std(0) + 1e-8; Xtr = g["std_apply"](Xraw, mu, sd); Xdv = g["std_apply"](Xd, mu, sd)
    a = res["features"][name]["alpha"]; Y = g["Ytr"]
    lam, Q = np.linalg.eigh(g["kern"](Xtr, Xtr)); P = g["kern"](Xdv, Xtr) @ Q @ ((Q.T @ (Y - Y.mean(0))) / (lam + a)[:, None])
    del Xtr, Xdv, Xraw, Xd
    pn = np.linalg.norm(P, axis=1); S = (P / pn[:, None]) @ g["Ccn"].T; gc = g["gold_cls"]
    gs = S[np.arange(len(S)), gc][:, None]; rank = (S >= gs).sum(1) - 1; ties = (S == gs).sum(1) - 1
    t1 = (rank == 0).astype(float)
    out["features"][name] = {"alpha": a, "P_raw_norm_finite": bool(np.isfinite(pn).all()), "P_raw_norm_min": float(pn.min()),
        "P_raw_norm_max": float(pn.max()), "S_finite": bool(np.isfinite(S).all()), "rank_min": int(rank.min()),
        "rank_max": int(rank.max()), "items_with_score_ties_at_gold_class": int((ties > 0).sum()),
        "top1": float(t1.mean()), "top1_matches_saved_npy": bool((t1 == saved[k]).all())}
    print(name, out["features"][name], flush=True)
print({k: v for k, v in out.items() if k != "features"})
json.dump(out, open(HERE / "cc_exe57_m1_validity_check.json", "w", encoding="utf-8"), indent=1)
