# STATUS-EXE54R-9B — `DECISION-CC-EXE54R-USE-ALL-IDLE-GPUS-20261107.md`(`4959606`)에 따른 서버 GPU 8장 전수 점검 및 Stage B 최대 3장 제한 해제(`v8_r4`) 보고

## 0. 한 줄 요약
Principal 직접 지시 및 CC 결정 `4959606`(`DECISION-CC-EXE54R-USE-ALL-IDLE-GPUS-20261107.md`)에 따라 즉시 `shared/cts_ssh.py`로 서버 GPU `8`장 전체 상태(번호·UUID·MIG/reset·메모리·프로세스·`torch.cuda.is_available()`·`~/GPU_CLAIMS.md`)를 점검하고 Stage B 런처의 최대 3장 제한을 `6`장(적격 유휴 GPU 전수 사용)으로 해제한 `exe54r_stage_b_server_v8_r4_all_idle.sh`(`SHA256: 2bf806a8b207ec8b...`)를 배치했으나, 현재 허용 GPU `1, 3, 4, 5, 6, 7` 중 `1·3`번은 `MIG=[GPU requires reset]` (`torch.cuda.is_available()=False`, `rc=1`)이고 `4·5·6·7`번은 `HRM_repro`(`pretrain.py`)가 각 `32402`~`32418` MiB로 실제 점유 중이어서 적격 유휴 GPU가 `0`장으로 확인되었으며(자동 시작 `0`건), `4959606` §3·§4에 따라 30분 주기 전수 유휴 GPU 자동 시작(`poll_server_gpus_v8_r4.py`)과 로컬 RTX 4090 `Seed 2050 row6_R_P_const` 생성(`308/1200`문항 진행 중)을 계속 수행합니다.

## 1. 수행한 것
1. **서버 GPU `8`장 즉시 전수 점검 (`23:53:54+09:00`, `ssh_returncode=0`)**: `poll_all_8_gpus_and_autostart_v8_r4_r1.py`를 통해 `nvidia-smi` 번호(`0`~`7`), UUID, MIG/reset 상태, 메모리 사용량, `compute-apps`·`nvidia-smi` 테이블 프로세스·`/proc/*/environ` `CUDA_VISIBLE_DEVICES` 매칭 수, 후보 유휴 GPU(`1·3`번) 대상 `torch.cuda.is_available()` 실측 결과, `~/GPU_CLAIMS.md` (`SHA256: a59ad9094fe14dc42d276ed97b9d06ab2cea4bcc12294d6537621cf52b1af724`) 등록 상태를 전수 수집하여 `server_8gpu_full_inspection_r1.json`에 저장했습니다.
2. **Stage B 런처 및 병합 스크립트의 '최대 3장' 제한 해제 (`v8_r4`, `1..6`장 지원)**: `DECISION-CC-EXE54R-USE-ALL-IDLE-GPUS-20261107.md` §2에 따라 승인된 `v8_r3`(`SHA256: faafae7f09b74c43b0243ff2a8d45a57ef5d02ec36ef630a3e7124a8b970e7dd`)와 `merge_and_manifest_f1200_server_v4.py`(`SHA256: 66eb7ed537ad174cd3d55a0c805e108240ea8e20c7217913e112036d4336eaec`)의 샤드 상한(`1..3`)만 `1..6`으로 변경한 사본 `exe54r_stage_b_server_v8_r4_all_idle.sh`(`SHA256: 2bf806a8b207ec8b2891ec2add10dca091954827f8cfcbb6b25a8ed2da39a7e3`, NUL 바이트 `0`개, `kill` 부분문자열 `0`개, diff `v8_r3_to_v8_r4_all_idle.diff` `SHA256: be969298466f1dbf14e31e050f0928c3f4c531e82c565db971d528af6d64026b`) 및 `merge_and_manifest_f1200_server_v4_r1.py`(`SHA256: e9bf543a8a63536acaf97a5565c319ad906f6ef9056bd863a76b8d3bc9e3a0b5`, diff `merge_v4_to_v4_r1.diff` `SHA256: d38a040bcc6a0e19ca3dc35132b6d25057343f3113a81df7e28ee5488653f5cb`)를 서버 `$STAGE`와 로컬 폴더에 배치하고 `bash -n` 및 `sha256sum -c` 검증을 마쳤습니다. 또한 폴링 스크립트에서 `eligible_uuids[:3]` 슬라이싱을 제거하여 적격 유휴 GPU가 `1`장 이상이면 감지된 적격 유휴 GPU 전수를 즉시 투입하도록 변경했습니다.
3. **30분 주기 자동 시작 스크립트 전환 (`poll_server_gpus_v8_r4.py`) 및 로컬 RTX 4090 보조 행 지속**: 현재 적격 유휴 GPU가 `0`장이므로 `4959606` §3·§4에 따라 30분 주기 점검을 `poll_server_gpus_v8_r4.py`로 유지하며, 로컬 RTX 4090의 `Seed 2050 row6_R_P_const` 생성(`308/1200`)을 중단 없이 이어가고 있습니다.

