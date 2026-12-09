#!/usr/bin/env python3
"""Step 3T Self-Target Policy Builder & NLL/Generation Helper (`self_v1`, per CC `EXE-261109-55-SELF-TARGET-STEP3T.md` `c50b5c3`).

Implements `EXE-261109-55-SELF-TARGET-STEP3T.md` (`c50b5c3`) and addresses Codex audit `f25a744`:
  - Preserves `INBOX/20261031-AG-step3s-prep4/solution_v1.py` (`5e198097...`) and
    `INBOX/20261030-AG-exe52-local/answer_only_v2.py` (`90f21335...`) untouched.
  - Follows the exact X5 target construction, separate tokenization, budget truncation (`gen_budget = 480`),
    and answer-box weighting (`answer_weight = 5.0`) rules in `scripts/g2v10_train.py`
    (`SHA256: 48b71ffb94263284f611a35ce4a58bc9fb7609d9b74c18fe31cc95c8c3afe48f`):
      * `g2v10_train.py:32-33`: `BOX = "\\boxed{"`, `CONNECTOR = "\\n\\nTherefore, the final answer is "`
        (per `EXE-261109-55` §3.2 line 46, X5 source code string takes precedence over prose example).
      * `g2v10_train.py:67-75` & `122-123`: `finished = r.get("stop_id") is not None`;
        `sp = last_boxed_span(own) if finished else None`. Only a finished generation with a complete
        `\\boxed{...}` span takes `mode = "replaced"` (`pre = own[:sp[0]]`, `box = f"\\boxed{{{gold}}}"`,
        `post = own[sp[1]:]`); otherwise `mode = "appended"` (`pre = own.rstrip() + CONNECTOR`,
        `box = f"\\boxed{{{gold}}}"`, `post = "."`).
      * `g2v10_train.py:125-146`: `pre`, `box`, and `post` are tokenized separately (`add_special_tokens=False`),
        with `[eos_token_id]` (`1`) appended to `ids_post`. When `len(ids_pre) + len(ids_box) + len(ids_post) > 480`,
        truncates the tail of `ids_pre` to `keep = max(0, 480 - len(conn_ids) - len(ids_box) - len(dot_ids))`,
        sets `ids_pre = ids_pre[:keep] + conn_ids` and `ids_post = dot_ids`, marks `budget_truncated = True`,
        and converts `mode` from `"replaced"` to `"appended"` if needed.
      * `g2v10_train.py:144-145` & `195`: `s_w = [1.0]*len(ids_pre) + [5.0]*len(ids_box) + [1.0]*len(ids_post)`,
        `s_ans = [False]*len(ids_pre) + [True]*len(ids_box) + [False]*len(ids_post)`. Weight `5.0` covers the full
        `ids_box` token span (`\\boxed{` + `gold` + `}`), normalized by `w[sup].sum()`.
  - Explicitly separates record-level exclusions and sample-level checks per Codex audit `f25a744` line 17:
      (1) `excluded_no_gold_box_ids` (`gold_answer(solution) is None`, `g2v10_train.py:114-116`, `EXE-261109-55` §3.5),
      (2) `excluded_missing_pure_gen_ids` (`q not in pure_map or not own`, `g2v10_train.py:118-120`),
      (3) `excluded_box_exceeds_budget_ids` (`not ids_box or len > gen_budget`, `g2v10_train.py:141-142`),
      (4) `excluded_seq_truncation_ids` (`len(prompt_ids) + len(target_ids) > max_seq_len`, `g2v10_train.py:174-182`).
"""
from __future__ import annotations

import argparse
import datetime
import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, Optional

FMT_INSTR = "Put your final answer within \\boxed{}."
DEFAULT_EOS_TOKEN_ID = 1
EOS_STOP_IDS = {1, 106}
BOX = "\\boxed{"
# Cited per EXE-261109-55 §3.2 line 46: scripts/g2v10_train.py (48b71ffb...) line 33
CONNECTOR = "\n\nTherefore, the final answer is "
TARGET_POLICY_NAME = "self_v1"
# Cited per EXE-261109-55 §3.3 lines 47-49: scripts/g2v10_train.py (48b71ffb...) line 215
DEFAULT_MAX_TRAIN_TARGET_TOKENS = 480  # Excludes prefix, INCLUDES EOS (`gen_budget = 480`)
# Cited per EXE-261109-55 §3.4 line 50: scripts/g2v10_train.py (48b71ffb...) line 218
DEFAULT_ANSWER_WEIGHT = 5.0

EXPECTED_TRAIN_ORDER_SHA = "3088a153f1d7ffabf77423a9354cd97795b9dae2daa7f429255bacfd4293784c"
EXPECTED_DEV_ORDER_SHA = "6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c"
EXPECTED_DATA_JSONL_SHA = "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df"
EXPECTED_ANSWER_ONLY_V2_SHA = "90f21335d1b7e158ade1ce001961ce94ef2c7d36d40b921be960a6a414ae7458"
EXPECTED_SOLUTION_V1_SHA = "5e1980978d6ed03952dd1ae1a91766b9badddffdcb9ce0a5e5542453d0792bf1"
EXPECTED_G2V3_M3_TRAIN_SHA = "36e0f18addc8d46f6d8bf376cd95e89cf9eb75a1f15c4e8b714141efe5a49c99"
EXPECTED_G2V10_X5_TRAIN_SHA = "48b71ffb94263284f611a35ce4a58bc9fb7609d9b74c18fe31cc95c8c3afe48f"
EXPECTED_DEV_PURE_SEED2047_GEN_SHA = "ccaeb0399652067c3b076c0387ea5c7924904c2ea9f20f4376fcc2c7c9b8284b"

ALLOWED_TOKENIZER_JSON_SHAS = {
    "cc8d3a0ce36466ccc1278bf987df5f71db1719b9ca6b4118264f45cb627bfe0f",  # gemma-4-E4B-it / local PC
    "12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6",  # server snapshot 58c4d7b5...
}
ALLOWED_TOKENIZER_CONFIG_SHAS = {
    "97af7f9a43d9c26b4ae9558b39c2d6ffed60b9869f2cf2b9a5282b05c6dac67c",  # gemma-4-E4B-it / local PC
    "6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060",  # server snapshot 58c4d7b5...
}


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_text(s: str) -> str:
    return sha256_bytes(s.encode("utf-8"))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def token_hash(ids: list[int]) -> str:
    return hashlib.sha256(json.dumps([int(x) for x in ids], separators=(",", ":")).encode("utf-8")).hexdigest()


