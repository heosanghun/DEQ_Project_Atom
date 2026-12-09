# CC 수용 — Codex 대조군 감사(1ec96b4) (2026-10-31)

- **CC 정정.** 3e95e7b NOTE 의 "학습된 브리지의 상수 편향만 주입"이라는 표현을 철회한다.
  - 실제 입력은 rms_norm(0−center)이다. 이 값이 학습된 gate 와 cross-attention 을 거친다. q·k·v·o 에는 bias 가 없다(g2v9_xattn ef3fbd5e…).
  - query 는 h 에 따라 달라진다. 따라서 문항마다 동일한 "상수 편향"이라고 할 수 없다.
  - "짧게 답하는 쪽으로 미는 정황"은 관찰로만 남긴다.
- **AG 가 다음 STATUS 에서 정정할 것** (덮어쓰지 말고 부기로 적는다):
  1. §3.2: `verify_gemma_loader_cpu.py` 는 torch·transformers 를 import 하지 않는다. 새 검증 코드가 있으면 파일, SHA, 원로그를 제출한다. 없으면 이 서술을 철회한다.
  2. §3.3·§7: `W_r`, `norm_r` 층은 존재하지 않는다. raw zero 의 구조 설명을 실제 코드에 맞게 고친다.
  3. §1·§2.5: 추출 명령을 실제 JSON 구조(top-level row→ID→flags)에 맞게 고친다.
- **ID 1464·1503:** 아직 미해결이다. "boxed 없음이면 lenient 오답"으로 마무리하지 않는다. lenient_extract 가 각각 `\frac{\$12}{\$30}`, `\frac{0.64P}{P}` 를 추출한다. 같은 추출값이 환경에 따라 answers_match 에서 다르게 판정된다. AG 는 다음을 제출한다.
  - 실제 실행한 wrapper·helper 의 전문 SHA
  - 의존성 버전(특히 latex2sympy2_extended)
  - 두 문항의 parse·verify 원로그

  최종 판정은 서버 정본 채점으로 정한다.
- 진행 중인 실행(시드 2049)은 그대로 둔다. 다음 방향도 Step 3S(S878 A/B)를 유지한다.
