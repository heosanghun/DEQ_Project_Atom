#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_grade_exe55_dev600_v1.py - Outer process launcher for codex_grade_exe55_dev600_v1.py.

Complies with:
- DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md §3.4 (ffc11de):
  Records raw argv at start and child process exit_code AFTER execution finishes (<out.json>.exit.json).
- AGENTS.md CPU safety rule (Ledger #381):
  Logs RSS memory and `free -g` (on Linux) at start, every 300s while running, and at completion.
"""

import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from typing import Optional


def _sha256_if_exists(p: str) -> Optional[str]:
    if not os.path.isfile(p):
        return None
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _sample_mem(pid: int) -> str:
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    parts = [f"ts_utc={ts}", f"child_pid={pid}"]
    if os.name == "posix":
        try:
            with open(f"/proc/{pid}/status", encoding="utf-8") as f:
                for line in f:
                    if line.startswith(("VmRSS:", "VmSize:")):
                        parts.append(line.strip().replace("\t", " "))
        except Exception:
            parts.append("proc_status=unavailable")
        try:
            fr = subprocess.run(["free", "-g"], capture_output=True, text=True, timeout=5)
            free_line = " | ".join(ln.strip() for ln in fr.stdout.splitlines() if ln.strip())
            parts.append(f"free_g=[{free_line}]")
        except Exception as e:
            parts.append(f"free_g_err={e}")
    return "  ".join(parts)


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit(
            "Usage: python -B run_grade_exe55_dev600_v1.py <spec.json> <out.json> [extra wrapper args...]"
        )

    spec_json = sys.argv[1]
    out_json = os.path.abspath(sys.argv[2])
    extra_args = sys.argv[3:]

    exit_json_path = out_json + ".exit.json"
    mem_log_path = out_json + ".mem.log"
    for p_check in (out_json, exit_json_path, mem_log_path):
        if os.path.exists(p_check):
            raise FileExistsError(f"Rule 3 guard: refusing to overwrite existing file: {p_check}")

    here = os.path.dirname(os.path.abspath(__file__))
    wrapper_py = os.path.join(here, "codex_grade_exe55_dev600_v1.py")
    child_cmd = [sys.executable, "-B", wrapper_py, spec_json, out_json] + extra_args

    started_at_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    t0 = time.time()

    os.makedirs(os.path.dirname(out_json) or ".", exist_ok=True)
    with open(mem_log_path, "x", encoding="utf-8", newline="\n") as f_mem:
        proc = subprocess.Popen(child_cmd)
        f_mem.write(_sample_mem(proc.pid) + "\n")
        f_mem.flush()
        next_log = time.time() + 300.0
        while True:
            try:
                rc = proc.wait(timeout=5.0)
                break
            except subprocess.TimeoutExpired:
                if time.time() >= next_log:
                    f_mem.write(_sample_mem(proc.pid) + "\n")
                    f_mem.flush()
                    next_log = time.time() + 300.0
        f_mem.write(f"ts_utc={datetime.datetime.now(datetime.timezone.utc).isoformat()}  completed_rc={rc}\n")
        f_mem.flush()

    finished_at_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    elapsed_s = round(time.time() - t0, 3)

    startup_path = out_json + ".startup.json"
    timeouts_path = out_json + ".timeouts.json"
    exit_record = {
        "recorded_at_stage": "post_completion_outer_runner",
        "runner_file": os.path.abspath(__file__),
        "runner_sha256": _sha256_if_exists(os.path.abspath(__file__)),
        "runner_raw_argv": list(sys.argv),
        "child_raw_argv": child_cmd,
        "os_name": os.name,
        "platform": platform.platform(),
        "started_at_utc": started_at_utc,
        "finished_at_utc": finished_at_utc,
        "elapsed_seconds": elapsed_s,
        "exit_code": int(rc),
        "outputs": {
            "out_json": out_json,
            "out_json_sha256": _sha256_if_exists(out_json),
            "startup_json": startup_path,
            "startup_json_sha256": _sha256_if_exists(startup_path),
            "timeouts_json": timeouts_path,
            "timeouts_json_sha256": _sha256_if_exists(timeouts_path),
            "mem_log": mem_log_path,
            "mem_log_sha256": _sha256_if_exists(mem_log_path),
        },
    }
    with open(exit_json_path, "x", encoding="utf-8", newline="\n") as f_ex:
        json.dump(exit_record, f_ex, indent=2, ensure_ascii=False)
        f_ex.write("\n")

    print(f"[GRADE-RUNNER-EXIT] exit_code={rc} elapsed_s={elapsed_s} exit_json={exit_json_path}", flush=True)
    if rc != 0:
        raise SystemExit(rc)


if __name__ == "__main__":
    main()
