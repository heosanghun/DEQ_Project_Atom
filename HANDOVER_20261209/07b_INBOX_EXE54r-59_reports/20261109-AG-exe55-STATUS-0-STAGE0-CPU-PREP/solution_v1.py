#!/usr/bin/env python3
"""Step 3S Target Policy Builder & NLL Helper (`solution_v1_eos`, Rev 2 per CC `72b2a75`).

Implements `DECISION-CC-STEP3S-DRAFT-REV1-20261031.md` (`75e706e`) and `DECISION-CC-STEP3S-PREP-FIXES-20261031.md` (`72b2a75`):
  - Preserves `INBOX/20261030-AG-exe52-local/answer_only_v2.py` (`90f21335...`) untouched.
  - Uses the real runner's `load_tokenizer()` from `scripts/g2v3_m3_full_train.py`, recording helper & tokenizer SHA256s and verifying 100% prefix/target fingerprint parity with `answer_only_v2.py` across all 992 train items on CPU.
  - Requires exact character-to-token offsets (`offset_mapping` / `encode_with_offsets`) in `encode_solution_with_boxed_span`; rejects immediately if offsets are unavailable or non-contiguous (zero prefix-length estimation).
  - Renames `last_boxed_matches_gold` to `same_source_gold_extract_ok` ("같은 원문에서 정답 추출 성공").
  - Provides `build_answer_only_v2_token_contract` so Arm A, Arm B, Pure (`row1_pure`), and None (`row7_R_none`) record and cross-verify identical `answer_only_v2_token_contract` fingerprints.
"""
from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Optional

FMT_INSTR = "Put your final answer within \\boxed{}."
DEFAULT_EOS_TOKEN_ID = 1
BOX = "\\boxed{"
TARGET_POLICY_NAME = "solution_v1_eos"
DEFAULT_MAX_TRAIN_TARGET_TOKENS = 448  # Excludes prefix, INCLUDES EOS (per REV1 §3.2)

EXPECTED_TRAIN_ORDER_SHA = "3088a153f1d7ffabf77423a9354cd97795b9dae2daa7f429255bacfd4293784c"
EXPECTED_DATA_JSONL_SHA = "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df"
EXPECTED_ANSWER_ONLY_V2_SHA = "90f21335d1b7e158ade1ce001961ce94ef2c7d36d40b921be960a6a414ae7458"
EXPECTED_G2V3_M3_TRAIN_SHA = "36e0f18addc8d46f6d8bf376cd95e89cf9eb75a1f15c4e8b714141efe5a49c99"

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
    """Return (start, end) of the last complete \\boxed{...} span in text, or None."""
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
    """Extract non-empty inner content of the last complete \\boxed{...} in solution."""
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
    """Build chat-templated prompt token IDs under a fixed problem input policy (`full` or `empty`)."""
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


def encode_solution_with_boxed_span(
    tok: Any,
    solution_text: str,
    box_char_span: tuple[int, int],
) -> tuple[list[int], list[int]]:
    """Encode `solution_text` without special tokens and return `(solution_ids, boxed_token_indices_in_solution)`.

    Per `DECISION-CC-STEP3S-PREP-FIXES-20261031.md` §1.5:
      - Requires exact character offsets (`encode_with_offsets`, `return_offsets_mapping=True`, or `tok._tokenizer.encode`).
      - Rejects immediately (`ValueError`) if offsets are unavailable, None, or fail to yield a non-empty contiguous span.
      - Never estimates boxed token positions from prefix substring tokenization lengths.
    """
    cs_box, ce_box = int(box_char_span[0]), int(box_char_span[1])
    if cs_box < 0 or ce_box <= cs_box or ce_box > len(solution_text):
        raise ValueError(f"invalid box_char_span={box_char_span} for solution_text len={len(solution_text)}")

    sol_ids: Optional[list[int]] = None
    offsets: Optional[list[tuple[int, int]]] = None

    if hasattr(tok, "encode_with_offsets"):
        s_ids, offs = tok.encode_with_offsets(solution_text, add_special_tokens=False)
        if offs is None:
            raise ValueError("encode_with_offsets returned None offsets")
        sol_ids = [int(x) for x in s_ids]
        offsets = [(int(a), int(b)) for a, b in offs]
    elif hasattr(tok, "_tokenizer") and hasattr(tok._tokenizer, "encode"):
        enc = tok._tokenizer.encode(solution_text, add_special_tokens=False)
        if getattr(enc, "offsets", None) is None:
            raise ValueError("tok._tokenizer.encode did not provide offsets")
        sol_ids = [int(x) for x in enc.ids]
        offsets = [(int(a), int(b)) for a, b in enc.offsets]
    elif callable(tok):
        try:
            out = tok(solution_text, add_special_tokens=False, return_offsets_mapping=True)
        except Exception as e:
            raise ValueError(f"Tokenizer callable failed with return_offsets_mapping=True: {e}") from e
        if not isinstance(out, dict) and not hasattr(out, "__getitem__"):
            raise ValueError("Tokenizer callable did not return a mapping with offset_mapping")
        if "offset_mapping" not in out or out["offset_mapping"] is None:
            raise ValueError("Tokenizer callable did not return offset_mapping")
        sol_ids = [int(x) for x in out["input_ids"]]
        offsets = [(int(a), int(b)) for a, b in out["offset_mapping"]]
    else:
        raise ValueError(
            "Tokenizer does not provide exact character offsets (requires encode_with_offsets, _tokenizer.encode, or return_offsets_mapping=True)"
        )

    if sol_ids is None or offsets is None or len(sol_ids) != len(offsets):
        raise ValueError("Missing or length-mismatched solution token IDs and character offsets")

    box_idx = [i for i, (cs, ce) in enumerate(offsets) if int(ce) > cs_box and int(cs) < ce_box]
    if not box_idx or box_idx != list(range(box_idx[0], box_idx[-1] + 1)):
        raise ValueError(
            f"Exact offset_mapping failed to produce a non-empty contiguous token span for box_char_span={box_char_span}"
        )
    return sol_ids, box_idx


