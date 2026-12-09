"""EXE-58 r3 conversion check (no mmap): for every token id used by the D1v2/Q targets (train993 and dev600 gold answers,
normalized as in D1v2), read the BF16 row with plain file IO and compare two FP32 conversions on the SAME bytes:
(a) r3 LazyEmb rule (uint16 << 16 viewed as float32), (b) torch.frombuffer(..., dtype=torch.bfloat16).float().
Also reports finiteness. Reads only train993 lines of the 5000 file and the dev600 records."""
import importlib.util, json, struct
from pathlib import Path
import numpy as np
import torch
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
with open(SNAP / "model.safetensors", "rb") as fh:
    n = struct.unpack("<Q", fh.read(8))[0]; h = json.loads(fh.read(n)); e = h["model.language_model.embed_tokens.weight"]
    base = 8 + n + e["data_offsets"][0]; row = e["shape"][1] * 2
    n_eq, maxd, fin = 0, 0.0, True
    for t in ids:
        fh.seek(base + t * row); b = fh.read(row)
        a = (np.frombuffer(b, dtype=np.uint16).astype(np.uint32) << 16).view(np.float32)
        tt = torch.frombuffer(bytearray(b), dtype=torch.bfloat16).float().numpy()
        n_eq += int(np.array_equal(a, tt)); maxd = max(maxd, float(np.abs(a - tt).max())); fin &= bool(np.isfinite(a).all())
res = {"dtype": e["dtype"], "shape": e["shape"], "n_token_ids": len(ids), "rows_bitwise_equal": n_eq, "max_abs_diff": maxd, "all_finite": fin}
print(res)
json.dump(res, open(Path(__file__).resolve().parent / "embed_equiv_check_r3.json", "w"), indent=1)
