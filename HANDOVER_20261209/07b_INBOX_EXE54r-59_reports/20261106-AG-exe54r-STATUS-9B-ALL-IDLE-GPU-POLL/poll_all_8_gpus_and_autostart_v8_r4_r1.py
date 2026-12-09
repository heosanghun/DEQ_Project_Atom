#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Immediate 8-GPU inspection and all-idle-GPU Stage B auto-start (r1: probes all allowed GPUs with mem<1GiB & 0 compute/environ processes, parses comma-separated GPU_CLAIMS.md) per CC 4959606."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import time

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-9B-ALL-IDLE-GPU-POLL")
CTS_SSH = Path(r"D:\AI\cts\shared\cts_ssh.py")


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    path.write_bytes(b)


REMOTE_CMD = r"""
set -e
STAGE=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage
/home/shoon/system1_5/.venv/bin/python - <<'PYEOF'
import glob, hashlib, json, os, pwd, re, subprocess, time
from pathlib import Path

STAGE = Path("/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage")
PY = "/home/shoon/system1_5/.venv/bin/python"
CLAIMS_PATH = Path("/home/shoon/GPU_CLAIMS.md")

FORBIDDEN_INDICES = {0, 2}
FORBIDDEN_UUIDS = {
    "GPU-71be98b0-6b81-9257-c622-97dc97d46480",
    "GPU-c81311d8-d210-3857-843e-bb38d24771e1",
}
ALLOWED_INDICES = {1, 3, 4, 5, 6, 7}

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())

v8r3_p = STAGE / "exe54r_stage_b_server_v8_r3_auto.sh"
merge_v4_p = STAGE / "merge_and_manifest_f1200_server_v4.py"
v8r4_p = STAGE / "exe54r_stage_b_server_v8_r4_all_idle.sh"
merge_v4r1_p = STAGE / "merge_and_manifest_f1200_server_v4_r1.py"
sha_v8r4_p = STAGE / "SHA256SUMS_stage_b_v8_r4_all_idle.txt"

if not merge_v4r1_p.exists():
    merge_v4_txt = merge_v4_p.read_text(encoding="utf-8")
    merge_v4r1_txt = merge_v4_txt.replace(
        "if not (1 <= int(args.num_shards) <= 3)",
        "if not (1 <= int(args.num_shards) <= 6)",
    )
    merge_v4r1_p.write_bytes(merge_v4r1_txt.encode("utf-8"))
    os.chmod(merge_v4r1_p, 0o755)

if not v8r4_p.exists():
    v8r3_txt = v8r3_p.read_text(encoding="utf-8")
    v8r4_txt = (
        v8r3_txt.replace(
            "Supports 1 to 3 allowed GPUs",
            "Supports 1 to 6 allowed GPUs (all eligible idle GPUs per CC 4959606)",
        )
        .replace(
            "O=${3:-$B_ROOT/exe54r_stage_b_out_v8_r3}",
            "OLD_V8R3_O=$B_ROOT/exe54r_stage_b_out_v8_r3\nO=${3:-$B_ROOT/exe54r_stage_b_out_v8_r4}",
        )
        .replace(
            '[ "$O" != "$OLD_FAILED_O" ] && [ "$O" != "$OLD_V5_O" ] && [ "$O" != "$OLD_V6_O" ] && [ "$O" != "$OLD_V7_O" ]',
            '[ "$O" != "$OLD_FAILED_O" ] && [ "$O" != "$OLD_V5_O" ] && [ "$O" != "$OLD_V6_O" ] && [ "$O" != "$OLD_V7_O" ] && [ "$O" != "$OLD_V8R3_O" ]',
        )
        .replace(
            '[ "$NUM_SHARDS" -ge 1 ] && [ "$NUM_SHARDS" -le 3 ] || fail "NUM_SHARDS must be 1..3, got $NUM_SHARDS"',
            '[ "$NUM_SHARDS" -ge 1 ] && [ "$NUM_SHARDS" -le 6 ] || fail "NUM_SHARDS must be 1..6, got $NUM_SHARDS"',
        )
        .replace(
            "SHA256SUMS_stage_b_v8_r3_auto.txt",
            "SHA256SUMS_stage_b_v8_r4_all_idle.txt",
        )
        .replace(
            "merge_and_manifest_f1200_server_v4.py",
            "merge_and_manifest_f1200_server_v4_r1.py",
        )
    )
    v8r4_p.write_bytes(v8r4_txt.encode("utf-8"))
    os.chmod(v8r4_p, 0o755)

if not sha_v8r4_p.exists():
    sha_lines = [
        f"{sha256_file(STAGE / 'F_ids.json')}  F_ids.json",
        f"{sha256_file(STAGE / 'dev25_ids.json')}  dev25_ids.json",
        f"{sha256_file(STAGE / 'enc31_latents_exe54r.py')}  enc31_latents_exe54r.py",
        f"{sha256_file(STAGE / 'enc31_latents_exe54r_v3_r2.py')}  enc31_latents_exe54r_v3_r2.py",
        f"{sha256_file(STAGE / 'g2v13_enc_zstar_run_r3_exe54r_v3.py')}  g2v13_enc_zstar_run_r3_exe54r_v3.py",
        f"{sha256_file(STAGE / 'compare_dev25_server.py')}  compare_dev25_server.py",
        f"{sha256_file(STAGE / 'merge_and_manifest_f1200_server_v4.py')}  merge_and_manifest_f1200_server_v4.py",
        f"{sha256_file(merge_v4r1_p)}  merge_and_manifest_f1200_server_v4_r1.py",
        f"{sha256_file(v8r3_p)}  exe54r_stage_b_server_v8_r3_auto.sh",
        f"{sha256_file(v8r4_p)}  exe54r_stage_b_server_v8_r4_all_idle.sh",
    ]
    sha_v8r4_p.write_bytes(("\n".join(sha_lines) + "\n").encode("utf-8"))

v8r4_bytes = v8r4_p.read_bytes()
v8r4_txt = v8r4_bytes.decode("utf-8")
subprocess.check_call(["bash", "-n", str(v8r4_p)])
subprocess.check_call(["sha256sum", "-c", str(sha_v8r4_p)], cwd=str(STAGE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

smi_table = subprocess.check_output(["nvidia-smi"], text=True, errors="replace")
smi_blocks = {}
cur_idx = None
for ln in smi_table.splitlines():
    m = re.match(r"^\|\s+([0-7])\s+NVIDIA\s+", ln)
    if m:
        cur_idx = int(m.group(1))
        smi_blocks[cur_idx] = [ln]
    elif cur_idx is not None and ln.startswith("|"):
        smi_blocks[cur_idx].append(ln)
    elif ln.startswith("+---"):
        cur_idx = None

# Also extract Xorg or G-type processes from nvidia-smi table bottom section
smi_table_procs = {i: [] for i in range(8)}
in_proc_table = False
for ln in smi_table.splitlines():
    if ln.startswith("| Processes:"):
        in_proc_table = True
    elif in_proc_table and re.match(r"^\|\s+[0-7]\s+", ln):
        toks = ln.strip("|").split()
        g_i = int(toks[0])
        p_id = int(toks[3])
        p_type = toks[4]
        p_name = toks[5]
        p_mem = toks[6]
        smi_table_procs[g_i].append({"pid": p_id, "type": p_type, "name": p_name, "mem": p_mem})

q_gpu = subprocess.check_output(
    [
        "nvidia-smi",
        "--query-gpu=index,uuid,pci.bus_id,memory.used,memory.total,mig.mode.current,mig.mode.pending,persistence_mode,pstate",
        "--format=csv,noheader,nounits",
    ],
    text=True,
).strip().splitlines()

nul_sep = "\x00"
env_records = []
for proc_dir in glob.glob("/proc/[0-9]*"):
    try:
        pid = int(proc_dir.split("/")[2])
    except Exception:
        continue
    try:
        st = os.stat(proc_dir)
        user = pwd.getpwuid(st.st_uid).pw_name
    except Exception:
        user = "unknown"
    try:
        cmd = open(f"{proc_dir}/cmdline", "rb").read().decode("utf-8", errors="ignore").replace(nul_sep, " ").strip()
    except Exception:
        cmd = ""
    if not cmd:
        continue
    try:
        raw_env = open(f"{proc_dir}/environ", "rb").read().decode("utf-8", errors="ignore")
        for item in raw_env.split(nul_sep):
            if item.startswith("CUDA_VISIBLE_DEVICES="):
                val = item.split("=", 1)[1]
                env_records.append({"pid": pid, "user": user, "cvd": val, "cmd": cmd[:160]})
    except Exception:
        pass

claims_text = CLAIMS_PATH.read_text(encoding="utf-8", errors="replace") if CLAIMS_PATH.exists() else ""
claims_sha_before = sha256_file(CLAIMS_PATH) if CLAIMS_PATH.exists() else None

claims_sections = []
cur_sec = None
for ln in claims_text.splitlines():
    if ln.startswith("## "):
        if cur_sec:
            claims_sections.append(cur_sec)
        cur_sec = {"header": ln.strip(), "lines": [ln.strip()]}
    elif cur_sec is not None:
        cur_sec["lines"].append(ln.strip())
if cur_sec:
    claims_sections.append(cur_sec)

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
    mig_cur = parts[5]
    mig_pend = parts[6]
    pmode = parts[7]
    pstate = parts[8]

    block_txt = "\n".join(smi_blocks.get(idx, []))
    reset_required = ("reset" in mig_cur.lower()) or ("reset" in mig_pend.lower()) or ("GPU Reset Required" in block_txt)
    err_in_block = ("ERR!" in block_txt)
    if reset_required or err_in_block:
        mig_reset_status = f"MIG={mig_cur} / Reset 필요(ERR!={int(err_in_block)})"
    else:
        mig_reset_status = f"MIG={mig_cur} / 정상(Reset 불요, ERR!={int(err_in_block)})"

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

    idx_str = str(idx)
    matching_env = []
    for r in env_records:
        tokens = [t.strip() for t in r["cvd"].split(",") if t.strip()]
        if uuid in tokens or idx_str in tokens:
            matching_env.append(r)

    # Determine compute/graphics processes on this GPU
    table_p = smi_table_procs.get(idx, [])
    compute_pids = []
    for r_line in numeric_apps:
        c_parts = [x.strip() for x in r_line.split(",")]
        p_id = int(c_parts[0])
        try:
            cmd = open(f"/proc/{p_id}/cmdline", "rb").read().decode("utf-8", errors="ignore").replace(nul_sep, " ").strip()
        except Exception:
            cmd = c_parts[1]
        owner_job = "HRM_repro" if "HRM_repro" in cmd else ("CTS" if "cts" in cmd.lower() else "other")
        compute_pids.append({"pid": p_id, "used_mem_mib": int(c_parts[2]), "owner_job": owner_job, "cmd": cmd[:140]})

    if len(na_rows) > 0 and len(numeric_apps) == 0:
        process_info_status = "unavailable_NA"
    elif len(numeric_apps) > 0:
        process_info_status = "numeric_pids_present"
    else:
        process_info_status = "no_compute_processes"

    # Match sections in GPU_CLAIMS.md
    gpu_claim_matches = []
    for sec in claims_sections:
        matched = False
        for l in sec["lines"]:
            if uuid in l:
                matched = True
            elif l.lower().startswith("gpu:") or l.lower().startswith("- gpu_index:"):
                # Check comma/space separated indices before any parenthetical comment
                main_part = l.split("(")[0].split("--")[0]
                nums = [int(x) for x in re.findall(r"\b[0-7]\b", main_part)]
                if idx in nums:
                    matched = True
        if matched:
            released = any("released_at" in l.lower() for l in sec["lines"])
            gpu_claim_matches.append({"header": sec["header"], "released": released, "lines": sec["lines"]})

    if gpu_claim_matches:
        claim_items_str = " ; ".join(f"{m['header']}(released={int(m['released'])})" for m in gpu_claim_matches)
    else:
        claim_items_str = "미등록(항목 없음)"

    allowed = (idx in ALLOWED_INDICES) and (idx not in FORBIDDEN_INDICES) and (uuid not in FORBIDDEN_UUIDS)
    mem_under_1gib_and_no_compute_or_env = (mem_used < 1024) and (len(numeric_apps) == 0) and (len(matching_env) == 0)

    cuda_probe_executed = False
    cuda_is_available = None
    cuda_probe_rc = None
    cuda_probe_stdout = None
    cuda_probe_stderr = None
    cuda_probe_skipped_reason = None

    if not allowed:
        cuda_probe_skipped_reason = "접근 금지(0·2번 제외 규칙)"
    elif not mem_under_1gib_and_no_compute_or_env:
        cuda_probe_skipped_reason = "접근 금지(HRM_repro 실제 점유 중)"
    else:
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

    eligible = bool(allowed and mem_under_1gib_and_no_compute_or_env and (cuda_is_available is True))
    if eligible:
        eligible_uuids.append(uuid)
        eligible_indices.append(idx)

    gpus.append({
        "index": idx,
        "uuid": uuid,
        "pci_bus_id": bus,
        "mig_mode_current": mig_cur,
        "mig_mode_pending": mig_pend,
        "persistence_mode": pmode,
        "pstate": pstate,
        "reset_required": int(reset_required),
        "err_in_smi_table": int(err_in_block),
        "mig_reset_status": mig_reset_status,
        "smi_table_lines": smi_blocks.get(idx, []),
        "mem_used_mib": mem_used,
        "mem_total_mib": mem_total,
        "raw_compute_apps_rows": raw_rows,
        "numeric_compute_pids_count": len(numeric_apps),
        "compute_pids_detail": compute_pids,
        "smi_table_processes_count": len(table_p),
        "smi_table_processes": table_p,
        "na_rows_count": len(na_rows),
        "matching_environ_count": len(matching_env),
        "matching_environ_unique_pids": len({r["pid"] for r in matching_env}),
        "process_info_status": process_info_status,
        "gpu_claims_match_count": len(gpu_claim_matches),
        "gpu_claims_status": claim_items_str,
        "gpu_claims_matches": gpu_claim_matches,
        "allowed_by_policy": int(allowed),
        "mem_under_1gib_and_no_compute_or_env": int(mem_under_1gib_and_no_compute_or_env),
        "cuda_probe_executed": int(cuda_probe_executed),
        "cuda_probe_skipped_reason": cuda_probe_skipped_reason,
        "cuda_probe_rc": cuda_probe_rc,
        "cuda_probe_stdout": cuda_probe_stdout,
        "cuda_probe_stderr": cuda_probe_stderr,
        "cuda_is_available": int(cuda_is_available) if cuda_is_available is not None else None,
        "eligible_for_autostart": int(eligible),
    })

launched = False
selected_uuids = []
selected_indices = []
launch_log_path = None
stale_claims_resolved = []

if len(eligible_uuids) >= 1:
    selected_uuids = list(eligible_uuids)
    selected_indices = list(eligible_indices)
    for g_obj in gpus:
        if g_obj["index"] in selected_indices and g_obj["gpu_claims_matches"]:
            unrel = [m for m in g_obj["gpu_claims_matches"] if not m["released"]]
            if unrel:
                rel_ts = time.strftime("%Y-%m-%dT%H:%M:%S+09:00")
                note_block = (
                    f"\n## [CTS_EXE54R_IDLE_RESOLVE] GPU {g_obj['index']} ({g_obj['uuid']}) 8174d4b/4959606 정리\n"
                    f"- resolved_at: {rel_ts}\n"
                    f"- prior_section: {unrel[-1]['header']}\n"
                    f"- verified_state: mem_used_mib={g_obj['mem_used_mib']}, numeric_compute_pids=0, cuda_is_available=1\n"
                    f"- released_at: {rel_ts}\n"
                )
                with CLAIMS_PATH.open("a", encoding="utf-8") as cf:
                    cf.write(note_block)
                stale_claims_resolved.append(g_obj["index"])

    csv_u = ",".join(selected_uuids)
    launch_log_path = "/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_v8_r4_autostart.log"
    subprocess.Popen(
        ["nohup", "bash", str(v8r4_p), "fresh", csv_u],
        stdout=open(launch_log_path, "ab"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    time.sleep(3)
    launched = True

claims_sha_after = sha256_file(CLAIMS_PATH) if CLAIMS_PATH.exists() else None
claims_text_after = CLAIMS_PATH.read_text(encoding="utf-8", errors="replace") if CLAIMS_PATH.exists() else ""

out = {
    "poll_ts": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    "directive_commit": "495960679029745f92009dc37867b1a33ec91ba2",
    "stage_b_v8_r4_prepared_on_server": 1,
    "v8_r3_sha256": sha256_file(v8r3_p),
    "v8_r4_sha256": sha256_file(v8r4_p),
    "merge_v4_sha256": sha256_file(merge_v4_p),
    "merge_v4_r1_sha256": sha256_file(merge_v4r1_p),
    "sha256sums_v8_r4_sha256": sha256_file(sha_v8r4_p),
    "remote_v8_r4_nul_byte_count": v8r4_bytes.count(b"\x00"),
    "remote_v8_r4_kill_substring_count": v8r4_txt.lower().count("kill"),
    "gpu_claims_sha256_before": claims_sha_before,
    "gpu_claims_sha256_after": claims_sha_after,
    "gpu_claims_text_after": claims_text_after,
    "stale_claims_resolved_count": len(stale_claims_resolved),
    "stale_claims_resolved_indices": stale_claims_resolved,
    "gpu_count": len(gpus),
    "allowed_gpu_indices": [1, 3, 4, 5, 6, 7],
    "forbidden_gpu_indices": [0, 2],
    "max_gpu_cap_removed": 1,
    "max_allowed_shards": 6,
    "cuda_probed_gpu_count": cuda_probed_count,
    "eligible_gpu_count": len(eligible_uuids),
    "eligible_gpu_indices": eligible_indices,
    "eligible_gpu_uuids": eligible_uuids,
    "autostart_triggered": int(launched),
    "selected_gpu_indices": selected_indices,
    "selected_gpu_uuids": selected_uuids,
    "launch_log_path": launch_log_path,
    "nvidia_smi_table_raw": smi_table,
    "gpus": gpus,
}
print(json.dumps(out, ensure_ascii=False))
PYEOF
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    exec_started_at = time.strftime("%Y-%m-%dT%H:%M:%S+09:00")

    p_ssh = subprocess.run(
        [
            sys.executable,
            str(CTS_SSH),
            "ssh",
            "cts-server",
            REMOTE_CMD,
            "--purpose",
            "EXE54R 8-GPU inspection with GPU1/3 CUDA probe and all-idle-GPU v8_r4 autostart (CC 4959606)",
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
    poll_data["local_exec_started_at"] = exec_started_at
    poll_data["local_exec_completed_at"] = exec_completed_at
    poll_data["local_elapsed_seconds"] = round(time.time() - t0, 2)
    poll_data["ssh_returncode"] = p_ssh.returncode

    ts_tag = poll_data["poll_ts"].replace(":", "").replace("-", "").replace("+", "_")
    out_json_p = OUT_DIR / f"server_8gpu_full_inspection_{ts_tag}_r1.json"
    latest_json_p = OUT_DIR / "server_8gpu_full_inspection_r1.json"
    write_lf(out_json_p, json.dumps(poll_data, indent=2, ensure_ascii=False) + "\n")
    write_lf(latest_json_p, json.dumps(poll_data, indent=2, ensure_ascii=False) + "\n")

    # Also save a copy into STATUS-10 as the 23:53 30-min poll
    status10_dir = OUT_DIR.parent / "20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200"
    if status10_dir.exists():
        write_lf(status10_dir / f"server_gpu_poll_{ts_tag}.json", json.dumps(poll_data, indent=2, ensure_ascii=False) + "\n")

    summary = {
        "poll_ts": poll_data["poll_ts"],
        "saved_to": out_json_p.name,
        "v8_r4_sha256": poll_data["v8_r4_sha256"],
        "cuda_probed_gpu_count": poll_data["cuda_probed_gpu_count"],
        "eligible_gpu_count": poll_data["eligible_gpu_count"],
        "eligible_gpu_indices": poll_data["eligible_gpu_indices"],
        "autostart_triggered": poll_data["autostart_triggered"],
        "selected_gpu_indices": poll_data["selected_gpu_indices"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
