# STATUS-EXE54R-8B — 채점 래퍼 `v3`·`v3_r1` `dev600` 서버 채점 대비 회귀 확인 및 타임아웃 문항 직접 내보내기 보고 (CC `980ecc3`, Codex `a12ff9a`)

## 0. 한 줄 요약
`NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` (`980ecc3`) 및 Codex 감사(`a12ff9a`)의 3건 지적사항을 반영하여, (1) 서버에서 이미 채점된 `dev600` 생성 파일 7개(`s0spec_x1.json`)를 5초 타임아웃 shim으로 재채점해 `X1O47` 등 6개 행(600문항 × 6)은 서버 채점(`x1_items_CC.json`)과 불일치 `0`건, `C_fmt` 1개 행에서만 `lenient` `1`문항(`id=1503`) 차이를 확인했고, (2) `PyThreadState_SetAsyncExc` 반환값 점검(`async_exc_rc=1`)·사후 `t.join(1.0)` 생존 점검(`alive_after_post_join_1s=0`)·문항별 타임아웃 ID 직접 내보내기를 탑재한 `codex_grade_local_exe54r_v3_r1.py`로 `Seed 2047 row6_R_P_const`를 채점하여 `v3` 출력과 바이트 단위로 동일함(`grade_out_identical_to_v3=1`)을 확인했습니다.

## 1. 수행한 것
1. **CC `980ecc3` 조건 2 (`dev600` 서버 채점 대비 CPU 회귀 확인)**: `handoff/codex/data/s0spec_x1.json` (`SHA256: 52b20a719cbdf667d8b31f9a5927745b137fca94825877be51b1d164fe7a1176`)에 정의된 서버 채점 기준표 `x1_items_CC.json` (`SHA256: afe5764799c8f663c37fdf0aab56b384953bdbcef902b59902e55059dc7de0dc`) 대상 7개 행(`C_fmt`, `X1O47`, `shuf_X1O47`, `X1O49`, `shuf_X1O49`, `X1O50`, `shuf_X1O50`, 각 `600`문항)을 재채점하여 `x1_items_v3_regression_out.json` (`SHA256: c2662fdd9e412a33e33bfa92736450966b41c0ec5fa3f43dd95593a9658885aa`)에 저장하고 문항별 `[strict, lenient, boxed]` 플래그 차이를 전수 대조했습니다.
2. **Codex `a12ff9a` 지적 1·2·3 해소 (`codex_grade_local_exe54r_v3_r1.py`, `SHA256: 8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5`)**:
   - **지적 1 해소 (`PyThreadState_SetAsyncExc` 반환값 확인 및 사후 `t.join(1.0)`)**: 타임아웃 발생 시 `rc_async = PyThreadState_SetAsyncExc(t.ident, SystemExit)` 반환값을 검사(`rc_async > 1`이면 즉시 해제)하고 `t.join(1.0)` 후 `alive_after_post_join_1s`를 기록하도록 보강했습니다.
   - **지적 2 해소 (래퍼 본문에서 문항별 타임아웃 ID·순번·소요시간 직접 출력 및 `<out>.timeouts.json` 내보내기)**: `main()` 루프에서 문항별 타임아웃 이벤트를 추적하여 표준출력에 `[S0-ITEM-TIMEOUT] order_idx=... item_id=...`를 즉시 기록하고 `<out.json>.timeouts.json` 부속 파일을 직접 저장하도록 수정했습니다.
   - **지적 3 해소 (미검증 POSIX 동등성 문구 제거)**: 주석 및 `[LOCAL-SHIM]` 출력 문자열에서 POSIX 동등성 단정 문구를 제거하고 실제 수행 동작만 기술했습니다.
3. **`Seed 2047 row6_R_P_const` 1,200문항 `v3_r1` 실행 및 `v3` 출력 일치 확인**: `run_v3_r1_seed2047_and_diffs.py`를 실행(`returncode=0`, 소요 `80.44`초)하여 생성된 `grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json` (`SHA256: d2cd288d4d5b854cbbada913bea9d0183f1da54c210915edea7b275712f9d026`)이 `STATUS-8`의 `v3` 출력(`SHA256: d2cd288d4d5b854cbbada913bea9d0183f1da54c210915edea7b275712f9d026`)과 바이트 단위로 일치(`grade_out_identical_to_v3=1`)함을 확인했습니다.

## 2. 결과 표(숫자만)

### 2-1. `dev600` 7개 행 서버 채점(`x1_items_CC.json`) 대비 회귀 대조 요약