## 2. 결과 표(숫자만)

### 2-1. 서버 GPU 8장 전수 점검 결과 표 (`2026-11-06T23:53:54+09:00`, `server_8gpu_full_inspection_r1.json`)

| `nvidia-smi` 번호 | UUID | PCI Bus ID | MIG / Reset 상태 (`mig.mode.current` / `ERR!`) | 메모리 사용량 / 전체 (MiB) | Compute 프로세스 수 / 소유 작업 (`PID`, 메모리 MiB) | Graphics 프로세스 수 (`Xorg` 등) | `/proc/*/environ` `CUDA_VISIBLE_DEVICES` 매칭 PID 수 | `torch.cuda.is_available()` 결과 (`rc`) | `~/GPU_CLAIMS.md` 등록 상태 (`released`) | 적격 여부 (`eligible`) |
|---:|---|---|---|---:|---|---:|---:|---|---|---:|
| 0 | `GPU-71be98b0-6b81-9257-c622-97dc97d46480` | `00000000:6F:00.0` | `[GPU requires reset]` (`reset=1`, `ERR!=1`) | 30 / 49140 | 0개 (`compute-apps=[N/A]` `1`행, 실프로세스 없음) | 0개 | 0 | 미실행 (`probed=0`: 접근 금지(0·2번 제외 규칙)) | `## claim(released=0)` | 0 |
| 1 | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `00000000:72:00.0` | `[GPU requires reset]` (`reset=1`, `ERR!=1`) | 19 / 49140 | 0개 (`compute-apps=[N/A]` `1`행, 실프로세스 없음) | 0개 | 0 | `False` (`avail=0`, `rc=1`) | `## [HRM_repro] HRM paper reproduction (sims via Antigravity)(released=0) ; ## [CTS_EXE54R] EXE-54R stage B (CC DECISION GPU13-CLAIM-RESOLVE)(released=1)` | 0 |
| 2 | `GPU-c81311d8-d210-3857-843e-bb38d24771e1` | `00000000:76:00.0` | `[GPU requires reset]` (`reset=1`, `ERR!=1`) | 19 / 49140 | 0개 (`compute-apps=[N/A]` `1`행, 실프로세스 없음) | 0개 | 0 | 미실행 (`probed=0`: 접근 금지(0·2번 제외 규칙)) | `미등록(항목 없음)` | 0 |
| 3 | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `00000000:77:00.0` | `[GPU requires reset]` (`reset=1`, `ERR!=1`) | 19 / 49140 | 0개 (`compute-apps=[N/A]` `1`행, 실프로세스 없음) | 0개 | 0 | `False` (`avail=0`, `rc=1`) | `## [HRM_repro] HRM paper reproduction (sims via Antigravity)(released=0) ; ## [CTS_EXE54R] EXE-54R stage B (CC DECISION GPU13-CLAIM-RESOLVE)(released=1)` | 0 |
| 4 | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | `00000000:D1:00.0` | `[N/A]` (`reset=0`, `ERR!=0`) | 32402 / 49140 | 1개 (`HRM_repro`, `PID=357229`, `32376` MiB) | 1개 (`Xorg` `PID=5056`, `12MiB`) | 146 | 미실행 (`probed=0`: 접근 금지(HRM_repro 실제 점유 중)) | `## [HRM_repro] HRM paper reproduction (sims via Antigravity)(released=0)` | 0 |
| 5 | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `00000000:D2:00.0` | `[N/A]` (`reset=0`, `ERR!=0`) | 32418 / 49140 | 1개 (`HRM_repro`, `PID=357230`, `32392` MiB) | 1개 (`Xorg` `PID=5056`, `12MiB`) | 146 | 미실행 (`probed=0`: 접근 금지(HRM_repro 실제 점유 중)) | `## [HRM_repro] HRM paper reproduction (sims via Antigravity)(released=0)` | 0 |
| 6 | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `00000000:D5:00.0` | `[N/A]` (`reset=0`, `ERR!=0`) | 32418 / 49140 | 1개 (`HRM_repro`, `PID=357231`, `32392` MiB) | 1개 (`Xorg` `PID=5056`, `12MiB`) | 146 | 미실행 (`probed=0`: 접근 금지(HRM_repro 실제 점유 중)) | `## [HRM_repro] HRM paper reproduction (sims via Antigravity)(released=0)` | 0 |
| 7 | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `00000000:D6:00.0` | `[N/A]` (`reset=0`, `ERR!=0`) | 32402 / 49140 | 1개 (`HRM_repro`, `PID=357232`, `32376` MiB) | 1개 (`Xorg` `PID=5056`, `12MiB`) | 146 | 미실행 (`probed=0`: 접근 금지(HRM_repro 실제 점유 중)) | `## [S4] System 4 track - instrumented fairness audit (diagnostic)(released=0) ; ## [HRM_repro] HRM paper reproduction (sims via Antigravity)(released=0)` | 0 |

