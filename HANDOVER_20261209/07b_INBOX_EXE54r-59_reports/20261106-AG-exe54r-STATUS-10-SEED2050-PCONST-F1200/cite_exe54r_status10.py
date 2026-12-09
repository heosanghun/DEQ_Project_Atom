#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-10-SEED2050-PCONST-F1200.md, status10_seed2050_pconst_f1200_manifest.json,
CITATION-LEDGER.json, and SHA256SUMS.txt per CC 350577d and 2bf2cdc."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

KST = timezone(timedelta(hours=9))

OUT_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = OUT_DIR / "status10_seed2050_pconst_f1200_manifest.json"
REPORT_PATH = OUT_DIR / "STATUS-EXE54R-10-SEED2050-PCONST-F1200.md"
LEDGER_PATH = OUT_DIR / "CITATION-LEDGER.json"
SHA256SUMS_PATH = OUT_DIR / "SHA256SUMS.txt"

FORBIDDEN_SUBSTRINGS = (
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


class CitationBuilder:
    def __init__(self, manifest_path: Path, manifest_data: dict) -> None:
        self.manifest_path = manifest_path
        self.manifest_sha256 = sha256_file(manifest_path)
        self.data = manifest_data
        self.entries: list[dict] = []

    def cite(self, json_pointer: str, fmt: str | None = None) -> str:
        parts = [p.replace("~1", "/").replace("~0", "~") for p in json_pointer.strip("/").split("/") if p]
        cur = self.data
        for p in parts:
            if isinstance(cur, list):
                cur = cur[int(p)]
            else:
                cur = cur[p]
        rendered = fmt.format(cur) if fmt else str(cur)
        self.entries.append(
            {
                "index": len(self.entries) + 1,
                "source_file": self.manifest_path.name,
                "source_sha256": self.manifest_sha256,
                "json_pointer": json_pointer,
                "raw_value": cur,
                "rendered": rendered,
            }
        )
        return rendered


def build_manifest() -> dict:
    eval_man_p = OUT_DIR / "eval_manifest_seed2050_full_row6_R_P_const_f1200_exe54r_r1.json"
    proc_eval_p = OUT_DIR / "process_provenance_eval_seed2050_full_row6_R_P_const_f1200_exe54r_r1.json"
    grade_prov_p = OUT_DIR / "grade_provenance_seed2050_row6_R_P_const_f1200_exe54r_r1_v3_r1.json"
    timeouts_p = OUT_DIR / "grade_out_row6_R_P_const_seed2050_f1200_exe54r_r1_v3_r1.json.timeouts.json"

    eval_man = json.loads(eval_man_p.read_text(encoding="utf-8"))
    proc_eval = json.loads(proc_eval_p.read_text(encoding="utf-8"))
    grade_prov = json.loads(grade_prov_p.read_text(encoding="utf-8"))
    timeouts_obj = json.loads(timeouts_p.read_text(encoding="utf-8"))

    row_eval = eval_man["rows"]["row6_R_P_const"]
    label_to = timeouts_obj["labels"]["row6_R_P_const_seed2050"]

    abnormal_events = []
    timeout_items = []
    for item_rec in label_to["timed_out_items_detail"]:
        ev0 = item_rec["events"][0] if item_rec["events"] else {}
        for ev in item_rec["events"]:
            if ev["async_exc_rc"] != 1 or ev["alive_after_post_join_1s"]:
                abnormal_events.append(ev)
        timeout_items.append(
            {
                "item_id": item_rec["item_id"],
                "order_index": item_rec["order_index"],
                "elapsed_seconds": round(float(item_rec["elapsed_seconds"]), 3),
                "timeout_event_count": int(item_rec["timeout_event_count"]),
                "timeout_seconds": float(ev0.get("timeout_seconds", 0.0)),
                "async_exc_rc": int(ev0.get("async_exc_rc", 1)),
                "alive_after_post_join_1s": int(bool(ev0.get("alive_after_post_join_1s", False))),
            }
        )

    recheck_required = int(len(abnormal_events) > 0)
    full_sum = label_to["full_1200_summary"]
    ex_sum = label_to["excluding_row_timeouts_summary"]

    manifest = {
        "report_id": "STATUS-EXE54R-10",
        "cc_decision_commit": "350577d45145deb32b3f08801b12b8af2bf71012",
        "generated_at_kst": datetime.now(KST).isoformat(),
        "directives": {
            "exe54r_sha256": sha256_file(
                Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md")
            ),
            "stage_b_4090_decision_sha256": sha256_file(
                Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md")
            ),
            "canonical_grading_decision_sha256": sha256_file(
                Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-CANONICAL-GRADING-20261106.md")
            ),
            "agents_md_sha256": sha256_file(Path(r"D:\AI\cts\AGENTS.md")),
            "h2_comparison_computed": 0,
        },
        "eval_seed2050": {
            "seed": eval_man["seed"],
            "child_pid": proc_eval["child_pid"],
            "returncode": proc_eval["returncode"],
            "elapsed_seconds": proc_eval["elapsed_seconds"],
            "manifest_elapsed_seconds": eval_man["elapsed_seconds"],
            "runner_sha256": proc_eval["runner_sha256"],
            "log_sha256": proc_eval["log_sha256"],
            "gen_sha256": proc_eval["gen_jsonl_sha256"],
            "eval_manifest_sha256": proc_eval["eval_manifest_sha256"],
            "startup_sidecar_sha256": proc_eval["startup_sidecar_sha256"],
            "sitecustomize_loaded": int(eval_man["sitecustomize_loaded"]),
            "usercustomize_loaded": int(eval_man["usercustomize_loaded"]),
            "runtime_loaded_modules_unchanged": int(eval_man["runtime_loaded_modules_unchanged"]),
            "pre_binding_verified": int(eval_man["custom_eval_pre_binding"]["verified"]),
            "post_binding_verified": int(eval_man["custom_eval_post_gen_binding"]["verified"]),
            "donor_self_matches": eval_man["custom_eval_pre_binding"]["donor_self_matches"],
            "n_items": row_eval["n_items"],
            "prefix_tokens_len_min": row_eval["prefix_tokens_len_min"],
            "prefix_tokens_len_median": row_eval["prefix_tokens_len_median"],
            "prefix_tokens_len_max": row_eval["prefix_tokens_len_max"],
            "removed_problem_tokens_len_max": row_eval["removed_problem_tokens_len_max"],
            "prefix_ids_sha256_unique_count": row_eval["prefix_ids_sha256_unique_count"],
            "tokens_mean": row_eval["tokens_mean"],
            "tokens_median": row_eval["tokens_median"],
            "tokens_max": row_eval["tokens_max"],
            "eos_stop_rate": row_eval["eos_stop_rate"],
            "r_ckpt_sha256": eval_man["r_ckpt_sha256"],
            "p_ckpt_sha256": eval_man["p_ckpt_sha256"],
            "eval_ids_sha256": eval_man["custom_eval_pre_binding"]["eval_ids_sha256"],
            "gpu_memory_used_mib": eval_man["gpu"]["selected_gpu"]["memory_used_mib"],
            "gpu_memory_total_mib": eval_man["gpu"]["selected_gpu"]["memory_total_mib"],
            "post_init_bus_verified": int(eval_man["gpu"]["post_init_bus_verification"]["verified"]),
        },
        "v3_r1_grading": {
            "grader_wrapper": grade_prov["grader_wrapper"],
            "grader_wrapper_sha256": grade_prov["grader_wrapper_sha256"],
            "locked_grader_sha256": grade_prov["locked_grader_sha256"],
            "returncode": grade_prov["returncode"],
            "elapsed_seconds": grade_prov["elapsed_seconds"],
            "grade_spec_sha256": grade_prov["grade_spec_sha256"],
            "grade_out_sha256": grade_prov["grade_out_sha256"],
            "grade_timeouts_sidecar_sha256": grade_prov["grade_timeouts_sidecar_sha256"],
            "grade_log_sha256": grade_prov["grade_log_sha256"],
            "timeout_item_count": int(label_to["timeout_item_count"]),
            "timeout_item_ids_in_order": label_to["timeout_item_ids_in_order"],
            "timeout_items": timeout_items,
            "abnormal_timeout_event_count": len(abnormal_events),
            "recheck_required": recheck_required,
            "recheck_status": "재확인 필요" if recheck_required else "정상(async_exc_rc=1, alive_after_post_join_1s=false)",
            "full_1200_summary": {
                "n": full_sum["n"],
                "strict_correct": full_sum["strict_correct"],
                "strict_pct": round(full_sum["strict_correct"] * 100.0 / full_sum["n"], 2),
                "lenient_correct": full_sum["lenient_correct"],
                "lenient_pct": round(full_sum["lenient_correct"] * 100.0 / full_sum["n"], 2),
                "boxed_extracted": full_sum["boxed_extracted"],
                "boxed_pct": round(full_sum["boxed_extracted"] * 100.0 / full_sum["n"], 2),
            },
            "excluding_row_timeouts_summary": {
                "n_non_timeout": ex_sum["n_non_timeout"],
                "strict_correct": ex_sum["strict_correct"],
                "strict_pct": round(ex_sum["strict_correct"] * 100.0 / ex_sum["n_non_timeout"], 2),
                "lenient_correct": ex_sum["lenient_correct"],
                "lenient_pct": round(ex_sum["lenient_correct"] * 100.0 / ex_sum["n_non_timeout"], 2),
                "boxed_extracted": ex_sum["boxed_extracted"],
                "boxed_pct": round(ex_sum["boxed_extracted"] * 100.0 / ex_sum["n_non_timeout"], 2),
            },
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return manifest


def generate_report(manifest: dict) -> None:
    cb = CitationBuilder(MANIFEST_PATH, manifest)
    c = cb.cite

    timeout_cnt = manifest["v3_r1_grading"]["timeout_item_count"]
    timeout_ids_str = str(manifest["v3_r1_grading"]["timeout_item_ids_in_order"])

    lines = [
        "# [STATUS-EXE54R-10] 로컬 RTX 4090 Stage C 보조 행 `Seed 2050 row6_R_P_const` 1,200문항 생성 및 `v3_r1` 채점 보고 (`350577d` 2.1절)",
        "",
        "## 0. 한 줄 요약",
        (
            f"- Principal 승인 및 CC 결정 `{c('/cc_decision_commit')}` (`DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md` 2.1절, SHA256 `{c('/directives/stage_b_4090_decision_sha256')}`)에 따라, "
            f"로컬 RTX 4090에서 진행 중이던 세 번째 보조 행 `Seed {c('/eval_seed2050/seed')} row6_R_P_const` ({c('/eval_seed2050/n_items')}문항) 생성을 끝까지 수행(`returncode = {c('/eval_seed2050/returncode')}`, 소요 `{c('/eval_seed2050/manifest_elapsed_seconds', '{:.2f}')}`초)하고 "
            f"`{c('/v3_r1_grading/grader_wrapper')}` (SHA256 `{c('/v3_r1_grading/grader_wrapper_sha256')}`)로 채점(`returncode = {c('/v3_r1_grading/returncode')}`, 소요 `{c('/v3_r1_grading/elapsed_seconds', '{:.2f}')}`초, "
            f"전체 {c('/v3_r1_grading/full_1200_summary/n')}문항 기준 `strict = {c('/v3_r1_grading/full_1200_summary/strict_correct')}/{c('/v3_r1_grading/full_1200_summary/n')}` (`{c('/v3_r1_grading/full_1200_summary/strict_pct', '{:.2f}')}%`), "
            f"`lenient = {c('/v3_r1_grading/full_1200_summary/lenient_correct')}/{c('/v3_r1_grading/full_1200_summary/n')}` (`{c('/v3_r1_grading/full_1200_summary/lenient_pct', '{:.2f}')}%`), "
            f"`boxed = {c('/v3_r1_grading/full_1200_summary/boxed_extracted')}/{c('/v3_r1_grading/full_1200_summary/n')}` (`{c('/v3_r1_grading/full_1200_summary/boxed_pct', '{:.2f}')}%`), "
            f"타임아웃 문항 `{c('/v3_r1_grading/timeout_item_count')}`개 `{timeout_ids_str}`, 이상 타임아웃 이벤트 `{c('/v3_r1_grading/abnormal_timeout_event_count')}`건, H2 비교 통계 미산출 `{c('/directives/h2_comparison_computed')}`건)한 직후, "
            f"`350577d` 2.3절에 따라 로컬 RTX 4090에서 `dev25` E·Z 확인(`run_dev25_and_compare_4090_bf16.py`)을 즉시 기동하였다."
        ),
        "",
        "## 1. 수행한 것",
        (
            f"1. **로컬 RTX 4090 `Seed {c('/eval_seed2050/seed')} row6_R_P_const` {c('/eval_seed2050/n_items')}문항 자유생성**: `run_and_grade_seed2050_pconst_f1200_r1_v3r1.py` (`child_pid = {c('/eval_seed2050/child_pid')}`, runner SHA256 `{c('/eval_seed2050/runner_sha256')}`)를 통해 `{c('/eval_seed2050/manifest_elapsed_seconds', '{:.2f}')}`초 동안 `gen_row6_R_P_const_seed2050_full_f1200_exe54r_r1.jsonl` (SHA256 `{c('/eval_seed2050/gen_sha256')}`) 및 `eval_manifest_seed2050_full_row6_R_P_const_f1200_exe54r_r1.json` (SHA256 `{c('/eval_seed2050/eval_manifest_sha256')}`)을 산출하였다."
        ),
        (
            f"2. **`codex_grade_local_exe54r_v3_r1.py` 단일 행 채점 및 `.timeouts.json` 검증**: 잠금 채점기(SHA256 `{c('/v3_r1_grading/locked_grader_sha256')}`)를 래핑한 `{c('/v3_r1_grading/grader_wrapper')}`로 `{c('/v3_r1_grading/elapsed_seconds', '{:.2f}')}`초에 채점을 마치고 `grade_out_row6_R_P_const_seed2050_f1200_exe54r_r1_v3_r1.json` (SHA256 `{c('/v3_r1_grading/grade_out_sha256')}`)과 `.timeouts.json` 사이드카(SHA256 `{c('/v3_r1_grading/grade_timeouts_sidecar_sha256')}`)를 기록하였다(타임아웃 문항 `{c('/v3_r1_grading/timeout_item_count')}`개, 이상 이벤트 `{c('/v3_r1_grading/abnormal_timeout_event_count')}`건, `recheck_required = {c('/v3_r1_grading/recheck_required')}`, 상태 `{c('/v3_r1_grading/recheck_status')}`)."
        ),
        (
            "3. **`350577d` 2.3절 `dev25` E·Z 확인 즉시 기동**: `Seed 2050 row6_R_P_const` 종료 직후 Codex 대기 없이(`350577d` 4절) 로컬 RTX 4090에서 `run_dev25_and_compare_4090_bf16.py`를 기동하였다."
        ),
        "",
        "## 2. 결과 표 (숫자만)",
        "",
        "### 표 1: `Seed 2050 row6_R_P_const` 1,200문항 자유생성 무결성 및 토큰 통계",
        "| 항목 | 값 |",
        "| --- | --- |",
        f"| `seed` / `child_pid` / `returncode` | `{c('/eval_seed2050/seed')}` / `{c('/eval_seed2050/child_pid')}` / `{c('/eval_seed2050/returncode')}` |",
        f"| 프로세스 소요(`elapsed_seconds`) / 매니페스트 소요(`manifest_elapsed_seconds`) (초) | `{c('/eval_seed2050/elapsed_seconds', '{:.2f}')}` / `{c('/eval_seed2050/manifest_elapsed_seconds', '{:.2f}')}` |",
        f"| `sitecustomize_loaded` / `usercustomize_loaded` / `runtime_loaded_modules_unchanged` | `{c('/eval_seed2050/sitecustomize_loaded')}` / `{c('/eval_seed2050/usercustomize_loaded')}` / `{c('/eval_seed2050/runtime_loaded_modules_unchanged')}` |",
        f"| `pre_binding_verified` / `post_binding_verified` / `post_init_bus_verified` | `{c('/eval_seed2050/pre_binding_verified')}` / `{c('/eval_seed2050/post_binding_verified')}` / `{c('/eval_seed2050/post_init_bus_verified')}` |",
        f"| `n_items` / `prefix_ids_sha256_unique_count` / `donor_self_matches` | `{c('/eval_seed2050/n_items')}` / `{c('/eval_seed2050/prefix_ids_sha256_unique_count')}` / `{c('/eval_seed2050/donor_self_matches')}` |",
        f"| 프롬프트 토큰 길이 (`min` / `median` / `max`) / 제거된 문제 토큰 최대치 | `{c('/eval_seed2050/prefix_tokens_len_min')}` / `{c('/eval_seed2050/prefix_tokens_len_median')}` / `{c('/eval_seed2050/prefix_tokens_len_max')}` / `{c('/eval_seed2050/removed_problem_tokens_len_max')}` |",
        f"| 생성 토큰 길이 (`tokens_mean` / `tokens_median` / `tokens_max`) | `{c('/eval_seed2050/tokens_mean', '{:.2f}')}` / `{c('/eval_seed2050/tokens_median')}` / `{c('/eval_seed2050/tokens_max')}` |",
        f"| `eos_stop_rate` | `{c('/eval_seed2050/eos_stop_rate', '{:.4f}')}` |",
        f"| `r_ckpt_sha256` | `{c('/eval_seed2050/r_ckpt_sha256')}` |",
        f"| `p_ckpt_sha256` | `{c('/eval_seed2050/p_ckpt_sha256')}` |",
        f"| `eval_ids_sha256` (`F_ids.json`) | `{c('/eval_seed2050/eval_ids_sha256')}` |",
        "",
        "### 표 2: `Seed 2050 row6_R_P_const` 단일 행 `v3_r1` 채점 결과 및 타임아웃 제외 집계 (H2 비교 통계 미산출)",
        "| 집계 구분 | 문항 수 (`n`) | `strict` 정답 수 | `strict` 비율 (%) | `lenient` 정답 수 | `lenient` 비율 (%) | `boxed` 추출 수 | `boxed` 비율 (%) | `v3_r1` 종료 코드 | `v3_r1` 소요(초) | H2 비교 통계 산출 건수 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        f"| 전체 1,200문항 (`full_1200_summary`) | `{c('/v3_r1_grading/full_1200_summary/n')}` | `{c('/v3_r1_grading/full_1200_summary/strict_correct')}` | `{c('/v3_r1_grading/full_1200_summary/strict_pct', '{:.2f}')}` | `{c('/v3_r1_grading/full_1200_summary/lenient_correct')}` | `{c('/v3_r1_grading/full_1200_summary/lenient_pct', '{:.2f}')}` | `{c('/v3_r1_grading/full_1200_summary/boxed_extracted')}` | `{c('/v3_r1_grading/full_1200_summary/boxed_pct', '{:.2f}')}` | `{c('/v3_r1_grading/returncode')}` | `{c('/v3_r1_grading/elapsed_seconds', '{:.2f}')}` | `{c('/directives/h2_comparison_computed')}` |",
        f"| 타임아웃 제외 (`excluding_row_timeouts_summary`) | `{c('/v3_r1_grading/excluding_row_timeouts_summary/n_non_timeout')}` | `{c('/v3_r1_grading/excluding_row_timeouts_summary/strict_correct')}` | `{c('/v3_r1_grading/excluding_row_timeouts_summary/strict_pct', '{:.2f}')}` | `{c('/v3_r1_grading/excluding_row_timeouts_summary/lenient_correct')}` | `{c('/v3_r1_grading/excluding_row_timeouts_summary/lenient_pct', '{:.2f}')}` | `{c('/v3_r1_grading/excluding_row_timeouts_summary/boxed_extracted')}` | `{c('/v3_r1_grading/excluding_row_timeouts_summary/boxed_pct', '{:.2f}')}` | `{c('/v3_r1_grading/returncode')}` | `{c('/v3_r1_grading/elapsed_seconds', '{:.2f}')}` | `{c('/directives/h2_comparison_computed')}` |",
        "",
        "### 표 3: `.timeouts.json` 타임아웃 문항 및 스레드 정리 상태",
        "| 타임아웃 문항 수 | `item_id` | `order_index` | 문항 소요(초) | 이벤트 수 | `timeout_seconds` | `async_exc_rc` | `alive_after_post_join_1s` | 이상 이벤트 수 | `recheck_required` |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    if timeout_cnt == 0:
        lines.append(
            f"| `{c('/v3_r1_grading/timeout_item_count')}` | `-` | `-` | `-` | `0` | `10.0` | `-` | `0` | `{c('/v3_r1_grading/abnormal_timeout_event_count')}` | `{c('/v3_r1_grading/recheck_required')}` |"
        )
    else:
        for idx in range(timeout_cnt):
            lines.append(
                f"| `{c('/v3_r1_grading/timeout_item_count')}` | `{c(f'/v3_r1_grading/timeout_items/{idx}/item_id')}` | `{c(f'/v3_r1_grading/timeout_items/{idx}/order_index')}` | `{c(f'/v3_r1_grading/timeout_items/{idx}/elapsed_seconds', '{:.3f}')}` | `{c(f'/v3_r1_grading/timeout_items/{idx}/timeout_event_count')}` | `{c(f'/v3_r1_grading/timeout_items/{idx}/timeout_seconds')}` | `{c(f'/v3_r1_grading/timeout_items/{idx}/async_exc_rc')}` | `{c(f'/v3_r1_grading/timeout_items/{idx}/alive_after_post_join_1s')}` | `{c('/v3_r1_grading/abnormal_timeout_event_count')}` | `{c('/v3_r1_grading/recheck_required')}` |"
            )

    lines.extend(
        [
            "",
            "## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)",
            f"- `Seed 2050 row6_R_P_const` 생성 및 `v3_r1` 채점에서 비정상 종료 또는 잔류 스레드(`abnormal_timeout_event_count = {c('/v3_r1_grading/abnormal_timeout_event_count')}`) `0`건.",
            "",
            "## 4. 하지 못한 것과 이유",
            f"1. **H2 (`P_const - pure`) 비교 통계 산출 보류**: H1 6행 생성 및 서버 정본 채점 전까지 H2 비교 통계는 산출하지 않는다(`h2_comparison_computed = {c('/directives/h2_comparison_computed')}`).",
            "2. **로컬 RTX 4090 단계 B (`dev25` -> `F` 1,200문항 `encF.pt`·`zstarF.pt`) 및 H1 6행·`row1_pure` 진행 중**: `350577d` 2.3~2.6절 순서에 따라 `dev25` E·Z 확인을 즉시 시작하였다.",
            "",
            "## 5. 재현 명령",
            "```powershell",
            "python -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200\\run_and_grade_seed2050_pconst_f1200_r1_v3r1.py",
            "python -B D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200\\cite_exe54r_status10.py",
            "```",
            "",
            "## 6. 산출물 SHA256",
            "- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.",
            "",
            "## 7. 의견 (판정 아님)",
            "- 보조 행 `row6_R_P_const` 3개 시드(`2047`, `2049`, `2050`)의 생성과 로컬 `v3_r1` 채점이 모두 기록되었다. 이어서 `350577d` 2.3~2.6절에 따라 `dev25` 확인 -> `encF.pt`·`zstarF.pt` 생성 -> H1 6행 -> `row1_pure`를 순서대로 수행한다.",
            "",
        ]
    )

    md_text = "\n".join(lines)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in md_text:
            raise ValueError(f"Forbidden substring {bad!r} found in generated markdown")

    REPORT_PATH.write_text(md_text, encoding="utf-8", newline="\n")

    ledger = {
        "report_file": REPORT_PATH.name,
        "report_sha256": sha256_file(REPORT_PATH),
        "generated_at_kst": datetime.now(KST).isoformat(),
        "total_citations": len(cb.entries),
        "forbidden_substrings_checked": list(FORBIDDEN_SUBSTRINGS),
        "forbidden_substrings_found": 0,
        "citations": cb.entries,
    }
    LEDGER_PATH.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    sums_lines = []
    for f in sorted(OUT_DIR.iterdir(), key=lambda x: x.name):
        if f.is_file() and f.name != "SHA256SUMS.txt":
            sums_lines.append(f"{sha256_file(f)}  {f.name}")
    SHA256SUMS_PATH.write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-OK] {REPORT_PATH.name} citations={len(cb.entries)} files={len(sums_lines)}", flush=True)


if __name__ == "__main__":
    m = build_manifest()
    generate_report(m)
