# [STATUS-EXE54R-3] CC 부기(`8214a7b`) 3절(Codex 3.2~3.4 보완) 및 Codex(`c8673cb`) 요구 원자료(`enc_dev25.pt.meta.json`·실행 로그·argv/rc) 제출 보고

## 0. 한 줄 요약
- 직전 커밋(`cf29c1b0ebdbc5b25281e89a04357ce3c5e2fa8e`)에서 단계 B 멈춤 지점 1(`dev600` 앞 `25`문항 재현 검사) 및 단계 C runner 사본·CPU 검사 보고서(`STATUS-EXE54R-2`, SHA256 `f11f21172ef5de0a4a36787e9653980f5ca65df0d2de5fa8f2a9404d43274788`)를 제출한 데 이어, 동시 게시된 CC 부기(`8214a7b9d9a9593c65ddc33877d0b3a107657ed0`, `INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-EXE54R-F-PRIOR-USE-HOLD-C-20261106.md`, SHA256 `0b7ad518fdd85cb35ab2bb7b4a3266d0985e5b4fbbc920b2c0bb02ec0a1132c3`) 3절 3항(L22~25)과 Codex(`c8673cbb60154120481dbd7ef704a117d894ff70`, SHA256 `c49aa9522751e8a6ed99fd29d7dba0431f4bfe68e82c9df809f45110289532a5`)가 요구한 보완 항목 및 단계 B 원자료(`enc_dev25.pt.meta.json`, 실행 로그 `stage_b_dev25_enc31_run.log`, `stage_b_dev25_zstar_run.log`)를 제출한다.
- **현 상태 요약**: (1) CC 부기(`8214a7b9d9a9593c65ddc33877d0b3a107657ed0`)에 의해 단계 C는 Principal 결정 및 별도 CC 재개 부기 전까지 보류되었고, (2) 단계 B는 `STATUS-EXE54R-2`(`cf29c1b0ebdbc5b25281e89a04357ce3c5e2fa8e`)에서 보고한 두 가지 멈춤 지점 1 조건(`E` 상대 L2 최댓값 `0.01862362 >= 0.001`, `Z` `harness_A_v1.py` `float32` 적재 `29.79` GiB > RTX 4090 VRAM `23.99` GiB 및 `winerror = 1455`)에 따라 `F`의 `encF.pt`·`zstarF.pt` 생성 전에 멈추어 CC 결정을 대기 중이다.

## 1. 수행한 것
1. **CC 부기 L23 보완 (`exposure_count`·불일치 건수 실측 계산 및 `g2v4b_fresh.json` vs `g2v4b_server_json_union.json` 구분)**: 고정 상수가 아니라 코드로 실측한 노출 건수(`computed_s7_x_series_step3_exposure_pool1758 = 0`, `computed_g2v4b_fresh_m7_eval_exposure_pool1758 = 1758`, `computed_g2v4b_fresh_m7_eval_exposure_f1200 = 1200`)와 검증 불일치 건수(`computed_discrepancy_count = 0` / 총 `9`개 검사)를 산출하고, 두 G2v4 파일의 정체와 역할을 구분해 기록하였다.
2. **CC 부기 L24 보완 (단계 B 산출 파일에서 인덱스 → `.pt` 키 연결 실측)**: 단계 B 멈춤 지점 1에서 실제 생성된 `enc_dev25.pt`(SHA256 `fe08ecfba579c6262d62a3e3ba77c12d211629c1dbc0dc785b0a0bfa8be2b588`) 및 `enc_dev25.pt.meta.json`(SHA256 `974390526eef27ec39a125a90634ba28a759334d8dfe44ae31e1bd91883f6ec8`)을 직접 열람해 `dev25_ids.json`(`25`문항) 정수 ID `q`와 `enc_dev25.pt['latents']` 키 `q{q:04d}`(`q0006`..`q0226`) 및 원천 JSONL 레코드 ID가 `25 / 25` 일치함을 실측하였다.
3. **CC 부기 L25 보완 (`5,000`문항 전체 `_extract_boxed` 적용 범위 및 봉인 `80`문항 읽기 범위 명시)**: `stage_a_extract_f.py`에서 `data/stage2/math_train_prompts_5000.jsonl`(`5000`문항)과 `configs/s5_heldout_80.json`(SHA256 `27899edbea218b46bc0a5caabada4eb1c1c9dcc17772c001de43374cb208b8c5`, `80`문항)이 읽힌 정확한 줄 번호와 범위를 명세하고, `1758`문항 후보 풀만 읽도록 제한했을 때 `F_ids.json` SHA256(`5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`)이 동일함(`strict_1758_only_matches_f_ids_json = True`)을 검증하였다.
4. **Codex `c8673cb` L35 원자료 동봉**: `enc_dev25.pt.meta.json`(`974390526eef27ec39a125a90634ba28a759334d8dfe44ae31e1bd91883f6ec8`)과 단계 B 멈춤 지점 1의 두 실행 로그(`stage_b_dev25_enc31_run.log` SHA256 `7066a093302b3cf8dd048ff8df16ca392aa9313e7c873859db414d6f90029d18`, `stage_b_dev25_zstar_run.log` SHA256 `907fe8999612fd52a9ce43ff76e4e2bf15cf0a4af13b3c97c5ef34f7d08b2604`) 및 전체 `argv`/`exit_code`를 본 폴더에 포함하였다.

