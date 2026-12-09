# STATUS-EXE54R-7F — 서버 단계 B `v8` 잔여 3건(런처 PID 즉시 기록, 감시자 사망 시 `STOP`, E·Z 조각 5개 출처 대조) 반영(`v8_r3`)·CPU 정상/거부 시험 및 30분 주기 GPU 폴링 보고

## 0. 한 줄 요약
- CC 부기 `6d0d840`([NOTE-CC-EXE54R-V8-LIFECYCLE-20261106.md](file:///D:/AI/CTS_file/INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-EXE54R-V8-LIFECYCLE-20261106.md)) 및 Codex 감사 `2ec2006`·`53fbdcf`에 따라, (1) `nohup "$PY" -B ... &` 직후 `$!`를 `pids/<shard>.launcher.pid`에 즉시 기록하고 런처 기록 PID(`*.launcher.pid`)와 파이썬 자기 기록 PID(`*.pid`) 및 파일 무결성을 모두 확인하여 어느 쪽이든 살아 있거나 불완전하면 등록부를 해제하지 않는 [exe54r_stage_b_server_v8_r3_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/exe54r_stage_b_server_v8_r3_auto.sh)(`920`행, `40521` bytes, `0x00` 바이트 `0`개, `kill` `0`개), (2) 계산 대기 루프(`wait_compute_pid_with_watcher_check`)에서 매초 감시자(`WATCHER_PID`) 생존을 확인해 사망 시 즉시 `$O/STOP`을 생성하고 실행 고유 `WATCHER_EXIT_${RUN_INSTANCE_ID}.flag` 분리 및 `resume` 시 기존 `STOP` 존재 거부(`rc = 1`), (3) E([enc31_latents_exe54r_v3_r2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/enc31_latents_exe54r_v3_r2.py))와 Z([g2v13_enc_zstar_run_r3_exe54r_v3.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/g2v13_enc_zstar_run_r3_exe54r_v3.py)) 25문항 조각(`.partNNNN.pt` + `.partNNNN.pt.meta.json`)의 5개 출처 필드(`f_ids_sha256`, `script_sha256`, `model_snapshot_sha256`, `scale_s`, `shard_ids_sha256`) 기록·대조와 항목별 정상/거부 CPU 사례 및 diff를 제출하고 `2026-11-06T17:20:51+09:00` 서버 GPU 폴링(가용 허용 GPU `0`개)을 기록함.

## 1. 수행한 것
1. **런처 PID 즉시 기록(`pids/<shard>.launcher.pid`) 및 이중 해제 차단 (`B-PID-REGISTRATION`, CC `6d0d840` L5 & Codex `53fbdcf` L18·L25)**:
   - [exe54r_stage_b_server_v8_r3_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/exe54r_stage_b_server_v8_r3_auto.sh)의 `record_launcher_pid`(`L105-L130`)가 4개 계산 실행 지점(`DEV25_E`, `DEV25_Z`, `F_E`, `F_Z`)에서 `nohup "$PY" -B ... &` 직후 `$!`를 `$O/pids/<shard>.launcher.pid`에 JSON(`{"pid": ..., "run_id": ..., "shard": ..., "source": "launcher"}`)으로 즉시 기록하며, 쓰기 실패 또는 비숫자 PID 시 `$O/STOP`을 기록하고 즉시 실패 종료함.
   - `read_recorded_pids`(`L174-L189`)와 `count_invalid_pid_files`(`L191-L205`), `wait_recorded_pids_and_check`(`L308-L384`)는 `$O/pids/*.launcher.pid`와 `$O/pids/*.pid`를 모두 읽고 `$O/launched_compute_pids.list` 및 셸 배열(`LAUNCHED_COMPUTE_PIDS`, `DEV25_PIDS`, `F_PIDS`, `PIDS_DEV`, `PIDS_F`)과 합집합으로 대조함. 파이썬이 자기 `.pid` 파일을 쓰기 전에 멈추거나 실패해도 `.launcher.pid`로 추적되며, 어느 쪽이든 `/proc/<pid>`에 살아 있거나(`alive_count > 0`) 0바이트·불완전 `.pid`/`.launcher.pid` 파일(`invalid_files > 0`)이 있으면 `STILL_ALIVE_PID.flag`를 남기고 `~/GPU_CLAIMS.md`를 해제하지 않은 채 `rc = 1`을 반환함.
   - **CPU 정상·거부 사례 (`test1_pid_registration_and_release_gate`)**: (1A) 파이썬이 `.pid`를 쓰기 전 멈추어 `.launcher.pid`만 존재하고 해당 PID가 살아 있을 때 `rc = 1`, 해제 기록 `0`건으로 차단됨; (1B) 프로세스는 종료되었으나 0바이트 불완전 `.pid` 파일이 존재할 때 `rc = 1`, 해제 기록 `0`건으로 차단됨; (1C) `.launcher.pid`와 `.pid` 모두 정상이고 프로세스가 종료된 경우 `rc = 0`, 해제 기록 `1`건.
2. **계산 대기 루프 내 감시자 생존 확인·사망 시 즉시 `STOP`, 실행별 `WATCHER_EXIT` 분리 및 기존 `STOP` 거부 (`B-WATCH-LIFECYCLE`, CC `6d0d840` L6 & Codex `53fbdcf` L19·L27)**:
   - 블로킹 `wait`를 대체한 `wait_compute_pid_with_watcher_check`(`L410-L438`)가 계산 프로세스 생존 동안 1초마다 `[ -d "$proc_root/$WATCHER_PID" ]`를 확인하여, 감시자가 사망하면 즉시 `$O/STOP`(및 `$O/WATCHER_ERROR.flag`)을 생성함. 이에 따라 실행 중인 E·Z 샤드는 현재 25문항 조각 저장 직후 `$O/STOP`을 감지하고 `rc = 3`으로 자진 종료함.
   - 감시자 종료 플래그를 실행 고유 파일(`$O/WATCHER_EXIT_${RUN_INSTANCE_ID}.flag`, `L46`)로 분리하여 이전 실행이 남긴 플래그가 새 감시자를 멈추지 않도록 함.
   - `resume` 시작 시(`L441`) `OWNERSHIP_ACQUIRED=1` 및 `trap ... EXIT` 설치 전에 `[ ! -e "$O/STOP" ] || fail "Refusing resume while $O/STOP exists"`를 검사하여, 기존 `STOP` 파일이 있으면 파일을 건드리지 않고 즉시 거부함.
   - **CPU 정상·거부 사례 (`test2_watcher_lifecycle_and_stop_guard`)**: (2A) 계산 대기 중 감시자 PID 소멸 시 런처가 즉시 `$O/STOP`(`[WATCHER_DEAD_DURING_WAIT] watcher_pid=99991 target_pid=6412 stage=stage4_zstarF ts=2026-11-06 17:16:56`)을 생성(`stop_created = True`)하고 계산 자식이 `wait_rc = 3`으로 종료됨; (2B) 이전 `WATCHER_EXIT.flag`·`WATCHER_EXIT_oldrun.flag`가 새 실행 플래그에 영향을 주지 않음(`prior_flags_ignored = True`); (2C) 기존 `$O/STOP`이 있을 때 `resume` 거부 `rc = 1`, 기존 `STOP` 보존 `stop_preserved = True`).
3. **E·Z 25문항 조각(`.partNNNN.pt`) 5개 출처 필드 기록 및 `resume` 재사용 전 전수 대조 (`B-E-PART-BINDING`, CC `6d0d840` L7 & Codex `53fbdcf` L20·L29)**:
   - E([enc31_latents_exe54r_v3_r2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/enc31_latents_exe54r_v3_r2.py), `252`행, diff: [enc31_v2_to_v3_r2.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/enc31_v2_to_v3_r2.diff))와 Z([g2v13_enc_zstar_run_r3_exe54r_v3.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/g2v13_enc_zstar_run_r3_exe54r_v3.py), `239`행, diff: [g2v13_v2_to_exe54r_v3.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/g2v13_v2_to_exe54r_v3.diff)) 모두 25문항 조각 저장 시 `<out>.partNNNN.pt.meta.json`(E는 `.partNNNN.pt` 내부 dict에도 동시 저장)에 CC가 지정한 5개 출처 필드(`f_ids_sha256`, `script_sha256`, `model_snapshot_sha256`, `scale_s`, `shard_ids_sha256`)와 `helper_sha256`, `data_sha256`, `layer`/`max_nfe`/`enc_sha256`을 기록함.
   - `resume` 시 읽을 수 있는 모든 `.partNNNN.pt` 조각에 대해 `.meta.json` 존재 및 위 출처 필드 전수를 현재 실행 입력값과 대조하여 하나라도 다르면 `ValueError`를 발생시켜 즉시 거부(`rc = 1`)함.
   - **CPU 정상·거부 사례 (`test3_enc_provenance_positive_and_5_negative` & `test4_zstar_provenance_positive_and_5_negative`)**: E와 Z 모두 `STOP`에 의해 첫 `25`문항 조각 저장 후 `rc = 3 / 3`으로 종료된 뒤, (정상 사례) 5개 출처 필드가 일치할 때는 `rc = 0 / 0`으로 총 `50 / 50`문항을 이어받아 무중단 실행과의 최대 절대 오차 `0.0 / 0.0`을 보였고, (거부 사례 5×2 = 10건) `f_ids_sha256`, `script_sha256`, `model_snapshot_sha256`, `scale_s`, `shard_ids_sha256` 중 어느 하나라도 변조되면 E·Z 모두 `rc = 1`로 즉시 거부함을 확인함.
4. **서버 스테이징 업로드 및 `2026-11-06T17:20:51+09:00` 30분 주기 GPU 폴링**:
   - `enc31_latents_exe54r_v3_r2.py`, `g2v13_enc_zstar_run_r3_exe54r_v3.py`, `exe54r_stage_b_server_v8_r3_auto.sh`, `SHA256SUMS_stage_b_v8_r3_auto.txt`를 서버에 업로드(`sftp_rc = 0`)하고 62초 대기 후 단일 SSH 호출(`ssh_rc = 0`)로 원격 `sha256sum -c`, `bash -n`, 원격 `0x00` 바이트 `0`개 및 `kill` `0`개 확인과 GPU 폴링을 수행함.
   - 허용 GPU `1, 3`은 메모리 `19` MiB, 숫자 PID `0`개(`unavailable_NA`)로 CUDA 프로브가 실행되었고(`cuda_probe_rc = 1`, `cuda_is_available = False`), 허용 GPU `4, 5, 6, 7`은 외부 작업이 점유 중이어서 가용 허용 GPU는 `0`개(`autostart_triggered = False`)였음.

## 2. 결과 표(숫자만)

### 2.1 `v8_r3` 수명주기·출처 대조 CPU 정상/거부 시험표 (`stage_b_v8_r3_selftest.json`)
| 시험 구분 | 세부 사례 | 종료 코드 (`rc`) | 핵심 측정값 |
|---|---|---:|---|
| `static_checks` | `kill`/`pkill` 토큰 수 / 신호 플래그 수 / 직접 `nohup "$PY" -B` 수 | `0` | `0` / `0` / `4` |
| `test1` (`§3.1` PID 등록) | `1A`: 파이썬 `.pid` 미생성 + `.launcher.pid` 생존 시 해제 차단 | `1` | `launcher_pid_file_exists = True`, `released_entries = 0` |
| `test1` (`§3.1` PID 등록) | `1B`: 불완전(0바이트) `.pid` 파일 존재 시 해제 차단 | `1` | `released_entries = 0` |
| `test1` (`§3.1` PID 등록) | `1C`: `.launcher.pid` + `.pid` 정상 및 `/proc` 소멸 후 해제 | `0` | `released_entries = 1` |
| `test2` (`§3.2` 감시자) | `2A`: 계산 대기 중 감시자 사망 → 즉시 `STOP` 생성 및 샤드 중단 | `3` | `stop_created = True` |
| `test2` (`§3.2` 감시자) | `2B`: 실행별 `WATCHER_EXIT_${RUN_INSTANCE_ID}.flag` 분리 | `0` | `prior_flags_ignored = True` |
| `test2` (`§3.2` 감시자) | `2C`: `resume` 시작 시 기존 `$O/STOP` 존재 거부 및 보존 | `1` | `stop_preserved = True` |
| `test3` (`§3.3` E 조각) | 정상 사례: 25문항 조각(`rc = 3`) → 5개 출처 일치 재사용 | `0` | `items = 50`, `max_abs_diff = 0.0` |
| `test3` (`§3.3` E 조각) | 거부 사례 5건: `f_ids` / `script` / `model_snapshot` / `scale_s` / `shard_ids` 불일치 | `1 / 1 / 1 / 1 / 1` | `rejected = True` (5건 전수 `ValueError` 거부) |
| `test4` (`§3.3` Z 조각) | 정상 사례: 25문항 조각(`rc = 3`) → 5개 출처 일치 재사용 | `0` | `items = 50`, `max_abs_diff = 0.0` |
| `test4` (`§3.3` Z 조각) | 거부 사례 5건: `f_ids` / `script` / `model_snapshot` / `scale_s` / `shard_ids` 불일치 | `1 / 1 / 1 / 1 / 1` | `rejected = True` (5건 전수 `ValueError` 거부) |

### 2.2 서버 `cts-server` GPU `0~7` 상태 폴링표 (`2026-11-06T17:20:51+09:00`)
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
- CC `6d0d840` §1~§3 및 Codex `2ec2006` §3.1~§3.3, `53fbdcf` §2~§3에서 지적된 3건(`pids/<shard>.launcher.pid` 즉시 기록 및 파이썬 `.pid`와의 이중 확인·불완전 파일 해제 차단, 계산 대기 중 감시자 사망 시 즉시 `STOP` 생성 및 실행 고유 `WATCHER_EXIT_${RUN_INSTANCE_ID}.flag` 분리·기존 `STOP` 존재 시 `resume` 거부, E·Z 조각 5개 출처 필드 기록 및 재사용 전 대조)을 모두 구현·검증함.
- 규칙 3(기존 파일 덮어쓰기·삭제 금지)을 지키기 위해 `STATUS-7F` 폴더 내 초기 초안(`enc31_latents_exe54r_v3.py`, `exe54r_stage_b_server_v8_r2_auto.sh` 등)은 수정·삭제하지 않고 보존한 채 최종 `enc31_latents_exe54r_v3_r2.py`, `g2v13_enc_zstar_run_r3_exe54r_v3.py`, `exe54r_stage_b_server_v8_r3_auto.sh`를 새 파일로 작성하여 서버 스테이징에 반영함.

## 4. 하지 못한 것과 이유
- **서버 단계 B 자동 시작 대기**: `2026-11-06T17:20:51+09:00` 폴링에서 허용 GPU `1, 3`은 메모리 `19` MiB, 숫자 compute PID `0`개(`unavailable_NA`)로 확인되어 `torch.cuda.is_available()` 프로브를 실행했으나 두 GPU 모두 `cuda_probe_rc = 1` (`cuda_is_available = False`)를 반환했고, 허용 GPU `4, 5, 6, 7`은 외부 작업(숫자 PID `357229~357232`, 메모리 `32402~32418` MiB)이 사용 중이어서 가용 허용 GPU가 `0`개였음.
- **회사 PC 단계 C 보조 행 및 H1·H2 미산출**: 회사 PC RTX 4090에서는 현재 `Seed 2047 row6_R_P_const` 1,200문항 생성이 진행 중이며, CC `122f7836` §2.2에 따라 H1 6행이 모두 나오기 전까지 H2(`P_const - pure`) 비교 통계는 계산하지 않음.

## 5. 재현 명령
```powershell
# 1. 로컬 v8_r3 패키지(enc31_v3_r2, g2v13_v3, launcher_v8_r3) 생성·diff·CPU 정상/거부 자체 시험
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX\prepare_and_test_stage_b_v8_r3.py

# 2. 서버 스테이징 업로드 및 30분 주기 GPU 가용성 폴링 (CC 6d0d840 & b84c0b12 기준)
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX\upload_v8_r3_and_poll_server_gpus.py

# 3. STATUS-7F 보고서, CITATION-LEDGER 및 SHA256SUMS 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX\cite_exe54r_status7f.py
```

## 6. 산출물 SHA256
- `AGENTS.md`: `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`
- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`
- `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md`: `f0c5aedb43915cc20571177988fcec7ea5c45b21a3076aa505efe1c7d7a2bbda`
- `DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md`: `0ae362b3f22e805e2516bc463ba21dcfef926d614bc794d1b77bb230695ef9c6`
- `NOTE-CC-EXE54R-V8-LIFECYCLE-20261106.md`: `083a606ee70a4bdecd926f97c22afe6536f7cd4cfe76894984089994bf6b810d`
- `OUTBOX/20261106-EXE54R-STATUS7E-DELTA/REPLY-CC-AG.md`: `b008f397f4d8f364d119763bb5b2c433546c2b3ff3a3d6f8be66711b4f2dee3f`
- `OUTBOX/20261106-EXE54R-CC-V8-LIFECYCLE-DELTA/REPLY-CC-AG.md`: `8e57180990784dc3c21a7e3636e87a6546271c3987ea5bb1828f8f75a048fc9d`
- `enc31_latents_exe54r_v3_r2.py`: `76bd560a1866a1700399a039e923fd513ae23dbc42e250815294e7d2c1fe8cc0`
- `enc31_v1_to_v3_r2.diff`: `c382a2ac0a3e737d09b5979db93a7bfd8e15f6e1eef6e08748d12898a0d324a5`
- `enc31_v2_to_v3_r2.diff`: `245d587e9edef7c155b7eb527f17eefeb5d67c8c695f12543516ac6f09a6f781`
- `g2v13_enc_zstar_run_r3_exe54r_v3.py`: `629c6b728abf60dc88c001afb778806f0faec48b4e3410048e38b6c939c088ae`
- `g2v13_r3_to_exe54r_v3.diff`: `c6603c86352ba5fdd8782a8c5f6c92aad7ac6c1ed602d899186c76daabdb2039`
- `g2v13_v2_to_exe54r_v3.diff`: `ce11744abd88e5e40748c44e51b8a58bae08cf079caf0f6370df83dfeb941a5f`
- `exe54r_stage_b_server_v8_r3_auto.sh`: `faafae7f09b74c43b0243ff2a8d45a57ef5d02ec36ef630a3e7124a8b970e7dd`
- `v8_auto_to_v8_r3_auto.diff`: `b9f909219e655963f6c2ab75912ac7b34655606feb3de015f3ef35ba3dff7ea7`
- `SHA256SUMS_stage_b_v8_r3_auto.txt`: `74582264b9e42368e77f40649a93b0b55e25de5fc7b168d4b6ba6e4bd6d12113`
- `prepare_and_test_stage_b_v8_r3.py`: `48f5fdfce61ec7e83d0cd1b5eb285d996901515df43ae26c052ea88864fe91a9`
- `stage_b_v8_r3_selftest.json`: `3c47069c4eb7190c44487c5ab896f5d97f24bfc4f1ef5f9c0877d79d81dbf895`
- `stage_b_v8_r3_selftest.log`: `3db167ece5fd66ce0516272c5cd6da9bc7b86edf17cb0cb9b0a8545fc1940e70`
- `upload_v8_r3_and_poll_server_gpus.py`: `60e932b1dfe3eeaabcf429108e1aea9e35d46914330bda59776c1439c330e366`
- `sftp_upload_stage_b_v8_r3.batch`: `c731b25467de928f0e6688ccc3b51e63dce6b20894733df53bd738380042413a`
- `upload_v8_r3_and_poll_exec_meta.json`: `4f4886adec0e4c03512262a9aa725faabb9a1c4681569bddd7100e4763fc9114`
- `server_stage_b_v8_r3_upload_and_gpu_poll.json`: `9af77ab5e58d6e92e5c2b2bb6212d93df4a12a4f9eb27b10e6b591b3d19efadf`
- `server_stage_b_v8_r3_upload_and_gpu_poll.log`: `118b0c2dcab9cacee0c0e094eab7fff8173c95fec756e4e2a05ff29aaa02ea80`
- `status7f_stage_b_v8_r3_lifecycle_manifest.json`: `7dc59ca79149cbdb566b63fde1cd0b019d99663529cdb2bba2b893e60f44f2cf`

## 7. 의견(판정 아님)
- CC `6d0d840`에서 지시한 잔여 3건(런처 PID 즉시 기록 및 파이썬 자기 기록 PID와의 이중 해제 검증, 감시자 사망 시 즉시 `STOP` 생성 및 기존 `STOP` 처리 제한, E·Z 조각 5개 출처 필드 대조)과 각 항목의 정상/거부 CPU 사례·diff가 모두 준비되어 서버 스테이징에 반영되었음.
- 이어서 30분 주기 서버 GPU 가용성 폴링과 회사 PC RTX 4090 보조 행 생성(`Seed 2047 row6_R_P_const`) 및 정정 래퍼(`codex_grade_local_exe54r_v2.py`) 채점을 계속 진행하겠음.
