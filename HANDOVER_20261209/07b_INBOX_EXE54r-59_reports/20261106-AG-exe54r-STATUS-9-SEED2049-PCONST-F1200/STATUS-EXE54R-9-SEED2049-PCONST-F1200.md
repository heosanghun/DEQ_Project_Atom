# STATUS-EXE54R-9 — 로컬 RTX 4090 Stage C 보조 행 `Seed 2049 row6_R_P_const` 1,200문항 생성·`v3_r1` 채점, `v2` 하위 프로세스 PID 종료 기록 및 서버 30분 주기 점검 보고

## 0. 한 줄 요약
`DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2 및 `NOTE-CC-EXE54R-SEED2049-GRADER-SWITCH-20261106.md`(`f6b827e`)에 따라 로컬 RTX 4090에서 집합 `F` (1200문항) 대상 두 번째 보조 행 `Seed 2049 row6_R_P_const` 자유생성을 수행(`returncode=0`, 소요 `14977.20`초)한 직후 차기 행(`Seed 2050 row6_R_P_const`)을 즉시 기동하고, 멈춘 `v2` 채점 하위 프로세스(`PID=53020`) 하나만 특정해 종료(`2026-11-06T22:55:01.9045469+09:00`)한 뒤 `codex_grade_local_exe54r_v3_r1.py`(`SHA256: 8a17142fd554db4e...`)로 별도 채점(`returncode=0`, 소요 `14.79`초, 전체 1200문항 기준 `strict=181/1200` (`15.08%`), `lenient=196/1200` (`16.33%`), `boxed=864/1200` (`72.00%`), 타임아웃 문항 `1`개 `[q=3544]`, 이상 이벤트 `0`건, H2 비교 통계 미산출 `0`건)을 마쳤으며, 서버 30분 주기 점검 9회 모두 적격 유휴 GPU `0`개로 기록되었습니다.

## 1. 수행한 것
1. **로컬 RTX 4090 `Seed 2049 row6_R_P_const` 1,200문항 자유생성**: `run_and_grade_seed2049_pconst_f1200_r1.py`(`SHA256: a159b66bbd22bed8f4f38d7c8e2af328fadcba39d24278ae221a0935042ed5bd`, `child_pid=53760`)를 통해 `14977.20`초 동안 `gen_row6_R_P_const_seed2049_full_f1200_exe54r_r1.jsonl`(`SHA256: f676074181e2ac440c9bd3c96c92c218c2b6ac8f2331d79c5c59841f1f7ca9bb`, `1200`행)과 `eval_manifest_seed2049_full_row6_R_P_const_f1200_exe54r_r1.json`(`SHA256: fc05edf2dce0c648c31b4f0f4aa40332d7b5fbcfd2ab50845363c9f80b4b4a74`)을 산출했습니다.
2. **`NOTE-CC-EXE54R-SEED2049-GRADER-SWITCH-20261106.md` §2.2·§2.3에 따른 차기 행 즉시 기동 및 `v2` 채점 하위 프로세스 단독 종료·보존**: 생성 1,200행과 매니페스트 기록 직후 로컬 RTX 4090에서 세 번째 보조 행인 `Seed 2050 row6_R_P_const`(`run_and_grade_seed2050_pconst_f1200_r1_v3r1.py`, diff `seed2049_to_seed2050_v3r1.diff` `SHA256: f7522b7b80a5207ebd2542a1d71c07b772e840a48dc508e953d6815d2ce23fbf`)를 기동했습니다. 이어서 `run_and_grade_seed2049_pconst_f1200_r1.py`(`parent_pid=50736`)가 끝에서 호출한 로컬 `v2` 채점 하위 프로세스(`codex_grade_local_exe54r_v2.py`, `terminated_pid=53020`)가 `sympy` 심볼릭 비교(`item_id=3544`)에서 대기 중인 것을 확인하고, 해당 `PID=53020` 하나만 `2026-11-06T22:55:01.9045469+09:00`(`UTC: 2026-11-06T13:55:01.9005364Z`)에 종료(`Stop-Process -Id 53020 -Force`)하여 `v2_grader_termination_seed2049.json`(`SHA256: 35370923b6c414f15ef962067d4ee118a43ca5d404f899c0fc324fc582950638`)에 기록했습니다. `v2`가 남긴 `grade_spec_row6_R_P_const_seed2049_f1200_exe54r_r1_v2.json`, `grade_seed2049_row6_R_P_const_f1200_exe54r_r1_v2.log`, `grade_provenance_seed2049_row6_R_P_const_f1200_exe54r_r1_v2.json`은 규칙 3에 따라 수정·삭제 없이 그대로 보존했습니다.
3. **`codex_grade_local_exe54r_v3_r1.py` 별도 채점 및 `.timeouts.json` 이상 여부 검증**: `grade_seed2049_pconst_v3_r1.py`로 `codex_grade_local_exe54r_v3_r1.py`(`SHA256: 8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5`)를 실행하여 `14.79`초 만에 `grade_out_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json`(`SHA256: c402c4cecfef0fe7b5fe9715ca58654203d32b6b633e21fa7aca9f436fc7ed48`)과 `grade_out_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json.timeouts.json`(`SHA256: 08200e93a7517b0d6ca3a5847db82e23e6e98c5d02fd47bbc5d75421b9c4785d`)을 생성했습니다. 타임아웃 발생 문항 `1`개(`item_id=3544`, `order_index=786`)의 `async_exc_rc=1`, `alive_after_post_join_1s=0`임을 확인하여 이상 이벤트 `0`건(`recheck_required=0`, 상태: `정상(async_exc_rc=1, alive_after_post_join_1s=false)`)으로 기록했습니다.
4. **차기 행(`Seed 2050`, `row1_pure`) 러너의 `v3_r1` 채점 호출 전환 diff 제출 및 30분 주기 서버 GPU 점검 9회**: `NOTE-CC-EXE54R-SEED2049-GRADER-SWITCH-20261106.md` §2.4에 따라 `seed2049_to_seed2050_v3r1.diff`(`SHA256: f7522b7b80a5207ebd2542a1d71c07b772e840a48dc508e953d6815d2ce23fbf`)와 `seed2049_to_row1_pure_v3r1.diff`(`SHA256: aad899409af94b0247a0cda7c0b4e254b4d1dad9c65e73603a10f680bc00990b`)를 포함했으며, `18:53:21+09:00`부터 `22:53:20+09:00`까지 30분 주기 서버 GPU 점검 9회 결과를 집계했습니다.

## 2. 결과 표(숫자만)

### 2-1. `Seed 2049 row6_R_P_const` 1,200문항 자유생성 무결성 및 토큰 통계

| 항목 | 값 |
|---|---:|
| 시드 (`seed`) / 자식 PID (`child_pid`) / 종료 코드 (`returncode`) | 2049 / 53760 / 0 |
| 프로세스 소요 시간 (`elapsed_seconds`) / 매니페스트 소요 시간 (`manifest_elapsed_seconds`) (초) | 14980.11 / 14977.20 |
| `sitecustomize_loaded` / `usercustomize_loaded` / `runtime_loaded_modules_unchanged` | 0 / 0 / 1 |
| `pre_binding_verified` / `post_binding_verified` / `post_init_bus_verified` | 1 / 1 / 1 |
| 문항 수 (`n_items`) / 고유 프롬프트 해시 수 (`prefix_ids_sha256_unique_count`) / `donor_self_matches` | 1200 / 1200 / 0 |
| 입력 프롬프트 토큰 길이 (`min` / `median` / `max`) / 제거된 문제 토큰 최대치 | 27 / 68 / 1692 / 0 |
| 생성 토큰 길이 (`tokens_mean` / `tokens_median` / `tokens_max`) | 239.25 / 171 / 512 |
| EOS 정지 비율 (`eos_stop_rate`) | 0.7833 |
| 초기 GPU 메모리 사용량 / 전체 용량 (MiB) | 1441 / 24564 |

### 2-2. `Seed 2049 row6_R_P_const` 단일 행 `v3_r1` 채점 결과 및 타임아웃 제외 집계 (H2 비교 통계 미산출)

| 집계 구분 | 문항 수 (`n`) | `strict` 정답 수 | `strict` 비율 (%) | `lenient` 정답 수 | `lenient` 비율 (%) | `boxed` 추출 수 | `boxed` 비율 (%) | `v3_r1` 종료 코드 | `v3_r1` 소요(초) | H2 비교 통계 산출 건수 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 전체 1,200문항 (`full_1200_summary`) | 1200 | 181 | 15.08 | 196 | 16.33 | 864 | 72.00 | 0 | 14.79 | 0 |
| 타임아웃 제외 (`excluding_row_timeouts_summary`) | 1199 | 181 | 15.10 | 196 | 16.35 | 864 | 72.06 | 0 | 14.79 | 0 |

### 2-3. `.timeouts.json` 타임아웃 문항 상세 및 `v2` 하위 프로세스 종료 기록

| 구분 | 타임아웃 문항 수 | `item_id` | `order_index` | 문항 소요(초) | 이벤트 수 | `timeout_seconds` | `async_exc_rc` | `alive_after_post_join_1s` | 이상 이벤트 수 | `recheck_required` | 종료한 `v2` PID / 부모 PID | `v2` 대기 소요(초) / 종료 코드 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `row6_R_P_const_seed2049` | 1 | 3544 | 786 | 5.045 | 1 | 5 | 1 | 0 | 0 | 0 | 53020 / 50736 | 90.97 / 4294967295 |

### 2-4. 30분 주기 서버 GPU 점검 요약 (`18:53:21+09:00` ~ `22:53:20+09:00`, 9회)

| 순번 | 점검 시각 (`poll_ts`) | 전체 GPU 수 | CUDA 프로브 실행 수 | GPU 1 메모리(MiB) / 프로브 `rc` | GPU 3 메모리(MiB) / 프로브 `rc` | 적격 유휴 GPU 수 (`eligible_gpu_count`) | 자동 기동 여부 (`autostart_triggered`) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `2026-11-06T18:53:21+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |
| 2 | `2026-11-06T19:23:22+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |
| 3 | `2026-11-06T19:53:15+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |
| 4 | `2026-11-06T20:23:14+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |
| 5 | `2026-11-06T20:53:16+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |
| 6 | `2026-11-06T21:23:13+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |
| 7 | `2026-11-06T21:53:14+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |
| 8 | `2026-11-06T22:23:28+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |
| 9 | `2026-11-06T22:53:20+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
- **`run_and_grade_seed2049_pconst_f1200_r1.py` 끝의 `v2` 채점 하위 프로세스(`PID=53020`) `sympy` 무한 대기 및 지정 절차에 따른 종료**: `run_and_grade_seed2049_pconst_f1200_r1.py`는 `v3_r1` 도입 전(`18:43+09:00`)에 시작되어 생성 직후 `codex_grade_local_exe54r_v2.py`를 호출했습니다. `Seed 2049 row6_R_P_const`의 `order_index=786` (`item_id=3544`)에서 `compare_single_extraction` 내부 `sympy` 심볼릭 비교가 타임아웃 없이 대기함에 따라, `NOTE-CC-EXE54R-SEED2049-GRADER-SWITCH-20261106.md` §2.3 지시대로 해당 자식 프로세스(`PID=53020`, 부모 `PID=50736`) 하나만 특정하여 `2026-11-06T22:55:01.9045469+09:00`(`UTC: 2026-11-06T13:55:01.9005364Z`, 대기 `90.97`초)에 종료하고 `v2` 산출 파일은 모두 보존했습니다. 별도 실행한 `codex_grade_local_exe54r_v3_r1.py`에서는 동일 문항(`item_id=3544`)이 `5.045`초에 정상 타임아웃 처리(`async_exc_rc=1`, `alive_after_post_join_1s=0`)되어 전체 `1200`문항 채점이 `14.79`초에 끝났습니다.

