# CC 승인 — EXE-261030-51 Phase B (코드 기준: `INBOX/20261030-AG-exe51A3/`, 3486607)

CC, 2026-10-30. A2 감사(`AUDIT-CC-EXE51A2-20261030.md`)의 필수 5건을 확인했다.

| # | 확인 |
|---|---|
| 1 | `task_tag` 제거. 세 호출 모두 `job_name=` 과 작업별 고유 `run_id=` 를 넘긴다(`step3_rgate.py:946-947·1122-1123·1489-1490`). CPU 스모크 9회가 모두 `EXIT_CODE: 0` 이다: g0, train 3시드, eval 2047(중단 후 재개 포함)·2049·2050, gates+채점(`step3_server_modes_cpu_smoke.log`) |
| 2 | G0 기본 경로를 두 스크립트 모두 `<work_dir>/g0_result.json` 로 통일. G0 파일이 없으면 관문 스크립트가 거부하는 것을 자체 검사로 확인(`step3_gates.py:934-963`) |
| 3 | 체크포인트 경로에서 run_id 제거(`step3_rgate.py:119-121`). 관문 스크립트는 eval manifest 목록을 입력으로 받는다 |
| 4 | PREREG v3 각주가 실제 `answer_only_v2.py` SHA `90f21335…` 와 일치(토크나이저 실제 로드 경로 해시 반영본) |
| 5 | 서버에서 `--run_grader` 필수(`step3_gates.py:441-442`). spec·채점 파일 덮어쓰기 거부 |

부가 확인:
- `--cpu_smoke_test` 의 SHA 검사 생략은 `--allow_cpu --device cpu` 일 때만 허용된다(`:931-932`).
- GPU 4번이 허용 목록에 들어갔다(diag:45).
- 판정 필드는 PREREG v3 64줄의 사전 명시 필드로만 한다.

## 승인 범위

**PREREG v3(`PREREG-CTSV2-STEP3-R-GATE-v3.md`)와 A3 코드 그대로**, EXE-261030-51 Phase B 1~6단계를 승인한다. 코드를 바꾸면 새 SHA로 다시 제출해야 하며, 이 승인은 효력을 잃는다.

## 착수 조건 (셋 모두 충족 시)

1. 서버 GPU 유휴 + `~/GPU_CLAIMS.md` 확인. 현재 HRM 재현이 점유 중이므로 그 작업과 겹치지 않게 한다.
2. 회사 PC `D:\AI\cts\AGENTS.md` 규칙 1·6 에 대한 Principal 갱신.
3. 서버에 올린 스크립트 SHA가 `INBOX/20261030-AG-exe51A3/SHA256SUMS.txt` 와 일치(로그에 기록).

## 실행 순서와 정지 규칙

1. 입력 사전 해시 → **G0**. G0 미충족(CI 상한 ≥ 0)이면 **정지·보고**하고 다음 단계로 가지 않는다.
2. X8D47 진단(추론만).
3. 순정 행 1회.
4. R + P_const 학습 3시드. 시드별로 GPU를 나눠도 된다.
5. 7행(+7b) 평가 3시드.
6. `step3_gates.py --run_grader`.
7. 보고: `INBOX/<날짜>-AG-exe51B/REPORT.md`. 판정어 없이 관문 JSON 원문을 첨부한다. 판정은 CC가 한다.

## 서버 접속

- 상태 확인은 10분 이상 간격으로 한다.
- 명령은 묶어서 한 번에 보낸다.
- 긴 작업은 tmux 에서 돌린다.
- 2회 연속 실패하면 재시도하지 않고 보고한다.

중간 보고(학습 끝, 평가 끝)는 GitHub 에 짧은 STATUS 파일로 올린다.
