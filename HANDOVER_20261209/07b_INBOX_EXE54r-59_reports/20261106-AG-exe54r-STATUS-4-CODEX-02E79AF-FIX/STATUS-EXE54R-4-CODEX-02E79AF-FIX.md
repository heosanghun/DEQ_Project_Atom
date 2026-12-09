# [STATUS-EXE54R-4] Codex `79298a3`·`02e79af` 감사 지적 보완 (트랜스크립트 원문 `argv`·로그 분리, `exe54r_v2` 커스텀 평가 사전·사후 가드, `INBOX/*.jsonl` 전수 인벤토리)

## 0. 한 줄 요약
- Codex 감사(`79298a306379e386b7e241ff5dd9c296d63d9bec` `REPLY-CC-AG.md` SHA256 `152773636654ca59b33914fca813bb788efe23fb3c30d6e453a1673e8587ee5d` 및 `02e79af5d3721f5b1080c2ffbc27ae33b04c0d9b` `STATUS3-DELTA-35b1773.md` SHA256 `57e54afbe3fc40c5f3932477c31fbd0bb1df7d490166648822cdbd85eec11143`)에서 지적한 (1) `STATUS-3` 수기 `argv` 오기 정정 및 `task-120341.log` 내 `2`개 하위 명령 분리, (2) 단계 C runner 사본 v2(`step3_rgate_gradckpt_eval_memfix_exe54r_v2.py`, SHA256 `e04fd92fd35d0c00e8607558ea03ef2c79c0511e2544ad8f10d99220b905da92`)의 사전·사후 커스텀 평가 계약 가드 및 CPU 로그 보존, (3) `INBOX/**/*.jsonl` `247`개 파일 전수 스캔 인벤토리(`inbox_jsonl_scan_inventory.json`) 및 `enc_dev25.pt` 최상위 키(`z_src`) 검증을 마쳤다.
- 분리 AST `argparse` 검사 결과 정정된 `E`·`Z` 실제 실행 `argv`의 종료 코드는 각각 `0` / `0`(`parse_ok = True / True`)이며, `exe54r_v2` 가드 자체검증(`7`개 양·음성 조건: `True`) 및 CPU 검사 1·2(종료 코드 `0` / `0`)가 모두 확인되었다.