## 4. 하지 못한 것과 이유
1. **H2(`P_const - pure`) 비교 통계 산출 보류**: `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2 지시에 따라 H1 6행이 모두 끝날 때까지 H2 비교 통계는 산출하지 않았습니다(`0`건).
2. **서버 Linux CPU 정본 채점 미실행**: `DECISION-CC-EXE54R-CANONICAL-GRADING-20261106.md` §2에 따라 로컬·서버 생성 10행이 모두 모인 뒤 서버 Linux CPU에서 잠금 채점기(`90cc93e4...`)로 1회 일괄 채점할 예정입니다.
3. **서버 Stage B(`E_F.pt`, `Z_F.pt`) 자동 기동 미발생**: `18:53:21+09:00`~`22:53:20+09:00` 총 `9`회 점검에서 모두 `eligible_gpu_count=0`으로 확인되었습니다.
4. **나머지 Stage C 보조 행 2개(`Seed 2050 row6_R_P_const`, `row1_pure`) 미마무리**: 현재 로컬 RTX 4090에서 세 번째 보조 행인 `Seed 2050 row6_R_P_const`(`run_and_grade_seed2050_pconst_f1200_r1_v3r1.py`) 생성을 진행 중입니다.

## 5. 재현 명령
```powershell
# 1. Seed 2049 row6_R_P_const 1,200문항 생성 (로컬 RTX 4090)
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200\run_and_grade_seed2049_pconst_f1200_r1.py

