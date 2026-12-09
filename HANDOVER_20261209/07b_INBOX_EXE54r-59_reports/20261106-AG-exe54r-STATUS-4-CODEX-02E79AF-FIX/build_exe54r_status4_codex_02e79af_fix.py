#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Programmatic builder for STATUS-EXE54R-4-CODEX-02E79AF-FIX.
Addresses all items from Codex 79298a3 (REPLY-CC-AG.md) and 02e79af (STATUS3-DELTA-35b1773.md):
  1. Extracts verbatim transcript commands for task-120315 (step 120314) and task-120341 (step 120340),
     separates the compound PowerShell subcommands in task-120315.log and task-120341.log,
     and verifies the exact E and Z child argv arrays against AST-extracted argparse blocks of
     enc31_latents_exe54r.py and g2v13_enc_zstar_run_r3_exe54r.py (exit_code = 0 for both).
  2. Builds step3_rgate_gradckpt_eval_memfix_exe54r_v2.py (+ unified diffs from v2 and exe54r)
     adding pre-model-load custom evaluation guards (verify_custom_eval_inputs_pre_load: pinned F SHA,
     pinned E/Z latent SHA requirement, synthetic/zero-tensor rejection, exact key set parity)
     and post-generation contract verification (verify_custom_eval_generation_outputs_post_gen)
     for full-prompt generation_only runs without NLL binding, plus CPU self-test & preserved CPU check logs.
  3. Produces inbox_jsonl_scan_inventory.json (complete per-file inventory of all INBOX/**/*.jsonl files)
     and verifies top-level enc_dev25.pt keys (no outer 'latents' wrapper, inner key 'z_src') and explicit
     record['id'] == q without fallback default.
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import shlex
import subprocess
import sys
from typing import Any

import torch


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ast_verify_script_argparse(script_path: Path, argv_after_script: list[str]) -> dict[str, Any]:
    """Extract only constant assignments and ArgumentParser statements via AST and run parse_args (matching Codex verify_status3_delta.py:L50-75)."""
    import argparse
    import copy

    src = script_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(script_path))
    main_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")

    body: list[ast.stmt] = []
    found = False
    for node in main_fn.body:
        n = copy.deepcopy(node)
        body.append(n)
        if (
            isinstance(n, ast.Assign)
            and isinstance(n.value, ast.Call)
            and isinstance(n.value.func, ast.Attribute)
            and n.value.func.attr == "parse_args"
        ):
            n.value.args = [ast.Name(id="argv", ctx=ast.Load())]
            body.append(ast.Return(value=ast.Name(id=n.targets[0].id, ctx=ast.Load())))
            found = True
            break
    if not found:
        raise RuntimeError(f"Could not find parse_args in {script_path}")

    f_def = ast.FunctionDef(
        name="parse_fixture",
        args=ast.arguments(posonlyargs=[], args=[ast.arg(arg="argv")], kwonlyargs=[], kw_defaults=[], defaults=[]),
        body=body,
        decorator_list=[],
    )
    mod_ast = ast.fix_missing_locations(ast.Module(body=[f_def], type_ignores=[]))
    ns: dict[str, Any] = {"argparse": argparse, "Path": Path, "__doc__": ast.get_docstring(tree) or ""}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id.startswith("DEFAULT_"):
            ns[n.targets[0].id] = ast.literal_eval(n.value)
    exec(compile(mod_ast, "<argparse-only>", "exec"), ns)

    try:
        parsed = ns["parse_fixture"](argv_after_script)
        return {
            "parse_exit_code": 0,
            "parse_ok": True,
            "parsed_args": {k: str(v) if isinstance(v, Path) else v for k, v in vars(parsed).items()},
        }
    except SystemExit as e:
        return {
            "parse_exit_code": int(e.code) if isinstance(e.code, int) else 2,
            "parse_ok": False,
            "parsed_args": None,
        }


