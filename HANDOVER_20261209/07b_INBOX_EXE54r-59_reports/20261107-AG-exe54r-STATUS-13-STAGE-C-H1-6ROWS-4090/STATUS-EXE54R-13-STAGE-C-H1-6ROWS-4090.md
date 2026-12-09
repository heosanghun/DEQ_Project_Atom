# [STATUS-EXE54R-13] 단계 C 주 가설 H1 6행 (`Seed 2047·2049·2050` × `row4_R_Z_matched·row5_R_Z_shuffled`, `F` 1,200문항, 로컬 RTX 4090) 생성 및 로컬 `v3_r1` 참고 채점 보고 (`350577d` §2.5 / `8b960d6` §2 / `9f9d95e` §2–§3)

## 0. 한 줄 요약
- CC 결정 `350577d45145deb32b3f08801b12b8af2bf71012` (`350577d` §2.5) 및 `9f9d95ec7af373bc3e70e603b9753500b8f16b26` (`9f9d95e` §2.2)에 따라, 로컬 RTX 4090에서 집합 `F` (`1200`문항, `F_ids.json` SHA256 `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`)와 4090 `encF.pt` (SHA256 `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79`)·`zstarF.pt` (SHA256 `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786`)를 입력으로 고정하여 주 가설 H1 6행(`Seed 2047 -> 2049 -> 2050`, 각 시드 내 `row4_R_Z_matched -> row5_R_Z_shuffled`, `run_id = f1200_exe54r_r2`, 총 생성 소요 `74946.62`초)을 모두 생성하고, `codex_grade_local_exe54r_v3_r1.py` (SHA256 `8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5`, 잠금 채점기 SHA256 `90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`)로 로컬 Windows 참고 채점(`is_canonical_linux_grading_int = 0`, 소요 `47.99`초)을 수행하였다.
- 로컬 Windows `v3_r1` 참고 채점 기준(`1,200`문항 전수, 3시드 문항별 평균, `B = 10000`, `Random(2026)`, 정렬 인덱스 `[250, 9749]`)에서 `row4_R_Z_matched` 3시드 평균 lenient는 `15.67%`, `row5_R_Z_shuffled` 3시드 평균 lenient는 `14.06%`, `Z_matched - Z_shuffled` lenient 차이는 `+1.61%p` `[+0.28, +2.97]` (strict 차이 `+1.47%p` `[+0.22, +2.75]`, boxed 차이 `-0.17%p` `[-2.03, +1.72]`)로 집계되었다. `8b960d6` 2.2절에 따라 현재 로컬 RTX 4090에서 실행 중인 10번째 마지막 행(`row1_pure`, `Seed 2047`) 생성이 끝난 직후 10행 전체를 서버 Linux CPU 정본 채점기로 일괄 채점하여 정본 H1·H2 통계를 산출한다.

## 1. 수행한 것
1. **기준 문서 및 `AGENTS.md` SHA256 확인**: `D:\AI\cts\AGENTS.md` SHA256 `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`, `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` SHA256 `ce4dfad7b177960cd6d03f88b947431bfb44a5293023c15023c150283a097c11`, CC 결정 `350577d45145deb32b3f08801b12b8af2bf71012`, `8b960d68fd7fbcc5dfbb14f394ee0add1e990f00`, `49b7e40da01dd10da6758d57baee1a12d354f492`, `357810d0a7f7fd10ebdea7a4a06090ffbb324df5`, `9f9d95ec7af373bc3e70e603b9753500b8f16b26`를 준수하였다.
2. **`9f9d95e` §2.1–§2.2에 따른 `r1` 보존 및 깨끗한 환경 `r2` 6행 연속 실행**: `win_vmem_guard`의 `sitecustomize` 적재로 21.86초 만에 중단된 `r1` (`process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json` SHA256 `28ad9f5c36df35d52fb7be3bcba4df803efd27c4f2d83fb3c0288baa09149fe4`, `returncode = 1`, 생성 파일 `None` / `None`)을 원형 보존하고, `PYTHONPATH`를 제거한 `run_h1_6rows_and_grade_v3r2.py` (SHA256 `6b53b67e46b696f0f53306f392257ba06b19b8c711464d7c058caee4a435b3a9`, diff `run_h1_6rows_and_grade_v3r1_vs_v3r2.diff` SHA256 `677f4b515a8fc41ed177fc4b74c467bd8cde88ec6c4f2fe97b580d16000fc884`)와 수정 없는 평가 하네스 `step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py` (SHA256 `58186bdb52dfae32e97ea6c9b65b690d8e487aaa15dfc53d9686c7792ba93138`)로 `Seed 2047 -> Seed 2049 -> Seed 2050` 순서대로 각 시드 내 `row4_R_Z_matched -> row5_R_Z_shuffled` 총 6행(`7,200`문항 생성)을 실행하였다.
3. **로컬 Windows `v3_r1` 참고 채점 및 `row1_pure` 기동 (`350577d` §2.6 / `8b960d6` §2)**: 6행 생성 직후 `codex_grade_local_exe54r_v3_r1.py` (SHA256 `8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5`)로 6행 전체를 채점(`returncode = 0`, 소요 `47.99`초)하고, `350577d` §2.6에 따라 마지막 10번째 행인 `row1_pure` (`Seed 2047`, `F` 1,200문항)를 로컬 RTX 4090에서 즉시 기동하였다.

