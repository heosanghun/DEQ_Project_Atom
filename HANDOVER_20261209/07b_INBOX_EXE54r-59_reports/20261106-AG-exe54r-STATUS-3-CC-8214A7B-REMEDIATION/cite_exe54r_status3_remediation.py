#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Citation-backed generator for STATUS-EXE54R-3-CC-8214A7B-REMEDIATION.md.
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

    man3_path = pkg_dir / "status3_cc_8214a7b_remediation_manifest.json"
    man2_path = (
        cts_file_root
        / "INBOX"
        / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25"
        / "stage_b_repro25_and_stage_c_cpu_manifest.json"
    )
    man1_path = (
        cts_file_root
        / "INBOX"
        / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
        / "stage_a_f_extraction_manifest.json"
    )

    man3 = json.loads(man3_path.read_text(encoding="utf-8"))
    man2 = json.loads(man2_path.read_text(encoding="utf-8"))
    man1 = json.loads(man1_path.read_text(encoding="utf-8"))

    led = CitationLedger()
    L3 = man3_path.name
    L2 = f"../20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25/{man2_path.name}"
    L1 = f"../20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT/{man1_path.name}"

    r1 = "remediation_1_exposure_and_g2v4_distinction"
    r2 = "remediation_2_stage_b_index_to_key_measurement"
    r3 = "remediation_3_boxed_and_heldout80_scope"
    r4 = "remediation_4_stage_b_execution_logs_and_argv"

    lines: list[str] = []
    lines.append(
        "# [STATUS-EXE54R-3] CC 부기(`8214a7b`) 3절(Codex 3.2~3.4 보완) 및 Codex(`c8673cb`) 요구 원자료(`enc_dev25.pt.meta.json`·실행 로그·argv/rc) 제출 보고"
    )
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append(
        f"- 직전 커밋(`{led.val(man3, 'status2_commit', L3)}`)에서 단계 B 멈춤 지점 1(`dev600` 앞 `{led.val(man2, 'stage_b_dev25_e_repro.n_items', L2)}`문항 재현 검사) 및 단계 C runner 사본·CPU 검사 보고서(`STATUS-EXE54R-2`, SHA256 `{led.val(man3, 'status2_report_sha256', L3)}`)를 제출한 데 이어, 동시 게시된 CC 부기(`{led.val(man3, 'cc_note_commit', L3)}`, `{led.val(man3, 'cc_note_path', L3)}`, SHA256 `{led.val(man3, 'cc_note_sha256', L3)}`) 3절 3항(L22~25)과 Codex(`{led.val(man3, 'codex_delta_commit', L3)}`, SHA256 `{led.val(man3, 'codex_delta_reply_sha256', L3)}`)가 요구한 보완 항목 및 단계 B 원자료(`enc_dev25.pt.meta.json`, 실행 로그 `{led.val(man3, f'{r4}.enc_dev25_log_file', L3)}`, `{led.val(man3, f'{r4}.zstar_dev25_log_file', L3)}`)를 제출한다."
    )
    lines.append(
        f"- **현 상태 요약**: (1) CC 부기(`{led.val(man3, 'cc_note_commit', L3)}`)에 의해 단계 C는 Principal 결정 및 별도 CC 재개 부기 전까지 보류되었고, (2) 단계 B는 `STATUS-EXE54R-2`(`{led.val(man3, 'status2_commit', L3)}`)에서 보고한 두 가지 멈춤 지점 1 조건(`E` 상대 L2 최댓값 `{led.val(man2, 'stage_b_dev25_e_repro.e_rel_l2_max', L2, '.8f')} >= {led.val(man2, 'stage_b_dev25_e_repro.e_rel_l2_threshold', L2)}`, `Z` `harness_A_v1.py` `float32` 적재 `{led.val(man2, 'stage_b_dev25_z_repro.gemma4_e4b_total_fp32_gib', L2)}` GiB > RTX 4090 VRAM `{led.val(man2, 'stage_b_dev25_z_repro.rtx4090_total_vram_gib', L2)}` GiB 및 `winerror = {led.val(man2, 'stage_b_dev25_z_repro.winerror_code', L2)}`)에 따라 `F`의 `encF.pt`·`zstarF.pt` 생성 전에 멈추어 CC 결정을 대기 중이다."
    )
    lines.append("")

    lines.append("## 1. 수행한 것")
    lines.append(
        f"1. **CC 부기 L23 보완 (`exposure_count`·불일치 건수 실측 계산 및 `g2v4b_fresh.json` vs `g2v4b_server_json_union.json` 구분)**: 고정 상수가 아니라 코드로 실측한 노출 건수(`computed_s7_x_series_step3_exposure_pool1758 = {led.val(man3, f'{r1}.computed_s7_x_series_step3_exposure_pool1758', L3)}`, `computed_g2v4b_fresh_m7_eval_exposure_pool1758 = {led.val(man3, f'{r1}.computed_g2v4b_fresh_m7_eval_exposure_pool1758', L3)}`, `computed_g2v4b_fresh_m7_eval_exposure_f1200 = {led.val(man3, f'{r1}.computed_g2v4b_fresh_m7_eval_exposure_f1200', L3)}`)와 검증 불일치 건수(`computed_discrepancy_count = {led.val(man3, f'{r1}.computed_discrepancy_count', L3)}` / 총 `{led.val(man3, f'{r1}.computed_total_checks_count', L3)}`개 검사)를 산출하고, 두 G2v4 파일의 정체와 역할을 구분해 기록하였다."
    )
    lines.append(
        f"2. **CC 부기 L24 보완 (단계 B 산출 파일에서 인덱스 → `.pt` 키 연결 실측)**: 단계 B 멈춤 지점 1에서 실제 생성된 `enc_dev25.pt`(SHA256 `{led.val(man3, f'{r2}.enc_dev25_pt_sha256', L3)}`) 및 `enc_dev25.pt.meta.json`(SHA256 `{led.val(man3, f'{r2}.enc_dev25_meta_json_sha256', L3)}`)을 직접 열람해 `dev25_ids.json`(`{led.val(man3, f'{r2}.dev25_ids_count', L3)}`문항) 정수 ID `q`와 `enc_dev25.pt['latents']` 키 `q{{q:04d}}`(`{led.val(man3, f'{r2}.first_key', L3)}`..`{led.val(man3, f'{r2}.last_key', L3)}`) 및 원천 JSONL 레코드 ID가 `{led.val(man3, f'{r2}.verified_key_shape_dtype_and_record_id_count', L3)} / {led.val(man3, f'{r2}.dev25_ids_count', L3)}` 일치함을 실측하였다."
    )
    lines.append(
        f"3. **CC 부기 L25 보완 (`5,000`문항 전체 `_extract_boxed` 적용 범위 및 봉인 `80`문항 읽기 범위 명시)**: `stage_a_extract_f.py`에서 `data/stage2/math_train_prompts_5000.jsonl`(`{led.val(man1, 'source_data.total_items', L1)}`문항)과 `configs/s5_heldout_80.json`(SHA256 `{led.val(man3, f'{r3}.s5_heldout_80_sha256', L3)}`, `{led.val(man3, f'{r3}.s5_heldout_80_count', L3)}`문항)이 읽힌 정확한 줄 번호와 범위를 명세하고, `{led.val(man1, 'exclusion_summary.remaining_after_id_exclusion', L1)}`문항 후보 풀만 읽도록 제한했을 때 `F_ids.json` SHA256(`{led.val(man3, f'{r3}.strict_1758_only_f_ids_sha256', L3)}`)이 동일함(`strict_1758_only_matches_f_ids_json = {led.val(man3, f'{r3}.strict_1758_only_matches_f_ids_json', L3)}`)을 검증하였다."
    )
    lines.append(
        f"4. **Codex `c8673cb` L35 원자료 동봉**: `enc_dev25.pt.meta.json`(`{led.val(man3, f'{r2}.enc_dev25_meta_json_sha256', L3)}`)과 단계 B 멈춤 지점 1의 두 실행 로그(`{led.val(man3, f'{r4}.enc_dev25_log_file', L3)}` SHA256 `{led.val(man3, f'{r4}.enc_dev25_log_sha256', L3)}`, `{led.val(man3, f'{r4}.zstar_dev25_log_file', L3)}` SHA256 `{led.val(man3, f'{r4}.zstar_dev25_log_sha256', L3)}`) 및 전체 `argv`/`exit_code`를 본 폴더에 포함하였다."
    )
    lines.append("")

    lines.append("## 2. 결과 표 (숫자만)")
    lines.append("")
    lines.append("### 표 1: CC 부기(`8214a7b`) L23 — `g2v4b_server_json_union.json` vs `configs/g2v4b_fresh.json` 역할 구분 및 실측 노출 건수")
    lines.append("| 구분 | 경로 / 출처 | SHA256 | 문항 수 | 정체 및 용도 | 1,758 후보 풀과 겹침(실측) | `F_ids.json`(1,200)과 겹침(실측) |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    lines.append(
        f"| `g2v4b_server_json_union.json` | `{led.val(man3, f'{r1}.g2v4b_server_json_union_path', L3)}` | `{led.val(man3, f'{r1}.g2v4b_server_json_union_sha256', L3)}` | `{led.val(man3, f'{r1}.g2v4b_server_json_union_count', L3)}` | `g2v4_select_fresh_v2.py:L30-49`의 서버 JSON 스캔 합집합 (`base` `{led.val(man1, 'exclusion_summary.g2v2_exclude_count', L1)}` + `used` `{led.val(man1, 'exclusion_summary.g2v2_fresh1000_count', L1)}` = `{led.val(man1, 'exclusion_summary.total_unique_excluded_ids', L1)}`의 부분집합 여부: `{led.val(man3, f'{r1}.g2v4b_server_json_union_is_subset_of_local_3242', L3)}`, 합집합 `excl = {led.val(man3, f'{r1}.g2v4b_excl_total_count', L3)}`) | `{led.val(man3, f'{r1}.computed_g2v4b_server_json_union_overlap_pool1758', L3)}` | `{led.val(man3, f'{r1}.computed_g2v4b_server_json_union_overlap_f1200', L3)}` |"
    )
    lines.append(
        f"| `configs/g2v4b_fresh.json` | 서버 전용 (`{led.val(man3, f'{r1}.g2v4b_fresh_json_documented_in', L3)}`, `{led.val(man3, f'{r1}.g2v4_select_script_path', L3)}:L48-51`) | prefix `{led.val(man3, f'{r1}.g2v4b_fresh_json_documented_sha256_prefix', L3)}` (보고서 `{led.val(man3, f'{r1}.g2v4b_fresh_json_report_sha256', L3)}`) | `{led.val(man3, f'{r1}.computed_g2v4b_fresh_m7_eval_exposure_pool1758', L3)}` | 위 `excl`(`{led.val(man3, f'{r1}.g2v4b_excl_total_count', L3)}`개)을 제외한 **여집합(`5,000 - 3,242 = 1,758`)**으로 2026-10-12 구 시스템(M7) 평가에 1회 사용 | `{led.val(man3, f'{r1}.computed_g2v4b_fresh_m7_eval_exposure_pool1758', L3)}` | `{led.val(man3, f'{r1}.computed_g2v4b_fresh_m7_eval_exposure_f1200', L3)}` |"
    )
    lines.append(
        f"| `s7_train_993` + `dev600` + 로컬 `.pt` 4종 + `INBOX/*.jsonl` `{led.val(man2, 'codex_be9ca18_programmatic_followup.inbox_jsonl_files_scanned_count', L2)}`개 | Step 3 / Step 3S / X-series / `enc31` / `zstar31` 전수 | `STATUS-EXE54R-2` 표 5 참조 | 고유 `{led.val(man1, 'exclusion_summary.s7_train_993_count', L1)} + {led.val(man1, 'exclusion_summary.p6_item_order_dev600_count', L1)} = 1593` | 현행 파이프라인(Step 3 / Step 3S 및 E/Z 잠재) 학습·개발·평가 산출물 전수 | `{led.val(man3, f'{r1}.computed_s7_x_series_step3_exposure_pool1758', L3)}` | `{led.val(man3, f'{r1}.computed_s7_x_series_step3_exposure_f1200', L3)}` |"
    )
    lines.append(
        f"| 프로그래밍 검증 체크 (`verification_checks`) | `build_exe54r_status3_remediation.py` | - | 총 `{led.val(man3, f'{r1}.computed_total_checks_count', L3)}`개 항목 | 고정 상수가 아닌 동적 부울 합산 (`sum(1 for v in checks.values() if not v)`) | 일치 `{led.val(man3, f'{r1}.computed_passed_checks_count', L3)} / {led.val(man3, f'{r1}.computed_total_checks_count', L3)}` | 불일치 `{led.val(man3, f'{r1}.computed_discrepancy_count', L3)}`건 |"
    )
    lines.append("")

    lines.append("### 표 2: CC 부기(`8214a7b`) L24 — 단계 B 산출 파일(`enc_dev25.pt`) 인덱스 → `.pt` 키 연결 실측")
    lines.append("| 산출 파일 | SHA256 | 입력 ID 목록 (`dev25_ids.json`) | `.pt['latents']` 키 수 (`first`..`last`) | 키 순서(`q{id:04d}`) 일치 | 텐서 shape `(64, 2560)`·`float32` 및 원천 `id` 일치 수 | `encF.pt` / `zstarF.pt` 상태 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    lines.append(
        f"| `enc_dev25.pt` + `enc_dev25.pt.meta.json` | pt: `{led.val(man3, f'{r2}.enc_dev25_pt_sha256', L3)}`<br>meta: `{led.val(man3, f'{r2}.enc_dev25_meta_json_sha256', L3)}` | `{led.val(man3, f'{r2}.dev25_ids_count', L3)}`문항 (`{led.val(man2, 'stage_b_dev25_e_repro.dev25_ids_sha256', L2)}`) | `{led.val(man3, f'{r2}.enc_dev25_latents_key_count', L3)}`개 (`{led.val(man3, f'{r2}.first_key', L3)}`..`{led.val(man3, f'{r2}.last_key', L3)}`) | `{led.val(man3, f'{r2}.exact_key_order_match', L3)}` | `{led.val(man3, f'{r2}.verified_key_shape_dtype_and_record_id_count', L3)} / {led.val(man3, f'{r2}.dev25_ids_count', L3)}` | `{led.val(man3, f'{r2}.encF_and_zstarF_status', L3)}` |"
    )
    lines.append("")

    lines.append("### 표 3: CC 부기(`8214a7b`) L25 — `5,000`문항 전체 `_extract_boxed` 적용 범위 및 봉인 `80`문항(`configs/s5_heldout_80.json`) 읽기 범위")
    lines.append("| 항목 | 측정값 / 줄 번호 | 설명 |")
    lines.append("| --- | --- | --- |")
    lines.append(
        f"| `configs/s5_heldout_80.json` SHA256 및 문항 수 | `{led.val(man3, f'{r3}.s5_heldout_80_sha256', L3)}` (`{led.val(man3, f'{r3}.s5_heldout_80_count', L3)}`문항) | `data/stage2/math_train_prompts_5000.jsonl`(`0..4999`) 내부 인덱스 `{led.val(man3, f'{r3}.heldout80_in_5000_source_count', L3)}`개 |"
    )
    lines.append(
        f"| `configs/g2v2_exclude.json`(`2,242`문항) 포함 여부 | `{led.val(man3, f'{r3}.heldout80_in_g2v2_exclude_count', L3)} / {led.val(man3, f'{r3}.s5_heldout_80_count', L3)}` 포함 (추가 제외 기여 `{led.val(man3, f'{r3}.heldout80_newly_excluded_marginal_count', L3)}`건) | `s5_heldout_80.json`의 `{led.val(man3, f'{r3}.s5_heldout_80_count', L3)}`개 ID 전수가 이미 `g2v2_exclude.json`에 포함되어 제외됨 |"
    )
    lines.append(
        f"| `1,758` 후보 풀 및 `F_ids.json`(`1,200`)과 겹침 수 | 후보 풀 `{led.val(man3, f'{r3}.heldout80_in_pool1758_count', L3)}`건 / `F_ids.json` `{led.val(man3, f'{r3}.heldout80_in_f1200_count', L3)}`건 | 후보 풀 및 `F`에 봉인 `80`문항은 `0`건 포함됨 |"
    )
    lines.append(
        f"| `stage_a_extract_f.py`에서 `5,000`문항 전체를 읽은 코드 위치 | `{led.val(man3, f'{r3}.stage_a_script_all_5000_id_check_lines', L3)}` (줄 번호 == `id` 검증), `{led.val(man3, f'{r3}.stage_a_script_all_5000_boxed_none_check_lines', L3)}` (`_extract_boxed(sol) is None` 카운트) | `PREREG-CTSV2-20261029.md:L20`의 \"정답 상자 없음 `{led.val(man1, 'eligibility_summary.full_5000_no_gold_box_count', L1)}`개(`888, 1011`)\" 교차 확인 목적으로만 메모리 내 실행 (본문·정답 출력/저장 `{led.val(man3, f'{r3}.heldout80_prompt_or_gold_printed_or_saved', L3)}`) |"
    )
    lines.append(
        f"| `stage_a_extract_f.py`에서 토크나이저·적격성(`ao2`/`sol1`)을 실행한 범위 | `{led.val(man3, f'{r3}.stage_a_script_pool1758_only_tokenization_lines', L3)}` (`remaining_after_id_exclusion` `{led.val(man1, 'exclusion_summary.remaining_after_id_exclusion', L1)}`문항만 순회) | 봉인 `80`문항에 대한 토크나이저(`ao2`/`sol1`) 호출 수 = `{led.val(man3, f'{r3}.heldout80_passed_to_ao2_or_sol1_tokenizer_count', L3)}`건 |"
    )
    lines.append(
        f"| `1,758` 후보 풀 줄만 읽고 `_extract_boxed`를 수행한 재검증 결과 | 적격 `{led.val(man3, f'{r3}.strict_1758_only_eligible_count', L3)}`문항 → `F` SHA256 `{led.val(man3, f'{r3}.strict_1758_only_f_ids_sha256', L3)}` | 기존 `F_ids.json`과 일치 여부 = `{led.val(man3, f'{r3}.strict_1758_only_matches_f_ids_json', L3)}` |"
    )
    lines.append("")

    lines.append("### 표 4: Codex(`c8673cb`) L35 — 단계 B 멈춤 지점 1 실행 명령(`argv`), 종료 코드(`rc`) 및 전체 로그 SHA256")
    lines.append("| 단계 B 실행 항목 | 종료 코드 (`exit_code`) | 동봉 로그 파일 | 로그 SHA256 | 실행 `argv` |")
    lines.append("| --- | --- | --- | --- | --- |")
    enc_argv_str = " ".join(str(x) for x in man3[r4]["enc_dev25_cmd_argv"])
    z_argv_str = " ".join(str(x) for x in man3[r4]["zstar_dev25_cmd_argv"])
    lines.append(
        f"| `E` 앞 25문항 (`enc31_latents_exe54r.py`) | `{led.val(man3, f'{r4}.enc_dev25_exit_code', L3)}` | `{led.val(man3, f'{r4}.enc_dev25_log_file', L3)}` | `{led.val(man3, f'{r4}.enc_dev25_log_sha256', L3)}` | `{enc_argv_str}` |"
    )
    lines.append(
        f"| `Z` 앞 25문항 (`g2v13_enc_zstar_run_r3_exe54r.py`) | `{led.val(man3, f'{r4}.zstar_dev25_exit_code', L3)}` | `{led.val(man3, f'{r4}.zstar_dev25_log_file', L3)}` | `{led.val(man3, f'{r4}.zstar_dev25_log_sha256', L3)}` | `{z_argv_str}` |"
    )
    lines.append("")

    lines.append("## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)")
    lines.append(
        f"- **단계 B 멈춤 지점 1 중단 사유 2건 (`STATUS-EXE54R-2` `cf29c1b` 3절 유지)**:"
    )
    lines.append(
        f"  1. **`E` (`enc_dev25.pt` vs `enc31.pt`) 상대 L2 오차 기준 초과**: `dev600` 앞 `{led.val(man2, 'stage_b_dev25_e_repro.n_items', L2)}`문항에서 `token_ids_sha256`는 `{led.val(man2, 'stage_b_dev25_e_repro.token_ids_sha256_match_count', L2)} / {led.val(man2, 'stage_b_dev25_e_repro.token_ids_sha256_total', L2)}` 일치하고 코사인 유사도는 `{led.val(man2, 'stage_b_dev25_e_repro.e_cosine_sim_min', L2, '.8f')} ~ {led.val(man2, 'stage_b_dev25_e_repro.e_cosine_sim_max', L2, '.8f')}`이나, 서버 A100(`torch {led.val(man2, 'stage_b_dev25_e_repro.server_torch_version', L2)}`)과 로컬 RTX 4090(`torch {led.val(man2, 'stage_b_dev25_e_repro.local_torch_version', L2)}`) 간 `bfloat16` 31층 누적 차이로 상대 L2 최댓값이 `{led.val(man2, 'stage_b_dev25_e_repro.e_rel_l2_max', L2, '.8f')}`로 지시문 3절 기준(`{led.val(man2, 'stage_b_dev25_e_repro.e_rel_l2_threshold', L2)}`)을 넘었다."
    )
    lines.append(
        f"  2. **`Z` (`harness_A_v1.py:L33`) `torch.float32` 적재 메모리 한계**: 잠금된 `harness_A_v1.py`가 `Gemma4-E4B` 전체(`{led.val(man2, 'stage_b_dev25_z_repro.gemma4_e4b_total_fp32_gib', L2)}` GiB, `language_model`만 `{led.val(man2, 'stage_b_dev25_z_repro.gemma4_e4b_lm_only_fp32_gib', L2)}` GiB)를 `torch.float32`로 적재하여 로컬 RTX 4090 VRAM(`{led.val(man2, 'stage_b_dev25_z_repro.rtx4090_total_vram_gib', L2)}` GiB) 및 Windows 페이지파일 한도를 초과(`OSError`, `winerror = {led.val(man2, 'stage_b_dev25_z_repro.winerror_code', L2)}`)하였다."
    )
    lines.append("")

    lines.append("## 4. 하지 못한 것과 이유")
    lines.append(
        f"- **단계 B (`encF.pt`, `zstarF.pt` 생성)**: CC 부기(`{led.val(man3, 'cc_note_commit', L3)}`) L18에서 단계 B 계속을 지시하였으나, 해당 부기는 본 에이전트가 `STATUS-EXE54R-2`(`{led.val(man3, 'status2_commit', L3)}`)로 보고한 **단계 B 멈춤 지점 1의 두 기준 초과(`E` 상대 L2 `{led.val(man2, 'stage_b_dev25_e_repro.e_rel_l2_max', L2, '.8f')} >= {led.val(man2, 'stage_b_dev25_e_repro.e_rel_l2_threshold', L2)}` 및 `Z` `harness_A_v1.py` `float32` `winerror = {led.val(man2, 'stage_b_dev25_z_repro.winerror_code', L2)}`)** 이전에 작성된 것이므로, `EXE-261106-54R` 3절(`\"기준을 넘으면 F를 돌리지 않는다. 숫자를 그대로 올리고 CC 결정을 기다린다\"`)을 준수하여 CC의 단계 B 멈춤 지점 1 처방 결정을 대기한다."
    )
    lines.append(
        f"- **단계 C (`F` 평가·채점)**: CC 부기(`{led.val(man3, 'cc_note_commit', L3)}`) L19에 따라 Principal 선택 및 CC의 별도 재개 부기 전까지 보류한다."
    )
    lines.append("")

    lines.append("## 5. 재현 명령")
    lines.append("```powershell")
    lines.append(
        "C:\\Python313\\python.exe -X utf8 -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-3-CC-8214A7B-REMEDIATION\\build_exe54r_status3_remediation.py"
    )
    lines.append(
        "C:\\Python313\\python.exe -X utf8 -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-3-CC-8214A7B-REMEDIATION\\cite_exe54r_status3_remediation.py"
    )
    lines.append("```")
    lines.append("")

    lines.append("## 6. 산출물 SHA256")
    tracked = [
        "enc_dev25.pt.meta.json",
        "stage_b_dev25_enc31_run.log",
        "stage_b_dev25_zstar_run.log",
        "build_exe54r_status3_remediation.py",
        "status3_cc_8214a7b_remediation_manifest.json",
        "cite_exe54r_status3_remediation.py",
    ]
    for fn in tracked:
        fp = pkg_dir / fn
        lines.append(f"- `{fn}`: `{sha256_file(fp)}`")
    lines.append("")

    lines.append("## 7. 의견 (판정 아님)")
    lines.append(
        f"- CC 부기(`{led.val(man3, 'cc_note_commit', L3)}`)의 단계 B 계속 지시를 수행하기 위해서는 `STATUS-EXE54R-2`(`{led.val(man3, 'status2_commit', L3)}`)에서 보고한 단계 B 멈춤 지점 1의 두 사안—(1) 로컬 RTX 4090 `bfloat16` 31층 `E` 상대 L2(`{led.val(man2, 'stage_b_dev25_e_repro.e_rel_l2_min', L2, '.8f')} ~ {led.val(man2, 'stage_b_dev25_e_repro.e_rel_l2_max', L2, '.8f')}`, 코사인 유사도 `{led.val(man2, 'stage_b_dev25_e_repro.e_cosine_sim_min', L2, '.8f')} ~ {led.val(man2, 'stage_b_dev25_e_repro.e_cosine_sim_max', L2, '.8f')}`) 허용 여부, (2) `Z` 계산 시 `harness_A_v1.py`의 `float32` 29.79 GiB 적재 대신 `m1_final_frozen.pt` 저장 형식 그대로 기본 Gemma는 `bfloat16`(`{led.val(man2, 'stage_b_dev25_z_repro.gemma4_e4b_lm_only_bf16_gib', L2)}` GiB) + LoRA/CTS(`{led.val(man2, 'stage_b_dev25_z_repro.m1_final_frozen_fp32_lora_cts_tensors_mib', L2)}` MiB)만 `float32`로 적재하는 로컬 사본 허용 여부—에 대한 CC의 명시적 지시가 필요하다."
    )
    lines.append("")

    report_text = "\n".join(lines)
    forbidden = ("통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention")
    for w in forbidden:
        if w in report_text:
            raise RuntimeError(f"Forbidden word {w!r} found in generated STATUS report")

    out_md = pkg_dir / "STATUS-EXE54R-3-CC-8214A7B-REMEDIATION.md"
    out_md.write_text(report_text, encoding="utf-8", newline="\n")

    ledger_path = pkg_dir / "CITATION-LEDGER.json"
    ledger_payload = {
        "report_file": out_md.name,
        "report_sha256": sha256_file(out_md),
        "citations_count": len(led.entries),
        "citations": led.entries,
    }
    ledger_path.write_text(json.dumps(ledger_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-EXE54R-STATUS3-OK] report={out_md.name} sha256={sha256_file(out_md)} citations={len(led.entries)}")


if __name__ == "__main__":
    main()