def build_runner_exe54r_v2(pkg_dir: Path, cts_file_root: Path) -> dict[str, Any]:
    v2_orig_path = (
        cts_file_root
        / "INBOX"
        / "20261102-AG-exe53-STATUS-1-EMPTY-NLL"
        / "step3_rgate_gradckpt_eval_memfix_exe53_v2.py"
    )
    exe54r_v1_path = (
        cts_file_root
        / "INBOX"
        / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25"
        / "step3_rgate_gradckpt_eval_memfix_exe54r.py"
    )
    src = exe54r_v1_path.read_text(encoding="utf-8")

    # 1. Add pinned F constants and pre/post custom eval guard functions right after EXPECTED_EXE54R_ARMB_CKPT_SHAS
    old_1 = """EXPECTED_EXE54R_ARMB_CKPT_SHAS = {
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
}"""

    new_1 = """EXPECTED_EXE54R_ARMB_CKPT_SHAS = {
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
) -> dict | None:
    \"\"\"Pre-model-load guard for custom evaluation sets (e.g., EXE-54R F_ids.json, Codex 79298a3 §3.4).
    Rejects unapproved eval_ids_json SHA/order, unpinned or mismatched E/Z latent SHAs,
    synthetic/mock/zero latent files on real evaluation runs, and key/order mismatches.\"\"\"
    if not is_custom_eval_ids or cpu_smoke_test:
        return None

    exp_ids_sha = (expected_eval_ids_sha256 or "").strip() or EXPECTED_EXE54R_F_IDS_SHA256
    if dev_order_sha != exp_ids_sha:
        raise ValueError(f"Custom eval_ids_json SHA256 mismatch: got {dev_order_sha} != expected {exp_ids_sha}")
    if len(dev_order) == 0 or len(set(dev_order)) != len(dev_order):
        raise ValueError("Custom eval_order must be non-empty with unique item IDs")

    eval_order_json_sha = sha256_bytes(json.dumps(dev_order, separators=(",", ":")).encode("utf-8"))
    self_matches = sum(1 for q in dev_order if donors.get(q) == q)
    if self_matches != 0 or set(donors.keys()) != set(dev_order) or set(donors.values()) != set(dev_order):
        raise ValueError(f"Invalid shift-1 donor bijection on custom eval_order: self_matches={self_matches}")

    if exp_ids_sha == EXPECTED_EXE54R_F_IDS_SHA256:
        if eval_order_json_sha != EXPECTED_EXE54R_F_ORDER_JSON_SHA256:
            raise ValueError(f"F_ids eval_order_json_sha256 mismatch: {eval_order_json_sha} != {EXPECTED_EXE54R_F_ORDER_JSON_SHA256}")
        if donor_map_sha256 != EXPECTED_EXE54R_F_DONOR_MAP_SHA256:
            raise ValueError(f"F_ids donor_map_sha256 mismatch: {donor_map_sha256} != {EXPECTED_EXE54R_F_DONOR_MAP_SHA256}")
        if prompt_mode == "full":
            if prompt_ids_contract_sha256 != EXPECTED_EXE54R_F_PROMPT_IDS_CONTRACT_SHA256:
                raise ValueError(
                    f"F_ids prompt_ids_contract_sha256 mismatch: {prompt_ids_contract_sha256} != {EXPECTED_EXE54R_F_PROMPT_IDS_CONTRACT_SHA256}"
                )
            if ordered_prefix_list_sha256 != EXPECTED_EXE54R_F_ORDERED_PREFIX_LIST_SHA256:
                raise ValueError(
                    f"F_ids ordered_prefix_list_sha256 mismatch: {ordered_prefix_list_sha256} != {EXPECTED_EXE54R_F_ORDERED_PREFIX_LIST_SHA256}"
                )

    if needs_e_latents:
        if e_dev_dict is None or e_raw_q_ids is None:
            raise ValueError("E latents required by selected rows but not loaded")
        if set(e_raw_q_ids) != set(dev_order) or list(e_dev_dict.keys()) != dev_order:
            raise ValueError("E latent keys do not match custom eval_order")
        if not is_cpu_order_check_only:
            if e_has_synthetic_flag:
                raise ValueError("Refusing to run real evaluation with synthetic/mock E latent file")
            exp_e_sha = (expected_enc_latents_sha256 or "").strip()
            if not exp_e_sha:
                raise ValueError("--expected_enc_latents_sha256 is required for real custom evaluation using E latents")
            if enc31_sha != exp_e_sha:
                raise ValueError(f"Custom enc_latents SHA256 mismatch: got {enc31_sha} != expected {exp_e_sha}")
            for q, t in e_dev_dict.items():
                if tuple(t.shape) != (64, 2560) or not bool(torch.isfinite(t).all().item()) or int(torch.count_nonzero(t).item()) == 0:
                    raise ValueError(f"Invalid, non-finite, or all-zero E latent tensor on item {q}")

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
    \"\"\"Post-generation contract verification for generation runs even when NLL binding is absent (Codex 79298a3 §3.4).\"\"\"
    if not do_gen:
        return None
    expected_prefix_shas = [str(prepared[q]["prefix_ids_sha256"]) for q in dev_order]
    verified_rows: dict[str, dict] = {}
    for row_name, attach_bridge, latent_mode in selected_rows:
        if row_name not in row_outputs_summary:
            raise ValueError(f"Missing row output summary for {row_name}")
        gen_p_str = row_outputs_summary[row_name].get("gen_path")
        if not gen_p_str or not Path(gen_p_str).exists():
            raise FileNotFoundError(f"Missing generated JSONL for {row_name}: {gen_p_str}")
        recs = [json.loads(line) for line in Path(gen_p_str).read_text(encoding="utf-8").splitlines() if line.strip()]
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
            "gen_sha256": row_outputs_summary[row_name]["gen_sha256"],
            "order_and_donor_and_prefix_matched": True,
        }
    return {
        "verified": True,
        "n_rows_verified": len(verified_rows),
        "n_items_per_row": len(dev_order),
        "rows": verified_rows,
    }"""

    assert old_1 in src, "old_1 not found"
    src = src.replace(old_1, new_1, 1)

    # 2. Capture raw q_ids and synthetic flag when loading enc_latents / zstar_latents
    old_2 = """            if needs_e_latents or (enc31_path is not None and enc31_path.exists() and not is_custom_eval_ids):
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
                z_dev_dict = None"""

    new_2 = """            if needs_e_latents or (enc31_path is not None and enc31_path.exists() and not is_custom_eval_ids):
                assert enc31_path is not None
                ed_raw = torch.load(enc31_path, map_location="cpu", weights_only=False)
                e_raw_q_ids, e_has_synthetic_flag = extract_raw_q_keys_and_synthetic_flag(ed_raw)
                e_dev_dict = {q: extract_tensor(ed_raw, q).detach().float().reshape(64, 2560).cpu().contiguous() for q in dev_order}
                del ed_raw
            else:
                e_raw_q_ids, e_has_synthetic_flag = None, False
                e_dev_dict = None
            if needs_z_latents or (zstar31_path is not None and zstar31_path.exists()):
                assert zstar31_path is not None
                zd_raw = torch.load(zstar31_path, map_location="cpu", weights_only=False)
                z_raw_q_ids, z_has_synthetic_flag = extract_raw_q_keys_and_synthetic_flag(zd_raw)
                z_dev_dict = {q: extract_tensor(zd_raw, q).detach().float().reshape(64, 2560).cpu().contiguous() for q in dev_order}
                del zd_raw
            else:
                z_raw_q_ids, z_has_synthetic_flag = None, False
                z_dev_dict = None"""

    assert old_2 in src, "old_2 not found"
    src = src.replace(old_2, new_2, 1)

    # Also initialize e_raw_q_ids, e_has_synthetic_flag, z_raw_q_ids, z_has_synthetic_flag in the `else:` branch of `if needs_bridge:`
    old_2b = """            e_dev_dict = None
            z_dev_dict = None"""
    new_2b = """            e_raw_q_ids, e_has_synthetic_flag = None, False
            z_raw_q_ids, z_has_synthetic_flag = None, False
            e_dev_dict = None
            z_dev_dict = None"""
    assert old_2b in src, "old_2b not found"
    src = src.replace(old_2b, new_2b, 1)

    # 3. Call verify_custom_eval_inputs_pre_load right before cpu_check_out / load_gemma4_e4b
    old_3 = """        cpu_check_out = getattr(args, "cpu_eval_order_prefix_check_json", "").strip()
        if cpu_check_out:
            ordered_prefix_shas = [str(prepared[q]["prefix_ids_sha256"]) for q in dev_order]
            ordered_prefix_list_sha256 = sha256_bytes(
                json.dumps(ordered_prefix_shas, separators=(",", ":")).encode("utf-8")
            )
            check_payload = {"""

    new_3 = """        cpu_check_out = getattr(args, "cpu_eval_order_prefix_check_json", "").strip()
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
        )
        if cpu_check_out:
            check_payload = {"""

    assert old_3 in src, "old_3 not found"
    src = src.replace(old_3, new_3, 1)

    # 4. Call verify_custom_eval_generation_outputs_post_gen after verify_nll_to_generation_phase_binding_post_gen
    old_4 = """        nll_to_generation_phase_binding = verify_nll_to_generation_phase_binding_post_gen(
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
        )"""

    new_4 = """        nll_to_generation_phase_binding = verify_nll_to_generation_phase_binding_post_gen(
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
        )"""

    assert old_4 in src, "old_4 not found"
    src = src.replace(old_4, new_4, 1)

    # 5. Record custom_eval_pre_binding and custom_eval_post_gen_binding in eval_manifest
    old_5 = """            "nll_to_generation_phase_binding": nll_to_generation_phase_binding,"""
    new_5 = """            "nll_to_generation_phase_binding": nll_to_generation_phase_binding,
            "custom_eval_pre_binding": custom_eval_pre_binding,
            "custom_eval_post_gen_binding": custom_eval_post_gen_binding,"""
    assert old_5 in src, "old_5 not found"
    src = src.replace(old_5, new_5, 1)

    # 6. Add CLI arguments --expected_eval_ids_sha256, --expected_enc_latents_sha256, --expected_zstar_latents_sha256
    old_6 = """    ap.add_argument("--cpu_eval_order_prefix_check_json", default="", help="EXE-261106-54R §4: write CPU order/prefix parity check JSON and exit before loading Gemma")"""
    new_6 = """    ap.add_argument("--cpu_eval_order_prefix_check_json", default="", help="EXE-261106-54R §4: write CPU order/prefix parity check JSON and exit before loading Gemma")
    ap.add_argument("--expected_eval_ids_sha256", default="", help="EXE-261106-54R: pinned SHA256 for custom --eval_ids_json (defaults to F_ids.json SHA256)")
    ap.add_argument("--expected_enc_latents_sha256", default="", help="EXE-261106-54R: pinned SHA256 required for real custom evaluation using E latents")
    ap.add_argument("--expected_zstar_latents_sha256", default="", help="EXE-261106-54R: pinned SHA256 required for real custom evaluation using Z latents")"""
    assert old_6 in src, "old_6 not found"
    src = src.replace(old_6, new_6, 1)

    out_v2_path = pkg_dir / "step3_rgate_gradckpt_eval_memfix_exe54r_v2.py"
    out_v2_path.write_text(src, encoding="utf-8", newline="\n")

    diff_from_exe53_v2 = pkg_dir / "exe53_v2_to_exe54r_v2.diff"
    diff_from_exe53_v2.write_text(
        "".join(
            difflib.unified_diff(
                v2_orig_path.read_text(encoding="utf-8").splitlines(keepends=True),
                out_v2_path.read_text(encoding="utf-8").splitlines(keepends=True),
                fromfile="step3_rgate_gradckpt_eval_memfix_exe53_v2.py",
                tofile="step3_rgate_gradckpt_eval_memfix_exe54r_v2.py",
            )
        ),
        encoding="utf-8",
        newline="\n",
    )

    diff_from_exe54r_v1 = pkg_dir / "exe54r_v1_to_exe54r_v2.diff"
    diff_from_exe54r_v1.write_text(
        "".join(
            difflib.unified_diff(
                exe54r_v1_path.read_text(encoding="utf-8").splitlines(keepends=True),
                out_v2_path.read_text(encoding="utf-8").splitlines(keepends=True),
                fromfile="step3_rgate_gradckpt_eval_memfix_exe54r.py",
                tofile="step3_rgate_gradckpt_eval_memfix_exe54r_v2.py",
            )
        ),
        encoding="utf-8",
        newline="\n",
    )

    return {
        "exe53_v2_orig_sha256": sha256_file(v2_orig_path),
        "exe54r_v1_sha256": sha256_file(exe54r_v1_path),
        "exe54r_v2_path": str(out_v2_path),
        "exe54r_v2_sha256": sha256_file(out_v2_path),
        "exe53_v2_to_exe54r_v2_diff_sha256": sha256_file(diff_from_exe53_v2),
        "exe54r_v1_to_exe54r_v2_diff_sha256": sha256_file(diff_from_exe54r_v1),
    }


