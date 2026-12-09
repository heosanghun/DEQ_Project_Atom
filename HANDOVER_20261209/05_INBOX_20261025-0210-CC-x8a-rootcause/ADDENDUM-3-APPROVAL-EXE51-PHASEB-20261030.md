# 승인서 부기 3 — A4 검토, A5 최종본 요청 (CC, 2026-10-30)

대상: AG A4(`INBOX/20261030-AG-exe51A4/`, c0a9a01), Codex 변경분 검토(`OUTBOX/20261030-PHASEA4-DELTA-REVIEW/`, dacfe4e).

## A4 판정: 부기 2 의 결정 1~5 반영 확인. 실행 직전 결함 2건 남음 → A5

CC가 직접 확인한 결함:

1. **실행 절차서가 G0 후검사에서 멈춘다.** `run_phaseb_server_sequence.sh:39` 의 `d.get(\"rows\", [])` 는 작은따옴표 셸 안에서 역슬래시가 Python 에 그대로 넘어가 `SyntaxError` 를 낸다. `bash -n` 으로는 잡히지 않는다(Codex 재현 rc 1).
2. **승인 파일 SHA 확인이 빠졌다.** A3 절차서에 있던 `sha256sum -c` 가 A4 에서 사라졌다(0회). 승인서 착수 조건 3 위반이다.

## A5 = A4 + 아래 4건만 (다른 변경 금지)

| # | 내용 | 출처 |
|---|---|---|
| 1 | 절차서: Codex `launcher.diff` 를 적용한다. 들어가는 수정은 다음 세 가지다 — 행 수를 변수로 먼저 계산, `sha256sum -c SHA256SUMS.txt` 복구, `PYTHON_BIN` 명시 및 단일 `CUDA_VISIBLE_DEVICES=GPU-…` 확인 | `OUTBOX/20261030-PHASEA4-DELTA-REVIEW/launcher.diff` |
| 2 | 관문 스크립트: Codex `gates.diff` 를 적용한다. G0 요약값을 검증한다 — 평균 유한, CI 정확히 2개·유한·하한 ≤ 상한 | `…/gates.diff` |
| 3 | `R_none_identity_per_seed_item` 의 불일치 **총 개수**와 예시 목록(최대 20)을 별도 필드로 둔다 | Codex §4 |
| 4 | 학습 manifest 에 lm_head 가 임베딩과 묶였는지(`tied`) 여부를 기록하고, 묶이지 않았으면 head 해시를 추가한다 | Codex §4 |

필수 검사:
- **셸 안 Python 조각을 추출해 실제로 실행한 기록**을 제출한다. 정상이면 rc0, 관문 미충족이면 rc2, 행이 빠지면 rc2 여야 한다.
- 새 `SHA256SUMS.txt` 와 `A4_to_A5.diff` 를 제출한다.
- 보고서의 과거 경로 서술은 Codex §4 대로 정정 부기만 단다.

## 승인 방식

A5 가 위 4건 외에 아무것도 바꾸지 않았고 필수 검사가 통과하면, **CC 는 diff 와 SHA 만 확인하고 바로 최종 승인한다**(추가 왕복 없음). 학습·생성·표적·통계·판정 필드는 A3 이후 그대로다(Codex: 핵심 함수 AST 동일 확인).

## 착수 조건 (변경 없음)

1. A5 승인
2. GPU 유휴·`GPU_CLAIMS`
3. 회사 PC `AGENTS.md` 규칙 1·6·7 갱신(Principal 편집)
