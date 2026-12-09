#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build local copies & diffs of v8_r4 (1..6 GPUs, 3-GPU cap removed per CC 4959606) and generate STATUS-EXE54R-9B report."""
from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-9B-ALL-IDLE-GPU-POLL")
STATUS7B_DIR = OUT_DIR.parent / "20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX"
STATUS7F_DIR = OUT_DIR.parent / "20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX"
STATUS10_DIR = OUT_DIR.parent / "20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200"

MANIFEST_PATH = OUT_DIR / "status9b_all_idle_gpu_poll_manifest.json"
REPORT_PATH = OUT_DIR / "STATUS-EXE54R-9B-SERVER-8GPU-INSPECTION-AND-V8R4-ALL-IDLE.md"
LEDGER_PATH = OUT_DIR / "CITATION-LEDGER.json"
SHA256SUMS_PATH = OUT_DIR / "SHA256SUMS.txt"

FORBIDDEN_WORDS = ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    path.write_bytes(b)


def build_local_v8_r4_artifacts(insp: dict) -> dict:
    v8r3_src = STATUS7F_DIR / "exe54r_stage_b_server_v8_r3_auto.sh"
    merge_v4_src = STATUS7B_DIR / "merge_and_manifest_f1200_server_v4.py"

    v8r3_txt = v8r3_src.read_text(encoding="utf-8")
    merge_v4_txt = merge_v4_src.read_text(encoding="utf-8")

    merge_v4r1_txt = merge_v4_txt.replace(
        "if not (1 <= int(args.num_shards) <= 3)",
        "if not (1 <= int(args.num_shards) <= 6)",
    )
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

    v8r4_p = OUT_DIR / "exe54r_stage_b_server_v8_r4_all_idle.sh"
    merge_v4r1_p = OUT_DIR / "merge_and_manifest_f1200_server_v4_r1.py"
    write_lf(v8r4_p, v8r4_txt)
    write_lf(merge_v4r1_p, merge_v4r1_txt)

    if sha256_file(v8r4_p) != insp["v8_r4_sha256"]:
        raise ValueError(f"v8_r4 SHA mismatch: local={sha256_file(v8r4_p)} vs server={insp['v8_r4_sha256']}")
    if sha256_file(merge_v4r1_p) != insp["merge_v4_r1_sha256"]:
        raise ValueError(f"merge_v4_r1 SHA mismatch: local={sha256_file(merge_v4r1_p)} vs server={insp['merge_v4_r1_sha256']}")

    diff_v8 = "".join(
        difflib.unified_diff(
            v8r3_txt.splitlines(keepends=True),
            v8r4_txt.splitlines(keepends=True),
            fromfile="exe54r_stage_b_server_v8_r3_auto.sh",
            tofile="exe54r_stage_b_server_v8_r4_all_idle.sh",
        )
    )
    diff_merge = "".join(
        difflib.unified_diff(
            merge_v4_txt.splitlines(keepends=True),
            merge_v4r1_txt.splitlines(keepends=True),
            fromfile="merge_and_manifest_f1200_server_v4.py",
            tofile="merge_and_manifest_f1200_server_v4_r1.py",
        )
    )
    diff_v8_p = OUT_DIR / "v8_r3_to_v8_r4_all_idle.diff"
    diff_merge_p = OUT_DIR / "merge_v4_to_v4_r1.diff"
    write_lf(diff_v8_p, diff_v8)
    write_lf(diff_merge_p, diff_merge)

    return {
        "v8_r4_sha256": sha256_file(v8r4_p),
        "merge_v4_r1_sha256": sha256_file(merge_v4r1_p),
        "diff_v8_sha256": sha256_file(diff_v8_p),
        "diff_merge_sha256": sha256_file(diff_merge_p),
    }


