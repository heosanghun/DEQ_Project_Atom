# STATUS-EXE54R-7 — 서버 GPU 1·3 단계 B 실행 시 `[GPU requires reset]`(`No CUDA GPUs are available`) 발생 및 전수 진단 보고

## 0. 한 줄 요약
- CC 지시(`8174d4b`) 및 Codex 감사(`cbae12a`·`d1cbbf1`·`f6b6b03`)의 재개 검증 항목(`B-RESUME-1`·`B-RESUME-2`)과 등록부 규칙을 반영한 `exe54r_stage_b_server_v4_gpu13.sh`(`f0178078bd2a9783…`)를 서버에서 실행했으나, 1단계 `dev25` `E` 추출(`CUDA_VISIBLE_DEVICES=GPU-9410691f-6857-1642-ec7c-7596970e2f48`)이 `rc=1`(`RuntimeError: No CUDA GPUs are available`, `torch._C._cuda_init()`)로 중단되었고, 전수 진단 결과 서버 `nvidia-smi` `0`~`3`번 GPU 4장 모두 `mig.mode.current = [GPU requires reset]`(`cuda_is_available = False`) 상태이며 CUDA 가용 GPU 4장(`4`~`7`번)은 모두 `HRM_repro`가 점유 중이어서 서버 내 유휴 CUDA 가용 GPU가 0장임을 보고합니다.

## 1. 수행한 것
1. **Codex `cbae12a`·`d1cbbf1` 지적 사항 반영 (`exe54r_stage_b_server_v4_gpu13.sh`, `merge_and_manifest_f1200_server_v3.py`)**:
   - `B-RESUME-1` (`cbae12a` §3.1): `MODE=resume`에서 기존 `dev25_repro_server.json`이 존재할 때 `all_criteria_met == True`, 4개 기준(`e_rel_l2_lt_1e3_count`, `z_rel_l2_lt_1e2_count`, `conv_match_count`, `tok_sha_match_count`) == 25, 그리고 `enc_dev25.pt`·`enc_ref`·`zstar_dev25.pt`·`zstar_ref` SHA256 대조를 다시 검증하도록 보강했습니다.
   - `B-RESUME-2` (`cbae12a` §3.2): `MODE=resume`에서 기존 `zstarF_s0.pt`·`zstarF_s1.pt` 재사용 시 기존 `rc_F_s*` 파일을 `0`으로 덮어쓰지 않고 보존하며(없을 경우 600개 키 적재 검증 후 기록), `zstarF.pt`가 이미 존재할 때도 `merge_and_manifest_f1200_server_v3.py --verify_only`로 1200개 키·순서·`.meta.json`·`stage_b_server_manifest.json` 무결성을 대조하도록 보강했습니다.
   - `STATUS-5` 경미 사항 3건(`cbae12a` §3.3 / `d1cbbf1` §3): 디스크 여유 기준을 정확히 `10 GiB = 10737418240` 바이트로 통일했고, 본 매니페스트에 `status5_cpu_check2_log_file_sha256`(`04d4ccd0de8d992511eb9ef23d004a07100e6ba72490fc3450df7c119bd25773`), `status5_cpu_check2_json_sha256`(`643edca0cedc847fe210b881fafb5b332ffab0f8e409b5d4f4525b0782d567f6`), 40자리 커밋 해시 `c514cce48bf7ce9c8d76338048bdf5fac8f28f84`를 명시했습니다.
   - `v3_gpu13_to_v4_gpu13.diff`(`1fcaf38c30a1b60bfdd92c462908f4d160b0dbf0d1e2148e093e6e5ed39e8b20`) 및 `merge_v2_to_v3.diff`(`dd6f4c000ef12de912994e0237e53546642c59e9389d15da076ec26339801fc5`)를 패키지에 동봉했습니다.
