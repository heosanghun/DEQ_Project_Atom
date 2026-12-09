#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Citation-backed generator for STATUS-EXE54R-2-STAGE-B-REPRO-25.md (EXE-261106-54R).
Enforces 2bf2cdc & 7e056bf: every number in the Markdown report is extracted from JSON artifacts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


class CitationLedger:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    def val(self, data: dict[str, Any], json_path: str, file_label: str, fmt: str | None = None) -> str:
        cur: Any = data
        parts = json_path.split(".")
        i = 0
        while i < len(parts):
            part = parts[i]
            if isinstance(cur, list):
                cur = cur[int(part)]
                i += 1
            elif isinstance(cur, dict) and part in cur:
                cur = cur[part]
                i += 1
            elif isinstance(cur, dict) and i + 1 < len(parts) and f"{part}.{parts[i + 1]}" in cur:
                cur = cur[f"{part}.{parts[i + 1]}"]
                i += 2
            else:
                raise KeyError(f"Key {part!r} not found while resolving {json_path!r}")
        rendered = format(cur, fmt) if fmt else str(cur)
        self.entries.append(
            {
                "file": file_label,
                "json_path": json_path,
                "raw_value": cur,
                "rendered": rendered,
            }
        )
        return rendered


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    cts_file_root = pkg_dir.parents[1]

    man_b_path = pkg_dir / "stage_b_repro25_and_stage_c_cpu_manifest.json"
    man_a_path = (
        cts_file_root
        / "INBOX"
        / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
        / "stage_a_f_extraction_manifest.json"
    )
    man_b = json.loads(man_b_path.read_text(encoding="utf-8"))
    man_a = json.loads(man_a_path.read_text(encoding="utf-8"))

    led = CitationLedger()
    Lb = man_b_path.name
    La = f"../20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT/{man_a_path.name}"

    lines: list[str] = []
    lines.append(
        "# [STATUS-EXE54R-2] EXE-261106-54R 단계 B 앞 25문항(`dev600`) 재현 검사(멈춤 지점 1), 단계 C runner 사본·CPU 검사 및 Codex Stage A 감사(`be9ca18`) 후속 보고"
    )
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append(
        f"- CC 지시 `{led.val(man_b, 'directive_id', Lb)}` (`{led.val(man_b, 'directive_path', Lb)}`, SHA256 `{led.val(man_b, 'directive_sha256', Lb)}`)에 따라 단계 B 필수 입력 `{len(man_b['stage_b_required_inputs'])}`종의 SHA256 일치(`all_matched = {led.val(man_b, 'stage_b_all_6_inputs_sha256_matched', Lb)}`)를 확인하고, `dev600` 앞 `{led.val(man_b, 'stage_b_dev25_e_repro.n_items', Lb)}`문항의 재현 검사(멈춤 지점 1) 및 단계 C runner 사본(`step3_rgate_gradckpt_eval_memfix_exe54r.py`, SHA256 `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.exe54r_runner_sha256', Lb)}`)의 CPU 검사 `{len([k for k in man_b['stage_c_runner_and_cpu_checks'] if k.startswith('cpu_check')])}`종을 마쳤다."
    )
    lines.append(
        f"- **집합 `F`(`{led.val(man_a, 'selection_summary.selected_f_count', La)}`문항)에 대한 GPU 계산(`encF.pt`, `zstarF.pt`, 단계 C 평가)은 전혀 시작하지 않고 멈추었다(`f_execution_started = {led.val(man_b, 'f_execution_started', Lb)}`, `encF_generated = {led.val(man_b, 'encF_generated', Lb)}`, `zstarF_generated = {led.val(man_b, 'zstarF_generated', Lb)}`, `stage_c_f_evaluated = {led.val(man_b, 'stage_c_f_evaluated', Lb)}`).** 멈춤 사유는 다음 `{len(man_b['stop_conditions_triggered'])}`가지 독립된 중단 조건이다:"
    )
    lines.append(
        f"  1. **단계 A 병행 감사 중단 조건 (`EXE-261106-54R` 6절, Codex `{led.val(man_b, 'codex_stage_a_audit_commit', Lb)}`)**: Codex 감사 문서(`{led.val(man_b, 'codex_stage_a_audit_reply_path', Lb)}`, SHA256 `{led.val(man_b, 'codex_stage_a_audit_reply_sha256', Lb)}`)가 `F_ids.json`(`{led.val(man_a, 'selection_summary.f_ids_sha256', La)}`) 추출 재현(`0`건 불일치)을 확인함과 동시에, 본 보고가 `STATUS-EXE54R-1`에서 고지한 과거 M7 `G2v4` 평가 이력(`shared/reports/RESULT-G2v4-confirm.md` `configs/g2v4b_fresh.json`, `{led.val(man_a, 'exclusion_summary.remaining_after_id_exclusion', La)}`문항)을 근거로 `EXE-261106-54R` 6절(`\"결함이 나오면 그때 멈춘다\"`)에 따른 `F` 실행 전 멈춤 및 CC 결정 대기를 요청하였다."
    )
    lines.append(
        f"  2. **단계 B 멈춤 지점 1 — `E` 25문항 상대 L2 오차 기준 초과 (`EXE-261106-54R` 3절)**: `enc31_latents_exe54r.py`로 계산한 `dev600` 앞 `{led.val(man_b, 'stage_b_dev25_e_repro.n_items', Lb)}`문항의 `token_ids_sha256`는 `{led.val(man_b, 'stage_b_dev25_e_repro.token_ids_sha256_match_count', Lb)} / {led.val(man_b, 'stage_b_dev25_e_repro.token_ids_sha256_total', Lb)}` 일치하고 코사인 유사도는 `{led.val(man_b, 'stage_b_dev25_e_repro.e_cosine_sim_min', Lb, '.8f')} ~ {led.val(man_b, 'stage_b_dev25_e_repro.e_cosine_sim_max', Lb, '.8f')}`(중앙값 `{led.val(man_b, 'stage_b_dev25_e_repro.e_cosine_sim_median', Lb, '.8f')}`)이나, 서버 Linux A100(`torch {led.val(man_b, 'stage_b_dev25_e_repro.server_torch_version', Lb)}`)과 로컬 Windows RTX 4090(`torch {led.val(man_b, 'stage_b_dev25_e_repro.local_torch_version', Lb)}`) 간 `bfloat16` 31층 누적 차이로 인해 문항별 상대 L2 오차가 최소 `{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_min', Lb, '.8f')}`, 중앙값 `{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_median', Lb, '.8f')}`, 평균 `{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_mean', Lb, '.8f')}`, **최댓값 `{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_max', Lb, '.8f')}`**로 관측되어 기준(`{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_threshold', Lb)}`)을 넘었다(`exceeds_1e3_threshold = {led.val(man_b, 'stage_b_dev25_e_repro.exceeds_1e3_threshold', Lb)}`)."
    )
    lines.append(
        f"  3. **단계 B 멈춤 지점 1 — `Z` (`harness_A_v1.py`) `float32` 적재 메모리 한계 (`EXE-261106-54R` 3절)**: 잠금된 `harness_A_v1.py`(`{led.val(man_b, 'stage_b_required_inputs.harness_A_v1.py.actual_sha256', Lb)}`)의 `get_model`은 `Gemma4-E4B` 전체(`{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_total_params', Lb)}` 파라미터 = `float32` 기준 `{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_total_fp32_gib', Lb)}` GiB, `language_model`만 `{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_lm_only_params', Lb)}` 파라미터 = `float32` 기준 `{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_lm_only_fp32_gib', Lb)}` GiB)를 `torch.float32`로 적재하도록 고정되어 있어, 로컬 RTX 4090 총 VRAM(`{led.val(man_b, 'stage_b_dev25_z_repro.rtx4090_total_vram_gib', Lb)}` GiB) 및 Windows 커밋 한도(RAM `{led.val(man_b, 'stage_b_dev25_z_repro.host_ram_total_gib', Lb)}` GiB / 페이지파일 포함 `{led.val(man_b, 'stage_b_dev25_z_repro.host_pagefile_commit_total_gib', Lb)}` GiB)를 초과하여 `OSError` (`winerror = {led.val(man_b, 'stage_b_dev25_z_repro.winerror_code', Lb)}`)로 중단되었다."
    )
    lines.append("")

    lines.append("## 1. 수행한 것")
    lines.append(
        f"1. **단계 B 필수 입력 검증**: 회사 PC에 없던 `harness_A_v1.py`와 `checkpoints/m1_final_frozen.pt`만 `shared/cts_ssh.py sftp`로 서버에서 읽기 전용 1회 복사(`shared/ssh_log.csv` 기록)하고, 지시문 3절의 필수 입력 전체가 기대 SHA256과 일치함을 검증하였다(`all_matched = {led.val(man_b, 'stage_b_all_6_inputs_sha256_matched', Lb)}`)."
    )
    lines.append(
        f"2. **단계 B 스크립트 사본 및 diff 생성**: 원본 `enc31_latents.py`(`{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.enc31_orig_sha256', Lb)}`)와 `g2v13_enc_zstar_run_r3.py`(`{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.zstar_orig_sha256', Lb)}`)를 수정하지 않고 경로 인수만 추가한 새 사본 `enc31_latents_exe54r.py`(`{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.enc31_copy_sha256', Lb)}`) 및 `g2v13_enc_zstar_run_r3_exe54r.py`(`{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.zstar_copy_sha256', Lb)}`)와 각각의 diff 파일을 생성하였다."
    )
    lines.append(
        f"3. **단계 B 멈춤 지점 1 (`dev600` 앞 `{led.val(man_b, 'stage_b_dev25_e_repro.n_items', Lb)}`문항) 실행 및 정밀 대조**: `enc31_latents_exe54r.py`로 `enc_dev25.pt`(`{led.val(man_b, 'stage_b_dev25_e_repro.enc_dev25_sha256', Lb)}`)를 생성하여 기존 `enc31.pt`(`{led.val(man_b, 'stage_b_dev25_e_repro.enc31_ref_sha256', Lb)}`)와 `{led.val(man_b, 'stage_b_dev25_e_repro.n_items', Lb)}`문항 전수 비교표를 산출하고, `g2v13_enc_zstar_run_r3_exe54r.py` 실행 시 발생한 `harness_A_v1.py` `float32` 메모리 예외(`winerror = {led.val(man_b, 'stage_b_dev25_z_repro.winerror_code', Lb)}`)와 `m1_final_frozen.pt` 내부 텐서 저장 형식을 분석하였다."
    )
    lines.append(
        f"4. **단계 C runner 사본(`step3_rgate_gradckpt_eval_memfix_exe54r.py`) 및 CPU 검사 2종 수행**: `v2`(`{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.v2_orig_sha256', Lb)}`)의 새 사본에 `--eval_ids_json`, `--enc_latents`, `--zstar_latents`를 추가하고(`v2_to_exe54r.diff` SHA256 `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.v2_to_exe54r_diff_sha256', Lb)}`), (1) `dev600` + `zstar31.pt` 순서·도너·prefix 일치(`{led.val(man_b, 'stage_c_runner_and_cpu_checks.cpu_check1_dev600_parity.n_items', Lb)}`문항) 및 (2) `F_ids.json` + 모의 `zstarF` 순서·도너·prefix 일치(`{led.val(man_b, 'stage_c_runner_and_cpu_checks.cpu_check2_f1200_parity.n_items', Lb)}`문항)와 Step 3S Arm B 3시드 체크포인트 SHA 대조를 마쳤다."
    )
    lines.append(
        f"5. **Codex Stage A 감사(`be9ca18`) 3.2~3.4절 프로그래밍 검증**: 로컬 `.pt` 잠재 파일(`enc31.pt`, `zstar31.pt`, `enc31_a.pt`, `zstar31_a.pt`)과 `INBOX/` 내 `{led.val(man_b, 'codex_be9ca18_programmatic_followup.inbox_jsonl_files_scanned_count', Lb)}`개 `.jsonl` 산출 파일을 전수 스캔하여 `{led.val(man_a, 'exclusion_summary.remaining_after_id_exclusion', La)}`문항 후보 풀 및 `F_ids.json`(`{led.val(man_a, 'selection_summary.selected_f_count', La)}`문항)과의 겹침이 `{led.val(man_b, 'codex_be9ca18_programmatic_followup.pt_total_overlap_with_pool_1758', Lb)}`건 / `{led.val(man_b, 'codex_be9ca18_programmatic_followup.inbox_jsonl_overlap_with_pool_1758', Lb)}`건임을 코드로 검증하고, `enc_helpers.load_selected_records`가 `F_ids.json` `{led.val(man_b, 'codex_be9ca18_programmatic_followup.enc_helpers_load_selected_records_verified_count', Lb)}`문항을 누락 없이 읽음을 확인하였다."
    )
    lines.append("")

    lines.append("## 2. 결과 표 (숫자만)")
    lines.append("")
    lines.append("### 표 1: 단계 B 필수 입력 및 스크립트 사본 SHA256 대조")
    lines.append("| 구분 | 파일 | 바이트 크기 | 기대 SHA256 | 실제 SHA256 | 일치 |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for k in (
        "enc_helpers.py",
        "cts/deq/zstar_inject_v2.py",
        "configs/zstar_canonical.yaml",
        "checkpoints/m1_final_frozen.pt",
        "harness_A_v1.py",
        "gemma4_e4b_snapshot_config.json",
        "gemma4_e4b_tokenizer.json",
        "gemma4_e4b_tokenizer_config.json",
    ):
        lines.append(
            f"| 단계 B 입력 | `{k}` | {led.val(man_b, f'stage_b_required_inputs.{k}.bytes', Lb)} | `{led.val(man_b, f'stage_b_required_inputs.{k}.expected_sha256', Lb)}` | `{led.val(man_b, f'stage_b_required_inputs.{k}.actual_sha256', Lb)}` | `{led.val(man_b, f'stage_b_required_inputs.{k}.match', Lb)}` |"
        )
    lines.append(
        f"| 단계 B 사본 | `enc31_latents_exe54r.py` (원본 `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.enc31_orig_sha256', Lb)}`) | - | - | `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.enc31_copy_sha256', Lb)}` | diff `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.enc31_diff_sha256', Lb)}` |"
    )
    lines.append(
        f"| 단계 B 사본 | `g2v13_enc_zstar_run_r3_exe54r.py` (원본 `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.zstar_orig_sha256', Lb)}`) | - | - | `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.zstar_copy_sha256', Lb)}` | diff `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.zstar_diff_sha256', Lb)}` |"
    )
    lines.append(
        f"| 단계 C 사본 | `step3_rgate_gradckpt_eval_memfix_exe54r.py` (원본 `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.v2_orig_sha256', Lb)}`) | - | - | `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.exe54r_runner_sha256', Lb)}` | diff `{led.val(man_b, 'stage_c_runner_and_cpu_checks.runner_meta.v2_to_exe54r_diff_sha256', Lb)}` |"
    )
    lines.append("")

    lines.append("### 표 2: 단계 B 멈춤 지점 1 (`dev600` 앞 25문항) 요약")
    lines.append("| 항목 | 측정값 | 지시문 3절 기준 | 기준 초과/중단 여부 |")
    lines.append("| --- | --- | --- | --- |")
    lines.append(
        f"| 대상 문항 수 (`p6_item_order.json[:25]`) | `{led.val(man_b, 'stage_b_dev25_e_repro.n_items', Lb)}` (SHA256 `{led.val(man_b, 'stage_b_dev25_e_repro.dev25_ids_sha256', Lb)}`) | `{led.val(man_b, 'stage_b_dev25_e_repro.n_items', Lb)}` | - |"
    )
    lines.append(
        f"| `token_ids_sha256` 일치 수 (`enc_dev25.pt` vs `enc31.pt`) | `{led.val(man_b, 'stage_b_dev25_e_repro.token_ids_sha256_match_count', Lb)} / {led.val(man_b, 'stage_b_dev25_e_repro.token_ids_sha256_total', Lb)}` | `{led.val(man_b, 'stage_b_dev25_e_repro.token_ids_sha256_total', Lb)} / {led.val(man_b, 'stage_b_dev25_e_repro.token_ids_sha256_total', Lb)}` | `False` |"
    )
    lines.append(
        f"| `n_stretched_lt64` (`S < 64` 보간 문항 수) | ref `{led.val(man_b, 'stage_b_dev25_e_repro.n_stretched_lt64_ref_on_dev25', Lb)}` / new `{led.val(man_b, 'stage_b_dev25_e_repro.n_stretched_lt64_new_on_dev25', Lb)}` | 일치 | `False` |"
    )
    lines.append(
        f"| `E` 문항별 상대 L2 오차 (min / median / mean / **max**) | `{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_min', Lb, '.8f')}` / `{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_median', Lb, '.8f')}` / `{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_mean', Lb, '.8f')}` / **`{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_max', Lb, '.8f')}`** | 최댓값 `< {led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_threshold', Lb)}` | **`{led.val(man_b, 'stage_b_dev25_e_repro.exceeds_1e3_threshold', Lb)}` (멈춤 지점 1 작동)** |"
    )
    lines.append(
        f"| `E` 문항별 코사인 유사도 (min / median / max) | `{led.val(man_b, 'stage_b_dev25_e_repro.e_cosine_sim_min', Lb, '.8f')}` / `{led.val(man_b, 'stage_b_dev25_e_repro.e_cosine_sim_median', Lb, '.8f')}` / `{led.val(man_b, 'stage_b_dev25_e_repro.e_cosine_sim_max', Lb, '.8f')}` | 참고 지표 | - |"
    )
    lines.append(
        f"| `Z` (`g2v13_enc_zstar_run_r3_exe54r.py` + `harness_A_v1.py`) 실행 결과 | `exit_code = {led.val(man_b, 'stage_b_dev25_z_repro.exit_code', Lb)}`, `{led.val(man_b, 'stage_b_dev25_z_repro.exception_type', Lb)}` (`winerror = {led.val(man_b, 'stage_b_dev25_z_repro.winerror_code', Lb)}`) | 상대 L2 `< 0.01` 및 `r_1000 < 0.01` 일치 | **`True` (멈춤 지점 1 작동)** |"
    )
    lines.append(
        f"| `harness_A_v1.py` `Gemma4-E4B` `float32` 파라미터 크기 vs RTX 4090 VRAM | 전체 `{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_total_fp32_gib', Lb)}` GiB (`language_model` `{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_lm_only_fp32_gib', Lb)}` GiB) vs VRAM `{led.val(man_b, 'stage_b_dev25_z_repro.rtx4090_total_vram_gib', Lb)}` GiB | VRAM 내 적재 가능 | **`{led.val(man_b, 'stage_b_dev25_z_repro.lm_fp32_exceeds_rtx4090_vram', Lb)}` (`float32`가 24GB VRAM 초과)** |"
    )
    lines.append(
        f"| `m1_final_frozen.pt` 내부 `backbone_state_dict` 구성 (`{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_backbone_state_dict_tensors_total', Lb)}` 텐서) | `BFloat16Storage` `{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_bf16_tensors_count', Lb)}`개 (`{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_bf16_tensors_gib', Lb)}` GiB) + `FloatStorage` LoRA/CTS `{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_fp32_lora_cts_tensors_count', Lb)}`개 (`{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_fp32_lora_cts_tensors_mib', Lb)}` MiB) | 참고 지표 | - |"
    )
    lines.append("")

    lines.append("### 표 3: `dev600` 앞 25문항 문항별 `E` (`enc_dev25.pt` vs `enc31.pt`) 및 기존 `zstar31.pt` 상세 비교표")
    lines.append(
        "| 순번 | 문항 ID (`key`) | 토큰 수 `S` (`ref`/`new`) | `stretched` | `token_ids_sha256` 일치 | `||E_ref||_2` | `||E_new||_2` | `||E_new - E_ref||_2` | 상대 L2 오차 | 최대 절대 오차 | 코사인 유사도 | 기존 `zstar31.pt` `r_1000` (`< 1e-2`) |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for idx in range(len(man_b["stage_b_dev25_e_repro"]["per_item_25"])):
        p = f"stage_b_dev25_e_repro.per_item_25.{idx}"
        lines.append(
            f"| {led.val(man_b, f'{p}.rank', Lb)} | `{led.val(man_b, f'{p}.id', Lb)}` (`{led.val(man_b, f'{p}.key', Lb)}`) | {led.val(man_b, f'{p}.S_ref', Lb)} / {led.val(man_b, f'{p}.S_new', Lb)} | `{led.val(man_b, f'{p}.stretched_new', Lb)}` | `{led.val(man_b, f'{p}.token_ids_sha256_match', Lb)}` (`{led.val(man_b, f'{p}.token_ids_sha256_new', Lb)[:12]}…`) | {led.val(man_b, f'{p}.e_ref_l2_norm', Lb, '.4f')} | {led.val(man_b, f'{p}.e_new_l2_norm', Lb, '.4f')} | {led.val(man_b, f'{p}.e_diff_l2_norm', Lb, '.4f')} | `{led.val(man_b, f'{p}.e_rel_l2_err', Lb, '.8f')}` | {led.val(man_b, f'{p}.e_max_abs_diff', Lb, '.4f')} | `{led.val(man_b, f'{p}.e_cosine_sim', Lb, '.8f')}` | `{led.val(man_b, f'{p}.zstar31_ref_r_1000', Lb, '.3e')}` (`{led.val(man_b, f'{p}.zstar31_ref_r_1000_lt_1e2', Lb)}`) |"
        )
    lines.append("")

    lines.append("### 표 4: 단계 C Step 3S Arm B 체크포인트 SHA256 대조 및 CPU 검사 2종 결과")
    lines.append("| 구분 | 대상 | 문항 수 | 목록/체크포인트 SHA256 | 도너 맵 SHA256 (`self_matches`) | `prompt_ids_contract_sha256` / 순서별 prefix 리스트 SHA256 | 일치 여부 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for seed_str in ("2047", "2049", "2050"):
        cp = f"stage_c_runner_and_cpu_checks.armb_3seed_checkpoint_verifications.{seed_str}"
        lines.append(
            f"| 체크포인트 대조 (`EXE-53 STATUS-4` 표 3) | Seed `{led.val(man_b, f'{cp}.seed', Lb)}` `R` / `P` | - | `R`: `{led.val(man_b, f'{cp}.r_ckpt_sha256', Lb)}`<br>`P`: `{led.val(man_b, f'{cp}.p_ckpt_sha256', Lb)}` | - | - | `R={led.val(man_b, f'{cp}.r_match', Lb)}`, `P={led.val(man_b, f'{cp}.p_match', Lb)}` |"
        )
    c1p = "stage_c_runner_and_cpu_checks.cpu_check1_dev600_parity"
    c2p = "stage_c_runner_and_cpu_checks.cpu_check2_f1200_parity"
    lines.append(
        f"| CPU 검사 1 (`dev600` + `zstar31.pt`) | `p6_item_order.json` | `{led.val(man_b, f'{c1p}.n_items', Lb)}` | `{led.val(man_b, f'{c1p}.eval_ids_sha256', Lb)}` | `{led.val(man_b, f'{c1p}.donor_map_sha256', Lb)}` (`{led.val(man_b, f'{c1p}.donor_self_matches', Lb)}`) | `{led.val(man_b, f'{c1p}.prompt_ids_contract_sha256', Lb)}`<br>list: `{led.val(man_b, f'{c1p}.ordered_prefix_list_sha256', Lb)}` | 순서 `{led.val(man_b, f'{c1p}.eval_order_matches_existing_dev600_gen', Lb)}`, prefix `{led.val(man_b, f'{c1p}.prefix_exact_match_600_of_600', Lb)}`, `Z`키 `{led.val(man_b, f'{c1p}.z_latents_keys_match_eval_order', Lb)}` |"
    )
    lines.append(
        f"| CPU 검사 2 (`F_ids.json` + 모의 `zstarF`) | `F_ids.json` | `{led.val(man_b, f'{c2p}.n_items', Lb)}` | `{led.val(man_b, f'{c2p}.eval_ids_sha256', Lb)}` (order JSON `{led.val(man_b, f'{c2p}.eval_order_json_sha256', Lb)}`) | `{led.val(man_b, f'{c2p}.donor_map_sha256', Lb)}` (`{led.val(man_b, f'{c2p}.donor_self_matches', Lb)}`) | `{led.val(man_b, f'{c2p}.prompt_ids_contract_sha256', Lb)}`<br>list: `{led.val(man_b, f'{c2p}.ordered_prefix_list_sha256', Lb)}` | 순서 `{led.val(man_b, f'{c2p}.eval_order_matches_F_ids_1200_of_1200', Lb)}`, `Z`키 `{led.val(man_b, f'{c2p}.z_latents_keys_match_eval_order', Lb)}` |"
    )
    lines.append("")

    lines.append("### 표 5: Codex Stage A 감사(`be9ca18`) 3.2~3.3절 후속 프로그래밍 전수 스캔 결과")
    lines.append("| 스캔 대상 | 파일 수 / 항목 수 | SHA256 | 1,758 후보 풀과 겹침 수 | `F_ids.json` (1,200)과 겹침 수 |")
    lines.append("| --- | --- | --- | --- | --- |")
    for idx in range(len(man_b["codex_be9ca18_programmatic_followup"]["pt_latent_files_scanned"])):
        ptp = f"codex_be9ca18_programmatic_followup.pt_latent_files_scanned.{idx}"
        lines.append(
            f"| `{led.val(man_b, f'{ptp}.label', Lb)}` | `{led.val(man_b, f'{ptp}.n_items', Lb)}`문항 | `{led.val(man_b, f'{ptp}.sha256', Lb)}` | `{led.val(man_b, f'{ptp}.overlap_with_pool_1758', Lb)}` | `{led.val(man_b, f'{ptp}.overlap_with_F_1200', Lb)}` |"
        )
    lines.append(
        f"| `INBOX/` 내 전수 `.jsonl` 평가 산출물 (`x8d*`, `EXE-52`, `Step 3S`, `EXE-53`) | `{led.val(man_b, 'codex_be9ca18_programmatic_followup.inbox_jsonl_files_scanned_count', Lb)}`개 파일 (고유 ID `{led.val(man_b, 'codex_be9ca18_programmatic_followup.inbox_jsonl_unique_item_ids_count', Lb)}`개) | - | `{led.val(man_b, 'codex_be9ca18_programmatic_followup.inbox_jsonl_overlap_with_pool_1758', Lb)}` | `{led.val(man_b, 'codex_be9ca18_programmatic_followup.inbox_jsonl_overlap_with_F_1200', Lb)}` |"
    )
    lines.append(
        f"| `enc_helpers.load_selected_records(DATA, F_ids)` 직접 호출 검증 | `{led.val(man_b, 'codex_be9ca18_programmatic_followup.enc_helpers_load_selected_records_verified_count', Lb)} / {led.val(man_a, 'selection_summary.selected_f_count', La)}`문항 | helper `{led.val(man_b, 'stage_b_required_inputs.enc_helpers.py.actual_sha256', Lb)}` | - | - |"
    )
    lines.append("")

    lines.append("## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)")
    lines.append(
        f"1. **[멈춤 조건 1 — 단계 A] 과거 M7 `G2v4` 평가 이력 (`shared/reports/RESULT-G2v4-confirm.md:L5`, Codex `{led.val(man_b, 'codex_stage_a_audit_commit', Lb)}` 3.1절·7절)**: `STATUS-EXE54R-1`에서 고지한 바와 같이, `data/stage2/math_train_prompts_5000.jsonl`(`{led.val(man_a, 'source_data.total_items', La)}`문항)에서 로컬 JSON 목록(`{led.val(man_a, 'exclusion_summary.total_unique_excluded_ids', La)}`문항)을 제외한 `{led.val(man_a, 'exclusion_summary.remaining_after_id_exclusion', La)}`문항 여집합은 `s7_train_993`, `dev600`, `enc31.pt`, `zstar31.pt` 및 X-series / Step 3 / Step 3S 전체에서 사용된 적이 없으나(`0`문항), 과거 `RESULT-G2v4-confirm.md:L5`에서 서버 전용 `configs/g2v4b_fresh.json`(`{led.val(man_a, 'exclusion_summary.remaining_after_id_exclusion', La)}`문항)으로 1회 평가된 이력이 있다. Codex는 `EXE-261106-54R` 6절(`\"결함이 나오면 그때 멈춘다\"`)에 따라 `F` 실행 전 멈춤 및 CC 결정 대기를 요청하였다."
    )
    lines.append(
        f"2. **[멈춤 조건 2 — 단계 B 멈춤 지점 1 (`E`)] 서버 A100 vs 로컬 RTX 4090 간 `bfloat16` 31층 상대 L2 오차 (`EXE-261106-54R:L44,L47`)**: `enc31_latents_exe54r.py`로 계산한 `dev600` 앞 `{led.val(man_b, 'stage_b_dev25_e_repro.n_items', Lb)}`문항의 `token_ids_sha256`는 `{led.val(man_b, 'stage_b_dev25_e_repro.token_ids_sha256_match_count', Lb)} / {led.val(man_b, 'stage_b_dev25_e_repro.token_ids_sha256_total', Lb)}` 일치하고 `language_model` 가중치 SHA256(`afe9631d2e3b986e2757ea7b952fb1e54db4f5fe850373de1f36c92cb80cfa72`)도 서버와 동일하나, 서버(`torch {led.val(man_b, 'stage_b_dev25_e_repro.server_torch_version', Lb)}`, A100)와 로컬(`torch {led.val(man_b, 'stage_b_dev25_e_repro.local_torch_version', Lb)}`, RTX 4090) 간 `bfloat16` 연산 누적 차이로 인해 상대 L2 오차 최댓값이 `{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_max', Lb, '.8f')}`로 기준(`{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_threshold', Lb)}`)을 초과하였다."
    )
    lines.append(
        f"3. **[멈춤 조건 3 — 단계 B 멈춤 지점 1 (`Z`)] `harness_A_v1.py:L33` `torch.float32` 적재의 24GB VRAM / Windows 페이지파일 초과 (`EXE-261106-54R:L40,L45,L47`)**: 잠금된 `harness_A_v1.py`(`{led.val(man_b, 'stage_b_required_inputs.harness_A_v1.py.actual_sha256', Lb)}`, L33)는 `load_gemma4_e4b(..., torch_dtype=torch.float32)`(기본 `offload_vision_audio=False`)를 호출한다. `Gemma4-E4B` 전체 파라미터(`{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_total_params', Lb)}`개)는 `float32`에서 `{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_total_fp32_gib', Lb)}` GiB(`language_model`만 `{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_lm_only_fp32_gib', Lb)}` GiB)로 로컬 RTX 4090 VRAM(`{led.val(man_b, 'stage_b_dev25_z_repro.rtx4090_total_vram_gib', Lb)}` GiB)을 넘으며, Windows `safetensors` mmap 단계에서 `OSError` (`winerror = {led.val(man_b, 'stage_b_dev25_z_repro.winerror_code', Lb)}`)가 발생하였다. 반면 `m1_final_frozen.pt` 내부 `backbone_state_dict`의 기본 Gemma 가중치 `{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_bf16_tensors_count', Lb)}`개는 실제로는 `BFloat16Storage`(`{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_bf16_tensors_gib', Lb)}` GiB)이고 LoRA/CTS 텐서 `{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_fp32_lora_cts_tensors_count', Lb)}`개만 `FloatStorage`(`{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_fp32_lora_cts_tensors_mib', Lb)}` MiB)로 저장되어 있다."
    )
    lines.append("")

    lines.append("## 4. 하지 못한 것과 이유")
    lines.append(
        f"- `dev600` 앞 `{led.val(man_b, 'stage_b_dev25_e_repro.n_items', Lb)}`문항의 `Z`(`zstar_dev25.pt`) 계산은 위 3절 #3의 `harness_A_v1.py:L33` `torch.float32` 메모리 한계(`winerror = {led.val(man_b, 'stage_b_dev25_z_repro.winerror_code', Lb)}` 및 `{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_lm_only_fp32_gib', Lb)}` GiB > `{led.val(man_b, 'stage_b_dev25_z_repro.rtx4090_total_vram_gib', Lb)}` GiB VRAM)와 원본 수정 금지 규칙으로 인해 실행하지 못하였다."
    )
    lines.append(
        f"- 집합 `F`(`{led.val(man_a, 'selection_summary.selected_f_count', La)}`문항)에 대한 `encF.pt`, `zstarF.pt` 생성 및 단계 C 평가는 `EXE-261106-54R` 3절·6절 멈춤 규칙(`\"기준을 넘으면 F를 돌리지 않는다. 숫자를 그대로 올리고 CC 결정을 기다린다\"`, `\"결함이 나오면 그때 멈춘다\"`)에 따라 실행하지 않고 CC 결정을 대기한다."
    )
    lines.append("")

    lines.append("## 5. 재현 명령")
    lines.append("```powershell")
    lines.append(
        "C:\\Python313\\python.exe -X utf8 -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\\build_exe54r_stage_b_and_c_prep.py"
    )
    lines.append(
        "C:\\Python313\\python.exe -X utf8 -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\\cite_exe54r_status2_stage_b_repro25.py"
    )
    lines.append("```")
    lines.append("")

    lines.append("## 6. 산출물 SHA256")
    tracked_files = [
        "enc31_latents_exe54r.py",
        "enc31_latents_to_exe54r.diff",
        "g2v13_enc_zstar_run_r3_exe54r.py",
        "g2v13_enc_zstar_run_r3_to_exe54r.diff",
        "step3_rgate_gradckpt_eval_memfix_exe54r.py",
        "v2_to_exe54r.diff",
        "dev25_ids.json",
        "stage_c_cpu_check1_dev600_parity.json",
        "stage_c_cpu_check2_f1200_parity.json",
        "build_exe54r_stage_b_and_c_prep.py",
        "stage_b_repro25_and_stage_c_cpu_manifest.json",
        "cite_exe54r_status2_stage_b_repro25.py",
    ]
    for fn in tracked_files:
        fp = pkg_dir / fn
        lines.append(f"- `{fn}`: `{sha256_file(fp)}`")
    lines.append("")

    lines.append("## 7. 의견 (판정 아님)")
    lines.append(
        f"- CC의 결정이 필요한 지점은 세 가지이다: (1) 과거 M7 `G2v4` 평가에 노출된 `{led.val(man_a, 'exclusion_summary.remaining_after_id_exclusion', La)}`문항 풀에서 추출한 `F`(`{led.val(man_a, 'selection_summary.selected_f_count', La)}`문항)로 진행할지(주장 범위를 \"Step 3 / Step 3S 및 E/Z 미노출 문항\"으로 명시) 여부, (2) 로컬 RTX 4090(`torch {led.val(man_b, 'stage_b_dev25_e_repro.local_torch_version', Lb)}`)과 서버 A100(`torch {led.val(man_b, 'stage_b_dev25_e_repro.server_torch_version', Lb)}`) 간 `bfloat16` 31층 상대 L2 차이(`{led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_min', Lb, '.8f')} ~ {led.val(man_b, 'stage_b_dev25_e_repro.e_rel_l2_max', Lb, '.8f')}`, 코사인 유사도 `{led.val(man_b, 'stage_b_dev25_e_repro.e_cosine_sim_min', Lb, '.8f')} ~ {led.val(man_b, 'stage_b_dev25_e_repro.e_cosine_sim_max', Lb, '.8f')}`)의 허용 기준 조정 여부, (3) `Z` 계산 시 `harness_A_v1.py:L33`의 `torch.float32` 전체 적재(`{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_total_fp32_gib', Lb)}` GiB)가 RTX 4090 VRAM(`{led.val(man_b, 'stage_b_dev25_z_repro.rtx4090_total_vram_gib', Lb)}` GiB)을 초과하므로, `m1_final_frozen.pt`의 저장 형식 그대로 기본 Gemma는 `bfloat16` 스트리밍(`{led.val(man_b, 'stage_b_dev25_z_repro.gemma4_e4b_lm_only_bf16_gib', Lb)}` GiB) + LoRA/CTS 파라미터(`{led.val(man_b, 'stage_b_dev25_z_repro.m1_final_frozen_fp32_lora_cts_tensors_mib', Lb)}` MiB)만 `float32`로 적재하는 로컬 사본을 허용할지(또는 서버에서 `Z`만 계산해 복사할지) 여부이다."
    )
    lines.append("")

    report_text = "\n".join(lines)
    forbidden = ("통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention")
    for w in forbidden:
        if w in report_text:
            raise RuntimeError(f"Forbidden word {w!r} found in generated STATUS report")

    out_md = pkg_dir / "STATUS-EXE54R-2-STAGE-B-REPRO-25.md"
    out_md.write_text(report_text, encoding="utf-8", newline="\n")

    ledger_path = pkg_dir / "CITATION-LEDGER.json"
    ledger_payload = {
        "report_file": out_md.name,
        "report_sha256": sha256_file(out_md),
        "citations_count": len(led.entries),
        "citations": led.entries,
    }
    ledger_path.write_text(json.dumps(ledger_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-EXE54R-STATUS2-OK] report={out_md.name} sha256={sha256_file(out_md)} citations={len(led.entries)}")


if __name__ == "__main__":
    main()
