# [STATUS-EXE54R-12] 로컬 RTX 4090 집합 `F` (1,200문항) `encF.pt`·`zstarF.pt` (`357810d` 2.4(b) `bfloat16` 분기) 생성·SHA256·키 순서·수렴 수 보고 (`357810d` 2.4~2.5절 / `350577d` 2.4~2.5절)

## 0. 한 줄 요약
- Principal 승인 및 CC 결정 `357810d0a7f7fd10ebdea7a4a06090ffbb324df5` (`DECISION-CC-EXE54R-E-FP32-AFTER-DIAG-20261107.md` 2.4(나)절 분기 `2.4(b)_bf16_fallback`)에 따라, 로컬 RTX 4090에서 집합 `F` (`1,200`문항, `F_ids.json` SHA256 `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`) 전체에 대해 `encF.pt` (사본 `v3_r2_bf16`, SHA256 `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79`, `786795751` 바이트, 소요 `165.44`초)와 `zstarF.pt` (사본 `bf16`, SHA256 `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786`, `1574268855` 바이트, 소요 `49167.55`초, 문항당 평균 `40.62`초)를 생성하고, `F_ids.json` `1,200`개 키 순서 일치(`encF = 1`, `zstarF = 1`), `(64, 2560)` 유한·비영 텐서 수(`encF = 1200/1200`, `zstarF = 1200/1200`), `z_src == encF` 전수 일치(`1200/1200`), DEQ 수렴(`r_1000 < 0.01`) 수 `1147/1200` (`95.58%`, 미수렴 `53`문항, 중단 조건 `stop_f_non_finite = 0`, `stop_f_conv_fail_ge_61 = 0`)를 확인한 직후, `350577d` 2.5절에 따라 로컬 RTX 4090에서 H1 6행(`Seed 2047 -> 2049 -> 2050`, `row4_R_Z_matched -> row5_R_Z_shuffled`)을 즉시 기동하였다.

## 1. 수행한 것
1. **로컬 RTX 4090 `encF.pt` 생성 (`--chunk 25`, `v3_r2_bf16`)**: `enc31_latents_exe54r_v3_r2.py` (SHA256 `76bd560a1866a1700399a039e923fd513ae23dbc42e250815294e7d2c1fe8cc0`)를 실행하여 `165.44`초(`returncode = 0`) 동안 `encF.pt` (SHA256 `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79`, `786795751` 바이트) 및 `encF.pt.meta.json` (SHA256 `5ca8bb0937744e70540fa4e12cc72c4c4cb14b27355633226a7fa947d84e9e8f`)을 생성하였다.
2. **로컬 RTX 4090 `zstarF.pt` 생성 (`--chunk 25`, `bf16`)**: `g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py` (SHA256 `2993075661eb46565716de0c35d8e7292b37ec7d4614993e637b7b239507a42e`) 및 `harness_A_v1_exe54r_bf16.py` (SHA256 `0e755399b43fff23b0490be9ff062e51122de9d512f6b5cb3e811bda6bb3abec`)를 실행하여 `49167.55`초(`returncode = 0`) 동안 `zstarF.pt` (SHA256 `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786`, `1574268855` 바이트), `zstarF.pt.meta.json` (SHA256 `ddc3c1813571fc4a314fadd4327aa46a84e0ce1e4d5906b899baa591228dc7ad`), 문항별 실시간 로그 `f1200_zstarF_per_item_live_log.jsonl` (SHA256 `baa64e2bea6e8261b65ede0c11e14b7ea54691d35356a3cfc799521dfe89d0d3`)을 생성하였다.
3. **무결성·키 순서·수렴 통계 확인 및 H1 즉시 기동 (`357810d` 2.5절 / `350577d` 2.4~2.5절)**: `encF.pt`와 `zstarF.pt` 양쪽의 `1,200`개 키 순서(`F_ids.json` 일치 `1` / `1`), `z_src == encF` 텐서 일치 `1200/1200`, 수렴 수 `1147/1200` (`95.58%`, 미수렴 `53`문항 < 기준 `61`문항)를 확인하고 H1 6행을 즉시 기동하였다.

## 2. 결과 표 (숫자만)

