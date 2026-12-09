#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""upload_v5_and_poll_server_gpus.py
1. Uploads exe54r_stage_b_server_v5_auto.sh, merge_and_manifest_f1200_server_v4.py, and SHA256SUMS_stage_b_v5_auto.txt
   to cts-server (/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/) via shared/cts_ssh.py sftp.
2. Waits 65s (R7-1) and executes 1 SSH call via shared/cts_ssh.py ssh that:
   - Verifies remote SHA256s and stage_b_v5_auto checksums.
   - Executes the 30-minute Server Stage B Auto-Start poll (CC 122f783 sec 2.1 & d6db558 sec 2).
   - Only calls torch.cuda.is_available() on allowed GPUs (1,3,4,5,6,7) that already have mem < 1024 MiB,
     compute_apps == 0, and no other job in /proc/*/environ (never touching busy HRM GPUs 4-7).
   - If >= 1 allowed GPU is eligible, launches exe54r_stage_b_server_v5_auto.sh fresh on up to 3 eligible GPUs.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import time

OUT_DIR = Path(__file__).resolve().parent
CTS_SSH = Path(r"D:\AI\cts\shared\cts_ssh.py")
REMOTE_STAGE = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage"


def main() -> None:
    batch_p = OUT_DIR / "sftp_upload_stage_b_v5_auto.batch"
    f1 = (OUT_DIR / "exe54r_stage_b_server_v5_auto.sh").as_posix()
    f2 = (OUT_DIR / "merge_and_manifest_f1200_server_v4.py").as_posix()
    f3 = (OUT_DIR / "SHA256SUMS_stage_b_v5_auto.txt").as_posix()
    batch_txt = (
        f"cd {REMOTE_STAGE}\n"
        f"put {f1} exe54r_stage_b_server_v5_auto.sh\n"
        f"put {f2} merge_and_manifest_f1200_server_v4.py\n"
        f"put {f3} SHA256SUMS_stage_b_v5_auto.txt\n"
        f"ls -l exe54r_stage_b_server_v5_auto.sh\n"
        f"ls -l merge_and_manifest_f1200_server_v4.py\n"
        f"ls -l SHA256SUMS_stage_b_v5_auto.txt\n"
    )
    batch_p.write_bytes(batch_txt.encode("utf-8"))

    r_sftp = subprocess.run(
        [
            sys.executable,
            str(CTS_SSH),
            "sftp",
            "-b",
            str(batch_p),
            "cts-server",
            "--purpose",
            "exe54r_upload_stage_b_v5_auto",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    (OUT_DIR / "sftp_upload_stage_b_v5_auto.log").write_bytes(
        (r_sftp.stdout + (f"\n[STDERR]\n{r_sftp.stderr}" if r_sftp.stderr else "")).encode("utf-8")
    )
    if r_sftp.returncode != 0:
        raise RuntimeError(f"SFTP failed with rc={r_sftp.returncode}: {r_sftp.stderr}")

    time.sleep(65)

    remote_cmd = f"""set -uo pipefail
cd {REMOTE_STAGE}
chmod +x exe54r_stage_b_server_v5_auto.sh merge_and_manifest_f1200_server_v4.py
sha256sum exe54r_stage_b_server_v5_auto.sh merge_and_manifest_f1200_server_v4.py SHA256SUMS_stage_b_v5_auto.txt
sha256sum -c SHA256SUMS_stage_b_v5_auto.txt
/home/shoon/system1_5/.venv/bin/python - <<'PYEOF'
import glob, json, os, subprocess, time
allowed_indices = {{1, 3, 4, 5, 6, 7}}
forbidden_indices = {{0, 2}}

# Gather CUDA_VISIBLE_DEVICES from /proc/*/environ
env_claims = {{}}
for ep in glob.glob("/proc/[0-9]*/environ"):
    try:
        pid = int(ep.split("/")[2])
        raw = open(ep, "rb").read().decode("utf-8", errors="ignore")
        for kv in raw.split("\\0"):
            if kv.startswith("CUDA_VISIBLE_DEVICES="):
                val = kv.split("=", 1)[1]
                env_claims[pid] = val
    except Exception:
        continue