# 2. codex_grade_local_exe54r_v3_r1.py 기반 별도 채점 및 .timeouts.json 생성 (CPU)
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200\grade_seed2049_pconst_v3_r1.py

# 3. STATUS-9 보고서 및 CITATION-LEDGER 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200\cite_exe54r_status9.py
```

## 6. 산출물 SHA256
| 파일명 | SHA256 |
|---|---|
| `child_startup_provenance_eval_seed2049_full_row6_R_P_const_f1200_exe54r_r1.json` | `8be2e35d6d0c106c8af509b5754446f8904d024d900dd9147feb5d1138ae4af3` |
| `CITATION-LEDGER.json` | `6e6115376f661faa5b46d228a15273a78bae8f6290b0c9a4dc677362b88c3f5e` |
| `cite_exe54r_status9.py` | `74841dca53f1690de998c220a7261b4482bd38c21b5b5072893e8cedc6567912` |
| `codex_grade_local_exe54r_v2.py` | `30c8dac0f3f02da869b177473ef4a3764fc63eb1a8d2299d4644d9d71d33c5ca` |
| `codex_grade_local_exe54r_v3_r1.py` | `8a17142fd554db4ea332250a845d69730899ad6141c077377f9ec04c33f045a5` |
| `eval_manifest_seed2049_full_row6_R_P_const_f1200_exe54r_r1.json` | `fc05edf2dce0c648c31b4f0f4aa40332d7b5fbcfd2ab50845363c9f80b4b4a74` |
| `eval_seed2049_armb_full_row6_R_P_const_f1200_exe54r_r1.log` | `e5bc642e3dd105522692f40675184f4ebe97143a68b50c599a52b59cc5ef2ecd` |
| `gen_row6_R_P_const_seed2049_full_f1200_exe54r_r1.jsonl` | `f676074181e2ac440c9bd3c96c92c218c2b6ac8f2331d79c5c59841f1f7ca9bb` |
| `grade_out_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json` | `c402c4cecfef0fe7b5fe9715ca58654203d32b6b633e21fa7aca9f436fc7ed48` |
| `grade_out_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json.timeouts.json` | `08200e93a7517b0d6ca3a5847db82e23e6e98c5d02fd47bbc5d75421b9c4785d` |
| `grade_provenance_seed2049_row6_R_P_const_f1200_exe54r_r1_v2.json` | `ee7365e2cd652838aa1ce25348013321c9e5524bd2968ece8c6cf64392d66caf` |
| `grade_provenance_seed2049_row6_R_P_const_f1200_exe54r_r1_v3_r1.json` | `21f293a0d182061e287a6d213425e811cc5b898be116afe7d6b27ea903b21411` |
| `grade_seed2049_pconst_v3_r1.py` | `658b93bfeff231e561de3439f1a1167547bc33c8d4ee33b8a7e55ca762d6322f` |
| `grade_seed2049_row6_R_P_const_f1200_exe54r_r1_v2.log` | `1e74b4c3532cedf8d3ee04bf529e7d12f8922c5b8724c92b71c283277410b530` |
| `grade_seed2049_row6_R_P_const_f1200_exe54r_r1_v3_r1.log` | `d9d64f9c533652d727122c79eceb4ae48e1cd7755abb8c3be0678ec07417c59d` |
| `grade_spec_row6_R_P_const_seed2049_f1200_exe54r_r1_v2.json` | `38ea9980b1f7081e99455a6c6fd1ffa03e24ca6146f7e2d2f06468179c9d6a8b` |
| `grade_spec_row6_R_P_const_seed2049_f1200_exe54r_r1_v3_r1.json` | `38ea9980b1f7081e99455a6c6fd1ffa03e24ca6146f7e2d2f06468179c9d6a8b` |
| `poll_server_gpus_v8_r3.py` | `69ab97d5d44bd3a73acf21694443b6f65945bb3902b4fcbff662dd10a7707db3` |
| `prepare_next_rows_v3r1_scripts.py` | `a293069827f5fb822d1fd250589edc9668bea36b09dff9a27610f6aa93526bb4` |
| `process_provenance_eval_seed2049_full_row6_R_P_const_f1200_exe54r_r1.json` | `f853032a51259ba28eb260d26f05ecdf2ef5bd66728f1bffad953e7cd19bb1d1` |
| `run_and_grade_seed2049_pconst_f1200_r1.py` | `a159b66bbd22bed8f4f38d7c8e2af328fadcba39d24278ae221a0935042ed5bd` |
| `seed2049_to_row1_pure_v3r1.diff` | `aad899409af94b0247a0cda7c0b4e254b4d1dad9c65e73603a10f680bc00990b` |
| `seed2049_to_seed2050_v3r1.diff` | `f7522b7b80a5207ebd2542a1d71c07b772e840a48dc508e953d6815d2ce23fbf` |
| `server_gpu_poll_20261106T185321_0900.json` | `200addeb60bd0016daeb9c9dabe6354b26adb36306246ea5693dbeb5b374b628` |
| `server_gpu_poll_20261106T192322_0900.json` | `cb0d1d9e6b690e0e37b7684bcd203001341b5aa0f36bb37ac7a5094c928fd221` |
| `server_gpu_poll_20261106T195315_0900.json` | `0c55df4081acf4415bf3419d75c8707945a40445cfe7f9460391dfddd275cea7` |
| `server_gpu_poll_20261106T202314_0900.json` | `b8f6b74678baf179bc8a3f7736cd805cbacd8600b55a28ca38e6195551ad717f` |
| `server_gpu_poll_20261106T205316_0900.json` | `f18f285cdb8d87bdf125e0ca7ac094bb3fa26af1892b2b719700c49c18c43f24` |
| `server_gpu_poll_20261106T212313_0900.json` | `ac8377d0da98d1c37d207c37b815a995788693987adb9019f9fc2b9fac480176` |
| `server_gpu_poll_20261106T215314_0900.json` | `96b69441720c3b3c17788154787a563f44d23cbdc817bcd97820a2704d17fa43` |
| `server_gpu_poll_20261106T222328_0900.json` | `9565322df12768c196b31b35e2be6cf8fcff4d19321264762033f86024029bdf` |
| `server_gpu_poll_20261106T225320_0900.json` | `91a6691d3cb8bd097a074a9c315a44114e2b8e32e2f5f92e3ded1c70cd4274ea` |
| `status9_seed2049_pconst_f1200_manifest.json` | `7f51ec8824c6451a6710006bd4a4bad09958663accdb1853a443f1dc599d6933` |
| `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py` | `d40c931bfcddfd88ecf25abd6bf48d31e5963d6ce1dd575ac85b397f3459da22` |
| `v2_grader_termination_seed2049.json` | `35370923b6c414f15ef962067d4ee118a43ca5d404f899c0fc324fc582950638` |

## 7. 의견(판정 아님)
- `Seed 2049 row6_R_P_const`의 로컬 `v3_r1` 단일 행 집계는 전체 `1200`문항 기준 `lenient=196/1200` (`16.33%`), `strict=181/1200` (`15.08%`), `boxed=864/1200` (`72.00%`)이며, 타임아웃 `1`문항(`item_id=3544`) 제외 `1199`문항 기준 `lenient=196/1199` (`16.35%`), `strict=181/1199` (`15.10%`), `boxed=864/1199` (`72.06%`)로 기록되었습니다.
- 차기 보조 행(`Seed 2050 row6_R_P_const`, `row1_pure`)은 실행 사본(`run_and_grade_seed2050_pconst_f1200_r1_v3r1.py`, `run_and_grade_row1_pure_seed2047_f1200_r1_v3r1.py`)에서 처음부터 `codex_grade_local_exe54r_v3_r1.py`를 호출합니다.
