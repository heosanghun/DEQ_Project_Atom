# STATUS-EXE55-3-STAGE3-EVAL — EXE-55 단계 3 (`self_v1` `dev600` 3시드 평가, 서버 Linux CPU 정본 채점 및 T1~T4 대비 보고)

## 0. 한 줄 요약
- 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)에서 `EXE-55`(`self_v1`) 단계 3 `dev600`(`600`문항) 평가 16행(`row2..row6` × 3시드 `2047·2049·2050` + `row7_R_none` 시드 `2047`, 총 `9,600`문항) 생성·조건부 NLL 측정을 마치고, 재사용 `row1_pure`(`ccaeb039...`)를 포함한 17행 전체(`10,200`문항)를 서버 Linux CPU 잠금 채점기(`s5_eval_grader_v2.py` SHA256 `90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`, `math-verify 0.9.0`, `sympy 1.14.0`, `antlr4-python3-runtime 4.13.2`, `exit_code=0`)로 일괄 정본 채점함.
- **서버 Linux CPU 정본 채점 (`dev600`, 3시드 문항별 평균, `B=10,000`, `Random(2026)`, 정렬 인덱스 `[250, 9749]`)**: `T1·T3` (`R(Z) matched - 순정`) lenient `+1.17%p` `[-1.44, +3.83]` (strict `+2.50%p` `[-0.06, +5.11]`), `T2` (`R(Z) matched - R(Z) shuffled`) lenient `-0.39%p` `[-2.17, +1.44]` (strict `-0.17%p` `[-1.94, +1.67]`), `T4` (`R(Z) matched - R(E) matched`) lenient `+0.11%p` `[-1.44, +1.72]` (strict `+0.44%p` `[-1.00, +1.94]`), `R(Z) matched - R(P_const)` lenient `-2.72%p` `[-4.72, -0.78]` (strict `-2.44%p` `[-4.39, -0.50]`), `R(P_const) - 순정` lenient `+3.89%p` `[+1.50, +6.28]`; 장치 점검 `row7_R_none` 대 `row1_pure` 토큰 일치 `600/600` (`0.00%p`), 서버 정본 대 로컬 Windows 불일치 `9`건(고유 문항 ID `[1464, 1503]`).

## 1. 수행한 것
1. **사전 서버 GPU 점검 (`2026-11-10T05:54:22+09:00`) 및 장치 선택 (`ffc11de` §3.3)**: `server_gpu_probe_stage3_20261110.log` (`SHA256: 2bfcad65c2c21830b04c3dc9670fb0bcfadd05e86252e559be439d245c3ab342`)에서 서버 GPU 8장 중 적격 유휴 GPU가 `0`장임을 확인한 뒤 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)에서 평가를 수행함.
2. **`dev600` 3시드(`2047, 2049, 2050`) 16행 평가 및 중단 복구·동등성 검증 (`686fba3` §2.1–§2.4, `69569cb`)**: 시드 `2049` `_r2`의 `row2` `395`행 직후 `idx=395`(`id=3442`) NLL 계산 중 `CUDA out of memory` 예외가 발생함에 따라, 문항 간 `torch.cuda.synchronize()`·`torch.cuda.empty_cache()` 및 `>=20`행 겹침 재생성 검증을 추가한 새 하네스 `step3t_rgate_gradckpt_eval_memfix_exe55_v3.py` (`SHA256: 28a93c1ad2ef99c9df17b7d1a64e51116aefb17c2c58d9b19f68c75980fa3c04`, diff `step3t_v2_to_v3.diff` `SHA256: 0466e55c02a4e9b036c6ab0b933aa348a29e03113de91e496daf8bb8945c8edc`)로 재개함. `PYTORCH_CUDA_ALLOC_CONF`는 전 실행에서 미설정(`""`)으로 두어 할당기 경고는 `0`건임. 중단된 부분 파일 10개는 삭제하지 않고 보존(`superseded_interrupted/`)하였으며 모든 겹침 구간에서 `id`·`generated_token_ids`·`generation`·`nll` 차이 `0`건을 확인함.
3. **백본 가중치 경로·해시 서버 정본 대조 (`686fba3` §2.4, `69569cb`) 및 단계 2 체크포인트 로드 해시 대조 (`42dd7b3` §1)**: 로컬 백본 실제 디렉터리(`D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377`)와 서버 정본 스냅샷(`/home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377`, `server_gemma4_e4b_snapshot_sha256.txt`)의 파일 SHA256 일치(`all_server_files_exact_match=True`)를 확인하고, `STATUS-EXE55-2`의 6개 체크포인트(`bridge_R_seed*.pt`, `p_const_seed*.pt`) SHA256이 단계 3 매니페스트 및 NLL 레코드 로드 해시와 전부 일치함을 확인함.
4. **서버 Linux CPU 17행 일괄 정본 채점 및 로컬 Windows 교차 확인 (`EXE-55` §4, `16f4abb` §3.3, `ffc11de` §3.4)**: `dev600_records.jsonl`(`6ed3b447...`)만 읽고 `math_train_prompts_5000.jsonl`은 열지 않는 채점 래퍼 `codex_grade_exe55_dev600_v1.py`(`SHA256: 0441c758bfec8344a765a4d281fff4cf16f7e1b927f93456742dad8883e22b51`, `codex_grade_local.py` 대비 diff `SHA256: d82cbba19a192ec5bf436ce59a381fd63d221357e548d4bac2c133e9492a75c3`)와 외부 종료코드 기록 러너 `run_grade_exe55_dev600_v1.py`(`SHA256: 5356d7eb79b66f97b0353e6175f6a874e548872396a9ca755b7864e1f2ab03f4`)를 작성함. 시작 시점에 패키지 버전·import된 helper 실제 경로(`realpath`)·SHA256·원 `argv`를 `.startup.json`에 기록하고, 타임아웃 라벨을 `'관측된 경보'`와 `'시간 추정'`으로 분리하며, 실행 종료 뒤 `.exit.json`에 `exit_code`를 기록함(서버 정본 출력 `grade_out_17rows_dev600_exe55_server_linux_v1.json` `SHA256: c73ee9501ca2b367ad454e8774d94f2d690ee5d6b487f0db8f2dfed40cbb9689`).

## 2. 결과 표(숫자만)

### 2.1 실행 시작 전 서버 GPU 8장 관측 표 (`2026-11-10T05:54:22+09:00`, `server_gpu_probe_stage3_20261110.log` 파싱)
| GPU 번호 | UUID | 메모리 사용 / 전체 | 사용률 | 점유 프로세스 | 호스트 프로브 및 적격 여부 |
|---:|---|---:|---:|---|---|
| `0` | `GPU-71be98b0-6b81-9257-c622-97dc97d46480` | `30 MiB / 49140 MiB` | `[N/A]` | `[N/A]` | 금지 (`0`번 사용 금지) 및 `utilization=[N/A]` |
| `1` | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `19 MiB / 49140 MiB` | `[N/A]` | `[N/A]` | 불가 (`utilization=[N/A]`, 호스트 `/usr/bin/python3` 프로브 `cuInit(0)=100`) |
| `2` | `GPU-c81311d8-d210-3857-843e-bb38d24771e1` | `19 MiB / 49140 MiB` | `[N/A]` | `[N/A]` | 금지 (`2`번 사용 금지) 및 `utilization=[N/A]` |
| `3` | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `19 MiB / 49140 MiB` | `[N/A]` | `[N/A]` | 불가 (`utilization=[N/A]`, 호스트 `/usr/bin/python3` 프로브 `cuInit(0)=100`) |
| `4` | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | `32538 MiB / 49140 MiB` | `100 %` | `PID 2294896 (/home/shoon/HRM_repro/.venv/bin/python3, 32512 MiB)` | 금지 (`4`번 영구 봉인 및 `PID 2294896 (/home/shoon/HRM_repro/.venv/bin/python3, 32512 MiB)` 점유) |
| `5` | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `32554 MiB / 49140 MiB` | `100 %` | `PID 2294897 (/home/shoon/HRM_repro/.venv/bin/python3, 32528 MiB)` | 금지 (`PID 2294897 (/home/shoon/HRM_repro/.venv/bin/python3, 32528 MiB)` 점유) |
| `6` | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `32554 MiB / 49140 MiB` | `100 %` | `PID 2294898 (/home/shoon/HRM_repro/.venv/bin/python3, 32528 MiB)` | 금지 (`PID 2294898 (/home/shoon/HRM_repro/.venv/bin/python3, 32528 MiB)` 점유) |
| `7` | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `32538 MiB / 49140 MiB` | `100 %` | `PID 2294899 (/home/shoon/HRM_repro/.venv/bin/python3, 32512 MiB)` | 금지 (`PID 2294899 (/home/shoon/HRM_repro/.venv/bin/python3, 32512 MiB)` 점유) |

