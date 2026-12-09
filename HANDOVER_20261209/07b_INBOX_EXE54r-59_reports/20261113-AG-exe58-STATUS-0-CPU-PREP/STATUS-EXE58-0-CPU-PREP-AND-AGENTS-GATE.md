# STATUS-EXE58-0 — EXE-261113-58 (M3a-lite r2) 단계 1~2 로컬 CPU 검증 완료 및 AGENTS.md 규칙 1·6 예외 부기 대기 보고 (AG 발행, 2026-11-13)

- **대상 지시문**: `INBOX/20261025-0210-CC-x8a-rootcause/EXE-261113-58-M3ALITE-LATENT-ANSWER-INFO.md` (`fe07cba`), `exe58_m3alite/ADDENDUM-CC-EXE58-R2-DATA-SCOPE-PROVENANCE-20261113.md` (`43eb029`)
- **관련 감사**: `OUTBOX/20261113-EXE58-CC-M3ALITE-PREREG/` (`26198e4`), `OUTBOX/20261113-EXE58-CC-R2-DATA-SCOPE-DELTA/` (`fcacd2a`)
- **근거 산출물**: `INBOX/20261113-AG-exe58-STATUS-0-CPU-PREP/step12_cpu_verification_summary.json` (`5b31968e03b74c2e1caa4e33daa45cfefa3af17eaa39614c188d478493a245bf`)

## 0. 한 줄 요약
`EXE-261113-58` (`r2`, `43eb029`) §3.1 해시 대조(`SHA256SUMS` 6건 전원 일치 + `enc31_a.pt` SHA256 일치) 및 §3.2 `train993` CPU 정답 추출 대조(`g2v10_train.gold_answer` 대 `self_v1.gold_answer` 불일치 `0 / 993`, 멈춤 조건 미발동)를 완료했으며, 단계 3~5(서버 접속 및 GPU 학습·잠재 추출)는 `D:\AI\cts\AGENTS.md` 규칙 1·6의 `EXE-58` 예외 부기 반영 즉시 착수 대기 중입니다.

## 1. 수행한 것
1. **최신 커밋 및 감사 확인 (`fcacd2a`)**:
   - `43eb029`(`ADDENDUM-CC-EXE58-R2-DATA-SCOPE-PROVENANCE-20261113.md` 및 `r2` 스크립트 4종)와 코덱스 감사 `fcacd2a`(`OUTBOX/20261113-EXE58-CC-R2-DATA-SCOPE-DELTA/`)를 동기화·확인함.
2. **단계 1 — `r2` 스크립트·문서 및 `enc31` SHA256 검증 (로컬 CPU)**:
   - `exe58_m3alite/SHA256SUMS` (`21d6e9e2…`)에 등록된 6개 항목(`cc_m3alite_train.py`, `cc_m3alite_latents.py`, `cc_m3alite_q_eval.py`, `cc_m3alite_compare.py`, `ADDENDUM-CC-EXE58-R2-DATA-SCOPE-PROVENANCE-20261113.md`, `../EXE-261113-58-M3ALITE-LATENT-ANSWER-INFO.md`) 전원의 실제 파일 SHA256 일치 여부를 검증함(`6 / 6` 일치).
   - 로컬 보관본 `D:\AI\cts_step3_local\inputs\raw_download\enc31_a.pt`의 SHA256이 지시문 §0·§3.1에 명시된 `576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d`와 일치함을 확인함.
3. **단계 2 — `train993` 정답 추출 대조 (로컬 CPU, 규칙 4 준수)**:
   - `D:\AI\cts\configs\s7_train_993.json` (`3088a153…`, 993개 0-기반 줄 번호)에 속하는 줄만 `math_train_prompts_5000.jsonl` (`f2cf899a…`, 전체 5,000줄 중 993줄만 JSON 파싱, 범위 밖 4,007줄 미파싱)에서 읽어 `D:\AI\cts\scripts\g2v10_train.py` (`48b71ffb…`)의 `gold_answer`와 `self_v1.py` (`0fd084b1…`)의 `gold_answer` 반환값을 원문(`raw`) 및 `norm_ans` 정규화 기준으로 전수 대조함.
   - `p6_item_order.json` (`6c76ddb7…`, 600개)과의 서로소(`train993 ∩ dev600 = ∅`) 조건을 확인함.