## 2. 결과 표 (숫자만)

### 표 1: 시드별 생성 출처·체크포인트·입력 바인딩 검증 요약 (`run_id = f1200_exe54r_r2`)
| 항목 | `Seed 2047` | `Seed 2049` | `Seed 2050` |
| --- | --- | --- | --- |
| 자식 PID / 종료 코드 (`returncode`) | `86640` / `0` | `44824` / `0` | `76896` / `0` |
| 시작 시각 (UTC) | `2026-11-07T11:20:06.807463+00:00` | `2026-11-07T18:05:57.295894+00:00` | `2026-11-08T01:13:49.570053+00:00` |
| 종료 시각 (UTC) | `2026-11-07T18:05:57.284219+00:00` | `2026-11-08T01:13:49.545463+00:00` | `2026-11-08T08:09:13.456152+00:00` |
| 소요 시간 (`elapsed_seconds`) | `24350.48` | `25672.25` | `24923.89` |
| `sitecustomize_loaded` / `usercustomize_loaded` (`0`=미적재) | `0` / `0` | `0` / `0` | `0` / `0` |
| `pythonpath_env` | `""` | `""` | `""` |
| `r_ckpt_sha256` | `19c1d36e74854c8f0321c5d5cbd545b10eda5d2e0467d7675dd7a64d595c4515` | `e2fb7eaf09d3493e82fe6f255fcf2bd30a3e4b63750ad023823b34afdec19de8` | `dfda77f14f8bc9ef30c73358484b9730ce69b89cc128af46f46fcb95fd0f1964` |
| `p_ckpt_sha256` | `1f6826a2acde3ec9c137e6b5108ea80bb699b1d6a95a877185f9391d8a61cdc3` | `5979b8e5b2649a858391ddc0ac2c2ac4333765f158491fb05e2e2325ce47ed90` | `2cdf697f00efe007967de4e6a65943866afae12263d9d205c68532d3bd82e763` |
| `enc_latents_sha256` | `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79` | `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79` | `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79` |
| `zstar_latents_sha256` | `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786` | `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786` | `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786` |
| `z_src == encF` 1,200문항 일치 (`1`=일치) / 기증 자기매칭 수 | `1` / `0` | `1` / `0` | `1` / `0` |
| `eval_manifest` SHA256 | `16397f87387ed159a7fcaf3d4b228d2c2710450b31ec451a66d22d4b7906b12d` | `bba07dad77075ecc7426885b986e89a98b8d1cf6b4100ea2141c85badcd2da96` | `9d97caef86d986a8bed53b5948b892cab9348b24992bf1002f702401c45a05a6` |

