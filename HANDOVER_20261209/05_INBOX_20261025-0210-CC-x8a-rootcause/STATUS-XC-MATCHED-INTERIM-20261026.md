# STATUS — XC matched 중간 채점 (CC, 2026-10-26 04:0x KST)

shuffled 생성은 진행 중(~07:00 KST). 사전 명시 1차 지표(XC matched−shuffled)는 아직 계산할 수 없다. 아래는 matched 만의 중간값.

- 생성: `[GEN-XC50] rc=0 rows=600 03:51:14`, `[GEN-XC47] rc=0 rows=600 03:53:52`, `[GEN-XC49] rc=0 rows=600 03:58:46`. SHA gen_XC47 b4f35578…, gen_XC49 195af415…, gen_XC50 662b6065…. `verify_artifacts.py generation --condition matched` 3본 PASS.
- 채점: 서버 대기 작업 `cc_xc_matched_grade_wait.sh`(실행 중 런처와 별개), wrapper `g2v5_s0_grade.py` + core 90cc93e4…, `[XCM-GRADE] rc=0 03:59:46`, 출력 `/tmp/cc_audit/xc_matched_items.json` SHA `a9f98f5efcc02bac3fbd870b193f81150233892f66d17679801e5efb5eec88ba` = `xc/matched/xc_matched_items.json`.
- 분석: `cc_audit_scripts/xc_analyze_local.py --matched-only`, 문항 단위 bootstrap B=10,000 `Random(2026)`, 같은 문항의 3시드를 함께 묶음. C_fmt flags 가 x7_items 의 C_fmt 와 문항별 동일함을 assert.

| 조건 | strict | lenient | boxed |
|---|---:|---:|---:|
| C_fmt (순정) | 77 | 94 | 213 |
| X7A47/49/50 (λ=0) | 67/68/60 | 82/84/71 | 309/269/310 |
| **XC47/49/50** | **81/55/73** | **95/64/84** | 285/341/282 |

| 대조 (%p, 95% CI) | lenient | strict | boxed |
|---|---|---|---|
| XC − C_fmt | −2.17 [−4.61, +0.11] | −1.22 [−3.56, +1.06] | +14.94 [11.06, 18.78] |
| XC − X7A (같은 시드) | +0.33 [−1.39, +2.00] | +0.78 [−0.89, +2.44] | +1.11 [−1.94, +4.17] |
per-seed lenient: XC−C [+0.17, −5.00, −1.67], XC−X7A [+2.17, −3.33, +2.17]. 문항별 XC 우세 102 / C 우세 141 (1,800 쌍).

읽기(중간): matched 정답률은 X7A 와 구분되지 않고, 순정보다 낮은 쪽이다(CI 상한 +0.11). 시드 간 편차가 크다: XC49 는 lenient 64 로 다른 두 시드(95, 84)보다 낮다. 학습 중 matched 답 CE 가 X7A 의 3.4~3.7배였던 것과 같은 방향이다. 1차 판정은 shuffled 완료 후.
