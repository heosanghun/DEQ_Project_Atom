#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Grade Seed 2049 row6_R_P_const (1,200 items on F_ids.json) using codex_grade_local_exe54r_v3_r1.py (CC 8b960d6, f6b827e)."""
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

EXPECTED_V3_R1_SHA256 = "8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5"
EXPECTED_LOCKED_GRADER_SHA256 = "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13"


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
    status8b_dir = inbox_root / "20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION"

    grader_v3_r1_py = pkg_dir / "codex_grade_local_exe54r_v3_r1.py"
    if not grader_v3_r1_py.exists():
        shutil.copy2(status8b_dir / "codex_grade_local_exe54r_v3_r1.py", grader_v3_r1_py)
    if sha256_file(grader_v3_r1_py) != EXPECTED_V3_R1_SHA256:
        raise ValueError(f"v3_r1 wrapper SHA256 mismatch: {sha256_file(grader_v3_r1_py)}")

    f_ids_path = status1_dir / "F_ids.json"
    seed = 2049
    row_name = "row6_R_P_const"
    run_id = "f1200_exe54r_r1"
    gen_jsonl_p = pkg_dir / f"gen_{row_name}_seed{seed}_full_{run_id}.jsonl"
    eval_manifest_p = pkg_dir / f"eval_manifest_seed{seed}_full_{row_name}_{run_id}.json"

    if not gen_jsonl_p.exists() or not eval_manifest_p.exists():
        raise FileNotFoundError(f"Missing {gen_jsonl_p} or {eval_manifest_p}")
    gen_lines = [ln for ln in gen_jsonl_p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if len(gen_lines) != 1200:
        raise ValueError(f"Expected 1200 lines in {gen_jsonl_p}, got {len(gen_lines)}")

    grade_spec_p = pkg_dir / f"grade_spec_{row_name}_seed{seed}_{run_id}_v3_r1.json"
    grade_out_p = pkg_dir / f"grade_out_{row_name}_seed{seed}_{run_id}_v3_r1.json"
    grade_timeouts_p = Path(str(grade_out_p) + ".timeouts.json")
    grade_log_p = pkg_dir / f"grade_seed{seed}_{row_name}_{run_id}_v3_r1.log"
    grade_prov_p = pkg_dir / f"grade_provenance_seed{seed}_{row_name}_{run_id}_v3_r1.json"

    label = f"{row_name}_seed{seed}"
    spec_obj = {label: [str(gen_jsonl_p), str(f_ids_path)]}
    grade_spec_p.write_text(json.dumps(spec_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    cmd_grade = [
        sys.executable,
        "-B",
        str(grader_v3_r1_py),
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

    if pg.returncode != 0:
        raise RuntimeError(f"Grading v3_r1 failed with rc={pg.returncode}; see {grade_log_p}")

    timeouts_obj = json.loads(grade_timeouts_p.read_text(encoding="utf-8"))
    label_to = timeouts_obj["labels"][label]
    abnormal_events = []
    for item_rec in label_to["timed_out_items_detail"]:
        for ev in item_rec["events"]:
            if ev["async_exc_rc"] != 1 or ev["alive_after_post_join_1s"]:
                abnormal_events.append(ev)

    recheck_required = int(len(abnormal_events) > 0)
    full_sum = label_to["full_1200_summary"]
    ex_sum = label_to["excluding_row_timeouts_summary"]

    grade_prov = {
        "grader_wrapper": grader_v3_r1_py.name,
        "grader_wrapper_sha256": sha256_file(grader_v3_r1_py),
        "locked_grader_sha256": EXPECTED_LOCKED_GRADER_SHA256,
        "argv": cmd_grade,
        "start_time_utc": g_start_utc,
        "end_time_utc": g_end_utc,
        "elapsed_seconds": g_elapsed,
        "returncode": pg.returncode,
        "grade_spec_file": grade_spec_p.name,
        "grade_spec_sha256": sha256_file(grade_spec_p),
        "grade_out_file": grade_out_p.name,
        "grade_out_sha256": sha256_file(grade_out_p),
        "grade_timeouts_sidecar_file": grade_timeouts_p.name,
        "grade_timeouts_sidecar_sha256": sha256_file(grade_timeouts_p),
        "grade_log_file": grade_log_p.name,
        "grade_log_sha256": sha256_file(grade_log_p),
        "timeout_item_count": label_to["timeout_item_count"],
        "timeout_item_ids_in_order": label_to["timeout_item_ids_in_order"],
        "abnormal_timeout_event_count": len(abnormal_events),
        "recheck_required": recheck_required,
        "recheck_status": "재확인 필요" if recheck_required else "정상(async_exc_rc=1, alive_after_post_join_1s=false)",
        "full_1200_summary": {
            "n": full_sum["n"],
            "strict_correct": full_sum["strict_correct"],
            "strict_pct": round(full_sum["strict_correct"] * 100.0 / full_sum["n"], 2),
            "lenient_correct": full_sum["lenient_correct"],
            "lenient_pct": round(full_sum["lenient_correct"] * 100.0 / full_sum["n"], 2),
            "boxed_extracted": full_sum["boxed_extracted"],
            "boxed_pct": round(full_sum["boxed_extracted"] * 100.0 / full_sum["n"], 2),
        },
        "excluding_row_timeouts_summary": {
            "n_non_timeout": ex_sum["n_non_timeout"],
            "strict_correct": ex_sum["strict_correct"],
            "strict_pct": round(ex_sum["strict_correct"] * 100.0 / ex_sum["n_non_timeout"], 2),
            "lenient_correct": ex_sum["lenient_correct"],
            "lenient_pct": round(ex_sum["lenient_correct"] * 100.0 / ex_sum["n_non_timeout"], 2),
            "boxed_extracted": ex_sum["boxed_extracted"],
            "boxed_pct": round(ex_sum["boxed_extracted"] * 100.0 / ex_sum["n_non_timeout"], 2),
        },
    }
    grade_prov_p.write_text(json.dumps(grade_prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(pg.stdout, flush=True)


if __name__ == "__main__":
    main()
