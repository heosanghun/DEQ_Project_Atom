# STATUS-EXE54R-8B — 채점 래퍼 `v3` (5초 타임아웃) `dev600` 서버 채점 대비 회귀 확인 및 타임아웃 문항 부속 기록 보고

## 0. 한 줄 요약
`NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` (`980ecc3`)의 조건 1~5에 따라 서버에서 이미 채점된 `dev600` 생성 파일 7개(`s0spec_x1.json`)를 `v3`의 5초 데몬 스레드 타임아웃 shim으로 재채점한 결과, `X1O47` 등 6개 행(600문항 × 6)은 서버 채점(`x1_items_CC.json`)과 `[strict, lenient, boxed]` 불일치가 `0`건이고 `C_fmt` 1개 행에서만 `lenient` `1`문항(`id=1503`) 차이가 확인되었으며, `Seed 2047 row6_R_P_const`의 타임아웃 문항 부속 파일(`grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json`, 타임아웃 `4`문항)을 별도 기록했습니다.

## 1. 수행한 것
1. **조건 1 (전 행 단일 `v3` 래퍼 고정)**: EXE-54R의 보조 4행과 H1 6행 전체에 동일 래퍼 `codex_grade_local_exe54r_v3.py` (`SHA256: 499e6f35ee955126f32f6bf09487b252cb57be2242693d4c6dd70782afd8af25`, diff `SHA256: 0b511930882873417b2e1441c1edfa24bb3fa3f92f14a5ddb6c06725bcc67448`, 불변 채점기 `s5_eval_grader_v2.py` `SHA256: 90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`)만 사용하도록 고정했습니다.
2. **조건 2 (`dev600` 서버 채점 대비 CPU 회귀 확인)**: `handoff/codex/data/s0spec_x1.json` (`SHA256: 52b20a719cbdf667d8b31f9a5927745b137fca94825877be51b1d164fe7a1176`)에 정의된 서버 채점 기준표 `x1_items_CC.json` (`SHA256: afe5764799c8f663c37fdf0aab56b384953bdbcef902b59902e55059dc7de0dc`) 대상 7개 행(`C_fmt`, `X1O47`, `shuf_X1O47`, `X1O49`, `shuf_X1O49`, `X1O50`, `shuf_X1O50`, 각 `600`문항)을 `v3`의 5초 데몬 스레드 타임아웃 shim으로 재채점하여 `x1_items_v3_regression_out.json` (`SHA256: c2662fdd9e412a33e33bfa92736450966b41c0ec5fa3f43dd95593a9658885aa`)에 저장하고 문항별 `[strict, lenient, boxed]` 플래그 차이를 전수 대조했습니다.
3. **조건 3·4 (행별 타임아웃 문항 별도 기록 및 민감도 집계 준비)**: `Seed 2047 row6_R_P_const` (집합 `F` `1200`문항)에서 타임아웃이 발생한 `4`개 문항(`q=4595`, `q=3515`, `q=3444`, `q=4681`)과 타임아웃 제외 `1196`문항 단일 행 집계를 `grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json` (`SHA256: 0839c46207a2969981d5449bcfcce6fb8c9f031c583a66654fb90d7810403cba`)에 기록했습니다.

## 2. 결과 표(숫자만)

### 2-1. `dev600` 7개 행 서버 채점(`x1_items_CC.json`) 대비 `v3` 회귀 대조 요약

| 행 (`label`) | 문항 수 (`n`) | 소요(초) | 서버 `strict` / `lenient` / `boxed` | `v3` `strict` / `lenient` / `boxed` | 타임아웃 수 | 서버 대비 불일치 문항 수 | `strict` 불일치 수 | `lenient` 불일치 수 | `boxed` 불일치 수 | 불일치 문항 ID 목록 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `C_fmt` | 600 | 4.45 | 77 / 94 / 213 | 77 / 93 / 213 | 0 | 1 | 0 | 1 | 0 | `[1503]` |
| `X1O47` | 600 | 4.70 | 43 / 45 / 491 | 43 / 45 / 491 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `shuf_X1O47` | 600 | 4.93 | 36 / 37 / 474 | 36 / 37 / 474 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `X1O49` | 600 | 4.99 | 54 / 56 / 484 | 54 / 56 / 484 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `shuf_X1O49` | 600 | 5.03 | 54 / 54 / 504 | 54 / 54 / 504 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `X1O50` | 600 | 5.09 | 44 / 44 / 517 | 44 / 44 / 517 | 0 | 0 | 0 | 0 | 0 | `[]` |
| `shuf_X1O50` | 600 | 6.33 | 32 / 34 / 532 | 32 / 34 / 532 | 0 | 0 | 0 | 0 | 0 | `[]` |

### 2-2. 서버 채점 대비 불일치 문항 상세 (`C_fmt` `item_id=1503`)

