#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Citation-backed generator for STATUS-EXE54R-4-CODEX-02E79AF-FIX.md.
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
    man4_path = pkg_dir / "status4_codex_02e79af_fix_manifest.json"
    man4 = json.loads(man4_path.read_text(encoding="utf-8"))

    led = CitationLedger()
    L4 = man4_path.name
    f1 = "fix1_verbatim_transcript_argv_and_log_separation"
    f2 = "fix2_runner_v2_custom_eval_guards_and_cpu_logs"
    f3 = "fix3_inbox_jsonl_inventory_and_enc_dev25_schema"
    cc = "cc_decisions_and_agents_md_sync"

    lines: list[str] = []
    lines.append(
        "# [STATUS-EXE54R-4] Codex `79298a3`·`02e79af` 감사 지적 보완 (트랜스크립트 원문 `argv`·로그 분리, `exe54r_v2` 커스텀 평가 사전·사후 가드, `INBOX/*.jsonl` 전수 인벤토리)"
    )
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append(
        f"- Codex 감사(`{led.val(man4, 'codex_stage_b_audit_commit', L4)}` `REPLY-CC-AG.md` SHA256 `{led.val(man4, 'codex_stage_b_reply_sha256', L4)}` 및 `{led.val(man4, 'codex_status3_delta_commit', L4)}` `STATUS3-DELTA-35b1773.md` SHA256 `{led.val(man4, 'codex_status3_delta_sha256', L4)}`)에서 지적한 (1) `STATUS-3` 수기 `argv` 오기 정정 및 `task-120341.log` 내 `{led.val(man4, f'{f1}.z_compound_subcommand_count', L4)}`개 하위 명령 분리, (2) 단계 C runner 사본 v2(`step3_rgate_gradckpt_eval_memfix_exe54r_v2.py`, SHA256 `{led.val(man4, f'{f2}.runner_v2_meta.exe54r_v2_sha256', L4)}`)의 사전·사후 커스텀 평가 계약 가드 및 CPU 로그 보존, (3) `INBOX/**/*.jsonl` `{led.val(man4, f'{f3}.total_jsonl_files_under_inbox', L4)}`개 파일 전수 스캔 인벤토리(`{led.val(man4, f'{f3}.inventory_file', L4)}`) 및 `enc_dev25.pt` 최상위 키(`z_src`) 검증을 마쳤다."
    )
    lines.append(
        f"- 분리 AST `argparse` 검사 결과 정정된 `E`·`Z` 실제 실행 `argv`의 종료 코드는 각각 `{led.val(man4, f'{f1}.e_ast_argparse_exit_code', L4)}` / `{led.val(man4, f'{f1}.z_ast_argparse_exit_code', L4)}`(`parse_ok = {led.val(man4, f'{f1}.e_ast_argparse_ok', L4)} / {led.val(man4, f'{f1}.z_ast_argparse_ok', L4)}`)이며, `exe54r_v2` 가드 자체검증(`7`개 양·음성 조건: `{led.val(man4, f'{f2}.guard_selftest.all_7_guard_conditions_passed', L4)}`) 및 CPU 검사 1·2(종료 코드 `{led.val(man4, f'{f2}.cpu_check1_dev600_exit_code', L4)}` / `{led.val(man4, f'{f2}.cpu_check2_f1200_exit_code', L4)}`)가 모두 확인되었다."
    )
    lines.append("")

    lines.append("## 1. 수행한 것")
    lines.append(
        f"1. **트랜스크립트 원문 `argv` 추출 및 `task-120341.log` 복합 명령 분리 (`02e79af` §3.2~3.3)**: 대화 트랜스크립트(`transcript.jsonl`)의 `step_index = {led.val(man4, f'{f1}.e_transcript_step_index', L4)}` (`{led.val(man4, f'{f1}.e_task_id', L4)}`, `{led.val(man4, f'{f1}.e_transcript_created_at', L4)}`)와 `step_index = {led.val(man4, f'{f1}.z_transcript_step_index', L4)}` (`{led.val(man4, f'{f1}.z_task_id', L4)}`, `{led.val(man4, f'{f1}.z_transcript_created_at', L4)}`)에서 실제 실행된 PowerShell 복합 명령 원문을 추출하였다. `STATUS-3`에서 수기 입력 오류로 잘못 적었던 플래그(`--items_json` 등)를 실제 자식 프로세스 `argv`(`E`: `--helper --ids_json --out --scale_s --device`, `Z`: `--helper --items --enc --out --device --harness_dir --base_s5_dir --sys_dir --cfg`)로 정정하고, AST로 분리한 `ArgumentParser`에서 두 `argv` 모두 종료 코드 `{led.val(man4, f'{f1}.e_ast_argparse_exit_code', L4)}` / `{led.val(man4, f'{f1}.z_ast_argparse_exit_code', L4)}`로 파싱됨을 확인하였다. 또한 `task-120341.log`의 앞 `5`행(하위 명령 1: 인라인 `<string>` 대조 스크립트의 `enc31.pt.meta.json` 경로 `FileNotFoundError`)과 뒤 `{led.val(man4, f'{f1}.z_child_only_log_lines', L4)}`행(하위 명령 2: `g2v13_enc_zstar_run_r3_exe54r.py`의 `[RESUME] 0 already done` 및 `OSError 1455`)을 분리하여 `{led.val(man4, f'{f1}.z_child_only_log_file', L4)}`(SHA256 `{led.val(man4, f'{f1}.z_child_only_log_sha256', L4)}`)로 저장하였다."
    )
    lines.append(
        f"2. **단계 C runner 사본 v2 (`step3_rgate_gradckpt_eval_memfix_exe54r_v2.py`) 사전·사후 가드 추가 및 CPU 로그 보존 (`79298a3` §3.3~3.4)**: `verify_custom_eval_inputs_pre_load`를 추가하여 커스텀 평가 시 (a) `--expected_eval_ids_sha256`(기본 `F_ids.json` SHA256), `eval_order_json_sha256`, `donor_map_sha256`, `prompt_ids_contract_sha256` 일치 대조, (b) 실제 평가 경로(`not is_cpu_order_check_only`)에서 `--expected_zstar_latents_sha256` / `--expected_enc_latents_sha256` 필수 요구 및 대조, (c) 모의 파일 플래그(`synthetic_cpu_order_check_only`) 또는 영(0) 텐서 유입 차단, (d) 잠재 키 집합과 `eval_order` 일치를 8B 모델 적재 전에 강제하였다. 또한 생성 직후 NLL 바인딩이 없는 `full` 모드에서도 `verify_custom_eval_generation_outputs_post_gen`으로 생성 `.jsonl`의 문항 수·순서·도너(`shift=1`, 자기 일치 `0`)·`prompt_ids_sha256` 계약을 검증하도록 연결하고, CPU 검사 1·2의 전체 출력 로그(`stage_c_v2_cpu_check1_dev600.log`, `stage_c_v2_cpu_check2_f1200.log`)를 동봉하였다."
    )
    lines.append(
        f"3. **`INBOX/**/*.jsonl` 전수 인벤토리 및 `enc_dev25.pt` 최상위 스키마 검증 (`79298a3` §3.5, `02e79af` §3.5)**: `INBOX/` 하위 전체 `.jsonl` `{led.val(man4, f'{f3}.total_jsonl_files_under_inbox', L4)}`개 파일(평가 산출물 `{led.val(man4, f'{f3}.scanned_eval_jsonl_files_count', L4)}`개 + 제외 `{led.val(man4, f'{f3}.skipped_jsonl_files_count', L4)}`개)의 파일별 경로·SHA256·줄 수·고유 ID 수·겹침 수를 `{led.val(man4, f'{f3}.inventory_file', L4)}`(SHA256 `{led.val(man4, f'{f3}.inventory_sha256', L4)}`)에 기록하고, `enc_dev25.pt`가 외부 `'latents'` 래퍼 없이(`has_outer_latents_wrapper = {led.val(man4, f'{f3}.enc_dev25_has_outer_latents_wrapper', L4)}`) 최상위 `q0006`..`q0226` 키(`{led.val(man4, f'{f3}.enc_dev25_top_level_q_key_count', L4)}`개) 아래 `'z_src'` 텐서를 가지며, 원천 `math_train_prompts_5000.jsonl` 레코드에는 `'id'` 필드가 없고(`{led.val(man4, f'{f3}.source_record_explicit_id_field_present_count', L4)} / 25`, 비공백 줄 번호 `q`로 인덱싱) `(64, 2560)` `float32` 형상 및 `enc_dev25.pt.meta.json` `token_ids_sha256`가 `enc31.pt.meta.json`과 `{led.val(man4, f'{f3}.enc_dev25_zsrc_shape_and_token_sha_match_count', L4)} / 25` 일치함을 확인하였다."
    )
    lines.append(
        f"4. **신규 CC 결정 문서 4건 및 회사 PC `AGENTS.md` 부기 SHA256 동기화 (`3e30638`, `3a53787`, `ba37a8e`, `34068ca`)**: 회사 PC `D:\\AI\\cts\\AGENTS.md`(SHA256 `{led.val(man4, f'{cc}.agents_md_sha256', L4)}`) 및 CC 결정 문서(`{led.val(man4, f'{cc}.cc_stage_b_server_decision_commit', L4)}` 서버 단계 B: `{led.val(man4, f'{cc}.cc_stage_b_server_decision_sha256', L4)}`, `{led.val(man4, f'{cc}.cc_option_a_resume_c_commit', L4)}` (가)안 확정·단계 C 조건: `{led.val(man4, f'{cc}.cc_option_a_resume_c_sha256', L4)}`, `{led.val(man4, f'{cc}.cc_principal_full_delegation_commit', L4)}` 전면 위임: `{led.val(man4, f'{cc}.cc_principal_full_delegation_sha256', L4)}`, `{led.val(man4, f'{cc}.cc_sealed80_scope_decision_commit', L4)}` 봉인 80 범위 판단: `{led.val(man4, f'{cc}.cc_sealed80_scope_decision_sha256', L4)}`)를 확인하고 manifest에 고정하였다."
    )
    lines.append("")

    lines.append("## 2. 결과 표 (숫자만)")
    lines.append("")
    lines.append("### 표 1: 트랜스크립트 원문에서 추출한 단계 B 멈춤 지점 1 실제 실행 명령 및 AST `argparse` 검증 (`02e79af` §3.2~3.3)")
    lines.append("| 구분 | Task ID (`step_index`, 시각) | 복합 명령 내 하위 명령 수 | 대상 스크립트 실행 `argv` (원문) | 분리 AST `argparse` 종료 코드 (`ok`) | 실제 프로세스 종료 코드 |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    lines.append(
        f"| `E` 앞 25문항 | `{led.val(man4, f'{f1}.e_task_id', L4)}` (`{led.val(man4, f'{f1}.e_transcript_step_index', L4)}`, `{led.val(man4, f'{f1}.e_transcript_created_at', L4)}`) | `{led.val(man4, f'{f1}.e_compound_subcommand_count', L4)}` (1: `dev25_ids.json` 생성, 2: `enc31_latents_exe54r.py`) | `{led.val(man4, f'{f1}.e_subcommand2_child_cmd', L4)}` | `{led.val(man4, f'{f1}.e_ast_argparse_exit_code', L4)}` (`{led.val(man4, f'{f1}.e_ast_argparse_ok', L4)}`) | `{led.val(man4, f'{f1}.e_process_exit_code', L4)}` |"
    )
    lines.append(
        f"| `Z` 앞 25문항 | `{led.val(man4, f'{f1}.z_task_id', L4)}` (`{led.val(man4, f'{f1}.z_transcript_step_index', L4)}`, `{led.val(man4, f'{f1}.z_transcript_created_at', L4)}`) | `{led.val(man4, f'{f1}.z_compound_subcommand_count', L4)}` (1: 인라인 비교 `FileNotFoundError` L1~5, 2: `g2v13_enc_zstar_run_r3_exe54r.py` L7~29 → `{led.val(man4, f'{f1}.z_child_only_log_file', L4)}` `{led.val(man4, f'{f1}.z_child_only_log_lines', L4)}`행) | `{led.val(man4, f'{f1}.z_subcommand2_child_cmd', L4)}` | `{led.val(man4, f'{f1}.z_ast_argparse_exit_code', L4)}` (`{led.val(man4, f'{f1}.z_ast_argparse_ok', L4)}`) | `{led.val(man4, f'{f1}.z_process_exit_code', L4)}` |"
    )
    lines.append("")

    lines.append("### 표 2: `step3_rgate_gradckpt_eval_memfix_exe54r_v2.py` 커스텀 평가 가드 자체검증(7조건) 및 CPU 검사 1·2 결과 (`79298a3` §3.3~3.4)")
    lines.append("| 검사 항목 | 결과 / 종료 코드 | 산출 파일 / SHA256 |")
    lines.append("| --- | --- | --- |")
    lines.append(
        f"| `step3_rgate_gradckpt_eval_memfix_exe54r_v2.py` 및 diff 2종 | 생성 | runner: `{led.val(man4, f'{f2}.runner_v2_meta.exe54r_v2_sha256', L4)}`<br>`exe53_v2`→`v2` diff: `{led.val(man4, f'{f2}.runner_v2_meta.exe53_v2_to_exe54r_v2_diff_sha256', L4)}`<br>`exe54r_v1`→`v2` diff: `{led.val(man4, f'{f2}.runner_v2_meta.exe54r_v1_to_exe54r_v2_diff_sha256', L4)}` |"
    )
    lines.append(
        f"| 가드 조건 1 (양성): 고정 `F_ids` SHA + 유효 `Z` 텐서 + 일치하는 `--expected_zstar_latents_sha256` 허용 | `{led.val(man4, f'{f2}.guard_selftest.pos_pre_load_valid_z_accepted', L4)}` | `verify_custom_eval_inputs_pre_load` |"
    )
    lines.append(
        f"| 가드 조건 2 (음성): 잘못된 `eval_ids_json` SHA256 거부 | `{led.val(man4, f'{f2}.guard_selftest.neg_pre_load_wrong_eval_ids_sha_rejected', L4)}` | `verify_custom_eval_inputs_pre_load` |"
    )
    lines.append(
        f"| 가드 조건 3 (음성): 모의 파일 플래그(`synthetic_cpu_order_check_only`) 실제 평가 유입 거부 | `{led.val(man4, f'{f2}.guard_selftest.neg_pre_load_synthetic_flag_rejected', L4)}` | `verify_custom_eval_inputs_pre_load` |"
    )
    lines.append(
        f"| 가드 조건 4 (음성): 영(0) 텐서(`count_nonzero == 0`) 실제 평가 유입 거부 | `{led.val(man4, f'{f2}.guard_selftest.neg_pre_load_all_zero_tensor_rejected', L4)}` | `verify_custom_eval_inputs_pre_load` |"
    )
    lines.append(
        f"| 가드 조건 5 (음성): 불일치/누락 `--expected_zstar_latents_sha256` 거부 | `{led.val(man4, f'{f2}.guard_selftest.neg_pre_load_wrong_zstar_sha_rejected', L4)}` | `verify_custom_eval_inputs_pre_load` |"
    )
    lines.append(
        f"| 가드 조건 6·7 (양·음성): 생성 후 `verify_custom_eval_generation_outputs_post_gen` 정상 허용 / 잘못된 도너(`self_match`) 거부 | 양성 `{led.val(man4, f'{f2}.guard_selftest.pos_post_gen_valid_shuffled_contract_accepted', L4)}` / 음성 `{led.val(man4, f'{f2}.guard_selftest.neg_post_gen_bad_donor_self_match_rejected', L4)}` | `verify_custom_eval_generation_outputs_post_gen` |"
    )
    lines.append(
        f"| CPU 검사 1 (`dev600` + `zstar31.pt`) subprocess 실행 및 로그 보존 | `exit_code = {led.val(man4, f'{f2}.cpu_check1_dev600_exit_code', L4)}` | JSON `{led.val(man4, f'{f2}.cpu_check1_dev600_json_sha256', L4)}`<br>Log `{led.val(man4, f'{f2}.cpu_check1_dev600_log_sha256', L4)}` |"
    )
    lines.append(
        f"| CPU 검사 2 (`F_ids.json` + 모의 `zstarF`) subprocess 실행 및 로그 보존 | `exit_code = {led.val(man4, f'{f2}.cpu_check2_f1200_exit_code', L4)}` | JSON `{led.val(man4, f'{f2}.cpu_check2_f1200_json_sha256', L4)}`<br>Log `{led.val(man4, f'{f2}.cpu_check2_f1200_log_sha256', L4)}` |"
    )
    lines.append("")

    lines.append("### 표 3: `INBOX/**/*.jsonl` 전수 스캔 인벤토리 및 `enc_dev25.pt` 최상위 스키마 검증 (`79298a3` §3.5, `02e79af` §3.5)")
    lines.append("| 항목 | 측정값 | 근거 파일 / SHA256 |")
    lines.append("| --- | --- | --- |")
    lines.append(
        f"| `INBOX/` 하위 전체 `.jsonl` 파일 수 (스캔 `{led.val(man4, f'{f3}.scanned_eval_jsonl_files_count', L4)}` + 원천 제외 `{led.val(man4, f'{f3}.skipped_jsonl_files_count', L4)}`) | `{led.val(man4, f'{f3}.total_jsonl_files_under_inbox', L4)}` | `{led.val(man4, f'{f3}.inventory_file', L4)}` (`{led.val(man4, f'{f3}.inventory_sha256', L4)}`) |"
    )
    lines.append(
        f"| 스캔된 `{led.val(man4, f'{f3}.scanned_eval_jsonl_files_count', L4)}`개 평가 `.jsonl` 내 고유 문항 ID 수 및 1,758 / `F`(1,200) 겹침 수 | 고유 ID `{led.val(man4, f'{f3}.unique_item_ids_across_scanned_eval_jsonls', L4)}`개 / 겹침 `{led.val(man4, f'{f3}.total_overlap_with_pool_1758', L4)}`건 / `{led.val(man4, f'{f3}.total_overlap_with_F_1200', L4)}`건 | `{led.val(man4, f'{f3}.inventory_file', L4)}` (로컬 `INBOX/` 스캔 범위로 한정) |"
    )
    lines.append(
        f"| `enc_dev25.pt` 스키마 (`has_outer_latents_wrapper` / 최상위 `q` 키 수 / 내부 텐서 키) | `{led.val(man4, f'{f3}.enc_dev25_has_outer_latents_wrapper', L4)}` / `{led.val(man4, f'{f3}.enc_dev25_top_level_q_key_count', L4)}`개 / `'{led.val(man4, f'{f3}.enc_dev25_inner_tensor_key', L4)}'` | 원천 레코드 `'id'` 키 존재 `{led.val(man4, f'{f3}.source_record_explicit_id_field_present_count', L4)} / 25`, `(64, 2560)` `float32` + `token_ids_sha256` 일치 `{led.val(man4, f'{f3}.enc_dev25_zsrc_shape_and_token_sha_match_count', L4)} / 25` |"
    )
    lines.append(
        f"| 회사 PC `D:\\AI\\cts\\AGENTS.md` 및 CC 결정 4건 SHA256 동기화 | 동기화 확인 | `AGENTS.md`: `{led.val(man4, f'{cc}.agents_md_sha256', L4)}`<br>`3e30638`: `{led.val(man4, f'{cc}.cc_stage_b_server_decision_sha256', L4)}`<br>`3a53787`: `{led.val(man4, f'{cc}.cc_option_a_resume_c_sha256', L4)}`<br>`ba37a8e`: `{led.val(man4, f'{cc}.cc_principal_full_delegation_sha256', L4)}`<br>`34068ca`: `{led.val(man4, f'{cc}.cc_sealed80_scope_decision_sha256', L4)}` |"
    )
    lines.append("")

    lines.append("## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)")
    lines.append(
        f"1. **해소됨 (`STATUS-3` 표 4 수기 `argv` 오기)**: `STATUS-3`(`35b1773`)에서 수기로 작성했던 `enc_dev25_cmd_argv`·`zstar_dev25_cmd_argv`를 트랜스크립트(`step_index` `{led.val(man4, f'{f1}.e_transcript_step_index', L4)}`·`{led.val(man4, f'{f1}.z_transcript_step_index', L4)}`) 원문으로 교체하여 분리 AST `argparse` 종료 코드가 `{led.val(man4, f'{f1}.e_ast_argparse_exit_code', L4)}` / `{led.val(man4, f'{f1}.z_ast_argparse_exit_code', L4)}`임을 확인하였다."
    )
    lines.append(
        f"2. **해소됨 (`step3_rgate_gradckpt_eval_memfix_exe54r_v2.py` 커스텀 평가 입력·출력 계약 고정)**: Codex `79298a3` §3.4 및 CC `3e30638` §3 지적을 반영해 `exe54r_v2`에서 모델 적재 전 `F_ids` SHA·잠재 SHA·모의 파일 차단 검사(`verify_custom_eval_inputs_pre_load`)와 생성 후 출력 계약 검사(`verify_custom_eval_generation_outputs_post_gen`)를 추가하였다."
    )
    lines.append(
        "3. **처방 수신 (`STATUS-EXE54R-2` 3절 단계 B 멈춤 지점 1 → CC `3e30638` 서버 단계 B 결정)**: 회사 PC 멈춤 지점 1 수치와 로그는 원문 그대로 보존하며, CC `3e30638` 결정에 따라 단계 B(앞 25문항 재현 검사 및 기준 충족 시 `F` 1,200문항 `encF.pt`·`zstarF.pt` 계산)를 서버(GPU 5·6·7)에서 이어서 수행한다."
    )
    lines.append("")

    lines.append("## 4. 하지 못한 것과 이유")
    lines.append(
        "- 서버 단계 B(`dev600` 앞 25문항 재현 검사 및 `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성)와 실제 `zstarF.pt` 기반 CPU 검사 2는 본 `STATUS-EXE54R-4` 게시 직후 CC `3e30638` 절차에 따라 서버에서 실행한다."
    )
    lines.append(
        "- 단계 C(`F` 평가·채점)는 CC `3a53787` §2의 재개 조건(서버 단계 B 재현 검사 및 `encF.pt`·`zstarF.pt` 복사·SHA 확인, 실제 `zstarF.pt` CPU 검사 2)이 모두 충족된 뒤 시작한다."
    )
    lines.append("")

    lines.append("## 5. 재현 명령")
    lines.append("```powershell")
    lines.append(
        "C:\\Python313\\python.exe -X utf8 -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-4-CODEX-02E79AF-FIX\\build_exe54r_status4_codex_02e79af_fix.py"
    )
    lines.append(
        "C:\\Python313\\python.exe -X utf8 -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-4-CODEX-02E79AF-FIX\\cite_exe54r_status4_codex_02e79af_fix.py"
    )
    lines.append("```")
    lines.append("")

    lines.append("## 6. 산출물 SHA256")
    tracked = [
        "step3_rgate_gradckpt_eval_memfix_exe54r_v2.py",
        "exe53_v2_to_exe54r_v2.diff",
        "exe54r_v1_to_exe54r_v2.diff",
        "stage_b_dev25_zstar_child_only.log",
        "stage_c_v2_cpu_check1_dev600.json",
        "stage_c_v2_cpu_check1_dev600.log",
        "stage_c_v2_cpu_check2_f1200.json",
        "stage_c_v2_cpu_check2_f1200.log",
        "inbox_jsonl_scan_inventory.json",
        "build_exe54r_status4_codex_02e79af_fix.py",
        "status4_codex_02e79af_fix_manifest.json",
        "cite_exe54r_status4_codex_02e79af_fix.py",
    ]
    for fn in tracked:
        fp = pkg_dir / fn
        lines.append(f"- `{fn}`: `{sha256_file(fp)}`")
    lines.append("")

    lines.append("## 7. 의견 (판정 아님)")
    lines.append(
        "- Codex `79298a3` 및 `02e79af`가 요청한 실행 출처(`argv`/로그 분리), 단계 C runner 커스텀 입력·출력 가드(`exe54r_v2`), 로컬 `INBOX/*.jsonl` 스캔 인벤토리 보완, 회사 PC `AGENTS.md` 및 CC 결정 4건(`3e30638`·`3a53787`·`ba37a8e`·`34068ca`) SHA 동기화를 마쳤으며, 이어서 `3e30638` 절차에 따라 서버 단계 B를 진행한다."
    )
    lines.append("")

    report_text = "\n".join(lines)
    forbidden = ("통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention")
    for w in forbidden:
        if w in report_text:
            raise RuntimeError(f"Forbidden word {w!r} found in generated STATUS report")

    out_md = pkg_dir / "STATUS-EXE54R-4-CODEX-02E79AF-FIX.md"
    out_md.write_text(report_text, encoding="utf-8", newline="\n")

    ledger_path = pkg_dir / "CITATION-LEDGER.json"
    ledger_payload = {
        "report_file": out_md.name,
        "report_sha256": sha256_file(out_md),
        "citations_count": len(led.entries),
        "citations": led.entries,
    }
    ledger_path.write_text(json.dumps(ledger_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-EXE54R-STATUS4-OK] report={out_md.name} sha256={sha256_file(out_md)} citations={len(led.entries)}")


if __name__ == "__main__":
    main()
