# STATUS-EXE55-1B-GPU-TABLE-CORRECTION — `STATUS-EXE55-1` §2.1 서버 GPU 8장 표 원문 파싱 정정 및 단계 2 착수 보고

## 0. 한 줄 요약
- 직전 `STATUS-EXE55-1-STAGE1-TRAIN993-PURE-GEN.md`(`878c46f`, `SHA256: c53c427efbcdd89070d1fa44e9b6f863fb1f025d78df248e41cdfb9fca3f82f6`)의 §2.1 서버 GPU 표가 `server_gpu_check_20261109.log`(`SHA256: 965adbb2e03f071cbcec3fe4ee47e5af983df6ac1315410fec0e413b2a783fdd`)를 파싱하지 않고 상수 문자열을 출력한 결함을 발견하여, 규칙 3(기존 파일 무수정)에 따라 새 패키지에서 원문 로그 파싱 표와 호스트 `/usr/bin/python3` 기반 `cuInit(0) = 100`(`CUDA_ERROR_NO_DEVICE`) 재검증 로그(`server_gpu_probe_20261110.log`, `SHA256: 352460858097a3626083a57532c15d4476ec9cbc42344a5bd4d520ec5efb8d54`)로 정정하고, 즉시 회사 PC RTX 4090에서 단계 2(3시드 `2047 -> 2049 -> 2050` `R`·`P_const` 학습)를 시작함.

## 1. 수행한 것
1. **`STATUS-EXE55-1` §2.1 표 결함 자체 발견 및 원문 로그 파싱 스크립트 작성 (`cite_exe55_status1b_gpu_table_correction.py`)**:
   - `cite_exe55_status1_stage1_train993_pure_gen.py`의 464~471행에서 `server_gpu_check_20261109.log`를 파싱하지 않고 하드코딩된 예시 UUID·메모리 문자열을 기록한 결함을 발견함.
   - 또한 `server_gpu_check_20261109.log` 47·49행에서 `/home/shoon/miniconda3/envs/cts/bin/python` 경로 부재(`No such file or directory`)로 호스트 CUDA 초기화 확인이 생략되었음을 확인함.
2. **서버 GPU 8장 및 GPU `1·3` 호스트 `/usr/bin/python3` `cuInit(0)` 재점검 (`server_gpu_probe_20261110.log`)**:
   - `shared/cts_ssh.py`를 통해 `2026-11-10T03:30:07+09:00`에 `nvidia-smi` 표·프로세스 목록과 호스트 `/usr/bin/python3` 기반 `ctypes.CDLL('libcuda.so.1').cuInit(0)` 프로브를 1회 실행함.
   - GPU `1`(`GPU-9410691f-6857-1642-ec7c-7596970e2f48`)과 GPU `3`(`GPU-a9fed959-7113-e747-dac4-a515ac50c160`) 모두 `host cuInit(0)= 100`(`CUDA_ERROR_NO_DEVICE`)을 반환하고, GPU `4~7`은 `HRM_repro`(`PID 2294896~2294899`, `100 %`)가 점유 중임을 원문 로그로 확정함.
3. **단계 2(3시드 `2047 -> 2049 -> 2050` `R`·`P_const` 학습) 회사 PC RTX 4090 즉시 착수**:
   - 서버 가용 GPU가 `0`장임을 재확인하고, 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)에서 시드 `2047 -> 2049 -> 2050` 순서로 `train_r_and_pconst`(`self_v1`, `self_v1_train992`, `steps=1500`, `lr=3e-4`, `max_train_target_tokens=480`, `answer_weight=5.0`) 실행을 시작함.

## 2. 결과 표(숫자만)