### 표 1: `encF.pt` 및 `zstarF.pt` SHA256·무결성·수렴 요약
| 항목 | `encF.pt` | `zstarF.pt` |
| --- | --- | --- |
| 파일 경로 | `D:\AI\cts_step3_local\exe54r_stage_b_4090\f1200_bf16_clean\encF.pt` | `D:\AI\cts_step3_local\exe54r_stage_b_4090\f1200_bf16_clean\zstarF.pt` |
| SHA256 | `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79` | `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786` |
| 바이트 크기 (`bytes`) | `786795751` | `1574268855` |
| 메타데이터 SHA256 (`meta_sha256`) | `5ca8bb0937744e70540fa4e12cc72c4c4cb14b27355633226a7fa947d84e9e8f` | `ddc3c1813571fc4a314fadd4327aa46a84e0ce1e4d5906b899baa591228dc7ad` |
| 로그 파일 / 로그 SHA256 | `f1200_encF_4090_v3r2_clean.log` / `06f72ff26be0825921d933f11dafe144b323c1deab2d9ef886d0f4e7f4c6a45a` | `f1200_zstarF_4090_bf16_clean.log` / `79ca74de5fbd3587aed8f9be6829bf679119d2c73a6a8b27d1a34072302d5218` |
| 문항별 실시간 JSONL / SHA256 | `-` | `f1200_zstarF_per_item_live_log.jsonl` / `baa64e2bea6e8261b65ede0c11e14b7ea54691d35356a3cfc799521dfe89d0d3` |
| 종료 코드 (`returncode`) / 소요 시간 (초) | `0` / `165.44` | `0` / `49167.55` |
| 시작 시각 / 종료 시각 (KST) | `2026-11-07T06:05:36.861512+09:00` / `2026-11-07T06:08:22.304944+09:00` | `2026-11-07T06:29:25.368577+09:00` / `2026-11-07T20:08:52.922519+09:00` |
| 키 개수 (`n_keys`) / `F_ids.json` 키 순서 일치 / 키 집합 일치 | `1200` / `1` / `1` | `1200` / `1` / `1` |
| `(64, 2560)` 형상 / 유한값 / 비영 텐서 수 | `1200` / `1200` / `1200` | `1200` / `1200` / `1200` |
| `z_src == encF` 텐서 일치 수 | `-` | `1200` |
| L2 노름 (`min` / `median` / `mean` / `max`) | `2031.939970` / `2313.084978` / `2323.573382` / `2685.319205` | `3641.298793` / `4743.573095` / `4602.275522` / `5100.331702` |
| DEQ 수렴(`r_1000 < 0.01`) 수 / 비율(%) / 미수렴 수 | `-` | `1147` / `95.58` / `53` |
| 중단 조건 (`stop_f_non_finite` / `stop_f_conv_fail_ge_61`) | `-` | `0` / `0` |
| `r_1000` (`min` / `median` / `mean` / `max`) | `-` | `0.00026013` / `0.00099568` / `0.00231766` / `0.03887123` |
| `r_lowest` (`min` / `median` / `mean` / `max`) | `-` | `0.00026013` / `0.00080229` / `0.00155171` / `0.01733510` |
| `k_star` (`min` / `median` / `max`) | `-` | `215` / `968` / `1000` |
| 문항당 DEQ 시간 (`min` / `median` / `mean` / `max` / 벽시계 평균) (초) | `0.1379` (평균) | `34.20` / `40.90` / `40.62` / `44.90` / `40.97` |

### 표 2: 한계 절 기록용 — `dev25` 3회 대조 요약 (`357810d` 2.4(나)절)
| `dev25` 실행 구분 | 보고서 | `Z` 상대 L2 최대 (`z_rel_l2_max`) |
| --- | --- | --- |
| 1차 (`v3_r2` `bf16` E + `bf16` Z) | `STATUS-EXE54R-11` (`882061b`) | `0.20224487` |
| 2차 (`v3_r2` `bf16` E + `v2` `fp32` Z) | `STATUS-EXE54R-11B` (`adb9b43`) | `0.19964491` |
| 3차 (`v3_r3` `fp32` E + `v2` `fp32` Z) | `STATUS-EXE54R-11C` (`3c5bdd2`) | `0.20118917` |

### 표 3: 미수렴(`r_1000 >= 0.01`) 53문항 ID 목록
- 미수렴 문항 수: `53` / `1200` (ID 목록: `323, 2919, 2264, 2248, 825, 928, 2053, 2483, 3113, 3839, 2863, 3231, 1777, 4556, 2524, 4654, 3411, 2989, 2169, 4664, 1780, 4575, 2677, 2252, 1771, 3037, 3390, 3317, 2611, 1296, 2796, 3605, 3241, 2127, 4649, 2464, 2176, 2718, 3962, 3022, 675, 2854, 2797, 4144, 465, 4660, 3286, 927, 2751, 4389, 3264, 3263, 4647`)

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
- `encF.pt` 및 `zstarF.pt` 1,200문항 전수에서 비유한값 `0`건, 키 순서 불일치 `0`건, `z_src != encF` 불일치 `0`건, 미수렴 `53`건(< 기준 `61`건).
- **한계 절 (`357810d` 2.4(나)절 및 `49b7e40` 2.2(나)절)**: 로컬 Windows RTX 4090과 서버 Linux A100 간 `dev25` 대조 3회에서 `Z` 상대 L2 최대값이 각각 `0.20224487` (`STATUS-11`), `0.19964491` (`STATUS-11B`), `0.20118917` (`STATUS-11C`, `q0185` 1문항 `0.1` 초과, 나머지 24문항 `<= 0.00405462`)로 관측되어 `357810d` 2.4(나)절에 따라 `bfloat16` 사본으로 `F` 1,200문항 `encF.pt`·`zstarF.pt`를 생성하였으며, 평가 시 모든 조건(`matched`, `shuffled`)이 동일한 4090 `encF.pt`·`zstarF.pt`를 공유한다.

## 4. 하지 못한 것과 이유
- `350577d` 2.5~2.6절에 따라 현재 로컬 RTX 4090에서 H1 6행(`Seed 2047 -> 2049 -> 2050`, `row4_R_Z_matched -> row5_R_Z_shuffled`)을 실행 중이며, 이어서 `row1_pure` 및 서버 Linux CPU 정본 채점을 수행한다.

## 5. 재현 명령
```powershell
python -B -u D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-12-STAGE-B-4090-F1200-ENCF-ZSTARF\run_f1200_encf_zstarf_4090_bf16.py
python -B D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-12-STAGE-B-4090-F1200-ENCF-ZSTARF\cite_exe54r_status12_f1200_v2.py
```

## 6. 산출물 SHA256
- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.

## 7. 의견 (판정 아님)
- `encF.pt` (SHA256 `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79`)와 `zstarF.pt` (SHA256 `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786`)를 `--expected_enc_latents_sha256` 및 `--expected_zstar_latents_sha256`에 고정하여 `step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py`로 H1 6행을 순서대로 실행한다.
