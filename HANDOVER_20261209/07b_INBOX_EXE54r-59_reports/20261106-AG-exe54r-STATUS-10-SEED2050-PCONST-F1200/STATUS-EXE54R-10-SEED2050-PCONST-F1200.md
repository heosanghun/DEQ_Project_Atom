# [STATUS-EXE54R-10] 로컬 RTX 4090 Stage C 보조 행 `Seed 2050 row6_R_P_const` 1,200문항 생성 및 `v3_r1` 채점 보고 (`350577d` 2.1절)

## 0. 한 줄 요약
- Principal 승인 및 CC 결정 `350577d45145deb32b3f08801b12b8af2bf71012` (`DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md` 2.1절, SHA256 `454f099d2188c5f0ef32357811f0a43b1233c13bc7dc26614a036fa879188fd0`)에 따라, 로컬 RTX 4090에서 진행 중이던 세 번째 보조 행 `Seed 2050 row6_R_P_const` (1200문항) 생성을 끝까지 수행(`returncode = 0`, 소요 `14926.39`초)하고 `codex_grade_local_exe54r_v3_r1.py` (SHA256 `8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5`)로 채점(`returncode = 0`, 소요 `21.16`초, 전체 1200문항 기준 `strict = 191/1200` (`15.92%`), `lenient = 208/1200` (`17.33%`), `boxed = 812/1200` (`67.67%`), 타임아웃 문항 `2`개 `[4595, 3544]`, 이상 타임아웃 이벤트 `0`건, H2 비교 통계 미산출 `0`건)한 직후, `350577d` 2.3절에 따라 로컬 RTX 4090에서 `dev25` E·Z 확인(`run_dev25_and_compare_4090_bf16.py`)을 즉시 기동하였다.

## 1. 수행한 것
1. **로컬 RTX 4090 `Seed 2050 row6_R_P_const` 1200문항 자유생성**: `run_and_grade_seed2050_pconst_f1200_r1_v3r1.py` (`child_pid = 75020`, runner SHA256 `d40c931bfcddfd88ecf25abd6bf48d31e5963d6ce1dd575ac85b397f3459da22`)를 통해 `14926.39`초 동안 `gen_row6_R_P_const_seed2050_full_f1200_exe54r_r1.jsonl` (SHA256 `789e0a9dc3f93f34d10b3c6863e836addb66ef40879e756b0d9b6e0d00c75f17`) 및 `eval_manifest_seed2050_full_row6_R_P_const_f1200_exe54r_r1.json` (SHA256 `e0130d9da62b5cfefe142505b1a1017c664bf3fc6393fe09ff789cbcae6edaba`)을 산출하였다.
2. **`codex_grade_local_exe54r_v3_r1.py` 단일 행 채점 및 `.timeouts.json` 검증**: 잠금 채점기(SHA256 `90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`)를 래핑한 `codex_grade_local_exe54r_v3_r1.py`로 `21.16`초에 채점을 마치고 `grade_out_row6_R_P_const_seed2050_f1200_exe54r_r1_v3_r1.json` (SHA256 `f49909b8d0c19f0e8631b51b59c0b706e2571e16158082e19171830676e0143d`)과 `.timeouts.json` 사이드카(SHA256 `41d9d1d4431c151d366165e511c9237b43e03eca025e9c0724e74d9e4242ef81`)를 기록하였다(타임아웃 문항 `2`개, 이상 이벤트 `0`건, `recheck_required = 0`, 상태 `정상(async_exc_rc=1, alive_after_post_join_1s=false)`).
3. **`350577d` 2.3절 `dev25` E·Z 확인 즉시 기동**: `Seed 2050 row6_R_P_const` 종료 직후 Codex 대기 없이(`350577d` 4절) 로컬 RTX 4090에서 `run_dev25_and_compare_4090_bf16.py`를 기동하였다.

## 2. 결과 표 (숫자만)

