# STATUS-EXE54R-12B — H1 6행 깨끗한 환경 재기동(`r2`) 기동 직후 5분 내 확인 보고 (`9f9d95e` §2.2–§2.3)

## 1. 기존 `r1` 기록 보존 및 `r2` 실행기 사본 diff·SHA256 (`9f9d95e` §2.1–§2.2)

- 지시문 커밋: `9f9d95ec7af373bc3e70e603b9753500b8f16b26` (`INBOX/20261025-0210-CC-x8a-rootcause/DECISION-CC-EXE54R-H1-RELAUNCH-NO-SITECUSTOMIZE-20261107.md`)
- 평가 하네스 스크립트(수정 없음): `step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py` (SHA256 `58186bdb52dfae32e97ea6c9b65b690d8e487aaa15dfc53d9686c7792ba93138`)
- 보존된 `r1` 실행기: `run_h1_6rows_and_grade_v3r1.py` (SHA256 `2e8fda98e0cd390de1d4117228736007b72b4a810490d962d6303146af9cf649`)
- 보존된 `r1` 로그: `eval_seed2047_armb_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.log` (SHA256 `98b0c93e6b18133b8a5deea355898d9ea52cb840f0bae4a45c492cab9cebd395`)
- 보존된 `r1` provenance: `process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json` (SHA256 `28ad9f5c36df35d52fb7be3bcba4df803efd27c4f2d83fb3c0288baa09149fe4`, `returncode = 1`, `elapsed_seconds = 21.86`, `gen_matched_file = None`, `gen_shuffled_file = None`)
- 새 실행기 사본(`r2`): `run_h1_6rows_and_grade_v3r2.py` (SHA256 `6b53b67e46b696f0f53306f392257ba06b19b8c711464d7c058caee4a435b3a9`)
- `r1` 대 `r2` diff 파일: `run_h1_6rows_and_grade_v3r1_vs_v3r2.diff` (SHA256 `677f4b515a8fc41ed177fc4b74c467bd8cde88ec6c4f2fe97b580d16000fc884`)

## 2. 기동 직후 5분 내 점검 수치 (`9f9d95e` §2.3)

| 점검 항목 | 관측값 | 출처 포인터 |
|---|---|---|
| `run_id` | `f1200_exe54r_r2` | `/relaunch_r2/run_id` |
| 자식 프로세스 PID (`child_pid`) | `86640` | `/child_pid` |
| 시작 메타 수집 시각 (`collected_at_utc`) | `2026-11-07T11:20:09.311884+00:00` | `/collected_at_utc` |
| `sitecustomize_loaded` (`0` = 미적재) | `0` (`False`) | `/sitecustomize_loaded` |
| `usercustomize_loaded` (`0` = 미적재) | `0` (`False`) | `/usercustomize_loaded` |
| 자식 `PYTHONPATH` 환경변수 (`pythonpath_env`) | `""` | `/site_status/pythonpath_env` |
| `--expected_eval_ids_sha256` 인자 대 디스크 `F_ids.json` SHA256 | `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79` / `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21` | `/relaunch_r2/expected_eval_ids_sha256_arg` |
| `--expected_enc_latents_sha256` 인자 대 디스크 `encF.pt` SHA256 | `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786` / `e7775b8a7c69b6878ef77b446005e2d087dd1019a6940b60d1ee32a1d5bfcd79` | `/relaunch_r2/expected_enc_latents_sha256_arg` |
| `--expected_zstar_latents_sha256` 인자 대 디스크 `zstarF.pt` SHA256 | `D:\AI\cts_step3_local\GPU_CLAIMS_local.md` / `9ee9bc5c7575a2a1af9bc1288135a08b8720674ae4dc3d30bb770f89f5f7d786` | `/relaunch_r2/expected_zstar_latents_sha256_arg` |
| 두 latents SHA256 및 `z_src == encF` 1,200문항 일치 검사 (`1` = 확인) | `1` | `/relaunch_r2/latents_sha_and_z_src_parity_check_passed_int` |
| 첫 문항 생성 시작 여부 (`1` = 시작 및 디스크 기록 확인) | `1` | `/relaunch_r2/first_item_generation_started_int` |
| 첫 생성 문항 (`id` / `row` / `seed` / `latent_id` / `tokens` / `stop_id`) | `id=778`, `row=row4_R_Z_matched`, `seed=2047`, `latent_id=778`, `tokens=171`, `stop_id=1` | `/relaunch_r2/first_generated_item_id` |
| 점검 시점까지 디스크에 기록된 생성 문항 수 (`flushed_items_count_at_check`) | `12` | `/relaunch_r2/flushed_items_count_at_check` |

## 3. 진행 순서

- 현재 RTX 4090에서 H1 6행(`2047 -> 2049 -> 2050`, 각 시드 내 `row4_R_Z_matched -> row5_R_Z_shuffled`)이 순서대로 실행 중이다.
- H1 6행이 모두 끝난 뒤에 마지막으로 `row1_pure` 1행을 실행하고, 서버 Linux CPU 정본 채점(`8b960d6`) 및 로컬 `v3_r1` 채점을 수행한다.
