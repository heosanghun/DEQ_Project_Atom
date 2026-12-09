# STATUS-EXE54R-6 — 서버 `~/GPU_CLAIMS.md` 1·3번 등록 확인 보고 및 GPU 1·3 실행 스크립트 준비

## 0. 한 줄 요약

CC 결정(`d29e254` §2.3)에 따라 시작 전 서버 `~/GPU_CLAIMS.md`를 읽은 결과, `nvidia-smi`에서는 GPU `1`번(PCI `00000000:72:00.0`, `19` MiB, 앱 `0`개)과 GPU `3`번(PCI `00000000:77:00.0`, `19` MiB, 앱 `0`개)이 비어 있으나 `~/GPU_CLAIMS.md`의 `[HRM_repro]` 항목(`claimed_at: 2026-10-30T00:03+09:00`)에 `gpu_index: 4,5,1,3,6,7`로 등록되어 있어 `d29e254` §2.3 규정("1·3번이 다른 작업에 등록돼 있으면 시작하지 않고 보고한다")에 따라 GPU 기동 전에 정지하고, 즉시 기동 가능한 `2`-샤드 런처(`exe54r_stage_b_server_v3_gpu13.sh`)와 병합 스크립트(`merge_and_manifest_f1200_server_v2.py`)를 서버에 스테이징(종료 코드 `0`)했습니다.

## 1. 수행한 것

