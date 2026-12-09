#!/usr/bin/env python3
"""Resume runner for EXE-55 Stage 3 (`dev600`) Seeds 2049 and 2050 on RTX 4090 (`local4090`).

Without deleting or overwriting any existing files (Rule 3):
- Seed 2047: already completed (`eval_manifest_seed2047_full_step3s_auto_stage3_self_v1.json`).
- Seed 2049: interrupted at `row2_R_E_matched` 306/600 (`gen`) / 307/600 (`nll`) under `run_id=stage3_self_v1`
  due to AGY server restart at `2026-11-11T09:56:11+09:00`. Preserves those partial files untouched and runs
  `--rows step3s_auto` (`row2..row6`) under `--run_id stage3_self_v1_r2`, then also writes
  `eval_manifest_seed2049_full_step3s_auto_stage3_self_v1.json` with full provenance of the preserved partial files.
- Seed 2050: evaluates `--rows step3s_auto` (`row2..row6`) with `--run_id stage3_self_v1`.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

RUNNER = Path(r"D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\step3t_rgate_gradckpt_eval_memfix_exe55_v2.py")
WORK_DIR = Path(r"D:\AI\cts_step3_local\out_step3t_exe55\stage2_train")
EVAL_OUT_DIR = Path(r"D:\AI\cts_step3_local\out_step3t_exe55\stage3_eval")
SOURCE_ROOT = Path(r"D:\AI\cts_step3_local\source_root")
DEV_ITEMS = Path(r"D:\AI\cts_step3_local\source_root\results_s7\p6_item_order.json")
DATA_JSONL = Path(r"D:\AI\cts\data\stage2\math_train_prompts_5000.jsonl")
ENC31 = Path(r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21\enc31.pt")
ZSTAR31 = Path(r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21b\zstar31.pt")
GPU_CLAIMS = Path(r"D:\AI\cts_step3_local\GPU_CLAIMS_LOCAL4090.md")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_step(seed: int, rows_arg: str, run_id: str, log_path: Path, expected_manifest: Path, env: dict[str, str]) -> int:
    train_manifest = WORK_DIR / f"train_manifest_seed{seed}_stage2_self_v1.json"
    r_ckpt = WORK_DIR / f"bridge_R_seed{seed}.pt"
    p_ckpt = WORK_DIR / f"p_const_seed{seed}.pt"

    cmd = [
        sys.executable,
        str(RUNNER),
        "--mode",
        "eval_rows",
        "--seed",
        str(seed),
        "--target_policy",
        "self_v1",
        "--rows",
        rows_arg,
        "--prompt_mode",
        "full",
        "--max_new_tokens",
        "512",
        "--device",
        "cuda:0",
        "--host_profile",
        "local4090",
        "--source_root",
        str(SOURCE_ROOT),
        "--dev_items",
        str(DEV_ITEMS),
        "--data",
        str(DATA_JSONL),
        "--enc31_latents",
        str(ENC31),
        "--zstar31_latents",
        str(ZSTAR31),
        "--work_dir",
        str(WORK_DIR),
        "--eval_out_dir",
        str(EVAL_OUT_DIR),
        "--out_r_ckpt",
        str(r_ckpt),
        "--out_p_ckpt",
        str(p_ckpt),
        "--train_manifest_json",
        str(train_manifest),
        "--gpu_claims_path",
        str(GPU_CLAIMS),
        "--run_id",
        run_id,
    ]

    print(f"[STAGE3-START] Seed {seed} rows={rows_arg} run_id={run_id} -> {log_path}", flush=True)
    t0 = time.time()
    with log_path.open("x", encoding="utf-8", newline="\n") as flog:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            flog.write(line)
            flog.flush()
            if any(
                k in line
                for k in (
                    "[EVAL-ROW-PROGRESS]",
                    "[EVAL-ROW-DONE]",
                    "[EVAL-MANIFEST-DONE]",
                    "Traceback",
                    "Error",
                    "Exception",
                )
            ):
                print(f"[seed={seed}] {line}", end="", flush=True)
        rc = proc.wait()
    dt = round(time.time() - t0, 2)
    if rc != 0:
        print(f"[STAGE3-FAIL] Seed {seed} exited with code {rc} after {dt}s", flush=True)
        return rc
    if not expected_manifest.exists():
        print(f"[STAGE3-FAIL] Seed {seed} missing expected manifest {expected_manifest}", flush=True)
        return 2
    print(f"[STAGE3-DONE] Seed {seed} ({run_id}) completed in {dt}s", flush=True)
    return 0


def main() -> int:
    EVAL_OUT_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = "GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65"
    env.pop("PYTORCH_CUDA_ALLOC_CONF", None)

    # 1. Verify Seed 2047 is already complete
    combined_2047 = EVAL_OUT_DIR / "eval_manifest_seed2047_full_step3s_auto_stage3_self_v1.json"
    if not combined_2047.exists():
        print(f"[STAGE3-FAIL] Missing {combined_2047}", flush=True)
        return 2
    print(f"[STAGE3-SKIP] Seed 2047 already has {combined_2047.name}", flush=True)

    # 2. Seed 2049 (run_id=stage3_self_v1_r2)
    em_2049_canonical = EVAL_OUT_DIR / "eval_manifest_seed2049_full_step3s_auto_stage3_self_v1.json"
    em_2049_r2 = EVAL_OUT_DIR / "eval_manifest_seed2049_full_step3s_auto_stage3_self_v1_r2.json"
    if not em_2049_canonical.exists():
        if not em_2049_r2.exists():
            rc = run_step(
                seed=2049,
                rows_arg="step3s_auto",
                run_id="stage3_self_v1_r2",
                log_path=EVAL_OUT_DIR / "eval_seed2049_self_v1_r2.log",
                expected_manifest=em_2049_r2,
                env=env,
            )
            if rc != 0:
                return rc
        r2_data = json.loads(em_2049_r2.read_text(encoding="utf-8"))
        r2_data["resumed_after_server_restart"] = {
            "interrupted_run_id": "stage3_self_v1",
            "interrupted_startup_provenance_json": "child_startup_provenance_eval_seed2049_full_step3s_auto_stage3_self_v1.json",
            "interrupted_startup_provenance_sha256": sha256_file(
                EVAL_OUT_DIR / "child_startup_provenance_eval_seed2049_full_step3s_auto_stage3_self_v1.json"
            ),
            "interrupted_partial_files_preserved_untouched": {
                "gen_row2_R_E_matched_seed2049_full_stage3_self_v1.jsonl": {
                    "lines": 306,
                    "sha256": sha256_file(EVAL_OUT_DIR / "gen_row2_R_E_matched_seed2049_full_stage3_self_v1.jsonl"),
                },
                "nll_row2_R_E_matched_seed2049_full_stage3_self_v1.jsonl": {
                    "lines": 307,
                    "sha256": sha256_file(EVAL_OUT_DIR / "nll_row2_R_E_matched_seed2049_full_stage3_self_v1.jsonl"),
                },
            },
            "completed_run_id": "stage3_self_v1_r2",
            "completed_eval_manifest_json": em_2049_r2.name,
            "completed_eval_manifest_sha256": sha256_file(em_2049_r2),
        }
        em_2049_canonical.write_text(
            json.dumps(r2_data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"[STAGE3-COMBINED-MANIFEST] Wrote {em_2049_canonical}", flush=True)
    else:
        print(f"[STAGE3-SKIP] Seed 2049 already has {em_2049_canonical.name}", flush=True)

    # 3. Seed 2050 (run_id=stage3_self_v1)
    em_2050 = EVAL_OUT_DIR / "eval_manifest_seed2050_full_step3s_auto_stage3_self_v1.json"
    if not em_2050.exists():
        rc = run_step(
            seed=2050,
            rows_arg="step3s_auto",
            run_id="stage3_self_v1",
            log_path=EVAL_OUT_DIR / "eval_seed2050_self_v1.log",
            expected_manifest=em_2050,
            env=env,
        )
        if rc != 0:
            return rc
    else:
        print(f"[STAGE3-SKIP] Seed 2050 already has {em_2050.name}", flush=True)

    print("[STAGE3-ALL-3-SEEDS-DONE] Seeds 2047, 2049, 2050 dev600 evaluation completed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
