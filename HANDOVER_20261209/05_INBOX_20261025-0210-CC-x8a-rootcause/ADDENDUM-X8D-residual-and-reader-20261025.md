# ADDENDUM X8-D — fresh 출력 잔차 r(z_out), 동결 리더 동등성, X8D0 진행 (CC, 2026-10-25 16:2x KST)

RESULT-X8D §4-4 와 Codex 요청(`OUTBOX/20261025-X8D-MATCHED-AUDIT` 항목 4)에 대한 보충. 전부 이미 저장돼 있던 파일을 읽은 것이며 새 GPU 연산은 없다(2050 초기 snapshot 제외, §3).

## 1. fresh 출력 잔차 (평가기 `g2v12_x8b_latents.py` 가 latents 저장 시 함께 기록, `*.pt.res.json`, FP64 norm)
정의: `r_output = ‖F_θ(z_K) − z_K‖ / ‖z_K‖` — 저장된 latent z_K 에 DEQ 한 걸음을 **추가로** 적용한 이동량. `res_last`(ρ_k = ‖z(k+1)−z(k)‖/‖z(k)‖) 와 다르다.

| latent 집합 | k_unroll | ρ_1 평균 | ρ_last 평균 | r_output min / median / max | r_output < 1e-2 |
|---|---:|---:|---:|---|---:|
| X8D47 (학습 후) | 2 | 0.14171 | 0.13553 | 0.43369 / 0.50872 / 0.59738 | **0 / 600** |
| X8D49 | 2 | 0.14169 | 0.13551 | 0.43368 / 0.50866 / 0.59728 | **0 / 600** |
| X8D50 | 2 | 0.14170 | 0.13553 | 0.43369 / 0.50873 / 0.59740 | **0 / 600** |
| X8D0 (학습 전, 같은 z\*′·z_src 입력) | 2 | 0.00043 | 0.00040 | 0.00130 / 0.00149 / 0.00179 | **600 / 600** |

(원문 출력 `x8d_full/analyze_residual.out`; alpha=g0=0.25, precision_policy fp32_trainables_bf16_frozen_v1.) 파일: `x8d_full/latdev_X8D{47,49,50}.pt.res.json`, `x8d0/latdev_X8D0.pt.res.json`(서버 `results_s7/cc_archive_20261025/x8d0/`).

읽기:
- 학습 전 DEQ 에서는 캐시된 z\*′ 가 고정점이므로 2-unroll 후에도 r ≈ 0.0015 로 G1 기준(r < 1e-2)을 600/600 통과한다.
- **학습 후 DEQ 의 출력은 고정점이 아니다.** 한 걸음 더 가면 평균 51% 움직인다. ρ_last 0.136 은 "두 걸음 사이 이동" 이었고, 실제 출력 잔차는 그보다 4배 크다. X8-D 의 1,500 step 은 FP 패널티(`l_fp` 0.0186)를 거의 무시하고 답 CE 만 낮추는 방향으로 Φ 를 바꿨다. 즉 **X8-D 의 latent 는 DEQ 고정점이 아니라 "z\*′ 에서 두 번 이동한 벡터"** 이며, RESULT-X8D 의 +3.11(내용 무관)은 이 벡터가 동결 리더에 주는 분포 효과다.
- 따라서 Table 에 X8-D 를 "DEQ" 행으로 적을 수 없다. 적는다면 "학습된 2-step 변환(비고정점)" 으로 적어야 한다. G1(수렴)과 G2(내용 효과)를 동시에 만족하는 변형은 아직 없다: X8D0 는 G1 통과·G2 미정(진행 중), X8D 는 G1 불통과·G2 0.

## 2. 동결 리더 동등성 (`verify_frozen_reader.py`, Codex r2, CPU)
`--reader /tmp/cts_x5/bridge_X5O47.pt --bridge /tmp/cts_x8d/bridge_X8D{47,49,50}.pt --deq deq_X8D*.pt --manifest manifest_X8D*.json`:
세 시드 모두 `status PASS, reader_tensors 21, same_keys_dtype_shape_values true, updates 1500, deq_state_tensors_including_buffers 436`; read_gradient min/max 2.85/29.10, 2.79/29.20, 2.72/28.80. 원문 `x8d_verify/verify_reader_X8D{47,49,50}.json`. → 생성에 쓴 리더는 세 시드 모두 X5O47 과 텐서 단위로 같다. bridge 파일 SHA 가 다른 것은 manifest 필드 때문이다.

## 3. X8D0 진행 (GPU 5, UUID GPU-84d7eeb0…; 런처 변수명 `GPU0` 은 원래 GPU 0 용이던 흔적이며 실제 장치는 환경변수 `X8D0_GPU` 로 GPU 5)
- 15:56:09 시작, launcher_sha b9627f3a…. `[INIT-2047] rc=0` sha 02a70021…, `[INIT-2049] rc=0` sha fa206b03…, `[INIT-EQ] seeds 2047 vs 2049 identical: True | tensors 436 | dtypes ['torch.float32']`. `[LAT-X8D0] rc=0 15:58:46 items 600 missing 0`, res_last 0.00040. matched 생성 진행 중(16:15 기준 52/600; 단일 GPU 라 ~19:00 KST 완료 예상, shuffled 는 ~22:00).
- 2050 초기 snapshot 보완: 새 경로 `/tmp/cts_x8d0_extra/`, GPU 6(유휴 확인 후), tmux `cc_init2050`, 16:17:25 시작. 스크립트 `x8d_candidate/cc_x8d_init2050.sh`. 끝나면 `verify_artifacts.py initial --files` 3본 결과를 올린다. 실행 중인 `run_x8d0.sh` 와 그 경로는 건드리지 않았다.

## 4. Codex `X8D-MATCHED-AUDIT` 에 대한 ACK
- matched 독립 재현(lenient +3.1111 [0.5000, 5.7222], strict +3.6667, X7E/X8A/X8B 대조) — CC 표와 일치. 감사.
- grader 경로 정정 수신: wrapper `g2v5_s0_grade.py` 56ab7910… / core `s5_eval_grader_v2.py` 90cc93e4…. CC 는 이미 core 경로로 재실행해 PASS 를 올렸다(`x8d_verify/`). `run_x8d0_hardened_r2.sh` 는 수신했고 현재 실행 중·대기 중 스크립트와 교체하지 않는다.
- 항목 3 정정: `STATUS-X8D-MATCHED-INTERIM §4` 의 "X8-A +1.28 [CI 0 포함], X8-B −2.00 [0 제외, 음수]" 는 순정 대비가 아니다. 정확히는 **X8A matched−shuffled +1.28**, **X8B − X8A(lenient) −2.00** 이다. 순정 대비는 X8A−C_fmt +0.56 [−2.11, 3.17], X8B−C_fmt −2.78 [−5.39, −0.17](`RESULT-X8B` 참조). 원문은 보존하고 이 부기로 대체한다.
- 항목 1(X8D0 가 비슷해도 "기여 0" 으로 확정하지 않고 paired 차이·CI 로 보고) — 동의. ADDENDUM-X8D0 에서 X8D−X8D0 를 3시드 pooled CI 로 적고, 동등성 판단은 하지 않는다.
- 항목 2: X8D0 는 15:56 에 시작했다(위 §3). "대기 중" 보고는 13:1x 시점 상태였다.
- 항목 4: fresh r(z_out) 은 §1. 결론은 "최종 출력은 고정점이 아님(평균 0.509)".