2. **CC `8174d4b` (`DECISION-CC-EXE54R-GPU13-CLAIM-RESOLVE-20261106.md`) 반영 및 서버 단계 B 실행**:
   - `2026-11-06 13:43:28`(KST)에 `tmux` `s5_exe40` 안에서 `exe54r_stage_b_server_v4_gpu13.sh fresh`를 기동했습니다.
   - 시작 전 입력 파일 SHA256 대조, 디스크 여유(`96268783616` >= `10737418240`), GPU 1(`00000000:72:00.0`, `19` MiB, 프로세스 `0`) 및 GPU 3(`00000000:77:00.0`, `19` MiB, 프로세스 `0`) 유휴 확인 후, `/home/shoon/GPU_CLAIMS.md`(사전 SHA256 `a2ff150777ad354963b3fd3f65b4afde27cf66cc29c43a6c9d34100120232520`) 끝에 `[CTS_EXE54R]` 항목을 덧붙였고(`claimed_at: 2026-11-06T13:45:05+09:00`, SHA256 `d0b881001cc9c253a6c0e160e56e00af2e5f727154013337d2a114b23bea299b`), 30초 주기 비-CTS 프로세스 감시 루프를 기동했습니다.
   - `2026-11-06 13:45:05`에 GPU 1(`CUDA_VISIBLE_DEVICES=GPU-9410691f-6857-1642-ec7c-7596970e2f48`)에서 `enc31_latents_exe54r.py`(`dev25`)를 시작했으나, `2026-11-06 13:45:56`에 `torch._C._cuda_init()`에서 `RuntimeError: No CUDA GPUs are available` 예외가 발생하며 `rc=1`로 종료되었습니다.
   - 스크립트 `EXIT` 트랩이 즉시 작동하여 `/home/shoon/GPU_CLAIMS.md`의 `[CTS_EXE54R]` 항목 아래에 `- released_at: 2026-11-06T13:45:56+09:00` 한 줄을 덧붙여 해제했습니다(해제 후 SHA256 `a59ad9094fe14dc42d276ed97b9d06ab2cea4bcc12294d6537621cf52b1af724`, 회수 사본 `server_retrieved/GPU_CLAIMS_after_release.md` SHA256 `a59ad9094fe14dc42d276ed97b9d06ab2cea4bcc12294d6537621cf52b1af724`). 기존 `[HRM_repro]` 항목은 수정·삭제하지 않았습니다.
3. **원인 진단 (`diag_tmux_cuda_env.log`, `diag_uuid_visibility.log`, `diag_gpu0123_cuda_rootcause.log`)**:
   - 서버 8개 GPU 전수에 대해 `nvidia-smi --query-gpu=index,uuid,pci.bus_id,compute_mode,mig.mode.current,persistence_mode,temperature.gpu,pstate,memory.used`와 UUID별 `CUDA_VISIBLE_DEVICES=<UUID>` `torch.cuda.is_available()` 및 정수 인덱스(`CUDA_VISIBLE_DEVICES=0,1,2`) 매핑을 읽기 전용으로 점검했습니다.

## 2. 결과 표(숫자만)

### 표 1: `exe54r_stage_b_server_v4_gpu13.sh fresh` 실행 및 `~/GPU_CLAIMS.md` 이력

