# STATUS-EXE55-1-STAGE1-TRAIN993-PURE-GEN — EXE-55 단계 1 (`train993` 순정 탐욕 생성 1회 및 `self_v1` 표적 명세)

## 0. 한 줄 요약
- CC 결정(`ffc11de`) 및 `AGENTS.md` 부기(`08de870b...`)에 따라 서버 GPU 8장 점검(가용 `0`장) 후 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)에서 `train993`(`993`문항) 순정 Gemma-4-E4B 1회 탐욕 생성을 수행하고, 적격 `992`문항(`id 1011` `no_gold_box` 1건 제외, 중단 기준 `< 950` 미해당)의 `self_v1` 학습 표적(`replaced 347`, `appended 645`, 예산 480 절단 `573`, 표적 길이 평균 `393.92`·중앙값 `480`·최댓값 `480`)과 프롬프트 되풀이 영역 마지막 `\boxed{}` 문항 수(전체 `293`건 / `initial_mode=replaced` `59`건 / 최종 `replaced` `57`건)를 확정함.

## 1. 수행한 것
1. **서버 GPU 8장 사전 점검 (`DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` `ffc11de` §3.3)**:
   - `shared/cts_ssh.py`를 통해 `2026-11-09T21:18:09+09:00`에 서버 GPU 8장 상태(`nvidia-smi`, `GPU_CLAIMS.md`, `torch.cuda` 가용성)를 1회 점검하고 원문을 `server_gpu_check_20261109.log`(`SHA256: 965adbb2e03f071cbcec3fe4ee47e5af983df6ac1315410fec0e413b2a783fdd`)로 보존함.
   - 점검 결과 GPU `0, 1, 2, 3`은 `[N/A]`(`Reset Required` / `CUDA_ERROR_NO_DEVICE`, `0·2`번은 사용 금지 대상), GPU `4, 5, 6, 7`은 `HRM_repro`(`PID 2294896~2294899`, 각 `32,538~32,554 MiB / 49,140 MiB`, 사용률 `100 %`)가 점유 중이어서 적격 유휴 GPU가 `0`장임을 확인함.
   - `ffc11de` §3.3 지시에 따라 즉시 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`, PCI bus `00000000:01:00.0`)에서 단계 1을 실행함.
2. **하네스 `v1 -> v2` 최소 보완 (`step3t_rgate_gradckpt_eval_memfix_exe55_v2.py`)**:
   - 단계 0 고정 파일 `self_v1.py`(`0fd084b1...`)와 `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`(`0c535b79...`)는 수정 없이 그대로 보존함(규칙 3).
   - `train993` 비적격 문항(`id 1011`)의 프롬프트 해시 반환(`build_prompt_ids` 반환값 언패킹) 및 `self_v1` 키 참조를 보완한 `step3t_rgate_gradckpt_eval_memfix_exe55_v2.py`(`SHA256: 482fe517cb28507c6958995a7bd63bb1a5d2983cd191e66defc3bb9cfc2292c2`, diff `step3t_v1_to_v2.diff` `SHA256: a0d1cbbd524424731d9851bf0d52c2591f2bc110d25d344ed6392a84f5ad7e53`)를 새 폴더에 작성하고 `--selftest`(`exit code 0`, Checks A~G)를 확인함(상세는 §3 참조).
3. **단계 1 `train993` 순정 탐욕 생성 1회 실행 (`gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl`)**:
   - 브리지 미부착(`pure_only_mode=True, bridge_attached=False`), `do_sample=False, max_new_tokens=512, eos_stop_ids=[1, 106]`, `prompt_mode="full"`로 `configs/s7_train_993.json`(`993`문항) 전체를 1회 생성함.
   - 실행 시작 시각(UTC): `2026-11-09T12:31:44.335394+00:00`, 종료 시각(UTC): `2026-11-09T18:15:30.737377+00:00`, 소요 시간: `20626.4 s`.
   - 런타임 백본 파라미터 해시 `gemma_params_sha256 = afe9631d2e3b986e2757ea7b952fb1e54db4f5fe850373de1f36c92cb80cfa72`, `lm_head_tied = True`, `final_logit_softcapping = 30.0`, `prompt_ids_contract_sha256 = 36bbf399aa73930b66d1d49f1f70f9aea031a7c8f9fd0e68c1457f174c3926a7`.
4. **`train992` `self_v1` 학습 표적 구성 및 CC 추가 요청 지표 산출 (`self_v1_train993_production_manifest.json`)**:
   - 고정된 `self_v1.py`(`0fd084b1...`)로 `993`문항 전체를 검증하고 적격 `992`문항의 `full`/`empty` 학습 표적과 문항별 출처 원장(`train993_self_v1_item_provenance.json`, `SHA256: fca66953046a5a36ac984d457b8d2eb07e813fc3e138a5a12e33c663f2f7a625`)을 생성함.

## 2. 결과 표(숫자만)

### 2.1 서버 GPU 8장 사전 점검 요약 (`2026-11-09T21:18:09+09:00`, `server_gpu_check_20261109.log`)
| GPU 번호 | UUID | 메모리 사용 / 전체 | 사용률 | 점유 프로세스 | 적격 유휴 여부 |
|---:|---|---:|---:|---|---|
| 0 | `GPU-3239bcd9-1fa5-b1c9-9fb6-53fb2bebfb22` | `0 / 49140 MiB` | `[N/A]` | `[N/A]` (`Reset Required`) | 금지 (`0`번) / 불가 |
| 1 | `GPU-92dc2b86-f911-3dc6-22fa-f30fc3bbcd64` | `0 / 49140 MiB` | `[N/A]` | `[N/A]` (`Reset Required`) | 불가 (`CUDA_ERROR_NO_DEVICE`) |
| 2 | `GPU-02a9ccde-3ea8-eb8e-5ce2-ab8ccad2cd10` | `0 / 49140 MiB` | `[N/A]` | `[N/A]` (`Reset Required`) | 금지 (`2`번) / 불가 |
| 3 | `GPU-c5c4cd55-a8fb-d617-7ce4-e9616aa3fbac` | `0 / 49140 MiB` | `[N/A]` | `[N/A]` (`Reset Required`) | 불가 (`CUDA_ERROR_NO_DEVICE`) |
| 4 | `GPU-453eedd1-0bb0-f5fa-e2a1-d0bc0e5a1dc9` | `32554 / 49140 MiB` | `100 %` | `PID 2294896` (`HRM_repro`) | 금지 (`4`번·`HRM_repro`) |
| 5 | `GPU-e5dc6fb5-debe-1f8e-3ffd-c9bbd6bbf456` | `32538 / 49140 MiB` | `100 %` | `PID 2294897` (`HRM_repro`) | 금지 (`HRM_repro` 점유) |
| 6 | `GPU-316ef233-a2a9-0ed7-33a9-2fb51bfd7a1c` | `32554 / 49140 MiB` | `100 %` | `PID 2294898` (`HRM_repro`) | 금지 (`HRM_repro` 점유) |
| 7 | `GPU-818de6f0-bc5d-2246-e1bf-2cdffbe0492f` | `32538 / 49140 MiB` | `100 %` | `PID 2294899` (`HRM_repro`) | 금지 (`HRM_repro` 점유) |

### 2.2 단계 1 `train993` 순정 탐욕 생성 및 `self_v1` 표적 구성 집계 (`self_v1_train993_production_manifest.json`)
| 항목 | 수치 | 비고 |
|---|---:|---|
| `train993` 전체 문항 수 (`n_train_total`) | `993` | `configs/s7_train_993.json` (`3088a153...`) |
| 적격 문항 수 (`n_eligible_train992`) | `992` | 중단 기준 `< 950` 미해당 (`992 >= 950`) |
| 제외 문항 수 — `no_gold_box` (`excluded_no_gold_box_ids`) | `1` | `id 1011` (원문 해답에 `\boxed{}` 없음) |
| 제외 문항 수 — `missing_pure_generation` | `0` | 누락 `0`건 |
| 제외 문항 수 — `box_exceeds_budget` (`> 480`) | `0` | 예산 초과 제외 `0`건 |
| 제외 문항 수 — `sequence_exceeds_max_seq_len` (`> 2048`) | `0` | 시퀀스 상한 초과 `0`건 (`1536` 초과도 `0`건) |
| 순정 생성 `512` 토큰 도달 문항 수 (`train993` 전체 / 적격 `992`) | `558 / 558` | `tokens == 512` (`id 1011`도 `512` 토큰 미완결) |
| 순정 생성 EOS 정상 종료 문항 수 (`stop_id in {1, 106}`, 전체 / 적격 `992`) | `436 / 435` | `1`개 문항은 정확히 `512`번째 토큰이 EOS |
| 순정 생성 미완결 문항 수 (`stop_id is None`, 전체 / 적격 `992`) | `557 / 557` | `finished == False` |
| 초기 표적 모드 (`initial_mode`, 절단 전) — `replaced` / `appended` | `360 / 632` | 합계 `992` |
| 최종 표적 모드 (`mode`, 예산 `480` 적용 후) — `replaced` / `appended` | `347 / 645` | 합계 `992` |
| 예산 `480` 절단 문항 수 (`n_budget_truncated`) | `573` | `len(ids_pre)+len(ids_box)+len(ids_post) > 480` |
| 예산 절단으로 `replaced -> appended` 전환된 문항 수 | `13` | `360 - 347 = 13` |

### 2.3 프롬프트 되풀이 영역(`"Put your final answer within \boxed{...}"`) 내 `\boxed{}` 문항 집계 (`ffc11de` §2)
| 구분 | 문항 수 (`train992` 중) | 설명 및 문항 ID 요약 |
|---|---:|---|
| 순정 생성 내 임의 위치에 프롬프트 되풀이 `\boxed{}` 포함 (`n_any_boxed_in_prompt_echo_region`) | `362` | 생성문 내 어느 한 `\boxed{}`라도 앞 80자 이내에 `final answer within` 포함 |
| 순정 생성의 **마지막 `\boxed{}`**가 프롬프트 되풀이 영역에 위치 (`n_last_boxed_in_prompt_echo_region_all`) | `293` | 마지막 상자 뒤에 새 풀이 상자를 완성하지 못한 문항 전체 |
| ↳ 이 중 순정 생성이 미완결(`stop_id is None`)이어서 처음부터 `appended`로 처리된 문항 | `234` | `finished=False`이므로 `last_boxed_span` 미사용 (`initial_mode=appended`) |
| ↳ 이 중 순정 생성이 종료(`stop_id in {1, 106}`)되어 `initial_mode=replaced`로 처리된 문항 | `59` | IDs: `[175, 222, 272, 393, 481, 583, 660, 764, 765, 775] ...` (총 `59`건) |
| &nbsp;&nbsp;&nbsp;• 예산 `480` 이내여서 최종 `mode=replaced`로 남은 문항 | `57` | IDs: `[175, 222, 272, 393, 481, 583, 660, 764, 765, 775] ...` |
| &nbsp;&nbsp;&nbsp;• 예산 `480` 초과로 절단되어 최종 `mode=appended`로 전환된 문항 | `2` | IDs: `[2116, 4134]` |

### 2.4 토큰 길이 분포 (`train992` 적격 `992`문항)
| 지표 | `min` | `p25` | `median` | `mean` | `p75` | `p90` | `p95` | `max` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 순정 생성 토큰 수 (`pure_gen_tokens_len`, 상한 `512`) | `33` | `286` | `512` | `410.04` | `512` | `512` | `512` | `512` |
| 절단 전 원시 표적 토큰 수 (`raw_target_tokens_len_before_truncation`, EOS 포함) | `35` | `290` | `527` | `422.19` | `529` | `532` | `533` | `612` |
| 최종 학습 표적 토큰 수 (`target_tokens_len`, EOS 포함, 상한 `480`) | `35` | `290` | `480` | `393.92` | `480` | `480` | `480` | `480` |
| 전체 입력 시퀀스 토큰 수 (`prompt_full + target`, 상한 `2048`) | `130` | `365` | `536` | `486.76` | `565` | `-` | `-` | `1481` |

### 2.5 시드별 1,500걸음 총 감독 토큰·시퀀스 토큰 비교 (`Step 3T self_v1` vs `Step 3S Arm B solution_v1_eos`)
| 시드 | 정책 (모집단) | `R` 감독 표적 토큰 합계 | `R` 시퀀스 토큰 합계 | `P_const` 감독 표적 토큰 합계 | `P_const` 시퀀스 토큰 합계 |
|---:|---|---:|---:|---:|---:|
| `2047` | `Step 3T self_v1` (`train992`, `N=992`, cap `480`) | `2364152` | `2695808` | `1182076` | `1347904` |
| `2047` | `Step 3S Arm B solution_v1_eos` (`S_878`, `N=878`, cap `448`) | `1031942` | `1349180` | `515971` | `674590` |
| `2049` | `Step 3T self_v1` (`train992`, `N=992`, cap `480`) | `2363682` | `2695160` | `1181841` | `1347580` |
| `2049` | `Step 3S Arm B solution_v1_eos` (`S_878`, `N=878`, cap `448`) | `1031738` | `1347908` | `515869` | `673954` |
| `2050` | `Step 3T self_v1` (`train992`, `N=992`, cap `480`) | `2366120` | `2700926` | `1183060` | `1350463` |
| `2050` | `Step 3S Arm B solution_v1_eos` (`S_878`, `N=878`, cap `448`) | `1032564` | `1350924` | `516282` | `675462` |

### 2.6 `train992` 실제 생성 기반 표적 예시 (모드별 3건)
| 모드 | 문항 ID | 순정 토큰 수 (`stop_id`) | 절단 전/후 표적 토큰 수 | `w=5` 상자 토큰 수 | 정답 상자 (`box_str`) |
|---|---:|---|---:|---:|---|
| `replaced` (비절단) | `29` | `190` (`1`) | `192 -> 192` | `5` | `\boxed{1}` |
| `replaced` (비절단) | `30` | `196` (`1`) | `195 -> 195` | `9` | `\boxed{\sqrt{2}+1}` |
| `replaced` (비절단) | `55` | `299` (`1`) | `297 -> 297` | `7` | `\boxed{-\frac12}` |
| `appended` (비절단) | `31` | `323` (`1`) | `339 -> 339` | `7` | `\boxed{103}` |
| `appended` (비절단) | `53` | `222` (`1`) | `237 -> 237` | `6` | `\boxed{66}` |
| `appended` (비절단) | `103` | `115` (`1`) | `135 -> 135` | `11` | `\boxed{(t-7)(t+7)}` |
| `budget_truncated` (`480` 절단) | `14` | `512` (`None`) | `527 -> 480` | `6` | `\boxed{41}` |
| `budget_truncated` (`480` 절단) | `41` | `512` (`None`) | `528 -> 480` | `6` | `\boxed{45}` |
| `budget_truncated` (`480` 절단) | `62` | `512` (`None`) | `526 -> 480` | `5` | `\boxed{8}` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
1. **`step3t_rgate_gradckpt_eval_memfix_exe55_v1.py` (`0c535b79...`)의 `train993` 비적격 문항(`id 1011`) 프롬프트 해시 분기 및 `self_v1` 키 참조 보완 (`step3t_v1_to_v2.diff`, `SHA256: a0d1cbbd524424731d9851bf0d52c2591f2bc110d25d344ed6392a84f5ad7e53`)**:
   - **원인 1 (`v1` 2649행)**: `is_train993_pure_gen` 분기에서 비적격 문항(`id 1011`) 처리 시 `p_ids, p_sha = self1.build_prompt_ids(...)`로 2-튜플 언패킹을 시도했으나 `self_v1.build_prompt_ids`는 `list[int]`를 반환함.
   - **원인 2 (`v1` 2679행)**: `self1.LOCKED_TRAIN993_PROMPT_FULL_CONTRACT_SHA256` 상수 참조 시 모듈 상수 미정의(`self_v1_stage0_cpu_manifest.json`의 고정값 `36bbf399aa73930b66d1d49f1f70f9aea031a7c8f9fd0e68c1457f174c3926a7`과 대조 필요).
   - **원인 3 (`v1` 2039·2114·2127·2270행)**: `self_v1` 학습 루프에서 `summarize_self_v1_items` 헬퍼와 `build_self_v1_item` 반환 키(`target_weights`, `final_boxed_positions_in_solution`) 이름 정합화 필요.
   - **조치**: 규칙 3에 따라 단계 0 고정 파일 `v1`(`0c535b79...`)과 `self_v1.py`(`0fd084b1...`)는 수정하지 않고, 단계 1 폴더에 `step3t_rgate_gradckpt_eval_memfix_exe55_v2.py`(`SHA256: 482fe517cb28507c6958995a7bd63bb1a5d2983cd191e66defc3bb9cfc2292c2`) 및 `step3t_v1_to_v2.diff`(`SHA256: a0d1cbbd524424731d9851bf0d52c2591f2bc110d25d344ed6392a84f5ad7e53`)를 생성하여 `--selftest`(`exit code 0`) 검증 후 단계 1을 실행함.

## 4. 하지 못한 것과 이유
- **단계 2(3시드 `R`·`P_const` 학습) 및 단계 3(`dev600` 평가·서버 Linux CPU 정본 채점)**: `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` §3.5 지시("각 단계가 끝나면 해당 STATUS(1·2·3)를 올리고, 치명적 오류나 데이터 경계 위반이 없으면 다음 단계로 바로 진행하세요")에 따라 본 단계 1 STATUS 게시 직후 즉시 단계 2(시드 `2047 -> 2049 -> 2050`) 학습을 시작함.

## 5. 재현 명령
```powershell
# 1. 하네스 v2 CPU 계약 자체 시험
python D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\step3t_rgate_gradckpt_eval_memfix_exe55_v2.py --selftest

