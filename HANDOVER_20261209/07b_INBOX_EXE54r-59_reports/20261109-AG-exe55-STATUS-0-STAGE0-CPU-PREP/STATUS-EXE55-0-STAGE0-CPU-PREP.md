# STATUS-EXE55-0 — Stage 0 CPU Preparation, `self_v1.py` & `step3t` Harness Diffs, and Unit Verification (`EXE-261109-55` §6.1)

## Provenance Header
- **Git Commit (`CTS_file` HEAD at start)**: `f25a744f51caae81b0e5d1065c6d3e6848b6e408`
- **Primary Directive**: `INBOX/20261025-0210-CC-x8a-rootcause/EXE-261109-55-SELF-TARGET-STEP3T.md` (`SHA256: 45498b6e1c649c458b6b0e50acb739d510971ae4a28abe830af9806fae298f7b`)
- **Codex Preregistration Audit**: `OUTBOX/20261109-EXE55-CC-STEP3T-PREREG-DELTA/REPLY-CC-AG.md` (`SHA256: 8a1b81c432970c9988ef0e469de84fabd391ef42dbc829925e1b3bfa588a1acb`) & `AUDIT.json` (`SHA256: eff3a4cba1c65c2a2162bc0831aa8fa4d0cf864b365bf2c913c9359831e5f6ea`)
- **Citation Generator Script (`cite_exe55_status0_stage0_cpu_prep.py`)**: `653db9307e5a4359ca2b869d204d15d2eeeb79d3d7de02985f82b40606156806`
- **Target Builder Script (`self_v1.py`)**: `0fd084b1913e382ec8d7bb22167f98467a64ff05b676560b938b6db5cd7491d8`
- **Step 3T Harness Script (`step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`)**: `0c535b7905dd3b7338a1453f95a2f7df627e129e4cd57b775639297025ab06da`
- **Stage 0 CPU Manifest (`self_v1_stage0_cpu_manifest.json`)**: `d537ce369a5dda9291a62c0ba350f9a3baf2614ffa82ef5d98a40315f300457a`
- **Step 3T CPU Selftest JSON (`step3t_schedules_and_contract.json`)**: `550a246baf8c7f004e36b9acbe3fa2dbac2dae781dad88cf1919384581e458d2`
- **Config / Split SHA256 (`s7_train_993.json` / `p6_item_order.json`)**: `3088a153f1d7ffabf77423a9354cd97795b9dae2daa7f429255bacfd4293784c` / `6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c`
- **Seed**: `2026` (CPU unit verification) / `[2047, 2049, 2050]` (schedule & token-budget audit)
- **GPU**: `none` (Stage 0 CPU-only preparation and unit verification)
- **Start / End Time (UTC)**: `2026-11-09T12:05:44.719349+00:00` ~ `2026-11-09T12:05:44.855354+00:00`

---

## 0. 한 줄 요약
- `EXE-261109-55` §6.1(단계 0, CPU 전용) 및 Codex 사전등록 감사(`f25a744`)에 따라 로컬 전체의 `train993` 순정 생성본 유무를 전수 점검(`0`건 확인; X5 `0c026ea2...`는 §3.1에 따라 제외)하고, `g2v10_train.py`(`48b71ffb...`)의 X5 표적 규칙·예산 절단·가중 손실(`w = 5.0`)을 그대로 구현한 `self_v1.py`와 `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`(unified diff 2종 포함)를 작성하여 `dev600` 실제 순정 생성문 `600`문항 및 `train993` `993`문항(`train992_elig = 992`, `id=1011` `no_gold_box` 1건 제외, 예산·길이 제외 `0`건) CPU 단위 시험을 마쳤습니다.

---

