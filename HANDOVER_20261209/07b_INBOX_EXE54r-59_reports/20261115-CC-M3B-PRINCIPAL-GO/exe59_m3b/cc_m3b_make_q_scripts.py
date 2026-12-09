"""EXE-59: derive cc_m3b_q_eval.py from the EXE-58 Q evaluator r3 (cc_m3alite_q_eval.py, LazyEmb) by asserted replacements.
The probe procedure (data, targets, classes, folds, selector, retrieval, permutations, bootstrap) is unchanged; only the feature
source and the output names change. New files only."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\exe58_m3alite\cc_m3alite_q_eval.py")
s = SRC.read_text(encoding="utf-8")


def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:80], s.count(old))
    s = s.replace(old, new)


rep('"""EXE-58 M3a-lite gate Q evaluation', '"""EXE-59 M3b probe evaluation (PREREG EXE-261115-59 §5), derived from cc_m3alite_q_eval.py r3. Usage:\n'
    '  python cc_m3b_q_eval.py <NAME> <features.pt|-> <meta.json|-> <out_dir> <m3b_sources.json>\n'
    '  NAME C1 / C2 = candidates (latents z_star mean; meta required; 200 permutations for q1)\n'
    '  NAME E_cut / E_full = memo files from cc_m3b_enc.py (z_star = z_src; no permutations)\n'
    '  NAME BoW_cut / BoW_full = mean input embedding of sources ctx_cut / ctx_full text (features \'-\'; no permutations)\n'
    '  NAME REG = zstar31_a regression (must reproduce D1v2 Z; 200 permutations)\n'
    'Gate q1-q3 is computed by cc_m3b_gate.py from these per-item arrays. Original docstring follows.\nEXE-58 M3a-lite gate Q evaluation')
rep('COND = sys.argv[1]; assert COND in ("L0", "L1", "L2", "REG")\nP_ZST = Path(sys.argv[2]); P_META = sys.argv[3]; QOUT = Path(sys.argv[4])\n'
    'assert (COND == "REG") == (P_META == "-"), "meta \'-\' only for the D1v2 regression run (COND REG)"\n',
    'COND = sys.argv[1]; assert COND in ("C1", "C2", "REG", "E_cut", "E_full", "BoW_cut", "BoW_full")\n'
    'IS_BOW = COND.startswith("BoW_"); P_ZST = None if IS_BOW else Path(sys.argv[2]); P_META = sys.argv[3]; QOUT = Path(sys.argv[4])\n'
    'P_SRC = Path(sys.argv[5]); DO_PERM = COND in ("C1", "C2", "REG")\n'
    'assert (sys.argv[2] == "-") == IS_BOW, "features file \'-\' only for BoW_*"\n'
    'assert (COND in ("C1", "C2")) == (P_META != "-"), "meta required for candidates only"\n')
rep('QOUT.glob(f"cc_m3alite_q_{COND}.*")', 'QOUT.glob(f"cc_m3b_q_{COND}.*")')
rep('"enc31_a.pt": P_ENC, "zstar31_a.pt": P_ZST,', '"enc31_a.pt": P_ENC, "features_file": (P_ZST if P_ZST else P_SRC), "m3b_sources.json": P_SRC,')
rep('zst = torch.load(P_ZST, map_location="cpu", weights_only=False)\n',
    'zst = torch.load(P_ZST, map_location="cpu", weights_only=False) if P_ZST else None\n'
    'SRC = json.load(open(P_SRC, encoding="utf-8"))\n')
rep('assert {key(i) for i in all_ids} == set(enc) == set(zst), "latent keys != train993 U dev600"',
    'assert {key(i) for i in all_ids} == set(enc) == set(SRC) and (zst is None or set(zst) == set(enc)), "keys != train993 U dev600"')
rep('has_src = isinstance(zst[key(tr[0])], dict)', 'has_src = zst is not None and isinstance(zst[key(tr[0])], dict)')
rep('    "Z": lambda i: zst[key(i)]["z_star"].float().mean(0).numpy(),\n',
    '    "Z": (lambda i: bag(SRC[key(i)]["ctx_" + COND.split("_")[1]])) if IS_BOW else (lambda i: zst[key(i)]["z_star"].float().mean(0).numpy()),\n')
rep('lat_sha = sha(P_ZST)\nif COND != "REG":', 'lat_sha = sha(P_ZST) if P_ZST else "BoW:" + sha(P_SRC)\nif P_META != "-":')
rep('"version": "EXE58-Q-r2"', '"version": "EXE59-Qb-r1 (from EXE58 q_eval r3)"')
rep('for _ in range(N_PERM):', 'for _ in range(N_PERM if DO_PERM else 0):')
rep('nulls = sorted(null)\n', 'nulls = sorted(null) if null else [float("nan")] * 200\nif not null: null = [float("nan")]\n')
rep('np.save(QOUT / f"cc_m3alite_q_{COND}.per_item.npy", per_item["N"])\nresults["per_item_npy_sha256"] = sha(QOUT / f"cc_m3alite_q_{COND}.per_item.npy")\n'
    'json.dump(results, open(QOUT / f"cc_m3alite_q_{COND}.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)\n'
    '(QOUT / f"cc_m3alite_q_{COND}.log")',
    'results["Q_vs_D1v2_prompt_baselines_REPORT_ONLY"] = results.pop("Q")\n'
    'np.save(QOUT / f"cc_m3b_q_{COND}.per_item.npy", per_item["N"])\nresults["per_item_npy_sha256"] = sha(QOUT / f"cc_m3b_q_{COND}.per_item.npy")\n'
    'json.dump(results, open(QOUT / f"cc_m3b_q_{COND}.json", "x", encoding="utf-8"), indent=1, ensure_ascii=False)\n'
    '(QOUT / f"cc_m3b_q_{COND}.log")')
out = HERE / "cc_m3b_q_eval.py"
if out.exists():
    raise FileExistsError(out)
out.write_text(s, encoding="utf-8")
print("wrote", out)