### 2.2 백본 가중치 디렉터리 및 서버 정본 스냅샷 SHA256 대조 (`686fba3` §2.4, `69569cb`)
- 로그 기록 경로(가상 매핑): `/home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377` -> 회사 PC 실제 물리 경로: `D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377`
- 서버 정본 물리 경로: `/home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377`

| 파일명 | 로컬 바이트 크기 | 서버 정본 SHA256 | 로컬 미러 SHA256 | 일치 (`True`/`False`) |
|---|---:|---|---|---|
| `config.json` | `5105` | `f27a045f32c39fb9cd930204920de6b0962810cf09929a8810901ffaec780f20` | `f27a045f32c39fb9cd930204920de6b0962810cf09929a8810901ffaec780f20` | `True` |
| `generation_config.json` | `181` | `de16fa1d777387d5fe6df54a9565d9c0f1213f7b31f2a2cf44805e27686d9c7c` | `de16fa1d777387d5fe6df54a9565d9c0f1213f7b31f2a2cf44805e27686d9c7c` | `True` |
| `model.safetensors` | `15992595884` | `43fb96cec3045b72852c787540300dc5b258634b7a025f7c80355ac0788b9651` | `43fb96cec3045b72852c787540300dc5b258634b7a025f7c80355ac0788b9651` | `True` |
| `tokenizer.json` | `32170070` | `12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6` | `12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6` | `True` |
| `tokenizer_config.json` | `881` | `6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060` | `6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060` | `True` |
| `.gitattributes` (로컬 추가 파일) | `1570` | `-` (서버 스냅샷 폴더에 미포함) | `34448b82c17d60fec9b65b1f093c115ddbaadc04beb1b0140b6bfed2e012a930` | `-` |
| `README.md` (로컬 추가 파일) | `26676` | `-` (서버 스냅샷 폴더에 미포함) | `603c7ea1d8647bc5c1ad7fc831a20d01395cc618512aa4ca10b32db309480801` | `-` |
| `gitattributes` (로컬 추가 파일) | `1570` | `-` (서버 스냅샷 폴더에 미포함) | `34448b82c17d60fec9b65b1f093c115ddbaadc04beb1b0140b6bfed2e012a930` | `-` |
| `processor_config.json` (로컬 추가 파일) | `1689` | `-` (서버 스냅샷 폴더에 미포함) | `32bdf45d2ad4cc29a0822ddd157a182de76644f0419a6228d151495256e9813c` | `-` |

### 2.3 단계 2 체크포인트 SHA256 로드 시점 대조 및 `q0` 순정 로짓 점검 (`42dd7b3` §1)
| 시드 | `STATUS-2` `bridge_R` SHA256 | 단계 3 로드 `r_ckpt_sha256` | `R` 일치 | `STATUS-2` `p_const` SHA256 | 단계 3 로드 `p_ckpt_sha256` | `P_const` 일치 | `q0` 순정 로짓 정확 일치 |
|---:|---|---|---|---|---|---|---|
| `2047` | `ac8f2dac619ac1c428d7b2672d7f09c4114d0589e9095be9eec66c8765179575` | `ac8f2dac619ac1c428d7b2672d7f09c4114d0589e9095be9eec66c8765179575` | `True` | `7265ddac8e4f2ae6e9080902eb1b762b4c38f50d2e45127c232cf40cf93e4958` | `7265ddac8e4f2ae6e9080902eb1b762b4c38f50d2e45127c232cf40cf93e4958` | `True` | `True` |
| `2049` | `cc472e83f9f216329b9266346822a7a94666c94912c721e42111339107e6215d` | `cc472e83f9f216329b9266346822a7a94666c94912c721e42111339107e6215d` | `True` | `e95054788f4fe1741a98fad7821e8f97102e5fa57f3b4c67d1d4bd70da1c7d57` | `e95054788f4fe1741a98fad7821e8f97102e5fa57f3b4c67d1d4bd70da1c7d57` | `True` | `True` |
| `2050` | `8113a24bed2b1100a370b2067bd3267fc148db27b740ae4648c0757319fd8012` | `8113a24bed2b1100a370b2067bd3267fc148db27b740ae4648c0757319fd8012` | `True` | `50338a63fc2e575789ec0c26097c00a9a26f989aa63bbde1b76ee1168d2e2c4b` | `50338a63fc2e575789ec0c26097c00a9a26f989aa63bbde1b76ee1168d2e2c4b` | `True` | `True` |

### 2.4 정본 채점(서버 Linux CPU) 및 로컬 교차 채점(Windows) 래퍼 환경·모듈 해시 (`16f4abb` §3.3, `ffc11de` §3.4)
| 항목 | 서버 Linux CPU 정본 (`.startup.json` / `.exit.json`) | 로컬 Windows 교차 확인 (`.startup.json` / `.exit.json`) |
|---|---|---|
| OS / 플랫폼 | `Linux-6.8.0-51-generic-x86_64-with-glibc2.35` | `Windows-11-10.0.26200-SP0` |
| Python 실행 파일 (`realpath`) | `/home/shoon/.local/share/uv/python/cpython-3.12.13-linux-x86_64-gnu/bin/python3.12` (`3.12.13`) | `C:\Python313\python.exe` (`3.13.3`) |
| `math-verify` 버전 (`importlib.metadata`) | `0.9.0` | `0.9.0` |
| `sympy` 버전 | `1.14.0` | `1.14.0` |
| `antlr4-python3-runtime` 버전 | `4.13.2` | `4.9.3` |
| `latex2sympy2-extended` 버전 | `1.11.0` | `1.11.0` |
| `s5_eval_grader_v2` (`realpath` / `sha256`) | `/home/shoon/cts_e1_s5/scripts/s5_eval_grader_v2.py` / `90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13` | `D:\AI\cts_step3_local\source_root\scripts\s5_eval_grader_v2.py` / `90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13` |
| `s7_eval_score_p6_v36` (`realpath` / `sha256`) | `/home/shoon/cts_e1_s5/scripts/s7_eval_score_p6_v36.py` / `547e1d91aa998908a0c436198f9890be961f18d643efec2c43dd700d415587cd` | `D:\AI\cts_step3_local\source_root\scripts\s7_eval_score_p6_v36.py` / `547e1d91aa998908a0c436198f9890be961f18d643efec2c43dd700d415587cd` |
| `math_verify` (`realpath` / `sha256`) | `/home/shoon/venv_eval/lib/python3.12/site-packages/math_verify/__init__.py` / `b98dfd79aa33cbb6ee36476a717aca4546b56704af6343b9eb790dca9960c706` | `C:\Users\Sims\AppData\Roaming\Python\Python313\site-packages\math_verify\__init__.py` / `b98dfd79aa33cbb6ee36476a717aca4546b56704af6343b9eb790dca9960c706` |
| `math_verify.grader` (`realpath` / `sha256`) | `/home/shoon/venv_eval/lib/python3.12/site-packages/math_verify/grader.py` / `8a789b7a1706333039cb9e3154c651d1dab4fc5d62c16aae0792f546a42a888a` | `C:\Users\Sims\AppData\Roaming\Python\Python313\site-packages\math_verify\grader.py` / `8a789b7a1706333039cb9e3154c651d1dab4fc5d62c16aae0792f546a42a888a` |
| `math_verify.parser` (`realpath` / `sha256`) | `/home/shoon/venv_eval/lib/python3.12/site-packages/math_verify/parser.py` / `ea527a5a2403d97109a616bc92b7cc153320d6cecf4f823c070c727f5b77b5d0` | `C:\Users\Sims\AppData\Roaming\Python\Python313\site-packages\math_verify\parser.py` / `ea527a5a2403d97109a616bc92b7cc153320d6cecf4f823c070c727f5b77b5d0` |
| `sympy` (`realpath` / `sha256`) | `/home/shoon/venv_eval/lib/python3.12/site-packages/sympy/__init__.py` / `4e9476348ba105feab28d82f5bcf6cdba2e3e84de6e059bbfe7a13728c0a4ab0` | `C:\Users\Sims\AppData\Roaming\Python\Python313\site-packages\sympy\__init__.py` / `4e9476348ba105feab28d82f5bcf6cdba2e3e84de6e059bbfe7a13728c0a4ab0` |
| `antlr4` (`realpath` / `sha256`) | `/home/shoon/venv_eval/lib/python3.12/site-packages/antlr4/__init__.py` / `83c506a5f96794c59c0322ed8a17a3ceb8003f5528ddbf468707c8f109d98edc` | `C:\Users\Sims\AppData\Roaming\Python\Python313\site-packages\antlr4\__init__.py` / `83c506a5f96794c59c0322ed8a17a3ceb8003f5528ddbf468707c8f109d98edc` |
| 래퍼 원 `argv` | `["/home/shoon/cts_e1_s5/results_s7/exe55_canonical_grade_dev600_r1/codex_grade_exe55_dev600_v1.py", "grade_spec_17rows_dev600_exe55_server_linux_v1.json", "/home/shoon/cts_e1_s5/results_s7/exe55_canonical_grade_dev600_r1/grade_out_17rows_dev600_exe55_server_linux_v1.json"]` | `["D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\codex_grade_exe55_dev600_v1.py", "D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\grade_spec_17rows_dev600_exe55_local_win_v1.json", "D:\\AI\\CTS_file\\INBOX\\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\\grade_out_17rows_dev600_exe55_local_win_v1.json"]` |
| 외부 러너 종료코드 (`exit_code`) / 소요(`s`) | `0` / `56.873` | `0` / `82.759` |