## 1. 수행한 것 (`EXE-261109-55` §6.1 & Codex `f25a744` 대조)
1. **기존 `train993` 순정 생성 파일 유무 전수 점검 (`EXE-261109-55` §3.1, §6.1)**:
   - 검색 경로: `D:/AI/CTS_file/INBOX, D:/AI/cts/configs, D:/AI/cts/data, D:/AI/cts/results_s7, D:/AI/cts/handoff, D:/AI/cts_step3_local`
   - Step 3S 프롬프트·디코드 규약(`prompt_mode='full'`, `do_sample=False`, `max_new_tokens=512`, `eos_stop_ids=[1, 106]`)으로 생성된 `train993` 순정 생성 JSONL 존재 여부: `False`
   - 기존 `gen_row1_pure_seed2047_full.jsonl`(`ccaeb0390c42da47fa7be3e4fe41b027fe0662bc46e2b79893d6ab4509b3e961`)은 `dev600`(`600`문항) 대상이며, `x5_self_targets.jsonl`(`0c026ea2839789d4ce30d9d5eb51b32eb31954d1ffca8464c93d98d76efdaed7`)은 C-fmt 프롬프트로 생성되어 §3.1(27행) 규정에 따라 제외했습니다.
   - 따라서 단계 1에서 `train993` 프롬프트 계약(`locked_train993_prompt_full_contract_sha256 = 36bbf399aa73930b66d1d49f1f70f9aea031a7c8f9fd0e68c1457f174c3926a7`, `train992` 부분집합 계약 `locked_train992_prompt_full_contract_sha256 = 8003d49156ce4b7cd56762f3b614d5458410e87fd1472a601a1936bc2f207be6`)으로 순정 Gemma 자유 생성 1회가 필요합니다.
2. **`self_v1.py` 신규 작성 및 `solution_v1.py` 대비 Unified Diff 생성**:
   - 원본 `solution_v1.py`(`5e1980978d6ed03952dd1ae1a91766b9badddffdcb9ce0a5e5542453d0792bf1`)는 무수정 보존하고, `self_v1.py`(`0fd084b1913e382ec8d7bb22167f98467a64ff05b676560b938b6db5cd7491d8`) 및 `solution_v1_to_self_v1.diff`(`4508f4a98ca3be6d7a8fa1ff9ba3f6e59f2084892937da2c0f72ec449ed9a0e5`)를 생성했습니다.
3. **`step3t_rgate_gradckpt_eval_memfix_exe55_v1.py` 신규 작성 및 Step 3S 하네스 대비 Unified Diff 생성**:
   - 원본 `step3_rgate_gradckpt_eval_memfix.py`(`51d4ace7c562e2a377983ab83e825038489b33582bf1efbcde6ddf02bdb564f9`)는 무수정 보존하고, 표적 구성(`self_v1`)과 정답 가중(`w = 5.0`, `((token_losses * w_t).sum() / w_t.sum())`)만 추가한 `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`(`0c535b7905dd3b7338a1453f95a2f7df627e129e4cd57b775639297025ab06da`) 및 `step3s_to_step3t_exe55_v1.diff`(`eb2f5d8d40c98e0df0972df40b63c3c0a4a17d543eb527e2fe68f0ef12da90e4`)를 생성했습니다.
4. **CPU 단위 시험 실행 (`self_v1.py` + `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py --selftest`)**:
   - Suite A(`dev600` 실제 순정 자유 생성 `600`문항 단위 시험 전용)와 Suite B(`train993` `992` 적격 문항 `full`/`empty` 양방향 + `id=1011` 비적격 1문항 합성 검증)에서 `replaced`, `appended`, `budget_truncated` 각 3문항 디코딩 확인, 전 문항 정답 상자·EOS(`id 1`) 포함 확인, 가중치 마스크(`w == 5.0`)와 정답 상자 토큰 위치(`ids_box`)의 정확 일치를 확인했습니다.

---

## 2. 결과 표 (숫자만)

### 2.1 X5 (`g2v10_train.py`) 및 Codex 감사 (`f25a744`) 규칙 대조표

