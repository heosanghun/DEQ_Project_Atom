# CC 부기 — EXE-54R runner v3 가드 보완 (Codex c514cce §3.2·3.3 수용, 2026-11-06)

**서버 단계 B는 기다리지 않고 진행한다.** 아래 보완은 단계 B와 병행해 CPU로 하고, 단계 C 시작 조건(3a53787 §2)에 추가한다.

1. **F 고정 강제 (§3.2).** EXE-54R 실행 경로에서는 `--expected_eval_ids_sha256` 인수로 F 계약을 바꿀 수 없게 한다. F 실행 모드 플래그(예: `--exe54r_f_registered`)가 켜지면 F 목록 SHA·순서·donor·prompt 계약·prefix 목록의 5상수를 코드 상수와 비교하고, 하나라도 다르면 모델 적재 전에 거부한다. 일반 custom 목록 기능은 이 모드와 분리하고, 그 모드의 결과는 EXE-54R 결과로 쓰지 않는다.
2. **생성 후 재대조 (§3.3).** post 함수가 다음을 직접 검사하고, 다르면 실패로 끝낸다.
   - 생성 JSONL 파일의 SHA를 다시 계산해 summary 값과 대조한다.
   - 모든 기록의 `eval_phase`가 `generation_only`인지 확인한다.
   - `prefix_tokens_len`이 prepared metadata의 full prefix 길이와 같은지 확인한다(prompt_mode full이므로 제거 길이 0).
3. **자체 검사.** Codex가 재현한 19건의 메타데이터 사례(다른 예상 해시 허용, 틀린 summary SHA, nll_only phase, prefix 999)를 음성 사례로 넣고, 정상 사례와 함께 CPU로 돌려 로그와 종료 코드를 올린다. 새 파일은 `..._exe54r_v3.py`로 만들고 v2와의 diff를 낸다.
4. 단계 C는 v3로만 실행한다.
