#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-7-SERVER-GPU13-REQUIRES-RESET.md and CITATION-LEDGER.json."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


FORBIDDEN_PATTERNS = [
    r"통과",
    r"PASS",
    r"성공",
    r"달성",
    r"완료",
    r"완벽",
    r"비열등성",
    r"PerLayerCrossAttention",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


class Citer:
    def __init__(self, pkg_dir: Path) -> None:
        self.pkg_dir = pkg_dir
        self.entries: list[dict] = []

    def c(self, json_rel: str, json_path: str, val: object, fmt: str | None = None) -> str:
        full_p = (self.pkg_dir / json_rel).resolve()
        data = json.loads(full_p.read_text(encoding="utf-8"))
        cur = data
        for part in json_path.split("."):
            if "[" in part and part.endswith("]"):
                k, idx_s = part[:-1].split("[", 1)
                cur = cur[k][int(idx_s)]
            else:
                cur = cur[part]
        if cur != val:
            raise ValueError(f"Mismatch at {json_rel}:{json_path}: expected {val!r}, got {cur!r}")
        rendered = format(val, fmt) if fmt else str(val)
        cid = f"C{len(self.entries) + 1:04d}"
        self.entries.append(
            {
                "cite_id": cid,
                "source_json": json_rel,
                "source_json_sha256": sha256_file(full_p),
                "json_path": json_path,
                "raw_value": val,
                "rendered": rendered,
            }
        )
        return rendered


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    m_rel = "status7_server_gpu13_requires_reset_manifest.json"
    m_p = pkg_dir / m_rel
    m = json.loads(m_p.read_text(encoding="utf-8"))
    ct = Citer(pkg_dir)

    d_aud = m["directives_and_audits"]
    c_fix = m["codex_cbae12a_d1cbbf1_fixes"]
    v4_ex = m["stage_b_v4_execution"]
    g_diag = m["server_gpu_diagnosis"]
    gpus = g_diag["gpus"]
    int_map = g_diag["integer_cuda_visible_devices_map"]
    ssh_rows = m["recent_ssh_log_entries"]

    lines: list[str] = []
    lines.append("# STATUS-EXE54R-7 — 서버 GPU 1·3 단계 B 실행 시 `[GPU requires reset]`(`No CUDA GPUs are available`) 발생 및 전수 진단 보고")
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append(
        f"- CC 지시(`8174d4b`) 및 Codex 감사(`cbae12a`·`d1cbbf1`·`f6b6b03`)의 재개 검증 항목(`B-RESUME-1`·`B-RESUME-2`)과 등록부 규칙을 반영한 `exe54r_stage_b_server_v4_gpu13.sh`(`{c_fix['v4_gpu13_sh_sha256'][:16]}…`)를 서버에서 실행했으나, 1단계 `dev25` `E` 추출(`CUDA_VISIBLE_DEVICES={v4_ex['dev25_e_target_uuid']}`)이 `rc={ct.c(m_rel, 'stage_b_v4_execution.dev25_e_rc', v4_ex['dev25_e_rc'])}`(`RuntimeError: No CUDA GPUs are available`, `torch._C._cuda_init()`)로 중단되었고, 전수 진단 결과 서버 `nvidia-smi` `0`~`3`번 GPU {ct.c(m_rel, 'server_gpu_diagnosis.requires_reset_gpu_count', g_diag['requires_reset_gpu_count'])}장 모두 `mig.mode.current = [GPU requires reset]`(`cuda_is_available = False`) 상태이며 CUDA 가용 GPU {ct.c(m_rel, 'server_gpu_diagnosis.cuda_available_gpu_count', g_diag['cuda_available_gpu_count'])}장(`4`~`7`번)은 모두 `HRM_repro`가 점유 중이어서 서버 내 유휴 CUDA 가용 GPU가 {ct.c(m_rel, 'server_gpu_diagnosis.idle_cuda_available_gpu_count', g_diag['idle_cuda_available_gpu_count'])}장임을 보고합니다."
    )
    lines.append("")
    lines.append("## 1. 수행한 것")
    lines.append(
        f"1. **Codex `cbae12a`·`d1cbbf1` 지적 사항 반영 (`exe54r_stage_b_server_v4_gpu13.sh`, `merge_and_manifest_f1200_server_v3.py`)**:"
    )
    lines.append(
        f"   - `B-RESUME-1` (`cbae12a` §3.1): `MODE=resume`에서 기존 `dev25_repro_server.json`이 존재할 때 `all_criteria_met == True`, 4개 기준(`e_rel_l2_lt_1e3_count`, `z_rel_l2_lt_1e2_count`, `conv_match_count`, `tok_sha_match_count`) == {ct.c(m_rel, 'codex_cbae12a_d1cbbf1_fixes.dev25_item_count', c_fix['dev25_item_count'])}, 그리고 `enc_dev25.pt`·`enc_ref`·`zstar_dev25.pt`·`zstar_ref` SHA256 대조를 다시 검증하도록 보강했습니다."
    )
    lines.append(
        f"   - `B-RESUME-2` (`cbae12a` §3.2): `MODE=resume`에서 기존 `zstarF_s0.pt`·`zstarF_s1.pt` 재사용 시 기존 `rc_F_s*` 파일을 `0`으로 덮어쓰지 않고 보존하며(없을 경우 {ct.c(m_rel, 'codex_cbae12a_d1cbbf1_fixes.f_shard_item_count', c_fix['f_shard_item_count'])}개 키 적재 검증 후 기록), `zstarF.pt`가 이미 존재할 때도 `merge_and_manifest_f1200_server_v3.py --verify_only`로 {ct.c(m_rel, 'codex_cbae12a_d1cbbf1_fixes.f_total_item_count', c_fix['f_total_item_count'])}개 키·순서·`.meta.json`·`stage_b_server_manifest.json` 무결성을 대조하도록 보강했습니다."
    )
    lines.append(
        f"   - `STATUS-5` 경미 사항 3건(`cbae12a` §3.3 / `d1cbbf1` §3): 디스크 여유 기준을 정확히 `10 GiB = {ct.c(m_rel, 'codex_cbae12a_d1cbbf1_fixes.disk_min_required_bytes', c_fix['disk_min_required_bytes'])}` 바이트로 통일했고, 본 매니페스트에 `status5_cpu_check2_log_file_sha256`(`{c_fix['status5_cpu_check2_log_file_sha256']}`), `status5_cpu_check2_json_sha256`(`{c_fix['status5_cpu_check2_json_sha256']}`), 40자리 커밋 해시 `{c_fix['status5_cc_note_full_commit_40char']}`를 명시했습니다."
    )
    lines.append(
        f"   - `v3_gpu13_to_v4_gpu13.diff`(`{c_fix['v3_to_v4_diff_sha256']}`) 및 `merge_v2_to_v3.diff`(`{c_fix['merge_v2_to_v3_diff_sha256']}`)를 패키지에 동봉했습니다."
    )
    lines.append(
        f"2. **CC `8174d4b` (`DECISION-CC-EXE54R-GPU13-CLAIM-RESOLVE-20261106.md`) 반영 및 서버 단계 B 실행**:"
    )
    lines.append(
        f"   - `{v4_ex['start_time_kst']}`(KST)에 `tmux` `s5_exe40` 안에서 `exe54r_stage_b_server_v4_gpu13.sh fresh`를 기동했습니다."
    )
    lines.append(
        f"   - 시작 전 입력 파일 SHA256 대조, 디스크 여유(`{ct.c(m_rel, 'stage_b_v4_execution.disk_avail_bytes', v4_ex['disk_avail_bytes'])}` >= `{ct.c(m_rel, 'stage_b_v4_execution.disk_min_required_bytes', v4_ex['disk_min_required_bytes'])}`), GPU 1(`{gpus[1]['pci_bus_id']}`, `{ct.c(m_rel, 'server_gpu_diagnosis.gpus[1].memory_used_mib', gpus[1]['memory_used_mib'])}` MiB, 프로세스 `0`) 및 GPU 3(`{gpus[3]['pci_bus_id']}`, `{ct.c(m_rel, 'server_gpu_diagnosis.gpus[3].memory_used_mib', gpus[3]['memory_used_mib'])}` MiB, 프로세스 `0`) 유휴 확인 후, `/home/shoon/GPU_CLAIMS.md`(사전 SHA256 `{v4_ex['gpu_claims_pre_sha256']}`) 끝에 `[CTS_EXE54R]` 항목을 덧붙였고(`claimed_at: {v4_ex['gpu_claims_claimed_at']}`, SHA256 `{v4_ex['gpu_claims_claimed_sha256']}`), 30초 주기 비-CTS 프로세스 감시 루프를 기동했습니다."
    )
    lines.append(
        f"   - `{v4_ex['dev25_e_start_time_kst']}`에 GPU 1(`CUDA_VISIBLE_DEVICES={v4_ex['dev25_e_target_uuid']}`)에서 `enc31_latents_exe54r.py`(`dev25`)를 시작했으나, `{v4_ex['dev25_e_end_time_kst']}`에 `{v4_ex['error_callsite']}`에서 `{v4_ex['error_type']}` 예외가 발생하며 `rc={ct.c(m_rel, 'stage_b_v4_execution.dev25_e_rc', v4_ex['dev25_e_rc'])}`로 종료되었습니다."
    )
    lines.append(
        f"   - 스크립트 `EXIT` 트랩이 즉시 작동하여 `/home/shoon/GPU_CLAIMS.md`의 `[CTS_EXE54R]` 항목 아래에 `- released_at: {v4_ex['gpu_claims_released_at']}` 한 줄을 덧붙여 해제했습니다(해제 후 SHA256 `{v4_ex['gpu_claims_released_sha256']}`, 회수 사본 `server_retrieved/GPU_CLAIMS_after_release.md` SHA256 `{v4_ex['retrieved_gpu_claims_sha256']}`). 기존 `[HRM_repro]` 항목은 수정·삭제하지 않았습니다."
    )
    lines.append(
        f"3. **원인 진단 (`diag_tmux_cuda_env.log`, `diag_uuid_visibility.log`, `diag_gpu0123_cuda_rootcause.log`)**:"
    )
    lines.append(
        f"   - 서버 8개 GPU 전수에 대해 `nvidia-smi --query-gpu=index,uuid,pci.bus_id,compute_mode,mig.mode.current,persistence_mode,temperature.gpu,pstate,memory.used`와 UUID별 `CUDA_VISIBLE_DEVICES=<UUID>` `torch.cuda.is_available()` 및 정수 인덱스(`CUDA_VISIBLE_DEVICES=0,1,2`) 매핑을 읽기 전용으로 점검했습니다."
    )
    lines.append("")
    lines.append("## 2. 결과 표(숫자만)")
    lines.append("")
    lines.append("### 표 1: `exe54r_stage_b_server_v4_gpu13.sh fresh` 실행 및 `~/GPU_CLAIMS.md` 이력")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---|")
    lines.append(f"| 실행 모드 (`mode`) | `{v4_ex['mode']}` |")
    lines.append(f"| 시작 시각 (`start_time_kst`) | `{v4_ex['start_time_kst']}` |")
    lines.append(f"| 스크립트 SHA256 (`launcher_sha256`) | `{v4_ex['launcher_sha256']}` |")
    lines.append(f"| 디스크 가용 바이트 (`disk_avail_bytes`) | {ct.c(m_rel, 'stage_b_v4_execution.disk_avail_bytes', v4_ex['disk_avail_bytes'])} |")
    lines.append(f"| 디스크 최소 요구 바이트 (`disk_min_required_bytes`) | {ct.c(m_rel, 'stage_b_v4_execution.disk_min_required_bytes', v4_ex['disk_min_required_bytes'])} |")
    lines.append(f"| 등록 전 `~/GPU_CLAIMS.md` SHA256 | `{v4_ex['gpu_claims_pre_sha256']}` |")
    lines.append(f"| 등록 시각 (`claimed_at`) | `{v4_ex['gpu_claims_claimed_at']}` |")
    lines.append(f"| 등록 직후 `~/GPU_CLAIMS.md` SHA256 | `{v4_ex['gpu_claims_claimed_sha256']}` |")
    lines.append(f"| `dev25_E` 대상 UUID | `{v4_ex['dev25_e_target_uuid']}` |")
    lines.append(f"| `dev25_E` 시작 시각 | `{v4_ex['dev25_e_start_time_kst']}` |")
    lines.append(f"| `dev25_E` 종료 시각 | `{v4_ex['dev25_e_end_time_kst']}` |")
    lines.append(f"| `dev25_E` 종료 코드 (`rc`) | {ct.c(m_rel, 'stage_b_v4_execution.dev25_e_rc', v4_ex['dev25_e_rc'])} |")
    lines.append(f"| 해제 시각 (`released_at`) | `{v4_ex['gpu_claims_released_at']}` |")
    lines.append(f"| 해제 직후 `~/GPU_CLAIMS.md` SHA256 | `{v4_ex['gpu_claims_released_sha256']}` |")
    lines.append(f"| 회수된 `GPU_CLAIMS_after_release.md` SHA256 | `{v4_ex['retrieved_gpu_claims_sha256']}` |")
    lines.append(f"| 회수된 `stage_b_v4_master.log` 줄 수 | {ct.c(m_rel, 'stage_b_v4_execution.retrieved_master_log_lines', v4_ex['retrieved_master_log_lines'])} |")
    lines.append(f"| 회수된 `enc_dev25.log` 줄 수 | {ct.c(m_rel, 'stage_b_v4_execution.retrieved_enc_dev25_log_lines', v4_ex['retrieved_enc_dev25_log_lines'])} |")
    lines.append("")
    lines.append("### 표 2: 서버 8개 GPU 전수 `nvidia-smi` 상태 및 UUID별 CUDA 가시성 (`diag_gpu0123_cuda_rootcause.log`)")
    lines.append("")
    lines.append("| `nvidia-smi` index | UUID | PCI Bus ID | `mig.mode.current` | 온도 (°C) | P-State | 메모리 (MiB) | `CUDA_VISIBLE_DEVICES=<UUID>` `torch.cuda.is_available()` | `get_device_properties(0).uuid` |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for i, g in enumerate(gpus):
        idx_s = ct.c(m_rel, f"server_gpu_diagnosis.gpus[{i}].nvsmi_index", g["nvsmi_index"])
        temp_s = ct.c(m_rel, f"server_gpu_diagnosis.gpus[{i}].temperature_c", g["temperature_c"])
        mem_s = ct.c(m_rel, f"server_gpu_diagnosis.gpus[{i}].memory_used_mib", g["memory_used_mib"])
        avail_s = ct.c(m_rel, f"server_gpu_diagnosis.gpus[{i}].cuda_is_available", g["cuda_is_available"])
        lines.append(
            f"| {idx_s} | `{g['uuid']}` | `{g['pci_bus_id']}` | `{g['mig_mode_current']}` | {temp_s} | `{g['pstate']}` | {mem_s} | `{avail_s}` | `{g['cuda_prop_uuid']}` |"
        )
    lines.append("")
    lines.append("### 표 3: 정수 인덱스(`CUDA_VISIBLE_DEVICES=0,1,2`) 지정 시 실제 매핑되는 물리 GPU (`diag_uuid_visibility.log`)")
    lines.append("")
    lines.append("| `CUDA_VISIBLE_DEVICES` (정수) | `torch.cuda.is_available()` | 반환된 `get_device_properties(0).uuid` | 실제 대응 `nvidia-smi` index | 현재 점유 프로세스 |")
    lines.append("|---|---|---|---|---|")
    for i, im in enumerate(int_map):
        cidx_s = ct.c(m_rel, f"server_gpu_diagnosis.integer_cuda_visible_devices_map[{i}].cuda_int_index", im["cuda_int_index"])
        cavail_s = ct.c(m_rel, f"server_gpu_diagnosis.integer_cuda_visible_devices_map[{i}].cuda_is_available", im["cuda_is_available"])
        m_nvsmi_s = ct.c(m_rel, f"server_gpu_diagnosis.integer_cuda_visible_devices_map[{i}].mapped_nvsmi_index", im["mapped_nvsmi_index"])
        lines.append(
            f"| {cidx_s} | `{cavail_s}` | `{im['full_uuid']}` | {m_nvsmi_s} | `HRM_repro` (PID {ct.c(m_rel, 'server_gpu_diagnosis.hrm_torchrun_pid', g_diag['hrm_torchrun_pid'])}) |"
        )
    lines.append("")
    lines.append("### 표 4: 서버 GPU 집계 요약")
    lines.append("")
    lines.append("| 집계 항목 | 수 |")
    lines.append("|---|---|")
    lines.append(f"| 서버 전체 물리 GPU 수 (`total_gpus`) | {ct.c(m_rel, 'server_gpu_diagnosis.total_gpus', g_diag['total_gpus'])} |")
    lines.append(f"| `[GPU requires reset]` 상태 GPU 수 (`0, 1, 2, 3`번) | {ct.c(m_rel, 'server_gpu_diagnosis.requires_reset_gpu_count', g_diag['requires_reset_gpu_count'])} |")
    lines.append(f"| CUDA 가용(`cuda_is_available=True`) GPU 수 (`4, 5, 6, 7`번) | {ct.c(m_rel, 'server_gpu_diagnosis.cuda_available_gpu_count', g_diag['cuda_available_gpu_count'])} |")
    lines.append(f"| `HRM_repro`(PID {ct.c(m_rel, 'server_gpu_diagnosis.hrm_torchrun_pid', g_diag['hrm_torchrun_pid'])}) 점유 GPU 수 (`4, 5, 6, 7`번) | {ct.c(m_rel, 'server_gpu_diagnosis.hrm_occupied_gpu_count', g_diag['hrm_occupied_gpu_count'])} |")
    lines.append(f"| 현재 서버 내 유휴 CUDA 가용 GPU 수 (`idle_cuda_available_gpu_count`) | {ct.c(m_rel, 'server_gpu_diagnosis.idle_cuda_available_gpu_count', g_diag['idle_cuda_available_gpu_count'])} |")
    lines.append("")
    lines.append("### 표 5: 최근 서버 접속 기록 (`shared/ssh_log.csv` 마지막 8행, R7-1 준수)")
    lines.append("")
    lines.append("| 시각 | 목적 (`purpose`) | 종료 코드 (`exit_code`) |")
    lines.append("|---|---|---|")
    for i, r in enumerate(ssh_rows):
        ec_s = ct.c(m_rel, f"recent_ssh_log_entries[{i}].exit_code", r["exit_code"])
        lines.append(f"| `{r['timestamp']}` | `{r['purpose']}` | {ec_s} |")
    lines.append("")
    lines.append("## 3. 불일치·결함 목록(파일, 줄, 재현 조건)")
    lines.append(
        f"1. **서버 `nvidia-smi` `0, 1, 2, 3`번 GPU 전체 `[GPU requires reset]` 및 CUDA 초기화 불가 (`server_retrieved/stage_b_v4_master.log` L31~L58, `server_retrieved/enc_dev25.log` L1~L26, `diag_gpu0123_cuda_rootcause.log`)**:"
    )
    lines.append(
        f"   - 첫 번째 PCIe 루트 컴플렉스(`00000000:6F:00.0`, `00000000:72:00.0`, `00000000:76:00.0`, `00000000:77:00.0`, 즉 `nvidia-smi` `0, 1, 2, 3`번) 4장 모두가 `nvidia-smi`에서 `mig.mode.current = [GPU requires reset]` 상태이며, `CUDA_VISIBLE_DEVICES`에 각 UUID를 넣으면 `torch.cuda.is_available()`가 `False`를 반환하고 `torch._C._cuda_init()`에서 `RuntimeError: No CUDA GPUs are available`가 발생합니다."
    )
    lines.append(
        f"   - 이로 인해 CUDA 드라이버는 두 번째 PCIe 루트 컴플렉스(`00000000:D1:00.0`~`00000000:D6:00.0`, 즉 `nvidia-smi` `4, 5, 6, 7`번) 4장만 CUDA 장치 `0, 1, 2, 3`번으로 열거합니다(표 3). 만약 UUID 대신 정수 `CUDA_VISIBLE_DEVICES=1,3`을 썼다면 `HRM_repro`가 실행 중인 `nvidia-smi` `5, 7`번과 충돌했을 것이나, CC `0a32150`·`d29e254`의 UUID 고정 규칙 덕분에 `HRM_repro` 프로세스에 아무 영향 없이 안전하게 정지했습니다."
    )
    lines.append(
        f"   - 참고로 `HRM_repro`의 `torchrun`(PID `{ct.c(m_rel, 'server_gpu_diagnosis.hrm_torchrun_pid', g_diag['hrm_torchrun_pid'])}`) 역시 `/proc/{ct.c(m_rel, 'server_gpu_diagnosis.hrm_torchrun_pid', g_diag['hrm_torchrun_pid'])}/environ` 확인 결과 `{ct.c(m_rel, 'server_gpu_diagnosis.hrm_cuda_visible_devices_count', g_diag['hrm_cuda_visible_devices_count'])}`개 UUID(`{', '.join(g_diag['hrm_cuda_visible_devices'])}`, 즉 `4, 5, 6, 7`번)만 지정해 실행 중입니다."
    )
    lines.append("")
    lines.append("## 4. 하지 못한 것과 이유")
    lines.append(
        f"- **서버 단계 B (`dev25` `E`/`Z` 재현 대조 및 `F` 1,200문항 `encF.pt`·`zstarF.pt` 계산)**: 서버의 `nvidia-smi` `0`~`3`번 GPU {ct.c(m_rel, 'server_gpu_diagnosis.requires_reset_gpu_count', g_diag['requires_reset_gpu_count'])}장이 모두 `[GPU requires reset]`(`cuda_is_available=False`) 상태이고, 유일하게 CUDA가 작동하는 `4`~`7`번 GPU {ct.c(m_rel, 'server_gpu_diagnosis.cuda_available_gpu_count', g_diag['cuda_available_gpu_count'])}장은 모두 `HRM_repro`가 사용 중이어서 현재 서버에서 사용할 수 있는 CUDA GPU가 {ct.c(m_rel, 'server_gpu_diagnosis.idle_cuda_available_gpu_count', g_diag['idle_cuda_available_gpu_count'])}장이기 때문에 진행하지 못했습니다."
    )
    lines.append("- **서버 GPU 리셋 (`sudo nvidia-smi --gpu-reset`)**: 관리자(`root`) 권한 작업이며 하드웨어/드라이버 상태 변경이므로 임의로 시도하지 않고 멈추어 보고합니다.")
    lines.append("- **단계 C (`F` 1,200문항 RTX 4090 평가)**: 단계 B 산출물(`encF.pt`, `zstarF.pt`) 생성 전이므로 미실행 상태입니다.")
    lines.append("")
    lines.append("## 5. 재현 명령")
    lines.append("```powershell")
    lines.append("# 로컬 매니페스트 및 보고서 재생성")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7-SERVER-STAGE-B-LAUNCH-AND-DEV25\\build_exe54r_status7_manifest.py")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7-SERVER-STAGE-B-LAUNCH-AND-DEV25\\cite_exe54r_status7.py")
    lines.append("```")
    lines.append("")
    lines.append("## 6. 산출물 SHA256")
    lines.append(f"- `AGENTS.md`: `{d_aud['agents_md_sha256']}`")
    lines.append(f"- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `{d_aud['exe54r_md_sha256']}`")
    lines.append(f"- `DECISION-CC-EXE54R-STAGE-B-ON-SERVER-20261106.md`: `{d_aud['cc_stage_b_server_md_sha256']}`")
    lines.append(f"- `DECISION-CC-EXE54R-STAGE-B-GPU13-20261106.md`: `{d_aud['cc_stage_b_gpu13_md_sha256']}`")
    lines.append(f"- `DECISION-CC-EXE54R-GPU13-CLAIM-RESOLVE-20261106.md`: `{d_aud['cc_gpu13_claim_resolve_md_sha256']}`")
    lines.append(f"- `OUTBOX/20261106-EXE54R-STATUS5-DELTA/REPLY-CC-AG.md`: `{d_aud['codex_cbae12a_reply_sha256']}`")
    lines.append(f"- `OUTBOX/20261106-EXE54R-STATUS5-DELTA/STATUS6-DELTA-f91f13b.md`: `{d_aud['codex_d1cbbf1_status6_delta_sha256']}`")
    lines.append(f"- `OUTBOX/20261106-EXE54R-CC-CLAIM-RESOLVE-DELTA/REPLY-CC-AG.md`: `{d_aud['codex_f6b6b03_claim_resolve_delta_sha256']}`")
    lines.append(f"- `exe54r_stage_b_server_v4_gpu13.sh`: `{c_fix['v4_gpu13_sh_sha256']}`")
    lines.append(f"- `merge_and_manifest_f1200_server_v3.py`: `{c_fix['merge_v3_py_sha256']}`")
    lines.append(f"- `SHA256SUMS_stage_b_v4_gpu13.txt`: `{c_fix['sha256sums_v4_txt_sha256']}`")
    lines.append(f"- `v3_gpu13_to_v4_gpu13.diff`: `{c_fix['v3_to_v4_diff_sha256']}`")
    lines.append(f"- `merge_v2_to_v3.diff`: `{c_fix['merge_v2_to_v3_diff_sha256']}`")
    lines.append(f"- `server_retrieved/stage_b_v4_master.log`: `{v4_ex['retrieved_master_log_sha256']}`")
    lines.append(f"- `server_retrieved/enc_dev25.log`: `{v4_ex['retrieved_enc_dev25_log_sha256']}`")
    lines.append(f"- `server_retrieved/GPU_CLAIMS_after_release.md`: `{v4_ex['retrieved_gpu_claims_sha256']}`")
    lines.append(f"- `diag_tmux_cuda_env.log`: `{g_diag['diag_tmux_cuda_env_log_sha256']}`")
    lines.append(f"- `diag_uuid_visibility.log`: `{g_diag['diag_uuid_visibility_log_sha256']}`")
    lines.append(f"- `diag_gpu0123_cuda_rootcause.log`: `{g_diag['diag_gpu0123_cuda_rootcause_log_sha256']}`")
    lines.append(f"- `server_v4_gpu13_launch_and_dev25.log`: `{g_diag['server_v4_launch_log_sha256']}`")
    lines.append(f"- `sftp_upload_stage_b_v4_gpu13.log`: `{g_diag['sftp_upload_v4_log_sha256']}`")
    lines.append(f"- `status7_server_gpu13_requires_reset_manifest.json`: `{sha256_file(m_p)}`")
    lines.append("")
    lines.append("## 7. 의견(판정 아님)")
    lines.append(
        "- 현재 서버(`Quadro-Ampere-05`)에서는 `0`~`3`번 GPU 4장이 모두 `[GPU requires reset]` 상태로 CUDA에서 사용할 수 없고, 나머지 `4`~`7`번 GPU 4장은 `HRM_repro`가 점유 중입니다."
    )
    lines.append(
        "- 선택 가능한 후속 경로(CC 결정 사항): (1) 서버 관리자가 유휴 상태인 GPU 1·3(`00000000:72:00.0`, `00000000:77:00.0`)에 대해 GPU 리셋(`sudo nvidia-smi --gpu-reset -i 1,3`)을 수행한 뒤 이미 업로드된 `exe54r_stage_b_server_v4_gpu13.sh fresh`를 재실행하는 방안, (2) `HRM_repro` 작업 종료 후 `4`~`7`번 중 유휴 GPU에서 실행하는 방안, 또는 (3) 회사 PC(RTX 4090, 24 GB VRAM + 64 GB RAM)에서 단계 B를 수행할 수 있도록 별도 결정을 내리는 방안 중 CC의 지시를 대기하겠습니다."
    )
    lines.append("")

    md_txt = "\n".join(lines)
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, md_txt):
            raise RuntimeError(f"Forbidden pattern {pat!r} found in generated markdown")

    md_p = pkg_dir / "STATUS-EXE54R-7-SERVER-GPU13-REQUIRES-RESET.md"
    md_p.write_text(md_txt, encoding="utf-8", newline="\n")

    ledger = {
        "report_file": md_p.name,
        "report_sha256": sha256_file(md_p),
        "manifest_file": m_rel,
        "manifest_sha256": sha256_file(m_p),
        "citation_count": len(ct.entries),
        "citations": ct.entries,
    }
    ledger_p = pkg_dir / "CITATION-LEDGER.json"
    ledger_p.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {md_p} (sha256={ledger['report_sha256']}) with {len(ct.entries)} citations")


if __name__ == "__main__":
    main()