### 2.1 `server_gpu_check_20261109.log`(`2026-11-09T21:18:09+09:00`) 및 `server_gpu_probe_20261110.log`(`2026-11-10T03:30:07+09:00`) 원문 파싱 정정 표
| GPU 번호 | UUID (로그 원문) | 메모리 사용 / 전체 (`21:18` / `03:30`) | 사용률 | 점유 프로세스 (`COMPUTE_APPS`) | 호스트 `cuInit(0)` 프로브 및 적격 유휴 여부 |
|---:|---|---:|---:|---|---|
| `0` | `GPU-71be98b0-6b81-9257-c622-97dc97d46480` | `30 MiB / 49140 MiB` (`30 MiB / 49140 MiB`) | `[N/A]` | `[N/A]` | 금지 (`0`번 사용 금지) 및 `utilization=[N/A]` |
| `1` | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `19 MiB / 49140 MiB` (`19 MiB / 49140 MiB`) | `[N/A]` | `[N/A]` | 불가 (`utilization=[N/A]`, `host cuInit(0)= 100 / Error response from daemon: container 2b1726a8e31b2a507d92d4ca449d0ce5e13e12284da6751a923ae99efc7f669b is not running` -> `CUDA_ERROR_NO_DEVICE`) |
| `2` | `GPU-c81311d8-d210-3857-843e-bb38d24771e1` | `19 MiB / 49140 MiB` (`19 MiB / 49140 MiB`) | `[N/A]` | `[N/A]` | 금지 (`2`번 사용 금지) 및 `utilization=[N/A]` |
| `3` | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `19 MiB / 49140 MiB` (`19 MiB / 49140 MiB`) | `[N/A]` | `[N/A]` | 불가 (`utilization=[N/A]`, `host cuInit(0)= 100 / Error response from daemon: container 2b1726a8e31b2a507d92d4ca449d0ce5e13e12284da6751a923ae99efc7f669b is not running` -> `CUDA_ERROR_NO_DEVICE`) |
| `4` | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | `32538 MiB / 49140 MiB` (`32538 MiB / 49140 MiB`) | `100 %` | `PID 2294896` (`/home/shoon/HRM_repro/.venv/bin/python3`, `32512 MiB`) | 금지 (`4`번 영구 봉인 및 `PID 2294896` `/home/shoon/HRM_repro/.venv/bin/python3` 점유) |
| `5` | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `32554 MiB / 49140 MiB` (`32554 MiB / 49140 MiB`) | `100 %` | `PID 2294897` (`/home/shoon/HRM_repro/.venv/bin/python3`, `32528 MiB`) | 금지 (`PID 2294897` `/home/shoon/HRM_repro/.venv/bin/python3` 점유 `32528 MiB`) |
| `6` | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `32554 MiB / 49140 MiB` (`32554 MiB / 49140 MiB`) | `100 %` | `PID 2294898` (`/home/shoon/HRM_repro/.venv/bin/python3`, `32528 MiB`) | 금지 (`PID 2294898` `/home/shoon/HRM_repro/.venv/bin/python3` 점유 `32528 MiB`) |
| `7` | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `32538 MiB / 49140 MiB` (`32538 MiB / 49140 MiB`) | `100 %` | `PID 2294899` (`/home/shoon/HRM_repro/.venv/bin/python3`, `32512 MiB`) | 금지 (`PID 2294899` `/home/shoon/HRM_repro/.venv/bin/python3` 점유 `32512 MiB`) |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
1. **`STATUS-EXE55-1-STAGE1-TRAIN993-PURE-GEN.md`(`878c46f`) §2.1 표(26~33행) 및 §1.1(9행)의 서버 GPU UUID·메모리 하드코딩 오류**:
   - **원인**: `cite_exe55_status1_stage1_train993_pure_gen.py` 447·464~471행에서 `server_gpu_check_20261109.log`를 파싱하지 않고 상수 문자열을 출력하여 실제 서버 UUID(`GPU-71be98b0...` 등) 및 메모리(`30 MiB`, `19 MiB`, `32538 MiB`, `32554 MiB`)와 불일치함. 또한 `server_gpu_check_20261109.log` 47·49행의 `/home/shoon/miniconda3/envs/cts/bin/python` 경로 부재를 감지하지 못함.
   - **정정**: 규칙 3에 따라 기존 커밋 파일은 수정하지 않고, 본 `STATUS-EXE55-1B-GPU-TABLE-CORRECTION.md`와 `parsed_server_gpu_logs.json`에서 `server_gpu_check_20261109.log` 및 `server_gpu_probe_20261110.log`를 정규식·CSV 파서로 직접 읽어 모든 UUID·메모리·PID·`host cuInit(0)= 100` 값을 원문 그대로 정정함 (`STATUS-EXE55-1`의 §2.2~§2.6 `train993`/`train992` 생성 및 `self_v1` 매니페스트 수치는 영향 없음).

## 4. 하지 못한 것과 이유
- **단계 2(3시드 `R`·`P_const` 학습) 및 단계 3(`dev600` 평가·서버 Linux CPU 정본 채점)**: 현재 회사 PC RTX 4090에서 단계 2(시드 `2047 -> 2049 -> 2050`) 학습을 실행 중이며, 3시드 학습 종료 직후 `STATUS-EXE55-2`를 게시하고 단계 3으로 진입함.

## 5. 재현 명령
```powershell
# 1. 서버 GPU 1·3 호스트 cuInit(0) 프로브 실행
python C:\Users\Sims\.gemini\antigravity\brain\4d61a78a-e217-450b-ad35-65ab883a097c\scratch\probe_server_gpus_stage2.py

# 2. 원문 로그 파싱 및 STATUS-EXE55-1B 생성
python D:\AI\CTS_file\INBOX\20261110-AG-exe55-STATUS-1B-GPU-TABLE-CORRECTION\cite_exe55_status1b_gpu_table_correction.py
```

## 6. 산출물 SHA256
| 파일명 | 역할 | SHA256 |
|---|---|---|
| `server_gpu_probe_20261110.log` | 서버 GPU 8장 및 호스트 `/usr/bin/python3` `cuInit(0)` 프로브 원문 로그 | `352460858097a3626083a57532c15d4476ec9cbc42344a5bd4d520ec5efb8d54` |
| `parsed_server_gpu_logs.json` | `server_gpu_check_20261109.log` 및 `server_gpu_probe_20261110.log` 파싱 결과 JSON | `95f592d537ac5bf58fe076360b192c1623624f8c0597bcb9a5ee61f9efd03f88` |
| `cite_exe55_status1b_gpu_table_correction.py` | 로그 파싱 및 정정 보고서 생성 스크립트 | `d2fe869a095068361822e3048e85af76c4aec71c468da607d92d4fc0e2fe35ff` |

## 7. 의견(판정 아님)
- `server_gpu_probe_20261110.log`에서 허용 후보 중 `HRM_repro`가 점유하지 않은 GPU `1`(`GPU-9410691f-6857-1642-ec7c-7596970e2f48`)과 GPU `3`(`GPU-a9fed959-7113-e747-dac4-a515ac50c160`) 모두 호스트 `/usr/bin/python3` 기준 `cuInit(0) = 100`(`CUDA_ERROR_NO_DEVICE`)임을 확인하여, 단계 2 학습도 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)에서 연속 수행함.
