#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A2 — Step 3 / Step 3S Common Reader `R` Gate Training, `P_const` Control, G0, and Evaluation (`step3_rgate.py`).

Implements CC decisions D1~D7 (`EXE-261030-51-STEP3-to-Antigravity.md`), CC Addendum 1 (`ADDENDUM-EXE-261030-51-GPU-20261030.md`),
Codex contract reviews (`20261029-EXE50-REV1-AUDIT` & `20261030-EXE51-CONTRACT-REVIEW`),
CC Phase A Audit (`AUDIT-CC-EXE51A-20261030.md`), CC Phase A2 Audit (`AUDIT-CC-EXE51A2-20261030.md` items #1~#5 & 참고),
and CC Step 3S Preregistration Revision 1 (`DECISION-CC-STEP3S-DRAFT-REV1-20261031.md`):

  - Step 3S Target Policy & Paired Subset Support (`DECISION-CC-STEP3S-DRAFT-REV1-20261031.md` §1~§5):
      * `--target_policy {answer_only_v2_eos, solution_v1_eos}` (default `answer_only_v2_eos`).
      * `--train_subset_policy {step3s_shared_878}`: only `step3s_shared_878` is permitted (`solution_v1_eligible` alias
        deleted per `REGISTRATION-CC-STEP3S-FINAL-20261031.md` §2.2); both paired arms (`answer_only_v2_eos`
        and `solution_v1_eos`) train on the exact same 878-item subset `S` while sharing the exact same `train992` `center`,
        `P_const` initialization, reader initialization, per-step `(id, E/Z, drop_problem)` schedule, and optimizer.
      * `--rows step3s_auto`: evaluates `row2..row6` + `row7_R_none` on Seed 2047, and `row2..row6` on Seeds 2049/2050
        (recording `row7_R_none` as `"unmeasured"` on Seeds 2049/2050 and `row7b_R_raw_zero` as `"omitted"`).
      * `--reuse_pure_gen_jsonl` / `--reuse_pure_nll_jsonl`: binds existing Step 3 `row1_pure` artifacts on Seed 2047
        with strict SHA256 and `prompt_ids_sha256` verification.
      * In `eval_rows`, `solution_v1_eos` records both its self-target NLL (`solution_plus_eos`,
        `final_boxed_in_solution_only`, `solution_only`, `eos_only`) and the shared comparison `answer_only_v2` NLL
        (`box_plus_eos`, `box_only`, `ao2_eos_only`, `answer_only_v2_ref`).
"""
from __future__ import annotations
import argparse
import datetime
import gc
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import sys
import time

import torch
import torch.nn as nn
import torch.nn.functional as F

EXPECTED_G2V9_XATTN_SHA = "ef3fbd5ed5d227c5b765fc01b95bcd920d4433b005e32e3057dcb479f2d1457d"
EXPECTED_TRAIN_ORDER_SHA = "3088a153f1d7ffabf77423a9354cd97795b9dae2daa7f429255bacfd4293784c"
EXPECTED_DEV_ORDER_SHA = "6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c"
EXPECTED_DATA_JSONL_SHA = "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df"
EXPECTED_ENC31_SHA = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d"
EXPECTED_ZSTAR31_SHA = "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d"
EXPECTED_X5O47_SHA = "afbb5fdcfc12a49e0f0df6fd875a755ef27e50e316c32a0965277ed284760e60"
EXPECTED_ORACLE_LATENTS_SHA = "568f84e615c9f97b164dcb016767e96927dc6b55452499cf1749d52baffc1429"
EXPECTED_SNAPSHOT_CONFIG_SHA = "f27a045f32c39fb9cd930204920de6b0962810cf09929a8810901ffaec780f20"
EXPECTED_GEMMA_PARAMS_SHA256 = "afe9631d2e3b986e2757ea7b952fb1e54db4f5fe850373de1f36c92cb80cfa72"
EXPECTED_TOKENIZER_JSON_SHA256 = "12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6"
EXPECTED_TOKENIZER_CONFIG_SHA256 = "6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060"
EXPECTED_PRIOR_PURE_EVAL_MANIFEST_SHA256 = "0fbd3f6699e99b56fef18ca96db11a0bcd20f4d0bb44df7ed826d47a2f430c9b"
EXPECTED_PRIOR_PURE_TRAIN_MANIFEST_SHA256 = "cd932fb9b7f42d83a887b386e915531ffae8580b7a1ec9eea63dcec03cd8df4c"
EXPECTED_PRIOR_RUNNER_SCRIPT_SHA256 = "41b1a75bb8de8ea131ed04acf4a62ee40b7bb58ef62412d8a7f8c8b23ec91615"
EXPECTED_ANSWER_ONLY_V2_SHA256 = "90f21335d1b7e158ade1ce001961ce94ef2c7d36d40b921be960a6a414ae7458"
EXPECTED_PURE_SEED2047_GEN_SHA256 = "ccaeb0399652067c3b076c0387ea5c7924904c2ea9f20f4376fcc2c7c9b8284b"
EXPECTED_PURE_SEED2047_NLL_SHA256 = "514f44cffbf408812939507240a7cd5f39fe449c80297d6179ca7823f3117b97"
EXPECTED_DEV_AO2_TARGET_CONTRACT_SHA256 = "a9a6f78635a9ae0f4214646cc4b74f1457c7338b6306c8b2d6c611d81a8264c3"
EXPECTED_DEV_PROMPT_IDS_CONTRACT_SHA256 = "02e0136727ea7a560aa7cee5c1012f33c4c22d491bf012d9dfec62528acce6d8"
EXPECTED_PURE_SEED2047_REUSE_BINDING_SHA256 = "dfd62f91a0c8e4fb22c9cbd6123de2e0bfd60294d68cf4091e2c64c1b9ad145b"
EXPECTED_STEP3S_ELIGIBLE_IDS_SHA256 = "cc1e35fb577a081db3384238cc6b837f7816b03d50e945be963049682cc8f72d"
EXPECTED_STEP3S_EXCLUDED_LENGTH_SHA256 = "0ae91b246828d5429f5f7a62756cd6f33a9e80498d030d36adf08baea5be0248"
EXPECTED_STEP3S_SKIPPED_ALL_SHA256 = "607627fab24861b47383d094319d96f9209ac541722752db13f8643ba66713ef"
EXPECTED_STEP3S_DECODE_CONTRACT = {"do_sample": False, "max_new_tokens": 512, "eos_stop_ids": [1, 106]}

STEP3_SEEDS = (2047, 2049, 2050)
EXPECTED_EXE54R_ARMB_CKPT_SHAS = {
    2047: (
        "19c1d36e74854c8f0321c5d5cbd545b10eda5d2e0467d7675dd7a64d595c4515",
        "1f6826a2acde3ec9c137e6b5108ea80bb699b1d6a95a877185f9391d8a61cdc3",
    ),
    2049: (
        "e2fb7eaf09d3493e82fe6f255fcf2bd30a3e4b63750ad023823b34afdec19de8",
        "5979b8e5b2649a858391ddc0ac2c2ac4333765f158491fb05e2e2325ce47ed90",
    ),
    2050: (
        "dfda77f14f8bc9ef30c73358484b9730ce69b89cc128af46f46fcb95fd0f1964",
        "2cdf697f00efe007967de4e6a65943866afae12263d9d205c68532d3bd82e763",
    ),
}
EXPECTED_EXE54R_F_IDS_SHA256 = "5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21"
EXPECTED_EXE54R_F_ORDER_JSON_SHA256 = "96246770f0aad1f608fc337dccd228c9d340e78e129a0047e23410e85759a898"
EXPECTED_EXE54R_F_DONOR_MAP_SHA256 = "be3f03b157e704e80f3e13052a3c4dd480b4ae184c85583d5a62c6dd9834653d"
EXPECTED_EXE54R_F_PROMPT_IDS_CONTRACT_SHA256 = "315cc1264584ba4ff2f2fd8d37f0c9d2ffc2f156834e5eee3a54263587dd062b"
EXPECTED_EXE54R_F_ORDERED_PREFIX_LIST_SHA256 = "9233a76830bb9a5da19785dae0f46dae8990f34b044276e2e168b57feb2e7632"


def extract_raw_q_keys_and_synthetic_flag(raw_pt_obj: dict) -> tuple[list[int], bool]:
    container = raw_pt_obj["latents"] if isinstance(raw_pt_obj, dict) and isinstance(raw_pt_obj.get("latents"), dict) else raw_pt_obj
    if not isinstance(container, dict):
        raise ValueError("Latent .pt root/latents must be a dict")
    q_ids: list[int] = []
    has_synthetic_flag = bool(raw_pt_obj.get("synthetic_cpu_order_check_only"))
    for k, v in container.items():
        ks = str(k)
        if ks.startswith("q") and ks[1:].isdigit():
            q_ids.append(int(ks[1:]))
        elif ks.isdigit():
            q_ids.append(int(ks))
        if isinstance(v, dict) and v.get("synthetic_cpu_order_check_only"):
            has_synthetic_flag = True
    return q_ids, has_synthetic_flag


def verify_custom_eval_inputs_pre_load(
    *,
    is_custom_eval_ids: bool,
    cpu_smoke_test: bool,
    is_cpu_order_check_only: bool,
    dev_order: list[int],
    dev_order_sha: str,
    donors: dict[int, int],
    donor_map_sha256: str,
    prompt_mode: str,
    prompt_ids_contract_sha256: str,
    ordered_prefix_list_sha256: str,
    expected_eval_ids_sha256: str,
    needs_e_latents: bool,
    enc31_sha: str | None,
    expected_enc_latents_sha256: str,
    e_raw_q_ids: list[int] | None,
    e_has_synthetic_flag: bool,
    e_dev_dict: dict[int, torch.Tensor] | None,
    needs_z_latents: bool,
    zstar31_sha: str | None,
    expected_zstar_latents_sha256: str,
    z_raw_q_ids: list[int] | None,
    z_has_synthetic_flag: bool,
    z_dev_dict: dict[int, torch.Tensor] | None,
    z_src_dev_dict: dict[int, torch.Tensor] | None = None,
) -> dict | None:
    """Pre-model-load guard for custom evaluation sets (e.g., EXE-54R F_ids.json, Codex 79298a3 §3.4).
    Rejects unapproved eval_ids_json SHA/order, unpinned or mismatched E/Z latent SHAs,
    synthetic/mock/zero latent files on real evaluation runs, and key/order mismatches."""
    if not is_custom_eval_ids or cpu_smoke_test:
        return None

    raw_exp_ids_sha = (expected_eval_ids_sha256 or "").strip()
    if raw_exp_ids_sha and raw_exp_ids_sha != EXPECTED_EXE54R_F_IDS_SHA256:
        raise ValueError(
            f"EXE-54R registered F mode forbids overriding expected_eval_ids_sha256 with non-F SHA256: "
            f"got {raw_exp_ids_sha} != {EXPECTED_EXE54R_F_IDS_SHA256}"
        )
    exp_ids_sha = EXPECTED_EXE54R_F_IDS_SHA256
    if dev_order_sha != EXPECTED_EXE54R_F_IDS_SHA256:
        raise ValueError(f"Custom eval_ids_json SHA256 mismatch against fixed F: got {dev_order_sha} != expected {EXPECTED_EXE54R_F_IDS_SHA256}")
    if len(dev_order) != 1200 or len(set(dev_order)) != 1200:
        raise ValueError(f"EXE-54R F eval_order must contain 1200 unique item IDs, got len={len(dev_order)} unique={len(set(dev_order))}")

    eval_order_json_sha = sha256_bytes(json.dumps(dev_order, separators=(",", ":")).encode("utf-8"))
    if eval_order_json_sha != EXPECTED_EXE54R_F_ORDER_JSON_SHA256:
        raise ValueError(f"F_ids eval_order_json_sha256 mismatch: {eval_order_json_sha} != {EXPECTED_EXE54R_F_ORDER_JSON_SHA256}")

    self_matches = sum(1 for q in dev_order if donors.get(q) == q)
    if self_matches != 0 or set(donors.keys()) != set(dev_order) or set(donors.values()) != set(dev_order):
        raise ValueError(f"Invalid shift-1 donor bijection on custom eval_order: self_matches={self_matches}")
    if donor_map_sha256 != EXPECTED_EXE54R_F_DONOR_MAP_SHA256:
        raise ValueError(f"F_ids donor_map_sha256 mismatch: {donor_map_sha256} != {EXPECTED_EXE54R_F_DONOR_MAP_SHA256}")
    if prompt_mode != "full":
        raise ValueError(f"EXE-54R registered F evaluation requires prompt_mode='full', got {prompt_mode!r}")
    if prompt_ids_contract_sha256 != EXPECTED_EXE54R_F_PROMPT_IDS_CONTRACT_SHA256:
        raise ValueError(
            f"F_ids prompt_ids_contract_sha256 mismatch: {prompt_ids_contract_sha256} != {EXPECTED_EXE54R_F_PROMPT_IDS_CONTRACT_SHA256}"
        )
    if ordered_prefix_list_sha256 != EXPECTED_EXE54R_F_ORDERED_PREFIX_LIST_SHA256:
        raise ValueError(
            f"F_ids ordered_prefix_list_sha256 mismatch: {ordered_prefix_list_sha256} != {EXPECTED_EXE54R_F_ORDERED_PREFIX_LIST_SHA256}"
        )

    require_e_check = bool(needs_e_latents or (needs_z_latents and not is_cpu_order_check_only))
    if require_e_check:
        if e_dev_dict is None or e_raw_q_ids is None:
            raise ValueError("E latents (encF.pt) required by selected E/Z rows on custom F but not loaded")
        if set(e_raw_q_ids) != set(dev_order) or list(e_dev_dict.keys()) != dev_order:
            raise ValueError("E latent keys do not match custom eval_order")
        if not is_cpu_order_check_only:
            if e_has_synthetic_flag:
                raise ValueError("Refusing to run real evaluation with synthetic/mock E latent file")
            exp_e_sha = (expected_enc_latents_sha256 or "").strip()
            if not exp_e_sha:
                raise ValueError("--expected_enc_latents_sha256 is required for real custom evaluation using E/Z latents")
            if enc31_sha != exp_e_sha:
                raise ValueError(f"Custom enc_latents SHA256 mismatch: got {enc31_sha} != expected {exp_e_sha}")
            for q, t in e_dev_dict.items():
                if tuple(t.shape) != (64, 2560) or not bool(torch.isfinite(t).all().item()) or int(torch.count_nonzero(t).item()) == 0:
                    raise ValueError(f"Invalid, non-finite, or all-zero E latent tensor on item {q}")

    z_src_matches_enc_all = False
    if needs_z_latents:
        if z_dev_dict is None or z_raw_q_ids is None:
            raise ValueError("Z latents required by selected rows but not loaded")
        if set(z_raw_q_ids) != set(dev_order) or list(z_dev_dict.keys()) != dev_order:
            raise ValueError("Z latent keys do not match custom eval_order")
        if not is_cpu_order_check_only:
            if z_has_synthetic_flag:
                raise ValueError("Refusing to run real evaluation with synthetic/mock Z latent file (synthetic_cpu_order_check_only)")
            exp_z_sha = (expected_zstar_latents_sha256 or "").strip()
            if not exp_z_sha:
                raise ValueError("--expected_zstar_latents_sha256 is required for real custom evaluation using Z latents")
            if zstar31_sha != exp_z_sha:
                raise ValueError(f"Custom zstar_latents SHA256 mismatch: got {zstar31_sha} != expected {exp_z_sha}")
            for q, t in z_dev_dict.items():
                if tuple(t.shape) != (64, 2560) or not bool(torch.isfinite(t).all().item()) or int(torch.count_nonzero(t).item()) == 0:
                    raise ValueError(f"Invalid, non-finite, or all-zero Z latent tensor on item {q}")
            if z_src_dev_dict is None or set(z_src_dev_dict.keys()) != set(dev_order):
                raise ValueError("zstar_latents missing per-item z_src tensors for custom eval_order verification")
            assert e_dev_dict is not None
            for q in dev_order:
                if not torch.equal(z_src_dev_dict[q], e_dev_dict[q]):
                    raise ValueError(f"zstar_latents z_src tensor does not match enc_latents z_src on item {q}")
            z_src_matches_enc_all = True

    return {
        "verified": True,
        "is_cpu_order_check_only": is_cpu_order_check_only,
        "eval_ids_sha256": dev_order_sha,
        "expected_eval_ids_sha256": exp_ids_sha,
        "eval_order_json_sha256": eval_order_json_sha,
        "donor_map_sha256": donor_map_sha256,
        "donor_self_matches": self_matches,
        "prompt_ids_contract_sha256": prompt_ids_contract_sha256,
        "ordered_prefix_list_sha256": ordered_prefix_list_sha256,
        "enc_latents_sha256": enc31_sha,
        "zstar_latents_sha256": zstar31_sha,
        "zstar_z_src_matches_enc_latents_all_1200": z_src_matches_enc_all,
    }


def verify_custom_eval_generation_outputs_post_gen(
    *,
    do_gen: bool,
    selected_rows: list[tuple[str, bool, str]],
    row_outputs_summary: dict[str, dict],
    seed: int,
    target_policy: str,
    prompt_mode: str,
    dev_order: list[int],
    donors: dict[int, int],
    prepared: dict[int, dict],
) -> dict | None:
    """Post-generation contract verification for generation runs even when NLL binding is absent (Codex 79298a3 §3.4)."""
    if not do_gen:
        return None
    expected_prefix_shas = [str(prepared[q]["prefix_ids_sha256"]) for q in dev_order]
    verified_rows: dict[str, dict] = {}
    for row_name, attach_bridge, latent_mode in selected_rows:
        if row_name not in row_outputs_summary:
            raise ValueError(f"Missing row output summary for {row_name}")
        row_summary = row_outputs_summary[row_name]
        gen_p_str = row_summary.get("gen_path")
        if not gen_p_str or not Path(gen_p_str).exists():
            raise FileNotFoundError(f"Missing generated JSONL for {row_name}: {gen_p_str}")
        gen_path_obj = Path(gen_p_str)
        actual_gen_sha256 = sha256_bytes(gen_path_obj.read_bytes())
        summary_gen_sha256 = str(row_summary.get("gen_sha256") or "")
        if not summary_gen_sha256 or actual_gen_sha256 != summary_gen_sha256:
            raise ValueError(
                f"Row {row_name} generated JSONL SHA256 mismatch against row_outputs_summary: "
                f"disk {actual_gen_sha256} != summary {summary_gen_sha256}"
            )
        if "eval_phase" in row_summary and str(row_summary["eval_phase"]) != "generation_only":
            raise ValueError(f"Row {row_name} summary eval_phase must be 'generation_only', got {row_summary.get('eval_phase')!r}")
        recs = [json.loads(line) for line in gen_path_obj.read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(recs) != len(dev_order):
            raise ValueError(f"Row {row_name} item count mismatch: {len(recs)} != {len(dev_order)}")
        rec_ids = [int(r["id"]) for r in recs]
        if rec_ids != dev_order:
            raise ValueError(f"Row {row_name} item order mismatch against dev_order")
        rec_prefix_shas = [str(r["prompt_ids_sha256"]) for r in recs]
        if rec_prefix_shas != expected_prefix_shas:
            raise ValueError(f"Row {row_name} prompt_ids_sha256 list mismatch against prepared contract")
        for q, r in zip(dev_order, recs):
            if int(r["seed"]) != int(seed) or str(r["row"]) != row_name:
                raise ValueError(f"Row {row_name} seed/row metadata mismatch on item {q}")
            if str(r["target_policy"]) != target_policy or str(r["prompt_mode"]) != prompt_mode:
                raise ValueError(f"Row {row_name} policy/prompt_mode metadata mismatch on item {q}")
            if str(r.get("eval_phase")) != "generation_only":
                raise ValueError(f"Row {row_name} record eval_phase must be 'generation_only' on item {q}, got {r.get('eval_phase')!r}")
            expected_first_ans_pos = int(prepared[q]["first_answer_token_pos"])
            rec_pref_len = int(r.get("prefix_tokens_len", -1))
            rec_full_pref_len = int(r.get("full_prefix_tokens_len", -1))
            rec_rem_len = int(r.get("removed_problem_tokens_len", -1))
            rec_phys_rem = r.get("problem_tokens_physically_removed")
            if prompt_mode == "full":
                if rec_pref_len != expected_first_ans_pos or rec_full_pref_len != expected_first_ans_pos:
                    raise ValueError(
                        f"Row {row_name} prefix_tokens_len/full_prefix_tokens_len mismatch on item {q}: "
                        f"({rec_pref_len}, {rec_full_pref_len}) != {expected_first_ans_pos}"
                    )
                if rec_rem_len != 0 or rec_phys_rem is not False:
                    raise ValueError(
                        f"Row {row_name} full-mode problem removal metadata mismatch on item {q}: "
                        f"removed_problem_tokens_len={rec_rem_len}, problem_tokens_physically_removed={rec_phys_rem!r}"
                    )
            else:
                if (
                    rec_pref_len != expected_first_ans_pos
                    or rec_rem_len <= 0
                    or (rec_pref_len + rec_rem_len) != rec_full_pref_len
                    or rec_phys_rem is not True
                ):
                    raise ValueError(
                        f"Row {row_name} empty-mode problem removal metadata mismatch on item {q}: "
                        f"pref={rec_pref_len}, full={rec_full_pref_len}, rem={rec_rem_len}, phys={rec_phys_rem!r}"
                    )
            lid = r["latent_id"]
            if not attach_bridge or latent_mode == "none":
                if lid is not None:
                    raise ValueError(f"Expected latent_id=None on {row_name} item {q}, got {lid!r}")
            elif latent_mode in ("raw_zero", "P_const"):
                if lid != latent_mode:
                    raise ValueError(f"Expected latent_id={latent_mode!r} on {row_name} item {q}, got {lid!r}")
            elif latent_mode in ("E_matched", "Z_matched"):
                if int(lid) != q:
                    raise ValueError(f"Expected matched latent_id={q} on {row_name} item {q}, got {lid!r}")
            elif latent_mode in ("E_shuffled", "Z_shuffled"):
                dq = donors[q]
                if int(lid) != dq or int(lid) == q:
                    raise ValueError(f"Expected shuffled donor latent_id={dq} (!= {q}) on {row_name} item {q}, got {lid!r}")
        verified_rows[row_name] = {
            "n_items": len(recs),
            "gen_sha256": actual_gen_sha256,
            "summary_gen_sha256_matched": True,
            "eval_phase_verified": "generation_only",
            "prefix_length_and_removal_verified": True,
            "order_and_donor_and_prefix_matched": True,
        }
    return {
        "verified": True,
        "n_rows_verified": len(verified_rows),
        "n_items_per_row": len(dev_order),
        "rows": verified_rows,
    }
STEP3_LAYERS = [10, 20, 30, 40]
EOS_STOP_IDS = {1, 106}
TARGET_POLICIES = ("answer_only_v2_eos", "solution_v1_eos")
TRAIN_SUBSET_POLICIES = ("step3s_shared_878",)
ALL_ROW_SPECS = [
    ("row1_pure", False, None),
    ("row2_R_E_matched", True, "E_matched"),
    ("row3_R_E_shuffled", True, "E_shuffled"),
    ("row4_R_Z_matched", True, "Z_matched"),
    ("row5_R_Z_shuffled", True, "Z_shuffled"),
    ("row6_R_P_const", True, "P_const"),
    ("row7_R_none", True, "none"),
    ("row7b_R_raw_zero", True, "raw_zero"),
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def is_64_hex(s: object) -> bool:
    if not isinstance(s, str) or len(s) != 64:
        return False
    return all(c in "0123456789abcdef" for c in s.lower())


def validate_pure_seed2047_reuse_binding(
    binding_record: dict,
    prior_eval_manifest: dict | None = None,
    actual_prior_eval_manifest_sha256: str | None = None,
    verified_ao2_items_count: int | None = None,
    expected_dev_count: int = 600,
    current_lm_head_tied: bool | None = None,
    current_lm_head_params_sha256: str | None = None,
    current_decode_contract: dict | None = None,
    require_runtime_verified: bool = False,
) -> dict:
    """Strictly verify Pure Seed 2047 reuse binding (`REGISTRATION-CC-STEP3S-FINAL-20261031.md` §2.1).

    Never defaults missing fields (`lm_head_tied`, `decode_contract`, `prior_runner_script_sha256`) to True,
    pins `prior_eval_manifest_sha256` and `prior_runner_script_sha256` to registered constants,
    directly compares current runtime `lm_head_tied`, `lm_head_params_sha256`, and `decode_contract`
    against registered binding values, and requires `answer_only_v2_token_contract_verified_items == 600`.
    """
    if not isinstance(binding_record, dict):
        raise ValueError("Pure reuse binding record must be a dict")
    if int(binding_record.get("seed", -1)) != 2047:
        raise ValueError(f"Pure reuse binding seed must be 2047, got {binding_record.get('seed')!r}")
    if binding_record.get("prompt_mode") != "full":
        raise ValueError(f"Pure reuse binding prompt_mode must be 'full', got {binding_record.get('prompt_mode')!r}")

    prior_em_sha = binding_record.get("prior_eval_manifest_sha256")
    if not is_64_hex(prior_em_sha) or prior_em_sha != EXPECTED_PRIOR_PURE_EVAL_MANIFEST_SHA256:
        raise ValueError(
            f"Pure reuse binding prior_eval_manifest_sha256 mismatch: {prior_em_sha!r} != {EXPECTED_PRIOR_PURE_EVAL_MANIFEST_SHA256}"
        )
    if actual_prior_eval_manifest_sha256 is not None and actual_prior_eval_manifest_sha256 != EXPECTED_PRIOR_PURE_EVAL_MANIFEST_SHA256:
        raise ValueError(
            f"Actual prior eval_manifest SHA256 mismatch: {actual_prior_eval_manifest_sha256!r} != {EXPECTED_PRIOR_PURE_EVAL_MANIFEST_SHA256}"
        )
    prior_tm_sha = binding_record.get("prior_train_manifest_sha256")
    if not is_64_hex(prior_tm_sha) or prior_tm_sha != EXPECTED_PRIOR_PURE_TRAIN_MANIFEST_SHA256:
        raise ValueError(
            f"Pure reuse binding prior_train_manifest_sha256 mismatch: {prior_tm_sha!r} != {EXPECTED_PRIOR_PURE_TRAIN_MANIFEST_SHA256}"
        )

    runner_sha = binding_record.get("prior_runner_script_sha256")
    if not is_64_hex(runner_sha) or runner_sha != EXPECTED_PRIOR_RUNNER_SCRIPT_SHA256:
        raise ValueError(
            f"Pure reuse binding prior_runner_script_sha256 mismatch: {runner_sha!r} != {EXPECTED_PRIOR_RUNNER_SCRIPT_SHA256}"
        )
    if prior_eval_manifest is not None:
        if not isinstance(prior_eval_manifest, dict):
            raise ValueError("prior_eval_manifest must be a dict")
        prov_runner_sha = prior_eval_manifest.get("provenance", {}).get("cts_file_script_sha256") or prior_eval_manifest.get("script_sha256")
        if prov_runner_sha != EXPECTED_PRIOR_RUNNER_SCRIPT_SHA256:
            raise ValueError(
                f"prior_eval_manifest runner script SHA mismatch: {prov_runner_sha!r} != {EXPECTED_PRIOR_RUNNER_SCRIPT_SHA256}"
            )
    if binding_record.get("prior_answer_only_v2_sha256") != EXPECTED_ANSWER_ONLY_V2_SHA256:
        raise ValueError("Pure reuse binding prior_answer_only_v2_sha256 mismatch")

    if "lm_head_tied" not in binding_record or not isinstance(binding_record["lm_head_tied"], bool):
        raise ValueError("Pure reuse binding missing explicit boolean lm_head_tied")
    if "lm_head_params_sha256" not in binding_record:
        raise ValueError("Pure reuse binding missing explicit lm_head_params_sha256 key")
    if binding_record["lm_head_tied"] is not True or binding_record["lm_head_params_sha256"] is not None:
        raise ValueError(
            f"Gemma-4-E4B pure reuse binding requires lm_head_tied=True and lm_head_params_sha256=None, "
            f"got ({binding_record['lm_head_tied']!r}, {binding_record['lm_head_params_sha256']!r})"
        )
    if "lm_head_tied_verified" not in binding_record or not isinstance(binding_record["lm_head_tied_verified"], bool):
        raise ValueError("Pure reuse binding missing explicit boolean lm_head_tied_verified")
    if binding_record["lm_head_tied_verified"] is not True or binding_record["lm_head_tied_verified"] != binding_record["lm_head_tied"]:
        raise ValueError(
            f"Pure reuse binding current lm_head_tied_verified mismatch against registered binding: "
            f"{binding_record['lm_head_tied_verified']!r} != {binding_record['lm_head_tied']!r}"
        )
    if require_runtime_verified and "lm_head_params_sha256_verified" not in binding_record:
        raise ValueError("Pure reuse binding missing runtime lm_head_params_sha256_verified")
    if "lm_head_params_sha256_verified" in binding_record and (
        binding_record["lm_head_params_sha256_verified"] != binding_record["lm_head_params_sha256"]
    ):
        raise ValueError(
            f"Pure reuse binding current lm_head_params_sha256_verified mismatch against registered binding: "
            f"{binding_record['lm_head_params_sha256_verified']!r} != {binding_record['lm_head_params_sha256']!r}"
        )
    if current_lm_head_tied is not None:
        if not isinstance(current_lm_head_tied, bool) or current_lm_head_tied != binding_record["lm_head_tied"]:
            raise ValueError(
                f"Current runtime lm_head_tied mismatch against registered pure reuse binding: "
                f"{current_lm_head_tied!r} != {binding_record['lm_head_tied']!r}"
            )
    if current_lm_head_params_sha256 != binding_record["lm_head_params_sha256"]:
        raise ValueError(
            f"Current runtime lm_head_params_sha256 mismatch against registered pure reuse binding: "
            f"{current_lm_head_params_sha256!r} != {binding_record['lm_head_params_sha256']!r}"
        )
    if binding_record.get("gemma_params_sha256") != EXPECTED_GEMMA_PARAMS_SHA256 or (
        binding_record.get("gemma_params_sha256_verified") != EXPECTED_GEMMA_PARAMS_SHA256
    ):
        raise ValueError("Pure reuse binding gemma_params_sha256 mismatch")
    tie_ev = binding_record.get("lm_head_tie_evidence")
    if not isinstance(tie_ev, dict):
        raise ValueError("Pure reuse binding missing lm_head_tie_evidence dict")
    if (
        tie_ev.get("measured_in_train_manifest_seed2047") is not True
        or tie_ev.get("measured_in_prior_eval_manifest_directly") is not False
        or tie_ev.get("train_manifest_seed2047_sha256") != EXPECTED_PRIOR_PURE_TRAIN_MANIFEST_SHA256
        or tie_ev.get("train_manifest_lm_head_tied_value") is not True
        or tie_ev.get("tie_word_embeddings_in_config_json") is not True
        or tie_ev.get("config_json_sha256") != EXPECTED_SNAPSHOT_CONFIG_SHA
    ):
        raise ValueError(f"Pure reuse binding lm_head_tie_evidence invalid: {tie_ev!r}")

    if "decode_contract" not in binding_record or not isinstance(binding_record["decode_contract"], dict):
        raise ValueError("Pure reuse binding missing explicit decode_contract dict")
    if binding_record["decode_contract"] != EXPECTED_STEP3S_DECODE_CONTRACT:
        raise ValueError(
            f"Pure reuse binding decode_contract mismatch: {binding_record['decode_contract']!r} != {EXPECTED_STEP3S_DECODE_CONTRACT}"
        )
    if require_runtime_verified and "decode_contract_verified" not in binding_record:
        raise ValueError("Pure reuse binding missing runtime decode_contract_verified")
    if "decode_contract_verified" in binding_record:
        if (
            not isinstance(binding_record["decode_contract_verified"], dict)
            or binding_record["decode_contract_verified"] != binding_record["decode_contract"]
        ):
            raise ValueError(
                f"Pure reuse binding current decode_contract_verified mismatch against registered binding: "
                f"{binding_record.get('decode_contract_verified')!r} != {binding_record['decode_contract']!r}"
            )
    if current_decode_contract is not None:
        if not isinstance(current_decode_contract, dict) or current_decode_contract != binding_record["decode_contract"]:
            raise ValueError(
                f"Current runtime decode_contract mismatch against registered pure reuse binding: "
                f"{current_decode_contract!r} != {binding_record['decode_contract']!r}"
            )
    dc_ev = binding_record.get("decode_contract_source_evidence")
    if not isinstance(dc_ev, dict) or dc_ev.get("runner_script_sha256") != EXPECTED_PRIOR_RUNNER_SCRIPT_SHA256:
        raise ValueError("Pure reuse binding missing valid decode_contract_source_evidence")

    if (
        binding_record.get("expected_pure_gen_sha256") != EXPECTED_PURE_SEED2047_GEN_SHA256
        or binding_record.get("actual_pure_gen_sha256") != EXPECTED_PURE_SEED2047_GEN_SHA256
        or binding_record.get("expected_pure_nll_sha256") != EXPECTED_PURE_SEED2047_NLL_SHA256
        or binding_record.get("actual_pure_nll_sha256") != EXPECTED_PURE_SEED2047_NLL_SHA256
    ):
        raise ValueError("Pure reuse binding gen/nll SHA256 mismatch against registered seed2047 row1_pure")

    tok_v = binding_record.get("tokenizer_verification")
    if (
        not isinstance(tok_v, dict)
        or tok_v.get("tokenizer_json_sha256") != EXPECTED_TOKENIZER_JSON_SHA256
        or tok_v.get("tokenizer_config_sha256") != EXPECTED_TOKENIZER_CONFIG_SHA256
        or tok_v.get("config_json_sha256") != EXPECTED_SNAPSHOT_CONFIG_SHA
        or int(tok_v.get("eos_token_id", -1)) != 1
        or binding_record.get("tokenizer_json_sha256_verified") != EXPECTED_TOKENIZER_JSON_SHA256
    ):
        raise ValueError("Pure reuse binding tokenizer_verification mismatch")

    ao2_cnt = (
        verified_ao2_items_count
        if verified_ao2_items_count is not None
        else binding_record.get("answer_only_v2_token_contract_verified_items")
    )
    if (
        not isinstance(ao2_cnt, int)
        or isinstance(ao2_cnt, bool)
        or ao2_cnt != int(expected_dev_count)
        or binding_record.get("answer_only_v2_token_contract_verified_items") != int(expected_dev_count)
    ):
        raise ValueError(
            f"Pure reuse binding answer_only_v2_token_contract_verified_items must be {expected_dev_count}, got {ao2_cnt!r}"
        )
    if binding_record.get("ao2_target_contract_sha256") != EXPECTED_DEV_AO2_TARGET_CONTRACT_SHA256:
        raise ValueError("Pure reuse binding ao2_target_contract_sha256 mismatch")
    if binding_record.get("prompt_ids_contract_sha256") != EXPECTED_DEV_PROMPT_IDS_CONTRACT_SHA256:
        raise ValueError("Pure reuse binding prompt_ids_contract_sha256 mismatch")

    return {
        "verified": True,
        "prior_eval_manifest_sha256": prior_em_sha,
        "prior_train_manifest_sha256": prior_tm_sha,
        "prior_runner_script_sha256": runner_sha,
        "expected_pure_gen_sha256": EXPECTED_PURE_SEED2047_GEN_SHA256,
        "expected_pure_nll_sha256": EXPECTED_PURE_SEED2047_NLL_SHA256,
        "answer_only_v2_token_contract_verified_items": int(expected_dev_count),
        "ao2_target_contract_sha256": EXPECTED_DEV_AO2_TARGET_CONTRACT_SHA256,
    }


def tensor_sha256(t: torch.Tensor) -> str:
    """Fast zero-copy raw byte SHA256 on CPU via `.reshape(-1).view(torch.uint8).numpy()` (`M4` & A3 참고)."""
    arr = t.detach().cpu().contiguous()
    h = hashlib.sha256()
    h.update(memoryview(arr.reshape(-1).view(torch.uint8).numpy()))
    return h.hexdigest()


def module_params_sha256_legacy_full_copy(mod: nn.Module) -> str:
    """Legacy full-tensor CPU copy SHA256 (retained for CPU small equivalence verification per 13f4193)."""
    h = hashlib.sha256()
    for name, p in sorted(mod.named_parameters()):
        h.update(f"param:{name}:{p.dtype}:{tuple(p.shape)}:".encode("utf-8"))
        arr = p.detach().cpu().contiguous()
        h.update(memoryview(arr.reshape(-1).view(torch.uint8).numpy()))
    for name, b in sorted(mod.named_buffers()):
        h.update(f"buf:{name}:{b.dtype}:{tuple(b.shape)}:".encode("utf-8"))
        arr = b.detach().cpu().contiguous()
        h.update(memoryview(arr.reshape(-1).view(torch.uint8).numpy()))
    return h.hexdigest()


def _update_hash_tensor_chunked(h: Any, t: torch.Tensor, chunk_elems: int = 16_777_216) -> None:
    """Stream tensor raw bytes into `h` in bounded CPU chunks without full-tensor GPU copy when contiguous."""
    det = t.detach()
    if det.is_contiguous():
        flat = det.reshape(-1)
        total = int(flat.numel())
        for start in range(0, total, chunk_elems):
            cpu_chunk = flat[start : min(start + chunk_elems, total)].cpu().contiguous()
            h.update(memoryview(cpu_chunk.view(torch.uint8).numpy()))
            del cpu_chunk
    else:
        cpu_flat = det.cpu().contiguous().reshape(-1)
        total = int(cpu_flat.numel())
        for start in range(0, total, chunk_elems):
            cpu_chunk = cpu_flat[start : min(start + chunk_elems, total)].contiguous()
            h.update(memoryview(cpu_chunk.view(torch.uint8).numpy()))
            del cpu_chunk
        del cpu_flat


def module_params_sha256(mod: nn.Module, chunk_elems: int = 16_777_216) -> str:
    """Bounded-memory raw byte SHA256 across all parameters and buffers (`M4` + `13f4193` §2.4)."""
    h = hashlib.sha256()
    for name, p in sorted(mod.named_parameters()):
        h.update(f"param:{name}:{p.dtype}:{tuple(p.shape)}:".encode("utf-8"))
        _update_hash_tensor_chunked(h, p, chunk_elems=chunk_elems)
    for name, b in sorted(mod.named_buffers()):
        h.update(f"buf:{name}:{b.dtype}:{tuple(b.shape)}:".encode("utf-8"))
        _update_hash_tensor_chunked(h, b, chunk_elems=chunk_elems)
    return h.hexdigest()


def enable_gemma4_gradient_checkpointing(lm: nn.Module) -> dict[str, Any]:
    """Enable mathematical-identity activation checkpointing (`use_reentrant=False`) on frozen Gemma4TextModel (`db936b5` §허용 1).

    Disables `lm.config.use_cache` during training (avoiding unused 24-layer `DynamicCache` allocation) and checkpoints
    all decoder layers except the 2 KV-producer layers (`store_full_length_kv=True`) that populate `shared_kv_states`.
    """
    from torch.utils.checkpoint import checkpoint

    if hasattr(lm, "config") and hasattr(lm.config, "use_cache"):
        lm.config.use_cache = False

    ckpt_indices: list[int] = []
    kv_producer_indices: list[int] = []
    layers = getattr(lm, "layers", [])
    for idx, lyr in enumerate(layers):
        attn = getattr(lyr, "self_attn", None)
        if attn is not None and bool(getattr(attn, "store_full_length_kv", False)):
            kv_producer_indices.append(int(idx))
            continue
        orig_fwd = lyr.__class__.forward

        def _make_ckpt_fwd(mod: nn.Module, fn: Any) -> Any:
            def _fwd(*args: Any, **kwargs: Any) -> Any:
                if not torch.is_grad_enabled():
                    return fn(mod, *args, **kwargs)
                return checkpoint(lambda *a, **kw: fn(mod, *a, **kw), *args, use_reentrant=False, **kwargs)

            return _fwd

        lyr.forward = _make_ckpt_fwd(lyr, orig_fwd)
        ckpt_indices.append(int(idx))

    return {
        "gradient_checkpointing_enabled": True,
        "use_reentrant": False,
        "use_cache_disabled": True,
        "total_layers": len(layers),
        "checkpointed_layers_count": len(ckpt_indices),
        "checkpointed_layer_indices": ckpt_indices,
        "non_checkpointed_kv_producer_layer_indices": kv_producer_indices,
    }


def collect_explicit_runtime_meta(
    extra_modules: Optional[dict[str, Any]] = None,
    grad_ckpt_meta: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Explicit runner provenance, P-core pinning, and sitecustomize ban verification (`13f4193` §2.3 & §2.5, `db936b5`, `1645822`)."""
    import ctypes
    import site

    site_loaded = bool("sitecustomize" in sys.modules)
    user_loaded = bool("usercustomize" in sys.modules)
    if site_loaded or user_loaded:
        raise RuntimeError(f"Forbidden sitecustomize/usercustomize loaded: site={site_loaded}, user={user_loaded}")

    pin_info: dict[str, Any] = {"pinned": False, "affinity_mask": "0xFFFF", "priority_class": "HIGH_PRIORITY_CLASS"}
    if os.name == "nt":
        try:
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = ctypes.c_void_p
            k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            k32.SetPriorityClass.restype = ctypes.c_int
            k32.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
            k32.SetProcessAffinityMask.restype = ctypes.c_int
            handle = k32.GetCurrentProcess()
            res_prio = k32.SetPriorityClass(handle, 0x00000080)
            res_aff = k32.SetProcessAffinityMask(handle, ctypes.c_size_t(0xFFFF))
            pin_info["pinned"] = bool(res_prio and res_aff)
            pin_info["set_priority_rc"] = int(res_prio)
            pin_info["set_affinity_rc"] = int(res_aff)
        except Exception as e:
            pin_info["error"] = str(e)

    flag_names = (
        "debug", "inspect", "interactive", "optimize", "dont_write_bytecode",
        "no_user_site", "no_site", "ignore_environment", "verbose", "bytes_warning",
        "quiet", "hash_randomization", "isolated", "utf8_mode", "safe_path", "int_max_str_digits"
    )
    sys_flags = {k: int(getattr(sys.flags, k)) for k in flag_names if hasattr(sys.flags, k)}
    site_status = {
        "sitecustomize_loaded": site_loaded,
        "usercustomize_loaded": user_loaded,
        "enable_user_site": getattr(site, "ENABLE_USER_SITE", None),
        "user_site": getattr(site, "USER_SITE", None),
        "pythonpath_env": os.environ.get("PYTHONPATH", ""),
    }
    tracked = {}
    for mod_name in ("cts.model.gemma_loader", "g2v3_m3_full_train", "g2v3_m3_eval_latents_v2"):
        m = sys.modules.get(mod_name)
        if m is not None:
            tracked[mod_name] = m
    if extra_modules:
        tracked.update(extra_modules)
    loaded_mods_info = {}
    for mod_name, m in sorted(tracked.items()):
        if m is None:
            continue
        mf = getattr(m, "__file__", None)
        abs_p = Path(mf).resolve() if mf else None
        loaded_mods_info[mod_name] = {
            "module_file": str(abs_p) if abs_p else None,
            "module_sha256": sha256_file(abs_p) if (abs_p and abs_p.is_file()) else None,
        }
    return {
        "collected_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "child_pid": os.getpid(),
        "argv": list(sys.argv),
        "sitecustomize_loaded": False,
        "usercustomize_loaded": False,
        "sys_flags": sys_flags,
        "site_status": site_status,
        "p_core_pin_info": pin_info,
        "oom_and_memory_config": {
            "gradient_checkpointing_enabled": bool(grad_ckpt_meta and grad_ckpt_meta.get("gradient_checkpointing_enabled")),
            "gradient_checkpointing_detail": grad_ckpt_meta,
            "cuda_per_process_memory_fraction": None,
            "pytorch_cuda_alloc_conf": os.environ.get("PYTORCH_CUDA_ALLOC_CONF", ""),
            "module_params_sha256_mode": "chunked_cpu_16777216_elems_zero_gpu_copy_if_contiguous",
            "explicit_microbatch_and_post_loop_cleanup": True,
        },
        "runtime_loaded_modules": loaded_mods_info,
    }


def load_module_from_path(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def resolve_helper_script(pkg_dir: Path, filename: str) -> Path:
    """Locate helper script in `pkg_dir` first, falling back to canonical Step 3S / EXE-52 INBOX folders."""
    cand = pkg_dir / filename
    if cand.exists():
        return cand
    for folder in ("20261101-AG-step3s-STATUS-2-SEED2047-ARMB-EVAL", "20261030-AG-exe52-local"):
        fallback = pkg_dir.parents[1] / "INBOX" / folder / filename
        if fallback.exists():
            return fallback
    raise FileNotFoundError(f"Cannot locate helper script {filename} in {pkg_dir} or canonical INBOX folders")


def resolve_step3_paths(args: argparse.Namespace) -> dict[str, Path]:
    """Resolve persistent paths (`C2`, `M1`, `M3`, and A3 Fixes #2 & #3).

    Fix #3: Checkpoint paths (`out_r_ckpt`, `out_p_ckpt`) and `eval_out_dir` do NOT include `run_id`,
    so restarting `eval_rows` with a new `--run_id` always finds the trained seed checkpoints.
    Fix #2: `g0_out_json` defaults to `<work_dir>/g0_result.json` (never colliding with selftest output).
    """
    work_dir = Path(args.work_dir).resolve()
    seed = int(args.seed)
    suffix = f"_{args.run_id.strip()}" if getattr(args, "run_id", "").strip() else ""
    out_r_ckpt = Path(args.out_r_ckpt).resolve() if getattr(args, "out_r_ckpt", "") else (work_dir / f"bridge_R_seed{seed}.pt")
    out_p_ckpt = Path(args.out_p_ckpt).resolve() if getattr(args, "out_p_ckpt", "") else (work_dir / f"p_const_seed{seed}.pt")
    out_manifest = Path(args.out_manifest).resolve() if getattr(args, "out_manifest", "") else (work_dir / f"train_manifest_seed{seed}{suffix}.json")
    eval_out_dir = Path(args.eval_out_dir).resolve() if getattr(args, "eval_out_dir", "") else (work_dir / "eval")
    g0_out_json = Path(args.g0_out_json).resolve() if getattr(args, "g0_out_json", "") else (work_dir / "g0_result.json")
    return {
        "work_dir": work_dir,
        "out_r_ckpt": out_r_ckpt,
        "out_p_ckpt": out_p_ckpt,
        "out_manifest": out_manifest,
        "eval_out_dir": eval_out_dir,
        "g0_out_json": g0_out_json,
    }


def verify_eval_checkpoint_binding(
    r_ck: dict,
    p_ck: dict,
    r_ckpt_sha256: str,
    p_ckpt_sha256: str,
    expected_seed: int,
    expected_enc31_sha: str = EXPECTED_ENC31_SHA,
    expected_zstar31_sha: str = EXPECTED_ZSTAR31_SHA,
    expected_target_policy: str | None = None,
) -> dict:
    """Strictly verify C2 seed, SHA256, target_policy, and subset binding between `--seed`, `r_ckpt`, and `p_ckpt` before evaluation."""
    r_seed = int(r_ck.get("seed", -1))
    p_seed = int(p_ck.get("seed", -1))
    if r_seed != int(expected_seed):
        raise ValueError(f"C2 seed mismatch: r_ckpt seed={r_seed} != expected --seed={expected_seed}")
    if p_seed != int(expected_seed):
        raise ValueError(f"C2 seed mismatch: p_ckpt seed={p_seed} != expected --seed={expected_seed}")
    bound_r_sha = str(p_ck.get("r_ckpt_sha256", ""))
    if bound_r_sha != r_ckpt_sha256:
        raise ValueError(
            f"C2 checkpoint binding mismatch: p_ckpt['r_ckpt_sha256']={bound_r_sha} != actual r_ckpt SHA256={r_ckpt_sha256}"
        )
    r_sched_sha = str(r_ck.get("schedule_sha256", ""))
    p_sched_sha = str(p_ck.get("schedule_sha256", ""))
    if not r_sched_sha or r_sched_sha != p_sched_sha:
        raise ValueError(f"C2 schedule SHA mismatch between r_ckpt ({r_sched_sha}) and p_ckpt ({p_sched_sha})")
    if r_ck.get("enc31_sha256") != expected_enc31_sha:
        raise ValueError(f"C2 r_ckpt enc31_sha256 mismatch: {r_ck.get('enc31_sha256')} != {expected_enc31_sha}")
    if r_ck.get("zstar31_sha256") != expected_zstar31_sha:
        raise ValueError(f"C2 r_ckpt zstar31_sha256 mismatch: {r_ck.get('zstar31_sha256')} != {expected_zstar31_sha}")
    r_policy = str(r_ck.get("target_policy", "answer_only_v2_eos"))
    p_policy = str(p_ck.get("target_policy", r_policy))
    if r_policy != p_policy:
        raise ValueError(f"C2 target_policy mismatch between r_ckpt ({r_policy}) and p_ckpt ({p_policy})")
    if expected_target_policy is not None and r_policy != expected_target_policy:
        raise ValueError(f"C2 target_policy mismatch: r_ckpt has {r_policy} != --target_policy={expected_target_policy}")
    r_elig_sha = r_ck.get("eligible_train_ids_sha256")
    p_elig_sha = p_ck.get("eligible_train_ids_sha256")
    if r_elig_sha is not None and p_elig_sha is not None and r_elig_sha != p_elig_sha:
        raise ValueError(f"C2 eligible_train_ids_sha256 mismatch between r_ckpt ({r_elig_sha}) and p_ckpt ({p_elig_sha})")
    return {
        "verified": True,
        "seed": int(expected_seed),
        "r_ckpt_seed": r_seed,
        "p_ckpt_seed": p_seed,
        "r_ckpt_sha256": r_ckpt_sha256,
        "p_ckpt_sha256": p_ckpt_sha256,
        "p_ckpt_bound_r_ckpt_sha256": bound_r_sha,
        "schedule_sha256": r_sched_sha,
        "target_policy": r_policy,
        "train_subset_policy": r_ck.get("train_subset_policy", "step3s_shared_878"),
        "eligible_train_ids_sha256": r_elig_sha,
        "enc31_sha256": r_ck.get("enc31_sha256"),
        "zstar31_sha256": r_ck.get("zstar31_sha256"),
    }


EXE53_ALLOWED_ROWS_2TO6 = (
    "row2_R_E_matched",
    "row3_R_E_shuffled",
    "row4_R_Z_matched",
    "row5_R_Z_shuffled",
    "row6_R_P_const",
)


def expected_donor_for_latent_mode(q: int, dq: int, attach_bridge: bool, latent_mode: str | None) -> int | str | None:
    """Return canonical expected `latent_donor` / `latent_id` for `(q, dq, attach_bridge, latent_mode)`."""
    if not attach_bridge or latent_mode == "none":
        return None
    if latent_mode == "raw_zero":
        return "raw_zero"
    if latent_mode == "P_const":
        return "P_const"
    if latent_mode in ("E_matched", "Z_matched"):
        return int(q)
    if latent_mode in ("E_shuffled", "Z_shuffled"):
        return int(dq)
    raise ValueError(f"Unknown latent_mode: {latent_mode!r}")


def verify_nll_to_generation_phase_binding_pre_gen(
    bind_nll_man_arg: str,
    eval_phase: str,
    selected_rows: list[tuple[str, bool, str | None]],
    seed: int,
    target_policy: str,
    prompt_mode: str,
    r_ckpt_sha: str | None,
    p_ckpt_sha: str | None,
    dev_order: list[int],
    dev_order_sha: str,
    donors: dict[int, int],
    donor_map_sha256: str,
    prompt_ids_contract_sha256: str,
    ao2_target_contract_sha256: str,
    item_problem_removal_meta: dict[int, dict],
    prepared: dict[int, dict],
    prepared_ao2: dict[int, dict],
) -> dict | None:
    """Pre-model-load binding verification (Codex `1cb0191` §2-§3).

    Runs BEFORE loading Gemma or opening any `gen_*.jsonl` output file:
      - Requires `--bind_nll_manifest_json` when `eval_phase == 'generation_only'`.
      - Requires `bind_man['eval_phase'] == 'nll_only'`.
      - Rejects any row outside `EXE53_ALLOWED_ROWS_2TO6` when `eval_phase in ('nll_only', 'generation_only')` or when binding is active.
      - Verifies manifest-level, row-summary-level, and per-record (600/600) checkpoint SHA, id, seed, row, prompt_mode,
        eval_phase, target_policy, donor, prefix_ids_sha256, prefix_tokens_len, problem_tokens_physically_removed,
        token_contract, and answer_only_v2_token_contract.
    """
    allowed_set = set(EXE53_ALLOWED_ROWS_2TO6)
    selected_names = [r[0] for r in selected_rows]
    clean_arg = (bind_nll_man_arg or "").strip()
    if eval_phase == "nll_only" or bool(clean_arg):
        invalid_rows = [rn for rn in selected_names if rn not in allowed_set]
        if not selected_names or invalid_rows:
            raise ValueError(
                f"Phase {eval_phase!r} / NLL binding only permits rows in {list(EXE53_ALLOWED_ROWS_2TO6)}, got {selected_names}"
            )
    elif eval_phase == "generation_only":
        allowed_gen_only = allowed_set | {"row1_pure"}
        invalid_rows = [rn for rn in selected_names if rn not in allowed_gen_only]
        if not selected_names or invalid_rows:
            raise ValueError(
                f"Phase {eval_phase!r} only permits rows in {sorted(allowed_gen_only)}, got {selected_names}"
            )

    if eval_phase == "generation_only" and prompt_mode == "empty" and not clean_arg:
        raise ValueError("--bind_nll_manifest_json is required when --eval_phase=generation_only and --prompt_mode=empty")
    if not clean_arg:
        return None

    bind_man_p = Path(clean_arg).resolve()
    if not bind_man_p.exists():
        raise FileNotFoundError(f"--bind_nll_manifest_json not found: {bind_man_p}")
    bind_man_sha = sha256_file(bind_man_p)
    bind_man = json.loads(bind_man_p.read_text(encoding="utf-8"))

    if bind_man.get("eval_phase") != "nll_only":
        raise ValueError(
            f"Bound NLL manifest eval_phase must be 'nll_only', got {bind_man.get('eval_phase')!r}"
        )
    if int(bind_man.get("seed", -1)) != int(seed):
        raise ValueError(f"Bound NLL manifest seed={bind_man.get('seed')} != {seed}")
    if bind_man.get("target_policy") != target_policy:
        raise ValueError(f"Bound NLL manifest target_policy={bind_man.get('target_policy')} != {target_policy}")
    if bind_man.get("prompt_mode") != prompt_mode:
        raise ValueError(f"Bound NLL manifest prompt_mode={bind_man.get('prompt_mode')} != {prompt_mode}")
    if bind_man.get("r_ckpt_sha256") != r_ckpt_sha or bind_man.get("p_ckpt_sha256") != p_ckpt_sha:
        raise ValueError(
            f"Bound NLL manifest checkpoint SHA256 mismatch: manifest=({bind_man.get('r_ckpt_sha256')}, {bind_man.get('p_ckpt_sha256')}) "
            f"!= actual=({r_ckpt_sha}, {p_ckpt_sha})"
        )
    if bind_man.get("donor_map_sha256") != donor_map_sha256:
        raise ValueError(
            f"Bound NLL manifest donor_map_sha256={bind_man.get('donor_map_sha256')} != {donor_map_sha256}"
        )
    if bind_man.get("prompt_ids_contract_sha256") != prompt_ids_contract_sha256:
        raise ValueError("Bound NLL manifest prompt_ids_contract_sha256 mismatch")
    if bind_man.get("ao2_target_contract_sha256") != ao2_target_contract_sha256:
        raise ValueError("Bound NLL manifest ao2_target_contract_sha256 mismatch")
    if bind_man.get("input_sha256", {}).get("p6_item_order.json") != dev_order_sha:
        raise ValueError("Bound NLL manifest dev_order_sha256 mismatch")

    pre_rows_verified: dict[str, dict] = {}
    cached_nll_records_by_row: dict[str, list[dict]] = {}
    for row_name, attach_bridge, latent_mode in selected_rows:
        b_row = bind_man.get("rows", {}).get(row_name)
        if not isinstance(b_row, dict) or not b_row.get("nll_path") or not b_row.get("nll_sha256"):
            raise ValueError(f"Bound NLL manifest missing valid row entry for {row_name}")
        if b_row.get("eval_phase") != "nll_only":
            raise ValueError(f"Bound NLL row {row_name} eval_phase={b_row.get('eval_phase')!r} != 'nll_only'")
        if b_row.get("r_ckpt_sha256") != r_ckpt_sha or b_row.get("p_ckpt_sha256") != p_ckpt_sha:
            raise ValueError(f"Bound NLL row {row_name} checkpoint SHA256 mismatch")
        if b_row.get("donor_map_sha256") != donor_map_sha256:
            raise ValueError(f"Bound NLL row {row_name} donor_map_sha256 mismatch")
        if b_row.get("dev_order_sha256") != dev_order_sha:
            raise ValueError(f"Bound NLL row {row_name} dev_order_sha256 mismatch")
        if b_row.get("prompt_ids_contract_sha256") != prompt_ids_contract_sha256:
            raise ValueError(f"Bound NLL row {row_name} prompt_ids_contract_sha256 mismatch")

        b_nll_p = Path(b_row["nll_path"]).resolve()
        if not b_nll_p.exists():
            raise FileNotFoundError(f"Bound NLL file not found for {row_name}: {b_nll_p}")
        actual_nll_sha = sha256_file(b_nll_p)
        if actual_nll_sha != b_row.get("nll_sha256"):
            raise ValueError(
                f"Bound NLL file SHA mismatch for {row_name}: {actual_nll_sha} != {b_row.get('nll_sha256')}"
            )
        nll_recs = [json.loads(line) for line in b_nll_p.read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(nll_recs) != len(dev_order) or [int(x.get("id", -1)) for x in nll_recs] != dev_order:
            raise ValueError(f"Bound NLL item order mismatch on {row_name}")

        for q, nr in zip(dev_order, nll_recs):
            exp_donor = expected_donor_for_latent_mode(q, donors[q], attach_bridge, latent_mode)
            rem_meta = item_problem_removal_meta[q]
            if int(nr.get("id", -1)) != int(q):
                raise ValueError(f"Bound NLL record id mismatch on {row_name}: {nr.get('id')} != {q}")
            if int(nr.get("seed", -1)) != int(seed):
                raise ValueError(f"Bound NLL record seed mismatch on {row_name} item {q}: {nr.get('seed')} != {seed}")
            if nr.get("row") != row_name:
                raise ValueError(f"Bound NLL record row mismatch on {row_name} item {q}: {nr.get('row')} != {row_name}")
            if nr.get("prompt_mode") != prompt_mode:
                raise ValueError(f"Bound NLL record prompt_mode mismatch on {row_name} item {q}: {nr.get('prompt_mode')} != {prompt_mode}")
            if nr.get("eval_phase") != "nll_only":
                raise ValueError(f"Bound NLL record eval_phase mismatch on {row_name} item {q}: {nr.get('eval_phase')} != 'nll_only'")
            if nr.get("target_policy") != target_policy:
                raise ValueError(f"Bound NLL record target_policy mismatch on {row_name} item {q}: {nr.get('target_policy')} != {target_policy}")
            if nr.get("r_ckpt_sha256") != r_ckpt_sha or nr.get("p_ckpt_sha256") != p_ckpt_sha:
                raise ValueError(
                    f"Bound NLL record checkpoint SHA mismatch on {row_name} item {q}: "
                    f"({nr.get('r_ckpt_sha256')}, {nr.get('p_ckpt_sha256')}) != ({r_ckpt_sha}, {p_ckpt_sha})"
                )
            if nr.get("latent_donor") != exp_donor:
                raise ValueError(
                    f"Bound NLL record latent_donor mismatch on {row_name} item {q}: {nr.get('latent_donor')!r} != {exp_donor!r}"
                )
            if nr.get("prefix_ids_sha256") != rem_meta["prefix_ids_sha256"]:
                raise ValueError(
                    f"Bound NLL record prefix_ids_sha256 mismatch on {row_name} item {q}: "
                    f"{nr.get('prefix_ids_sha256')} != {rem_meta['prefix_ids_sha256']}"
                )
            if int(nr.get("prefix_tokens_len", -1)) != int(rem_meta["prefix_tokens_len"]):
                raise ValueError(
                    f"Bound NLL record prefix_tokens_len mismatch on {row_name} item {q}: "
                    f"{nr.get('prefix_tokens_len')} != {rem_meta['prefix_tokens_len']}"
                )
            if int(nr.get("full_prefix_tokens_len", -1)) != int(rem_meta["full_prefix_tokens_len"]):
                raise ValueError(f"Bound NLL record full_prefix_tokens_len mismatch on {row_name} item {q}")
            if int(nr.get("removed_problem_tokens_len", -1)) != int(rem_meta["removed_problem_tokens_len"]):
                raise ValueError(f"Bound NLL record removed_problem_tokens_len mismatch on {row_name} item {q}")
            if bool(nr.get("problem_tokens_physically_removed")) != bool(rem_meta["problem_tokens_physically_removed"]):
                raise ValueError(f"Bound NLL record problem_tokens_physically_removed mismatch on {row_name} item {q}")
            if nr.get("token_contract") != evidence_token_contract(prepared[q]):
                raise ValueError(f"Bound NLL record token_contract mismatch on {row_name} item {q}")
            if nr.get("answer_only_v2_token_contract") != evidence_ao2_token_contract(prepared_ao2[q]):
                raise ValueError(f"Bound NLL record answer_only_v2_token_contract mismatch on {row_name} item {q}")

        cached_nll_records_by_row[row_name] = nll_recs
        pre_rows_verified[row_name] = {
            "nll_jsonl": b_nll_p.name,
            "nll_path": str(b_nll_p),
            "nll_sha256": actual_nll_sha,
            "gen_jsonl": None,
            "gen_sha256": None,
            "n_items_verified": len(dev_order),
            "pre_gen_nll_records_verified": True,
            "gen_records_compared": False,
            "checkpoint_id_donor_prefix_exact_match": False,
        }

    return {
        "nll_manifest_path": str(bind_man_p),
        "nll_manifest_sha256": bind_man_sha,
        "bound_nll_eval_phase": bind_man.get("eval_phase"),
        "seed": int(seed),
        "target_policy": target_policy,
        "prompt_mode": prompt_mode,
        "r_ckpt_sha256": r_ckpt_sha,
        "p_ckpt_sha256": p_ckpt_sha,
        "dev_order_sha256": dev_order_sha,
        "donor_map_sha256": donor_map_sha256,
        "prompt_ids_contract_sha256": prompt_ids_contract_sha256,
        "ao2_target_contract_sha256": ao2_target_contract_sha256,
        "pre_model_load_verified": True,
        "post_generation_verified": False,
        "rows_verified": pre_rows_verified,
        "_cached_nll_records_by_row": cached_nll_records_by_row,
    }


def verify_nll_to_generation_phase_binding_post_gen(
    pre_binding: dict | None,
    do_gen: bool,
    eval_phase: str,
    selected_rows: list[tuple[str, bool, str | None]],
    row_outputs_summary: dict[str, dict],
    seed: int,
    target_policy: str,
    prompt_mode: str,
    dev_order: list[int],
    donors: dict[int, int],
    item_problem_removal_meta: dict[int, dict],
) -> dict | None:
    """Post-generation record-level comparison between bound `nll_*.jsonl` and newly generated `gen_*.jsonl` (Codex `1cb0191` §2)."""
    if pre_binding is None:
        return None
    cached_nll_by_row = pre_binding.pop("_cached_nll_records_by_row", {})
    rows_verified = pre_binding["rows_verified"]
    if not do_gen:
        return pre_binding

    for row_name, attach_bridge, latent_mode in selected_rows:
        rv = rows_verified[row_name]
        b_nll_p = Path(rv["nll_path"]).resolve()
        if sha256_file(b_nll_p) != rv["nll_sha256"]:
            raise ValueError(f"Bound NLL file mutated during generation on {row_name}: {b_nll_p}")
        nll_recs = cached_nll_by_row[row_name]

        g_p_str = row_outputs_summary.get(row_name, {}).get("gen_path")
        if not g_p_str:
            raise ValueError(f"Missing generated file path for {row_name} in post-generation binding verification")
        g_p = Path(g_p_str).resolve()
        if not g_p.exists():
            raise FileNotFoundError(f"Generated file not found for {row_name}: {g_p}")
        actual_gen_sha = sha256_file(g_p)
        if actual_gen_sha != row_outputs_summary[row_name].get("gen_sha256"):
            raise ValueError(f"Generated file SHA mismatch on {row_name}")

        gen_recs = [json.loads(line) for line in g_p.read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(gen_recs) != len(dev_order) or [int(x.get("id", -1)) for x in gen_recs] != dev_order:
            raise ValueError(f"Generated item order mismatch on {row_name}")

        for q, nr, gr in zip(dev_order, nll_recs, gen_recs):
            exp_donor = expected_donor_for_latent_mode(q, donors[q], attach_bridge, latent_mode)
            rem_meta = item_problem_removal_meta[q]
            if int(gr.get("id", -1)) != int(q) or int(nr.get("id", -1)) != int(q):
                raise ValueError(f"Item ID mismatch between NLL and Gen on {row_name}: nll={nr.get('id')}, gen={gr.get('id')}, expected={q}")
            if int(gr.get("seed", -1)) != int(seed):
                raise ValueError(f"Generated record seed mismatch on {row_name} item {q}: {gr.get('seed')} != {seed}")
            if gr.get("row") != row_name:
                raise ValueError(f"Generated record row mismatch on {row_name} item {q}: {gr.get('row')} != {row_name}")
            if gr.get("prompt_mode") != prompt_mode:
                raise ValueError(f"Generated record prompt_mode mismatch on {row_name} item {q}: {gr.get('prompt_mode')} != {prompt_mode}")
            if gr.get("eval_phase") != eval_phase:
                raise ValueError(f"Generated record eval_phase mismatch on {row_name} item {q}: {gr.get('eval_phase')} != {eval_phase}")
            if gr.get("target_policy") != target_policy:
                raise ValueError(f"Generated record target_policy mismatch on {row_name} item {q}: {gr.get('target_policy')} != {target_policy}")
            if gr.get("latent_id") != exp_donor or nr.get("latent_donor") != gr.get("latent_id"):
                raise ValueError(
                    f"Donor mismatch between NLL and Gen on {row_name} item {q}: "
                    f"nll={nr.get('latent_donor')!r}, gen={gr.get('latent_id')!r}, expected={exp_donor!r}"
                )
            if gr.get("prompt_ids_sha256") != nr.get("prefix_ids_sha256") or gr.get("prompt_ids_sha256") != rem_meta["prefix_ids_sha256"]:
                raise ValueError(
                    f"Prefix SHA mismatch between NLL and Gen on {row_name} item {q}: "
                    f"nll={nr.get('prefix_ids_sha256')}, gen={gr.get('prompt_ids_sha256')}, expected={rem_meta['prefix_ids_sha256']}"
                )
            if int(gr.get("prefix_tokens_len", -1)) != int(nr.get("prefix_tokens_len", -2)) or int(gr.get("prefix_tokens_len", -1)) != int(rem_meta["prefix_tokens_len"]):
                raise ValueError(
                    f"Prefix token count mismatch between NLL and Gen on {row_name} item {q}: "
                    f"nll={nr.get('prefix_tokens_len')}, gen={gr.get('prefix_tokens_len')}, expected={rem_meta['prefix_tokens_len']}"
                )
            if int(gr.get("full_prefix_tokens_len", -1)) != int(nr.get("full_prefix_tokens_len", -2)):
                raise ValueError(f"full_prefix_tokens_len mismatch between NLL and Gen on {row_name} item {q}")
            if int(gr.get("removed_problem_tokens_len", -1)) != int(nr.get("removed_problem_tokens_len", -2)):
                raise ValueError(f"removed_problem_tokens_len mismatch between NLL and Gen on {row_name} item {q}")
            if bool(gr.get("problem_tokens_physically_removed")) != bool(nr.get("problem_tokens_physically_removed")):
                raise ValueError(f"problem_tokens_physically_removed mismatch between NLL and Gen on {row_name} item {q}")

        rv["gen_jsonl"] = g_p.name
        rv["gen_sha256"] = actual_gen_sha
        rv["gen_records_compared"] = True
        rv["checkpoint_id_donor_prefix_exact_match"] = True

    pre_binding["post_generation_verified"] = True
    return pre_binding


def select_eval_rows(
    rows_arg: str,
    eval_pure: bool,
    seed: int = 2047,
    target_policy: str = "solution_v1_eos",
) -> list[tuple[str, bool, str | None]]:
    """Select evaluation rows based on `--rows`, `--eval_pure`, `--seed`, and `--target_policy` (`REGISTRATION-CC-STEP3S-FINAL-20261031.md` §1)."""
    spec_val = (rows_arg or "auto").strip()
    if spec_val == "auto":
        if eval_pure:
            return list(ALL_ROW_SPECS)
        return [r for r in ALL_ROW_SPECS if r[0] != "row1_pure"]
    if spec_val == "all":
        return list(ALL_ROW_SPECS)
    if spec_val == "seed_rows":
        return [r for r in ALL_ROW_SPECS if r[0] != "row1_pure"]
    if spec_val == "rows2to6":
        # EXE-261102-53 (`NOTE-CC-STEP3S-VERDICT-SCOPE-AND-EXE53-20261102.md` §2):
        # Evaluate row2..row6 only (matched, shuffled, P_const); row1_pure and row7_R_none are unmeasured.
        allowed_2to6 = {"row2_R_E_matched", "row3_R_E_shuffled", "row4_R_Z_matched", "row5_R_Z_shuffled", "row6_R_P_const"}
        return [r for r in ALL_ROW_SPECS if r[0] in allowed_2to6]
    if spec_val == "step3s_auto":
        # Step 3S (`REGISTRATION-CC-STEP3S-FINAL-20261031.md` §1):
        # - row2..row6 on all 3 seeds (2047, 2049, 2050) for both Arm A and Arm B
        # - row7_R_none on first seed (2047) for Arm B (`solution_v1_eos`) only; unmeasured by design on Arm A (`answer_only_v2_eos`) and on 2049/2050
        # - row7b_R_raw_zero omitted on all seeds
        # - row1_pure included only if --eval_pure is explicitly requested (normally reused from Step 3 via --reuse_pure_*)
        allowed = {"row2_R_E_matched", "row3_R_E_shuffled", "row4_R_Z_matched", "row5_R_Z_shuffled", "row6_R_P_const"}
        if int(seed) == STEP3_SEEDS[0] and str(target_policy) == "solution_v1_eos":
            allowed.add("row7_R_none")
        if eval_pure:
            allowed.add("row1_pure")
        return [r for r in ALL_ROW_SPECS if r[0] in allowed]
    requested = [x.strip() for x in spec_val.split(",") if x.strip()]
    by_name = {r[0]: r for r in ALL_ROW_SPECS}
    unknown = [x for x in requested if x not in by_name]
    if unknown:
        raise ValueError(f"Unknown row name(s) in --rows: {unknown}. Valid: {list(by_name.keys())}")
    return [by_name[x] for x in requested]


def set_bridge_latent(
    bridge: nn.Module,
    z_raw: torch.Tensor | None,
    rms_norm_fn,
    allow_grad: bool = False,
) -> None:
    """Set latent on `LatentXAttnBridge` with explicit distinction between `None` (no injection) and tensor input."""
    if z_raw is None:
        bridge.set_latent(None)
        return
    if not allow_grad:
        bridge.set_latent(z_raw)
        return
    z = z_raw.float().reshape(1, bridge.center.shape[0], bridge.center.shape[1]).to(bridge.center.device)
    bridge._z = rms_norm_fn(z - bridge.center.unsqueeze(0))


def compute_common_center(
    e_dict: dict[int, torch.Tensor],
    z_dict: dict[int, torch.Tensor],
    train_eligible_ids: list[int],
) -> tuple[torch.Tensor, dict]:
    """Compute D1 `center` (`[64, 2560]` float32) over `train992` eligible items across both `E` and `Z`."""
    if not train_eligible_ids:
        raise ValueError("train_eligible_ids must be non-empty")
    if len(set(train_eligible_ids)) != len(train_eligible_ids):
        raise ValueError("duplicate IDs in train_eligible_ids")

    e_tensors = []
    z_tensors = []
    for q in train_eligible_ids:
        if q not in e_dict or q not in z_dict:
            raise KeyError(f"missing E or Z latent for train item {q}")
        et = e_dict[q].detach().float().reshape(64, 2560)
        zt = z_dict[q].detach().float().reshape(64, 2560)
        if not bool(torch.isfinite(et).all()) or not bool(torch.isfinite(zt).all()):
            raise FloatingPointError(f"non-finite E or Z latent on train item {q}")
        e_tensors.append(et)
        z_tensors.append(zt)

    e_mean = torch.stack(e_tensors, dim=0).mean(dim=0)  # (64, 2560)
    z_mean = torch.stack(z_tensors, dim=0).mean(dim=0)  # (64, 2560)
    center = 0.5 * (e_mean + z_mean)                    # (64, 2560)

    if tuple(center.shape) != (64, 2560):
        raise ValueError(f"unexpected center shape: {tuple(center.shape)}")
    if not bool(torch.isfinite(center).all()):
        raise FloatingPointError("non-finite center tensor")

    meta = {
        "n_train_items": len(train_eligible_ids),
        "shape": list(center.shape),
        "center_sha256": tensor_sha256(center),
        "train_e_mean_sha256": tensor_sha256(e_mean),
        "train_z_mean_sha256": tensor_sha256(z_mean),
        "center_slot_norm_mean": round(float(center.norm(dim=-1).mean().item()), 6),
        "train_e_mean_rms": round(float(torch.sqrt(e_mean.pow(2).mean()).item()), 6),
    }
    return center, meta


def init_p_const_parameter(
    train_e_mean: torch.Tensor,
    center: torch.Tensor,
    seed: int,
) -> tuple[nn.Parameter, dict]:
    """Initialize D5 `P_const` (`[64, 2560]` float32) as `train_E_mean + N(0, (0.01 * RMS)^2)`."""
    e_mean = train_e_mean.detach().cpu().float().reshape(64, 2560)
    ctr = center.detach().cpu().float().reshape(64, 2560)
    rms_val = float(torch.sqrt(e_mean.pow(2).mean()).item())
    if rms_val <= 0.0 or not math.isfinite(rms_val):
        raise ValueError(f"invalid train_E_mean RMS: {rms_val}")

    gen = torch.Generator(device="cpu")
    gen.manual_seed(int(seed) + 10000)
    noise_std = 0.01 * rms_val
    noise = torch.randn(e_mean.shape, generator=gen, dtype=torch.float32) * noise_std
    p_init = e_mean + noise

    diff_from_center = float((p_init - ctr).abs().max().item())
    if diff_from_center == 0.0:
        raise RuntimeError("P_const initialization collided with center (zero injection)")

    param = nn.Parameter(p_init.clone())
    meta = {
        "seed": int(seed),
        "noise_generator_seed": int(seed) + 10000,
        "train_e_mean_rms": round(rms_val, 6),
        "noise_std": round(noise_std, 6),
        "p_const_init_sha256": tensor_sha256(param),
        "p_const_init_l2_norm": round(float(torch.linalg.vector_norm(p_init.double()).item()), 6),
        "p_const_init_diff_from_center_l2_norm": round(float(torch.linalg.vector_norm((p_init - ctr).double()).item()), 6),
        "max_abs_diff_from_center": round(diff_from_center, 6),
        "max_abs_diff_from_e_mean": round(float((p_init - e_mean).abs().max().item()), 6),
    }
    return param, meta


def build_balanced_ez_schedule(
    train_eligible_ids: list[int],
    seed: int,
    steps: int = 1500,
    pairs_per_step: int = 2,
) -> dict:
    """Construct the locked D1/D4 schedule (`batch_size = 4` = 2 `(E_q, Z_q)` pairs per step)."""
    n_items = len(train_eligible_ids)
    if n_items < 2:
        raise ValueError("need at least 2 eligible train items")
    total_pairs = steps * pairs_per_step

    rng = random.Random(int(seed))
    ordered_base = [int(q) for q in train_eligible_ids]

    visit_items: list[int] = []
    while len(visit_items) < total_pairs:
        perm = list(ordered_base)
        rng.shuffle(perm)
        visit_items.extend(perm)
    visit_items = visit_items[:total_pairs]

    first_visit_drop: dict[int, bool] = {}
    half = n_items // 2
    first_flags = [True] * half + [False] * (n_items - half)
    rng.shuffle(first_flags)
    for q, flag in zip(ordered_base, first_flags):
        first_visit_drop[q] = flag

    third_flags = [True] * half + [False] * (n_items - half)
    rng.shuffle(third_flags)
    third_visit_drop: dict[int, bool] = {q: flag for q, flag in zip(ordered_base, third_flags)}

    item_visit_counter: dict[int, int] = {q: 0 for q in ordered_base}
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

    steps_list = []
    e_visits = {q: 0 for q in ordered_base}
    z_visits = {q: 0 for q in ordered_base}
    e_drops = {q: 0 for q in ordered_base}
    z_drops = {q: 0 for q in ordered_base}

    for s in range(steps):
        p0 = pair_records[2 * s]
        p1 = pair_records[2 * s + 1]
        batch_samples = [
            {"id": p0["id"], "latent_cond": "E", "drop_problem": p0["drop_problem"], "visit_number": p0["visit_number"]},
            {"id": p0["id"], "latent_cond": "Z", "drop_problem": p0["drop_problem"], "visit_number": p0["visit_number"]},
            {"id": p1["id"], "latent_cond": "E", "drop_problem": p1["drop_problem"], "visit_number": p1["visit_number"]},
            {"id": p1["id"], "latent_cond": "Z", "drop_problem": p1["drop_problem"], "visit_number": p1["visit_number"]},
        ]
        for smp in batch_samples:
            q = smp["id"]
            if smp["latent_cond"] == "E":
                e_visits[q] += 1
                e_drops[q] += int(smp["drop_problem"])
            else:
                z_visits[q] += 1
                z_drops[q] += int(smp["drop_problem"])
        steps_list.append({"step": s, "batch": batch_samples})

    for q in ordered_base:
        if e_visits[q] != z_visits[q]:
            raise RuntimeError(f"E/Z visit mismatch on item {q}: {e_visits[q]} vs {z_visits[q]}")
        if e_drops[q] != z_drops[q]:
            raise RuntimeError(f"E/Z drop mismatch on item {q}: {e_drops[q]} vs {z_drops[q]}")
        if total_pairs >= 2 * n_items and (e_drops[q] <= 0 or e_drops[q] >= e_visits[q]):
            raise RuntimeError(f"Item {q} did not experience both full and empty prompts: drops={e_drops[q]}/{e_visits[q]}")

    total_e = sum(e_visits.values())
    total_z = sum(z_visits.values())
    total_e_drop = sum(e_drops.values())
    total_z_drop = sum(z_drops.values())
    assert total_e == total_pairs and total_z == total_pairs
    assert total_e_drop == target_drops and total_z_drop == target_drops

    schedule_bytes = json.dumps(steps_list, separators=(",", ":")).encode("utf-8")
    eligible_ids_sha = sha256_bytes(json.dumps(ordered_base, separators=(",", ":")).encode("utf-8"))
    return {
        "seed": int(seed),
        "n_eligible_train_items": n_items,
        "eligible_train_ids_sha256": eligible_ids_sha,
        "steps": steps,
        "batch_size": 4,
        "pairs_per_step": pairs_per_step,
        "total_pair_visits": total_pairs,
        "total_loss_terms": total_pairs * 2,
        "total_e_exposures": total_e,
        "total_z_exposures": total_z,
        "total_e_dropped": total_e_drop,
        "total_z_dropped": total_z_drop,
        "overall_drop_fraction": round(total_e_drop / float(total_e), 6),
        "per_item_visits_min": min(e_visits.values()),
        "per_item_visits_max": max(e_visits.values()),
        "per_item_drops_min": min(e_drops.values()),
        "per_item_drops_max": max(e_drops.values()),
        "all_items_e_equals_z_visits": True,
        "all_items_e_equals_z_drops": True,
        "all_items_have_both_full_and_empty": bool(total_pairs >= 2 * n_items),
        "schedule_sha256": sha256_bytes(schedule_bytes),
        "steps_schedule": steps_list,
    }


def build_locked_donor_map(order: list[int], shift: int = 1) -> dict[int, int]:
    """D6 fixed `shift=1` cyclic donor map on `p6_item_order.json`, verifying zero self-matches."""
    if len(order) < 2 or len(set(order)) != len(order):
        raise ValueError("order must contain >= 2 unique item IDs")
    if shift % len(order) == 0:
        raise ValueError("shift cannot be a multiple of len(order)")
    donors = {int(q): int(order[(i + shift) % len(order)]) for i, q in enumerate(order)}
    if any(donors[q] == q for q in order):
        raise RuntimeError("donor map contains a self-match")
    if set(donors.values()) != set(order):
        raise RuntimeError("donor map is not a bijection")
    return donors


def seed_averaged_item_bootstrap(
    per_seed_item_values: dict[int, dict[int, float]],
    item_order: list[int],
    seed: int = 2026,
    n_boot: int = 10000,
) -> dict:
    """D7 Statistical Protocol: average across the 3 seeds per item first, then paired item-level bootstrap (N=600, B=10,000)."""
    seeds = sorted(per_seed_item_values.keys())
    if not seeds:
        raise ValueError("no seeds provided")
    item_means = []
    for q in item_order:
        vals = [float(per_seed_item_values[s][q]) for s in seeds]
        item_means.append(sum(vals) / len(vals))
    n = len(item_means)
    rng = random.Random(int(seed))
    boot = sorted(sum(item_means[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return {
        "n_items": n,
        "n_seeds_averaged_per_item": len(seeds),
        "seeds": seeds,
        "bootstrap_replicates": n_boot,
        "bootstrap_seed": int(seed),
        "mean": sum(item_means) / n,
        "ci95": [boot[250], boot[9749]],
    }


def run_selftest(out_json_path: Path, out_log_path: Path) -> None:
    """Execute all Phase A3 local CPU contract tests (a)~(f) + C2/M2/M4/2-pass P_const checks on the actual `LatentXAttnBridge` and datasets."""
    start_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    log_lines = []

    def log(msg: str) -> None:
        print(msg, flush=True)
        log_lines.append(msg)

    pkg_dir = Path(__file__).resolve().parent
    repo_root = pkg_dir.parents[1]
    cc_root = repo_root / "INBOX" / "20261025-0210-CC-x8a-rootcause"
    real_xattn_path = cc_root / "server_runtime_snapshot" / "cts_x_stage" / "g2v9_xattn.py"
    if not real_xattn_path.exists():
        real_xattn_path = Path("D:/AI/cts/scripts/g2v9_xattn.py")

    xattn_sha = sha256_file(real_xattn_path)
    if xattn_sha != EXPECTED_G2V9_XATTN_SHA:
        raise ValueError(f"g2v9_xattn.py SHA mismatch: {xattn_sha}")

    real_xattn = load_module_from_path("real_g2v9_xattn", real_xattn_path)
    ao2_path = resolve_helper_script(pkg_dir, "answer_only_v2.py")
    diag_path = resolve_helper_script(pkg_dir, "p0_x8d47_unmeasured_diag.py")
    ao2 = load_module_from_path("answer_only_v2", ao2_path)
    diag_mod = load_module_from_path("p0_diag", diag_path)
    prov = diag_mod.collect_provenance_at_start(repo_root, Path(__file__))

    # Check (a): Step-0 identity (gate=0) AND non-zero gate/center distinction
    torch.manual_seed(2026)
    B, T, K, D, nh, dh, dv, V = 1, 12, 64, 32, 4, 8, 8, 48
    softcap_test = 30.0

    class ToyLayer(nn.Module):
        def __init__(self):
            super().__init__()
            self.lin = nn.Linear(D, D, bias=False)

        def forward(self, x):
            return (x + 0.1 * self.lin(x),)

    class ToyLM(nn.Module):
        def __init__(self, n_layers: int = 42):
            super().__init__()
            self.layers = nn.ModuleList([ToyLayer() for _ in range(n_layers)])

        def forward(self, x):
            h = x
            for lyr in self.layers:
                h = lyr(h)[0]
            return h

    lm = ToyLM(n_layers=42)
    lm.eval()
    for p in lm.parameters():
        p.requires_grad_(False)
    head = nn.Linear(D, V, bias=False)
    head.eval()
    for p in head.parameters():
        p.requires_grad_(False)

    bridge = real_xattn.LatentXAttnBridge(STEP3_LAYERS, d_model=D, k_latent=K, n_heads=nh, d_head=dh, d_v=dv).float()
    with torch.no_grad():
        bridge.center.copy_(torch.randn(K, D))

    x_in = torch.randn(B, T, D)
    z_rand = torch.randn(K, D)

    with torch.no_grad():
        pure_logits = ao2.apply_logit_softcap(head(lm(x_in)).float(), softcap_test).detach().clone()
        bridge.attach(lm)
        try:
            set_bridge_latent(bridge, z_rand, real_xattn.rms_norm, allow_grad=False)
            step0_logits = ao2.apply_logit_softcap(head(lm(x_in)).float(), softcap_test).detach().clone()
            step0_max_abs_diff = float((step0_logits - pure_logits).abs().max().item())
            assert torch.equal(pure_logits, step0_logits), f"Step 0 output differs from pure: {step0_max_abs_diff}"

            for ad in bridge.adapters.values():
                ad.gate.fill_(0.5)

            set_bridge_latent(bridge, None, real_xattn.rms_norm, allow_grad=False)
            none_logits = ao2.apply_logit_softcap(head(lm(x_in)).float(), softcap_test).detach().clone()
            none_max_abs_diff = float((none_logits - pure_logits).abs().max().item())
            assert torch.equal(pure_logits, none_logits), "set_latent(None) must equal pure output"

            set_bridge_latent(bridge, bridge.center.detach().clone(), real_xattn.rms_norm, allow_grad=False)
            center_logits = ao2.apply_logit_softcap(head(lm(x_in)).float(), softcap_test).detach().clone()
            center_max_abs_diff = float((center_logits - pure_logits).abs().max().item())
            assert torch.equal(pure_logits, center_logits), "set_latent(center) must equal pure output"

            set_bridge_latent(bridge, torch.zeros_like(bridge.center), real_xattn.rms_norm, allow_grad=False)
            raw_zero_z_norm = bridge._z.detach().clone()
            expected_neg_center_rms = real_xattn.rms_norm(-bridge.center.unsqueeze(0))
            assert torch.equal(raw_zero_z_norm, expected_neg_center_rms)
            raw_zero_logits = ao2.apply_logit_softcap(head(lm(x_in)).float(), softcap_test).detach().clone()
            raw_zero_max_abs_diff = float((raw_zero_logits - pure_logits).abs().max().item())
            assert raw_zero_max_abs_diff > 0.0, "set_latent(zeros) with non-zero center and open gate must differ from pure"
        finally:
            bridge.set_latent(None)
            bridge.detach()

    log(
        f"[CHECK-A-OK] step0_max_abs_logit_diff={step0_max_abs_diff:.8f} "
        f"open_gate_none_diff={none_max_abs_diff:.8f} "
        f"open_gate_center_diff={center_max_abs_diff:.8f} "
        f"open_gate_raw_zero_diff={raw_zero_max_abs_diff:.8f}"
    )

    # Check (b): `P_const == center` gives 0 injection; D5 init (`E_mean + noise`)
    #            avoids zero injection, updates cleanly under frozen R + frozen LM,
    #            AND 2-pass `/ 2.0` step equals 4-pass `/ 4.0` step
    torch.manual_seed(2047)
    synth_e = {q: torch.randn(64, 2560) + 0.5 for q in range(16)}
    synth_z = {q: torch.randn(64, 2560) - 0.25 for q in range(16)}
    center_full, center_meta = compute_common_center(synth_e, synth_z, list(range(16)))
    e_mean_full = torch.stack([synth_e[q] for q in range(16)], dim=0).mean(dim=0)
    p_const_full, p_const_meta = init_p_const_parameter(e_mean_full, center_full, seed=2047)

    with torch.no_grad():
        for ad in bridge.adapters.values():
            ad.gate.fill_(0.35)
    bridge.eval()
    for p in bridge.parameters():
        p.requires_grad_(False)

    bridge.set_latent(bridge.center.detach().clone())
    delta_at_center = bridge.adapters[str(STEP3_LAYERS[0])](x_in, bridge._z)
    max_abs_delta_at_center = float(delta_at_center.abs().max().item())
    assert max_abs_delta_at_center == 0.0, "P_const == center must produce exact 0 delta"

    toy_e_mean = bridge.center.detach().clone() + 0.2 * torch.randn(K, D)
    toy_rms = float(torch.sqrt(toy_e_mean.pow(2).mean()).item())
    gen_toy = torch.Generator(device="cpu").manual_seed(2047 + 10000)
    toy_p_const = nn.Parameter(toy_e_mean + torch.randn((K, D), generator=gen_toy) * (0.01 * toy_rms))

    set_bridge_latent(bridge, toy_p_const, real_xattn.rms_norm, allow_grad=True)
    delta_at_init = bridge.adapters[str(STEP3_LAYERS[0])](x_in, bridge._z)
    max_abs_delta_at_init = float(delta_at_init.abs().max().item())
    assert max_abs_delta_at_init > 0.0, "D5 P_const initialization must produce non-zero adapter delta"

    x_in_0 = torch.randn(B, T, D)
    x_in_1 = torch.randn(B, T, D)
    target_0 = torch.randint(0, V, (B, T))
    target_1 = torch.randint(0, V, (B, T))
    box_pos_toy = [8, 9, 10]
    eos_pos_toy = 11
    ans_pos_toy = box_pos_toy + [eos_pos_toy]
    pos_t = torch.tensor(ans_pos_toy, dtype=torch.long)

    p_test_4 = nn.Parameter(toy_p_const.detach().clone())
    p_test_2 = nn.Parameter(toy_p_const.detach().clone())
    bridge.attach(lm)
    try:
        loss_4_total = 0.0
        for x_smp, t_smp in [(x_in_0, target_0), (x_in_0, target_0), (x_in_1, target_1), (x_in_1, target_1)]:
            set_bridge_latent(bridge, p_test_4, real_xattn.rms_norm, allow_grad=True)
            h_out = lm(x_smp)
            lg = ao2.apply_logit_softcap(head(h_out.index_select(1, pos_t - 1)).float(), softcap_test)
            tg = t_smp.index_select(1, pos_t)
            l4 = F.cross_entropy(lg.reshape(-1, V), tg.reshape(-1), reduction="mean") / 4.0
            l4.backward()
            loss_4_total += float(l4.detach().item())

        loss_2_total = 0.0
        for x_smp, t_smp in [(x_in_0, target_0), (x_in_1, target_1)]:
            set_bridge_latent(bridge, p_test_2, real_xattn.rms_norm, allow_grad=True)
            h_out = lm(x_smp)
            lg = ao2.apply_logit_softcap(head(h_out.index_select(1, pos_t - 1)).float(), softcap_test)
            tg = t_smp.index_select(1, pos_t)
            l2 = F.cross_entropy(lg.reshape(-1, V), tg.reshape(-1), reduction="mean") / 2.0
            l2.backward()
            loss_2_total += float(l2.detach().item())
    finally:
        bridge.set_latent(None)
        bridge.detach()

    two_pass_loss_diff = abs(loss_4_total - loss_2_total)
    two_pass_grad_max_diff = float((p_test_4.grad - p_test_2.grad).abs().max().item())
    assert two_pass_loss_diff < 1e-7 and two_pass_grad_max_diff < 1e-7

    lm_sha_before = module_params_sha256(lm)
    br_sha_before = module_params_sha256(bridge)
    p_before = toy_p_const.detach().clone()

    opt_p = torch.optim.AdamW([toy_p_const], lr=3e-4, weight_decay=0.01)
    bridge.attach(lm)
    p_grad_norms = []
    p_losses = []
    try:
        for _ in range(3):
            opt_p.zero_grad()
            set_bridge_latent(bridge, toy_p_const, real_xattn.rms_norm, allow_grad=True)
            h_out = lm(x_in_0)
            lg = ao2.apply_logit_softcap(head(h_out.index_select(1, pos_t - 1)).float(), softcap_test)
            tg = target_0.index_select(1, pos_t)
            loss_p = F.cross_entropy(lg.reshape(-1, V), tg.reshape(-1), reduction="mean")
            loss_p.backward()
            assert toy_p_const.grad is not None
            g_norm = float(torch.linalg.vector_norm(toy_p_const.grad.detach().double()).item())
            assert g_norm > 0.0
            p_grad_norms.append(round(g_norm, 8))
            p_losses.append(round(float(loss_p.detach().item()), 6))
            torch.nn.utils.clip_grad_norm_([toy_p_const], 1.0)
            opt_p.step()
    finally:
        bridge.set_latent(None)
        bridge.detach()

    lm_sha_after = module_params_sha256(lm)
    br_sha_after = module_params_sha256(bridge)
    assert lm_sha_before == lm_sha_after
    assert br_sha_before == br_sha_after
    assert all(p.grad is None for p in lm.parameters())
    assert all(p.grad is None for p in bridge.parameters())
    p_update_l2 = float(torch.linalg.vector_norm((toy_p_const.detach() - p_before).double()).item())
    assert p_update_l2 > 0.0

    # L3 check: verify 4-sample simultaneous batch loss / 4.0 vs sequential microbatch=1 x grad_accum=4 on bridge.adapters
    x_b4 = [torch.randn(B, T, D) for _ in range(4)]
    t_b4 = [torch.randint(0, V, (B, T)) for _ in range(4)]
    z_b4 = [torch.randn(K, D) for _ in range(4)]
    for p in bridge.adapters.parameters():
        p.requires_grad_(True)
    bridge.attach(lm)
    try:
        bridge.zero_grad(set_to_none=True)
        for xs, ts, zs in zip(x_b4, t_b4, z_b4):
            bridge.set_latent(zs)
            h_s = lm(xs)
            lg_s = ao2.apply_logit_softcap(head(h_s.index_select(1, pos_t - 1)).float(), softcap_test)
            tg_s = ts.index_select(1, pos_t)
            ls = F.cross_entropy(lg_s.reshape(-1, V), tg_s.reshape(-1), reduction="none").mean() / 4.0
            ls.backward()
        grads_accum4 = {n: p.grad.detach().clone() for n, p in bridge.adapters.named_parameters() if p.grad is not None}

        bridge.zero_grad(set_to_none=True)
        x_cat = torch.cat(x_b4, dim=0)
        t_cat = torch.cat(t_b4, dim=0)
        z_cat = torch.stack([z.float().reshape(K, D) for z in z_b4], dim=0)
        bridge._z = real_xattn.rms_norm(z_cat - bridge.center.unsqueeze(0))
        h_cat = lm(x_cat)
        lg_cat = ao2.apply_logit_softcap(head(h_cat.index_select(1, pos_t - 1)).float(), softcap_test)
        tg_cat = t_cat.index_select(1, pos_t)
        l_batch4 = F.cross_entropy(lg_cat.reshape(-1, V), tg_cat.reshape(-1), reduction="mean")
        l_batch4.backward()
        grads_batch4 = {n: p.grad.detach().clone() for n, p in bridge.adapters.named_parameters() if p.grad is not None}
    finally:
        bridge.zero_grad(set_to_none=True)
        for p in bridge.adapters.parameters():
            p.requires_grad_(False)
        bridge.set_latent(None)
        bridge.detach()

    l3_max_rel_diff = 0.0
    l3_max_abs_diff = 0.0
    for n in grads_batch4:
        ga = grads_accum4[n].double()
        gb = grads_batch4[n].double()
        ad = float((ga - gb).abs().max().item())
        rd = float(torch.linalg.vector_norm(ga - gb).item() / (torch.linalg.vector_norm(gb).item() + 1e-12))
        l3_max_abs_diff = max(l3_max_abs_diff, ad)
        l3_max_rel_diff = max(l3_max_rel_diff, rd)
    assert l3_max_rel_diff < 1e-5, f"L3 batch4 vs accum4 rel diff too large: {l3_max_rel_diff}"

    c2_ok = verify_eval_checkpoint_binding(
        {"seed": 2047, "schedule_sha256": "abc", "enc31_sha256": EXPECTED_ENC31_SHA, "zstar31_sha256": EXPECTED_ZSTAR31_SHA, "target_policy": "solution_v1_eos"},
        {"seed": 2047, "r_ckpt_sha256": "r_sha_2047", "schedule_sha256": "abc", "target_policy": "solution_v1_eos"},
        "r_sha_2047",
        "p_sha_2047",
        expected_seed=2047,
        expected_target_policy="solution_v1_eos",
    )
    c2_rejected_seed_mismatch = False
    try:
        verify_eval_checkpoint_binding(
            {"seed": 2047, "schedule_sha256": "abc", "enc31_sha256": EXPECTED_ENC31_SHA, "zstar31_sha256": EXPECTED_ZSTAR31_SHA},
            {"seed": 2047, "r_ckpt_sha256": "r_sha_2047", "schedule_sha256": "abc"},
            "r_sha_2047",
            "p_sha_2047",
            expected_seed=2049,
        )
    except ValueError:
        c2_rejected_seed_mismatch = True
    assert c2_rejected_seed_mismatch

    # Also verify Fix #3: resolve_step3_paths does NOT append run_id to checkpoint paths
    dummy_ns = argparse.Namespace(
        work_dir="/home/shoon/cts_e1_s5/results_s7/cc_archive_20261030_step3",
        seed=2049,
        run_id="retry1",
        out_r_ckpt="",
        out_p_ckpt="",
        out_manifest="",
        eval_out_dir="",
        g0_out_json="",
    )
    rp = resolve_step3_paths(dummy_ns)
    assert rp["out_r_ckpt"].name == "bridge_R_seed2049.pt"
    assert rp["out_p_ckpt"].name == "p_const_seed2049.pt"
    assert rp["g0_out_json"].name == "g0_result.json"

    log(
        f"[CHECK-B-OK] delta_at_center={max_abs_delta_at_center:.8f} "
        f"delta_at_init={max_abs_delta_at_init:.6f} "
        f"two_pass_grad_max_diff={two_pass_grad_max_diff:.2e} "
        f"p_const_grad_norms={p_grad_norms} p_const_update_l2={p_update_l2:.6f} c2_binding_guard=True"
    )

    # Check (c): Donor list on actual `dev600` (`results_s7/p6_item_order.json`)
    train_order_path = cc_root / "server_runtime_snapshot" / "configs" / "s7_train_993.json"
    dev_order_path = cc_root / "server_runtime_snapshot" / "results_s7" / "p6_item_order.json"
    assert sha256_file(train_order_path) == EXPECTED_TRAIN_ORDER_SHA
    assert sha256_file(dev_order_path) == EXPECTED_DEV_ORDER_SHA

    tj = json.loads(train_order_path.read_text(encoding="utf-8"))
    dj = json.loads(dev_order_path.read_text(encoding="utf-8"))
    train_ids_993 = [int(x) for x in (tj["indices"] if isinstance(tj, dict) else tj)]
    dev_ids_600 = [int(x) for x in (dj["indices"] if isinstance(dj, dict) else dj)]

    donors_e = build_locked_donor_map(dev_ids_600, shift=1)
    donors_z = build_locked_donor_map(dev_ids_600, shift=1)
    donors_nll = build_locked_donor_map(dev_ids_600, shift=1)
    assert donors_e == donors_z == donors_nll
    assert all(donors_e[q] != q for q in dev_ids_600)
    donor_map_sha = sha256_bytes(json.dumps(donors_e, sort_keys=True, separators=(",", ":")).encode("utf-8"))

    log(
        f"[CHECK-C-OK] dev600_donors=600 self_matches=0 E_Z_NLL_identical=True donor_map_sha256={donor_map_sha[:16]}"
    )

    # Check (d) & (e): `EOS` in `loss_mask`, NLL decomposition, and physical removal of problem tokens
    ao2_manifest_path = ao2_path.with_name("answer_only_v2_manifest.json")
    if not ao2_manifest_path.exists():
        ao2.main()
    ao2_manifest = json.loads(ao2_manifest_path.read_text(encoding="utf-8"))
    assert ao2_manifest["splits"]["train_993_full"]["n_eligible"] == 992
    assert ao2_manifest["splits"]["dev_600_full"]["n_eligible"] == 600
    assert ao2_manifest["splits"]["train_993_full"]["eos_included_in_loss_all_items"] is True
    assert ao2_manifest["splits"]["dev_600_full"]["eos_included_in_loss_all_items"] is True
    assert ao2_manifest["splits"]["train_993_problem_drop_verification"]["all_items_physically_shortened"] is True
    assert ao2_manifest["splits"]["dev_600_problem_drop_verification"]["all_items_physically_shortened"] is True

    with torch.no_grad():
        h_test = lm(x_in_0)
        decomp_test = ao2.compute_answer_and_eos_nll(head, h_test, target_0, box_pos_toy, eos_pos_toy, softcap=softcap_test)
        sum_diff = abs(
            decomp_test["box_plus_eos"]["sum"]
            - (decomp_test["box_only"]["sum"] + decomp_test["eos_only"]["sum"])
        )
        assert sum_diff < 1e-5
        assert decomp_test["box_plus_eos"]["tokens"] == decomp_test["box_only"]["tokens"] + 1
        assert decomp_test["final_logit_softcapping"] == 30.0

    log(
        f"[CHECK-D-E-OK] eos_in_loss_mask=True softcap={decomp_test['final_logit_softcapping']} nll_decomp_sum_err={sum_diff:.2e} "
        f"train992_removed_tokens_median={ao2_manifest['splits']['train_993_problem_drop_verification']['removed_problem_tokens_median']}"
    )

    # Check (f): Balanced 1,500-step `(E, Z)` & problem-drop schedule for seeds 2047, 2049, 2050
    skipped_train_ids = {int(r["id"]) for r in ao2_manifest["splits"]["train_993_full"]["skipped_items"]}
    train_eligible_992 = [q for q in train_ids_993 if q not in skipped_train_ids]
    assert len(train_eligible_992) == 992 and 1011 in skipped_train_ids

    schedules_meta = {}
    full_schedules = {}
    for s in STEP3_SEEDS:
        sch = build_balanced_ez_schedule(train_eligible_992, seed=s, steps=1500, pairs_per_step=2)
        schedules_meta[str(s)] = {k: v for k, v in sch.items() if k != "steps_schedule"}
        full_schedules[str(s)] = sch
        log(
            f"[CHECK-F-SEED-{s}-OK] steps={sch['steps']} E={sch['total_e_exposures']} Z={sch['total_z_exposures']} "
            f"drop_frac={sch['overall_drop_fraction']} visits_range=[{sch['per_item_visits_min']},{sch['per_item_visits_max']}] "
            f"drops_range=[{sch['per_item_drops_min']},{sch['per_item_drops_max']}] sha={sch['schedule_sha256'][:16]}"
        )

    full_sched_path = out_json_path.with_name("step3_schedules_full_2047_2049_2050.json")
    full_sched_path.write_text(json.dumps(full_schedules, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    full_sched_sha = sha256_file(full_sched_path)

    mock_3seed = {
        s: {q: float((q % 5 == 0) + 0.05 * idx) for q in dev_ids_600}
        for idx, s in enumerate(STEP3_SEEDS)
    }
    d7_check = seed_averaged_item_bootstrap(mock_3seed, dev_ids_600, seed=2026, n_boot=10000)
    assert d7_check["n_items"] == 600 and d7_check["n_seeds_averaged_per_item"] == 3

    end_time = datetime.datetime.now(datetime.timezone.utc).isoformat()

    report_payload = {
        "provenance": prov,
        "git_commit": prov["cts_file_git_commit"],
        "script_sha256": prov["cts_file_script_sha256"],
        "config_sha256": prov["cts_file_script_sha256"],
        "g2v9_xattn_sha256": xattn_sha,
        "answer_only_v2_sha256": sha256_file(ao2_path),
        "answer_only_v2_manifest_sha256": sha256_file(ao2_manifest_path),
        "step3_schedules_full_file": full_sched_path.name,
        "step3_schedules_full_sha256": full_sched_sha,
        "pinned_input_sha256": {
            "enc31.pt": EXPECTED_ENC31_SHA,
            "zstar31.pt": EXPECTED_ZSTAR31_SHA,
            "bridge_X5O47.pt": EXPECTED_X5O47_SHA,
            "oracle_latents.pt": EXPECTED_ORACLE_LATENTS_SHA,
            "s7_train_993.json": EXPECTED_TRAIN_ORDER_SHA,
            "p6_item_order.json": EXPECTED_DEV_ORDER_SHA,
            "math_train_prompts_5000.jsonl": EXPECTED_DATA_JSONL_SHA,
            "snapshot_config.json": EXPECTED_SNAPSHOT_CONFIG_SHA,
        },
        "seed": 2026,
        "gpu": "none (CPU contract verification on actual LatentXAttnBridge & datasets)",
        "start_time": start_time,
        "end_time": end_time,
        "scope": "Phase A3 CPU contract verification of D1~D7 + C1/C2/H1/H2/H3/M1/M2/M3/M4 on actual LatentXAttnBridge and train992/dev600 splits; no Gemma server training executed yet",
        "check_a_step0_and_none_vs_raw_zero": {
            "step0_gate0_max_abs_logit_diff": step0_max_abs_diff,
            "open_gate_set_latent_none_max_abs_logit_diff": none_max_abs_diff,
            "open_gate_set_latent_center_max_abs_logit_diff": center_max_abs_diff,
            "open_gate_set_latent_raw_zero_max_abs_logit_diff": raw_zero_max_abs_diff,
            "raw_zero_normalized_equals_neg_center_rms": True,
            "final_logit_softcapping_tested": softcap_test,
        },
        "check_b_p_const_init_and_frozen_r_grad": {
            "center_computation_meta": center_meta,
            "p_const_init_meta_64x2560": p_const_meta,
            "max_abs_delta_when_p_const_equals_center": max_abs_delta_at_center,
            "max_abs_delta_at_d5_noisy_init": max_abs_delta_at_init,
            "two_pass_vs_four_pass_loss_abs_diff": two_pass_loss_diff,
            "two_pass_vs_four_pass_grad_max_abs_diff": two_pass_grad_max_diff,
            "mini_opt_3step_grad_norms": p_grad_norms,
            "mini_opt_3step_losses": p_losses,
            "mini_opt_p_const_update_l2": round(p_update_l2, 8),
            "frozen_lm_sha256_unchanged": (lm_sha_before == lm_sha_after),
            "frozen_bridge_sha256_unchanged": (br_sha_before == br_sha_after),
            "c2_binding_verification_sample": c2_ok,
            "c2_rejected_seed_mismatch": c2_rejected_seed_mismatch,
            "fix3_checkpoint_paths_exclude_run_id": True,
            "l3_batch4_vs_microbatch1_grad_accum4_max_abs_diff": l3_max_abs_diff,
            "l3_batch4_vs_microbatch1_grad_accum4_max_rel_diff": l3_max_rel_diff,
        },
        "check_c_donor_list_dev600": {
            "n_items": len(dev_ids_600),
            "shift": 1,
            "self_matches": 0,
            "bijection": True,
            "identical_across_E_Z_NLL": True,
            "donor_map_sha256": donor_map_sha,
        },
        "check_d_eos_in_loss_and_nll_decomposition": {
            "policy_name": ao2_manifest["policy_name"],
            "eos_token_id": ao2_manifest["eos_token_id"],
            "train_992_eos_in_loss_mask": True,
            "dev_600_eos_in_loss_mask": True,
            "nll_decomposition_box_plus_eos_minus_parts_abs_err": sum_diff,
            "nll_decomposition_sample": decomp_test,
        },
        "check_e_problem_drop_physical_removal": {
            "train_992": ao2_manifest["splits"]["train_993_problem_drop_verification"],
            "dev_600": ao2_manifest["splits"]["dev_600_problem_drop_verification"],
        },
        "check_f_balanced_ez_schedules": schedules_meta,
        "check_d7_seed_averaged_bootstrap": d7_check,
    }

    out_json_path.write_text(json.dumps(report_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    out_log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[STEP3-RGATE-SELFTEST-ALL-OK] json={out_json_path.name} log={out_log_path.name}", flush=True)


def greedy_generate_ids(
    lm: nn.Module,
    head: nn.Module,
    emb: nn.Module,
    prompt_ids: list[int],
    max_new: int = 512,
    softcap: float | None = 30.0,
    ao2_mod=None,
) -> list[int]:
    """Greedy generation matching `xb/g2v9_gen_np.py:19` (KV cache, max_new=512, stop IDs {1, 106}) with M2 FP32 logit softcap."""
    x = torch.tensor(prompt_ids, device=emb.weight.device, dtype=torch.long).unsqueeze(0)
    pli = lm.get_per_layer_inputs(x, None) if hasattr(lm, "get_per_layer_inputs") else None
    out = lm(
        inputs_embeds=emb(x),
        use_cache=True,
        return_dict=True,
        **({"per_layer_inputs": pli} if pli is not None else {}),
    )
    lg = head(out.last_hidden_state[:, -1:, :]).float()
    if ao2_mod is not None and softcap is not None:
        lg = ao2_mod.apply_logit_softcap(lg, softcap)
    nxt = lg.argmax(-1)
    gen = [int(nxt.item())]
    past = out.past_key_values
    while gen[-1] not in EOS_STOP_IDS and len(gen) < max_new:
        tp = lm.get_per_layer_inputs(nxt, None) if hasattr(lm, "get_per_layer_inputs") else None
        out = lm(
            inputs_embeds=emb(nxt),
            past_key_values=past,
            use_cache=True,
            return_dict=True,
            **({"per_layer_inputs": tp} if tp is not None else {}),
        )
        lg = head(out.last_hidden_state[:, -1:, :]).float()
        if ao2_mod is not None and softcap is not None:
            lg = ao2_mod.apply_logit_softcap(lg, softcap)
        nxt = lg.argmax(-1)
        gen.append(int(nxt.item()))
        past = out.past_key_values
    del out, past, lg, nxt, x, pli
    return gen


def evidence_token_contract(item: dict) -> dict:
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
    out = {k: item[k] for k in keys if k in item}
    for extra_k in (
        "solution_positions",
        "final_boxed_positions_in_solution",
        "solution_ids_sha256",
        "solution_text_sha256",
    ):
        if extra_k in item:
            out[extra_k] = item[extra_k]
    return out


def evidence_ao2_token_contract(ao2_item: dict) -> dict:
    """Canonical 12-key `answer_only_v2_token_contract` stored on every NLL record across Arm A, Arm B, Pure, and None."""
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


def build_train_items_for_policy(
    tok,
    records: dict[int, dict],
    train_ids_all: list[int],
    target_policy: str,
    train_subset_policy: str,
    max_train_target_tokens: int,
    ao2_mod,
    sol1_mod=None,
) -> tuple[dict[int, dict], dict[int, dict], list[int], list[int], list[dict]]:
    """Build `(built_full, built_empty, train_992_ids, train_eligible_ids, skipped_items)` for `target_policy` & `train_subset_policy`."""
    if target_policy not in TARGET_POLICIES:
        raise ValueError(f"Unsupported target_policy={target_policy!r}; expected {TARGET_POLICIES}")
    if train_subset_policy not in TRAIN_SUBSET_POLICIES:
        raise ValueError(f"Unsupported train_subset_policy={train_subset_policy!r}; expected {TRAIN_SUBSET_POLICIES}")

    # First identify canonical train_992 (items with valid \boxed{gold}) and Step 3S shared 878-item subset S
    train_992_ids: list[int] = []
    shared_s878_ids: list[int] = []
    ao2_full_map: dict[int, dict] = {}
    ao2_empty_map: dict[int, dict] = {}
    sol1_full_map: dict[int, dict] = {}
    sol1_empty_map: dict[int, dict] = {}
    skipped_items: list[dict] = []

    need_sol1 = True
    if sol1_mod is None:
        raise ValueError("sol1_mod is required for step3s_shared_878")

    for q in train_ids_all:
        bf_ao2 = ao2_mod.build_answer_only_v2_item(
            tok, q, records[q]["prompt"], records[q]["solution"], prompt_mode="full", eos_token_id=int(tok.eos_token_id)
        )
        be_ao2 = ao2_mod.build_answer_only_v2_item(
            tok, q, records[q]["prompt"], records[q]["solution"], prompt_mode="empty", eos_token_id=int(tok.eos_token_id)
        )
        if not bf_ao2.get("eligible") or not be_ao2.get("eligible"):
            skipped_items.append({"id": q, "reason": bf_ao2.get("reason") or be_ao2.get("reason")})
            continue
        train_992_ids.append(q)
        ao2_full_map[q] = bf_ao2
        ao2_empty_map[q] = be_ao2

        if need_sol1:
            assert sol1_mod is not None
            bf_s1 = sol1_mod.build_solution_v1_item(
                tok,
                q,
                records[q]["prompt"],
                records[q]["solution"],
                prompt_mode="full",
                max_target_tokens=int(max_train_target_tokens),
                max_seq_len=2048,
                eos_token_id=int(tok.eos_token_id),
            )
            be_s1 = sol1_mod.build_solution_v1_item(
                tok,
                q,
                records[q]["prompt"],
                records[q]["solution"],
                prompt_mode="empty",
                max_target_tokens=int(max_train_target_tokens),
                max_seq_len=2048,
                eos_token_id=int(tok.eos_token_id),
            )
            if bf_s1.get("eligible") and be_s1.get("eligible"):
                sol1_mod.verify_item_loss_mask_contract(bf_s1)
                sol1_mod.verify_item_loss_mask_contract(be_s1)
                shared_s878_ids.append(q)
                sol1_full_map[q] = bf_s1
                sol1_empty_map[q] = be_s1
            else:
                skipped_items.append(
                    {
                        "id": q,
                        "reason": bf_s1.get("reason") or be_s1.get("reason"),
                        "target_tokens_len": bf_s1.get("target_tokens_len"),
                    }
                )

    train_eligible_ids = list(shared_s878_ids)
    if target_policy == "solution_v1_eos":
        built_full = {q: sol1_full_map[q] for q in train_eligible_ids}
        built_empty = {q: sol1_empty_map[q] for q in train_eligible_ids}
    else:
        built_full = {q: ao2_full_map[q] for q in train_eligible_ids}
        built_empty = {q: ao2_empty_map[q] for q in train_eligible_ids}

    return built_full, built_empty, train_992_ids, train_eligible_ids, skipped_items


def run_server_g0(args: argparse.Namespace) -> None:
    """Phase B Step 3 G0 Pre-Gate: evaluate existing `X5O47` reader + `oracle_latents.pt` on `answer_only_v2_eos` NLL."""
    start_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    t0 = time.time()
    pkg_dir = Path(__file__).resolve().parent
    diag_mod = load_module_from_path("p0_diag", resolve_helper_script(pkg_dir, "p0_x8d47_unmeasured_diag.py"))
    ao2 = load_module_from_path("answer_only_v2", resolve_helper_script(pkg_dir, "answer_only_v2.py"))

    if args.cpu_smoke_test and (not args.allow_cpu or args.device != "cpu"):
        raise ValueError("--cpu_smoke_test is only permitted when --allow_cpu and --device cpu are set")

    source_root = Path(args.source_root).resolve()
    prov = diag_mod.collect_provenance_at_start(source_root, Path(__file__))
    resolved_paths = resolve_step3_paths(args)
    out_path = resolved_paths["g0_out_json"]
    if out_path.exists():
        raise FileExistsError(f"Refusing to overwrite {out_path}")
    os.makedirs(out_path.parent, exist_ok=True)

    gpu_info = diag_mod.verify_and_describe_gpu_uuid(
        args.device,
        allow_cpu=args.allow_cpu,
        claims_path=Path(args.gpu_claims_path).expanduser(),
        job_name="EXE-261030-51-STEP3-G0",
        run_id=f"g0_{args.run_id or 'main'}_{os.getpid()}",
        est_duration="10m",
        host_profile=args.host_profile,
    )

    try:
        sys.path.insert(0, str(source_root))
        sys.path.insert(0, str(source_root / "scripts"))
        xattn_path = source_root / "scripts" / "g2v9_xattn.py"
        if sha256_file(xattn_path) != EXPECTED_G2V9_XATTN_SHA:
            raise ValueError(f"g2v9_xattn.py SHA mismatch: {sha256_file(xattn_path)} != {EXPECTED_G2V9_XATTN_SHA}")
        real_xattn = load_module_from_path("g2v9_xattn", xattn_path)

        from g2v3_m3_full_train import load_tokenizer, DEFAULT_PURE_GEMMA_SNAPSHOT
        from g2v3_m3_eval_latents_v2 import extract_tensor
        from cts.model.gemma_loader import load_gemma4_e4b

        snap_dir = Path(DEFAULT_PURE_GEMMA_SNAPSHOT)
        snap_cfg_sha = sha256_file(snap_dir / "config.json")
        if not args.cpu_smoke_test and snap_cfg_sha != EXPECTED_SNAPSHOT_CONFIG_SHA:
            raise ValueError(f"Snapshot config.json SHA mismatch: {snap_cfg_sha} != {EXPECTED_SNAPSHOT_CONFIG_SHA}")

        dev_order_path = Path(args.dev_items).resolve()
        dev_order_sha = sha256_file(dev_order_path)
        if not args.cpu_smoke_test and dev_order_sha != EXPECTED_DEV_ORDER_SHA:
            raise ValueError("dev600 order SHA mismatch")
        dj = json.loads(dev_order_path.read_text(encoding="utf-8"))
        dev_order = [int(x) for x in (dj["indices"] if isinstance(dj, dict) else dj)]
        donors = build_locked_donor_map(dev_order, shift=1)

        ckpt_path = Path(args.x5o47_ckpt).resolve()
        ckpt_sha = sha256_file(ckpt_path)
        if not args.cpu_smoke_test and ckpt_sha != EXPECTED_X5O47_SHA:
            raise ValueError(f"X5O47 checkpoint SHA mismatch: {ckpt_sha} != {EXPECTED_X5O47_SHA}")
        oracle_path = Path(args.oracle_latents).resolve()
        oracle_sha = sha256_file(oracle_path)
        if not args.cpu_smoke_test and oracle_sha != EXPECTED_ORACLE_LATENTS_SHA:
            raise ValueError(f"oracle_latents.pt SHA mismatch: {oracle_sha} != {EXPECTED_ORACLE_LATENTS_SHA}")
        data_path = Path(args.data).resolve()
        data_sha = sha256_file(data_path)
        if not args.cpu_smoke_test and data_sha != EXPECTED_DATA_JSONL_SHA:
            raise ValueError(f"math_train_prompts_5000.jsonl SHA mismatch: {data_sha} != {EXPECTED_DATA_JSONL_SHA}")

        records = ao2.load_authorized_records(data_path, dev_order)
        tok = load_tokenizer()
        tok_meta = ao2.verify_tokenizer_and_eos(tok, snap_dir, allow_custom_smoke_tok=args.cpu_smoke_test)
        prepared = [
            ao2.build_answer_only_v2_item(
                tok, q, records[q]["prompt"], records[q]["solution"], prompt_mode="full", eos_token_id=int(tok.eos_token_id)
            )
            for q in dev_order
        ]
        if not all(r["eligible"] for r in prepared):
            raise RuntimeError("Unexpected ineligible dev item in G0")

        ck = torch.load(ckpt_path, map_location="cpu", weights_only=True)
        zdict = torch.load(oracle_path, map_location="cpu", weights_only=True)

        gem, _ = load_gemma4_e4b(
            model_id=DEFAULT_PURE_GEMMA_SNAPSHOT,
            device_map=args.device,
            torch_dtype=torch.bfloat16,
            offload_vision_audio=True,
        )
        gpu_info["post_init_bus_verification"] = diag_mod.verify_post_cuda_init_bus_id(gpu_info)
        gem.eval()
        for p in gem.parameters():
            p.requires_grad_(False)
        lm, head, emb = gem.model.language_model, gem.lm_head, gem.model.language_model.embed_tokens
        softcap = ao2.get_final_logit_softcap(gem, lm, head)

        bridge = real_xattn.LatentXAttnBridge(
            [int(x) for x in ck["layers"]],
            d_model=int(ck.get("d_model", 2560)),
            k_latent=int(ck.get("k_latent", 64)),
            n_heads=int(ck.get("n_heads", 8)),
            d_head=int(ck.get("d_head", 64)),
            d_v=int(ck.get("d_v", 64)),
        ).to(args.device).float()
        bridge.load_state_dict(ck["bridge_state"], strict=True)
        bridge.eval()
        for p in bridge.parameters():
            p.requires_grad_(False)

        rows = []
        bridge.attach(lm)
        try:
            with torch.inference_mode():
                for item in prepared:
                    q = int(item["id"])
                    dq = int(donors[q])
                    ids_t = torch.tensor(item["input_ids"], device=emb.weight.device, dtype=torch.long).unsqueeze(0)
                    pli = lm.get_per_layer_inputs(ids_t, None) if hasattr(lm, "get_per_layer_inputs") else None
                    embeds = emb(ids_t)
                    cond_res = {}
                    for cond, lid in [("matched", q), ("shuffled", dq)]:
                        zt = extract_tensor(zdict, lid).float().reshape(64, 2560).to(args.device)
                        bridge.set_latent(zt)
                        out_lm = lm(
                            inputs_embeds=embeds,
                            use_cache=False,
                            return_dict=True,
                            **({"per_layer_inputs": pli} if pli is not None else {}),
                        )
                        cond_res[cond] = ao2.compute_answer_and_eos_nll(
                            head, out_lm.last_hidden_state, ids_t, item["box_positions"], item["eos_position"], softcap=softcap
                        )
                    rows.append({
                        "id": q,
                        "shuffled_donor_id": dq,
                        "token_contract": evidence_token_contract(item),
                        "matched": cond_res["matched"],
                        "shuffled": cond_res["shuffled"],
                        "diff_box_plus_eos": cond_res["matched"]["box_plus_eos"]["mean"] - cond_res["shuffled"]["box_plus_eos"]["mean"],
                        "diff_box_only": cond_res["matched"]["box_only"]["mean"] - cond_res["shuffled"]["box_only"]["mean"],
                        "diff_eos_only": cond_res["matched"]["eos_only"]["mean"] - cond_res["shuffled"]["eos_only"]["mean"],
                    })
        finally:
            bridge.set_latent(None)
            bridge.detach()

        ci_primary = diag_mod.paired_bootstrap_ci([r["diff_box_plus_eos"] for r in rows])
        ci_box = diag_mod.paired_bootstrap_ci([r["diff_box_only"] for r in rows])
        ci_eos = diag_mod.paired_bootstrap_ci([r["diff_eos_only"] for r in rows])
        payload = {
            "provenance": prov,
            "git_commit": prov["cts_file_git_commit"],
            "script_sha256": prov["cts_file_script_sha256"],
            "x5o47_ckpt_sha256": ckpt_sha,
            "oracle_latents_sha256": oracle_sha,
            "dev_order_sha256": dev_order_sha,
            "data_jsonl_sha256": data_sha,
            "tokenizer_verification": tok_meta,
            "final_logit_softcapping": softcap,
            "cpu_smoke_test": bool(args.cpu_smoke_test),
            "gpu": gpu_info,
            "start_time": start_time,
            "end_time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "elapsed_seconds": round(time.time() - t0, 2),
            "rows": rows,
            "dev_order": dev_order,
            "g0_box_plus_eos_matched_minus_shuffled": ci_primary,
            "g0_box_only_matched_minus_shuffled": ci_box,
            "g0_eos_only_matched_minus_shuffled": ci_eos,
            "g0_ci95_upper_below_zero": bool(ci_primary["ci95"][1] < 0.0),
        }
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        if not payload["g0_ci95_upper_below_zero"]:
            raise RuntimeError(f"G0 pre-gate failed: 95% CI upper bound >= 0 ({ci_primary['ci95']})")
        print(f"[G0-OK] ci95={ci_primary['ci95']} out={out_path}", flush=True)
    finally:
        diag_mod.release_gpu_claim(gpu_info)


def run_server_train_r_and_pconst(args: argparse.Namespace) -> None:
    """Phase B Step 3 / Step 3S D1~D5: train Common Reader `R` (1,500 steps) and then `P_const` (1,500 steps) for a given seed."""
    start_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    t0 = time.time()
    pkg_dir = Path(__file__).resolve().parent
    diag_mod = load_module_from_path("p0_diag", resolve_helper_script(pkg_dir, "p0_x8d47_unmeasured_diag.py"))
    ao2_path = resolve_helper_script(pkg_dir, "answer_only_v2.py")
    ao2 = load_module_from_path("answer_only_v2", ao2_path)
    sol1_path = pkg_dir / "solution_v1.py"
    sol1 = load_module_from_path("solution_v1", sol1_path) if sol1_path.exists() else None

    if args.cpu_smoke_test and (not args.allow_cpu or args.device != "cpu"):
        raise ValueError("--cpu_smoke_test is only permitted when --allow_cpu and --device cpu are set")

    source_root = Path(args.source_root).resolve()
    prov = diag_mod.collect_provenance_at_start(source_root, Path(__file__))
    resolved_paths = resolve_step3_paths(args)
    out_r_ckpt = resolved_paths["out_r_ckpt"]
    out_p_ckpt = resolved_paths["out_p_ckpt"]
    out_manifest = resolved_paths["out_manifest"]
    for p in (out_r_ckpt, out_p_ckpt, out_manifest):
        if p.exists():
            raise FileExistsError(f"Refusing to overwrite {p}")

    gpu_info = diag_mod.verify_and_describe_gpu_uuid(
        args.device,
        allow_cpu=args.allow_cpu,
        claims_path=Path(args.gpu_claims_path).expanduser(),
        job_name=f"EXE-STEP3-TRAIN-{args.target_policy}-seed{args.seed}",
        run_id=f"train_{args.target_policy}_seed{args.seed}_{args.run_id or 'main'}_{os.getpid()}",
        est_duration="45m",
        host_profile=args.host_profile,
    )

    try:
        sys.path.insert(0, str(source_root))
        sys.path.insert(0, str(source_root / "scripts"))
        xattn_path = source_root / "scripts" / "g2v9_xattn.py"
        if sha256_file(xattn_path) != EXPECTED_G2V9_XATTN_SHA:
            raise ValueError(f"g2v9_xattn.py SHA mismatch: {sha256_file(xattn_path)} != {EXPECTED_G2V9_XATTN_SHA}")
        real_xattn = load_module_from_path("g2v9_xattn", xattn_path)

        from g2v3_m3_full_train import load_tokenizer, DEFAULT_PURE_GEMMA_SNAPSHOT
        from g2v3_m3_eval_latents_v2 import extract_tensor
        from cts.model.gemma_loader import load_gemma4_e4b

        runtime_meta_start = collect_explicit_runtime_meta({
            "g2v9_xattn": real_xattn,
            "answer_only_v2": ao2,
            "solution_v1": sol1,
            "p0_diag": diag_mod,
        })
        os.makedirs(resolved_paths["work_dir"], exist_ok=True)
        startup_sidecar_path = resolved_paths["work_dir"] / f"child_startup_provenance_train_seed{args.seed}.json"
        startup_sidecar_path.write_text(json.dumps(runtime_meta_start, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

        snap_dir = Path(DEFAULT_PURE_GEMMA_SNAPSHOT)
        snap_cfg_sha = sha256_file(snap_dir / "config.json")
        if not args.cpu_smoke_test and snap_cfg_sha != EXPECTED_SNAPSHOT_CONFIG_SHA:
            raise ValueError(f"Snapshot config.json SHA mismatch: {snap_cfg_sha} != {EXPECTED_SNAPSHOT_CONFIG_SHA}")

        train_order_path = Path(args.train_items).resolve()
        train_order_sha = sha256_file(train_order_path)
        if not args.cpu_smoke_test and train_order_sha != EXPECTED_TRAIN_ORDER_SHA:
            raise ValueError("train993 order SHA mismatch")
        tj = json.loads(train_order_path.read_text(encoding="utf-8"))
        train_ids_all = [int(x) for x in (tj["indices"] if isinstance(tj, dict) else tj)]

        enc31_path = Path(args.enc31_latents).resolve()
        zstar31_path = Path(args.zstar31_latents).resolve()
        enc31_sha = sha256_file(enc31_path)
        zstar31_sha = sha256_file(zstar31_path)
        if not args.cpu_smoke_test:
            if enc31_sha != EXPECTED_ENC31_SHA:
                raise ValueError(f"enc31.pt SHA mismatch: {enc31_sha} != {EXPECTED_ENC31_SHA}")
            if zstar31_sha != EXPECTED_ZSTAR31_SHA:
                raise ValueError(f"zstar31.pt SHA mismatch: {zstar31_sha} != {EXPECTED_ZSTAR31_SHA}")

        data_path = Path(args.data).resolve()
        data_sha = sha256_file(data_path)
        if not args.cpu_smoke_test and data_sha != EXPECTED_DATA_JSONL_SHA:
            raise ValueError(f"math_train_prompts_5000.jsonl SHA mismatch: {data_sha} != {EXPECTED_DATA_JSONL_SHA}")

        records = ao2.load_authorized_records(data_path, train_ids_all)
        tok = load_tokenizer()
        tok_meta = ao2.verify_tokenizer_and_eos(tok, snap_dir, allow_custom_smoke_tok=args.cpu_smoke_test)

        built_full, built_empty, train_992_ids, train_eligible_ids, skipped_items = build_train_items_for_policy(
            tok=tok,
            records=records,
            train_ids_all=train_ids_all,
            target_policy=args.target_policy,
            train_subset_policy=args.train_subset_policy,
            max_train_target_tokens=int(args.max_train_target_tokens),
            ao2_mod=ao2,
            sol1_mod=sol1,
        )

        if not args.cpu_smoke_test:
            if len(train_992_ids) != 992:
                raise RuntimeError(f"Expected 992 train_992 items, got {len(train_992_ids)}")
            if len(train_eligible_ids) != 878:
                raise RuntimeError(f"Expected 878 eligible Step 3S train items in S, got {len(train_eligible_ids)}")
        if len(train_eligible_ids) < 2:
            raise RuntimeError(f"Need >= 2 eligible train items, got {len(train_eligible_ids)}")

        ed_raw = torch.load(enc31_path, map_location="cpu", weights_only=True)
        zd_raw = torch.load(zstar31_path, map_location="cpu", weights_only=True)
        e_dict_992 = {q: extract_tensor(ed_raw, q).float().reshape(64, 2560) for q in train_992_ids}
        z_dict_992 = {q: extract_tensor(zd_raw, q).float().reshape(64, 2560) for q in train_992_ids}
        e_dict = {q: e_dict_992[q] for q in train_eligible_ids}
        z_dict = {q: z_dict_992[q] for q in train_eligible_ids}

        # Per DRAFT-PREREG-STEP3S §2 and DECISION-CC-STEP3S-DRAFT-REV1 §1:
        # `center` and `train_e_mean` are computed over canonical `train992` so Step 3 and both Step 3S arms share the exact same center & P_const init!
        center, center_meta = compute_common_center(e_dict_992, z_dict_992, train_992_ids)
        e_mean = torch.stack([e_dict_992[q] for q in train_992_ids], dim=0).mean(dim=0)
        schedule = build_balanced_ez_schedule(train_eligible_ids, seed=args.seed, steps=args.steps, pairs_per_step=2)

        torch.manual_seed(int(args.seed))
        dev = torch.device(args.device)
        gem, _ = load_gemma4_e4b(
            model_id=DEFAULT_PURE_GEMMA_SNAPSHOT,
            device_map=args.device,
            torch_dtype=torch.bfloat16,
            offload_vision_audio=True,
        )
        gpu_info["post_init_bus_verification"] = diag_mod.verify_post_cuda_init_bus_id(gpu_info)
        gem.eval()
        for p in gem.parameters():
            p.requires_grad_(False)
        lm, head, emb = gem.model.language_model, gem.lm_head, gem.model.language_model.embed_tokens
        softcap = ao2.get_final_logit_softcap(gem, lm, head)
        gemma_sha_before = module_params_sha256(lm)
        lm_head_tied = bool(
            hasattr(head, "weight") and hasattr(emb, "weight") and head.weight.data_ptr() == emb.weight.data_ptr()
        )
        lm_head_sha_before = None if lm_head_tied else module_params_sha256(head)
        grad_ckpt_meta = enable_gemma4_gradient_checkpointing(lm)

        n_lm_layers = len(lm.layers)
        if max(STEP3_LAYERS) >= n_lm_layers:
            raise ValueError(f"STEP3_LAYERS {STEP3_LAYERS} out of range for LM with {n_lm_layers} layers")

        n_heads_br = int(getattr(gem.config, "xattn_n_heads", 8))
        d_head_br = int(getattr(gem.config, "xattn_d_head", 64))
        d_v_br = int(getattr(gem.config, "xattn_d_v", 64))
        bridge = real_xattn.LatentXAttnBridge(
            STEP3_LAYERS, d_model=2560, k_latent=64, n_heads=n_heads_br, d_head=d_head_br, d_v=d_v_br
        ).to(dev).float()
        with torch.no_grad():
            bridge.center.copy_(center.to(dev))
        r_sha_init_before_training = module_params_sha256(bridge)
        r_adapters_sha_init_before_training = module_params_sha256(bridge.adapters)
        reader_init_meta = {
            "seed": int(args.seed),
            "r_params_sha256_init_before_training": r_sha_init_before_training,
            "r_adapters_sha256_init_before_training": r_adapters_sha_init_before_training,
            "layers": list(STEP3_LAYERS),
            "d_model": 2560,
            "k_latent": 64,
            "n_heads": n_heads_br,
            "d_head": d_head_br,
            "d_v": d_v_br,
        }
        optimizer_config = {
            "optimizer": "AdamW",
            "lr": float(args.lr),
            "betas": [0.9, 0.999],
            "eps": 1e-8,
            "weight_decay": 0.01,
            "grad_clip": 1.0,
            "r_accum_visits_per_step": 4,
            "p_const_accum_visits_per_step": 2,
        }
        excluded_length_ids = [int(q) for q in train_992_ids if int(q) not in set(train_eligible_ids)]
        excluded_length_sha256 = ao2.token_hash(excluded_length_ids)
        skipped_items_all_sha256 = ao2.token_hash([int(x["id"]) for x in skipped_items])
        excluded_train_ids_sha256 = excluded_length_sha256
        if not args.cpu_smoke_test:
            if schedule["eligible_train_ids_sha256"] != EXPECTED_STEP3S_ELIGIBLE_IDS_SHA256:
                raise RuntimeError(f"Step 3S eligible_train_ids_sha256 mismatch: {schedule['eligible_train_ids_sha256']}")
            if excluded_length_sha256 != EXPECTED_STEP3S_EXCLUDED_LENGTH_SHA256:
                raise RuntimeError(f"Step 3S excluded_length_sha256 mismatch: {excluded_length_sha256}")
            if skipped_items_all_sha256 != EXPECTED_STEP3S_SKIPPED_ALL_SHA256:
                raise RuntimeError(f"Step 3S skipped_items_all_sha256 mismatch: {skipped_items_all_sha256}")

        # Verify step-0 identity on first train item before training
        first_q = train_eligible_ids[0]
        first_ids = torch.tensor(built_full[first_q]["input_ids"], device=dev, dtype=torch.long).unsqueeze(0)
        with torch.no_grad():
            pli0 = lm.get_per_layer_inputs(first_ids, None) if hasattr(lm, "get_per_layer_inputs") else None
            pure_h0 = lm(inputs_embeds=emb(first_ids), return_dict=True, **({"per_layer_inputs": pli0} if pli0 is not None else {})).last_hidden_state
            pure_lg0 = ao2.apply_logit_softcap(head(pure_h0).float(), softcap)
            bridge.attach(lm)
            bridge.set_latent(e_dict[first_q].to(dev))
            hook_h0 = lm(inputs_embeds=emb(first_ids), return_dict=True, **({"per_layer_inputs": pli0} if pli0 is not None else {})).last_hidden_state
            hook_lg0 = ao2.apply_logit_softcap(head(hook_h0).float(), softcap)
            step0_max_diff = float((pure_lg0 - hook_lg0).abs().max().item())
            if step0_max_diff != 0.0:
                raise RuntimeError(f"Step-0 bridge output differs from pure Gemma: max_abs_diff={step0_max_diff}")
        first_ids = pli0 = pure_h0 = pure_lg0 = hook_h0 = hook_lg0 = None
        if dev.type == "cuda":
            torch.cuda.empty_cache()

        # Phase 1: Train Common Reader R
        bridge.train()
        opt_r = torch.optim.AdamW(bridge.adapters.parameters(), lr=args.lr, weight_decay=0.01)
        r_telemetry = []
        for step_obj in schedule["steps_schedule"]:
            step_idx = int(step_obj["step"])
            opt_r.zero_grad()
            step_loss = 0.0
            step_body_loss = 0.0
            step_eos_loss = 0.0
            step_box_in_sol_loss = 0.0
            for smp in step_obj["batch"]:
                q = int(smp["id"])
                item_rec = built_empty[q] if smp["drop_problem"] else built_full[q]
                z_in = e_dict[q] if smp["latent_cond"] == "E" else z_dict[q]
                bridge.set_latent(z_in.to(dev))

                ids_t = torch.tensor(item_rec["input_ids"], device=dev, dtype=torch.long).unsqueeze(0)
                pli = lm.get_per_layer_inputs(ids_t, None) if hasattr(lm, "get_per_layer_inputs") else None
                out_lm = lm(
                    inputs_embeds=emb(ids_t),
                    return_dict=True,
                    **({"per_layer_inputs": pli} if pli is not None else {}),
                )
                h_last = out_lm.last_hidden_state
                ans_pos = torch.tensor(item_rec["answer_positions"], device=dev, dtype=torch.long)
                logits = ao2.apply_logit_softcap(head(h_last.index_select(1, ans_pos - 1)).float(), softcap)
                targets = ids_t.index_select(1, ans_pos)
                token_losses = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), targets.reshape(-1), reduction="none")
                loss = token_losses.mean() / 4.0
                loss.backward()
                step_loss += float(loss.detach().item())
                step_body_loss += float(token_losses[:-1].mean().detach().item()) / 4.0
                step_eos_loss += float(token_losses[-1].detach().item()) / 4.0
                if args.target_policy == "solution_v1_eos" and "final_boxed_positions_in_solution" in item_rec:
                    first_p = int(item_rec["first_answer_token_pos"])
                    rel_idx = torch.tensor(
                        [int(p) - first_p for p in item_rec["final_boxed_positions_in_solution"]],
                        device=dev,
                        dtype=torch.long,
                    )
                    step_box_in_sol_loss += float(token_losses.index_select(0, rel_idx).mean().detach().item()) / 4.0
                ids_t = pli = out_lm = h_last = ans_pos = logits = targets = token_losses = loss = None
                if dev.type == "cuda" and torch.cuda.memory_reserved() > 17_500_000_000:
                    torch.cuda.empty_cache()

            grad_norm_r = float(torch.nn.utils.clip_grad_norm_(bridge.adapters.parameters(), 1.0).item())
            opt_r.step()
            tel_entry = {
                "step": step_idx,
                "loss_box_plus_eos": round(step_loss, 6),
                "loss_box_only": round(step_body_loss, 6),
                "loss_eos_only": round(step_eos_loss, 6),
                "grad_norm_pre_clip": round(grad_norm_r, 6),
            }
            if args.target_policy == "solution_v1_eos":
                tel_entry["loss_solution_plus_eos"] = round(step_loss, 6)
                tel_entry["loss_solution_only"] = round(step_body_loss, 6)
                tel_entry["loss_final_boxed_in_solution_only"] = round(step_box_in_sol_loss, 6)
            r_telemetry.append(tel_entry)
            if step_idx % 100 == 0 or step_idx == args.steps - 1:
                gates = [round(float(torch.tanh(ad.gate.detach())), 4) for ad in bridge.adapters.values()]
                print(f"[TRAIN-R policy={args.target_policy} seed={args.seed} step={step_idx:4d}] loss={step_loss:.4f} grad={grad_norm_r:.4f} gates={gates}", flush=True)

        import gc
        bridge.set_latent(None)
        ids_t = pli = out_lm = h_last = ans_pos = logits = targets = token_losses = loss = None
        gc.collect()
        if dev.type == "cuda":
            torch.cuda.empty_cache()
        gemma_sha_mid = module_params_sha256(lm)
        lm_head_sha_mid = None if lm_head_tied else module_params_sha256(head)
        if gemma_sha_mid != gemma_sha_before or lm_head_sha_mid != lm_head_sha_before:
            raise RuntimeError("Gemma weights mutated during Common Reader R training")

        bridge.eval()
        for p in bridge.parameters():
            p.requires_grad_(False)
        r_sha_frozen = module_params_sha256(bridge)

        os.makedirs(out_r_ckpt.parent, exist_ok=True)
        torch.save(
            {
                "bridge_state": bridge.state_dict(),
                "layers": STEP3_LAYERS,
                "k_latent": 64,
                "d_model": 2560,
                "n_heads": n_heads_br,
                "d_head": d_head_br,
                "d_v": d_v_br,
                "seed": int(args.seed),
                "steps": int(args.steps),
                "target_policy": args.target_policy,
                "train_subset_policy": args.train_subset_policy,
                "max_train_target_tokens": int(args.max_train_target_tokens),
                "n_eligible_train_items": len(train_eligible_ids),
                "eligible_train_ids_sha256": schedule["eligible_train_ids_sha256"],
                "excluded_train_ids_sha256": excluded_train_ids_sha256,
                "excluded_length_sha256": excluded_length_sha256,
                "skipped_items_all_sha256": skipped_items_all_sha256,
                "reader_init_meta": reader_init_meta,
                "optimizer_config": optimizer_config,
                "center_meta": center_meta,
                "schedule_sha256": schedule["schedule_sha256"],
                "enc31_sha256": enc31_sha,
                "zstar31_sha256": zstar31_sha,
                "train_order_sha256": train_order_sha,
                "data_jsonl_sha256": data_sha,
                "g2v9_xattn_sha256": EXPECTED_G2V9_XATTN_SHA,
                "answer_only_v2_sha256": sha256_file(ao2_path),
                "solution_v1_sha256": sha256_file(sol1_path) if sol1_path.exists() else None,
                "final_logit_softcapping": softcap,
            },
            out_r_ckpt,
        )
        r_ckpt_sha = sha256_file(out_r_ckpt)

        # Phase 2: Optimize D5 `P_const` (64x2560 FP32) with R frozen (2-pass `/ 2.0` weight)
        p_const_cpu, p_const_init_meta = init_p_const_parameter(e_mean, center, seed=args.seed)
        p_const = nn.Parameter(p_const_cpu.detach().to(dev).float())
        center_dev = center.to(dev).float()
        opt_p = torch.optim.AdamW([p_const], lr=args.lr, weight_decay=0.01)
        p_telemetry = []

        for step_obj in schedule["steps_schedule"]:
            step_idx = int(step_obj["step"])
            opt_p.zero_grad()
            step_loss_p = 0.0
            unique_pair_visits = (step_obj["batch"][0], step_obj["batch"][2])
            for smp in unique_pair_visits:
                q = int(smp["id"])
                item_rec = built_empty[q] if smp["drop_problem"] else built_full[q]
                set_bridge_latent(bridge, p_const, real_xattn.rms_norm, allow_grad=True)

                ids_t = torch.tensor(item_rec["input_ids"], device=dev, dtype=torch.long).unsqueeze(0)
                pli = lm.get_per_layer_inputs(ids_t, None) if hasattr(lm, "get_per_layer_inputs") else None
                out_lm = lm(
                    inputs_embeds=emb(ids_t),
                    return_dict=True,
                    **({"per_layer_inputs": pli} if pli is not None else {}),
                )
                h_last = out_lm.last_hidden_state
                ans_pos = torch.tensor(item_rec["answer_positions"], device=dev, dtype=torch.long)
                logits = ao2.apply_logit_softcap(head(h_last.index_select(1, ans_pos - 1)).float(), softcap)
                targets = ids_t.index_select(1, ans_pos)
                loss_p = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), targets.reshape(-1), reduction="mean") / 2.0
                loss_p.backward()
                step_loss_p += float(loss_p.detach().item())
                ids_t = pli = out_lm = h_last = ans_pos = logits = targets = loss_p = None
                if dev.type == "cuda" and torch.cuda.memory_reserved() > 17_500_000_000:
                    torch.cuda.empty_cache()

            grad_norm_p = float(torch.nn.utils.clip_grad_norm_([p_const], 1.0).item())
            opt_p.step()
            with torch.no_grad():
                p_l2 = float(torch.linalg.vector_norm(p_const.detach().double()).item())
                p_diff_ctr_l2 = float(torch.linalg.vector_norm((p_const.detach() - center_dev).double()).item())
            p_tel_entry = {
                "step": step_idx,
                "loss_box_plus_eos": round(step_loss_p, 6),
                "grad_norm_pre_clip": round(grad_norm_p, 6),
                "p_const_l2_norm": round(p_l2, 6),
                "p_const_diff_from_center_l2_norm": round(p_diff_ctr_l2, 6),
            }
            if args.target_policy == "solution_v1_eos":
                p_tel_entry["loss_solution_plus_eos"] = round(step_loss_p, 6)
            p_telemetry.append(p_tel_entry)
            if step_idx % 100 == 0 or step_idx == args.steps - 1:
                print(
                    f"[TRAIN-P_CONST policy={args.target_policy} seed={args.seed} step={step_idx:4d}] loss={step_loss_p:.4f} grad={grad_norm_p:.4f} "
                    f"||P||={p_l2:.4f} ||P-ctr||={p_diff_ctr_l2:.4f}",
                    flush=True,
                )

        bridge.set_latent(None)
        bridge.detach()
        ids_t = pli = out_lm = h_last = ans_pos = logits = targets = loss_p = None
        gc.collect()
        if dev.type == "cuda":
            torch.cuda.empty_cache()

        gemma_sha_after = module_params_sha256(lm)
        lm_head_sha_after = None if lm_head_tied else module_params_sha256(head)
        r_sha_after = module_params_sha256(bridge)
        if gemma_sha_after != gemma_sha_before or lm_head_sha_after != lm_head_sha_before:
            raise RuntimeError("Gemma weights mutated during P_const training")
        if r_sha_after != r_sha_frozen:
            raise RuntimeError("Frozen R bridge weights mutated during P_const training")

        torch.save(
            {
                "p_const": p_const.detach().cpu().float(),
                "seed": int(args.seed),
                "steps": int(args.steps),
                "target_policy": args.target_policy,
                "train_subset_policy": args.train_subset_policy,
                "max_train_target_tokens": int(args.max_train_target_tokens),
                "n_eligible_train_items": len(train_eligible_ids),
                "eligible_train_ids_sha256": schedule["eligible_train_ids_sha256"],
                "excluded_train_ids_sha256": excluded_train_ids_sha256,
                "excluded_length_sha256": excluded_length_sha256,
                "skipped_items_all_sha256": skipped_items_all_sha256,
                "r_ckpt_sha256": r_ckpt_sha,
                "p_const_init_meta": p_const_init_meta,
                "p_const_final_sha256": tensor_sha256(p_const),
                "p_const_final_l2_norm": round(float(torch.linalg.vector_norm(p_const.detach().double()).item()), 6),
                "p_const_final_diff_from_center_l2_norm": round(float(torch.linalg.vector_norm((p_const.detach() - center_dev).double()).item()), 6),
                "schedule_sha256": schedule["schedule_sha256"],
                "enc31_sha256": enc31_sha,
                "zstar31_sha256": zstar31_sha,
                "final_logit_softcapping": softcap,
            },
            out_p_ckpt,
        )

        runtime_meta_end = collect_explicit_runtime_meta({
            "g2v9_xattn": real_xattn,
            "answer_only_v2": ao2,
            "solution_v1": sol1,
            "p0_diag": diag_mod,
        }, grad_ckpt_meta=grad_ckpt_meta)
        if runtime_meta_start["runtime_loaded_modules"] != runtime_meta_end["runtime_loaded_modules"]:
            raise RuntimeError("Loaded module files changed on disk during training")
        manifest = {
            "provenance": prov,
            "sitecustomize_loaded": runtime_meta_end["sitecustomize_loaded"],
            "usercustomize_loaded": runtime_meta_end["usercustomize_loaded"],
            "sys_flags": runtime_meta_end["sys_flags"],
            "site_status": runtime_meta_end["site_status"],
            "p_core_pin_info": runtime_meta_end["p_core_pin_info"],
            "oom_and_memory_config": runtime_meta_end["oom_and_memory_config"],
            "runtime_loaded_modules_at_start": runtime_meta_start["runtime_loaded_modules"],
            "runtime_loaded_modules": runtime_meta_end["runtime_loaded_modules"],
            "runtime_loaded_modules_unchanged": True,
            "git_commit": prov["cts_file_git_commit"],
            "script_sha256": prov["cts_file_script_sha256"],
            "seed": int(args.seed),
            "steps": int(args.steps),
            "target_policy": args.target_policy,
            "train_subset_policy": args.train_subset_policy,
            "max_train_target_tokens": int(args.max_train_target_tokens),
            "n_eligible_train_items": len(train_eligible_ids),
            "eligible_train_ids_sha256": schedule["eligible_train_ids_sha256"],
            "excluded_train_ids_sha256": excluded_train_ids_sha256,
            "excluded_length_sha256": excluded_length_sha256,
            "skipped_items_all_sha256": skipped_items_all_sha256,
            "skipped_train_items_count": len(skipped_items),
            "skipped_train_items": skipped_items,
            "reader_init_meta": reader_init_meta,
            "optimizer_config": optimizer_config,
            "tokenizer_verification": tok_meta,
            "final_logit_softcapping": softcap,
            "cpu_smoke_test": bool(args.cpu_smoke_test),
            "gpu": gpu_info,
            "start_time": start_time,
            "end_time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "elapsed_seconds": round(time.time() - t0, 2),
            "input_sha256": {
                "enc31.pt": enc31_sha,
                "zstar31.pt": zstar31_sha,
                "s7_train_993.json": train_order_sha,
                "math_train_prompts_5000.jsonl": data_sha,
                "g2v9_xattn.py": EXPECTED_G2V9_XATTN_SHA,
                "answer_only_v2.py": sha256_file(ao2_path),
                "solution_v1.py": sha256_file(sol1_path) if sol1_path.exists() else None,
                "snapshot_config.json": snap_cfg_sha,
            },
            "gemma_params_sha256_before": gemma_sha_before,
            "gemma_params_sha256_after": gemma_sha_after,
            "lm_head_tied": lm_head_tied,
            "lm_head_params_sha256_before": lm_head_sha_before,
            "lm_head_params_sha256_after": lm_head_sha_after,
            "gemma_unchanged": True,
            "r_params_sha256_frozen": r_sha_frozen,
            "r_params_sha256_after_p_const": r_sha_after,
            "r_unchanged_during_p_const": True,
            "step0_pure_identity_max_abs_diff": step0_max_diff,
            "center_meta": center_meta,
            "p_const_init_meta": p_const_init_meta,
            "schedule_summary": {k: v for k, v in schedule.items() if k != "steps_schedule"},
            "r_ckpt_path": str(out_r_ckpt),
            "r_ckpt_sha256": r_ckpt_sha,
            "p_const_ckpt_path": str(out_p_ckpt),
            "p_const_ckpt_sha256": sha256_file(out_p_ckpt),
            "r_telemetry": r_telemetry,
            "p_const_telemetry": p_telemetry,
        }
        out_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"[TRAIN-R-AND-PCONST-DONE] policy={args.target_policy} seed={args.seed} r={out_r_ckpt} p={out_p_ckpt}", flush=True)
    finally:
        diag_mod.release_gpu_claim(gpu_info)


def run_server_eval_rows(args: argparse.Namespace) -> None:
    """Phase B Step 3 / Step 3S Evaluation on `dev600` (Generation + Conditional NLL)."""
    start_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    t0 = time.time()
    pkg_dir = Path(__file__).resolve().parent
    diag_mod = load_module_from_path("p0_diag", resolve_helper_script(pkg_dir, "p0_x8d47_unmeasured_diag.py"))
    ao2_path = resolve_helper_script(pkg_dir, "answer_only_v2.py")
    ao2 = load_module_from_path("answer_only_v2", ao2_path)
    try:
        sol1_path = resolve_helper_script(pkg_dir, "solution_v1.py")
    except FileNotFoundError:
        sol1_path = pkg_dir / "solution_v1.py"
    sol1 = load_module_from_path("solution_v1", sol1_path) if sol1_path.exists() else None
    if args.target_policy == "solution_v1_eos" and sol1 is None:
        raise FileNotFoundError(f"solution_v1.py is required in {pkg_dir} when --target_policy=solution_v1_eos")

    eval_phase = getattr(args, "eval_phase", "both")
    if eval_phase not in ("nll_only", "generation_only", "both"):
        raise ValueError(f"Unsupported --eval_phase={eval_phase!r}; expected nll_only, generation_only, or both")

    if args.cpu_smoke_test and (not args.allow_cpu or args.device != "cpu"):
        raise ValueError("--cpu_smoke_test is only permitted when --allow_cpu and --device cpu are set")

    source_root = Path(args.source_root).resolve()
    prov = diag_mod.collect_provenance_at_start(source_root, Path(__file__))
    resolved_paths = resolve_step3_paths(args)
    r_ckpt_path = resolved_paths["out_r_ckpt"]
    p_ckpt_path = resolved_paths["out_p_ckpt"]
    out_dir = resolved_paths["eval_out_dir"]
    os.makedirs(out_dir, exist_ok=True)

    selected_rows = select_eval_rows(args.rows, args.eval_pure, seed=int(args.seed), target_policy=args.target_policy)
    rows_2to6_set = set(EXE53_ALLOWED_ROWS_2TO6)
    has_bind_nll = bool(getattr(args, "bind_nll_manifest_json", "").strip())
    if eval_phase == "nll_only" or has_bind_nll:
        disallowed = [r[0] for r in selected_rows if r[0] not in rows_2to6_set]
        if not selected_rows or disallowed:
            raise ValueError(
                f"Phase {eval_phase!r} / NLL binding only permits rows in {list(EXE53_ALLOWED_ROWS_2TO6)}, got {[r[0] for r in selected_rows]}"
            )
    elif eval_phase == "generation_only":
        allowed_gen_only = rows_2to6_set | {"row1_pure"}
        disallowed = [r[0] for r in selected_rows if r[0] not in allowed_gen_only]
        if not selected_rows or disallowed:
            raise ValueError(
                f"Phase {eval_phase!r} only permits rows in {sorted(allowed_gen_only)}, got {[r[0] for r in selected_rows]}"
            )
    if eval_phase == "generation_only" and args.prompt_mode == "empty" and not has_bind_nll:
        raise ValueError("--bind_nll_manifest_json is required when --eval_phase=generation_only and --prompt_mode=empty")
    rows_tag = (
        "all"
        if len(selected_rows) == len(ALL_ROW_SPECS)
        else (
            "seed_rows"
            if len(selected_rows) == 7 and selected_rows[0][0] != "row1_pure"
            else (
                "step3s_auto"
                if (args.rows or "").strip() == "step3s_auto"
                else (
                    "rows2to6"
                    if {r[0] for r in selected_rows} == rows_2to6_set and len(selected_rows) == 5
                    else "_".join(r[0] for r in selected_rows)
                )
            )
        )
    )
    suffix = f"_{args.run_id.strip()}" if getattr(args, "run_id", "").strip() else ""
    eval_manifest_path = out_dir / f"eval_manifest_seed{args.seed}_{args.prompt_mode}_{rows_tag}{suffix}.json"
    if eval_manifest_path.exists():
        raise FileExistsError(f"Refusing to overwrite {eval_manifest_path}")

    gpu_info = diag_mod.verify_and_describe_gpu_uuid(
        args.device,
        allow_cpu=args.allow_cpu,
        claims_path=Path(args.gpu_claims_path).expanduser(),
        job_name=f"EXE-STEP3-EVAL-{args.target_policy}-seed{args.seed}-{args.prompt_mode}-{rows_tag}",
        run_id=f"eval_{args.target_policy}_seed{args.seed}_{args.prompt_mode}_{rows_tag}_{args.run_id or 'main'}_{os.getpid()}",
        est_duration="40m",
        host_profile=args.host_profile,
    )

    try:
        sys.path.insert(0, str(source_root))
        sys.path.insert(0, str(source_root / "scripts"))
        xattn_path = source_root / "scripts" / "g2v9_xattn.py"
        if sha256_file(xattn_path) != EXPECTED_G2V9_XATTN_SHA:
            raise ValueError("g2v9_xattn.py SHA mismatch")
        real_xattn = load_module_from_path("g2v9_xattn", xattn_path)

        from g2v3_m3_full_train import load_tokenizer, DEFAULT_PURE_GEMMA_SNAPSHOT
        from g2v3_m3_eval_latents_v2 import extract_tensor
        from cts.model.gemma_loader import load_gemma4_e4b

        runtime_meta_start = collect_explicit_runtime_meta({
            "g2v9_xattn": real_xattn,
            "answer_only_v2": ao2,
            "solution_v1": sol1,
            "p0_diag": diag_mod,
        })
        os.makedirs(out_dir, exist_ok=True)
        startup_sidecar_path = out_dir / f"child_startup_provenance_eval_seed{args.seed}_{args.prompt_mode}_{rows_tag}{suffix}.json"
        startup_sidecar_path.write_text(json.dumps(runtime_meta_start, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

        snap_dir = Path(DEFAULT_PURE_GEMMA_SNAPSHOT)
        snap_cfg_sha = sha256_file(snap_dir / "config.json")
        if not args.cpu_smoke_test and snap_cfg_sha != EXPECTED_SNAPSHOT_CONFIG_SHA:
            raise ValueError(f"Snapshot config.json SHA mismatch: {snap_cfg_sha} != {EXPECTED_SNAPSHOT_CONFIG_SHA}")

        eval_ids_arg = getattr(args, "eval_ids_json", "").strip()
        dev_order_path = Path(eval_ids_arg if eval_ids_arg else args.dev_items).resolve()
        dev_order_sha = sha256_file(dev_order_path)
        is_custom_eval_ids = bool(eval_ids_arg) and (dev_order_sha != EXPECTED_DEV_ORDER_SHA)
        if not args.cpu_smoke_test and not is_custom_eval_ids and dev_order_sha != EXPECTED_DEV_ORDER_SHA:
            raise ValueError("dev600 order SHA mismatch")
        dj = json.loads(dev_order_path.read_text(encoding="utf-8"))
        dev_order = [int(x) for x in (dj["indices"] if isinstance(dj, dict) else dj)]
        donors = build_locked_donor_map(dev_order, shift=1)

        needs_bridge = any(attach_bridge for _, attach_bridge, _ in selected_rows)
        needs_e_latents = any(lm_mode in ("E_matched", "E_shuffled") for _, _, lm_mode in selected_rows)
        needs_z_latents = any(lm_mode in ("Z_matched", "Z_shuffled") for _, _, lm_mode in selected_rows)

        data_path = Path(args.data).resolve()
        data_sha = sha256_file(data_path)
        if not args.cpu_smoke_test and data_sha != EXPECTED_DATA_JSONL_SHA:
            raise ValueError(f"math_train_prompts_5000.jsonl SHA mismatch: {data_sha} != {EXPECTED_DATA_JSONL_SHA}")

        if needs_bridge:
            enc_arg = getattr(args, "enc_latents", "").strip() or args.enc31_latents
            zstar_arg = getattr(args, "zstar_latents", "").strip() or args.zstar31_latents
            is_cpu_order_only_flag = bool(getattr(args, "cpu_eval_order_prefix_check_json", "").strip())
            load_e_for_z_guard = bool(needs_z_latents and not is_cpu_order_only_flag)
            enc31_path = Path(enc_arg).resolve() if (needs_e_latents or load_e_for_z_guard or (Path(enc_arg).exists() and not is_custom_eval_ids)) else None
            zstar31_path = Path(zstar_arg).resolve() if (needs_z_latents or (Path(zstar_arg).exists() and not is_custom_eval_ids)) else None
            enc31_sha = sha256_file(enc31_path) if (enc31_path is not None and enc31_path.exists()) else None
            zstar31_sha = sha256_file(zstar31_path) if (zstar31_path is not None and zstar31_path.exists()) else None
            if not args.cpu_smoke_test and not is_custom_eval_ids:
                if enc31_sha != EXPECTED_ENC31_SHA:
                    raise ValueError(f"enc31.pt SHA mismatch: {enc31_sha} != {EXPECTED_ENC31_SHA}")
                if zstar31_sha != EXPECTED_ZSTAR31_SHA:
                    raise ValueError(f"zstar31.pt SHA mismatch: {zstar31_sha} != {EXPECTED_ZSTAR31_SHA}")

            r_ckpt_sha = sha256_file(r_ckpt_path)
            p_ckpt_sha = sha256_file(p_ckpt_path)
            if not args.cpu_smoke_test and args.target_policy == "solution_v1_eos" and int(args.seed) in EXPECTED_EXE54R_ARMB_CKPT_SHAS:
                exp_r_sha, exp_p_sha = EXPECTED_EXE54R_ARMB_CKPT_SHAS[int(args.seed)]
                if r_ckpt_sha != exp_r_sha or p_ckpt_sha != exp_p_sha:
                    raise ValueError(
                        f"EXE-54R Arm B checkpoint SHA mismatch against EXE-53 STATUS-4 Table 3 for seed {args.seed}: "
                        f"got ({r_ckpt_sha}, {p_ckpt_sha}) != expected ({exp_r_sha}, {exp_p_sha})"
                    )
            r_ck = torch.load(r_ckpt_path, map_location="cpu", weights_only=True)
            p_ck = torch.load(p_ckpt_path, map_location="cpu", weights_only=True)
            c2_binding = verify_eval_checkpoint_binding(
                r_ck,
                p_ck,
                r_ckpt_sha,
                p_ckpt_sha,
                expected_seed=int(args.seed),
                expected_enc31_sha=enc31_sha if args.cpu_smoke_test else EXPECTED_ENC31_SHA,
                expected_zstar31_sha=zstar31_sha if args.cpu_smoke_test else EXPECTED_ZSTAR31_SHA,
                expected_target_policy=args.target_policy,
            )
            # Locate and bind unambiguous train_manifest for this seed (Fix 2)
            tm_arg = getattr(args, "train_manifest_json", "").strip()
            if tm_arg:
                tm_path = Path(tm_arg).resolve()
                if not tm_path.exists():
                    raise FileNotFoundError(f"Explicit --train_manifest_json not found: {tm_path}")
            else:
                tm_cands = sorted(resolved_paths["work_dir"].glob(f"train_manifest_seed{args.seed}*.json"))
                if len(tm_cands) > 1:
                    tm_shas = {sha256_file(p) for p in tm_cands}
                    if len(tm_shas) > 1:
                        raise ValueError(
                            f"Ambiguous multiple train_manifest_seed{args.seed}*.json files with distinct SHA256s in {resolved_paths['work_dir']}: "
                            f"{[p.name for p in tm_cands]}"
                        )
                tm_path = tm_cands[0] if tm_cands else None
            if tm_path is not None and tm_path.exists():
                train_manifest_sha = sha256_file(tm_path)
                tm_obj = json.loads(tm_path.read_text(encoding="utf-8"))
                if int(tm_obj.get("seed", -1)) != int(args.seed):
                    raise ValueError(f"train_manifest seed={tm_obj.get('seed')} != expected seed={args.seed}")
                if tm_obj.get("r_ckpt_sha256") != r_ckpt_sha:
                    raise ValueError(f"train_manifest r_ckpt_sha256={tm_obj.get('r_ckpt_sha256')} != actual {r_ckpt_sha}")
                if tm_obj.get("p_const_ckpt_sha256") != p_ckpt_sha:
                    raise ValueError(f"train_manifest p_const_ckpt_sha256={tm_obj.get('p_const_ckpt_sha256')} != actual {p_ckpt_sha}")
                train_manifest_path_str = str(tm_path)
            else:
                train_manifest_sha = None
                train_manifest_path_str = None

            p_const_tensor = p_ck["p_const"].detach().float().reshape(64, 2560).cpu().contiguous()
            if needs_e_latents or load_e_for_z_guard or (enc31_path is not None and enc31_path.exists() and not is_custom_eval_ids):
                assert enc31_path is not None
                ed_raw = torch.load(enc31_path, map_location="cpu", weights_only=False)
                e_raw_q_ids, e_has_synthetic_flag = extract_raw_q_keys_and_synthetic_flag(ed_raw)
                e_dev_dict = {q: extract_tensor(ed_raw, q).detach().float().reshape(64, 2560).cpu().contiguous() for q in dev_order}
                del ed_raw
            else:
                e_raw_q_ids, e_has_synthetic_flag = None, False
                e_dev_dict = None
            if needs_z_latents or (zstar31_path is not None and zstar31_path.exists() and not is_custom_eval_ids):
                assert zstar31_path is not None
                zd_raw = torch.load(zstar31_path, map_location="cpu", weights_only=False)
                z_raw_q_ids, z_has_synthetic_flag = extract_raw_q_keys_and_synthetic_flag(zd_raw)
                z_dev_dict = {q: extract_tensor(zd_raw, q).detach().float().reshape(64, 2560).cpu().contiguous() for q in dev_order}
                z_src_dev_dict = {
                    q: zd_raw[f"q{q:04d}"]["z_src"].detach().float().reshape(64, 2560).cpu().contiguous()
                    for q in dev_order
                    if isinstance(zd_raw, dict) and isinstance(zd_raw.get(f"q{q:04d}"), dict) and isinstance(zd_raw[f"q{q:04d}"].get("z_src"), torch.Tensor)
                }
                del zd_raw
            else:
                z_raw_q_ids, z_has_synthetic_flag = None, False
                z_dev_dict = None
                z_src_dev_dict = None
            gc.collect()
        else:
            enc31_sha = None
            zstar31_sha = None
            r_ckpt_sha = None
            p_ckpt_sha = None
            r_ck = None
            p_ck = None
            c2_binding = {"pure_only_mode": True, "bridge_attached": False}
            train_manifest_sha = None
            train_manifest_path_str = None
            p_const_tensor = None
            e_raw_q_ids, e_has_synthetic_flag = None, False
            z_raw_q_ids, z_has_synthetic_flag = None, False
            e_dev_dict = None
            z_dev_dict = None
            z_src_dev_dict = None

        records = ao2.load_authorized_records(data_path, dev_order)
        tok = load_tokenizer()
        tok_meta = ao2.verify_tokenizer_and_eos(tok, snap_dir, allow_custom_smoke_tok=args.cpu_smoke_test)
        prepared_ao2 = {
            q: ao2.build_answer_only_v2_item(
                tok, q, records[q]["prompt"], records[q]["solution"], prompt_mode=args.prompt_mode, max_seq_len=4096, eos_token_id=int(tok.eos_token_id)
            )
            for q in dev_order
        }
        ao2_target_contract_sha256 = sha256_bytes(
            json.dumps(
                {str(q): evidence_ao2_token_contract(prepared_ao2[q]) for q in dev_order},
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        )
        prompt_ids_contract_sha256 = sha256_bytes(
            json.dumps(
                {str(q): str(prepared_ao2[q]["prefix_ids_sha256"]) for q in dev_order},
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        )
        if not args.cpu_smoke_test and not is_custom_eval_ids and args.prompt_mode == "full":
            if ao2_target_contract_sha256 != EXPECTED_DEV_AO2_TARGET_CONTRACT_SHA256:
                raise RuntimeError(
                    f"dev600 ao2_target_contract_sha256 mismatch: {ao2_target_contract_sha256} != {EXPECTED_DEV_AO2_TARGET_CONTRACT_SHA256}"
                )
            if prompt_ids_contract_sha256 != EXPECTED_DEV_PROMPT_IDS_CONTRACT_SHA256:
                raise RuntimeError(
                    f"dev600 prompt_ids_contract_sha256 mismatch: {prompt_ids_contract_sha256} != {EXPECTED_DEV_PROMPT_IDS_CONTRACT_SHA256}"
                )
        prepared_ao2_full = {
            q: ao2.build_answer_only_v2_item(
                tok, q, records[q]["prompt"], records[q]["solution"], prompt_mode="full", max_seq_len=4096, eos_token_id=int(tok.eos_token_id)
            )
            for q in dev_order
        }
        if args.target_policy == "solution_v1_eos":
            assert sol1 is not None
            prepared_sol1 = {
                q: sol1.build_solution_v1_item(
                    tok,
                    q,
                    records[q]["prompt"],
                    records[q]["solution"],
                    prompt_mode=args.prompt_mode,
                    max_target_tokens=None,
                    max_seq_len=4096,
                    eos_token_id=int(tok.eos_token_id),
                )
                for q in dev_order
            }
            prepared_sol1_full = {
                q: sol1.build_solution_v1_item(
                    tok,
                    q,
                    records[q]["prompt"],
                    records[q]["solution"],
                    prompt_mode="full",
                    max_target_tokens=None,
                    max_seq_len=4096,
                    eos_token_id=int(tok.eos_token_id),
                )
                for q in dev_order
            }
            for q in dev_order:
                if not prepared_sol1[q].get("eligible"):
                    raise RuntimeError(f"Dev item {q} unexpectedly ineligible under solution_v1_eos: {prepared_sol1[q].get('reason')}")
                sol1.verify_item_loss_mask_contract(prepared_sol1[q])
                if prepared_sol1[q]["prefix_ids_sha256"] != prepared_ao2[q]["prefix_ids_sha256"]:
                    raise RuntimeError(f"Prefix SHA mismatch between solution_v1 and answer_only_v2 on dev item {q}")
            prepared = prepared_sol1
        else:
            prepared_sol1 = None
            prepared_sol1_full = None
            prepared = prepared_ao2

        donor_map_sha256 = sha256_bytes(json.dumps(donors, sort_keys=True, separators=(",", ":")).encode("utf-8"))
        item_problem_removal_meta: dict[int, dict] = {}
        for q in dev_order:
            cur_p_len = int(prepared[q]["first_answer_token_pos"])
            full_p_len = int(prepared_ao2_full[q]["first_answer_token_pos"])
            rem_len = full_p_len - cur_p_len
            if args.prompt_mode == "empty":
                if rem_len <= 0:
                    raise RuntimeError(f"Item {q} not physically shortened in empty mode: full={full_p_len}, empty={cur_p_len}")
                if prepared_ao2[q]["answer_ids_sha256"] != prepared_ao2_full[q]["answer_ids_sha256"]:
                    raise RuntimeError(f"answer_ids_sha256 mutated on item {q}")
                if [p + rem_len for p in prepared_ao2[q]["box_positions"]] != prepared_ao2_full[q]["box_positions"]:
                    raise RuntimeError(f"ao2 box_positions shift mismatch on item {q}")
                if int(prepared_ao2[q]["eos_position"]) + rem_len != int(prepared_ao2_full[q]["eos_position"]):
                    raise RuntimeError(f"ao2 eos_position shift mismatch on item {q}")
                if [p + rem_len for p in prepared_ao2[q]["answer_positions"]] != prepared_ao2_full[q]["answer_positions"]:
                    raise RuntimeError(f"answer_positions shift mismatch on item {q}")
                if [p + rem_len for p in prepared_ao2[q]["causal_logit_positions"]] != prepared_ao2_full[q]["causal_logit_positions"]:
                    raise RuntimeError(f"causal_logit_positions shift mismatch on item {q}")
                if prepared_sol1 is not None and prepared_sol1_full is not None:
                    if prepared_sol1[q]["solution_ids_sha256"] != prepared_sol1_full[q]["solution_ids_sha256"]:
                        raise RuntimeError(f"solution_ids_sha256 mutated on item {q}")
                    if [p + rem_len for p in prepared_sol1[q]["solution_positions"]] != prepared_sol1_full[q]["solution_positions"]:
                        raise RuntimeError(f"solution_positions shift mismatch on item {q}")
                    if [p + rem_len for p in prepared_sol1[q]["final_boxed_positions_in_solution"]] != prepared_sol1_full[q]["final_boxed_positions_in_solution"]:
                        raise RuntimeError(f"final_boxed_positions_in_solution shift mismatch on item {q}")
                    if int(prepared_sol1[q]["eos_position"]) + rem_len != int(prepared_sol1_full[q]["eos_position"]):
                        raise RuntimeError(f"sol1 eos_position shift mismatch on item {q}")
                    if [p + rem_len for p in prepared_sol1[q]["answer_positions"]] != prepared_sol1_full[q]["answer_positions"]:
                        raise RuntimeError(f"sol1 answer_positions shift mismatch on item {q}")
                    if [p + rem_len for p in prepared_sol1[q]["causal_logit_positions"]] != prepared_sol1_full[q]["causal_logit_positions"]:
                        raise RuntimeError(f"sol1 causal_logit_positions shift mismatch on item {q}")
            item_problem_removal_meta[q] = {
                "prefix_tokens_len": cur_p_len,
                "full_prefix_tokens_len": full_p_len,
                "removed_problem_tokens_len": rem_len,
                "problem_tokens_physically_removed": bool(args.prompt_mode == "empty" and rem_len > 0),
                "prefix_ids_sha256": str(prepared[q]["prefix_ids_sha256"]),
            }
        if args.prompt_mode == "empty":
            unique_empty_prefix_shas = {m["prefix_ids_sha256"] for m in item_problem_removal_meta.values()}
            if len(unique_empty_prefix_shas) != 1:
                raise RuntimeError(
                    f"Expected exactly 1 unique empty prefix_ids_sha256 across dev600, got {len(unique_empty_prefix_shas)}"
                )

        # Pre-model-load NLL-to-generation binding verification (Codex `1cb0191` §2)
        pre_nll_binding = verify_nll_to_generation_phase_binding_pre_gen(
            bind_nll_man_arg=getattr(args, "bind_nll_manifest_json", ""),
            eval_phase=eval_phase,
            selected_rows=selected_rows,
            seed=int(args.seed),
            target_policy=args.target_policy,
            prompt_mode=args.prompt_mode,
            r_ckpt_sha=r_ckpt_sha,
            p_ckpt_sha=p_ckpt_sha,
            dev_order=dev_order,
            dev_order_sha=dev_order_sha,
            donors=donors,
            donor_map_sha256=donor_map_sha256,
            prompt_ids_contract_sha256=prompt_ids_contract_sha256,
            ao2_target_contract_sha256=ao2_target_contract_sha256,
            item_problem_removal_meta=item_problem_removal_meta,
            prepared=prepared,
            prepared_ao2=prepared_ao2,
        )

        cpu_check_out = getattr(args, "cpu_eval_order_prefix_check_json", "").strip()
        ordered_prefix_shas = [str(prepared[q]["prefix_ids_sha256"]) for q in dev_order]
        ordered_prefix_list_sha256 = sha256_bytes(
            json.dumps(ordered_prefix_shas, separators=(",", ":")).encode("utf-8")
        )
        custom_eval_pre_binding = verify_custom_eval_inputs_pre_load(
            is_custom_eval_ids=is_custom_eval_ids,
            cpu_smoke_test=bool(args.cpu_smoke_test),
            is_cpu_order_check_only=bool(cpu_check_out),
            dev_order=dev_order,
            dev_order_sha=dev_order_sha,
            donors=donors,
            donor_map_sha256=donor_map_sha256,
            prompt_mode=args.prompt_mode,
            prompt_ids_contract_sha256=prompt_ids_contract_sha256,
            ordered_prefix_list_sha256=ordered_prefix_list_sha256,
            expected_eval_ids_sha256=getattr(args, "expected_eval_ids_sha256", ""),
            needs_e_latents=needs_e_latents,
            enc31_sha=enc31_sha,
            expected_enc_latents_sha256=getattr(args, "expected_enc_latents_sha256", ""),
            e_raw_q_ids=e_raw_q_ids,
            e_has_synthetic_flag=e_has_synthetic_flag,
            e_dev_dict=e_dev_dict,
            needs_z_latents=needs_z_latents,
            zstar31_sha=zstar31_sha,
            expected_zstar_latents_sha256=getattr(args, "expected_zstar_latents_sha256", ""),
            z_raw_q_ids=z_raw_q_ids,
            z_has_synthetic_flag=z_has_synthetic_flag,
            z_dev_dict=z_dev_dict,
            z_src_dev_dict=z_src_dev_dict,
        )
        if cpu_check_out:
            check_payload = {
                "eval_ids_path": str(dev_order_path),
                "eval_ids_sha256": dev_order_sha,
                "is_custom_eval_ids": is_custom_eval_ids,
                "n_items": len(dev_order),
                "eval_order": dev_order,
                "eval_order_json_sha256": sha256_bytes(json.dumps(dev_order, separators=(",", ":")).encode("utf-8")),
                "donor_map_sha256": donor_map_sha256,
                "donor_self_matches": sum(1 for q in dev_order if donors[q] == q),
                "prompt_ids_contract_sha256": prompt_ids_contract_sha256,
                "ordered_prefix_list_sha256": ordered_prefix_list_sha256,
                "ao2_target_contract_sha256": ao2_target_contract_sha256,
                "e_latents_loaded_count": len(e_dev_dict) if e_dev_dict is not None else 0,
                "z_latents_loaded_count": len(z_dev_dict) if z_dev_dict is not None else 0,
                "z_latents_keys_match_eval_order": bool(z_dev_dict is not None and list(z_dev_dict.keys()) == dev_order),
                "c2_checkpoint_binding": c2_binding,
            }
            Path(cpu_check_out).resolve().write_text(
                json.dumps(check_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
            )
            print(f"[CPU-EVAL-ORDER-PREFIX-CHECK-OK] n={len(dev_order)} out={cpu_check_out}", flush=True)
            return

        dev = torch.device(args.device)
        gem, _ = load_gemma4_e4b(
            model_id=DEFAULT_PURE_GEMMA_SNAPSHOT,
            device_map=args.device,
            torch_dtype=torch.bfloat16,
            offload_vision_audio=True,
        )
        gpu_info["post_init_bus_verification"] = diag_mod.verify_post_cuda_init_bus_id(gpu_info)
        gem.eval()
        for p in gem.parameters():
            p.requires_grad_(False)
        lm, head, emb = gem.model.language_model, gem.lm_head, gem.model.language_model.embed_tokens
        gemma_params_sha = module_params_sha256(lm)
        lm_head_tied = bool(
            hasattr(head, "weight") and hasattr(emb, "weight") and head.weight.data_ptr() == emb.weight.data_ptr()
        )
        lm_head_params_sha = None if lm_head_tied else module_params_sha256(head)
        softcap = ao2.get_final_logit_softcap(gem, lm, head)
        decode_contract = {
            "do_sample": False,
            "max_new_tokens": int(args.max_new_tokens),
            "eos_stop_ids": sorted(list(EOS_STOP_IDS)),
        }

        if needs_bridge:
            assert r_ck is not None
            bridge = real_xattn.LatentXAttnBridge(
                [int(x) for x in r_ck["layers"]],
                d_model=int(r_ck.get("d_model", 2560)),
                k_latent=int(r_ck.get("k_latent", 64)),
                n_heads=int(r_ck.get("n_heads", 8)),
                d_head=int(r_ck.get("d_head", 64)),
                d_v=int(r_ck.get("d_v", 64)),
            ).to(dev).float()
            bridge.load_state_dict(r_ck["bridge_state"], strict=True)
            bridge.eval()
            for p in bridge.parameters():
                p.requires_grad_(False)
            del r_ck, p_ck
            gc.collect()

            # Verify Row 7 (`R_none` with `set_latent(None)`) bit-exact logit identity against Row 1 (`pure` with bridge detached)
            q0 = dev_order[0]
            ids0 = torch.tensor(prepared[q0]["input_ids"], device=dev, dtype=torch.long).unsqueeze(0)
            with torch.inference_mode():
                bridge.detach()
                pli0 = lm.get_per_layer_inputs(ids0, None) if hasattr(lm, "get_per_layer_inputs") else None
                pure_lg0 = ao2.apply_logit_softcap(
                    head(lm(inputs_embeds=emb(ids0), use_cache=False, return_dict=True, **({"per_layer_inputs": pli0} if pli0 is not None else {})).last_hidden_state).float(),
                    softcap,
                )
                bridge.attach(lm)
                bridge.set_latent(None)
                none_lg0 = ao2.apply_logit_softcap(
                    head(lm(inputs_embeds=emb(ids0), use_cache=False, return_dict=True, **({"per_layer_inputs": pli0} if pli0 is not None else {})).last_hidden_state).float(),
                    softcap,
                )
                if not torch.equal(pure_lg0, none_lg0):
                    raise RuntimeError("R_none (`set_latent(None)`) logits differ from unhooked `pure` logits")
                bridge.detach()
            ids0 = pli0 = pure_lg0 = none_lg0 = None
            if dev.type == "cuda":
                torch.cuda.empty_cache()
            row7_q0_exact = True
        else:
            bridge = None
            row7_q0_exact = None

        row_outputs_summary = {}
        reused_pure_binding_verification = None
        # Optional reuse of Step 3 row1_pure artifacts (`DECISION-CC-STEP3S-DRAFT-REV1-20261031.md` §5 & `DECISION-CC-STEP3S-PREP-FIXES-20261031.md` §1.7)
        if (
            getattr(args, "reuse_pure_gen_jsonl", "").strip()
            or getattr(args, "reuse_pure_nll_jsonl", "").strip()
            or getattr(args, "reuse_pure_eval_manifest_json", "").strip()
            or getattr(args, "expected_pure_gen_sha256", "").strip()
            or getattr(args, "expected_pure_nll_sha256", "").strip()
        ):
            req_reuse_args = (
                getattr(args, "reuse_pure_gen_jsonl", "").strip(),
                getattr(args, "reuse_pure_nll_jsonl", "").strip(),
                getattr(args, "reuse_pure_eval_manifest_json", "").strip(),
                getattr(args, "expected_pure_gen_sha256", "").strip(),
                getattr(args, "expected_pure_nll_sha256", "").strip(),
            )
            if not all(req_reuse_args):
                raise ValueError(
                    "Pure reuse requires all 5 arguments: --reuse_pure_gen_jsonl, --reuse_pure_nll_jsonl, "
                    "--reuse_pure_eval_manifest_json, --expected_pure_gen_sha256, and --expected_pure_nll_sha256"
                )
            reuse_gen_p = Path(req_reuse_args[0]).resolve()
            reuse_nll_p = Path(req_reuse_args[1]).resolve()
            reuse_man_p = Path(req_reuse_args[2]).resolve()
            exp_gen_sha = req_reuse_args[3].lower()
            exp_nll_sha = req_reuse_args[4].lower()
            if len(exp_gen_sha) != 64 or len(exp_nll_sha) != 64:
                raise ValueError("Expected pure gen/nll SHA256 arguments must be 64-character hex strings")
            if not reuse_gen_p.exists() or not reuse_nll_p.exists() or not reuse_man_p.exists():
                raise FileNotFoundError(f"Reused row1_pure files or manifest not found: {reuse_gen_p} / {reuse_nll_p} / {reuse_man_p}")

            actual_gen_sha = sha256_file(reuse_gen_p)
            actual_nll_sha = sha256_file(reuse_nll_p)
            reuse_man_sha = sha256_file(reuse_man_p)
            if actual_gen_sha != exp_gen_sha:
                raise ValueError(f"Reused row1_pure gen SHA mismatch: {actual_gen_sha} != expected {exp_gen_sha}")
            if actual_nll_sha != exp_nll_sha:
                raise ValueError(f"Reused row1_pure nll SHA mismatch: {actual_nll_sha} != expected {exp_nll_sha}")

            prior_em = json.loads(reuse_man_p.read_text(encoding="utf-8"))
            if int(prior_em.get("seed", -1)) != int(args.seed):
                raise ValueError(f"Reused pure eval_manifest seed={prior_em.get('seed')} != current seed={args.seed}")
            if prior_em.get("prompt_mode") != args.prompt_mode:
                raise ValueError(f"Reused pure eval_manifest prompt_mode={prior_em.get('prompt_mode')} != {args.prompt_mode}")
            prior_row1 = prior_em.get("rows", {}).get("row1_pure")
            if not isinstance(prior_row1, dict):
                raise ValueError("Reused pure eval_manifest does not contain rows['row1_pure']")
            if prior_row1.get("gen_sha256") != actual_gen_sha:
                raise ValueError(f"Reused pure eval_manifest gen_sha256={prior_row1.get('gen_sha256')} != {actual_gen_sha}")
            if prior_row1.get("nll_sha256") != actual_nll_sha:
                raise ValueError(f"Reused pure eval_manifest nll_sha256={prior_row1.get('nll_sha256')} != {actual_nll_sha}")
            if prior_em.get("gemma_params_sha256") != gemma_params_sha:
                raise ValueError(
                    f"Reused pure eval_manifest gemma_params_sha256={prior_em.get('gemma_params_sha256')} != current {gemma_params_sha}"
                )
            if prior_em.get("final_logit_softcapping") != softcap:
                raise ValueError(
                    f"Reused pure eval_manifest final_logit_softcapping={prior_em.get('final_logit_softcapping')} != {softcap}"
                )
            prior_tok = prior_em.get("tokenizer_verification", {})
            if (
                prior_tok.get("tokenizer_json_sha256") != tok_meta.get("tokenizer_json_sha256")
                or prior_tok.get("tokenizer_config_sha256") != tok_meta.get("tokenizer_config_sha256")
                or int(prior_tok.get("eos_token_id", -1)) != int(tok_meta.get("eos_token_id", -2))
            ):
                raise ValueError("Reused pure eval_manifest tokenizer_verification mismatch against current tokenizer")
            prior_in_sha = prior_em.get("input_sha256", {})
            if prior_in_sha.get("p6_item_order.json") != dev_order_sha or prior_in_sha.get("math_train_prompts_5000.jsonl") != data_sha:
                raise ValueError("Reused pure eval_manifest data/dev_order SHA mismatch")

            seen_gen_ids = set()
            with reuse_gen_p.open("r", encoding="utf-8") as fg_r:
                for line in fg_r:
                    if not line.strip():
                        continue
                    obj = json.loads(line)
                    q = int(obj["id"])
                    if obj.get("prompt_ids_sha256") != prepared_ao2[q]["prefix_ids_sha256"]:
                        raise ValueError(f"Reused row1_pure prompt_ids_sha256 mismatch on item {q}")
                    seen_gen_ids.add(q)
            if seen_gen_ids != set(dev_order):
                raise ValueError(f"Reused row1_pure gen file item set mismatch: {len(seen_gen_ids)} vs {len(dev_order)}")

            seen_nll_ids = set()
            with reuse_nll_p.open("r", encoding="utf-8") as fn_r:
                for line in fn_r:
                    if not line.strip():
                        continue
                    obj = json.loads(line)
                    q = int(obj["id"])
                    tc = obj.get("answer_only_v2_token_contract") or obj.get("token_contract")
                    exp_tc = evidence_ao2_token_contract(prepared_ao2[q])
                    if tc != exp_tc:
                        raise ValueError(f"Reused row1_pure answer_only_v2_token_contract mismatch on item {q}")
                    seen_nll_ids.add(q)
            if seen_nll_ids != set(dev_order):
                raise ValueError(f"Reused row1_pure nll file item set mismatch: {len(seen_nll_ids)} vs {len(dev_order)}")

            binding_path = Path(
                getattr(args, "reuse_pure_binding_json", "") or (pkg_dir / "pure_seed2047_reuse_binding.json")
            ).resolve()
            if not binding_path.exists():
                raise FileNotFoundError(f"Required pure_seed2047_reuse_binding.json not found: {binding_path}")
            binding_file_sha = sha256_file(binding_path)
            if not args.cpu_smoke_test and binding_file_sha != EXPECTED_PURE_SEED2047_REUSE_BINDING_SHA256:
                raise ValueError(
                    f"pure_seed2047_reuse_binding.json SHA mismatch: {binding_file_sha} != {EXPECTED_PURE_SEED2047_REUSE_BINDING_SHA256}"
                )
            binding_rec = json.loads(binding_path.read_text(encoding="utf-8"))
            binding_rec = dict(binding_rec)
            # Directly verify current runtime head tie, head SHA, and decode_contract against registered binding values BEFORE overwriting or admitting reuse
            registered_head_tied = binding_rec.get("lm_head_tied")
            registered_head_sha = binding_rec.get("lm_head_params_sha256")
            registered_decode_contract = binding_rec.get("decode_contract")
            if not isinstance(lm_head_tied, bool) or lm_head_tied is not True or lm_head_tied != registered_head_tied:
                raise ValueError(
                    f"Runtime pure reuse admission rejected: current lm_head_tied={lm_head_tied!r} != registered {registered_head_tied!r}"
                )
            if lm_head_params_sha is not None or lm_head_params_sha != registered_head_sha:
                raise ValueError(
                    f"Runtime pure reuse admission rejected: current lm_head_params_sha={lm_head_params_sha!r} != registered {registered_head_sha!r}"
                )
            if (
                not isinstance(decode_contract, dict)
                or decode_contract != registered_decode_contract
                or decode_contract != EXPECTED_STEP3S_DECODE_CONTRACT
            ):
                raise ValueError(
                    f"Runtime pure reuse admission rejected: current decode_contract={decode_contract!r} != registered {registered_decode_contract!r}"
                )
            binding_rec["prior_eval_manifest_path"] = str(reuse_man_p)
            binding_rec["prior_eval_manifest_sha256"] = reuse_man_sha
            binding_rec["expected_pure_gen_sha256"] = exp_gen_sha
            binding_rec["actual_pure_gen_sha256"] = actual_gen_sha
            binding_rec["expected_pure_nll_sha256"] = exp_nll_sha
            binding_rec["actual_pure_nll_sha256"] = actual_nll_sha
            binding_rec["gemma_params_sha256_verified"] = gemma_params_sha
            binding_rec["lm_head_tied_verified"] = lm_head_tied
            binding_rec["lm_head_params_sha256_verified"] = lm_head_params_sha
            binding_rec["decode_contract_verified"] = decode_contract
            binding_rec["final_logit_softcapping_verified"] = softcap
            binding_rec["tokenizer_json_sha256_verified"] = tok_meta.get("tokenizer_json_sha256")
            binding_rec["answer_only_v2_token_contract_verified_items"] = len(seen_nll_ids)
            if not args.cpu_smoke_test:
                validate_pure_seed2047_reuse_binding(
                    binding_rec,
                    prior_eval_manifest=prior_em,
                    actual_prior_eval_manifest_sha256=reuse_man_sha,
                    verified_ao2_items_count=len(seen_nll_ids),
                    expected_dev_count=len(dev_order),
                    current_lm_head_tied=lm_head_tied,
                    current_lm_head_params_sha256=lm_head_params_sha,
                    current_decode_contract=decode_contract,
                    require_runtime_verified=True,
                )
            reused_pure_binding_verification = binding_rec
            row_outputs_summary["row1_pure"] = {
                "gen_jsonl": reuse_gen_p.name,
                "gen_path": str(reuse_gen_p),
                "gen_sha256": actual_gen_sha,
                "nll_jsonl": reuse_nll_p.name,
                "nll_path": str(reuse_nll_p),
                "nll_sha256": actual_nll_sha,
                "r_ckpt_sha256": None,
                "p_ckpt_sha256": None,
                "n_items": len(dev_order),
                "reused_from_step3": True,
                "reused_pure_binding_verification": reused_pure_binding_verification,
            }

        do_nll = eval_phase in ("nll_only", "both")
        do_gen = eval_phase in ("generation_only", "both")

        for row_name, attach_bridge, latent_mode in selected_rows:
            gen_path = out_dir / f"gen_{row_name}_seed{args.seed}_{args.prompt_mode}{suffix}.jsonl"
            nll_path = out_dir / f"nll_{row_name}_seed{args.seed}_{args.prompt_mode}{suffix}.jsonl"
            if do_gen and gen_path.exists():
                raise FileExistsError(f"Refusing to overwrite {gen_path}")
            if do_nll and nll_path.exists():
                raise FileExistsError(f"Refusing to overwrite {nll_path}")

            if attach_bridge:
                assert bridge is not None
                bridge.attach(lm)
            elif bridge is not None:
                bridge.detach()

            token_lengths = []
            eos_stop_count = 0
            row_prefix_lens = []
            row_removed_lens = []
            row_prefix_shas = set()
            fg = gen_path.open("x", encoding="utf-8", newline="\n") if do_gen else None
            fn = nll_path.open("x", encoding="utf-8", newline="\n") if do_nll else None
            try:
                with torch.inference_mode():
                    for item_idx, q in enumerate(dev_order):
                        item = prepared[q]
                        rem_meta = item_problem_removal_meta[q]
                        row_prefix_lens.append(int(rem_meta["prefix_tokens_len"]))
                        row_removed_lens.append(int(rem_meta["removed_problem_tokens_len"]))
                        row_prefix_shas.add(str(rem_meta["prefix_ids_sha256"]))
                        dq = donors[q]
                        if not attach_bridge or latent_mode == "none":
                            if bridge is not None:
                                bridge.set_latent(None)
                            donor_used = None
                        elif latent_mode == "raw_zero":
                            assert bridge is not None
                            bridge.set_latent(torch.zeros((64, 2560), device=dev, dtype=torch.float32))
                            donor_used = "raw_zero"
                        elif latent_mode == "P_const":
                            assert bridge is not None and p_const_tensor is not None
                            bridge.set_latent(p_const_tensor.to(dev))
                            donor_used = "P_const"
                        elif latent_mode == "E_matched":
                            assert bridge is not None and e_dev_dict is not None
                            bridge.set_latent(e_dev_dict[q].to(dev))
                            donor_used = q
                        elif latent_mode == "E_shuffled":
                            assert bridge is not None and e_dev_dict is not None
                            bridge.set_latent(e_dev_dict[dq].to(dev))
                            donor_used = dq
                        elif latent_mode == "Z_matched":
                            assert bridge is not None and z_dev_dict is not None
                            bridge.set_latent(z_dev_dict[q].to(dev))
                            donor_used = q
                        elif latent_mode == "Z_shuffled":
                            assert bridge is not None and z_dev_dict is not None
                            bridge.set_latent(z_dev_dict[dq].to(dev))
                            donor_used = dq
                        else:
                            raise ValueError(f"Unknown latent_mode: {latent_mode}")

                        # 1. Conditional NLL (executed when eval_phase in {"nll_only", "both"})
                        if do_nll:
                            assert fn is not None
                            ids_t = torch.tensor(item["input_ids"], device=dev, dtype=torch.long).unsqueeze(0)
                            pli = lm.get_per_layer_inputs(ids_t, None) if hasattr(lm, "get_per_layer_inputs") else None
                            out_lm = lm(
                                inputs_embeds=emb(ids_t),
                                use_cache=False,
                                return_dict=True,
                                **({"per_layer_inputs": pli} if pli is not None else {}),
                            )
                            if args.target_policy == "solution_v1_eos":
                                assert sol1 is not None
                                sol_nll = sol1.compute_solution_and_eos_nll(
                                    head,
                                    out_lm.last_hidden_state,
                                    ids_t,
                                    item["solution_positions"],
                                    item["final_boxed_positions_in_solution"],
                                    item["eos_position"],
                                    softcap=softcap,
                                )
                                ids_t = pli = out_lm = None
                                item_ao2 = prepared_ao2[q]
                                ids_ao2 = torch.tensor(item_ao2["input_ids"], device=dev, dtype=torch.long).unsqueeze(0)
                                pli_ao2 = lm.get_per_layer_inputs(ids_ao2, None) if hasattr(lm, "get_per_layer_inputs") else None
                                out_ao2 = lm(
                                    inputs_embeds=emb(ids_ao2),
                                    use_cache=False,
                                    return_dict=True,
                                    **({"per_layer_inputs": pli_ao2} if pli_ao2 is not None else {}),
                                )
                                ao2_nll = ao2.compute_answer_and_eos_nll(
                                    head, out_ao2.last_hidden_state, ids_ao2, item_ao2["box_positions"], item_ao2["eos_position"], softcap=softcap
                                )
                                ids_ao2 = pli_ao2 = out_ao2 = None
                                nll_decomp = {
                                    "final_logit_softcapping": softcap,
                                    "primary_strict_diag_metric": "box_plus_eos (answer_only_v2_ref)",
                                    "solution_metrics_conditioning_note": "conditioned_on_preceding_gold_solution_tokens",
                                    "solution_plus_eos": sol_nll["solution_plus_eos"],
                                    "final_boxed_in_solution_only": sol_nll["final_boxed_in_solution_only"],
                                    "solution_only": sol_nll["solution_only"],
                                    "eos_only": sol_nll["eos_only"],
                                    "box_plus_eos": ao2_nll["box_plus_eos"],
                                    "box_only": ao2_nll["box_only"],
                                    "ao2_eos_only": ao2_nll["eos_only"],
                                    "answer_only_v2_ref": {
                                        "box_plus_eos": ao2_nll["box_plus_eos"],
                                        "box_only": ao2_nll["box_only"],
                                        "eos_only": ao2_nll["eos_only"],
                                    },
                                }
                            else:
                                nll_decomp = ao2.compute_answer_and_eos_nll(
                                    head, out_lm.last_hidden_state, ids_t, item["box_positions"], item["eos_position"], softcap=softcap
                                )
                                ids_t = pli = out_lm = None
                            if dev.type == "cuda" and torch.cuda.memory_reserved() > 16_500_000_000:
                                torch.cuda.empty_cache()
                            fn.write(
                                json.dumps(
                                    {
                                        "id": q,
                                        "row": row_name,
                                        "seed": int(args.seed),
                                        "prompt_mode": args.prompt_mode,
                                        "eval_phase": eval_phase,
                                        "target_policy": args.target_policy,
                                        "latent_donor": donor_used,
                                        "r_ckpt_sha256": r_ckpt_sha,
                                        "p_ckpt_sha256": p_ckpt_sha,
                                        "prefix_tokens_len": rem_meta["prefix_tokens_len"],
                                        "full_prefix_tokens_len": rem_meta["full_prefix_tokens_len"],
                                        "removed_problem_tokens_len": rem_meta["removed_problem_tokens_len"],
                                        "problem_tokens_physically_removed": rem_meta["problem_tokens_physically_removed"],
                                        "prefix_ids_sha256": rem_meta["prefix_ids_sha256"],
                                        "token_contract": evidence_token_contract(item),
                                        "answer_only_v2_token_contract": evidence_ao2_token_contract(prepared_ao2[q]),
                                        "nll": nll_decomp,
                                    },
                                    ensure_ascii=False,
                                )
                                + "\n"
                            )
                            fn.flush()

                        # 2. Free generation (executed when eval_phase in {"generation_only", "both"})
                        if do_gen:
                            assert fg is not None
                            prompt_ids = item["input_ids"][: item["first_answer_token_pos"]]
                            gen_ids = greedy_generate_ids(
                                lm, head, emb, prompt_ids, max_new=int(args.max_new_tokens), softcap=softcap, ao2_mod=ao2
                            )
                            if dev.type == "cuda" and torch.cuda.memory_reserved() > 16_500_000_000:
                                torch.cuda.empty_cache()
                            gen_txt = tok.decode(gen_ids, skip_special_tokens=True).strip()
                            stop_id = gen_ids[-1] if gen_ids[-1] in EOS_STOP_IDS else None
                            token_lengths.append(len(gen_ids))
                            if stop_id is not None:
                                eos_stop_count += 1
                            fg.write(
                                json.dumps(
                                    {
                                        "id": q,
                                        "seed": int(args.seed),
                                        "row": row_name,
                                        "prompt_mode": args.prompt_mode,
                                        "eval_phase": eval_phase,
                                        "target_policy": args.target_policy,
                                        "latent_id": donor_used,
                                        "prefix_tokens_len": rem_meta["prefix_tokens_len"],
                                        "full_prefix_tokens_len": rem_meta["full_prefix_tokens_len"],
                                        "removed_problem_tokens_len": rem_meta["removed_problem_tokens_len"],
                                        "problem_tokens_physically_removed": rem_meta["problem_tokens_physically_removed"],
                                        "prompt_ids_sha256": item["prefix_ids_sha256"],
                                        "generated_token_ids": gen_ids,
                                        "generation": gen_txt,
                                        "tokens": len(gen_ids),
                                        "stop_id": stop_id,
                                    },
                                    ensure_ascii=False,
                                )
                                + "\n"
                            )
                            fg.flush()

                        if (item_idx + 1) % 50 == 0 or (item_idx + 1) == len(dev_order):
                            v_alloc = round(torch.cuda.memory_allocated() / (1024**3), 3) if dev.type == "cuda" else 0.0
                            v_res = round(torch.cuda.memory_reserved() / (1024**3), 3) if dev.type == "cuda" else 0.0
                            mean_tok_str = f"{sum(token_lengths)/len(token_lengths):.2f}" if token_lengths else "nll_only"
                            print(
                                f"[EVAL-ROW-PROGRESS] phase={eval_phase} policy={args.target_policy} row={row_name} idx={item_idx + 1}/{len(dev_order)} "
                                f"mean_tok={mean_tok_str} vram_alloc_gb={v_alloc} vram_res_gb={v_res}",
                                flush=True,
                            )
            finally:
                if fg is not None:
                    fg.close()
                if fn is not None:
                    fn.close()
                if bridge is not None:
                    bridge.set_latent(None)
                    bridge.detach()

            if args.prompt_mode == "empty" and len(row_prefix_shas) != 1:
                raise RuntimeError(
                    f"Expected exactly 1 unique empty prefix_ids_sha256 on {row_name}, got {len(row_prefix_shas)}"
                )
            tok_sorted = sorted(token_lengths) if token_lengths else []
            plen_sorted = sorted(row_prefix_lens)
            remlen_sorted = sorted(row_removed_lens)
            row_outputs_summary[row_name] = {
                "eval_phase": eval_phase,
                "gen_jsonl": gen_path.name if do_gen else None,
                "gen_path": str(gen_path) if do_gen else None,
                "gen_sha256": sha256_file(gen_path) if do_gen else None,
                "nll_jsonl": nll_path.name if do_nll else None,
                "nll_path": str(nll_path) if do_nll else None,
                "nll_sha256": sha256_file(nll_path) if do_nll else None,
                "r_ckpt_sha256": r_ckpt_sha,
                "p_ckpt_sha256": p_ckpt_sha,
                "n_items": len(dev_order),
                "prefix_tokens_len_min": plen_sorted[0],
                "prefix_tokens_len_median": plen_sorted[len(plen_sorted) // 2],
                "prefix_tokens_len_max": plen_sorted[-1],
                "removed_problem_tokens_len_min": remlen_sorted[0],
                "removed_problem_tokens_len_median": remlen_sorted[len(remlen_sorted) // 2],
                "removed_problem_tokens_len_max": remlen_sorted[-1],
                "all_items_problem_tokens_physically_removed": bool(
                    args.prompt_mode == "empty" and remlen_sorted[0] > 0
                ),
                "prefix_ids_sha256_unique_count": len(row_prefix_shas),
                "empty_prefix_ids_sha256": next(iter(row_prefix_shas)) if len(row_prefix_shas) == 1 else None,
                "prompt_ids_contract_sha256": prompt_ids_contract_sha256,
                "donor_map_sha256": donor_map_sha256,
                "dev_order_sha256": dev_order_sha,
                "tokens_mean": round(sum(token_lengths) / len(token_lengths), 2) if do_gen else None,
                "tokens_median": tok_sorted[len(tok_sorted) // 2] if do_gen else None,
                "tokens_max": tok_sorted[-1] if do_gen else None,
                "eos_stop_rate": round(eos_stop_count / len(token_lengths), 4) if do_gen else None,
            }
            print(
                f"[EVAL-ROW-DONE] phase={eval_phase} policy={args.target_policy} row={row_name} seed={args.seed} "
                f"gen={gen_path.name if do_gen else 'NONE'} nll={nll_path.name if do_nll else 'NONE'}",
                flush=True,
            )

        nll_to_generation_phase_binding = verify_nll_to_generation_phase_binding_post_gen(
            pre_binding=pre_nll_binding,
            do_gen=do_gen,
            eval_phase=eval_phase,
            selected_rows=selected_rows,
            row_outputs_summary=row_outputs_summary,
            seed=int(args.seed),
            target_policy=args.target_policy,
            prompt_mode=args.prompt_mode,
            dev_order=dev_order,
            donors=donors,
            item_problem_removal_meta=item_problem_removal_meta,
        )
        custom_eval_post_gen_binding = verify_custom_eval_generation_outputs_post_gen(
            do_gen=do_gen,
            selected_rows=selected_rows,
            row_outputs_summary=row_outputs_summary,
            seed=int(args.seed),
            target_policy=args.target_policy,
            prompt_mode=args.prompt_mode,
            dev_order=dev_order,
            donors=donors,
            prepared=prepared,
        )

        evaluated_names = set(row_outputs_summary.keys())
        unmeasured_rows = []
        omitted_rows = []
        if (args.rows or "").strip() == "step3s_auto":
            if "row7_R_none" not in evaluated_names:
                unmeasured_rows.append("row7_R_none")
            if "row7b_R_raw_zero" not in evaluated_names:
                omitted_rows.append("row7b_R_raw_zero")
        elif rows_tag == "rows2to6":
            if "row1_pure" not in evaluated_names:
                unmeasured_rows.append("row1_pure")
            if "row7_R_none" not in evaluated_names:
                unmeasured_rows.append("row7_R_none")
            if "row7b_R_raw_zero" not in evaluated_names:
                omitted_rows.append("row7b_R_raw_zero")

        runtime_meta_end = collect_explicit_runtime_meta({
            "g2v9_xattn": real_xattn,
            "answer_only_v2": ao2,
            "solution_v1": sol1,
            "p0_diag": diag_mod,
        })
        if runtime_meta_start["runtime_loaded_modules"] != runtime_meta_end["runtime_loaded_modules"]:
            raise RuntimeError("Loaded module files changed on disk during evaluation")
        eval_manifest = {
            "provenance": prov,
            "sitecustomize_loaded": runtime_meta_end["sitecustomize_loaded"],
            "usercustomize_loaded": runtime_meta_end["usercustomize_loaded"],
            "sys_flags": runtime_meta_end["sys_flags"],
            "site_status": runtime_meta_end["site_status"],
            "p_core_pin_info": runtime_meta_end["p_core_pin_info"],
            "oom_and_memory_config": runtime_meta_end["oom_and_memory_config"],
            "runtime_loaded_modules_at_start": runtime_meta_start["runtime_loaded_modules"],
            "runtime_loaded_modules": runtime_meta_end["runtime_loaded_modules"],
            "runtime_loaded_modules_unchanged": True,
            "git_commit": prov["cts_file_git_commit"],
            "script_sha256": prov["cts_file_script_sha256"],
            "seed": int(args.seed),
            "prompt_mode": args.prompt_mode,
            "eval_phase": eval_phase,
            "target_policy": args.target_policy,
            "rows_evaluated": [r[0] for r in selected_rows],
            "unmeasured_rows": unmeasured_rows,
            "omitted_rows": omitted_rows,
            "run_id": getattr(args, "run_id", ""),
            "r_ckpt_sha256": r_ckpt_sha,
            "p_ckpt_sha256": p_ckpt_sha,
            "train_manifest_path": train_manifest_path_str,
            "train_manifest_sha256": train_manifest_sha,
            "gemma_params_sha256": gemma_params_sha,
            "lm_head_tied": lm_head_tied,
            "lm_head_params_sha256": lm_head_params_sha,
            "decode_contract": decode_contract,
            "ao2_target_contract_sha256": ao2_target_contract_sha256,
            "prompt_ids_contract_sha256": prompt_ids_contract_sha256,
            "donor_map_sha256": donor_map_sha256,
            "nll_to_generation_phase_binding": nll_to_generation_phase_binding,
            "custom_eval_pre_binding": custom_eval_pre_binding,
            "custom_eval_post_gen_binding": custom_eval_post_gen_binding,
            "reused_pure_binding_verification": reused_pure_binding_verification,
            "c2_checkpoint_binding": c2_binding,
            "tokenizer_verification": tok_meta,
            "final_logit_softcapping": softcap,
            "cpu_smoke_test": bool(args.cpu_smoke_test),
            "input_sha256": {
                "r_ckpt": r_ckpt_sha,
                "p_ckpt": p_ckpt_sha,
                "enc31.pt": enc31_sha,
                "zstar31.pt": zstar31_sha,
                "p6_item_order.json": dev_order_sha,
                "math_train_prompts_5000.jsonl": data_sha,
                "g2v9_xattn.py": EXPECTED_G2V9_XATTN_SHA,
                "answer_only_v2.py": sha256_file(ao2_path),
                "solution_v1.py": sha256_file(sol1_path) if sol1_path.exists() else None,
                "snapshot_config.json": snap_cfg_sha,
            },
            "row7_none_vs_row1_pure_q0_logit_exact_match": row7_q0_exact,
            "gpu": gpu_info,
            "start_time": start_time,
            "end_time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "elapsed_seconds": round(time.time() - t0, 2),
            "rows": row_outputs_summary,
            "rows_summary": row_outputs_summary,
        }
        eval_manifest_path.write_text(json.dumps(eval_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"[EVAL-MANIFEST-DONE] policy={args.target_policy} seed={args.seed} manifest={eval_manifest_path}", flush=True)
    finally:
        diag_mod.release_gpu_claim(gpu_info)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true", help="Run Phase A3 local CPU contract verification (a)~(f)")
    ap.add_argument("--mode", choices=["selftest", "g0", "train_r_and_pconst", "eval_rows"], default="selftest")
    ap.add_argument("--target_policy", choices=list(TARGET_POLICIES), default="answer_only_v2_eos")
    ap.add_argument("--train_subset_policy", choices=list(TRAIN_SUBSET_POLICIES), default="step3s_shared_878")
    ap.add_argument("--max_train_target_tokens", type=int, default=448)
    ap.add_argument("--reuse_pure_gen_jsonl", default="", help="Optional path to Step 3 gen_row1_pure_seed2047_full.jsonl for Step 3S reuse")
    ap.add_argument("--reuse_pure_nll_jsonl", default="", help="Optional path to Step 3 nll_row1_pure_seed2047_full.jsonl for Step 3S reuse")
    ap.add_argument("--reuse_pure_eval_manifest_json", default="", help="Approved eval_manifest JSON for reused row1_pure verification")
    ap.add_argument("--expected_pure_gen_sha256", default="", help="Expected 64-hex SHA256 of reused gen_row1_pure JSONL")
    ap.add_argument("--expected_pure_nll_sha256", default="", help="Expected 64-hex SHA256 of reused nll_row1_pure JSONL")
    ap.add_argument("--reuse_pure_binding_json", default="", help="Optional path to pure_seed2047_reuse_binding.json")
    ap.add_argument("--train_manifest_json", default="", help="Optional explicit path to train_manifest_seed<seed>.json for eval binding")
    ap.add_argument("--selftest_out_json", default=str(Path(__file__).with_name("step3_schedules_and_contract.json")))
    ap.add_argument("--selftest_out_log", default=str(Path(__file__).with_name("step3_local_contract_check.log")))
    ap.add_argument("--g0_out_json", default="", help="Optional override; defaults to <work_dir>/g0_result.json")
    ap.add_argument("--source_root", default="/home/shoon/cts_e1_s5")
    ap.add_argument("--train_items", default="/home/shoon/cts_e1_s5/configs/s7_train_993.json")
    ap.add_argument("--dev_items", default="/home/shoon/cts_e1_s5/results_s7/p6_item_order.json")
    ap.add_argument("--eval_ids_json", default="", help="EXE-261106-54R: optional evaluation ID list JSON (e.g. F_ids.json or p6_item_order.json)")
    ap.add_argument("--data", default="/home/shoon/cts_e1_s5/data/stage2/math_train_prompts_5000.jsonl")
    ap.add_argument("--enc31_latents", default="/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21/enc31.pt")
    ap.add_argument("--zstar31_latents", default="/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21b/zstar31.pt")
    ap.add_argument("--enc_latents", default="", help="EXE-261106-54R: optional E latent .pt path override (e.g. encF.pt)")
    ap.add_argument("--zstar_latents", default="", help="EXE-261106-54R: optional Z latent .pt path override (e.g. zstarF.pt)")
    ap.add_argument("--cpu_eval_order_prefix_check_json", default="", help="EXE-261106-54R §4: write CPU order/prefix parity check JSON and exit before loading Gemma")
    ap.add_argument("--expected_eval_ids_sha256", default="", help="EXE-261106-54R: pinned SHA256 for custom --eval_ids_json (defaults to F_ids.json SHA256)")
    ap.add_argument("--expected_enc_latents_sha256", default="", help="EXE-261106-54R: pinned SHA256 required for real custom evaluation using E latents")
    ap.add_argument("--expected_zstar_latents_sha256", default="", help="EXE-261106-54R: pinned SHA256 required for real custom evaluation using Z latents")
    ap.add_argument("--x5o47_ckpt", default="/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/x5/bridge_X5O47.pt")
    ap.add_argument("--oracle_latents", default="/home/shoon/cts_e1_s5/results_s7/oracle_latents.pt")
    ap.add_argument("--work_dir", default="/home/shoon/cts_e1_s5/results_s7/cc_archive_20261030_step3")
    ap.add_argument("--out_r_ckpt", default="", help="Optional override; defaults to <work_dir>/bridge_R_seed<seed>.pt (no run_id)")
    ap.add_argument("--out_p_ckpt", default="", help="Optional override; defaults to <work_dir>/p_const_seed<seed>.pt (no run_id)")
    ap.add_argument("--out_manifest", default="", help="Optional override; defaults to <work_dir>/train_manifest_seed<seed>[_<run_id>].json")
    ap.add_argument("--eval_out_dir", default="", help="Optional override; defaults to <work_dir>/eval")
    ap.add_argument("--prompt_mode", choices=["full", "empty"], default="full")
    ap.add_argument(
        "--eval_phase",
        choices=["nll_only", "generation_only", "both"],
        default="both",
        help="EXE-261102-53 phase separation: nll_only, generation_only, or both (default)",
    )
    ap.add_argument(
        "--bind_nll_manifest_json",
        default="",
        help="Optional path to Step 1 nll_only eval_manifest JSON to verify checkpoint/ID/donor/empty-prefix parity in generation_only phase",
    )
    ap.add_argument("--eval_pure", action="store_true", help="Include Row 1 pure generation & NLL when --rows=auto or step3s_auto")
    ap.add_argument("--rows", default="auto", help="Row selection: auto, all, seed_rows, step3s_auto, rows2to6, row1_pure, or comma-separated row names")
    ap.add_argument("--run_id", default="", help="Optional run_id suffix for restarting interrupted eval_rows without deleting files")
    ap.add_argument("--seed", type=int, default=2047)
    ap.add_argument("--steps", type=int, default=1500)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--max_new_tokens", type=int, default=512)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--host_profile", choices=["server", "local4090"], default="server")
    ap.add_argument("--microbatch_grad_accum4", action="store_true", default=True, help="L3: Use microbatch=1 x grad_accum=4 per step")
    ap.add_argument("--gpu_claims_path", default="~/GPU_CLAIMS.md")
    ap.add_argument("--allow_cpu", action="store_true")
    ap.add_argument("--cpu_smoke_test", action="store_true", help="Allow tiny synthetic CPU dry-run of server modes when --allow_cpu and --device cpu")
    args = ap.parse_args()

    if args.selftest or args.mode == "selftest":
        run_selftest(Path(args.selftest_out_json), Path(args.selftest_out_log))
    elif args.mode == "g0":
        run_server_g0(args)
    elif args.mode == "train_r_and_pconst":
        run_server_train_r_and_pconst(args)
    elif args.mode == "eval_rows":
        run_server_eval_rows(args)


if __name__ == "__main__":
    main()
