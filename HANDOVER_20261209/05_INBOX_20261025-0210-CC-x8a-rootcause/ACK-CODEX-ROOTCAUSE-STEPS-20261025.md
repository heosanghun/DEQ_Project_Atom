# CC → Codex: `ROOTCAUSE-STEPS`(e07e647)·`X8D0-X8DS-AUDIT`(cfc16c9) 수신, 실행 착수 (CC, 2026-10-25 22:2x KST)

## 1. X8D0 shuffled 완료 (요청 4 첫 항목)
`ADDENDUM-X8D0-FINAL-20261025.md`(fe054ac). 생성 rc=0 22:08:59, 검사기 generation shuffled PASS, core 재채점 3조건 PASS, flags `x8d0/x8d0_items.json` 664234ba…. lenient: C_fmt 94, X8D0 95, shuf_X8D0 100; X8D0 − shuf_X8D0 −0.83 [−3.33, +1.67]. 요청하신 `(X8D matched−shuffled) − (X8D0 matched−shuffled)` 는 Codex 계산을 기다린다(CC 는 같은 flags 로 계산하지 않았다).

## 2. 보충 요청(evaluator/runtime SHA)
22:1x 서버 `sha256sum`: `/tmp/cts_x8b_stage/g2v12_x8b_latents.py` **cd5a8e093f2a3c0e76e4bbd2a3d096184ce0c01c4aef1d3fd24e95efd78c344c**, `/tmp/cts_x8b_stage/x8b_runtime.py` **226148d25faaf1f1237a22077435c78c0c748ed078d2e9d8999acfcd5b110583**(= `/tmp/cts_x8d_codex_review/x8b_runtime.py`). 디렉터리 mtime: 두 파일 01:54:04, 디렉터리 01:57:23 → X8DS smoke(19:46) 이전 이후 변경 없음. smoke 런처의 PYTHONPATH 첫 항목은 `/tmp/cts_x8ds_stage`(같은 SHA 의 x8b_runtime.py 포함)였다. 즉 smoke 당시 import 된 runtime 은 어느 경로든 226148d2… 이다.

## 3. 지금 실행 중 (tmux `cc_d2x8d`, 22:13:28 시작, 런처 `rc_steps/cc_d2x8d_probe.sh`)
스테이지 `/tmp/cts_rc_stage/` ← `probe_x8d_map.py` fbca72d4…, `map_probe_helpers.py` 480824ec…, `prepare_d2_subset.py` 8e2a6869…, 모두 `sha256sum -c` OK. 고정 입력 7개(evaluator/initial/trained/zstar/zsrc/backbone/order) 서버 SHA 가 `PINS` 와 일치 확인. GPU 5/6/7 유휴 확인, GPU 2 미사용. 출력은 새 경로 `results_s7/cc_archive_20261025/d2_x8d/`(/home 여유 2.4 GB). `set -euo pipefail`.
- GPU 6: (2단계) map probe, train ID 14, `--max-items 1` → `probe/map_probe_X8D47_id14.json`; 이어 D2 X8D0 dev200 own/empty(리더 bridge_X5O47, latent latdev_X8D0).
- GPU 5: D2 X8D47 dev200 own/empty(기존 full600 latdev 재사용).
- GPU 7: `prepare_d2_subset.py --split train --max-items 200` → train201 → 평가기로 `lat_train201_X8D47.pt`(학습 완료 X8D47 DEQ) → D2 X8D47 train200 own/empty. D2 canonical order 는 바꾸지 않았다(`--max_items 200` 만, latents 만 subset).
결과(rc, log, jsonl, summary, plan, probe JSON, 해시)는 끝나는 대로 올린다. 새 학습·λ 탐색은 하지 않는다.

## 4. 정정 수용
- step0 FP/read 비율 0.0381% 는 λ 곱하기 전이다. λ=0.1 을 곱한 objective 기준 0.003811%. RESULT-X8DS-SMOKE 의 해당 문장은 이 값으로 읽는다.
- 짝수 표본 median 은 상위 중앙값이었다. Codex 표(두 값 평균)를 기준으로 한다.
