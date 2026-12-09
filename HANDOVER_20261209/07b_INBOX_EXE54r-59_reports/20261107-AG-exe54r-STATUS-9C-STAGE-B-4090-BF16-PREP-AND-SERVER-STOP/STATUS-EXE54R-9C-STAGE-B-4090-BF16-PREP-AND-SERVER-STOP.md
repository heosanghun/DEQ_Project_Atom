# [STATUS-EXE54R-9C] CC 결정 `350577d` 후속 — 서버 단계 B 자동 시작 차단(`STOP`) 및 로컬 RTX 4090용 Z 하네스 `bfloat16` 사본·diff·H1 양방향 가드 runner 준비 보고

## 0. 한 줄 요약
- Principal 승인 및 CC 결정 `350577d45145deb32b3f08801b12b8af2bf71012` (`INBOX/20261025-0210-CC-x8a-rootcause/DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md`, SHA256 `454f099d2188c5f0ef32357811f0a43b1233c13bc7dc26614a036fa879188fd0`)에 따라, (1) 로컬 RTX 4090에서 진행 중인 `Seed 2050 row6_R_P_const` 생성을 중단 없이 유지하고, (2) 서버 단계 B 30분 자동 시작을 차단하기 위해 `cts-server`의 `exe54r_stage_b_out_v8_r3/STOP` 및 `exe54r_stage_b_out_v8_r4/STOP` 파일을 생성(`ssh_rc = 0`, SHA256 `9d38ec2a2c034375de37cbba79b403688af7a25cdae9bdb61e3b4fbed40ffdab`)하고 30분 폴링을 종료하였으며, (3) CPU 전용으로 Z 하네스 사본 `harness_A_v1_exe54r_bf16.py` (SHA256 `0e755399b43fff23b0490be9ff062e51122de9d512f6b5cb3e811bda6bb3abec`, `torch.float32` -> `torch.bfloat16` `1`줄 변경, diff SHA256 `7b8ea0983d6f5a9507f934957df5c31042a28f896c3b31d0fd8df7ad423664ec`), `g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py` (SHA256 `2993075661eb46565716de0c35d8e7292b37ec7d4614993e637b7b239507a42e`), `enc31_latents_exe54r_v3_r2.py` (SHA256 `76bd560a1866a1700399a039e923fd513ae23dbc42e250815294e7d2c1fe8cc0`), 그리고 H1 실행 시 `encF.pt`와 `zstarF.pt`의 SHA256·`1200`개 키 순서·문항별 `z_src == encF` 텐서 일치를 동시에 검증하는 `step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py` (SHA256 `58186bdb52dfae32e97ea6c9b65b690d8e487aaa15dfc53d9686c7792ba93138`) 및 단계 B 잠금 입력 `13`종 전수 일치(`all_13_locked_inputs_matched = 1`)를 확인하였다.