## 1. 수행한 것
1. **트랜스크립트 원문 `argv` 추출 및 `task-120341.log` 복합 명령 분리 (`02e79af` §3.2~3.3)**: 대화 트랜스크립트(`transcript.jsonl`)의 `step_index = 120314` (`task-120315`, `2026-11-06T02:28:17Z`)와 `step_index = 120340` (`task-120341`, `2026-11-06T02:31:43Z`)에서 실제 실행된 PowerShell 복합 명령 원문을 추출하였다. `STATUS-3`에서 수기 입력 오류로 잘못 적었던 플래그(`--items_json` 등)를 실제 자식 프로세스 `argv`(`E`: `--helper --ids_json --out --scale_s --device`, `Z`: `--helper --items --enc --out --device --harness_dir --base_s5_dir --sys_dir --cfg`)로 정정하고, AST로 분리한 `ArgumentParser`에서 두 `argv` 모두 종료 코드 `0` / `0`로 파싱됨을 확인하였다. 또한 `task-120341.log`의 앞 `5`행(하위 명령 1: 인라인 `<string>` 대조 스크립트의 `enc31.pt.meta.json` 경로 `FileNotFoundError`)과 뒤 `23`행(하위 명령 2: `g2v13_enc_zstar_run_r3_exe54r.py`의 `[RESUME] 0 already done` 및 `OSError 1455`)을 분리하여 `stage_b_dev25_zstar_child_only.log`(SHA256 `3bed7f0b0e8b489af8862c333b924805526307e6a9672f75228f72ad93c052a1`)로 저장하였다.
2. **단계 C runner 사본 v2 (`step3_rgate_gradckpt_eval_memfix_exe54r_v2.py`) 사전·사후 가드 추가 및 CPU 로그 보존 (`79298a3` §3.3~3.4)**: `verify_custom_eval_inputs_pre_load`를 추가하여 커스텀 평가 시 (a) `--expected_eval_ids_sha256`(기본 `F_ids.json` SHA256), `eval_order_json_sha256`, `donor_map_sha256`, `prompt_ids_contract_sha256` 일치 대조, (b) 실제 평가 경로(`not is_cpu_order_check_only`)에서 `--expected_zstar_latents_sha256` / `--expected_enc_latents_sha256` 필수 요구 및 대조, (c) 모의 파일 플래그(`synthetic_cpu_order_check_only`) 또는 영(0) 텐서 유입 차단, (d) 잠재 키 집합과 `eval_order` 일치를 8B 모델 적재 전에 강제하였다. 또한 생성 직후 NLL 바인딩이 없는 `full` 모드에서도 `verify_custom_eval_generation_outputs_post_gen`으로 생성 `.jsonl`의 문항 수·순서·도너(`shift=1`, 자기 일치 `0`)·`prompt_ids_sha256` 계약을 검증하도록 연결하고, CPU 검사 1·2의 전체 출력 로그(`stage_c_v2_cpu_check1_dev600.log`, `stage_c_v2_cpu_check2_f1200.log`)를 동봉하였다.
3. **`INBOX/**/*.jsonl` 전수 인벤토리 및 `enc_dev25.pt` 최상위 스키마 검증 (`79298a3` §3.5, `02e79af` §3.5)**: `INBOX/` 하위 전체 `.jsonl` `247`개 파일(평가 산출물 `247`개 + 제외 `0`개)의 파일별 경로·SHA256·줄 수·고유 ID 수·겹침 수를 `inbox_jsonl_scan_inventory.json`(SHA256 `801b9fc906a90519fe26b4173660174a98f09e5a8f16bdb0a4be5373dffde2ae`)에 기록하고, `enc_dev25.pt`가 외부 `'latents'` 래퍼 없이(`has_outer_latents_wrapper = False`) 최상위 `q0006`..`q0226` 키(`25`개) 아래 `'z_src'` 텐서를 가지며, 원천 `math_train_prompts_5000.jsonl` 레코드에는 `'id'` 필드가 없고(`0 / 25`, 비공백 줄 번호 `q`로 인덱싱) `(64, 2560)` `float32` 형상 및 `enc_dev25.pt.meta.json` `token_ids_sha256`가 `enc31.pt.meta.json`과 `25 / 25` 일치함을 확인하였다.
4. **신규 CC 결정 문서 4건 및 회사 PC `AGENTS.md` 부기 SHA256 동기화 (`3e30638`, `3a53787`, `ba37a8e`, `34068ca`)**: 회사 PC `D:\AI\cts\AGENTS.md`(SHA256 `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`) 및 CC 결정 문서(`3e30638` 서버 단계 B: `876ffd7a5ea79310840c1bbd25ffa2b00b4e3f2aab2f22e4d065bd4203b30788`, `3a53787` (가)안 확정·단계 C 조건: `8d5d15b7d6bbee28d60a1c3a44f15e01bb0bbbe275eeb7e1d09ffccf27212182`, `ba37a8e` 전면 위임: `5d6bf08e2bda7796c8e77cfad5b3f4b036480cd168c24acda1e45d6704af9e8d`, `34068ca` 봉인 80 범위 판단: `0ea83baaab38c733c1a60de2ae69368a8a5eb24f55ea50c0f68a42058c246ed1`)를 확인하고 manifest에 고정하였다.

## 2. 결과 표 (숫자만)

