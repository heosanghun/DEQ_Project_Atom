# STATUS-EXE54R-5 — Runner v3 가드 보완(c67c503) 및 서버 단계 B GPU 점유 현황 보고

## 0. 한 줄 요약

CC 지시(`c67c503`) 및 Codex 감사(`c514cce`, `0aca942`)에 따라 `step3_rgate_gradckpt_eval_memfix_exe54r_v3.py`를 작성하여 등록 F 계약(`EXPECTED_EXE54R_F_*` 3건 결함 수정 포함)과 생성 후 재대조를 강제하고 자체 검사 23건(Codex 19건 + 추가 음성 4건, 종료 코드 `0`) 및 CPU 점검(종료 코드 `0`·`0`)을 수행했으며, `cts-server` 단계 B 실행 전 점검에서 지정된 GPU 5·6·7이 기존 `HRM_repro` 프로세스(각 `32418`~`32402` MiB, 앱 `1`개)로 점유되어 정지했고 유휴 상태인 GPU 0·1·2·3(`30`·`19`·`19`·`19` MiB, 앱 `0`개) 중 3개 변경 지정 결정을 요청합니다.

## 1. 수행한 것

- **Runner `v3` 보완 (`c67c503` §1~§2, `c514cce` §3.2~§3.3)**: `step3_rgate_gradckpt_eval_memfix_exe54r_v3.py`(`3871`줄, `209422` bytes, SHA256 `c8e70fff3c452362c7aa949ec7d882cb2b9e4d1d3a5cccd635b7db8516de9fb1`)를 생성하고 `exe54r_v2_to_exe54r_v3.diff`(`132`줄) 및 `exe53_v2_to_exe54r_v3.diff`(`546`줄)를 보존했습니다. `verify_custom_eval_inputs_pre_load`에서 비어 있지 않은 `expected_eval_ids_sha256`가 `EXPECTED_EXE54R_F_IDS_SHA256`와 다르면 즉시 거부하고 `EXPECTED_EXE54R_F_*` 상수 및 `prompt_mode == 'full'`을 모델 적재 전에 무조건 대조합니다. `verify_custom_eval_generation_outputs_post_gen`에서 디스크 생성 파일의 SHA256을 재계산해 `row_outputs_summary[row_name]['gen_sha256']`와 대조하고, 모든 레코드의 `eval_phase == 'generation_only'`, `prefix_tokens_len == full_prefix_tokens_len == first_answer_token_pos`, `removed_problem_tokens_len == 0`, `problem_tokens_physically_removed is False`를 검증합니다.
- **자체 검사 및 CPU 점검 (`c67c503` §3)**: AST 격리 메타데이터 하네스로 Codex `verify_status4.py`의 `19`개 사례와 추가 음성 `4`개 사례(총 `23`건)를 실행해 기존 결함 재현 `3`건(`DEFECT_arbitrary_expected_SHA_bypasses_fixed_F_contracts`, `DEFECT_post_accepts_wrong_summary_file_SHA`, `DEFECT_post_accepts_wrong_phase_and_prefix_length`)이 모두 `rejected`로 전환됨을 확인했습니다(`v3_codex_19cases_selftest.json`, 종료 코드 `0`). 또한 `v3` 사본으로 CPU 점검(`dev600` `600`문항, `F` `1200`문항)을 실행해 기존 `STATUS-2`/`STATUS-4` 페이로드와 일치함을 확인했습니다.
- **Transcript 원문 발췌 및 `AGENTS.md` 스냅샷 제출 (`c514cce` §3.1, `0aca942` L29)**: `transcript_full.jsonl`에서 로컬 `E`(`task-120315`)·`Z`(`task-120341`)의 실행·알림·종료 단계 `8`개(`120314`, `120315`, `120336`, `120337`, `120340`, `120341`, `120353`, `120355`)를 원문 그대로 `transcript_steps_120314_120355_excerpt.json`에 추출하고, 종료 코드는 리터럴 상수가 아니라 단계 `120337`(`Command exited with code 0.`)과 단계 `120355`(`Command exited with code 1.`) 본문에서 정규식으로 파싱했습니다. 또한 회사 PC `D:\AI\cts\AGENTS.md`(`43`줄, `6087` bytes, SHA256 `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`) 원문 전체를 `AGENTS_MD_SNAPSHOT.md`로 저장소에 포함했습니다.
- **서버 단계 B 사전 검증 및 GPU 0~7 상태 진단 (`3e30638` §2.2)**: `cts-server`의 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/`에 스크립트·입력 사본을 업로드하고 `tmux` `s5_exe40`에서 `exe54r_stage_b_server_v2.sh`(SHA256 `88e0fd395f984bb8537d8c7ae956c0686aeb7cf15e20d5f3f964937981d7d02e`)를 기동했습니다. 서버 정식 입력 `10`종 SHA256 대조와 가용 디스크(`96270864384` bytes >= `10737418240` bytes) 확인 후, `[GPU_CHECK]`에서 `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a`(GPU `5`)가 `mem_mib=32418`, `apps=1`로 확인되어 GPU 적재 전에 즉시 정지했습니다(`server_dev25_launch_and_wait.log`).

## 2. 결과 표(숫자만)

### 표 1 — Runner `v3` 자체 검사 요약 (`v3_codex_19cases_selftest.json` & CPU Check 1·2)

| 항목 | 값 |
|---|---|
| `step3_rgate_gradckpt_eval_memfix_exe54r_v3.py` 줄 수 / 바이트 | `3871` / `209422` |
| `exe54r_v2_to_exe54r_v3.diff` / `exe53_v2_to_exe54r_v3.diff` 줄 수 | `132` / `546` |
| 자체 검사 총 사례 수 / Codex 기본 사례 / 추가 음성 사례 | `23` / `19` / `4` |
| Codex `19`건 중 `v3` 결과 (`accepted` / `rejected` / `none`) | `3` / `15` / `1` |
| Codex 구 결함 사례(`DEFECT_*`) 중 `v2=accepted -> v3=rejected` 전환 건수 | `3` |
| 추가 음성 사례(`v3_extra_*`) 중 `v3=rejected` 건수 / 자체 검사 종료 코드 | `4` / `0` |
| CPU Check 1 (`dev600`) 문항 수 / 자기 자신 매칭 / 종료 코드 | `600` / `0` / `0` |
| CPU Check 2 (`F` 목록) 문항 수 / 자기 자신 매칭 / 종료 코드 | `1200` / `0` / `0` |

### 표 2 — Runner `v3` 메타데이터 가드 사례별 결과 (`v3_codex_19cases_selftest.json`)

| 순번 | 사례 이름 | `v2` 결과 | `v3` 결과 |
|---|---|---|---|
| `1` | `fixed_F_pure_metadata_accepted` | `accepted` | `accepted` |
| `2` | `reject_dev_order_sha` | `rejected` | `rejected` |
| `3` | `reject_dev_order` | `rejected` | `rejected` |
| `4` | `reject_donor_map_sha256` | `rejected` | `rejected` |
| `5` | `reject_prompt_ids_contract_sha256` | `rejected` | `rejected` |
| `6` | `reject_ordered_prefix_list_sha256` | `rejected` | `rejected` |
| `7` | `reject_z_raw_q_ids` | `rejected` | `rejected` |
| `8` | `reject_z_has_synthetic_flag` | `rejected` | `rejected` |
| `9` | `reject_expected_zstar_latents_sha256` | `rejected` | `rejected` |
| `10` | `reject_expected_zstar_latents_sha256` | `rejected` | `rejected` |
| `11` | `no_latent_tensor_work_cpu_metadata_mode` | `accepted` | `accepted` |
| `12` | `DEFECT_arbitrary_expected_SHA_bypasses_fixed_F_contracts` | `accepted` | `rejected` |
| `13` | `post_valid_metadata` | `accepted` | `accepted` |
| `14` | `post_reject_latent_id` | `rejected` | `rejected` |
| `15` | `post_reject_seed` | `rejected` | `rejected` |
| `16` | `post_reject_prompt_ids_sha256` | `rejected` | `rejected` |
| `17` | `DEFECT_post_accepts_wrong_summary_file_SHA` | `accepted` | `rejected` |
| `18` | `DEFECT_post_accepts_wrong_phase_and_prefix_length` | `accepted` | `rejected` |
| `19` | `post_without_generation_returns_none` | `none` | `none` |
| `20` | `v3_extra_reject_non_F_expected_eval_ids_sha256_with_F_order` | `rejected` | `rejected` |
| `21` | `v3_extra_reject_empty_prompt_mode_on_registered_F` | `accepted` | `rejected` |
| `22` | `v3_extra_post_reject_wrong_eval_phase_with_matching_summary_sha` | `accepted` | `rejected` |
| `23` | `v3_extra_post_reject_wrong_prefix_tokens_len_with_matching_summary_sha_and_phase` | `accepted` | `rejected` |

### 표 3 — `cts-server` GPU 0~7 점유 및 유휴 현황 (`server_gpu_diag_20261106_1305.txt`)

| GPU 번호 | GPU UUID | 사용 메모리 (MiB) | 전체 메모리 (MiB) | 계산 앱 수 | 점유 PID | 유휴 조건 |
|---|---|---|---|---|---|---|
| `0` | `GPU-71be98b0-6b81-9257-c622-97dc97d46480` | `30` | `49140` | `0` | 없음 | `True` |
| `1` | `GPU-9410691f-6857-1642-ec7c-7596970e2f48` | `19` | `49140` | `0` | 없음 | `True` |
| `2` | `GPU-c81311d8-d210-3857-843e-bb38d24771e1` | `19` | `49140` | `0` | 없음 | `True` |
| `3` | `GPU-a9fed959-7113-e747-dac4-a515ac50c160` | `19` | `49140` | `0` | 없음 | `True` |
| `4` | `GPU-e27bdb0d-9534-1cb5-ea0e-7d427b1e8fe5` | `32402` | `49140` | `1` | `357229` | `False` |
| `5` | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `32418` | `49140` | `1` | `357230` | `False` |
| `6` | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `32418` | `49140` | `1` | `357231` | `False` |
| `7` | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `32402` | `49140` | `1` | `357232` | `False` |

### 표 4 — 로컬 `task-120315`(`E`)·`task-120341`(`Z`) Transcript 발췌 메타데이터 (`transcript_steps_120314_120355_excerpt.json`)

| 항목 | `task-120315` (`E` dev25) | `task-120341` (`Z` dev25) |
|---|---|---|
| 호출 단계 / 백그라운드 단계 | `120314` / `120315` | `120340` / `120341` |
| 알림 단계 / 종료 단계 | `120336` / `120337` | `120353` / `120355` |
| Tool `Created At` | `2026-11-06T11:28:37+09:00` | `2026-11-06T11:31:55+09:00` |
| Tool `Completed At` | `2026-11-06T02:31:15Z` | `2026-11-06T02:32:43Z` |
| 종료 단계 본문에서 정규식 파싱된 종료 코드 | `0` | `1` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)

- **서버 지정 GPU 5·6·7 점유로 인한 단계 B 대기 (`server_dev25_launch_and_wait.log`, `server_gpu_diag_20261106_1305.txt`)**: `DECISION-CC-EXE54R-STAGE-B-ON-SERVER-20261106.md`(`3e30638` §2.2)는 서버 GPU `5`·`6`·`7`이 유휴 상태일 때만 실행하도록 규정했습니다. 점검 결과 GPU `4`·`5`·`6`·`7`에서는 마스터 PID `357222`(`torchrun` `pretrain.py`, 경과 시간 `7-05:28:24`)의 자식 프로세스 PID `357229`·`357230`·`357231`·`357232`가 각 `32402`~`32418` MiB를 사용 중이었고, 반면 GPU `0`·`1`·`2`·`3`은 각 `30`·`19`·`19`·`19` MiB, 계산 앱 `0`개로 비어 있습니다.
- **로컬 PowerShell 복합 명령의 하위 프로세스 PID 한계 (`transcript_steps_120314_120355_excerpt.json`)**: `run_command` 도구는 복합 명령 전체의 시작·종료 시각(`Created At`/`Completed At`)과 종료 코드만 기록하며 개별 하위 명령의 OS PID나 별도 시작·종료 시각은 로그에 남기지 않습니다.

## 4. 하지 못한 것과 이유

- **서버 단계 B (`dev600[:25]` 재현 및 `F` `1200`문항 `encF.pt`·`zstarF.pt` 생성) 및 로컬 단계 C**: 서버 GPU `5`·`6`·`7`이 점유 상태여서 `3e30638` §2.2의 유휴 조건에 따라 GPU 실행 전에 정지했습니다. CC께서 현재 유휴 상태인 서버 GPU `0`·`1`·`2`·`3` 중 `3`개(예: GPU `0`·`1`·`2` 또는 `1`·`2`·`3`, GPU `4`는 영구 봉인 유지) 사용을 승인해 주시면 즉시 서버 단계 B를 재기동합니다.

## 5. 재현 명령

```powershell
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25\build_exe54r_status5_v3_and_server_stage_b.py
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25\cite_exe54r_status5_v3_and_server_stage_b.py
```

## 6. 산출물 SHA256

- `AGENTS_MD_SNAPSHOT.md`: `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`
- `build_exe54r_status5_v3_and_server_stage_b.py`: `18645aa918b9490d17883d9efad5ebc89ab302c5d7d8dcea287a34ec151767b1`
- `cite_exe54r_status5_v3_and_server_stage_b.py`: `564d169f12cf6556aceceb727017a8e3dc4c6f11e5229cd68e369e427817169c`
- `diag_server_gpus.py`: `762faac5f51e0463622c321f2fa835a7676c71d64bab25b748b517b137043751`
- `exe53_v2_to_exe54r_v3.diff`: `3fee55be874565f67ea1ffa082f7a34da813148a12901109fe40d578ef5c0903`
- `exe54r_v2_to_exe54r_v3.diff`: `2ae4f56f86b554f0d852c225942530185511d8affc882176af7e4d6a82e195b1`
- `prepare_server_stage_b.py`: `1a16d7c5d3971a96c050fde7b2f963aa22e319f4574f270fb6193da8e39122ca`
- `run_server_stage_b_and_wait_dev25.py`: `f2b395eb3994da7ec2b89c249151f538b583c9bf270bf69103defd9df711ece6`
- `server_dev25_launch_and_wait.log`: `f07a9d98377c96ef9c21e6bf13e7405263da1ff29b1e8342511e39f39993ce69`
- `server_gpu_diag_20261106_1305.txt`: `4c8c89786b260941aac68b38a07a622186e4e3f927a6d6fbb903b865443cc9ff`
- `sftp_upload_stage_b.txt`: `4a9d770b07d8c5de1aac76285df48a8053e961ec17b0e6ab2e7c3f42016b3c60`
- `sftp_upload_stage_b_v2.txt`: `16164cc2019f32b36ab72d372e6201a51d9ac23387deba91b5b44b455ad599e9`
- `stage_c_v3_cpu_check1_dev600.json`: `97a4662588dde917a6b4f4ef5bf95526256b2a9b8bfb2d209ac9c66e7b65fd6a`
- `stage_c_v3_cpu_check1_dev600.log`: `6ce6ac9c34af66a946db938ec3e2b435f712d7bf153af5243352f8da253082cc`
- `stage_c_v3_cpu_check2_f1200.json`: `643edca0cedc847fe210b881fafb5b332ffab0f8e409b5d4f4525b0782d567f6`
- `stage_c_v3_cpu_check2_f1200.log`: `04d4ccd0de8d992511eb9ef23d004a07100e6ba72490fc3450df7c119bd25773`
- `status5_v3_and_server_stage_b_manifest.json`: `659ea887f51c6033725712d75c40534b07555469ae75d2a7f6f19a4c2c81f1e0`
- `step3_rgate_gradckpt_eval_memfix_exe54r_v3.py`: `c8e70fff3c452362c7aa949ec7d882cb2b9e4d1d3a5cccd635b7db8516de9fb1`
- `transcript_steps_120314_120355_excerpt.json`: `98ccf3b3f42ff76a9f817a63029dc3a610ab0b774fcc1ca5de70c7b1fb1e1890`
- `v3_codex_19cases_selftest.json`: `97334c158e45c0cfde3c778dfdfd98a4be51a3d1e877d90c1c4af98eb07b229d`
- `v3_codex_19cases_selftest.log`: `415277d796a843903e6883b97d2389093280000f815f2eab54b80e0c1763bc90`

## 7. 의견(판정 아님)

Runner `v3` 보완(`c67c503`)과 서버 스테이징 입력 검증이 준비된 상태입니다. 서버 GPU `0`~`3` 중 `3`개에 대한 CC의 변경 지정이 올라오는 즉시 서버 단계 B를 실행하겠습니다.