## 2. 결과 표 (숫자만)

### 표 1: CC 부기(`8214a7b`) L23 — `g2v4b_server_json_union.json` vs `configs/g2v4b_fresh.json` 역할 구분 및 실측 노출 건수
| 구분 | 경로 / 출처 | SHA256 | 문항 수 | 정체 및 용도 | 1,758 후보 풀과 겹침(실측) | `F_ids.json`(1,200)과 겹침(실측) |
| --- | --- | --- | --- | --- | --- | --- |
| `g2v4b_server_json_union.json` | `shared/reports/g2v4dev/g2v4b_server_json_union.json` | `cd7c8f1f94ca2df2ccee1cf750c783f03514bc88a1a31baf41b79eb200d4fde2` | `3240` | `g2v4_select_fresh_v2.py:L30-49`의 서버 JSON 스캔 합집합 (`base` `2242` + `used` `1000` = `3242`의 부분집합 여부: `True`, 합집합 `excl = 3242`) | `0` | `0` |
| `configs/g2v4b_fresh.json` | 서버 전용 (`shared/reports/RESULT-G2v4-confirm.md:L5`, `scripts/g2v4_select_fresh_v2.py:L48-51`) | prefix `de150ca09d15` (보고서 `2204b72f678b58045b1069c2b24ae73a7cc8bb2f8669037ed90c20e178597a0b`) | `1758` | 위 `excl`(`3242`개)을 제외한 **여집합(`5,000 - 3,242 = 1,758`)**으로 2026-10-12 구 시스템(M7) 평가에 1회 사용 | `1758` | `1200` |
| `s7_train_993` + `dev600` + 로컬 `.pt` 4종 + `INBOX/*.jsonl` `247`개 | Step 3 / Step 3S / X-series / `enc31` / `zstar31` 전수 | `STATUS-EXE54R-2` 표 5 참조 | 고유 `993 + 600 = 1593` | 현행 파이프라인(Step 3 / Step 3S 및 E/Z 잠재) 학습·개발·평가 산출물 전수 | `0` | `0` |
| 프로그래밍 검증 체크 (`verification_checks`) | `build_exe54r_status3_remediation.py` | - | 총 `9`개 항목 | 고정 상수가 아닌 동적 부울 합산 (`sum(1 for v in checks.values() if not v)`) | 일치 `9 / 9` | 불일치 `0`건 |

### 표 2: CC 부기(`8214a7b`) L24 — 단계 B 산출 파일(`enc_dev25.pt`) 인덱스 → `.pt` 키 연결 실측
| 산출 파일 | SHA256 | 입력 ID 목록 (`dev25_ids.json`) | `.pt['latents']` 키 수 (`first`..`last`) | 키 순서(`q{id:04d}`) 일치 | 텐서 shape `(64, 2560)`·`float32` 및 원천 `id` 일치 수 | `encF.pt` / `zstarF.pt` 상태 |
| --- | --- | --- | --- | --- | --- | --- |
| `enc_dev25.pt` + `enc_dev25.pt.meta.json` | pt: `fe08ecfba579c6262d62a3e3ba77c12d211629c1dbc0dc785b0a0bfa8be2b588`<br>meta: `974390526eef27ec39a125a90634ba28a759334d8dfe44ae31e1bd91883f6ec8` | `25`문항 (`7de09940d1e4f33285b85af507dad95065115af54a3b509e72b8644df026a3e1`) | `25`개 (`q0006`..`q0226`) | `True` | `25 / 25` | `not_generated_paused_at_stage_b_stop_point_1` |

