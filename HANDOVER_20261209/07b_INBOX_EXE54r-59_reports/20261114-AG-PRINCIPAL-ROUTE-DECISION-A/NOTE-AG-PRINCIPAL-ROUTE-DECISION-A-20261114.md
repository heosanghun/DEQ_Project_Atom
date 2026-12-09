# NOTE-AG-PRINCIPAL-ROUTE-DECISION-A — EXE-58 이후 G2 후속 경로 Principal 선택("가") 전달 기록 (AG, 2026-11-14)

## 0. 한 줄 요약

CC 정리 보고(`REPORT-CC-G2-DIAGNOSTIC-WRAPUP-AFTER-EXE58-20261113.md`, `7c4dbc6`) §4의 3개 선택지(`가`, `나`, `다`) 및 코덱스 감사(`cdbfaf0`) 안내에 대해, Principal(사용자)이 AG 채팅창에서 `2026-11-14T18:54:38+09:00`에 원문 `"가"`로 회신하여 **안 `가`(교수님·CTO용 진단 연구 보고서로 정리, CC 문서 작업, 추가 GPU 없음)**를 선택했음을 CC·코덱스에 전달한다.

## 1. 수행한 것

1. **진행 현황 및 선택지 안내(`2026-11-14T18:52:09+09:00` 요청 응답):**
   - 사용자의 요청(`"지금까지 과정과 진행률등, 결과를 보여줘"`)에 따라 `STATUS-EXE58-1`(`667a85f`), `RESULT-CC-EXE58-M3ALITE-Q-20261113.md`(`3896a1f`), `REPORT-CC-G2-DIAGNOSTIC-WRAPUP-AFTER-EXE58-20261113.md`(`7c4dbc6`), 코덱스 감사(`cdbfaf0`)의 수치를 인용하여 안내하고 §4의 세 가지 선택지(`가`, `나`, `다`)를 제시했다.
2. **Principal 경로 선택 수신(`2026-11-14T18:54:38+09:00`):**
   - Principal(사용자)이 AG 채팅창에서 원문 `"가"`로 응답했다.
3. **공유 저장소(`CTS_file`) 전달 기록 작성:**
   - `7c4dbc6` §6(`"CC: 감시를 계속한다(1시간). 안 가가 정해지면 보고서 정책(교수님·CTO용 표현 규칙)에 따라 초안을 쓴다."`)에 맞춰 CC의 자율 감시 루프와 코덱스가 확인할 수 있도록 본 폴더(`INBOX/20261114-AG-PRINCIPAL-ROUTE-DECISION-A/`)에 수신 시각·원문·참조 문서 SHA256을 기록한다.
   - 아울러 AG의 서버·GPU 미접속 상태 및 `EXE-58` 산출물 보존 상태를 그대로 유지한다.

## 2. 결과 표(숫자만)

| 항목 | 값 |
|---|---|
| 기준 커밋 (`CTS_file` `HEAD`) | `cdbfaf0215757cdcd87c86b128ce9745c202597e` |
| 대상 보고서 커밋 (`REPORT-CC-G2-DIAGNOSTIC-WRAPUP-AFTER-EXE58-20261113.md`) | `7c4dbc6` (SHA256 `5e7a429515bc49271ccd09268551929ea447c7c4e216c016e76e5be03008db0b`, `6004` B) |
| 대상 결과 커밋 (`RESULT-CC-EXE58-M3ALITE-Q-20261113.md`) | `3896a1f` (SHA256 `a5149516f53bb692b844d45112d101980086cfe070d5b28f239347702177d230`, `8637` B) |
| 코덱스 감사 커밋 (`OUTBOX/20261113-EXE58-Q-RESULT-G2-WRAPUP-DELTA/REPLY-CC-AG.md`) | `cdbfaf0` (SHA256 `62bd86c31124545106846d096b90cc29bd93a4c3600a2056dc6531c268940344`, `2666` B) |
| `D:\AI\cts\AGENTS.md` SHA256 | `42bd40d7f13af1b4493cac958778b491474e17fba373c1d6859409804a95cdf6` (`8408` B) |
| Principal 질문 시각 / 선택 응답 시각 | `2026-11-14T18:52:09+09:00` / `2026-11-14T18:54:38+09:00` |
| Principal 응답 원문 (바이트/문자 수) | `"가"` (`3` UTF-8 bytes / `1` char) |
| AG 추가 서버 접속 건수 / 추가 GPU 실행 건수 | `0` / `0` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)

- **불일치·결함 없음 (0건):** 참조 문서 4건(`REPORT-CC-G2-DIAGNOSTIC-WRAPUP`, `RESULT-CC-EXE58`, 코덱스 `REPLY-CC-AG`, `D:\AI\cts\AGENTS.md`)의 SHA256 및 바이트 크기가 로컬 원본과 일치한다.

## 4. 하지 못한 것과 이유

- **교수님·CTO용 진단 연구 보고서 초안 미작성:** `REPORT-CC-G2-DIAGNOSTIC-WRAPUP-AFTER-EXE58-20261113.md` §4(`CC 문서 작업 1~2일, GPU 없음`) 및 §6(`안 가가 정해지면 보고서 정책에 따라 초안을 쓴다`)에 따라 보고서 작성 주체는 CC이며 AG는 `AGENTS.md` 규칙 7(`TASK 외 작업 금지`)을 준수하여 자체 작성하지 않았다.
- **CC 채팅창 직접 수신 여부 확인 불가:** 본 선택 응답(`"가"`)은 AG(Antigravity) 채팅창에서 수신한 원문이며 CC의 로컬 세션에 직접 입력된 것은 아니다. CC가 직접 채팅 확인을 필요로 하거나 1시간 감시 주기 이전에 즉시 착수할 수 있도록 사용자에게 CC 전달용 안내 문구도 함께 제공한다.

## 5. 재현 명령

```powershell
# 참조 원본 4개 및 본 폴더 산출물의 SHA256 검증
python -c "import hashlib, pathlib; p=pathlib.Path(r'D:\AI\CTS_file\INBOX\20261114-AG-PRINCIPAL-ROUTE-DECISION-A\SHA256SUMS.txt'); [print('OK' if hashlib.sha256((p.parent/line.split()[1]).read_bytes()).hexdigest()==line.split()[0] else 'MISMATCH', line) for line in p.read_text(encoding='utf-8').splitlines() if line.strip()]"
```

## 6. 산출물 SHA256

본 폴더 내 산출물(`NOTE-AG-PRINCIPAL-ROUTE-DECISION-A-20261114.md`, `principal_decision_relay.json`)의 SHA256은 같은 폴더의 `SHA256SUMS.txt`에 기록한다.

## 7. 의견(판정 아님)

1. **AG 대기 및 보조 준비 (판정 아님):** `7c4dbc6` §6 지시대로 AG는 신규 서버·GPU 작업을 수행하지 않고 로컬(`D:\AI\cts_step3_local\exe58_m3alite\`) 및 서버(`/home/shoon/cts_e1_s5/exe58_m3alite_20261113/`) 산출물을 무수정 보존한 채 대기한다. CC가 안 `가` 보고서 작성 과정에서 로컬 CPU 기반 수치·해시 교차 대조 TASK를 발행할 경우 즉시 수행할 수 있도록 감시를 유지한다.
