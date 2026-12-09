#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess
import sys
import time
from pathlib import Path

time.sleep(35)

cmd = (
    "LC_ALL=C; "
    "echo ===NVSMI_QUERY_ALL_8===; "
    "nvidia-smi --query-gpu=index,uuid,pci.bus_id,compute_mode,mig.mode.current,persistence_mode,temperature.gpu,pstate,memory.used --format=csv; "
    "echo ===CGROUP_SELF===; "
    "cat /proc/self/cgroup; "
    "echo ===DMESG_NVRM===; "
    "dmesg -T 2>/dev/null | grep -iE 'nvrm|xid|nvidia|72:00|77:00|19:00|74:00' | tail -n 40 || true; "
    "echo ===JOURNAL_NVIDIA===; "
    "journalctl -k --no-pager -n 40 2>/dev/null | grep -iE 'nvrm|xid|nvidia' || true; "
    "echo ===UUID_VISIBILITY_ALL_8===; "
    "for item in "
    "  '0:GPU-71be98b0-6b81-9257-c622-97dc97d46480' "
    "  '1:GPU-9410691f-6857-1642-ec7c-7596970e2f48' "
    "  '2:GPU-c81311d8-d210-3857-843e-bb38d24771e1' "
    "  '3:GPU-a9fed959-7113-e747-dac4-a515ac50c160' "
    "  '4:GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5' "
    "  '5:GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a' "
    "  '6:GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c' "
    "  '7:GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b'; do "
    "  idx=${item%%:*}; uuid=${item#*:}; "
    "  IDX=$idx CUDA_VISIBLE_DEVICES=$uuid /home/shoon/system1_5/.venv/bin/python -c "
    "  'import os, torch; a=torch.cuda.is_available(); u=str(torch.cuda.get_device_properties(0).uuid) if a else \"NONE\"; print(\"nvsmi_idx=\", os.environ.get(\"IDX\"), \"uuid=\", os.environ.get(\"CUDA_VISIBLE_DEVICES\"), \"cuda_is_available=\", a, \"prop_uuid=\", u)' "
    "  2>&1 || true; "
    "done; "
    "echo ===GPU_CLAIMS_CURRENT===; "
    "cat /home/shoon/GPU_CLAIMS.md; "
    "echo ===GPU_CLAIMS_SHA256===; "
    "sha256sum /home/shoon/GPU_CLAIMS.md"
)

p = subprocess.run(
    [
        sys.executable,
        r"D:\AI\cts\shared\cts_ssh.py",
        "ssh",
        "cts-server",
        cmd,
        "--purpose",
        "exe54r_diag_gpu0123_cuda_rootcause",
    ],
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
)
out_p = Path(__file__).resolve().parent / "diag_gpu0123_cuda_rootcause.log"
out_p.write_text((p.stdout or "") + (p.stderr or ""), encoding="utf-8", newline="\n")
print(p.stdout)
if p.stderr:
    print(p.stderr, file=sys.stderr)
sys.exit(p.returncode)
