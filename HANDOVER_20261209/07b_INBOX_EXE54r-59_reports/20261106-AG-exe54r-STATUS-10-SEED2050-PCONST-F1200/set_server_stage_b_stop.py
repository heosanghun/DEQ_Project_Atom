#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Create STOP files in server Stage B output dirs per CC 350577d §3 (disable server Stage B autostart)."""
from __future__ import annotations

import base64
import json
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

KST = timezone(timedelta(hours=9))

REMOTE_CODE = """
import datetime, hashlib, json, pathlib
b_root = pathlib.Path("/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106")
targets = [b_root / "exe54r_stage_b_out_v8_r3", b_root / "exe54r_stage_b_out_v8_r4"]
msg = {
    "stopped_by": "CC_350577d_STAGE_B_ON_4090",
    "ts_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
}
res = []
for d in targets:
    d.mkdir(parents=True, exist_ok=True)
    sp = d / "STOP"
    if not sp.exists():
        sp.write_text(json.dumps(msg) + "\\n", encoding="utf-8")
    res.append({
        "stop_path": str(sp),
        "stop_exists": sp.exists(),
        "stop_content": sp.read_text(encoding="utf-8").strip(),
        "stop_sha256": hashlib.sha256(sp.read_bytes()).hexdigest(),
    })
print(json.dumps(res))
"""


def main() -> None:
    here = Path(__file__).resolve().parent
    cts_ssh = Path(r"D:\AI\cts\shared\cts_ssh.py")
    now_iso = datetime.now(KST).isoformat()
    b64 = base64.b64encode(REMOTE_CODE.encode("utf-8")).decode("ascii")
    remote_cmd = f"python3 -c 'import base64; exec(base64.b64decode(\"{b64}\").decode(\"utf-8\"))'"

    proc = subprocess.run(
        [
            sys.executable,
            str(cts_ssh),
            "ssh",
            "--purpose",
            "exe54r_350577d_set_server_stage_b_stop_v8r3_v8r4",
            remote_cmd,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"SSH failed rc={proc.returncode}: {proc.stderr}")

    remote_res = json.loads(proc.stdout.strip().splitlines()[-1])
    out_doc = {
        "directive_commit": "350577d45145deb32b3f08801b12b8af2bf71012",
        "executed_at_kst": now_iso,
        "ssh_rc": proc.returncode,
        "server_stage_b_autostart_enabled": False,
        "polling_30min_disabled": True,
        "remote_stop_files": remote_res,
    }
    out_path = here / "server_stage_b_stop_activated.json"
    out_path.write_text(json.dumps(out_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[STOP-SET-OK] {out_path} -> {remote_res}", flush=True)


if __name__ == "__main__":
    main()