### 2.5 `dev600` 17행 최종 파일·서버 정본 채점·로컬 교차 확인·타임아웃·보조 지표·조건부 NLL 표 (`EXE-55` §4, `686fba3` §2.4)
| 행 라벨 | 장치 | 최종 생성 파일명 (`SHA256` 앞 12자) | `n` | 서버 정본 `strict` (수 / `%`) | 서버 정본 `lenient` (수 / `%`) | 서버 정본 `boxed` (수 / `%`) | 로컬 `strict/lenient/boxed` | 정본·로컬 불일치 수 (`ID`) | 타임아웃 `관측된 경보` / `시간 추정` (서버; 로컬) | 토큰 길이 `평균` / `중앙값` | `512` 도달 수 (`%`) | `EOS` 종료 수 (`비율`) | 조건부 NLL `sol+eos` / `ao2` |
|---|---|---|---:|---|---|---|---:|---|---|---|---|---|---|
| `row1_pure_seed2047` | 재사용 (EXE-52 `ccaeb039...`) | `gen_row1_pure_seed2047_full.jsonl` (`ccaeb0399652...`) | `600` | `74` (`12.33%`) | `94` (`15.67%`) | `227` (`37.83%`) | `74/92/227` | `2` (`[1464, 1503]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `418.07` / `512.0` | `361` (`60.17%`) | `240` (`0.4000`) | `-` / `1.9198` |
| `row2_R_E_matched_seed2047` | RTX 4090 (`v2`) | `gen_row2_R_E_matched_seed2047_full_stage3_self_v1.jsonl` (`f16f07e04b3b...`) | `600` | `78` (`13.00%`) | `86` (`14.33%`) | `321` (`53.50%`) | `78/86/321` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `407.40` / `512.0` | `323` (`53.83%`) | `279` (`0.4650`) | `1.0323` / `2.0581` |
| `row3_R_E_shuffled_seed2047` | RTX 4090 (`v2`) | `gen_row3_R_E_shuffled_seed2047_full_stage3_self_v1.jsonl` (`555005ee6f17...`) | `600` | `84` (`14.00%`) | `93` (`15.50%`) | `344` (`57.33%`) | `84/92/344` | `1` (`[1503]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `400.79` / `511.0` | `300` (`50.00%`) | `300` (`0.5000`) | `1.0291` / `2.0351` |
| `row4_R_Z_matched_seed2047` | RTX 4090 (`v2`) | `gen_row4_R_Z_matched_seed2047_full_stage3_self_v1.jsonl` (`17d06fda7448...`) | `600` | `91` (`15.17%`) | `103` (`17.17%`) | `320` (`53.33%`) | `91/102/320` | `1` (`[1503]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `397.30` / `488.5` | `287` (`47.83%`) | `313` (`0.5217`) | `1.0325` / `2.1111` |
| `row5_R_Z_shuffled_seed2047` | RTX 4090 (`v2`) | `gen_row5_R_Z_shuffled_seed2047_full_stage3_self_v1.jsonl` (`6fbbb6bc7b68...`) | `600` | `82` (`13.67%`) | `92` (`15.33%`) | `334` (`55.67%`) | `82/92/334` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `390.88` / `455.0` | `281` (`46.83%`) | `319` (`0.5317`) | `1.0285` / `2.0722` |
| `row6_R_P_const_seed2047` | RTX 4090 (`v2`) | `gen_row6_R_P_const_seed2047_full_stage3_self_v1_part2.jsonl` (`11b192a13fa4...`) | `600` | `95` (`15.83%`) | `112` (`18.67%`) | `288` (`48.00%`) | `95/111/288` | `1` (`[1503]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `402.20` / `512.0` | `309` (`51.50%`) | `291` (`0.4850`) | `0.8624` / `1.8012` |
| `row7_R_none_seed2047` | RTX 4090 (`v2`) | `gen_row7_R_none_seed2047_full_stage3_self_v1_part2.jsonl` (`41ea73b4a93e...`) | `600` | `74` (`12.33%`) | `94` (`15.67%`) | `227` (`37.83%`) | `74/92/227` | `2` (`[1464, 1503]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `418.07` / `512.0` | `361` (`60.17%`) | `240` (`0.4000`) | `0.8363` / `1.9198` |
| `row2_R_E_matched_seed2049` | RTX 4090 (`v2`+`v3`) | `gen_row2_R_E_matched_seed2049_full_stage3_self_v1_r3.jsonl` (`c7764ca68fc0...`) | `600` | `91` (`15.17%`) | `104` (`17.33%`) | `294` (`49.00%`) | `91/104/294` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `404.40` / `512.0` | `311` (`51.83%`) | `289` (`0.4817`) | `0.9801` / `2.0214` |
| `row3_R_E_shuffled_seed2049` | RTX 4090 (`v3`) | `gen_row3_R_E_shuffled_seed2049_full_stage3_self_v1_r3.jsonl` (`b94ba382287c...`) | `600` | `89` (`14.83%`) | `105` (`17.50%`) | `315` (`52.50%`) | `89/105/315` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `396.99` / `486.0` | `292` (`48.67%`) | `308` (`0.5133`) | `0.9735` / `1.9826` |
| `row4_R_Z_matched_seed2049` | RTX 4090 (`v3`) | `gen_row4_R_Z_matched_seed2049_full_stage3_self_v1_r3.jsonl` (`2a4de304d650...`) | `600` | `97` (`16.17%`) | `104` (`17.33%`) | `317` (`52.83%`) | `97/104/317` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `403.76` / `494.0` | `288` (`48.00%`) | `312` (`0.5200`) | `0.9909` / `2.0505` |
| `row5_R_Z_shuffled_seed2049` | RTX 4090 (`v3`) | `gen_row5_R_Z_shuffled_seed2049_full_stage3_self_v1_r3.jsonl` (`018051853173...`) | `600` | `94` (`15.67%`) | `106` (`17.67%`) | `320` (`53.33%`) | `94/106/320` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `401.76` / `484.0` | `294` (`49.00%`) | `306` (`0.5100`) | `0.9860` / `2.0029` |
| `row6_R_P_const_seed2049` | RTX 4090 (`v3`) | `gen_row6_R_P_const_seed2049_full_stage3_self_v1_r3.jsonl` (`ee53e6c69faa...`) | `600` | `113` (`18.83%`) | `126` (`21.00%`) | `299` (`49.83%`) | `113/126/299` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `404.20` / `508.0` | `298` (`49.67%`) | `302` (`0.5033`) | `0.8476` / `1.7528` |
| `row2_R_E_matched_seed2050` | RTX 4090 (`v2`+`v3`) | `gen_row2_R_E_matched_seed2050_full_stage3_self_v1_r2.jsonl` (`030e30a319d6...`) | `600` | `90` (`15.00%`) | `111` (`18.50%`) | `288` (`48.00%`) | `90/110/288` | `1` (`[1503]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `405.79` / `512.0` | `306` (`51.00%`) | `295` (`0.4917`) | `0.9418` / `2.5095` |
| `row3_R_E_shuffled_seed2050` | RTX 4090 (`v2`+`v3`) | `gen_row3_R_E_shuffled_seed2050_full_stage3_self_v1_r2.jsonl` (`82ce99356895...`) | `600` | `86` (`14.33%`) | `101` (`16.83%`) | `300` (`50.00%`) | `86/101/300` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `406.90` / `512.0` | `313` (`52.17%`) | `287` (`0.4783`) | `0.9346` / `2.4601` |
| `row4_R_Z_matched_seed2050` | RTX 4090 (`v3`) | `gen_row4_R_Z_matched_seed2050_full_stage3_self_v1_r2.jsonl` (`011549d01b1e...`) | `600` | `79` (`13.17%`) | `96` (`16.00%`) | `277` (`46.17%`) | `79/96/277` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `412.65` / `512.0` | `325` (`54.17%`) | `275` (`0.4583`) | `0.9382` / `2.4468` |
| `row5_R_Z_shuffled_seed2050` | RTX 4090 (`v3`) | `gen_row5_R_Z_shuffled_seed2050_full_stage3_self_v1_r2.jsonl` (`dfbc7728b2e5...`) | `600` | `94` (`15.67%`) | `112` (`18.67%`) | `283` (`47.17%`) | `94/112/283` | `0` (`[]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `406.70` / `512.0` | `317` (`52.83%`) | `283` (`0.4717`) | `0.9336` / `2.4072` |
| `row6_R_P_const_seed2050` | RTX 4090 (`v3`) | `gen_row6_R_P_const_seed2050_full_stage3_self_v1_r2.jsonl` (`f86cb8a40d1a...`) | `600` | `103` (`17.17%`) | `114` (`19.00%`) | `284` (`47.33%`) | `103/113/284` | `1` (`[1503]`) | 서버 `0`(`[]`)/`0`(`[]`); 로컬 `0`(`[]`)/`0`(`[]`) | `420.00` / `512.0` | `344` (`57.33%`) | `257` (`0.4283`) | `0.8550` / `2.0517` |

### 2.6 조건별 3시드(`2047·2049·2050`) 문항별 평균 요약 (`dev600`, `n=600`)
| 조건 | 서버 정본 `strict` (`%`) | 서버 정본 `lenient` (`%`) | 서버 정본 `boxed` (`%`) | 로컬 `strict` / `lenient` / `boxed` (`%`) | 3시드 평균 토큰 길이 (`평균` / `중앙값 평균`) | 3시드 평균 `512` 도달 수 (`%`) | 3시드 평균 `EOS` 종료 (`%`) | 3시드 평균 NLL (`sol+eos` / `ao2`) |
|---|---:|---:|---:|---|---|---|---|---|
| `row1_pure` (순정 기준, 시드 `2047`) | `12.33%` | `15.67%` | `37.83%` | `12.33% / 15.33% / 37.83%` | `418.07` / `512.0` | `361` (`60.17%`) | `40.00%` | `-` / `1.9198` |
| `row2_R_E_matched` (3시드 평균) | `14.39%` | `16.72%` | `50.17%` | `14.39% / 16.67% / 50.17%` | `405.86` / `512.00` | `313.33` (`52.22%`) | `47.95%` | `0.9847` / `2.1963` |
| `row3_R_E_shuffled` (3시드 평균) | `14.39%` | `16.61%` | `53.28%` | `14.39% / 16.56% / 53.28%` | `401.56` / `503.00` | `301.67` (`50.28%`) | `49.72%` | `0.9791` / `2.1593` |
| `row4_R_Z_matched` (3시드 평균) | `14.83%` | `16.83%` | `50.78%` | `14.83% / 16.78% / 50.78%` | `404.57` / `498.17` | `300.00` (`50.00%`) | `50.00%` | `0.9872` / `2.2028` |
| `row5_R_Z_shuffled` (3시드 평균) | `15.00%` | `17.22%` | `52.06%` | `15.00% / 17.22% / 52.06%` | `399.78` / `483.67` | `297.33` (`49.55%`) | `50.45%` | `0.9827` / `2.1608` |
| `row6_R_P_const` (3시드 평균) | `17.28%` | `19.56%` | `48.39%` | `17.28% / 19.44% / 48.39%` | `408.80` / `510.67` | `317.00` (`52.83%`) | `47.22%` | `0.8550` / `1.8686` |

### 2.7 사전 등록 관문 `T1~T4` 및 필수·참고 대비 표 — 서버 Linux CPU 정본 (`B=10,000`, `Random(2026)`, `[250, 9749]`, `EXE-55` §5)
| 관문 / 대비 | 문항 수 (`n`) | 사전 등록 기준선 (수치 대조용) | 주 지표 `lenient` 차이 (`%p` `[95% CI]`) | 보조 `strict` 차이 (`%p` `[95% CI]`) | 보조 `boxed` 차이 (`%p` `[95% CI]`) |
|---|---:|---|---|---|---|
| **T1 (해악 제거, 3시드 평균)** (`row4_R_Z_matched_mean3 - row1_pure_seed2047`) | `600` | 점추정 >= -2.0%p (게이트 2 대응) | `+1.17%p` `[-1.44, +3.83]` | `+2.50%p` `[-0.06, +5.11]` | `+12.94%p` `[+8.78, +17.00]` |
| **T2 (내용 사용, 3시드 평균)** (`row4_R_Z_matched_mean3 - row5_R_Z_shuffled_mean3`) | `600` | CI 하한 > 0 (게이트 1 보조 대응) | `-0.39%p` `[-2.17, +1.44]` | `-0.17%p` `[-1.94, +1.67]` | `-1.28%p` `[-4.11, +1.61]` |
| **T3 (순정 대비 개선, 3시드 평균)** (`row4_R_Z_matched_mean3 - row1_pure_seed2047`) | `600` | CI 하한 > 0 (게이트 3 대응) | `+1.17%p` `[-1.44, +3.83]` | `+2.50%p` `[-0.06, +5.11]` | `+12.94%p` `[+8.78, +17.00]` |
| **T4 (DEQ 귀속, 3시드 평균)** (`row4_R_Z_matched_mean3 - row2_R_E_matched_mean3`) | `600` | 점추정과 CI 보고; 봉인 진행 조건 점추정 > 0 (게이트 4 대응) | `+0.11%p` `[-1.44, +1.72]` | `+0.44%p` `[-1.00, +1.94]` | `+0.61%p` `[-1.72, +2.94]` |
| **보조 필수: R(Z) matched - R(P_const) (3시드 평균)** (`row4_R_Z_matched_mean3 - row6_R_P_const_mean3`) | `600` | EXE-55 §5 보고 항목 | `-2.72%p` `[-4.72, -0.78]` | `-2.44%p` `[-4.39, -0.50]` | `+2.39%p` `[-0.50, +5.22]` |
| **참고: R(E) matched - R(E) shuffled (3시드 평균)** (`row2_R_E_matched_mean3 - row3_R_E_shuffled_mean3`) | `600` | E 내용 대비 | `+0.11%p` `[-1.67, +1.89]` | `+0.00%p` `[-1.72, +1.67]` | `-3.11%p` `[-5.89, -0.39]` |
| **참고: R(E) matched - 순정 (3시드 평균)** (`row2_R_E_matched_mean3 - row1_pure_seed2047`) | `600` | E 순정 대비 | `+1.06%p` `[-1.44, +3.56]` | `+2.06%p` `[-0.22, +4.39]` | `+12.33%p` `[+8.44, +16.17]` |
| **참고: R(P_const) - 순정 (3시드 평균)** (`row6_R_P_const_mean3 - row1_pure_seed2047`) | `600` | 상수 프롬프트 순정 대비 | `+3.89%p` `[+1.50, +6.28]` | `+4.94%p` `[+2.56, +7.28]` | `+10.56%p` `[+6.67, +14.44]` |
| **장치 점검: R(None) - 순정 (Seed 2047)** (`row7_R_none_seed2047 - row1_pure_seed2047`) | `600` | 600/600 토큰 일치 점검 | `+0.00%p` `[+0.00, +0.00]` | `+0.00%p` `[+0.00, +0.00]` | `+0.00%p` `[+0.00, +0.00]` |

### 2.8 시드별(`2047·2049·2050`) 세부 대비 및 로컬 교차·민감도 표 (`B=10,000`, `Random(2026)`, `[250, 9749]`)
| 구분 | 문항 수 (`n`) | `b_10/c_01` (`lenient`) | `lenient` 차이 (`%p` `[95% CI]`) | `strict` 차이 (`%p` `[95% CI]`) | `boxed` 차이 (`%p` `[95% CI]`) |
|---|---:|---|---|---|---|
| Seed 2047: T1·T3 R(Z) matched - 순정 | `600` | `51/42` | `+1.50%p` `[-1.67, +4.83]` | `+2.83%p` `[-0.17, +6.00]` | `+15.50%p` `[+10.67, +20.33]` |
| Seed 2047: T2 R(Z) matched - R(Z) shuffled | `600` | `43/32` | `+1.83%p` `[-1.00, +4.67]` | `+1.50%p` `[-1.33, +4.33]` | `-2.33%p` `[-7.00, +2.50]` |
| Seed 2047: T4 R(Z) matched - R(E) matched | `600` | `44/27` | `+2.83%p` `[+0.00, +5.67]` | `+2.17%p` `[-0.50, +4.83]` | `-0.17%p` `[-4.33, +3.83]` |
| Seed 2047: R(Z) matched - R(P_const) | `600` | `42/51` | `-1.50%p` `[-4.67, +1.67]` | `-0.67%p` `[-3.83, +2.50]` | `+5.33%p` `[+0.67, +10.00]` |
| Seed 2047: R(E) matched - R(E) shuffled | `600` | `38/45` | `-1.17%p` `[-4.17, +1.83]` | `-1.00%p` `[-4.00, +2.00]` | `-3.83%p` `[-8.50, +0.83]` |
| Seed 2047: R(P_const) - 순정 | `600` | `48/30` | `+3.00%p` `[+0.17, +5.83]` | `+3.50%p` `[+0.67, +6.33]` | `+10.17%p` `[+5.50, +14.83]` |
| Seed 2049: T1·T3 R(Z) matched - 순정 | `600` | `54/44` | `+1.67%p` `[-1.50, +4.83]` | `+3.83%p` `[+0.67, +7.00]` | `+15.00%p` `[+10.00, +19.67]` |
| Seed 2049: T2 R(Z) matched - R(Z) shuffled | `600` | `41/43` | `-0.33%p` `[-3.33, +2.67]` | `+0.50%p` `[-2.50, +3.50]` | `-0.50%p` `[-5.00, +4.00]` |
| Seed 2049: T4 R(Z) matched - R(E) matched | `600` | `39/39` | `+0.00%p` `[-2.83, +2.83]` | `+1.00%p` `[-1.67, +3.67]` | `+3.83%p` `[-0.17, +7.83]` |
| Seed 2049: R(Z) matched - R(P_const) | `600` | `35/57` | `-3.67%p` `[-6.83, -0.67]` | `-2.67%p` `[-5.67, +0.17]` | `+3.00%p` `[-1.67, +7.50]` |
| Seed 2049: R(E) matched - R(E) shuffled | `600` | `48/49` | `-0.17%p` `[-3.33, +3.00]` | `+0.33%p` `[-2.83, +3.50]` | `-3.50%p` `[-8.00, +0.83]` |
| Seed 2049: R(P_const) - 순정 | `600` | `54/22` | `+5.33%p` `[+2.50, +8.17]` | `+6.50%p` `[+3.67, +9.33]` | `+12.00%p` `[+7.33, +16.67]` |
| Seed 2050: T1·T3 R(Z) matched - 순정 | `600` | `42/40` | `+0.33%p` `[-2.67, +3.33]` | `+0.83%p` `[-2.17, +3.83]` | `+8.33%p` `[+3.33, +13.17]` |
| Seed 2050: T2 R(Z) matched - R(Z) shuffled | `600` | `32/48` | `-2.67%p` `[-5.50, +0.17]` | `-2.50%p` `[-5.50, +0.33]` | `-1.00%p` `[-5.50, +3.50]` |
| Seed 2050: T4 R(Z) matched - R(E) matched | `600` | `30/45` | `-2.50%p` `[-5.33, +0.33]` | `-1.83%p` `[-4.50, +0.83]` | `-1.83%p` `[-5.83, +2.17]` |
| Seed 2050: R(Z) matched - R(P_const) | `600` | `29/47` | `-3.00%p` `[-5.83, -0.17]` | `-4.00%p` `[-6.83, -1.17]` | `-1.17%p` `[-5.67, +3.17]` |
| Seed 2050: R(E) matched - R(E) shuffled | `600` | `53/43` | `+1.67%p` `[-1.50, +4.83]` | `+0.67%p` `[-2.33, +3.67]` | `-2.00%p` `[-6.67, +2.67]` |
| Seed 2050: R(P_const) - 순정 | `600` | `53/33` | `+3.33%p` `[+0.33, +6.33]` | `+4.83%p` `[+2.00, +7.67]` | `+9.50%p` `[+5.00, +14.00]` |
| 교차 확인 (로컬 Windows): T1·T3 R(Z) matched - 순정 (3시드 평균) | `600` | `-` | `+1.44%p` `[-1.11, +4.06]` | `+2.50%p` `[-0.06, +5.11]` | `+12.94%p` `[+8.78, +17.00]` |
| 교차 확인 (로컬 Windows): T2 R(Z) matched - R(Z) shuffled (3시드 평균) | `600` | `-` | `-0.44%p` `[-2.22, +1.39]` | `-0.17%p` `[-1.94, +1.67]` | `-1.28%p` `[-4.11, +1.61]` |
| 교차 확인 (로컬 Windows): T4 R(Z) matched - R(E) matched (3시드 평균) | `600` | `-` | `+0.11%p` `[-1.44, +1.72]` | `+0.44%p` `[-1.00, +1.94]` | `+0.61%p` `[-1.72, +2.94]` |
| 교차 확인 (로컬 Windows): R(Z) matched - R(P_const) (3시드 평균) | `600` | `-` | `-2.67%p` `[-4.67, -0.72]` | `-2.44%p` `[-4.39, -0.50]` | `+2.39%p` `[-0.50, +5.22]` |
| 민감도 (서버·로컬 불일치 2문항 제외): T2 R(Z) matched - R(Z) shuffled | `598` | `-` | `-0.50%p` `[-2.34, +1.28]` | `-0.22%p` `[-2.06, +1.62]` | `-1.23%p` `[-4.07, +1.62]` |
| 민감도 (서버·로컬 불일치 2문항 제외): T1·T3 R(Z) matched - 순정 | `598` | `-` | `+1.34%p` `[-1.28, +3.90]` | `+2.40%p` `[-0.22, +4.96]` | `+12.82%p` `[+8.58, +17.00]` |

### 2.9 단계 3 중단 4건 원문·재시작 시각·겹침 결정성 검증 원장 (`686fba3` §2.4, `69569cb`)
| 순번 | 시드 / 중단 `run_id` | 시작 시각 (UTC) / 중단 관측 시각 | 로그 파일 및 관측 원문 | 재시작 시각 (UTC) / 재개 `run_id` / 하네스 (`PYTORCH_CUDA_ALLOC_CONF`) | 재개 방식 및 겹침 결정성 검증 결과 (`id`, `generated_token_ids`, `generation`, `nll`) |
|---:|---|---|---|---|---|
| `1` | `2047` / `stage3_self_v1` | `2026-11-09T20:58:55.464145+00:00` / `2026-11-10 23:06 KST (중단 시각 기준)` | `eval_seed2047_self_v1.log`: row2..row5 각 600행 생성 후 row6_R_P_const gen 499행 / nll 500행에서 Python traceback 없이 기록 중단 (동 시각 Windows System 로그 nvlddmkm Event ID 153 1건 관측; 인과 단정하지 않음) | `2026-11-10T15:27:30.437891+00:00` / `stage3_self_v1_part2` / `step3t_rgate_gradckpt_eval_memfix_exe55_v2.py` (`""`) | row6,row7 행 처음(idx=0)부터 전체 재생성 -> 앞 499행 전체 재생성 대조: id=499, tok=499, gen=499, nll=499, diff_count=0 |
| `2` | `2049` / `stage3_self_v1` | `2026-11-10T22:43:35.126203+00:00` / `2026-11-11 09:25 KST (09:56 KST AGY 재시작 공지)` | `eval_seed2049_self_v1.log`: row2_R_E_matched gen 306행 / nll 307행에서 Python traceback 없이 기록 중단 (인과 단정하지 않음) | `2026-11-11T00:57:37.358836+00:00` / `stage3_self_v1_r2` / `step3t_rgate_gradckpt_eval_memfix_exe55_v2.py` (`""`) | row2 행 처음(idx=0)부터 전체 재생성 -> 앞 306행 전체 재생성 대조 (_v1 대 _r2): id=306, tok=306, gen=306, nll=306, diff_count=0 |
| `3` | `2049` / `stage3_self_v1_r2` | `2026-11-11T00:57:37.358836+00:00` / `2026-11-11 12:26 KST` | `eval_seed2049_self_v1_r2.log`: row2_R_E_matched 395행 완료 후 idx=395(id=3442) solution_v1.py:567 NLL 계산 중 예외: torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 1.18 GiB. GPU 0 has a total capacity of 23.99 GiB of which 5.41 GiB is free. Of the allocated memory 16.39 GiB is allocated by PyTorch, and 35.56 MiB is reserved by PyTorch but unallocated. If reserved but unallocated memory is large try setting PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True to avoid fragmentation.  See documentation for Memory Management  (https://pytorch.org/docs/stable/notes/cuda.html#environment-variables) | `2026-11-11T03:41:44.108638+00:00` / `stage3_self_v1_r3` / `step3t_rgate_gradckpt_eval_memfix_exe55_v3.py` (`""`) | v3 이어 풀기 (앞 375행 복사 + idx=[375,394] 20행 재생성 대조) -> 겹침 20행 (idx=375..394, id=3282..3439) 재생성 대조: id=20, tok=20, gen=20, nll=20, diff_count=0 (전체 395행 diff_count=0) |
| `4` | `2050` / `stage3_self_v1` | `2026-11-11T19:29:31.097797+00:00` / `2026-11-12 11:38:27 KST (AGY 서버 재시작 공지)` | `eval_seed2050_self_v1.log`: row2_R_E_matched 600행 완료 후 row3_R_E_shuffled gen 540행 / nll 541행에서 Python traceback 없이 기록 중단 (인과 단정하지 않음) | `2026-11-12T02:41:17.442218+00:00` / `stage3_self_v1_r2` / `step3t_rgate_gradckpt_eval_memfix_exe55_v3.py` (`""`) | v3 이어 풀기 (row2 앞 580행 복사+20행 재생성; row3 앞 520행 복사+20행 재생성) -> row2 idx=[580,599] 20행 diff_count=0 (600행 SHA 동일=True); row3 idx=[520,539] 20행 id=20, tok=20, gen=20, nll=20, diff_count=0 (전체 540행 diff_count=0) |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
1. **서버 Linux CPU 정본 채점 대 로컬 Windows 채점 불일치 `9`건 (`AGENTS.md` §4)**: 17행 `10,200`문항 중 불일치 항목: `[{"label": "row1_pure_seed2047", "order_index": 156, "item_id": 1464, "server_flags": [0, 1, 0], "local_flags": [0, 0, 0]}, {"label": "row1_pure_seed2047", "order_index": 161, "item_id": 1503, "server_flags": [0, 1, 0], "local_flags": [0, 0, 0]}, {"label": "row3_R_E_shuffled_seed2047", "order_index": 161, "item_id": 1503, "server_flags": [0, 1, 0], "local_flags": [0, 0, 0]}, {"label": "row4_R_Z_matched_seed2047", "order_index": 161, "item_id": 1503, "server_flags": [0, 1, 0], "local_flags": [0, 0, 0]}, {"label": "row6_R_P_const_seed2047", "order_index": 161, "item_id": 1503, "server_flags": [0, 1, 0], "local_flags": [0, 0, 0]}, {"label": "row7_R_none_seed2047", "order_index": 156, "item_id": 1464, "server_flags": [0, 1, 0], "local_flags": [0, 0, 0]}, {"label": "row7_R_none_seed2047", "order_index": 161, "item_id": 1503, "server_flags": [0, 1, 0], "local_flags": [0, 0, 0]}, {"label": "row2_R_E_matched_seed2050", "order_index": 161, "item_id": 1503, "server_flags": [0, 1, 0], "local_flags": [0, 0, 0]}, {"label": "row6_R_P_const_seed2050", "order_index": 161, "item_id": 1503, "server_flags": [0, 1, 0], "local_flags": [0, 0, 0]}]`.
2. **단계 3 평가 중 발생했던 중단 4건 (`686fba3`, `69569cb`)**: 표 2.9에 원문 그대로 기록함. 시드 `2049` `_r2` 1건은 `solution_v1.py:567` NLL 계산 중 `torch.OutOfMemoryError` traceback이 기록되었고, 나머지 3건(`2047` `_v1`, `2049` `_v1`, `2050` `_v1`)은 Python traceback 없이 중단되었으므로 원인을 서로 같다고 단정하지 않음(`69569cb`). 모든 중단본은 `superseded_interrupted/`에 원본 그대로 보존하였으며 최종 16행 집계에서는 제외함.
3. **장치 점검 (`row7_R_none` 대 `row1_pure`)**: 시드 `2047` `dev600` `600`문항에서 `generated_token_ids` `600/600` 일치, `generation` `600/600` 일치, 3시드 모두 `q0` 로짓 정확 일치(`True`)로 비유한 값이나 장치 불일치 `0`건임.

## 4. 하지 못한 것과 이유
- 없음 (`EXE-261109-55-SELF-TARGET-STEP3T.md` 단계 0~3 전 과정, `WAKE-CC-to-AG-EXE55-STAGE3-OOM-20261111.md` 및 코덱스 `69569cb` 요구 항목, `16f4abb` §3.3 및 `ffc11de` §3.4 서버 Linux CPU 정본 채점을 모두 마침. 봉인 시험은 `EXE-55` §5·§7에 따라 열지 않음).

## 5. 재현 명령
```powershell
# 1. 단계 3 dev600 평가 실행 및 이어 풀기 (회사 PC RTX 4090)
python -B D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\run_exe55_stage3_3seeds.py
python -B D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\run_exe55_stage3_resume.py
python -B D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\run_exe55_stage3_r3.py
python -B D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\run_exe55_stage3_seed2050_r2.py

# 2. 서버 Linux CPU 17행 일괄 정본 채점 및 백본 스냅샷 SHA256 확인 (shared/cts_ssh.py)
python D:\AI\cts\shared\cts_ssh.py sftp D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\sftp_upload_17rows_exe55.txt --purpose "EXE55 ffc11de upload 17 dev600 gen jsonl + canonical grader wrapper"
python D:\AI\cts\shared\cts_ssh.py ssh "cd /home/shoon/cts_e1_s5/results_s7/exe55_canonical_grade_dev600_r1 && find /home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377 -maxdepth 1 -type f -print0 | sort -z | xargs -0 sha256sum > server_gemma4_e4b_snapshot_sha256.txt && ulimit -v 62914560 && CUDA_VISIBLE_DEVICES='' nice -n 10 /home/shoon/venv_eval/bin/python -B run_grade_exe55_dev600_v1.py grade_spec_17rows_dev600_exe55_server_linux_v1.json grade_out_17rows_dev600_exe55_server_linux_v1.json > grade_17rows_dev600_exe55_server_linux_v1.log 2>&1 && sha256sum * > server_SHA256SUMS.txt" --purpose "EXE55 ffc11de canonical Linux CPU grading of 17 dev600 rows + backbone SHA"
python D:\AI\cts\shared\cts_ssh.py sftp D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\sftp_download_17rows_exe55.txt --purpose "EXE55 ffc11de download canonical Linux CPU grading outputs"

# 3. 로컬 Windows 17행 교차 채점 및 원자료 파싱 STATUS 생성
Remove-Item Env:\PYTHONPATH -ErrorAction SilentlyContinue
python -B D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\run_grade_exe55_dev600_v1.py D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\grade_spec_17rows_dev600_exe55_local_win_v1.json D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\grade_out_17rows_dev600_exe55_local_win_v1.json > D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\grade_17rows_dev600_exe55_local_win_v1.log 2>&1
python -B D:\AI\CTS_file\INBOX\20261112-AG-exe55-STATUS-3-STAGE3-EVAL\cite_exe55_status3_stage3_eval.py
```

## 6. 산출물 SHA256
- 아래 표는 본 패키지 디렉터리(`20261112-AG-exe55-STATUS-3-STAGE3-EVAL/`)에 커밋된 핵심 산출물 SHA256이며, 자기 자신을 포함한 폴더 내 전체 파일(최종 `gen_*.jsonl` 16개, 최종 `nll_*.jsonl` 16개, `superseded_interrupted/` 보존 파일 10개, `CITATION-LEDGER.json`, `STATUS-EXE55-3-STAGE3-EVAL.md` 포함 전수)의 SHA256 목록은 동 폴더의 `SHA256SUMS.txt` 및 `server_SHA256SUMS.txt`에 수록됨.

| 파일명 | 역할 | SHA256 |
|---|---|---|
| `step3t_rgate_gradckpt_eval_memfix_exe55_v3.py` | 메모리 정리 및 >=20행 겹침 검증 재개 평가 하네스 (`v3`) | `28a93c1ad2ef99c9df17b7d1a64e51116aefb17c2c58d9b19f68c75980fa3c04` |
| `step3t_v2_to_v3.diff` | `v2` 대비 `v3` 하네스 unified diff | `0466e55c02a4e9b036c6ab0b933aa348a29e03113de91e496daf8bb8945c8edc` |
| `codex_grade_exe55_dev600_v1.py` | `dev600` 정본·로컬 공통 채점 래퍼 (`.startup.json`·타임아웃 라벨 분리) | `0441c758bfec8344a765a4d281fff4cf16f7e1b927f93456742dad8883e22b51` |
| `codex_grade_local_to_exe55_dev600_v1.diff` | `codex_grade_local.py` 대비 채점 래퍼 unified diff | `d82cbba19a192ec5bf436ce59a381fd63d221357e548d4bac2c133e9492a75c3` |
| `run_grade_exe55_dev600_v1.py` | 외부 프로세스 실행·메모리 로깅·사후 `exit_code` 기록 러너 | `5356d7eb79b66f97b0353e6175f6a874e548872396a9ca755b7864e1f2ab03f4` |
| `grade_out_17rows_dev600_exe55_server_linux_v1.json` | 서버 Linux CPU 17행 정본 채점 문항별 플래그 | `c73ee9501ca2b367ad454e8774d94f2d690ee5d6b487f0db8f2dfed40cbb9689` |
| `grade_out_17rows_dev600_exe55_server_linux_v1.json.startup.json` | 서버 정본 채점 시작 시점 패키지·helper 해시·`argv` 기록 | `68303a442136cd844f0b925e064c05ee3b9d030d05f89c03abc9b6aeb12c4d5c` |
| `grade_out_17rows_dev600_exe55_server_linux_v1.json.timeouts.json` | 서버 정본 채점 타임아웃(`관측된 경보` / `시간 추정`) 사이드카 | `0f6a5650231f848ebddcc53f8d32d7a13be10b24e78fcd05d2bf96d35204628a` |
| `grade_out_17rows_dev600_exe55_server_linux_v1.json.exit.json` | 서버 정본 채점 종료 후 기록된 `exit_code` 레코드 | `2f19405cba778e330e08c17a551fd5a7a9d5f94217d2336cc60f9707ea0785ca` |
| `grade_out_17rows_dev600_exe55_local_win_v1.json` | 로컬 Windows 17행 교차 채점 문항별 플래그 | `d48b0526ecef66a889882c5593e0d7abf92dc7815f3248003bbdfe7bc8057d36` |
| `grade_out_17rows_dev600_exe55_local_win_v1.json.startup.json` | 로컬 교차 채점 시작 시점 패키지·helper 해시·`argv` 기록 | `b90984c8b198018e5419e2a8c6867f790b18efc9681b289f9aa99ec01382c026` |
| `grade_out_17rows_dev600_exe55_local_win_v1.json.timeouts.json` | 로컬 교차 채점 타임아웃 사이드카 | `33ce8844664b3d5070f43008c6a27c71a665292682e3dae3a84832a063b08e80` |
| `grade_out_17rows_dev600_exe55_local_win_v1.json.exit.json` | 로컬 교차 채점 종료 후 기록된 `exit_code` 레코드 | `36b6c0b0748bb29ebbc00414110dba5f56e5eb271165c009e896870a3245103b` |
| `server_gemma4_e4b_snapshot_sha256.txt` | 서버 정본 Gemma-4-E4B 스냅샷 전체 파일 SHA256 | `42eb1a1f536cd40eeebbef0ab14fe3a2693a566a90c8e54d77c15b58881ee3de` |
| `server_SHA256SUMS.txt` | 서버 정본 채점 폴더 전 파일 SHA256 | `740574b6024502ba62f568607611a0833b1586986e4ca04e7d9564afa4703b85` |
| `eval_manifest_seed2047_full_step3s_auto_stage3_self_v1.json` | 시드 `2047` 단계 3 통합 평가 매니페스트 | `094ffb8ae3b256ce738dc52133e53bf1f4a7e894a6690f880ba6a97011f47aaa` |
| `eval_manifest_seed2049_full_step3s_auto_stage3_self_v1.json` | 시드 `2049` 단계 3 통합 평가 매니페스트 | `ed95510751725f79f0ee8d8c3562b886a8cd2e8d590541a4025c2c058e72937b` |
| `eval_manifest_seed2050_full_step3s_auto_stage3_self_v1.json` | 시드 `2050` 단계 3 통합 평가 매니페스트 | `fc8da9803f329eaab940476e29d9579d150ad3f28138064b415163c74fbf8a0d` |
| `stage3_final_canonical_summary.json` | 단계 3 전 행·T1~T4·보조 지표·중단 원장 통합 요약 JSON | `52e408124e809b275322c4454139b6aba52dee1acf42e026fc0c4a3404b0e092` |
| `gen_row2_R_E_matched_seed2047_full_stage3_self_v1.jsonl` | `row2_R_E_matched_seed2047` 최종 생성 JSONL (`600`행) | `f16f07e04b3ba6e2c1fb096922202b4d3f7f190571dd02547ea5582c423aa0aa` |
| `nll_row2_R_E_matched_seed2047_full_stage3_self_v1.jsonl` | `row2_R_E_matched_seed2047` 최종 조건부 NLL JSONL (`600`행) | `4ee3546b5a145f5e174840a677b96aa1c9364354b486499233a22c19874ec762` |
| `gen_row3_R_E_shuffled_seed2047_full_stage3_self_v1.jsonl` | `row3_R_E_shuffled_seed2047` 최종 생성 JSONL (`600`행) | `555005ee6f1727532b712e4f51a378302bee9e1c3731cf8c83af46b73abf37b7` |
| `nll_row3_R_E_shuffled_seed2047_full_stage3_self_v1.jsonl` | `row3_R_E_shuffled_seed2047` 최종 조건부 NLL JSONL (`600`행) | `3de0b65289c6bcbab7601f763b78b212ba29fa3d75120ce4dbae79e0f5d9fc0d` |
| `gen_row4_R_Z_matched_seed2047_full_stage3_self_v1.jsonl` | `row4_R_Z_matched_seed2047` 최종 생성 JSONL (`600`행) | `17d06fda7448a4a90cc0952987c503e43d85cde1a3f16fcafc64efe4e2ad89b2` |
| `nll_row4_R_Z_matched_seed2047_full_stage3_self_v1.jsonl` | `row4_R_Z_matched_seed2047` 최종 조건부 NLL JSONL (`600`행) | `d43da0ef2b9d02eb9d1f7d1155b4861a569ee8a012ce3f53d746c7357f3689fe` |
| `gen_row5_R_Z_shuffled_seed2047_full_stage3_self_v1.jsonl` | `row5_R_Z_shuffled_seed2047` 최종 생성 JSONL (`600`행) | `6fbbb6bc7b68ab64271285840065fc4bfc8487903c6fb66238d628a87dd011fe` |
| `nll_row5_R_Z_shuffled_seed2047_full_stage3_self_v1.jsonl` | `row5_R_Z_shuffled_seed2047` 최종 조건부 NLL JSONL (`600`행) | `d378a47c817194d513c47c7cc18223141a722e472be0b35e7d01e2cbea018ea5` |
| `gen_row6_R_P_const_seed2047_full_stage3_self_v1_part2.jsonl` | `row6_R_P_const_seed2047` 최종 생성 JSONL (`600`행) | `11b192a13fa42c0f1d1b32820bf42285ed59c08a318a18d4124292c68be34a00` |
| `nll_row6_R_P_const_seed2047_full_stage3_self_v1_part2.jsonl` | `row6_R_P_const_seed2047` 최종 조건부 NLL JSONL (`600`행) | `25596e722be266ad945f31b4f0c68105791ae86bbb46ca909480faea90610a46` |
| `gen_row7_R_none_seed2047_full_stage3_self_v1_part2.jsonl` | `row7_R_none_seed2047` 최종 생성 JSONL (`600`행) | `41ea73b4a93e496793fcaecc6608c64079c9a1abe56cb87c5b0ec85befe8306a` |
| `nll_row7_R_none_seed2047_full_stage3_self_v1_part2.jsonl` | `row7_R_none_seed2047` 최종 조건부 NLL JSONL (`600`행) | `a387eaa2e8845faed81e590dbcac8afb79457ad162d92461ba85e5e74ad9562f` |
| `gen_row2_R_E_matched_seed2049_full_stage3_self_v1_r3.jsonl` | `row2_R_E_matched_seed2049` 최종 생성 JSONL (`600`행) | `c7764ca68fc03f3f200878f671d040f6906a962755dcecd2b9b50d5103571420` |
| `nll_row2_R_E_matched_seed2049_full_stage3_self_v1_r3.jsonl` | `row2_R_E_matched_seed2049` 최종 조건부 NLL JSONL (`600`행) | `659871bd26a2b973320877602e24a86830ce735729c27b9af8288c9029aedebf` |
| `gen_row3_R_E_shuffled_seed2049_full_stage3_self_v1_r3.jsonl` | `row3_R_E_shuffled_seed2049` 최종 생성 JSONL (`600`행) | `b94ba382287cad0e921dd0ee096e2fbda789f6c0361bca271de3e8c9cc2e3f40` |
| `nll_row3_R_E_shuffled_seed2049_full_stage3_self_v1_r3.jsonl` | `row3_R_E_shuffled_seed2049` 최종 조건부 NLL JSONL (`600`행) | `b2cf4247642b7245f639475bd34a22eb719a450d9b45155f3ebed6b95d82d824` |
| `gen_row4_R_Z_matched_seed2049_full_stage3_self_v1_r3.jsonl` | `row4_R_Z_matched_seed2049` 최종 생성 JSONL (`600`행) | `2a4de304d650aab9ed51362aab468b352d4918352146febf2c3e937756fdf92a` |
| `nll_row4_R_Z_matched_seed2049_full_stage3_self_v1_r3.jsonl` | `row4_R_Z_matched_seed2049` 최종 조건부 NLL JSONL (`600`행) | `a5dfd6259dca11461df577ef8951d5f0cd6d03c5225b612ccd6643c952b6ef31` |
| `gen_row5_R_Z_shuffled_seed2049_full_stage3_self_v1_r3.jsonl` | `row5_R_Z_shuffled_seed2049` 최종 생성 JSONL (`600`행) | `0180518531731266a3c1db2262926d63396c92207b7846109e0f7c2954531ff5` |
| `nll_row5_R_Z_shuffled_seed2049_full_stage3_self_v1_r3.jsonl` | `row5_R_Z_shuffled_seed2049` 최종 조건부 NLL JSONL (`600`행) | `266102ab427544a919973915a63823c40ecb7df5057b0b2fc8f18e6b85a8ed39` |
| `gen_row6_R_P_const_seed2049_full_stage3_self_v1_r3.jsonl` | `row6_R_P_const_seed2049` 최종 생성 JSONL (`600`행) | `ee53e6c69faa8fc685222e17863961bad4dcc0b19dbf3e2eb5e5eb585237fa91` |
| `nll_row6_R_P_const_seed2049_full_stage3_self_v1_r3.jsonl` | `row6_R_P_const_seed2049` 최종 조건부 NLL JSONL (`600`행) | `bcaa2aea7a7dea23cde91ffcd6332a39ab8c0c69f12a70cc2205c075e0c91ce4` |
| `gen_row2_R_E_matched_seed2050_full_stage3_self_v1_r2.jsonl` | `row2_R_E_matched_seed2050` 최종 생성 JSONL (`600`행) | `030e30a319d622fbdef58221510b8ef25d64383924e23990a9cec70bf01a59e6` |
| `nll_row2_R_E_matched_seed2050_full_stage3_self_v1_r2.jsonl` | `row2_R_E_matched_seed2050` 최종 조건부 NLL JSONL (`600`행) | `8f0aa196cb0b39105876b7863d2875a3a5196c7b181ece43c1750e73a856a8bb` |
| `gen_row3_R_E_shuffled_seed2050_full_stage3_self_v1_r2.jsonl` | `row3_R_E_shuffled_seed2050` 최종 생성 JSONL (`600`행) | `82ce9935689578669a10b573992e45af10bda80c420f06354ffa7977551da4f6` |
| `nll_row3_R_E_shuffled_seed2050_full_stage3_self_v1_r2.jsonl` | `row3_R_E_shuffled_seed2050` 최종 조건부 NLL JSONL (`600`행) | `f5cbe5a4f5548bb035a56cb0efdc335c6097bd6851c4e1d11d6ccad9f56e32bc` |
| `gen_row4_R_Z_matched_seed2050_full_stage3_self_v1_r2.jsonl` | `row4_R_Z_matched_seed2050` 최종 생성 JSONL (`600`행) | `011549d01b1ecd29fbd408648b2f94d5a7c9d9fd1e1b6c7b0cbd7bf470710a91` |
| `nll_row4_R_Z_matched_seed2050_full_stage3_self_v1_r2.jsonl` | `row4_R_Z_matched_seed2050` 최종 조건부 NLL JSONL (`600`행) | `3b8f8e7298bf05ea997aa465ff23ce2ec0a55ca6535c43b40056bcce0f533954` |
| `gen_row5_R_Z_shuffled_seed2050_full_stage3_self_v1_r2.jsonl` | `row5_R_Z_shuffled_seed2050` 최종 생성 JSONL (`600`행) | `dfbc7728b2e5c3e4b3c0c12617a84dddf0ea73d9408627b7e27487e8ac0d2c60` |
| `nll_row5_R_Z_shuffled_seed2050_full_stage3_self_v1_r2.jsonl` | `row5_R_Z_shuffled_seed2050` 최종 조건부 NLL JSONL (`600`행) | `bcdbf7bc6d96311f5093988191e83e57af59c3da6dff33b0bb7ea0252ac1344f` |
| `gen_row6_R_P_const_seed2050_full_stage3_self_v1_r2.jsonl` | `row6_R_P_const_seed2050` 최종 생성 JSONL (`600`행) | `f86cb8a40d1a4a9d8f877814a222f1eed4f109447660d47d2456ea68e367a8bf` |
| `nll_row6_R_P_const_seed2050_full_stage3_self_v1_r2.jsonl` | `row6_R_P_const_seed2050` 최종 조건부 NLL JSONL (`600`행) | `6f5f8bc96fc0209e5a6dc791472b65cce4b051bc4d777526e13b8b6aecdf720a` |

## 7. 의견(판정 아님)
- **생성 길이 및 종료 분포 변화 (`EXE-55` §0 대조)**: 사람 풀이(`solution_v1_eos`, 중앙값 `147`토큰)를 학습했던 Step 3S에서는 브리지 생성 길이가 중앙값 `125~173`토큰으로 짧아졌으나, 모델 자신의 순정 생성문(`self_v1`)을 표적으로 학습한 `EXE-55`에서는 브리지 15행의 생성 토큰 평균이 `390.88~420.00`(중앙값 `455.0~512.0`)로 순정 `row1_pure`(평균 `418.07`, 중앙값 `512.0`)과 유사한 길이 분포를 보였고, `\boxed` 추출 비율은 순정 `37.83%` 대비 `R(Z) matched` 3시드 평균 `50.78%`, `R(P_const)` 3시드 평균 `48.39%`로 관측됨.
- **사전 등록 관문 `T1~T4` 정본 수치 요약 (`dev600` 3시드 문항별 평균, 판정 유보)**: `T1·T3` (`R(Z) matched - 순정`) lenient 점추정은 `+1.17%p` (`95% CI [-1.44, +3.83]`), `T2` (`R(Z) matched - R(Z) shuffled`) lenient 차이는 `-0.39%p` (`95% CI [-2.17, +1.44]`), `T4` (`R(Z) matched - R(E) matched`) lenient 차이는 `+0.11%p` (`95% CI [-1.44, +1.72]`), `R(Z) matched - R(P_const)` lenient 차이는 `-2.72%p` (`95% CI [-4.72, -0.78]`), `R(P_const) - 순정` lenient 차이는 `+3.89%p` (`95% CI [+1.50, +6.28]`)로 관측됨. `AGENTS.md` §0에 따라 관문 충족 여부 및 다음 경로 판단은 CC와 감사자(Codex)에게 위임함.
