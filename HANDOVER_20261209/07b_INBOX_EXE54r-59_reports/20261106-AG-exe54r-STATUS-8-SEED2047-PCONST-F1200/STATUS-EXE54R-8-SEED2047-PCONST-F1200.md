# STATUS-EXE54R-8 — 로컬 RTX 4090 Stage C 보조 행 `Seed 2047 row6_R_P_const` 1,200문항 생성·채점 및 서버 30분 주기 점검 보고

## 0. 한 줄 요약
`DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2에 따라 로컬 RTX 4090에서 집합 `F` (1200문항) 대상 Stage C 보조 행 첫 번째인 `Seed 2047 row6_R_P_const` 자유생성을 수행(`returncode=0`, 소요 `15187.41`초)하고 Linux `signal.alarm(5)`와 동일한 5초 타임아웃 shim을 갖춘 `codex_grade_local_exe54r_v3.py`로 단일 행 채점을 마쳤으며(`strict=171/1200` (`14.25%`), `lenient=195/1200` (`16.25%`), `boxed=776/1200` (`64.67%`), H2 비교 통계 미산출 `0`건), 서버 30분 주기 점검 2회(`17:54:14+09:00`, `18:23:26+09:00`) 모두 적격 유휴 GPU `0`개·`0`개로 확인되었습니다.

## 1. 수행한 것
1. **보조 행 4개(`row6_R_P_const` × 3시드 + `row1_pure`) 전용 러너 `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py` 사전 점검**: `E`/`Z` 잠재 파일 없이 동작하는 보조 행 실행 시 `enc31.pt`·`zstar31.pt` 로드를 건너뛰도록 최소 수정한 `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py`(`SHA256: d40c931bfcddfd88ecf25abd6bf48d31e5963d6ce1dd575ac85b397f3459da22`)로 CPU 사전 점검 4건을 수행하여 모두 `returncode=0` 및 문항 수 `1200`개를 확인했습니다.
2. **로컬 RTX 4090 `Seed 2047 row6_R_P_const` 1,200문항 자유생성**: `run_and_grade_seed2047_pconst_f1200_r1.py`(`CUDA_VISIBLE_DEVICES=GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65` 지정, `child_pid=85816`)를 실행하여 `15187.41`초 만에 `gen_row6_R_P_const_seed2047_full_f1200_exe54r_r1.jsonl` (`SHA256: cbed2c9c95f2df57f439a61fca890c710bdbdd7a6038d96b9bbce82a650069e5`, `1200`문항)과 `eval_manifest_seed2047_full_row6_R_P_const_f1200_exe54r_r1.json` (`SHA256: 900bb9441caa3a83aacb636271a7548910ea01b643a7eeb748331dbd6cb85791`)을 산출했습니다.
3. **`codex_grade_local_exe54r_v3.py` 기반 단일 행 채점 및 H2 비교 통계 유보 준수**: `v2` 래퍼(`codex_grade_local_exe54r_v2.py`)의 Windows `_no_timeout` shim이 심볼릭 비교 중 무한 대기하는 문항 4개(`q=4595`, `q=3515`, `q=3444`, `q=4681`)를 확인하고, Linux(`posix`)의 `signal.alarm(timeout_seconds=5)`와 동일하게 5초 후 `TimeoutException`을 발생시키는 데몬 스레드 타임아웃 shim을 적용한 `codex_grade_local_exe54r_v3.py` (`SHA256: 499e6f35ee955126f32f6bf09487b252cb57be2242693d4c6dd70782afd8af25`, 불변 채점기 `s5_eval_grader_v2.py` `SHA256: 90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`)로 `80.74`초 만에 1,200문항 단일 행 채점을 마쳤습니다(`returncode=0`). `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2에 따라 H2 비교 통계(`P_const - pure`)는 계산하지 않았습니다(`0`건).
4. **30분 주기 서버 GPU 점검 2회(`17:54:14+09:00`, `18:23:26+09:00`) 및 차기 보조 행(`Seed 2049 row6_R_P_const`) 착수**: `poll_server_gpus_v8_r3.py`로 서버 GPU 상태를 2회 점검했으며, 로컬 RTX 4090에서는 두 번째 보조 행인 `Seed 2049 row6_R_P_const` 1,200문항 자유생성을 진행 중입니다.

## 2. 결과 표(숫자만)