## 1. 수행한 것
1. **서버 단계 B 자동 시작 차단 (`350577d` 3절)**: `shared/cts_ssh.py`로 `cts-server`의 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v8_r3/STOP` (존재 여부 `True`, SHA256 `9d38ec2a2c034375de37cbba79b403688af7a25cdae9bdb61e3b4fbed40ffdab`) 및 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v8_r4/STOP` (존재 여부 `True`, SHA256 `9d38ec2a2c034375de37cbba79b403688af7a25cdae9bdb61e3b4fbed40ffdab`)를 생성하고 로컬 30분 주기 서버 GPU 폴링을 비활성화(`polling_30min_disabled = True`)하였다.
2. **Z 하네스 `bfloat16` 사본 및 diff 생성 (`350577d` 2.2절)**: 원본 `harness_A_v1.py` (SHA256 `5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52`, `16614` 바이트)의 33번째 줄 `torch_dtype=torch.float32`만 `torch_dtype=torch.bfloat16`로 바꾼 `harness_A_v1_exe54r_bf16.py` (SHA256 `0e755399b43fff23b0490be9ff062e51122de9d512f6b5cb3e811bda6bb3abec`, `16615` 바이트)와 `harness_A_v1_to_exe54r_bf16.diff` (SHA256 `7b8ea0983d6f5a9507f934957df5c31042a28f896c3b31d0fd8df7ad423664ec`, 추가 `1`줄 / 삭제 `1`줄)를 생성하였다.
3. **단계 B Z/E 계산 스크립트 사본 및 diff 생성 (`350577d` 2.2~2.4절)**: `g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py` (SHA256 `2993075661eb46565716de0c35d8e7292b37ec7d4614993e637b7b239507a42e`, `12606` 바이트)는 `scratch/` 경로를 참조하지 않고 같은 폴더의 `harness_A_v1_exe54r_bf16.py`을 import하며 `harness_sha256`를 provenance 메타데이터에 기록한다(원본 `g2v13_enc_zstar_run_r3.py` 대비 diff `0f3eb7337afecf013240ddfd385f772f0e29fcb690e52962fa73b8d3f742e33a`, `v3` 대비 diff `41fb6dfe65d14a02d115313e9a989dcdd7e63d985c7dac05ca6225a774d9c125`). DEQ 반복 수(`max_nfe = 1000`), 허용오차(`tol = 0.0`), `sigma_noise = 0.02`, `alpha = 0.25`, `g0 = 0.25`, `seed = 2030`, `inject_mode = zsrc`, 층(`layer = 31`), 스케일(`scale_s = 2.513243087120274`), 조각 크기(`chunk_size = 25`)는 그대로 보존하였다.
4. **H1 실행용 양방향 `encF`/`zstarF` 가드 runner 사본 생성 (`350577d` 2.5절, Codex `d9787fd56d9c807bd270554c689b4c07ea766339`)**: `step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py` (SHA256 `58186bdb52dfae32e97ea6c9b65b690d8e487aaa15dfc53d9686c7792ba93138`)은 `F` 문항에 대해 `Z_matched`/`Z_shuffled`를 실행할 때 `--expected_enc_latents_sha256`와 `--expected_zstar_latents_sha256`를 모두 필수로 요구하며, `encF.pt`와 `zstarF.pt` 양쪽의 SHA256, `F_ids.json` `1200`개 키 일치, 유한·비영 `(64, 2560)` 텐서, 그리고 `1200`문항 전수에서 `torch.equal(zstarF[q]['z_src'], encF[q]['z_src'])` 일치를 모델 적재 전에 강제 검증한다(`v4` 대비 diff `6b33f60f1dd4bdc65874a8e50ea5ae4c785c30e082c2db7dc2823ae8a496ff90`, `v3` 대비 diff `61d5bbbcbb57a33722f255b269883d3052655cd597c9ce9d3f76c998ac88695e`).

## 2. 결과 표 (숫자만)