| 행 (`label`) | 문항 ID (`item_id`) | 서버 플래그 `[strict, lenient, boxed]` | `v3` 로컬 플래그 `[strict, lenient, boxed]` | `strict_diff` | `lenient_diff` | `boxed_diff` |
|---|---:|---|---|---:|---:|---:|
| `C_fmt` | 1503 | `[0, 1, 0]` | `[0, 0, 0]` | 0 | 1 | 0 |

### 2-3. `Seed 2047 row6_R_P_const` (집합 `F`) 타임아웃 문항 기록 및 참고 집계 (`grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json`)

| 구분 | 문항 수 (`n`) | 타임아웃 문항 수 | 타임아웃 문항 ID (`F_ids` 순서) | 타임아웃 문항 순번 (`F_ids` index) | `strict` 정답 수 (%) | `lenient` 정답 수 (%) | `boxed` 추출 수 (%) |
|---|---:|---:|---|---|---:|---:|---:|
| 전체 1,200문항 (주 집계) | 1200 | 4 | `[4595, 3515, 3444, 4681]` | `[213, 450, 675, 1058]` | 171 (14.25%) | 195 (16.25%) | 776 (64.67%) |
| 해당 행 타임아웃 제외 (참고) | 1196 | 0 | `[]` | `[]` | 171 (14.30%) | 195 (16.30%) | 776 (64.88%) |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
1. **서버 채점(`x1_items_CC.json`) 대비 `C_fmt` `item_id=1503` `lenient` 1건 차이 (`AGENTS.md` §4)**: `X1O47`~`shuf_X1O50` 6개 행(총 3,600문항 평가)은 서버 채점과 `[strict, lenient, boxed]`가 전 문항 일치(`불일치 0건`)했으나, `C_fmt` 행의 `item_id=1503` 1문항에서 서버 `[0, 1, 0]` 대비 로컬 `[0, 0, 0]` (`lenient` 1건) 차이가 나타났습니다. `NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` §2.2 및 `AGENTS.md` §4에 따라 채점기를 수정하지 않고 ID와 수치를 그대로 기록합니다.
2. **과거 로컬 대조 파일(`x1_items_localcheck2.json`)과의 차이 원인**: `handoff/codex/data/x1_items_localcheck2.json`은 로컬 PC에 `math-verify`가 설치되기 전에 생성된 파일이어서 서버 채점 대비 행별 4~11문항 차이가 있었으나, 현재 로컬 환경(Python 3.13 + `math-verify` + `v3` 5초 타임아웃 shim)에서는 `X1O*` 6개 행 모두 서버 채점과 `0`건 차이로 일치합니다.

## 4. 하지 못한 것과 이유
1. **전 행 합집합 타임아웃 제외 민감도 분석(조건 4) 미산출**: `NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` §2.4 및 §3에 따라 보조 4행과 H1 6행(총 10행) 채점이 모두 마무리된 뒤 최종 H1·H2 통계 계산 시 전체 1,200문항 값 옆에 타임아웃 합집합 제외 참고값을 나란히 산출합니다.

## 5. 재현 명령
```powershell
# 1. dev600 7개 행 v3 회귀 확인 및 Seed 2047 타임아웃 문항 부속 파일 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\run_v3_dev600_regression_and_timeout_log.py

# 2. STATUS-8B 보고서 및 CITATION-LEDGER 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION\cite_exe54r_status8b.py
```

## 6. 산출물 SHA256
| 파일명 | SHA256 |
|---|---|
| `CITATION-LEDGER.json` | `0db51777a5abe273d445143f4d60b4f6786406a2addd3ebf924a032206abd2e4` |
| `cite_exe54r_status8b.py` | `c847682ca097b6abf1ce7bd7f9737fffc6bbce29b9452a858af689296925bf7e` |
| `grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json` | `0839c46207a2969981d5449bcfcce6fb8c9f031c583a66654fb90d7810403cba` |
| `run_v3_dev600_regression_and_timeout_log.py` | `366780f37ac69530cc04fe4c4186baa47c640d7ab9a195300d3f065e66ad648c` |
| `status8b_v3_regression_manifest.json` | `528729004f0712447f5ce52653cdc343cba2cb1f4ae4c373213d304a14f789e4` |
| `v3_dev600_regression_summary.json` | `afb360c6e5205f1e8060ed409c1440f8791cda721a918097a64b6b1cbc5cd70e` |
| `x1_items_v3_regression_out.json` | `c2662fdd9e412a33e33bfa92736450966b41c0ec5fa3f43dd95593a9658885aa` |

## 7. 의견(판정 아님)
- `NOTE-CC-EXE54R-GRADER-V3-CONDITIONS-20261106.md` §2의 5가지 조건에 맞춰 이후 모든 행(`Seed 2049`, `Seed 2050`, `row1_pure`, 및 서버 Stage B 이후 H1 6행)을 동일 `codex_grade_local_exe54r_v3.py`(`499e6f35...`)로 채점하고 행별 타임아웃 문항 부속 JSON을 함께 남기겠습니다.
