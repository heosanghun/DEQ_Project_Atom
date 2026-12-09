#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess
import sys
from pathlib import Path

pkg_dir = Path(__file__).resolve().parent
ret_dir = pkg_dir / "server_retrieved"
ret_dir.mkdir(parents=True, exist_ok=True)

sftp_batch = pkg_dir / "sftp_fetch_v4_logs.txt"
sftp_lines = [
    f"get /home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/stage_b_v4_master.log {(ret_dir / 'stage_b_v4_master.log').as_posix()}",
    f"get /home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out/enc_dev25.log {(ret_dir / 'enc_dev25.log').as_posix()}",
    f"get /home/shoon/GPU_CLAIMS.md {(ret_dir / 'GPU_CLAIMS_after_release.md').as_posix()}",
]
sftp_batch.write_text("\n".join(sftp_lines) + "\n", encoding="utf-8", newline="\n")

p = subprocess.run(
    [
        sys.executable,
        r"D:\AI\cts\shared\cts_ssh.py",
        "sftp",
        str(sftp_batch),
        "--purpose",
        "exe54r_sftp_get_v4_logs_and_gpu_claims_batch",
    ],
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
)
print(p.stdout)
if p.stderr:
    print(p.stderr, file=sys.stderr)
sys.exit(p.returncode)
