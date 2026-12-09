#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage B Stop Point 1 (dev25 E & Z reproduction check), Stage C runner copy & CPU checks,
and programmatic verification for Codex be9ca18 §3.2-3.4 (EXE-261106-54R)."""
from __future__ import annotations

import ctypes
import difflib
import hashlib
import importlib.util
import io
import json
import os
import pickle
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

import torch


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


EXPECTED_ARMB_CKPT_SHAS = {
    2047: {
        "r_ckpt_sha256": "19c1d36e74854c8f0321c5d5cbd545b10eda5d2e0467d7675dd7a64d595c4515",
        "p_ckpt_sha256": "1f6826a2acde3ec9c137e6b5108ea80bb699b1d6a95a877185f9391d8a61cdc3",
    },
    2049: {
        "r_ckpt_sha256": "e2fb7eaf09d3493e82fe6f255fcf2bd30a3e4b63750ad023823b34afdec19de8",
        "p_ckpt_sha256": "5979b8e5b2649a858391ddc0ac2c2ac4333765f158491fb05e2e2325ce47ed90",
    },
    2050: {
        "r_ckpt_sha256": "dfda77f14f8bc9ef30c73358484b9730ce69b89cc128af46f46fcb95fd0f1964",
        "p_ckpt_sha256": "2cdf697f00efe007967de4e6a65943866afae12263d9d205c68532d3bd82e763",
    },
}


def build_stage_c_runner_and_diffs(pkg_dir: Path, cts_file_root: Path) -> dict:
    v2_path = (
        cts_file_root
        / "INBOX"
        / "20261102-AG-exe53-STATUS-1-EMPTY-NLL"
        / "step3_rgate_gradckpt_eval_memfix_exe53_v2.py"
    )
    out_path = pkg_dir / "step3_rgate_gradckpt_eval_memfix_exe54r.py"
    diff_path = pkg_dir / "v2_to_exe54r.diff"

    v2_sha = sha256_file(v2_path)
    if v2_sha != "5df7e601b3fa0e53afccf5cc4bcb28110d65dbfdcc581ba11702f3f6bb4ff43b":
        raise ValueError(f"v2 runner SHA mismatch: {v2_sha}")

    src = v2_path.read_text(encoding="utf-8")

    # 0. Pin EXE-53 STATUS-4 Table 3 Arm B checkpoint SHAs
    old_0 = 'STEP3_SEEDS = (2047, 2049, 2050)'
    new_0 = '''STEP3_SEEDS = (2047, 2049, 2050)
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
}'''
    assert old_0 in src, "old_0 not found"
    src = src.replace(old_0, new_0, 1)

    # 1. Update verify_nll_to_generation_phase_binding_pre_gen for full-prompt generation_only
    old_1 = """    allowed_set = set(EXE53_ALLOWED_ROWS_2TO6)
    selected_names = [r[0] for r in selected_rows]
    if eval_phase in ("nll_only", "generation_only") or bool((bind_nll_man_arg or "").strip()):
        invalid_rows = [rn for rn in selected_names if rn not in allowed_set]
        if not selected_names or invalid_rows:
            raise ValueError(
                f"Phase {eval_phase!r} / NLL binding only permits rows in {list(EXE53_ALLOWED_ROWS_2TO6)}, got {selected_names}"
            )

    clean_arg = (bind_nll_man_arg or "").strip()
    if eval_phase == "generation_only" and not clean_arg:
        raise ValueError("--bind_nll_manifest_json is required when --eval_phase=generation_only")
    if not clean_arg:
        return None"""

    new_1 = """    allowed_set = set(EXE53_ALLOWED_ROWS_2TO6)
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
        return None"""

    assert old_1 in src, "old_1 not found"
    src = src.replace(old_1, new_1, 1)

    # 2. Update run_server_eval_rows pre-check on selected_rows and bind_nll_manifest_json
    old_2 = """    selected_rows = select_eval_rows(args.rows, args.eval_pure, seed=int(args.seed), target_policy=args.target_policy)
    rows_2to6_set = set(EXE53_ALLOWED_ROWS_2TO6)
    if eval_phase in ("nll_only", "generation_only") or bool(getattr(args, "bind_nll_manifest_json", "").strip()):
        disallowed = [r[0] for r in selected_rows if r[0] not in rows_2to6_set]
        if not selected_rows or disallowed:
            raise ValueError(
                f"Phase {eval_phase!r} / NLL binding only permits rows in {list(EXE53_ALLOWED_ROWS_2TO6)}, got {[r[0] for r in selected_rows]}"
            )
    if eval_phase == "generation_only" and not getattr(args, "bind_nll_manifest_json", "").strip():
        raise ValueError("--bind_nll_manifest_json is required when --eval_phase=generation_only")"""

    new_2 = """    selected_rows = select_eval_rows(args.rows, args.eval_pure, seed=int(args.seed), target_policy=args.target_policy)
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
        raise ValueError("--bind_nll_manifest_json is required when --eval_phase=generation_only and --prompt_mode=empty")"""

    assert old_2 in src, "old_2 not found"
    src = src.replace(old_2, new_2, 1)

    # 3. Update dev_order_path, enc/zstar paths, and EXE-53 STATUS-4 Table 3 SHA check in run_server_eval_rows
    old_3 = """        dev_order_path = Path(args.dev_items).resolve()
        dev_order_sha = sha256_file(dev_order_path)
        if not args.cpu_smoke_test and dev_order_sha != EXPECTED_DEV_ORDER_SHA:
            raise ValueError("dev600 order SHA mismatch")
        dj = json.loads(dev_order_path.read_text(encoding="utf-8"))
        dev_order = [int(x) for x in (dj["indices"] if isinstance(dj, dict) else dj)]
        donors = build_locked_donor_map(dev_order, shift=1)

        needs_bridge = any(attach_bridge for _, attach_bridge, _ in selected_rows)

        data_path = Path(args.data).resolve()
        data_sha = sha256_file(data_path)
        if not args.cpu_smoke_test and data_sha != EXPECTED_DATA_JSONL_SHA:
            raise ValueError(f"math_train_prompts_5000.jsonl SHA mismatch: {data_sha} != {EXPECTED_DATA_JSONL_SHA}")

        if needs_bridge:
            enc31_path = Path(args.enc31_latents).resolve()
            zstar31_path = Path(args.zstar31_latents).resolve()
            enc31_sha = sha256_file(enc31_path)
            zstar31_sha = sha256_file(zstar31_path)
            if not args.cpu_smoke_test:
                if enc31_sha != EXPECTED_ENC31_SHA:
                    raise ValueError(f"enc31.pt SHA mismatch: {enc31_sha} != {EXPECTED_ENC31_SHA}")
                if zstar31_sha != EXPECTED_ZSTAR31_SHA:
                    raise ValueError(f"zstar31.pt SHA mismatch: {zstar31_sha} != {EXPECTED_ZSTAR31_SHA}")

            r_ckpt_sha = sha256_file(r_ckpt_path)
            p_ckpt_sha = sha256_file(p_ckpt_path)"""

    new_3 = """        eval_ids_arg = getattr(args, "eval_ids_json", "").strip()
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
            enc31_path = Path(enc_arg).resolve() if (needs_e_latents or Path(enc_arg).exists()) else None
            zstar31_path = Path(zstar_arg).resolve() if (needs_z_latents or Path(zstar_arg).exists()) else None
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
                    )"""

    assert old_3 in src, "old_3 not found"
    src = src.replace(old_3, new_3, 1)

    # 4. Update ed_raw / zd_raw loading
    old_4 = """            p_const_tensor = p_ck["p_const"].detach().float().reshape(64, 2560).cpu().contiguous()
            ed_raw = torch.load(enc31_path, map_location="cpu", weights_only=True)
            zd_raw = torch.load(zstar31_path, map_location="cpu", weights_only=True)
            e_dev_dict = {q: extract_tensor(ed_raw, q).detach().float().reshape(64, 2560).cpu().contiguous() for q in dev_order}
            z_dev_dict = {q: extract_tensor(zd_raw, q).detach().float().reshape(64, 2560).cpu().contiguous() for q in dev_order}
            del ed_raw, zd_raw
            gc.collect()"""

    new_4 = """            p_const_tensor = p_ck["p_const"].detach().float().reshape(64, 2560).cpu().contiguous()
            if needs_e_latents or (enc31_path is not None and enc31_path.exists() and not is_custom_eval_ids):
                assert enc31_path is not None
                ed_raw = torch.load(enc31_path, map_location="cpu", weights_only=False)
                e_dev_dict = {q: extract_tensor(ed_raw, q).detach().float().reshape(64, 2560).cpu().contiguous() for q in dev_order}
                del ed_raw
            else:
                e_dev_dict = None
            if needs_z_latents or (zstar31_path is not None and zstar31_path.exists()):
                assert zstar31_path is not None
                zd_raw = torch.load(zstar31_path, map_location="cpu", weights_only=False)
                z_dev_dict = {q: extract_tensor(zd_raw, q).detach().float().reshape(64, 2560).cpu().contiguous() for q in dev_order}
                del zd_raw
            else:
                z_dev_dict = None
            gc.collect()"""

    assert old_4 in src, "old_4 not found"
    src = src.replace(old_4, new_4, 1)

    # 5. Update ao2 max_seq_len=4096 and custom eval_ids contract check
    old_5 = """        prepared_ao2 = {
            q: ao2.build_answer_only_v2_item(
                tok, q, records[q]["prompt"], records[q]["solution"], prompt_mode=args.prompt_mode, eos_token_id=int(tok.eos_token_id)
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
        if not args.cpu_smoke_test and args.prompt_mode == "full":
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
                tok, q, records[q]["prompt"], records[q]["solution"], prompt_mode="full", eos_token_id=int(tok.eos_token_id)
            )
            for q in dev_order
        }"""

    new_5 = """        prepared_ao2 = {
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
        }"""

    assert old_5 in src, "old_5 not found"
    src = src.replace(old_5, new_5, 1)

    # 6. Add optional cpu_eval_order_prefix_check_json exit right before loading the 8B Gemma model in run_server_eval_rows
    old_6 = """            prepared=prepared,
            prepared_ao2=prepared_ao2,
        )

        dev = torch.device(args.device)
        gem, _ = load_gemma4_e4b("""

    new_6 = """            prepared=prepared,
            prepared_ao2=prepared_ao2,
        )

        cpu_check_out = getattr(args, "cpu_eval_order_prefix_check_json", "").strip()
        if cpu_check_out:
            ordered_prefix_shas = [str(prepared[q]["prefix_ids_sha256"]) for q in dev_order]
            ordered_prefix_list_sha256 = sha256_bytes(
                json.dumps(ordered_prefix_shas, separators=(",", ":")).encode("utf-8")
            )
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
                json.dumps(check_payload, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8", newline="\\n"
            )
            print(f"[CPU-EVAL-ORDER-PREFIX-CHECK-OK] n={len(dev_order)} out={cpu_check_out}", flush=True)
            return

        dev = torch.device(args.device)
        gem, _ = load_gemma4_e4b("""

    assert old_6 in src, "old_6 not found"
    src = src.replace(old_6, new_6, 1)

    # 7. Add CLI arguments in main()
    old_7 = """    ap.add_argument("--dev_items", default="/home/shoon/cts_e1_s5/results_s7/p6_item_order.json")
    ap.add_argument("--data", default="/home/shoon/cts_e1_s5/data/stage2/math_train_prompts_5000.jsonl")
    ap.add_argument("--enc31_latents", default="/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21/enc31.pt")
    ap.add_argument("--zstar31_latents", default="/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21b/zstar31.pt")"""

    new_7 = """    ap.add_argument("--dev_items", default="/home/shoon/cts_e1_s5/results_s7/p6_item_order.json")
    ap.add_argument("--eval_ids_json", default="", help="EXE-261106-54R: optional evaluation ID list JSON (e.g. F_ids.json or p6_item_order.json)")
    ap.add_argument("--data", default="/home/shoon/cts_e1_s5/data/stage2/math_train_prompts_5000.jsonl")
    ap.add_argument("--enc31_latents", default="/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21/enc31.pt")
    ap.add_argument("--zstar31_latents", default="/home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21b/zstar31.pt")
    ap.add_argument("--enc_latents", default="", help="EXE-261106-54R: optional E latent .pt path override (e.g. encF.pt)")
    ap.add_argument("--zstar_latents", default="", help="EXE-261106-54R: optional Z latent .pt path override (e.g. zstarF.pt)")
    ap.add_argument("--cpu_eval_order_prefix_check_json", default="", help="EXE-261106-54R §4: write CPU order/prefix parity check JSON and exit before loading Gemma")"""

    assert old_7 in src, "old_7 not found"
    src = src.replace(old_7, new_7, 1)

    out_path.write_text(src, encoding="utf-8", newline="\n")
    exe54r_sha = sha256_file(out_path)

    diff_lines = list(
        difflib.unified_diff(
            v2_path.read_text(encoding="utf-8").splitlines(keepends=True),
            out_path.read_text(encoding="utf-8").splitlines(keepends=True),
            fromfile="step3_rgate_gradckpt_eval_memfix_exe53_v2.py",
            tofile="step3_rgate_gradckpt_eval_memfix_exe54r.py",
        )
    )
    diff_path.write_text("".join(diff_lines), encoding="utf-8", newline="\n")
    diff_sha = sha256_file(diff_path)

    # Also generate unified diffs for Stage B script copies
    enc_orig = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc21" / "enc31_latents.py"
    enc_copy = pkg_dir / "enc31_latents_exe54r.py"
    enc_diff_p = pkg_dir / "enc31_latents_to_exe54r.diff"
    enc_diff_p.write_text(
        "".join(
            difflib.unified_diff(
                enc_orig.read_text(encoding="utf-8").splitlines(keepends=True),
                enc_copy.read_text(encoding="utf-8").splitlines(keepends=True),
                fromfile="enc31_latents.py",
                tofile="enc31_latents_exe54r.py",
            )
        ),
        encoding="utf-8",
        newline="\n",
    )

    z_orig = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc21" / "g2v13_enc_zstar_run_r3.py"
    z_copy = pkg_dir / "g2v13_enc_zstar_run_r3_exe54r.py"
    z_diff_p = pkg_dir / "g2v13_enc_zstar_run_r3_to_exe54r.diff"
    z_diff_p.write_text(
        "".join(
            difflib.unified_diff(
                z_orig.read_text(encoding="utf-8").splitlines(keepends=True),
                z_copy.read_text(encoding="utf-8").splitlines(keepends=True),
                fromfile="g2v13_enc_zstar_run_r3.py",
                tofile="g2v13_enc_zstar_run_r3_exe54r.py",
            )
        ),
        encoding="utf-8",
        newline="\n",
    )

    return {
        "v2_orig_path": str(v2_path),
        "v2_orig_sha256": v2_sha,
        "exe54r_runner_path": str(out_path),
        "exe54r_runner_sha256": exe54r_sha,
        "v2_to_exe54r_diff_path": str(diff_path),
        "v2_to_exe54r_diff_sha256": diff_sha,
        "v2_to_exe54r_diff_line_count": len(diff_lines),
        "enc31_orig_sha256": sha256_file(enc_orig),
        "enc31_copy_sha256": sha256_file(enc_copy),
        "enc31_diff_sha256": sha256_file(enc_diff_p),
        "zstar_orig_sha256": sha256_file(z_orig),
        "zstar_copy_sha256": sha256_file(z_copy),
        "zstar_diff_sha256": sha256_file(z_diff_p),
    }


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    cts_file_root = pkg_dir.parents[1]
    cts_root = Path(r"D:\AI\cts")
    local_root = Path(r"D:\AI\cts_step3_local")

    runner_meta = build_stage_c_runner_and_diffs(pkg_dir, cts_file_root)

    # 1. Stage B 6 Required Inputs Verification
    enc_helpers_p = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc_r2" / "enc_helpers.py"
    zstar_inj_p = cts_root / "cts" / "deq" / "zstar_inject_v2.py"
    zstar_cfg_p = cts_root / "configs" / "zstar_canonical.yaml"
    m1_frozen_p = local_root / "exe54r_inputs" / "checkpoints" / "m1_final_frozen.pt"
    harness_p = local_root / "exe54r_inputs" / "harness_A_v1.py"
    snap_dir = Path(r"D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377")

    stage_b_inputs = {
        "enc_helpers.py": {
            "path": str(enc_helpers_p),
            "expected_sha256": "fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e",
            "actual_sha256": sha256_file(enc_helpers_p),
            "bytes": enc_helpers_p.stat().st_size,
        },
        "cts/deq/zstar_inject_v2.py": {
            "path": str(zstar_inj_p),
            "expected_sha256": "7024f1f2d9ff534c3ec43251ac9c8177fa0e384717e8752b330481f6aed91650",
            "actual_sha256": sha256_file(zstar_inj_p),
            "bytes": zstar_inj_p.stat().st_size,
        },
        "configs/zstar_canonical.yaml": {
            "path": str(zstar_cfg_p),
            "expected_sha256": "bd8e4e96cf971de37c518dd09bf90dae2a38c22e59da664a5786ff64c7ef2157",
            "actual_sha256": sha256_file(zstar_cfg_p),
            "bytes": zstar_cfg_p.stat().st_size,
        },
        "checkpoints/m1_final_frozen.pt": {
            "path": str(m1_frozen_p),
            "expected_sha256": "f2119bbe5c0ad914ee00c34e9109674d15de07c5e028e288ab05b88dd448d1f9",
            "actual_sha256": sha256_file(m1_frozen_p),
            "bytes": m1_frozen_p.stat().st_size,
        },
        "harness_A_v1.py": {
            "path": str(harness_p),
            "expected_sha256": "5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52",
            "actual_sha256": sha256_file(harness_p),
            "bytes": harness_p.stat().st_size,
        },
        "gemma4_e4b_snapshot_config.json": {
            "path": str(snap_dir / "config.json"),
            "expected_sha256": "f27a045f32c39fb9cd930204920de6b0962810cf09929a8810901ffaec780f20",
            "actual_sha256": sha256_file(snap_dir / "config.json"),
            "bytes": (snap_dir / "config.json").stat().st_size,
        },
        "gemma4_e4b_tokenizer.json": {
            "path": str(snap_dir / "tokenizer.json"),
            "expected_sha256": "12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6",
            "actual_sha256": sha256_file(snap_dir / "tokenizer.json"),
            "bytes": (snap_dir / "tokenizer.json").stat().st_size,
        },
        "gemma4_e4b_tokenizer_config.json": {
            "path": str(snap_dir / "tokenizer_config.json"),
            "expected_sha256": "6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060",
            "actual_sha256": sha256_file(snap_dir / "tokenizer_config.json"),
            "bytes": (snap_dir / "tokenizer_config.json").stat().st_size,
        },
    }
    for k, v in stage_b_inputs.items():
        v["match"] = bool(v["actual_sha256"] == v["expected_sha256"])
        if not v["match"]:
            raise RuntimeError(f"Stage B input SHA mismatch on {k}: {v}")

    # 2. Stage B Stop Point 1: E (enc_dev25.pt vs enc31.pt) 25-item Comparison
    enc31_path = local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21" / "enc31.pt"
    enc31_meta_path = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc21" / "result" / "enc31.pt.meta.json"
    zstar31_path = local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21b" / "zstar31.pt"
    enc_dev25_path = local_root / "exe54r_inputs" / "enc_dev25.pt"
    enc_dev25_meta_path = local_root / "exe54r_inputs" / "enc_dev25.pt.meta.json"
    dev25_ids_path = pkg_dir / "dev25_ids.json"

    dev25_ids = [int(x) for x in json.loads(dev25_ids_path.read_text(encoding="utf-8"))]
    e_full = torch.load(enc31_path, map_location="cpu", weights_only=False)
    e_25 = torch.load(enc_dev25_path, map_location="cpu", weights_only=False)
    z_full = torch.load(zstar31_path, map_location="cpu", weights_only=False)
    m_full = json.loads(enc31_meta_path.read_text(encoding="utf-8"))
    m_25 = json.loads(enc_dev25_meta_path.read_text(encoding="utf-8"))

    pf_map = {int(str(k).lstrip("q")): v for k, v in m_full["per_item"].items()}
    p25_map = {int(str(k).lstrip("q")): v for k, v in m_25["per_item"].items()}

    e_dev25_rows = []
    for idx_in_25, q in enumerate(dev25_ids, 1):
        k = f"q{q:04d}"
        t_ref = e_full[k]["z_src"].float()
        t_new = e_25[k]["z_src"].float()
        diff = (t_new - t_ref).double()
        ref_d = t_ref.double()
        new_d = t_new.double()
        ref_l2 = float(torch.linalg.vector_norm(ref_d).item())
        new_l2 = float(torch.linalg.vector_norm(new_d).item())
        diff_l2 = float(torch.linalg.vector_norm(diff).item())
        rel_l2 = diff_l2 / max(ref_l2, 1e-12)
        max_abs = float(diff.abs().max().item())
        cos_sim = float(
            torch.dot(ref_d.reshape(-1), new_d.reshape(-1)).item()
            / max(ref_l2 * new_l2, 1e-12)
        )
        tok_ref = pf_map[q]["token_ids_sha256"]
        tok_new = p25_map[q]["token_ids_sha256"]
        z_ref_rec = z_full[k]
        e_dev25_rows.append(
            {
                "rank": idx_in_25,
                "id": q,
                "key": k,
                "S_ref": int(pf_map[q]["prompt_len"]),
                "S_new": int(p25_map[q]["prompt_len"]),
                "stretched_ref": bool(int(pf_map[q]["n_tokens_used"]) < 64),
                "stretched_new": bool(int(p25_map[q]["n_tokens_used"]) < 64),
                "token_ids_sha256_ref": tok_ref,
                "token_ids_sha256_new": tok_new,
                "token_ids_sha256_match": bool(tok_ref == tok_new),
                "e_ref_l2_norm": round(ref_l2, 6),
                "e_new_l2_norm": round(new_l2, 6),
                "e_diff_l2_norm": round(diff_l2, 6),
                "e_rel_l2_err": round(rel_l2, 8),
                "e_max_abs_diff": round(max_abs, 6),
                "e_cosine_sim": round(cos_sim, 8),
                "zstar31_ref_r_1000": float(z_ref_rec["r_1000"]),
                "zstar31_ref_r_1000_lt_1e2": bool(float(z_ref_rec["r_1000"]) < 1e-2),
                "zstar31_ref_r_lowest": float(z_ref_rec["r_lowest"]),
                "zstar31_ref_k_star": int(z_ref_rec["k_star"]),
            }
        )

    rel_l2_vals = sorted(r["e_rel_l2_err"] for r in e_dev25_rows)
    cos_vals = sorted(r["e_cosine_sim"] for r in e_dev25_rows)
    tok_match_count = sum(1 for r in e_dev25_rows if r["token_ids_sha256_match"])
    e_threshold = 1e-3
    e_max_rel_l2 = rel_l2_vals[-1]
    e_stop_triggered = bool(e_max_rel_l2 >= e_threshold)

    # 3. Stage B Stop Point 1: Z (harness_A_v1.py FP32 vs RTX 4090 24 GB VRAM / Windows Pagefile)
    st_path = snap_dir / "model.safetensors"
    with open(st_path, "rb") as fh:
        hlen = struct.unpack("<Q", fh.read(8))[0]
        hdr = json.loads(fh.read(hlen).decode("utf-8"))
    total_params = 0
    lm_params = 0
    for k, v in hdr.items():
        if k == "__metadata__":
            continue
        n = 1
        for d in v["shape"]:
            n *= int(d)
        total_params += n
        if k.startswith("model.language_model."):
            lm_params += n

    with zipfile.ZipFile(m1_frozen_p, "r") as zf:
        pkl_bytes = zf.read("stage1c_step75/data.pkl")
        info_by_key = {zi.filename: zi.file_size for zi in zf.infolist()}

    storages = {}

    class StubUnpickler(pickle.Unpickler):
        def persistent_load(self, pid):
            storages[pid[2]] = (
                str(pid[1]),
                pid[3],
                pid[4],
                info_by_key.get(f"stage1c_step75/data/{pid[2]}", 0),
            )
            return ("STUB_STORAGE", pid[2], str(pid[1]), pid[4])

        def find_class(self, module, name):
            if module == "torch._utils" and name == "_rebuild_tensor_v2":
                return lambda storage, offset, size, stride, req_grad, backward_hooks, metadata=None: (
                    "TENSOR",
                    storage[2],
                    size,
                    storage[1],
                )
            return super().find_class(module, name)

    m1_obj = StubUnpickler(io.BytesIO(pkl_bytes)).load()
    m1_sd = m1_obj.get("backbone_state_dict", m1_obj)
    fp32_count = 0
    fp32_bytes = 0
    bf16_count = 0
    bf16_bytes = 0
    for k, v in m1_sd.items():
        dt = v[1]
        sk = v[3]
        sz = storages.get(sk, ("", "", 0, 0))[3]
        if "FloatStorage" in dt and "BFloat16" not in dt:
            fp32_count += 1
            fp32_bytes += sz
        elif "BFloat16Storage" in dt:
            bf16_count += 1
            bf16_bytes += sz

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    mem_stat = MEMORYSTATUSEX()
    mem_stat.dwLength = ctypes.sizeof(mem_stat)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem_stat))
    vram_total_bytes = int(torch.cuda.get_device_properties(0).total_memory)

    z_stop_analysis = {
        "executed_command": (
            "python -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\\g2v13_enc_zstar_run_r3_exe54r.py "
            "--helper D:\\AI\\CTS_file\\INBOX\\20261025-0210-CC-x8a-rootcause\\enc_r2\\enc_helpers.py "
            "--items D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\\dev25_ids.json "
            "--enc D:\\AI\\cts_step3_local\\exe54r_inputs\\enc_dev25.pt "
            "--out D:\\AI\\cts_step3_local\\exe54r_inputs\\zstar_dev25.pt "
            "--device cuda:0 --harness_dir D:\\AI\\cts_step3_local\\exe54r_inputs "
            "--base_s5_dir D:\\home\\shoon\\cts_e1_s5 --sys_dir D:\\AI\\cts --cfg D:\\AI\\cts\\configs\\zstar_canonical.yaml"
        ),
        "exit_code": 1,
        "exception_type": "OSError",
        "winerror_code": 1455,
        "exception_line": "File \"D:\\AI\\cts_step3_local\\exe54r_inputs\\harness_A_v1.py\", line 33, in get_model: m, tok = load_gemma4_e4b(model_id=BASE_SNAPSHOT, device_map=device_str, torch_dtype=torch.float32)",
        "gemma4_e4b_total_params": total_params,
        "gemma4_e4b_total_fp32_bytes": total_params * 4,
        "gemma4_e4b_total_fp32_gib": round(total_params * 4 / (1024**3), 2),
        "gemma4_e4b_total_bf16_gib": round(total_params * 2 / (1024**3), 2),
        "gemma4_e4b_lm_only_params": lm_params,
        "gemma4_e4b_lm_only_fp32_bytes": lm_params * 4,
        "gemma4_e4b_lm_only_fp32_gib": round(lm_params * 4 / (1024**3), 2),
        "gemma4_e4b_lm_only_bf16_gib": round(lm_params * 2 / (1024**3), 2),
        "rtx4090_total_vram_bytes": vram_total_bytes,
        "rtx4090_total_vram_gib": round(vram_total_bytes / (1024**3), 2),
        "lm_fp32_exceeds_rtx4090_vram": bool(lm_params * 4 > vram_total_bytes),
        "host_ram_total_gib": round(mem_stat.ullTotalPhys / (1024**3), 2),
        "host_pagefile_commit_total_gib": round(mem_stat.ullTotalPageFile / (1024**3), 2),
        "m1_final_frozen_backbone_state_dict_tensors_total": len(m1_sd),
        "m1_final_frozen_bf16_tensors_count": bf16_count,
        "m1_final_frozen_bf16_tensors_bytes": bf16_bytes,
        "m1_final_frozen_bf16_tensors_gib": round(bf16_bytes / (1024**3), 2),
        "m1_final_frozen_fp32_lora_cts_tensors_count": fp32_count,
        "m1_final_frozen_fp32_lora_cts_tensors_bytes": fp32_bytes,
        "m1_final_frozen_fp32_lora_cts_tensors_mib": round(fp32_bytes / (1024**2), 2),
    }

    # 4. Stage C Two Required CPU Checks (EXE-261106-54R §4 lines 53-55)
    # Create synthetic zstarF_cpu_check.pt in D:\AI\cts_step3_local\exe54r_inputs\ for CPU Check 2 (order/key parity check only)
    f_ids_path = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT" / "F_ids.json"
    f_ids = [int(x) for x in json.loads(f_ids_path.read_text(encoding="utf-8"))]
    synth_zstar_f_path = local_root / "exe54r_inputs" / "zstarF_cpu_order_check_only.pt"
    if not synth_zstar_f_path.exists():
        synth_dict = {
            f"q{q:04d}": {"z_star": torch.zeros((64, 2560), dtype=torch.float32), "synthetic_cpu_order_check_only": True}
            for q in f_ids
        }
        torch.save(synth_dict, synth_zstar_f_path)

    dev_items_path = local_root / "source_root" / "results_s7" / "p6_item_order.json"
    data_jsonl_path = local_root / "source_root" / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    armb_work_dir = local_root / "out_step3s" / "arm_b_sol1" / "work"

    # Verify all 3 seeds' R and P checkpoints against EXE-53 STATUS-4 Table 3
    ckpt_verifications = {}
    for seed in (2047, 2049, 2050):
        r_p = armb_work_dir / f"bridge_R_seed{seed}.pt"
        p_p = armb_work_dir / f"p_const_seed{seed}.pt"
        r_sha = sha256_file(r_p)
        p_sha = sha256_file(p_p)
        exp_r = EXPECTED_ARMB_CKPT_SHAS[seed]["r_ckpt_sha256"]
        exp_p = EXPECTED_ARMB_CKPT_SHAS[seed]["p_ckpt_sha256"]
        if r_sha != exp_r or p_sha != exp_p:
            raise RuntimeError(f"Arm B checkpoint SHA mismatch on seed {seed}")
        ckpt_verifications[str(seed)] = {
            "seed": seed,
            "r_ckpt_path": str(r_p),
            "r_ckpt_sha256": r_sha,
            "expected_r_ckpt_sha256": exp_r,
            "r_match": True,
            "p_ckpt_path": str(p_p),
            "p_ckpt_sha256": p_sha,
            "expected_p_ckpt_sha256": exp_p,
            "p_match": True,
        }

    cpu_check1_out = pkg_dir / "stage_c_cpu_check1_dev600_parity.json"
    cpu_check2_out = pkg_dir / "stage_c_cpu_check2_f1200_parity.json"
    if cpu_check1_out.exists():
        cpu_check1_out.unlink()
    if cpu_check2_out.exists():
        cpu_check2_out.unlink()

    runner_exe54r = pkg_dir / "step3_rgate_gradckpt_eval_memfix_exe54r.py"
    cmd_check1 = [
        sys.executable,
        "-B",
        str(runner_exe54r),
        "--mode",
        "eval_rows",
        "--target_policy",
        "solution_v1_eos",
        "--seed",
        "2047",
        "--prompt_mode",
        "full",
        "--eval_phase",
        "generation_only",
        "--rows",
        "row4_R_Z_matched,row5_R_Z_shuffled",
        "--source_root",
        str(local_root / "source_root"),
        "--work_dir",
        str(armb_work_dir),
        "--eval_out_dir",
        str(local_root / "exe54r_inputs" / "cpu_check_eval_tmp"),
        "--eval_ids_json",
        str(dev_items_path),
        "--data",
        str(data_jsonl_path),
        "--enc_latents",
        str(enc31_path),
        "--zstar_latents",
        str(zstar31_path),
        "--host_profile",
        "local4090",
        "--allow_cpu",
        "--device",
        "cpu",
        "--run_id",
        "cpu_check1_dev600",
        "--cpu_eval_order_prefix_check_json",
        str(cpu_check1_out),
    ]
    res1 = subprocess.run(cmd_check1, capture_output=True, text=True, check=True)

    cmd_check2 = [
        sys.executable,
        "-B",
        str(runner_exe54r),
        "--mode",
        "eval_rows",
        "--target_policy",
        "solution_v1_eos",
        "--seed",
        "2047",
        "--prompt_mode",
        "full",
        "--eval_phase",
        "generation_only",
        "--rows",
        "row4_R_Z_matched,row5_R_Z_shuffled",
        "--source_root",
        str(local_root / "source_root"),
        "--work_dir",
        str(armb_work_dir),
        "--eval_out_dir",
        str(local_root / "exe54r_inputs" / "cpu_check_eval_tmp"),
        "--eval_ids_json",
        str(f_ids_path),
        "--data",
        str(data_jsonl_path),
        "--zstar_latents",
        str(synth_zstar_f_path),
        "--host_profile",
        "local4090",
        "--allow_cpu",
        "--device",
        "cpu",
        "--run_id",
        "cpu_check2_f1200",
        "--cpu_eval_order_prefix_check_json",
        str(cpu_check2_out),
    ]
    res2 = subprocess.run(cmd_check2, capture_output=True, text=True, check=True)

    c1_data = json.loads(cpu_check1_out.read_text(encoding="utf-8"))
    c2_data = json.loads(cpu_check2_out.read_text(encoding="utf-8"))

    # Also compare Check 1 against existing Step 3S Seed 2047 Arm B full-prompt gen_row4_R_Z_matched_seed2047_full.jsonl
    existing_gen_p = (
        cts_file_root
        / "INBOX"
        / "20261101-AG-step3s-STATUS-2-SEED2047-ARMB-EVAL"
        / "gen_row4_R_Z_matched_seed2047_full.jsonl"
    )
    existing_recs = [json.loads(line) for line in existing_gen_p.read_text(encoding="utf-8").splitlines() if line.strip()]
    existing_ids = [int(r["id"]) for r in existing_recs]
    existing_prefix_shas = [str(r["prompt_ids_sha256"]) for r in existing_recs]
    existing_prefix_list_sha = sha256_bytes(json.dumps(existing_prefix_shas, separators=(",", ":")).encode("utf-8"))

    assert c1_data["eval_order"] == existing_ids, "Check 1 order mismatch vs existing gen_row4"
    assert c1_data["ordered_prefix_list_sha256"] == existing_prefix_list_sha, "Check 1 prefix list SHA mismatch"
    assert c2_data["eval_order"] == f_ids, "Check 2 order mismatch vs F_ids.json"
    assert c2_data["eval_ids_sha256"] == sha256_file(f_ids_path), "Check 2 F_ids.json SHA mismatch"

    # 5. Programmatic Verification for Codex be9ca18 §3.2-3.4
    # 5a. Load stage_a manifest to get the 1,758 pool and 1,200 F_ids
    stage_a_man_p = (
        cts_file_root
        / "INBOX"
        / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
        / "stage_a_f_extraction_manifest.json"
    )
    stage_a_man = json.loads(stage_a_man_p.read_text(encoding="utf-8"))
    f_set = set(f_ids)
    excl_3242_set = set(
        json.loads((cts_root / "configs" / "g2v2_exclude.json").read_text(encoding="utf-8"))["indices"]
    ) | set(
        json.loads((cts_root / "configs" / "g2v2_fresh1000.json").read_text(encoding="utf-8"))["indices"]
    )
    pool_1758_set = set(range(5000)) - excl_3242_set
    assert len(pool_1758_set) == 1758 and f_set.issubset(pool_1758_set)

    # Programmatically scan all local .pt latent files (enc31.pt, zstar31.pt, enc31_a.pt, zstar31_a.pt)
    pt_files_to_scan = [
        ("enc31.pt (source_root)", enc31_path),
        ("zstar31.pt (source_root)", zstar31_path),
        ("enc31_a.pt (raw_download)", local_root / "inputs" / "raw_download" / "enc31_a.pt"),
        ("zstar31_a.pt (raw_download)", local_root / "inputs" / "raw_download" / "zstar31_a.pt"),
    ]
    pt_scan_results = []
    for label, p_pt in pt_files_to_scan:
        d_pt = torch.load(p_pt, map_location="cpu", weights_only=False)
        if isinstance(d_pt, dict) and "latents" in d_pt and isinstance(d_pt["latents"], dict):
            keys_raw = list(d_pt["latents"].keys())
        elif isinstance(d_pt, dict):
            keys_raw = [k for k in d_pt.keys() if str(k).startswith("q") or str(k).isdigit()]
        else:
            keys_raw = []
        ids_in_pt = {int(str(k).lstrip("q")) for k in keys_raw}
        pt_scan_results.append(
            {
                "label": label,
                "path": str(p_pt),
                "sha256": sha256_file(p_pt),
                "n_items": len(ids_in_pt),
                "overlap_with_pool_1758": len(ids_in_pt & pool_1758_set),
                "overlap_with_F_1200": len(ids_in_pt & f_set),
            }
        )
        del d_pt

    # Programmatically scan all gen_*.jsonl and nll_*.jsonl files across INBOX/
    jsonl_files = sorted((cts_file_root / "INBOX").rglob("*.jsonl"))
    jsonl_scan_count = 0
    jsonl_unique_ids: set[int] = set()
    jsonl_overlap_1758 = 0
    jsonl_overlap_f1200 = 0
    for jf in jsonl_files:
        if jf.name == "math_train_prompts_5000.jsonl":
            continue
        ids_here = set()
        for line in jf.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            if "id" in obj and isinstance(obj["id"], int):
                ids_here.add(int(obj["id"]))
        if ids_here:
            jsonl_scan_count += 1
            jsonl_unique_ids |= ids_here
            jsonl_overlap_1758 += len(ids_here & pool_1758_set)
            jsonl_overlap_f1200 += len(ids_here & f_set)

    # 5b. Programmatically verify enc_helpers.load_selected_records on F_ids.json (Codex be9ca18 §3.3)
    spec_eh = importlib.util.spec_from_file_location("enc_helpers", str(enc_helpers_p))
    assert spec_eh is not None and spec_eh.loader is not None
    eh_mod = importlib.util.module_from_spec(spec_eh)
    sys.path.insert(0, str(local_root / "source_root"))
    sys.path.insert(0, str(local_root / "source_root" / "scripts"))
    spec_eh.loader.exec_module(eh_mod)
    eh_recs = eh_mod.load_selected_records(str(data_jsonl_path), f_ids)
    eh_verified_count = sum(
        1 for q in f_ids if q in eh_recs and isinstance(eh_recs[q].get("prompt"), str) and len(eh_recs[q]["prompt"]) > 0
    )
    assert eh_verified_count == 1200

    manifest = {
        "directive_id": "EXE-261106-54R",
        "directive_path": "INBOX/20261025-0210-CC-x8a-rootcause/EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md",
        "directive_sha256": "ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11",
        "codex_stage_a_audit_commit": "be9ca18700d52ed6b94cb926caddeeea95b367c5",
        "codex_stage_a_audit_reply_path": "OUTBOX/20261106-EXE54R-STAGE-A-AUDIT/REPLY-CC-AG.md",
        "codex_stage_a_audit_reply_sha256": sha256_file(
            cts_file_root / "OUTBOX" / "20261106-EXE54R-STAGE-A-AUDIT" / "REPLY-CC-AG.md"
        ),
        "f_execution_started": False,
        "encF_generated": False,
        "zstarF_generated": False,
        "stage_c_f_evaluated": False,
        "stop_conditions_triggered": {
            "stop_1_codex_stage_a_audit_be9ca18_g2v4_historical_exposure": True,
            "stop_2_stage_b_dev25_e_rel_l2_exceeds_1e3": e_stop_triggered,
            "stop_3_stage_b_dev25_z_harness_fp32_exceeds_rtx4090_vram_and_pagefile": True,
        },
        "stage_b_required_inputs": stage_b_inputs,
        "stage_b_all_6_inputs_sha256_matched": all(v["match"] for v in stage_b_inputs.values()),
        "stage_b_dev25_e_repro": {
            "dev25_ids_path": str(dev25_ids_path),
            "dev25_ids_sha256": sha256_file(dev25_ids_path),
            "n_items": len(dev25_ids),
            "dev25_ids": dev25_ids,
            "enc31_ref_sha256": sha256_file(enc31_path),
            "enc31_ref_meta_sha256": sha256_file(enc31_meta_path),
            "enc_dev25_sha256": sha256_file(enc_dev25_path),
            "enc_dev25_meta_sha256": sha256_file(enc_dev25_meta_path),
            "server_torch_version": m_full.get("torch_version"),
            "local_torch_version": m_25.get("torch_version"),
            "scale_s_ref": float(m_full["scale_s"]),
            "scale_s_new": float(m_25["scale_s"]),
            "n_stretched_lt64_ref_on_dev25": sum(1 for r in e_dev25_rows if r["stretched_ref"]),
            "n_stretched_lt64_new_on_dev25": int(m_25["n_stretched_lt64"]),
            "token_ids_sha256_match_count": tok_match_count,
            "token_ids_sha256_total": len(dev25_ids),
            "e_rel_l2_threshold": e_threshold,
            "e_rel_l2_min": rel_l2_vals[0],
            "e_rel_l2_median": rel_l2_vals[len(rel_l2_vals) // 2],
            "e_rel_l2_mean": round(sum(r["e_rel_l2_err"] for r in e_dev25_rows) / len(e_dev25_rows), 8),
            "e_rel_l2_max": e_max_rel_l2,
            "e_max_abs_diff_max": max(r["e_max_abs_diff"] for r in e_dev25_rows),
            "e_cosine_sim_min": cos_vals[0],
            "e_cosine_sim_median": cos_vals[len(cos_vals) // 2],
            "e_cosine_sim_max": cos_vals[-1],
            "exceeds_1e3_threshold": e_stop_triggered,
            "zstar31_ref_dev25_r1000_lt_1e2_count": sum(1 for r in e_dev25_rows if r["zstar31_ref_r_1000_lt_1e2"]),
            "per_item_25": e_dev25_rows,
        },
        "stage_b_dev25_z_repro": z_stop_analysis,
        "stage_c_runner_and_cpu_checks": {
            "runner_meta": runner_meta,
            "armb_3seed_checkpoint_verifications": ckpt_verifications,
            "cpu_check1_dev600_parity": {
                "json_path": str(cpu_check1_out),
                "json_sha256": sha256_file(cpu_check1_out),
                "n_items": c1_data["n_items"],
                "eval_ids_sha256": c1_data["eval_ids_sha256"],
                "eval_order_matches_existing_dev600_gen": bool(c1_data["eval_order"] == existing_ids),
                "donor_map_sha256": c1_data["donor_map_sha256"],
                "donor_self_matches": c1_data["donor_self_matches"],
                "prompt_ids_contract_sha256": c1_data["prompt_ids_contract_sha256"],
                "ordered_prefix_list_sha256": c1_data["ordered_prefix_list_sha256"],
                "existing_dev600_ordered_prefix_list_sha256": existing_prefix_list_sha,
                "prefix_exact_match_600_of_600": bool(
                    c1_data["ordered_prefix_list_sha256"] == existing_prefix_list_sha
                ),
                "ao2_target_contract_sha256": c1_data["ao2_target_contract_sha256"],
                "z_latents_loaded_count": c1_data["z_latents_loaded_count"],
                "z_latents_keys_match_eval_order": c1_data["z_latents_keys_match_eval_order"],
            },
            "cpu_check2_f1200_parity": {
                "json_path": str(cpu_check2_out),
                "json_sha256": sha256_file(cpu_check2_out),
                "n_items": c2_data["n_items"],
                "eval_ids_sha256": c2_data["eval_ids_sha256"],
                "eval_order_json_sha256": c2_data["eval_order_json_sha256"],
                "f_ids_json_sha256": sha256_file(f_ids_path),
                "eval_order_matches_F_ids_1200_of_1200": bool(c2_data["eval_order"] == f_ids),
                "donor_map_sha256": c2_data["donor_map_sha256"],
                "donor_self_matches": c2_data["donor_self_matches"],
                "prompt_ids_contract_sha256": c2_data["prompt_ids_contract_sha256"],
                "ordered_prefix_list_sha256": c2_data["ordered_prefix_list_sha256"],
                "ao2_target_contract_sha256": c2_data["ao2_target_contract_sha256"],
                "z_latents_loaded_count": c2_data["z_latents_loaded_count"],
                "z_latents_keys_match_eval_order": c2_data["z_latents_keys_match_eval_order"],
            },
        },
        "codex_be9ca18_programmatic_followup": {
            "pt_latent_files_scanned": pt_scan_results,
            "pt_total_overlap_with_pool_1758": sum(x["overlap_with_pool_1758"] for x in pt_scan_results),
            "pt_total_overlap_with_F_1200": sum(x["overlap_with_F_1200"] for x in pt_scan_results),
            "inbox_jsonl_files_scanned_count": jsonl_scan_count,
            "inbox_jsonl_unique_item_ids_count": len(jsonl_unique_ids),
            "inbox_jsonl_overlap_with_pool_1758": jsonl_overlap_1758,
            "inbox_jsonl_overlap_with_F_1200": jsonl_overlap_f1200,
            "enc_helpers_load_selected_records_verified_count": eh_verified_count,
        },
    }

    out_man_p = pkg_dir / "stage_b_repro25_and_stage_c_cpu_manifest.json"
    out_man_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[STAGE-B-REPRO25-AND-STAGE-C-CPU-PREP-OK] manifest={out_man_p.name} sha256={sha256_file(out_man_p)}")


if __name__ == "__main__":
    main()