def build_answer_only_v2_token_contract(ao2_item: dict[str, Any]) -> dict[str, Any]:
    """Build canonical 12-key `answer_only_v2_token_contract` dictionary (per `DECISION-CC-STEP3S-PREP-FIXES-20261031.md` §1.6)
    matching `step3_rgate.py` `evidence_token_contract` for cross-verification across Arm A, Arm B, Pure, and None.
    """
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


def build_solution_v1_item(
    tok: Any,
    item_id: int,
    prompt_text: str,
    solution_text: str,
    prompt_mode: str = "full",
    max_target_tokens: Optional[int] = DEFAULT_MAX_TRAIN_TARGET_TOKENS,
    max_seq_len: int = 2048,
    eos_token_id: int = DEFAULT_EOS_TOKEN_ID,
) -> dict[str, Any]:
    """Construct `solution_v1_eos` item with MATH reference `solution` + `EOS` in `loss_mask`.

    Contract per `DECISION-CC-STEP3S-DRAFT-REV1-20261031.md` §3 and `DECISION-CC-STEP3S-PREP-FIXES-20261031.md` §1:
      1. Verifies non-empty `solution_text` and non-empty final `\\boxed{gold}` extracted from the same solution text.
         Preserves any trailing text after the last `\\boxed{gold}` verbatim.
         Rejects if `eos_token_id` already appears inside `solution_ids` (no duplicate EOS).
      2. Counts target tokens excluding prefix and INCLUDING EOS:
         `target_tokens_len = len(solution_ids) + 1`.
         If `max_target_tokens` is not None (default 448 for train) and `target_tokens_len > max_target_tokens`,
         returns `eligible=False, reason='target_exceeds_448_tokens'` without truncating.
      3. Uses exact character offsets (never prefix estimation) to locate `final_boxed_in_solution`.
      4. Sets `loss_mask = [False] * len(prompt_ids) + [True] * len(target_ids)`.
    """
    if not isinstance(solution_text, str) or not solution_text.strip():
        return {"id": int(item_id), "eligible": False, "reason": "empty_solution_text"}

    sp = last_boxed_span(solution_text)
    gold = gold_answer(solution_text)
    if sp is None or gold is None:
        return {"id": int(item_id), "eligible": False, "reason": "no_gold_box"}

    box_str = f"\\boxed{{{gold}}}"
    parse_boxed_answer_strict(box_str)
    all_spans = all_boxed_spans(solution_text)
    trailing_text = solution_text[sp[1] :]
    has_nested_braces = ("{" in gold) or ("}" in gold)

    prompt_ids = build_prompt_ids(tok, prompt_text, prompt_mode=prompt_mode)
    solution_ids, box_rel_indices = encode_solution_with_boxed_span(tok, solution_text, sp)
    standalone_box_ids = [int(x) for x in tok.encode(box_str, add_special_tokens=False)]
    if not solution_ids:
        return {"id": int(item_id), "eligible": False, "reason": "empty_solution_tokens"}
    if not standalone_box_ids or not box_rel_indices:
        return {"id": int(item_id), "eligible": False, "reason": "empty_box_tokens"}

    if int(eos_token_id) in solution_ids:
        return {"id": int(item_id), "eligible": False, "reason": "duplicate_eos_in_solution_tokens"}

    target_ids = solution_ids + [int(eos_token_id)]
    target_tokens_len = len(target_ids)  # Excludes prefix, INCLUDES EOS (per §3.2)

    if max_target_tokens is not None and target_tokens_len > int(max_target_tokens):
        return {
            "id": int(item_id),
            "eligible": False,
            "reason": f"target_exceeds_{int(max_target_tokens)}_tokens",
            "solution_tokens_len": len(solution_ids),
            "target_tokens_len": target_tokens_len,
            "prompt_tokens_len": len(prompt_ids),
        }

    input_ids = prompt_ids + target_ids
    if len(input_ids) > max_seq_len:
        return {
            "id": int(item_id),
            "eligible": False,
            "reason": "sequence_exceeds_max_seq_len",
            "solution_tokens_len": len(solution_ids),
            "target_tokens_len": target_tokens_len,
            "sequence_tokens": len(input_ids),
        }

    first_ans_pos = len(prompt_ids)
    prefix_positions = list(range(0, first_ans_pos))
    solution_positions = list(range(first_ans_pos, first_ans_pos + len(solution_ids)))
    final_boxed_positions_in_solution = [first_ans_pos + i for i in box_rel_indices]
    eos_position = first_ans_pos + len(solution_ids)
    answer_positions = solution_positions + [eos_position]
    loss_mask = [False] * first_ans_pos + [True] * len(answer_positions)

    assert len(loss_mask) == len(input_ids)
    assert all(m is False for m in loss_mask[:first_ans_pos]), "Prompt tokens must never be covered by loss_mask"
    assert all(m is True for m in loss_mask[first_ans_pos:]), "All solution + EOS tokens must be covered by loss_mask"
    assert input_ids[eos_position] == int(eos_token_id)
    assert loss_mask[eos_position] is True
    assert [input_ids[p] for p in answer_positions] == target_ids

    # Also compute the exact 12-key answer_only_v2_token_contract for this item using the same prompt_ids and standalone_box_ids
    ao2_target_ids = standalone_box_ids + [int(eos_token_id)]
    ao2_input_ids = prompt_ids + ao2_target_ids
    ao2_eos_pos = first_ans_pos + len(standalone_box_ids)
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
        "box_ids_sha256": token_hash(standalone_box_ids),
        "answer_ids_sha256": token_hash(ao2_target_ids),
        "token_ids_sha256": token_hash(ao2_input_ids),
    }

    return {
        "id": int(item_id),
        "eligible": True,
        "policy": TARGET_POLICY_NAME,
        "prompt_mode": prompt_mode,
        "gold_answer": gold,
        "same_source_gold_extract_ok": True,
        "box_str": box_str,
        "boxed_count_in_solution": len(all_spans),
        "has_nested_braces_in_boxed": has_nested_braces,
        "trailing_chars_after_last_boxed": len(trailing_text),
        "eos_token_id": int(eos_token_id),
        "eos_included_in_loss": True,
        "eos_already_in_solution_tokens": False,
        "prompt_tokens_len": len(prompt_ids),
        "prefix_cot_tokens_len": box_rel_indices[0],
        "solution_tokens_len": len(solution_ids),
        "final_boxed_in_solution_tokens_len": len(final_boxed_positions_in_solution),
        "standalone_boxed_tokens_len": len(standalone_box_ids),
        # Compatibility aliases used by step3_rgate.py NLL & contract helpers:
        "box_tokens_len": len(solution_ids),
        "eos_tokens_len": 1,
        "answer_tokens_len": target_tokens_len,
        "target_tokens_len": target_tokens_len,
        "sequence_tokens": len(input_ids),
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
        "input_ids": input_ids,
        "loss_mask": loss_mask,
        "prompt_sha256": sha256_text(prompt_text if prompt_mode == "full" else ""),
        "fmt_instr_sha256": sha256_text(FMT_INSTR),
        "solution_text_sha256": sha256_text(solution_text),
        "box_text_sha256": sha256_text(box_str),
        "prefix_ids_sha256": token_hash(input_ids[:first_ans_pos]),
        "solution_ids_sha256": token_hash(solution_ids),
        "box_ids_sha256": token_hash(solution_ids),
        "standalone_boxed_ids_sha256": token_hash(standalone_box_ids),
        "answer_ids_sha256": token_hash(target_ids),
        "token_ids_sha256": token_hash(input_ids),
        "answer_only_v2_token_contract": ao2_contract,
    }


