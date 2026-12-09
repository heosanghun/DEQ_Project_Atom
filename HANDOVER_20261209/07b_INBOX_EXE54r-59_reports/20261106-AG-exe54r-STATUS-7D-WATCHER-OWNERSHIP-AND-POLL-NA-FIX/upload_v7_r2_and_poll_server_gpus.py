from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX")
CTS_SSH = Path(r"D:\AI\cts\shared\cts_ssh.py")


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    path.write_bytes(b)


def main() -> None:
    t0 = time.time()
    exec_started_at = time.strftime("%Y-%m-%dT%H:%M:%S+09:00")
    batch_p = OUT_DIR / "sftp_upload_stage_b_v7_r2.batch"
    batch_txt = (
        "put D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX/exe54r_stage_b_server_v7_r3_auto.sh "
        "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/exe54r_stage_b_server_v7_r3_auto.sh\n"
        "put D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX/SHA256SUMS_stage_b_v7_r3_auto.txt "
        "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/SHA256SUMS_stage_b_v7_r3_auto.txt\n"
    )
    write_lf(batch_p, batch_txt)

    # 1. SFTP upload
    p_sftp = subprocess.run(
        [
            sys.executable,
            str(CTS_SSH),
            "sftp",
            "-b",
            str(batch_p),
            "cts-server",
            "--purpose",
            "EXE54R upload stage_b_v7_r3_auto launcher and SHA256SUMS",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p_sftp.returncode != 0:
        raise RuntimeError(f"sftp failed rc={p_sftp.returncode}: {p_sftp.stdout}\n{p_sftp.stderr}")

    # Wait 62 seconds to strictly respect R7-1 (max 1 connection per 60 seconds)
    time.sleep(62)

    # 2. Single SSH call: chmod +x, sha256sum -c, bash -n, check 0 NUL bytes on server, poll GPUs 1,3,4,5,6,7 per CC 598f3d9 L7
    remote_cmd = r"""
set -e
STAGE=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage
chmod +x "$STAGE/exe54r_stage_b_server_v7_r3_auto.sh"
(cd "$STAGE" && sha256sum -c SHA256SUMS_stage_b_v7_r3_auto.txt >&2)
bash -n "$STAGE/exe54r_stage_b_server_v7_r3_auto.sh"
/home/shoon/system1_5/.venv/bin/python - <<'PYEOF'
import glob, json, os, subprocess, time

STAGE = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage"
PY = "/home/shoon/system1_5/.venv/bin/python"
FORBIDDEN_INDICES = {0, 2}
FORBIDDEN_UUIDS = {
    "GPU-71be98b0-6b81-9257-c622-97dc97d46480",
    "GPU-c81311d8-d210-3857-843e-bb38d24771e1",
}
ALLOWED_INDICES = {1, 3, 4, 5, 6, 7}

v7_path = f"{STAGE}/exe54r_stage_b_server_v7_r3_auto.sh"
v7_nul_bytes = open(v7_path, "rb").read().count(b"\x00")
assert v7_nul_bytes == 0, f"Remote v7_r3 script has {v7_nul_bytes} NUL bytes"

q_gpu = subprocess.check_output(
    ["nvidia-smi", "--query-gpu=index,uuid,pci.bus_id,memory.used,memory.total", "--format=csv,noheader,nounits"],
    text=True,
).strip().splitlines()

nul_sep = "\x00"
env_records = []
for ep in glob.glob("/proc/[0-9]*/environ"):
    try:
        pid = int(ep.split("/")[2])
        raw = open(ep, "rb").read().decode("utf-8", errors="ignore")
    except Exception:
        continue
    for item in raw.split(nul_sep):
        if item.startswith("CUDA_VISIBLE_DEVICES="):
            val = item.split("=", 1)[1]
            try:
                cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", errors="ignore").replace(nul_sep, " ").strip()
            except Exception:
                cmd = "<unreadable>"
            env_records.append({"pid": pid, "cvd": val, "cmd": cmd[:120]})

gpus = []
eligible_uuids = []
eligible_indices = []
cuda_probed_count = 0
for line in q_gpu:
    parts = [x.strip() for x in line.split(",")]
    idx = int(parts[0])
    uuid = parts[1]
    bus = parts[2]
    mem_used = int(parts[3])
    mem_total = int(parts[4])
    q_apps = subprocess.check_output(
        ["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits", "-i", uuid],
        text=True,
    ).strip()
    raw_rows = [x.strip() for x in q_apps.splitlines() if x.strip()]
    numeric_apps = []
    na_rows = []
    for r_line in raw_rows:
        first_col = r_line.split(",")[0].strip()
        if first_col.isdigit():
            numeric_apps.append(r_line)
        elif "N/A" in r_line:
            na_rows.append(r_line)
    if len(na_rows) > 0 and len(numeric_apps) == 0:
        process_info_status = "unavailable_NA"
    elif len(numeric_apps) > 0:
        process_info_status = "numeric_pids_present"
    else:
        process_info_status = "no_compute_processes"

    idx_str = str(idx)
    matching_env = []
    for r in env_records:
        tokens = [t.strip() for t in r["cvd"].split(",") if t.strip()]
        if uuid in tokens or idx_str in tokens:
            matching_env.append(r)

    allowed = (idx in ALLOWED_INDICES) and (idx not in FORBIDDEN_INDICES) and (uuid not in FORBIDDEN_UUIDS)
    # CC 598f3d9 L7: [N/A] is NOT counted as an external process; when numeric_apps == 0 and matching_env == 0,
    # idle eligibility is determined by mem_used < 1024 (< 1 GiB) AND CUDA availability on that UUID.
    mem_under_1gib_and_no_numeric_or_env = (mem_used < 1024) and (len(numeric_apps) == 0) and (len(matching_env) == 0)
    cuda_probe_executed = False
    cuda_is_available = None
    if allowed and mem_under_1gib_and_no_numeric_or_env:
        cuda_probe_executed = True
        cuda_probed_count += 1
        env_copy = dict(os.environ, CUDA_VISIBLE_DEVICES=uuid)
        p_c = subprocess.run([PY, "-c", "import sys, torch; sys.exit(0 if torch.cuda.is_available() else 1)"], env=env_copy)
        cuda_is_available = bool(p_c.returncode == 0)
    eligible = bool(allowed and mem_under_1gib_and_no_numeric_or_env and (cuda_is_available is True))
    if eligible:
        eligible_uuids.append(uuid)
        eligible_indices.append(idx)
    gpus.append({
        "index": idx,
        "uuid": uuid,
        "pci_bus_id": bus,
        "mem_used_mib": mem_used,
        "mem_total_mib": mem_total,
        "raw_compute_apps_rows": raw_rows,
        "numeric_compute_pids_count": len(numeric_apps),
        "numeric_compute_apps": numeric_apps,
        "na_rows_count": len(na_rows),
        "process_info_status": process_info_status,
        "matching_environ_count": len(matching_env),
        "matching_environ_unique_pids": len({r["pid"] for r in matching_env}),
        "matching_environ": matching_env,
        "allowed_by_policy": allowed,
        "mem_under_1gib_and_no_numeric_or_env": mem_under_1gib_and_no_numeric_or_env,
        "cuda_probe_executed": cuda_probe_executed,
        "cuda_is_available": cuda_is_available,
        "eligible_for_autostart": eligible,
    })

launched = False
selected_uuids = []
selected_indices = []
launch_log_path = None
if len(eligible_uuids) >= 1:
    selected_uuids = eligible_uuids[:3]
    selected_indices = eligible_indices[:3]
    csv_u = ",".join(selected_uuids)
    launch_log_path = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_v7_r3_autostart.log"
    subprocess.Popen(
        ["nohup", "bash", f"{STAGE}/exe54r_stage_b_server_v7_r3_auto.sh", "fresh", csv_u],
        stdout=open(launch_log_path, "ab"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    time.sleep(3)
    launched = True

out = {
    "poll_ts": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    "stage_b_v7_r2_verified_on_server": True,
    "remote_v7_r2_nul_byte_count": v7_nul_bytes,
    "gpu_count": len(gpus),
    "allowed_gpu_indices": [1, 3, 4, 5, 6, 7],
    "forbidden_gpu_indices": [0, 2],
    "cuda_probed_gpu_count": cuda_probed_count,
    "eligible_gpu_count": len(eligible_uuids),
    "eligible_gpu_indices": eligible_indices,
    "eligible_gpu_uuids": eligible_uuids,
    "autostart_triggered": launched,
    "selected_gpu_indices": selected_indices,
    "selected_gpu_uuids": selected_uuids,
    "launch_log_path": launch_log_path,
    "gpus": gpus,
}
print(json.dumps(out, ensure_ascii=False))
PYEOF
"""
    p_ssh = subprocess.run(
        [
            sys.executable,
            str(CTS_SSH),
            "ssh",
            "cts-server",
            remote_cmd,
            "--purpose",
            "EXE54R verify stage_b_v7_r2_auto and 30min GPU eligibility poll (CC 598f3d9)",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p_ssh.returncode != 0:
        raise RuntimeError(f"ssh failed rc={p_ssh.returncode}: {p_ssh.stdout}\n{p_ssh.stderr}")

    lines = [ln.strip() for ln in p_ssh.stdout.splitlines() if ln.strip().startswith("{") and ln.strip().endswith("}")]
    if not lines:
        raise RuntimeError(f"Could not find JSON line in ssh output:\n{p_ssh.stdout}\n{p_ssh.stderr}")
    poll_data = json.loads(lines[-1])

    exec_completed_at = time.strftime("%Y-%m-%dT%H:%M:%S+09:00")
    exec_meta = {
        "exec_started_at": exec_started_at,
        "exec_completed_at": exec_completed_at,
        "elapsed_sec": round(time.time() - t0, 3),
        "sftp_rc": p_sftp.returncode,
        "ssh_rc": p_ssh.returncode,
        "poll_ts": poll_data["poll_ts"],
    }
    write_lf(
        OUT_DIR / "upload_v7_r2_and_poll_exec_meta.json",
        json.dumps(exec_meta, indent=2, ensure_ascii=False) + "\n",
    )
    write_lf(
        OUT_DIR / "server_stage_b_v7_r2_upload_and_gpu_poll.json",
        json.dumps(poll_data, indent=2, ensure_ascii=False) + "\n",
    )
    write_lf(
        OUT_DIR / "server_stage_b_v7_r2_upload_and_gpu_poll.log",
        f"=== SFTP STDOUT (rc={p_sftp.returncode}) ===\n{p_sftp.stdout}\n=== SFTP STDERR ===\n{p_sftp.stderr}\n"
        f"=== SSH STDERR (rc={p_ssh.returncode}) ===\n{p_ssh.stderr}\n=== SSH STDOUT ===\n{p_ssh.stdout}\n",
    )
    print(
        json.dumps(
            {
                "status": "OK",
                "sftp_rc": p_sftp.returncode,
                "ssh_rc": p_ssh.returncode,
                "poll_ts": poll_data["poll_ts"],
                "remote_v7_r2_nul_byte_count": poll_data["remote_v7_r2_nul_byte_count"],
                "cuda_probed_gpu_count": poll_data["cuda_probed_gpu_count"],
                "eligible_gpu_count": poll_data["eligible_gpu_count"],
                "autostart_triggered": poll_data["autostart_triggered"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
