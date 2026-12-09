#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Grade Seed 2047 row6_R_P_const (1,200 items on F_ids.json) using codex_grade_local_exe54r_v3.py."""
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

    grader_v2_py = pkg_dir / "codex_grade_local_exe54r_v2.py"
    grader_v3_py = pkg_dir / "codex_grade_local_exe54r_v3.py"
    diff_v2_v3_p = pkg_dir / "codex_grade_local_v2_to_v3.diff"

    if not diff_v2_v3_p.exists():
        v2_lines = grader_v2_py.read_text(encoding="utf-8").splitlines(keepends=True)
        v3_lines = grader_v3_py.read_text(encoding="utf-8").splitlines(keepends=True)
        diff_txt = "".join(
            difflib.unified_diff(
                v2_lines,
                v3_lines,
                fromfile="codex_grade_local_exe54r_v2.py",
                tofile="codex_grade_local_exe54r_v3.py",
            )
        )
        diff_v2_v3_p.write_text(diff_txt, encoding="utf-8", newline="\n")

    f_ids_path = status1_dir / "F_ids.json"
    seed = 2047
    row_name = "row6_R_P_const"
    run_id = "f1200_exe54r_r1"
    gen_jsonl_p = pkg_dir / f"gen_{row_name}_seed{seed}_full_{run_id}.jsonl"

    grade_spec_p = pkg_dir / f"grade_spec_{row_name}_seed{seed}_{run_id}_v3.json"
    grade_out_p = pkg_dir / f"grade_out_{row_name}_seed{seed}_{run_id}_v3.json"
    grade_log_p = pkg_dir / f"grade_seed{seed}_{row_name}_{run_id}_v3.log"
    grade_prov_p = pkg_dir / f"grade_provenance_seed{seed}_{row_name}_{run_id}_v3.json"

    spec_obj = {
        f"{row_name}_seed{seed}": [str(gen_jsonl_p), str(f_ids_path)],
    }
    grade_spec_p.write_text(json.dumps(spec_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    cmd_grade = [
        sys.executable,
        "-B",
        str(grader_v3_py),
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

    # Compute summary counts from grade_out_p
    raw_out = json.loads(grade_out_p.read_text(encoding="utf-8"))
    label = f"{row_name}_seed{seed}"
    item_map = raw_out[label]
    n_items = len(item_map)
    strict_c = sum(v[0] for v in item_map.values())
    lenient_c = sum(v[1] for v in item_map.values())
    boxed_c = sum(v[2] for v in item_map.values())

    grade_prov = {
        "grader_wrapper": grader_v3_py.name,
        "grader_wrapper_sha256": sha256_file(grader_v3_py),
        "grader_v2_to_v3_diff_file": diff_v2_v3_p.name,
        "grader_v2_to_v3_diff_sha256": sha256_file(diff_v2_v3_p),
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
        "summary": {
            "label": label,
            "n": n_items,
            "strict_correct": strict_c,
            "strict_rate": round(strict_c / n_items, 6),
            "strict_pct": round(strict_c * 100.0 / n_items, 2),
            "lenient_correct": lenient_c,
            "lenient_rate": round(lenient_c / n_items, 6),
            "lenient_pct": round(lenient_c * 100.0 / n_items, 2),
            "boxed_extracted": boxed_c,
            "boxed_rate": round(boxed_c / n_items, 6),
            "boxed_pct": round(boxed_c * 100.0 / n_items, 2),
            "order_sha256": sha256_file(f_ids_path),
        },
    }
    grade_prov_p.write_text(json.dumps(grade_prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if pg.returncode != 0:
        raise RuntimeError(f"Grading v3 failed with rc={pg.returncode}; see {grade_log_p}")

    print(pg.stdout, flush=True)


if __name__ == "__main__":
    main()
