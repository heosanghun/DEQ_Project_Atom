# STATUS-EXE54R-7D — 서버 단계 B 감시 스크립트 잔여 3건(소유 확인 후 종료·fresh 거부 무동작·`[N/A]` 유휴 판정) 보완(`v7_r3`) 및 30분 주기 GPU 폴링 보고

## 0. 한 줄 요약
- CC 부기 `598f3d9`([NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md](file:///D:/AI/CTS_file/INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md)) 및 Codex 감사 `17f0381`·`5411b82` 지적 사항 3건을 반영하여, [exe54r_stage_b_server_v7_r3_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX/exe54r_stage_b_server_v7_r3_auto.sh)(`832`행, `36484` bytes, 물리적 `0x00` 바이트 `0`개)에서 (1) `SIGTERM` 전송 직전 생존·현재 `/proc/<pid>/cmdline` 내 이번 출력 폴더 경로·이번 런처 부모 사슬 3조건 재확인 및 미충족 시 신호 생략 로그 기록(재부모화된 소유 자식은 신호 생략 후 잔여 확인·클레임 해제 차단과 연결), (2) `fresh` 모드 기존 출력 폴더 거부 시 `EXIT` 트랩 설치 전 즉시 종료하여 종료 처리 함수 미호출·등록부 무변경 보장, (3) `nvidia-smi` `[N/A]` 응답을 `'프로세스 정보 확인 불가'`(`unavailable_NA`, 숫자 PID `0`개)로 기록하고 메모리 `1024` MiB 미만 및 해당 UUID의 `torch.cuda.is_available()` 검사로 유휴 판정하도록 수정·검증한 뒤, 서버 업로드 및 `2026-11-06T15:58:00+09:00` 폴링(GPU `1, 3` 실제 CUDA 프로브 `2`건 수행, `cuda_is_available = False`, 가용 허용 GPU `0`개)을 기록함.

## 1. 수행한 것
1. **§3.3 소유 확인 후 종료 및 재부모화 소유 자식 잔여 보호(`exe54r_stage_b_server_v7_r3_auto.sh` L104-L285, CC `598f3d9` L5 & Codex `5411b82` L25-L27)**:
   - `verify_term_preconditions_cc_l5`(`L104-L129`) 함수를 두어, 기록된 PID(`owned_python_pids.list`, `owned_wrapper_pids.list`) 수집 시(`L150`, `L182`)와 `kill -TERM` 호출 직전(`L226`, `L236`) 두 번에 걸쳐 (a) `/proc/$pid` 디렉터리 존재(생존), (b) `/proc/$pid/cmdline` 내 이번 실행 출력 폴더 경로(`$O/`) 포함, (c) `/proc/*/status` 부모 사슬 내 이번 `$LAUNCHER_PID` 존재의 3가지 조건을 모두 재확인함. 하나라도 아니면 `SIGTERM`을 보내지 않고 `[SKIP_TERM]` 로그를 남김.
   - 또한 Codex `5411b82` L27 지침에 따라, 부모 사슬에서 `$LAUNCHER_PID`가 빠져 `SIGTERM`을 생략한 PID라도 현재 살아 있고 `/proc/$pid/cmdline`에 `$O/`가 있으며 `/proc/$pid/environ`에 이번 실행의 `CTS_STAGE_B_RUN_ID=$RUN_INSTANCE_ID`가 들어 있는 진짜 재부모화 소유 자식인 경우(`L158-L167`, `L189-L198`), `[SKIP_TERM_REPARENTED_OWNED]`를 기록함과 동시에 `all_owned_to_wait` 대기 목록에 포함하여 30초 후에도 살아 있으면 `$O/ORPHAN_OWNED_CHILD.flag`를 쓰고 `~/GPU_CLAIMS.md` 해제를 차단하며 실패 종료(`rc = 1`)하도록 연결함. 반면 다른 작업이나 이전 실행의 재사용 PID는 `SIGTERM`도 보내지 않고 `all_owned_to_wait`에도 넣지 않음.
   - CPU 자체 시험(`sec33` 2사례): (사례 A) 소유 Python(`1020`)·wrapper(`1010`)와 비소유/타경로/소멸 PID `4`개(`7201, 7202, 7203, 7204`)가 섞인 목록에서 오직 `1020 → 1010` 순서(`1020 1010`)로만 신호를 보내고 비소유 4건은 신호 없이 건너뛰어 `rc = 0`으로 해제됨을 확인함. (사례 B) 재부모화된 소유 자식(`1025`, `PPid=1`)은 신호를 `0`회 보내고 `[SKIP_TERM_REPARENTED_OWNED]`로 기록한 뒤, 잔여 생존이 확인되어 클레임 해제를 차단(`reparented_owned_blocks_claim_release = True`, `rc = 1`)함을 확인함.
2. **§3.4 `fresh` 거부 시 종료 처리 함수 미호출 및 무간섭 보장(`exe54r_stage_b_server_v7_r3_auto.sh` L290-L333, CC `598f3d9` L6 & Codex `5411b82` L29)**:
   - 출력 폴더 `$O` 검사(`L291`) 및 `fresh` 모드 기존 폴더 존재 여부 검사·생성(`L316-L322`)을 `trap 'cleanup_and_release_claim ...' EXIT` 설치(`L326`)보다 먼저 수행함. 따라서 `fresh` 실행이 기존 출력 폴더 때문에 거부되면 `EXIT` 트랩 자체가 등록되지 않은 상태에서 즉시 종료되어 `cleanup_and_release_claim`과 `terminate_owned_children`를 아예 호출하지 않으며 기존 폴더와 `~/GPU_CLAIMS.md`를 전혀 건드리지 않음.
   - CPU 자체 시험(`sec34` 양성·음성 2사례): 기존 폴더가 있는 상태에서 `fresh` 실행 시 `rc = 1`로 거부되고 `cleanup_and_release_claim` 호출 여부 `False`, 기존 폴더 파일 무변경 `True`, 등록부 해시 무변경 `True`를 확인함. 새 폴더로 `fresh` 실행 시에는 `rc = 0`, `OWNERSHIP_ACQUIRED = 1`로 정상 진입함을 확인함.
3. **§3.5 `[N/A]` 프로세스 정보 처리 및 유휴 판정 기준 갱신(`exe54r_stage_b_server_v7_r3_auto.sh` L342-L398 & `upload_v7_r2_and_poll_server_gpus.py`, CC `598f3d9` L7 & Codex `5411b82` L31-L33)**:
   - `nvidia-smi --query-compute-apps` 출력이 `[N/A]`인 경우 외부 프로세스 1개로 세지 않고 `numeric_compute_pids_count = 0`, `process_info_status = "unavailable_NA"`(`"프로세스 정보 확인 불가"`)로 분리 기록함.
   - 허용 GPU(`1, 3, 4, 5, 6, 7`)에서 숫자 compute PID가 `0`개이고 `/proc/*/environ` 충돌이 `0`건이면(`unavailable_NA` 포함), 메모리 `1024` MiB(`1` GiB) 미만 여부와 해당 UUID의 `torch.cuda.is_available()` 실측(`cuda_probe_executed = True`) 두 가지로 유휴 가용성을 판정함. 미검사 GPU는 `cuda_probe_executed = False`, `cuda_is_available = None`으로 기록하여 실측 실패와 구분함.
   - CPU 자체 시험(`sec35` `3`사례): (1) `[N/A]` + `19` MiB + `CUDA True` → 가용 수락(`rc = 0`), (2) `[N/A]` + `19` MiB + `CUDA False` → 비가용 거부(`rc = 1`), (3) 숫자 PID `357229` + `32402` MiB → 외부 점유 거부(`rc = 1`).
4. **서버 스테이징 업로드 및 `2026-11-06T15:58:00+09:00` 30분 주기 GPU 폴링**:
   - `exe54r_stage_b_server_v7_r3_auto.sh` 및 `SHA256SUMS_stage_b_v7_r3_auto.txt`를 서버에 업로드(`sftp_rc = 0`)하고 62초 대기 후 단일 SSH 호출(`ssh_rc = 0`)로 원격 `sha256sum -c`, `bash -n`, 원격 `0x00` 바이트 `0`개 확인 및 새 기준 GPU 폴링을 수행함.
   - 폴링 결과: 허용 GPU 중 GPU `1, 3`은 메모리 각 `19` MiB, 숫자 compute PID `0`개, `process_info_status = "unavailable_NA"`, `/proc/*/environ` 매칭 `0`건이어서 실제로 `torch.cuda.is_available()` 프로브가 수행되었으나(`cuda_probe_executed = True`), 두 GPU 모두 실측 `cuda_is_available = False`로 나와 가용 조건을 충족하지 못함. 허용 GPU `4, 5, 6, 7`은 각 숫자 compute PID `1`개(`357229~357232`) 및 메모리 `32402~32418` MiB 사용 중이어서 CUDA 프로브 미수행(`cuda_probe_executed = False`, `cuda_is_available = None`) 상태로 비가용 처리됨. 따라서 전체 가용 허용 GPU 수는 `0`개이며 자동 시작은 트리거되지 않음(`autostart_triggered = False`).

## 2. 결과 표(숫자만)

### 2.1 `exe54r_stage_b_server_v7_r3_auto.sh` CC `598f3d9` 3대 항목 CPU 자체 시험 결과
| 항목 | 사례 구분 | 입력/조건 요약 | 종료 코드 (`rc`) | 핵심 검증 지표 |
|---|---|---|---:|---|
| §3.3 종료 직전 소유 확인 | 정상 (`sec33_A`) | 소유 `1020(py), 1010(wrap)` + 비소유/타경로/소멸 `4`건 | `0` | 신호 순서 `1020 1010`, 비소유 `4`건 신호 생략 |
| §3.3 재부모화 소유 잔여 | 거부 (`sec33_B`) | 재부모화 소유 `1025(PPid=1)` + 비소유 `7201, 7202` | `1` | 신호 전송 `0`회, 클레임 해제 차단 `True` |
| §3.4 `fresh` 폴더 검사 | 거부 (`sec34_neg`) | 이미 존재하는 `$O`로 `fresh` 실행 | `1` | `cleanup` 호출 `False`, 폴더·클레임 무변경 `True` |
| §3.4 `fresh` 폴더 검사 | 정상 (`sec34_pos`) | 새 폴더 `$O`로 `fresh` 실행 | `0` | `OWNERSHIP_ACQUIRED = 1` |
| §3.5 `[N/A]` 및 유휴 판정 | 정상 (`sec35_0`) | `[N/A]`, `19` MiB, `CUDA = True` | `0` | 가용 수락 (`CLAIMED_INDICES_CSV=1`) |
| §3.5 `[N/A]` 및 유휴 판정 | 거부 (`sec35_1`) | `[N/A]`, `19` MiB, `CUDA = False` | `1` | CUDA 사용 불가로 비가용 거부 |
| §3.5 `[N/A]` 및 유휴 판정 | 거부 (`sec35_2`) | 숫자 PID `357229`, `32402` MiB | `1` | 외부 프로세스·메모리 점유로 거부 |

### 2.2 서버 `cts-server` GPU `0~7` 상태 폴링표 (`2026-11-06T15:58:00+09:00`, CC `598f3d9` L7 기준)
| GPU index | GPU UUID | 정책 허용 (`allowed`) | 사용 메모리 (MiB) | 숫자 compute PID 수 | `[N/A]` 행 수 | 프로세스 정보 상태 (`process_info_status`) | `/proc/*/environ` 매칭 수 (고유 PID) | CUDA 프로브 실행 (`cuda_probe_executed`) | 실측 `cuda_is_available` | 가용 판정 (`eligible`) |
|---:|---|---|---:|---:|---:|---|---:|---|---|---|
| `0` | `GPU-71be98b0-6b81-9257-c622-97dc97d46480` | `False` | `30` | `0` | `1` | `unavailable_NA` | `0` (`0`) | `False` | `None` | `False` |
| `1` | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `True` | `19` | `0` | `1` | `unavailable_NA` | `0` (`0`) | `True` | `False` | `False` |
| `2` | `GPU-c81311d8-d210-3857-843e-bb38d24771e1` | `False` | `19` | `0` | `1` | `unavailable_NA` | `0` (`0`) | `False` | `None` | `False` |
| `3` | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `True` | `19` | `0` | `1` | `unavailable_NA` | `0` (`0`) | `True` | `False` | `False` |
| `4` | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | `True` | `32402` | `1` | `0` | `numeric_pids_present` | `146` (`146`) | `False` | `None` | `False` |
| `5` | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `True` | `32418` | `1` | `0` | `numeric_pids_present` | `146` (`146`) | `False` | `None` | `False` |
| `6` | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `True` | `32418` | `1` | `0` | `numeric_pids_present` | `146` (`146`) | `False` | `None` | `False` |
| `7` | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `True` | `32402` | `1` | `0` | `numeric_pids_present` | `146` (`146`) | `False` | `None` | `False` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
- Codex `17f0381` §3.3(`B-WATCH-OWNERSHIP`), §3.4(`B-FRESH-CLEANUP`), §3.5(`POLL-NA`) 및 §3.6(과거 CC 커밋 40자 전체 해시 표기) 지적 사항을 모두 반영함.
- 본 폴더 내 `exe54r_stage_b_server_v7_auto.sh` 및 `exe54r_stage_b_server_v7_r2_auto.sh`는 로컬 자체 시험 과정에서 생성된 중간 초안이며(규칙 3에 따라 삭제·덮어쓰기 없이 보존하고 `SHA256SUMS.txt`에 모두 등록함), 최종 검증 및 서버 스테이징에 업로드된 정본은 [exe54r_stage_b_server_v7_r3_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX/exe54r_stage_b_server_v7_r3_auto.sh)임.

## 4. 하지 못한 것과 이유
- **서버 단계 B 자동 시작 대기**: `2026-11-06T15:58:00+09:00` 폴링에서 허용 GPU `1, 3`은 메모리 `19` MiB 미만 및 숫자 compute PID `0`개(`unavailable_NA`)로 확인되어 `torch.cuda.is_available()` 실측 프로브를 실행했으나 두 GPU 모두 `cuda_is_available = False`를 반환했고, 허용 GPU `4, 5, 6, 7`은 외부 작업(숫자 PID `357229~357232`, 메모리 `32402~32418` MiB)이 사용 중이어서 가용 허용 GPU가 `0`개였음. 30분 주기 폴링을 계속 유지함.
- **회사 PC 단계 C `Z_matched` / `Z_shuffled` 6행 및 H2 비교 통계 미산출**: 서버 단계 B 산출물 대기 중이며, CC `122f7836` §2.2에 따라 H1 6행이 모두 나오기 전까지 H2(`P_const - pure`) 비교 통계는 계산하지 않음.

## 5. 재현 명령
```powershell
# 1. 로컬 v7_r3 런처 생성·diff·CC 598f3d9 3대 항목 CPU 자체 시험
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX\prepare_and_test_stage_b_v7_r2.py

# 2. 서버 스테이징 업로드 및 30분 주기 GPU 가용성 폴링 (CC 598f3d9 L7 기준)
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX\upload_v7_r2_and_poll_server_gpus.py

# 3. STATUS-7D 보고서, CITATION-LEDGER 및 SHA256SUMS 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX\cite_exe54r_status7d.py
```

## 6. 산출물 SHA256
- `AGENTS.md`: `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`
- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`
- `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md`: `f0c5aedb43915cc20571177988fcec7ea5c45b21a3076aa505efe1c7d7a2bbda`
- `NOTE-CC-EXE54R-RESUME-FIX-BEFORE-AUTOSTART-20261106.md`: `c5855112835b3387a968be7cc051399a7b68ac52ac8b6c1d1b9816d202920546`
- `NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md`: `d1da43a485f971806a1040fa9c701327d541063f1bc800ab2f2283e5cf1bd7f5`
- `NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md`: `3a18265aaf5547c4112e34333174c5e076340f5ea88f459d3e15242c1ab8ce3f`
- `OUTBOX/20261106-EXE54R-STATUS7C-DELTA/REPLY-CC-AG.md`: `e4a80233be5b4460e8ca42d09857a02dfddcfd6b03fb3c7dd66eff491f420d25`
- `OUTBOX/20261106-EXE54R-CC-WATCHER-OWNERSHIP-DELTA/REPLY-CC-AG.md`: `0fa4d6b10f5849437382d3d6e4c2be90d33e1b30fb7a1b94436e0b4a3f2fea52`
- `exe54r_stage_b_server_v7_r3_auto.sh`: `8c20052dfdd2d3369a7e6c2f2992c31d31bec291692e836e1e3c13435493755e`
- `v6_auto_to_v7_r3_auto.diff`: `229356568b1b6dc9fc0c017ad956b1e76009c5a59b5a4a249ff8a23c27da2c8b`
- `SHA256SUMS_stage_b_v7_r3_auto.txt`: `0e902bacfd5bbaac8680994f50fd379833daf06a49de8312f704d71370c71d0c`
- `prepare_and_test_stage_b_v7_r2.py`: `95670de0732889d19864d8b5bbba1e81db9507a96abdcbd30a42c1a715ce6d68`
- `stage_b_v7_r2_selftest.json`: `da733a9a5f32bfde8ccf603d60f4dc1b35b89ba1fbc146b75bcd5edf9fecb11d`
- `stage_b_v7_r2_selftest.log`: `9f0a21f4e5c3ccdf41afdaf1caf1db3d18465e5451f15efeb62920ecd2e2956e`
- `upload_v7_r2_and_poll_server_gpus.py`: `43471694d25e0291385f6266573acd7abf9e9aaa74eebc32393fd9132c2b80b1`
- `sftp_upload_stage_b_v7_r2.batch`: `15e1a3506000f88c981780a208858b2b41891277cdebf46768d10f91bb717395`
- `upload_v7_r2_and_poll_exec_meta.json`: `d38d0c844d526d134b6e75c3bfc4d3019907c92d0408f608e3b52b09c9bab1ea`
- `server_stage_b_v7_r2_upload_and_gpu_poll.json`: `b1796f399877740220496c0a86e726529e6b6ac3afd233e35e98326da27d8abd`
- `server_stage_b_v7_r2_upload_and_gpu_poll.log`: `8bb7c12c07d6dd7c26c1fc5ba17f184e5455796fd65f1a77a7f7237935a043f4`
- `status7d_watcher_ownership_and_poll_na_manifest.json`: `68a3ff4323929395797627a0cc23793dcff194cc9c64e3ca2e138fb29461cee6`

## 7. 의견(판정 아님)
- CC `598f3d9` 및 Codex `17f0381`·`5411b82`에서 제시된 종료 직전 3조건 재확인·재부모화 소유 자식 잔여 보호, `fresh` 거부 시 무동작 보장, `[N/A]` 프로세스 정보 처리 및 CUDA 가용성 실측 기준이 `exe54r_stage_b_server_v7_r3_auto.sh`와 폴링 스크립트에 모두 반영·검증되었음.
- 이어서 30분 주기 서버 GPU 폴링과 회사 PC RTX 4090 보조 행 생성(`Seed 2047 row6_R_P_const`) 및 정정 래퍼(`codex_grade_local_exe54r_v2.py`) 채점을 계속 진행하겠음.
