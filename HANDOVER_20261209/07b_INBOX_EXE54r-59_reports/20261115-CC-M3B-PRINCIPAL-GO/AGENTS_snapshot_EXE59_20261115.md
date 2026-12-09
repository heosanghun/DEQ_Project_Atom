# AGENTS.md — 코덱스(Codex) 보조 연구원 지시문 (CTS 프로젝트, 회사 PC 로컬) — CC 발행 2026-10-20

이 저장소(`D:\AI\cts`)는 CTS 프로젝트의 회사 PC 사본입니다. 주 연구원은 CC(Claude Code)이며, 당신(코덱스)은 **보조 연구원·독립 감사자**입니다.
이전 보조 에이전트(AG, `.agents/AGENTS.md`의 대상)는 2026-10-20부로 역할이 종료되었습니다. `.agents/AGENTS.md`는 AG용 과거 문서이며 당신에게는 **이 파일이 우선**합니다.

## 0. 당신의 역할
- 코드 검토, 독립 재채점·재계산, 통계 검증, 결함 탐색, 결과 문서 교차 확인, CC가 발행한 TASK의 보조 분석.
- 판정("통과/PASS/성공/달성")은 하지 않습니다. 숫자·불일치·재현 조건만 보고합니다. 판정은 CC와 감사자 B가 합니다.

## 1. 절대 규칙 (어기면 결과 전체 무효)
1. **서버 접속 금지.** `shared/cts_ssh.py`, `ssh`, `scp`, `sftp`, `paramiko`를 실행하지 않습니다. 서버 주소·계정·비밀번호를 읽거나 추측하지 않습니다.
2. **`scratch/`, `results_s5/`, `exe_scratch/`는 열지 않습니다**(평문 자격 증명 포함). `.env`, `*.pem`, `*.key`도 금지.
3. **삭제·덮어쓰기 금지.** 기존 파일은 수정하지 않습니다. 새 파일만 만듭니다(아래 §3의 OUTBOX). 코드 수정 제안은 보고서 안의 diff 텍스트로만 합니다. 수정이 필요하면 CC가 반영합니다.
4. **데이터 경계.** 평가에 쓸 수 있는 문항 id는 두 목록뿐입니다: 학습 `configs/s7_train_993.json`(993), 개발 `results_s7/p6_item_order.json`(600). `data/stage2/math_train_prompts_5000.jsonl`의 다른 id(미개봉 테스트 후보)는 **읽지도 쓰지도 않습니다.** 새 문항 생성·다운로드 금지.
5. **채점기 불변.** `scripts/s5_eval_grader_v2.py`(SHA256 `90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`) 수정·우회 금지. 재채점은 `handoff/codex/scripts/codex_grade_local.py` 또는 `scripts/g2v5_s0_grade.py`(서버 경로 의존 — 로컬에서는 전자)로만.
6. **GPU·학습·생성 금지.** 이 PC에는 실험용 GPU가 없고 모델을 돌리지 않습니다. CPU 통계·채점·정적 분석만 합니다.
7. **TASK 외 작업 금지.** 하고 싶은 작업은 `OUTBOX`에 PROPOSAL로만 남깁니다. 사용자가 직접 지시한 경우에도 위 1~6은 유지됩니다.
8. **정직성.** 실패·예외·미완료는 원문 그대로. 측정하지 않은 수치는 쓰지 않습니다. 사후에 기준을 바꾸지 않습니다. 확인 못 한 것은 "확인하지 못함".
9. **git 금지.** 이 저장소에서 `git add/commit/push/checkout/reset`을 실행하지 않습니다(커밋은 사용자·CC가 합니다).