def compute_solution_and_eos_nll(
    head: Any,
    hidden: Any,
    ids: Any,
    solution_positions: list[int],
    final_boxed_positions_in_solution: list[int],
    eos_position: int,
    final_logit_softcapping: Optional[float] = None,
    softcap: Optional[float] = None,
) -> dict[str, Any]:
    """Compute Step 3S NLL decompositions (a) `solution_plus_eos`, (b) `final_boxed_in_solution_only`, `solution_only`, and `eos_only`."""
    import torch
    import torch.nn.functional as F

    if not solution_positions:
        raise ValueError("solution_positions must be non-empty")
    if not final_boxed_positions_in_solution:
        raise ValueError("final_boxed_positions_in_solution must be non-empty")
    answer_positions = list(solution_positions) + [int(eos_position)]
    if min(answer_positions) < 1 or max(answer_positions) >= ids.shape[1]:
        raise ValueError("invalid solution/eos token positions")
    if hidden.shape[:2] != ids.shape:
        raise ValueError("hidden/token shape mismatch")
    if int(eos_position) != int(solution_positions[-1]) + 1:
        raise ValueError("eos_position must immediately follow solution_positions")

    eff_softcap = (
        softcap
        if softcap is not None
        else (final_logit_softcapping if final_logit_softcapping is not None else get_final_logit_softcap(head))
    )
    pos = torch.tensor(answer_positions, device=hidden.device, dtype=torch.long)
    logits = apply_logit_softcap(head(hidden.index_select(1, pos - 1)), eff_softcap)
    target = ids.index_select(1, pos)
    values = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), target.reshape(-1), reduction="none")
    if not bool(torch.isfinite(values).all()):
        raise FloatingPointError("non-finite solution/eos NLL")

    n_sol = len(solution_positions)
    sol_vals = values[:n_sol]
    eos_vals = values[n_sol:]
    if int(eos_vals.numel()) != 1:
        raise RuntimeError("expected exactly 1 EOS token in decomposition")

    first_sol_pos = int(solution_positions[0])
    rel_box_idx = [int(p) - first_sol_pos for p in final_boxed_positions_in_solution]
    if min(rel_box_idx) < 0 or max(rel_box_idx) >= n_sol:
        raise ValueError("final_boxed_positions_in_solution out of range of solution_positions")
    box_idx_t = torch.tensor(rel_box_idx, device=values.device, dtype=torch.long)
    box_in_sol_vals = sol_vals.index_select(0, box_idx_t)

    sol_plus_eos_dict = {
        "mean": float(values.mean().item()),
        "sum": float(values.sum().item()),
        "tokens": int(values.numel()),
    }
    sol_only_dict = {
        "mean": float(sol_vals.mean().item()),
        "sum": float(sol_vals.sum().item()),
        "tokens": int(sol_vals.numel()),
    }
    box_in_sol_dict = {
        "mean": float(box_in_sol_vals.mean().item()),
        "sum": float(box_in_sol_vals.sum().item()),
        "tokens": int(box_in_sol_vals.numel()),
    }
    eos_only_dict = {
        "mean": float(eos_vals.mean().item()),
        "sum": float(eos_vals.sum().item()),
        "tokens": 1,
    }
    return {
        "final_logit_softcapping": eff_softcap,
        "solution_plus_eos": sol_plus_eos_dict,
        "solution_only": sol_only_dict,
        "final_boxed_in_solution_only": box_in_sol_dict,
        "eos_only": eos_only_dict,
        # Compatibility keys for generic callers:
        "box_plus_eos": sol_plus_eos_dict,
        "box_only": sol_only_dict,
    }


