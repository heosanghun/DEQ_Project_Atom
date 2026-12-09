#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Grade Seed 2047 row6_R_P_const (1,200 items on F_ids.json) using codex_grade_local_exe54r_v2.py."""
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


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    inbox_root = pkg_dir.parent
    status1_dir = inbox_root / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    status7c_dir = inbox_root / "20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX"

    grader_v2_py = pkg_dir / "codex_grade_local_exe54r_v2.py"
    if not grader_v2_py.exists():
        shutil.copy2(status7c_dir / "codex_grade_local_exe54r_v2.py", grader_v2_py)

    f_ids_path = status1_dir / "F_ids.json"
    seed = 2047
    row_name = "row6_R_P_const"
    run_id = "f1200_exe54r_r1"
    gen_jsonl_p = pkg_dir / f"gen_{row_name}_seed{seed}_full_{run_id}.jsonl"

    grade_spec_p = pkg_dir / f"grade_spec_{row_name}_seed{seed}_{run_id}_v2.json"
    grade_out_p = pkg_dir / f"grade_out_{row_name}_seed{seed}_{run_id}_v2.json"
    grade_log_p = pkg_dir / f"grade_seed{seed}_{row_name}_{run_id}_v2.log"
    grade_prov_p = pkg_dir / f"grade_provenance_seed{seed}_{row_name}_{run_id}_v2.json"

    spec_obj = {
        f"{row_name}_seed{seed}": [str(gen_jsonl_p), str(f_ids_path)],
    }
    grade_spec_p.write_text(json.dumps(spec_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    cmd_grade = [
        sys.executable,
        "-B",
        str(grader_v2_py),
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

    grade_prov = {
        "grader_wrapper": grader_v2_py.name,
        "grader_wrapper_sha256": sha256_file(grader_v2_py),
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
        "grade_log_file": grade_log_p.name,
        "grade_log_sha256": sha256_file(grade_log_p),
    }
    grade_prov_p.write_text(json.dumps(grade_prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if pg.returncode != 0:
        raise RuntimeError(f"Grading v2 failed with rc={pg.returncode}; see {grade_log_p}")

    print(pg.stdout, flush=True)


if __name__ == "__main__":
    main()
