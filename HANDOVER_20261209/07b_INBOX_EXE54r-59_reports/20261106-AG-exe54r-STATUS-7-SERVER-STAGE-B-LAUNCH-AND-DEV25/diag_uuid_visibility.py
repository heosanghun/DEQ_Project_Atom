#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess
import sys
import time
from pathlib import Path

time.sleep(50)

cmd = (
    "LC_ALL=C; "
    "echo ===DEV_NVIDIA===; "
    "ls -la /dev/nvidia*; "
    "echo ===HRM_PID_357222_CUDA_ENV===; "
    "tr '\\0' '\\n' < /proc/357222/environ 2>/dev/null | grep -iE 'cuda|nvidia' || true; "
    "echo ===UUID_VISIBILITY_PROBE_0_TO_3===; "
    "for item in "
    "  '0:GPU-71be98b0-6b81-9257-c622-97dc97d46480' "
    "  '1:GPU-9410691f-6857-1642-ec7c-7596970e2f48' "
    "  '2:GPU-c81311d8-d210-3857-843e-bb38d24771e1' "
    "  '3:GPU-a9fed959-7113-e747-dac4-a515ac50c160'; do "
    "  idx=${item%%:*}; uuid=${item#*:}; "
    "  IDX=$idx CUDA_VISIBLE_DEVICES=$uuid /home/shoon/system1_5/.venv/bin/python -c "
    "  'import os, torch; a=torch.cuda.is_available(); u=str(torch.cuda.get_device_properties(0).uuid) if a else \"NONE\"; print(\"nvsmi_idx=\", os.environ.get(\"IDX\"), \"CVD=\", os.environ.get(\"CUDA_VISIBLE_DEVICES\"), \"is_available=\", a, \"prop_uuid=\", u)' "
    "  2>&1 || true; "
    "done; "
    "echo ===INT_INDEX_0_TO_2_UUID_MAP===; "
    "for cidx in 0 1 2; do "
    "  CUDA_VISIBLE_DEVICES=$cidx /home/shoon/system1_5/.venv/bin/python -c "
    "  'import os, torch; a=torch.cuda.is_available(); u=str(torch.cuda.get_device_properties(0).uuid) if a else \"NONE\"; print(\"CVD_int=\", os.environ.get(\"CUDA_VISIBLE_DEVICES\"), \"is_available=\", a, \"prop_uuid=\", u)' "
    "  2>&1 || true; "
    "done"
)

p = subprocess.run(
    [
        sys.executable,
        r"D:\AI\cts\shared\cts_ssh.py",
        "ssh",
        "cts-server",
        cmd,
        "--purpose",
        "exe54r_diag_uuid_visibility_utf8",
    ],
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
)
out_p = Path(__file__).resolve().parent / "diag_uuid_visibility.log"
out_p.write_text((p.stdout or "") + (p.stderr or ""), encoding="utf-8", newline="\n")
print(p.stdout)
if p.stderr:
    print(p.stderr, file=sys.stderr)
sys.exit(p.returncode)
