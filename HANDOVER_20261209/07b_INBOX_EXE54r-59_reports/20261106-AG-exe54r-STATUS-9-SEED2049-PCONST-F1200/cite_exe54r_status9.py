#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-9-SEED2049-PCONST-F1200.md, manifest, CITATION-LEDGER.json, and SHA256SUMS.txt."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200")
MANIFEST_PATH = OUT_DIR / "status9_seed2049_pconst_f1200_manifest.json"
REPORT_PATH = OUT_DIR / "STATUS-EXE54R-9-SEED2049-PCONST-F1200.md"
LEDGER_PATH = OUT_DIR / "CITATION-LEDGER.json"
SHA256SUMS_PATH = OUT_DIR / "SHA256SUMS.txt"

FORBIDDEN_WORDS = ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest() -> dict:
    eval_man = json.loads((OUT_DIR / "eval_manifest_seed2049_full_row6_R_P_const_f1200_exe54r_r1.json").read_text(encoding="utf-8"))
    proc_eval = json.loads((OUT_DIR / "process_provenance_eval_seed2049_full_row6_R_P_const_f1200_exe54r_r1.json").read_text(encoding="utf-8"))
    v2_term = json.loads((OUT_DIR / "v2_grader_termination_seed2049.json").read_text(encoding="utf-8-sig"))
    grade_v2_prov = json.loads((OUT_DIR / "grade_provenance_seed2049_row6_R_P_const_f1200_exe54r_r1_v2.json").read_text(encoding="utf-8"))
    grade_v3r1_prov = json.loads((OUT_DIR / "grade_provenance_seed2049_row6_R_P_const_f1200_exe54r_r1_v3_r1.json").read_text(encoding="utf-8"))
    timeouts_sidecar = json.loads((OUT_DIR / "grade_out_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json.timeouts.json").read_text(encoding="utf-8"))

    row_eval = eval_man["rows"]["row6_R_P_const"]
    label_to = timeouts_sidecar["labels"]["row6_R_P_const_seed2049"]
    to_item0 = label_to["timed_out_items_detail"][0]
    to_ev0 = to_item0["events"][0]

    poll_files = sorted(OUT_DIR.glob("server_gpu_poll_*.json"))
    polls_list = []
    for pf in poll_files:
        po = json.loads(pf.read_text(encoding="utf-8"))
        polls_list.append(
            {
                "file": pf.name,
                "sha256": sha256_file(pf),
                "poll_ts": po["poll_ts"],
                "gpu_count": po["gpu_count"],
                "cuda_probed_gpu_count": po["cuda_probed_gpu_count"],
                "eligible_gpu_count": po["eligible_gpu_count"],
                "autostart_triggered": int(po["autostart_triggered"]),
                "gpu1_mem_mib": po["gpus"][1]["mem_used_mib"],
                "gpu1_probe_rc": po["gpus"][1]["cuda_probe_rc"],
                "gpu3_mem_mib": po["gpus"][3]["mem_used_mib"],
                "gpu3_probe_rc": po["gpus"][3]["cuda_probe_rc"],
            }
        )

    manifest = {
        "directives": {
            "exe54r_sha256": sha256_file(Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md")),
            "reorder_decision_sha256": sha256_file(Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md")),
            "canonical_grading_decision_sha256": sha256_file(Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-CANONICAL-GRADING-20261106.md")),
            "seed2049_switch_note_sha256": sha256_file(Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\NOTE-CC-EXE54R-SEED2049-GRADER-SWITCH-20261106.md")),
            "agents_md_sha256": sha256_file(Path(r"D:\AI\cts\AGENTS.md")),
            "h2_comparison_computed": 0,
        },
        "eval_seed2049": {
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
        "v2_grader_termination": {
            "terminated_pid": v2_term["terminated_pid"],
            "parent_pid": v2_term["parent_pid"],
            "terminated_at_utc": v2_term["terminated_at_utc"],
            "terminated_at_kst": v2_term["terminated_at_kst"],
            "v2_wrapper_sha256": grade_v2_prov["grader_wrapper_sha256"],
            "v2_elapsed_seconds": grade_v2_prov["elapsed_seconds"],
            "v2_returncode": grade_v2_prov["returncode"],
            "v2_spec_sha256": grade_v2_prov["grade_spec_sha256"],
            "v2_log_sha256": grade_v2_prov["grade_log_sha256"],
            "v2_termination_json_sha256": sha256_file(OUT_DIR / "v2_grader_termination_seed2049.json"),
        },
        "v3_r1_grading": {
            "grader_wrapper": grade_v3r1_prov["grader_wrapper"],
            "grader_wrapper_sha256": grade_v3r1_prov["grader_wrapper_sha256"],
            "locked_grader_sha256": grade_v3r1_prov["locked_grader_sha256"],
            "returncode": grade_v3r1_prov["returncode"],
            "elapsed_seconds": grade_v3r1_prov["elapsed_seconds"],
            "grade_spec_sha256": grade_v3r1_prov["grade_spec_sha256"],
            "grade_out_sha256": grade_v3r1_prov["grade_out_sha256"],
            "grade_timeouts_sidecar_sha256": grade_v3r1_prov["grade_timeouts_sidecar_sha256"],
            "grade_log_sha256": grade_v3r1_prov["grade_log_sha256"],
            "timeout_item_count": grade_v3r1_prov["timeout_item_count"],
            "timeout_item_id_0": to_item0["item_id"],
            "timeout_order_index_0": to_item0["order_index"],
            "timeout_elapsed_seconds_0": to_item0["elapsed_seconds"],
            "timeout_event_count_0": to_item0["timeout_event_count"],
            "timeout_seconds_0": to_ev0["timeout_seconds"],
            "async_exc_rc_0": to_ev0["async_exc_rc"],
            "alive_after_post_join_1s_0": int(to_ev0["alive_after_post_join_1s"]),
            "abnormal_timeout_event_count": grade_v3r1_prov["abnormal_timeout_event_count"],
            "recheck_required": grade_v3r1_prov["recheck_required"],
            "recheck_status": grade_v3r1_prov["recheck_status"],
            "full_1200_summary": grade_v3r1_prov["full_1200_summary"],
            "excluding_row_timeouts_summary": grade_v3r1_prov["excluding_row_timeouts_summary"],
        },
        "next_row_diffs": {
            "seed2049_runner_sha256": sha256_file(OUT_DIR / "run_and_grade_seed2049_pconst_f1200_r1.py"),
            "seed2049_to_seed2050_diff_sha256": sha256_file(OUT_DIR / "seed2049_to_seed2050_v3r1.diff"),
            "seed2049_to_row1_pure_diff_sha256": sha256_file(OUT_DIR / "seed2049_to_row1_pure_v3r1.diff"),
        },
        "server_polls_count": len(polls_list),
        "server_polls": polls_list,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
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
    ev = manifest["eval_seed2049"]
    vt = manifest["v2_grader_termination"]
    gr = manifest["v3_r1_grading"]
    f12 = gr["full_1200_summary"]
    ex12 = gr["excluding_row_timeouts_summary"]
    nd = manifest["next_row_diffs"]
    polls = manifest["server_polls"]

    lines = []
    lines.append("# STATUS-EXE54R-9 — 로컬 RTX 4090 Stage C 보조 행 `Seed 2049 row6_R_P_const` 1,200문항 생성·`v3_r1` 채점, `v2` 하위 프로세스 PID 종료 기록 및 서버 30분 주기 점검 보고")
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append(
        f"`DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2 및 `NOTE-CC-EXE54R-SEED2049-GRADER-SWITCH-20261106.md`(`f6b827e`)에 따라 로컬 RTX 4090에서 집합 `F` ({cite(M, '/eval_seed2049/n_items', ev['n_items'])}문항) 대상 두 번째 보조 행 `Seed {cite(M, '/eval_seed2049/seed', ev['seed'])} row6_R_P_const` 자유생성을 수행(`returncode={cite(M, '/eval_seed2049/returncode', ev['returncode'])}`, 소요 `{cite(M, '/eval_seed2049/manifest_elapsed_seconds', ev['manifest_elapsed_seconds'], '{:.2f}')}`초)한 직후 차기 행(`Seed 2050 row6_R_P_const`)을 즉시 기동하고, 멈춘 `v2` 채점 하위 프로세스(`PID={cite(M, '/v2_grader_termination/terminated_pid', vt['terminated_pid'])}`) 하나만 특정해 종료(`2026-11-06T22:55:01.9045469+09:00`)한 뒤 `codex_grade_local_exe54r_v3_r1.py`(`SHA256: {gr['grader_wrapper_sha256'][:16]}...`)로 별도 채점(`returncode={cite(M, '/v3_r1_grading/returncode', gr['returncode'])}`, 소요 `{cite(M, '/v3_r1_grading/elapsed_seconds', gr['elapsed_seconds'], '{:.2f}')}`초, 전체 {cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])}문항 기준 `strict={cite(M, '/v3_r1_grading/full_1200_summary/strict_correct', f12['strict_correct'])}/{cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])}` (`{cite(M, '/v3_r1_grading/full_1200_summary/strict_pct', f12['strict_pct'], '{:.2f}')}%`), `lenient={cite(M, '/v3_r1_grading/full_1200_summary/lenient_correct', f12['lenient_correct'])}/{cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])}` (`{cite(M, '/v3_r1_grading/full_1200_summary/lenient_pct', f12['lenient_pct'], '{:.2f}')}%`), `boxed={cite(M, '/v3_r1_grading/full_1200_summary/boxed_extracted', f12['boxed_extracted'])}/{cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])}` (`{cite(M, '/v3_r1_grading/full_1200_summary/boxed_pct', f12['boxed_pct'], '{:.2f}')}%`), 타임아웃 문항 `{cite(M, '/v3_r1_grading/timeout_item_count', gr['timeout_item_count'])}`개 `[q={cite(M, '/v3_r1_grading/timeout_item_id_0', gr['timeout_item_id_0'])}]`, 이상 이벤트 `{cite(M, '/v3_r1_grading/abnormal_timeout_event_count', gr['abnormal_timeout_event_count'])}`건, H2 비교 통계 미산출 `{cite(M, '/directives/h2_comparison_computed', manifest['directives']['h2_comparison_computed'])}`건)을 마쳤으며, 서버 30분 주기 점검 {cite(M, '/server_polls_count', manifest['server_polls_count'])}회 모두 적격 유휴 GPU `0`개로 기록되었습니다."
    )
    lines.append("")
    lines.append("## 1. 수행한 것")
    lines.append(
        f"1. **로컬 RTX 4090 `Seed 2049 row6_R_P_const` 1,200문항 자유생성**: `run_and_grade_seed2049_pconst_f1200_r1.py`(`SHA256: {nd['seed2049_runner_sha256']}`, `child_pid={cite(M, '/eval_seed2049/child_pid', ev['child_pid'])}`)를 통해 `{cite(M, '/eval_seed2049/manifest_elapsed_seconds', ev['manifest_elapsed_seconds'], '{:.2f}')}`초 동안 `gen_row6_R_P_const_seed2049_full_f1200_exe54r_r1.jsonl`(`SHA256: {ev['gen_sha256']}`, `{cite(M, '/eval_seed2049/n_items', ev['n_items'])}`행)과 `eval_manifest_seed2049_full_row6_R_P_const_f1200_exe54r_r1.json`(`SHA256: {ev['eval_manifest_sha256']}`)을 산출했습니다."
    )
    lines.append(
        f"2. **`NOTE-CC-EXE54R-SEED2049-GRADER-SWITCH-20261106.md` §2.2·§2.3에 따른 차기 행 즉시 기동 및 `v2` 채점 하위 프로세스 단독 종료·보존**: 생성 1,200행과 매니페스트 기록 직후 로컬 RTX 4090에서 세 번째 보조 행인 `Seed 2050 row6_R_P_const`(`run_and_grade_seed2050_pconst_f1200_r1_v3r1.py`, diff `seed2049_to_seed2050_v3r1.diff` `SHA256: {nd['seed2049_to_seed2050_diff_sha256']}`)를 기동했습니다. 이어서 `run_and_grade_seed2049_pconst_f1200_r1.py`(`parent_pid={cite(M, '/v2_grader_termination/parent_pid', vt['parent_pid'])}`)가 끝에서 호출한 로컬 `v2` 채점 하위 프로세스(`codex_grade_local_exe54r_v2.py`, `terminated_pid={cite(M, '/v2_grader_termination/terminated_pid', vt['terminated_pid'])}`)가 `sympy` 심볼릭 비교(`item_id={cite(M, '/v3_r1_grading/timeout_item_id_0', gr['timeout_item_id_0'])}`)에서 대기 중인 것을 확인하고, 해당 `PID={cite(M, '/v2_grader_termination/terminated_pid', vt['terminated_pid'])}` 하나만 `2026-11-06T22:55:01.9045469+09:00`(`UTC: 2026-11-06T13:55:01.9005364Z`)에 종료(`Stop-Process -Id {vt['terminated_pid']} -Force`)하여 `v2_grader_termination_seed2049.json`(`SHA256: {vt['v2_termination_json_sha256']}`)에 기록했습니다. `v2`가 남긴 `grade_spec_row6_R_P_const_seed2049_f1200_exe54r_r1_v2.json`, `grade_seed2049_row6_R_P_const_f1200_exe54r_r1_v2.log`, `grade_provenance_seed2049_row6_R_P_const_f1200_exe54r_r1_v2.json`은 규칙 3에 따라 수정·삭제 없이 그대로 보존했습니다."
    )
    lines.append(
        f"3. **`codex_grade_local_exe54r_v3_r1.py` 별도 채점 및 `.timeouts.json` 이상 여부 검증**: `grade_seed2049_pconst_v3_r1.py`로 `codex_grade_local_exe54r_v3_r1.py`(`SHA256: {gr['grader_wrapper_sha256']}`)를 실행하여 `{cite(M, '/v3_r1_grading/elapsed_seconds', gr['elapsed_seconds'], '{:.2f}')}`초 만에 `grade_out_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json`(`SHA256: {gr['grade_out_sha256']}`)과 `grade_out_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json.timeouts.json`(`SHA256: {gr['grade_timeouts_sidecar_sha256']}`)을 생성했습니다. 타임아웃 발생 문항 `{cite(M, '/v3_r1_grading/timeout_item_count', gr['timeout_item_count'])}`개(`item_id={cite(M, '/v3_r1_grading/timeout_item_id_0', gr['timeout_item_id_0'])}`, `order_index={cite(M, '/v3_r1_grading/timeout_order_index_0', gr['timeout_order_index_0'])}`)의 `async_exc_rc={cite(M, '/v3_r1_grading/async_exc_rc_0', gr['async_exc_rc_0'])}`, `alive_after_post_join_1s={cite(M, '/v3_r1_grading/alive_after_post_join_1s_0', gr['alive_after_post_join_1s_0'])}`임을 확인하여 이상 이벤트 `{cite(M, '/v3_r1_grading/abnormal_timeout_event_count', gr['abnormal_timeout_event_count'])}`건(`recheck_required={cite(M, '/v3_r1_grading/recheck_required', gr['recheck_required'])}`, 상태: `{gr['recheck_status']}`)으로 기록했습니다."
    )
    lines.append(
        f"4. **차기 행(`Seed 2050`, `row1_pure`) 러너의 `v3_r1` 채점 호출 전환 diff 제출 및 30분 주기 서버 GPU 점검 {cite(M, '/server_polls_count', manifest['server_polls_count'])}회**: `NOTE-CC-EXE54R-SEED2049-GRADER-SWITCH-20261106.md` §2.4에 따라 `seed2049_to_seed2050_v3r1.diff`(`SHA256: {nd['seed2049_to_seed2050_diff_sha256']}`)와 `seed2049_to_row1_pure_v3r1.diff`(`SHA256: {nd['seed2049_to_row1_pure_diff_sha256']}`)를 포함했으며, `18:53:21+09:00`부터 `22:53:20+09:00`까지 30분 주기 서버 GPU 점검 {cite(M, '/server_polls_count', manifest['server_polls_count'])}회 결과를 집계했습니다."
    )
    lines.append("")
    lines.append("## 2. 결과 표(숫자만)")
    lines.append("")
    lines.append("### 2-1. `Seed 2049 row6_R_P_const` 1,200문항 자유생성 무결성 및 토큰 통계")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---:|")
    lines.append(f"| 시드 (`seed`) / 자식 PID (`child_pid`) / 종료 코드 (`returncode`) | {cite(M, '/eval_seed2049/seed', ev['seed'])} / {cite(M, '/eval_seed2049/child_pid', ev['child_pid'])} / {cite(M, '/eval_seed2049/returncode', ev['returncode'])} |")
    lines.append(f"| 프로세스 소요 시간 (`elapsed_seconds`) / 매니페스트 소요 시간 (`manifest_elapsed_seconds`) (초) | {cite(M, '/eval_seed2049/elapsed_seconds', ev['elapsed_seconds'], '{:.2f}')} / {cite(M, '/eval_seed2049/manifest_elapsed_seconds', ev['manifest_elapsed_seconds'], '{:.2f}')} |")
    lines.append(f"| `sitecustomize_loaded` / `usercustomize_loaded` / `runtime_loaded_modules_unchanged` | {cite(M, '/eval_seed2049/sitecustomize_loaded', ev['sitecustomize_loaded'])} / {cite(M, '/eval_seed2049/usercustomize_loaded', ev['usercustomize_loaded'])} / {cite(M, '/eval_seed2049/runtime_loaded_modules_unchanged', ev['runtime_loaded_modules_unchanged'])} |")
    lines.append(f"| `pre_binding_verified` / `post_binding_verified` / `post_init_bus_verified` | {cite(M, '/eval_seed2049/pre_binding_verified', ev['pre_binding_verified'])} / {cite(M, '/eval_seed2049/post_binding_verified', ev['post_binding_verified'])} / {cite(M, '/eval_seed2049/post_init_bus_verified', ev['post_init_bus_verified'])} |")
    lines.append(f"| 문항 수 (`n_items`) / 고유 프롬프트 해시 수 (`prefix_ids_sha256_unique_count`) / `donor_self_matches` | {cite(M, '/eval_seed2049/n_items', ev['n_items'])} / {cite(M, '/eval_seed2049/prefix_ids_sha256_unique_count', ev['prefix_ids_sha256_unique_count'])} / {cite(M, '/eval_seed2049/donor_self_matches', ev['donor_self_matches'])} |")
    lines.append(f"| 입력 프롬프트 토큰 길이 (`min` / `median` / `max`) / 제거된 문제 토큰 최대치 | {cite(M, '/eval_seed2049/prefix_tokens_len_min', ev['prefix_tokens_len_min'])} / {cite(M, '/eval_seed2049/prefix_tokens_len_median', ev['prefix_tokens_len_median'])} / {cite(M, '/eval_seed2049/prefix_tokens_len_max', ev['prefix_tokens_len_max'])} / {cite(M, '/eval_seed2049/removed_problem_tokens_len_max', ev['removed_problem_tokens_len_max'])} |")
    lines.append(f"| 생성 토큰 길이 (`tokens_mean` / `tokens_median` / `tokens_max`) | {cite(M, '/eval_seed2049/tokens_mean', ev['tokens_mean'], '{:.2f}')} / {cite(M, '/eval_seed2049/tokens_median', ev['tokens_median'])} / {cite(M, '/eval_seed2049/tokens_max', ev['tokens_max'])} |")
    lines.append(f"| EOS 정지 비율 (`eos_stop_rate`) | {cite(M, '/eval_seed2049/eos_stop_rate', ev['eos_stop_rate'], '{:.4f}')} |")
    lines.append(f"| 초기 GPU 메모리 사용량 / 전체 용량 (MiB) | {cite(M, '/eval_seed2049/gpu_memory_used_mib', ev['gpu_memory_used_mib'])} / {cite(M, '/eval_seed2049/gpu_memory_total_mib', ev['gpu_memory_total_mib'])} |")
    lines.append("")
    lines.append("### 2-2. `Seed 2049 row6_R_P_const` 단일 행 `v3_r1` 채점 결과 및 타임아웃 제외 집계 (H2 비교 통계 미산출)")
    lines.append("")
    lines.append("| 집계 구분 | 문항 수 (`n`) | `strict` 정답 수 | `strict` 비율 (%) | `lenient` 정답 수 | `lenient` 비율 (%) | `boxed` 추출 수 | `boxed` 비율 (%) | `v3_r1` 종료 코드 | `v3_r1` 소요(초) | H2 비교 통계 산출 건수 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    lines.append(
        f"| 전체 1,200문항 (`full_1200_summary`) | {cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])} | {cite(M, '/v3_r1_grading/full_1200_summary/strict_correct', f12['strict_correct'])} | {cite(M, '/v3_r1_grading/full_1200_summary/strict_pct', f12['strict_pct'], '{:.2f}')} | {cite(M, '/v3_r1_grading/full_1200_summary/lenient_correct', f12['lenient_correct'])} | {cite(M, '/v3_r1_grading/full_1200_summary/lenient_pct', f12['lenient_pct'], '{:.2f}')} | {cite(M, '/v3_r1_grading/full_1200_summary/boxed_extracted', f12['boxed_extracted'])} | {cite(M, '/v3_r1_grading/full_1200_summary/boxed_pct', f12['boxed_pct'], '{:.2f}')} | {cite(M, '/v3_r1_grading/returncode', gr['returncode'])} | {cite(M, '/v3_r1_grading/elapsed_seconds', gr['elapsed_seconds'], '{:.2f}')} | {cite(M, '/directives/h2_comparison_computed', manifest['directives']['h2_comparison_computed'])} |"
    )
    lines.append(
        f"| 타임아웃 제외 (`excluding_row_timeouts_summary`) | {cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/n_non_timeout', ex12['n_non_timeout'])} | {cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/strict_correct', ex12['strict_correct'])} | {cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/strict_pct', ex12['strict_pct'], '{:.2f}')} | {cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/lenient_correct', ex12['lenient_correct'])} | {cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/lenient_pct', ex12['lenient_pct'], '{:.2f}')} | {cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/boxed_extracted', ex12['boxed_extracted'])} | {cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/boxed_pct', ex12['boxed_pct'], '{:.2f}')} | {cite(M, '/v3_r1_grading/returncode', gr['returncode'])} | {cite(M, '/v3_r1_grading/elapsed_seconds', gr['elapsed_seconds'], '{:.2f}')} | {cite(M, '/directives/h2_comparison_computed', manifest['directives']['h2_comparison_computed'])} |"
    )
    lines.append("")
    lines.append("### 2-3. `.timeouts.json` 타임아웃 문항 상세 및 `v2` 하위 프로세스 종료 기록")
    lines.append("")
    lines.append("| 구분 | 타임아웃 문항 수 | `item_id` | `order_index` | 문항 소요(초) | 이벤트 수 | `timeout_seconds` | `async_exc_rc` | `alive_after_post_join_1s` | 이상 이벤트 수 | `recheck_required` | 종료한 `v2` PID / 부모 PID | `v2` 대기 소요(초) / 종료 코드 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    lines.append(
        f"| `row6_R_P_const_seed2049` | {cite(M, '/v3_r1_grading/timeout_item_count', gr['timeout_item_count'])} | {cite(M, '/v3_r1_grading/timeout_item_id_0', gr['timeout_item_id_0'])} | {cite(M, '/v3_r1_grading/timeout_order_index_0', gr['timeout_order_index_0'])} | {cite(M, '/v3_r1_grading/timeout_elapsed_seconds_0', gr['timeout_elapsed_seconds_0'], '{:.3f}')} | {cite(M, '/v3_r1_grading/timeout_event_count_0', gr['timeout_event_count_0'])} | {cite(M, '/v3_r1_grading/timeout_seconds_0', gr['timeout_seconds_0'])} | {cite(M, '/v3_r1_grading/async_exc_rc_0', gr['async_exc_rc_0'])} | {cite(M, '/v3_r1_grading/alive_after_post_join_1s_0', gr['alive_after_post_join_1s_0'])} | {cite(M, '/v3_r1_grading/abnormal_timeout_event_count', gr['abnormal_timeout_event_count'])} | {cite(M, '/v3_r1_grading/recheck_required', gr['recheck_required'])} | {cite(M, '/v2_grader_termination/terminated_pid', vt['terminated_pid'])} / {cite(M, '/v2_grader_termination/parent_pid', vt['parent_pid'])} | {cite(M, '/v2_grader_termination/v2_elapsed_seconds', vt['v2_elapsed_seconds'], '{:.2f}')} / {cite(M, '/v2_grader_termination/v2_returncode', vt['v2_returncode'])} |"
    )
    lines.append("")
    lines.append("### 2-4. 30분 주기 서버 GPU 점검 요약 (`18:53:21+09:00` ~ `22:53:20+09:00`, 9회)")
    lines.append("")
    lines.append("| 순번 | 점검 시각 (`poll_ts`) | 전체 GPU 수 | CUDA 프로브 실행 수 | GPU 1 메모리(MiB) / 프로브 `rc` | GPU 3 메모리(MiB) / 프로브 `rc` | 적격 유휴 GPU 수 (`eligible_gpu_count`) | 자동 기동 여부 (`autostart_triggered`) |")
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|")
    for idx, p in enumerate(polls):
        lines.append(
            f"| {idx + 1} | `{p['poll_ts']}` | {cite(M, f'/server_polls/{idx}/gpu_count', p['gpu_count'])} | {cite(M, f'/server_polls/{idx}/cuda_probed_gpu_count', p['cuda_probed_gpu_count'])} | {cite(M, f'/server_polls/{idx}/gpu1_mem_mib', p['gpu1_mem_mib'])} / {cite(M, f'/server_polls/{idx}/gpu1_probe_rc', p['gpu1_probe_rc'])} | {cite(M, f'/server_polls/{idx}/gpu3_mem_mib', p['gpu3_mem_mib'])} / {cite(M, f'/server_polls/{idx}/gpu3_probe_rc', p['gpu3_probe_rc'])} | {cite(M, f'/server_polls/{idx}/eligible_gpu_count', p['eligible_gpu_count'])} | {cite(M, f'/server_polls/{idx}/autostart_triggered', p['autostart_triggered'])} |"
        )
    lines.append("")
    lines.append("## 3. 불일치·결함 목록(파일, 줄, 재현 조건)")
    lines.append(
        f"- **`run_and_grade_seed2049_pconst_f1200_r1.py` 끝의 `v2` 채점 하위 프로세스(`PID={cite(M, '/v2_grader_termination/terminated_pid', vt['terminated_pid'])}`) `sympy` 무한 대기 및 지정 절차에 따른 종료**: `run_and_grade_seed2049_pconst_f1200_r1.py`는 `v3_r1` 도입 전(`18:43+09:00`)에 시작되어 생성 직후 `codex_grade_local_exe54r_v2.py`를 호출했습니다. `Seed {cite(M, '/eval_seed2049/seed', ev['seed'])} row6_R_P_const`의 `order_index={cite(M, '/v3_r1_grading/timeout_order_index_0', gr['timeout_order_index_0'])}` (`item_id={cite(M, '/v3_r1_grading/timeout_item_id_0', gr['timeout_item_id_0'])}`)에서 `compare_single_extraction` 내부 `sympy` 심볼릭 비교가 타임아웃 없이 대기함에 따라, `NOTE-CC-EXE54R-SEED2049-GRADER-SWITCH-20261106.md` §2.3 지시대로 해당 자식 프로세스(`PID={cite(M, '/v2_grader_termination/terminated_pid', vt['terminated_pid'])}`, 부모 `PID={cite(M, '/v2_grader_termination/parent_pid', vt['parent_pid'])}`) 하나만 특정하여 `2026-11-06T22:55:01.9045469+09:00`(`UTC: 2026-11-06T13:55:01.9005364Z`, 대기 `{cite(M, '/v2_grader_termination/v2_elapsed_seconds', vt['v2_elapsed_seconds'], '{:.2f}')}`초)에 종료하고 `v2` 산출 파일은 모두 보존했습니다. 별도 실행한 `codex_grade_local_exe54r_v3_r1.py`에서는 동일 문항(`item_id={cite(M, '/v3_r1_grading/timeout_item_id_0', gr['timeout_item_id_0'])}`)이 `{cite(M, '/v3_r1_grading/timeout_elapsed_seconds_0', gr['timeout_elapsed_seconds_0'], '{:.3f}')}`초에 정상 타임아웃 처리(`async_exc_rc={cite(M, '/v3_r1_grading/async_exc_rc_0', gr['async_exc_rc_0'])}`, `alive_after_post_join_1s={cite(M, '/v3_r1_grading/alive_after_post_join_1s_0', gr['alive_after_post_join_1s_0'])}`)되어 전체 `{cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])}`문항 채점이 `{cite(M, '/v3_r1_grading/elapsed_seconds', gr['elapsed_seconds'], '{:.2f}')}`초에 끝났습니다."
    )
    lines.append("")
    lines.append("## 4. 하지 못한 것과 이유")
    lines.append(
        f"1. **H2(`P_const - pure`) 비교 통계 산출 보류**: `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2 지시에 따라 H1 6행이 모두 끝날 때까지 H2 비교 통계는 산출하지 않았습니다(`{cite(M, '/directives/h2_comparison_computed', manifest['directives']['h2_comparison_computed'])}`건)."
    )
    lines.append(
        "2. **서버 Linux CPU 정본 채점 미실행**: `DECISION-CC-EXE54R-CANONICAL-GRADING-20261106.md` §2에 따라 로컬·서버 생성 10행이 모두 모인 뒤 서버 Linux CPU에서 잠금 채점기(`90cc93e4...`)로 1회 일괄 채점할 예정입니다."
    )
    lines.append(
        f"3. **서버 Stage B(`E_F.pt`, `Z_F.pt`) 자동 기동 미발생**: `18:53:21+09:00`~`22:53:20+09:00` 총 `{cite(M, '/server_polls_count', manifest['server_polls_count'])}`회 점검에서 모두 `eligible_gpu_count={cite(M, '/server_polls/8/eligible_gpu_count', polls[8]['eligible_gpu_count'])}`으로 확인되었습니다."
    )
    lines.append(
        "4. **나머지 Stage C 보조 행 2개(`Seed 2050 row6_R_P_const`, `row1_pure`) 미마무리**: 현재 로컬 RTX 4090에서 세 번째 보조 행인 `Seed 2050 row6_R_P_const`(`run_and_grade_seed2050_pconst_f1200_r1_v3r1.py`) 생성을 진행 중입니다."
    )
    lines.append("")
    lines.append("## 5. 재현 명령")
    lines.append("```powershell")
    lines.append("# 1. Seed 2049 row6_R_P_const 1,200문항 생성 (로컬 RTX 4090)")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200\\run_and_grade_seed2049_pconst_f1200_r1.py")
    lines.append("")
    lines.append("# 2. codex_grade_local_exe54r_v3_r1.py 기반 별도 채점 및 .timeouts.json 생성 (CPU)")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200\\grade_seed2049_pconst_v3_r1.py")
    lines.append("")
    lines.append("# 3. STATUS-9 보고서 및 CITATION-LEDGER 생성")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200\\cite_exe54r_status9.py")
    lines.append("```")
    lines.append("")
    lines.append("## 6. 산출물 SHA256")
    lines.append("{{SHA256_TABLE_PLACEHOLDER}}")
    lines.append("")
    lines.append("## 7. 의견(판정 아님)")
    lines.append(
        f"- `Seed {cite(M, '/eval_seed2049/seed', ev['seed'])} row6_R_P_const`의 로컬 `v3_r1` 단일 행 집계는 전체 `{cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])}`문항 기준 `lenient={cite(M, '/v3_r1_grading/full_1200_summary/lenient_correct', f12['lenient_correct'])}/{cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])}` (`{cite(M, '/v3_r1_grading/full_1200_summary/lenient_pct', f12['lenient_pct'], '{:.2f}')}%`), `strict={cite(M, '/v3_r1_grading/full_1200_summary/strict_correct', f12['strict_correct'])}/{cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])}` (`{cite(M, '/v3_r1_grading/full_1200_summary/strict_pct', f12['strict_pct'], '{:.2f}')}%`), `boxed={cite(M, '/v3_r1_grading/full_1200_summary/boxed_extracted', f12['boxed_extracted'])}/{cite(M, '/v3_r1_grading/full_1200_summary/n', f12['n'])}` (`{cite(M, '/v3_r1_grading/full_1200_summary/boxed_pct', f12['boxed_pct'], '{:.2f}')}%`)이며, 타임아웃 `{cite(M, '/v3_r1_grading/timeout_item_count', gr['timeout_item_count'])}`문항(`item_id={cite(M, '/v3_r1_grading/timeout_item_id_0', gr['timeout_item_id_0'])}`) 제외 `{cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/n_non_timeout', ex12['n_non_timeout'])}`문항 기준 `lenient={cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/lenient_correct', ex12['lenient_correct'])}/{cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/n_non_timeout', ex12['n_non_timeout'])}` (`{cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/lenient_pct', ex12['lenient_pct'], '{:.2f}')}%`), `strict={cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/strict_correct', ex12['strict_correct'])}/{cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/n_non_timeout', ex12['n_non_timeout'])}` (`{cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/strict_pct', ex12['strict_pct'], '{:.2f}')}%`), `boxed={cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/boxed_extracted', ex12['boxed_extracted'])}/{cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/n_non_timeout', ex12['n_non_timeout'])}` (`{cite(M, '/v3_r1_grading/excluding_row_timeouts_summary/boxed_pct', ex12['boxed_pct'], '{:.2f}')}%`)로 기록되었습니다."
    )
    lines.append(
        "- 차기 보조 행(`Seed 2050 row6_R_P_const`, `row1_pure`)은 실행 사본(`run_and_grade_seed2050_pconst_f1200_r1_v3r1.py`, `run_and_grade_row1_pure_seed2047_f1200_r1_v3r1.py`)에서 처음부터 `codex_grade_local_exe54r_v3_r1.py`를 호출합니다."
    )
    lines.append("")

    LEDGER_PATH.write_text(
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
        encoding="utf-8",
        newline="\n",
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

    REPORT_PATH.write_text(final_text, encoding="utf-8", newline="\n")

    sums_lines = []
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file() and p.name != SHA256SUMS_PATH.name:
            sums_lines.append(f"{sha256_file(p)}  {p.name}")
    SHA256SUMS_PATH.write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"Generated {REPORT_PATH.name} with {len(citations)} citations and {len(sums_lines)} SHA256 entries.")


if __name__ == "__main__":
    m = build_manifest()
    generate_report(m)