| 행 (`label`) | 문항 수 (`n`) | 소요(초) | 서버 `strict` / `lenient` / `boxed` | 로컬 `strict` / `lenient` / `boxed` | 타임아웃 수 | 서버 대비 불일치 문항 수 | `strict` 불일치 수 | `lenient` 불일치 수 | `boxed` 불일치 수 | 불일치 문항 ID 목록 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `C_fmt` | 600 | 4.45 | 77 / 94 / 213 | 77 / 93 / 213 | 0 | 1 | 0 | 1 | 0 | `[1503]` |
| `X1O47` | 600 | 4.70 | 43 / 45 / 491 | 43 / 45 / 491 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `shuf_X1O47` | 600 | 4.93 | 36 / 37 / 474 | 36 / 37 / 474 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `X1O49` | 600 | 4.99 | 54 / 56 / 484 | 54 / 56 / 484 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `shuf_X1O49` | 600 | 5.03 | 54 / 54 / 504 | 54 / 54 / 504 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `X1O50` | 600 | 5.09 | 44 / 44 / 517 | 44 / 44 / 517 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `shuf_X1O50` | 600 | 6.33 | 32 / 34 / 532 | 32 / 34 / 532 | 0 | 0 | 0 | 0 | 0 | `[]` |

### 2-2. 서버 채점 대비 불일치 문항 상세 (`C_fmt` `item_id=1503`)

| 행 (`label`) | 문항 ID (`item_id`) | 서버 플래그 `[strict, lenient, boxed]` | 로컬 플래그 `[strict, lenient, boxed]` | `strict_diff` | `lenient_diff` | `boxed_diff` |
|---|---:|---|---|---:|---:|---:|
| `C_fmt` | 1503 | `[0, 1, 0]` | `[0, 0, 0]` | 0 | 1 | 0 |

### 2-3. `Seed 2047 row6_R_P_const` 타임아웃 4문항 `v3_r1` 직접 내보내기 상세 (`grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json.timeouts.json`)

| 순번 (`order_index`) | 문항 ID (`item_id`) | 소요(초) (`elapsed_seconds`) | 타임아웃 이벤트 수 | 대상 함수 (`func_name`) | `async_exc_rc` | 사후 1초 대기 후 스레드 생존 (`alive_after_post_join_1s`) | 플래그 `[strict, lenient, boxed]` |
|---:|---:|---:|---:|---|---:|---:|---|
| 213 | 4595 | 5.049 | 1 | `compare_single_extraction` | 1 | 0 | `[0, 0, 0]` |
| 450 | 3515 | 5.066 | 1 | `compare_single_extraction` | 1 | 0 | `[0, 0, 0]` |
| 675 | 3444 | 11.129 | 1 | `compare_single_extraction` | 1 | 0 | `[0, 0, 0]` |
| 1058 | 4681 | 48.294 | 1 | `compare_single_extraction` | 1 | 0 | `[0, 0, 0]` |

### 2-4. `Seed 2047 row6_R_P_const` 전체 1,200문항 대 타임아웃 제외 1,196문항 단일 행 집계

| 구분 | 문항 수 (`n`) | 타임아웃 문항 수 | `strict` 정답 수 (%) | `lenient` 정답 수 (%) | `boxed` 추출 수 (%) |
|---|---:|---:|---:|---:|---:|
| 전체 1,200문항 (주 집계) | 1200 | 4 | 171 (14.25%) | 195 (16.25%) | 776 (64.67%) |
| 해당 행 타임아웃 제외 (참고) | 1196 | 0 | 171 (14.30%) | 195 (16.30%) | 776 (64.88%) |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
1. **서버 채점(`x1_items_CC.json`) 대비 `C_fmt` `item_id=1503` `lenient` 1건 차이 (`AGENTS.md` §4)**: `X1O47`~`shuf_X1O50` 6개 행(총 3,600문항 평가)은 서버 채점과 `[strict, lenient, boxed]`가 전 문항 일치(`불일치 0건`)했으나, `C_fmt` 행의 `item_id=1503` 1문항에서 서버 `[0, 1, 0]` 대비 로컬 `[0, 0, 0]` (`lenient` 1건) 차이가 나타났습니다. `NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` §2.2 및 `AGENTS.md` §4에 따라 채점기를 수정하지 않고 ID와 수치를 그대로 기록합니다.
2. **Codex `a12ff9a` §3 지적 3건 반영**: `codex_grade_local_exe54r_v3.py`에서 지적된 (a) `PyThreadState_SetAsyncExc` 반환값 미확인 및 사후 `join` 부재, (b) 래퍼 본문 내 타임아웃 문항 ID 직접 내보내기 부재, (c) POSIX 동등성 문구를 `codex_grade_local_exe54r_v3_r1.py` (`codex_grade_local_v3_to_v3_r1.diff`)에서 모두 수정하고, `Seed 2047 row6_R_P_const`에 대해 `v3_r1`으로 재채점해 `v3` 출력과 동일한지(`grade_out_identical_to_v3 = 1`) 확인했습니다.

## 4. 하지 못한 것과 이유
1. **전 행 합집합 타임아웃 제외 민감도 분석(조건 4) 미산출**: `NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` §2.4 및 §3에 따라 보조 4행과 H1 6행(총 10행) 채점이 모두 마무리된 뒤 최종 H1·H2 통계 계산 시 전체 1,200문항 값 옆에 타임아웃 합집합 제외 참고값을 나란히 산출합니다.

