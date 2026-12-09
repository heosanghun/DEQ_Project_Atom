#!/usr/bin/env python3
"""Run EXE-55 Stage 2 (`train_r_and_pconst` with `target_policy=self_v1`, `train_subset_policy=self_v1_train992`)
sequentially across Seeds 2047, 2049, 2050 on the company PC RTX 4090.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    runner_script = Path(
        r"D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\step3t_rgate_gradckpt_eval_memfix_exe55_v2.py"
    )
    work_dir = Path(r"D:\AI\cts_step3_local\out_step3t_exe55\stage2_train")
    work_dir.mkdir(parents=True, exist_ok=True)

    pure_gen_jsonl = Path(
        r"D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl"
    )
    expected_pure_sha = "a136528d699441ae58c2eaf485247358fd95f61f1b0ad4814929d2b48174d0c8"

    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = "GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65"
    env.pop("PYTORCH_CUDA_ALLOC_CONF", None)

    seeds = (2047, 2049, 2050)
    for seed in seeds:
        r_ckpt = work_dir / f"bridge_R_seed{seed}.pt"
        p_ckpt = work_dir / f"p_const_seed{seed}.pt"
        manifest = work_dir / f"train_manifest_seed{seed}_stage2_self_v1.json"
        log_path = work_dir / f"train_seed{seed}_self_v1.log"

        if r_ckpt.exists() and p_ckpt.exists() and manifest.exists():
            print(f"[STAGE2-SKIP] Seed {seed} already completed: {manifest}", flush=True)
            continue

        cmd = [
            sys.executable,
            str(runner_script),
            "--mode",
            "train_r_and_pconst",
            "--target_policy",
            "self_v1",
            "--train_subset_policy",
            "self_v1_train992",
            "--max_train_target_tokens",
            "480",
            "--answer_weight",
            "5.0",
            "--train_pure_gen_jsonl",
            str(pure_gen_jsonl),
            "--expected_train_pure_gen_sha256",
            expected_pure_sha,
            "--seed",
            str(seed),
            "--steps",
            "1500",
            "--lr",
            "3e-4",
            "--device",
            "cuda:0",
            "--host_profile",
            "local4090",
            "--source_root",
            r"D:\AI\cts_step3_local\source_root",
            "--train_items",
            r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\server_runtime_snapshot\configs\s7_train_993.json",
            "--data",
            r"D:\AI\cts\data\stage2\math_train_prompts_5000.jsonl",
            "--enc31_latents",
            r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21\enc31.pt",
            "--zstar31_latents",
            r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21b\zstar31.pt",
            "--work_dir",
            str(work_dir),
            "--gpu_claims_path",
            r"D:\AI\cts_step3_local\GPU_CLAIMS_LOCAL4090.md",
            "--run_id",
            "stage2_self_v1",
        ]

        t0 = time.time()
        print(f"[STAGE2-START] Launching seed={seed} at {time.strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
        with log_path.open("w", encoding="utf-8", newline="\n") as lf:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                lf.write(line)
                lf.flush()
                if "[TRAIN-" in line or "[STEP3-" in line or "Error" in line or "Traceback" in line or "Exception" in line:
                    print(line, end="", flush=True)
            rc = proc.wait()

        elapsed = round(time.time() - t0, 2)
        print(f"[STAGE2-SEED-END] seed={seed} rc={rc} elapsed={elapsed}s", flush=True)
        if rc != 0:
            print(f"[STAGE2-FAIL] Seed {seed} failed with exit code {rc}. Check {log_path}", flush=True)
            return rc

    print("[STAGE2-ALL-3-SEEDS-DONE] Seeds 2047, 2049, 2050 completed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
