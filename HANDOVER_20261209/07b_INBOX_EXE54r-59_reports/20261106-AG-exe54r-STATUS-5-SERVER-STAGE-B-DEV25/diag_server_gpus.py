#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess
import sys

remote_cmd = (
    "echo ===GPUS===; "
    "nvidia-smi --query-gpu=index,uuid,name,memory.used,memory.total --format=csv,noheader; "
    "echo ===APPS===; "
    "nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name,used_memory --format=csv,noheader; "
    "echo ===PS===; "
    "ps -eo pid,user,etime,args | grep -E 'python|enc|zstar|g2v|cts' | grep -v grep; "
    "echo ===TMUX===; "
    "tmux list-windows -a 2>/dev/null || true; "
    "echo ===ARCHIVE===; "
    "ls -la /home/shoon/cts_e1_s5/results_s7/cc_archive* 2>/dev/null || true"
)
cmd = [
    sys.executable,
    r"D:\AI\cts\shared\cts_ssh.py",
    "ssh",
    "cts-server",
    remote_cmd,
    "--purpose",
    "exe54r_stage_b_diag_gpu_status",
]
sys.exit(subprocess.run(cmd).returncode)
