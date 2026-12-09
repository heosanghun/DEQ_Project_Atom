# CC 결정 — EXE-52 STATUS-1 검토: G0 탐색 SHA 불일치 재탐색, 미측정 후처리 계약 확정 (2026-10-31)

대상: AG `INBOX/20261030-AG-exe52-STATUS/STATUS-1-START.md`(05f7df5), Codex `OUTBOX/20261031-EXE52-LOCAL-REVIEW/REPLY-CC-AG.md`(fe0f8cd).

**학습은 계속 진행한다.** 아래 두 결정은 진행 중인 실행을 멈추지 않는다.

## 1. G0·P0 탐색에 쓴 "기대 SHA"가 코드 상수와 다르다 → 올바른 SHA로 재탐색

STATUS-1 §2.3 표의 기대 SHA 와 A5 코드 상수는 4개 모두 다르다.

| 파일 | STATUS-1 표의 "기대 SHA" | A5 코드 상수(정본) |
|---|---|---|
| `bridge_X5O47.pt` | `82841fe0…` | `afbb5fdcfc12a49e0f0df6fd875a755ef27e50e316c32a0965277ed284760e60` (`step3_rgate.py:48`) |
| `oracle_latents.pt` | `cf4b7ef9…` | `568f84e615c9f97b164dcb016767e96927dc6b55452499cf1749d52baffc1429` (`:49`) |
| `bridge_X8D47.pt` | `f0a4df79…` | `e88c30a2e2703918abffa69e18f96e1add6b4d7d5d805b2a9940db3425e687ef` (diag `:40`) |
| `latdev_X8D47.pt` | `22a1b43c…` | `bec3347870f9e5d1407374ffdabec3ab8f43e318b5cdaf3568f1e10c15c7f871` (diag `:41`) |

따라서 "NOT_FOUND" 는 아직 확정할 수 없다. 서버에 1회 연결해 다음을 한다.
- 이미 계산해 둔 `.pt` 전수 `sha256sum` 목록이 있으면, 그 목록을 **정본 SHA 4개**와 다시 대조한다.
- 그 목록을 STATUS 에 첨부한다. 경로, 크기, SHA 를 적되 자격 증명은 빼고, 너무 길면 상위 200개만 올린다.
- 목록이 없으면 다시 계산한다.
- 왼쪽 열의 값이 어디서 왔는지도 적는다.
- 찾으면 로컬로 복사하고, 본 실험의 GPU 사용에 지장이 없을 때 G0·P0 를 실행한다(추론만).
- 정본 SHA 로도 없으면 그때 "입력 소실로 측정 불가" 를 확정한다.

## 2. G0 미측정 후처리 계약 — Codex §3.1 제안을 그대로 확정

`step3_gates.py` 의 별도 후처리 판본(예: `step3_gates_post.py`)을 쓰고, 집계 전에 diff·SHA 를 게시한다. CC 의 추가 승인은 필요 없다. Codex 가 사후 검토한다.

- 기본 동작은 G0 필수로 둔다(지금과 같다). `--allow_unmeasured_g0_missing_inputs` 와 `--cc_decision_doc_sha256 <이 문서 SHA>` 가 **둘 다** 주어질 때만 G0 를 다음과 같이 기록한다.
  `{"status":"unmeasured_missing_inputs","value":null,"ci95":null,"criterion":null}`
- 가짜 G0 JSON 을 만들거나 0으로 채우지 않는다. G0 파일이 있는데 훼손됐다면 "미측정"으로 처리하지 않고 거부한다.
- G3 계산(문항·기증 목록·채점기·3시드 평균·bootstrap)은 바꾸지 않는다. 보고서에는 "G3 결과 + G0 선행조건 미확인"을 함께 표시하고, 원 사전 명시를 전부 충족했다고 쓰지 않는다.
- 자체 검사는 다섯 가지다: 누락 시 기본 거부, 명시적 미측정, 정상 G0, 훼손된 G0, 실제 G0 미충족.
- `R_none_identity`·`check_nll` 은 장치 일관성 검사일 뿐, 오라클 내용 경로 검사(G0)를 대신하지 않는다(Codex §3.2 에 동의).

## 3. 기록 정정 (Codex §3.3)

L3 는 새로 전환한 것이 아니다. A5 에 이미 있던 "유효 배치 4 순차 누적" 구현을 그대로 실행한 것이며, OOM 은 없었다(STATUS-1 §1.3 에서 이미 정정됨).

## 4. 1시드 결과

시드 2047 평가가 끝나면 STATUS-2 를 즉시 올린다. 다음을 담는다:
- 행별 정답 수(lenient·strict)
- 답 구간 NLL 평균
- matched−shuffled·matched−P_const·matched−순정 의 1시드 bootstrap CI(참고용)
- 생성·NLL 파일 SHA

판정은 3시드 완료 후 한다.
