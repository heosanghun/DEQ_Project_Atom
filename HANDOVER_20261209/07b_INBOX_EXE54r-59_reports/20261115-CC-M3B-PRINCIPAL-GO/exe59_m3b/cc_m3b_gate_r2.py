"""EXE-59 r2 (Codex 4548f51 item 2): input linkage - every q JSON must carry the same m3b_sources SHA; the E_cut file
evaluated must be the memo C1 and C2 were built from (meta_C1 e_cut_sha256 = meta_C2 enc31_sha256 = E_cut features_file SHA);
candidate latents SHA = its meta out_sha256. Any failed check aborts without a gate file (= invalid evaluation, recorded as such).
Usage: python cc_m3b_gate.py <q_out_dir> <m3b_sources.json> <meta_C1.json> <meta_C2.json|->
EXE-59 M3b gate Q_b (PREREG EXE-261115-59 §5) from the per-item arrays written by cc_m3b_q_eval.py.
Usage: python cc_m3b_gate.py <q_out_dir> <m3b_sources.json>
Per candidate c in (C1, C2) [a missing C2 is reported as not run]:
  q1 = top1(c) > own permutation [189] (from c's JSON)
  q2 = lower(c - BoW_cut) > 0        q3 = lower(c - E_cut) > 0        pass = q1 and q2 and q3
Paired bootstrap B 10,000, Random(2026) restarted per contrast, [250, 9749] (same draws as D1v2/M1/EXE-58).
Report only (no gate): C2 - C1; contrasts vs E_full, BoW_full and the saved D1v2 prompt-only E / BoW; the same contrasts on the
pure-wrong subset (EXE-55 server canonical row1_pure lenient = 0, c73ee950...); counts by has_box; leakage audit (normalized dev
gold string occurs in the normalized cut text). Every JSON's name, per-item SHA and dev order hash are checked."""
import hashlib, importlib.util, json, random, sys
from pathlib import Path
import numpy as np

QOUT = Path(sys.argv[1]); P_SRC = Path(sys.argv[2]); P_M1 = Path(sys.argv[3]); P_M2 = None if sys.argv[4] == "-" else Path(sys.argv[4])
INBOX = Path(r"D:\AI\CTS_file\INBOX")
P_SELF = INBOX / "20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP" / "self_v1.py"
P_DEV = INBOX / "20261020-0750-pkg-b" / "data" / "dev600_records.jsonl"
P_GRADE = INBOX / "20261112-AG-exe55-STATUS-3-STAGE3-EVAL" / "grade_out_17rows_dev600_exe55_server_linux_v1.json"
SHA_GRADE = "c73ee9501ca2b367ad454e8774d94f2d690ee5d6b487f0db8f2dfed40cbb9689"
P_D1 = INBOX / "20261025-0210-CC-x8a-rootcause" / "exe56_d1" / "cc_exe56_d1_per_item_top1_v2.npy"
OUT = QOUT / "cc_m3b_gate.json"
assert not OUT.exists(), f"refusing to overwrite {OUT}"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
spec = importlib.util.spec_from_file_location("self_v1", P_SELF); s1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s1)


def norm_ans(s):  # identical to D1v2 / q_eval
    s = "".join(s.split())
    for t in ("\\left", "\\right", "\\!", "\\,"):
        s = s.replace(t, "")
    return s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")


J, P = {}, {}
for c in ("C1", "C2", "E_cut", "E_full", "BoW_cut", "BoW_full"):
    f = QOUT / f"cc_m3b_q_{c}.json"
    if not f.exists():
        assert c == "C2", f"missing required {f}"
        continue
    j = json.load(open(f, encoding="utf-8")); assert j["condition"] == c, (c, j["condition"])
    a = QOUT / f"cc_m3b_q_{c}.per_item.npy"; assert sha(a) == j["per_item_npy_sha256"], f"{c} per-item SHA"
    J[c] = j; P[c] = np.load(a); assert P[c].shape == (600,)
assert len({j["dev_order_sha256"] for j in J.values()}) == 1, "dev order differs"
assert all(j["inputs_sha256"]["m3b_sources.json"] == sha(P_SRC) for j in J.values()), "sources file differs between evaluations"
M = {"C1": json.load(open(P_M1, encoding="utf-8"))}
if P_M2: M["C2"] = json.load(open(P_M2, encoding="utf-8"))
assert set(M) == {c for c in ("C1", "C2") if c in J}, "meta files do not match the evaluated candidates"
ecut = J["E_cut"]["inputs_sha256"]["features_file"]
assert M["C1"]["e_cut_sha256"] == ecut and M["C1"]["sources_sha256"] == sha(P_SRC) and M["C1"]["ctx_field"] == "ctx_cut", "C1 linkage"
assert "C2" not in M or (M["C2"]["enc31_sha256"] == ecut and M["C2"]["sources_sha256"] == sha(P_SRC) and M["C2"]["ctx_field"] == "ctx_cut"), "C2 linkage"
for c, m in M.items():
    assert J[c]["latents_sha256"] == m["out_sha256"] and J[c]["meta_sha256"] == sha(P_M1 if c == "C1" else P_M2), f"{c} latents/meta SHA"