| 규칙 항목 | `scripts/g2v10_train.py` (`48b71ffb...`) | Codex 감사 (`f25a744`) 지적 사항 | `self_v1.py` (`0fd084b1...`) & `step3t` (`0c535b79...`) 구현 값 | 일치 여부 |
|---|---|---|---|---|
| 연결 문구 (`CONNECTOR`) | `"\n\nTherefore, the final answer is "` (line 33) | `\n\nTherefore` (개행 2개) 정확 반영 필요 (`AUDIT.json` #1) | `"\n\nTherefore, the final answer is "` (token IDs `[108, 46689, 236764, 506, 1938, 3890, 563, 236743]`, 8 tokens) | `True` |
| `replace` vs `append` 조건 | `spans and finished` (`stop_id is not None`) (lines 67–75, 122) | `spans` 존재 + `finished == True`(`stop_id in {1, 106}`) 동시 충족 시에만 `replaced` (`AUDIT.json` #1) | `bool(spans and finished)` (`self_v1.py` line 153) | `True` |
| `pre` / `box` / `post` 분리 토큰화 | `ids_pre`, `ids_box`, `ids_post = tok(post) + [eos]` (lines 125–127) | 전체 문자열 일괄 토큰화 금지, 3구간 분리 토큰화 후 결합 (`AUDIT.json` #2) | `ids_pre`, `ids_box`, `ids_post = tok.encode(post_text) + [eos_token_id]` (`self_v1.py` lines 345–347) | `True` |
| 예산 초과 시 절단 방식 (`max_target_tokens=480`) | `ids_pre = ids_pre[:keep] + conn_ids`, `ids_post = dot_ids + [eos_id]`, `mode = "appended"` (lines 128–140) | 앞부분(`ids_pre[:keep]`) 보존 + `conn_ids` 결합 + `replaced -> appended` 전환 (`AUDIT.json` #2) | `ids_pre = ids_pre[:keep] + conn_ids`, `ids_post = dot_ids + [eos_token_id]`, `mode = "appended"` (`self_v1.py` lines 352–370) | `True` |
| 정답 구간 가중치 (`w = 5.0`) 범위 | `[1.0]*len(ids_pre) + [5.0]*len(ids_box) + [1.0]*len(ids_post)` (lines 143–146) | `\boxed{gold}` 전체 토큰(`ids_box`)에 `5.0`, 나머지(`ids_pre`, `ids_post`, `EOS`)에 `1.0` (`AUDIT.json` #2) | `[1.0]*len(ids_pre) + [5.0]*len(ids_box) + [1.0]*len(ids_post)` (`self_v1.py` lines 373–377) | `True` |
| 가중 CE 손실 정규화 | `(loss_tok * w).sum() / w.sum()` (line 195) | 가중치 합(`w.sum()`)으로 정규화 (`EXE-261109-55` §3.3) | `((token_losses * w_t).sum() / w_t.sum()) / 4.0` (`R`) 및 `/ 2.0` (`P_const`) (`step3t` lines 2069, 2201) | `True` |
| 제외·건너뜀 4분류 분리 집계 | `skipped_no_gold_box`, `skipped_box_too_long`, `skipped_trunc` 분리 (lines 118–158, 193) | 4가지 제외/건너뜀 범주 명시적 분리 기록 (`AUDIT.json` #3) | `no_gold_box`, `missing_pure_generation`, `box_exceeds_budget`, `sequence_exceeds_max_seq_len` + `r_skipped_training_samples_count` 분리 | `True` |

### 2.2 `train993` 적격 문항 및 정적 예산 감사 (`self_v1_stage0_cpu_manifest.json`)

| 지표 | 값 |
|---|---|
| `train993` 전체 문항 수 | `993` |
| 정답 상자 보유 적격 문항 수 (`train992_elig`) | `992` |
| `train992_eligible_ids_sha256` | `ceb29110a8372e80919a71a3c5a1f7654cc71cf24f4819b3b01df3a3b0f43a91` |
| 제외 범주 1: `excluded_no_gold_box_count` (`ids`) | `1` (`[1011]`) |
| 제외 범주 2: `excluded_box_exceeds_480_budget_count` | `0` |
| 최소 필수 예산 토큰 최대치 (`len(conn_ids) + len(ids_box) + len(dot_ids) + 1`) | `44` (`<= 480`) |
| 480 표적 상한 시 최대 가능 시퀀스 길이 (`len(prefix_ids) + 480`) | `1481` (`<= 1536 <= 2048`) |
| 제외 범주 3: `excluded_seq_truncation_at_1536_count` / `at_2048_count` | `0` / `0` |
| 제외 범주 4: `skipped_training_samples_due_to_truncation_count` | `0` |

### 2.3 Step 3S Arm B (`solution_v1_eos`, `878`문항) 기준 시드별 학습 토큰 총량 (`EXE-261109-55` §3.6 대조용)

| 시드 | 적격 문항 수 | `R` 감독 대상 표적 토큰 합계 (6,000 방문) | `R` 전체 입력 시퀀스 토큰 합계 | `P_const` 감독 대상 표적 토큰 합계 (3,000 방문) | `P_const` 전체 입력 시퀀스 토큰 합계 | `R + P_const` 합산 감독 표적 토큰 | `R + P_const` 합산 입력 시퀀스 토큰 |
|---|---|---|---|---|---|---|---|
| `2047` | `878` | `1031942` | `1349180` | `515971` | `674590` | `1547913` | `2023770` |
| `2049` | `878` | `1031738` | `1347908` | `515869` | `673954` | `1547607` | `2021862` |
| `2050` | `878` | `1032564` | `1350924` | `516282` | `675462` | `1548846` | `2026386` |

### 2.4 CPU 단위 시험 요약 (`Suite A: dev600 실제 순정 생성 600문항` & `Suite B: train993 합성 검증 993문항`)

| 시험 스위트 | 검증 문항 수 | `replaced` (최종) | `appended` (최종) | `budget_truncated` (`480` 상한 절단) | `replaced -> appended` 예산 전환 | 표적 길이 평균 / 중앙값 / 최댓값 | 정답 상자·EOS 포함 (`Check 2`) | `w == 5.0` == `ids_box` 정확 일치 (`Check 3`) |
|---|---|---|---|---|---|---|---|---|
| **Suite A (`dev600` 실제 순정 생성문, 단위 시험 전용)** | `600` | `191` | `409` | `372` | `10` | `400.28` / `480` / `480` | `True` (`600/600`) | `True` (`600/600`) |
| **Suite B (`train993` 합성 계약 시험, `full`+`empty`)** | `992` (`+1` 비적격 `1011`) | `331` | `661` | `330` | `0` | `full`/`empty` 전 문항 `<= 480` | `True` (`1984/1984` 빌드) | `True` (`1984/1984` 빌드) |

### 2.5 단위 시험 샘플 (`replaced`, `appended`, `budget_truncated` 각 3문항 — Suite A 실제 순정 생성문)

| 문항 ID | `mode` (`초기 -> 최종`) | `budget_truncated` | 정답 상자 (`box_str`) | 표적 토큰 수 (`절단 전 -> 절단 후`; `pre, box, post`) | `w == 5.0` 토큰 수 (`디코딩 문자열`, 상대 위치) | 말미 EOS ID |
|---|---|---|---|---|---|---|
| `71` | `replaced -> replaced` | `False` | `\boxed{271}` | `163 -> 163` (`pre=155, box=7, post=1`) | `7` (`\boxed{271}`, pos `[155, 162]`) | `1` |
| `90` | `replaced -> replaced` | `False` | `\boxed{3}` | `181 -> 181` (`pre=122, box=5, post=54`) | `5` (`\boxed{3}`, pos `[122, 127]`) | `1` |
| `116` | `replaced -> replaced` | `False` | `\boxed{11}` | `377 -> 377` (`pre=369, box=6, post=2`) | `6` (`\boxed{11}`, pos `[369, 375]`) | `1` |
| `97` | `appended -> appended` | `False` | `\boxed{9}` | `402 -> 402` (`pre=395, box=5, post=2`) | `5` (`\boxed{9}`, pos `[395, 400]`) | `1` |
| `121` | `appended -> appended` | `False` | `\boxed{3}` | `185 -> 185` (`pre=178, box=5, post=2`) | `5` (`\boxed{3}`, pos `[178, 183]`) | `1` |
| `127` | `appended -> appended` | `False` | `\boxed{15}` | `409 -> 409` (`pre=401, box=6, post=2`) | `6` (`\boxed{15}`, pos `[401, 407]`) | `1` |
| `6` | `appended -> appended` | `True` | `\boxed{[0,3)}` | `529 -> 480` (`pre=471, box=7, post=2`) | `7` (`\boxed{[0,3)}`, pos `[471, 478]`) | `1` |
| `35` | `appended -> appended` | `True` | `\boxed{8.75}` | `530 -> 480` (`pre=470, box=8, post=2`) | `8` (`\boxed{8.75}`, pos `[470, 478]`) | `1` |
| `38` | `appended -> appended` | `True` | `\boxed{2, 3, \text{ and } 4}` | `538 -> 480` (`pre=462, box=16, post=2`) | `16` (`\boxed{2, 3, \text{ and } 4}`, pos `[462, 478]`) | `1` |

### 2.6 단위 시험 샘플 (`replaced`, `appended`, `budget_truncated` 각 3문항 — Suite B `train993` 계약 시험)

| 문항 ID | `mode` (`초기 -> 최종`) | `budget_truncated` | 정답 상자 (`box_str`) | 표적 토큰 수 (`절단 전 -> 절단 후`; `pre, box, post`) | `w == 5.0` 토큰 수 (`디코딩 문자열`, 상대 위치) | 말미 EOS ID |
|---|---|---|---|---|---|---|
| `14` | `replaced -> replaced` | `False` | `\boxed{41}` | `42 -> 42` (`pre=34, box=6, post=2`) | `6` (`\boxed{41}`, pos `[34, 40]`) | `1` |
| `31` | `replaced -> replaced` | `False` | `\boxed{103}` | `43 -> 43` (`pre=34, box=7, post=2`) | `7` (`\boxed{103}`, pos `[34, 41]`) | `1` |
| `55` | `replaced -> replaced` | `False` | `\boxed{-\frac12}` | `43 -> 43` (`pre=34, box=7, post=2`) | `7` (`\boxed{-\frac12}`, pos `[34, 41]`) | `1` |
| `29` | `appended -> appended` | `False` | `\boxed{1}` | `43 -> 43` (`pre=36, box=5, post=2`) | `5` (`\boxed{1}`, pos `[36, 41]`) | `1` |
| `41` | `appended -> appended` | `False` | `\boxed{45}` | `44 -> 44` (`pre=36, box=6, post=2`) | `6` (`\boxed{45}`, pos `[36, 42]`) | `1` |
| `62` | `appended -> appended` | `False` | `\boxed{8}` | `43 -> 43` (`pre=36, box=5, post=2`) | `5` (`\boxed{8}`, pos `[36, 41]`) | `1` |
| `30` | `replaced -> appended` | `True` | `\boxed{\sqrt{2}+1}` | `521 -> 480` (`pre=469, box=9, post=2`) | `9` (`\boxed{\sqrt{2}+1}`, pos `[469, 478]`) | `1` |
| `53` | `replaced -> appended` | `True` | `\boxed{66}` | `518 -> 480` (`pre=472, box=6, post=2`) | `6` (`\boxed{66}`, pos `[472, 478]`) | `1` |
| `75` | `replaced -> appended` | `True` | `\boxed{5}` | `517 -> 480` (`pre=473, box=5, post=2`) | `5` (`\boxed{5}`, pos `[473, 478]`) | `1` |

### 2.7 Suite A (`replaced` / `appended` / `budget_truncated` 각 3문항) 디코딩 앞·뒤 원문 발췌

- **[Suite A — replaced] `id=71`** (`mode=replaced->replaced`, `budget_truncated=False`, `target_tokens_len=163`, `w5_tokens=7`, `w5_decoded='\\boxed{271}'`, `eos_id=1`)
  - Head (180 chars): `The product of two consecutive page numbers is $18{,}360.$ What is the sum of the two page numbers?\n\nPut your final answer within \boxed{}.\n\nLet $n$ be the smaller of the two conse`
  - Tail (300 chars): `consecutive page numbers. Then the larger page number is $n+1.$\n\nThe product of the two page numbers is $n(n+1)=18{,}360.$\n\nWe can factor this as $(n-180)(n+180)=0.$\n\nSince $n$ is a page number, $n$ must be positive. Therefore, $n=180.$\n\nThe sum of the two page numbers is $180+181=361.$\n\n\boxed{271}`
- **[Suite A — replaced] `id=90`** (`mode=replaced->replaced`, `budget_truncated=False`, `target_tokens_len=181`, `w5_tokens=5`, `w5_decoded='\\boxed{3}'`, `eos_id=1`)
  - Head (180 chars): `The values of a function $f(x)$ are given in the table below.\n\n\begin{tabular}{|c||c|c|c|c|c|} \hline $x$ & 1 & 2 & 3 & 4 & 5 \\ \hline $f(x)$ & 3 & 1 & 5 & 4 & 2 \\ \hline\n\end{ta`
  - Tail (300 chars): `|c|c|} \hline $x$ & 1 & 2 & 3 & 4 & 5 \\ \hline $f(x)$ & 3 & 1 & 5 & 4 & 2 \\ \hline\n\end{tabular}If $f^{-1}$ exists, then what is $f^{-1}(f^{-1}(f^{-1}(1)))$?\n\nPut your final answer within \boxed{3}.\n\n\begin{align*}\nf^{-1}(f^{-1}(f^{-1}(1))) &= f^{-1}(f^{-1}(2)) \\\n&= f^{-1}(3) \\\n&= 1\n\end{align*}`
- **[Suite A — replaced] `id=116`** (`mode=replaced->replaced`, `budget_truncated=False`, `target_tokens_len=377`, `w5_tokens=6`, `w5_decoded='\\boxed{11}'`, `eos_id=1`)
  - Head (180 chars): `This problem is about functions and their inverses. The function $f(x)=x+2$ is a linear function with a slope of 1 and a y-intercept of 2. The function $g(x)=x/3$ is a linear funct`
  - Tail (300 chars): `gives $(x-2)/3+2$. Then, we apply $f^{-1}(x)$ to $(x-2)/3+2$, which gives $(x-2)/3+2-2$, which simplifies to $(x-2)/3$. Finally, we apply $g^{-1}(x)$ to $(x-2)/3$, which gives $3(x-2)/3$, which simplifies to $x-2$. Therefore, $f(g^{-1}(f^{-1}(f^{-1}(g(f(19))))))=x-2$. The final answer is \boxed{11}.`
- **[Suite A — appended] `id=97`** (`mode=appended->appended`, `budget_truncated=False`, `target_tokens_len=402`, `w5_tokens=5`, `w5_decoded='\\boxed{9}'`, `eos_id=1`)
  - Head (180 chars): `To find the largest $t$ value at which the temperature was exactly 77 degrees, we need to solve the equation $-t^2 +12t+50 = 77$.\n\nFirst, let's rearrange the equation to set it equ`
  - Tail (300 chars): `-2}$ or $t = \frac{-18}{-2}$\n\n$t = 3$ or $t = 9$\n\nSince $t$ represents the time in hours past noon, we can only consider the positive value. Therefore, the largest $t$ value at which the temperature was exactly 77 degrees is $t = 3$.\n\nThe answer is: $t = 3$\n\nTherefore, the final answer is \boxed{9}.`
- **[Suite A — appended] `id=121`** (`mode=appended->appended`, `budget_truncated=False`, `target_tokens_len=185`, `w5_tokens=5`, `w5_decoded='\\boxed{3}'`, `eos_id=1`)
  - Head (180 chars): `This problem is about solving a system of inequalities. The first inequality is $2x>3x-3$, which simplifies to $x<3$. The second inequality is $3x-a>-6$, which simplifies to $x>\fr`
  - Tail (300 chars): `system is $x=2$. This means that $2$ must be greater than or equal to $\frac{a+6}{3}$ and less than $3$. Solving these inequalities, we get $a\geq-6$ and $a<9$. Therefore, the only positive integer values of $a$ are $a=0,1,2,3,4,5,6,7,8$. The answer is: $9$\n\nTherefore, the final answer is \boxed{3}.`
- **[Suite A — appended] `id=127`** (`mode=appended->appended`, `budget_truncated=False`, `target_tokens_len=409`, `w5_tokens=6`, `w5_decoded='\\boxed{15}'`, `eos_id=1`)
  - Head (180 chars): `To solve this problem, we need to find the range of values for $n$ that satisfy the given inequality $200 < n^2 < 900$.\n\nFirst, let's solve the inequality $200 < n^2$. We can do th`
  - Tail (300 chars): `n 30 and 30 are:\n\n\[ 30 \]\n\nNow, we need to find the integers that satisfy both inequalities. The only integer that satisfies both inequalities is 30.\n\nTherefore, the number of positive integers $n$ that satisfy the given inequality is 1.\n\nThe answer is: 1\n\nTherefore, the final answer is \boxed{15}.`
- **[Suite A — budget_truncated] `id=6`** (`mode=appended->appended`, `budget_truncated=True`, `target_tokens_len=480`, `w5_tokens=7`, `w5_decoded='\\boxed{[0,3)}'`, `eos_id=1`)
  - Head (180 chars): `This problem is about inequalities.\nThe inequality is:\n$$\frac{3(pq^2+p^2q+3q^2+3pq)}{p+q}>2p^2q$$\nWe can simplify this inequality by multiplying both sides by $p+q$:\n$$3(pq^2+p^2q`
  - Tail (300 chars): `es of the inequality:\n$$q+3>2p$$\nWe can then divide both sides of the inequality by $2$:\n$$\frac{q+3}{2}>\frac{2p}{2}$$\nWe can then simplify the right side of the inequality:\n$$\frac{q+3}{2}>p$$\nWe can then subtract $p$ from both sides of the inequality\n\nTherefore, the final answer is \boxed{[0,3)}.`
- **[Suite A — budget_truncated] `id=35`** (`mode=appended->appended`, `budget_truncated=True`, `target_tokens_len=480`, `w5_tokens=8`, `w5_decoded='\\boxed{8.75}'`, `eos_id=1`)
  - Head (180 chars): `Find the value of $x$ if $x$ is positive and $x\cdot\lfloor x\rfloor=70$. Express your answer as a decimal.\n\nPut your final answer within \boxed{}.\n\nLet's solve this step by step.\n`
  - Tail (300 chars): `sfy $f(x)=70$.\n- We can start by finding the possible values of $x$ that satisfy $f(x)=70$.\n- We can start by finding the possible values of $x$ that satisfy $f(x)=70$.\n- We can start by finding the possible values of $x$ that satisfy $f(x)=70$.\n- We can\n\nTherefore, the final answer is \boxed{8.75}.`
- **[Suite A — budget_truncated] `id=38`** (`mode=appended->appended`, `budget_truncated=True`, `target_tokens_len=480`, `w5_tokens=16`, `w5_decoded='\\boxed{2, 3, \\text{ and } 4}'`, `eos_id=1`)
  - Head (180 chars): `To solve this problem, we need to find the positive integer values of $x$ such that the triangle with side lengths $7$, $10$, and $x^2$ exists.\n\nA triangle exists if the sum of the`
  - Tail (300 chars): ` conditions for $x$:\n\n\[x < \sqrt{17}\]\n\[x > \sqrt{3}\]\n\nSince $x$ is a positive integer, we can find the integer values of $x$ that satisfy these conditions.\n\nThe integer values of $x$ that satisfy the conditions are:\n\n\[x = 2, 3, 4, 5,\n\nTherefore, the final answer is \boxed{2, 3, \text{ and } 4}.`

### 2.8 `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py --selftest` 결과 (`step3t_schedules_and_contract.json`)

| 검증 항목 | 측정값 |
|---|---|
| `Check A` (Step-0 항등성 / `set_latent(None)` vs `pure` / `raw_zero` 차이) | `step0_diff = 0.0`, `none_diff = 0.0`, `raw_zero_diff = 0.12100374698638916` |
| `Check B` (`P_const` 2-pass vs 4-pass 기울기 차이 / `L3` accum4 상대 오차) | `two_pass_grad_max_diff = 2.33e-10`, `l3_max_rel_diff = 3.99e-07` |
| `Check C` (`dev600` 도너 맵 무결성) | `n_items = 600`, `self_matches = 0`, `donor_map_sha256 = 944422e8859cfd804d2fcaf9725321b38ae812d9f86f3ab44793e5505b2eb0e1` |
| `Check D & E` (`EOS` 포함 및 문제 제거 물리적 단축) | `nll_decomp_err = 9.54e-07`, `train992_removed_median = 50` |
| `Check F` (`train992` 3시드 균형 스케줄 SHA256) | `2047: 5687b3221d506b327406712c50a12f51858386625cb0cf68d79d858a5429b79a`, `2049: 1deb65007eec7831ff5ae391c56faba61845ae5434633b26e668b01e11b6e114`, `2050: 5277a46e0338bd567241f7a8f04a8b89cc552c6469c7cf920e1433baf10e020f` |
| `Check G` (`self_v1` 가중 CE 손실 검증 및 `row7_R_none` 시드 2047 선택) | `unweighted_err = 0.00e+00`, `weighted_w5_err = 1.59e-07`, `rows_2047 = ['row2_R_E_matched', 'row3_R_E_shuffled', 'row4_R_Z_matched', 'row5_R_Z_shuffled', 'row6_R_P_const', 'row7_R_none']` |

---

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
- **불일치·결함 0건**:
  - Codex 감사(`OUTBOX/20261109-EXE55-CC-STEP3T-PREREG-DELTA/REPLY-CC-AG.md`, `8a1b81c432970c9988ef0e469de84fabd391ef42dbc829925e1b3bfa588a1acb`)가 지적한 3가지 구현 주의점(`CONNECTOR = "\n\nTherefore, the final answer is "` 및 `finished` 조건, `pre`/`box`/`post` 분리 토큰화 및 앞부분 보존 예산 절단, 4가지 제외·건너뜀 범주 분리 집계)을 모두 단계 0 코드(`self_v1.py`, `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`)에 반영하여 불일치 `0`건을 확인했습니다.

---

## 4. 하지 못한 것과 이유 (`D:\AI\cts\AGENTS.md` 규칙 1·6 예외 범위 확인)
- **단계 1~3(GPU 자유 생성·3시드 학습·3시드 평가) 대기 이유**:
  - 현재 로컬 `D:\AI\cts\AGENTS.md`(`SHA256: 14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`, 25행)의 규칙 1(서버 접속)·규칙 6(GPU 실행) 예외 부기는 `EXE-54R`로 한정되어 있습니다(*"규칙 1·6의 예외는 EXE-52와 같은 범위(회사 PC RTX 4090 실행, 서버에서 읽기 전용 입력 1회 복사)로 EXE-54R에만 적용합니다"*).
  - 단계 0(`EXE-261109-55` §6.1)은 CPU 전용 정적 분석·단위 시험이므로 규칙 1~9를 100% 준수하여 즉시 수행했습니다.
  - 단계 1(`train993` 순정 생성 1회, 4090 또는 서버 GPU), 단계 2(3시드 `R` + `P_const` 학습), 단계 3(3시드 `dev600` 평가)은 Principal 승인 또는 `D:\AI\cts\AGENTS.md` 부기 갱신으로 규칙 1·6 예외가 `EXE-55`로 확장되는 즉시 준비된 명령으로 실행합니다.

---

## 5. 재현 명령
```powershell
# 1. Stage 0 self_v1 CPU 정적 감사 및 단위 시험 실행
python D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\self_v1.py

# 2. Step 3T 하네스 CPU 자체 시험 (Checks A~G)
python D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\step3t_rgate_gradckpt_eval_memfix_exe55_v1.py --selftest --selftest_out_json D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\step3t_schedules_and_contract.json --selftest_out_log D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\step3t_local_contract_check.log

# 3. Diff 및 STATUS 보고서·원장 생성
python D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\cite_exe55_status0_stage0_cpu_prep.py
```

---

## 6. 산출물 SHA256
- `self_v1.py`: `0fd084b1913e382ec8d7bb22167f98467a64ff05b676560b938b6db5cd7491d8`
- `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`: `0c535b7905dd3b7338a1453f95a2f7df627e129e4cd57b775639297025ab06da`
- `solution_v1_to_self_v1.diff`: `4508f4a98ca3be6d7a8fa1ff9ba3f6e59f2084892937da2c0f72ec449ed9a0e5`
- `step3s_to_step3t_exe55_v1.diff`: `eb2f5d8d40c98e0df0972df40b63c3c0a4a17d543eb527e2fe68f0ef12da90e4`
- `self_v1_stage0_cpu_manifest.json`: `d537ce369a5dda9291a62c0ba350f9a3baf2614ffa82ef5d98a40315f300457a`
- `step3t_schedules_and_contract.json`: `550a246baf8c7f004e36b9acbe3fa2dbac2dae781dad88cf1919384581e458d2`
- `step3t_local_contract_check.log`: `25b257fb771ed00da30313e343f3884b7aef0ef1e2ecc6a9155b1a8c13ee6a2c`
- `step3_schedules_full_2047_2049_2050.json`: `9113ffb7da418ed76494040a1ea7f290613da3096383f0212a6cc5410a41b0de`
- `cite_exe55_status0_stage0_cpu_prep.py`: `653db9307e5a4359ca2b869d204d15d2eeeb79d3d7de02985f82b40606156806`

---

## 7. 의견 (판정 아님)
- `train992` 전 문항에서 최소 필수 예산 토큰(`len(conn_ids) + len(ids_box) + len(dot_ids) + 1`)의 최댓값은 `44`토큰(`<= 480`)이고, `480`토큰 표적 상한 시 최대 시퀀스 길이는 `1,481`토큰(`<= 1,536 <= 2,048`)이므로, 단계 1에서 `train993` 순정 생성본이 만들어지면 `992`문항 전부가 예산·시퀀스 길이 제외 없이(`0`건 제외) 학습에 포함됩니다.
- `dev600` 실제 순정 자유 생성본(`600`문항)으로 단위 시험한 결과, `191`문항(`31.8%`)은 `replaced`, `409`문항(`68.2%`)은 `appended`로 구성되었으며, `372`문항(`62.0%`)에서 `480`토큰 예산 절단이 작동하여 평균 표적 길이는 `400.28`토큰(중앙값 `480`, 최댓값 `480`)으로 집계되었습니다.
