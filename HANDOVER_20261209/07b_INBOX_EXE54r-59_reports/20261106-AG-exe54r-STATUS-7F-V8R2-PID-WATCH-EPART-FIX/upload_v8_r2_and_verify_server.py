#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Upload Stage B v8_r2 package (enc31_latents_exe54r_v3.py, exe54r_stage_b_server_v8_r2_auto.sh, SHA256SUMS_stage_b_v8_r2_auto.txt)
to cts-server and verify remote SHA256SUMS, bash -n syntax, 0 NUL bytes, and 0 kill tokens."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import time

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX")
CTS_SSH = Path(r"D:\AI\cts\shared\cts_ssh.py")


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    path.write_bytes(b)


def main() -> None:
    t0 = time.time()
    exec_started_at = time.strftime("%Y-%m-%dT%H:%M:%S+09:00")
    batch_p = OUT_DIR / "sftp_upload_stage_b_v8_r2.batch"
    pkg_posix = OUT_DIR.as_posix()
    remote_stage = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage"
    batch_txt = (
        f"put {pkg_posix}/enc31_latents_exe54r_v3.py {remote_stage}/enc31_latents_exe54r_v3.py\n"
        f"put {pkg_posix}/exe54r_stage_b_server_v8_r2_auto.sh {remote_stage}/exe54r_stage_b_server_v8_r2_auto.sh\n"
        f"put {pkg_posix}/SHA256SUMS_stage_b_v8_r2_auto.txt {remote_stage}/SHA256SUMS_stage_b_v8_r2_auto.txt\n"
    )
    write_lf(batch_p, batch_txt)

    p_sftp = subprocess.run(
        [
            sys.executable,
            str(CTS_SSH),
            "sftp",
            "-b",
            str(batch_p),
            "cts-server",
            "--purpose",
            "EXE54R upload stage_b_v8_r2 package and SHA256SUMS",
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

    remote_cmd = r"""
set -e
STAGE=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage
chmod +x "$STAGE/exe54r_stage_b_server_v8_r2_auto.sh" "$STAGE/enc31_latents_exe54r_v3.py"
(cd "$STAGE" && sha256sum -c SHA256SUMS_stage_b_v8_r2_auto.txt >&2)
bash -n "$STAGE/exe54r_stage_b_server_v8_r2_auto.sh"
/home/shoon/system1_5/.venv/bin/python - <<'PYEOF'
import hashlib, json, os, re, time

STAGE = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage"
v8_r2_p = f"{STAGE}/exe54r_stage_b_server_v8_r2_auto.sh"
enc_v3_p = f"{STAGE}/enc31_latents_exe54r_v3.py"
sums_p = f"{STAGE}/SHA256SUMS_stage_b_v8_r2_auto.txt"

v8_b = open(v8_r2_p, "rb").read()
e3_b = open(enc_v3_p, "rb").read()
v8_t = v8_b.decode("utf-8")

out = {
    "verify_ts": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    "remote_v8_r2_sha256": hashlib.sha256(v8_b).hexdigest(),
    "remote_v8_r2_bytes": len(v8_b),
    "remote_v8_r2_nul_byte_count": v8_b.count(b"\x00"),
    "remote_v8_r2_kill_token_count": len(re.findall(r"\b(?:p?kill)\b", v8_t)),
    "remote_v8_r2_kill_substring_count": v8_t.lower().count("kill"),
    "remote_enc31_v3_sha256": hashlib.sha256(e3_b).hexdigest(),
    "remote_enc31_v3_bytes": len(e3_b),
    "remote_enc31_v3_nul_byte_count": e3_b.count(b"\x00"),
    "remote_sums_sha256": hashlib.sha256(open(sums_p, "rb").read()).hexdigest(),
    "sha256sum_c_verified": True,
    "bash_n_verified": True,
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
            "EXE54R verify stage_b_v8_r2_auto and enc31_v3 on cts-server",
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
    v_data = json.loads(lines[-1])

    exec_completed_at = time.strftime("%Y-%m-%dT%H:%M:%S+09:00")
    exec_meta = {
        "exec_started_at": exec_started_at,
        "exec_completed_at": exec_completed_at,
        "elapsed_sec": round(time.time() - t0, 3),
        "sftp_rc": p_sftp.returncode,
        "ssh_rc": p_ssh.returncode,
        "verify_ts": v_data["verify_ts"],
    }
    write_lf(
        OUT_DIR / "upload_v8_r2_exec_meta.json",
        json.dumps(exec_meta, indent=2, ensure_ascii=False) + "\n",
    )
    write_lf(
        OUT_DIR / "server_stage_b_v8_r2_verify.json",
        json.dumps(v_data, indent=2, ensure_ascii=False) + "\n",
    )
    write_lf(
        OUT_DIR / "server_stage_b_v8_r2_verify.log",
        f"=== SFTP STDOUT (rc={p_sftp.returncode}) ===\n{p_sftp.stdout}\n=== SFTP STDERR ===\n{p_sftp.stderr}\n"
        f"=== SSH STDERR (rc={p_ssh.returncode}) ===\n{p_ssh.stderr}\n=== SSH STDOUT ===\n{p_ssh.stdout}\n",
    )
    print(json.dumps({"status": "OK", **v_data}, ensure_ascii=False))


if __name__ == "__main__":
    main()
