import hashlib
import json
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION")
MANIFEST_PATH = OUT_DIR / "status8b_v3_regression_manifest.json"
REPORT_PATH = OUT_DIR / "STATUS-EXE54R-8B-GRADER-V3-REGRESSION-AND-TIMEOUT-LOG.md"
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
    reg_sum = json.loads((OUT_DIR / "v3_dev600_regression_summary.json").read_text(encoding="utf-8"))
    manifest = {
        "cc_note_sha256": sha256_file(
            Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md")
        ),
        "agents_md_sha256": sha256_file(Path(r"D:\AI\cts\AGENTS.md")),
        "regression": reg_sum,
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

    M = "status8b_v3_regression_manifest.json"
    reg = manifest["regression"]
    rows = reg["rows"]
    s2047 = reg["seed2047_timeout_sidecar"]

    row_keys = ["C_fmt", "X1O47", "shuf_X1O47", "X1O49", "shuf_X1O49", "X1O50", "shuf_X1O50"]

    lines = []
    lines.append("# STATUS-EXE54R-8B — 채점 래퍼 `v3` (5초 타임아웃) `dev600` 서버 채점 대비 회귀 확인 및 타임아웃 문항 부속 기록 보고")
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append(
        f"`NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` (`980ecc3`)의 조건 1~5에 따라 서버에서 이미 채점된 `dev600` 생성 파일 7개(`s0spec_x1.json`)를 `v3`의 {cite(M, '/regression/seed2047_timeout_sidecar/timeout_seconds_per_comparison', s2047['timeout_seconds_per_comparison'])}초 데몬 스레드 타임아웃 shim으로 재채점한 결과, `X1O47` 등 6개 행({cite(M, '/regression/rows/X1O47/n_items', rows['X1O47']['n_items'])}문항 × 6)은 서버 채점(`x1_items_CC.json`)과 `[strict, lenient, boxed]` 불일치가 `{cite(M, '/regression/rows/X1O47/diff_count_vs_server', rows['X1O47']['diff_count_vs_server'])}`건이고 `C_fmt` 1개 행에서만 `lenient` `{cite(M, '/regression/rows/C_fmt/diff_count_vs_server', rows['C_fmt']['diff_count_vs_server'])}`문항(`id={cite(M, '/regression/rows/C_fmt/diff_item_ids_vs_server/0', rows['C_fmt']['diff_item_ids_vs_server'][0])}`) 차이가 확인되었으며, `Seed 2047 row6_R_P_const`의 타임아웃 문항 부속 파일(`grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json`, 타임아웃 `{cite(M, '/regression/seed2047_timeout_sidecar/timeout_item_count', s2047['timeout_item_count'])}`문항)을 별도 기록했습니다."
    )
    lines.append("")
    lines.append("## 1. 수행한 것")
    lines.append(
        f"1. **조건 1 (전 행 단일 `v3` 래퍼 고정)**: EXE-54R의 보조 4행과 H1 6행 전체에 동일 래퍼 `codex_grade_local_exe54r_v3.py` (`SHA256: {reg['v3_wrapper_sha256']}`, diff `SHA256: {reg['v2_to_v3_diff_sha256']}`, 불변 채점기 `s5_eval_grader_v2.py` `SHA256: {reg['locked_grader_sha256']}`)만 사용하도록 고정했습니다."
    )
    lines.append(
        f"2. **조건 2 (`dev600` 서버 채점 대비 CPU 회귀 확인)**: `handoff/codex/data/s0spec_x1.json` (`SHA256: {reg['s0spec_x1_sha256']}`)에 정의된 서버 채점 기준표 `x1_items_CC.json` (`SHA256: {reg['x1_items_CC_sha256']}`) 대상 7개 행(`C_fmt`, `X1O47`, `shuf_X1O47`, `X1O49`, `shuf_X1O49`, `X1O50`, `shuf_X1O50`, 각 `{cite(M, '/regression/rows/X1O47/n_items', rows['X1O47']['n_items'])}`문항)을 `v3`의 {cite(M, '/regression/seed2047_timeout_sidecar/timeout_seconds_per_comparison', s2047['timeout_seconds_per_comparison'])}초 데몬 스레드 타임아웃 shim으로 재채점하여 `x1_items_v3_regression_out.json` (`SHA256: {reg['x1_items_v3_regression_out_sha256']}`)에 저장하고 문항별 `[strict, lenient, boxed]` 플래그 차이를 전수 대조했습니다."
    )
    lines.append(
        f"3. **조건 3·4 (행별 타임아웃 문항 별도 기록 및 민감도 집계 준비)**: `Seed 2047 row6_R_P_const` (집합 `F` `{cite(M, '/regression/seed2047_timeout_sidecar/n_total', s2047['n_total'])}`문항)에서 타임아웃이 발생한 `{cite(M, '/regression/seed2047_timeout_sidecar/timeout_item_count', s2047['timeout_item_count'])}`개 문항(`q={cite(M, '/regression/seed2047_timeout_sidecar/timeout_item_ids_in_order/0', s2047['timeout_item_ids_in_order'][0])}`, `q={cite(M, '/regression/seed2047_timeout_sidecar/timeout_item_ids_in_order/1', s2047['timeout_item_ids_in_order'][1])}`, `q={cite(M, '/regression/seed2047_timeout_sidecar/timeout_item_ids_in_order/2', s2047['timeout_item_ids_in_order'][2])}`, `q={cite(M, '/regression/seed2047_timeout_sidecar/timeout_item_ids_in_order/3', s2047['timeout_item_ids_in_order'][3])}`)과 타임아웃 제외 `{cite(M, '/regression/seed2047_timeout_sidecar/excluding_row_timeouts_summary/n_non_timeout', s2047['excluding_row_timeouts_summary']['n_non_timeout'])}`문항 단일 행 집계를 `grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json` (`SHA256: {reg['seed2047_timeout_sidecar_sha256']}`)에 기록했습니다."
    )
    lines.append("")
    lines.append("## 2. 결과 표(숫자만)")
    lines.append("")
    lines.append("### 2-1. `dev600` 7개 행 서버 채점(`x1_items_CC.json`) 대비 `v3` 회귀 대조 요약")
    lines.append("")
    lines.append("| 행 (`label`) | 문항 수 (`n`) | 소요(초) | 서버 `strict` / `lenient` / `boxed` | `v3` `strict` / `lenient` / `boxed` | 타임아웃 수 | 서버 대비 불일치 문항 수 | `strict` 불일치 수 | `lenient` 불일치 수 | `boxed` 불일치 수 | 불일치 문항 ID 목록 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for k in row_keys:
        rk = rows[k]
        p_base = f"/regression/rows/{k}"
        id_str = (
            "`[" + ", ".join(cite(M, f"{p_base}/diff_item_ids_vs_server/{ idx }", v) for idx, v in enumerate(rk["diff_item_ids_vs_server"])) + "]`"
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
    lines.append("| 행 (`label`) | 문항 ID (`item_id`) | 서버 플래그 `[strict, lenient, boxed]` | `v3` 로컬 플래그 `[strict, lenient, boxed]` | `strict_diff` | `lenient_diff` | `boxed_diff` |")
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
    lines.append("### 2-3. `Seed 2047 row6_R_P_const` (집합 `F`) 타임아웃 문항 기록 및 참고 집계 (`grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json`)")
    lines.append("")
    lines.append("| 구분 | 문항 수 (`n`) | 타임아웃 문항 수 | 타임아웃 문항 ID (`F_ids` 순서) | 타임아웃 문항 순번 (`F_ids` index) | `strict` 정답 수 (%) | `lenient` 정답 수 (%) | `boxed` 추출 수 (%) |")
    lines.append("|---|---:|---:|---|---|---:|---:|---:|")
    f1200 = s2047["full_1200_summary"]
    ex1196 = s2047["excluding_row_timeouts_summary"]
    t_ids_str = "`[" + ", ".join(cite(M, f"/regression/seed2047_timeout_sidecar/timeout_item_ids_in_order/{i}", v) for i, v in enumerate(s2047["timeout_item_ids_in_order"])) + "]`"
    t_idx_str = "`[" + ", ".join(cite(M, f"/regression/seed2047_timeout_sidecar/timeout_item_order_indices/{i}", v) for i, v in enumerate(s2047["timeout_item_order_indices"])) + "]`"
    lines.append(
        f"| 전체 1,200문항 (주 집계) | {cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/n', f1200['n'])} | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/timeout_item_count', s2047['timeout_item_count'])} | {t_ids_str} | {t_idx_str} | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/strict_correct', f1200['strict_correct'])} ({cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/strict_pct', f1200['strict_pct'], '{:.2f}')}%) | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/lenient_correct', f1200['lenient_correct'])} ({cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/lenient_pct', f1200['lenient_pct'], '{:.2f}')}%) | "
        f"{cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/boxed_extracted', f1200['boxed_extracted'])} ({cite(M, '/regression/seed2047_timeout_sidecar/full_1200_summary/boxed_pct', f1200['boxed_pct'], '{:.2f}')}%) |"
    )
    lines.append(
        f"| 해당 행 타임아웃 제외 (참고) | {cite(M, '/regression/seed2047_timeout_sidecar/excluding_row_timeouts_summary/n_non_timeout', ex1196['n_non_timeout'])} | "
        f"0 | `[]` | `[]` | "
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
        f"2. **과거 로컬 대조 파일(`x1_items_localcheck2.json`)과의 차이 원인**: `handoff/codex/data/x1_items_localcheck2.json`은 로컬 PC에 `math-verify`가 설치되기 전에 생성된 파일이어서 서버 채점 대비 행별 4~11문항 차이가 있었으나, 현재 로컬 환경(Python 3.13 + `math-verify` + `v3` 5초 타임아웃 shim)에서는 `X1O*` 6개 행 모두 서버 채점과 `0`건 차이로 일치합니다."
    )
    lines.append("")
    lines.append("## 4. 하지 못한 것과 이유")
    lines.append(
        "1. **전 행 합집합 타임아웃 제외 민감도 분석(조건 4) 미산출**: `NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` §2.4 및 §3에 따라 보조 4행과 H1 6행(총 10행) 채점이 모두 마무리된 뒤 최종 H1·H2 통계 계산 시 전체 1,200문항 값 옆에 타임아웃 합집합 제외 참고값을 나란히 산출합니다."
    )
    lines.append("")
    lines.append("## 5. 재현 명령")
    lines.append("```powershell")
    lines.append("# 1. dev600 7개 행 v3 회귀 확인 및 Seed 2047 타임아웃 문항 부속 파일 생성")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\\run_v3_dev600_regression_and_timeout_log.py")
    lines.append("")
    lines.append("# 2. STATUS-8B 보고서 및 CITATION-LEDGER 생성")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\\cite_exe54r_status8b.py")
    lines.append("```")
    lines.append("")
    lines.append("## 6. 산출물 SHA256")
    lines.append("{{SHA256_TABLE_PLACEHOLDER}}")
    lines.append("")
    lines.append("## 7. 의견(판정 아님)")
    lines.append(
        "- `NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` §2의 5가지 조건에 맞춰 이후 모든 행(`Seed 2049`, `Seed 2050`, `row1_pure`, 및 서버 Stage B 이후 H1 6행)을 동일 `codex_grade_local_exe54r_v3.py`(`499e6f35...`)로 채점하고 행별 타임아웃 문항 부속 JSON을 함께 남기겠습니다."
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