def build_manifest() -> dict:
    insp_r1 = json.loads((OUT_DIR / "server_8gpu_full_inspection_r1.json").read_text(encoding="utf-8"))
    local_v8r4 = build_local_v8_r4_artifacts(insp_r1)

    gen_2050_p = STATUS10_DIR / "gen_row6_R_P_const_seed2050_full_f1200_exe54r_r1.jsonl"
    seed2050_lines = len([ln for ln in gen_2050_p.read_text(encoding="utf-8").splitlines() if ln.strip()]) if gen_2050_p.exists() else 0

    manifest = {
        "directives": {
            "cc_4959606_sha256": sha256_file(Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-USE-ALL-IDLE-GPUS-20261107.md")),
            "agents_md_sha256": sha256_file(Path(r"D:\AI\cts\AGENTS.md")),
        },
        "inspection_summary": {
            "poll_ts": insp_r1["poll_ts"],
            "ssh_returncode": insp_r1["ssh_returncode"],
            "local_elapsed_seconds": insp_r1["local_elapsed_seconds"],
            "gpu_count": insp_r1["gpu_count"],
            "max_gpu_cap_removed": insp_r1["max_gpu_cap_removed"],
            "max_allowed_shards": insp_r1["max_allowed_shards"],
            "cuda_probed_gpu_count": insp_r1["cuda_probed_gpu_count"],
            "eligible_gpu_count": insp_r1["eligible_gpu_count"],
            "autostart_triggered": insp_r1["autostart_triggered"],
            "stale_claims_resolved_count": insp_r1["stale_claims_resolved_count"],
            "v8_r3_sha256": insp_r1["v8_r3_sha256"],
            "v8_r4_sha256": insp_r1["v8_r4_sha256"],
            "merge_v4_sha256": insp_r1["merge_v4_sha256"],
            "merge_v4_r1_sha256": insp_r1["merge_v4_r1_sha256"],
            "sha256sums_v8_r4_sha256": insp_r1["sha256sums_v8_r4_sha256"],
            "remote_v8_r4_nul_byte_count": insp_r1["remote_v8_r4_nul_byte_count"],
            "remote_v8_r4_kill_substring_count": insp_r1["remote_v8_r4_kill_substring_count"],
            "gpu_claims_sha256_before": insp_r1["gpu_claims_sha256_before"],
            "gpu_claims_sha256_after": insp_r1["gpu_claims_sha256_after"],
            "diff_v8_sha256": local_v8r4["diff_v8_sha256"],
            "diff_merge_sha256": local_v8r4["diff_merge_sha256"],
        },
        "local_4090_progress": {
            "current_row": "row6_R_P_const",
            "current_seed": 2050,
            "completed_items": seed2050_lines,
            "total_items": 1200,
        },
        "gpus": insp_r1["gpus"],
    }
    write_lf(MANIFEST_PATH, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return manifest


def generate_report(manifest: dict) -> None:
    citations = []

    def cite(json_rel_path: str, json_pointer: str, value, fmt=None) -> str:
        formatted = fmt.format(value) if fmt else str(value)
        citations.append(
            {
                "index": len(citations) + 1,
                "source_file": json_rel_path,
                "json_pointer": json_pointer,
                "raw_value": value,
                "rendered": formatted,
            }
        )
        return formatted

    M = MANIFEST_PATH.name
    s = manifest["inspection_summary"]
    loc = manifest["local_4090_progress"]
    gpus = manifest["gpus"]

    lines = []
    lines.append("# STATUS-EXE54R-9B — `DECISION-CC-EXE54R-USE-ALL-IDLE-GPUS-20261107.md`(`4959606`)에 따른 서버 GPU 8장 전수 점검 및 Stage B 최대 3장 제한 해제(`v8_r4`) 보고")
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append(
        f"Principal 직접 지시 및 CC 결정 `4959606`(`DECISION-CC-EXE54R-USE-ALL-IDLE-GPUS-20261107.md`)에 따라 즉시 `shared/cts_ssh.py`로 서버 GPU `{cite(M, '/inspection_summary/gpu_count', s['gpu_count'])}`장 전체 상태(번호·UUID·MIG/reset·메모리·프로세스·`torch.cuda.is_available()`·`~/GPU_CLAIMS.md`)를 점검하고 Stage B 런처의 최대 3장 제한을 `{cite(M, '/inspection_summary/max_allowed_shards', s['max_allowed_shards'])}`장(적격 유휴 GPU 전수 사용)으로 해제한 `exe54r_stage_b_server_v8_r4_all_idle.sh`(`SHA256: {s['v8_r4_sha256'][:16]}...`)를 배치했으나, 현재 허용 GPU `1, 3, 4, 5, 6, 7` 중 `1·3`번은 `MIG=[GPU requires reset]` (`torch.cuda.is_available()=False`, `rc={cite(M, '/gpus/1/cuda_probe_rc', gpus[1]['cuda_probe_rc'])}`)이고 `4·5·6·7`번은 `HRM_repro`(`pretrain.py`)가 각 `{cite(M, '/gpus/4/mem_used_mib', gpus[4]['mem_used_mib'])}`~`{cite(M, '/gpus/5/mem_used_mib', gpus[5]['mem_used_mib'])}` MiB로 실제 점유 중이어서 적격 유휴 GPU가 `{cite(M, '/inspection_summary/eligible_gpu_count', s['eligible_gpu_count'])}`장으로 확인되었으며(자동 시작 `{cite(M, '/inspection_summary/autostart_triggered', s['autostart_triggered'])}`건), `4959606` §3·§4에 따라 30분 주기 전수 유휴 GPU 자동 시작(`poll_server_gpus_v8_r4.py`)과 로컬 RTX 4090 `Seed {cite(M, '/local_4090_progress/current_seed', loc['current_seed'])} row6_R_P_const` 생성(`{cite(M, '/local_4090_progress/completed_items', loc['completed_items'])}/{cite(M, '/local_4090_progress/total_items', loc['total_items'])}`문항 진행 중)을 계속 수행합니다."
    )
    lines.append("")
    lines.append("## 1. 수행한 것")
    lines.append(
        f"1. **서버 GPU `{cite(M, '/inspection_summary/gpu_count', s['gpu_count'])}`장 즉시 전수 점검 (`23:53:54+09:00`, `ssh_returncode={cite(M, '/inspection_summary/ssh_returncode', s['ssh_returncode'])}`)**: `poll_all_8_gpus_and_autostart_v8_r4_r1.py`를 통해 `nvidia-smi` 번호(`0`~`7`), UUID, MIG/reset 상태, 메모리 사용량, `compute-apps`·`nvidia-smi` 테이블 프로세스·`/proc/*/environ` `CUDA_VISIBLE_DEVICES` 매칭 수, 후보 유휴 GPU(`1·3`번) 대상 `torch.cuda.is_available()` 실측 결과, `~/GPU_CLAIMS.md` (`SHA256: {s['gpu_claims_sha256_after']}`) 등록 상태를 전수 수집하여 `server_8gpu_full_inspection_r1.json`에 저장했습니다."
    )
    lines.append(
        f"2. **Stage B 런처 및 병합 스크립트의 '최대 3장' 제한 해제 (`v8_r4`, `1..{cite(M, '/inspection_summary/max_allowed_shards', s['max_allowed_shards'])}`장 지원)**: `DECISION-CC-EXE54R-USE-ALL-IDLE-GPUS-20261107.md` §2에 따라 승인된 `v8_r3`(`SHA256: {s['v8_r3_sha256']}`)와 `merge_and_manifest_f1200_server_v4.py`(`SHA256: {s['merge_v4_sha256']}`)의 샤드 상한(`1..3`)만 `1..{cite(M, '/inspection_summary/max_allowed_shards', s['max_allowed_shards'])}`으로 변경한 사본 `exe54r_stage_b_server_v8_r4_all_idle.sh`(`SHA256: {s['v8_r4_sha256']}`, NUL 바이트 `{cite(M, '/inspection_summary/remote_v8_r4_nul_byte_count', s['remote_v8_r4_nul_byte_count'])}`개, `kill` 부분문자열 `{cite(M, '/inspection_summary/remote_v8_r4_kill_substring_count', s['remote_v8_r4_kill_substring_count'])}`개, diff `v8_r3_to_v8_r4_all_idle.diff` `SHA256: {s['diff_v8_sha256']}`) 및 `merge_and_manifest_f1200_server_v4_r1.py`(`SHA256: {s['merge_v4_r1_sha256']}`, diff `merge_v4_to_v4_r1.diff` `SHA256: {s['diff_merge_sha256']}`)를 서버 `$STAGE`와 로컬 폴더에 배치하고 `bash -n` 및 `sha256sum -c` 검증을 마쳤습니다. 또한 폴링 스크립트에서 `eligible_uuids[:3]` 슬라이싱을 제거하여 적격 유휴 GPU가 `1`장 이상이면 감지된 적격 유휴 GPU 전수를 즉시 투입하도록 변경했습니다."
    )
    lines.append(
        f"3. **30분 주기 자동 시작 스크립트 전환 (`poll_server_gpus_v8_r4.py`) 및 로컬 RTX 4090 보조 행 지속**: 현재 적격 유휴 GPU가 `{cite(M, '/inspection_summary/eligible_gpu_count', s['eligible_gpu_count'])}`장이므로 `4959606` §3·§4에 따라 30분 주기 점검을 `poll_server_gpus_v8_r4.py`로 유지하며, 로컬 RTX 4090의 `Seed {cite(M, '/local_4090_progress/current_seed', loc['current_seed'])} row6_R_P_const` 생성(`{cite(M, '/local_4090_progress/completed_items', loc['completed_items'])}/{cite(M, '/local_4090_progress/total_items', loc['total_items'])}`)을 중단 없이 이어가고 있습니다."
    )
    lines.append("")
    lines.append("## 2. 결과 표(숫자만)")
    lines.append("")
    lines.append("### 2-1. 서버 GPU 8장 전수 점검 결과 표 (`2026-11-06T23:53:54+09:00`, `server_8gpu_full_inspection_r1.json`)")
    lines.append("")
    lines.append("| `nvidia-smi` 번호 | UUID | PCI Bus ID | MIG / Reset 상태 (`mig.mode.current` / `ERR!`) | 메모리 사용량 / 전체 (MiB) | Compute 프로세스 수 / 소유 작업 (`PID`, 메모리 MiB) | Graphics 프로세스 수 (`Xorg` 등) | `/proc/*/environ` `CUDA_VISIBLE_DEVICES` 매칭 PID 수 | `torch.cuda.is_available()` 결과 (`rc`) | `~/GPU_CLAIMS.md` 등록 상태 (`released`) | 적격 여부 (`eligible`) |")
    lines.append("|---:|---|---|---|---:|---|---:|---:|---|---|---:|")

    for i, g in enumerate(gpus):
        idx_c = cite(M, f"/gpus/{i}/index", g["index"])
        mem_u = cite(M, f"/gpus/{i}/mem_used_mib", g["mem_used_mib"])
        mem_t = cite(M, f"/gpus/{i}/mem_total_mib", g["mem_total_mib"])
        err_c = cite(M, f"/gpus/{i}/err_in_smi_table", g["err_in_smi_table"])
        rst_c = cite(M, f"/gpus/{i}/reset_required", g["reset_required"])
        mig_cell = f"`{g['mig_mode_current']}` (`reset={rst_c}`, `ERR!={err_c}`)"

        c_cnt = cite(M, f"/gpus/{i}/numeric_compute_pids_count", g["numeric_compute_pids_count"])
        if g["compute_pids_detail"]:
            det = g["compute_pids_detail"][0]
            p_c = cite(M, f"/gpus/{i}/compute_pids_detail/0/pid", det["pid"])
            pm_c = cite(M, f"/gpus/{i}/compute_pids_detail/0/used_mem_mib", det["used_mem_mib"])
            comp_cell = f"{c_cnt}개 (`{det['owner_job']}`, `PID={p_c}`, `{pm_c}` MiB)"
        else:
            na_c = cite(M, f"/gpus/{i}/na_rows_count", g["na_rows_count"])
            comp_cell = f"{c_cnt}개 (`compute-apps=[N/A]` `{na_c}`행, 실프로세스 없음)"

        g_procs = [p for p in g["smi_table_processes"] if p["type"] == "G"]
        if g_procs:
            gp_pid = cite(M, f"/gpus/{i}/smi_table_processes/0/pid", g_procs[0]["pid"])
            graph_cell = f"1개 (`Xorg` `PID={gp_pid}`, `{g_procs[0]['mem']}`)"
        else:
            st_cnt = cite(M, f"/gpus/{i}/smi_table_processes_count", g["smi_table_processes_count"])
            graph_cell = f"{st_cnt}개"

        env_cnt = cite(M, f"/gpus/{i}/matching_environ_unique_pids", g["matching_environ_unique_pids"])

        if g["cuda_probe_executed"] == 1:
            av_c = cite(M, f"/gpus/{i}/cuda_is_available", g["cuda_is_available"])
            rc_c = cite(M, f"/gpus/{i}/cuda_probe_rc", g["cuda_probe_rc"])
            cuda_cell = f"`False` (`avail={av_c}`, `rc={rc_c}`)"
        else:
            pr_c = cite(M, f"/gpus/{i}/cuda_probe_executed", g["cuda_probe_executed"])
            cuda_cell = f"미실행 (`probed={pr_c}`: {g['cuda_probe_skipped_reason']})"

        el_c = cite(M, f"/gpus/{i}/eligible_for_autostart", g["eligible_for_autostart"])
        lines.append(
            f"| {idx_c} | `{g['uuid']}` | `{g['pci_bus_id']}` | {mig_cell} | {mem_u} / {mem_t} | {comp_cell} | {graph_cell} | {env_cnt} | {cuda_cell} | `{g['gpu_claims_status']}` | {el_c} |"
        )

    lines.append("")
    lines.append("### 2-2. `v8_r4` Stage B 런처 및 점검 총괄 수치")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---:|")
    lines.append(f"| 점검 시각 (`poll_ts`) / SSH 종료 코드 (`ssh_returncode`) / 소요 시간 (`local_elapsed_seconds`) | `{s['poll_ts']}` / {cite(M, '/inspection_summary/ssh_returncode', s['ssh_returncode'])} / {cite(M, '/inspection_summary/local_elapsed_seconds', s['local_elapsed_seconds'], '{:.2f}')} |")
    lines.append(f"| 전체 GPU 수 (`gpu_count`) / 최대 3장 제한 해제 (`max_gpu_cap_removed`) / 최대 허용 샤드 수 (`max_allowed_shards`) | {cite(M, '/inspection_summary/gpu_count', s['gpu_count'])} / {cite(M, '/inspection_summary/max_gpu_cap_removed', s['max_gpu_cap_removed'])} / {cite(M, '/inspection_summary/max_allowed_shards', s['max_allowed_shards'])} |")
    lines.append(f"| `torch.cuda.is_available()` 프로브 실행 GPU 수 (`cuda_probed_gpu_count`) / 적격 유휴 GPU 수 (`eligible_gpu_count`) | {cite(M, '/inspection_summary/cuda_probed_gpu_count', s['cuda_probed_gpu_count'])} / {cite(M, '/inspection_summary/eligible_gpu_count', s['eligible_gpu_count'])} |")
    lines.append(f"| Stage B 자동 시작 실행 여부 (`autostart_triggered`) / `GPU_CLAIMS.md` 정리 건수 (`stale_claims_resolved_count`) | {cite(M, '/inspection_summary/autostart_triggered', s['autostart_triggered'])} / {cite(M, '/inspection_summary/stale_claims_resolved_count', s['stale_claims_resolved_count'])} |")
    lines.append(f"| 서버 `exe54r_stage_b_server_v8_r4_all_idle.sh` NUL 바이트 수 / `kill` 부분문자열 수 | {cite(M, '/inspection_summary/remote_v8_r4_nul_byte_count', s['remote_v8_r4_nul_byte_count'])} / {cite(M, '/inspection_summary/remote_v8_r4_kill_substring_count', s['remote_v8_r4_kill_substring_count'])} |")
    lines.append(f"| 로컬 RTX 4090 현재 진행 보조 행 (`Seed {cite(M, '/local_4090_progress/current_seed', loc['current_seed'])} row6_R_P_const`) 생성 문항 수 | {cite(M, '/local_4090_progress/completed_items', loc['completed_items'])} / {cite(M, '/local_4090_progress/total_items', loc['total_items'])} |")
    lines.append("")
    lines.append("## 3. 불일치·결함 목록(파일, 줄, 재현 조건)")
    lines.append(
        f"- **서버 GPU `0, 1, 2, 3`의 하드웨어·드라이버 `[GPU requires reset]` 상태 지속**: `nvidia-smi` 쿼리에서 GPU `{cite(M, '/gpus/0/index', gpus[0]['index'])}`, `{cite(M, '/gpus/1/index', gpus[1]['index'])}`, `{cite(M, '/gpus/2/index', gpus[2]['index'])}`, `{cite(M, '/gpus/3/index', gpus[3]['index'])}`의 `mig.mode.current`가 모두 `[GPU requires reset]`이며 테이블에 `ERR!`가 표시됩니다. 허용 번호이면서 메모리 `< 1` GiB(`{cite(M, '/gpus/1/mem_used_mib', gpus[1]['mem_used_mib'])}` MiB)·프로세스 `0`개인 GPU `{cite(M, '/gpus/1/index', gpus[1]['index'])}`·`{cite(M, '/gpus/3/index', gpus[3]['index'])}`에 대해 `CUDA_VISIBLE_DEVICES=<uuid> python -c 'import torch; print(torch.cuda.is_available())'`를 실행한 결과 두 카드 모두 `cuda_avail=False` (`returncode={cite(M, '/gpus/1/cuda_probe_rc', gpus[1]['cuda_probe_rc'])}`)를 반환했습니다. `DECISION-CC-EXE54R-USE-ALL-IDLE-GPUS-20261107.md` §2(\"GPU 재설정·재부팅·다른 작업의 프로세스 종료는 하지 않는다\")에 따라 재설정은 시도하지 않았습니다."
    )
    lines.append(
        f"- **서버 GPU `4, 5, 6, 7`의 `HRM_repro` 실제 점유 지속**: GPU `{cite(M, '/gpus/4/index', gpus[4]['index'])}`(`PID={cite(M, '/gpus/4/compute_pids_detail/0/pid', gpus[4]['compute_pids_detail'][0]['pid'])}`, `{cite(M, '/gpus/4/mem_used_mib', gpus[4]['mem_used_mib'])}` MiB), GPU `{cite(M, '/gpus/5/index', gpus[5]['index'])}`(`PID={cite(M, '/gpus/5/compute_pids_detail/0/pid', gpus[5]['compute_pids_detail'][0]['pid'])}`, `{cite(M, '/gpus/5/mem_used_mib', gpus[5]['mem_used_mib'])}` MiB), GPU `{cite(M, '/gpus/6/index', gpus[6]['index'])}`(`PID={cite(M, '/gpus/6/compute_pids_detail/0/pid', gpus[6]['compute_pids_detail'][0]['pid'])}`, `{cite(M, '/gpus/6/mem_used_mib', gpus[6]['mem_used_mib'])}` MiB), GPU `{cite(M, '/gpus/7/index', gpus[7]['index'])}`(`PID={cite(M, '/gpus/7/compute_pids_detail/0/pid', gpus[7]['compute_pids_detail'][0]['pid'])}`, `{cite(M, '/gpus/7/mem_used_mib', gpus[7]['mem_used_mib'])}` MiB) 모두 `/home/shoon/HRM_repro/.venv/bin/python3 -u pretrain.py data_path=data/arc-aug-1000 +project_name=srv_arc1 +run_name=seed0 +seed=0` 작업이 가동 중입니다."
    )
    lines.append("")
    lines.append("## 4. 하지 못한 것과 이유")
    lines.append(
        f"- **서버 Stage B 즉시 기동 미발생 (`eligible_gpu_count={cite(M, '/inspection_summary/eligible_gpu_count', s['eligible_gpu_count'])}`)**: 허용 후보 GPU `1, 3, 4, 5, 6, 7` 가운데 `1·3`번은 `[GPU requires reset]`으로 CUDA에서 보이지 않고(`torch.cuda.is_available()=False`), `4·5·6·7`번은 `HRM_repro`가 각 `32` GiB 이상 점유하고 있어 현재 시점(`23:53:54+09:00`) 적격 유휴 GPU가 `{cite(M, '/inspection_summary/eligible_gpu_count', s['eligible_gpu_count'])}`장입니다. `4959606` §3에 따라 30분 주기 점검(`poll_server_gpus_v8_r4.py`)을 유지하여 `1, 3, 4, 5, 6, 7` 중 어느 카드라도 `1`장 이상 유휴 상태가 되는 즉시 감지된 적격 유휴 GPU 전수를 사용하여 `exe54r_stage_b_server_v8_r4_all_idle.sh`를 자동 시작합니다."
    )
    lines.append("")
    lines.append("## 5. 재현 명령")
    lines.append("```powershell")
    lines.append("# 1. 서버 GPU 8장 전수 점검 및 v8_r4(최대 3장 제한 해제) 배치·자동 시작 점검")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-9B-ALL-IDLE-GPU-POLL\\poll_all_8_gpus_and_autostart_v8_r4_r1.py")
    lines.append("")
    lines.append("# 2. STATUS-9B 보고서 및 CITATION-LEDGER 생성")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-9B-ALL-IDLE-GPU-POLL\\build_local_v8_r4_and_cite_status9b.py")
    lines.append("```")
    lines.append("")
    lines.append("## 6. 산출물 SHA256")
    lines.append("{{SHA256_TABLE_PLACEHOLDER}}")
    lines.append("")
    lines.append("## 7. 의견(판정 아님)")
    lines.append(
        f"- `exe54r_stage_b_server_v8_r4_all_idle.sh` (`SHA256: {s['v8_r4_sha256']}`) 및 `merge_and_manifest_f1200_server_v4_r1.py` (`SHA256: {s['merge_v4_r1_sha256']}`)는 `1..{cite(M, '/inspection_summary/max_allowed_shards', s['max_allowed_shards'])}`장의 모든 적격 유휴 GPU 조합에서 동작하도록 준비되었습니다. `HRM_repro` 종료 또는 관리자 GPU 리셋으로 `1`장 이상의 적격 유휴 GPU가 확보되면 다음 30분 주기 점검에서 상한 없이 전수 투입됩니다."
    )
    lines.append("")

    write_lf(
        LEDGER_PATH,
        json.dumps(
            {
                "report_file": REPORT_PATH.name,
                "manifest_file": MANIFEST_PATH.name,
                "total_citations": len(citations),
                "citations": citations,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
    )

    prelim_text = "\n".join(lines)
    for w in FORBIDDEN_WORDS:
        if w in prelim_text:
            raise ValueError(f"Forbidden word '{w}' found in report!")

    table_lines = [
        "| 파일명 | SHA256 |",
        "|---|---|",
    ]
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file() and p.name not in (REPORT_PATH.name, SHA256SUMS_PATH.name):
            table_lines.append(f"| `{p.name}` | `{sha256_file(p)}` |")

    final_text = prelim_text.replace("{{SHA256_TABLE_PLACEHOLDER}}", "\n".join(table_lines))
    for w in FORBIDDEN_WORDS:
        if w in final_text:
            raise ValueError(f"Forbidden word '{w}' found in final report!")

    write_lf(REPORT_PATH, final_text)

    sums_lines = []
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file() and p.name != SHA256SUMS_PATH.name:
            sums_lines.append(f"{sha256_file(p)}  {p.name}")
    write_lf(SHA256SUMS_PATH, "\n".join(sums_lines) + "\n")
    print(f"Generated {REPORT_PATH.name} with {len(citations)} citations and {len(sums_lines)} SHA256 entries.")


if __name__ == "__main__":
    m = build_manifest()
    generate_report(m)
