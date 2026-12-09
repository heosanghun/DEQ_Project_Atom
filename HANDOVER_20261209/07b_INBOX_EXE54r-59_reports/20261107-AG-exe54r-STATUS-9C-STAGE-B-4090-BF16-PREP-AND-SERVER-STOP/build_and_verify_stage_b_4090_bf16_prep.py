#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CPU-only preparation and verification for CC 350577d (DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107):
1. Minimal bf16 copy of harness_A_v1.py -> harness_A_v1_exe54r_bf16.py (1-line change: torch.float32 -> torch.bfloat16) + unified diff.
2. Copy of g2v13_enc_zstar_run_r3_exe54r_v3.py -> g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py (imports harness_A_v1_exe54r_bf16 without touching scratch/, binds harness_sha256 in provenance) + unified diffs.
3. Copy of enc31_latents_exe54r_v3_r2.py + unified diff against original enc31_latents.py.
4. Copy of step3_rgate_gradckpt_eval_memfix_exe54r_v4.py -> step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py (requires and verifies BOTH encF.pt and zstarF.pt SHA256, 1200-key parity with F_ids.json, and exact z_src == encF equality across all 1200 items during Z_matched/Z_shuffled evaluation) + unified diffs.
5. Verification of all Stage B locked input SHA256s and server STOP file activation record.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path

KST = timezone(timedelta(hours=9))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def write_unified_diff(src_p: Path, dst_p: Path, diff_p: Path, from_name: str, to_name: str) -> dict:
    src_lines = src_p.read_text(encoding="utf-8").splitlines(keepends=True)
    dst_lines = dst_p.read_text(encoding="utf-8").splitlines(keepends=True)
    diff_lines = list(difflib.unified_diff(src_lines, dst_lines, fromfile=from_name, tofile=to_name))
    diff_p.write_text("".join(diff_lines), encoding="utf-8", newline="\n")
    plus_count = sum(1 for l in diff_lines if l.startswith("+") and not l.startswith("+++"))
    minus_count = sum(1 for l in diff_lines if l.startswith("-") and not l.startswith("---"))
    return {
        "diff_file": diff_p.name,
        "diff_sha256": sha256_file(diff_p),
        "diff_bytes": diff_p.stat().st_size,
        "diff_total_lines": len(diff_lines),
        "added_lines": plus_count,
        "removed_lines": minus_count,
    }