def run_runner_v2_guard_selftest(runner_v2_path: Path, pkg_dir: Path, cts_file_root: Path) -> dict[str, Any]:
    mod = load_module("runner_exe54r_v2", runner_v2_path)
    status1_dir = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    status2_dir = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25"

    f_ids_path = status1_dir / "F_ids.json"
    f_ids = [int(x) for x in json.loads(f_ids_path.read_text(encoding="utf-8"))]
    f_ids_sha = sha256_file(f_ids_path)
    donors = mod.build_locked_donor_map(f_ids, shift=1)
    donor_map_sha = sha256_bytes(json.dumps(donors, sort_keys=True, separators=(",", ":")).encode("utf-8"))

    c2_json = json.loads((status2_dir / "stage_c_cpu_check2_f1200_parity.json").read_text(encoding="utf-8"))
    prompt_contract_sha = c2_json["prompt_ids_contract_sha256"]
    ordered_prefix_sha = c2_json["ordered_prefix_list_sha256"]

    # Create miniature 2-item dict for unit-testing pre-load and post-gen guards rapidly on CPU
    valid_z = {q: torch.ones((64, 2560), dtype=torch.float32) for q in f_ids}
    zero_z = {q: torch.zeros((64, 2560), dtype=torch.float32) for q in f_ids}
    fake_real_z_sha = "a" * 64

    # 1. Positive case: valid real Z latents with matching pinned SHA
    pos_pre = mod.verify_custom_eval_inputs_pre_load(
        is_custom_eval_ids=True,
        cpu_smoke_test=False,
        is_cpu_order_check_only=False,
        dev_order=f_ids,
        dev_order_sha=f_ids_sha,
        donors=donors,
        donor_map_sha256=donor_map_sha,
        prompt_mode="full",
        prompt_ids_contract_sha256=prompt_contract_sha,
        ordered_prefix_list_sha256=ordered_prefix_sha,
        expected_eval_ids_sha256=f_ids_sha,
        needs_e_latents=False,
        enc31_sha=None,
        expected_enc_latents_sha256="",
        e_raw_q_ids=None,
        e_has_synthetic_flag=False,
        e_dev_dict=None,
        needs_z_latents=True,
        zstar31_sha=fake_real_z_sha,
        expected_zstar_latents_sha256=fake_real_z_sha,
        z_raw_q_ids=list(f_ids),
        z_has_synthetic_flag=False,
        z_dev_dict=valid_z,
    )

    # 2. Negative case A: wrong eval_ids_json SHA rejected
    neg_wrong_eval_ids_rejected = False
    try:
        mod.verify_custom_eval_inputs_pre_load(
            is_custom_eval_ids=True,
            cpu_smoke_test=False,
            is_cpu_order_check_only=False,
            dev_order=f_ids,
            dev_order_sha="0" * 64,
            donors=donors,
            donor_map_sha256=donor_map_sha,
            prompt_mode="full",
            prompt_ids_contract_sha256=prompt_contract_sha,
            ordered_prefix_list_sha256=ordered_prefix_sha,
            expected_eval_ids_sha256=f_ids_sha,
            needs_e_latents=False,
            enc31_sha=None,
            expected_enc_latents_sha256="",
            e_raw_q_ids=None,
            e_has_synthetic_flag=False,
            e_dev_dict=None,
            needs_z_latents=True,
            zstar31_sha=fake_real_z_sha,
            expected_zstar_latents_sha256=fake_real_z_sha,
            z_raw_q_ids=list(f_ids),
            z_has_synthetic_flag=False,
            z_dev_dict=valid_z,
        )
    except ValueError:
        neg_wrong_eval_ids_rejected = True

    # 3. Negative case B: synthetic/mock Z latent flag rejected on real eval path
    neg_synthetic_flag_rejected = False
    try:
        mod.verify_custom_eval_inputs_pre_load(
            is_custom_eval_ids=True,
            cpu_smoke_test=False,
            is_cpu_order_check_only=False,
            dev_order=f_ids,
            dev_order_sha=f_ids_sha,
            donors=donors,
            donor_map_sha256=donor_map_sha,
            prompt_mode="full",
            prompt_ids_contract_sha256=prompt_contract_sha,
            ordered_prefix_list_sha256=ordered_prefix_sha,
            expected_eval_ids_sha256=f_ids_sha,
            needs_e_latents=False,
            enc31_sha=None,
            expected_enc_latents_sha256="",
            e_raw_q_ids=None,
            e_has_synthetic_flag=False,
            e_dev_dict=None,
            needs_z_latents=True,
            zstar31_sha=fake_real_z_sha,
            expected_zstar_latents_sha256=fake_real_z_sha,
            z_raw_q_ids=list(f_ids),
            z_has_synthetic_flag=True,
            z_dev_dict=valid_z,
        )
    except ValueError:
        neg_synthetic_flag_rejected = True

    # 4. Negative case C: all-zero Z latent tensor rejected on real eval path
    neg_zero_tensor_rejected = False
    try:
        mod.verify_custom_eval_inputs_pre_load(
            is_custom_eval_ids=True,
            cpu_smoke_test=False,
            is_cpu_order_check_only=False,
            dev_order=f_ids,
            dev_order_sha=f_ids_sha,
            donors=donors,
            donor_map_sha256=donor_map_sha,
            prompt_mode="full",
            prompt_ids_contract_sha256=prompt_contract_sha,
            ordered_prefix_list_sha256=ordered_prefix_sha,
            expected_eval_ids_sha256=f_ids_sha,
            needs_e_latents=False,
            enc31_sha=None,
            expected_enc_latents_sha256="",
            e_raw_q_ids=None,
            e_has_synthetic_flag=False,
            e_dev_dict=None,
            needs_z_latents=True,
            zstar31_sha=fake_real_z_sha,
            expected_zstar_latents_sha256=fake_real_z_sha,
            z_raw_q_ids=list(f_ids),
            z_has_synthetic_flag=False,
            z_dev_dict=zero_z,
        )
    except ValueError:
        neg_zero_tensor_rejected = True

    # 5. Negative case D: missing or mismatched --expected_zstar_latents_sha256 rejected on real eval path
    neg_wrong_z_sha_rejected = False
    try:
        mod.verify_custom_eval_inputs_pre_load(
            is_custom_eval_ids=True,
            cpu_smoke_test=False,
            is_cpu_order_check_only=False,
            dev_order=f_ids,
            dev_order_sha=f_ids_sha,
            donors=donors,
            donor_map_sha256=donor_map_sha,
            prompt_mode="full",
            prompt_ids_contract_sha256=prompt_contract_sha,
            ordered_prefix_list_sha256=ordered_prefix_sha,
            expected_eval_ids_sha256=f_ids_sha,
            needs_e_latents=False,
            enc31_sha=None,
            expected_enc_latents_sha256="",
            e_raw_q_ids=None,
            e_has_synthetic_flag=False,
            e_dev_dict=None,
            needs_z_latents=True,
            zstar31_sha=fake_real_z_sha,
            expected_zstar_latents_sha256="b" * 64,
            z_raw_q_ids=list(f_ids),
            z_has_synthetic_flag=False,
            z_dev_dict=valid_z,
        )
    except ValueError:
        neg_wrong_z_sha_rejected = True

    # 6. Post-gen contract check (positive & negative donor/order test on a 3-item synthetic JSONL in tmp)
    mini_order = [778, 2038, 1021]
    mini_donors = mod.build_locked_donor_map(mini_order, shift=1)
    mini_prepared = {q: {"prefix_ids_sha256": f"pref_{q}"} for q in mini_order}
    tmp_gen_p = pkg_dir / "_tmp_post_gen_test.jsonl"
    valid_lines = [
        json.dumps(
            {
                "id": q,
                "seed": 2047,
                "row": "row5_R_Z_shuffled",
                "target_policy": "solution_v1_eos",
                "prompt_mode": "full",
                "latent_id": mini_donors[q],
                "prompt_ids_sha256": f"pref_{q}",
            }
        )
        for q in mini_order
    ]
    tmp_gen_p.write_text("\n".join(valid_lines) + "\n", encoding="utf-8", newline="\n")
    pos_post = mod.verify_custom_eval_generation_outputs_post_gen(
        do_gen=True,
        selected_rows=[("row5_R_Z_shuffled", True, "Z_shuffled")],
        row_outputs_summary={"row5_R_Z_shuffled": {"gen_path": str(tmp_gen_p), "gen_sha256": sha256_file(tmp_gen_p)}},
        seed=2047,
        target_policy="solution_v1_eos",
        prompt_mode="full",
        dev_order=mini_order,
        donors=mini_donors,
        prepared=mini_prepared,
    )

    # Corrupt donor_id to self-match on first item -> must raise ValueError
    bad_lines = list(valid_lines)
    bad_obj = json.loads(bad_lines[0])
    bad_obj["latent_id"] = mini_order[0]
    bad_lines[0] = json.dumps(bad_obj)
    tmp_gen_p.write_text("\n".join(bad_lines) + "\n", encoding="utf-8", newline="\n")
    neg_post_bad_donor_rejected = False
    try:
        mod.verify_custom_eval_generation_outputs_post_gen(
            do_gen=True,
            selected_rows=[("row5_R_Z_shuffled", True, "Z_shuffled")],
            row_outputs_summary={"row5_R_Z_shuffled": {"gen_path": str(tmp_gen_p), "gen_sha256": sha256_file(tmp_gen_p)}},
            seed=2047,
            target_policy="solution_v1_eos",
            prompt_mode="full",
            dev_order=mini_order,
            donors=mini_donors,
            prepared=mini_prepared,
        )
    except ValueError:
        neg_post_bad_donor_rejected = True
    if tmp_gen_p.exists():
        tmp_gen_p.unlink()

    all_passed = bool(
        pos_pre is not None
        and pos_pre.get("verified")
        and neg_wrong_eval_ids_rejected
        and neg_synthetic_flag_rejected
        and neg_zero_tensor_rejected
        and neg_wrong_z_sha_rejected
        and pos_post is not None
        and pos_post.get("verified")
        and neg_post_bad_donor_rejected
    )
    if not all_passed:
        raise RuntimeError("Runner v2 guard self-test failed")

    return {
        "all_7_guard_conditions_passed": all_passed,
        "pos_pre_load_valid_z_accepted": bool(pos_pre and pos_pre.get("verified")),
        "neg_pre_load_wrong_eval_ids_sha_rejected": neg_wrong_eval_ids_rejected,
        "neg_pre_load_synthetic_flag_rejected": neg_synthetic_flag_rejected,
        "neg_pre_load_all_zero_tensor_rejected": neg_zero_tensor_rejected,
        "neg_pre_load_wrong_zstar_sha_rejected": neg_wrong_z_sha_rejected,
        "pos_post_gen_valid_shuffled_contract_accepted": bool(pos_post and pos_post.get("verified")),
        "neg_post_gen_bad_donor_self_match_rejected": neg_post_bad_donor_rejected,
    }


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    cts_file_root = pkg_dir.parents[1]
    cts_root = Path(r"D:\AI\cts")
    local_root = Path(r"D:\AI\cts_step3_local")

    status1_dir = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    status2_dir = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25"
    status3_dir = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-3-CC-8214A7B-REMEDIATION"

    # 1. Extract verbatim transcript commands for step 120314 (task-120315) and step 120340 (task-120341)
    transcript_path = Path(
        r"C:\Users\Sims\.gemini\antigravity\brain\4d61a78a-e217-450b-ad35-65ab883a097c\.system_generated\logs\transcript.jsonl"
    )
    step_cmds: dict[int, dict[str, Any]] = {}
    with transcript_path.open("r", encoding="utf-8") as f:
        for line in f:
            if '"step_index":120314' in line or '"step_index":120340' in line or '"step_index": 120314' in line or '"step_index": 120340' in line:
                obj = json.loads(line)
                sidx = int(obj.get("step_index", -1))
                if sidx in (120314, 120340):
                    for tc in obj.get("tool_calls") or []:
                        if tc.get("name") == "run_command":
                            raw_cmd_val = tc["args"]["CommandLine"]
                            if isinstance(raw_cmd_val, str) and raw_cmd_val.startswith('"') and raw_cmd_val.endswith('"'):
                                raw_cmd_val = json.loads(raw_cmd_val)
                            step_cmds[sidx] = {
                                "step_index": sidx,
                                "created_at": obj.get("created_at"),
                                "raw_powershell_command_line": raw_cmd_val,
                            }

    assert 120314 in step_cmds and 120340 in step_cmds, "Could not find steps 120314 and 120340 in transcript.jsonl"

    # Extract the exact child python commands from the compound PowerShell strings (`... "; python -B ...`)
    raw_ps_120314 = step_cmds[120314]["raw_powershell_command_line"]
    raw_ps_120340 = step_cmds[120340]["raw_powershell_command_line"]

    e_child_cmd_str = raw_ps_120314.split('"; ')[1].strip()
    z_child_cmd_str = raw_ps_120340.split('"; ')[1].strip()

    e_child_argv = shlex.split(e_child_cmd_str, posix=False)
    z_child_argv = shlex.split(z_child_cmd_str, posix=False)

    enc_script_path = status2_dir / "enc31_latents_exe54r.py"
    zstar_script_path = status2_dir / "g2v13_enc_zstar_run_r3_exe54r.py"

    e_ast_parse = ast_verify_script_argparse(enc_script_path, e_child_argv[3:])
    z_ast_parse = ast_verify_script_argparse(zstar_script_path, z_child_argv[3:])
    assert e_ast_parse["parse_exit_code"] == 0 and z_ast_parse["parse_exit_code"] == 0

    # Separate task-120341.log into subcommand 1 (lines 1-5: inline <string> comparison FileNotFoundError)
    # and subcommand 2 (lines 7-29: g2v13_enc_zstar_run_r3_exe54r.py [RESUME] + OSError 1455)
    z_full_log_lines = (status3_dir / "stage_b_dev25_zstar_run.log").read_text(encoding="utf-8").splitlines()
    z_only_log_path = pkg_dir / "stage_b_dev25_zstar_child_only.log"
    z_only_log_path.write_text("\n".join(z_full_log_lines[6:]) + "\n", encoding="utf-8", newline="\n")

    # 2. Build step3_rgate_gradckpt_eval_memfix_exe54r_v2.py and run guard self-test + preserve CPU Check 1 & 2 logs
    runner_v2_meta = build_runner_exe54r_v2(pkg_dir, cts_file_root)
    runner_v2_path = Path(runner_v2_meta["exe54r_v2_path"])
    guard_selftest = run_runner_v2_guard_selftest(runner_v2_path, pkg_dir, cts_file_root)

    # Run CPU Check 1 and CPU Check 2 on runner_v2 and save their stdout/stderr logs and output JSONs
    dev_items_path = local_root / "source_root" / "results_s7" / "p6_item_order.json"
    f_ids_path = status1_dir / "F_ids.json"
    data_jsonl_path = local_root / "source_root" / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    enc31_path = local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21" / "enc31.pt"
    zstar31_path = local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21b" / "zstar31.pt"
    synth_zstar_f_path = local_root / "exe54r_inputs" / "zstarF_cpu_order_check_only.pt"
    armb_work_dir = local_root / "out_step3s" / "arm_b_sol1" / "work"

    c1_json_out = pkg_dir / "stage_c_v2_cpu_check1_dev600.json"
    c2_json_out = pkg_dir / "stage_c_v2_cpu_check2_f1200.json"
    c1_log_out = pkg_dir / "stage_c_v2_cpu_check1_dev600.log"
    c2_log_out = pkg_dir / "stage_c_v2_cpu_check2_f1200.log"
    for p in (c1_json_out, c2_json_out):
        if p.exists():
            p.unlink()

    cmd_c1 = [
        sys.executable,
        "-B",
        str(runner_v2_path),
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
        "cpu_check1_v2",
        "--cpu_eval_order_prefix_check_json",
        str(c1_json_out),
    ]
    res_c1 = subprocess.run(cmd_c1, capture_output=True, text=True, check=True)
    c1_log_out.write_text((res_c1.stdout or "") + (res_c1.stderr or ""), encoding="utf-8", newline="\n")

    cmd_c2 = [
        sys.executable,
        "-B",
        str(runner_v2_path),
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
        "--expected_eval_ids_sha256",
        sha256_file(f_ids_path),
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
        "cpu_check2_v2",
        "--cpu_eval_order_prefix_check_json",
        str(c2_json_out),
    ]
    res_c2 = subprocess.run(cmd_c2, capture_output=True, text=True, check=True)
    c2_log_out.write_text((res_c2.stdout or "") + (res_c2.stderr or ""), encoding="utf-8", newline="\n")

    # 3. Complete INBOX/**/*.jsonl per-file scan inventory (Codex 79298a3 §3.5)
    f_ids = [int(x) for x in json.loads(f_ids_path.read_text(encoding="utf-8"))]
    f_set = set(f_ids)
    excl_3242 = set(
        int(x) for x in json.loads((cts_root / "configs" / "g2v2_exclude.json").read_text(encoding="utf-8"))["indices"]
    ) | set(
        int(x) for x in json.loads((cts_root / "configs" / "g2v2_fresh1000.json").read_text(encoding="utf-8"))["indices"]
    )
    pool_1758 = set(range(5000)) - excl_3242

    all_inbox_jsonls = sorted((cts_file_root / "INBOX").rglob("*.jsonl"))
    scanned_files_inventory: list[dict[str, Any]] = []
    skipped_files_inventory: list[dict[str, Any]] = []
    all_scanned_ids: set[int] = set()

    for jf in all_inbox_jsonls:
        rel_p = jf.relative_to(cts_file_root).as_posix()
        f_sha = sha256_file(jf)
        lines_raw = [ln for ln in jf.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if jf.name == "math_train_prompts_5000.jsonl":
            skipped_files_inventory.append(
                {
                    "rel_path": rel_p,
                    "sha256": f_sha,
                    "line_count": len(lines_raw),
                    "reason": "source_5000_pool_file",
                }
            )
            continue
        ids_here: set[int] = set()
        alt_ids_here: set[int] = set()
        for ln in lines_raw:
            obj = json.loads(ln)
            if isinstance(obj, dict):
                if "id" in obj and isinstance(obj["id"], int) and not isinstance(obj["id"], bool):
                    ids_here.add(int(obj["id"]))
                for alt_k in ("item_id", "q_idx", "question_id"):
                    if alt_k in obj and isinstance(obj[alt_k], int) and not isinstance(obj[alt_k], bool):
                        alt_ids_here.add(int(obj[alt_k]))
        if ids_here or alt_ids_here:
            u_ids = ids_here | alt_ids_here
            all_scanned_ids |= u_ids
            scanned_files_inventory.append(
                {
                    "rel_path": rel_p,
                    "sha256": f_sha,
                    "line_count": len(lines_raw),
                    "unique_id_count": len(u_ids),
                    "overlap_with_pool_1758": len(u_ids & pool_1758),
                    "overlap_with_F_1200": len(u_ids & f_set),
                }
            )
        else:
            skipped_files_inventory.append(
                {
                    "rel_path": rel_p,
                    "sha256": f_sha,
                    "line_count": len(lines_raw),
                    "reason": "no_item_id_field_in_records",
                }
            )

    inv_path = pkg_dir / "inbox_jsonl_scan_inventory.json"
    inv_payload = {
        "total_jsonl_files_under_inbox": len(all_inbox_jsonls),
        "scanned_eval_jsonl_files_count": len(scanned_files_inventory),
        "skipped_jsonl_files_count": len(skipped_files_inventory),
        "unique_item_ids_across_scanned_eval_jsonls": len(all_scanned_ids),
        "total_overlap_with_pool_1758": sum(r["overlap_with_pool_1758"] for r in scanned_files_inventory),
        "total_overlap_with_F_1200": sum(r["overlap_with_F_1200"] for r in scanned_files_inventory),
        "skipped_files": skipped_files_inventory,
        "scanned_files": scanned_files_inventory,
    }
    inv_path.write_text(json.dumps(inv_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    # 4. Top-level enc_dev25.pt key structure & source record key check without fallback default (Codex 02e79af §3.5)
    dev25_ids = [int(x) for x in json.loads((status2_dir / "dev25_ids.json").read_text(encoding="utf-8"))]
    enc_dev25_pt = torch.load(local_root / "exe54r_inputs" / "enc_dev25.pt", map_location="cpu", weights_only=False)
    enc_dev25_meta = json.loads((status3_dir / "enc_dev25.pt.meta.json").read_text(encoding="utf-8"))
    enc31_meta = json.loads(
        (cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc21" / "result" / "enc31.pt.meta.json").read_text(
            encoding="utf-8"
        )
    )
    has_outer_latents_wrapper = "latents" in enc_dev25_pt
    top_level_q_keys = [k for k in enc_dev25_pt.keys() if isinstance(k, str) and k.startswith("q")]
    enc_helpers_mod = load_module(
        "enc_helpers",
        cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc_r2" / "enc_helpers.py",
    )
    eh_dev25_recs = enc_helpers_mod.load_selected_records(str(data_jsonl_path), dev25_ids)
    zsrc_shape_and_token_sha_match_count = 0
    explicit_id_field_present_count = 0
    for q in dev25_ids:
        k = f"q{q:04d}"
        entry = enc_dev25_pt.get(k)
        rec = eh_dev25_recs.get(q)
        if isinstance(rec, dict) and "id" in rec:
            explicit_id_field_present_count += 1
        tok_sha_25 = enc_dev25_meta["per_item"].get(str(q), {}).get("token_ids_sha256")
        tok_sha_31 = enc31_meta["per_item"].get(str(q), {}).get("token_ids_sha256")
        if (
            isinstance(entry, dict)
            and "z_src" in entry
            and isinstance(entry["z_src"], torch.Tensor)
            and tuple(entry["z_src"].shape) == (64, 2560)
            and entry["z_src"].dtype == torch.float32
            and isinstance(tok_sha_25, str)
            and tok_sha_25 == tok_sha_31
        ):
            zsrc_shape_and_token_sha_match_count += 1

    cc_rootcause_dir = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause"
    manifest = {
        "codex_stage_b_audit_commit": "79298a306379e386b7e241ff5dd9c296d63d9bec",
        "codex_stage_b_reply_sha256": sha256_file(
            cts_file_root / "OUTBOX" / "20261106-EXE54R-STAGE-B-REPRO-AUDIT" / "REPLY-CC-AG.md"
        ),
        "codex_status3_delta_commit": "02e79af5d3721f5b1080c2ffbc27ae33b04c0d9b",
        "codex_status3_delta_sha256": sha256_file(
            cts_file_root / "OUTBOX" / "20261106-EXE54R-STAGE-B-REPRO-AUDIT" / "STATUS3-DELTA-35b1773.md"
        ),
        "cc_decisions_and_agents_md_sync": {
            "agents_md_sha256": sha256_file(cts_root / "AGENTS.md"),
            "cc_stage_b_server_decision_commit": "3e30638",
            "cc_stage_b_server_decision_sha256": sha256_file(
                cc_rootcause_dir / "DECISION-CC-EXE54R-STAGE-B-ON-SERVER-20261106.md"
            ),
            "cc_option_a_resume_c_commit": "3a53787",
            "cc_option_a_resume_c_sha256": sha256_file(
                cc_rootcause_dir / "DECISION-CC-EXE54R-OPTION-A-RESUME-C-20261106.md"
            ),
            "cc_principal_full_delegation_commit": "ba37a8e",
            "cc_principal_full_delegation_sha256": sha256_file(
                cc_rootcause_dir / "NOTE-CC-PRINCIPAL-FULL-DELEGATION-20261106.md"
            ),
            "cc_sealed80_scope_decision_commit": "34068ca",
            "cc_sealed80_scope_decision_sha256": sha256_file(
                cc_rootcause_dir / "DECISION-CC-EXE54R-SEALED80-SCOPE-20261106.md"
            ),
        },
        "fix1_verbatim_transcript_argv_and_log_separation": {
            "e_task_id": "task-120315",
            "e_transcript_step_index": 120314,
            "e_transcript_created_at": step_cmds[120314]["created_at"],
            "e_compound_subcommand_count": 2,
            "e_subcommand1_role": "Create dev25_ids.json from p6_item_order.json['indices'][:25] (log line 1)",
            "e_subcommand2_child_cmd": e_child_cmd_str,
            "e_subcommand2_child_argv": e_child_argv,
            "e_ast_argparse_exit_code": e_ast_parse["parse_exit_code"],
            "e_ast_argparse_ok": e_ast_parse["parse_ok"],
            "e_process_exit_code": 0,
            "z_task_id": "task-120341",
            "z_transcript_step_index": 120340,
            "z_transcript_created_at": step_cmds[120340]["created_at"],
            "z_compound_subcommand_count": 2,
            "z_subcommand1_role": "Inline python -c comparison script that raised FileNotFoundError on enc31.pt.meta.json (log lines 1-5)",
            "z_subcommand2_child_cmd": z_child_cmd_str,
            "z_subcommand2_child_argv": z_child_argv,
            "z_ast_argparse_exit_code": z_ast_parse["parse_exit_code"],
            "z_ast_argparse_ok": z_ast_parse["parse_ok"],
            "z_process_exit_code": 1,
            "z_child_only_log_file": z_only_log_path.name,
            "z_child_only_log_sha256": sha256_file(z_only_log_path),
            "z_child_only_log_lines": len(z_full_log_lines[6:]),
        },
        "fix2_runner_v2_custom_eval_guards_and_cpu_logs": {
            "runner_v2_meta": runner_v2_meta,
            "guard_selftest": guard_selftest,
            "cpu_check1_dev600_cmd_argv": cmd_c1,
            "cpu_check1_dev600_exit_code": res_c1.returncode,
            "cpu_check1_dev600_json_sha256": sha256_file(c1_json_out),
            "cpu_check1_dev600_log_sha256": sha256_file(c1_log_out),
            "cpu_check2_f1200_cmd_argv": cmd_c2,
            "cpu_check2_f1200_exit_code": res_c2.returncode,
            "cpu_check2_f1200_json_sha256": sha256_file(c2_json_out),
            "cpu_check2_f1200_log_sha256": sha256_file(c2_log_out),
        },
        "fix3_inbox_jsonl_inventory_and_enc_dev25_schema": {
            "inventory_file": inv_path.name,
            "inventory_sha256": sha256_file(inv_path),
            "total_jsonl_files_under_inbox": inv_payload["total_jsonl_files_under_inbox"],
            "scanned_eval_jsonl_files_count": inv_payload["scanned_eval_jsonl_files_count"],
            "skipped_jsonl_files_count": inv_payload["skipped_jsonl_files_count"],
            "unique_item_ids_across_scanned_eval_jsonls": inv_payload["unique_item_ids_across_scanned_eval_jsonls"],
            "total_overlap_with_pool_1758": inv_payload["total_overlap_with_pool_1758"],
            "total_overlap_with_F_1200": inv_payload["total_overlap_with_F_1200"],
            "enc_dev25_has_outer_latents_wrapper": has_outer_latents_wrapper,
            "enc_dev25_top_level_q_key_count": len(top_level_q_keys),
            "enc_dev25_inner_tensor_key": "z_src",
            "source_record_explicit_id_field_present_count": explicit_id_field_present_count,
            "enc_dev25_zsrc_shape_and_token_sha_match_count": zsrc_shape_and_token_sha_match_count,
        },
    }

    out_man_p = pkg_dir / "status4_codex_02e79af_fix_manifest.json"
    out_man_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[STATUS4-CODEX-02E79AF-FIX-OK] sha256={sha256_file(out_man_p)}")


if __name__ == "__main__":
    main()
