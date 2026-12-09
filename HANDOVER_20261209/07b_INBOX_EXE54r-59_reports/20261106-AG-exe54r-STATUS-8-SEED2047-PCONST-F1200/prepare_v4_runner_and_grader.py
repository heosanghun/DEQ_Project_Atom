#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build step3_rgate_gradckpt_eval_memfix_exe54r_v4.py and codex_grade_local_exe54r.py for EXE-54R Stage C auxiliary rows (CC 122f783, Codex 2c9976c)."""
from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


CODEX_GRADE_EXE54R_PY = """#!/usr/bin/env python3
\"\"\"codex_grade_local_exe54r.py - per-item strict/lenient/boxed flags with the LOCKED grader (s5_eval_grader_v2.py, SHA 90cc93e4...).
Copy of handoff/codex/scripts/codex_grade_local.py adapted ONLY for EXE-261106-54R F_ids.json (1,200 items from data/stage2/math_train_prompts_5000.jsonl).
Verifies s5_eval_grader_v2.py SHA256 (90cc93e4...), math_train_prompts_5000.jsonl SHA256 (f2cf899a...), and F_ids.json SHA256 (ce0fc9fe...).
Loads gold solutions ONLY for the 1,200 authorized item IDs in F_ids.json.
Usage: python codex_grade_local_exe54r.py <spec.json> <out.json>   spec = {label: [gen_jsonl_path, order_json_path]}
\"\"\"
import json, os, sys, hashlib

CTS_ROOT = r"D:\\AI\\cts"
HANDOFF_SCRIPTS = os.path.join(CTS_ROOT, "handoff", "codex", "scripts")
sys.path.insert(0, HANDOFF_SCRIPTS)

EXPECTED_GRADER_SHA256 = "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13"
EXPECTED_PROMPTS_5000_SHA256 = "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df"
EXPECTED_F_IDS_SHA256 = "ce0fc9fe7b128b06abdc4a83bb8993ce6f3f6ca5fefba3ae49f83ce77fb53e46"


def _sha256_path(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _windows_timeout_shim():
    if os.name == "posix":
        return "posix: math-verify signal.alarm timeout kept (same as server)"
    import math_verify.grader as _g, math_verify.parser as _p
    def _no_timeout(timeout_seconds=None, **_kw):
        return lambda f: f
    _g.timeout = _no_timeout; _p.timeout = _no_timeout
    return "windows: math-verify per-call multiprocessing timeout replaced by no-op (equivalence logic unchanged)"


def main():
    print("[LOCAL-SHIM]", _windows_timeout_shim(), flush=True)
    from s7_eval_score_p6_v36 import verify_grader, load_gen_jsonl
    grade = verify_grader()
    grader_path = os.path.join(HANDOFF_SCRIPTS, "s5_eval_grader_v2.py")
    if _sha256_path(grader_path) != EXPECTED_GRADER_SHA256:
        raise ValueError(f"Grader SHA mismatch: {_sha256_path(grader_path)}")

    prompts_path = os.path.join(CTS_ROOT, "data", "stage2", "math_train_prompts_5000.jsonl")
    prompts_sha = _sha256_path(prompts_path)
    if prompts_sha != EXPECTED_PROMPTS_5000_SHA256:
        raise ValueError(f"math_train_prompts_5000.jsonl SHA mismatch: {prompts_sha} != {EXPECTED_PROMPTS_5000_SHA256}")

    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    authorized_ids = set()
    spec_orders = {}
    for label, (path, order) in spec.items():
        order_sha = _sha256_path(order)
        if order_sha != EXPECTED_F_IDS_SHA256:
            raise ValueError(f"Order file SHA256 mismatch for {label}: {order_sha} != {EXPECTED_F_IDS_SHA256}")
        o = json.load(open(order, encoding="utf-8"))
        ids = [int(x) for x in (o["indices"] if isinstance(o, dict) else o)]
        if len(ids) != 1200 or len(set(ids)) != 1200:
            raise ValueError(f"Expected 1200 unique F IDs for {label}, got {len(ids)}")
        spec_orders[label] = (path, ids)
        authorized_ids.update(ids)

    ds = {}
    with open(prompts_path, encoding="utf-8") as f:
        for idx, l in enumerate(f):
            if not l.strip():
                continue
            if idx in authorized_ids:
                r = json.loads(l)
                rec_id = int(r.get("id", idx))
                if rec_id != idx:
                    raise ValueError(f"Line index {idx} != record id {rec_id}")
                ds[idx] = r

    if len(ds) != len(authorized_ids):
        raise ValueError(f"Loaded {len(ds)} gold records != {len(authorized_ids)} authorized F IDs")

    out = {}
    for label, (path, ids) in spec_orders.items():
        g = load_gen_jsonl(path)
        res = {}
        for q in ids:
            if q not in g:
                raise KeyError(f"Missing item {q} in generation file {path}")
            s, l, b, _ = grade(g[q].get("generation", ""), ds[q]["solution"])
            res[q] = [int(bool(s)), int(bool(l)), int(bool(b))]
        out[label] = res
        print(
            f"[S0] {label}: n {len(res)} strict {sum(v[0] for v in res.values())} "
            f"lenient {sum(v[1] for v in res.values())} boxed {sum(v[2] for v in res.values())}",
            flush=True,
        )
    with open(sys.argv[2], "w", encoding="utf-8", newline="\\n") as fo:
        json.dump(out, fo)
    print("[S0-DONE]", sys.argv[2], flush=True)


if __name__ == "__main__":
    main()
"""


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    inbox_root = pkg_dir.parent
    status5_dir = inbox_root / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25"
    status1_dir = inbox_root / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    cts_root = Path(r"D:\AI\cts")

    v3_path = status5_dir / "step3_rgate_gradckpt_eval_memfix_exe54r_v3.py"
    v3_text = v3_path.read_text(encoding="utf-8")

    old_block = """        if needs_bridge:
            enc_arg = getattr(args, "enc_latents", "").strip() or args.enc31_latents
            zstar_arg = getattr(args, "zstar_latents", "").strip() or args.zstar31_latents
            enc31_path = Path(enc_arg).resolve() if (needs_e_latents or Path(enc_arg).exists()) else None
            zstar31_path = Path(zstar_arg).resolve() if (needs_z_latents or Path(zstar_arg).exists()) else None"""

    new_block = """        if needs_bridge:
            enc_arg = getattr(args, "enc_latents", "").strip() or args.enc31_latents
            zstar_arg = getattr(args, "zstar_latents", "").strip() or args.zstar31_latents
            enc31_path = Path(enc_arg).resolve() if (needs_e_latents or (Path(enc_arg).exists() and not is_custom_eval_ids)) else None
            zstar31_path = Path(zstar_arg).resolve() if (needs_z_latents or (Path(zstar_arg).exists() and not is_custom_eval_ids)) else None"""

    old_z_load = """            if needs_z_latents or (zstar31_path is not None and zstar31_path.exists()):"""
    new_z_load = """            if needs_z_latents or (zstar31_path is not None and zstar31_path.exists() and not is_custom_eval_ids):"""

    if old_block not in v3_text or old_z_load not in v3_text:
        raise RuntimeError("Target blocks not found in step3_rgate_gradckpt_eval_memfix_exe54r_v3.py")

    v4_text = v3_text.replace(old_block, new_block, 1).replace(old_z_load, new_z_load, 1)
    v4_path = pkg_dir / "step3_rgate_gradckpt_eval_memfix_exe54r_v4.py"
    v4_path.write_text(v4_text, encoding="utf-8", newline="\n")

    diff_v3_v4 = "".join(
        difflib.unified_diff(
            v3_text.splitlines(keepends=True),
            v4_text.splitlines(keepends=True),
            fromfile="step3_rgate_gradckpt_eval_memfix_exe54r_v3.py",
            tofile="step3_rgate_gradckpt_eval_memfix_exe54r_v4.py",
        )
    )
    diff_v3_v4_path = pkg_dir / "exe54r_v3_to_exe54r_v4.diff"
    diff_v3_v4_path.write_text(diff_v3_v4, encoding="utf-8", newline="\n")

    # Build codex_grade_local_exe54r.py and diff
    orig_grader_wrapper = cts_root / "handoff" / "codex" / "scripts" / "codex_grade_local.py"
    orig_gw_text = orig_grader_wrapper.read_text(encoding="utf-8")
    new_gw_path = pkg_dir / "codex_grade_local_exe54r.py"
    new_gw_path.write_text(CODEX_GRADE_EXE54R_PY, encoding="utf-8", newline="\n")
    diff_gw = "".join(
        difflib.unified_diff(
            orig_gw_text.splitlines(keepends=True),
            CODEX_GRADE_EXE54R_PY.splitlines(keepends=True),
            fromfile="codex_grade_local.py",
            tofile="codex_grade_local_exe54r.py",
        )
    )
    diff_gw_path = pkg_dir / "codex_grade_local_to_exe54r.diff"
    diff_gw_path.write_text(diff_gw, encoding="utf-8", newline="\n")

    # Run CPU order/prefix check on v4 for row6_R_P_const (all 3 seeds) and row1_pure WITHOUT overriding --enc_latents or --zstar_latents!
    local_root = Path(r"D:\AI\cts_step3_local")
    f_ids_path = status1_dir / "F_ids.json"
    data_jsonl_path = local_root / "source_root" / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    armb_work_dir = local_root / "out_step3s" / "arm_b_sol1" / "work"
    tmp_dir = local_root / "exe54r_inputs" / "cpu_check_eval_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    checks = []
    for seed_val, row_name in [
        (2047, "row6_R_P_const"),
        (2049, "row6_R_P_const"),
        (2050, "row6_R_P_const"),
        (2047, "row1_pure"),
    ]:
        out_j = pkg_dir / f"v4_cpu_preflight_{row_name}_seed{seed_val}_f1200.json"
        out_l = pkg_dir / f"v4_cpu_preflight_{row_name}_seed{seed_val}_f1200.log"
        if out_j.exists():
            out_j.unlink()
        cmd = [
            sys.executable,
            "-B",
            str(v4_path),
            "--mode",
            "eval_rows",
            "--target_policy",
            "solution_v1_eos",
            "--seed",
            str(seed_val),
            "--prompt_mode",
            "full",
            "--eval_phase",
            "generation_only",
            "--rows",
            row_name,
            "--source_root",
            str(local_root / "source_root"),
            "--work_dir",
            str(armb_work_dir),
            "--eval_out_dir",
            str(tmp_dir),
            "--eval_ids_json",
            str(f_ids_path),
            "--data",
            str(data_jsonl_path),
            "--host_profile",
            "local4090",
            "--allow_cpu",
            "--device",
            "cpu",
            "--run_id",
            f"v4_preflight_{row_name}_s{seed_val}",
            "--cpu_eval_order_prefix_check_json",
            str(out_j),
        ]
        p = subprocess.run(cmd, capture_output=True, text=True, check=False)
        out_l.write_text((p.stdout or "") + (p.stderr or ""), encoding="utf-8", newline="\n")
        if p.returncode != 0:
            raise RuntimeError(f"v4 preflight failed for {row_name} seed {seed_val}: {p.stdout}\n{p.stderr}")
        payload = json.loads(out_j.read_text(encoding="utf-8"))
        assert payload["n_items"] == 1200
        assert payload["e_latents_loaded_count"] == 0
        assert payload["z_latents_loaded_count"] == 0
        checks.append(
            {
                "row": row_name,
                "seed": seed_val,
                "rc": p.returncode,
                "json_file": out_j.name,
                "json_sha256": sha256_file(out_j),
                "log_file": out_l.name,
                "log_sha256": sha256_file(out_l),
                "n_items": payload["n_items"],
                "e_latents_loaded_count": payload["e_latents_loaded_count"],
                "z_latents_loaded_count": payload["z_latents_loaded_count"],
                "eval_order_json_sha256": payload["eval_order_json_sha256"],
                "prompt_ids_contract_sha256": payload["prompt_ids_contract_sha256"],
                "ordered_prefix_list_sha256": payload["ordered_prefix_list_sha256"],
            }
        )

    summary = {
        "v3_runner_sha256": sha256_file(v3_path),
        "v4_runner_sha256": sha256_file(v4_path),
        "v3_to_v4_diff_sha256": sha256_file(diff_v3_v4_path),
        "codex_grade_local_orig_sha256": sha256_file(orig_grader_wrapper),
        "codex_grade_local_exe54r_sha256": sha256_file(new_gw_path),
        "codex_grade_local_diff_sha256": sha256_file(diff_gw_path),
        "preflight_checks": checks,
    }
    (pkg_dir / "v4_prep_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print("Prepared v4 runner & grader:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
