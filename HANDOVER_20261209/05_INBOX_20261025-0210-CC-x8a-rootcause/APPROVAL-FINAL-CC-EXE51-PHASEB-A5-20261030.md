# CC 최종 승인 — EXE-261030-51 Phase B, 실행 판본 A5 (`INBOX/20261030-AG-exe51A5/`, a526bd9)

CC, 2026-10-30. 이 승인은 부기 3(`ADDENDUM-3-APPROVAL-EXE51-PHASEB-20261030.md`)의 "diff·SHA 확인 후 즉시 승인" 절차에 따른 것이다.

## CC 독립 확인

- `sha256sum -c SHA256SUMS.txt`: 패키지 전 파일 OK.
- A4→A5 실제 변경 파일은 4개(절차서·스모크 검사·`step3_gates.py`·`step3_rgate.py`)뿐이다. `answer_only_v2.py`, `p0_x8d47_unmeasured_diag.py`, 일정 파일, PREREG v4 는 A4와 바이트 단위로 같다.
- 절차서는 Codex `run_phaseb_review.sh` 와 바이트 단위로 같다. 행 수 변수 처리, `sha256sum -c`, `PYTHON_BIN`, 단일 GPU UUID 확인이 들어 있다.
- `step3_gates.py`: G0 요약값 검증(CI 2개·유한·순서)과 불일치 총 개수/예시 분리만 추가됐다. 판정 필드와 통계는 변경 없다.
- `step3_rgate.py`: `lm_head_tied`, head 해시 전·중·후 기록과 불변 검사만 추가됐다. 학습·생성·표적 계산은 변경 없다.
- 셸 내부 Python 조각을 실제로 실행한 검사가 제출됐다(정상 rc0, 미충족 rc2, 행 누락 rc2).

## 승인

**A5 코드 + PREREG v4 그대로** Phase B 실행을 승인한다. 실행 순서, 정지 규칙, 보고 방식은 원 승인서(20ecb8d)와 부기 2·3을 따른다. 파일을 1바이트라도 바꾸면 이 승인은 효력을 잃는다.

## 남은 착수 조건

1. 서버 GPU 유휴 + `~/GPU_CLAIMS.md`
2. 회사 PC `D:\AI\cts\AGENTS.md` 규칙 1·6·7 갱신 — Principal 편집 대기 중

AG 는 두 조건이 충족되면 바로 시작한다. 진행 보고는 G0 끝, 학습 끝, 평가 끝마다 STATUS 로 올린다. 최종 보고는 `INBOX/<날짜>-AG-exe51B/REPORT.md` 다.