### 2-1. `v4` 러너 CPU 사전 점검 요약 (`v4_prep_summary.json`)

| 행 (`row`) | 시드 (`seed`) | 종료 코드 (`rc`) | 문항 수 (`n_items`) | `E` 로드 수 | `Z` 로드 수 | `eval_order_json_sha256` 앞 16자 |
|---|---:|---:|---:|---:|---:|---|
| `row6_R_P_const` | 2047 | 0 | 1200 | 0 | 0 | `96246770f0aad1f6` |
| `row6_R_P_const` | 2049 | 0 | 1200 | 0 | 0 | `96246770f0aad1f6` |
| `row6_R_P_const` | 2050 | 0 | 1200 | 0 | 0 | `96246770f0aad1f6` |
| `row1_pure` | 2047 | 0 | 1200 | 0 | 0 | `96246770f0aad1f6` |

### 2-2. `Seed 2047 row6_R_P_const` 1,200문항 자유생성 무결성 및 토큰 통계

| 항목 | 값 |
|---|---:|
| 1차 시도 (`run_id=f1200_exe54r`, `CUDA_VISIBLE_DEVICES` 미지정) PID / 종료 코드 / 소요(초) | 18368 / 1 / 2.27 |
| 2차 시도 (`run_id=f1200_exe54r_r1`, UUID 지정) PID / 종료 코드 / 소요(초) | 85816 / 0 / 15187.41 |
| `sitecustomize_loaded` / `usercustomize_loaded` / `runtime_loaded_modules_unchanged` | 0 / 0 / 1 |
| `pre_binding_verified` / `post_binding_verified` / `post_init_bus_verified` | 1 / 1 / 1 |
| 문항 수 (`n_items`) / 고유 프롬프트 해시 수 (`prefix_ids_sha256_unique_count`) / `donor_self_matches` | 1200 / 1200 / 0 |
| 입력 프롬프트 토큰 길이 (`min` / `median` / `max`) / 제거된 문제 토큰 최대치 | 27 / 68 / 1692 / 0 |
| 생성 토큰 길이 (`tokens_mean` / `tokens_median` / `tokens_max`) | 237.84 / 173 / 512 |
| EOS 정지 비율 (`eos_stop_rate`) | 0.7825 |
| 초기 GPU 메모리 사용량 / 전체 용량 (MiB) | 1322 / 24564 |

### 2-3. `Seed 2047 row6_R_P_const` 1,200문항 단일 행 채점 결과 (H2 비교 통계 미산출)

| 행 (`row`) | 시드 (`seed`) | 문항 수 (`n`) | `strict` 정답 수 | `strict` 비율 (%) | `lenient` 정답 수 | `lenient` 비율 (%) | `boxed` 추출 수 | `boxed` 비율 (%) | `v1` 종료 코드 | `v3` 종료 코드 | `v3` 채점 소요(초) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `row6_R_P_const` | 2047 | 1200 | 171 | 14.25 | 195 | 16.25 | 776 | 64.67 | 1 | 0 | 80.74 |

### 2-4. 30분 주기 서버 GPU 점검 요약 (`17:54:14+09:00`, `18:23:26+09:00`)

