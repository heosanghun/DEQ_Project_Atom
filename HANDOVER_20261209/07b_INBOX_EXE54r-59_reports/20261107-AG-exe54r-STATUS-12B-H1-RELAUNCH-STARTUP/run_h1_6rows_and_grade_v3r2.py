#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Step 5 of CC 350577d (DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107 §2.5):
Run H1 6 rows on local RTX 4090 in order:
  Seed 2047 -> Seed 2049 -> Seed 2050,
  within each seed: row4_R_Z_matched -> row5_R_Z_shuffled,
using step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py (which enforces both encF.pt and zstarF.pt
SHA256, 1,200-key parity with F_ids.json, and z_src == encF equality before loading Gemma),
and grade all 6 rows locally with codex_grade_local_exe54r_v3_r1.py.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def get_local_4090_uuid() -> str:
    p = subprocess.run(
        ["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"],
        capture_output=True,
        text=True,
        check=True,
    )
    u = p.stdout.strip().splitlines()[0].strip()
    if not u.startswith("GPU-"):
        raise RuntimeError(f"Unexpected local GPU UUID: {u!r}")
    return u


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    inbox_root = pkg_dir.parent
    status1_dir = inbox_root / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    status8b_dir = inbox_root / "20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION"
    status9c_dir = inbox_root / "20261107-AG-exe54r-STATUS-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP"
    status12_dir = inbox_root / "20261107-AG-exe54r-STATUS-12-STAGE-B-4090-F1200-ENCF-ZSTARF"
    local_root = Path(r"D:\AI\cts_step3_local")

    v4_r1_runner = pkg_dir / "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py"
    if not v4_r1_runner.exists():
        shutil.copy2(status9c_dir / "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py", v4_r1_runner)

    grader_py = pkg_dir / "codex_grade_local_exe54r_v3_r1.py"
    if not grader_py.exists():
        shutil.copy2(status8b_dir / "codex_grade_local_exe54r_v3_r1.py", grader_py)

    f_ids_path = status1_dir / "F_ids.json"
    f_ids_sha = sha256_file(f_ids_path)
    data_jsonl_path = local_root / "source_root" / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    armb_work_dir = local_root / "out_step3s" / "arm_b_sol1" / "work"
    gpu_claims_local = local_root / "GPU_CLAIMS_local.md"

    s12_man_p = status12_dir / "status12_f1200_encf_zstarf_4090_bf16_manifest.json"
    if not s12_man_p.exists():
        raise FileNotFoundError(f"Missing Stage B F1200 manifest: {s12_man_p}")
    s12_man = json.loads(s12_man_p.read_text(encoding="utf-8"))
    encf_path = Path(s12_man["encF"]["path"])
    encf_sha = s12_man["encF"]["sha256"]
    zstarf_path = Path(s12_man["zstarF"]["path"])
    zstarf_sha = s12_man["zstarF"]["sha256"]

    if sha256_file(encf_path) != encf_sha:
        raise ValueError(f"encF.pt SHA256 mismatch on disk: {sha256_file(encf_path)} != {encf_sha}")
    if sha256_file(zstarf_path) != zstarf_sha:
        raise ValueError(f"zstarF.pt SHA256 mismatch on disk: {sha256_file(zstarf_path)} != {zstarf_sha}")

    gpu_uuid = get_local_4090_uuid()
    run_id = "f1200_exe54r_r2"
    rows_arg = "row4_R_Z_matched,row5_R_Z_shuffled"
    rows_tag = "row4_R_Z_matched_row5_R_Z_shuffled"

    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["PYTHONUTF8"] = "1"
    env["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
    env["CUDA_VISIBLE_DEVICES"] = gpu_uuid

    for seed in (2047, 2049, 2050):
        eval_manifest_p = pkg_dir / f"eval_manifest_seed{seed}_full_{rows_tag}_{run_id}.json"
        eval_log_p = pkg_dir / f"eval_seed{seed}_armb_full_{rows_tag}_{run_id}.log"
        eval_prov_p = pkg_dir / f"process_provenance_eval_seed{seed}_full_{rows_tag}_{run_id}.json"

        if eval_manifest_p.exists() and eval_prov_p.exists():
            print(f"[SKIP-COMPLETED-SEED] seed={seed} already has {eval_manifest_p.name}", flush=True)
            continue

        cmd_eval = [
            sys.executable,
            "-B",
            str(v4_r1_runner),
            "--mode",
            "eval_rows",
            "--target_policy",
            "solution_v1_eos",
            "--seed",
            str(seed),
            "--prompt_mode",
            "full",
            "--eval_phase",
            "generation_only",
            "--rows",
            rows_arg,
            "--source_root",
            str(local_root / "source_root"),
            "--work_dir",
            str(armb_work_dir),
            "--eval_out_dir",
            str(pkg_dir),
            "--eval_ids_json",
            str(f_ids_path),
            "--expected_eval_ids_sha256",
            f_ids_sha,
            "--enc_latents",
            str(encf_path),
            "--expected_enc_latents_sha256",
            encf_sha,
            "--zstar_latents",
            str(zstarf_path),
            "--expected_zstar_latents_sha256",
            zstarf_sha,
            "--data",
            str(data_jsonl_path),
            "--gpu_claims_path",
            str(gpu_claims_local),
            "--host_profile",
            "local4090",
            "--device",
            "cuda:0",
            "--run_id",
            run_id,
        ]

        t0 = time.time()
        start_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with eval_log_p.open("x", encoding="utf-8", newline="\n") as flog:
            proc = subprocess.Popen(
                cmd_eval,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            child_pid = proc.pid
            assert proc.stdout is not None
            for line in proc.stdout:
                flog.write(line)
                flog.flush()
                if "[EVAL-ROW-PROGRESS]" in line or "[EVAL-ROW-DONE]" in line or "[EVAL-MANIFEST-DONE]" in line:
                    print(line, end="", flush=True)
            rc_eval = proc.wait()

        end_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        elapsed_eval = round(time.time() - t0, 2)

        gen_m_p = pkg_dir / f"gen_row4_R_Z_matched_seed{seed}_full_{run_id}.jsonl"
        gen_s_p = pkg_dir / f"gen_row5_R_Z_shuffled_seed{seed}_full_{run_id}.jsonl"
        startup_sidecar_p = pkg_dir / f"child_startup_provenance_eval_seed{seed}_full_{rows_tag}_{run_id}.json"

        eval_prov = {
            "runner_script": v4_r1_runner.name,
            "runner_sha256": sha256_file(v4_r1_runner),
            "cuda_visible_devices": gpu_uuid,
            "seed": seed,
            "rows": ["row4_R_Z_matched", "row5_R_Z_shuffled"],
            "encF_sha256": encf_sha,
            "zstarF_sha256": zstarf_sha,
            "argv": cmd_eval,
            "child_pid": child_pid,
            "start_time_utc": start_utc,
            "end_time_utc": end_utc,
            "elapsed_seconds": elapsed_eval,
            "returncode": rc_eval,
            "log_file": eval_log_p.name,
            "log_sha256": sha256_file(eval_log_p),
            "gen_matched_file": gen_m_p.name if gen_m_p.exists() else None,
            "gen_matched_sha256": sha256_file(gen_m_p) if gen_m_p.exists() else None,
            "gen_shuffled_file": gen_s_p.name if gen_s_p.exists() else None,
            "gen_shuffled_sha256": sha256_file(gen_s_p) if gen_s_p.exists() else None,
            "eval_manifest_file": eval_manifest_p.name if eval_manifest_p.exists() else None,
            "eval_manifest_sha256": sha256_file(eval_manifest_p) if eval_manifest_p.exists() else None,
            "startup_sidecar_file": startup_sidecar_p.name if startup_sidecar_p.exists() else None,
            "startup_sidecar_sha256": sha256_file(startup_sidecar_p) if startup_sidecar_p.exists() else None,
        }
        eval_prov_p.write_text(json.dumps(eval_prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        if rc_eval != 0:
            raise RuntimeError(f"Evaluation failed for seed={seed} with rc={rc_eval}; see {eval_log_p}")

    # Step 2: Grade all 6 H1 rows with codex_grade_local_exe54r_v3_r1.py
    grade_spec_p = pkg_dir / f"grade_spec_h1_6rows_{run_id}_v3_r1.json"
    grade_out_p = pkg_dir / f"grade_out_h1_6rows_{run_id}_v3_r1.json"
    grade_timeouts_p = Path(str(grade_out_p) + ".timeouts.json")
    grade_log_p = pkg_dir / f"grade_h1_6rows_{run_id}_v3_r1.log"
    grade_prov_p = pkg_dir / f"grade_provenance_h1_6rows_{run_id}_v3_r1.json"

    spec_obj = {}
    for seed in (2047, 2049, 2050):
        for rname in ("row4_R_Z_matched", "row5_R_Z_shuffled"):
            gp = pkg_dir / f"gen_{rname}_seed{seed}_full_{run_id}.jsonl"
            spec_obj[f"{rname}_seed{seed}"] = [str(gp), str(f_ids_path)]

    grade_spec_p.write_text(json.dumps(spec_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    cmd_grade = [
        sys.executable,
        "-B",
        str(grader_py),
        str(grade_spec_p),
        str(grade_out_p),
    ]
    tg0 = time.time()
    g_start_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    pg = subprocess.run(
        cmd_grade,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=False,
    )
    g_end_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    g_elapsed = round(time.time() - tg0, 2)
    grade_log_p.write_text((pg.stdout or "") + (pg.stderr or ""), encoding="utf-8", newline="\n")

    grade_prov = {
        "grader_wrapper": grader_py.name,
        "grader_wrapper_sha256": sha256_file(grader_py),
        "locked_grader_sha256": "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13",
        "argv": cmd_grade,
        "start_time_utc": g_start_utc,
        "end_time_utc": g_end_utc,
        "elapsed_seconds": g_elapsed,
        "returncode": pg.returncode,
        "grade_spec_file": grade_spec_p.name,
        "grade_spec_sha256": sha256_file(grade_spec_p),
        "grade_out_file": grade_out_p.name if grade_out_p.exists() else None,
        "grade_out_sha256": sha256_file(grade_out_p) if grade_out_p.exists() else None,
        "grade_timeouts_sidecar_file": grade_timeouts_p.name if grade_timeouts_p.exists() else None,
        "grade_timeouts_sidecar_sha256": sha256_file(grade_timeouts_p) if grade_timeouts_p.exists() else None,
        "grade_log_file": grade_log_p.name,
        "grade_log_sha256": sha256_file(grade_log_p),
    }
    grade_prov_p.write_text(json.dumps(grade_prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if pg.returncode != 0:
        raise RuntimeError(f"Grading failed with rc={pg.returncode}; see {grade_log_p}")

    print(pg.stdout, flush=True)
    print(f"[ALL-H1-6ROWS-DONE] grade_elapsed={g_elapsed}s", flush=True)


if __name__ == "__main__":
    main()
