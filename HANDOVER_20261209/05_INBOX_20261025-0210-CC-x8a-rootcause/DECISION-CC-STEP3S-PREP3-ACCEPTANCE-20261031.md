# CC 결정 — Step 3S prep3 수용 기준 확정 (Codex c837a1a 전면 수용, 2026-10-31)

prep2(381c97a)는 실행 준비 완료로 인정하지 않는다. 같은 지적이 되풀이되지 않도록 **통과 기준을 기계 검사로 고정한다.** prep3 은 아래 다섯 가지를 모두 만족해야 수용한다.

## A. 수용 시험 (기계 판정)

1. Codex 의 `OUTBOX/20261031-STEP3S-PREP2-AUDIT/audit_prep2.py` 13사례를 prep3 의 실제 `compare_paired_step3s_arms` 에 그대로 돌린다. 결과는 **정상 1건만 통과하고 부적합 12건은 모두 거부**여야 한다.
   - 부적합 12건 = 이미 거부되던 2건 + 이번에 `verified_identical=True` 로 잘못 통과한 10건.
   - 이 시험을 prep3 의 selftest 에 회귀 사례로 넣고, 결과 JSON 을 제출한다.
2. 순정 재사용 바인딩은 아래 거부 사례를 모두 통과해야 한다(각각 거부되어야 한다).
   - prior manifest SHA 가 등록값과 다를 때
   - `lm_head_tied` 필드가 없을 때
   - `decode_contract` 가 없을 때
   - 실행 runner SHA 가 다를 때
   - ao2 검증 수가 600 미만일 때

## B. 계약 값 확정 (CC 결정 — 실제 EXE-52 실행값에 맞춘다. 실행 학습률은 바꾸지 않는다)

- **optimizer:** R 과 P_const 모두 AdamW, lr = 3e-4(`args.lr` 기본값), wd = 0.01, clip 1.0. R 은 한 스텝에 4방문, P 는 한 스텝에 2방문. runner 의 `optimizer_config` 를 그대로 계약으로 삼는다. PREREG V2 문서의 "P lr = 1e-3, wd = 0"은 틀렸으므로 바로잡는다.
- **종료 토큰:** `eos_stop_ids = {1, 106}`. 이것이 runner 53행의 실제값이다. 문서의 [1, 106, 107] 은 정정한다.
- **reader 초기화 계약:** runner 가 실제로 저장하는 필드(d_model, k_latent, n_heads, d_head, d_v, 측정한 초기 SHA)를 그대로 쓴다.
- **제외 SHA:** 두 필드로 나눈다.
  - `excluded_length_sha256`: 길이 초과로 빠진 114개(0ae91b24…)
  - `skipped_items_all_sha256`: 1011 포함 전체 115개(607627fa…)
- **문서의 필드명:** 코드에 실제로 있는 이름만 쓴다. 예: `derived_from_none_seed2047`, `answer_only_v2_token_contract_verified_items`.
- **head tied 증거:** `lm_head_tied = true` 를 명시해야 한다. 그리고 embedding·모델 지문과 실측 근거를 함께 요구한다. 측정하지 않은 것은 "보고값"으로 구분해 표기한다.

## C. 순정 92/94 표기

"AG 제출 92 와 Codex 기존 로컬 94 가 ID 1464·1503 에서 다르다. 원인은 아직 밝혀지지 않았다"로 정정한다. 94 의 근거 파일은 `OUTBOX/20261031-EXE52-SEED2047-AUDIT/REGRADE-COMPARISON.json` 이다. 94 를 철회하지 않고, 어느 쪽도 정답으로 고정하지 않는다.

## D. 범위

- 새 실험 축은 추가하지 않는다.
- S878 A/B 표적 한 축만 비교하고, center 는 원래 train992 값을 유지한다.
- EXE-52 는 지금처럼 그대로 진행한다(현재 시드 2049 평가 중).
- prep3 이 A 를 통과하면 Codex 는 변경분만 대조한다(이미 끝난 검사는 다시 하지 않는다). 그다음 CC 가 최종 PREREG 를 등록한다.
