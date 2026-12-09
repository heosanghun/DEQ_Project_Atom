"""EXE-58 r3 equivalence check: in a fresh process with nothing else loaded, compare the full embed_tokens path
(f.get_tensor(...).float().numpy()) with row-wise get_slice access for every token id used by the D1v2/Q targets
(train993 gold answers and dev600 gold answers, normalized as in D1v2). Reports max |diff| and exact-equality count.
Reads only train993 lines of the 5000 file and the dev600 records."""
import importlib.util, json
from pathlib import Path
import numpy as np
from safetensors import safe_open
from tokenizers import Tokenizer

INBOX = Path(r"D:\AI\CTS_file\INBOX")
P_SELF = INBOX / "20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP" / "self_v1.py"
P_TRAIN_IDS = Path(r"D:\AI\cts\configs\s7_train_993.json")
P_5000 = Path(r"D:\AI\cts\data\stage2\math_train_prompts_5000.jsonl")
P_DEV = INBOX / "20261020-0750-pkg-b" / "data" / "dev600_records.jsonl"
SNAP = Path(r"D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377")
spec = importlib.util.spec_from_file_location("self_v1", P_SELF); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def norm_ans(s):
    s = "".join(s.split())
    for t in ("\\left", "\\right", "\\!", "\\,"):
        s = s.replace(t, "")
    return s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")


tset = set(int(x) for x in json.load(open(P_TRAIN_IDS, encoding="utf-8")))
sols = []
with open(P_5000, encoding="utf-8") as f:
    for i, line in enumerate(f):
        if i in tset:
            sols.append(json.loads(line).get("solution"))
for line in open(P_DEV, encoding="utf-8"):
    sols.append(json.loads(line).get("solution"))
tok = Tokenizer.from_file(str(SNAP / "tokenizer.json"))
ids = set()
for s in sols:
    g = m.gold_answer(s) if isinstance(s, str) else None
    if g:
        ids.update(tok.encode(norm_ans(g), add_special_tokens=False).ids)
ids = sorted(ids)
name = "model.language_model.embed_tokens.weight"
with safe_open(str(SNAP / "model.safetensors"), "pt") as f:
    sl = f.get_slice(name)
    lazy = np.stack([sl[t:t + 1].float().numpy()[0] for t in ids])
with safe_open(str(SNAP / "model.safetensors"), "pt") as f:
    full = f.get_tensor(name).float().numpy()[ids]
eq = int((lazy == full).all(axis=1).sum())
res = {"n_token_ids": len(ids), "rows_bitwise_equal": eq, "max_abs_diff": float(np.abs(lazy - full).max())}
print(res)
json.dump(res, open(Path(__file__).resolve().parent / "embed_equiv_check.json", "w"), indent=1)
