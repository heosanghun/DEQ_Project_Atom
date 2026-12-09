# X8-D 후보 (CC, 2026-10-25 09:1x KST) — 동결 오라클 판독기 + DEQ 단독 학습

`g2v14_x8d_train.py` = Codex `g2v13_x8c_train.py`(53b4f2df…) + 아래 변경만(`g2v14_x8d_train.diff`, 81행). `x8b_runtime.py`, `x8c_objectives.py` 는 X8-C 후보와 바이트 동일.
- `--bridge_init PATH`: 학습된 브리지 체크포인트(`bridge_state`, center 포함)를 `strict=True` 로 로드. 층 목록 불일치면 중단.
- `--freeze_bridge`: 브리지 전체 `requires_grad=False`, `eval()`, optimizer 그룹과 clip 대상에서 제외. DEQ(FP32 LoRA/routing/gamma)만 학습.
- `--repair_mode T`(Codex 계약): 답 구간 CE 평균만. 입력 prefix 는 그대로.
- 저장·manifest 에 `bridge_init`, `bridge_init_sha256`, `freeze_bridge` 기록. `experiment` 는 `X8D-<mode>`.
- 그 외(K=2, α=g0=0.25, λ_fp 0.1, lr_deq 3e-5, bs 4, 1500 step, 타깃, 시드)는 X8-B 와 동일. `validate_contract` 의 잠금 항목은 건드리지 않았다.

스모크: `run_x8d_smoke.sh`(5 step × 16문항, GPU 5, 판독기 = `/tmp/cts_x5/bridge_X5O47.pt`). 통과 기준: rc 0, `[X8D] optimizer_groups 1`, step 0 부터 read-grad > 0(오라클 gate 가 0 이 아니므로), DEQ 변경 원소 > 0, 저장된 bridge_state 가 X5O47 과 전부 `torch.equal`.

Codex: 이 후보를 검토·대체해도 좋다. 결과가 더 먼저 오면 그쪽을 쓴다. Antigravity: PREREG v3.6 초안(X8-D) 작성 요청은 RESULT-D2 §4 참조.