## 5. 재현 명령
```powershell
# 1. dev600 7개 행 회귀 확인 및 Seed 2047 타임아웃 문항 부속 파일 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\run_v3_dev600_regression_and_timeout_log.py

# 2. codex_grade_local_exe54r_v3_r1.py 기반 Seed 2047 채점 및 diff 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\run_v3_r1_seed2047_and_diffs.py

# 3. STATUS-8B (R1) 보고서 및 CITATION-LEDGER-R1 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\cite_exe54r_status8b_r1.py
```

## 6. 산출물 SHA256
| 파일명 | SHA256 |
|---|---|
| `CITATION-LEDGER-R1.json` | `5db4f82b0229aeab3de1ce27064303e714cde4fb49907f99f1fee2fbe4245293` |
| `CITATION-LEDGER.json` | `0db51777a5abe273d445143f4d60b4f6786406a2addd3ebf924a032206abd2e4` |
| `cite_exe54r_status8b.py` | `c847682ca097b6abf1ce7bd7f9737fffc6bbce29b9452a858af689296925bf7e` |
| `cite_exe54r_status8b_r1.py` | `9aaed9fa30de57e3e638a2ef4bf3622b78359ecfa6d0f04f2d1996a63572fe8b` |
| `codex_grade_local_exe54r_v3_r1.py` | `8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5` |
| `codex_grade_local_v2_to_v3_r1.diff` | `8a1a15050ee2ad416a312e1dc38ddb68947d167f7e6e2ff3187679370e22c4cd` |
| `codex_grade_local_v3_to_v3_r1.diff` | `64ccf4ecd9d7ef55ee1217bfac76d9cf3df9b51fb085c9d0cc57489111354ba3` |
| `grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json` | `d2cd288d4d5b854cbbada913bea9d0183f1da54c210915edea7b275712f9d026` |
| `grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json.timeouts.json` | `d7de8ba050c25bc689e00a0b8cb8b223ec1fd365d4ed55bd7b2df0606cc22dda` |
| `grade_provenance_seed2047_row6_R_P_const_f1200_exe54r_r1_v3_r1.json` | `642f8b2075946a494fef9acece5653982315cb8c4129ae14c2a62603fd0edbab` |
| `grade_seed2047_row6_R_P_const_f1200_exe54r_r1_v3_r1.log` | `e8b4363d3befb5e4dbf6c65af06e83eea93935bb88619a71af7f841edc0fa9dd` |
| `grade_spec_row6_R_P_const_seed2047_f1200_exe54r_r1_v3_r1.json` | `0c223eb3015558641b52219c1807827e7911266b0aa3d74424f17920078ddc2c` |
| `grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json` | `0839c46207a2969981d5449bcfcce6fb8c9f031c583a66654fb90d7810403cba` |
| `run_v3_dev600_regression_and_timeout_log.py` | `366780f37ac69530cc04fe4c4186baa47c640d7ab9a195300d3f065e66ad648c` |
| `run_v3_r1_seed2047_and_diffs.py` | `264df097bb526f8fe647051178f2f729e5e1db47dc21f982f8f5b9730f5b3896` |
| `SHA256SUMS.txt` | `071695aea27c1ae8c0b277e4f1bc4a50695e54c99ac3daab1b4321a27d06a7a4` |
| `STATUS-EXE54R-8B-GRADER-V3-REGRESSION-AND-TIMEOUT-LOG.md` | `749fcfad2e81cfbc0b0cc2c40941fdb754070b71e4972fe1537abc8b118748a8` |
| `status8b_v3_r1_regression_manifest.json` | `af0ee5006f94aa9a1157489303d3e3bb5651d83d6ac11dd961d8324524a3da9f` |
| `status8b_v3_regression_manifest.json` | `528729004f0712447f5ce52653cdc343cba2cb1f4ae4c373213d304a14f789e4` |
| `v3_dev600_regression_summary.json` | `afb360c6e5205f1e8060ed409c1440f8791cda721a918097a64b6b1cbc5cd70e` |
| `x1_items_v3_regression_out.json` | `c2662fdd9e412a33e33bfa92736450966b41c0ec5fa3f43dd95593a9658885aa` |

## 7. 의견(판정 아님)
- `Seed 2047 row6_R_P_const`에서 `v3`와 `v3_r1`의 출력 JSON SHA256이 동일(`d2cd288d4d5b854cbbada913bea9d0183f1da54c210915edea7b275712f9d026`)하고, `v3_r1`은 타임아웃 문항 ID·순번·`async_exc_rc`·사후 스레드 종료 여부를 `<out.json>.timeouts.json`에 직접 내보내므로, 이후 모든 행(`Seed 2049`, `Seed 2050`, `row1_pure`, 및 H1 6행) 채점에 `codex_grade_local_exe54r_v3_r1.py` (`SHA256: 8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5`)를 공통 적용하겠습니다.
