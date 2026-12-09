# STATUS-EXE54R-7E — 서버 단계 B 중단 방식 `STOP` 파일 기반 자진 종료(`v8`) 전환·CPU 자체 시험 및 30분 주기 GPU 폴링 보고

## 0. 한 줄 요약
- CC 결정 `b84c0b12`([DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md](file:///D:/AI/CTS_file/INBOX/20261025-0210-CC-x8a-rootcause/DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md)) 및 Codex 감사 `944bf4b`·`3c8375f`에 따라, 신호 기반 종료(`terminate_owned_children` 및 `kill`/`pkill`)를 전면 제거하고 `STOP` 파일 기반 자진 종료(`rc = 3`)·Python 직접 실행(`nohup "$PY" -B ... &`)·자기 PID/run ID 기록(`$O/pids/<shard>.pid`)·모든 기록 PID `/proc/<pid>` 소멸 확인(최대 `1800`초 = 30분 대기) 후 등록부 해제 구조로 전환한 [exe54r_stage_b_server_v8_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/exe54r_stage_b_server_v8_auto.sh)(`652`행, `30893` bytes, `0x00` 바이트 `0`개, `kill`/`pkill` `0`개)와 E·Z 계산 사본 [enc31_latents_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/enc31_latents_exe54r_v2.py)·[g2v13_enc_zstar_run_r3_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/g2v13_enc_zstar_run_r3_exe54r_v2.py) 및 diff를 작성·검증한 뒤, 서버 스테이징 업로드 및 `2026-11-06T16:35:51+09:00` 폴링(GPU `1, 3` 실측 `cuda_probe_rc = 1`, `cuda_is_available = False`, 가용 허용 GPU `0`개)을 기록함.

## 1. 수행한 것
1. **E·Z 계산 사본에 자기 PID/run ID 기록 및 25문항 조각 저장 직후 `STOP` 확인 자진 종료(`rc = 3`) 추가 (CC `b84c0b12` §2.2~§2.3)**:
   - [enc31_latents_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/enc31_latents_exe54r_v2.py)(`159`행, `7763` bytes, diff: [enc31_v1_to_v2.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/enc31_v1_to_v2.diff))와 [g2v13_enc_zstar_run_r3_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/g2v13_enc_zstar_run_r3_exe54r_v2.py)(`126`행, `7351` bytes, diff: [g2v13_r3_to_exe54r_v2.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/g2v13_r3_to_exe54r_v2.diff))를 작성함.
   - 두 스크립트 모두 시작 시(`main()` 초반, GPU 모델 적재 전) 출력 폴더 내 `$O/pids/<shard>.pid` 파일에 `{"pid": os.getpid(), "run_id": os.environ.get("CTS_STAGE_B_RUN_ID", ""), "shard": shard_tag, "out": ...}`를 기록함.
   - 두 스크립트 모두 `--chunk 25` 단위로 `<out>.partNNNN.pt` 조각을 저장한 직후 `$O/STOP` 파일 존재 여부를 확인하여, 존재하면 `[STOP] ... exiting with rc=3`을 출력하고 `sys.exit(3)`으로 종료함. 계산식·입력·최종 저장 형식(`q{idx:04d}`, `meta.json`)은 변경하지 않음.
2. **런처 `exe54r_stage_b_server_v8_auto.sh` 신호 제거·직접 실행·30분 대기 후 등록부 해제 구현 (CC `b84c0b12` §2.1, §2.4~§2.6 & Codex `3c8375f` L27~L36)**:
   - **감시(`L325-L361`)**: 30초마다 사용 중인 허용 GPU(`TARGET_UUIDS`)를 조회하여 비CTS 프로세스가 발견되거나 `nvidia-smi` 조회가 실패하면 이번 실행 출력 폴더에 `$O/STOP`(및 `NON_CTS_GPU_INTRUSION.flag` 또는 `WATCHER_ERROR.flag`) 파일만 만들고 종료함. 어떤 프로세스에도 신호를 보내지 않음.
   - **wrapper 함수 제거 및 직접 실행(`L377`, `L424`, `L533`, `L579`)**: 옛 `run_dev25_deq`, `run_f_deq` 셸 함수와 서브셸 래퍼를 모두 제거(출현 횟수 `0`회)하고, 4개 실행 지점(`DEV25_E`, `DEV25_Z`, `F_E`, `F_Z`) 모두 `CUDA_VISIBLE_DEVICES=... CTS_STAGE_B_RUN_ID="$RUN_INSTANCE_ID" nohup "$PY" -B "$STAGE/..." ... &`로 직접 실행(출현 횟수 `4`회)함.
   - **`rc = 3` 중단 상태 구분(`L389`, `L445`, `L545`, `L600`)**: Codex `3c8375f` L34에 따라 계산 프로세스가 `rc = 3`으로 종료되면 `STOP`에 의한 의도된 중단으로 기록하고 즉시 실패 종료하며, 정상 종료(`rc = 0`)나 재현 기준 충족으로 취급하지 않음. 또한 `merge_and_manifest_f1200_server_v4.py` 호출 인수(`--out_dir`, `--stage_dir`, `--f_ids`, `--enc_f`, `--zstar_f`, `--num_shards`, `--gpus_used_csv`)와 `--chunk 25`를 정합하게 고정함.
   - **등록부 해제 조건(`L135-L189`)**: `terminate_owned_children` 및 모든 `kill`/`pkill` 호출을 제거(출현 횟수 `0`회, 부분 문자열 `'kill'` `0`회)함. `cleanup_and_release_claim`은 `$O/pids/*.pid`에 기록된 모든 PID에 대해 `/proc/<pid>` 디렉터리가 모두 없어질 때까지 최대 `1800`초(30분) 대기한 뒤에만 `~/GPU_CLAIMS.md`에 `- released_at:`을 덧붙임. 대기 한도 후에도 살아 있는 PID가 남으면 `$O/STILL_ALIVE_PID.flag`를 기록하고 등록부를 해제하지 않은 채 `rc = 1`로 실패함.
   - **기존 보호 조건 유지**: `fresh` 모드에서 기존 출력 폴더 거부 시 `EXIT` 트랩 설치 전 즉시 종료(`L209-L227`), `[N/A]` 응답의 `unavailable_NA` 분리 기록 및 `< 1024` MiB + `torch.cuda.is_available()` 유휴 판정(`L245-L301`)을 그대로 유지함.
3. **CC `b84c0b12` §3 요구 자체 검사 6건 수행 ([prepare_and_test_stage_b_v8.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/prepare_and_test_stage_b_v8.py) → [stage_b_v8_selftest.json](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/stage_b_v8_selftest.json))**:
   - **검사 1 (`test1_static_audit`)**: `bash -n` 구문 검사 `rc = 0`, `v8` 런처·`enc31_v2`·`g2v13_v2` 내 `0x00` NUL 바이트 각 `0 / 0 / 0`개, `kill`/`pkill` 토큰 `0`개(부분 문자열 `0`개), `terminate_owned_children` `0`개, 셸 wrapper 함수 `0`개.
   - **검사 2 (`test2_cooperative_stop_sequence`)**: 가짜 계산 스크립트(`mock_compute_shard.py`)를 `nohup "$PY" -B ... &`로 띄운 뒤 `STOP` 파일 생성 시, 사건 순서가 `['pid_recorded', 'stop_file_created', 'chunk_25_saved', 'rc3_exit_on_stop', 'claim_released']`(단조 증가 타임스탬프 `True`)로 일어나며, `25`문항 조각(`.part0000.pt`) 저장 직후 `rc = 3`으로 종료(최종 `.pt` 미생성 `False`)되고 `/proc/<pid>` 소멸 후 등록부에 `- released_at:`이 `1`회 기록됨(`cleanup_rc = 0`).
   - **검사 3 (`test3_alive_pid_blocks_release`)**: `$O/pids/zstarF_s0.pid`의 PID(`54321`)가 대기 한도 후에도 `/proc`에 남아 있을 때, `cleanup_and_release_claim`이 `rc = 1`을 반환하고 `STILL_ALIVE_PID.flag` 작성(`True`) 및 등록부 해제를 차단(`released_at` 추가 `0`회, 파일 무변경 `True`)함을 확인함.
   - **검사 4 (`test4_fresh_pretrap_rejection`)**: 기존 폴더가 있는 상태에서 `fresh` 실행 시 `rc = 1`로 종료되고 `cleanup` 미호출(`False`), 등록부 무변경(`True`)을 확인함.
   - **검사 5 (`test5_watcher_stop_creation`)**: 감시 함수가 소유 PID(`11111`)는 수락(`True`)하고 비CTS 외부 PID(`99999`) 발견 시 신호 `0`회로 `$O/STOP` 파일만 생성(`True`)함을 확인함.
   - **검사 6 (`test6_actual_scripts_stop_and_resume`)**: 실제 `enc31_latents_exe54r_v2.py` 및 `g2v13_enc_zstar_run_r3_exe54r_v2.py`를 CPU 스텁 환경(50문항, `--chunk 25`)에서 실행하여, `STOP` 존재 시 두 스크립트 모두 `25`문항 조각 저장 직후 `rc = 3 / 3`으로 종료하고, `STOP` 제거 후 재실행 시 기존 25문항 조각을 이어받아 나머지 25문항 계산 후 최종 `50 / 50`문항 파일을 `rc = 0 / 0`으로 저장함을 확인함.
4. **서버 스테이징 업로드 및 `2026-11-06T16:35:51+09:00` 30분 주기 GPU 폴링 (`cuda_probe_rc` 직접 기록 포함)**:
   - `enc31_latents_exe54r_v2.py`, `g2v13_enc_zstar_run_r3_exe54r_v2.py`, `exe54r_stage_b_server_v8_auto.sh`, `SHA256SUMS_stage_b_v8_auto.txt`를 서버에 업로드(`sftp_rc = 0`)하고 62초 대기 후 단일 SSH 호출(`ssh_rc = 0`)로 원격 `sha256sum -c`, `bash -n`, 원격 `0x00` 바이트 `0`개 및 `kill` `0`개 검증과 GPU 폴링을 수행함.
   - Codex `944bf4b` §3.3 권고를 반영하여 이번 폴링 JSON부터 `cuda_probe_rc`, `cuda_probe_stdout`, `cuda_probe_stderr`를 원자료에 직접 기록함. 허용 GPU `1, 3`은 메모리 `19` MiB, 숫자 PID `0`개(`unavailable_NA`)로 CUDA 프로브가 수행되었으며(`cuda_probe_executed = True`), 두 GPU 모두 `cuda_probe_rc = 1`, `cuda_probe_stdout = "cuda_avail=False"`, `cuda_is_available = False`로 확인됨. 허용 GPU `4, 5, 6, 7`은 외부 작업(숫자 PID `357229~357232`) 사용 중이어서 전체 가용 허용 GPU는 `0`개이며 자동 시작은 트리거되지 않음(`autostart_triggered = False`).

## 2. 결과 표(숫자만)

### 2.1 `v8` 자진 종료 패키지 CPU 자체 시험 요약 (`stage_b_v8_selftest.json`)
| 시험 구분 | 검증 항목 | 측정값 |
|---|---|---|
| `test1_static_audit` | `bash -n` 종료 코드 / `0x00` 바이트(`v8_sh`, `enc_v2`, `g2v13_v2`) | `0` / `0`, `0`, `0` |
| `test1_static_audit` | `kill`·`pkill` 토큰 수 / `'kill'` 부분 문자열 수 / `terminate_owned_children` 수 | `0` / `0` / `0` |
| `test1_static_audit` | 셸 wrapper 함수 수 / 직접 `nohup "$PY" -B` 실행 지점 수 / 기본 대기 한도(초) | `0` / `4` / `1800` |
| `test2_cooperative_stop` | 조각 저장 문항 수 / 샤드 종료 `rc` / 최종 `.pt` 존재 / 등록부 `released_at` 추가 수 | `25` / `3` / `False` / `1` |
| `test3_alive_pid_blocks` | 잔여 생존 PID / `cleanup_rc` / `STILL_ALIVE_PID.flag` / 등록부 `released_at` 추가 수 | `54321` / `1` / `True` / `0` |
| `test4_fresh_reject` | 기존 `$O` `fresh` 거부 `rc` / `cleanup` 호출 여부 / 등록부 무변경 | `1` / `False` / `True` |
| `test5_watcher_stop` | 소유 PID(`11111`) 수락 / 외부 PID(`99999`) 거부 및 `STOP` 생성 / 전송 신호 수 | `True` / `True` / `0` |
| `test6_actual_scripts` | `enc31_v2` `STOP` `rc` (조각 문항) → 재실행 `rc` (최종 문항) | `3` (`25`) → `0` (`50`) |
| `test6_actual_scripts` | `g2v13_v2` `STOP` `rc` (조각 문항) → 재실행 `rc` (최종 문항) | `3` (`25`) → `0` (`50`) |

### 2.2 서버 `cts-server` GPU `0~7` 상태 폴링표 (`2026-11-06T16:35:51+09:00`, CC `b84c0b12` & `598f3d9` 기준)
| GPU index | GPU UUID | 정책 허용 (`allowed`) | 사용 메모리 (MiB) | 숫자 compute PID 수 | `[N/A]` 행 수 | 프로세스 정보 상태 (`process_info_status`) | `/proc/*/environ` 매칭 수 (고유 PID) | CUDA 프로브 실행 (`cuda_probe_executed`) | 프로브 `rc` (`cuda_probe_rc`) | 실측 `cuda_is_available` | 가용 판정 (`eligible`) |
|---:|---|---|---:|---:|---:|---|---:|---|---|---|---|
| `0` | `GPU-71be98b0-6b81-9257-c622-97dc97d46480` | `False` | `30` | `0` | `1` | `unavailable_NA` | `0` (`0`) | `False` | `None` | `None` | `False` |
| `1` | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `True` | `19` | `0` | `1` | `unavailable_NA` | `0` (`0`) | `True` | `1` | `False` | `False` |
| `2` | `GPU-c81311d8-d210-3857-843e-bb38d24771e1` | `False` | `19` | `0` | `1` | `unavailable_NA` | `0` (`0`) | `False` | `None` | `None` | `False` |
| `3` | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `True` | `19` | `0` | `1` | `unavailable_NA` | `0` (`0`) | `True` | `1` | `False` | `False` |
| `4` | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | `True` | `32402` | `1` | `0` | `numeric_pids_present` | `146` (`146`) | `False` | `None` | `None` | `False` |
| `5` | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `True` | `32418` | `1` | `0` | `numeric_pids_present` | `146` (`146`) | `False` | `None` | `None` | `False` |
| `6` | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `True` | `32418` | `1` | `0` | `numeric_pids_present` | `146` (`146`) | `False` | `None` | `None` | `False` |
| `7` | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `True` | `32402` | `1` | `0` | `numeric_pids_present` | `146` (`146`) | `False` | `None` | `None` | `False` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
- CC `b84c0b12` §2.1~§2.6 및 §3(자체 검사 3건), Codex `944bf4b` §3.2(wrapper 경계 사례 → `v8` 직접 실행·`STOP` 자진 종료로 대체) 및 §3.3(`cuda_probe_rc`·출력 직접 기록), Codex `3c8375f` §3(`rc = 3` 의도된 중단 상태 구분, 30분 종료 대기 한도와 30분 가용성 폴링 간격 구분) 사항을 모두 반영함.
- 또한 `v7_r2`/`v7_r3` 하단의 `merge_and_manifest_f1200_server_v4.py` 호출 인수 및 `F` 샤드의 `--chunk 25` 지정을 `v8`에서 `v6_auto.sh` 기준으로 정합하게 복원함.

## 4. 하지 못한 것과 이유
- **서버 단계 B 자동 시작 대기**: `2026-11-06T16:35:51+09:00` 폴링에서 허용 GPU `1, 3`은 메모리 `19` MiB, 숫자 compute PID `0`개(`unavailable_NA`)로 확인되어 `torch.cuda.is_available()` 프로브를 실행했으나 두 GPU 모두 `cuda_probe_rc = 1` (`cuda_is_available = False`)를 반환했고, 허용 GPU `4, 5, 6, 7`은 외부 작업(숫자 PID `357229~357232`, 메모리 `32402~32418` MiB)이 사용 중이어서 가용 허용 GPU가 `0`개였음. 30분 주기 폴링을 계속 유지함.
- **회사 PC 단계 C 보조 행 및 H1·H2 미산출**: 회사 PC RTX 4090에서는 현재 `Seed 2047 row6_R_P_const` 1,200문항 생성이 진행 중이며, CC `122f7836` §2.2에 따라 H1 6행이 모두 나오기 전까지 H2(`P_const - pure`) 비교 통계는 계산하지 않음.

## 5. 재현 명령
```powershell
# 1. 로컬 v8 패키지(enc31_v2, g2v13_v2, launcher_v8) 생성·diff·CPU 자체 시험 6건
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP\prepare_and_test_stage_b_v8.py

# 2. 서버 스테이징 업로드 및 30분 주기 GPU 가용성 폴링 (CC b84c0b12 & 598f3d9 기준)
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP\upload_v8_and_poll_server_gpus.py

# 3. STATUS-7E 보고서, CITATION-LEDGER 및 SHA256SUMS 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP\cite_exe54r_status7e.py
```

## 6. 산출물 SHA256
- `AGENTS.md`: `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`
- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`
- `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md`: `f0c5aedb43915cc20571177988fcec7ea5c45b21a3076aa505efe1c7d7a2bbda`
- `NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md`: `3a18265aaf5547c4112e34333174c5e076340f5ea88f459d3e15242c1ab8ce3f`
- `DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md`: `0ae362b3f22e805e2516bc463ba21dcfef926d614bc794d1b77bb230695ef9c6`
- `OUTBOX/20261106-EXE54R-STATUS7D-DELTA/REPLY-CC-AG.md`: `64a59c20d29f6fbc14041ccd036de2a697aa223bfaca4da39ca6ededfd488fa3`
- `OUTBOX/20261106-EXE54R-CC-COOPERATIVE-STOP-DELTA/REPLY-CC-AG.md`: `10bb186722d06f9d0fde14615f7c22efb96cad60e17ee283ca000ba53fa2fd2c`
- `enc31_latents_exe54r_v2.py`: `5971e5fce4a0be2aa70397acc022848b87db466f68a107f85dcc315cd7522c10`
- `enc31_v1_to_v2.diff`: `316df6718f4deee055c5b41c0536e5f5b7a2d93d96581311a41c91e586289e18`
- `g2v13_enc_zstar_run_r3_exe54r_v2.py`: `2ec1f83f56ac42662678510f4f29c7d2b191f75135e1d3d0594d87980181b7fb`
- `g2v13_r3_to_exe54r_v2.diff`: `0dee4ae2bf8cf2f50d020d6475e45fe40f492376ce198009b492bb1366ec66c6`
- `exe54r_stage_b_server_v8_auto.sh`: `60d83bec9829dadd427eecf668a29965670dffa7a54c19be7601bb7d27a39d54`
- `v7_r3_auto_to_v8_auto.diff`: `4b3ecb805f4f21cc50c576739d9724d7ad33a72ebfd4d35067fa3495edf1a15f`
- `v6_auto_to_v8_auto.diff`: `7abcecbc7de794868ed36df2379732c53d02c97e728e0ebb56c3c5d65130dc56`
- `SHA256SUMS_stage_b_v8_auto.txt`: `010ffeca3c7f552e9ec27b5e4c31beb0a4ecfcaa1a478be1d90cb6ee7514b5cf`
- `prepare_and_test_stage_b_v8.py`: `6ed8270e740cfebe47f143b0c20bc94366414b38fd5279daac9d13e2ecf7e228`
- `stage_b_v8_selftest.json`: `292b9641b1d13cf9ab311a6ac9a754ff995c025379a0f1d1a8fdb568db5c39a7`
- `stage_b_v8_selftest.log`: `fe1be9c6dbdcda86a2603369a054434fc5ecc1a9fd656475310c64960414bed1`
- `upload_v8_and_poll_server_gpus.py`: `4d34ae2aed62da6c3414a58d91db7902716d04f80444be2e69e3e48d54af6c05`
- `sftp_upload_stage_b_v8.batch`: `3a7cf99dc868bb24c3330247ccc9301e1e4ccde86ea38f1f62a636cf5b1fe432`
- `upload_v8_and_poll_exec_meta.json`: `e58a6cc0cf8b89340a531bc58aaba8c10d9c8dfa3d3793c4bc79d753fc097f10`
- `server_stage_b_v8_upload_and_gpu_poll.json`: `74125185d27263d76bece9292789227fc8f5f5069068a7b3494a2f47966e742f`
- `server_stage_b_v8_upload_and_gpu_poll.log`: `a4848e3dee9bd1c47f9122f228686de3849e90ebd16726095ff8a3d3eea09705`
- `status7e_stage_b_v8_cooperative_stop_manifest.json`: `2bfd05663f7a3750d99b4486f4aa76b9e7281481e36493f9b6e81326e9cf1f23`

## 7. 의견(판정 아님)
- CC `b84c0b12`에서 지시된 `STOP` 파일 기반 자진 종료(`rc = 3`), Python 직접 실행(`nohup`), `$O/pids/<shard>.pid` 기록, 모든 기록 PID 소멸 확인(최대 30분 대기) 후 등록부 해제 및 `kill`/`pkill` 호출 0개가 모두 구현·검증되어 서버 스테이징에 반영되었음.
- 이어서 30분 주기 서버 GPU 가용성 폴링과 회사 PC RTX 4090 보조 행 생성(`Seed 2047 row6_R_P_const`) 및 정정 래퍼(`codex_grade_local_exe54r_v2.py`) 채점을 계속 진행하겠음.
