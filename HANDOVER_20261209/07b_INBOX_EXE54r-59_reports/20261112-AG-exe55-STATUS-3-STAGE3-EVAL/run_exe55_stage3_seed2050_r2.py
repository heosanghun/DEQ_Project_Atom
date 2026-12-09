#!/usr/bin/env python3
"""Resume runner for EXE-55 Stage 3 (`dev600`) Seed 2050 (`_r2`) on RTX 4090 (`local4090`).

Follows WAKE-CC-to-AG-EXE55-STAGE3-OOM-20261111.md (686fba3) §2.1, §2.2, §2.3 and Codex REPLY-CC-AG.md (69569cb):
- Seeds 2047 and 2049: already completed (`eval_manifest_seed2047_full_step3s_auto_stage3_self_v1.json`,
  `eval_manifest_seed2049_full_step3s_auto_stage3_self_v1.json`).
- Seed 2050:
  - Preserves `stage3_self_v1` (`row2` 600 gen / 600 nll, `row3` 540 gen / 541 nll, stopped without Python traceback
    during AGY background task server restart at 2026-11-12T11:38:27+09:00 / 2026-11-12T02:38:27Z) untouched.
  - Runs `step3t_rgate_gradckpt_eval_memfix_exe55_v3.py` with `--rows step3s_auto --run_id stage3_self_v1_r2`
    and `--resume_prior_run_id stage3_self_v1 --resume_overlap_verify 20`.
  - Regenerates and verifies 20 overlapping items (`idx=580..599` on `row2`, `idx=520..539` on `row3`) against
    `stage3_self_v1` (`id`, `generated_token_ids`, `generation`, `nll`), evaluates remaining 60 items of `row3`
    (`idx=540..599`) and full 600 items each of `row4`, `row5`, `row6`.
  - Writes `eval_manifest_seed2050_full_step3s_auto_stage3_self_v1_r2.json` and canonical
    `eval_manifest_seed2050_full_step3s_auto_stage3_self_v1.json`.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

RUNNER = Path(r"D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\step3t_rgate_gradckpt_eval_memfix_exe55_v3.py")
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


def run_step(
    seed: int,
    rows_arg: str,
    run_id: str,
    log_path: Path,
    expected_manifest: Path,
    env: dict[str, str],
    resume_prior_run_id: str = "",
    resume_overlap_verify: int = 20,
) -> int:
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
    if resume_prior_run_id:
        cmd.extend(["--resume_prior_run_id", resume_prior_run_id, "--resume_overlap_verify", str(resume_overlap_verify)])

    print(
        f"[STAGE3-START] Seed {seed} rows={rows_arg} run_id={run_id} resume_prior={resume_prior_run_id} -> {log_path}",
        flush=True,
    )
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
                    "[EVAL-RESUME-OVERLAP-VERIFIED]",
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

    for s_done in (2047, 2049):
        em_done = EVAL_OUT_DIR / f"eval_manifest_seed{s_done}_full_step3s_auto_stage3_self_v1.json"
        if not em_done.exists():
            print(f"[STAGE3-FAIL] Missing {em_done}", flush=True)
            return 2
        print(f"[STAGE3-SKIP] Seed {s_done} already has {em_done.name}", flush=True)

    em_2050_canonical = EVAL_OUT_DIR / "eval_manifest_seed2050_full_step3s_auto_stage3_self_v1.json"
    em_2050_r2 = EVAL_OUT_DIR / "eval_manifest_seed2050_full_step3s_auto_stage3_self_v1_r2.json"
    if not em_2050_canonical.exists():
        if not em_2050_r2.exists():
            rc = run_step(
                seed=2050,
                rows_arg="step3s_auto",
                run_id="stage3_self_v1_r2",
                log_path=EVAL_OUT_DIR / "eval_seed2050_self_v1_r2.log",
                expected_manifest=em_2050_r2,
                env=env,
                resume_prior_run_id="stage3_self_v1",
                resume_overlap_verify=20,
            )
            if rc != 0:
                return rc

        r2_data = json.loads(em_2050_r2.read_text(encoding="utf-8"))
        r2_data["resumed_after_interruptions"] = {
            "directive_ref": "WAKE-CC-to-AG-EXE55-STAGE3-OOM-20261111.md (686fba3) & REPLY-CC-AG.md (69569cb)",
            "interrupted_runs_preserved_untouched": {
                "stage3_self_v1": {
                    "observation": "Stopped without Python traceback; AGY system notice reported background tasks stopped due to server restart at 2026-11-12T11:38:27+09:00 (2026-11-12T02:38:27Z)",
                    "startup_provenance_json": "child_startup_provenance_eval_seed2050_full_step3s_auto_stage3_self_v1.json",
                    "startup_provenance_sha256": sha256_file(
                        EVAL_OUT_DIR / "child_startup_provenance_eval_seed2050_full_step3s_auto_stage3_self_v1.json"
                    ),
                    "gen_row2_R_E_matched_seed2050_full_stage3_self_v1.jsonl": {
                        "lines": 600,
                        "sha256": sha256_file(EVAL_OUT_DIR / "gen_row2_R_E_matched_seed2050_full_stage3_self_v1.jsonl"),
                    },
                    "nll_row2_R_E_matched_seed2050_full_stage3_self_v1.jsonl": {
                        "lines": 600,
                        "sha256": sha256_file(EVAL_OUT_DIR / "nll_row2_R_E_matched_seed2050_full_stage3_self_v1.jsonl"),
                    },
                    "gen_row3_R_E_shuffled_seed2050_full_stage3_self_v1.jsonl": {
                        "lines": 540,
                        "sha256": sha256_file(EVAL_OUT_DIR / "gen_row3_R_E_shuffled_seed2050_full_stage3_self_v1.jsonl"),
                    },
                    "nll_row3_R_E_shuffled_seed2050_full_stage3_self_v1.jsonl": {
                        "lines": 541,
                        "sha256": sha256_file(EVAL_OUT_DIR / "nll_row3_R_E_shuffled_seed2050_full_stage3_self_v1.jsonl"),
                    },
                }
            },
            "completed_run_id": "stage3_self_v1_r2",
            "completed_eval_manifest_json": em_2050_r2.name,
            "completed_eval_manifest_sha256": sha256_file(em_2050_r2),
        }
        em_2050_canonical.write_text(
            json.dumps(r2_data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"[STAGE3-COMBINED-MANIFEST] Wrote {em_2050_canonical}", flush=True)
    else:
        print(f"[STAGE3-SKIP] Seed 2050 already has {em_2050_canonical.name}", flush=True)

    print("[STAGE3-ALL-3-SEEDS-DONE] Seeds 2047, 2049, 2050 dev600 evaluation completed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
