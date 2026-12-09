#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Launch EXE-54R Stage B on cts-server in tmux s5_exe40 and wait in the same SSH session
until DEV25_PASS.flag (or failure) completes."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    cts_ssh = Path(r"D:\AI\cts\shared\cts_ssh.py")

    remote_cmd = (
        "STAGE=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage; "
        "OUT=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out; "
        "chmod +x $STAGE/exe54r_stage_b_server_v2.sh; "
        "tmux has-session -t s5_exe40 2>/dev/null || tmux new-session -d -s s5_exe40; "
        "if ! tmux list-windows -t s5_exe40 -F '#W' 2>/dev/null | grep -qx exe54r_b_v2; then "
        "tmux new-window -t s5_exe40 -n exe54r_b_v2 "
        "'bash /home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/exe54r_stage_b_server_v2.sh fresh "
        "> /home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/exe54r_stage_b_master_v2.log 2>&1'; "
        "fi; "
        "sleep 3; "
        "while [ ! -f $OUT/DEV25_PASS.flag ]; do "
        "if grep -q '=== EXE54R STAGE B FAILED' $STAGE/exe54r_stage_b_master_v2.log 2>/dev/null; then "
        "echo '===STAGE_B_FAILED==='; cat $STAGE/exe54r_stage_b_master_v2.log; exit 0; "
        "fi; "
        "echo \"[WAIT_DEV25 $(date '+%H:%M:%S')]\"; "
        "tail -n 3 $STAGE/exe54r_stage_b_master_v2.log 2>/dev/null || true; "
        "sleep 30; "
        "done; "
        "sleep 10; "
        "echo '===MASTER_LOG_START==='; "
        "cat $STAGE/exe54r_stage_b_master_v2.log; "
        "echo '===MASTER_LOG_END==='; "
        "echo '===DEV25_REPRO_JSON_START==='; "
        "cat $OUT/dev25_repro_server.json; "
        "echo '===DEV25_REPRO_JSON_END==='"
    )

    cmd = [
        sys.executable,
        str(cts_ssh),
        "ssh",
        "cts-server",
        remote_cmd,
        "--purpose",
        "exe54r_stage_b_launch_and_wait_dev25",
    ]
    log_path = pkg_dir / "server_dev25_launch_and_wait.log"
    with log_path.open("w", encoding="utf-8", newline="\n") as lf:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert proc.stdout is not None
        full_lines: list[str] = []
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            lf.write(line)
            lf.flush()
            full_lines.append(line)
        rc = proc.wait()

    full_text = "".join(full_lines)
    if "===DEV25_REPRO_JSON_START===" in full_text and "===DEV25_REPRO_JSON_END===" in full_text:
        json_str = full_text.split("===DEV25_REPRO_JSON_START===", 1)[1].split("===DEV25_REPRO_JSON_END===", 1)[0].strip()
        (pkg_dir / "dev25_repro_server.json").write_text(json_str + "\n", encoding="utf-8", newline="\n")
        print("[EXTRACTED] dev25_repro_server.json")
    if "===MASTER_LOG_START===" in full_text and "===MASTER_LOG_END===" in full_text:
        mlog_str = full_text.split("===MASTER_LOG_START===", 1)[1].split("===MASTER_LOG_END===", 1)[0].strip()
        (pkg_dir / "exe54r_stage_b_master_after_dev25.log").write_text(mlog_str + "\n", encoding="utf-8", newline="\n")
        print("[EXTRACTED] exe54r_stage_b_master_after_dev25.log")

    sys.exit(rc)


if __name__ == "__main__":
    main()
