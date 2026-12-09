#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run codex_grade_local_exe54r_v3_r1.py on Seed 2047 row6_R_P_const (1,200 items)
and generate diffs (v2->v3_r1 and v3->v3_r1) addressing Codex a12ff9a findings 1, 2, 3.
"""
from __future__ import annotations

import datetime
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    inbox_root = pkg_dir.parent
    status1_dir = inbox_root / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    status8_dir = inbox_root / "20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200"

    v2_py = status8_dir / "codex_grade_local_exe54r_v2.py"
    v3_py = status8_dir / "codex_grade_local_exe54r_v3.py"
    v3_r1_py = pkg_dir / "codex_grade_local_exe54r_v3_r1.py"

    diff_v2_v3r1_p = pkg_dir / "codex_grade_local_v2_to_v3_r1.diff"
    diff_v3_v3r1_p = pkg_dir / "codex_grade_local_v3_to_v3_r1.diff"

    v2_lines = v2_py.read_text(encoding="utf-8").splitlines(keepends=True)
    v3_lines = v3_py.read_text(encoding="utf-8").splitlines(keepends=True)
    v3_r1_lines = v3_r1_py.read_text(encoding="utf-8").splitlines(keepends=True)

    diff_v2_v3r1_p.write_text(
        "".join(
            difflib.unified_diff(
                v2_lines,
                v3_r1_lines,
                fromfile="codex_grade_local_exe54r_v2.py",
                tofile="codex_grade_local_exe54r_v3_r1.py",
            )
        ),
        encoding="utf-8",
        newline="\n",
    )
    diff_v3_v3r1_p.write_text(
        "".join(
            difflib.unified_diff(
                v3_lines,
                v3_r1_lines,
                fromfile="codex_grade_local_exe54r_v3.py",
                tofile="codex_grade_local_exe54r_v3_r1.py",
            )
        ),
        encoding="utf-8",
        newline="\n",
    )

    f_ids_path = status1_dir / "F_ids.json"
    seed = 2047
    row_name = "row6_R_P_const"
    run_id = "f1200_exe54r_r1"
    gen_jsonl_p = status8_dir / f"gen_{row_name}_seed{seed}_full_{run_id}.jsonl"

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
        str(v3_r1_py),
        str(grade_spec_p),
        str(grade_out_p),
    ]
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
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

    v3_out_p = status8_dir / f"grade_out_{row_name}_seed{seed}_{run_id}_v3.json"
    v3_out_sha = sha256_file(v3_out_p)
    v3_r1_out_sha = sha256_file(grade_out_p)

    grade_prov = {
        "grader_wrapper": v3_r1_py.name,
        "grader_wrapper_sha256": sha256_file(v3_r1_py),
        "v2_to_v3_r1_diff_file": diff_v2_v3r1_p.name,
        "v2_to_v3_r1_diff_sha256": sha256_file(diff_v2_v3r1_p),
        "v3_to_v3_r1_diff_file": diff_v3_v3r1_p.name,
        "v3_to_v3_r1_diff_sha256": sha256_file(diff_v3_v3r1_p),
        "locked_grader_sha256": "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13",
        "argv": cmd_grade,
        "start_time_utc": g_start_utc,
        "end_time_utc": g_end_utc,
        "elapsed_seconds": g_elapsed,
        "returncode": pg.returncode,
        "grade_spec_file": grade_spec_p.name,
        "grade_spec_sha256": sha256_file(grade_spec_p),
        "grade_out_file": grade_out_p.name,
        "grade_out_sha256": v3_r1_out_sha,
        "v3_grade_out_sha256": v3_out_sha,
        "grade_out_identical_to_v3": int(v3_r1_out_sha == v3_out_sha),
        "grade_timeouts_sidecar_file": grade_timeouts_p.name,
        "grade_timeouts_sidecar_sha256": sha256_file(grade_timeouts_p),
        "grade_log_file": grade_log_p.name,
        "grade_log_sha256": sha256_file(grade_log_p),
    }
    grade_prov_p.write_text(json.dumps(grade_prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if pg.returncode != 0:
        raise RuntimeError(f"Grading v3_r1 failed with rc={pg.returncode}")
    print(pg.stdout, flush=True)


if __name__ == "__main__":
    main()