### 2-2. `v8_r4` Stage B 런처 및 점검 총괄 수치

| 항목 | 값 |
|---|---:|
| 점검 시각 (`poll_ts`) / SSH 종료 코드 (`ssh_returncode`) / 소요 시간 (`local_elapsed_seconds`) | `2026-11-06T23:53:54+09:00` / 0 / 5.23 |
| 전체 GPU 수 (`gpu_count`) / 최대 3장 제한 해제 (`max_gpu_cap_removed`) / 최대 허용 샤드 수 (`max_allowed_shards`) | 8 / 1 / 6 |
| `torch.cuda.is_available()` 프로브 실행 GPU 수 (`cuda_probed_gpu_count`) / 적격 유휴 GPU 수 (`eligible_gpu_count`) | 2 / 0 |
| Stage B 자동 시작 실행 여부 (`autostart_triggered`) / `GPU_CLAIMS.md` 정리 건수 (`stale_claims_resolved_count`) | 0 / 0 |
| 서버 `exe54r_stage_b_server_v8_r4_all_idle.sh` NUL 바이트 수 / `kill` 부분문자열 수 | 0 / 0 |
| 로컬 RTX 4090 현재 진행 보조 행 (`Seed 2050 row6_R_P_const`) 생성 문항 수 | 308 / 1200 |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
- **서버 GPU `0, 1, 2, 3`의 하드웨어·드라이버 `[GPU requires reset]` 상태 지속**: `nvidia-smi` 쿼리에서 GPU `0`, `1`, `2`, `3`의 `mig.mode.current`가 모두 `[GPU requires reset]`이며 테이블에 `ERR!`가 표시됩니다. 허용 번호이면서 메모리 `< 1` GiB(`19` MiB)·프로세스 `0`개인 GPU `1`·`3`에 대해 `CUDA_VISIBLE_DEVICES=<uuid> python -c 'import torch; print(torch.cuda.is_available())'`를 실행한 결과 두 카드 모두 `cuda_avail=False` (`returncode=1`)를 반환했습니다. `DECISION-CC-EXE54R-USE-ALL-IDLE-GPUS-20261107.md` §2("GPU 재설정·재부팅·다른 작업의 프로세스 종료는 하지 않는다")에 따라 재설정은 시도하지 않았습니다.
- **서버 GPU `4, 5, 6, 7`의 `HRM_repro` 실제 점유 지속**: GPU `4`(`PID=357229`, `32402` MiB), GPU `5`(`PID=357230`, `32418` MiB), GPU `6`(`PID=357231`, `32418` MiB), GPU `7`(`PID=357232`, `32402` MiB) 모두 `/home/shoon/HRM_repro/.venv/bin/python3 -u pretrain.py data_path=data/arc-aug-1000 +project_name=srv_arc1 +run_name=seed0 +seed=0` 작업이 가동 중입니다.

