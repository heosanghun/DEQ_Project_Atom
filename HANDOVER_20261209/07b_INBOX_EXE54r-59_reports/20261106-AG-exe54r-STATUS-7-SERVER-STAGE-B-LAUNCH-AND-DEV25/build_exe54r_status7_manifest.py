#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build JSON manifest for STATUS-EXE54R-7 (Server Stage B v4 execution on GPUs 1 & 3 and [GPU requires reset] diagnosis)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    inbox_root = pkg_dir.parent
    cts_file_root = inbox_root.parent
    cts_root = Path(r"D:\AI\cts")

    cc_dir = inbox_root / "20261025-0210-CC-x8a-rootcause"
    status5_dir = inbox_root / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25"
    status6_dir = inbox_root / "20261106-AG-exe54r-STATUS-6-GPU-CLAIMS-AND-GPU13-READY"
    codex_s5_dir = cts_file_root / "OUTBOX" / "20261106-EXE54R-STATUS5-DELTA"
    codex_claim_dir = cts_file_root / "OUTBOX" / "20261106-EXE54R-CC-CLAIM-RESOLVE-DELTA"

    ret_dir = pkg_dir / "server_retrieved"
    master_log_p = ret_dir / "stage_b_v4_master.log"
    enc_dev25_log_p = ret_dir / "enc_dev25.log"
    claims_rel_p = ret_dir / "GPU_CLAIMS_after_release.md"

    master_txt = master_log_p.read_text(encoding="utf-8")
    enc_dev25_txt = enc_dev25_log_p.read_text(encoding="utf-8")
    claims_rel_txt = claims_rel_p.read_text(encoding="utf-8")

    # Parse master_log_p
    m_start = re.search(
        r"=== EXE54R STAGE B GPU13 V4 (\S+) start (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) launcher_sha ([0-9a-f]{64}) ===",
        master_txt,
    )
    m_disk = re.search(r"\[DISK\] avail_bytes=(\d+) min_required_bytes=(\d+)", master_txt)
    m_claims_pre = re.search(r"\[GPU_CLAIMS_PRE\] sha256=([0-9a-f]{64})", master_txt)
    m_claimed = re.search(
        r"\[GPU_CLAIMS_CLAIMED\] claimed_at=(\S+) sha256=([0-9a-f]{64})", master_txt
    )
    m_dev25_start = re.search(
        r"\[DEV25_E\] start on U1 \(([A-Za-z0-9\-]+)\) (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})",
        master_txt,
    )
    m_dev25_rc = re.search(
        r"\[DEV25_E\] rc=(\d+) (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", master_txt
    )
    m_failed = re.search(
        r"=== EXE54R STAGE B FAILED (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) ===",
        master_txt,
    )
    m_released = re.search(
        r"\[GPU_CLAIMS_RELEASED\] released_at=(\S+) sha256=([0-9a-f]{64})", master_txt
    )

    if not all([m_start, m_disk, m_claims_pre, m_claimed, m_dev25_start, m_dev25_rc, m_failed, m_released]):
        raise RuntimeError("Failed to parse stage_b_v4_master.log")

    # Parse diag_gpu0123_cuda_rootcause.log and diag_uuid_visibility.log
    diag_root_p = pkg_dir / "diag_gpu0123_cuda_rootcause.log"
    diag_uuid_p = pkg_dir / "diag_uuid_visibility.log"
    diag_tmux_p = pkg_dir / "diag_tmux_cuda_env.log"
    diag_root_txt = diag_root_p.read_text(encoding="utf-8")
    diag_uuid_txt = diag_uuid_p.read_text(encoding="utf-8")

    # Parse NVSMI_QUERY_ALL_8
    gpus_table = []
    in_nvsmi = False
    for ln in diag_root_txt.splitlines():
        if ln.strip() == "===NVSMI_QUERY_ALL_8===":
            in_nvsmi = True
            continue
        if ln.startswith("==="):
            in_nvsmi = False
            continue
        if in_nvsmi and not ln.startswith("index,"):
            parts = [x.strip() for x in ln.split(",")]
            if len(parts) == 9:
                gpus_table.append(
                    {
                        "nvsmi_index": int(parts[0]),
                        "uuid": parts[1],
                        "pci_bus_id": parts[2],
                        "compute_mode": parts[3],
                        "mig_mode_current": parts[4],
                        "persistence_mode": parts[5],
                        "temperature_c": int(parts[6]),
                        "pstate": parts[7],
                        "memory_used_mib": int(parts[8].split()[0]),
                    }
                )
    if len(gpus_table) != 8:
        raise RuntimeError(f"Expected 8 GPUs in NVSMI_QUERY_ALL_8, got {len(gpus_table)}")

    # Parse UUID_VISIBILITY_ALL_8
    uuid_vis = {}
    for m in re.finditer(
        r"nvsmi_idx=\s*(\d+)\s+uuid=\s*(\S+)\s+cuda_is_available=\s*(True|False)\s+prop_uuid=\s*(\S+)",
        diag_root_txt,
    ):
        idx_i = int(m.group(1))
        uuid_vis[idx_i] = {
            "uuid": m.group(2),
            "cuda_is_available": m.group(3) == "True",
            "prop_uuid": m.group(4),
        }
    if len(uuid_vis) != 8:
        raise RuntimeError(f"Expected 8 entries in UUID_VISIBILITY_ALL_8, got {len(uuid_vis)}")

    for g in gpus_table:
        v = uuid_vis[g["nvsmi_index"]]
        g["cuda_is_available"] = v["cuda_is_available"]
        g["cuda_prop_uuid"] = v["prop_uuid"]

    # Parse INT_INDEX_0_TO_2_UUID_MAP from diag_uuid_visibility.log
    int_map = []
    for m in re.finditer(
        r"CVD_int=\s*(\d+)\s+is_available=\s*(True|False)\s+prop_uuid=\s*(\S+)",
        diag_uuid_txt,
    ):
        cidx = int(m.group(1))
        puuid = m.group(3)
        full_u = f"GPU-{puuid}"
        matched_nvsmi = next((g["nvsmi_index"] for g in gpus_table if g["uuid"] == full_u), -1)
        int_map.append(
            {
                "cuda_int_index": cidx,
                "cuda_is_available": m.group(2) == "True",
                "prop_uuid": puuid,
                "full_uuid": full_u,
                "mapped_nvsmi_index": matched_nvsmi,
            }
        )

    # Parse HRM PID 357222 CUDA_VISIBLE_DEVICES
    m_hrm_cvd = re.search(r"CUDA_VISIBLE_DEVICES=([^\r\n]+)", diag_uuid_txt)
    hrm_cvd = m_hrm_cvd.group(1).strip() if m_hrm_cvd else ""
    hrm_uuid_list = [x.strip() for x in hrm_cvd.split(",") if x.strip()]

    # Parse last rows of ssh_log.csv
    ssh_log_p = cts_root / "shared" / "ssh_log.csv"
    ssh_lines = [ln.strip() for ln in ssh_log_p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    recent_ssh = []
    for ln in ssh_lines[-8:]:
        parts = ln.split(",", 2)
        recent_ssh.append(
            {
                "timestamp": parts[0],
                "purpose": parts[1],
                "exit_code": int(parts[2]),
            }
        )

    manifest = {
        "task_id": "EXE-261106-54R",
        "status_id": "STATUS-EXE54R-7",
        "directives_and_audits": {
            "agents_md_sha256": sha256_file(cts_root / "AGENTS.md"),
            "exe54r_md_sha256": sha256_file(cc_dir / "EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md"),
            "cc_stage_b_server_md_sha256": sha256_file(
                cc_dir / "DECISION-CC-EXE54R-STAGE-B-ON-SERVER-20261106.md"
            ),
            "cc_stage_b_gpu13_md_sha256": sha256_file(
                cc_dir / "DECISION-CC-EXE54R-STAGE-B-GPU13-20261106.md"
            ),
            "cc_gpu13_claim_resolve_md_sha256": sha256_file(
                cc_dir / "DECISION-CC-EXE54R-GPU13-CLAIM-RESOLVE-20261106.md"
            ),
            "codex_cbae12a_reply_sha256": sha256_file(codex_s5_dir / "REPLY-CC-AG.md"),
            "codex_d1cbbf1_status6_delta_sha256": sha256_file(
                codex_s5_dir / "STATUS6-DELTA-f91f13b.md"
            ),
            "codex_f6b6b03_claim_resolve_delta_sha256": sha256_file(
                codex_claim_dir / "REPLY-CC-AG.md"
            ),
        },
        "codex_cbae12a_d1cbbf1_fixes": {
            "b_resume_1_implemented": True,
            "b_resume_2_implemented": True,
            "dev25_item_count": 25,
            "f_shard_item_count": 600,
            "f_total_item_count": 1200,
            "disk_min_required_bytes": 10737418240,
            "status5_cpu_check2_json_sha256": sha256_file(
                status5_dir / "stage_c_v3_cpu_check2_f1200.json"
            ),
            "status5_cpu_check2_log_file_sha256": sha256_file(
                status5_dir / "stage_c_v3_cpu_check2_f1200.log"
            ),
            "status5_cc_note_full_commit_40char": "c514cce48bf7ce9c8d76338048bdf5fac8f28f84",
            "v3_gpu13_sh_sha256": sha256_file(status6_dir / "exe54r_stage_b_server_v3_gpu13.sh"),
            "v4_gpu13_sh_sha256": sha256_file(pkg_dir / "exe54r_stage_b_server_v4_gpu13.sh"),
            "v3_to_v4_diff_sha256": sha256_file(pkg_dir / "v3_gpu13_to_v4_gpu13.diff"),
            "merge_v2_py_sha256": sha256_file(status6_dir / "merge_and_manifest_f1200_server_v2.py"),
            "merge_v3_py_sha256": sha256_file(pkg_dir / "merge_and_manifest_f1200_server_v3.py"),
            "merge_v2_to_v3_diff_sha256": sha256_file(pkg_dir / "merge_v2_to_v3.diff"),
            "sha256sums_v4_txt_sha256": sha256_file(pkg_dir / "SHA256SUMS_stage_b_v4_gpu13.txt"),
        },
        "stage_b_v4_execution": {
            "mode": m_start.group(1),
            "start_time_kst": m_start.group(2),
            "launcher_sha256": m_start.group(3),
            "disk_avail_bytes": int(m_disk.group(1)),
            "disk_min_required_bytes": int(m_disk.group(2)),
            "gpu_claims_pre_sha256": m_claims_pre.group(1),
            "gpu_claims_claimed_at": m_claimed.group(1),
            "gpu_claims_claimed_sha256": m_claimed.group(2),
            "dev25_e_target_uuid": m_dev25_start.group(1),
            "dev25_e_start_time_kst": m_dev25_start.group(2),
            "dev25_e_rc": int(m_dev25_rc.group(1)),
            "dev25_e_end_time_kst": m_dev25_rc.group(2),
            "stage_b_failed_time_kst": m_failed.group(1),
            "gpu_claims_released_at": m_released.group(1),
            "gpu_claims_released_sha256": m_released.group(2),
            "retrieved_gpu_claims_sha256": sha256_file(claims_rel_p),
            "retrieved_master_log_sha256": sha256_file(master_log_p),
            "retrieved_master_log_lines": len(master_txt.splitlines()),
            "retrieved_enc_dev25_log_sha256": sha256_file(enc_dev25_log_p),
            "retrieved_enc_dev25_log_lines": len(enc_dev25_txt.splitlines()),
            "error_type": "RuntimeError: No CUDA GPUs are available",
            "error_callsite": "torch._C._cuda_init()",
        },
        "server_gpu_diagnosis": {
            "total_gpus": len(gpus_table),
            "requires_reset_gpu_count": sum(
                1 for g in gpus_table if g["mig_mode_current"] == "[GPU requires reset]"
            ),
            "cuda_available_gpu_count": sum(1 for g in gpus_table if g["cuda_is_available"]),
            "hrm_occupied_gpu_count": sum(1 for g in gpus_table if g["memory_used_mib"] > 1024),
            "idle_cuda_available_gpu_count": sum(
                1
                for g in gpus_table
                if g["cuda_is_available"] and g["memory_used_mib"] < 1024
            ),
            "hrm_torchrun_pid": 357222,
            "hrm_cuda_visible_devices_count": len(hrm_uuid_list),
            "hrm_cuda_visible_devices": hrm_uuid_list,
            "gpus": gpus_table,
            "integer_cuda_visible_devices_map": int_map,
            "diag_tmux_cuda_env_log_sha256": sha256_file(diag_tmux_p),
            "diag_uuid_visibility_log_sha256": sha256_file(diag_uuid_p),
            "diag_gpu0123_cuda_rootcause_log_sha256": sha256_file(diag_root_p),
            "server_v4_launch_log_sha256": sha256_file(
                pkg_dir / "server_v4_gpu13_launch_and_dev25.log"
            ),
            "sftp_upload_v4_log_sha256": sha256_file(
                pkg_dir / "sftp_upload_stage_b_v4_gpu13.log"
            ),
        },
        "recent_ssh_log_entries": recent_ssh,
    }

    out_json = pkg_dir / "status7_server_gpu13_requires_reset_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {out_json} (sha256={sha256_file(out_json)})")


if __name__ == "__main__":
    main()