### 표 2: H1 6행 생성 파일·무결성·토큰 길이 요약
| 행 라벨 | 생성 JSONL 파일 | SHA256 | 문항 수 / ID순서 일치 / `latent_id` 규칙 일치 | 토큰 (`mean` / `median` / `max`) | `len==512` / EOS 종료 / EOS 비율 |
| --- | --- | --- | --- | --- | --- |
| `row4_R_Z_matched_seed2047` | `gen_row4_R_Z_matched_seed2047_full_f1200_exe54r_r2.jsonl` | `8c2498b49e9717606cc5a1914040dc41be61478e142acb610ed42d7dea985cb2` | `1200` / `1200` / `1200` | `191.33` / `130` / `512` | `175` / `1025` / `0.8542` |
| `row5_R_Z_shuffled_seed2047` | `gen_row5_R_Z_shuffled_seed2047_full_f1200_exe54r_r2.jsonl` | `15a75179fe375e7e42627c675dd4d910cc29f38df5a2c03a6e32cafdace3547a` | `1200` / `1200` / `1200` | `196.00` / `128` / `512` | `189` / `1012` / `0.8433` |
| `row4_R_Z_matched_seed2049` | `gen_row4_R_Z_matched_seed2049_full_f1200_exe54r_r2.jsonl` | `a97d687fc34c3d56ebbde741c70290018923174b2bc3c28a5ca30b254e01d200` | `1200` / `1200` / `1200` | `203.18` / `133` / `512` | `206` / `994` / `0.8283` |
| `row5_R_Z_shuffled_seed2049` | `gen_row5_R_Z_shuffled_seed2049_full_f1200_exe54r_r2.jsonl` | `64d5a1622d5bc613fc3d4ae5fdeb798934600782c7de310a7fa6ff4989721744` | `1200` / `1200` / `1200` | `207.01` / `135` / `512` | `213` / `987` / `0.8225` |
| `row4_R_Z_matched_seed2050` | `gen_row4_R_Z_matched_seed2050_full_f1200_exe54r_r2.jsonl` | `98efba28d7fb99362e828920054a3ab6768fef20180a3f20c307ba68daf3d8cf` | `1200` / `1200` / `1200` | `196.77` / `133` / `512` | `189` / `1011` / `0.8425` |
| `row5_R_Z_shuffled_seed2050` | `gen_row5_R_Z_shuffled_seed2050_full_f1200_exe54r_r2.jsonl` | `ca03bb865955dc09d85593016c53bc161b598a945e79edcb3a5e5e3e02f581bf` | `1200` / `1200` / `1200` | `187.47` / `125` / `512` | `172` / `1028` / `0.8567` |

### 표 3: 로컬 Windows `v3_r1` 참고 채점 행별 집계 (`full_1200_summary` 및 `excluding_row_timeouts_summary`, `8b960d6` §2.1)
| 행 라벨 | `n_total` | `strict` (수 / `%`) | `lenient` (수 / `%`) | `boxed` (수 / `%`) | 타임아웃 수 (`n_non_timeout`) | 타임아웃 제외 `lenient` (`%`) |
| --- | --- | --- | --- | --- | --- | --- |
| `row4_R_Z_matched_seed2047` | `1200` | `160` (`13.33%`) | `180` (`15.00%`) | `918` (`76.50%`) | `0` (`1200`) | `15.00%` |
| `row5_R_Z_shuffled_seed2047` | `1200` | `138` (`11.50%`) | `153` (`12.75%`) | `915` (`76.25%`) | `1` (`1199`) | `12.76%` |
| `row4_R_Z_matched_seed2049` | `1200` | `186` (`15.50%`) | `194` (`16.17%`) | `919` (`76.58%`) | `0` (`1200`) | `16.17%` |
| `row5_R_Z_shuffled_seed2049` | `1200` | `156` (`13.00%`) | `165` (`13.75%`) | `917` (`76.42%`) | `2` (`1198`) | `13.77%` |
| `row4_R_Z_matched_seed2050` | `1200` | `175` (`14.58%`) | `190` (`15.83%`) | `944` (`78.67%`) | `0` (`1200`) | `15.83%` |
| `row5_R_Z_shuffled_seed2050` | `1200` | `174` (`14.50%`) | `188` (`15.67%`) | `955` (`79.58%`) | `0` (`1200`) | `15.67%` |

