"""EXE-59 r3 check (Codex e1fc119): for every item whose cut was set by an answer box, verify over ALL later prefixes j > k_cut
that len(decode(G[:j])) > p (so k_cut is the largest prefix within T[:p], not just the first crossing) and that every decoded
prefix is a prefix of T. Reads r2/m3b_sources.json only (generated tokens, no gold). Writes r3_monotonic_check.json (new file)."""
import hashlib, importlib.util, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
P_SELF = Path(r"D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\self_v1.py")
spec = importlib.util.spec_from_file_location("self_v1", P_SELF); s1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s1)
tok = s1.FastRustTokenizerAdapter(Path(r"D:\AI\cts\gemma-4-E4B"))
P = HERE / "r2" / "m3b_sources.json"; OUT = HERE / "r3_monotonic_check.json"
assert not OUT.exists()
src = json.load(open(P, encoding="utf-8")); n_chk = n_pref = 0; bad = []
for k_, v in src.items():
    G, T = v["gen_ids"], v["full_text"]
    assert tok.decode(G) == T
    if not v["has_box"]:
        assert v["k_cut"] == len(G); continue
    p, k = v["p_char"], v["k_cut"]
    for j in range(len(G) + 1):
        d = tok.decode(G[:j]); n_pref += 1
        if not T.startswith(d): bad.append((k_, j, "not prefix")); break
        if j <= k and len(d) > p: bad.append((k_, j, "<=k too long")); break
        if j > k and len(d) <= p: bad.append((k_, j, ">k within p")); break
    n_chk += 1
res = {"sources_sha256": hashlib.sha256(P.read_bytes()).hexdigest(), "items_with_box_checked": n_chk, "prefixes_decoded": n_pref, "violations": bad[:20], "n_violations": len(bad)}
json.dump(res, open(OUT, "x"), indent=1); print(res)
