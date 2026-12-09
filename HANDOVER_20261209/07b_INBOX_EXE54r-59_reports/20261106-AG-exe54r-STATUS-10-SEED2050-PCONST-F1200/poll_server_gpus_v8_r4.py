#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""30-minute Server GPU eligibility poll for Stage B v8_r4 (all eligible idle GPUs 1..6 per CC 4959606)."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200")
SRC_SCRIPT = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-9B-ALL-IDLE-GPU-POLL\poll_all_8_gpus_and_autostart_v8_r4_r1.py")
CTS_SSH = Path(r"D:\AI\cts\shared\cts_ssh.py")


def main() -> None:
    remote_cmd = SRC_SCRIPT.read_text(encoding="utf-8").split('REMOTE_CMD = r"""')[1].split('"""')[0]
    p_ssh = subprocess.run(
        [
            sys.executable,
            str(CTS_SSH),
            "ssh",
            "cts-server",
            remote_cmd,
            "--purpose",
            "EXE54R 30min 8-GPU eligibility poll v8_r4 all-idle-GPUs (CC 4959606)",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p_ssh.returncode != 0:
        raise RuntimeError(f"ssh failed rc={p_ssh.returncode}: {p_ssh.stdout}\n{p_ssh.stderr}")
    lines = [ln.strip() for ln in p_ssh.stdout.splitlines() if ln.strip().startswith("{") and ln.strip().endswith("}")]
    d = json.loads(lines[-1])
    ts_tag = d["poll_ts"].replace(":", "").replace("-", "").replace("+", "_")
    out_p = OUT_DIR / f"server_gpu_poll_{ts_tag}.json"
    out_p.write_bytes((json.dumps(d, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(
        json.dumps(
            {
                "poll_ts": d["poll_ts"],
                "saved_to": out_p.name,
                "cuda_probed_gpu_count": d["cuda_probed_gpu_count"],
                "eligible_gpu_count": d["eligible_gpu_count"],
                "autostart_triggered": d["autostart_triggered"],
                "gpu1_probe_rc": d["gpus"][1]["cuda_probe_rc"],
                "gpu3_probe_rc": d["gpus"][3]["cuda_probe_rc"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