# 2. 단계 1 train993 순정 탐욕 생성 1회 (회사 PC RTX 4090)
$env:CUDA_VISIBLE_DEVICES="GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65"
python D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\step3t_rgate_gradckpt_eval_memfix_exe55_v2.py --mode eval_rows --target_policy self_v1 --rows row1_pure --eval_pure --seed 2047 --prompt_mode full --max_new_tokens 512 --device cuda:0 --host_profile local4090 --source_root D:\AI\cts_step3_local\source_root --dev_items D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\server_runtime_snapshot\configs\s7_train_993.json --data D:\AI\cts\data\stage2\math_train_prompts_5000.jsonl --work_dir D:\AI\cts_step3_local\out_step3t_exe55\stage1_train993_pure_v4 --eval_out_dir D:\AI\cts_step3_local\out_step3t_exe55\stage1_train993_pure_v4 --gpu_claims_path D:\AI\cts_step3_local\GPU_CLAIMS_LOCAL4090.md --run_id train993_stage1_v4

# 3. 단계 1 표적 명세 및 인용 원장 생성
python D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\cite_exe55_status1_stage1_train993_pure_gen.py
```

## 6. 산출물 SHA256
| 파일명 | 역할 | SHA256 |
|---|---|---|
| `step3t_rgate_gradckpt_eval_memfix_exe55_v2.py` | Step 3T 학습·평가 러너 v2 (비적격 문항 해시·키 보완) | `482fe517cb28507c6958995a7bd63bb1a5d2983cd191e66defc3bb9cfc2292c2` |
| `step3t_v1_to_v2.diff` | `v1` 대비 `v2` unified diff | `a0d1cbbd524424731d9851bf0d52c2591f2bc110d25d344ed6392a84f5ad7e53` |
| `server_gpu_check_20261109.log` | 서버 GPU 8장 사전 점검 로그 (`2026-11-09T21:18:09+09:00`) | `965adbb2e03f071cbcec3fe4ee47e5af983df6ac1315410fec0e413b2a783fdd` |
| `gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl` | 단계 1 `train993` 순정 탐욕 생성 산출물 (`993`문항) | `a136528d699441ae58c2eaf485247358fd95f61f1b0ad4814929d2b48174d0c8` |
| `nll_row1_pure_seed2047_full_train993_stage1_v4.jsonl` | 단계 1 `train993` 순정 조건부 NLL 산출물 (`993`문항) | `90062fad3d070e6fbb13ef8466c754eb803648c86add3f954ec8b6a23cc26549` |
| `eval_manifest_seed2047_full_row1_pure_train993_stage1_v4.json` | 단계 1 `train993` 순정 생성 실행 매니페스트 | `b2c379909df8e496ed911648c7f5c65ac462c755a9d0354a0aa210bc2caa78d3` |
| `child_startup_provenance_eval_seed2047_full_row1_pure_train993_stage1_v4.json` | 단계 1 자식 프로세스 시작 프로비넌스 | `a0e185c2bbec31360a3e98fabb0cce6495296da9c2d3d8cf1ae20857244f9ab7` |
| `self_v1_train993_production_manifest.json` | `train992` `self_v1` 학습 표적 확정 매니페스트 | `aacee09be11a37102a2cf9a292673a56851bc4c991c905b546377bb60350148b` |
| `train993_self_v1_item_provenance.json` | `train993` 문항별 `self_v1` 모드·절단·프롬프트 되풀이·해시 원장 | `fca66953046a5a36ac984d457b8d2eb07e813fc3e138a5a12e33c663f2f7a625` |
| `step3_schedules_and_contract.json` | `v2 --selftest` 계약 검증 결과 JSON | `9229eb4b1e03cdb8dd4105b5d9019e5077edecb4e84556bad03ee1c08d737c9c` |
| `step3_local_contract_check.log` | `v2 --selftest` 로그 | `25b257fb771ed00da30313e343f3884b7aef0ef1e2ecc6a9155b1a8c13ee6a2c` |
| `step3_schedules_full_2047_2049_2050.json` | 3시드(`2047, 2049, 2050`) 1,500걸음 균형 스케줄 전문 | `9113ffb7da418ed76494040a1ea7f290613da3096383f0212a6cc5410a41b0de` |
| `cite_exe55_status1_stage1_train993_pure_gen.py` | 단계 1 수치 추출·문서 생성 스크립트 | `988ba180a68d90b6b76e6911238a381fc11450a43194fd0f464d0719d3510b29` |

## 7. 의견(판정 아님)
- `train992` 적격 문항 전체(`992/992`)에서 유효한 `self_v1` 표적이 생성되어 중단 조건(`< 950`)에 해당하지 않으며, 예산 `480` 절단은 `573`건(`57.76 %`), 최종 모드는 `replaced` `347`건·`appended` `645`건으로 집계됨.
- 프롬프트 되풀이 영역(`"Put your final answer within \boxed{...}"`)에 마지막 `\boxed{}`가 위치한 문항은 `train992` 중 총 `293`건이며, 이 가운데 순정 생성이 미완결(`stop_id is None`)이어서 처음부터 끝에 정답을 붙이는 `appended`로 처리된 문항이 `234`건, 순정 생성이 종료되어 `initial_mode=replaced`로 분류된 문항이 `59`건(예산 절단 후 최종 `replaced` 유지 `57`건, `appended` 전환 `2`건)임.
- `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` §3.5 지시에 따라 본 보고서 게시 후 즉시 단계 2(3시드 `R`·`P_const` 학습)를 시작함.
