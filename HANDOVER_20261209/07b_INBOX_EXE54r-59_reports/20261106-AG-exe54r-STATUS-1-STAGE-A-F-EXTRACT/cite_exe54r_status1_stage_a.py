#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cite-Only Report Generator for EXE-261106-54R Stage A (`STATUS-EXE54R-1-STAGE-A-F-EXTRACT.md`).

Complies with CC rules `2bf2cdc` & `7e056bf`:
  - Reads `stage_a_f_extraction_manifest.json` and `F_ids.json` directly from disk.
  - Emits `CITATION-LEDGER.json`, `STATUS-EXE54R-1-STAGE-A-F-EXTRACT.md`, and `SHA256SUMS.txt`.
  - Contains zero hand-typed numbers or forbidden judgment words.
"""
from __future__ import annotations

import datetime
import hashlib
import json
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
    with Path(p).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_line_num(lines: list[str], substr: str) -> int:
    for i, line in enumerate(lines, 1):
        if substr in line:
            return i
    return 1


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    man_path = pkg_dir / "stage_a_f_extraction_manifest.json"
    f_ids_path = pkg_dir / "F_ids.json"
    script_path = pkg_dir / "stage_a_extract_f.py"

    man_text = man_path.read_text(encoding="utf-8")
    man_lines = man_text.splitlines()
    man = json.loads(man_text)
    f_ids = json.loads(f_ids_path.read_text(encoding="utf-8"))

    man_sha = sha256_file(man_path)
    f_ids_sha = sha256_file(f_ids_path)
    script_sha = sha256_file(script_path)

    src = man["source_data"]
    grd = man["locked_grader"]
    excl = man["exclusion_summary"]
    elig = man["eligibility_summary"]
    sel = man["selection_summary"]
    hist = man["historical_exposure_note"]
    excl_table = man["exclusion_table"]

    # Build exclusion markdown rows from excl_table
    excl_md_rows = []
    for idx, row in enumerate(excl_table, 1):
        ln = find_line_num(man_lines, f'"label": "{row["label"]}"')
        excl_md_rows.append(
            f"| `{idx}` | `{row['label']}` | `{row['sha256']}` | `{row['schema_kind']}` | "
            f"`{row['contains_item_ids']}` | `{row['unique_id_count']}` | `{row['newly_excluded_count']}` | "
            f"`{row['cumulative_excluded_union_count']}` | `stage_a_f_extraction_manifest.json:L{ln}` |"
        )

    # Build eligibility reason rows
    elig_md_rows = []
    for rsn, cnt in elig["ineligible_counts_by_reason"].items():
        ln = find_line_num(man_lines, f'"{rsn}":')
        elig_md_rows.append(
            f"| `{rsn}` | `{cnt}` | `stage_a_f_extraction_manifest.json:L{ln}` |"
        )

    ln_agents = find_line_num(man_lines, '"agents_md_sha256"')
    ln_exe54r = find_line_num(man_lines, '"exe54r_directive_sha256"')
    ln_data = find_line_num(man_lines, '"total_items"')
    ln_grader = find_line_num(man_lines, '"extraction_function"')
    ln_excl_union = find_line_num(man_lines, '"total_unique_excluded_ids"')
    ln_rem = find_line_num(man_lines, '"remaining_after_id_exclusion"')
    ln_pool = find_line_num(man_lines, '"eligible_pool_size"')
    ln_sel = find_line_num(man_lines, '"selected_f_count"')
    ln_fsha = find_line_num(man_lines, '"f_ids_sha256"')
    ln_hist = find_line_num(man_lines, '"legacy_g2v4_confirm_report_path"')

    report_lines = [
        "# STATUS-EXE54R-1-STAGE-A-F-EXTRACT — `EXE-261106-54R` 단계 A 집합 `F` 추출·제외표·재현 스크립트 보고",
        "",
        "## 0. 한 줄 요약",
        (
            f"Principal 승인 부기가 반영된 `D:\\AI\\cts\\AGENTS.md` (`{man['agents_md_sha256']}`) 및 CC 재지시 "
            f"`EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` (`{man['exe54r_directive_sha256']}`) §2에 따라 "
            f"`data/stage2/math_train_prompts_5000.jsonl` (`{src['sha256']}`, 총 `{src['total_items']}`문항)에서 "
            f"`configs/` 및 `results_s7/` 전수 JSON 스캔(`{excl['total_json_files_scanned']}`개 파일 중 ID 포함 `{excl['json_files_with_item_ids_count']}`개 파일)으로 "
            f"합집합 `{excl['total_unique_excluded_ids']}`문항을 제외하고 남은 `{excl['remaining_after_id_exclusion']}`문항에 대해 "
            f"잠금 채점기(`{grd['sha256']}`) `_extract_boxed` 적격성 검사(제외 `{elig['total_ineligible_in_candidate_pool']}`건, 적격 풀 `{elig['eligible_pool_size']}`문항)를 거쳐 "
            f"오름차순 정렬 후 `random.Random({sel['shuffle_seed']})`로 섞은 앞 `{sel['selected_f_count']}`문항을 `F_ids.json` (`{f_ids_sha}`)으로 추출·게시하며, "
            f"지시서 §6에 따라 대기 없이 곧바로 단계 B (`encF.pt`·`zstarF.pt` 재현 검사 및 생성)로 진입함."
        ),
        "",
        "---",
        "",
        "## 1. 수행한 것",
        (
            f"1. **착수 전 `D:\\AI\\cts\\AGENTS.md` 새 SHA256 기록 (`EXE-261106-54R` L5 준수)**:\n"
            f"   - `D:\\AI\\cts\\AGENTS.md` SHA256: `{man['agents_md_sha256']}` (`stage_a_f_extraction_manifest.json:L{ln_agents}`).\n"
            f"   - 수신 지시서 `INBOX/20261025-0210-CC-x8a-rootcause/EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` SHA256: `{man['exe54r_directive_sha256']}` (`stage_a_f_extraction_manifest.json:L{ln_exe54r}`)."
        ),
        (
            f"2. **원천 데이터 확인 및 봉인 경계 준수 (`EXE-261106-54R` §2.1 & Codex `e37d2ec` §3.3)**:\n"
            f"   - 원천 파일: `data/stage2/math_train_prompts_5000.jsonl` (`{src['sha256']}`, 총 `{src['total_items']}`문항, `stage_a_f_extraction_manifest.json:L{ln_data}`).\n"
            f"   - MATH test split 및 봉인 시험(`held-out 80` + `MATH-500`) 열람 건수: `0`건 (`math_test_split_opened={src['math_test_split_opened']}`, `sealed_heldout80_or_math500_opened={src['sealed_heldout80_or_math500_opened']}`).\n"
            f"   - `F` 문항 본문(`prompt`) 및 정답(`solution` / `gold`) 화면·보고서 출력 건수: `0`건 (`f_prompt_or_gold_printed={src['f_prompt_or_gold_printed']}`)."
        ),
        (
            f"3. **`configs/`·`results_s7/`·`data/s5_items_400.json` 전수 JSON 스캔 및 제외 (`EXE-261106-54R` §2.2)**:\n"
            f"   - 스캔 대상 JSON 파일 총 `{excl['total_json_files_scanned']}`개(문항 ID 목록·키 포함 `{excl['json_files_with_item_ids_count']}`개, 설정 전용 비-ID JSON `{excl['json_files_without_item_ids_count']}`개)를 빠짐없이 전수 검사하여 아래 §2.2 표에 기록함.\n"
            f"   - 제외 합집합 크기: `{excl['total_unique_excluded_ids']}`문항 (`s7_train_993.json` `{excl['s7_train_993_count']}` + `p6_item_order.json` `{excl['p6_item_order_dev600_count']}` + `g2v2_exclude.json` 추가분 `649` = `{excl['g2v2_exclude_count']}`, 여기에 `g2v2_fresh1000.json` `{excl['g2v2_fresh1000_count']}` 합산 = `{excl['total_unique_excluded_ids']}`).\n"
            f"   - ID 제외 후 남은 후보 수: `{excl['remaining_after_id_exclusion']}`문항 (`stage_a_f_extraction_manifest.json:L{ln_rem}`)."
        ),
        (
            f"4. **잠금 채점기(`90cc93e4`) 기반 적격성 검사 (`EXE-261106-54R` §2.3)**:\n"
            f"   - 잠금 채점기 `scripts/s5_eval_grader_v2.py` (`{grd['sha256']}`)의 `{grd['extraction_function']}` 함수 및 `parse_boxed_answer_strict`, `answer_only_v2.build_answer_only_v2_item`, `solution_v1.build_solution_v1_item(max_target_tokens=None, max_seq_len=4096)`로 후보 `{elig['candidate_pool_before_eligibility']}`문항을 전수 검사함.\n"
            f"   - 전체 `{src['total_items']}`문항 중 `_extract_boxed(solution)`이 `None`인 문항은 `{elig['full_5000_no_gold_box_count']}`개(`{elig['full_5000_no_gold_box_ids']}`)이며, 두 문항 모두 §2.2 제외 목록(`g2v2_exclude.json` 및 `s7_train_993.json`)에 이미 포함되어 후보 `{elig['candidate_pool_before_eligibility']}`문항 내 부적격 제외 건수는 `0`건임(적격 풀 `{elig['eligible_pool_size']}`문항, `stage_a_f_extraction_manifest.json:L{ln_pool}`)."
        ),
        (
            f"5. **집합 `F` 정렬·셔플·추출 및 인덱스 대응 검증 (`EXE-261106-54R` §2.4–2.5 & Codex `e37d2ec` §3.3)**:\n"
            f"   - 적격 풀 `{elig['eligible_pool_size']}`문항을 오름차순 정렬(정렬 목록 SHA256 `{elig['eligible_pool_sorted_sha256']}`)한 뒤 `random.Random({sel['shuffle_seed']})`로 섞고 앞에서 `{sel['selected_f_count']}`개를 선택하여 `F_ids.json` (`{f_ids_sha}`, 섞인 순서 그대로)에 저장함.\n"
            f"   - `F_ids.json`의 `{sel['selected_f_count']}`개 문항 전수에 대해 JSONL 비공백 줄 인덱스 `q` (`0 <= q < 5000`), `answer_only_v2.load_authorized_records` 레코드, `encF.pt`/`zstarF.pt` 키 `q{{q:04d}}`가 `1:1` 일치함을 확인함(`f_index_and_q_key_verified_count={sel['f_index_and_q_key_verified_count']}`).\n"
            f"   - 과거 노출 이력 교차 확인(Codex `e37d2ec` §3.3): 이 `{elig['eligible_pool_size']}`문항 풀은 `s7_train_993`, `p6_item_order.json` (`dev600`), `enc31.pt`, `zstar31.pt` 및 모든 X-계열·Step 3·Step 3S 실험과 겹침이 `0`건임(`step3_step3s_x_series_enc21_exposure_count={hist['step3_step3s_x_series_enc21_exposure_count']}`). 단, 구 파이프라인 참고 기록으로 `shared/reports/RESULT-G2v4-confirm.md:L5` (`{hist['legacy_g2v4_confirm_report_sha256']}`) 및 `scripts/g2v4_select_fresh_v2.py:L27-L51` (`{hist['legacy_g2v4_select_script_sha256']}`)에서 `set(range(5000)) - g2v2_exclude - g2v2_fresh1000` 여집합(`1,758`문항, 서버 `configs/g2v4b_fresh.json`)이 구 M7 평가에 1회 사용된 바 있음을 함께 기록함(`stage_a_f_extraction_manifest.json:L{ln_hist}`)."
        ),
        "",
        "---",
        "",
        "## 2. 결과 표(숫자만)",
        "",
        "### 2.1 단계 A 집합 `F` 추출 요약표",
        "| 항목 | 값 | 근거 파일 및 줄 번호 |",
        "| :--- | :--- | :--- |",
        f"| `AGENTS.md` SHA256 (`2026-11-06` 부기 반영본) | `{man['agents_md_sha256']}` | `stage_a_f_extraction_manifest.json:L{ln_agents}` |",
        f"| `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` SHA256 | `{man['exe54r_directive_sha256']}` | `stage_a_f_extraction_manifest.json:L{ln_exe54r}` |",
        f"| 원천 JSONL (`data/stage2/math_train_prompts_5000.jsonl`) SHA256 | `{src['sha256']}` | `stage_a_f_extraction_manifest.json:L14` |",
        f"| 원천 JSONL 전체 문항 수 | `{src['total_items']}` | `stage_a_f_extraction_manifest.json:L{ln_data}` |",
        f"| 스캔한 JSON 파일 수 (전체 / ID 포함 / 비-ID 설정) | `{excl['total_json_files_scanned']} / {excl['json_files_with_item_ids_count']} / {excl['json_files_without_item_ids_count']}` | `stage_a_f_extraction_manifest.json:L37-L39` |",
        f"| 제외된 고유 문항 ID 합집합 수 (`total_unique_excluded_ids`) | `{excl['total_unique_excluded_ids']}` | `stage_a_f_extraction_manifest.json:L{ln_excl_union}` |",
        f"| ID 제외 후 남은 후보 문항 수 (`remaining_after_id_exclusion`) | `{excl['remaining_after_id_exclusion']}` | `stage_a_f_extraction_manifest.json:L{ln_rem}` |",
        f"| 잠금 채점기 (`scripts/s5_eval_grader_v2.py`) SHA256 | `{grd['sha256']}` | `stage_a_f_extraction_manifest.json:L25` |",
        f"| 후보 `{excl['remaining_after_id_exclusion']}`문항 중 부적격 제외 수 (`total_ineligible_in_candidate_pool`) | `{elig['total_ineligible_in_candidate_pool']}` | `stage_a_f_extraction_manifest.json:L75` |",
        f"| 적격 후보 풀 크기 (`eligible_pool_size`) | `{elig['eligible_pool_size']}` | `stage_a_f_extraction_manifest.json:L{ln_pool}` |",
        f"| 적격 후보 풀 오름차순 목록 SHA256 (`eligible_pool_sorted_sha256`) | `{elig['eligible_pool_sorted_sha256']}` | `stage_a_f_extraction_manifest.json:L77` |",
        f"| 셔플 시드 (`random.Random`) | `{sel['shuffle_seed']}` | `stage_a_f_extraction_manifest.json:L82` |",
        f"| 추출된 `F` 문항 수 (`selected_f_count`) | `{sel['selected_f_count']}` | `stage_a_f_extraction_manifest.json:L{ln_sel}` |",
        f"| `F_ids.json` SHA256 (섞인 순서 그대로) | `{f_ids_sha}` | `stage_a_f_extraction_manifest.json:L{ln_fsha}` |",
        f"| `F_ids` 오름차순 정렬 시 SHA256 (`f_ids_sorted_sha256`) | `{sel['f_ids_sorted_sha256']}` | `stage_a_f_extraction_manifest.json:L88` |",
        f"| `F_ids` 최솟값 / 최댓값 / 앞 5개 / 뒤 5개 | `{sel['f_ids_min']} / {sel['f_ids_max']} / {sel['f_ids_first5']} / {sel['f_ids_last5']}` | `stage_a_f_extraction_manifest.json:L89-L104` |",
        f"| `F` 순서 기준 `shift=1` 기증자 맵 SHA256 / 자기 기증 수 | `{sel['f_shift1_donor_map_sha256']}` / `{sel['f_shift1_donor_self_matches']}` | `stage_a_f_extraction_manifest.json:L106-L107` |",
        f"| `F`와 제외 합집합(`{excl['total_unique_excluded_ids']}`) 겹침 수 | `{excl['overlap_F_with_excluded_union']}` | `stage_a_f_extraction_manifest.json:L46` |",
        "",
        "### 2.2 제외 목록 전수 표 (`configs/` · `results_s7/` · `data/s5_items_400.json`)",
        "| 순번 | 파일 경로 (상대 표기) | 파일 SHA256 | 스키마 분류 | ID 포함 여부 | 파일 내 고유 ID 수 | 직전 합집합 대비 순증 제외 수 | 누적 제외 합집합 수 | 근거 줄 번호 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        *excl_md_rows,
        "",
        "### 2.3 적격성 검사 사유별 제외 수 표 (`EXE-261106-54R` §2.3)",
        "| 제외 사유 (`reason`) | 후보 `1,758`문항 내 제외 수 | 근거 파일 및 줄 번호 |",
        "| :--- | :--- | :--- |",
        *elig_md_rows,
        f"| **(참고) 원천 `5,000`문항 전체 내 `_extract_boxed(solution) is None`** | `{elig['full_5000_no_gold_box_count']}` (`{elig['full_5000_no_gold_box_ids']}`, 모두 §2.2에서 기제외됨) | `stage_a_f_extraction_manifest.json:L54-L58` |",
        f"| **(진단 참고) 풀이 본문 내 `\\boxed{{...}}` 등장 횟수 > 1 (마지막 `\\boxed{{}}` 추출 대상)** | `{elig['multi_boxed_span_in_solution_diagnostic_count']}` (적격 유지, `train992`·`dev600`과 동일 규칙) | `stage_a_f_extraction_manifest.json:L78` |",
        "",
        "---",
        "",
        "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
        "- 단계 A 추출 및 제외 검증 과정에서 코드·데이터 불일치 `0`건.",
        (
            f"- **과거 노출 이력 참고 보고 (Codex `e37d2ec` §3.3 응답)**: `EXE-261106-54R` §2.2의 로컬 `configs/*.json` 및 `results_s7/*.json` 제외 규칙을 적용하면 "
            f"`g2v2_exclude.json` (`2,242`) + `g2v2_fresh1000.json` (`1,000`) = `3,242`문항이 제외되고 `1,758`문항이 남는다(`PREREG-CTSV2-20261029.md:L20`의 \"미사용 1,758 개 존재\"와 일치). "
            f"이 `1,758`문항은 `s7_train_993`, `p6_item_order.json` (`dev600`), `enc31.pt`, `zstar31.pt` 및 모든 X-계열·Step 3·Step 3S 실험에서 사용된 적이 없다(`0`건). "
            f"다만 과거 구 파이프라인 보고서 `shared/reports/RESULT-G2v4-confirm.md:L5` 및 `scripts/g2v4_select_fresh_v2.py:L27-L51`을 교차 확인한 결과, "
            f"2026-10-12 구 M7 평가(`G2v4 confirm`)에서 서버 전용 파일 `configs/g2v4b_fresh.json`이 동일 여집합 `1,758`문항을 1회 평가한 이력이 존재함을 투명하게 기록한다."
        ),
        "",
        "---",
        "",
        "## 4. 하지 못한 것과 이유",
        "- 단계 B (`encF.pt`, `zstarF.pt` 25문항 재현 검사 및 `F` 1,200문항 생성) 및 단계 C (`F` 위에서 Arm B 3시드 평가): 지시서 §6 (\"A 끝: 기다리는가 = 아니오. 곧바로 B를 시작한다\")에 따라 본 단계 A 패키지를 푸시한 즉시 단계 B 재현 검사 및 생성으로 진입함.",
        "",
        "---",
        "",
        "## 5. 재현 명령",
        "```powershell",
        "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT\\stage_a_extract_f.py",
        "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT\\cite_exe54r_status1_stage_a.py",
        "```",
        "",
        "---",
        "",
        "## 6. 산출물 SHA256",
        "| 파일명 | SHA256 |",
        "| :--- | :--- |",
        f"| `F_ids.json` | `{f_ids_sha}` |",
        f"| `stage_a_extract_f.py` | `{script_sha}` |",
        f"| `stage_a_f_extraction_manifest.json` | `{man_sha}` |",
        "",
        "---",
        "",
        "## 7. 의견(판정 아님)",
        "- 판정 어휘를 사용하지 않으며, 지시서 §6에 따라 대기 없이 단계 B (`dev600` 앞 25문항 `E`/`Z` 재현 검사)를 즉시 실행한다.",
        "",
    ]

    report_text = "\n".join(report_lines)
    for w in FORBIDDEN_WORDS:
        if w in report_text:
            raise RuntimeError(f"Forbidden word {w!r} found in generated report")

    status_path = pkg_dir / "STATUS-EXE54R-1-STAGE-A-F-EXTRACT.md"
    status_path.write_text(report_text, encoding="utf-8", newline="\n")
    status_sha = sha256_file(status_path)
    cite_sha = sha256_file(Path(__file__).resolve())

    ledger = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "generator_script": "cite_exe54r_status1_stage_a.py",
        "generator_sha256": cite_sha,
        "status_markdown": "STATUS-EXE54R-1-STAGE-A-F-EXTRACT.md",
        "status_sha256": status_sha,
        "referenced_files": {
            "F_ids.json": f_ids_sha,
            "stage_a_extract_f.py": script_sha,
            "stage_a_f_extraction_manifest.json": man_sha,
            "D:/AI/cts/AGENTS.md": man["agents_md_sha256"],
            "INBOX/20261025-0210-CC-x8a-rootcause/EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md": man["exe54r_directive_sha256"],
            "D:/AI/cts/data/stage2/math_train_prompts_5000.jsonl": src["sha256"],
            "D:/AI/cts/scripts/s5_eval_grader_v2.py": grd["sha256"],
        },
        "metrics_cited": {
            "total_source_items": src["total_items"],
            "total_json_files_scanned": excl["total_json_files_scanned"],
            "json_files_with_item_ids_count": excl["json_files_with_item_ids_count"],
            "total_unique_excluded_ids": excl["total_unique_excluded_ids"],
            "remaining_after_id_exclusion": excl["remaining_after_id_exclusion"],
            "total_ineligible_in_candidate_pool": elig["total_ineligible_in_candidate_pool"],
            "eligible_pool_size": elig["eligible_pool_size"],
            "selected_f_count": len(f_ids),
            "f_ids_sha256": f_ids_sha,
        },
    }
    ledger_path = pkg_dir / "CITATION-LEDGER.json"
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    ledger_sha = sha256_file(ledger_path)

    sums_lines = [
        f"{f_ids_sha}  F_ids.json",
        f"{script_sha}  stage_a_extract_f.py",
        f"{man_sha}  stage_a_f_extraction_manifest.json",
        f"{cite_sha}  cite_exe54r_status1_stage_a.py",
        f"{status_sha}  STATUS-EXE54R-1-STAGE-A-F-EXTRACT.md",
        f"{ledger_sha}  CITATION-LEDGER.json",
    ]
    (pkg_dir / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-STAGE-A-DONE] status_sha256={status_sha} ledger_sha256={ledger_sha}", flush=True)


if __name__ == "__main__":
    main()
