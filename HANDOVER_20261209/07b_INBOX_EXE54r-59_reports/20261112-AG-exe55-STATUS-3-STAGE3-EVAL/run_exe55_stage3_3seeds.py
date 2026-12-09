#!/usr/bin/env python3
"""Sequential 3-seed (`2047 -> 2049 -> 2050`) Stage 3 (`dev600`) evaluation runner for EXE-55 (`Step 3T: self_v1`).

Runs `step3t_rgate_gradckpt_eval_memfix_exe55_v2.py --mode eval_rows --target_policy self_v1 --rows step3s_auto`
on the company PC RTX 4090 (`cuda:0`, `local4090`).
- Seed 2047: evaluates 6 rows (`row2_R_E_matched` .. `row6_R_P_const`, `row7_R_none`) and binds reused `row1_pure` (`ccaeb039...` / `514f44cf...`).
- Seeds 2049 & 2050: evaluate 5 rows (`row2_R_E_matched` .. `row6_R_P_const`).
"""
from __future__ import annotations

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

REUSE_PURE_GEN = Path(r"D:\AI\CTS_file\INBOX\20261030-AG-exe52-STATUS\gen_row1_pure_seed2047_full.jsonl")
REUSE_PURE_NLL = Path(r"D:\AI\CTS_file\INBOX\20261030-AG-exe52-STATUS\nll_row1_pure_seed2047_full.jsonl")
REUSE_PURE_MAN = Path(r"D:\AI\CTS_file\INBOX\20261030-AG-exe52-STATUS\eval_manifest_seed2047_full_all.json")
EXPECTED_PURE_GEN_SHA = "ccaeb0399652067c3b076c0387ea5c7924904c2ea9f20f4376fcc2c7c9b8284b"
EXPECTED_PURE_NLL_SHA = "514f44cffbf408812939507240a7cd5f39fe449c80297d6179ca7823f3117b97"
REUSE_PURE_BINDING = Path(r"D:\AI\CTS_file\INBOX\20261031-AG-step3s-prep4\pure_seed2047_reuse_binding.json")

SEEDS = [2047, 2049, 2050]


def main() -> int:
    EVAL_OUT_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = "GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65"
    env.pop("PYTORCH_CUDA_ALLOC_CONF", None)
    for seed in SEEDS:
        eval_manifest = EVAL_OUT_DIR / f"eval_manifest_seed{seed}_full_step3s_auto_stage3_self_v1.json"
        if eval_manifest.exists():
            print(f"[STAGE3-SKIP] Seed {seed} already has eval_manifest: {eval_manifest.name}", flush=True)
            continue

        train_manifest = WORK_DIR / f"train_manifest_seed{seed}_stage2_self_v1.json"
        r_ckpt = WORK_DIR / f"bridge_R_seed{seed}.pt"
        p_ckpt = WORK_DIR / f"p_const_seed{seed}.pt"
        log_path = EVAL_OUT_DIR / f"eval_seed{seed}_self_v1.log"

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
            "step3s_auto",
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
            "stage3_self_v1",
        ]
        if seed == 2047:
            cmd.extend([
                "--reuse_pure_gen_jsonl",
                str(REUSE_PURE_GEN),
                "--reuse_pure_nll_jsonl",
                str(REUSE_PURE_NLL),
                "--reuse_pure_eval_manifest_json",
                str(REUSE_PURE_MAN),
                "--expected_pure_gen_sha256",
                EXPECTED_PURE_GEN_SHA,
                "--expected_pure_nll_sha256",
                EXPECTED_PURE_NLL_SHA,
                "--reuse_pure_binding_json",
                str(REUSE_PURE_BINDING),
            ])

        print(f"[STAGE3-START] Seed {seed} -> {log_path}", flush=True)
        t0 = time.time()
        with log_path.open("w", encoding="utf-8", newline="\n") as flog:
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
                        "[STEP3-EVAL-DONE]",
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
        if not eval_manifest.exists():
            print(f"[STAGE3-FAIL] Seed {seed} missing eval_manifest {eval_manifest}", flush=True)
            return 2
        print(f"[STAGE3-DONE] Seed {seed} completed in {dt}s", flush=True)

    print("[STAGE3-ALL-3-SEEDS-DONE] Seeds 2047, 2049, 2050 dev600 evaluation completed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