def verify_item_loss_mask_contract(item: dict[str, Any]) -> dict[str, Any]:
    """CPU self-check (§7.2): verify (1) loss_mask covers entire solution + EOS, (2) excludes all prompt tokens, and (3) shifted causal alignment."""
    if not item.get("eligible"):
        raise ValueError(f"Cannot verify loss_mask on ineligible item {item.get('id')}")
    input_ids = item["input_ids"]
    loss_mask = item["loss_mask"]
    first_pos = int(item["first_answer_token_pos"])
    sol_len = int(item["solution_tokens_len"])
    target_len = int(item["target_tokens_len"])
    eos_pos = int(item["eos_position"])
    ans_pos = item["answer_positions"]
    causal_pos = item["causal_logit_positions"]
    box_in_sol_pos = item["final_boxed_positions_in_solution"]

    prompt_mask_slice = loss_mask[:first_pos]
    target_mask_slice = loss_mask[first_pos:]

    check_prompt_excluded = (
        len(prompt_mask_slice) == int(item["prompt_tokens_len"])
        and all(m is False for m in prompt_mask_slice)
        and min(ans_pos) == first_pos
        and min(causal_pos) == first_pos - 1
    )
    check_solution_and_eos_covered = (
        target_len == sol_len + 1
        and len(target_mask_slice) == target_len
        and all(m is True for m in target_mask_slice)
        and ans_pos == list(range(first_pos, first_pos + target_len))
        and causal_pos == [p - 1 for p in ans_pos]
        and eos_pos == first_pos + sol_len
        and int(input_ids[eos_pos]) == int(item["eos_token_id"])
        and int(item["eos_token_id"]) not in input_ids[first_pos:eos_pos]
        and sum(1 for m in loss_mask if m) == target_len
        and min(box_in_sol_pos) >= first_pos
        and max(box_in_sol_pos) < eos_pos
    )
    if not check_prompt_excluded:
        raise AssertionError(f"Prompt mask exclusion failed on item {item['id']}")
    if not check_solution_and_eos_covered:
        raise AssertionError(f"Solution+EOS mask coverage failed on item {item['id']}")
    return {
        "id": int(item["id"]),
        "prompt_excluded_ok": True,
        "solution_and_eos_covered_ok": True,
        "shifted_causal_positions_ok": True,
        "no_duplicate_eos_ok": True,
        "prompt_tokens_false_count": len(prompt_mask_slice),
        "target_tokens_true_count": len(target_mask_slice),
    }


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