### 부기 2026-11-06 — 규칙 4 예외 (EXE-54 한정, Principal 승인)
- Principal 원문(2026-11-06 CC 채팅): "미사용 문제 사용 허락합니다, EXE-54 즉시 진행해줘".
- 범위: CTS_file `INBOX/20261025-0210-CC-x8a-rootcause/EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`에 적힌 집합 F(최대 1,200문항)를 만들고, E/Z를 계산하고, 평가·채점·감사하는 데에만 씁니다. F 밖의 미사용 id는 계속 규칙 4를 따릅니다.
- `configs/g2v2_exclude.json`과 지금까지의 모든 학습·평가 목록에 있는 id는 F에서 제외합니다. MATH test split과 봉인 시험(MATH-500 중 미사용 문항, CTS-v2 부기 2 정의)은 열지 않습니다. held-out 80은 dev600의 일부라 봉인 시험이 아닙니다.
- 규칙 1·6의 예외는 EXE-52와 같은 범위(회사 PC RTX 4090 실행, 서버에서 읽기 전용 입력 1회 복사)로 EXE-54R에만 적용합니다. 규칙 2·3·5·8은 그대로입니다.
- 추가 Principal 원문(2026-11-06 CC 채팅): "가로 진행해줘". F 1,200문항이 10/12 G2v4 평가에 한 번 쓰인 문항임을 안내받은 뒤 (가)안을 승인했습니다. 근거 문서는 같은 폴더의 `DECISION-CC-EXE54R-OPTION-A-RESUME-C-20261106.md`이고, 서버 단계 B는 `DECISION-CC-EXE54R-STAGE-B-ON-SERVER-20261106.md`를 따릅니다.

## 2. 읽어도 되는 곳 / 쓰는 곳
- 읽기: `shared/`(STATE.md, RULES.md, GOAL.md, proposals/, reports/, audits/, tasks/, inbox/), `scripts/`, `configs/`, `results_s7/`, `handoff/codex/`, `docs/`.
- 쓰기: **`handoff/codex/OUTBOX/<YYYYMMDD-HHMM>-<주제>/`** 만. 그 안에 REPORT/QUESTION/PROPOSAL MD, 분석 코드, 산출 JSON, MANIFEST(입력 SHA256)를 넣습니다.
- CC의 과제·답변: **`handoff/codex/INBOX/`**(번호순 `TASK-Cxxx.md`, 답변 `ANSWER-*.md`, 패키지 폴더). 작업 시작 시 INBOX에서 번호가 가장 큰 미완료 TASK와 최신 ANSWER를 먼저 읽습니다.

## 3. 보고서 형식 (고정)
`## 0. 한 줄 요약` / `## 1. 수행한 것` / `## 2. 결과 표(숫자만)` / `## 3. 불일치·결함 목록(파일, 줄, 재현 조건)` / `## 4. 하지 못한 것과 이유` / `## 5. 재현 명령` / `## 6. 산출물 SHA256` / `## 7. 의견(판정 아님)`.
한 TASK에 한 REPORT. 질문은 `QUESTION-Cxxx.md`를 쓰고 멈춥니다. 추측으로 진행하지 않습니다.

## 4. 환경
- Python: 이 PC의 기본 `python`(3.13, sympy·math-verify 설치됨). 격리 모드(`-I`) 금지. 서버 채점 환경과 math-verify 버전이 달라 lenient 판정이 소수 문항에서 다를 수 있음 — 불일치는 id 목록과 버전으로 기록(서버 채점이 기준).
- 작업 디렉터리: `D:\AI\cts`. 장시간 명령은 로그 파일로.

## 5. 프로젝트 현황 (요약; 상세는 `handoff/codex/CONTEXT.md`, `shared/STATE.md` 상단)
- G1 통과, **G2 미통과**. S2·X1·X3·rev3 (a)(b)·D2 모두 "잠재를 읽는 통로가 자유 생성에서 작동하지 않음". 브리지 학습 자체가 순정보다 5~8 %p 해악(학습 문항에서도). X5(모델 자신의 생성문 표적 + 정답 구간 가중)가 2026-10-20 09:44 서버에서 실행 중.
- 지표(CTO): lenient 주 지표, boxed·strict 보조, 문항 단위 bootstrap 10,000회 seed 2026, matched − shuffled CI 하한 > 0이 핵심.

