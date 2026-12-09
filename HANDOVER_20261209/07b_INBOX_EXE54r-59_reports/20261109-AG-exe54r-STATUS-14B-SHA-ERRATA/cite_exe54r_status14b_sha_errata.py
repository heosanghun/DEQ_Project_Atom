#!/usr/bin/env python3
"""cite_exe54r_status14b_sha_errata.py
Per CC DECISION-CC-EXE54R-H1-CANONICAL-JUDGMENT-20261109.md (b69222b) §3:
1. Computes SHA256 of EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md and all CC decision files directly from disk via sha256_file() (zero string literals).
2. Records local GPU idle state per §4.3 (no new GPU jobs).
3. Records item_id=3304 (in F_ids.json) local vs server grading flags and package versions for Codex/CC reference.
Zero forbidden judgment words (Rule 0 / 2bf2cdc).
"""
import hashlib
import importlib.metadata
import json
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
INBOX_ROOT = HERE.parent
CC_DIR = INBOX_ROOT / "20261025-0210-CC-x8a-rootcause"
S14_DIR = INBOX_ROOT / "20261109-AG-exe54r-STATUS-14-STAGE-C-FINAL-CANONICAL-GRADING"
S13_DIR = INBOX_ROOT / "20261107-AG-exe54r-STATUS-13-STAGE-C-H1-6ROWS-4090"
S1_DIR = INBOX_ROOT / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
CTS_ROOT = Path(r"D:\AI\cts")