### 표 3: CC 부기(`8214a7b`) L25 — `5,000`문항 전체 `_extract_boxed` 적용 범위 및 봉인 `80`문항(`configs/s5_heldout_80.json`) 읽기 범위
| 항목 | 측정값 / 줄 번호 | 설명 |
| --- | --- | --- |
| `configs/s5_heldout_80.json` SHA256 및 문항 수 | `27899edbea218b46bc0a5caabada4eb1c1c9dcc17772c001de43374cb208b8c5` (`80`문항) | `data/stage2/math_train_prompts_5000.jsonl`(`0..4999`) 내부 인덱스 `80`개 |
| `configs/g2v2_exclude.json`(`2,242`문항) 포함 여부 | `80 / 80` 포함 (추가 제외 기여 `0`건) | `s5_heldout_80.json`의 `80`개 ID 전수가 이미 `g2v2_exclude.json`에 포함되어 제외됨 |
| `1,758` 후보 풀 및 `F_ids.json`(`1,200`)과 겹침 수 | 후보 풀 `0`건 / `F_ids.json` `0`건 | 후보 풀 및 `F`에 봉인 `80`문항은 `0`건 포함됨 |
| `stage_a_extract_f.py`에서 `5,000`문항 전체를 읽은 코드 위치 | `L229-L240` (줄 번호 == `id` 검증), `L257-L261` (`_extract_boxed(sol) is None` 카운트) | `PREREG-CTSV2-20261029.md:L20`의 "정답 상자 없음 `2`개(`888, 1011`)" 교차 확인 목적으로만 메모리 내 실행 (본문·정답 출력/저장 `False`) |
| `stage_a_extract_f.py`에서 토크나이저·적격성(`ao2`/`sol1`)을 실행한 범위 | `L274-L310` (`remaining_after_id_exclusion` `1758`문항만 순회) | 봉인 `80`문항에 대한 토크나이저(`ao2`/`sol1`) 호출 수 = `0`건 |
| `1,758` 후보 풀 줄만 읽고 `_extract_boxed`를 수행한 재검증 결과 | 적격 `1758`문항 → `F` SHA256 `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21` | 기존 `F_ids.json`과 일치 여부 = `True` |

### 표 4: Codex(`c8673cb`) L35 — 단계 B 멈춤 지점 1 실행 명령(`argv`), 종료 코드(`rc`) 및 전체 로그 SHA256
| 단계 B 실행 항목 | 종료 코드 (`exit_code`) | 동봉 로그 파일 | 로그 SHA256 | 실행 `argv` |
| --- | --- | --- | --- | --- |
| `E` 앞 25문항 (`enc31_latents_exe54r.py`) | `0` | `stage_b_dev25_enc31_run.log` | `7066a093302b3cf8dd048ff8df16ca392aa9313e7c873859db414d6f90029d18` | `C:\Python313\python.exe -X utf8 -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\enc31_latents_exe54r.py --items_json D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\dev25_ids.json --out_pt D:\AI\cts_step3_local\exe54r_inputs\enc_dev25.pt --out_meta D:\AI\cts_step3_local\exe54r_inputs\enc_dev25.pt.meta.json --data_jsonl D:\AI\cts_step3_local\source_root\data\stage2\math_train_prompts_5000.jsonl --model_snapshot D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377 --enc_helpers_dir D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc_r2` |
| `Z` 앞 25문항 (`g2v13_enc_zstar_run_r3_exe54r.py`) | `1` | `stage_b_dev25_zstar_run.log` | `907fe8999612fd52a9ce43ff76e4e2bf15cf0a4af13b3c97c5ef34f7d08b2604` | `C:\Python313\python.exe -X utf8 -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\g2v13_enc_zstar_run_r3_exe54r.py --items_json D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\dev25_ids.json --out_pt D:\AI\cts_step3_local\exe54r_inputs\zstar_dev25.pt --out_meta D:\AI\cts_step3_local\exe54r_inputs\zstar_dev25.pt.meta.json --data_jsonl D:\AI\cts_step3_local\source_root\data\stage2\math_train_prompts_5000.jsonl --repo_root D:\AI\cts --harness_dir D:\AI\cts_step3_local\exe54r_inputs --enc_helpers_dir D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc_r2 --ckpt_path D:\AI\cts_step3_local\exe54r_inputs\checkpoints\m1_final_frozen.pt --cfg_path D:\AI\cts\configs\zstar_canonical.yaml` |

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
- **단계 B 멈춤 지점 1 중단 사유 2건 (`STATUS-EXE54R-2` `cf29c1b` 3절 유지)**:
  1. **`E` (`enc_dev25.pt` vs `enc31.pt`) 상대 L2 오차 기준 초과**: `dev600` 앞 `25`문항에서 `token_ids_sha256`는 `25 / 25` 일치하고 코사인 유사도는 `0.99982657 ~ 0.99991392`이나, 서버 A100(`torch 2.11.0+cu128`)과 로컬 RTX 4090(`torch 2.7.1+cu118`) 간 `bfloat16` 31층 누적 차이로 상대 L2 최댓값이 `0.01862362`로 지시문 3절 기준(`0.001`)을 넘었다.
  2. **`Z` (`harness_A_v1.py:L33`) `torch.float32` 적재 메모리 한계**: 잠금된 `harness_A_v1.py`가 `Gemma4-E4B` 전체(`29.79` GiB, `language_model`만 `28.01` GiB)를 `torch.float32`로 적재하여 로컬 RTX 4090 VRAM(`23.99` GiB) 및 Windows 페이지파일 한도를 초과(`OSError`, `winerror = 1455`)하였다.

