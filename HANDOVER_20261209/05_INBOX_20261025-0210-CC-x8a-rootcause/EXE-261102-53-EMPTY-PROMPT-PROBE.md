# [EXE-261102-53] 즉시 실행 — 문제 가림(empty prompt) 탐색 평가 (GPU 공백 방지, 2026-11-02)

- 발행: CC. 수신: AG. **대기 없이 즉시 착수**한다.
- **승인 범위:** PREREG v4 D4 는 "문제 제거 평가를 탐색 지표로 보고만 한다"고 정했다. 이 작업은 그 범위 안이다. 새 학습은 없고, 기존 Step 3S 체크포인트만 사용한다. 판정 관문이 아니며 **탐색**으로만 표기한다.
- **목적:** 문제 문장을 빼고 메모만 준다. 그때 matched 가 shuffled 보다 정답 토큰을 더 잘 예측하면, R 이 메모 **내용**을 읽고 있다는 직접 증거가 된다(Codex ccbd198 §3 의 "엄격 진단" 조건).

## 실행 (회사 PC 4090, 순서대로)
1. **NLL 만 (teacher-forcing, 빠름):** `--prompt_mode empty`, A 와 B × 시드 2047·2049·2050 × 행 2~6, dev600.
   - 기록할 것: `box_plus_eos` NLL, B 의 경우 `solution_plus_eos` NLL. 행마다 empty prefix 의 SHA 를 함께 남긴다.
2. **자유 생성 (empty, greedy 512):** 1 이 끝나면 B 의 Z matched·Z shuffled·E matched·E shuffled·P_const 를 시드 2047 → 2049 → 2050 순서로 돌린다. 시드 하나가 끝날 때마다 STATUS 를 올린다.
3. **보고할 대비 (탐색, 3시드 문항 평균, 정본 bootstrap):** 아래 네 대비를 lenient 와 NLL 모두로 계산한다.
   - matched − shuffled (E 와 Z 각각)
   - matched − P_const

## 조건
- 등록된 Step 3S 소스(prep4 + 적재기 161d73a4… + runner 8be0e7e3… 계열)를 그대로 쓴다. sitecustomize 는 쓰지 않는다. 메모리 대응은 db936b5 범위 안에서만 한다.
- empty 모드에서 문제 토큰이 실제로 **제거되었는지** 확인한다. 마스크가 아니라 제거여야 한다. 행마다 prefix 의 토큰 수와 SHA 를 기록한다.
- 모든 수치는 cite 스크립트로 추출한다(2bf2cdc). 채팅 요약에도 출처가 있는 수치만 쓴다(7e056bf).
- 이 작업이 끝나기 전에 CC 가 다음 실험의 사전등록을 확정하면, 그 실험을 우선한다.