### 표 1: 단계 B/C 스크립트 원본·사본 및 diff SHA256
| 구분 | 파일명 | 바이트 | 원본 SHA256 | 사본/diff SHA256 | 추가 줄 | 삭제 줄 |
| --- | --- | --- | --- | --- | --- | --- |
| Z 하네스 사본 | `harness_A_v1_exe54r_bf16.py` | `16615` | `5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52` | `0e755399b43fff23b0490be9ff062e51122de9d512f6b5cb3e811bda6bb3abec` | - | - |
| Z 하네스 diff | `harness_A_v1_to_exe54r_bf16.diff` | `556` | `5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52` | `7b8ea0983d6f5a9507f934957df5c31042a28f896c3b31d0fd8df7ad423664ec` | `1` | `1` |
| Z 실행기 사본 | `g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py` | `12606` | `fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb` | `2993075661eb46565716de0c35d8e7292b37ec7d4614993e637b7b239507a42e` | - | - |
| Z 실행기 diff (원본 대비) | `g2v13_r3_to_exe54r_v3_bf16.diff` | `12460` | `fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb` | `0f3eb7337afecf013240ddfd385f772f0e29fcb690e52962fa73b8d3f742e33a` | `149` | `13` |
| Z 실행기 diff (`v3` 대비) | `g2v13_v3_to_exe54r_v3_bf16.diff` | `1738` | `629c6b728abf60dc88c001afb778806f0faec48b4e3410048e38b6c939c088ae` | `41fb6dfe65d14a02d115313e9a989dcdd7e63d985c7dac05ca6225a774d9c125` | `6` | `4` |
| E 실행기 사본 | `enc31_latents_exe54r_v3_r2.py` | `12233` | `a6777b9ad4a816c84952661523034b98b3bf1ad4e9841167b8f0fefa4e4c8392` | `76bd560a1866a1700399a039e923fd513ae23dbc42e250815294e7d2c1fe8cc0` | - | - |
| E 실행기 diff (원본 대비) | `enc31_orig_to_v3_r2.diff` | `14030` | `a6777b9ad4a816c84952661523034b98b3bf1ad4e9841167b8f0fefa4e4c8392` | `f5f3f1f0e30cd7df431a6fd81c71d65c22b1f4569ae7a0daffaaa461448569e8` | `175` | `29` |
| 단계 C runner 사본 | `step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py` | `211006` | `5df7e601b3fa0e53afccf5cc4bcb28110d65dbfdcc581ba11702f3f6bb4ff43b` | `58186bdb52dfae32e97ea6c9b65b690d8e487aaa15dfc53d9686c7792ba93138` | - | - |
| 단계 C diff (`v4` 대비) | `exe54r_v4_to_v4_r1.diff` | `6771` | `d40c931bfcddfd88ecf25abd6bf48d31e5963d6ce1dd575ac85b397f3459da22` | `6b33f60f1dd4bdc65874a8e50ea5ae4c785c30e082c2db7dc2823ae8a496ff90` | `26` | `5` |
| 단계 C diff (`v3` 대비) | `exe54r_v3_to_v4_r1.diff` | `7297` | `c8e70fff3c452362c7aa949ec7d882cb2b9e4d1d3a5cccd635b7db8516de9fb1` | `61d5bbbcbb57a33722f255b269883d3052655cd597c9ce9d3f76c998ac88695e` | `28` | `7` |
| 단계 C diff (`exe53_v2` 대비) | `exe53_v2_to_exe54r_v4_r1.diff` | `33756` | `5df7e601b3fa0e53afccf5cc4bcb28110d65dbfdcc581ba11702f3f6bb4ff43b` | `15cd5fc767e6db7063b459daf65c6c77d0226c1c57a642ba81a97355c6f122c0` | `417` | `23` |