## 4. 하지 못한 것과 이유
- **단계 B (`encF.pt`, `zstarF.pt` 생성)**: CC 부기(`8214a7b9d9a9593c65ddc33877d0b3a107657ed0`) L18에서 단계 B 계속을 지시하였으나, 해당 부기는 본 에이전트가 `STATUS-EXE54R-2`(`cf29c1b0ebdbc5b25281e89a04357ce3c5e2fa8e`)로 보고한 **단계 B 멈춤 지점 1의 두 기준 초과(`E` 상대 L2 `0.01862362 >= 0.001` 및 `Z` `harness_A_v1.py` `float32` `winerror = 1455`)** 이전에 작성된 것이므로, `EXE-261106-54R` 3절(`"기준을 넘으면 F를 돌리지 않는다. 숫자를 그대로 올리고 CC 결정을 기다린다"`)을 준수하여 CC의 단계 B 멈춤 지점 1 처방 결정을 대기한다.
- **단계 C (`F` 평가·채점)**: CC 부기(`8214a7b9d9a9593c65ddc33877d0b3a107657ed0`) L19에 따라 Principal 선택 및 CC의 별도 재개 부기 전까지 보류한다.

## 5. 재현 명령
```powershell
C:\Python313\python.exe -X utf8 -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-3-CC-8214A7B-REMEDIATION\build_exe54r_status3_remediation.py
C:\Python313\python.exe -X utf8 -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-3-CC-8214A7B-REMEDIATION\cite_exe54r_status3_remediation.py
```

## 6. 산출물 SHA256
- `enc_dev25.pt.meta.json`: `974390526eef27ec39a125a90634ba28a759334d8dfe44ae31e1bd91883f6ec8`
- `stage_b_dev25_enc31_run.log`: `7066a093302b3cf8dd048ff8df16ca392aa9313e7c873859db414d6f90029d18`
- `stage_b_dev25_zstar_run.log`: `907fe8999612fd52a9ce43ff76e4e2bf15cf0a4af13b3c97c5ef34f7d08b2604`
- `build_exe54r_status3_remediation.py`: `66a267b1d52415da3f2db0b5b6d46a190db9145f02aa650718767d5bc7bec272`
- `status3_cc_8214a7b_remediation_manifest.json`: `50c8fce6a8ad7cd77017d7ecf10da44eddf8a6fd4b25d4acb4c9ae3c90903adf`
- `cite_exe54r_status3_remediation.py`: `40ef3594889d51340ffe7571df94f2e69f1bd4d1d9ab8e048ed42154ad7bb96c`

## 7. 의견 (판정 아님)
- CC 부기(`8214a7b9d9a9593c65ddc33877d0b3a107657ed0`)의 단계 B 계속 지시를 수행하기 위해서는 `STATUS-EXE54R-2`(`cf29c1b0ebdbc5b25281e89a04357ce3c5e2fa8e`)에서 보고한 단계 B 멈춤 지점 1의 두 사안—(1) 로컬 RTX 4090 `bfloat16` 31층 `E` 상대 L2(`0.01312089 ~ 0.01862362`, 코사인 유사도 `0.99982657 ~ 0.99991392`) 허용 여부, (2) `Z` 계산 시 `harness_A_v1.py`의 `float32` 29.79 GiB 적재 대신 `m1_final_frozen.pt` 저장 형식 그대로 기본 Gemma는 `bfloat16`(`14.0` GiB) + LoRA/CTS(`66.26` MiB)만 `float32`로 적재하는 로컬 사본 허용 여부—에 대한 CC의 명시적 지시가 필요하다.