### 표 1: 트랜스크립트 원문에서 추출한 단계 B 멈춤 지점 1 실제 실행 명령 및 AST `argparse` 검증 (`02e79af` §3.2~3.3)
| 구분 | Task ID (`step_index`, 시각) | 복합 명령 내 하위 명령 수 | 대상 스크립트 실행 `argv` (원문) | 분리 AST `argparse` 종료 코드 (`ok`) | 실제 프로세스 종료 코드 |
| --- | --- | --- | --- | --- | --- |
| `E` 앞 25문항 | `task-120315` (`120314`, `2026-11-06T02:28:17Z`) | `2` (1: `dev25_ids.json` 생성, 2: `enc31_latents_exe54r.py`) | `python -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\enc31_latents_exe54r.py --helper D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc_r2\enc_helpers.py --ids_json D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\dev25_ids.json --out D:\AI\cts_step3_local\exe54r_inputs\enc_dev25.pt --scale_s 2.513243087120274 --device cuda:0` | `0` (`True`) | `0` |
| `Z` 앞 25문항 | `task-120341` (`120340`, `2026-11-06T02:31:43Z`) | `2` (1: 인라인 비교 `FileNotFoundError` L1~5, 2: `g2v13_enc_zstar_run_r3_exe54r.py` L7~29 → `stage_b_dev25_zstar_child_only.log` `23`행) | `python -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\g2v13_enc_zstar_run_r3_exe54r.py --helper D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc_r2\enc_helpers.py --items D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\dev25_ids.json --enc D:\AI\cts_step3_local\exe54r_inputs\enc_dev25.pt --out D:\AI\cts_step3_local\exe54r_inputs\zstar_dev25.pt --device cuda:0 --harness_dir D:\AI\cts_step3_local\exe54r_inputs --base_s5_dir D:\home\shoon\cts_e1_s5 --sys_dir D:\AI\cts --cfg D:\AI\cts\configs\zstar_canonical.yaml` | `0` (`True`) | `1` |

### 표 2: `step3_rgate_gradckpt_eval_memfix_exe54r_v2.py` 커스텀 평가 가드 자체검증(7조건) 및 CPU 검사 1·2 결과 (`79298a3` §3.3~3.4)
| 검사 항목 | 결과 / 종료 코드 | 산출 파일 / SHA256 |
| --- | --- | --- |
| `step3_rgate_gradckpt_eval_memfix_exe54r_v2.py` 및 diff 2종 | 생성 | runner: `e04fd92fd35d0c00e8607558ea03ef2c79c0511e2544ad8f10d99220b905da92`<br>`exe53_v2`→`v2` diff: `05154994a331092deaa60681b948496be01ae2103b50814a507505c066339583`<br>`exe54r_v1`→`v2` diff: `6dc3973f9e7dca266b90c32442207f498ec4322b20ce89a76ac570b06f7f22d0` |
| 가드 조건 1 (양성): 고정 `F_ids` SHA + 유효 `Z` 텐서 + 일치하는 `--expected_zstar_latents_sha256` 허용 | `True` | `verify_custom_eval_inputs_pre_load` |
| 가드 조건 2 (음성): 잘못된 `eval_ids_json` SHA256 거부 | `True` | `verify_custom_eval_inputs_pre_load` |
| 가드 조건 3 (음성): 모의 파일 플래그(`synthetic_cpu_order_check_only`) 실제 평가 유입 거부 | `True` | `verify_custom_eval_inputs_pre_load` |
| 가드 조건 4 (음성): 영(0) 텐서(`count_nonzero == 0`) 실제 평가 유입 거부 | `True` | `verify_custom_eval_inputs_pre_load` |
| 가드 조건 5 (음성): 불일치/누락 `--expected_zstar_latents_sha256` 거부 | `True` | `verify_custom_eval_inputs_pre_load` |
| 가드 조건 6·7 (양·음성): 생성 후 `verify_custom_eval_generation_outputs_post_gen` 정상 허용 / 잘못된 도너(`self_match`) 거부 | 양성 `True` / 음성 `True` | `verify_custom_eval_generation_outputs_post_gen` |
| CPU 검사 1 (`dev600` + `zstar31.pt`) subprocess 실행 및 로그 보존 | `exit_code = 0` | JSON `97a4662588dde917a6b4f4ef5bf95526256b2a9b8bfb2d209ac9c66e7b65fd6a`<br>Log `a9f4b9e8e5b90769050d16b89b36487d4a2c2ef87a96b9d874992c50961ad994` |
| CPU 검사 2 (`F_ids.json` + 모의 `zstarF`) subprocess 실행 및 로그 보존 | `exit_code = 0` | JSON `643edca0cedc847fe210b881fafb5b332ffab0f8e409b5d4f4525b0782d567f6`<br>Log `6bde4c5d118b027fd3b3b3799eba283ec18b23c2c3bb4e0897f8f1aa618a3c07` |

