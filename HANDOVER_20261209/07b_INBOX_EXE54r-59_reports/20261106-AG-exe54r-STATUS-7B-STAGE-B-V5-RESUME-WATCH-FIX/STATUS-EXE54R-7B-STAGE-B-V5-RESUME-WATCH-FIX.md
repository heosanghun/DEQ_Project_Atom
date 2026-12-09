# STATUS-EXE54R-7B — 서버 단계 B v5 이어하기·감시 보완 및 로컬 Runner v4 자체 검사 보고

## 0. 한 줄 요약

CC 결정(`122f783`) 및 부기(`d6db558`)에 따라 서버 단계 B 자동 시작 전 요구된 4대 보완 항목(`B-RESUME-1` 13사례, `B-RESUME-2` 10사례, `B-WATCH-1` 6사례, 새 출력 디렉터리 분리)과 로컬 4090 보조 행 실행용 `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py`(False E/Z 적재, 1200문항 F 가드 유지)를 구현·검사하고 서버 스테이지에 업로드(원격 SHA 대조 3건, 체크섬 6건)한 뒤 30분 주기 서버 유휴 GPU 확인(가용 유휴 GPU 0장)을 수행했다.

## 1. 수행한 것

- **서버 단계 B `v5`(`exe54r_stage_b_server_v5_auto.sh`) 및 병합 스크립트 `v4`(`merge_and_manifest_f1200_server_v4.py`) 작성 (`d6db558` §2 / `122f783` §2.1):**
  1. `B-RESUME-1` 보완 (`§3.2`): `compare_dev25_server.py`가 생성하는 중첩 `d['input_hashes']`의 7개 SHA(`dev25_ids_sha256`, `enc_new_sha256`, `enc_new_meta_sha256`, `enc_ref_sha256`, `enc_ref_meta_sha256`, `zstar_new_sha256`, `zstar_ref_sha256`)와 키 순서, 4개 기준 카운트(`25`), `per_item` 25행의 순서·문항 ID·상대 L2·수렴 일치·양쪽 `.meta.json` 대비 `token_ids_sha256` 일치를 검증한다. CPU 분리 검사 13사례(정상 허용 1건, 실패·누락·순서변경·해시불일치 거부 12건)를 확인했다.
  2. `B-RESUME-2` 보완 (`§3.3`): `merge_and_manifest_f1200_server_v4.py`에 `verify_dict_strict_with_provenance`를 추가하여 이어하기 시 기존 `zstarF.pt` 텐서·스칼라 대조뿐 아니라 `zstarF.pt.meta.json`과 `stage_b_server_manifest.json`의 전체 키 집합·키 순서·`encF_meta_sha256`·잔차 통계·`shard_sha256`·`shard_provenance`·`dev25_repro_summary`·`f1200_outputs` 불일치를 거부한다. CPU AST 분리 검사 10사례(정상 허용 2건, 키 순서·메타 해시·통계·요약 변경 거부 8건)를 확인했다.
  3. `B-WATCH-1` 보완 (`§3.4`): 비CTS 프로세스 감시가 선택된 모든 대상 GPU(`TARGET_UUIDS`, 1~3장)를 순회하며, 광범위한 문자열 허용(`*system1_5*`)과 전역 프로세스명 종료를 제거하고 `/proc/<pid>/status` 부모 사슬(`pid_has_ancestor` -> `LAUNCHER_PID`)과 출력 경로(`--out $O/`) 일치를 동시에 요구한다. `nvidia-smi` 조회 오류(`q_rc != 0`) 자체도 `WATCHER_ERROR.flag`를 기록하고 소유 자식 PID만 종료하며, 부모는 모든 단계 직후와 `STAGE_B_DONE.flag` 생성 직전에 `check_watcher_ok`(`NON_CTS_GPU_INTRUSION.flag`, `WATCHER_ERROR.flag`, `kill -0 $WATCHER_PID`)를 확인한다. CPU 감시 분류 6사례(소유 자식 허용 2건, 타 작업·비소유 PID 거부 4건)를 확인했다.
  4. 새 출력 폴더 분리 (`§3.6`): 기존 실패 기록 폴더(`/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out`)는 보존하고, 새 `fresh` 실행은 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v5`를 사용한다.
- **로컬 4090 단계 C 보조 행용 `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py` 및 `codex_grade_local_exe54r.py` 자체 검사 (`122f783` §2.2):**
  - `v3` 대비 3줄 변경(`exe54r_v3_to_exe54r_v4.diff`)으로 `is_custom_eval_ids=True`일 때 `needs_e_latents`/`needs_z_latents`가 `False`인 보조 행(`row6_R_P_const`, `row1_pure`)에서 기본 `dev600` `enc31.pt`/`zstar31.pt`를 적재하지 않도록 분기했다.
  - 4개 보조 행(`Seed 2047/2049/2050 row6_R_P_const`, `Seed 2047 row1_pure`)에 대한 `--cpu_order_check_only` 사전 검사와 8개 행 사양 정적 검사를 수행했다.
- **서버 업로드 및 30분 주기 GPU 상태 확인 (`122f783` §2.1):**
  - `sftp`(종료 코드 0)로 새 3개 파일을 업로드하고, 65초 대기 후 `ssh`(종료 코드 0)로 원격 SHA256 3건과 스테이지 체크섬 6건을 대조했다.
  - 허용 인덱스(`1,3,4,5,6,7`) 중 `memory_used_mib < 1024`, `compute_app_count == 0`, 타 프로세스 `CUDA_VISIBLE_DEVICES` 미참조를 만족하는 GPU(`1`, `3`번)에 대해서만 `torch.cuda.is_available()`을 확인했으며(4~7번 HRM 실행 GPU에는 CUDA 호출 0회), 현재 조건을 만족하는 유휴 GPU는 0장이다.

## 2. 결과 표(숫자만)

### 표 2-1. 서버 단계 B `v5` 및 로컬 Runner `v4` CPU 자체 검사 요약

| 검사 구분 | 전체 사례 수 | 허용(정상) 수 | 거부(차단) 수 |
|---|---:|---:|---:|
| `B-RESUME-1` (`dev25_repro_server.json` 중첩 해시·25문항·토큰 해시 대조) | 13 | 1 | 12 |
| `B-RESUME-2` (`zstarF.pt.meta.json` 및 `manifest` 전 필드·키·순서 대조) | 10 | 2 | 8 |
| `B-WATCH-1` (소유 자식 PID 사슬 및 `--out $O/` 명령줄 대조) | 6 | 2 | 4 |

### 표 2-2. 로컬 Runner `v4` 4개 보조 행 CPU 사전 검사(`--cpu_order_check_only`) 요약

| 파일명 | 행 | 시드 | 문항 수 | E 적재 수 | Z 적재 수 | C2 바인딩 확인 |
|---|---|---:|---:|---:|---:|---|
| `v4_cpu_preflight_row6_R_P_const_seed2047_f1200.json` | `row6_R_P_const` | 2047 | 1200 | 0 | 0 | `True` |
| `v4_cpu_preflight_row6_R_P_const_seed2049_f1200.json` | `row6_R_P_const` | 2049 | 1200 | 0 | 0 | `True` |
| `v4_cpu_preflight_row6_R_P_const_seed2050_f1200.json` | `row6_R_P_const` | 2050 | 1200 | 0 | 0 | `True` |
| `v4_cpu_preflight_row1_pure_seed2047_f1200.json` | `row1_pure` | 2047 | 1200 | 0 | 0 | `None` |

### 표 2-3. 서버 8개 GPU 상태 확인 (`2026-11-06T14:51+09:00` 폴링)

| `nvidia-smi` idx | UUID | PCI Bus ID | MIG 상태 | 메모리(MiB) | Compute Apps | `122f783` 허용 | CUDA Probe 실행 | `cuda_is_available` | 자동 시작 대상 |
|---:|---|---|---|---:|---:|---|---|---|---|
| 0 | `GPU-71be98b0-6b81-9257-c622-97dc97d46480` | `00000000:6F:00.0` | `[GPU requires reset]` | 30 | 0 | `False` | `False` | `None` | `False` |
| 1 | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `00000000:72:00.0` | `[GPU requires reset]` | 19 | 0 | `True` | `True` | `False` | `False` |
| 2 | `GPU-c81311d8-d210-3857-843e-bb38d24771e1` | `00000000:76:00.0` | `[GPU requires reset]` | 19 | 0 | `False` | `False` | `None` | `False` |
| 3 | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `00000000:77:00.0` | `[GPU requires reset]` | 19 | 0 | `True` | `True` | `False` | `False` |
| 4 | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | `00000000:D1:00.0` | `[N/A]` | 32402 | 1 | `True` | `False` | `None` | `False` |
| 5 | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `00000000:D2:00.0` | `[N/A]` | 32418 | 1 | `True` | `False` | `None` | `False` |
| 6 | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `00000000:D5:00.0` | `[N/A]` | 32418 | 1 | `True` | `False` | `None` | `False` |
| 7 | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `00000000:D6:00.0` | `[N/A]` | 32402 | 1 | `True` | `False` | `None` | `False` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)

- **해소된 코드 항목 (`d6db558` §2 / Codex `aea50ed` §3.2~3.4, §3.6):**
  1. `exe54r_stage_b_server_v5_auto.sh` L309~355: `dev25_repro_server.json` 재사용 시 중첩된 `d['input_hashes']`의 7개 SHA와 키 순서, `per_item` 25개 행의 순서·문항 ID·상대 L2·수렴 일치·양쪽 `.meta.json` 대비 `token_ids_sha256` 일치를 모두 검사한다.
  2. `merge_and_manifest_f1200_server_v4.py` L43~81, L204~252: 이어하기 재사용 시 `zstarF.pt.meta.json` 및 `stage_b_server_manifest.json`의 최상위/중첩 키 목록과 순서, `encF_meta_sha256`, 잔차 통계, `dev25_repro_summary`, `f1200_outputs` 전체를 대조한다.
  3. `exe54r_stage_b_server_v5_auto.sh` L33~92, L181~216: 감시 루프가 `TARGET_UUIDS` 전체를 검사하고, `/proc/<pid>/status` 부모 사슬(`LAUNCHER_PID`)과 `--out $O/` 명령줄을 함께 확인하며, `nvidia-smi` 실패 시 `WATCHER_ERROR.flag`를 남기고 소유 자식 PID만 종료한다. 부모는 각 단계 후 및 `STAGE_B_DONE.flag` 직전에 `check_watcher_ok`를 호출한다.
  4. `exe54r_stage_b_server_v5_auto.sh` L21~22, L108: 기존 실패 폴더(`exe54r_stage_b_out`) 재사용을 거부하고 새 출력 폴더(`exe54r_stage_b_out_v5`)를 사용한다.
- **서버 GPU 가용 상태:** `nvidia-smi` 인덱스 `0~3`은 `[GPU requires reset]`(`1, 3`번 `cuda_is_available=False`), 인덱스 `4~7`은 `HRM_repro`가 사용 중(메모리 32402~32418 MiB)이어서 현재 자동 시작 조건을 만족하는 유휴 GPU는 0장이다.

## 4. 하지 못한 것과 이유

- **서버 단계 B 실제 E/Z 추출 착수 보류:** 현재 서버에서 `122f783` §2.1 조건을 만족하는 유휴 GPU가 0장이므로 자동 시작이 트리거되지 않았다(`autostart_triggered=False`). 30분 주기로 서버 상태를 계속 확인하며 조건 충족 즉시 자동 시작한다.
- **로컬 4090 보조 행 생성 진행 중:** 현재 로컬 RTX 4090에서는 첫 번째 보조 행(`Seed 2047 row6_R_P_const`, `F` 1,200문항) 생성이 실행 중이며, 생성·채점이 끝나는 대로 `STATUS-EXE54R-8`로 보고한다. H1 6행이 모두 끝날 때까지 H2 비교 통계(`P_const - 순정`)는 계산하지 않는다.

## 5. 재현 명령

```powershell
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX\prepare_and_test_stage_b_v5.py
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX\runner_v4_metadata_selftest.py
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX\cite_exe54r_status7b.py
```

## 6. 산출물 SHA256

- `status7b_stage_b_v5_and_runner_v4_manifest.json`: `5a8cadc83bfc56432230af70dec8e1c8b9be2f4d4cd6d91dd9c092f7df503cac`
- `exe54r_stage_b_server_v5_auto.sh`: `f6445a34de287336b5c0690a55cb8b32cd20d2296b75625d334aa0a406642087` (bytes=23702, lines=499)
- `v4_gpu13_to_v5_auto.diff`: `c0327ae44cd13c3a40a1a2b2f187bef76e14b844754917c6f24ce2c40cd11ded` (bytes=31601, lines=621)
- `merge_and_manifest_f1200_server_v4.py`: `66eb7ed537ad174cd3d55a0c805e108240ea8e20c7217913e112036d4336eaec` (bytes=13033, lines=282)
- `merge_v3_to_v4.diff`: `5649a255c381430117934c9400f81f85d249170c108f97f96a658aacbf859429` (bytes=11006, lines=218)
- `SHA256SUMS_stage_b_v5_auto.txt`: `e3e70107a3dbc7eb19bc5582c5365caa0580bd8c33191a2f7aaa03511a0ab266` (bytes=541, lines=6)
- `prepare_and_test_stage_b_v5.py`: `21d55e2239f6211d75b07274d86a769f0e714ce9c6cd7de951c3982f8ab0730a` (bytes=58075, lines=1287)
- `stage_b_v5_cpu_selftest.json`: `3a92b8718a59e234e0242d4c9feced5dea7d9d4de572572a17fbb88acd375483` (bytes=6179, lines=181)
- `stage_b_v5_cpu_selftest.log`: `5fcdffa2de0b00e3f5b63c2e033f1dafd221ad63c534c1bfb0e5b09c102f1ce1` (bytes=299, lines=1)
- `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py`: `d40c931bfcddfd88ecf25abd6bf48d31e5963d6ce1dd575ac85b397f3459da22` (bytes=209507, lines=3871)
- `exe54r_v3_to_exe54r_v4.diff`: `4e8fb2d830339c5963e9010bb87ec4b3f7c500615db1d825228f73fa1ee8905b` (bytes=1707, lines=22)
- `codex_grade_local_exe54r.py`: `976bdd519d7579bbd4289fb673ceb9cfce430c560f518c9eb863742cd814ac25` (bytes=4500, lines=100)
- `codex_grade_local_to_exe54r.diff`: `5532ec10e0c7ab21701d8461b9b29e7d08fc6290d7aee38ab2f098b55a3e6b13` (bytes=6432, lines=116)
- `runner_v4_metadata_selftest.py`: `2af86151740dcdc3d36bb8680db1066fd2d2e864a6f32807ac360f0626563842` (bytes=9163, lines=199)
- `runner_v4_metadata_selftest.json`: `8f1eab9e91b5cc323200324181144fdb75237ef1b6e0b11ca052adc89e104736` (bytes=5323, lines=154)
- `runner_v4_metadata_selftest.log`: `794f32220e55f0be1c9682b0b036fb98904e779597e2b8bc069223f583c537cf` (bytes=229, lines=1)
- `v4_cpu_preflight_row6_R_P_const_seed2047_f1200.json`: `9647b0d67b9156e0fae2f0086f5a71e5ba92014e6e23c50b6a64e8b19fbbcc90` (bytes=13569, lines=1232)
- `v4_cpu_preflight_row6_R_P_const_seed2049_f1200.json`: `960dda9b7edd257bcbd8d9a4ae67b04d5fe64ca7599909abee4112aeb9e2738e` (bytes=13569, lines=1232)
- `v4_cpu_preflight_row6_R_P_const_seed2050_f1200.json`: `d24c9cddd087a59f4f076ef17edb0825390e5cde725e2e293ca1ed92a9cc45a8` (bytes=13569, lines=1232)
- `v4_cpu_preflight_row1_pure_seed2047_f1200.json`: `ee32e38f9b4661eec6cb82eaebf25923d1be3e966f6755d45b4465eb43e22575` (bytes=12799, lines=1221)
- `upload_v5_and_poll_server_gpus.py`: `f0f0daac1b8750ab14027a49df4ce028517d2bfa06dfa4c3ab0d7b80a1a22af9` (bytes=7259, lines=201)
- `sftp_upload_stage_b_v5_auto.batch`: `fc5135967361048921b21cf98de942dae712e2790a36dd6335f14ddaec0c5ee8` (bytes=647, lines=7)
- `sftp_upload_stage_b_v5_auto.log`: `12432870ff6b4d8c3b7aa4f11149cdade113b844c6d91366b7fb8e6704d93410` (bytes=959, lines=10)
- `server_v5_upload_and_poll.log`: `7b403b524616212b315d47b41d765050ef616cd15869ec62d43fd3b5ca7638d2` (bytes=13308, lines=711)
- `server_gpu_poll_1448.json`: `e006b35cb5faef6e95d791dc27e2f6e57950db180d2acaff1f694d7e9302a7cf` (bytes=12797, lines=700)
- `cite_exe54r_status7b.py`: `a79a42fc1837b93ee3e96c548ad23bdb706653091576c61e4b9fcb7b2ac75d61` (bytes=18730, lines=293)

## 7. 의견(판정 아님)

- CC 부기(`d6db558`)가 요구한 서버 단계 B 자동 시작 전 4개 보완 사항과 로컬 4090 보조 행 실행용 `v4` 분기 검사가 모두 준비·업로드되었으므로, 이후 30분 주기 서버 확인에서 유휴 허용 GPU가 감지되면 즉시 `exe54r_stage_b_server_v5_auto.sh`를 자동 시작하고 로컬 4090에서는 4개 보조 행 생성·채점을 순차 진행한다.