### 표 4: 로컬 Windows `v3_r1` 참고 채점 — H1 (`Z_matched - Z_shuffled`) 시드별 및 3시드 문항별 평균 paired bootstrap (`B=10,000`, `Random(2026)`, `[250, 9749]`)
| 대비 구분 | 문항 수 (`n`) | `lenient` 차이 (`%p` `[95% CI]`) | `strict` 차이 (`%p` `[95% CI]`) | `boxed` 차이 (`%p` `[95% CI]`) |
| --- | --- | --- | --- | --- |
| `Seed 2047` (`full_1200`) | `1200` | `+2.25%p` `[+0.08, +4.42]` | `+1.83%p` `[-0.25, +3.92]` | `+0.25%p` `[-2.83, +3.42]` |
| `Seed 2049` (`full_1200`) | `1200` | `+2.42%p` `[+0.33, +4.42]` | `+2.50%p` `[+0.50, +4.50]` | `+0.17%p` `[-3.00, +3.25]` |
| `Seed 2050` (`full_1200`) | `1200` | `+0.17%p` `[-2.00, +2.33]` | `+0.08%p` `[-2.00, +2.17]` | `-0.92%p` `[-3.75, +2.00]` |
| **3시드 문항별 평균 (`full_1200`, 로컬 참고)** | `1200` | `+1.61%p` `[+0.28, +2.97]` | `+1.47%p` `[+0.22, +2.75]` | `-0.17%p` `[-2.03, +1.72]` |
| **3시드 문항별 평균 (`excl_union_timeouts`, 로컬 참고)** | `1197` | `+1.62%p` `[+0.25, +3.01]` | `+1.48%p` `[+0.22, +2.78]` | `-0.17%p` `[-2.03, +1.67]` |

### 표 5: 로컬 Windows `v3_r1` 채점 타임아웃 sidecar 상세 (`.timeouts.json`, 총 3건)
| 행 라벨 | `item_id` | `order_index` | `elapsed_seconds` | `func_name` | `timeout_seconds` | `async_exc_rc` | `alive_after_post_join_1s` (`0`=종료됨) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `row5_R_Z_shuffled_seed2047` | `4595` | `213` | `5.054` | `compare_single_extraction` | `5` | `1` | `0` |
| `row5_R_Z_shuffled_seed2049` | `2598` | `39` | `5.038` | `compare_single_extraction` | `5` | `1` | `0` |
| `row5_R_Z_shuffled_seed2049` | `3544` | `786` | `5.044` | `compare_single_extraction` | `5` | `1` | `0` |

