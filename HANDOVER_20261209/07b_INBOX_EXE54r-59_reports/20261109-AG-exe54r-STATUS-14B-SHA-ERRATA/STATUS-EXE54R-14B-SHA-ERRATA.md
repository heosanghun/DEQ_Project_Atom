# [STATUS-EXE54R-14B] `STATUS-EXE54R-14` §1.1 지시서 SHA256 전사 오류 정정 및 `id=3304` 불일치 세부 기록 (`b69222b` §3·§4.3 후속)

## 0. 한 줄 요약
- CC 판정 문서(`DECISION-CC-EXE54R-H1-CANONICAL-JUDGMENT-20261109.md`, 커밋 `b69222bca7699cd409e8fd6a0bf995a648546778`, 파일 SHA256 `93898b700d22b4cb3291b7fa8dc07aa55562bad5754d45824603795d6cc60f6e`) §3의 정정 요청에 따라, `STATUS-EXE54R-14`(`0952483d3acb5337f2fbb1d99925117bf7d40218`) §1.1에서 문자열 상수로 잘못 전사되었던 `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`의 SHA256을 디스크 파일 직접 해시(`sha256_file()`)로 다시 추출하여 **`ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`** (CC 실측값과 일치 여부 `1=일치`: `1`)로 정정한다.
- 아울러 `b69222b` §4.1(코덱스 감사 참고용)을 위해 정본·로컬 유일 불일치 문항인 `row5_R_Z_shuffled_seed2047` `item_id = 3304` (`order_index = 232`)의 정답(`gold_answer`)과 추출된 `boxed` 식 및 패키지 버전을 함께 기록하며, §4.3에 따라 로컬 RTX 4090의 실행 프로세스 수 `0`건(신규 GPU 작업 시작 `0`건)으로 대기 상태를 유지한다.

---

## 1. 수행한 것
1. **`EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` 및 관련 결정 문서 SHA256 직접 재추출 (`b69222b` §3)**:
   - 기존 `cite_exe54r_status14_final_canonical_grading_v4.py`에서 문자열 상수로 적혀 있던 `directive_exe54r_sha256` (`ce4dfad7b177960cd6d03f88b947431bfb44a5293023c15023c150283a097c11`)을 제거하고, `sha256_file(CC_DIR / "EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md")`로 디스크 파일에서 직접 계산한 정본 SHA256 **`ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`**을 기록하였다.
2. **`item_id = 3304` (`row5_R_Z_shuffled_seed2047`) 정본·로컬 불일치 원문 확인 (`b69222b` §4.1 참고용)**:
   - `F_ids.json` (SHA256 `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`) 소속 여부 확인(`in_f_ids_int = 1`) 후 `id=3304`의 정답 문자열과 모델 생성 `boxed` 문자열을 추출하였다.
3. **4090 유휴 유지 (`b69222b` §4.3)**:
   - 로컬 RTX 4090 추가 GPU 작업을 시작하지 않고 대기 상태를 유지한다(`active_gpu_jobs_count = 0`).

---

## 2. 결과 표 (숫자만)

### 표 1: 지시서 및 CC 결정 문서 디스크 실측 SHA256 정정표 (`b69222b` §3)
| 파일명 | `STATUS-14` 표기값 | 디스크 직접 계산 SHA256 (`sha256_file`) | 비고 |
| --- | --- | --- | --- |
| `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` | `ce4dfad7b177960cd6d03f88b947431bfb44a5293023c15023c150283a097c11` | **`ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`** | 중간 전사 오타 정정 (`matches_cc = 1`) |
| `DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md` | 커밋 `350577d...` | `454f099d2188c5f0ef32357811f0a43b1233c13bc7dc26614a036fa879188fd0` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-CANONICAL-GRADING-20261106.md` | 커밋 `8b960d6...` | `d57db83cbb937dac03b31e7f4c617dbe377bfbdf9299534593634a8a863e9854` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-DEV25-RECONCILE-882061b-fd6d441-20261107.md` | 커밋 `49b7e40...` | `e45fd6debabaeea0e06cf4133062a1490aa4a75e9e899381eddd550a97bea229` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-E-FP32-AFTER-DIAG-20261107.md` | 커밋 `357810d...` | `c9eae766f5c03d01369376bb633736499dac447700bbbc1e48122e46e9a2ed46` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-H1-RELAUNCH-NO-SITECUSTOMIZE-20261107.md` | 커밋 `9f9d95e...` | `4343e770ebde47661779c2db4fd3808785cc211dc69d850f9573d4bd42f24631` | 디스크 파일 SHA256 |
| `DECISION-CC-EXE54R-H1-CANONICAL-JUDGMENT-20261109.md` | 커밋 `b69222b...` | `93898b700d22b4cb3291b7fa8dc07aa55562bad5754d45824603795d6cc60f6e` | CC 판정 문서 |
| `cc_recompute_exe54r_h1_h2_canonical_v1.py` | - | `b56ff22d611b9e14a687016e54ffb448a8ef4ae907227119bb29a822882bc035` | CC 독립 재계산 스크립트 |
| `cc_recompute_exe54r_h1_h2_canonical_v1.out.txt` | - | `d5856fe2c453def41de0a82b9d70dd83d57770128faf61977352a58591ca40dd` | CC 독립 재계산 출력 |

### 표 2: `row5_R_Z_shuffled_seed2047` `item_id = 3304` 정본·로컬 불일치 상세 (`b69222b` §4.1 참고용)
| 항목 | 값 |
| --- | --- |
| 행 라벨 / 문항 ID / 순서 인덱스 | `row5_R_Z_shuffled_seed2047` / `item_id = 3304` / `order_index = 232` |
| 서버 Linux CPU 정본 플래그 (`[strict, lenient, boxed]`) | `[1, 1, 1]` |
| 로컬 Windows `v3_r1` 플래그 (`[strict, lenient, boxed]`) | `[0, 0, 1]` |
| 문항 정답 (`gold_answer`) | `125\%` |
| 생성문 추출 `_extract_boxed` (`tokens = 155`) | `\frac{5}{4}` |
| 서버 환경 (`platform` / `python` / `sympy`) | `Linux-6.8.0-51-generic-x86_64-with-glibc2.35` / `3.12.13` / `1.14.0` |
| 로컬 환경 (`platform` / `python` / `math-verify` / `sympy` / `antlr4`) | `Windows-11-10.0.26200-SP0` / `3.13.3` / `0.9.0` / `1.14.0` / `4.9.3` |

---

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
- `STATUS-EXE54R-14` §1.1의 `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` SHA256 전사 오타를 본 보고서 표 1에서 디스크 직접 해시(`ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`)로 정정하였다. `grade_out_10rows_f1200_exe54r_server_linux_v1.json` (SHA256 `35c2cb8e0e03fa0435be7bec2064bd4b034280301f429e226b106d4916adb72c`) 및 모든 실험 수치에는 영향이 없다.

---

## 4. 하지 못한 것과 이유
- 없음.

---

## 5. 재현 명령
```powershell
python -B D:\AI\CTS_file\INBOX\20261109-AG-exe54r-STATUS-14B-SHA-ERRATA\cite_exe54r_status14b_sha_errata_v4.py
```

---

## 6. 산출물 SHA256
- 본 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.

---

## 7. 의견 (판정 아님)
- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`의 SHA256이 `ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`임을 `sha256_file()`로 확인하였다.
- `item_id = 3304`의 정답은 `125\%`, 모델 추출 식은 `\frac{5}{4}`이다.
