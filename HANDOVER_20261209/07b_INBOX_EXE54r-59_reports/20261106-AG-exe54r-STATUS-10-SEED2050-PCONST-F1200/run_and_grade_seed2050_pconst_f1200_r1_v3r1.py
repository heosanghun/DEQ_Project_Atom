#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run and grade EXE-54R Stage C auxiliary row 3: Seed 2050 row6_R_P_const on F_ids.json (1,200 items, RTX 4090, v3_r1 grader)."""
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
    status8_dir = inbox_root / "20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200"
    local_root = Path(r"D:\AI\cts_step3_local")

    v4_runner = pkg_dir / "step3_rgate_gradckpt_eval_memfix_exe54r_v4.py"
    if not v4_runner.exists():
        shutil.copy2(status8_dir / "step3_rgate_gradckpt_eval_memfix_exe54r_v4.py", v4_runner)

    grader_py = pkg_dir / "codex_grade_local_exe54r_v3_r1.py"
    if not grader_py.exists():
        shutil.copy2(status8b_dir / "codex_grade_local_exe54r_v3_r1.py", grader_py)

    f_ids_path = status1_dir / "F_ids.json"
    data_jsonl_path = local_root / "source_root" / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    armb_work_dir = local_root / "out_step3s" / "arm_b_sol1" / "work"
    gpu_claims_local = local_root / "GPU_CLAIMS_local.md"

    gpu_uuid = get_local_4090_uuid()
    run_id = "f1200_exe54r_r1"
    seed = 2050
    row_name = "row6_R_P_const"

    eval_log_p = pkg_dir / f"eval_seed{seed}_armb_full_{row_name}_{run_id}.log"
    eval_prov_p = pkg_dir / f"process_provenance_eval_seed{seed}_full_{row_name}_{run_id}.json"
    if eval_log_p.exists() or eval_prov_p.exists():
        raise FileExistsError(f"Refusing to overwrite {eval_log_p} or {eval_prov_p}")

    cmd_eval = [
        sys.executable,
        "-B",
        str(v4_runner),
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
        row_name,
        "--source_root",
        str(local_root / "source_root"),
        "--work_dir",
        str(armb_work_dir),
        "--eval_out_dir",
        str(pkg_dir),
        "--eval_ids_json",
        str(f_ids_path),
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
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
    env["CUDA_VISIBLE_DEVICES"] = gpu_uuid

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

    gen_jsonl_p = pkg_dir / f"gen_{row_name}_seed{seed}_full_{run_id}.jsonl"
    eval_manifest_p = pkg_dir / f"eval_manifest_seed{seed}_full_{row_name}_{run_id}.json"
    startup_sidecar_p = pkg_dir / f"child_startup_provenance_eval_seed{seed}_full_{row_name}_{run_id}.json"

    eval_prov = {
        "runner_script": v4_runner.name,
        "runner_sha256": sha256_file(v4_runner),
        "cuda_visible_devices": gpu_uuid,
        "argv": cmd_eval,
        "child_pid": child_pid,
        "start_time_utc": start_utc,
        "end_time_utc": end_utc,
        "elapsed_seconds": elapsed_eval,
        "returncode": rc_eval,
        "log_file": eval_log_p.name,
        "log_sha256": sha256_file(eval_log_p),
        "gen_jsonl_file": gen_jsonl_p.name if gen_jsonl_p.exists() else None,
        "gen_jsonl_sha256": sha256_file(gen_jsonl_p) if gen_jsonl_p.exists() else None,
        "eval_manifest_file": eval_manifest_p.name if eval_manifest_p.exists() else None,
        "eval_manifest_sha256": sha256_file(eval_manifest_p) if eval_manifest_p.exists() else None,
        "startup_sidecar_file": startup_sidecar_p.name if startup_sidecar_p.exists() else None,
        "startup_sidecar_sha256": sha256_file(startup_sidecar_p) if startup_sidecar_p.exists() else None,
    }
    eval_prov_p.write_text(json.dumps(eval_prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if rc_eval != 0:
        raise RuntimeError(f"Evaluation failed with rc={rc_eval}; see {eval_log_p}")

    # Step 2: Grade with locked grader via codex_grade_local_exe54r_v3_r1.py
    grade_spec_p = pkg_dir / f"grade_spec_{row_name}_seed{seed}_{run_id}_v3_r1.json"
    grade_out_p = pkg_dir / f"grade_out_{row_name}_seed{seed}_{run_id}_v3_r1.json"
    grade_timeouts_p = Path(str(grade_out_p) + ".timeouts.json")
    grade_log_p = pkg_dir / f"grade_seed{seed}_{row_name}_{run_id}_v3_r1.log"
    grade_prov_p = pkg_dir / f"grade_provenance_seed{seed}_{row_name}_{run_id}_v3_r1.json"

    spec_obj = {
        f"{row_name}_seed{seed}": [str(gen_jsonl_p), str(f_ids_path)],
    }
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
    print(f"[ALL-DONE] {row_name} seed={seed} eval_elapsed={elapsed_eval}s grade_elapsed={g_elapsed}s", flush=True)


if __name__ == "__main__":
    main()