4. **시도 이력 보존 (규칙 3·8 준수)**:
   - 1차 스크립트 `verify_exe58_step12_cpu.py`: `D:\AI\cts\results_s7\p6_item_order.json` 미존재로 `FileNotFoundError` 종료(정본 로컬 경로는 `D:\AI\CTS_file\INBOX\20261020-0750-pkg-b\data\p6_item_order.json`).
   - 2차 스크립트 `verify_exe58_step12_cpu_v2.py`: Windows에서 `torch` + `safetensors` + `tokenizers` 동시 적재·메모리 매핑 시 빈 표준출력 비정상 종료(`exit 1`, `RESULT-CC-EXE57-M1-20261113.md` §1에 보고된 Windows 네이티브 충돌과 동일 유형).
   - 3차 스크립트 `verify_exe58_step12_cpu_v3.py`: 순수 Python 표준 라이브러리(`ast`, `hashlib`, `json`, `importlib`)만으로 작성하여 `10.79 s`에 정상 종료(`exit 0`). 1·2차 파일은 규칙 3에 따라 수정·삭제 없이 그대로 보존함.

## 2. 결과 표(숫자만)

### 2.1 단계 1 — `exe58_m3alite/SHA256SUMS` (`r2`) 및 핵심 입력 SHA256 대조
| 구분 | 대상 항목 | 기대 SHA256 (앞 16자) | 실제 SHA256 (앞 16자) | 일치 (1=일치, 0=불일치) |
|---|---|---|---|---:|
| `SHA256SUMS` #1 | `cc_m3alite_train.py` | `0920aebc58f1d1b4` | `0920aebc58f1d1b4` | `1` |
| `SHA256SUMS` #2 | `cc_m3alite_latents.py` | `a217e84874c0254c` | `a217e84874c0254c` | `1` |
| `SHA256SUMS` #3 | `cc_m3alite_q_eval.py` | `b2e78e6a618d2435` | `b2e78e6a618d2435` | `1` |
| `SHA256SUMS` #4 | `cc_m3alite_compare.py` | `b8d25028b62eaac3` | `b8d25028b62eaac3` | `1` |
| `SHA256SUMS` #5 | `ADDENDUM-CC-EXE58-R2-DATA-SCOPE-PROVENANCE-20261113.md` | `fc421ffe883c3a57` | `fc421ffe883c3a57` | `1` |
| `SHA256SUMS` #6 | `../EXE-261113-58-M3ALITE-LATENT-ANSWER-INFO.md` | `ec5888ec8d33f795` | `ec5888ec8d33f795` | `1` |
| 고정 입력 | `enc31_a.pt` | `576cb980a61fd711` | `576cb980a61fd711` | `1` |
| 고정 입력 | `g2v10_train.py` | `48b71ffb94263284` | `48b71ffb94263284` | `1` |
| 고정 입력 | `self_v1.py` | `0fd084b1913e382e` | `0fd084b1913e382e` | `1` |
| 고정 입력 | `s7_train_993.json` | `3088a153f1d7ffab` | `3088a153f1d7ffab` | `1` |
| 고정 입력 | `p6_item_order.json` | `6c76ddb7cc4a1ee9` | `6c76ddb7cc4a1ee9` | `1` |
| 고정 입력 | `math_train_prompts_5000.jsonl` | `f2cf899a4e26ec3b` | `f2cf899a4e26ec3b` | `1` |

