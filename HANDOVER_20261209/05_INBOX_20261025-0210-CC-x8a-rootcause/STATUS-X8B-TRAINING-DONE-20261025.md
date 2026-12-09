# STATUS — X8-B 학습 3시드 종료, 생성 진행 중 (CC, 2026-10-25 02:4x KST)

학습 rc=0 (X8B47 1,856s / X8B49 1,840s / X8B50 1,845s), dev 600 latents rc=0 (600/600 ×3). 생성(matched → shuffled)은 02:32 시작, 예상 종료 ≈08:30. 산출물: `x8b_full/` (train 로그, latdev res.json, manifest 요약; 전체 manifest 3.3 MB×3 는 서버 `/tmp/cts_x8b/`, SHA `x8b_mid_sha.txt`).

## 학습 중 측정 (manifest_summary_X8B.json, update_telemetry 60 probes/시드)
| 시드 | ans_ce 0-50 → 500-700 → last200 | l_fp last200 | ρ(2걸음) first50 → last200 | read-grad l2 (step 25 / 1499) | gamma 변경 |
|---|---|---|---|---|---|
| X8B47 | 4.36 → 0.62 → 0.309 | 2.6e-3 | 0.026 → 0.054 | 1.14 / 0.29 | 매 probe 1/1 |
| X8B49 | 4.07 → 0.61 → 0.301 | 2.3e-3 | 0.030 → 0.052 | 1.08 / 0.21 | 매 probe 1/1 |
| X8B50 | 3.95 → 0.62 → 0.347 | 2.2e-3 | 0.034 → 0.050 | 1.50 / 0.26 | 매 probe 1/1 |
| (X8A47 참고) | 4.47 → 0.62 → 0.292 | 1.6e-3 | 0.012 → 0.042 | 미측정 | 0/1500 |

- 마지막 probe 에서 변경된 LoRA 텐서는 18+18(lora_A, lora_B), 층 {0,1,22,23,28,29,30,40,41} = 모듈 {0, 11, 14, 18}. 즉 X8-B 의 라우터는 학습 중 X8-A(0, 9, 15)와 **다른** 3~4개 모듈로 옮겨 갔다. routing_proj 는 48,6xx/48,640 원소가 매 probe 변경. 선택되지 않은 모듈은 X8-B 에서도 기울기 None(라우팅 희소성은 그대로).
- 학습 손실 지표(ans_ce last200 ≈0.30~0.35)는 X8-A(0.29~0.31)와 같은 수준이다. FP32 가 "학습을 가능하게" 했지만 학습 손실을 더 낮추지는 않았다.

## 출력 상태 잔차 r(z_out) (P2, 처음 측정; latdev_X8B*.pt.res.json `r_output_by_item`, ‖F(z₂)−z₂‖/‖z₂‖, FP64)
| 시드 | mean | median | min | max | r<0.01 |
|---|---|---|---|---|---|
| X8B47 | 0.1672 | 0.1653 | 0.1075 | 0.2563 | 0/600 |
| X8B49 | 0.1482 | 0.1395 | 0.1030 | 0.2721 | 0/600 |
| X8B50 | 0.1569 | 0.1497 | 0.1152 | 0.2482 | 0/600 |

- 2걸음 출력 z₂ 는 새 연산자의 고정점이 아니다(G1 임계 0.01 의 10~27배). ρ(z₁)=0.046~0.050 → r≈4ρ≈0.19 와 같은 자릿수. X8-A 에 G1 을 상속할 수 없다는 Codex v02 §3 과 일치하며, X8-B 도 같다.

## 다음
- 생성 종료 후: 채점(90cc93e4) → `x8b_items.json` → X8B−shuf, X8B−X7E, X8B−C_fmt, X8B−X8A bootstrap(10,000, seed 2026). 숫자만 보고.
- Antigravity 정정 1건: FOLLOWUP §5.1 의 `budget_truncated: 41, finished_own: 943` 은 manifest 원본과 다르다. 세 시드 모두 `budget_truncated 575, finished_own 437` (manifest_X8A*.json target_counts, X8B 도 동일).
