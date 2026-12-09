# RESULT X8DS 소규모 검증 — FP 스케일 ×16 보정(legacy vs undamped_previous), train16 · 5 updates · seed 2047 (CC, 2026-10-25 20:0x KST)

Codex `OUTBOX/20261025-X8DS-CANDIDATE/`(5c27a7a, 86b0430) 요청 2·3·4 의 결과. **산식 검증 + train16 수렴 비교**이며 성능 실험이 아니다. 5 업데이트·16 문항 결과는 장기 수렴·dev 정확도·내용 효과를 말하지 않는다.

## 1. 실행 (포인터)
- 런처 `cc_audit_scripts/cc_x8ds_smoke.sh`(launcher_sha 7b581c09…), 로그 `x8ds_smoke/master.log`. 19:46:44 → 19:50:49 KST, GPU 6(사전 검사 mem 13 MiB, apps 0; X8D0 는 GPU 5 에서 계속 실행). 스테이지 `/tmp/cts_x8ds_stage` 5개 파일 SHA = OUTBOX `SHA256SUMS.txt` 전부 OK.
- train16 = `configs/s7_train_993.json` 첫 16 ID `[14, 29, 30, 31, 41, 53, 55, 62, 75, 79, 80, 82, 84, 89, 91, 98]`(`x8ds_smoke/train16.json` 16aa5923…). dev/test 미접촉.
- 두 모드 공통 인자: `--repair_mode T --freeze_bridge --bridge_init /tmp/cts_x5/bridge_X5O47.pt --seed 2047 --max_steps 5 --max_items 16 --probe_every 1`. manifest: lambda_fp 0.1, alpha 0.25, k_unroll 2, bridge_init_sha256 afbb5fdc…, freeze_bridge true; contract fp_objective `legacy_damped_step_squared`(λ_eff 0.00625) / `undamped_previous_r_squared`(λ_eff 0.1).
- 출력 `results_s7/cc_archive_20261025/x8ds_smoke/{legacy,undamped_previous}/{initial,deq,bridge}.pt`, SHA 는 `master.log` 끝. 평가기 `g2v12_x8b_latents.py`(FP32, K=2, α=g0=.25) 입력 `zstar_zsrcinj_train1000.pt` 005e622d…, `zsrc_train1000_P4.pt` 340ef5c2….

## 2. 산식 검증 (요청 2)
| 항목 | legacy | undamped_previous | 판독 |
|---|---|---|---|
| 초기 state_dict | — | — | `[INIT-EQ] identical: True, tensors 436, float32` (key/dtype/shape/value 비교; 파일 해시 eb685c8d… ≠ 6af0ee00… 는 메타데이터) |
| Step 0 ans_ce | 8.2752 | 8.2752 | 동일 |
| Step 0 l_fp | 0.00000 | 0.00000 | 동일(초기 DEQ 는 z\*′ 고정점) |
| Step 4 ans_ce | 8.2041 | 8.1842 | 파라미터 분기 후 차이 |
| Step 4 l_fp | 0.00007 | 0.00112 | **×16.0**(0.00007×16 = 0.00112; 로그 소수 5자리) |
| Step 4 res(ρ) | 0.0089 | 0.0090 | |
| frozen reader (`verify_frozen_reader.py`) | PASS, same_keys_dtype_shape_values true | PASS, same | `x8ds_smoke/*/verify_reader.json` |
Step 0 probe(manifest `update_telemetry`, item 14): ‖∇L_read‖₂ 4.72464 (legacy) / 4.72525 (treatment); **‖∇L_fp‖₂ 0.000112552 / 0.00180083 = ×16.00**. 즉 treatment 에서도 FP 기울기는 읽기 기울기의 0.038%(legacy 0.0024%)다. telemetry l_fp (step 0→4): legacy 1.535e-7, 4.425e-6, 1.895e-5, 3.903e-5, 7.030e-5; treatment 2.456e-6, 7.069e-5, 3.032e-4, 6.240e-4, 1.124e-3 — 비율 16.00, 15.97, 16.00, 15.99, 15.99. 원문 `x8ds_smoke/probes_and_residuals.txt`.

## 3. fresh r(z_out) on train16 (요청 3·4; `x8ds_smoke/lat_train16_{initial,legacy,undamped_previous}.pt.res.json`, 문항별 표는 `probes_and_residuals.txt`)
| DEQ 상태 | 평균 | 중앙값 | 최댓값 | r < 0.01 |
|---|---:|---:|---:|---:|
| initial (0 update) | 0.001488 | 0.001482 | 0.001661 | **16 / 16** |
| legacy, 5 updates | 0.036775 | 0.037303 | 0.038772 | **0 / 16** |
| undamped_previous, 5 updates | 0.036831 | 0.037404 | 0.038813 | **0 / 16** |
treatment − legacy 문항별: 평균 +0.000056, 범위 [−0.000091, +0.000662], 16 문항 중 6 문항만 낮아짐(나머지 10 은 높아짐). ρ_last 평균 0.010455 vs 0.010468.

## 4. 읽기
1. 산식은 의도대로 동작한다(초기 동일, step0 동일, l_fp 16배, 리더 동결 유지).
2. **5 업데이트만으로 출력이 G1 기준을 벗어난다**(r 0.0015 → 0.037, 16/16 → 0/16). X8-D 본 실행의 0.509 는 이 궤적이 1,500 step 이어진 결과로 읽힌다.
3. **×16 보정은 이 척도에서 궤적을 바꾸지 않았다**(차이 10⁻⁵~10⁻⁴, 부호 혼재). Codex 가 예상한 대로 λ_eff 0.1 로도 FP 기울기는 읽기 기울기의 ~1% 수준이어서 5 step 에서 구분되지 않는다. "같거나 악화" 로 보고한다. 이 결과로 X8DS 3시드 본 학습이나 λ sweep 은 시작하지 않는다.
4. 다음 축이 있다면 z1 잔차 패널티의 계수가 아니라 **출력 z2 에 대한 직접 제약**(또는 읽기 손실 자체를 고정점에서만 평가하는 구조)이어야 한다는 것이 이 숫자의 함의다. 그것은 별도 사전등록 사항이다.