q_gpu = subprocess.check_output(
    ["nvidia-smi", "--query-gpu=index,uuid,pci.bus_id,mig.mode.current,memory.used", "--format=csv,noheader,nounits"],
    text=True,
).strip().splitlines()

rows = []
eligible = []
for line in q_gpu:
    parts = [x.strip() for x in line.split(",")]
    idx = int(parts[0])
    uuid = parts[1]
    bus = parts[2]
    mig = parts[3]
    mem = int(parts[4])
    q_apps = subprocess.check_output(
        ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader", "-i", uuid],
        text=True,
    ).strip().splitlines()
    app_pids = [int(x.strip()) for x in q_apps if x.strip().isdigit()]
    env_pids = [pid for pid, cvd in env_claims.items() if uuid in cvd]
    allowed = idx in allowed_indices and idx not in forbidden_indices
    cuda_probed = False
    cuda_avail = None
    if allowed and mem < 1024 and len(app_pids) == 0 and len(env_pids) == 0:
        cuda_probed = True
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=uuid)
        r = subprocess.run(
            ["/home/shoon/system1_5/.venv/bin/python", "-c", "import sys, torch; sys.exit(0 if torch.cuda.is_available() else 1)"],
            env=env,
            capture_output=True,
            text=True,
        )
        cuda_avail = (r.returncode == 0)
        if cuda_avail:
            eligible.append(uuid)
    rows.append({{
        "nvsmi_index": idx,
        "uuid": uuid,
        "pci_bus_id": bus,
        "mig_mode_current": mig,
        "memory_used_mib": mem,
        "compute_app_count": len(app_pids),
        "environ_referencing_pids": env_pids,
        "allowed_by_122f783": allowed,
        "cuda_probed": cuda_probed,
        "cuda_is_available": cuda_avail,
        "eligible_for_autostart": bool(cuda_avail is True),
    }})

selected = eligible[:3]
autostart_triggered = False
if len(selected) >= 1:
    autostart_triggered = True
    csv_u = ",".join(selected)
    subprocess.Popen(
        ["nohup", "bash", f"{REMOTE_STAGE}/exe54r_stage_b_server_v5_auto.sh", "fresh", csv_u],
        stdout=open("/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/stage_b_v5_autostart.log", "ab"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )

payload = {{
    "poll_timestamp_kst": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    "eligible_gpu_count": len(eligible),
    "selected_uuids": selected,
    "autostart_triggered": autostart_triggered,
    "gpus": rows,
}}
print("===POLL_JSON_BEGIN===")
print(json.dumps(payload, indent=2))
print("===POLL_JSON_END===")
PYEOF
"""
    r_ssh = subprocess.run(
        [
            sys.executable,
            str(CTS_SSH),
            "ssh",
            "cts-server",
            remote_cmd,
            "--purpose",
            "exe54r_verify_v5_and_30m_poll",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    (OUT_DIR / "server_v5_upload_and_poll.log").write_bytes(
        (r_ssh.stdout + (f"\n[STDERR]\n{r_ssh.stderr}" if r_ssh.stderr else "")).encode("utf-8")
    )
    if r_ssh.returncode != 0:
        raise RuntimeError(f"SSH failed with rc={r_ssh.returncode}: {r_ssh.stderr}")

    out_txt = r_ssh.stdout
    j_str = out_txt.split("===POLL_JSON_BEGIN===\n")[1].split("\n===POLL_JSON_END===")[0]
    poll_obj = json.loads(j_str)
    (OUT_DIR / "server_gpu_poll_1448.json").write_bytes((json.dumps(poll_obj, indent=2) + "\n").encode("utf-8"))
    print(
        json.dumps(
            {
                "status": "OK",
                "sftp_rc": r_sftp.returncode,
                "ssh_rc": r_ssh.returncode,
                "eligible_gpu_count": poll_obj["eligible_gpu_count"],
                "autostart_triggered": poll_obj["autostart_triggered"],
            }
        )
    )


if __name__ == "__main__":
    main()