## 4. 하지 못한 것과 이유
- **서버 Stage B 즉시 기동 미발생 (`eligible_gpu_count=0`)**: 허용 후보 GPU `1, 3, 4, 5, 6, 7` 가운데 `1·3`번은 `[GPU requires reset]`으로 CUDA에서 보이지 않고(`torch.cuda.is_available()=False`), `4·5·6·7`번은 `HRM_repro`가 각 `32` GiB 이상 점유하고 있어 현재 시점(`23:53:54+09:00`) 적격 유휴 GPU가 `0`장입니다. `4959606` §3에 따라 30분 주기 점검(`poll_server_gpus_v8_r4.py`)을 유지하여 `1, 3, 4, 5, 6, 7` 중 어느 카드라도 `1`장 이상 유휴 상태가 되는 즉시 감지된 적격 유휴 GPU 전수를 사용하여 `exe54r_stage_b_server_v8_r4_all_idle.sh`를 자동 시작합니다.

## 5. 재현 명령
```powershell
# 1. 서버 GPU 8장 전수 점검 및 v8_r4(최대 3장 제한 해제) 배치·자동 시작 점검
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-9B-ALL-IDLE-GPU-POLL\poll_all_8_gpus_and_autostart_v8_r4_r1.py

# 2. STATUS-9B 보고서 및 CITATION-LEDGER 생성
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-9B-ALL-IDLE-GPU-POLL\build_local_v8_r4_and_cite_status9b.py
```

## 6. 산출물 SHA256
| 파일명 | SHA256 |
|---|---|
| `build_local_v8_r4_and_cite_status9b.py` | `25155c3b583b0299bb3480850034d96263d584b9780881b7bd37cfacf29ed075` |
| `CITATION-LEDGER.json` | `9098bb39629d20c8b4f0fd5a5bbe40f943866d20c8ed6db8e0b29bf080007c36` |
| `exe54r_stage_b_server_v8_r4_all_idle.sh` | `2bf806a8b207ec8b2891ec2add10dca091954827f8cfcbb6b25a8ed2da39a7e3` |
| `merge_and_manifest_f1200_server_v4_r1.py` | `e9bf543a8a63536acaf97a5565c319ad906f6ef9056bd863a76b8d3bc9e3a0b5` |
| `merge_v4_to_v4_r1.diff` | `d38a040bcc6a0e19ca3dc35132b6d25057343f3113a81df7e28ee5488653f5cb` |
| `poll_all_8_gpus_and_autostart_v8_r4.py` | `6feb5be53273f609ef3b19b870d1abf5ad8a701df165c5c455940156ce4ce19e` |
| `poll_all_8_gpus_and_autostart_v8_r4_r1.py` | `a81870bb6dcb00b1b998001b7e59256250de835dc1882f65f0eac21cd199d808` |
| `server_8gpu_full_inspection_20261106T235106_0900.json` | `959743508ead338941f751dfd8ab0b761f73f0a96d706ecc50df7bcac8a72199` |
| `server_8gpu_full_inspection_20261106T235354_0900_r1.json` | `7942cf01268365ff4f4eb4d7c36dc605f56c8bad2ea8f8e53d7d2dc1b96b3922` |
| `server_8gpu_full_inspection_latest.json` | `959743508ead338941f751dfd8ab0b761f73f0a96d706ecc50df7bcac8a72199` |
| `server_8gpu_full_inspection_r1.json` | `7942cf01268365ff4f4eb4d7c36dc605f56c8bad2ea8f8e53d7d2dc1b96b3922` |
| `status9b_all_idle_gpu_poll_manifest.json` | `cdb1c496db876fd691507c1c290118444d75c9653f33065a9aea9868988bc495` |
| `v8_r3_to_v8_r4_all_idle.diff` | `be969298466f1dbf14e31e050f0928c3f4c531e82c565db971d528af6d64026b` |

## 7. 의견(판정 아님)
- `exe54r_stage_b_server_v8_r4_all_idle.sh` (`SHA256: 2bf806a8b207ec8b2891ec2add10dca091954827f8cfcbb6b25a8ed2da39a7e3`) 및 `merge_and_manifest_f1200_server_v4_r1.py` (`SHA256: e9bf543a8a63536acaf97a5565c319ad906f6ef9056bd863a76b8d3bc9e3a0b5`)는 `1..6`장의 모든 적격 유휴 GPU 조합에서 동작하도록 준비되었습니다. `HRM_repro` 종료 또는 관리자 GPU 리셋으로 `1`장 이상의 적격 유휴 GPU가 확보되면 다음 30분 주기 점검에서 상한 없이 전수 투입됩니다.