def spec_digest(elig_rows: list[dict]) -> str:
    return hashlib.sha256(
        json.dumps(
            [
                {
                    "id": r["id"],
                    "prompt_mode": r["prompt_mode"],
                    "prompt_sha256": r["prompt_sha256"],
                    "fmt_instr_sha256": r["fmt_instr_sha256"],
                    "solution_text_sha256": r["solution_text_sha256"],
                    "box_text_sha256": r["box_text_sha256"],
                    "prefix_ids_sha256": r["prefix_ids_sha256"],
                    "solution_ids_sha256": r["solution_ids_sha256"],
                    "answer_ids_sha256": r["answer_ids_sha256"],
                    "token_ids_sha256": r["token_ids_sha256"],
                    "prefix_span": r["prefix_span"],
                    "solution_span": r["solution_span"],
                    "final_boxed_in_solution_span": r["final_boxed_in_solution_span"],
                    "eos_span": r["eos_span"],
                    "loss_mask_true_count": sum(1 for m in r["loss_mask"] if m),
                    "answer_only_v2_token_contract": r["answer_only_v2_token_contract"],
                }
                for r in elig_rows
            ],
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()


def main() -> None:
    start_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    pkg_dir = Path(__file__).resolve().parent
    repo_root = pkg_dir.parents[1]
    cc_root = repo_root / "INBOX" / "20261025-0210-CC-x8a-rootcause"
    v2_path = repo_root / "INBOX" / "20261030-AG-exe52-local" / "answer_only_v2.py"
    source_root = Path("D:/AI/cts_step3_local/source_root")
    if not source_root.exists():
        source_root = Path("D:/AI/cts")
    g2v3_train_path = source_root / "scripts" / "g2v3_m3_full_train.py"

    if sha256_file(v2_path) != EXPECTED_ANSWER_ONLY_V2_SHA:
        raise RuntimeError(f"answer_only_v2.py SHA mismatch: {sha256_file(v2_path)}")
    if sha256_file(g2v3_train_path) != EXPECTED_G2V3_M3_TRAIN_SHA:
        raise RuntimeError(f"g2v3_m3_full_train.py SHA mismatch: {sha256_file(g2v3_train_path)}")

    ao2_mod = load_module_from_path("answer_only_v2", v2_path)

    cts_local = Path("D:/AI/cts")
    tok_dir = cts_local / "gemma-4-E4B-it"
    if not tok_dir.exists():
        tok_dir = cts_local / "gemma-4-E4B"
    data_jsonl = cts_local / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    train_order_path = cc_root / "server_runtime_snapshot" / "configs" / "s7_train_993.json"

    if sha256_file(train_order_path) != EXPECTED_TRAIN_ORDER_SHA:
        raise RuntimeError("train_order SHA mismatch")
    if sha256_file(data_jsonl) != EXPECTED_DATA_JSONL_SHA:
        raise RuntimeError("data_jsonl SHA mismatch")

    # Per DECISION-CC-STEP3S-PREP-FIXES-20261031.md §1.5:
    # Load the actual runner's `load_tokenizer()` from `scripts/g2v3_m3_full_train.py`!
    if str(source_root / "scripts") not in sys.path:
        sys.path.insert(0, str(source_root / "scripts"))
    g2v3_mod = load_module_from_path("g2v3_m3_full_train", g2v3_train_path)
    tok = g2v3_mod.load_tokenizer()
    tok_check = verify_tokenizer_and_eos(tok, tok_dir)
    ao2_tok_check = ao2_mod.verify_tokenizer_and_eos(tok, tok_dir)

    fast_tok = FastRustTokenizerAdapter(Path(tok_check["resolved_tokenizer_dir"]))

    tj = json.loads(train_order_path.read_text(encoding="utf-8"))
    train_ids = [int(x) for x in (tj["indices"] if isinstance(tj, dict) else tj)]
    assert len(train_ids) == 993

    # Strictly read ONLY train_993 (never dev_600) per CC DECISION-CC-STEP3S-DRAFT-REV1 §7
    records = load_authorized_records(data_jsonl, train_ids)

    # 1. Audit all 993 train items using the real `load_tokenizer()` and cross-check against `answer_only_v2.py`
    train_992_target_lens: dict[int, int] = {}
    train_992_sol_lens: dict[int, int] = {}
    per_item_provenance: list[dict[str, Any]] = []
    multi_boxed_ids: list[int] = []
    nested_brace_ids: list[int] = []
    trailing_text_ids: list[int] = []
    duplicate_eos_ids: list[int] = []
    no_gold_box_ids: list[int] = []

    prefix_match_992_full = 0
    prefix_match_992_empty = 0
    ao2_box_match_992 = 0
    fast_adapter_match_992 = 0

    for q in train_ids:
        prob = records[q]["prompt"]
        sol = records[q]["solution"]
        sp = last_boxed_span(sol)
        gold = gold_answer(sol)
        if sp is None or gold is None:
            no_gold_box_ids.append(q)
            per_item_provenance.append(
                {
                    "id": q,
                    "eligible_992": False,
                    "eligible_step3s_878": False,
                    "exclude_reason": "no_gold_box",
                    "solution_sha256": sha256_text(sol),
                }
            )
            continue

        all_sp = all_boxed_spans(sol)
        if len(all_sp) > 1:
            multi_boxed_ids.append(q)
        if "{" in gold or "}" in gold:
            nested_brace_ids.append(q)
        tail = sol[sp[1] :]
        if tail.strip():
            trailing_text_ids.append(q)

        # Build un-capped items with real `load_tokenizer()` for both `solution_v1` and `answer_only_v2`
        sol_full_uncapped = build_solution_v1_item(
            tok, q, prob, sol, prompt_mode="full", max_target_tokens=None, max_seq_len=8192, eos_token_id=int(tok.eos_token_id)
        )
        sol_empty_uncapped = build_solution_v1_item(
            tok, q, prob, sol, prompt_mode="empty", max_target_tokens=None, max_seq_len=8192, eos_token_id=int(tok.eos_token_id)
        )
        ao2_full = ao2_mod.build_answer_only_v2_item(
            tok, q, prob, sol, prompt_mode="full", max_seq_len=8192, eos_token_id=int(tok.eos_token_id)
        )
        ao2_empty = ao2_mod.build_answer_only_v2_item(
            tok, q, prob, sol, prompt_mode="empty", max_seq_len=8192, eos_token_id=int(tok.eos_token_id)
        )
        assert sol_full_uncapped["eligible"] and sol_empty_uncapped["eligible"]
        assert ao2_full["eligible"] and ao2_empty["eligible"]

        if sol_full_uncapped["prefix_ids_sha256"] == ao2_full["prefix_ids_sha256"]:
            prefix_match_992_full += 1
        else:
            raise AssertionError(f"Full prefix SHA mismatch between solution_v1 and answer_only_v2 on item {q}")

        if sol_empty_uncapped["prefix_ids_sha256"] == ao2_empty["prefix_ids_sha256"]:
            prefix_match_992_empty += 1
        else:
            raise AssertionError(f"Empty prefix SHA mismatch between solution_v1 and answer_only_v2 on item {q}")

        if (
            sol_full_uncapped["standalone_boxed_ids_sha256"] == ao2_full["box_ids_sha256"]
            and sol_full_uncapped["answer_only_v2_token_contract"] == build_answer_only_v2_token_contract(ao2_full)
        ):
            ao2_box_match_992 += 1
        else:
            raise AssertionError(f"answer_only_v2 token contract mismatch on item {q}")

        fast_full = build_solution_v1_item(
            fast_tok, q, prob, sol, prompt_mode="full", max_target_tokens=None, max_seq_len=8192, eos_token_id=int(tok.eos_token_id)
        )
        if (
            fast_full["prefix_ids_sha256"] == sol_full_uncapped["prefix_ids_sha256"]
            and fast_full["solution_ids_sha256"] == sol_full_uncapped["solution_ids_sha256"]
            and fast_full["answer_ids_sha256"] == sol_full_uncapped["answer_ids_sha256"]
            and fast_full["token_ids_sha256"] == sol_full_uncapped["token_ids_sha256"]
            and fast_full["final_boxed_in_solution_span"] == sol_full_uncapped["final_boxed_in_solution_span"]
        ):
            fast_adapter_match_992 += 1
        else:
            raise AssertionError(f"FastRustTokenizerAdapter vs real load_tokenizer() mismatch on item {q}")

        s_len = int(sol_full_uncapped["solution_tokens_len"])
        t_len = int(sol_full_uncapped["target_tokens_len"])
        if sol_full_uncapped["eos_already_in_solution_tokens"]:
            duplicate_eos_ids.append(q)
        train_992_sol_lens[q] = s_len
        train_992_target_lens[q] = t_len
        is_elig_878 = t_len <= DEFAULT_MAX_TRAIN_TARGET_TOKENS
        per_item_provenance.append(
            {
                "id": q,
                "eligible_992": True,
                "eligible_step3s_878": is_elig_878,
                "exclude_reason": None if is_elig_878 else "target_exceeds_448_tokens",
                "solution_sha256": sha256_text(sol),
                "gold_answer_sha256": sha256_text(gold),
                "same_source_gold_extract_ok": True,
                "boxed_count": len(all_sp),
                "has_nested_braces_in_boxed": ("{" in gold or "}" in gold),
                "trailing_chars_after_last_boxed": len(tail),
                "solution_tokens_len": s_len,
                "target_tokens_len_incl_eos": t_len,
                "prefix_full_ids_sha256": sol_full_uncapped["prefix_ids_sha256"],
                "prefix_empty_ids_sha256": sol_empty_uncapped["prefix_ids_sha256"],
                "solution_ids_sha256": sol_full_uncapped["solution_ids_sha256"],
                "answer_ids_sha256": sol_full_uncapped["answer_ids_sha256"],
                "final_boxed_in_solution_span": sol_full_uncapped["final_boxed_in_solution_span"],
                "answer_only_v2_target_sha256": ao2_full["answer_ids_sha256"],
            }
        )

    assert no_gold_box_ids == [1011]
    assert len(duplicate_eos_ids) == 0
    assert prefix_match_992_full == 992
    assert prefix_match_992_empty == 992
    assert ao2_box_match_992 == 992
    assert fast_adapter_match_992 == 992

    sorted_target_lens = sorted(train_992_target_lens.values())
    sorted_sol_lens = sorted(train_992_sol_lens.values())
    n992 = len(sorted_target_lens)

    exceeding_448_items = [
        {
            "id": q,
            "solution_tokens_len": train_992_sol_lens[q],
            "target_tokens_len_incl_eos": train_992_target_lens[q],
        }
        for q in train_ids
        if q in train_992_target_lens and train_992_target_lens[q] > DEFAULT_MAX_TRAIN_TARGET_TOKENS
    ]
    exceeding_448_ids = [x["id"] for x in exceeding_448_items]
    eligible_878_ids = [
        q for q in train_ids if q in train_992_target_lens and train_992_target_lens[q] <= DEFAULT_MAX_TRAIN_TARGET_TOKENS
    ]
    elig_target_lens = sorted(train_992_target_lens[q] for q in eligible_878_ids)
    boundary_440_456 = [
        {
            "id": q,
            "solution_tokens_len": train_992_sol_lens[q],
            "target_tokens_len_incl_eos": train_992_target_lens[q],
            "included_in_S": train_992_target_lens[q] <= DEFAULT_MAX_TRAIN_TARGET_TOKENS,
        }
        for q in train_ids
        if q in train_992_target_lens and 440 <= train_992_target_lens[q] <= 456
    ]

    train_distribution = {
        "n_train_total": len(train_ids),
        "n_with_valid_gold_box_train992": n992,
        "no_gold_box_excluded_ids": no_gold_box_ids,
        "max_target_tokens_incl_eos_cap": DEFAULT_MAX_TRAIN_TARGET_TOKENS,
        "target_verification_note": (
            "same_source_gold_extract_ok=True indicates successful extraction of non-empty final \\boxed{gold} "
            "from the same MATH reference solution string (not an independent external grader or formal proof check); "
            "trailing text after final \\boxed{gold} preserved verbatim."
        ),
        "special_cases_in_train992": {
            "multiple_boxed_spans_count": len(multi_boxed_ids),
            "multiple_boxed_spans_ids": multi_boxed_ids,
            "nested_braces_in_boxed_count": len(nested_brace_ids),
            "trailing_non_whitespace_after_last_boxed_count": len(trailing_text_ids),
            "duplicate_eos_in_solution_tokens_count": len(duplicate_eos_ids),
        },
        "boundary_440_to_456_target_tokens_incl_eos": boundary_440_456,
        "all_992_target_tokens_incl_eos": {
            "min": sorted_target_lens[0],
            "p10": sorted_target_lens[int(0.10 * n992)],
            "p25": sorted_target_lens[n992 // 4],
            "median": sorted_target_lens[n992 // 2],
            "mean": round(sum(sorted_target_lens) / n992, 2),
            "p75": sorted_target_lens[(3 * n992) // 4],
            "p90": sorted_target_lens[int(0.90 * n992)],
            "p95": sorted_target_lens[int(0.95 * n992)],
            "max": sorted_target_lens[-1],
        },
        "all_992_solution_tokens_excl_eos": {
            "min": sorted_sol_lens[0],
            "p25": sorted_sol_lens[n992 // 4],
            "median": sorted_sol_lens[n992 // 2],
            "mean": round(sum(sorted_sol_lens) / n992, 2),
            "p75": sorted_sol_lens[(3 * n992) // 4],
            "p90": sorted_sol_lens[int(0.90 * n992)],
            "p95": sorted_sol_lens[int(0.95 * n992)],
            "max": sorted_sol_lens[-1],
        },
        "eligible_S_878_target_tokens_incl_eos": {
            "n_eligible": len(eligible_878_ids),
            "min": elig_target_lens[0],
            "p25": elig_target_lens[len(elig_target_lens) // 4],
            "median": elig_target_lens[len(elig_target_lens) // 2],
            "mean": round(sum(elig_target_lens) / len(elig_target_lens), 2),
            "p75": elig_target_lens[(3 * len(elig_target_lens)) // 4],
            "p90": elig_target_lens[int(0.90 * len(elig_target_lens))],
            "max": elig_target_lens[-1],
            "eligible_ids_sha256": token_hash(eligible_878_ids),
            "eligible_ids": eligible_878_ids,
        },
        "excluded_over_448": {
            "n_excluded_over_448": len(exceeding_448_ids),
            "n_excluded_total_from_993": len(no_gold_box_ids) + len(exceeding_448_ids),
            "excluded_length_sha256": token_hash(exceeding_448_ids),
            "excluded_over_448_ids_sha256": token_hash(exceeding_448_ids),
            "skipped_items_all_sha256": token_hash([int(q) for q in train_ids if int(q) not in set(eligible_878_ids)]),
            "skipped_items_all_ids": [int(q) for q in train_ids if int(q) not in set(eligible_878_ids)],
            "excluded_over_448_ids": exceeding_448_ids,
            "excluded_over_448_details": exceeding_448_items,
        },
        "per_item_provenance_sha256": sha256_bytes(
            json.dumps(per_item_provenance, separators=(",", ":")).encode("utf-8")
        ),
        "per_item_provenance_compact_json_sha256": sha256_bytes(
            json.dumps(per_item_provenance, separators=(",", ":")).encode("utf-8")
        ),
        "per_item_provenance_file_sha256": sha256_bytes(
            (json.dumps(per_item_provenance, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        ),
    }

    # 2. Build train_993 under full & empty modes and verify loss_mask & context length contracts
    splits_summary = {}
    built_cache = {}
    for pmode in ("full", "empty"):
        built = [
            build_solution_v1_item(
                tok,
                q,
                records[q]["prompt"],
                records[q]["solution"],
                prompt_mode=pmode,
                max_target_tokens=DEFAULT_MAX_TRAIN_TARGET_TOKENS,
                max_seq_len=2048,
                eos_token_id=int(tok.eos_token_id),
            )
            for q in train_ids
        ]
        elig = [r for r in built if r["eligible"]]
        skip = [r for r in built if not r["eligible"]]
        for r in elig:
            verify_item_loss_mask_contract(r)
        key = f"train_993_{pmode}"
        built_cache[key] = {r["id"]: r for r in elig}
        target_lens = [r["target_tokens_len"] for r in elig]
        seq_lens = [r["sequence_tokens"] for r in elig]
        splits_summary[key] = {
            "split": "train_993",
            "prompt_mode": pmode,
            "max_target_tokens_incl_eos_cap": DEFAULT_MAX_TRAIN_TARGET_TOKENS,
            "n_total": len(train_ids),
            "n_eligible": len(elig),
            "n_skipped": len(skip),
            "target_tokens_incl_eos_mean": round(sum(target_lens) / len(target_lens), 2),
            "target_tokens_incl_eos_median": sorted(target_lens)[len(target_lens) // 2],
            "target_tokens_incl_eos_max": max(target_lens),
            "sequence_tokens_mean": round(sum(seq_lens) / len(seq_lens), 2),
            "sequence_tokens_max": max(seq_lens),
            "model_context_limit_check_max_seq_le_1536": bool(max(seq_lens) <= 1536),
            "loss_mask_covers_entire_solution_and_eos_all_items": True,
            "loss_mask_excludes_prompt_tokens_all_items": True,
            "shifted_causal_logit_positions_verified_all_items": True,
            "aggregate_spec_sha256": spec_digest(elig),
        }

    full_map = built_cache["train_993_full"]
    empty_map = built_cache["train_993_empty"]
    assert set(full_map.keys()) == set(empty_map.keys()) == set(eligible_878_ids)
    diffs = []
    for q, r_full in full_map.items():
        r_emp = empty_map[q]
        diff = r_full["prompt_tokens_len"] - r_emp["prompt_tokens_len"]
        assert diff > 0, f"problem drop did not remove tokens on item {q}"
        assert r_full["first_answer_token_pos"] - r_emp["first_answer_token_pos"] == diff
        assert r_full["solution_ids_sha256"] == r_emp["solution_ids_sha256"]
        assert r_full["answer_ids_sha256"] == r_emp["answer_ids_sha256"]
        diffs.append(diff)
    splits_summary["train_993_problem_drop_verification"] = {
        "n_verified": len(diffs),
        "all_items_physically_shortened": True,
        "removed_problem_tokens_min": min(diffs),
        "removed_problem_tokens_median": sorted(diffs)[len(diffs) // 2],
        "removed_problem_tokens_max": max(diffs),
    }

    real_load_tokenizer_cross_check = {
        "runner_helper_script": str(g2v3_train_path),
        "runner_helper_script_sha256": sha256_file(g2v3_train_path),
        "answer_only_v2_script": str(v2_path),
        "answer_only_v2_script_sha256": sha256_file(v2_path),
        "tokenizer_class": type(tok).__name__,
        "tokenizer_name_or_path": str(getattr(tok, "name_or_path", "")),
        "ao2_verify_tokenizer_and_eos": ao2_tok_check,
        "prefix_ids_sha256_match_count_train992_full": prefix_match_992_full,
        "prefix_ids_sha256_match_count_train992_empty": prefix_match_992_empty,
        "standalone_boxed_and_ao2_contract_match_count_train992": ao2_box_match_992,
        "fast_adapter_vs_real_load_tokenizer_exact_match_count_train992": fast_adapter_match_992,
        "exact_offsets_required_no_prefix_estimation": True,
    }

    end_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    try:
        git_commit = subprocess.check_output(["git", "-C", str(repo_root), "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        git_commit = None

    manifest = {
        "git_commit": git_commit,
        "script_sha256": sha256_file(Path(__file__)),
        "answer_only_v2_preserved_sha256": sha256_file(v2_path),
        "g2v3_m3_full_train_sha256": sha256_file(g2v3_train_path),
        "policy_name": TARGET_POLICY_NAME,
        "fmt_instr": FMT_INSTR,
        "fmt_instr_sha256": sha256_text(FMT_INSTR),
        "eos_token_id": int(tok.eos_token_id),
        "max_train_target_tokens_incl_eos": DEFAULT_MAX_TRAIN_TARGET_TOKENS,
        "tokenizer_verification": tok_check,
        "real_load_tokenizer_cross_check": real_load_tokenizer_cross_check,
        "data_split_sha256": {
            "train_993": sha256_file(train_order_path),
            "data_jsonl": sha256_file(data_jsonl),
        },
        "dev_600_used_for_threshold_or_selection": False,
        "train_993_solution_length_audit": train_distribution,
        "splits": splits_summary,
        "start_time": start_time,
        "end_time": end_time,
    }
    out_path = pkg_dir / "solution_v1_manifest.json"
    out_items_path = pkg_dir / "train993_solution_v1_item_provenance.json"
    if out_path.exists() or out_items_path.exists():
        raise FileExistsError(f"Refusing to overwrite {out_path} or {out_items_path}")
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    out_items_path.write_text(
        json.dumps(per_item_provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        f"[SOLUTION-V1-OK] manifest={out_path.name} train_elig={len(eligible_878_ids)} "
        f"excluded_over_448={len(exceeding_448_ids)} max_seq={splits_summary['train_993_full']['sequence_tokens_max']} "
        f"real_tok={type(tok).__name__} mask_checks=OK"
    )


if __name__ == "__main__":
    main()