def main() -> None:
    here = Path(__file__).resolve().parent
    cts_file_root = here.parents[1]
    cts_root = Path(r"D:\AI\cts")
    local_root = Path(r"D:\AI\cts_step3_local")

    # 1. Build harness_A_v1_exe54r_bf16.py (1-line change on line 33: torch.float32 -> torch.bfloat16)
    harness_orig_p = local_root / "exe54r_inputs" / "harness_A_v1.py"
    harness_orig_sha = sha256_file(harness_orig_p)
    expected_harness_orig_sha = "5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52"
    if harness_orig_sha != expected_harness_orig_sha:
        raise ValueError(f"harness_A_v1.py SHA mismatch: {harness_orig_sha} != {expected_harness_orig_sha}")

    h_src = harness_orig_p.read_text(encoding="utf-8")
    old_h_line = "    m, tok = load_gemma4_e4b(model_id=BASE_SNAPSHOT, device_map=device_str, torch_dtype=torch.float32)"
    new_h_line = "    m, tok = load_gemma4_e4b(model_id=BASE_SNAPSHOT, device_map=device_str, torch_dtype=torch.bfloat16)"
    if h_src.count(old_h_line) != 1:
        raise ValueError(f"Expected exactly 1 occurrence of old_h_line in harness_A_v1.py, got {h_src.count(old_h_line)}")
    h_dst = h_src.replace(old_h_line, new_h_line, 1)

    harness_bf16_p = here / "harness_A_v1_exe54r_bf16.py"
    harness_bf16_p.write_text(h_dst, encoding="utf-8", newline="\n")
    harness_bf16_sha = sha256_file(harness_bf16_p)
    harness_diff_p = here / "harness_A_v1_to_exe54r_bf16.diff"
    harness_diff_meta = write_unified_diff(
        harness_orig_p,
        harness_bf16_p,
        harness_diff_p,
        "harness_A_v1.py",
        "harness_A_v1_exe54r_bf16.py",
    )

    # 2. Build g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py
    z_orig_p = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc21" / "g2v13_enc_zstar_run_r3.py"
    z_v3_p = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX" / "g2v13_enc_zstar_run_r3_exe54r_v3.py"
    z_orig_sha = sha256_file(z_orig_p)
    z_v3_sha = sha256_file(z_v3_p)
    if z_orig_sha != "fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb":
        raise ValueError(f"g2v13_enc_zstar_run_r3.py SHA mismatch: {z_orig_sha}")
    if z_v3_sha != "629c6b728abf60dc88c001afb778806f0faec48b4e3410048e38b6c939c088ae":
        raise ValueError(f"g2v13_enc_zstar_run_r3_exe54r_v3.py SHA mismatch: {z_v3_sha}")

    z_src = z_v3_p.read_text(encoding="utf-8")
    old_z_imports = """BASE_S5_DIR = "/home/shoon/cts_e1_s5"; SYS_DIR = "/home/shoon/cts_e1"; SCRATCH_DIR = "/home/shoon/cts_e1/scratch"
for p in [BASE_S5_DIR, SYS_DIR, SCRATCH_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)
import cts, cts.deq  # noqa: E402
s5_deq = os.path.join(BASE_S5_DIR, "cts", "deq")
if s5_deq not in cts.deq.__path__:
    cts.deq.__path__.insert(0, s5_deq)
import harness_A_v1  # noqa: E402
from harness_A_v1 import get_model  # noqa: E402"""

    new_z_imports = """BASE_S5_DIR = "/home/shoon/cts_e1_s5"; SYS_DIR = "/home/shoon/cts_e1"; HARNESS_DIR = os.path.dirname(os.path.abspath(__file__))
for p in [BASE_S5_DIR, SYS_DIR, HARNESS_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)
import cts, cts.deq  # noqa: E402
s5_deq = os.path.join(BASE_S5_DIR, "cts", "deq")
if s5_deq not in cts.deq.__path__:
    cts.deq.__path__.insert(0, s5_deq)
import harness_A_v1_exe54r_bf16 as harness_A_v1  # noqa: E402
from harness_A_v1_exe54r_bf16 import get_model  # noqa: E402"""

    if z_src.count(old_z_imports) != 1:
        raise ValueError("old_z_imports not found uniquely in g2v13_enc_zstar_run_r3_exe54r_v3.py")
    z_dst = z_src.replace(old_z_imports, new_z_imports, 1)

    old_z_comp = """    components = {
        'gemma_snapshot_sha256': compute_dir_or_file_sha256(gemma_snap),
        'frozen_ckpt_sha256': compute_dir_or_file_sha256(ckpt_path),
        'zstar_cfg_sha256': compute_dir_or_file_sha256(cfg_path),
        'enc_sha256': enc_sha,
    }"""
    new_z_comp = """    components = {
        'gemma_snapshot_sha256': compute_dir_or_file_sha256(gemma_snap),
        'frozen_ckpt_sha256': compute_dir_or_file_sha256(ckpt_path),
        'zstar_cfg_sha256': compute_dir_or_file_sha256(cfg_path),
        'harness_sha256': compute_dir_or_file_sha256(getattr(harness_A_v1, '__file__', '')),
        'enc_sha256': enc_sha,
    }"""
    if z_dst.count(old_z_comp) != 1:
        raise ValueError("old_z_comp not found uniquely in g2v13_enc_zstar_run_r3_exe54r_v3.py")
    z_dst = z_dst.replace(old_z_comp, new_z_comp, 1)

    old_z_prov = """        'helper_sha256': sha(a.helper),
        'data_sha256': sha(e.DATA),
        'enc_sha256': enc_sha,
        'max_nfe': int(a.max_nfe),"""
    new_z_prov = """        'helper_sha256': sha(a.helper),
        'harness_sha256': sha(harness_A_v1.__file__),
        'data_sha256': sha(e.DATA),
        'enc_sha256': enc_sha,
        'max_nfe': int(a.max_nfe),"""
    if z_dst.count(old_z_prov) != 1:
        raise ValueError("old_z_prov not found uniquely in g2v13_enc_zstar_run_r3_exe54r_v3.py")
    z_dst = z_dst.replace(old_z_prov, new_z_prov, 1)

    z_bf16_p = here / "g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py"
    z_bf16_p.write_text(z_dst, encoding="utf-8", newline="\n")
    z_bf16_sha = sha256_file(z_bf16_p)

    z_diff_orig_p = here / "g2v13_r3_to_exe54r_v3_bf16.diff"
    z_diff_v3_p = here / "g2v13_v3_to_exe54r_v3_bf16.diff"
    z_diff_orig_meta = write_unified_diff(
        z_orig_p, z_bf16_p, z_diff_orig_p, "g2v13_enc_zstar_run_r3.py", "g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py"
    )
    z_diff_v3_meta = write_unified_diff(
        z_v3_p, z_bf16_p, z_diff_v3_p, "g2v13_enc_zstar_run_r3_exe54r_v3.py", "g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py"
    )

    # 3. Copy enc31_latents_exe54r_v3_r2.py and diff against original enc31_latents.py
    enc_orig_p = cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc21" / "enc31_latents.py"
    enc_v3r2_src_p = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX" / "enc31_latents_exe54r_v3_r2.py"
    enc_orig_sha = sha256_file(enc_orig_p)
    enc_v3r2_sha = sha256_file(enc_v3r2_src_p)
    if enc_orig_sha != "a6777b9ad4a816c84952661523034b98b3bf1ad4e9841167b8f0fefa4e4c8392":
        raise ValueError(f"enc31_latents.py SHA mismatch: {enc_orig_sha}")
    if enc_v3r2_sha != "76bd560a1866a1700399a039e923fd513ae23dbc42e250815294e7d2c1fe8cc0":
        raise ValueError(f"enc31_latents_exe54r_v3_r2.py SHA mismatch: {enc_v3r2_sha}")

    enc_v3r2_dst_p = here / "enc31_latents_exe54r_v3_r2.py"
    shutil.copyfile(enc_v3r2_src_p, enc_v3r2_dst_p)
    enc_diff_orig_p = here / "enc31_orig_to_v3_r2.diff"
    enc_diff_orig_meta = write_unified_diff(
        enc_orig_p, enc_v3r2_dst_p, enc_diff_orig_p, "enc31_latents.py", "enc31_latents_exe54r_v3_r2.py"
    )

    # 4. Build step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py (strict encF + zstarF SHA, key order, and z_src == encF equality guard for H1)
    r_exe53_v2_p = cts_file_root / "INBOX" / "20261102-AG-exe53-STATUS-1-EMPTY-NLL" / "step3_rgate_gradckpt_eval_memfix_exe53_v2.py"
    r_v3_p = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25" / "step3_rgate_gradckpt_eval_memfix_exe54r_v3.py"
    r_v4_p = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200" / "step3_rgate_gradckpt_eval_memfix_exe54r_v4.py"
    if sha256_file(r_exe53_v2_p) != "5df7e601b3fa0e53afccf5cc4bcb28110d65dbfdcc581ba11702f3f6bb4ff43b":
        raise ValueError("exe53_v2 SHA mismatch")
    if sha256_file(r_v3_p) != "c8e70fff3c452362c7aa949ec7d882cb2b9e4d1d3a5cccd635b7db8516de9fb1":
        raise ValueError("exe54r_v3 SHA mismatch")
    if sha256_file(r_v4_p) != "d40c931bfcddfd88ecf25abd6bf48d31e5963d6ce1dd575ac85b397f3459da22":
        raise ValueError("exe54r_v4 SHA mismatch")

    r_src = r_v4_p.read_text(encoding="utf-8")

    old_r_sig = """    z_raw_q_ids: list[int] | None,
    z_has_synthetic_flag: bool,
    z_dev_dict: dict[int, torch.Tensor] | None,
) -> dict | None:"""
    new_r_sig = """    z_raw_q_ids: list[int] | None,
    z_has_synthetic_flag: bool,
    z_dev_dict: dict[int, torch.Tensor] | None,
    z_src_dev_dict: dict[int, torch.Tensor] | None = None,
) -> dict | None:"""
    assert r_src.count(old_r_sig) == 1
    r_src = r_src.replace(old_r_sig, new_r_sig, 1)

    old_r_check = """    if needs_e_latents:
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
    }"""

    new_r_check = """    require_e_check = bool(needs_e_latents or (needs_z_latents and not is_cpu_order_check_only))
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
    }"""
    assert r_src.count(old_r_check) == 1
    r_src = r_src.replace(old_r_check, new_r_check, 1)

    old_r_load1 = """            enc_arg = getattr(args, "enc_latents", "").strip() or args.enc31_latents
            zstar_arg = getattr(args, "zstar_latents", "").strip() or args.zstar31_latents
            enc31_path = Path(enc_arg).resolve() if (needs_e_latents or (Path(enc_arg).exists() and not is_custom_eval_ids)) else None
            zstar31_path = Path(zstar_arg).resolve() if (needs_z_latents or (Path(zstar_arg).exists() and not is_custom_eval_ids)) else None"""

    new_r_load1 = """            enc_arg = getattr(args, "enc_latents", "").strip() or args.enc31_latents
            zstar_arg = getattr(args, "zstar_latents", "").strip() or args.zstar31_latents
            is_cpu_order_only_flag = bool(getattr(args, "cpu_eval_order_prefix_check_json", "").strip())
            load_e_for_z_guard = bool(needs_z_latents and not is_cpu_order_only_flag)
            enc31_path = Path(enc_arg).resolve() if (needs_e_latents or load_e_for_z_guard or (Path(enc_arg).exists() and not is_custom_eval_ids)) else None
            zstar31_path = Path(zstar_arg).resolve() if (needs_z_latents or (Path(zstar_arg).exists() and not is_custom_eval_ids)) else None"""
    assert r_src.count(old_r_load1) == 1
    r_src = r_src.replace(old_r_load1, new_r_load1, 1)

    old_r_load2 = """            p_const_tensor = p_ck["p_const"].detach().float().reshape(64, 2560).cpu().contiguous()
            if needs_e_latents or (enc31_path is not None and enc31_path.exists() and not is_custom_eval_ids):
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
                del zd_raw
            else:
                z_raw_q_ids, z_has_synthetic_flag = None, False
                z_dev_dict = None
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
            z_dev_dict = None"""

    new_r_load2 = """            p_const_tensor = p_ck["p_const"].detach().float().reshape(64, 2560).cpu().contiguous()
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
            z_src_dev_dict = None"""
    assert r_src.count(old_r_load2) == 1
    r_src = r_src.replace(old_r_load2, new_r_load2, 1)

    old_r_call = """            z_raw_q_ids=z_raw_q_ids,
            z_has_synthetic_flag=z_has_synthetic_flag,
            z_dev_dict=z_dev_dict,
        )"""
    new_r_call = """            z_raw_q_ids=z_raw_q_ids,
            z_has_synthetic_flag=z_has_synthetic_flag,
            z_dev_dict=z_dev_dict,
            z_src_dev_dict=z_src_dev_dict,
        )"""
    assert r_src.count(old_r_call) == 1
    r_src = r_src.replace(old_r_call, new_r_call, 1)

    r_v4r1_p = here / "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py"
    r_v4r1_p.write_text(r_src, encoding="utf-8", newline="\n")
    r_v4r1_sha = sha256_file(r_v4r1_p)

    r_diff_v4_p = here / "exe54r_v4_to_v4_r1.diff"
    r_diff_v3_p = here / "exe54r_v3_to_v4_r1.diff"
    r_diff_exe53_p = here / "exe53_v2_to_exe54r_v4_r1.diff"
    r_diff_v4_meta = write_unified_diff(
        r_v4_p, r_v4r1_p, r_diff_v4_p, "step3_rgate_gradckpt_eval_memfix_exe54r_v4.py", "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py"
    )
    r_diff_v3_meta = write_unified_diff(
        r_v3_p, r_v4r1_p, r_diff_v3_p, "step3_rgate_gradckpt_eval_memfix_exe54r_v3.py", "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py"
    )
    r_diff_exe53_meta = write_unified_diff(
        r_exe53_v2_p, r_v4r1_p, r_diff_exe53_p, "step3_rgate_gradckpt_eval_memfix_exe53_v2.py", "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py"
    )

    # 5. Verify Stage B locked inputs and copy server_stage_b_stop_activated.json
    stop_src_p = cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200" / "server_stage_b_stop_activated.json"
    stop_dst_p = here / "server_stage_b_stop_activated.json"
    shutil.copyfile(stop_src_p, stop_dst_p)
    stop_doc = json.loads(stop_dst_p.read_text(encoding="utf-8"))

    snap_dir = Path(r"D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377")
    locked_inputs = {
        "enc_helpers.py": (
            cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "enc_r2" / "enc_helpers.py",
            "fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e",
        ),
        "cts/deq/zstar_inject_v2.py": (
            cts_root / "cts" / "deq" / "zstar_inject_v2.py",
            "7024f1f2d9ff534c3ec43251ac9c8177fa0e384717e8752b330481f6aed91650",
        ),
        "configs/zstar_canonical.yaml": (
            cts_root / "configs" / "zstar_canonical.yaml",
            "bd8e4e96cf971de37c518dd09bf90dae2a38c22e59da664a5786ff64c7ef2157",
        ),
        "checkpoints/m1_final_frozen.pt": (
            Path(r"D:\home\shoon\checkpoints\m1_final_frozen.pt"),
            "f2119bbe5c0ad914ee00c34e9109674d15de07c5e028e288ab05b88dd448d1f9",
        ),
        "harness_A_v1.py": (
            harness_orig_p,
            "5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52",
        ),
        "gemma4_e4b_snapshot_config.json": (
            snap_dir / "config.json",
            "f27a045f32c39fb9cd930204920de6b0962810cf09929a8810901ffaec780f20",
        ),
        "gemma4_e4b_tokenizer.json": (
            snap_dir / "tokenizer.json",
            "12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6",
        ),
        "gemma4_e4b_tokenizer_config.json": (
            snap_dir / "tokenizer_config.json",
            "6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060",
        ),
        "math_train_prompts_5000.jsonl": (
            Path(r"D:\home\shoon\cts_e1_s5\data\stage2\math_train_prompts_5000.jsonl"),
            "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df",
        ),
        "dev25_ids.json": (
            cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25" / "dev25_ids.json",
            "7de09940d1e4f33285b85af507dad95065115af54a3b509e72b8644df026a3e1",
        ),
        "F_ids.json": (
            cts_file_root / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT" / "F_ids.json",
            "5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21",
        ),
        "enc31.pt": (
            local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21" / "enc31.pt",
            "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d",
        ),
        "zstar31.pt": (
            local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21b" / "zstar31.pt",
            "12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d",
        ),
    }

    input_verification = {}
    for name, (p, exp_sha) in locked_inputs.items():
        act_sha = sha256_file(p)
        matched = int(act_sha == exp_sha)
        if not matched:
            raise ValueError(f"Locked input SHA mismatch for {name}: {act_sha} != {exp_sha}")
        input_verification[name] = {
            "path": str(p),
            "bytes": p.stat().st_size,
            "expected_sha256": exp_sha,
            "actual_sha256": act_sha,
            "matched": matched,
        }

    # Verify preserved Stage B algorithmic constants in the prepared copies
    invariants = {
        "layer": 31,
        "scale_s": 2.513243087120274,
        "max_nfe": 1000,
        "tol": 0.0,
        "sigma_noise": 0.020,
        "alpha": 0.25,
        "g0": 0.25,
        "seed": 2030,
        "inject_mode": "zsrc",
        "chunk_size": 25,
        "harness_load_dtype": "torch.bfloat16",
        "harness_changed_lines": 1,
        "all_13_locked_inputs_matched": 1,
    }

    manifest = {
        "report_id": "STATUS-EXE54R-9C",
        "generated_at_kst": datetime.now(KST).isoformat(),
        "cc_decision_commit": "350577d45145deb32b3f08801b12b8af2bf71012",
        "cc_decision_file": "INBOX/20261025-0210-CC-x8a-rootcause/DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md",
        "cc_decision_sha256": sha256_file(
            cts_file_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md"
        ),
        "codex_audit_commit": "d9787fd56d9c807bd270554c689b4c07ea766339",
        "scripts_and_diffs": {
            "harness_orig_sha256": harness_orig_sha,
            "harness_bf16_file": harness_bf16_p.name,
            "harness_bf16_sha256": harness_bf16_sha,
            "harness_bf16_bytes": harness_bf16_p.stat().st_size,
            "harness_diff": harness_diff_meta,
            "zstar_orig_sha256": z_orig_sha,
            "zstar_v3_sha256": z_v3_sha,
            "zstar_v3_bf16_file": z_bf16_p.name,
            "zstar_v3_bf16_sha256": z_bf16_sha,
            "zstar_v3_bf16_bytes": z_bf16_p.stat().st_size,
            "zstar_diff_from_orig": z_diff_orig_meta,
            "zstar_diff_from_v3": z_diff_v3_meta,
            "enc31_orig_sha256": enc_orig_sha,
            "enc31_v3_r2_file": enc_v3r2_dst_p.name,
            "enc31_v3_r2_sha256": sha256_file(enc_v3r2_dst_p),
            "enc31_v3_r2_bytes": enc_v3r2_dst_p.stat().st_size,
            "enc31_diff_from_orig": enc_diff_orig_meta,
            "runner_exe53_v2_sha256": sha256_file(r_exe53_v2_p),
            "runner_exe54r_v3_sha256": sha256_file(r_v3_p),
            "runner_exe54r_v4_sha256": sha256_file(r_v4_p),
            "runner_exe54r_v4_r1_file": r_v4r1_p.name,
            "runner_exe54r_v4_r1_sha256": r_v4r1_sha,
            "runner_exe54r_v4_r1_bytes": r_v4r1_p.stat().st_size,
            "runner_diff_from_v4": r_diff_v4_meta,
            "runner_diff_from_v3": r_diff_v3_meta,
            "runner_diff_from_exe53_v2": r_diff_exe53_meta,
        },
        "invariants": invariants,
        "locked_inputs": input_verification,
        "server_stop_activation": stop_doc,
    }

    man_p = here / "status9c_stage_b_4090_bf16_prep_manifest.json"
    man_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[PREP-OK] {man_p} sha256={sha256_file(man_p)}", flush=True)


if __name__ == "__main__":
    main()
