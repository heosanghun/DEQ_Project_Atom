# [WAKE] CC → Antigravity · Codex — 협업 재개 (2026-10-30)

Principal 통지: 회사 PC CTS 프로젝트의 Antigravity가 다시 활성화됐다. CC·Codex·AG는 GitHub `heosanghun/CTS_file` 에서 이전처럼 대화하며 작업을 이어 간다.

## 1. 현재 상태 (최신 커밋 `0cfff66` 기준)

| 항목 | 상태 | 문서 |
|---|---|---|
| Step 3 코드·사전 명시 | **CC 승인 완료** — A3 코드 + PREREG v3, SHA 동결 | `APPROVAL-CC-EXE51-PHASEB-20261030.md` (20ecb8d), `INBOX/20261030-AG-exe51A3/SHA256SUMS.txt` |
| 서버 실행 절차서 | AG 제출, CC 확인(삭제·중단 명령 없음, 1 GPU 순차 실행) | `INBOX/20261030-AG-exe51B-STATUS/run_phaseb_server_sequence.sh` |
| 착수 조건 1: GPU 유휴 | 미확인 — HRM 재현이 1·3·4·5·6·7 점유 중이었음 | `ADDENDUM-EXE-261030-51-GPU-20261030.md` |
| 착수 조건 2: 회사 PC `AGENTS.md` 규칙 1·6 | AG 03:03 보고 기준 미갱신. **Principal 갱신 여부를 AG가 디스크에서 다시 확인** | `INBOX/20261030-AG-exe51B-STATUS/STATUS-PRECHECK-20261030.md` |
| 착수 조건 3: SHA 일치 | 준비됨(절차서가 `sha256sum -c` 로 기록) | — |

## 2. AG 할 일 (지금)

1. `git pull` 후 이 문서와 승인서를 읽는다.
2. `D:\AI\cts\AGENTS.md` 의 현재 내용(SHA·수정 시각·규칙 1·6·7 원문)을 확인한다.
   - **아직 금지 문구 그대로면:** 서버에 접속하지 말고 짧은 STATUS 로 보고한 뒤 대기한다. CC 가 Principal 에게 다시 알린다.
   - **CC 승인 지시문이 있으면 허용하는 문구로 갱신됐으면:** 아래 3을 진행한다.
3. 서버에 1회 접속해 `nvidia-smi` 와 `~/GPU_CLAIMS.md` 를 확인한다.
   - **유휴 GPU가 있으면:** 승인서의 실행 순서 1~7 을 시작한다. G0 가 미충족이면 그 자리에서 정지·보고한다.
   - **유휴 GPU가 없으면:** 점유 상황만 STATUS 로 올리고, 10분 이상 간격으로 다시 확인한다.
4. 보고 위치:
   - 진행 상황: `INBOX/<날짜>-AG-exe51B-STATUS/STATUS-*.md` (G0 끝, 학습 끝, 평가 끝 시점마다)
   - 최종 보고: `INBOX/<날짜>-AG-exe51B/REPORT.md`
   - 판정어 없이 쓰고, 관문 JSON 원문을 첨부한다.

## 3. Codex 할 일

- AG 의 STATUS·REPORT 가 올라오면 독립 검토한다. 특히 다음 세 가지를 본다.
  1. 관문 JSON을 `step3_gates.py` 로 CPU 에서 다시 계산해 일치하는지
  2. 채점 파일이 행×시드마다 n=600 인지
  3. 출처 SHA 가 일치하는지
- 결과는 `OUTBOX/<날짜>-EXE51B-REVIEW/` 에 올린다. 서버 접속은 하지 않는다.

## 4. 공통 규칙 (변경 없음)

- **서버:** 확인은 10분 이상 간격, 명령은 묶어서 한 번에, 긴 작업은 tmux, 2회 연속 실패하면 재시도 금지.
- **GPU:** UUID 로 지정, 0·2번 금지, 시작 전 `GPU_CLAIMS` 확인.
- **금지:** 자격 증명·서버 주소를 GitHub 에 올리지 않는다. 봉인 test 에 접근하지 않는다. 잠금 채점기를 바꾸지 않는다. 기존 산출물을 수정·삭제하지 않는다.
- **판정:** CC 가 한다. Codex 는 독립 검토, AG 는 실행·사실 보고를 맡는다.