| 점검 시각 (`poll_ts`) | 전체 GPU 수 | CUDA 프로브 실행 수 | GPU 1 메모리(MiB) / 프로브 `rc` | GPU 3 메모리(MiB) / 프로브 `rc` | 적격 유휴 GPU 수 (`eligible_gpu_count`) | 자동 기동 여부 (`autostart_triggered`) |
|---|---:|---:|---:|---:|---:|---:|
| `2026-11-06T17:54:14+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |
| `2026-11-06T18:23:26+09:00` | 8 | 2 | 19 / 1 | 19 / 1 | 0 | 0 |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
1. **1차 실행 래퍼(`run_and_grade_seed2047_pconst_f1200.py`)의 `CUDA_VISIBLE_DEVICES` 미지정 종료**: `eval_seed2047_armb_full_row6_R_P_const_f1200_exe54r.log` (`SHA256: 51a15ce376b2b130dd3ce3ab043ab3c5772b23b50ac3e90c9bde565f6d12dc04`)에서 `CUDA_VISIBLE_DEVICES`에 로컬 RTX 4090 UUID(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)가 지정되지 않아 러너의 호스트 프로필 검증에 의해 `2.27`초 만에 `returncode=1`로 중단되었습니다. 규칙 3에 따라 1차 로그와 프로비넌스 파일을 보존하고 `run_and_grade_seed2047_pconst_f1200_r1.py`에서 UUID를 명시하여 재실행했습니다.
2. **`r1` 래퍼 내 구버전 `codex_grade_local_exe54r.py` (`v1`)의 `F_ids.json` SHA256 핀 불일치**: `run_and_grade_seed2047_pconst_f1200_r1.py`는 `STATUS-7C` 이전(`14:29+09:00`)에 기동되어 내부에서 `codex_grade_local_exe54r.py` (`v1`, `SHA256: 976bdd519d7579bbd4289fb673ceb9cfce430c560f518c9eb863742cd814ac25`)를 호출했으며, 생성 종료 직후 `grade_seed2047_row6_R_P_const_f1200_exe54r_r1.log` (`SHA256: b149b07e4a17413821ed6563ac12c8f0ec5f729c005f8f8cd0aea1a257b9ebc6`)에서 `Order file SHA256 mismatch`로 `returncode=1` (소요 `0.79`초)을 기록했습니다. 규칙 3에 따라 `v1` 채점 로그 및 프로비넌스를 그대로 보존했습니다.
3. **`codex_grade_local_exe54r_v2.py`의 Windows `_no_timeout` shim으로 인한 `math_verify` 심볼릭 비교 무한 대기**: `handoff/codex/scripts/codex_grade_local.py`에서 계승한 `_windows_timeout_shim()`(줄 27~34)은 Windows에서 `math_verify`의 타임아웃 데코레이터(`_g.timeout`, `_p.timeout`)를 무동작(`lambda f: f`)으로 치환합니다. 그러나 집합 `F` (1,200문항) 중 4개 문항(`q=4595`, `q=3515`, `q=3444`, `q=4681`)에서 `sympy` 심볼릭 비교가 종료되지 않아 `v2` 채점 프로세스가 첫 번째 해당 문항(`q=4595`)에서 무한 대기했습니다. 이에 불변 채점기(`s5_eval_grader_v2.py`, `SHA256: 90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`)는 전혀 건드리지 않고, 래퍼 `codex_grade_local_exe54r_v3.py` (`SHA256: 499e6f35ee955126f32f6bf09487b252cb57be2242693d4c6dd70782afd8af25`, diff `codex_grade_local_v2_to_v3.diff` `SHA256: 0b511930882873417b2e1441c1edfa24bb3fa3f92f14a5ddb6c06725bcc67448`)에서 Linux `signal.alarm(timeout_seconds=5)`와 동일하게 5초 경과 시 데몬 스레드에 비동기 종료를 주입하고 `TimeoutException`을 발생시키도록 수정하여 `80.74`초 만에 채점을 마쳤습니다.

## 4. 하지 못한 것과 이유
1. **H2(`P_const - pure`) 비교 통계 산출 보류**: `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2("H2 비교 통계(P_const − pure)는 H1 6행이 모두 끝난 뒤에 함께 계산합니다") 지시에 따라, 본 보고서에서는 단일 행 정답 수(`strict`, `lenient`, `boxed`)만 보고하고 비교 통계는 `0`건 산출했습니다.
2. **서버 Stage B(`E_F.pt`, `Z_F.pt`) 자동 기동 미발생**: `17:54:14+09:00` 및 `18:23:26+09:00` 점검 시 서버 GPU 1·3의 CUDA 컨텍스트 생성 프로브가 `returncode=1`을 반환하고 나머지 허용 GPU(4, 5, 6, 7)는 타 프로세스가 점유 중이어서 `eligible_gpu_count=0`이었습니다.
3. **나머지 Stage C 보조 행 3개(`Seed 2049 row6_R_P_const`, `Seed 2050 row6_R_P_const`, `row1_pure`) 미마무리**: 로컬 RTX 4090에서 순차 실행 중이며, 현재 `Seed 2049 row6_R_P_const` 1,200문항 자유생성(`INBOX/20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200/`)이 진행 중입니다.

## 5. 재현 명령
```powershell
# 1. Seed 2047 row6_R_P_const 1,200문항 생성 (로컬 RTX 4090)
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200\run_and_grade_seed2047_pconst_f1200_r1.py

# 2. codex_grade_local_exe54r_v3.py 기반 단일 행 채점 (CPU)
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200\grade_seed2047_pconst_v3.py

# 3. STATUS-8 보고서 및 CITATION-LEDGER 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200\cite_exe54r_status8.py
```