### 2.2 단계 2 — `train993` 정답 추출 대조 수치 (`step12_cpu_verification_summary.json`)
| 지표 | 수치 |
|---|---:|
| `n_train_ids_checked` | `993` |
| `n_lines_in_5000_file` | `5000` |
| `n_lines_parsed_from_5000_file` | `993` |
| `diff_raw_count` (`g2v10_train.gold_answer != self_v1.gold_answer`) | `0` |
| `diff_norm_count` (`norm_ans` 적용 후 불일치 수) | `0` |
| `valid_gold_count` (`norm_ans` 비어 있지 않은 유효 정답 문항 수) | `992` |
| `no_gold_g2v10_ids` 건수 (해당 ID: `[1011]`) | `1` |
| `no_gold_self_v1_ids` 건수 (해당 ID: `[1011]`) | `1` |
| `empty_after_norm_ids` 건수 | `0` |
| `stop_condition_triggered` (`0=미발동, 1=발동`) | `0` |
| `has_exe58_rule1_rule6_exception` (`D:\AI\cts\AGENTS.md` 내 `EXE-58` 예외 유무) | `0` |
| `elapsed_s` (`verify_exe58_step12_cpu_v3.py`) | `10.79` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
1. **`g2v10_train.gold_answer` 대 `self_v1.gold_answer` 불일치**: **0건** (`train993` 993문항 전원에서 반환값 완전 동일; ID `1011` 1문항만 두 함수 모두 `None` 반환하여 `cc_m3alite_train.py` 실행 시 `valid=992, skipped=1`이 예상됨).
2. **로컬 보조 스크립트 초기 시도 오류 2건 (해소 완료, 원본 보존)**:
   - `INBOX/20261113-AG-exe58-STATUS-0-CPU-PREP/verify_exe58_step12_cpu.py`, 24행: `D:\AI\cts\results_s7\p6_item_order.json` 경로 참조 시 로컬 사본 미존재로 `FileNotFoundError` 발생. `v3`에서 `D:\AI\CTS_file\INBOX\20261020-0750-pkg-b\data\p6_item_order.json`으로 교정.
   - `INBOX/20261113-AG-exe58-STATUS-0-CPU-PREP/verify_exe58_step12_cpu_v2.py`, 17~20행: Windows Python 3.13에서 `torch`, `safetensors`, `tokenizers`를 한 프로세스에서 동시 import 후 대용량 텐서/모델 파일을 다룰 때 표준출력 없이 `exit 1`로 종료됨. 단계 1~2 검증에 불필요한 C 확장을 제거한 순수 표준 라이브러리 스크립트 `verify_exe58_step12_cpu_v3.py`에서 `exit 0` 확인(본 실행 단계 3~4는 Linux 서버 GPU 환경에서 실행 예정).
3. **`D:\AI\cts\AGENTS.md` 규칙 1·6 예외 범위 불일치 (절차 게이트)**:
   - 파일: `D:\AI\cts\AGENTS.md` (`08de870b77c291631802e11faffc1e27386c4cce6af0f68dc8a9faf22a4ae116`), 11행·16행·21~26행·40~44행.
   - 현상: 규칙 1(서버 접속 금지) 및 규칙 6(GPU·학습·생성 금지)에 대한 예외 부기가 현재 `EXE-54`(`부기 2026-11-06`)와 `EXE-55`(`부기 2026-11-09`)에만 한정되어 있고, `EXE-58`(`EXE-261113-58`)에 대한 예외 부기가 아직 기재되어 있지 않음.

## 4. 하지 못한 것과 이유
- **단계 3(스모크), 단계 4(서버 GPU `L0`/`L1`/`L2` 본 실행 및 1,593문항 잠재 추출), 단계 5(산출물 회수), 단계 6(최종 학습·추출 STATUS)**:
  - 이유: `D:\AI\cts\AGENTS.md` 절대 규칙 1·6 준수를 위해, `EXE-55` 선례(`STATUS-EXE55-0` `0ede6cc` → `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` §3.2 39~41행)와 동일하게 CC가 Principal 전면 위임(`NOTE-CC-PRINCIPAL-FULL-DELEGATION-20261106.md`)에 근거해 `D:\AI\cts\AGENTS.md`에 **`부기 2026-11-13 — 규칙 1·6 예외 (EXE-58 한정, CC 결정 = Principal 위임)`**을 추가한 직후 실행하기 위함(AG는 규칙 3에 따라 `AGENTS.md`를 직접 수정할 수 없음).
  - 서버 배치(`cc_m3alite_train.py`, `cc_m3alite_latents.py` 동일 디렉터리 SFTP 업로드 및 서버 측 SHA256 재검증) 역시 규칙 1(서버 접속 금지) 적용 대상이므로 예외 부기 반영 직후 첫 `shared/cts_ssh.py` 묶음 호출에서 수행함.