### 표 6: 한계 절 기록용 — 로컬 4090 대 서버 A100 `dev25` 3회 대조 및 `STATUS-11B` 진단 행 (`350577d` §1 / `49b7e40` §2.5 / `357810d` §1·§2.4(나) / `9f9d95e` §3)
| 구분 | 보고서 | `E` 상대 L2 최대 (`e_rel_l2_max`) | `Z` 상대 L2 중앙값 (`z_rel_l2_median`) | `Z` 상대 L2 최대 (`z_rel_l2_max`) | `0.1` 초과 문항 수 | `25`문항 중 수렴 수 (`< 0.01`) |
| --- | --- | --- | --- | --- | --- | --- |
| `dev25` 1차 (`4090 bf16 E` + `bf16 Z`) | `STATUS-EXE54R-11 (882061b)` | `0.01862362` | `0.03345688` | `0.20224487` | `2` | `25` |
| `dev25` 2차 결정 행 (`4090 bf16 E` + `v2 fp32 Z`) | `STATUS-EXE54R-11B 결정 행 (adb9b43)` | `0.01862351` | `0.02194529` | `0.19964491` | `3` | `25` |
| `dev25` 2차 진단 행 (`서버 enc31.pt` + `v2 fp32 Z`) | `STATUS-EXE54R-11B 진단 행 (adb9b43)` | `0.00000000` | `0.00008178` | `0.00579650` | `0` | `25` |
| `dev25` 3차 (`4090 v3_r3 fp32 E` + `v2 fp32 Z`) | `STATUS-EXE54R-11C (3c5bdd2)` | `0.01391562` | `0.01735614` | `0.20118917` | `1` | `25` |

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
1. **한계 절 (`350577d` §1, `49b7e40` §2.5, `357810d` §1·§2.4(나), `9f9d95e` §3)**: `encF.pt` (SHA256 `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79`)와 `zstarF.pt` (SHA256 `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786`, DEQ 수렴 `1147/1200` = `95.58%`, 미수렴 `53`문항)는 원래 계획이던 서버 A100 `float32` 대신 회사 PC RTX 4090 `bfloat16` 사본으로 생성되었다. 표 6에 기록된 바와 같이 서버 A100 기존 `dev25` 산출물 대비 상대 L2 오차 최댓값은 1차(`bf16 E + bf16 Z`)에서 `E = 0.01862362`, `Z = 0.20224487`(`>0.1` `2`문항), 2차 결정 행(`bf16 E + v2 fp32 Z`)에서 `E = 0.01862351`, `Z = 0.19964491`(`>0.1` `3`문항), 2차 진단 행(`서버 enc31.pt + v2 fp32 Z`)에서 `E = 0.00000000`, `Z = 0.00579650`(`>0.1` `0`문항, 중앙값 `0.00008178`), 3차(`v3_r3 fp32 E + v2 fp32 Z`)에서 `E = 0.01391562`, `Z = 0.20118917`(`>0.1` `1`문항, `q0185`)로 관측되어 `357810d` §2.4(나)에 따라 `bfloat16` 사본으로 `F` 1,200문항을 생성하였으며, 평가 시 모든 H1 조건(`row4_R_Z_matched`, `row5_R_Z_shuffled`, 3시드 6행 전체)이 동일한 4090 `encF.pt`·`zstarF.pt`를 공유한다.
2. **로컬 Windows `v3_r1` 채점 타임아웃 3건 (`8b960d6` §2.1)**: 표 5와 같이 `row5_R_Z_shuffled_seed2047`에서 1건(`4595`), `row5_R_Z_shuffled_seed2049`에서 2건(`2598`, `3544`)의 5초 타임아웃이 발생하였으며, 3건 모두 `async_exc_rc = 1`, `alive_after_post_join_1s = 0`으로 스레드가 즉시 정리되어 이후 문항 채점에 스레드 누수가 없었다.

## 4. 하지 못한 것과 이유
- **10번째 마지막 행(`row1_pure`, `Seed 2047`) 생성 및 서버 Linux CPU 정본 채점 (`350577d` §2.6 / `8b960d6` §2.2)**: `row6_R_P_const` 3행(`Seed 2047` lenient `195/1200`, `Seed 2049` `196/1200`, `Seed 2050` `208/1200`)과 H1 6행을 마친 직후, 현재 로컬 RTX 4090에서 10번째 행인 `row1_pure` (`Seed 2047`, `F` 1,200문항)를 생성 중이다. `row1_pure` 생성이 끝나면 10행 전체의 생성 JSONL을 서버로 복사하여 Linux CPU 정본 채점(`8b960d6` §2.2) 및 정본 H1·H2 paired bootstrap을 수행한다.

## 5. 재현 명령
```powershell
Remove-Item Env:\PYTHONPATH -ErrorAction SilentlyContinue
python -B D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-13-STAGE-C-H1-6ROWS-4090\run_h1_6rows_and_grade_v3r2.py
python -B D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-13-STAGE-C-H1-6ROWS-4090\cite_exe54r_status13_h1_6rows_v2.py
```

## 6. 산출물 SHA256
- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.

## 7. 의견 (판정 아님)
- 로컬 Windows `v3_r1` 참고 채점에서 H1 3시드 평균 `Z_matched - Z_shuffled` lenient 차이는 `full_1200` 기준 `+1.61%p` `[+0.28, +2.97]`, 타임아웃 합집합 3문항(`2598, 3544, 4595`) 제외 `1,197`문항 기준 `+1.62%p` `[+0.25, +3.01]`로 관측되었다. `8b960d6` §2.2에 따라 정본 채점은 `row1_pure` 생성 종료 후 서버 Linux CPU에서 10행 일괄 실행한다.