def load_module_from_path(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FastRustTokenizerAdapter:
    """Lightweight CPU tokenizer wrapper around `tokenizers.Tokenizer` matching Gemma-4 AutoTokenizer."""

    def __init__(self, tok_dir: Path) -> None:
        from tokenizers import Tokenizer

        self.tok_dir = Path(tok_dir).resolve()
        self.name_or_path = str(self.tok_dir)
        self._tok = Tokenizer.from_file(str(self.tok_dir / "tokenizer.json"))
        self.eos_token_id = DEFAULT_EOS_TOKEN_ID
        self.bos_token = "<bos>"

    def apply_chat_template(
        self,
        messages: list[dict[str, str]],
        tokenize: bool = False,
        add_generation_prompt: bool = True,
    ) -> str:
        if tokenize:
            raise ValueError("FastRustTokenizerAdapter only supports tokenize=False")
        parts = [self.bos_token]
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            if role == "user":
                parts.append(f"<|turn>user\n{content}<turn|>\n")
            elif role == "model":
                parts.append(f"<|turn>model\n{content}<turn|>\n")
            else:
                raise ValueError(f"Unsupported role: {role}")
        if add_generation_prompt:
            parts.append("<|turn>model\n")
        return "".join(parts)

    def encode(self, text: str, add_special_tokens: bool = False) -> list[int]:
        return [int(x) for x in self._tok.encode(text, add_special_tokens=add_special_tokens).ids]

    def encode_with_offsets(self, text: str, add_special_tokens: bool = False) -> tuple[list[int], list[tuple[int, int]]]:
        enc = self._tok.encode(text, add_special_tokens=add_special_tokens)
        return [int(x) for x in enc.ids], [(int(a), int(b)) for a, b in enc.offsets]

    def decode(self, ids: list[int], skip_special_tokens: bool = True) -> str:
        return self._tok.decode([int(x) for x in ids], skip_special_tokens=skip_special_tokens)


def verify_tokenizer_and_eos(
    tok: Any,
    fallback_tok_dir: Optional[Path] = None,
    allow_custom_smoke_tok: bool = False,
) -> dict[str, Any]:
    """Assert `int(tok.eos_token_id) == 1` and hash the actual loaded tokenizer directory files."""
    eos_id = getattr(tok, "eos_token_id", None)
    if eos_id is None or int(eos_id) != DEFAULT_EOS_TOKEN_ID:
        raise RuntimeError(
            f"[H3_EOS_MISMATCH] tok.eos_token_id={eos_id!r} != expected {DEFAULT_EOS_TOKEN_ID}"
        )

    actual_path_str = getattr(tok, "name_or_path", None) or getattr(tok, "init_kwargs", {}).get("name_or_path", None)
    resolved_dir: Optional[Path] = None
    if actual_path_str and Path(str(actual_path_str)).is_dir():
        resolved_dir = Path(str(actual_path_str)).resolve()
    elif fallback_tok_dir is not None and Path(fallback_tok_dir).is_dir():
        resolved_dir = Path(fallback_tok_dir).resolve()

    if resolved_dir is None:
        if allow_custom_smoke_tok:
            return {"eos_token_id": int(eos_id), "resolved_tokenizer_dir": "in_memory_cpu_smoke_tokenizer"}
        raise FileNotFoundError(
            f"[H3_TOKENIZER_DIR_MISSING] Could not resolve loaded tokenizer directory from tok.name_or_path={actual_path_str!r} "
            f"or fallback_tok_dir={fallback_tok_dir!r}"
        )

    tj = resolved_dir / "tokenizer.json"
    tc = resolved_dir / "tokenizer_config.json"
    if not tj.exists() or not tc.exists():
        raise FileNotFoundError(
            f"[H3_TOKENIZER_FILES_MISSING] Required tokenizer.json or tokenizer_config.json missing in {resolved_dir}"
        )
    s_tj = sha256_file(tj)
    s_tc = sha256_file(tc)
    if not allow_custom_smoke_tok:
        if s_tj not in ALLOWED_TOKENIZER_JSON_SHAS:
            raise RuntimeError(f"[H3_SHA_MISMATCH] tokenizer.json ({tj}) sha={s_tj} not in {sorted(ALLOWED_TOKENIZER_JSON_SHAS)}")
        if s_tc not in ALLOWED_TOKENIZER_CONFIG_SHAS:
            raise RuntimeError(f"[H3_SHA_MISMATCH] tokenizer_config.json ({tc}) sha={s_tc} not in {sorted(ALLOWED_TOKENIZER_CONFIG_SHAS)}")

    meta: dict[str, Any] = {
        "eos_token_id": int(eos_id),
        "tokenizer_class": type(tok).__name__,
        "resolved_tokenizer_dir": str(resolved_dir),
        "tokenizer_json_sha256": s_tj,
        "tokenizer_config_sha256": s_tc,
    }
    cfg = resolved_dir / "config.json"
    if cfg.exists():
        meta["config_json_sha256"] = sha256_file(cfg)
    return meta


def get_final_logit_softcap(*objs: Any) -> Optional[float]:
    """Extract `final_logit_softcapping` from Gemma model/LM/config objects if present (> 0)."""
    for root in objs:
        if root is None:
            continue
        candidates = [
            root,
            getattr(root, "config", None),
            getattr(getattr(root, "config", None), "text_config", None),
            getattr(root, "model", None),
            getattr(getattr(root, "model", None), "config", None),
            getattr(root, "model", None) and getattr(root.model, "language_model", None),
            getattr(getattr(root, "model", None), "language_model", None)
            and getattr(root.model.language_model, "config", None),
        ]
        for c in candidates:
            if c is not None:
                sc = getattr(c, "final_logit_softcapping", None)
                if sc is not None and float(sc) > 0.0:
                    return float(sc)
    return None


def apply_logit_softcap(logits_fp32: Any, softcap: Optional[float]) -> Any:
    """Cast logits to FP32 and apply `tanh(logits / softcap) * softcap` when `softcap` is positive."""
    import torch

    logits_fp32 = logits_fp32.float()
    if softcap is not None and float(softcap) > 0.0:
        sc = float(softcap)
        return torch.tanh(logits_fp32 / sc) * sc
    return logits_fp32


def last_boxed_span(text: str) -> tuple[int, int] | None:
    """Return (start, end) of the last complete \\boxed{...} span in text, or None (`g2v10_train.py:44-57`)."""
    if not isinstance(text, str):
        return None
    i = text.rfind(BOX)
    while i != -1:
        j, depth = i + len(BOX), 1
        while j < len(text) and depth > 0:
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
            j += 1
        if depth == 0:
            return (i, j)
        i = text.rfind(BOX, 0, i)
    return None


def all_boxed_spans(text: str) -> list[tuple[int, int]]:
    """Return all complete \\boxed{...} spans in text in left-to-right order."""
    if not isinstance(text, str):
        return []
    spans: list[tuple[int, int]] = []
    pos = 0
    while True:
        i = text.find(BOX, pos)
        if i == -1:
            break
        j, depth = i + len(BOX), 1
        while j < len(text) and depth > 0:
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
            j += 1
        if depth == 0:
            spans.append((i, j))
            pos = j
        else:
            pos = i + len(BOX)
    return spans


def gold_answer(solution: str) -> str | None:
    """Extract non-empty inner content of the last complete \\boxed{...} in solution (`g2v10_train.py:60-65`)."""
    sp = last_boxed_span(solution)
    if sp is None:
        return None
    inner = solution[sp[0] + len(BOX) : sp[1] - 1].strip()
    return inner if inner else None


def parse_boxed_answer_strict(box_str: str) -> str:
    """Validate that box_str is a single complete \\boxed{...} with non-empty inner content."""
    if not isinstance(box_str, str):
        raise ValueError("boxed answer must be a string")
    sp = last_boxed_span(box_str)
    if sp is None or sp != (0, len(box_str)):
        raise ValueError(f"malformed \\boxed{{}} string: {box_str!r}")
    inner = box_str[len(BOX) : -1].strip()
    if not inner:
        raise ValueError("empty \\boxed{} answer is rejected")
    return inner


def build_prompt_ids(tok: Any, prob_text: str, prompt_mode: str = "full") -> list[int]:
    """Build chat-templated prompt token IDs under a fixed problem input policy (`full` or `empty`), matching `solution_v1.py:272-287`."""
    if prompt_mode not in ("full", "empty"):
        raise ValueError(f"unknown prompt_mode: {prompt_mode!r}")
    if prompt_mode == "full":
        if not isinstance(prob_text, str) or not prob_text.strip():
            raise ValueError("full prompt_mode requires non-empty problem text")
        content = prob_text + "\n\n" + FMT_INSTR
    else:
        content = FMT_INSTR
    chat_text = tok.apply_chat_template(
        [{"role": "user", "content": content}],
        tokenize=False,
        add_generation_prompt=True,
    )
    return [int(x) for x in tok.encode(chat_text, add_special_tokens=False)]


def build_target_text(own: str, gold: str, finished: bool) -> tuple[str, str, str, str]:
    """Return `(pre_text, box_text, post_text, mode)` following X5 `scripts/g2v10_train.py:67-75` verbatim.

    Citations (`scripts/g2v10_train.py`, SHA256 `48b71ffb94263284f611a35ce4a58bc9fb7609d9b74c18fe31cc95c8c3afe48f`):
      - Line 33: `CONNECTOR = "\\n\\nTherefore, the final answer is "`
      - Line 69: `sp = last_boxed_span(own) if finished else None`
      - Lines 70-71: `if sp is not None: return own[:sp[0]], f"\\boxed{{{gold}}}", own[sp[1]:], "replaced"`
      - Lines 72-74: `pre = own.rstrip() + CONNECTOR; return pre, f"\\boxed{{{gold}}}", ".", "appended"`
    """
    sp = last_boxed_span(own) if finished else None
    if sp is not None:
        return own[: sp[0]], f"\\boxed{{{gold}}}", own[sp[1] :], "replaced"
    pre = own.rstrip() + CONNECTOR
    return pre, f"\\boxed{{{gold}}}", ".", "appended"


def build_answer_only_v2_token_contract(ao2_item: dict[str, Any]) -> dict[str, Any]:
    """Build canonical 12-key `answer_only_v2_token_contract` dictionary."""
    if not ao2_item.get("eligible"):
        raise ValueError(f"Cannot build answer_only_v2_token_contract from ineligible item {ao2_item.get('id')}")
    keys = [
        "policy",
        "prompt_mode",
        "eos_token_id",
        "first_answer_token_pos",
        "box_positions",
        "eos_position",
        "answer_positions",
        "causal_logit_positions",
        "prefix_ids_sha256",
        "box_ids_sha256",
        "answer_ids_sha256",
        "token_ids_sha256",
    ]
    return {k: ao2_item[k] for k in keys if k in ao2_item}


def build_self_v1_item(
    tok: Any,
    item_id: int,
    prompt_text: str,
    solution_text: str,
    own_generation_text: Optional[str],
    finished: bool,
    prompt_mode: str = "full",
    max_target_tokens: int = DEFAULT_MAX_TRAIN_TARGET_TOKENS,
    answer_weight: float = DEFAULT_ANSWER_WEIGHT,
    max_seq_len: int = 2048,
    eos_token_id: int = DEFAULT_EOS_TOKEN_ID,
    pure_gen_tokens_len: Optional[int] = None,
    pure_gen_stop_id: Optional[int] = None,
) -> dict[str, Any]:
    """Construct `self_v1` target item following X5 (`scripts/g2v10_train.py:114-146`) and `EXE-261109-55` §3.

    Explicitly separates exclusion/skip categories per Codex audit `f25a744` line 17:
      1. `exclusion_category = "no_gold_box"`: reference `solution_text` has no valid final `\\boxed{gold}` (`g2v10_train.py:114-116`).
      2. `exclusion_category = "missing_pure_generation"`: `own_generation_text` is None or empty (`g2v10_train.py:118-120`).
      3. `exclusion_category = "box_exceeds_budget"`: `not ids_box` or `len(ids_pre) + len(ids_box) + len(ids_post) > max_target_tokens`
         even after budget truncation (`g2v10_train.py:141-142`).
      4. `exclusion_category = "sequence_exceeds_max_seq_len"`: `len(prompt_ids) + len(target_ids) > max_seq_len` (`g2v10_train.py:174-182`).
    """
    if not isinstance(solution_text, str) or not solution_text.strip():
        return {
            "id": int(item_id),
            "eligible": False,
            "exclusion_category": "no_gold_box",
            "reason": "empty_solution_text",
        }

    sp_sol = last_boxed_span(solution_text)
    gold = gold_answer(solution_text)
    if sp_sol is None or gold is None:
        return {
            "id": int(item_id),
            "eligible": False,
            "exclusion_category": "no_gold_box",
            "reason": "no_gold_box",
        }

    own = (own_generation_text or "").strip() if isinstance(own_generation_text, str) else ""
    if not own:
        return {
            "id": int(item_id),
            "eligible": False,
            "exclusion_category": "missing_pure_generation",
            "reason": "empty_or_missing_own_generation",
        }

    box_str = f"\\boxed{{{gold}}}"
    parse_boxed_answer_strict(box_str)

    prompt_ids = build_prompt_ids(tok, prompt_text, prompt_mode=prompt_mode)
    pre_text, box_text, post_text, initial_mode = build_target_text(own, gold, bool(finished))

    # Separate tokenization per scripts/g2v10_train.py:125-127
    ids_pre_raw = [int(x) for x in tok.encode(pre_text, add_special_tokens=False)]
    ids_box = [int(x) for x in tok.encode(box_text, add_special_tokens=False)]
    ids_post_raw = [int(x) for x in tok.encode(post_text, add_special_tokens=False)] + [int(eos_token_id)]
    raw_target_tokens_len = len(ids_pre_raw) + len(ids_box) + len(ids_post_raw)

    ids_pre = list(ids_pre_raw)
    ids_post = list(ids_post_raw)
    mode = initial_mode
    budget_truncated = False
    mode_converted_replaced_to_appended = False
    gen_budget = int(max_target_tokens)

    # Budget truncation per scripts/g2v10_train.py:128-138
    if len(ids_pre) + len(ids_box) + len(ids_post) > gen_budget:
        conn_ids = [int(x) for x in tok.encode(CONNECTOR, add_special_tokens=False)]
        dot_ids = [int(x) for x in tok.encode(".", add_special_tokens=False)] + [int(eos_token_id)]
        keep = max(0, gen_budget - len(conn_ids) - len(ids_box) - len(dot_ids))
        ids_pre = ids_pre[:keep] + conn_ids
        ids_post = dot_ids
        budget_truncated = True
        if mode == "replaced":
            mode = "appended"
            mode_converted_replaced_to_appended = True

    # Post-truncation budget check per scripts/g2v10_train.py:141-142
    if not ids_box or len(ids_pre) + len(ids_box) + len(ids_post) > gen_budget:
        return {
            "id": int(item_id),
            "eligible": False,
            "exclusion_category": "box_exceeds_budget",
            "reason": "empty_box_or_exceeds_gen_budget_after_truncation",
            "raw_target_tokens_len": raw_target_tokens_len,
            "box_tokens_len": len(ids_box),
            "gen_budget": gen_budget,
        }

    target_ids = ids_pre + ids_box + ids_post
    solution_ids = target_ids[:-1]
    if int(eos_token_id) in solution_ids:
        return {
            "id": int(item_id),
            "eligible": False,
            "exclusion_category": "duplicate_eos_in_target_tokens",
            "reason": "duplicate_eos_in_target_tokens",
        }

    # Weight and answer-span masks per scripts/g2v10_train.py:144-145
    w_val = float(answer_weight)
    target_weights = [1.0] * len(ids_pre) + [w_val] * len(ids_box) + [1.0] * len(ids_post)
    target_ans_mask = [False] * len(ids_pre) + [True] * len(ids_box) + [False] * len(ids_post)

    target_tokens_len = len(target_ids)
    input_ids = prompt_ids + target_ids
    if len(input_ids) > int(max_seq_len):
        return {
            "id": int(item_id),
            "eligible": False,
            "exclusion_category": "sequence_exceeds_max_seq_len",
            "reason": "sequence_exceeds_max_seq_len",
            "target_tokens_len": target_tokens_len,
            "sequence_tokens": len(input_ids),
            "max_seq_len": int(max_seq_len),
        }

    first_ans_pos = len(prompt_ids)
    prefix_positions = list(range(0, first_ans_pos))
    solution_positions = list(range(first_ans_pos, first_ans_pos + len(solution_ids)))
    box_rel_indices = list(range(len(ids_pre), len(ids_pre) + len(ids_box)))
    final_boxed_positions_in_solution = [first_ans_pos + i for i in box_rel_indices]
    eos_position = first_ans_pos + len(solution_ids)
    answer_positions = solution_positions + [eos_position]
    loss_mask = [False] * first_ans_pos + [True] * len(answer_positions)
    weight_mask = [0.0] * first_ans_pos + list(target_weights)
    ans_mask = [False] * first_ans_pos + list(target_ans_mask)

    # Also compute canonical 12-key answer_only_v2_token_contract
    ao2_target_ids = ids_box + [int(eos_token_id)]
    ao2_input_ids = prompt_ids + ao2_target_ids
    ao2_eos_pos = first_ans_pos + len(ids_box)
    ao2_box_pos = list(range(first_ans_pos, ao2_eos_pos))
    ao2_ans_pos = ao2_box_pos + [ao2_eos_pos]
    ao2_contract = {
        "policy": "answer_only_v2_eos",
        "prompt_mode": prompt_mode,
        "eos_token_id": int(eos_token_id),
        "first_answer_token_pos": first_ans_pos,
        "box_positions": ao2_box_pos,
        "eos_position": ao2_eos_pos,
        "answer_positions": ao2_ans_pos,
        "causal_logit_positions": [p - 1 for p in ao2_ans_pos],
        "prefix_ids_sha256": token_hash(prompt_ids),
        "box_ids_sha256": token_hash(ids_box),
        "answer_ids_sha256": token_hash(ao2_target_ids),
        "token_ids_sha256": token_hash(ao2_input_ids),
    }

    decoded_target_text = tok.decode(target_ids, skip_special_tokens=True)

    return {
        "id": int(item_id),
        "eligible": True,
        "exclusion_category": None,
        "policy": TARGET_POLICY_NAME,
        "prompt_mode": prompt_mode,
        "gold_answer": gold,
        "same_source_gold_extract_ok": True,
        "box_str": box_str,
        "initial_mode": initial_mode,
        "mode": mode,
        "budget_truncated": budget_truncated,
        "mode_converted_replaced_to_appended": mode_converted_replaced_to_appended,
        "pure_finished": bool(finished),
        "pure_gen_tokens_len": int(pure_gen_tokens_len) if pure_gen_tokens_len is not None else None,
        "pure_gen_stop_id": int(pure_gen_stop_id) if pure_gen_stop_id is not None else None,
        "pure_reached_512": bool(pure_gen_tokens_len is not None and int(pure_gen_tokens_len) >= 512),
        "answer_weight": w_val,
        "gen_budget": gen_budget,
        "eos_token_id": int(eos_token_id),
        "eos_included_in_loss": True,
        "eos_already_in_solution_tokens": False,
        "prompt_tokens_len": len(prompt_ids),
        "raw_target_tokens_len_before_truncation": raw_target_tokens_len,
        "pre_tokens_len": len(ids_pre),
        "box_in_target_tokens_len": len(ids_box),
        "post_tokens_len_incl_eos": len(ids_post),
        "prefix_cot_tokens_len": len(ids_pre),
        "solution_tokens_len": len(solution_ids),
        "final_boxed_in_solution_tokens_len": len(ids_box),
        "standalone_boxed_tokens_len": len(ids_box),
        "box_tokens_len": len(solution_ids),
        "eos_tokens_len": 1,
        "answer_tokens_len": target_tokens_len,
        "target_tokens_len": target_tokens_len,
        "sequence_tokens": len(input_ids),
        "sequence_fits_1536": bool(len(input_ids) <= 1536),
        "sequence_fits_2048": bool(len(input_ids) <= 2048),
        "first_answer_token_pos": first_ans_pos,
        "prefix_span": [0, first_ans_pos],
        "solution_span": [first_ans_pos, eos_position],
        "final_boxed_in_solution_span": [
            final_boxed_positions_in_solution[0],
            final_boxed_positions_in_solution[-1] + 1,
        ],
        "eos_span": [eos_position, eos_position + 1],
        "prefix_positions": prefix_positions,
        "solution_positions": solution_positions,
        "final_boxed_positions_in_solution": final_boxed_positions_in_solution,
        "box_positions": solution_positions,
        "eos_position": eos_position,
        "answer_positions": answer_positions,
        "causal_logit_positions": [p - 1 for p in answer_positions],
        "ids_pre": ids_pre,
        "ids_box": ids_box,
        "ids_post": ids_post,
        "target_ids": target_ids,
        "target_weights": target_weights,
        "target_ans_mask": target_ans_mask,
        "target_weight_sum": round(sum(target_weights), 6),
        "input_ids": input_ids,
        "loss_mask": loss_mask,
        "weight_mask": weight_mask,
        "ans_mask": ans_mask,
        "decoded_target_text": decoded_target_text,
        "prompt_sha256": sha256_text(prompt_text if prompt_mode == "full" else ""),
        "fmt_instr_sha256": sha256_text(FMT_INSTR),
        "own_generation_sha256": sha256_text(own),
        "solution_text_sha256": sha256_text(decoded_target_text),
        "box_text_sha256": sha256_text(box_str),
        "prefix_ids_sha256": token_hash(input_ids[:first_ans_pos]),
        "solution_ids_sha256": token_hash(solution_ids),
        "box_ids_sha256": token_hash(solution_ids),
        "standalone_boxed_ids_sha256": token_hash(ids_box),
        "answer_ids_sha256": token_hash(target_ids),
        "token_ids_sha256": token_hash(input_ids),
        "target_weights_sha256": hashlib.sha256(
            json.dumps([round(float(x), 4) for x in target_weights], separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        "answer_only_v2_token_contract": ao2_contract,
    }


def verify_self_v1_item_contract(item: dict[str, Any], tok: Optional[Any] = None) -> dict[str, Any]:
    """CPU unit check (`EXE-261109-55` §6.1 lines 102-105 & Codex `f25a744` lines 15-17):
    Verifies:
      1. Target contains the gold `\\boxed{gold}` box and ends with `EOS` (`id 1`), with no duplicate EOS.
      2. `loss_mask` excludes all prompt tokens and covers all target tokens (`ids_pre + ids_box + ids_post`).
      3. `target_weights` (`w == 5.0`) and `target_ans_mask` match the exact `ids_box` (`\\boxed{gold}`) token positions.
      4. Total target length `<= 480` (`gen_budget`) and sequence length `<= max_seq_len` (no post-hoc sample skipping needed).
    """
    if not item.get("eligible"):
        raise ValueError(f"Cannot verify contract on ineligible item {item.get('id')}")

    input_ids = item["input_ids"]
    target_ids = item["target_ids"]
    ids_pre = item["ids_pre"]
    ids_box = item["ids_box"]
    ids_post = item["ids_post"]
    loss_mask = item["loss_mask"]
    target_weights = item["target_weights"]
    target_ans_mask = item["target_ans_mask"]
    first_pos = int(item["first_answer_token_pos"])
    sol_len = int(item["solution_tokens_len"])
    target_len = int(item["target_tokens_len"])
    eos_pos = int(item["eos_position"])
    eos_id = int(item["eos_token_id"])
    ans_pos = item["answer_positions"]
    causal_pos = item["causal_logit_positions"]
    box_in_sol_pos = item["final_boxed_positions_in_solution"]
    w_val = float(item["answer_weight"])
    gold = item["gold_answer"]
    box_str = item["box_str"]

    # 1. Target structure & EOS check
    if target_ids != ids_pre + ids_box + ids_post:
        raise AssertionError(f"target_ids != ids_pre + ids_box + ids_post on item {item['id']}")
    if target_len > int(item["gen_budget"]):
        raise AssertionError(f"target_len {target_len} > gen_budget {item['gen_budget']} on item {item['id']}")
    if int(target_ids[-1]) != eos_id or int(input_ids[eos_pos]) != eos_id:
        raise AssertionError(f"Missing EOS at end of target on item {item['id']}")
    if eos_id in target_ids[:-1]:
        raise AssertionError(f"Duplicate EOS inside target_ids[:-1] on item {item['id']}")

    # 2. Prompt exclusion & target coverage check
    prompt_mask_slice = loss_mask[:first_pos]
    target_mask_slice = loss_mask[first_pos:]
    if not (
        len(prompt_mask_slice) == int(item["prompt_tokens_len"])
        and all(m is False for m in prompt_mask_slice)
        and min(ans_pos) == first_pos
        and min(causal_pos) == first_pos - 1
    ):
        raise AssertionError(f"Prompt exclusion check failed on item {item['id']}")
    if not (
        target_len == sol_len + 1
        and len(target_mask_slice) == target_len
        and all(m is True for m in target_mask_slice)
        and ans_pos == list(range(first_pos, first_pos + target_len))
        and causal_pos == [p - 1 for p in ans_pos]
        and eos_pos == first_pos + sol_len
    ):
        raise AssertionError(f"Target loss_mask coverage check failed on item {item['id']}")

    # 3. Weight mask == gold box token positions check
    expected_rel_box_pos = list(range(len(ids_pre), len(ids_pre) + len(ids_box)))
    actual_rel_w5_pos = [i for i, w in enumerate(target_weights) if float(w) == w_val]
    actual_rel_w1_pos = [i for i, w in enumerate(target_weights) if float(w) == 1.0]
    actual_rel_ans_pos = [i for i, m in enumerate(target_ans_mask) if m is True]
    if actual_rel_w5_pos != expected_rel_box_pos or actual_rel_ans_pos != expected_rel_box_pos:
        raise AssertionError(
            f"Weight mask positions {actual_rel_w5_pos} != expected box positions {expected_rel_box_pos} on item {item['id']}"
        )
    if len(actual_rel_w5_pos) + len(actual_rel_w1_pos) != target_len:
        raise AssertionError(f"Unexpected weight values in target_weights on item {item['id']}")
    if [first_pos + i for i in actual_rel_w5_pos] != box_in_sol_pos:
        raise AssertionError(f"Absolute box positions mismatch on item {item['id']}")
    if [target_ids[i] for i in actual_rel_w5_pos] != ids_box:
        raise AssertionError(f"Tokens under w=={w_val} do not match ids_box on item {item['id']}")
    if [input_ids[p] for p in box_in_sol_pos] != ids_box:
        raise AssertionError(f"input_ids at final_boxed_positions_in_solution != ids_box on item {item['id']}")

    # 4. Decoded text check (gold box present and extracted gold matches)
    decoded_target = item["decoded_target_text"]
    if tok is not None:
        redecoded = tok.decode(target_ids, skip_special_tokens=True)
        if redecoded != decoded_target:
            raise AssertionError(f"Decoded target text mismatch on item {item['id']}")
        decoded_box = tok.decode(ids_box, skip_special_tokens=True)
        if decoded_box != box_str:
            raise AssertionError(f"Decoded ids_box {decoded_box!r} != {box_str!r} on item {item['id']}")
    if box_str not in decoded_target:
        raise AssertionError(f"box_str {box_str!r} not found in decoded_target_text on item {item['id']}")
    extracted_from_target = gold_answer(decoded_target)
    if extracted_from_target != gold:
        raise AssertionError(
            f"gold_answer(decoded_target)={extracted_from_target!r} != gold={gold!r} on item {item['id']}"
        )

    return {
        "id": int(item["id"]),
        "gold_box_and_eos_present_ok": True,
        "prompt_excluded_ok": True,
        "target_and_eos_covered_ok": True,
        "weight_mask_matches_gold_box_positions_ok": True,
        "no_duplicate_eos_ok": True,
        "budget_le_480_ok": True,
        "w5_token_count": len(actual_rel_w5_pos),
        "w1_token_count": len(actual_rel_w1_pos),
    }


# Keep compatibility alias for callers expecting `verify_item_loss_mask_contract`
def verify_item_loss_mask_contract(item: dict[str, Any]) -> dict[str, Any]:
    return verify_self_v1_item_contract(item, tok=None)


def load_authorized_records(data_jsonl: Path, allowed_ids: list[int]) -> dict[int, dict]:
    """Read ONLY authorized item IDs per AGENTS.md Rule 4."""
    wanted = set(int(x) for x in allowed_ids)
    found: dict[int, dict] = {}
    with Path(data_jsonl).open(encoding="utf-8") as f:
        for idx, line in enumerate(f):
            if idx not in wanted:
                continue
            obj = json.loads(line)
            rec_id = int(obj.get("id", idx))
            if rec_id != idx:
                raise ValueError(f"line index {idx} != record id {rec_id}")
            found[idx] = obj
    if set(found.keys()) != wanted:
        missing = sorted(wanted - set(found.keys()))
        raise ValueError(f"missing authorized item IDs: {missing[:10]}")
    return found


def load_pure_generation_jsonl(
    pure_gen_jsonl: Path,
    expected_ids: list[int],
    expected_prompt_shas: Optional[dict[int, str]] = None,
    expected_file_sha256: Optional[str] = None,
) -> tuple[dict[int, dict[str, Any]], dict[str, Any]]:
    """Load and verify a pure greedy generation JSONL file against prompt hash and decode contracts."""
    actual_sha = sha256_file(pure_gen_jsonl)
    if expected_file_sha256 and actual_sha.lower() != expected_file_sha256.lower():
        raise ValueError(
            f"Pure generation JSONL SHA mismatch: {actual_sha} != expected {expected_file_sha256}"
        )
    by_id: dict[int, dict[str, Any]] = {}
    prompt_sha_matches = 0
    reached_512_count = 0
    finished_eos_count = 0
    token_lens: list[int] = []

    with Path(pure_gen_jsonl).open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            obj = json.loads(line)
            q = int(obj["id"])
            if q in by_id:
                raise ValueError(f"Duplicate item id {q} in {pure_gen_jsonl}")
            gen_ids = [int(x) for x in obj.get("generated_token_ids", [])]
            tok_len = int(obj.get("tokens", len(gen_ids)))
            if gen_ids and tok_len != len(gen_ids):
                raise ValueError(f"Token count mismatch on item {q}: tokens={tok_len} != len(generated_token_ids)={len(gen_ids)}")
            if tok_len > 512:
                raise ValueError(f"Item {q} exceeds max_new_tokens=512: tokens={tok_len}")
            stop_id = obj.get("stop_id")
            if stop_id is not None and int(stop_id) not in EOS_STOP_IDS:
                raise ValueError(f"Unexpected stop_id={stop_id!r} on item {q}; expected one of {sorted(EOS_STOP_IDS)} or None")
            if expected_prompt_shas is not None and q in expected_prompt_shas:
                rec_psha = obj.get("prompt_ids_sha256")
                if rec_psha != expected_prompt_shas[q]:
                    raise ValueError(
                        f"prompt_ids_sha256 mismatch on item {q}: {rec_psha} != expected {expected_prompt_shas[q]}"
                    )
                prompt_sha_matches += 1
            if tok_len >= 512:
                reached_512_count += 1
            if stop_id is not None:
                finished_eos_count += 1
            token_lens.append(tok_len)
            by_id[q] = obj

    missing_ids = [q for q in expected_ids if q not in by_id]
    sorted_lens = sorted(token_lens) if token_lens else [0]
    meta = {
        "pure_gen_jsonl_path": str(Path(pure_gen_jsonl).resolve()),
        "pure_gen_jsonl_sha256": actual_sha,
        "n_records_loaded": len(by_id),
        "n_expected_ids": len(expected_ids),
        "missing_expected_ids_count": len(missing_ids),
        "missing_expected_ids": missing_ids,
        "prompt_ids_sha256_verified_count": prompt_sha_matches,
        "decode_contract_verified": {
            "do_sample": False,
            "max_new_tokens": 512,
            "eos_stop_ids": sorted(list(EOS_STOP_IDS)),
        },
        "pure_generation_length_stats": {
            "min": sorted_lens[0],
            "median": sorted_lens[len(sorted_lens) // 2],
            "mean": round(sum(sorted_lens) / len(sorted_lens), 2) if token_lens else 0.0,
            "max": sorted_lens[-1],
            "reached_512_count": reached_512_count,
            "finished_eos_count": finished_eos_count,
            "unfinished_no_eos_count": len(by_id) - finished_eos_count,
        },
    }
    return by_id, meta


def spec_digest(elig_rows: list[dict[str, Any]]) -> str:
    return hashlib.sha256(
        json.dumps(
            [
                {
                    "id": r["id"],
                    "prompt_mode": r["prompt_mode"],
                    "mode": r["mode"],
                    "budget_truncated": r["budget_truncated"],
                    "prompt_sha256": r["prompt_sha256"],
                    "fmt_instr_sha256": r["fmt_instr_sha256"],
                    "own_generation_sha256": r["own_generation_sha256"],
                    "box_text_sha256": r["box_text_sha256"],
                    "prefix_ids_sha256": r["prefix_ids_sha256"],
                    "solution_ids_sha256": r["solution_ids_sha256"],
                    "answer_ids_sha256": r["answer_ids_sha256"],
                    "token_ids_sha256": r["token_ids_sha256"],
                    "target_weights_sha256": r["target_weights_sha256"],
                    "prefix_span": r["prefix_span"],
                    "solution_span": r["solution_span"],
                    "final_boxed_in_solution_span": r["final_boxed_in_solution_span"],
                    "eos_span": r["eos_span"],
                    "loss_mask_true_count": sum(1 for m in r["loss_mask"] if m),
                    "w5_token_count": r["box_in_target_tokens_len"],
                    "answer_only_v2_token_contract": r["answer_only_v2_token_contract"],
                }
                for r in elig_rows
            ],
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()


def compute_schedule_token_budget_stats(
    built_full: dict[int, dict[str, Any]],
    built_empty: dict[int, dict[str, Any]],
    eligible_ids: list[int],
    seeds: tuple[int, ...] = (2047, 2049, 2050),
    steps: int = 1500,
) -> dict[str, Any]:
    """Compute exact supervised target tokens and total sequence tokens processed across 1,500 steps per seed (`EXE-261109-55` §3.6 line 56)."""
    import random

    per_seed: dict[str, Any] = {}
    n_items = len(eligible_ids)
    total_pairs = steps * 2
    ordered_base = [int(q) for q in eligible_ids]

    for s in seeds:
        rng = random.Random(int(s))
        visit_items: list[int] = []
        while len(visit_items) < total_pairs:
            perm = list(ordered_base)
            rng.shuffle(perm)
            visit_items.extend(perm)
        visit_items = visit_items[:total_pairs]

        half = n_items // 2
        first_flags = [True] * half + [False] * (n_items - half)
        rng.shuffle(first_flags)
        first_visit_drop = {q: flag for q, flag in zip(ordered_base, first_flags)}

        third_flags = [True] * half + [False] * (n_items - half)
        rng.shuffle(third_flags)
        third_visit_drop = {q: flag for q, flag in zip(ordered_base, third_flags)}

        item_visit_counter = {q: 0 for q in ordered_base}
        pair_records = []
        for pair_idx, q in enumerate(visit_items):
            v_num = item_visit_counter[q]
            item_visit_counter[q] = v_num + 1
            if v_num == 0:
                drop = first_visit_drop[q]
            elif v_num == 1:
                drop = not first_visit_drop[q]
            elif v_num % 2 == 0:
                drop = third_visit_drop[q]
            else:
                drop = not third_visit_drop[q]
            pair_records.append({"pair_index": pair_idx, "id": int(q), "visit_number": v_num, "drop_problem": bool(drop)})

        current_drops = sum(1 for r in pair_records if r["drop_problem"])
        target_drops = total_pairs // 2
        if current_drops != target_drops:
            fourth_indices = [i for i, r in enumerate(pair_records) if r["visit_number"] >= 2]
            rng.shuffle(fourth_indices)
            for idx in fourth_indices:
                if current_drops == target_drops:
                    break
                if current_drops < target_drops and not pair_records[idx]["drop_problem"]:
                    pair_records[idx]["drop_problem"] = True
                    current_drops += 1
                elif current_drops > target_drops and pair_records[idx]["drop_problem"]:
                    pair_records[idx]["drop_problem"] = False
                    current_drops -= 1

        r_supervised_target_tokens = 0
        r_total_seq_tokens = 0
        p_supervised_target_tokens = 0
        p_total_seq_tokens = 0
        for r in pair_records:
            q = int(r["id"])
            rec = built_empty[q] if r["drop_problem"] else built_full[q]
            t_len = int(rec["target_tokens_len"])
            seq_len = int(rec["sequence_tokens"])
            # R visits each pair twice per step (once with E, once with Z); P_const visits each pair once per step
            r_supervised_target_tokens += 2 * t_len
            r_total_seq_tokens += 2 * seq_len
            p_supervised_target_tokens += t_len
            p_total_seq_tokens += seq_len

        per_seed[str(s)] = {
            "seed": int(s),
            "n_eligible_items": n_items,
            "steps": steps,
            "r_forward_passes": total_pairs * 2,
            "p_const_forward_passes": total_pairs,
            "r_supervised_target_tokens": r_supervised_target_tokens,
            "r_total_sequence_tokens": r_total_seq_tokens,
            "p_const_supervised_target_tokens": p_supervised_target_tokens,
            "p_const_total_sequence_tokens": p_total_seq_tokens,
            "combined_r_plus_p_const_supervised_target_tokens": r_supervised_target_tokens + p_supervised_target_tokens,
            "combined_r_plus_p_const_total_sequence_tokens": r_total_seq_tokens + p_total_seq_tokens,
        }
    return per_seed


def format_unit_test_example(item: dict[str, Any], tok: Any, own_text: str) -> dict[str, Any]:
    """Format a single unit test example with decoded text and weight-5 span verification (`EXE-261109-55` §6.1 lines 103-105)."""
    w5_rel = [i for i, w in enumerate(item["target_weights"]) if float(w) == float(item["answer_weight"])]
    w5_ids = [item["target_ids"][i] for i in w5_rel]
    return {
        "id": int(item["id"]),
        "initial_mode": item["initial_mode"],
        "final_mode": item["mode"],
        "budget_truncated": bool(item["budget_truncated"]),
        "mode_converted_replaced_to_appended": bool(item["mode_converted_replaced_to_appended"]),
        "pure_finished": bool(item["pure_finished"]),
        "pure_gen_tokens_len": item["pure_gen_tokens_len"],
        "pure_gen_stop_id": item["pure_gen_stop_id"],
        "gold_answer": item["gold_answer"],
        "box_str": item["box_str"],
        "raw_target_tokens_len_before_truncation": int(item["raw_target_tokens_len_before_truncation"]),
        "final_target_tokens_len_incl_eos": int(item["target_tokens_len"]),
        "pre_tokens_len": int(item["pre_tokens_len"]),
        "box_tokens_len_w5": int(item["box_in_target_tokens_len"]),
        "post_tokens_len_incl_eos": int(item["post_tokens_len_incl_eos"]),
        "weight_5_relative_positions": [w5_rel[0], w5_rel[-1] + 1],
        "weight_5_token_ids": w5_ids,
        "weight_5_decoded_text": tok.decode(w5_ids, skip_special_tokens=True),
        "eos_token_id_at_end": int(item["target_ids"][-1]),
        "own_generation_head_240chars": own_text[:240],
        "own_generation_tail_240chars": own_text[-240:],
        "decoded_target_text": item["decoded_target_text"],
        "decoded_target_tail_300chars": item["decoded_target_text"][-300:],
    }


def run_stage0_cpu_prep_and_unit_tests(
    pure_gen_jsonl_arg: str = "",
    out_manifest_name: str = "self_v1_stage0_cpu_manifest.json",
) -> None:
    """Execute Stage 0 CPU verification (`EXE-261109-55` §6.1) or Stage 1 production `train993` manifest build."""
    start_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    pkg_dir = Path(__file__).resolve().parent
    repo_root = pkg_dir.parents[1]
    cc_root = repo_root / "INBOX" / "20261025-0210-CC-x8a-rootcause"
    v2_path = repo_root / "INBOX" / "20261030-AG-exe52-local" / "answer_only_v2.py"
    sol1_path = repo_root / "INBOX" / "20261031-AG-step3s-prep4" / "solution_v1.py"
    dev_pure_path = repo_root / "INBOX" / "20261030-AG-exe52-STATUS" / "gen_row1_pure_seed2047_full.jsonl"

    source_root = Path("D:/AI/cts_step3_local/source_root")
    if not source_root.exists():
        source_root = Path("D:/AI/cts")
    g2v3_train_path = source_root / "scripts" / "g2v3_m3_full_train.py"
    g2v10_x5_path = Path("D:/AI/cts/scripts/g2v10_train.py")

    if sha256_file(v2_path) != EXPECTED_ANSWER_ONLY_V2_SHA:
        raise RuntimeError(f"answer_only_v2.py SHA mismatch: {sha256_file(v2_path)}")
    if sha256_file(sol1_path) != EXPECTED_SOLUTION_V1_SHA:
        raise RuntimeError(f"solution_v1.py SHA mismatch: {sha256_file(sol1_path)}")
    if sha256_file(g2v3_train_path) != EXPECTED_G2V3_M3_TRAIN_SHA:
        raise RuntimeError(f"g2v3_m3_full_train.py SHA mismatch: {sha256_file(g2v3_train_path)}")
    if g2v10_x5_path.exists() and sha256_file(g2v10_x5_path) != EXPECTED_G2V10_X5_TRAIN_SHA:
        raise RuntimeError(f"g2v10_train.py SHA mismatch: {sha256_file(g2v10_x5_path)}")

    ao2_mod = load_module_from_path("answer_only_v2", v2_path)
    sol1_mod = load_module_from_path("solution_v1", sol1_path)

    cts_local = Path("D:/AI/cts")
    tok_dir = cts_local / "gemma-4-E4B-it"
    if not tok_dir.exists():
        tok_dir = cts_local / "gemma-4-E4B"
    data_jsonl = cts_local / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    train_order_path = cc_root / "server_runtime_snapshot" / "configs" / "s7_train_993.json"
    dev_order_path = cc_root / "server_runtime_snapshot" / "results_s7" / "p6_item_order.json"

    if sha256_file(train_order_path) != EXPECTED_TRAIN_ORDER_SHA:
        raise RuntimeError("train_order SHA mismatch")
    if sha256_file(dev_order_path) != EXPECTED_DEV_ORDER_SHA:
        raise RuntimeError("dev_order SHA mismatch")
    if sha256_file(data_jsonl) != EXPECTED_DATA_JSONL_SHA:
        raise RuntimeError("data_jsonl SHA mismatch")

    if str(source_root / "scripts") not in sys.path:
        sys.path.insert(0, str(source_root / "scripts"))
    g2v3_mod = load_module_from_path("g2v3_m3_full_train", g2v3_train_path)
    tok = g2v3_mod.load_tokenizer()
    tok_check = verify_tokenizer_and_eos(tok, tok_dir)
    fast_tok = FastRustTokenizerAdapter(Path(tok_check["resolved_tokenizer_dir"]))

    tj = json.loads(train_order_path.read_text(encoding="utf-8"))
    train_ids = [int(x) for x in (tj["indices"] if isinstance(tj, dict) else tj)]
    assert len(train_ids) == 993

    dj = json.loads(dev_order_path.read_text(encoding="utf-8"))
    dev_ids = [int(x) for x in (dj["indices"] if isinstance(dj, dict) else dj)]
    assert len(dev_ids) == 600

    train_records = load_authorized_records(data_jsonl, train_ids)
    dev_records = load_authorized_records(data_jsonl, dev_ids)

    # 1. Verify train993 prompt contracts and gold-box eligibility on CPU
    conn_ids = [int(x) for x in tok.encode(CONNECTOR, add_special_tokens=False)]
    dot_ids = [int(x) for x in tok.encode(".", add_special_tokens=False)] + [int(tok.eos_token_id)]
    train993_prompt_full_shas: dict[int, str] = {}
    train993_prompt_empty_shas: dict[int, str] = {}
    train992_ids: list[int] = []
    no_gold_box_ids: list[int] = []
    max_min_required_budget_tokens = 0
    max_possible_seq_tokens_at_480_cap = 0

    sol1_s878_full: dict[int, dict[str, Any]] = {}
    sol1_s878_empty: dict[int, dict[str, Any]] = {}
    sol1_s878_ids: list[int] = []

    for q in train_ids:
        prob = train_records[q]["prompt"]
        sol = train_records[q]["solution"]
        p_full = build_prompt_ids(tok, prob, prompt_mode="full")
        p_empty = build_prompt_ids(tok, prob, prompt_mode="empty")
        assert build_prompt_ids(fast_tok, prob, prompt_mode="full") == p_full
        train993_prompt_full_shas[q] = token_hash(p_full)
        train993_prompt_empty_shas[q] = token_hash(p_empty)

        gold = gold_answer(sol)
        if gold is None:
            no_gold_box_ids.append(q)
            continue
        train992_ids.append(q)
        box_ids = [int(x) for x in tok.encode(f"\\boxed{{{gold}}}", add_special_tokens=False)]
        min_req = len(conn_ids) + len(box_ids) + len(dot_ids)
        if min_req > max_min_required_budget_tokens:
            max_min_required_budget_tokens = min_req
        if len(p_full) + DEFAULT_MAX_TRAIN_TARGET_TOKENS > max_possible_seq_tokens_at_480_cap:
            max_possible_seq_tokens_at_480_cap = len(p_full) + DEFAULT_MAX_TRAIN_TARGET_TOKENS

        bf_s1 = sol1_mod.build_solution_v1_item(
            tok, q, prob, sol, prompt_mode="full", max_target_tokens=448, max_seq_len=2048, eos_token_id=int(tok.eos_token_id)
        )
        be_s1 = sol1_mod.build_solution_v1_item(
            tok, q, prob, sol, prompt_mode="empty", max_target_tokens=448, max_seq_len=2048, eos_token_id=int(tok.eos_token_id)
        )
        if bf_s1.get("eligible") and be_s1.get("eligible"):
            sol1_s878_ids.append(q)
            sol1_s878_full[q] = bf_s1
            sol1_s878_empty[q] = be_s1

    assert no_gold_box_ids == [1011]
    assert len(train992_ids) == 992
    assert len(sol1_s878_ids) == 878
    assert max_min_required_budget_tokens < DEFAULT_MAX_TRAIN_TARGET_TOKENS
    assert max_possible_seq_tokens_at_480_cap <= 1536

    step3s_arm_b_token_budget = compute_schedule_token_budget_stats(
        sol1_s878_full, sol1_s878_empty, sol1_s878_ids, seeds=(2047, 2049, 2050), steps=1500
    )

    train993_prompt_full_contract_sha256 = sha256_bytes(
        json.dumps({str(q): train993_prompt_full_shas[q] for q in train_ids}, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )
    train992_prompt_full_contract_sha256 = sha256_bytes(
        json.dumps({str(q): train993_prompt_full_shas[q] for q in train992_ids}, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )

    # 2. Unit Test Suite A: Real pure greedy generations on dev600 (`gen_row1_pure_seed2047_full.jsonl`, 600 items)
    #    Provides 3 real Gemma-4-E4B greedy generation examples each of `replaced`, `appended`, and `budget_truncated`.
    dev_prompt_full_shas = {
        q: token_hash(build_prompt_ids(tok, dev_records[q]["prompt"], prompt_mode="full")) for q in dev_ids
    }
    dev_pure_map, dev_pure_meta = load_pure_generation_jsonl(
        dev_pure_path,
        expected_ids=dev_ids,
        expected_prompt_shas=dev_prompt_full_shas,
        expected_file_sha256=EXPECTED_DEV_PURE_SEED2047_GEN_SHA,
    )
    assert dev_pure_meta["missing_expected_ids_count"] == 0

    dev_unit_items: list[dict[str, Any]] = []
    dev_replaced_examples: list[dict[str, Any]] = []
    dev_appended_examples: list[dict[str, Any]] = []
    dev_truncated_examples: list[dict[str, Any]] = []
    dev_n_replaced = 0
    dev_n_appended = 0
    dev_n_truncated = 0
    dev_n_converted = 0

    for q in dev_ids:
        prec = dev_pure_map[q]
        own_txt = prec["generation"]
        fin = prec.get("stop_id") is not None
        item_f = build_self_v1_item(
            tok,
            q,
            dev_records[q]["prompt"],
            dev_records[q]["solution"],
            own_txt,
            finished=fin,
            prompt_mode="full",
            max_target_tokens=DEFAULT_MAX_TRAIN_TARGET_TOKENS,
            answer_weight=DEFAULT_ANSWER_WEIGHT,
            max_seq_len=2048,
            eos_token_id=int(tok.eos_token_id),
            pure_gen_tokens_len=int(prec["tokens"]),
            pure_gen_stop_id=prec.get("stop_id"),
        )
        assert item_f["eligible"], f"Dev item {q} unexpectedly ineligible: {item_f}"
        verify_self_v1_item_contract(item_f, tok=tok)
        dev_unit_items.append(item_f)

        if item_f["mode"] == "replaced":
            dev_n_replaced += 1
            if not item_f["budget_truncated"] and len(dev_replaced_examples) < 3:
                dev_replaced_examples.append(format_unit_test_example(item_f, tok, own_txt))
        else:
            dev_n_appended += 1
            if not item_f["budget_truncated"] and len(dev_appended_examples) < 3:
                dev_appended_examples.append(format_unit_test_example(item_f, tok, own_txt))

        if item_f["budget_truncated"]:
            dev_n_truncated += 1
            if item_f["mode_converted_replaced_to_appended"]:
                dev_n_converted += 1
            if len(dev_truncated_examples) < 3:
                dev_truncated_examples.append(format_unit_test_example(item_f, tok, own_txt))

    assert len(dev_replaced_examples) == 3, f"Expected 3 replaced examples, got {len(dev_replaced_examples)}"
    assert len(dev_appended_examples) == 3, f"Expected 3 appended examples, got {len(dev_appended_examples)}"
    assert len(dev_truncated_examples) == 3, f"Expected 3 budget_truncated examples, got {len(dev_truncated_examples)}"
    dev_target_lens = sorted(r["target_tokens_len"] for r in dev_unit_items)

    # 3. Unit Test Suite B: Synthetic/Contract verification across all 993 items of `train993`
    #    Constructs deterministic `replaced`, `appended`, and `budget_truncated` test cases on `train992` items
    #    so all 992 eligible train items + 1 ineligible train item (id 1011) are contract-tested on CPU in Stage 0.
    synth_train_replaced_examples: list[dict[str, Any]] = []
    synth_train_appended_examples: list[dict[str, Any]] = []
    synth_train_truncated_examples: list[dict[str, Any]] = []
    synth_train_verified_count = 0

    for idx_q, q in enumerate(train_ids):
        prob = train_records[q]["prompt"]
        sol = train_records[q]["solution"]
        if q == 1011:
            inelig = build_self_v1_item(
                tok, q, prob, sol, "Step 1. Therefore \\boxed{0}.", finished=True, prompt_mode="full"
            )
            assert not inelig["eligible"] and inelig["exclusion_category"] == "no_gold_box"
            continue

        if idx_q % 3 == 0:
            # Replaced case: finished=True and contains a \boxed{wrong} span
            synth_own = (
                f"We analyze the problem step by step.\nFirst, set up the equation from the given conditions.\n"
                f"Simplifying the expression yields the intermediate value, so we conclude \\boxed{{999999}}."
            )
            synth_fin = True
            synth_tok_len = len(tok.encode(synth_own, add_special_tokens=False)) + 1
            synth_stop = 1
        elif idx_q % 3 == 1:
            # Appended (non-truncated) case: finished=False (or no box) and short enough to fit < 480
            synth_own = (
                f"Let us work through the algebra carefully.\nCombining like terms and factoring the quadratic expression, "
                f"we see that the root must satisfy the boundary condition"
            )
            synth_fin = False
            synth_tok_len = len(tok.encode(synth_own, add_special_tokens=False))
            synth_stop = None
        else:
            # Budget-truncated case: ~505 tokens of derivation so ids_pre + ids_box + ids_post > 480
            base_chunk = "We transform the recurrence relation and evaluate the sequence terms systematically. "
            synth_own = (base_chunk * 42).strip() + " Thus our tentative result is \\boxed{12345}."
            synth_fin = True
            synth_tok_len = 512
            synth_stop = 1

        item_tf = build_self_v1_item(
            tok,
            q,
            prob,
            sol,
            synth_own,
            finished=synth_fin,
            prompt_mode="full",
            max_target_tokens=DEFAULT_MAX_TRAIN_TARGET_TOKENS,
            answer_weight=DEFAULT_ANSWER_WEIGHT,
            max_seq_len=2048,
            eos_token_id=int(tok.eos_token_id),
            pure_gen_tokens_len=synth_tok_len,
            pure_gen_stop_id=synth_stop,
        )
        item_te = build_self_v1_item(
            tok,
            q,
            prob,
            sol,
            synth_own,
            finished=synth_fin,
            prompt_mode="empty",
            max_target_tokens=DEFAULT_MAX_TRAIN_TARGET_TOKENS,
            answer_weight=DEFAULT_ANSWER_WEIGHT,
            max_seq_len=2048,
            eos_token_id=int(tok.eos_token_id),
            pure_gen_tokens_len=synth_tok_len,
            pure_gen_stop_id=synth_stop,
        )
        assert item_tf["eligible"] and item_te["eligible"]
        verify_self_v1_item_contract(item_tf, tok=tok)
        verify_self_v1_item_contract(item_te, tok=tok)
        assert item_tf["prompt_tokens_len"] > item_te["prompt_tokens_len"]
        assert item_tf["answer_ids_sha256"] == item_te["answer_ids_sha256"]
        assert item_tf["target_weights_sha256"] == item_te["target_weights_sha256"]
        synth_train_verified_count += 1

        if idx_q % 3 == 0 and len(synth_train_replaced_examples) < 3:
            assert item_tf["mode"] == "replaced" and not item_tf["budget_truncated"]
            synth_train_replaced_examples.append(format_unit_test_example(item_tf, tok, synth_own))
        elif idx_q % 3 == 1 and len(synth_train_appended_examples) < 3:
            assert item_tf["mode"] == "appended" and not item_tf["budget_truncated"]
            synth_train_appended_examples.append(format_unit_test_example(item_tf, tok, synth_own))
        elif idx_q % 3 == 2 and len(synth_train_truncated_examples) < 3:
            assert item_tf["budget_truncated"] and item_tf["target_tokens_len"] == DEFAULT_MAX_TRAIN_TARGET_TOKENS
            synth_train_truncated_examples.append(format_unit_test_example(item_tf, tok, synth_own))

    assert synth_train_verified_count == 992
    assert len(synth_train_replaced_examples) == 3
    assert len(synth_train_appended_examples) == 3
    assert len(synth_train_truncated_examples) == 3

    # 4. If an actual `train993` pure generation JSONL is provided (`--pure_gen_jsonl`), build the production `self_v1_manifest.json`!
    production_train993_section: Optional[dict[str, Any]] = None
    if pure_gen_jsonl_arg.strip():
        pure_p = Path(pure_gen_jsonl_arg).resolve()
        train_pure_map, train_pure_meta = load_pure_generation_jsonl(
            pure_p,
            expected_ids=train992_ids,
            expected_prompt_shas=train993_prompt_full_shas,
        )
        if train_pure_meta["missing_expected_ids_count"] > 0:
            raise RuntimeError(
                f"Missing {train_pure_meta['missing_expected_ids_count']} train992 IDs in {pure_p}: "
                f"{train_pure_meta['missing_expected_ids'][:10]}"
            )

        prod_full: dict[int, dict[str, Any]] = {}
        prod_empty: dict[int, dict[str, Any]] = {}
        prod_provenance: list[dict[str, Any]] = []
        prod_replaced: list[dict[str, Any]] = []
        prod_appended: list[dict[str, Any]] = []
        prod_truncated: list[dict[str, Any]] = []

        excl_no_gold: list[int] = []
        excl_missing_gen: list[int] = []
        excl_box_budget: list[int] = []
        excl_seq_len: list[int] = []
        n_rep = 0
        n_app = 0
        n_trunc = 0
        n_conv = 0
        n_pure_512_elig = 0

        for q in train_ids:
            prob = train_records[q]["prompt"]
            sol = train_records[q]["solution"]
            prec = train_pure_map.get(q)
            own_txt = prec["generation"] if prec is not None else None
            fin = (prec.get("stop_id") is not None) if prec is not None else False
            p_toks = int(prec["tokens"]) if prec is not None else None
            p_stop = prec.get("stop_id") if prec is not None else None

            bf = build_self_v1_item(
                tok,
                q,
                prob,
                sol,
                own_txt,
                finished=fin,
                prompt_mode="full",
                max_target_tokens=DEFAULT_MAX_TRAIN_TARGET_TOKENS,
                answer_weight=DEFAULT_ANSWER_WEIGHT,
                max_seq_len=2048,
                eos_token_id=int(tok.eos_token_id),
                pure_gen_tokens_len=p_toks,
                pure_gen_stop_id=p_stop,
            )
            be = build_self_v1_item(
                tok,
                q,
                prob,
                sol,
                own_txt,
                finished=fin,
                prompt_mode="empty",
                max_target_tokens=DEFAULT_MAX_TRAIN_TARGET_TOKENS,
                answer_weight=DEFAULT_ANSWER_WEIGHT,
                max_seq_len=2048,
                eos_token_id=int(tok.eos_token_id),
                pure_gen_tokens_len=p_toks,
                pure_gen_stop_id=p_stop,
            )
            if not bf["eligible"] or not be["eligible"]:
                cat = bf.get("exclusion_category") or be.get("exclusion_category")
                if cat == "no_gold_box":
                    excl_no_gold.append(q)
                elif cat == "missing_pure_generation":
                    excl_missing_gen.append(q)
                elif cat == "box_exceeds_budget":
                    excl_box_budget.append(q)
                else:
                    excl_seq_len.append(q)
                prod_provenance.append(
                    {
                        "id": q,
                        "eligible": False,
                        "exclusion_category": cat,
                        "reason": bf.get("reason") or be.get("reason"),
                    }
                )
                continue

            verify_self_v1_item_contract(bf, tok=tok)
            verify_self_v1_item_contract(be, tok=tok)
            prod_full[q] = bf
            prod_empty[q] = be
            if bf["pure_reached_512"]:
                n_pure_512_elig += 1
            if bf["mode"] == "replaced":
                n_rep += 1
                if not bf["budget_truncated"] and len(prod_replaced) < 3:
                    prod_replaced.append(format_unit_test_example(bf, tok, own_txt or ""))
            else:
                n_app += 1
                if not bf["budget_truncated"] and len(prod_appended) < 3:
                    prod_appended.append(format_unit_test_example(bf, tok, own_txt or ""))
            if bf["budget_truncated"]:
                n_trunc += 1
                if bf["mode_converted_replaced_to_appended"]:
                    n_conv += 1
                if len(prod_truncated) < 3:
                    prod_truncated.append(format_unit_test_example(bf, tok, own_txt or ""))

            prod_provenance.append(
                {
                    "id": q,
                    "eligible": True,
                    "initial_mode": bf["initial_mode"],
                    "mode": bf["mode"],
                    "budget_truncated": bf["budget_truncated"],
                    "pure_finished": bf["pure_finished"],
                    "pure_gen_tokens_len": bf["pure_gen_tokens_len"],
                    "pure_gen_stop_id": bf["pure_gen_stop_id"],
                    "raw_target_tokens_len_before_truncation": bf["raw_target_tokens_len_before_truncation"],
                    "target_tokens_len_incl_eos": bf["target_tokens_len"],
                    "pre_tokens_len": bf["pre_tokens_len"],
                    "box_tokens_len_w5": bf["box_in_target_tokens_len"],
                    "post_tokens_len_incl_eos": bf["post_tokens_len_incl_eos"],
                    "prefix_full_ids_sha256": bf["prefix_ids_sha256"],
                    "prefix_empty_ids_sha256": be["prefix_ids_sha256"],
                    "answer_ids_sha256": bf["answer_ids_sha256"],
                    "target_weights_sha256": bf["target_weights_sha256"],
                }
            )

        elig_ids_prod = sorted(prod_full.keys(), key=lambda x: train_ids.index(x))
        assert elig_ids_prod == train992_ids
        t_lens_prod = sorted(prod_full[q]["target_tokens_len"] for q in elig_ids_prod)
        seq_lens_prod = sorted(prod_full[q]["sequence_tokens"] for q in elig_ids_prod)
        step3t_token_budget = compute_schedule_token_budget_stats(
            prod_full, prod_empty, elig_ids_prod, seeds=(2047, 2049, 2050), steps=1500
        )

        prov_out = pkg_dir / "train993_self_v1_item_provenance.json"
        if not prov_out.exists():
            prov_out.write_text(json.dumps(prod_provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

        production_train993_section = {
            "pure_generation_source": train_pure_meta,
            "counts": {
                "n_train_total": len(train_ids),
                "n_eligible_train992": len(elig_ids_prod),
                "n_replaced_final": n_rep,
                "n_appended_final": n_app,
                "n_budget_truncated": n_trunc,
                "n_replaced_converted_to_appended_by_budget": n_conv,
                "n_pure_reached_512_among_eligible": n_pure_512_elig,
                "n_excluded_total": len(train_ids) - len(elig_ids_prod),
                "excluded_by_category": {
                    "no_gold_box_count": len(excl_no_gold),
                    "no_gold_box_ids": excl_no_gold,
                    "missing_pure_generation_count": len(excl_missing_gen),
                    "missing_pure_generation_ids": excl_missing_gen,
                    "box_exceeds_budget_count": len(excl_box_budget),
                    "box_exceeds_budget_ids": excl_box_budget,
                    "sequence_exceeds_max_seq_len_count": len(excl_seq_len),
                    "sequence_exceeds_max_seq_len_ids": excl_seq_len,
                },
            },
            "target_tokens_incl_eos_stats": {
                "min": t_lens_prod[0],
                "p25": t_lens_prod[len(t_lens_prod) // 4],
                "median": t_lens_prod[len(t_lens_prod) // 2],
                "mean": round(sum(t_lens_prod) / len(t_lens_prod), 2),
                "p75": t_lens_prod[(3 * len(t_lens_prod)) // 4],
                "p90": t_lens_prod[int(0.90 * len(t_lens_prod))],
                "max": t_lens_prod[-1],
            },
            "sequence_tokens_full_stats": {
                "mean": round(sum(seq_lens_prod) / len(seq_lens_prod), 2),
                "max": seq_lens_prod[-1],
                "all_fit_1536": bool(seq_lens_prod[-1] <= 1536),
                "all_fit_2048": bool(seq_lens_prod[-1] <= 2048),
            },
            "step3t_vs_step3s_token_budget_per_seed": {
                "step3t_self_v1_train992": step3t_token_budget,
                "step3s_solution_v1_s878": step3s_arm_b_token_budget,
            },
            "unit_test_examples_train992": {
                "replaced_3": prod_replaced,
                "appended_3": prod_appended,
                "budget_truncated_3": prod_truncated,
            },
            "aggregate_spec_full_sha256": spec_digest([prod_full[q] for q in elig_ids_prod]),
            "aggregate_spec_empty_sha256": spec_digest([prod_empty[q] for q in elig_ids_prod]),
        }

    end_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    try:
        git_commit = subprocess.check_output(["git", "-C", str(repo_root), "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        git_commit = None

    manifest = {
        "git_commit": git_commit,
        "script_sha256": sha256_file(Path(__file__)),
        "solution_v1_preserved_sha256": sha256_file(sol1_path),
        "answer_only_v2_preserved_sha256": sha256_file(v2_path),
        "g2v3_m3_full_train_sha256": sha256_file(g2v3_train_path),
        "g2v10_x5_reference_sha256": sha256_file(g2v10_x5_path) if g2v10_x5_path.exists() else EXPECTED_G2V10_X5_TRAIN_SHA,
        "policy_name": TARGET_POLICY_NAME,
        "x5_code_rule_citations": {
            "source_file": "scripts/g2v10_train.py",
            "source_sha256": EXPECTED_G2V10_X5_TRAIN_SHA,
            "connector_constant_line": "L33: CONNECTOR = \"\\n\\nTherefore, the final answer is \"",
            "build_target_text_lines": "L67-75 & L122-123: finished = r.get('stop_id') is not None; sp = last_boxed_span(own) if finished else None; replaced if sp is not None else appended with CONNECTOR + \\boxed{gold} + '.'",
            "separate_tokenization_and_budget_truncation_lines": "L125-146: ids_pre, ids_box, ids_post (+ [eos]) encoded separately; if total > 480, keep = max(0, 480 - len(conn_ids) - len(ids_box) - len(dot_ids)), ids_pre = ids_pre[:keep] + conn_ids, ids_post = dot_ids, mode replaced->appended",
            "answer_weight_and_loss_lines": "L144-145 & L195: s_w = [1.0]*len(ids_pre) + [5.0]*len(ids_box) + [1.0]*len(ids_post) covering full \\boxed{gold} span, normalized by w[sup].sum() / batch_size",
            "exclusion_and_skip_categories_lines": "L114-116 (no_gold_box), L118-120 (missing_pure_generation), L141-142 (box_exceeds_budget), L174-182 (sequence_exceeds_max_seq_len / sample skip)",
        },
        "fmt_instr": FMT_INSTR,
        "fmt_instr_sha256": sha256_text(FMT_INSTR),
        "connector": CONNECTOR,
        "connector_sha256": sha256_text(CONNECTOR),
        "eos_token_id": int(tok.eos_token_id),
        "max_train_target_tokens_incl_eos": DEFAULT_MAX_TRAIN_TARGET_TOKENS,
        "answer_weight": DEFAULT_ANSWER_WEIGHT,
        "tokenizer_verification": tok_check,
        "data_split_sha256": {
            "train_993": sha256_file(train_order_path),
            "dev_600": sha256_file(dev_order_path),
            "data_jsonl": sha256_file(data_jsonl),
        },
        "existing_train993_pure_gen_file_audit": {
            "searched_roots": [
                "D:/AI/CTS_file/INBOX",
                "D:/AI/cts/configs",
                "D:/AI/cts/data",
                "D:/AI/cts/results_s7",
                "D:/AI/cts/handoff",
                "D:/AI/cts_step3_local",
            ],
            "existing_train993_step3s_prompt_pure_gen_found": False,
            "x5_c_fmt_targets_excluded_per_sec3_1": True,
            "stage1_new_train993_pure_generation_required": True,
            "locked_train993_prompt_full_contract_sha256": train993_prompt_full_contract_sha256,
            "locked_train992_prompt_full_contract_sha256": train992_prompt_full_contract_sha256,
        },
        "train993_static_budget_and_exclusion_audit": {
            "n_train_total": len(train_ids),
            "n_eligible_with_gold_box_train992": len(train992_ids),
            "train992_eligible_ids_sha256": token_hash(train992_ids),
            "excluded_no_gold_box_count": len(no_gold_box_ids),
            "excluded_no_gold_box_ids": no_gold_box_ids,
            "excluded_box_exceeds_480_budget_count": 0,
            "excluded_box_exceeds_480_budget_ids": [],
            "max_min_required_budget_tokens_conn_plus_box_plus_dot_eos": max_min_required_budget_tokens,
            "max_possible_sequence_tokens_at_480_target_cap": max_possible_seq_tokens_at_480_cap,
            "excluded_seq_truncation_at_1536_count": 0,
            "excluded_seq_truncation_at_2048_count": 0,
            "skipped_training_samples_due_to_truncation_count": 0,
        },
        "step3s_arm_b_reference_token_budget_per_seed": step3s_arm_b_token_budget,
        "stage0_unit_tests": {
            "all_unit_checks_passed": True,
            "check_1_three_examples_each_mode_decoded": True,
            "check_2_all_targets_have_gold_box_and_eos": True,
            "check_3_weight_mask_matches_gold_box_positions": True,
            "suite_a_real_pure_generations_dev600": {
                "note": "Unit test only on existing EXE-52 dev600 pure greedy generations (ccaeb039...); never used for training or threshold selection",
                "pure_source_meta": dev_pure_meta,
                "n_verified": len(dev_unit_items),
                "n_replaced_final": dev_n_replaced,
                "n_appended_final": dev_n_appended,
                "n_budget_truncated": dev_n_truncated,
                "n_replaced_converted_to_appended_by_budget": dev_n_converted,
                "target_tokens_incl_eos_mean": round(sum(dev_target_lens) / len(dev_target_lens), 2),
                "target_tokens_incl_eos_median": dev_target_lens[len(dev_target_lens) // 2],
                "target_tokens_incl_eos_max": dev_target_lens[-1],
                "examples_replaced_3": dev_replaced_examples,
                "examples_appended_3": dev_appended_examples,
                "examples_budget_truncated_3": dev_truncated_examples,
            },
            "suite_b_synthetic_contract_train993": {
                "n_train_total_tested": len(train_ids),
                "n_eligible_train992_verified_full_and_empty": synth_train_verified_count,
                "n_ineligible_no_gold_box_verified": len(no_gold_box_ids),
                "examples_replaced_3": synth_train_replaced_examples,
                "examples_appended_3": synth_train_appended_examples,
                "examples_budget_truncated_3": synth_train_truncated_examples,
            },
        },
        "production_train993_self_v1": production_train993_section,
        "start_time": start_time,
        "end_time": end_time,
    }

    out_path = pkg_dir / out_manifest_name
    if out_path.exists():
        raise FileExistsError(f"Refusing to overwrite {out_path}")
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(
        f"[SELF-V1-OK] manifest={out_path.name} train992_elig={len(train992_ids)} "
        f"dev600_real_unit={len(dev_unit_items)} (rep={dev_n_replaced}, app={dev_n_appended}, trunc={dev_n_truncated}) "
        f"max_seq_cap={max_possible_seq_tokens_at_480_cap} checks=ALL_OK"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pure_gen_jsonl", default="", help="Optional path to train993 pure generation JSONL for Stage 1 manifest build")
    ap.add_argument("--out_manifest_name", default="self_v1_stage0_cpu_manifest.json")
    args = ap.parse_args()
    run_stage0_cpu_prep_and_unit_tests(pure_gen_jsonl_arg=args.pure_gen_jsonl, out_manifest_name=args.out_manifest_name)


if __name__ == "__main__":
    main()