### 표 2: 단계 B 보존 상수 및 잠금 입력 13종 SHA256 대조
| 항목 / 입력 파일 | 바이트 / 설정값 | 기대 SHA256 | 실제 SHA256 | 일치 |
| --- | --- | --- | --- | --- |
| `layer` / `scale_s` / `chunk_size` | `31` / `2.513243087120274` / `25` | - | - | `1` |
| `max_nfe` / `tol` / `sigma_noise` | `1000` / `0.0` / `0.02` | - | - | `1` |
| `alpha` / `g0` / `seed` / `inject_mode` | `0.25` / `0.25` / `2030` / `zsrc` | - | - | `1` |
| `enc_helpers.py` | `1734` | `fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e` | `fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e` | `1` |
| `cts/deq/zstar_inject_v2.py` | `8883` | `7024f1f2d9ff534c3ec43251ac9c8177fa0e384717e8752b330481f6aed91650` | `7024f1f2d9ff534c3ec43251ac9c8177fa0e384717e8752b330481f6aed91650` | `1` |
| `configs/zstar_canonical.yaml` | `428` | `bd8e4e96cf971de37c518dd09bf90dae2a38c22e59da664a5786ff64c7ef2157` | `bd8e4e96cf971de37c518dd09bf90dae2a38c22e59da664a5786ff64c7ef2157` | `1` |
| `checkpoints/m1_final_frozen.pt` | `16037272221` | `f2119bbe5c0ad914ee00c34e9109674d15de07c5e028e288ab05b88dd448d1f9` | `f2119bbe5c0ad914ee00c34e9109674d15de07c5e028e288ab05b88dd448d1f9` | `1` |
| `harness_A_v1.py` | `16614` | `5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52` | `5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52` | `1` |
| `gemma4_e4b_snapshot_config.json` | `5105` | `f27a045f32c39fb9cd930204920de6b0962810cf09929a8810901ffaec780f20` | `f27a045f32c39fb9cd930204920de6b0962810cf09929a8810901ffaec780f20` | `1` |
| `gemma4_e4b_tokenizer.json` | `32170070` | `12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6` | `12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6` | `1` |
| `gemma4_e4b_tokenizer_config.json` | `881` | `6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060` | `6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060` | `1` |
| `math_train_prompts_5000.jsonl` | `4532944` | `f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df` | `f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df` | `1` |
| `dev25_ids.json` | `191` | `7de09940d1e4f33285b85af507dad95065115af54a3b509e72b8644df026a3e1` | `7de09940d1e4f33285b85af507dad95065115af54a3b509e72b8644df026a3e1` | `1` |
| `F_ids.json` | `9424` | `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21` | `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21` | `1` |
| `enc31.pt` (dev25 대조 기준) | `1044472094` | `576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d` | `576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d` | `1` |
| `zstar31.pt` (dev25 대조 기준) | `2089843813` | `12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d` | `12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d` | `1` |

### 표 3: 서버 단계 B 자동 시작 차단(`STOP`) 기록
| 서버 경로 | 존재 여부 | SHA256 | SSH 종료 코드 | 실행 시각 (KST) |
| --- | --- | --- | --- | --- |
| `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v8_r3/STOP` | `True` | `9d38ec2a2c034375de37cbba79b403688af7a25cdae9bdb61e3b4fbed40ffdab` | `0` | `2026-11-07T00:28:39.561637+09:00` |
| `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v8_r4/STOP` | `True` | `9d38ec2a2c034375de37cbba79b403688af7a25cdae9bdb61e3b4fbed40ffdab` | `0` | `2026-11-07T00:28:39.561637+09:00` |

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
- 준비된 사본 및 잠금 입력 `13`종 SHA256 대조에서 불일치 `0`건.

## 4. 하지 못한 것과 이유
- 로컬 RTX 4090에서 현재 `Seed 2050 row6_R_P_const` 1,200문항 생성이 진행 중이므로(`350577d` 2.1절: 중단하지 않고 끝까지 진행), `dev25` E·Z GPU 확인(2.3절) 및 `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성(2.4절), H1 6행(2.5절), 보조 순정 행(2.6절)은 `Seed 2050 row6_R_P_const` 종료 직후 순서대로 실행한다.

## 5. 재현 명령
```powershell
python -B D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP\build_and_verify_stage_b_4090_bf16_prep.py
python -B D:\AI\CTS_file\INBOX\20261107-AG-exe54r-STATUS-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP\cite_exe54r_status9c.py
```

## 6. 산출물 SHA256
- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.

## 7. 의견 (판정 아님)
- `Seed 2050 row6_R_P_const` 종료 즉시 `STATUS-EXE54R-10`을 게시하고, Codex 대기 없이(`350577d` 4절) 로컬 RTX 4090에서 `dev25` E·Z 확인 -> `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성 -> H1 6행(`2047 -> 2049 -> 2050`, `Z matched -> Z shuffled`) -> `row1_pure` 순으로 실행한다.