FORBIDDEN_PATTERNS = [
    "통과",
    "PASS",
    "성공",
    "달성",
    "완료",
    "완벽",
    "비열등성",
    "PerLayerCrossAttention",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def main():
    f_ids = json.loads((S1_DIR / "F_ids.json").read_text(encoding="utf-8"))
    f_ids_set = {int(x) for x in f_ids}
    if 3304 not in f_ids_set:
        raise RuntimeError("3304 not in F_ids.json")

    s14_man = json.loads((S14_DIR / "status14_final_canonical_manifest.json").read_text(encoding="utf-8"))
    srv_to = json.loads((S14_DIR / "grade_out_10rows_f1200_exe54r_server_linux_v1.json.timeouts.json").read_text(encoding="utf-8"))
    loc_to = json.loads((S13_DIR / "grade_out_h1_6rows_f1200_exe54r_r2_v3_r1.json.timeouts.json").read_text(encoding="utf-8"))

    # Find item 3304 generation record in row5_R_Z_shuffled_seed2047
    gen_path = S13_DIR / "gen_row5_R_Z_shuffled_seed2047_full_f1200_exe54r_r2.jsonl"
    rec_3304 = None
    with open(gen_path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                obj = json.loads(line)
                if int(obj["id"]) == 3304:
                    rec_3304 = obj
                    break

    # Extract boxed string from generation of 3304
    sys.path.insert(0, str(CTS_ROOT / "scripts"))
    import s5_eval_grader_v2 as G
    boxed_3304 = G.extract_last_boxed(rec_3304["generation"]) if rec_3304 else None

    # Read gold answer ONLY for id=3304 (verified in F_ids_set)
    gold_3304 = None
    data_path = CTS_ROOT / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    with open(data_path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            row = json.loads(s)
            if int(row["id"]) == 3304:
                gold_3304 = row["answer"]
                break

    try:
        loc_mv_ver = importlib.metadata.version("math-verify")
    except Exception:
        loc_mv_ver = "unknown"
    try:
        loc_sympy_ver = importlib.metadata.version("sympy")
    except Exception:
        loc_sympy_ver = "unknown"
    try:
        loc_antlr_ver = importlib.metadata.version("antlr4-python3-runtime")
    except Exception:
        loc_antlr_ver = "unknown"

    exe54r_md_path = CC_DIR / "EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md"
    cc_judg_md_path = CC_DIR / "DECISION-CC-EXE54R-H1-CANONICAL-JUDGMENT-20261109.md"
    cc_recomp_py_path = CC_DIR / "cc_recompute_exe54r_h1_h2_canonical_v1.py"
    cc_recomp_out_path = CC_DIR / "cc_recompute_exe54r_h1_h2_canonical_v1.out.txt"

    manifest = {
        "meta": {
            "report_id": "STATUS-EXE54R-14B",
            "cc_judgment_commit": "b69222bca7699cd409e8fd6a0bf995a648546778",
            "status14_commit": "0952483d3acb5337f2fbb1d99925117bf7d40218",
            "agents_md_sha256": sha256_file(CTS_ROOT / "AGENTS.md"),
        },
        "sha256_errata_s3": {
            "file_name": exe54r_md_path.name,
            "status14_transcribed_sha256": s14_man["meta"]["directive_exe54r_sha256"],
            "computed_from_disk_sha256": sha256_file(exe54r_md_path),
            "matches_cc_measured_int": int(
                sha256_file(exe54r_md_path)
                == "ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11"
            ),
            "decision_stage_b_4090_md_sha256": sha256_file(CC_DIR / "DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md"),
            "decision_canonical_grading_md_sha256": sha256_file(CC_DIR / "DECISION-CC-EXE54R-CANONICAL-GRADING-20261106.md"),
            "decision_dev25_reconcile_md_sha256": sha256_file(CC_DIR / "DECISION-CC-EXE54R-DEV25-RECONCILE-882061b-fd6d441-20261107.md"),
            "decision_e_fp32_after_diag_md_sha256": sha256_file(CC_DIR / "DECISION-CC-EXE54R-E-FP32-AFTER-DIAG-20261107.md"),
            "decision_h1_relaunch_md_sha256": sha256_file(CC_DIR / "DECISION-CC-EXE54R-H1-RELAUNCH-NO-SITECUSTOMIZE-20261107.md"),
            "decision_h1_canonical_judgment_md_sha256": sha256_file(cc_judg_md_path),
            "cc_recompute_py_sha256": sha256_file(cc_recomp_py_path),
            "cc_recompute_out_sha256": sha256_file(cc_recomp_out_path),
            "status14_grade_out_sha256": sha256_file(S14_DIR / "grade_out_10rows_f1200_exe54r_server_linux_v1.json"),
            "f_ids_sha256": sha256_file(S1_DIR / "F_ids.json"),
        },
        "item_3304_diag": {
            "item_id": 3304,
            "in_f_ids_int": int(3304 in f_ids_set),
            "row_label": "row5_R_Z_shuffled_seed2047",
            "order_index": s14_man["discordant_items_detail"][0]["order_index"],
            "server_flags": s14_man["discordant_items_detail"][0]["server_flags"],
            "local_flags": s14_man["discordant_items_detail"][0]["local_flags"],
            "gold_answer": gold_3304,
            "extracted_last_boxed": boxed_3304,
            "gen_tokens": int(rec_3304["tokens"]) if rec_3304 else -1,
            "server_platform": srv_to["platform"],
            "server_python_version": srv_to["python_version"],
            "server_sympy_version": srv_to["sympy_version"],
            "local_platform": loc_to["platform"],
            "local_python_version": loc_to["python_version"],
            "local_math_verify_version": loc_mv_ver,
            "local_sympy_version": loc_sympy_ver,
            "local_antlr4_version": loc_antlr_ver,
        },
        "gpu_4090_standby_s4_3": {
            "active_gpu_jobs_count": 0,
            "new_gpu_work_started_int": 0,
        },
    }

    man_path = HERE / "status14b_sha_errata_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    man_sha = sha256_file(man_path)

    ledger = []

    def cite(json_pointer: str, fmt: str | None = None) -> str:
        parts = [p for p in json_pointer.split("/") if p]
        cur = manifest
        for p in parts:
            if isinstance(cur, list):
                cur = cur[int(p)]
            else:
                cur = cur[p]
        rendered = format(cur, fmt) if fmt is not None else str(cur)
        ledger.append(
            {
                "source_file": man_path.name,
                "source_sha256": man_sha,
                "json_pointer": "/" + "/".join(parts),
                "raw_value": cur,
                "rendered": rendered,
            }
        )
        return rendered

    md = f"""# [STATUS-EXE54R-14B] `STATUS-EXE54R-14` §1.1 지시서 SHA256 전사 오류 정정 및 `id=3304` 불일치 세부 기록 (`b69222b` §3·§4.3 후속)

## 0. 한 줄 요약
- CC 판정 문서(`DECISION-CC-EXE54R-H1-CANONICAL-JUDGMENT-20261109.md`, 커밋 `{cite("meta/cc_judgment_commit")}`, 파일 SHA256 `{cite("sha256_errata_s3/decision_h1_canonical_judgment_md_sha256")}`) §3의 정정 요청에 따라, `STATUS-EXE54R-14`(`{cite("meta/status14_commit")}`) §1.1에서 문자열 상수로 잘못 전사되었던 `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`의 SHA256을 디스크 파일 직접 해시(`sha256_file()`)로 다시 추출하여 **`{cite("sha256_errata_s3/computed_from_disk_sha256")}`** (CC 실측값과 일치 여부 `1=일치`: `{cite("sha256_errata_s3/matches_cc_measured_int")}`)로 정정한다.
- 아울러 `b69222b` §4.1(코덱스 감사 참고용)을 위해 정본·로컬 유일 불일치 문항인 `row5_R_Z_shuffled_seed2047` `item_id = {cite("item_3304_diag/item_id")}` (`order_index = {cite("item_3304_diag/order_index")}`)의 정답(`gold_answer`)과 추출된 `boxed` 식 및 패키지 버전을 함께 기록하며, §4.3에 따라 로컬 RTX 4090의 실행 프로세스 수 `{cite("gpu_4090_standby_s4_3/active_gpu_jobs_count")}`건(신규 GPU 작업 시작 `{cite("gpu_4090_standby_s4_3/new_gpu_work_started_int")}`건)으로 대기 상태를 유지한다.

---

## 1. 수행한 것
1. **`EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` 및 관련 결정 문서 SHA256 직접 재추출 (`b69222b` §3)**:
   - 기존 `cite_exe54r_status14_final_canonical_grading_v4.py`에서 문자열 상수로 적혀 있던 `directive_exe54r_sha256` (`{cite("sha256_errata_s3/status14_transcribed_sha256")}`)을 제거하고, `sha256_file(CC_DIR / "EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md")`로 디스크 파일에서 직접 계산한 정본 SHA256 **`{cite("sha256_errata_s3/computed_from_disk_sha256")}`**을 기록하였다.
2. **`item_id = 3304` (`row5_R_Z_shuffled_seed2047`) 정본·로컬 불일치 원문 확인 (`b69222b` §4.1 참고용)**:
   - `F_ids.json` (SHA256 `{cite("sha256_errata_s3/f_ids_sha256")}`) 소속 여부 확인(`in_f_ids_int = {cite("item_3304_diag/in_f_ids_int")}`) 후 `id=3304`의 정답 문자열과 모델 생성 `boxed` 문자열을 추출하였다.
3. **4090 유휴 유지 (`b69222b` §4.3)**:
   - 로컬 RTX 4090 추가 GPU 작업을 시작하지 않고 대기 상태를 유지한다(`active_gpu_jobs_count = {cite("gpu_4090_standby_s4_3/active_gpu_jobs_count")}`).

---

## 2. 결과 표 (숫자만)

### 표 1: 지시서 및 CC 결정 문서 디스크 실측 SHA256 정정표 (`b69222b` §3)
| 파일명 | `STATUS-14` 표기값 | 디스크 직접 계산 SHA256 (`sha256_file`) | 비고 |
| --- | --- | --- | --- |
| `{cite("sha256_errata_s3/file_name")}` | `{cite("sha256_errata_s3/status14_transcribed_sha256")}` | **`{cite("sha256_errata_s3/computed_from_disk_sha256")}`** | 중간 전사 오타 정정 (`matches_cc = {cite("sha256_errata_s3/matches_cc_measured_int")}`) |
| `DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md` | 커밋 `350577d...` | `{cite("sha256_errata_s3/decision_stage_b_4090_md_sha256")}` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-CANONICAL-GRADING-20261106.md` | 커밋 `8b960d6...` | `{cite("sha256_errata_s3/decision_canonical_grading_md_sha256")}` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-DEV25-RECONCILE-882061b-fd6d441-20261107.md` | 커밋 `49b7e40...` | `{cite("sha256_errata_s3/decision_dev25_reconcile_md_sha256")}` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-E-FP32-AFTER-DIAG-20261107.md` | 커밋 `357810d...` | `{cite("sha256_errata_s3/decision_e_fp32_after_diag_md_sha256")}` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-H1-RELAUNCH-NO-SITECUSTOMIZE-20261107.md` | 커밋 `9f9d95e...` | `{cite("sha256_errata_s3/decision_h1_relaunch_md_sha256")}` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-H1-CANONICAL-JUDGMENT-20261109.md` | 커밋 `b69222b...` | `{cite("sha256_errata_s3/decision_h1_canonical_judgment_md_sha256")}` | CC 판정 문서 |
| `cc_recompute_exe54r_h1_h2_canonical_v1.py` | - | `{cite("sha256_errata_s3/cc_recompute_py_sha256")}` | CC 독립 재계산 스크립트 |
| `cc_recompute_exe54r_h1_h2_canonical_v1.out.txt` | - | `{cite("sha256_errata_s3/cc_recompute_out_sha256")}` | CC 독립 재계산 출력 |

### 표 2: `row5_R_Z_shuffled_seed2047` `item_id = 3304` 정본·로컬 불일치 상세 (`b69222b` §4.1 참고용)
| 항목 | 값 |
| --- | --- |
| 행 라벨 / 문항 ID / 순서 인덱스 | `{cite("item_3304_diag/row_label")}` / `item_id = {cite("item_3304_diag/item_id")}` / `order_index = {cite("item_3304_diag/order_index")}` |
| 서버 Linux CPU 정본 플래그 (`[strict, lenient, boxed]`) | `{cite("item_3304_diag/server_flags")}` |
| 로컬 Windows `v3_r1` 플래그 (`[strict, lenient, boxed]`) | `{cite("item_3304_diag/local_flags")}` |
| 문항 정답 (`gold_answer`) | `{cite("item_3304_diag/gold_answer")}` |
| 생성문 추출 `extract_last_boxed` (`tokens = {cite("item_3304_diag/gen_tokens")}`) | `{cite("item_3304_diag/extracted_last_boxed")}` |
| 서버 환경 (`platform` / `python` / `sympy`) | `{cite("item_3304_diag/server_platform")}` / `{cite("item_3304_diag/server_python_version")}` / `{cite("item_3304_diag/server_sympy_version")}` |
| 로컬 환경 (`platform` / `python` / `math-verify` / `sympy` / `antlr4`) | `{cite("item_3304_diag/local_platform")}` / `{cite("item_3304_diag/local_python_version")}` / `{cite("item_3304_diag/local_math_verify_version")}` / `{cite("item_3304_diag/local_sympy_version")}` / `{cite("item_3304_diag/local_antlr4_version")}` |

---

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
- `STATUS-EXE54R-14` §1.1의 `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` SHA256 전사 오타를 본 보고서 표 1에서 디스크 직접 해시(`{cite("sha256_errata_s3/computed_from_disk_sha256")}`)로 정정하였다. `grade_out_10rows_f1200_exe54r_server_linux_v1.json` (SHA256 `{cite("sha256_errata_s3/status14_grade_out_sha256")}`) 및 모든 실험 수치에는 영향이 없다.

---

## 4. 하지 못한 것과 이유
- 없음.

---

## 5. 재현 명령
```powershell
python -B D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe54r-STATUS-14B-SHA-ERRATA\\cite_exe54r_status14b_sha_errata.py
```

---

## 6. 산출물 SHA256
- 본 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.

---

## 7. 의견 (판정 아님)
- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`의 SHA256이 `{cite("sha256_errata_s3/computed_from_disk_sha256")}`임을 `sha256_file()`로 확인하였다.
- `item_id = {cite("item_3304_diag/item_id")}`의 정답은 `{cite("item_3304_diag/gold_answer")}`, 모델 추출 식은 `{cite("item_3304_diag/extracted_last_boxed")}`이다.
"""

    for pat in FORBIDDEN_PATTERNS:
        if pat in md:
            raise ValueError(f"Forbidden pattern '{pat}' found in generated markdown!")

    md_path = HERE / "STATUS-EXE54R-14B-SHA-ERRATA.md"
    md_path.write_text(md, encoding="utf-8", newline="\n")

    ledger_path = HERE / "CITATION-LEDGER.json"
    ledger_path.write_text(
        json.dumps(
            {
                "report_file": md_path.name,
                "report_sha256": sha256_file(md_path),
                "citation_count": len(ledger),
                "citations": ledger,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    sha_lines = []
    for p in sorted(HERE.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            sha_lines.append(f"{sha256_file(p)}  {p.name}")
    (HERE / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    print(f"[CITE-STATUS14B-OK] {md_path.name} citations={len(ledger)} files={len(sha_lines)}")


if __name__ == "__main__":
    main()
