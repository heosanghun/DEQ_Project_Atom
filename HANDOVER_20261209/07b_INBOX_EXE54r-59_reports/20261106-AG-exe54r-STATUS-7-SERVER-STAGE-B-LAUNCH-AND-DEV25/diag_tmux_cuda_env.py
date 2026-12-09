#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess
import sys
from pathlib import Path

cmd = (
    "echo ===ENC21_STAGE_SH===; "
    "head -n 100 /home/shoon/cts_e1_s5/results_s7/cc_archive_20261027/enc21_stage/*.sh 2>/dev/null || true; "
    "echo ===TMUX_PANE_ENV===; "
    "P=$(tmux list-panes -t s5_exe40:0 -F '#{pane_pid}'); "
    "echo pane_pid=$P; "
    "tr '\\0' '\\n' < /proc/$P/environ | grep -iE 'cuda|nvidia|ld_' || true; "
    "grep -iE 'address|mem|stack|proc' /proc/$P/limits || true; "
    "echo ===TMUX_CAPTURE===; "
    "tmux capture-pane -pt s5_exe40:0 -S -35; "
    "echo ===TEST_UUID_FRESH_SHELL===; "
    "CUDA_VISIBLE_DEVICES=GPU-9410691f-6857-1642-ec7c-7596970e2f48 /home/shoon/system1_5/.venv/bin/python -c 'import os, torch; print(\"UUID:\", os.environ.get(\"CUDA_VISIBLE_DEVICES\"), torch.cuda.is_available(), torch.cuda.device_count())' 2>&1 || true; "
    "echo ===TEST_IDX_FRESH_SHELL===; "
    "CUDA_VISIBLE_DEVICES=1 /home/shoon/system1_5/.venv/bin/python -c 'import os, torch; print(\"IDX1:\", os.environ.get(\"CUDA_VISIBLE_DEVICES\"), torch.cuda.is_available(), torch.cuda.device_count())' 2>&1 || true"
)

p = subprocess.run(
    [
        sys.executable,
        r"D:\AI\cts\shared\cts_ssh.py",
        "ssh",
        "cts-server",
        cmd,
        "--purpose",
        "exe54r_diag_tmux_cuda_env",
    ],
    capture_output=True,
    text=True,
)
out_p = Path(__file__).resolve().parent / "diag_tmux_cuda_env.log"
out_p.write_text((p.stdout or "") + (p.stderr or ""), encoding="utf-8", newline="\n")
print(p.stdout)
if p.stderr:
    print(p.stderr, file=sys.stderr)
sys.exit(p.returncode)