### 표 1: `Seed 2050 row6_R_P_const` 1,200문항 자유생성 무결성 및 토큰 통계
| 항목 | 값 |
| --- | --- |
| `seed` / `child_pid` / `returncode` | `2050` / `75020` / `0` |
| 프로세스 소요(`elapsed_seconds`) / 매니페스트 소요(`manifest_elapsed_seconds`) (초) | `14929.52` / `14926.39` |
| `sitecustomize_loaded` / `usercustomize_loaded` / `runtime_loaded_modules_unchanged` | `0` / `0` / `1` |
| `pre_binding_verified` / `post_binding_verified` / `post_init_bus_verified` | `1` / `1` / `1` |
| `n_items` / `prefix_ids_sha256_unique_count` / `donor_self_matches` | `1200` / `1200` / `0` |
| 프롬프트 토큰 길이 (`min` / `median` / `max`) / 제거된 문제 토큰 최대치 | `27` / `68` / `1692` / `0` |
| 생성 토큰 길이 (`tokens_mean` / `tokens_median` / `tokens_max`) | `239.38` / `170` / `512` |
| `eos_stop_rate` | `0.7650` |
| `r_ckpt_sha256` | `dfda77f14f8bc9ef30c73358484b9730ce69b89cc128af46f46fcb95fd0f1964` |
| `p_ckpt_sha256` | `2cdf697f00efe007967de4e6a65943866afae12263d9d205c68532d3bd82e763` |
| `eval_ids_sha256` (`F_ids.json`) | `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21` |

### 표 2: `Seed 2050 row6_R_P_const` 단일 행 `v3_r1` 채점 결과 및 타임아웃 제외 집계 (H2 비교 통계 미산출)
| 집계 구분 | 문항 수 (`n`) | `strict` 정답 수 | `strict` 비율 (%) | `lenient` 정답 수 | `lenient` 비율 (%) | `boxed` 추출 수 | `boxed` 비율 (%) | `v3_r1` 종료 코드 | `v3_r1` 소요(초) | H2 비교 통계 산출 건수 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 전체 1,200문항 (`full_1200_summary`) | `1200` | `191` | `15.92` | `208` | `17.33` | `812` | `67.67` | `0` | `21.16` | `0` |
| 타임아웃 제외 (`excluding_row_timeouts_summary`) | `1198` | `191` | `15.94` | `208` | `17.36` | `812` | `67.78` | `0` | `21.16` | `0` |

### 표 3: `.timeouts.json` 타임아웃 문항 및 스레드 정리 상태
| 타임아웃 문항 수 | `item_id` | `order_index` | 문항 소요(초) | 이벤트 수 | `timeout_seconds` | `async_exc_rc` | `alive_after_post_join_1s` | 이상 이벤트 수 | `recheck_required` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `2` | `4595` | `213` | `5.067` | `1` | `5.0` | `1` | `0` | `0` | `0` |
| `2` | `3544` | `786` | `5.048` | `1` | `5.0` | `1` | `0` | `0` | `0` |

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
- `Seed 2050 row6_R_P_const` 생성 및 `v3_r1` 채점에서 비정상 종료 또는 잔류 스레드(`abnormal_timeout_event_count = 0`) `0`건.

## 4. 하지 못한 것과 이유
1. **H2 (`P_const - pure`) 비교 통계 산출 보류**: H1 6행 생성 및 서버 정본 채점 전까지 H2 비교 통계는 산출하지 않는다(`h2_comparison_computed = 0`).
2. **로컬 RTX 4090 단계 B (`dev25` -> `F` 1,200문항 `encF.pt`·`zstarF.pt`) 및 H1 6행·`row1_pure` 진행 중**: `350577d` 2.3~2.6절 순서에 따라 `dev25` E·Z 확인을 즉시 시작하였다.

## 5. 재현 명령
```powershell
python -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200\run_and_grade_seed2050_pconst_f1200_r1_v3r1.py
python -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200\cite_exe54r_status10.py
```

## 6. 산출물 SHA256
- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.

## 7. 의견 (판정 아님)
- 보조 행 `row6_R_P_const` 3개 시드(`2047`, `2049`, `2050`)의 생성과 로컬 `v3_r1` 채점이 모두 기록되었다. 이어서 `350577d` 2.3~2.6절에 따라 `dev25` 확인 -> `encF.pt`·`zstarF.pt` 생성 -> H1 6행 -> `row1_pure`를 순서대로 수행한다.