d1 = np.load(P_D1); P["D1v2_E_prompt"], P["D1v2_BoW_prompt"] = d1[1], d1[2]


def boot(a, b, B=10000):
    n = len(a); d = a - b; rng = random.Random(2026); bs = []
    for _ in range(B):
        idx = rng.choices(range(n), k=n); bs.append(d[idx].mean())
    bs.sort(); return [round(float(d.mean()), 6), round(float(bs[250]), 6), round(float(bs[9749]), 6)]


res = {"version": "EXE59-gate-r2", "e_cut_sha256": ecut, "meta_sha256": {c: J[c]["meta_sha256"] for c in M}, "sources_sha256": sha(P_SRC), "dev_order_sha256": J["C1"]["dev_order_sha256"],
       "counts_top1": {k: int(v.sum()) for k, v in P.items()}, "gate": {}, "report": {}}
for c in ("C1", "C2"):
    if c not in J:
        res["gate"][c] = "not run"; continue
    f = J[c]["features"]["N"]
    q1 = f["top1"] > f["null_p95_idx189"]; c_b = boot(P[c], P["BoW_cut"]); c_e = boot(P[c], P["E_cut"])
    res["gate"][c] = {"top1_count": f["top1_count"], "null_p95_idx189": f["null_p95_idx189"], "q1": bool(q1),
                      f"{c} - BoW_cut": c_b, "q2": c_b[1] > 0, f"{c} - E_cut": c_e, "q3": c_e[1] > 0, "pass": bool(q1 and c_b[1] > 0 and c_e[1] > 0)}
rep = {}
for c in [x for x in ("C1", "C2") if x in J]:
    for b in ("E_full", "BoW_full", "D1v2_E_prompt", "D1v2_BoW_prompt"):
        rep[f"{c} - {b}"] = boot(P[c], P[b])
if "C2" in J:
    rep["C2 - C1"] = boot(P["C2"], P["C1"])
rep["E_cut - BoW_cut"] = boot(P["E_cut"], P["BoW_cut"])
res["report"]["contrasts_all600"] = rep
# pure-wrong subset (dev order = sorted dev ids with gold, as in q_eval; all 600 dev items have gold)
assert sha(P_GRADE) == SHA_GRADE
g = json.load(open(P_GRADE, encoding="utf-8"))["row1_pure_seed2047"]
dev = {}
for line in open(P_DEV, encoding="utf-8"):
    r = json.loads(line); dev[int(r["id"])] = r
dv = sorted(dev); assert len(dv) == 600 and hashlib.sha256(json.dumps(dv).encode()).hexdigest() == res["dev_order_sha256"], "dev order"
wrong = np.array([g[str(q)][1] == 0 for q in dv]); res["report"]["pure_lenient_correct"] = int((~wrong).sum())
sub = {}
for c in [x for x in ("C1", "C2") if x in J]:
    for b in ("BoW_cut", "E_cut"):
        sub[f"{c} - {b} | pure-wrong"] = boot(P[c][wrong], P[b][wrong])
res["report"]["pure_wrong_subset"] = {"n": int(wrong.sum()), "counts_top1": {k: int(v[wrong].sum()) for k, v in P.items()}, "contrasts": sub}
src = json.load(open(P_SRC, encoding="utf-8"))
hb = np.array([src[f"q{q:04d}"]["has_box"] for q in dv])
res["report"]["by_has_box"] = {"n_has_box": int(hb.sum()), "counts_top1_has_box": {k: int(v[hb].sum()) for k, v in P.items()},
                                "counts_top1_no_box": {k: int(v[~hb].sum()) for k, v in P.items()}}
leak = [norm_ans(s1.gold_answer(dev[q]["solution"])) in norm_ans(src[f"q{q:04d}"]["cut_text"]) for q in dv]
res["report"]["leak_audit_gold_string_in_cut_text"] = int(sum(leak))
res["inputs_sha256"] = {"grade": SHA_GRADE, "d1v2_per_item": sha(P_D1), "self": sha(__file__),
                        **{f"q_{c}.json": sha(QOUT / f"cc_m3b_q_{c}.json") for c in J}}
json.dump(res, open(OUT, "x", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(res["gate"], ensure_ascii=False)); print(json.dumps(res["counts_top1"]))