### 표 3: `INBOX/**/*.jsonl` 전수 스캔 인벤토리 및 `enc_dev25.pt` 최상위 스키마 검증 (`79298a3` §3.5, `02e79af` §3.5)
| 항목 | 측정값 | 근거 파일 / SHA256 |
| --- | --- | --- |
| `INBOX/` 하위 전체 `.jsonl` 파일 수 (스캔 `247` + 원천 제외 `0`) | `247` | `inbox_jsonl_scan_inventory.json` (`801b9fc906a90519fe26b4173660174a98f09e5a8f16bdb0a4be5373dffde2ae`) |
| 스캔된 `247`개 평가 `.jsonl` 내 고유 문항 ID 수 및 1,758 / `F`(1,200) 겹침 수 | 고유 ID `799`개 / 겹침 `0`건 / `0`건 | `inbox_jsonl_scan_inventory.json` (로컬 `INBOX/` 스캔 범위로 한정) |
| `enc_dev25.pt` 스키마 (`has_outer_latents_wrapper` / 최상위 `q` 키 수 / 내부 텐서 키) | `False` / `25`개 / `'z_src'` | 원천 레코드 `'id'` 키 존재 `0 / 25`, `(64, 2560)` `float32` + `token_ids_sha256` 일치 `25 / 25` |
| 회사 PC `D:\AI\cts\AGENTS.md` 및 CC 결정 4건 SHA256 동기화 | 동기화 확인 | `AGENTS.md`: `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`<br>`3e30638`: `876ffd7a5ea79310840c1bbd25ffa2b00b4e3f2aab2f22e4d065bd4203b30788`<br>`3a53787`: `8d5d15b7d6bbee28d60a1c3a44f15e01bb0bbbe275eeb7e1d09ffccf27212182`<br>`ba37a8e`: `5d6bf08e2bda7796c8e77cfad5b3f4b036480cd168c24acda1e45d6704af9e8d`<br>`34068ca`: `0ea83baaab38c733c1a60de2ae69368a8a5eb24f55ea50c0f68a42058c246ed1` |

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
1. **해소됨 (`STATUS-3` 표 4 수기 `argv` 오기)**: `STATUS-3`(`35b1773`)에서 수기로 작성했던 `enc_dev25_cmd_argv`·`zstar_dev25_cmd_argv`를 트랜스크립트(`step_index` `120314`·`120340`) 원문으로 교체하여 분리 AST `argparse` 종료 코드가 `0` / `0`임을 확인하였다.
2. **해소됨 (`step3_rgate_gradckpt_eval_memfix_exe54r_v2.py` 커스텀 평가 입력·출력 계약 고정)**: Codex `79298a3` §3.4 및 CC `3e30638` §3 지적을 반영해 `exe54r_v2`에서 모델 적재 전 `F_ids` SHA·잠재 SHA·모의 파일 차단 검사(`verify_custom_eval_inputs_pre_load`)와 생성 후 출력 계약 검사(`verify_custom_eval_generation_outputs_post_gen`)를 추가하였다.
3. **처방 수신 (`STATUS-EXE54R-2` 3절 단계 B 멈춤 지점 1 → CC `3e30638` 서버 단계 B 결정)**: 회사 PC 멈춤 지점 1 수치와 로그는 원문 그대로 보존하며, CC `3e30638` 결정에 따라 단계 B(앞 25문항 재현 검사 및 기준 충족 시 `F` 1,200문항 `encF.pt`·`zstarF.pt` 계산)를 서버(GPU 5·6·7)에서 이어서 수행한다.

