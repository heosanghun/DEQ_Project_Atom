#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Upload Stage B v8_r3 Cooperative STOP + Lifecycle/Provenance package to cts-server and run 30-min GPU eligibility poll (CC 6d0d840, b84c0b12, 122f783)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX")
CTS_SSH = Path(r"D:\AI\cts\shared\cts_ssh.py")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    path.write_bytes(b)


def main() -> None:
    t0 = time.time()
    exec_started_at = time.strftime("%Y-%m-%dT%H:%M:%S+09:00")

    # Build the 8-entry SHA256SUMS_stage_b_v8_r3_auto.txt for the server stage directory
    enc_v3_r2_sha = sha256_file(OUT_DIR / "enc31_latents_exe54r_v3_r2.py")
    g2v13_v3_sha = sha256_file(OUT_DIR / "g2v13_enc_zstar_run_r3_exe54r_v3.py")
    v8_r3_sha = sha256_file(OUT_DIR / "exe54r_stage_b_server_v8_r3_auto.sh")

    stage_sha_txt = (
        "5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21  F_ids.json\n"
        "7de09940d1e4f33285b85af507dad95065115af54a3b509e72b8644df026a3e1  dev25_ids.json\n"
        "9bd41aec8c412f16927dfd9ede46c900191a25a1c1236eedce678d24ccb7cce4  enc31_latents_exe54r.py\n"
        f"{enc_v3_r2_sha}  enc31_latents_exe54r_v3_r2.py\n"
        f"{g2v13_v3_sha}  g2v13_enc_zstar_run_r3_exe54r_v3.py\n"
        "9f27d14deb24b03577064c0289bb570a2ba65e761327c11bca52bf905472240e  compare_dev25_server.py\n"
        "66eb7ed537ad174cd3d55a0c805e108240ea8e20c7217913e112036d4336eaec  merge_and_manifest_f1200_server_v4.py\n"
        f"{v8_r3_sha}  exe54r_stage_b_server_v8_r3_auto.sh\n"
    )
    write_lf(OUT_DIR / "SHA256SUMS_stage_b_v8_r3_auto.txt", stage_sha_txt)

    batch_p = OUT_DIR / "sftp_upload_stage_b_v8_r3.batch"
    pkg_posix = OUT_DIR.as_posix()
    remote_stage = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage"
    batch_txt = (
        f"put {pkg_posix}/enc31_latents_exe54r_v3_r2.py {remote_stage}/enc31_latents_exe54r_v3_r2.py\n"
        f"put {pkg_posix}/g2v13_enc_zstar_run_r3_exe54r_v3.py {remote_stage}/g2v13_enc_zstar_run_r3_exe54r_v3.py\n"
        f"put {pkg_posix}/exe54r_stage_b_server_v8_r3_auto.sh {remote_stage}/exe54r_stage_b_server_v8_r3_auto.sh\n"
        f"put {pkg_posix}/SHA256SUMS_stage_b_v8_r3_auto.txt {remote_stage}/SHA256SUMS_stage_b_v8_r3_auto.txt\n"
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
            "EXE54R upload stage_b_v8_r3 lifecycle and provenance package and SHA256SUMS",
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

    # 2. Single SSH call: chmod +x, sha256sum -c, bash -n, verify 0 NUL & 0 kill on server, poll GPUs 1,3,4,5,6,7
    remote_cmd = r"""
set -e
STAGE=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage
chmod +x "$STAGE/exe54r_stage_b_server_v8_r3_auto.sh" "$STAGE/enc31_latents_exe54r_v3_r2.py" "$STAGE/g2v13_enc_zstar_run_r3_exe54r_v3.py"
(cd "$STAGE" && sha256sum -c SHA256SUMS_stage_b_v8_r3_auto.txt >&2)
bash -n "$STAGE/exe54r_stage_b_server_v8_r3_auto.sh"
/home/shoon/system1_5/.venv/bin/python - <<'PYEOF'
import glob, json, os, re, subprocess, time

STAGE = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage"
PY = "/home/shoon/system1_5/.venv/bin/python"
FORBIDDEN_INDICES = {0, 2}
FORBIDDEN_UUIDS = {
    "GPU-71be98b0-6b81-9257-c622-97dc97d46480",
    "GPU-c81311d8-d210-3857-843e-bb38d24771e1",
}
ALLOWED_INDICES = {1, 3, 4, 5, 6, 7}

v8r3_path = f"{STAGE}/exe54r_stage_b_server_v8_r3_auto.sh"
v8r3_bytes = open(v8r3_path, "rb").read()
v8r3_nul_bytes = v8r3_bytes.count(b"\x00")
v8r3_text = v8r3_bytes.decode("utf-8")
v8r3_kill_tokens = len(re.findall(r"\b(?:p?kill)\b", v8r3_text))
v8r3_kill_substr = v8r3_text.lower().count("kill")
assert v8r3_nul_bytes == 0, f"Remote v8_r3 script has {v8r3_nul_bytes} NUL bytes"
assert v8r3_kill_tokens == 0 and v8r3_kill_substr == 0, f"Remote v8_r3 script has kill count {v8r3_kill_tokens}/{v8r3_kill_substr}"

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
    mem_under_1gib_and_no_numeric_or_env = (mem_used < 1024) and (len(numeric_apps) == 0) and (len(matching_env) == 0)
    cuda_probe_executed = False
    cuda_is_available = None
    cuda_probe_rc = None
    cuda_probe_stdout = None
    cuda_probe_stderr = None
    if allowed and mem_under_1gib_and_no_numeric_or_env:
        cuda_probe_executed = True
        cuda_probed_count += 1
        env_copy = dict(os.environ, CUDA_VISIBLE_DEVICES=uuid)
        p_c = subprocess.run(
            [PY, "-c", "import sys, torch; ok = bool(torch.cuda.is_available()); print(f'cuda_avail={ok}'); sys.exit(0 if ok else 1)"],
            env=env_copy,
            capture_output=True,
            text=True,
        )
        cuda_probe_rc = int(p_c.returncode)
        cuda_probe_stdout = (p_c.stdout or "").strip()
        cuda_probe_stderr = (p_c.stderr or "").strip()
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
        "cuda_probe_rc": cuda_probe_rc,
        "cuda_probe_stdout": cuda_probe_stdout,
        "cuda_probe_stderr": cuda_probe_stderr,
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
    launch_log_path = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_v8_r3_autostart.log"
    subprocess.Popen(
        ["nohup", "bash", f"{STAGE}/exe54r_stage_b_server_v8_r3_auto.sh", "fresh", csv_u],
        stdout=open(launch_log_path, "ab"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    time.sleep(3)
    launched = True

out = {
    "poll_ts": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    "stage_b_v8_r3_verified_on_server": True,
    "remote_v8_r3_nul_byte_count": v8r3_nul_bytes,
    "remote_v8_r3_kill_token_count": v8r3_kill_tokens,
    "remote_v8_r3_kill_substring_count": v8r3_kill_substr,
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
            "EXE54R verify stage_b_v8_r3_auto and 30min GPU eligibility poll (CC 6d0d840)",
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
        OUT_DIR / "upload_v8_r3_and_poll_exec_meta.json",
        json.dumps(exec_meta, indent=2, ensure_ascii=False) + "\n",
    )
    write_lf(
        OUT_DIR / "server_stage_b_v8_r3_upload_and_gpu_poll.json",
        json.dumps(poll_data, indent=2, ensure_ascii=False) + "\n",
    )
    write_lf(
        OUT_DIR / "server_stage_b_v8_r3_upload_and_gpu_poll.log",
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
                "remote_v8_r3_nul_byte_count": poll_data["remote_v8_r3_nul_byte_count"],
                "remote_v8_r3_kill_token_count": poll_data["remote_v8_r3_kill_token_count"],
                "cuda_probed_gpu_count": poll_data["cuda_probed_gpu_count"],
                "eligible_gpu_count": poll_data["eligible_gpu_count"],
                "autostart_triggered": poll_data["autostart_triggered"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