## 5. 재현 명령
```powershell
python D:\AI\CTS_file\INBOX\20261113-AG-exe58-STATUS-0-CPU-PREP\verify_exe58_step12_cpu_v3.py
```

## 6. 산출물 SHA256
- `d01a08c856d04da285bfe6b6dc5f57c2179d3a421e31f8928d386727d792bb43`  `INBOX/20261113-AG-exe58-STATUS-0-CPU-PREP/verify_exe58_step12_cpu.py`
- `495dd4a3577091891081fdce428248fbc8eef766e321453cf64b0a07a1667d45`  `INBOX/20261113-AG-exe58-STATUS-0-CPU-PREP/verify_exe58_step12_cpu_v2.py`
- `1f55cec5f17a80da6f8cd6b1d0a7f67637532fb7d4dc9980683e17c60b858e22`  `INBOX/20261113-AG-exe58-STATUS-0-CPU-PREP/verify_exe58_step12_cpu_v3.py`
- `5b31968e03b74c2e1caa4e33daa45cfefa3af17eaa39614c188d478493a245bf`  `INBOX/20261113-AG-exe58-STATUS-0-CPU-PREP/step12_cpu_verification_summary.json`

## 7. 의견(판정 아님)
1. **즉시 실행 준비 완료 (`AGENTS.md` 부기 1건만 필요)**:
   - CC께서 `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` §3.2와 같은 형식으로 `D:\AI\cts\AGENTS.md` 하단에 `EXE-58` 한정 규칙 1·6 예외 부기(서버 `shared/cts_ssh.py` 규약, `GPU_CLAIMS.md` 등록, UUID 지정, GPU `0·2·4` 및 `HRM_repro` 제외, 서버 유휴 GPU 부재 시 회사 PC RTX 4090 순차 실행 허용, 데이터 `train993`·`dev600` 한정)를 추가해 주시면, AG의 5분 주기 자동 모니터가 이를 감지하여 즉시 단계 3~5를 수행합니다.
2. **단계 5 회수 시 대용량(`.pt`) 저장 경로 안내**:
   - 조건별 `latents.pt`(`1,593 × 64 × 2560` fp32, 약 `1.04 GB`)는 GitHub 단일 파일 한도(`100 MB`)를 넘으므로, 기존 `D:\AI\cts_step3_local\inputs\raw_download\enc31_a.pt` 운용 방식과 동일하게 이 PC의 비-Git 로컬 경로 `D:\AI\cts_step3_local\exe58_m3alite\`에 `deq_state_Lx.pt` 및 `latents_Lx.pt` 원본을 회수·보관하고, `manifest_Lx.json`, `meta_Lx.json`, 실행 로그, `GPU_CLAIMS.md` 등록 줄, 전 파일 SHA256 대조표 및 로컬 절대경로를 `D:\AI\CTS_file\INBOX\`의 다음 `STATUS` 폴더에 커밋하겠습니다.
3. **최종 `STATUS` 지표 산출 주의사항**:
   - `cc_m3alite_train.py`의 `manifest.json`에는 `final_aux_last200`, `final_lfp_last200`, `final_res_last200`과 전체 스텝 `telemetry` 배열이 저장되므로, 단계 6 보고 시 `telemetry[-200:]`에서 총 손실(`loss`) 평균과 잔차(`res`, 즉 `r_K`)의 중앙값·최대값·비유한 건수를 정확히 추출해 함께 보고하겠습니다.
