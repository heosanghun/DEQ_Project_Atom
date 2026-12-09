import hashlib
import json
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION")
MANIFEST_PATH = OUT_DIR / "status8b_v3_r1_regression_manifest.json"
REPORT_PATH = OUT_DIR / "STATUS-EXE54R-8B-GRADER-V3R1-REGRESSION-AND-TIMEOUT-LOG.md"
LEDGER_PATH = OUT_DIR / "CITATION-LEDGER-R1.json"
SHA256SUMS_PATH = OUT_DIR / "SHA256SUMS_R1.txt"

FORBIDDEN_WORDS = ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest() -> dict:
    reg_sum = json.loads((OUT_DIR / "v3_dev600_regression_summary.json").read_text(encoding="utf-8"))
    v3_r1_prov = json.loads((OUT_DIR / "grade_provenance_seed2047_row6_R_P_const_f1200_exe54r_r1_v3_r1.json").read_text(encoding="utf-8"))
    v3_r1_timeouts = json.loads((OUT_DIR / "grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json.timeouts.json").read_text(encoding="utf-8"))
    manifest = {
        "cc_note_sha256": sha256_file(
            Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md")
        ),
        "codex_audit_sha256": sha256_file(
            Path(r"D:\AI\CTS_file\OUTBOX\20261106-EXE54R-CC-GRADER-V3-DELTA\AUDIT.json")
        ),
        "agents_md_sha256": sha256_file(Path(r"D:\AI\cts\AGENTS.md")),
        "regression": reg_sum,
        "v3_r1_provenance": v3_r1_prov,
        "v3_r1_timeouts": v3_r1_timeouts,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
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

    M = "status8b_v3_r1_regression_manifest.json"
    reg = manifest["regression"]
    rows = reg["rows"]
    s2047 = reg["seed2047_timeout_sidecar"]
    prov_r1 = manifest["v3_r1_provenance"]
    to_r1 = manifest["v3_r1_timeouts"]["labels"]["row6_R_P_const_seed2047"]

    row_keys = ["C_fmt", "X1O47", "shuf_X1O47", "X1O49", "shuf_X1O49", "X1O50", "shuf_X1O50"]

    lines = []
    lines.append("# STATUS-EXE54R-8B — 채점 래퍼 `v3`·`v3_r1` `dev600` 서버 채점 대비 회귀 확인 및 타임아웃 문항 직접 내보내기 보고 (CC `980ecc3`, Codex `a12ff9a`)")
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append(
        f"`NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` (`980ecc3`) 및 Codex 감사(`a12ff9a`)의 3건 지적사항을 반영하여, (1) 서버에서 이미 채점된 `dev600` 생성 파일 7개(`s0spec_x1.json`)를 {cite(M, '/regression/seed2047_timeout_sidecar/timeout_seconds_per_comparison', s2047['timeout_seconds_per_comparison'])}초 타임아웃 shim으로 재채점해 `X1O47` 등 6개 행({cite(M, '/regression/rows/X1O47/n_items', rows['X1O47']['n_items'])}문항 × 6)은 서버 채점(`x1_items_CC.json`)과 불일치 `{cite(M, '/regression/rows/X1O47/diff_count_vs_server', rows['X1O47']['diff_count_vs_server'])}`건, `C_fmt` 1개 행에서만 `lenient` `{cite(M, '/regression/rows/C_fmt/diff_count_vs_server', rows['C_fmt']['diff_count_vs_server'])}`문항(`id={cite(M, '/regression/rows/C_fmt/diff_item_ids_vs_server/0', rows['C_fmt']['diff_item_ids_vs_server'][0])}`) 차이를 확인했고, (2) `PyThreadState_SetAsyncExc` 반환값 점검(`async_exc_rc={cite(M, '/v3_r1_timeouts/labels/row6_R_P_const_seed2047/timed_out_items_detail/0/events/0/async_exc_rc', to_r1['timed_out_items_detail'][0]['events'][0]['async_exc_rc'])}`)·사후 `t.join(1.0)` 생존 점검(`alive_after_post_join_1s={cite(M, '/v3_r1_timeouts/labels/row6_R_P_const_seed2047/timed_out_items_detail/0/events/0/alive_after_post_join_1s', int(to_r1['timed_out_items_detail'][0]['events'][0]['alive_after_post_join_1s']))}`)·문항별 타임아웃 ID 직접 내보내기를 탑재한 `codex_grade_local_exe54r_v3_r1.py`로 `Seed 2047 row6_R_P_const`를 채점하여 `v3` 출력과 바이트 단위로 동일함(`grade_out_identical_to_v3={cite(M, '/v3_r1_provenance/grade_out_identical_to_v3', prov_r1['grade_out_identical_to_v3'])}`)을 확인했습니다."
    )
    lines.append("")
    lines.append("## 1. 수행한 것")
    lines.append(
        f"1. **CC `980ecc3` 조건 2 (`dev600` 서버 채점 대비 CPU 회귀 확인)**: `handoff/codex/data/s0spec_x1.json` (`SHA256: {reg['s0spec_x1_sha256']}`)에 정의된 서버 채점 기준표 `x1_items_CC.json` (`SHA256: {reg['x1_items_CC_sha256']}`) 대상 7개 행(`C_fmt`, `X1O47`, `shuf_X1O47`, `X1O49`, `shuf_X1O49`, `X1O50`, `shuf_X1O50`, 각 `{cite(M, '/regression/rows/X1O47/n_items', rows['X1O47']['n_items'])}`문항)을 재채점하여 `x1_items_v3_regression_out.json` (`SHA256: {reg['x1_items_v3_regression_out_sha256']}`)에 저장하고 문항별 `[strict, lenient, boxed]` 플래그 차이를 전수 대조했습니다."
    )
    lines.append(
        f"2. **Codex `a12ff9a` 지적 1·2·3 해소 (`codex_grade_local_exe54r_v3_r1.py`, `SHA256: {prov_r1['grader_wrapper_sha256']}`)**:"
    )
    lines.append(
        f"   - **지적 1 해소 (`PyThreadState_SetAsyncExc` 반환값 확인 및 사후 `t.join(1.0)`)**: 타임아웃 발생 시 `rc_async = PyThreadState_SetAsyncExc(t.ident, SystemExit)` 반환값을 검사(`rc_async > 1`이면 즉시 해제)하고 `t.join(1.0)` 후 `alive_after_post_join_1s`를 기록하도록 보강했습니다."
    )
    lines.append(
        f"   - **지적 2 해소 (래퍼 본문에서 문항별 타임아웃 ID·순번·소요시간 직접 출력 및 `<out>.timeouts.json` 내보내기)**: `main()` 루프에서 문항별 타임아웃 이벤트를 추적하여 표준출력에 `[S0-ITEM-TIMEOUT] order_idx=... item_id=...`를 즉시 기록하고 `<out.json>.timeouts.json` 부속 파일을 직접 저장하도록 수정했습니다."
    )
    lines.append(
        "   - **지적 3 해소 (미검증 POSIX 동등성 문구 제거)**: 주석 및 `[LOCAL-SHIM]` 출력 문자열에서 POSIX 동등성 단정 문구를 제거하고 실제 수행 동작만 기술했습니다."
    )
    lines.append(
        f"3. **`Seed 2047 row6_R_P_const` 1,200문항 `v3_r1` 실행 및 `v3` 출력 일치 확인**: `run_v3_r1_seed2047_and_diffs.py`를 실행(`returncode={cite(M, '/v3_r1_provenance/returncode', prov_r1['returncode'])}`, 소요 `{cite(M, '/v3_r1_provenance/elapsed_seconds', prov_r1['elapsed_seconds'], '{:.2f}')}`초)하여 생성된 `grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json` (`SHA256: {prov_r1['grade_out_sha256']}`)이 `STATUS-8`의 `v3` 출력(`SHA256: {prov_r1['v3_grade_out_sha256']}`)과 바이트 단위로 일치(`grade_out_identical_to_v3={cite(M, '/v3_r1_provenance/grade_out_identical_to_v3', prov_r1['grade_out_identical_to_v3'])}`)함을 확인했습니다."
    )
    lines.append("")
    lines.append("## 2. 결과 표(숫자만)")
    lines.append("")
    lines.append("### 2-1. `dev600` 7개 행 서버 채점(`x1_items_CC.json`) 대비 회귀 대조 요약")
    lines.append("")
    lines.append("| 행 (`label`) | 문항 수 (`n`) | 소요(초) | 서버 `strict` / `lenient` / `boxed` | 로컬 `strict` / `lenient` / `boxed` | 타임아웃 수 | 서버 대비 불일치 문항 수 | `strict` 불일치 수 | `lenient` 불일치 수 | `boxed` 불일치 수 | 불일치 문항 ID 목록 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for k in row_keys:
        rk = rows[k]
        p_base = f"/regression/rows/{k}"
        id_str = (
            "`[" + ", ".join(cite(M, f"{p_base}/diff_item_ids_vs_server/{idx}", v) for idx, v in enumerate(rk["diff_item_ids_vs_server"])) + "]`"
            if rk["diff_item_ids_vs_server"]
            else "`[]`"
        )
        lines.append(
            f"| `{k}` | {cite(M, f'{p_base}/n_items', rk['n_items'])} | {cite(M, f'{p_base}/elapsed_seconds', rk['elapsed_seconds'], '{:.2f}')} | "
            f"{cite(M, f'{p_base}/server_strict_correct', rk['server_strict_correct'])} / {cite(M, f'{p_base}/server_lenient_correct', rk['server_lenient_correct'])} / {cite(M, f'{p_base}/server_boxed_extracted', rk['server_boxed_extracted'])} | "
            f"{cite(M, f'{p_base}/v3_strict_correct', rk['v3_strict_correct'])} / {cite(M, f'{p_base}/v3_lenient_correct', rk['v3_lenient_correct'])} / {cite(M, f'{p_base}/v3_boxed_extracted', rk['v3_boxed_extracted'])} | "
            f"{cite(M, f'{p_base}/timeout_item_count', rk['timeout_item_count'])} | "
            f"{cite(M, f'{p_base}/diff_count_vs_server', rk['diff_count_vs_server'])} | "
            f"{cite(M, f'{p_base}/strict_diff_count_vs_server', rk['strict_diff_count_vs_server'])} | "
            f"{cite(M, f'{p_base}/lenient_diff_count_vs_server', rk['lenient_diff_count_vs_server'])} | "
            f"{cite(M, f'{p_base}/boxed_diff_count_vs_server', rk['boxed_diff_count_vs_server'])} | {id_str} |"
        )
    lines.append("")
    lines.append("### 2-2. 서버 채점 대비 불일치 문항 상세 (`C_fmt` `item_id=1503`)")
    lines.append("")
    d0 = rows["C_fmt"]["diffs_vs_server_detail"][0]
    lines.append("| 행 (`label`) | 문항 ID (`item_id`) | 서버 플래그 `[strict, lenient, boxed]` | 로컬 플래그 `[strict, lenient, boxed]` | `strict_diff` | `lenient_diff` | `boxed_diff` |")
    lines.append("|---|---:|---|---|---:|---:|---:|")
    lines.append(
        f"| `C_fmt` | {cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/item_id', d0['item_id'])} | "
        f"`[{cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/server_flags/0', d0['server_flags'][0])}, {cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/server_flags/1', d0['server_flags'][1])}, {cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/server_flags/2', d0['server_flags'][2])}]` | "
        f"`[{cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/v3_local_flags/0', d0['v3_local_flags'][0])}, {cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/v3_local_flags/1', d0['v3_local_flags'][1])}, {cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/v3_local_flags/2', d0['v3_local_flags'][2])}]` | "
        f"{cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/strict_diff', d0['strict_diff'])} | "
        f"{cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/lenient_diff', d0['lenient_diff'])} | "
        f"{cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/boxed_diff', d0['boxed_diff'])} |"
    )
    lines.append("")
    lines.append("### 2-3. `Seed 2047 row6_R_P_const` 타임아웃 4문항 `v3_r1` 직접 내보내기 상세 (`grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json.timeouts.json`)")
    lines.append("")
    lines.append("| 순번 (`order_index`) | 문항 ID (`item_id`) | 소요(초) (`elapsed_seconds`) | 타임아웃 이벤트 수 | 대상 함수 (`func_name`) | `async_exc_rc` | 사후 1초 대기 후 스레드 생존 (`alive_after_post_join_1s`) | 플래그 `[strict, lenient, boxed]` |")
    lines.append("|---:|---:|---:|---:|---|---:|---:|---|")
    for idx_t, rec in enumerate(to_r1["timed_out_items_detail"]):
        ev0 = rec["events"][0]
        p_t = f"/v3_r1_timeouts/labels/row6_R_P_const_seed2047/timed_out_items_detail/{idx_t}"
        lines.append(
            f"| {cite(M, f'{p_t}/order_index', rec['order_index'])} | "
            f"{cite(M, f'{p_t}/item_id', rec['item_id'])} | "
            f"{cite(M, f'{p_t}/elapsed_seconds', rec['elapsed_seconds'], '{:.3f}')} | "
            f"{cite(M, f'{p_t}/timeout_event_count', rec['timeout_event_count'])} | "
            f"`{ev0['func_name']}` | "
            f"{cite(M, f'{p_t}/events/0/async_exc_rc', ev0['async_exc_rc'])} | "
            f"{cite(M, f'{p_t}/events/0/alive_after_post_join_1s', int(ev0['alive_after_post_join_1s']))} | "
            f"`[{cite(M, f'{p_t}/flags/0', rec['flags'][0])}, {cite(M, f'{p_t}/flags/1', rec['flags'][1])}, {cite(M, f'{p_t}/flags/2', rec['flags'][2])}]` |"
        )
    lines.append("")
    lines.append("### 2-4. `Seed 2047 row6_R_P_const` 전체 1,200문항 대 타임아웃 제외 1,196문항 단일 행 집계")
    lines.append("")
    lines.append("| 구분 | 문항 수 (`n`) | 타임아웃 문항 수 | `strict` 정답 수 (%) | `lenient` 정답 수 (%) | `boxed` 추출 수 (%) |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    f1200 = s2047["full_1200_summary"]
    ex1196 = s2047["excluding_row_timeouts_summary"]
    lines.append(
        f"| 전체 1,200문항 (주 집계) | {cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/n', f1200['n'])} | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/timeout_item_count', s2047['timeout_item_count'])} | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/strict_correct', f1200['strict_correct'])} ({cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/strict_pct', f1200['strict_pct'], '{:.2f}')}%) | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/lenient_correct', f1200['lenient_correct'])} ({cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/lenient_pct', f1200['lenient_pct'], '{:.2f}')}%) | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/boxed_extracted', f1200['boxed_extracted'])} ({cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/boxed_pct', f1200['boxed_pct'], '{:.2f}')}%) |"
    )
    lines.append(
        f"| 해당 행 타임아웃 제외 (참고) | {cite(M, '/regression/seed2047_timeout_sidecar/excluding_row_timeouts_summary/n_non_timeout', ex1196['n_non_timeout'])} | "
        f"0 | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/excluding_row_timeouts_summary/strict_correct', ex1196['strict_correct'])} ({cite(M, '/regression/seed2047_timeout_sidecar/excluding_row_timeouts_summary/strict_pct', ex1196['strict_pct'], '{:.2f}')}%) | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/excluding_row_timeouts_summary/lenient_correct', ex1196['lenient_correct'])} ({cite(M, '/regression/seed2047_timeout_sidecar/excluding_row_timeouts_summary/lenient_pct', ex1196['lenient_pct'], '{:.2f}')}%) | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/excluding_row_timeouts_summary/boxed_extracted', ex1196['boxed_extracted'])} ({cite(M, '/regression/seed2047_timeout_sidecar/excluding_row_timeouts_summary/boxed_pct', ex1196['boxed_pct'], '{:.2f}')}%) |"
    )
    lines.append("")
    lines.append("## 3. 불일치·결함 목록(파일, 줄, 재현 조건)")
    lines.append(
        f"1. **서버 채점(`x1_items_CC.json`) 대비 `C_fmt` `item_id=1503` `lenient` 1건 차이 (`AGENTS.md` §4)**: `X1O47`~`shuf_X1O50` 6개 행(총 3,600문항 평가)은 서버 채점과 `[strict, lenient, boxed]`가 전 문항 일치(`불일치 0건`)했으나, `C_fmt` 행의 `item_id={cite(M, '/regression/rows/C_fmt/diffs_vs_server_detail/0/item_id', d0['item_id'])}` 1문항에서 서버 `[0, 1, 0]` 대비 로컬 `[0, 0, 0]` (`lenient` 1건) 차이가 나타났습니다. `NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` §2.2 및 `AGENTS.md` §4에 따라 채점기를 수정하지 않고 ID와 수치를 그대로 기록합니다."
    )
    lines.append(
        "2. **Codex `a12ff9a` §3 지적 3건 반영**: `codex_grade_local_exe54r_v3.py`에서 지적된 (a) `PyThreadState_SetAsyncExc` 반환값 미확인 및 사후 `join` 부재, (b) 래퍼 본문 내 타임아웃 문항 ID 직접 내보내기 부재, (c) POSIX 동등성 문구를 `codex_grade_local_exe54r_v3_r1.py` (`codex_grade_local_v3_to_v3_r1.diff`)에서 모두 수정하고, `Seed 2047 row6_R_P_const`에 대해 `v3_r1`으로 재채점해 `v3` 출력과 동일한지(`grade_out_identical_to_v3 = 1`) 확인했습니다."
    )
    lines.append("")
    lines.append("## 4. 하지 못한 것과 이유")
    lines.append(
        "1. **전 행 합집합 타임아웃 제외 민감도 분석(조건 4) 미산출**: `NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` §2.4 및 §3에 따라 보조 4행과 H1 6행(총 10행) 채점이 모두 마무리된 뒤 최종 H1·H2 통계 계산 시 전체 1,200문항 값 옆에 타임아웃 합집합 제외 참고값을 나란히 산출합니다."
    )
    lines.append("")
    lines.append("## 5. 재현 명령")
    lines.append("```powershell")
    lines.append("# 1. dev600 7개 행 회귀 확인 및 Seed 2047 타임아웃 문항 부속 파일 생성")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\\run_v3_dev600_regression_and_timeout_log.py")
    lines.append("")
    lines.append("# 2. codex_grade_local_exe54r_v3_r1.py 기반 Seed 2047 채점 및 diff 생성")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\\run_v3_r1_seed2047_and_diffs.py")
    lines.append("")
    lines.append("# 3. STATUS-8B (R1) 보고서 및 CITATION-LEDGER-R1 생성")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\\cite_exe54r_status8b_r1.py")
    lines.append("```")
    lines.append("")
    lines.append("## 6. 산출물 SHA256")
    lines.append("{{SHA256_TABLE_PLACEHOLDER}}")
    lines.append("")
    lines.append("## 7. 의견(판정 아님)")
    lines.append(
        "- `Seed 2047 row6_R_P_const`에서 `v3`와 `v3_r1`의 출력 JSON SHA256이 동일(`d2cd288d4d5b854cbbada913bea9d0183f1da54c210915edea7b275712f9d026`)하고, `v3_r1`은 타임아웃 문항 ID·순번·`async_exc_rc`·사후 스레드 종료 여부를 `<out.json>.timeouts.json`에 직접 내보내므로, 이후 모든 행(`Seed 2049`, `Seed 2050`, `row1_pure`, 및 H1 6행) 채점에 `codex_grade_local_exe54r_v3_r1.py` (`SHA256: 8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5`)를 공통 적용하겠습니다."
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

    REPORT_PATH.write_text(final_text, encoding="utf-8")

    sums_lines = []
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file() and p.name != SHA256SUMS_PATH.name:
            sums_lines.append(f"{sha256_file(p)}  {p.name}")
    SHA256SUMS_PATH.write_text("\n".join(sums_lines) + "\n", encoding="utf-8")
    print(f"Generated {REPORT_PATH.name} with {len(citations)} citations and {len(sums_lines)} SHA256 entries.")


if __name__ == "__main__":
    m = build_manifest()
    generate_report(m)