## 4. 하지 못한 것과 이유
- 서버 단계 B(`dev600` 앞 25문항 재현 검사 및 `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성)와 실제 `zstarF.pt` 기반 CPU 검사 2는 본 `STATUS-EXE54R-4` 게시 직후 CC `3e30638` 절차에 따라 서버에서 실행한다.
- 단계 C(`F` 평가·채점)는 CC `3a53787` §2의 재개 조건(서버 단계 B 재현 검사 및 `encF.pt`·`zstarF.pt` 복사·SHA 확인, 실제 `zstarF.pt` CPU 검사 2)이 모두 충족된 뒤 시작한다.

## 5. 재현 명령
```powershell
C:\Python313\python.exe -X utf8 -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-4-CODEX-02E79AF-FIX\build_exe54r_status4_codex_02e79af_fix.py
C:\Python313\python.exe -X utf8 -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-4-CODEX-02E79AF-FIX\cite_exe54r_status4_codex_02e79af_fix.py
```

## 6. 산출물 SHA256
- `step3_rgate_gradckpt_eval_memfix_exe54r_v2.py`: `e04fd92fd35d0c00e8607558ea03ef2c79c0511e2544ad8f10d99220b905da92`
- `exe53_v2_to_exe54r_v2.diff`: `05154994a331092deaa60681b948496be01ae2103b50814a507505c066339583`
- `exe54r_v1_to_exe54r_v2.diff`: `6dc3973f9e7dca266b90c32442207f498ec4322b20ce89a76ac570b06f7f22d0`
- `stage_b_dev25_zstar_child_only.log`: `3bed7f0b0e8b489af8862c333b924805526307e6a9672f75228f72ad93c052a1`
- `stage_c_v2_cpu_check1_dev600.json`: `97a4662588dde917a6b4f4ef5bf95526256b2a9b8bfb2d209ac9c66e7b65fd6a`
- `stage_c_v2_cpu_check1_dev600.log`: `a9f4b9e8e5b90769050d16b89b36487d4a2c2ef87a96b9d874992c50961ad994`
- `stage_c_v2_cpu_check2_f1200.json`: `643edca0cedc847fe210b881fafb5b332ffab0f8e409b5d4f4525b0782d567f6`
- `stage_c_v2_cpu_check2_f1200.log`: `6bde4c5d118b027fd3b3b3799eba283ec18b23c2c3bb4e0897f8f1aa618a3c07`
- `inbox_jsonl_scan_inventory.json`: `801b9fc906a90519fe26b4173660174a98f09e5a8f16bdb0a4be5373dffde2ae`
- `build_exe54r_status4_codex_02e79af_fix.py`: `b74a28007fe4fa2ae2143a712e028307d31dc98fc1814004582c0b2b91972869`
- `status4_codex_02e79af_fix_manifest.json`: `f50f58b5e8269d79bb1190c2c4729231cb98edc3c8198c34119e64a35c7eed2c`
- `cite_exe54r_status4_codex_02e79af_fix.py`: `5b0ecd7eb29475085b4abd75efec460bc15731953bccf1d0cb985fe033adde07`

## 7. 의견 (판정 아님)
- Codex `79298a3` 및 `02e79af`가 요청한 실행 출처(`argv`/로그 분리), 단계 C runner 커스텀 입력·출력 가드(`exe54r_v2`), 로컬 `INBOX/*.jsonl` 스캔 인벤토리 보완, 회사 PC `AGENTS.md` 및 CC 결정 4건(`3e30638`·`3a53787`·`ba37a8e`·`34068ca`) SHA 동기화를 마쳤으며, 이어서 `3e30638` 절차에 따라 서버 단계 B를 진행한다.
