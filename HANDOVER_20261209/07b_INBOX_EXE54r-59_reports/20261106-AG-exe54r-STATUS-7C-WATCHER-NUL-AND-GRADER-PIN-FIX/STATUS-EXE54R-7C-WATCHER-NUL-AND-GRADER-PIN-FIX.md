# STATUS-EXE54R-7C — 채점 래퍼 F SHA 고정값 정정(`v2`) 및 서버 단계 B 감시 스크립트 NUL·종료 순서 수리(`v6`) 보고

## 0. 한 줄 요약
- CC 부기 `a1724e38`([NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md](file:///D:/AI/CTS_file/INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md)) 및 Codex 감사 `1647dc9`·`4d84903` 지적 사항을 반영하여, (1) 로컬 채점 래퍼 사본 [codex_grade_local_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/codex_grade_local_exe54r_v2.py)에서 등록된 `F_ids.json` 파일 SHA256(`5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`)만 정정하고 CPU 양성(`1`건)·음성(`1`건) 시험을 마쳤으며, (2) 서버 단계 B 런처 [exe54r_stage_b_server_v6_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/exe54r_stage_b_server_v6_auto.sh)에서 물리적 `0x00` NUL 바이트를 `0`개로 제거하고 텍스트 이스케이프(`tr '\000' ' '` `1`곳, `nul_sep = "\x00"` `1`곳), 감시 루프 내부 `$BASHPID` 자기 제외, 소유 Python 자식 PID 기록(`owned_python_pids.list`) 및 종료 순서(Python 자식 먼저 → 셸 wrapper 나중 `SIGTERM`, 최대 `30`초 종료 확인 뒤에만 `~/GPU_CLAIMS.md` 해제)를 구현·검증한 뒤 서버 스테이징 업로드 및 `2026-11-06T15:18:26+09:00` 30분 주기 GPU 폴링(가용 허용 GPU `0`개)을 기록함.

## 1. 수행한 것
1. **로컬 채점 래퍼 F SHA 고정값 정정(`codex_grade_local_exe54r_v2.py`, CC `a1724e38` §1 & Codex `1647dc9` §3.5)**:
   - [codex_grade_local_exe54r.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX/codex_grade_local_exe54r.py)의 L16 `EXPECTED_F_IDS_SHA256` 값(`ce0fc9fe...`)을 등록된 `F_ids.json` 파일 SHA256(`5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`)로만 변경한 새 사본 [codex_grade_local_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/codex_grade_local_exe54r_v2.py)(`100`행, `4506` bytes, `0x00` 바이트 `0`개)와 unified diff [codex_grade_exe54r_v1_to_v2.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/codex_grade_exe54r_v1_to_v2.diff)를 작성함.
   - 잠금 채점기 `s5_eval_grader_v2.py` SHA256 검사(`L41-L43`), `math_train_prompts_5000.jsonl` SHA256 검사(`L45-L48`), `1,200`개 고유 ID 수 검사(`L58-L60`), 지정된 `1,200`개 ID만 로드하는 경계 검사(`L64-L77`)는 그대로 유지함.
   - CPU 자체 시험(`G-PIN` `2`사례): 등록된 `F_ids.json`(`5ef0cb9f...`) 입력 시 `1200`개 ID 정상 수락(`accepted = True`), 다른 SHA 목록(`b08078ed25457350cc52943b62a85a4993a9e8d91603927c224efc7695dd2537`) 입력 시 `ValueError`로 즉시 거부(`accepted = False`)됨을 확인함.
   - 회사 PC RTX 4090에서 진행 중인 `Seed 2047 row6_R_P_const` 생성(`task-121189`)은 중단하지 않고 유지함. 생성 종료 직후 정정 사본(`codex_grade_local_exe54r_v2.py`)으로 채점할 예정이며, 기존 래퍼 호출 실패 기록이 남을 경우 보존하고 즉시 정정 사본으로 재채점함.
2. **서버 단계 B 감시 스크립트 NUL 바이트 제거 및 종료 순서·자기 제외 수리(`exe54r_stage_b_server_v6_auto.sh`, CC `a1724e38` §2 & Codex `1647dc9` §3.3~3.4)**:
   - **물리적 `0x00` 바이트 0개 강제**: [exe54r_stage_b_server_v6_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/exe54r_stage_b_server_v6_auto.sh)(`658`행, `28703` bytes)에서 `/proc/$pid/cmdline` NUL 변환은 `L63` `tr '\000' ' ' < "$cfile"` 텍스트 8진수 이스케이프로(`1`곳), `/proc/[0-9]*/environ` 및 `cmdline` 파싱은 `L273` `nul_sep = "\x00"` Python 16진수 텍스트 이스케이프로(`1`곳) 작성하여 스크립트 파일 내 `0x00` 바이트 개수가 정확히 `0`개임을 로컬 및 서버 양쪽에서 검증함.
   - **감시 루프 내부 `$BASHPID` 자기 제외**: 백그라운드 감시 서브셸(`L327-L355`) 시작 직후 `L328`에서 `WATCHER_SELF_PID=$BASHPID`로 감시 프로세스 자신의 실제 PID를 얻어 `terminate_owned_children "$WATCHER_SELF_PID" "/proc" 30`(`L339`, `L349`)에 전달하고, `terminate_owned_children`(`L92-L185`)에서 `$LAUNCHER_PID`, `$WATCHER_PID`, `$caller_pid`, `$$`, `${BASHPID:-$$}`를 모두 제외함.
   - **소유 Python 자식 PID 직접 기록 및 Python → 셸 wrapper 순서 종료·최대 30초 대기**: `enc31_latents_exe54r.py`(`L375-L383`, `L560-L568`)와 `g2v13_enc_zstar_run_r3.py`(`L425-L434`, `L610-L619`) 실행 서브셸에서 `exec` 직전 `echo "$BASHPID" >> "$O/owned_python_pids.list"` 및 부모 `$!` 기록으로 실제 Python 자식 PID를 기록하고, 셸 wrapper 함수(`run_dev25_deq` `L417`/`L444`, `run_f_deq` `L602`/`L629`)의 PID는 `$O/owned_wrapper_pids.list`에 기록함.
   - **종료 순서 및 `~/GPU_CLAIMS.md` 해제 조건(`L103-L204`)**: `terminate_owned_children`는 (1) `owned_python_pids.list`의 Python 자식들에 먼저 `kill -TERM`을 보내고(`L141-L145`), (2) `owned_wrapper_pids.list` 및 `/proc` 하위 셸 wrapper들에 두 번째로 `kill -TERM`을 보낸 뒤(`L146-L150`), (3) 최대 `30`초 동안 1초 간격으로 모든 대상 PID의 `/proc/$p` 소멸 여부를 확인함(`L155-L167`). 만약 `30`초 후에도 살아 있는 소유 자식이 1개라도 남아 있으면 `ORPHAN_REMAINING=1` 및 `$O/ORPHAN_OWNED_CHILD.flag`를 기록하고 `1`을 반환하며(`L179-L183`), `cleanup_and_release_claim`(`L187-L204`)은 `~/GPU_CLAIMS.md`에 `- released_at:`을 기록하지 않고 즉시 실패 종료(`exit 1`)함.
   - **실제 `v6` 스크립트 바이트를 읽는 CPU 자체 시험**:
     - `/proc/*/environ`·`cmdline` NUL 구분 시험(`3`사례): `v6` 파일 바이트에서 추출한 Python 코드가 실제 `0x00` 구분 `environ`/`cmdline` 파일에서 유휴 허용 GPU(`rc = 0`), UUID 충돌(`rc = 1`), 정수 인덱스 충돌(`rc = 1`)을 정확히 구분함.
     - 감시 명령줄·PID 허용/거부 시험(`5`사례): `v6` 파일 바이트에서 추출한 bash 함수(`read_proc_cmdline_spaces`, `is_owned_stage_b_cmd_and_pid`)가 실제 `0x00` 구분 `cmdline` 파일과 `owned_python_pids.list`를 읽어 소유 자식 `2`건을 허용(조상 사슬 유무와 무관하게 `owned_python_pids.list` 등재 시 허용 포함)하고 비소유·타출력경로·비관련 프로세스 `3`건을 거부함.
     - 종료 순서 및 잔여 자식 차단 시험(`python_first_then_wrapper_verified = True`, `orphan_blocks_claim_release_verified = True`): `v6` 파일 바이트의 `terminate_owned_children` 실행 시 신호 전송 로그가 Python 자식(`1020`, `1021`) → 셸 wrapper(`1010`) 순서(`TERM_ORDER_CLEAN rc=0 order=1020 1021 1010`)로 기록되고 감시 자신(`caller=1099`)은 제외되며, 자식이 종료된 경우 `[TERMINATE_OWNED] caller=1099 py_count=2 wrap_count=1 waited_s=0 remaining_alive=0`으로 해제되나 미종료 자식이 남으면 `TERM_ORDER_ORPHAN rc=1 flag_exists=1`(`[ORPHAN_OWNED_CHILD] remaining_pids=1020 after 2s`)로 `ORPHAN_OWNED_CHILD.flag`를 생성하고 클레임 해제를 차단함을 확인함.
3. **서버 스테이징 업로드 및 `2026-11-06T15:18:26+09:00` 30분 주기 GPU 폴링**:
   - `shared/cts_ssh.py`를 통해 `exe54r_stage_b_server_v6_auto.sh`와 `SHA256SUMS_stage_b_v6_auto.txt`를 서버 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/`에 업로드(`sftp_rc = 0`)하고, 62초 대기 후 단일 SSH 호출(`ssh_rc = 0`)로 서버상 `sha256sum -c`, `bash -n`, 원격 파일 `0x00` 바이트 수(`0`개) 검증 및 GPU `0~7` 상태 폴링을 수행함.
   - `2026-11-06T15:18:26+09:00` 기준 허용 GPU(`1, 3, 4, 5, 6, 7`) 6개 모두 외부 작업이 점유 중이어서 가용 허용 GPU 수는 `0`개이며 자동 시작은 트리거되지 않음(`autostart_triggered = False`).

## 2. 결과 표(숫자만)

### 2.1 채점 래퍼 `codex_grade_local_exe54r_v2.py` CPU 양성·음성 시험 결과
| 시험 사례 ID | 입력 문항 순서 파일 SHA256 | 허용 여부 (`accepted`) | 로드된 승인 문항 수 (`authorized_ids_count`) |
|---|---|---:|---:|
| `registered_F_ids_json_5ef0cb9f` | `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21` | `True` | `1200` |
| `wrong_sha_order_file` | `b08078ed25457350cc52943b62a85a4993a9e8d91603927c224efc7695dd2537` | `False` | `0` |

### 2.2 `exe54r_stage_b_server_v6_auto.sh` 실제 스크립트 바이트 기반 CPU 자체 시험 요약
| 시험 구분 | 사례 수 | 수락/거부 또는 확인 지표 | 수치 |
|---|---:|---|---:|
| 스크립트 물리적 `0x00` NUL 바이트 검사 | `658`행 | 로컬 및 서버 `0x00` 바이트 수 | `0` / `0` |
| 텍스트 이스케이프 토큰 검사 | `28703`B | `tr '\000' ' '` 수 / `nul_sep = "\x00"` 수 | `1` / `1` |
| `/proc/*/environ`·`cmdline` NUL 바이트 파싱 | `3` | 유휴 `rc` / UUID 충돌 `rc` / 인덱스 충돌 `rc` | `0` / `1` / `1` |
| 감시 루프 `cmdline`·`owned_python_pids.list` 판별 | `5` | 소유 허용 수 / 비소유·외부 거부 수 | `2` / `3` |
| 종료 순서(`Python → wrapper`) 및 클레임 해제 | `2` | 순서 검증 / 미종료 자식 클레임 해제 차단 검증 | `True` / `True` |

### 2.3 서버 `cts-server` GPU `0~7` 상태 폴링표 (`2026-11-06T15:18:26+09:00`)
| GPU index | GPU UUID | PCI bus ID | 정책 허용 (`allowed`) | 사용 메모리 (MiB) | 전체 메모리 (MiB) | compute-apps 수 | `/proc/*/environ` 매칭 수 | 가용 판정 (`eligible`) |
|---:|---|---|---|---:|---:|---:|---:|---|
| `0` | `GPU-71be98b0-6b81-9257-c622-97dc97d46480` | `00000000:6F:00.0` | `False` | `30` | `49140` | `1` | `0` | `False` |
| `1` | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `00000000:72:00.0` | `True` | `19` | `49140` | `1` | `0` | `False` |
| `2` | `GPU-c81311d8-d210-3857-843e-bb38d24771e1` | `00000000:76:00.0` | `False` | `19` | `49140` | `1` | `0` | `False` |
| `3` | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `00000000:77:00.0` | `True` | `19` | `49140` | `1` | `0` | `False` |
| `4` | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | `00000000:D1:00.0` | `True` | `32402` | `49140` | `1` | `146` | `False` |
| `5` | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `00000000:D2:00.0` | `True` | `32418` | `49140` | `1` | `146` | `False` |
| `6` | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `00000000:D5:00.0` | `True` | `32418` | `49140` | `1` | `146` | `False` |
| `7` | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `00000000:D6:00.0` | `True` | `32402` | `49140` | `1` | `146` | `False` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
- 직전 `STATUS-7B`의 [codex_grade_local_exe54r.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX/codex_grade_local_exe54r.py) L16 `EXPECTED_F_IDS_SHA256`(`ce0fc9fe...`) 불일치 및 [exe54r_stage_b_server_v5_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX/exe54r_stage_b_server_v5_auto.sh) L179·L181·L239의 물리적 `0x00` 바이트 3개와 감시 종료 순서 문제는 본 보고의 [codex_grade_local_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/codex_grade_local_exe54r_v2.py) 및 [exe54r_stage_b_server_v6_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/exe54r_stage_b_server_v6_auto.sh)에서 모두 수리되었으며, 기존 파일은 규칙 3에 따라 수정하지 않고 보존함.
- 현재 회사 PC RTX 4090에서 실행 중인 `task-121189`([run_and_grade_seed2047_pconst_f1200_r1.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200/run_and_grade_seed2047_pconst_f1200_r1.py))는 생성 종료 후 내부 2단계에서 구 래퍼(`codex_grade_local_exe54r.py`)를 호출하도록 작성되어 있어 해당 호출은 `EXPECTED_F_IDS_SHA256` 불일치로 종료될 예정임. CC `a1724e38` §1 지시에 따라 생성 중인 프로세스는 중단하지 않고, 생성 종료 직후 해당 실패 로그를 보존한 채 정정 사본([codex_grade_local_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200/codex_grade_local_exe54r_v2.py))으로 즉시 채점함.

## 4. 하지 못한 것과 이유
- **서버 단계 B 자동 시작 대기**: `2026-11-06T15:18:26+09:00` 폴링 시점에 허용 GPU(`1, 3, 4, 5, 6, 7`) 6개 모두 외부 작업이 점유 중이어서(가용 `0`개) 단계 B를 시작하지 못함. 30분 주기 폴링을 계속 수행하여 가용 허용 GPU가 생기는 즉시 `exe54r_stage_b_server_v6_auto.sh`로 자동 시작함.
- **회사 PC 단계 C `Z_matched` / `Z_shuffled` 6행 및 H2 비교 통계 미산출**: 서버 단계 B의 `encF.pt`·`zstarF.pt` 산출 전이므로 `Z_matched`·`Z_shuffled` 6행은 대기 중이며, CC `122f783` §2.2에 따라 H1 6행이 모두 나오기 전까지 H2(`P_const - pure`) 비교 통계는 계산하지 않음.

## 5. 재현 명령
```powershell
# 1. 로컬 v6 런처 및 v2 채점 래퍼 생성·diff·CPU 자체 시험
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX\prepare_and_test_stage_b_v6.py

# 2. 서버 스테이징 업로드 및 30분 주기 GPU 가용성 폴링
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX\upload_v6_and_poll_server_gpus.py

# 3. STATUS-7C 보고서 및 CITATION-LEDGER 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX\cite_exe54r_status7c.py
```

## 6. 산출물 SHA256
- `AGENTS.md`: `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`
- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`
- `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md`: `f0c5aedb43915cc20571177988fcec7ea5c45b21a3076aa505efe1c7d7a2bbda`
- `NOTE-CC-EXE54R-RESUME-FIX-BEFORE-AUTOSTART-20261106.md`: `c5855112835b3387a968be7cc051399a7b68ac52ac8b6c1d1b9816d202920546`
- `NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md`: `d1da43a485f971806a1040fa9c701327d541063f1bc800ab2f2283e5cf1bd7f5`
- `OUTBOX/20261106-EXE54R-STATUS7B-DELTA/REPLY-CC-AG.md`: `99562b1ab5cdd10bd5a88558ba620ced07245414de0bf07315b7ffc993c69978`
- `OUTBOX/20261106-EXE54R-CC-GRADER-WATCH-DELTA/REPLY-CC-AG.md`: `2b988bb7bd91c89d4924cdb4e56a7d6e26e32e7baaec4730631ca262ff1c377c`
- `exe54r_stage_b_server_v6_auto.sh`: `ca6eb1792662496fde2de553fa287163c1e54ab33857ce979cfb8a66b386e9dc`
- `v5_auto_to_v6_auto.diff`: `12bf117368f8e6dddec0a68c9f41c617bde6e1f9b95c06753de1c7f45e9f919d`
- `SHA256SUMS_stage_b_v6_auto.txt`: `83862af92ff08174a490a70138f3acf50608bfd736b1faa978a0b75d1f0e0cba`
- `codex_grade_local_exe54r_v2.py`: `30c8dac0f3f02da869b177473ef4a3764fc63eb1a8d2299d4644d9d71d33c5ca`
- `codex_grade_exe54r_v1_to_v2.diff`: `4c1fe75b9747b8919c232b1aa7dc04a1306eb2a48490d933a5f64c0224361609`
- `prepare_and_test_stage_b_v6.py`: `ef73acd8c812de31108373abe3a6497c5e588fa73729a11e73b30dc2675be774`
- `stage_b_v6_and_grader_v2_selftest.json`: `3725d8d42f8d9a2a80a5b20acfeabcc32c5e22840a9656c664c42f6a20237d22`
- `stage_b_v6_and_grader_v2_selftest.log`: `1d69a25c3adc9617d10bb00ee8b7cba99e544f18258482e7e053a530a65ea4fd`
- `upload_v6_and_poll_server_gpus.py`: `701c3d6cb4d6efe6efd9561d51a794c8158ccf99bf61563b9cf934cf3a93d71c`
- `sftp_upload_stage_b_v6.batch`: `ce83952b44498f538f2f681e4f52262cf7b0491d79e07d8290941cb4719390d5`
- `upload_and_poll_exec_meta.json`: `b9d15d2f0f40a5c76051bdcecee17d6d26521793ec73135df1e35383252b1a3d`
- `server_stage_b_v6_upload_and_gpu_poll.json`: `77a5611daa873fe8e96098972cbc57b5900a434aca9d12cfba1952006a347795`
- `server_stage_b_v6_upload_and_gpu_poll.log`: `c667aaaefedc77fbcdc1cfcafc37d37492a49e2895353f71da4d17c0c3f3e4df`
- `status7c_watcher_nul_and_grader_pin_manifest.json`: `a833895719f18a018c16fa59f0784b5f4987673a9010705ba45021662201d401`

## 7. 의견(판정 아님)
- CC `a1724e38` 및 Codex `1647dc9`·`4d84903`에서 요구된 채점 래퍼 F 고정값 정정(`v2`)과 서버 단계 B 감시 스크립트(`v6`)의 물리적 NUL 바이트 제거·자기 제외·종료 순서·클레임 해제 보호가 모두 구현 및 검증되어 서버 스테이징에 반영되었음.
- 이어서 30분 주기로 서버 GPU 가용성을 계속 감시하는 동시에, 회사 PC RTX 4090에서 진행 중인 `Seed 2047 row6_R_P_const` 생성이 끝나는 대로 `codex_grade_local_exe54r_v2.py`로 채점하고 다음 보조 행(`Seed 2049 row6_R_P_const`)을 연속 실행하겠음.