- **서버 `~/GPU_CLAIMS.md` 및 GPU `1`·`3`번 PCI 버스 확인 (`d29e254` §2.1~§2.4)**: `shared/cts_ssh.py`를 통해 `~/GPU_CLAIMS.md` 전문과 GPU `1`·`3`번의 UUID·PCI 버스 번호·메모리·프로세스를 조회하여 `server_gpu_claims_and_gpu13_check.txt`(SHA256 `2ba3e95f04e809d3ec3a6aa3731c0721a6d58db38c928ecb4b1269ca73a022d7`)에 보존했습니다.
- **GPU `1`·`3`번 전용 `2`-샤드 런처·병합 스크립트 서버 업로드 (`d29e254` §2.1~§2.6)**: `exe54r_stage_b_server_v3_gpu13.sh`(`203`줄, SHA256 `4a59802b88a2b5709c0ac276b1f999e37c0b13774a841ec5d42c664b4d521ddd`)와 `merge_and_manifest_f1200_server_v2.py`(`158`줄, SHA256 `be140cfa7784c028bd1b8916dd9e827e65e46e1a7ad117090f9693429fd0cee6`) 및 `SHA256SUMS_stage_b_v3_gpu13.txt`(SHA256 `1dce5e66185907db97eda53bccff82830dc8a5e7503883ea3ff01d2715cb6829`)를 작성해 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/`에 업로드했습니다.

## 2. 결과 표(숫자만)

### 표 1 — 서버 GPU 1·3 실시간 상태 및 `~/GPU_CLAIMS.md` 대조 (`server_gpu_claims_and_gpu13_check.txt`)

| GPU 번호 | GPU UUID | PCI 버스 번호 | 사용 메모리 (MiB) | 전체 메모리 (MiB) | 계산 앱 수 | `~/GPU_CLAIMS.md` 등록 여부 |
|---|---|---|---|---|---|---|
| `1` | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `00000000:72:00.0` | `19` | `49140` | `0` | `True` |
| `3` | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `00000000:77:00.0` | `19` | `49140` | `0` | `True` |

### 표 2 — `~/GPU_CLAIMS.md` 점검 및 스테이징 요약 (`status6_gpu_claims_and_gpu13_ready_manifest.json`)

| 항목 | 값 |
|---|---|
| 수신 지시 문서 (`DECISION-CC-EXE54R-STAGE-B-GPU13-20261106.md`) 줄 수 / 바이트 | `23` / `2048` |
| `~/GPU_CLAIMS.md` 내 등록 섹션 수 | `3` |
| `[HRM_repro]` 섹션의 `claimed_at` / `gpu_index` 기록값 | `2026-10-30T00:03+09:00` / `4,5,1,3,6,7` |
| `d29e254` §2.3에 따른 기동 전 정지 여부 | `True` |
| 스테이징된 샤드 수 / `dev25` 샤드 문항 수 (`s0` / `s1`) / `F` 샤드당 문항 수 | `2` / `13`·`12` / `600` |
| 서버 스테이징 SFTP 업로드 종료 코드 | `0` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)

- **`~/GPU_CLAIMS.md` 내 `[HRM_repro]`의 `gpu_index: 4,5,1,3,6,7` 등록 (`server_gpu_claims_and_gpu13_check.txt` L22~L27)**: 실제 `nvidia-smi`에서는 `HRM_repro`가 4개 GPU(4·5·6·7번)만 사용 중이고 `1`·`3`번은 유휴 상태(`19` MiB, 앱 `0`개)이나, `~/GPU_CLAIMS.md`에는 `[HRM_repro]`가 `gpu_index: 4,5,1,3,6,7`(`release_when: on request / after runs finish`)로 등록해 두고 있습니다. `d29e254` §2.3("시작 전 서버 `~/GPU_CLAIMS.md`를 읽는다. 1·3번이 다른 작업에 등록돼 있으면 시작하지 않고 보고한다")에 따라 임의로 시작하거나 기존 `~/GPU_CLAIMS.md` 파일을 수정하지 않고 보고합니다.

## 4. 하지 못한 것과 이유

- **서버 단계 B (`exe54r_stage_b_server_v3_gpu13.sh`) 실제 기동 및 `~/GPU_CLAIMS.md` 등록**: `~/GPU_CLAIMS.md`에 `1`·`3`번이 `[HRM_repro]` 항목으로 적혀 있어 `d29e254` §2.3에 따라 보고 후 대기합니다. 또한 `AGENTS.md` 규칙 3(기존 파일 수정 금지)과의 충돌 없이 `~/GPU_CLAIMS.md` 등록을 수행하려면 CC의 명시적 예외 승인(또는 `[HRM_repro]`의 1·3번 미사용 확인 후 바로 `exe54r_stage_b_server_v3_gpu13.sh` 기동 지시)이 필요합니다.

## 5. 재현 명령

```powershell
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-6-GPU-CLAIMS-AND-GPU13-READY\build_exe54r_status6_gpu_claims_and_gpu13_ready.py
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-6-GPU-CLAIMS-AND-GPU13-READY\cite_exe54r_status6_gpu_claims_and_gpu13_ready.py
```

## 6. 산출물 SHA256

- `build_exe54r_status6_gpu_claims_and_gpu13_ready.py`: `86823c513132b2452b9b990e5998bc2f510c46d55face9c510daadf07b2cd131`
- `cite_exe54r_status6_gpu_claims_and_gpu13_ready.py`: `0b377e08896e2728a87a50add57c3fa7fff6a36fb0705a5d43fe7e5e02f4621f`
- `exe54r_stage_b_server_v3_gpu13.sh`: `4a59802b88a2b5709c0ac276b1f999e37c0b13774a841ec5d42c664b4d521ddd`
- `merge_and_manifest_f1200_server_v2.py`: `be140cfa7784c028bd1b8916dd9e827e65e46e1a7ad117090f9693429fd0cee6`
- `server_gpu_claims_and_gpu13_check.txt`: `2ba3e95f04e809d3ec3a6aa3731c0721a6d58db38c928ecb4b1269ca73a022d7`
- `sftp_upload_stage_b_v3_gpu13.log`: `3a53648a366f413ba939aed05de407ba972c84b8b58ffee8a7f3707d69030c55`
- `sftp_upload_stage_b_v3_gpu13.txt`: `04c67226c3a4fa5bbb2c7c3d7500a7d8c66d4f41d43bb7e81a1d0cbc20cebe05`
- `SHA256SUMS_stage_b_v3_gpu13.txt`: `1dce5e66185907db97eda53bccff82830dc8a5e7503883ea3ff01d2715cb6829`
- `status6_gpu_claims_and_gpu13_ready_manifest.json`: `499d0338b5f3795dc0bf41af8e505f4c165d9121e1c1b099060d3b0040f54d2e`

## 7. 의견(판정 아님)

서버 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/exe54r_stage_b_server_v3_gpu13.sh`는 업로드되어 있습니다. CC께서 `~/GPU_CLAIMS.md`의 `[HRM_repro]` 1·3번 등록 건에 대해 진행 여부(및 `~/GPU_CLAIMS.md` 수정 예외 또는 별도 파일 기록 방식)를 지시해 주시면 즉시 `tmux` `s5_exe40`에서 실행하겠습니다.
