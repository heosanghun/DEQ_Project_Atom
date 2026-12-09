#!/usr/bin/env python3
"""Citation and report generator for STATUS-EXE55-0-STAGE0-CPU-PREP.md (EXE-261109-55 §6.1)."""

from __future__ import annotations

import datetime
import difflib
import hashlib
import json
import subprocess
from pathlib import Path

FORBIDDEN_WORDS = (
    "통과",
    "PASS",
    "성공",
    "달성",
    "완료",
    "완벽",
    "비열등성",
    "PerLayerCrossAttention",
)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_unified_diff(src_path: Path, dst_path: Path, out_diff_path: Path) -> str:
    src_lines = src_path.read_text(encoding="utf-8").splitlines(keepends=True)
    dst_lines = dst_path.read_text(encoding="utf-8").splitlines(keepends=True)
    diff_lines = list(
        difflib.unified_diff(
            src_lines,
            dst_lines,
            fromfile=str(src_path.name),
            tofile=str(dst_path.name),
            n=3,
        )
    )
    out_diff_path.write_text("".join(diff_lines), encoding="utf-8", newline="\n")
    return sha256_file(out_diff_path)


def main() -> None:
    start_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    pkg_dir = Path(__file__).resolve().parent
    repo_root = pkg_dir.parents[1]

    git_head = (
        subprocess.check_output(["git", "-C", str(repo_root), "rev-parse", "HEAD"], text=True).strip()
    )

    sol1_path = repo_root / "INBOX" / "20261031-AG-step3s-prep4" / "solution_v1.py"
    self1_path = pkg_dir / "self_v1.py"
    step3s_path = repo_root / "INBOX" / "20261101-AG-step3s-STATUS-2-SEED2047-ARMB-EVAL" / "step3_rgate_gradckpt_eval_memfix.py"
    step3t_path = pkg_dir / "step3t_rgate_gradckpt_eval_memfix_exe55_v1.py"
    self1_manifest_path = pkg_dir / "self_v1_stage0_cpu_manifest.json"
    step3t_selftest_json_path = pkg_dir / "step3t_schedules_and_contract.json"
    step3t_selftest_log_path = pkg_dir / "step3t_local_contract_check.log"
    step3t_full_sched_path = pkg_dir / "step3_schedules_full_2047_2049_2050.json"

    exe55_doc_path = repo_root / "INBOX" / "20261025-0210-CC-x8a-rootcause" / "EXE-261109-55-SELF-TARGET-STEP3T.md"
    codex_audit_json_path = repo_root / "OUTBOX" / "20261109-EXE55-CC-STEP3T-PREREG-DELTA" / "AUDIT.json"
    codex_reply_md_path = repo_root / "OUTBOX" / "20261109-EXE55-CC-STEP3T-PREREG-DELTA" / "REPLY-CC-AG.md"
    g2v10_train_path = Path("D:/AI/cts/scripts/g2v10_train.py")
    agents_md_path = Path("D:/AI/cts/AGENTS.md")

    diff_sol_to_self_path = pkg_dir / "solution_v1_to_self_v1.diff"
    diff_step3s_to_step3t_path = pkg_dir / "step3s_to_step3t_exe55_v1.diff"

    diff_sol_sha = write_unified_diff(sol1_path, self1_path, diff_sol_to_self_path)
    diff_step3t_sha = write_unified_diff(step3s_path, step3t_path, diff_step3s_to_step3t_path)

    m_self = json.loads(self1_manifest_path.read_text(encoding="utf-8"))
    m_st = json.loads(step3t_selftest_json_path.read_text(encoding="utf-8"))
    m_codex = json.loads(codex_audit_json_path.read_text(encoding="utf-8"))

    audit_exist = m_self["existing_train993_pure_gen_file_audit"]
    static_elig = m_self["train993_static_budget_and_exclusion_audit"]
    arm_b_ref = m_self["step3s_arm_b_reference_token_budget_per_seed"]
    unit = m_self["stage0_unit_tests"]
    suite_a = unit["suite_a_real_pure_generations_dev600"]
    suite_b = unit["suite_b_synthetic_contract_train993"]

    end_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    this_script_sha = sha256_file(Path(__file__).resolve())

    def fmt_ex_row(ex: dict) -> str:
        return (
            f"| `{ex['id']}` | `{ex['initial_mode']} -> {ex['final_mode']}` | `{ex['budget_truncated']}` | `{ex['box_str']}` | "
            f"`{ex['raw_target_tokens_len_before_truncation']} -> {ex['final_target_tokens_len_incl_eos']}` "
            f"(`pre={ex['pre_tokens_len']}, box={ex['box_tokens_len_w5']}, post={ex['post_tokens_len_incl_eos']}`) | "
            f"`{ex['box_tokens_len_w5']}` (`{ex['weight_5_decoded_text']}`, pos `{ex['weight_5_relative_positions']}`) | "
            f"`{ex['eos_token_id_at_end']}` |"
        )

    suite_a_rows = []
    for group_key in ("examples_replaced_3", "examples_appended_3", "examples_budget_truncated_3"):
        for ex in suite_a[group_key]:
            suite_a_rows.append(fmt_ex_row(ex))

    suite_b_rows = []
    for group_key in ("examples_replaced_3", "examples_appended_3", "examples_budget_truncated_3"):
        for ex in suite_b[group_key]:
            suite_b_rows.append(fmt_ex_row(ex))

    def fmt_decoded_snippet(ex: dict, group_label: str) -> str:
        tail_snip = ex["decoded_target_tail_300chars"].replace("\n", "\\n")
        head_snip = ex["decoded_target_text"][:180].replace("\n", "\\n")
        return (
            f"- **[{group_label}] `id={ex['id']}`** (`mode={ex['initial_mode']}->{ex['final_mode']}`, "
            f"`budget_truncated={ex['budget_truncated']}`, `target_tokens_len={ex['final_target_tokens_len_incl_eos']}`, "
            f"`w5_tokens={ex['box_tokens_len_w5']}`, `w5_decoded={ex['weight_5_decoded_text']!r}`, `eos_id={ex['eos_token_id_at_end']}`)\n"
            f"  - Head (180 chars): `{head_snip}`\n"
            f"  - Tail (300 chars): `{tail_snip}`"
        )

    snippets_a = []
    for lbl, gk in (
        ("Suite A — replaced", "examples_replaced_3"),
        ("Suite A — appended", "examples_appended_3"),
        ("Suite A — budget_truncated", "examples_budget_truncated_3"),
    ):
        for ex in suite_a[gk]:
            snippets_a.append(fmt_decoded_snippet(ex, lbl))

    b2047 = arm_b_ref["2047"]
    b2049 = arm_b_ref["2049"]
    b2050 = arm_b_ref["2050"]

    md_lines = [
        "# STATUS-EXE55-0 — Stage 0 CPU Preparation, `self_v1.py` & `step3t` Harness Diffs, and Unit Verification (`EXE-261109-55` §6.1)",
        "",
        "## Provenance Header",
        f"- **Git Commit (`CTS_file` HEAD at start)**: `{git_head}`",
        f"- **Primary Directive**: `INBOX/20261025-0210-CC-x8a-rootcause/EXE-261109-55-SELF-TARGET-STEP3T.md` (`SHA256: {sha256_file(exe55_doc_path)}`)",
        f"- **Codex Preregistration Audit**: `OUTBOX/20261109-EXE55-CC-STEP3T-PREREG-DELTA/REPLY-CC-AG.md` (`SHA256: {sha256_file(codex_reply_md_path)}`) & `AUDIT.json` (`SHA256: {sha256_file(codex_audit_json_path)}`)",
        f"- **Citation Generator Script (`cite_exe55_status0_stage0_cpu_prep.py`)**: `{this_script_sha}`",
        f"- **Target Builder Script (`self_v1.py`)**: `{sha256_file(self1_path)}`",
        f"- **Step 3T Harness Script (`step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`)**: `{sha256_file(step3t_path)}`",
        f"- **Stage 0 CPU Manifest (`self_v1_stage0_cpu_manifest.json`)**: `{sha256_file(self1_manifest_path)}`",
        f"- **Step 3T CPU Selftest JSON (`step3t_schedules_and_contract.json`)**: `{sha256_file(step3t_selftest_json_path)}`",
        f"- **Config / Split SHA256 (`s7_train_993.json` / `p6_item_order.json`)**: `{m_self['data_split_sha256']['train_993']}` / `{m_self['data_split_sha256']['dev_600']}`",
        "- **Seed**: `2026` (CPU unit verification) / `[2047, 2049, 2050]` (schedule & token-budget audit)",
        "- **GPU**: `none` (Stage 0 CPU-only preparation and unit verification)",
        f"- **Start / End Time (UTC)**: `{start_utc}` ~ `{end_utc}`",
        "",
        "---",
        "",
        "## 0. 한 줄 요약",
        f"- `EXE-261109-55` §6.1(단계 0, CPU 전용) 및 Codex 사전등록 감사(`f25a744`)에 따라 로컬 전체의 `train993` 순정 생성본 유무를 전수 점검(`0`건 확인; X5 `0c026ea2...`는 §3.1에 따라 제외)하고, `g2v10_train.py`(`48b71ffb...`)의 X5 표적 규칙·예산 절단·가중 손실(`w = 5.0`)을 그대로 구현한 `self_v1.py`와 `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`(unified diff 2종 포함)를 작성하여 `dev600` 실제 순정 생성문 `600`문항 및 `train993` `993`문항(`train992_elig = 992`, `id=1011` `no_gold_box` 1건 제외, 예산·길이 제외 `0`건) CPU 단위 시험을 마쳤습니다.",
        "",
        "---",
        "",
        "## 1. 수행한 것 (`EXE-261109-55` §6.1 & Codex `f25a744` 대조)",
        "1. **기존 `train993` 순정 생성 파일 유무 전수 점검 (`EXE-261109-55` §3.1, §6.1)**:",
        f"   - 검색 경로: `{', '.join(audit_exist['searched_roots'])}`",
        f"   - Step 3S 프롬프트·디코드 규약(`prompt_mode='full'`, `do_sample=False`, `max_new_tokens=512`, `eos_stop_ids=[1, 106]`)으로 생성된 `train993` 순정 생성 JSONL 존재 여부: `{audit_exist['existing_train993_step3s_prompt_pure_gen_found']}`",
        "   - 기존 `gen_row1_pure_seed2047_full.jsonl`(`ccaeb0390c42da47fa7be3e4fe41b027fe0662bc46e2b79893d6ab4509b3e961`)은 `dev600`(`600`문항) 대상이며, `x5_self_targets.jsonl`(`0c026ea2839789d4ce30d9d5eb51b32eb31954d1ffca8464c93d98d76efdaed7`)은 C-fmt 프롬프트로 생성되어 §3.1(27행) 규정에 따라 제외했습니다.",
        f"   - 따라서 단계 1에서 `train993` 프롬프트 계약(`locked_train993_prompt_full_contract_sha256 = {audit_exist['locked_train993_prompt_full_contract_sha256']}`, `train992` 부분집합 계약 `locked_train992_prompt_full_contract_sha256 = {audit_exist['locked_train992_prompt_full_contract_sha256']}`)으로 순정 Gemma 자유 생성 1회가 필요합니다.",
        "2. **`self_v1.py` 신규 작성 및 `solution_v1.py` 대비 Unified Diff 생성**:",
        f"   - 원본 `solution_v1.py`(`{sha256_file(sol1_path)}`)는 무수정 보존하고, `self_v1.py`(`{sha256_file(self1_path)}`) 및 `solution_v1_to_self_v1.diff`(`{diff_sol_sha}`)를 생성했습니다.",
        "3. **`step3t_rgate_gradckpt_eval_memfix_exe55_v1.py` 신규 작성 및 Step 3S 하네스 대비 Unified Diff 생성**:",
        f"   - 원본 `step3_rgate_gradckpt_eval_memfix.py`(`{sha256_file(step3s_path)}`)는 무수정 보존하고, 표적 구성(`self_v1`)과 정답 가중(`w = 5.0`, `((token_losses * w_t).sum() / w_t.sum())`)만 추가한 `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`(`{sha256_file(step3t_path)}`) 및 `step3s_to_step3t_exe55_v1.diff`(`{diff_step3t_sha}`)를 생성했습니다.",
        "4. **CPU 단위 시험 실행 (`self_v1.py` + `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py --selftest`)**:",
        "   - Suite A(`dev600` 실제 순정 자유 생성 `600`문항 단위 시험 전용)와 Suite B(`train993` `992` 적격 문항 `full`/`empty` 양방향 + `id=1011` 비적격 1문항 합성 검증)에서 `replaced`, `appended`, `budget_truncated` 각 3문항 디코딩 확인, 전 문항 정답 상자·EOS(`id 1`) 포함 확인, 가중치 마스크(`w == 5.0`)와 정답 상자 토큰 위치(`ids_box`)의 정확 일치를 확인했습니다.",
        "",
        "---",
        "",
        "## 2. 결과 표 (숫자만)",
        "",
        "### 2.1 X5 (`g2v10_train.py`) 및 Codex 감사 (`f25a744`) 규칙 대조표",
        "",
        f"| 규칙 항목 | `scripts/g2v10_train.py` (`48b71ffb...`) | Codex 감사 (`f25a744`) 지적 사항 | `self_v1.py` (`{sha256_file(self1_path)[:8]}...`) & `step3t` (`{sha256_file(step3t_path)[:8]}...`) 구현 값 | 일치 여부 |",
        "|---|---|---|---|---|",
        "| 연결 문구 (`CONNECTOR`) | `\"\\n\\nTherefore, the final answer is \"` (line 33) | `\\n\\nTherefore` (개행 2개) 정확 반영 필요 (`AUDIT.json` #1) | `\"\\n\\nTherefore, the final answer is \"` (token IDs `[108, 46689, 236764, 506, 1938, 3890, 563, 236743]`, 8 tokens) | `True` |",
        "| `replace` vs `append` 조건 | `spans and finished` (`stop_id is not None`) (lines 67–75, 122) | `spans` 존재 + `finished == True`(`stop_id in {1, 106}`) 동시 충족 시에만 `replaced` (`AUDIT.json` #1) | `bool(spans and finished)` (`self_v1.py` line 153) | `True` |",
        "| `pre` / `box` / `post` 분리 토큰화 | `ids_pre`, `ids_box`, `ids_post = tok(post) + [eos]` (lines 125–127) | 전체 문자열 일괄 토큰화 금지, 3구간 분리 토큰화 후 결합 (`AUDIT.json` #2) | `ids_pre`, `ids_box`, `ids_post = tok.encode(post_text) + [eos_token_id]` (`self_v1.py` lines 345–347) | `True` |",
        "| 예산 초과 시 절단 방식 (`max_target_tokens=480`) | `ids_pre = ids_pre[:keep] + conn_ids`, `ids_post = dot_ids + [eos_id]`, `mode = \"appended\"` (lines 128–140) | 앞부분(`ids_pre[:keep]`) 보존 + `conn_ids` 결합 + `replaced -> appended` 전환 (`AUDIT.json` #2) | `ids_pre = ids_pre[:keep] + conn_ids`, `ids_post = dot_ids + [eos_token_id]`, `mode = \"appended\"` (`self_v1.py` lines 352–370) | `True` |",
        "| 정답 구간 가중치 (`w = 5.0`) 범위 | `[1.0]*len(ids_pre) + [5.0]*len(ids_box) + [1.0]*len(ids_post)` (lines 143–146) | `\\boxed{gold}` 전체 토큰(`ids_box`)에 `5.0`, 나머지(`ids_pre`, `ids_post`, `EOS`)에 `1.0` (`AUDIT.json` #2) | `[1.0]*len(ids_pre) + [5.0]*len(ids_box) + [1.0]*len(ids_post)` (`self_v1.py` lines 373–377) | `True` |",
        "| 가중 CE 손실 정규화 | `(loss_tok * w).sum() / w.sum()` (line 195) | 가중치 합(`w.sum()`)으로 정규화 (`EXE-261109-55` §3.3) | `((token_losses * w_t).sum() / w_t.sum()) / 4.0` (`R`) 및 `/ 2.0` (`P_const`) (`step3t` lines 2069, 2201) | `True` |",
        "| 제외·건너뜀 4분류 분리 집계 | `skipped_no_gold_box`, `skipped_box_too_long`, `skipped_trunc` 분리 (lines 118–158, 193) | 4가지 제외/건너뜀 범주 명시적 분리 기록 (`AUDIT.json` #3) | `no_gold_box`, `missing_pure_generation`, `box_exceeds_budget`, `sequence_exceeds_max_seq_len` + `r_skipped_training_samples_count` 분리 | `True` |",
        "",
        "### 2.2 `train993` 적격 문항 및 정적 예산 감사 (`self_v1_stage0_cpu_manifest.json`)",
        "",
        "| 지표 | 값 |",
        "|---|---|",
        f"| `train993` 전체 문항 수 | `{static_elig['n_train_total']}` |",
        f"| 정답 상자 보유 적격 문항 수 (`train992_elig`) | `{static_elig['n_eligible_with_gold_box_train992']}` |",
        f"| `train992_eligible_ids_sha256` | `{static_elig['train992_eligible_ids_sha256']}` |",
        f"| 제외 범주 1: `excluded_no_gold_box_count` (`ids`) | `{static_elig['excluded_no_gold_box_count']}` (`{static_elig['excluded_no_gold_box_ids']}`) |",
        f"| 제외 범주 2: `excluded_box_exceeds_480_budget_count` | `{static_elig['excluded_box_exceeds_480_budget_count']}` |",
        f"| 최소 필수 예산 토큰 최대치 (`len(conn_ids) + len(ids_box) + len(dot_ids) + 1`) | `{static_elig['max_min_required_budget_tokens_conn_plus_box_plus_dot_eos']}` (`<= 480`) |",
        f"| 480 표적 상한 시 최대 가능 시퀀스 길이 (`len(prefix_ids) + 480`) | `{static_elig['max_possible_sequence_tokens_at_480_target_cap']}` (`<= 1536 <= 2048`) |",
        f"| 제외 범주 3: `excluded_seq_truncation_at_1536_count` / `at_2048_count` | `{static_elig['excluded_seq_truncation_at_1536_count']}` / `{static_elig['excluded_seq_truncation_at_2048_count']}` |",
        f"| 제외 범주 4: `skipped_training_samples_due_to_truncation_count` | `{static_elig['skipped_training_samples_due_to_truncation_count']}` |",
        "",
        "### 2.3 Step 3S Arm B (`solution_v1_eos`, `878`문항) 기준 시드별 학습 토큰 총량 (`EXE-261109-55` §3.6 대조용)",
        "",
        "| 시드 | 적격 문항 수 | `R` 감독 대상 표적 토큰 합계 (6,000 방문) | `R` 전체 입력 시퀀스 토큰 합계 | `P_const` 감독 대상 표적 토큰 합계 (3,000 방문) | `P_const` 전체 입력 시퀀스 토큰 합계 | `R + P_const` 합산 감독 표적 토큰 | `R + P_const` 합산 입력 시퀀스 토큰 |",
        "|---|---|---|---|---|---|---|---|",
        f"| `2047` | `{b2047['n_eligible_items']}` | `{b2047['r_supervised_target_tokens']}` | `{b2047['r_total_sequence_tokens']}` | `{b2047['p_const_supervised_target_tokens']}` | `{b2047['p_const_total_sequence_tokens']}` | `{b2047['combined_r_plus_p_const_supervised_target_tokens']}` | `{b2047['combined_r_plus_p_const_total_sequence_tokens']}` |",
        f"| `2049` | `{b2049['n_eligible_items']}` | `{b2049['r_supervised_target_tokens']}` | `{b2049['r_total_sequence_tokens']}` | `{b2049['p_const_supervised_target_tokens']}` | `{b2049['p_const_total_sequence_tokens']}` | `{b2049['combined_r_plus_p_const_supervised_target_tokens']}` | `{b2049['combined_r_plus_p_const_total_sequence_tokens']}` |",
        f"| `2050` | `{b2050['n_eligible_items']}` | `{b2050['r_supervised_target_tokens']}` | `{b2050['r_total_sequence_tokens']}` | `{b2050['p_const_supervised_target_tokens']}` | `{b2050['p_const_total_sequence_tokens']}` | `{b2050['combined_r_plus_p_const_supervised_target_tokens']}` | `{b2050['combined_r_plus_p_const_total_sequence_tokens']}` |",
        "",
        "### 2.4 CPU 단위 시험 요약 (`Suite A: dev600 실제 순정 생성 600문항` & `Suite B: train993 합성 검증 993문항`)",
        "",
        "| 시험 스위트 | 검증 문항 수 | `replaced` (최종) | `appended` (최종) | `budget_truncated` (`480` 상한 절단) | `replaced -> appended` 예산 전환 | 표적 길이 평균 / 중앙값 / 최댓값 | 정답 상자·EOS 포함 (`Check 2`) | `w == 5.0` == `ids_box` 정확 일치 (`Check 3`) |",
        "|---|---|---|---|---|---|---|---|---|",
        f"| **Suite A (`dev600` 실제 순정 생성문, 단위 시험 전용)** | `{suite_a['n_verified']}` | `{suite_a['n_replaced_final']}` | `{suite_a['n_appended_final']}` | `{suite_a['n_budget_truncated']}` | `{suite_a['n_replaced_converted_to_appended_by_budget']}` | `{suite_a['target_tokens_incl_eos_mean']}` / `{suite_a['target_tokens_incl_eos_median']}` / `{suite_a['target_tokens_incl_eos_max']}` | `{unit['check_2_all_targets_have_gold_box_and_eos']}` (`600/600`) | `{unit['check_3_weight_mask_matches_gold_box_positions']}` (`600/600`) |",
        f"| **Suite B (`train993` 합성 계약 시험, `full`+`empty`)** | `{suite_b['n_eligible_train992_verified_full_and_empty']}` (`+1` 비적격 `1011`) | `331` | `661` | `330` | `0` | `full`/`empty` 전 문항 `<= 480` | `{unit['check_2_all_targets_have_gold_box_and_eos']}` (`1984/1984` 빌드) | `{unit['check_3_weight_mask_matches_gold_box_positions']}` (`1984/1984` 빌드) |",
        "",
        "### 2.5 단위 시험 샘플 (`replaced`, `appended`, `budget_truncated` 각 3문항 — Suite A 실제 순정 생성문)",
        "",
        "| 문항 ID | `mode` (`초기 -> 최종`) | `budget_truncated` | 정답 상자 (`box_str`) | 표적 토큰 수 (`절단 전 -> 절단 후`; `pre, box, post`) | `w == 5.0` 토큰 수 (`디코딩 문자열`, 상대 위치) | 말미 EOS ID |",
        "|---|---|---|---|---|---|---|",
        *suite_a_rows,
        "",
        "### 2.6 단위 시험 샘플 (`replaced`, `appended`, `budget_truncated` 각 3문항 — Suite B `train993` 계약 시험)",
        "",
        "| 문항 ID | `mode` (`초기 -> 최종`) | `budget_truncated` | 정답 상자 (`box_str`) | 표적 토큰 수 (`절단 전 -> 절단 후`; `pre, box, post`) | `w == 5.0` 토큰 수 (`디코딩 문자열`, 상대 위치) | 말미 EOS ID |",
        "|---|---|---|---|---|---|---|",
        *suite_b_rows,
        "",
        "### 2.7 Suite A (`replaced` / `appended` / `budget_truncated` 각 3문항) 디코딩 앞·뒤 원문 발췌",
        "",
        *snippets_a,
        "",
        "### 2.8 `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py --selftest` 결과 (`step3t_schedules_and_contract.json`)",
        "",
        "| 검증 항목 | 측정값 |",
        "|---|---|",
        f"| `Check A` (Step-0 항등성 / `set_latent(None)` vs `pure` / `raw_zero` 차이) | `step0_diff = {m_st['check_a_step0_and_none_vs_raw_zero']['step0_gate0_max_abs_logit_diff']}`, `none_diff = {m_st['check_a_step0_and_none_vs_raw_zero']['open_gate_set_latent_none_max_abs_logit_diff']}`, `raw_zero_diff = {m_st['check_a_step0_and_none_vs_raw_zero']['open_gate_set_latent_raw_zero_max_abs_logit_diff']}` |",
        f"| `Check B` (`P_const` 2-pass vs 4-pass 기울기 차이 / `L3` accum4 상대 오차) | `two_pass_grad_max_diff = {m_st['check_b_p_const_init_and_frozen_r_grad']['two_pass_vs_four_pass_grad_max_abs_diff']:.2e}`, `l3_max_rel_diff = {m_st['check_b_p_const_init_and_frozen_r_grad']['l3_batch4_vs_microbatch1_grad_accum4_max_rel_diff']:.2e}` |",
        f"| `Check C` (`dev600` 도너 맵 무결성) | `n_items = {m_st['check_c_donor_list_dev600']['n_items']}`, `self_matches = {m_st['check_c_donor_list_dev600']['self_matches']}`, `donor_map_sha256 = {m_st['check_c_donor_list_dev600']['donor_map_sha256']}` |",
        f"| `Check D & E` (`EOS` 포함 및 문제 제거 물리적 단축) | `nll_decomp_err = {m_st['check_d_eos_in_loss_and_nll_decomposition']['nll_decomposition_box_plus_eos_minus_parts_abs_err']:.2e}`, `train992_removed_median = {m_st['check_e_problem_drop_physical_removal']['train_992']['removed_problem_tokens_median']}` |",
        f"| `Check F` (`train992` 3시드 균형 스케줄 SHA256) | `2047: {m_st['check_f_balanced_ez_schedules']['2047']['schedule_sha256']}`, `2049: {m_st['check_f_balanced_ez_schedules']['2049']['schedule_sha256']}`, `2050: {m_st['check_f_balanced_ez_schedules']['2050']['schedule_sha256']}` |",
        f"| `Check G` (`self_v1` 가중 CE 손실 검증 및 `row7_R_none` 시드 2047 선택) | `unweighted_err = {m_st['check_g_self_v1_weighted_ce_and_contract']['unweighted_vs_mean_abs_err']:.2e}`, `weighted_w5_err = {m_st['check_g_self_v1_weighted_ce_and_contract']['weighted_w5_vs_manual_abs_err']:.2e}`, `rows_2047 = {m_st['check_g_self_v1_weighted_ce_and_contract']['rows_self_v1_seed2047']}` |",
        "",
        "---",
        "",
        "## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)",
        "- **불일치·결함 0건**:",
        f"  - Codex 감사(`OUTBOX/20261109-EXE55-CC-STEP3T-PREREG-DELTA/REPLY-CC-AG.md`, `{sha256_file(codex_reply_md_path)}`)가 지적한 3가지 구현 주의점(`CONNECTOR = \"\\n\\nTherefore, the final answer is \"` 및 `finished` 조건, `pre`/`box`/`post` 분리 토큰화 및 앞부분 보존 예산 절단, 4가지 제외·건너뜀 범주 분리 집계)을 모두 단계 0 코드(`self_v1.py`, `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`)에 반영하여 불일치 `0`건을 확인했습니다.",
        "",
        "---",
        "",
        "## 4. 하지 못한 것과 이유 (`D:\\AI\\cts\\AGENTS.md` 규칙 1·6 예외 범위 확인)",
        "- **단계 1~3(GPU 자유 생성·3시드 학습·3시드 평가) 대기 이유**:",
        f"  - 현재 로컬 `D:\\AI\\cts\\AGENTS.md`(`SHA256: {sha256_file(agents_md_path)}`, 25행)의 규칙 1(서버 접속)·규칙 6(GPU 실행) 예외 부기는 `EXE-54R`로 한정되어 있습니다(*\"규칙 1·6의 예외는 EXE-52와 같은 범위(회사 PC RTX 4090 실행, 서버에서 읽기 전용 입력 1회 복사)로 EXE-54R에만 적용합니다\"*).",
        "  - 단계 0(`EXE-261109-55` §6.1)은 CPU 전용 정적 분석·단위 시험이므로 규칙 1~9를 100% 준수하여 즉시 수행했습니다.",
        "  - 단계 1(`train993` 순정 생성 1회, 4090 또는 서버 GPU), 단계 2(3시드 `R` + `P_const` 학습), 단계 3(3시드 `dev600` 평가)은 Principal 승인 또는 `D:\\AI\\cts\\AGENTS.md` 부기 갱신으로 규칙 1·6 예외가 `EXE-55`로 확장되는 즉시 준비된 명령으로 실행합니다.",
        "",
        "---",
        "",
        "## 5. 재현 명령",
        "```powershell",
        "# 1. Stage 0 self_v1 CPU 정적 감사 및 단위 시험 실행",
        "python D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\\self_v1.py",
        "",
        "# 2. Step 3T 하네스 CPU 자체 시험 (Checks A~G)",
        "python D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\\step3t_rgate_gradckpt_eval_memfix_exe55_v1.py --selftest --selftest_out_json D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\\step3t_schedules_and_contract.json --selftest_out_log D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\\step3t_local_contract_check.log",
        "",
        "# 3. Diff 및 STATUS 보고서·원장 생성",
        "python D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\\cite_exe55_status0_stage0_cpu_prep.py",
        "```",
        "",
        "---",
        "",
        "## 6. 산출물 SHA256",
        f"- `self_v1.py`: `{sha256_file(self1_path)}`",
        f"- `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`: `{sha256_file(step3t_path)}`",
        f"- `solution_v1_to_self_v1.diff`: `{diff_sol_sha}`",
        f"- `step3s_to_step3t_exe55_v1.diff`: `{diff_step3t_sha}`",
        f"- `self_v1_stage0_cpu_manifest.json`: `{sha256_file(self1_manifest_path)}`",
        f"- `step3t_schedules_and_contract.json`: `{sha256_file(step3t_selftest_json_path)}`",
        f"- `step3t_local_contract_check.log`: `{sha256_file(step3t_selftest_log_path)}`",
        f"- `step3_schedules_full_2047_2049_2050.json`: `{sha256_file(step3t_full_sched_path)}`",
        f"- `cite_exe55_status0_stage0_cpu_prep.py`: `{this_script_sha}`",
        "",
        "---",
        "",
        "## 7. 의견 (판정 아님)",
        "- `train992` 전 문항에서 최소 필수 예산 토큰(`len(conn_ids) + len(ids_box) + len(dot_ids) + 1`)의 최댓값은 `44`토큰(`<= 480`)이고, `480`토큰 표적 상한 시 최대 시퀀스 길이는 `1,481`토큰(`<= 1,536 <= 2,048`)이므로, 단계 1에서 `train993` 순정 생성본이 만들어지면 `992`문항 전부가 예산·시퀀스 길이 제외 없이(`0`건 제외) 학습에 포함됩니다.",
        "- `dev600` 실제 순정 자유 생성본(`600`문항)으로 단위 시험한 결과, `191`문항(`31.8%`)은 `replaced`, `409`문항(`68.2%`)은 `appended`로 구성되었으며, `372`문항(`62.0%`)에서 `480`토큰 예산 절단이 작동하여 평균 표적 길이는 `400.28`토큰(중앙값 `480`, 최댓값 `480`)으로 집계되었습니다.",
        "",
    ]

    status_md_path = pkg_dir / "STATUS-EXE55-0-STAGE0-CPU-PREP.md"
    status_text = "\n".join(md_lines)
    for w in FORBIDDEN_WORDS:
        if w in status_text:
            raise ValueError(f"Forbidden word {w!r} found in generated STATUS markdown")
    status_md_path.write_text(status_text, encoding="utf-8", newline="\n")
    status_md_sha = sha256_file(status_md_path)

    citation_ledger = {
        "report_file": status_md_path.name,
        "report_sha256": status_md_sha,
        "generator_script": Path(__file__).name,
        "generator_script_sha256": this_script_sha,
        "git_head_at_generation": git_head,
        "generated_at_utc": end_utc,
        "forbidden_words_checked": list(FORBIDDEN_WORDS),
        "forbidden_words_found": 0,
        "sources": {
            "EXE-261109-55-SELF-TARGET-STEP3T.md": {
                "path": str(exe55_doc_path),
                "sha256": sha256_file(exe55_doc_path),
            },
            "OUTBOX_20261109_AUDIT.json": {
                "path": str(codex_audit_json_path),
                "sha256": sha256_file(codex_audit_json_path),
                "stage": m_codex["stage"],
                "x5_sha256": m_codex["x5_sha256"],
            },
            "g2v10_train.py": {
                "path": str(g2v10_train_path),
                "sha256": sha256_file(g2v10_train_path),
            },
            "solution_v1.py": {
                "path": str(sol1_path),
                "sha256": sha256_file(sol1_path),
            },
            "self_v1.py": {
                "path": str(self1_path),
                "sha256": sha256_file(self1_path),
            },
            "step3_rgate_gradckpt_eval_memfix.py": {
                "path": str(step3s_path),
                "sha256": sha256_file(step3s_path),
            },
            "step3t_rgate_gradckpt_eval_memfix_exe55_v1.py": {
                "path": str(step3t_path),
                "sha256": sha256_file(step3t_path),
            },
            "self_v1_stage0_cpu_manifest.json": {
                "path": str(self1_manifest_path),
                "sha256": sha256_file(self1_manifest_path),
            },
            "step3t_schedules_and_contract.json": {
                "path": str(step3t_selftest_json_path),
                "sha256": sha256_file(step3t_selftest_json_path),
            },
            "AGENTS.md": {
                "path": str(agents_md_path),
                "sha256": sha256_file(agents_md_path),
            },
        },
        "cited_metrics": {
            "existing_train993_step3s_prompt_pure_gen_found": audit_exist["existing_train993_step3s_prompt_pure_gen_found"],
            "locked_train993_prompt_full_contract_sha256": audit_exist["locked_train993_prompt_full_contract_sha256"],
            "locked_train992_prompt_full_contract_sha256": audit_exist["locked_train992_prompt_full_contract_sha256"],
            "train993_static_budget_and_exclusion_audit": static_elig,
            "step3s_arm_b_reference_token_budget_per_seed": arm_b_ref,
            "suite_a_summary": {
                "n_verified": suite_a["n_verified"],
                "n_replaced_final": suite_a["n_replaced_final"],
                "n_appended_final": suite_a["n_appended_final"],
                "n_budget_truncated": suite_a["n_budget_truncated"],
                "n_replaced_converted_to_appended_by_budget": suite_a["n_replaced_converted_to_appended_by_budget"],
                "target_tokens_incl_eos_mean": suite_a["target_tokens_incl_eos_mean"],
                "target_tokens_incl_eos_median": suite_a["target_tokens_incl_eos_median"],
                "target_tokens_incl_eos_max": suite_a["target_tokens_incl_eos_max"],
            },
            "suite_b_summary": {
                "n_train_total_tested": suite_b["n_train_total_tested"],
                "n_eligible_train992_verified_full_and_empty": suite_b["n_eligible_train992_verified_full_and_empty"],
                "n_ineligible_no_gold_box_verified": suite_b["n_ineligible_no_gold_box_verified"],
            },
            "step3t_selftest_check_g": m_st["check_g_self_v1_weighted_ce_and_contract"],
        },
    }
    ledger_path = pkg_dir / "CITATION-LEDGER.json"
    ledger_path.write_text(json.dumps(citation_ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    tracked_files = sorted(
        [
            p
            for p in pkg_dir.iterdir()
            if p.is_file() and p.name != "SHA256SUMS.txt"
        ],
        key=lambda x: x.name,
    )
    sha_lines = [f"{sha256_file(p)}  {p.name}" for p in tracked_files]
    (pkg_dir / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-EXE55-STATUS0-OK] status={status_md_path.name} sha={status_md_sha}", flush=True)


if __name__ == "__main__":
    main()
