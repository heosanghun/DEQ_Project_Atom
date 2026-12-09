"""enc_helpers.py - ENC stage-1 r2 (CC 2026-10-27). Minimal stand-in for the /tmp evaluator (g2v12_x8b_latents.py, lost in the
server reboot of 10/26-27): exposes exactly the names info_probe_feat.py / enc_extract_r2.py use, from the persistent canonical sources.
  DATA                     : same constant as scripts/g2v9_train.py
  load_selected_records    : verbatim copy of x8b_runtime.load_selected_records (decodes only the listed ids)
  extract_tensor           : from scripts/g2v3_m3_eval_latents_v2.py (canonical latent key reader)
  load_gemma4_e4b, DEFAULT_PURE_GEMMA_SNAPSHOT : canonical loader / snapshot constant
No training, no writes."""
import json, sys
sys.path.insert(0, "/home/shoon/cts_e1_s5"); sys.path.insert(0, "/home/shoon/cts_e1_s5/scripts")
from g2v3_m3_full_train import DEFAULT_PURE_GEMMA_SNAPSHOT  # noqa: E402
from g2v3_m3_eval_latents_v2 import extract_tensor  # noqa: E402,F401
from cts.model.gemma_loader import load_gemma4_e4b  # noqa: E402,F401

DATA = "/home/shoon/cts_e1_s5/data/stage2/math_train_prompts_5000.jsonl"


def load_selected_records(path, ids):
    """Preserve legacy nonblank-row indices; decode only authorized items."""
    wanted = set(ids)
    if not wanted or any(not isinstance(q, int) or q < 0 for q in wanted):
        raise ValueError('invalid selected ids')
    rows = {}
    index = 0
    with open(path, encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            if index in wanted:
                rows[index] = json.loads(line)
            index += 1
            if len(rows) == len(wanted):
                break
    if set(rows) != wanted:
        raise ValueError('missing selected records')
    return rows