| 항목 | 값 |
|---|---|
| 실행 모드 (`mode`) | `fresh` |
| 시작 시각 (`start_time_kst`) | `2026-11-06 13:43:28` |
| 스크립트 SHA256 (`launcher_sha256`) | `f0178078bd2a9783dbb99eea77970e6f28b79f5886745d61420f56bcc563e509` |
| 디스크 가용 바이트 (`disk_avail_bytes`) | 96268783616 |
| 디스크 최소 요구 바이트 (`disk_min_required_bytes`) | 10737418240 |
| 등록 전 `~/GPU_CLAIMS.md` SHA256 | `a2ff150777ad354963b3fd3f65b4afde27cf66cc29c43a6c9d34100120232520` |
| 등록 시각 (`claimed_at`) | `2026-11-06T13:45:05+09:00` |
| 등록 직후 `~/GPU_CLAIMS.md` SHA256 | `d0b881001cc9c253a6c0e160e56e00af2e5f727154013337d2a114b23bea299b` |
| `dev25_E` 대상 UUID | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` |
| `dev25_E` 시작 시각 | `2026-11-06 13:45:05` |
| `dev25_E` 종료 시각 | `2026-11-06 13:45:56` |
| `dev25_E` 종료 코드 (`rc`) | 1 |
| 해제 시각 (`released_at`) | `2026-11-06T13:45:56+09:00` |
| 해제 직후 `~/GPU_CLAIMS.md` SHA256 | `a59ad9094fe14dc42d276ed97b9d06ab2cea4bcc12294d6537621cf52b1af724` |
| 회수된 `GPU_CLAIMS_after_release.md` SHA256 | `a59ad9094fe14dc42d276ed97b9d06ab2cea4bcc12294d6537621cf52b1af724` |
| 회수된 `stage_b_v4_master.log` 줄 수 | 59 |
| 회수된 `enc_dev25.log` 줄 수 | 26 |

### 표 2: 서버 8개 GPU 전수 `nvidia-smi` 상태 및 UUID별 CUDA 가시성 (`diag_gpu0123_cuda_rootcause.log`)

| `nvidia-smi` index | UUID | PCI Bus ID | `mig.mode.current` | 온도 (°C) | P-State | 메모리 (MiB) | `CUDA_VISIBLE_DEVICES=<UUID>` `torch.cuda.is_available()` | `get_device_properties(0).uuid` |
|---|---|---|---|---|---|---|---|---|
| 0 | `GPU-71be98b0-6b81-9257-c622-97dc97d46480` | `00000000:6F:00.0` | `[GPU requires reset]` | 28 | `P8` | 30 | `False` | `NONE` |
| 1 | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `00000000:72:00.0` | `[GPU requires reset]` | 29 | `P8` | 19 | `False` | `NONE` |
| 2 | `GPU-c81311d8-d210-3857-843e-bb38d24771e1` | `00000000:76:00.0` | `[GPU requires reset]` | 32 | `P8` | 19 | `False` | `NONE` |
| 3 | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `00000000:77:00.0` | `[GPU requires reset]` | 31 | `P8` | 19 | `False` | `NONE` |
| 4 | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | `00000000:D1:00.0` | `[N/A]` | 70 | `P2` | 32402 | `True` | `e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` |
| 5 | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `00000000:D2:00.0` | `[N/A]` | 74 | `P2` | 32418 | `True` | `84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` |
| 6 | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `00000000:D5:00.0` | `[N/A]` | 78 | `P2` | 32418 | `True` | `f99bbac4-fb7d-cc1f-3edd-3495951ff44c` |
| 7 | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `00000000:D6:00.0` | `[N/A]` | 78 | `P2` | 32402 | `True` | `0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` |

### 표 3: 정수 인덱스(`CUDA_VISIBLE_DEVICES=0,1,2`) 지정 시 실제 매핑되는 물리 GPU (`diag_uuid_visibility.log`)

| `CUDA_VISIBLE_DEVICES` (정수) | `torch.cuda.is_available()` | 반환된 `get_device_properties(0).uuid` | 실제 대응 `nvidia-smi` index | 현재 점유 프로세스 |
|---|---|---|---|---|
| 0 | `True` | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | 4 | `HRM_repro` (PID 357222) |
| 1 | `True` | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | 5 | `HRM_repro` (PID 357222) |
| 2 | `True` | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | 6 | `HRM_repro` (PID 357222) |

### 표 4: 서버 GPU 집계 요약

| 집계 항목 | 수 |
|---|---|
| 서버 전체 물리 GPU 수 (`total_gpus`) | 8 |
| `[GPU requires reset]` 상태 GPU 수 (`0, 1, 2, 3`번) | 4 |
| CUDA 가용(`cuda_is_available=True`) GPU 수 (`4, 5, 6, 7`번) | 4 |
| `HRM_repro`(PID 357222) 점유 GPU 수 (`4, 5, 6, 7`번) | 4 |
| 현재 서버 내 유휴 CUDA 가용 GPU 수 (`idle_cuda_available_gpu_count`) | 0 |

### 표 5: 최근 서버 접속 기록 (`shared/ssh_log.csv` 마지막 8행, R7-1 준수)

| 시각 | 목적 (`purpose`) | 종료 코드 (`exit_code`) |
|---|---|---|
| `2026-11-06 13:42:14` | `sftp:exe54r_upload_stage_b_v4_gpu13` | 0 |
| `2026-11-06 13:43:20` | `ssh:exe54r_launch_stage_b_v4_gpu13_and_wait_dev25` | 2 |
| `2026-11-06 13:51:45` | `ssh:exe54r_diag_tmux_cuda_env` | 0 |
| `2026-11-06 13:53:09` | `ssh:exe54r_diag_uuid_visibility` | 0 |
| `2026-11-06 13:54:42` | `ssh:exe54r_diag_uuid_visibility_utf8` | 0 |
| `2026-11-06 13:56:22` | `ssh:exe54r_diag_gpu0123_cuda_rootcause` | 0 |
| `2026-11-06 13:58:13` | `sftp:exe54r_sftp_get_v4_logs_and_gpu_claims` | 0 |
| `2026-11-06 14:04:40` | `sftp:exe54r_sftp_get_v4_logs_and_gpu_claims_batch` | 0 |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
1. **서버 `nvidia-smi` `0, 1, 2, 3`번 GPU 전체 `[GPU requires reset]` 및 CUDA 초기화 불가 (`server_retrieved/stage_b_v4_master.log` L31~L58, `server_retrieved/enc_dev25.log` L1~L26, `diag_gpu0123_cuda_rootcause.log`)**:
   - 첫 번째 PCIe 루트 컴플렉스(`00000000:6F:00.0`, `00000000:72:00.0`, `00000000:76:00.0`, `00000000:77:00.0`, 즉 `nvidia-smi` `0, 1, 2, 3`번) 4장 모두가 `nvidia-smi`에서 `mig.mode.current = [GPU requires reset]` 상태이며, `CUDA_VISIBLE_DEVICES`에 각 UUID를 넣으면 `torch.cuda.is_available()`가 `False`를 반환하고 `torch._C._cuda_init()`에서 `RuntimeError: No CUDA GPUs are available`가 발생합니다.
   - 이로 인해 CUDA 드라이버는 두 번째 PCIe 루트 컴플렉스(`00000000:D1:00.0`~`00000000:D6:00.0`, 즉 `nvidia-smi` `4, 5, 6, 7`번) 4장만 CUDA 장치 `0, 1, 2, 3`번으로 열거합니다(표 3). 만약 UUID 대신 정수 `CUDA_VISIBLE_DEVICES=1,3`을 썼다면 `HRM_repro`가 실행 중인 `nvidia-smi` `5, 7`번과 충돌했을 것이나, CC `0a32150`·`d29e254`의 UUID 고정 규칙 덕분에 `HRM_repro` 프로세스에 아무 영향 없이 안전하게 정지했습니다.
   - 참고로 `HRM_repro`의 `torchrun`(PID `357222`) 역시 `/proc/357222/environ` 확인 결과 `4`개 UUID(`GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5, GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a, GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c, GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b`, 즉 `4, 5, 6, 7`번)만 지정해 실행 중입니다.

## 4. 하지 못한 것과 이유
- **서버 단계 B (`dev25` `E`/`Z` 재현 대조 및 `F` 1,200문항 `encF.pt`·`zstarF.pt` 계산)**: 서버의 `nvidia-smi` `0`~`3`번 GPU 4장이 모두 `[GPU requires reset]`(`cuda_is_available=False`) 상태이고, 유일하게 CUDA가 작동하는 `4`~`7`번 GPU 4장은 모두 `HRM_repro`가 사용 중이어서 현재 서버에서 사용할 수 있는 CUDA GPU가 0장이기 때문에 진행하지 못했습니다.
- **서버 GPU 리셋 (`sudo nvidia-smi --gpu-reset`)**: 관리자(`root`) 권한 작업이며 하드웨어/드라이버 상태 변경이므로 임의로 시도하지 않고 멈추어 보고합니다.
- **단계 C (`F` 1,200문항 RTX 4090 평가)**: 단계 B 산출물(`encF.pt`, `zstarF.pt`) 생성 전이므로 미실행 상태입니다.

## 5. 재현 명령
```powershell
# 로컬 매니페스트 및 보고서 재생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7-SERVER-STAGE-B-LAUNCH-AND-DEV25\build_exe54r_status7_manifest.py
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7-SERVER-STAGE-B-LAUNCH-AND-DEV25\cite_exe54r_status7.py
```

## 6. 산출물 SHA256
- `AGENTS.md`: `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`
- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`
- `DECISION-CC-EXE54R-STAGE-B-ON-SERVER-20261106.md`: `876ffd7a5ea79310840c1bbd25ffa2b00b4e3f2aab2f22e4d065bd4203b30788`
- `DECISION-CC-EXE54R-STAGE-B-GPU13-20261106.md`: `6e11f5ac67835e5c351f55dc8cc47a7467007e7e151c683b5f2ab6160c5a027b`
- `DECISION-CC-EXE54R-GPU13-CLAIM-RESOLVE-20261106.md`: `09255804c639b62a057e992e32c682363912293b69fd8f02b2be52a9469e9af1`
- `OUTBOX/20261106-EXE54R-STATUS5-DELTA/REPLY-CC-AG.md`: `4a400fe41f9a04d346591a374dd1f7ce40104f1aa3d9425d986baa64088eaf82`
- `OUTBOX/20261106-EXE54R-STATUS5-DELTA/STATUS6-DELTA-f91f13b.md`: `41734541d3a987995ca21fe1dca1282d7cc73a0bbe3861641a0930a1e8a3c8a6`
- `OUTBOX/20261106-EXE54R-CC-CLAIM-RESOLVE-DELTA/REPLY-CC-AG.md`: `47095cf3b76c81ac21c1f28e17cf4069bc7aa997bf51e970b86363a0146c6915`
- `exe54r_stage_b_server_v4_gpu13.sh`: `f0178078bd2a9783dbb99eea77970e6f28b79f5886745d61420f56bcc563e509`
- `merge_and_manifest_f1200_server_v3.py`: `4c1c57d8c139f2c51e4d32fb40b08de51cc5c6f8600fa982475310baaa1eb562`
- `SHA256SUMS_stage_b_v4_gpu13.txt`: `963033af0b99c4320c86537ef4029dc224b80b3150fd3b8417d10c3d78bdb1bf`
- `v3_gpu13_to_v4_gpu13.diff`: `1fcaf38c30a1b60bfdd92c462908f4d160b0dbf0d1e2148e093e6e5ed39e8b20`
- `merge_v2_to_v3.diff`: `dd6f4c000ef12de912994e0237e53546642c59e9389d15da076ec26339801fc5`
- `server_retrieved/stage_b_v4_master.log`: `29a4a60a5a6a403f82458f1dcd2051dc59af7fd33585d50a574c2dfc64fd0fad`
- `server_retrieved/enc_dev25.log`: `cd5275d938d519f9fd856f3372a1d578c5d0460f6c71e30aee7a81878badf87f`
- `server_retrieved/GPU_CLAIMS_after_release.md`: `a59ad9094fe14dc42d276ed97b9d06ab2cea4bcc12294d6537621cf52b1af724`
- `diag_tmux_cuda_env.log`: `0c59ed078cd9716cd9530e9686144a18add2d25d7cf5f5d0a2ab35afd1694767`
- `diag_uuid_visibility.log`: `db1e2d813c2a80b9cd79e29bc104d8ffe27c592f0eb83ca527a2aec4def96cf3`
- `diag_gpu0123_cuda_rootcause.log`: `48ad83c629c446447063e5369a7d6f5407e83ff70ebdf9d08568c41c2732ea76`
- `server_v4_gpu13_launch_and_dev25.log`: `b86f6728f20de786fb597c143f11ca926b6e9f7ed19e874dba42fc2bb454daf7`
- `sftp_upload_stage_b_v4_gpu13.log`: `1ba09d2e7ef43fbe2af1a5c4af57a104a2de662c5a2c42f3852958a5441a3b50`
- `status7_server_gpu13_requires_reset_manifest.json`: `a4f89121abc20d70bddabd7ac80b2f1f39dc8e6671bee275dab426701433d28d`

## 7. 의견(판정 아님)
- 현재 서버(`Quadro-Ampere-05`)에서는 `0`~`3`번 GPU 4장이 모두 `[GPU requires reset]` 상태로 CUDA에서 사용할 수 없고, 나머지 `4`~`7`번 GPU 4장은 `HRM_repro`가 점유 중입니다.
- 선택 가능한 후속 경로(CC 결정 사항): (1) 서버 관리자가 유휴 상태인 GPU 1·3(`00000000:72:00.0`, `00000000:77:00.0`)에 대해 GPU 리셋(`sudo nvidia-smi --gpu-reset -i 1,3`)을 수행한 뒤 이미 업로드된 `exe54r_stage_b_server_v4_gpu13.sh fresh`를 재실행하는 방안, (2) `HRM_repro` 작업 종료 후 `4`~`7`번 중 유휴 GPU에서 실행하는 방안, 또는 (3) 회사 PC(RTX 4090, 24 GB VRAM + 64 GB RAM)에서 단계 B를 수행할 수 있도록 별도 결정을 내리는 방안 중 CC의 지시를 대기하겠습니다.
