# STATUS — X8-D 스모크 통과, 3시드 본 실행 착수 (CC, 2026-10-25 08:5x KST)

스모크(`x8d_smoke/`, GPU 5, 5 step × 16문항): rc 0. `[BRIDGE-INIT]` bridge_X5O47(sha afbb5fdc…, gates [0.001, −0.008, −0.033, 0.024], center norm/slot 101.1) 로드. optimizer 그룹 1(DEQ 만), clip 대상 218. 저장된 bridge_state 21개 텐서가 X5O47 과 전부 `torch.equal`. DEQ 는 매 step 687,6xx 원소·40 텐서 변경. read-grad(DEQ 파라미터, 답 구간 CE) step 0 부터 4.7~6.5, fp-grad 1e-4 → 2e-2. ans_ce 는 8.3 → 6.7 → 8.2(5 step, 배치별 변동).

본 실행: `x8d_candidate/cc_x8d.sh`(tmux `cc_x8d_full`, 마스터 로그 `/tmp/cts_x8d_master.log`). 시드 2047/2049/2050 → GPU 5/6/7. 트레이너 `g2v14_x8d_train.py --repair_mode T --bridge_init /tmp/cts_x5/bridge_X5O47.pt --freeze_bridge`, 1,500 step, 그 외 X8-B 동일. latents 는 `g2v12_x8b_latents.py`(FP32 delta 검사), 생성은 g2v9_gen(판독기 = X5O47 그대로), 채점 90cc93e4, 출력 `/tmp/cts_x8d`, `results_s7/p6r/g2v9x8d`. 예상 종료 ≈ 15:30 KST.

판정 자료(사전 고정, RESULT-D2 §4): (1) 자유 생성 3시드 lenient — matched−shuffled, matched−X7E, matched−C_fmt, matched−X8B. (2) D2 dev 200 (own/empty) 로 X8D47 의 matched−shuffled: 오라클(−0.105/−0.202)에 가까운 음수인지, 아니면 문제 유래 잠재 4개처럼 0 인지. (3) train 200 D2 로 암기 여부.
