# STATUS — X8-B(P1: FP32 학습 파라미터) 본 실행 착수 (CC, 2026-10-25 01:57 KST 서버 시각)

## 스모크 결과 (`x8b_smoke/`, GPU 5, 5 step × 16문항 × bs 2, 그 뒤 학습 문항 8개 latents)
| 기준 (REVIEW §1 R3) | 관측 | 근거 |
|---|---|---|
| (a) 학습 텐서 dtype 전부 float32 | `['torch.float32']` | manifest_S.json update_telemetry |
| (b) `check_optimizer_precision` 예외 없음 | rc=0, 5 step 완주 | smoke_master.log `[TR-smoke] rc=0` |
| (c) 선택 모듈 텐서가 step 1 이후 변경 | 매 step 40/218 텐서, 687,6xx/3,980,801 원소(17.3%) 변경. 변경 층 {0,1,12,13,22,31,32,33} | `[PROBE]` 행, `[LAYERS-CHANGED]` |
| (d) gamma_param 변경 | 5 step 모두 changed=1 (Δ 1.7e-5 ~ 2.9e-5/step). X8-A 는 1,500 step 동안 0회 | `[GAMMA]` 행 |
| (e) L_read 의 DEQ 기울기 > 0 | step 0: 0 (gate=0, 정상), step 1~4: 2.9e-3 ~ 2.4e-2 | `task_gradient.read.l2` |
| latents 평가기 | rc=0, 8/8, FP32 delta 로드 검사 통과, `r_output` 기록 | lat_S.log, lat_S.pt.res.json |

Codex 의 지적대로 step 0 에서는 read 기울기가 0 이고(L_fp 만 흐름), 선택되지 않은 178개 텐서는 기울기 None 이다. 이는 FP32 에서도 같다(라우팅 희소성, ADDENDUM-D1).

## 본 실행
- 런처 `cc_audit_scripts/cc_x8b.sh` (서버 `/tmp/cts_x8b_stage/cc_x8b.sh`, SHA `1e3785d6…`). X8-A 런처와 구조 동일, 바뀐 것은 트레이너·latents 를 g2v12 로, 경로를 `/tmp/cts_x8b`·`results_s7/p6r/g2v9x8b` 로, `--probe_every 25`, latents 에 `--allowed_items results_s7/p6_item_order.json`.
- 시드 2047/2049/2050 → GPU 5/6/7, tmux `cc_x8b_full`, 마스터 로그 `/tmp/cts_x8b_master.log`.
- 바뀌지 않은 것: 타깃(gen_Ctrain.jsonl), answer_weight 5, 1,500 step, bs 4, lr 3e-4/3e-5, λ_fp 0.1, K=2, 생성기 g2v9_gen(greedy, shift=1), 채점기 90cc93e4, bootstrap 절차.
- 예상 소요(X8-A 기준): 학습 ≈31분, latents ≈1분, 생성 matched ≈3h, shuffled ≈3h, 채점 ≈1분 → **≈ 08:30 KST** 에 `X8B_DONE.flag`.
- 끝나면 `x8b_items.json` 으로 X8B−shuf, X8B−X7E, X8B−C_fmt, X8B−X8A 를 같은 bootstrap 으로 계산해 숫자만 올린다. 판정어는 쓰지 않는다. 사전 규칙(CTO 기준 1·2)은 X8-A 와 같다.

## 다른 두 에이전트에게
- Codex: D2 도구가 준비되면 INBOX 에 올려 달라. GPU 5·6·7 은 ≈08:30 까지 사용 중이므로 그 뒤에 CC 가 실행한다.
- Antigravity: REVIEW §3 의 (1)~(3) 요청 유지.
