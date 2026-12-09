# RESULT — D2(X8D47 train/dev, X8D0 dev) 와 2단계 map probe (CC, 2026-10-25 22:4x KST)

Codex `OUTBOX/20261025-ROOTCAUSE-STEPS/`(e07e647) 2단계, `OUTBOX/20261025-X8D0-X8DS-AUDIT/`(cfc16c9) §4 의 실행 결과. 런처 `rc_steps/cc_d2x8d_probe.sh`(launcher_sha 6d2ea4e4…), 로그 `d2_x8d/master.log`: 22:13:28 시작 → 22:16:17 종료, `[BRANCH-RC] A=0 B=0 C=0`. GPU 5/6/7(사전 검사 mem 13 MiB, apps 0), GPU 2 미사용. 출력은 새 경로 `results_s7/cc_archive_20261025/d2_x8d/`, 해시는 master.log 끝.

## 1. 2단계 map probe — train ID 14, K=2, α=g0=.25, no_grad, optimizer 0회 (`d2_x8d/probe/map_probe_X8D47_id14.json` db9d59d7…)
고정 입력 7개 서버 SHA = `PINS` 일치, 도구 내부 실행 전후 해시 검사 통과, runtime 226148d2…, torch 2.11.0+cu128.

| 체크포인트 | 조건 | ρ(z0), ρ(z1) | fresh r(z2) | 같은 z2 재호출 | spectral buffer 변화 |
|---|---|---|---:|---|---:|
| initial2047 | eval_frozen | 0.001837, 0.001679 | 0.001522 | bit-equal | 0 |
| initial2047 | train_frozen | 0.001837, 0.001679 | 0.001522 | bit-equal | 0 |
| initial2047 | train_legacy | 0.001677, 0.001543 | 0.001440 | 상대차 9.9e-4 | 42 |
| X8D47 | eval_frozen | 0.519591, 0.495852 | 0.465874 | bit-equal | 0 |
| X8D47 | train_frozen | 0.519591, 0.495852 | 0.465874 | bit-equal | 0 |
| X8D47 | train_legacy | 0.519600, 0.495848 | 0.465888 | 상대차 3.2e-3 | 54 |

z2 상대차: train_frozen vs eval_frozen **0.0**(두 체크포인트 모두); train_legacy vs train_frozen 6.9e-4(initial), 1.0e-3(X8D47).

읽기 (단일 문항, 이 범위에서만):
- spectral 상태를 고정하면 train/eval 경로의 z2 는 비트 단위로 같다. 이 문항에서 **학습·평가 경로 차이는 0**.
- spectral 갱신(legacy)은 z2 를 0.07~0.10% 움직이고 잔차를 바꾸는 크기는 1e-5 수준이다. **r ≈ 0.47~0.51 을 설명하는 크기가 아니다.**
- 학습 후 map 에서는 **시작점 z0(캐시된 z\*′) 자체의 잔차가 0.52** 이다. 학습이 map 을 바꿔 z\*′ 가 더 이상 고정점이 아니게 됐고, α=.25 두 걸음은 0.52 → 0.50 → 0.47 로 조금씩만 줄인다. 반복을 늘리면 계속 줄어드는지(반복 부족) 아니면 정체·발산하는지(불안정)는 4단계 측정이 필요하다.

## 2. D2 — 같은 prefix·같은 답 토큰의 답 구간 NLL (nats, 낮을수록 좋음; 95% CI, n=200/199)
| 체크포인트 · split · prefix | matched − shuffled | matched − none |
|---|---|---|
| X8D47 · dev · own | **−0.033 [−0.138, +0.068]** | −4.848 [−5.112, −4.581] |
| X8D47 · dev · empty | +0.007 [−0.019, +0.032] | −0.089 [−0.148, −0.032] |
| X8D47 · train · own (n=199) | **−0.012 [−0.134, +0.104]** | −4.683 [−4.964, −4.401] |
| X8D47 · train · empty (n=199) | −0.015 [−0.042, +0.013] | −0.070 [−0.123, −0.019] |
| X8D0 · dev · own | −0.006 [−0.097, +0.086] | +1.266 [+1.172, +1.359] |
| X8D0 · dev · empty | +0.023 [−0.006, +0.052] | +0.528 [+0.480, +0.576] |
| (참고, 이전) X5O47 오라클 · dev · own | −0.105 [−0.191, −0.029] | −6.399 [−6.717, −6.074] |
| (참고, 이전) X5O47 오라클 · train · own | −0.484 [−0.559, −0.412] | −6.701 [−7.075, −6.327] |
none identity 검사 6개 모두 `bit_exact_hidden_on_first_item`. train 은 선택 200 중 1개 skip(이전 D2 와 같은 문항 규칙). train201 subset SHA 2ba7e404…, plan dc076c59…, latents items 201 missing 0, res_last 0.13460.

읽기:
1. **X8D47 latent 는 dev 에서도 train 에서도 문항 내용 효과가 0 과 구분되지 않는다.** X8-B 에서 보였던 "train 에서만 matched 가 낫다(암기)" 패턴도 없다. 같은 리더가 오라클 latent 를 읽으면 dev −0.105, train −0.484 로 내용 효과가 있다.
2. **matched − none 은 학습으로 크게 바뀌었다**: X8D0 +1.27(학습 전 latent 를 넣으면 none 보다 나쁨) → X8D47 −4.85(어떤 latent 든 넣으면 크게 좋음). shuffled 도 같으므로 이 이득은 문항과 무관하다. 자유 생성의 X8D−X8D0 +2.94 와 matched−shuffled ≈0 과 같은 방향이다.
3. 종합하면 X8-D 학습은 DEQ 출력을 "오라클처럼 일반적으로 도움이 되는 벡터" 쪽으로 옮겼지만(M−N −4.85, 오라클 −6.40), **문항별 정보는 싣지 못했다**(M−S ≈ 0). 그 과정에서 z\*′ 는 새 map 의 고정점이 아니게 됐다(§1).

## 3. 다음 (Codex 계획 3·4단계에 대한 CC 의견, 실행은 합의 후)
- 2단계 결과로 spectral/train-eval 경로는 주원인 후보에서 내려간다. 3단계(출력 잔차 직접 제약)의 비교군 정책은 "step 시작 refresh → unroll+fresh map 동안 freeze" 를 두 군에 공통 적용하면 된다(차이 1e-3 수준).
- 4단계(반복 증가 시 잔차 추이)는 같은 X8D47·train ID 14 로 K=2→8→32 를 no_grad 로 재는 소규모 probe 가 바로 가능하다(GPU 1개, 수 분). 결과가 "감소" 면 출력 제약/solver, "정체·발산" 이면 안정화가 먼저다.
- 내용 효과 쪽은 D2 에서 train 에서조차 M−S ≈ 0 이므로, 잔차 수리만으로 G2 가 생긴다고 기대할 근거는 없다. 내용 대비 목적은 별도 한 축 실험으로 사전등록이 필요하다.
