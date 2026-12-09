"""EXE-59 M3b stage 0 (CPU, no model): build the self-solution sources fixed in the prereg §3.
For every train993 and dev600 item: verify the generation-time prompt ids (self_v1.build_prompt_ids, prompt_mode full) against the
jsonl prompt_ids_sha256, decode generated_token_ids with the generation tokenizer, find the first non-empty answer box
(regex \\boxed\{(?!\})) in the decoded text T, and cut at the largest token prefix whose decoded text length <= its start p
(no box -> keep everything). Asserts that every decoded prefix used is a prefix of T. Does NOT read gold answers.
Output (new files only): m3b_sources.json {"q%04d": {split, prompt_ids, gen_ids, k_cut, n_gen, has_box, p_char,
cut_text, full_text, ctx_cut, ctx_full}} + m3b_sources_stats.json. ctx_* = problem text + "\n\n" + decoded solution part
(used as the DEQ Phi context and as the BoW text)."""
import hashlib, importlib.util, json, re, sys
from pathlib import Path

INBOX = Path(r"D:\AI\CTS_file\INBOX")
P_SELF = INBOX / "20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP" / "self_v1.py"
P_TRAIN_IDS = Path(r"D:\AI\cts\configs\s7_train_993.json")
P_5000 = Path(r"D:\AI\cts\data\stage2\math_train_prompts_5000.jsonl")
P_DEV = INBOX / "20261020-0750-pkg-b" / "data" / "dev600_records.jsonl"
P_GEN_TR = INBOX / "20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN" / "gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl"
P_GEN_DV = INBOX / "20261112-AG-exe55-STATUS-3-STAGE3-EVAL" / "gen_row7_R_none_seed2047_full_stage3_self_v1_part2.jsonl"
SHA_GEN_TR = "a136528d699441ae58c2eaf485247358fd95f61f1b0ad4814929d2b48174d0c8"
SHA_GEN_DV = "41ea73b4a93e496793fcaecc6608c64079c9a1abe56cb87c5b0ec85befe8306a"
TOK_DIR = Path(r"D:\AI\cts\gemma-4-E4B")
OUT = Path(__file__).resolve().parent
BOX_RX = re.compile(r"\\boxed\{(?!\})")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


spec = importlib.util.spec_from_file_location("self_v1", P_SELF); s1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s1)
out_src, out_stats = OUT / "m3b_sources.json", OUT / "m3b_sources_stats.json"
for o in (out_src, out_stats):
    if o.exists():
        raise FileExistsError(o)
assert sha(P_GEN_TR) == SHA_GEN_TR and sha(P_GEN_DV) == SHA_GEN_DV
tok = s1.FastRustTokenizerAdapter(TOK_DIR)
tr_ids = [int(x) for x in json.load(open(P_TRAIN_IDS, encoding="utf-8"))]
recs = {q: r for q, r in s1.load_authorized_records(P_5000, tr_ids).items()}  # train993 lines only
dev = {}
for line in open(P_DEV, encoding="utf-8"):
    r = json.loads(line); dev[int(r["id"])] = r
assert not (set(recs) & set(dev)) and len(recs) == 993 and len(dev) == 600
gens = {}
for split, p, ids in (("train", P_GEN_TR, tr_ids), ("dev", P_GEN_DV, sorted(dev))):
    by_id, meta = s1.load_pure_generation_jsonl(p, ids)
    assert meta["missing_expected_ids_count"] == 0 and len(by_id) == len(ids), meta
    for q, o in by_id.items():
        gens[q] = (split, o)

src, n_box, n_cut_tok, lens_cut = {}, {"train": 0, "dev": 0}, [], []
for q in sorted(gens):
    split, o = gens[q]
    prob = (recs if split == "train" else dev)[q]["prompt"]
    pids = s1.build_prompt_ids(tok, prob, "full")
    assert s1.token_hash(pids) == o["prompt_ids_sha256"], f"prompt sha {q}"
    gen = [int(x) for x in o["generated_token_ids"]]
    T = tok.decode(gen)
    m = BOX_RX.search(T)
    if m is None:
        k, p_char = len(gen), None
    else:
        p_char = m.start(); k = 0
        while k < len(gen):
            d = tok.decode(gen[: k + 1])
            assert T.startswith(d), f"prefix {q} k {k + 1}"
            if len(d) > p_char:
                break
            k += 1
        n_box[split] += 1
    cut = tok.decode(gen[:k])
    assert T.startswith(cut) and BOX_RX.search(cut) is None, f"cut {q}"
    src[f"q{q:04d}"] = {"split": split, "prompt_ids": pids, "gen_ids": gen, "k_cut": k, "n_gen": len(gen), "has_box": m is not None,
                        "p_char": p_char, "cut_text": cut, "full_text": T, "ctx_cut": prob + "\n\n" + cut, "ctx_full": prob + "\n\n" + T}
    n_cut_tok.append(len(gen) - k); lens_cut.append(k)

with open(out_src, "x", encoding="utf-8") as f:
    json.dump(src, f)
med = lambda v: sorted(v)[len(v) // 2]
stats = {"n_items": len(src), "n_train": sum(v["split"] == "train" for v in src.values()), "n_dev": sum(v["split"] == "dev" for v in src.values()),
         "has_box": n_box, "removed_tokens_total": sum(n_cut_tok), "cut_len_median": med(lens_cut), "cut_len_min": min(lens_cut),
         "n_cut_len_zero": sum(x == 0 for x in lens_cut),
         "inputs_sha256": {"self_v1.py": sha(P_SELF), "gen_train": SHA_GEN_TR, "gen_dev": SHA_GEN_DV, "dev600_records.jsonl": sha(P_DEV),
                           "s7_train_993.json": sha(P_TRAIN_IDS), "tokenizer.json": sha(TOK_DIR / "tokenizer.json"),
                           "math_train_prompts_5000.jsonl (whole-file hash; only train993 lines parsed)": sha(P_5000), "self": sha(__file__)},
         "out_sha256": sha(out_src)}
with open(out_stats, "x", encoding="utf-8") as f:
    json.dump(stats, f, indent=1)
print(json.dumps({k: v for k, v in stats.items() if k != "inputs_sha256"}))