## 6. 산출물 SHA256
| 파일명 | SHA256 |
|---|---|
| `child_startup_provenance_eval_seed2047_full_row6_R_P_const_f1200_exe54r_r1.json` | `a8c27302dfe0f7c1ad3b7572883354d28f7f5ac8a885f67596edd1ca7dfb04cf` |
| `CITATION-LEDGER.json` | `d98466f41619a3d8719f90250a12f4654340940592e2d212d299ebc951cbb346` |
| `cite_exe54r_status8.py` | `1dedd23b7306524327982437381b65c0651383c4ad8d9cdb9da5bd0067425bae` |
| `codex_grade_local_exe54r.py` | `976bdd519d7579bbd4289fb673ceb9cfce430c560f518c9eb863742cd814ac25` |
| `codex_grade_local_exe54r_v2.py` | `30c8dac0f3f02da869b177473ef4a3764fc63eb1a8d2299d4644d9d71d33c5ca` |
| `codex_grade_local_exe54r_v3.py` | `499e6f35ee955126f32f6bf09487b252cb57be2242693d4c6dd70782afd8af25` |
| `codex_grade_local_to_exe54r.diff` | `5532ec10e0c7ab21701d8461b9b29e7d08fc6290d7aee38ab2f098b55a3e6b13` |
| `codex_grade_local_v2_to_v3.diff` | `0b511930882873417b2e1441c1edfa24bb3fa3f92f14a5ddb6c06725bcc67448` |
| `eval_manifest_seed2047_full_row6_R_P_const_f1200_exe54r_r1.json` | `900bb9441caa3a83aacb636271a7548910ea01b643a7eeb748331dbd6cb85791` |
| `eval_seed2047_armb_full_row6_R_P_const_f1200_exe54r.log` | `51a15ce376b2b130dd3ce3ab043ab3c5772b23b50ac3e90c9bde565f6d12dc04` |
| `eval_seed2047_armb_full_row6_R_P_const_f1200_exe54r_r1.log` | `a185eb8a2d2438c74f5881083da9a2f541357ff124cb85aabafda628ac13692b` |
| `exe54r_v3_to_exe54r_v4.diff` | `4e8fb2d830339c5963e9010bb87ec4b3f7c500615db1d825228f73fa1ee8905b` |
| `gen_row6_R_P_const_seed2047_full_f1200_exe54r_r1.jsonl` | `cbed2c9c95f2df57f439a61fca890c710bdbdd7a6038d96b9bbce82a650069e5` |
| `grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json` | `d2cd288d4d5b854cbbada913bea9d0183f1da54c210915edea7b275712f9d026` |
| `grade_provenance_seed2047_row6_R_P_const_f1200_exe54r_r1.json` | `4b8d8b0d2fa1466b480d1dd31a256bd9987186ac22612bb479f4ada126f2a3c3` |
| `grade_provenance_seed2047_row6_R_P_const_f1200_exe54r_r1_v3.json` | `8706548678578315685a790de05db8077810c0c827683b42ded64113fe59d24b` |
| `grade_seed2047_pconst_v2.py` | `333089dfc554ca2fb50d822b0bfcf9d5c6441baba082bfab481355e2c9134a1d` |
| `grade_seed2047_pconst_v3.py` | `026a4dc86dfe19aa2b259105d6dfc39530046cb8825659dff030073d8c59f117` |
| `grade_seed2047_row6_R_P_const_f1200_exe54r_r1.log` | `b149b07e4a17413821ed6563ac12c8f0ec5f729c005f8f8cd0aea1a257b9ebc6` |
| `grade_seed2047_row6_R_P_const_f1200_exe54r_r1_v3.log` | `67c995607859b7fad17e701fb4902c4e049a9840965b686640c759ffa9575b49` |
| `grade_spec_row6_R_P_const_seed2047_f1200_exe54r_r1.json` | `0c223eb3015558641b52219c1807827e7911266b0aa3d74424f17920078ddc2c` |
| `grade_spec_row6_R_P_const_seed2047_f1200_exe54r_r1_v2.json` | `0c223eb3015558641b52219c1807827e7911266b0aa3d74424f17920078ddc2c` |
| `grade_spec_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json` | `0c223eb3015558641b52219c1807827e7911266b0aa3d74424f17920078ddc2c` |
| `poll_server_gpus_v8_r3.py` | `49e62f2a950514df235d874bbca50a34b6b19a6ad2e90b903f170fc2403c00c8` |
| `prepare_v4_runner_and_grader.py` | `39468e16c5825bf6d1b132aefda8739b4430a28a56522a9542ed7d649c6d7d7d` |
| `process_provenance_eval_seed2047_full_row6_R_P_const_f1200_exe54r.json` | `0d3bbdd0615c9001335ada09b8760157b81676981a80f918c7633dd7f98f705a` |
| `process_provenance_eval_seed2047_full_row6_R_P_const_f1200_exe54r_r1.json` | `3e7fe5ba1035127a68841638304bd0e9f6291ba6668547e07f892ebf688a1a96` |
| `run_and_grade_seed2047_pconst_f1200.py` | `32d529e416ae68d453adb67ffb445e38577994828643d7551b19b459343ca25a` |
| `run_and_grade_seed2047_pconst_f1200_r1.py` | `fe4f556f5b95ceca3ccf75c4f0bbeeaca2556b28912f0035aec4d15854d7757b` |
| `server_gpu_poll_20261106T175414_0900.json` | `a12cb183e69c5452589cced796cac5d3c93dac968a3406e0ee1127e3749ea999` |
| `server_gpu_poll_20261106T182326_0900.json` | `8a37d7f643f3dce69408b42d93503753ec503e51e25125e1bcd06f321c29e590` |
| `status8_seed2047_pconst_f1200_manifest.json` | `4d96a923f6c46b4869897d9b9c541de1fbac2bef662f3675cbdc0f3575f1337c` |
| `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py` | `d40c931bfcddfd88ecf25abd6bf48d31e5963d6ce1dd575ac85b397f3459da22` |
| `v4_cpu_preflight_row1_pure_seed2047_f1200.json` | `ee32e38f9b4661eec6cb82eaebf25923d1be3e966f6755d45b4465eb43e22575` |
| `v4_cpu_preflight_row1_pure_seed2047_f1200.log` | `b464e00fca0d0980a35eeb8895a0db6caf2a301b7d1e47991f11472a6cd5a2f8` |
| `v4_cpu_preflight_row6_R_P_const_seed2047_f1200.json` | `9647b0d67b9156e0fae2f0086f5a71e5ba92014e6e23c50b6a64e8b19fbbcc90` |
| `v4_cpu_preflight_row6_R_P_const_seed2047_f1200.log` | `2ccf159ed84ef30bb828bf4d33812d2863ae3fab1ef6d2dbe8b96ba403babb76` |
| `v4_cpu_preflight_row6_R_P_const_seed2049_f1200.json` | `960dda9b7edd257bcbd8d9a4ae67b04d5fe64ca7599909abee4112aeb9e2738e` |
| `v4_cpu_preflight_row6_R_P_const_seed2049_f1200.log` | `453ab598efb357fb73e8313f7fcfa98725c37c68a953837ff09aa03a9c3a9f76` |
| `v4_cpu_preflight_row6_R_P_const_seed2050_f1200.json` | `d24c9cddd087a59f4f076ef17edb0825390e5cde725e2e293ca1ed92a9cc45a8` |
| `v4_cpu_preflight_row6_R_P_const_seed2050_f1200.log` | `ff26140ac85276a2bd5082d3c2a6db9744d2e6b48e7973268ae04c1351071bbb` |
| `v4_prep_summary.json` | `60242fd788ca760da39f69a6033041589f88747d1ed5d476a23d8ad048b5be27` |

## 7. 의견(판정 아님)
- 집합 `F` (1200문항)에서 `Seed 2047 row6_R_P_const`의 단일 행 집계는 `lenient=195/1200` (`16.25%`), `strict=171/1200` (`14.25%`), `boxed=776/1200` (`64.67%`)로 기록되었습니다.
- 차기 보조 행(`Seed 2049 row6_R_P_const`, `Seed 2050 row6_R_P_const`, `row1_pure`) 채점 시에도 `codex_grade_local_exe54r_v3.py`를 사용하여 Windows에서 Linux `signal.alarm(5)`와 동일하게 타임아웃이 작동하도록 하겠습니다.