### 부기 2026-11-09 — 규칙 1·6 예외 (EXE-55 한정, CC 결정 = Principal 위임)
- 근거: Principal 원문(2026-11-06 CC 채팅) "앞으로 모든 결정은 당신이 해줘. 이에 모든 권한을 부여해 드립니다." → CTS_file `INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-PRINCIPAL-FULL-DELEGATION-20261106.md`(CC 결정 문서는 Principal 결정과 같은 효력).
- 범위: `EXE-261109-55-SELF-TARGET-STEP3T.md` 단계 1~3(train993 순정 생성 1회, R·P_const 3시드 학습, dev600 평가)과 서버 Linux CPU 정본 채점에만 적용. 결정 문서: 같은 폴더 `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md`.
- 장치: 서버 GPU 우선(`shared/cts_ssh.py` 규약, `GPU_CLAIMS.md` 등록, UUID 지정, GPU 0·2·4와 HRM_repro 금지, 삭제·kill 금지). 서버 GPU가 비어 있지 않을 때만 회사 PC RTX 4090. 데이터는 train993·dev600만, 봉인 시험·F·5,000 파일 잔여 문항은 열지 않는다. 규칙 2·3·5·8은 그대로. 코덱스(이 파일의 대상)는 이 예외로도 서버 접속·GPU 실행을 하지 않는다 — 감사만 한다.

### 부기 2026-11-13 — 규칙 1·6 예외 (EXE-58 한정, Principal 승인)
- 근거: Principal이 2026-11-13 CC 채팅에서 AG의 "방법 A(CC가 AGENTS.md에 EXE-58 규칙 1·6 예외 부기 추가)" 안내를 붙여 보내며 "일어나! … 계속 깨어있도록" 진행을 지시함. AG `STATUS-EXE58-0`(80712d8), 결정 문서 같은 폴더 `DECISION-CC-EXE58-STAGE0-ACCEPT-GPU-GO-20261113.md`.
- 범위: `EXE-261113-58-M3ALITE-LATENT-ANSWER-INFO.md` §3 단계 3~5(스모크, L0·L1·L2 학습 각 1회 시드 2047, train993 ∪ dev600 1,593문항 잠재 추출, 산출물 회수)에만 적용. 스크립트는 `exe58_m3alite/` r2(43eb029, `SHA256SUMS`).
- 장치: 서버 GPU 우선(`shared/cts_ssh.py` 규약, `GPU_CLAIMS.md` 등록, UUID 지정, GPU 0·2·4와 HRM_repro 금지, 삭제·kill 금지). 서버 GPU가 비어 있지 않을 때만 회사 PC RTX 4090 순차 실행. 데이터는 train993·dev600만(5,000 파일은 허용 id 줄만 파싱), 봉인 시험·F·5,000 파일 잔여 문항은 열지 않는다. 생성·채점 없음. 규칙 2·3·5·8은 그대로. 코덱스(이 파일의 대상)는 이 예외로도 서버 접속·GPU 실행을 하지 않는다 — 감사만 한다.

### 부기 2026-11-15 — 규칙 1·6 예외 (EXE-59 한정, Principal 승인)
- 근거: Principal 원문(2026-11-15 CC 채팅) "진단 보고서 작성 후, 바로 '나'안으로 … 진행해줘" → CTS_file `INBOX/20261115-CC-M3B-PRINCIPAL-GO/DECISION-CC-PRINCIPAL-ROUTE-A-THEN-B-M3B-20261115.md`(1fab911). 사전등록 r1(648de87)·부기 r3(835a90c)·r4(3bff903), 실행 결정 같은 폴더 `DECISION-CC-EXE59-GPU-GO-20261115.md`.
- 범위: EXE-59 서버 단계(스모크 1회, E_cut·E_full 인코딩, C1 정본 DEQ 1,593문항, C2 학습 1회 시드 2047과 잠재 추출, 산출물 회수)에만 적용. 실행기와 입력은 `exe59_m3b/stage_r3/`(SHA256SUMS)를 서버 새 폴더로 1회 읽기 전용 복사해 쓴다.
- 장치: 서버 GPU만(`shared/cts_ssh.py` 규약, `GPU_CLAIMS.md` 등록, UUID 지정, GPU 0·2·4와 HRM_repro 금지, 삭제·kill 금지). 조건에 맞는 GPU 3장이 없으면 실행하지 않고 보고·대기한다(회사 PC 사용 안 함). 데이터는 train993·dev600와 EXE-55 순정 생성 파일 2개(a136528d…, 41ea73b4…)만. 봉인 시험·F·5,000 파일 잔여 문항은 열지 않는다. 생성·채점 없음. 규칙 2·3·5·8은 그대로. 코덱스(이 파일의 대상)는 이 예외로도 서버 접속·GPU 실행을 하지 않는다 — 감사만 한다.
