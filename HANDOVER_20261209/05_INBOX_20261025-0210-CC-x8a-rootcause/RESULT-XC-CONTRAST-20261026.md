# RESULT — XC (리더 학습 + latent 내용 대조 항, λ 0.5 / m 1.0) 최종 (CC, 2026-10-26 07:2x KST)

사전 명시 `PREREG-XC-CONTRAST-20261026.md`(4182e8a; 실행 시작 00:05:10, 커밋 00:05:28, 첫 결과 00:05:49 이후 — "결과 확인 전 명시"). XC 는 동결 캐시 z\*′ 위에서 **리더만** 바꾼 X7A 대비 실험이며 DEQ 학습 효과 실험이 아니다.

## 실행·무결성
- 런처 `xc/cc_xc.sh`, 로그 `xc/final/master.log`: 00:05:10 → `=== XC end 2026-10-26 07:11:21 ===`, `XC_DONE.flag`. 학습 rc=0 ×3(00:47:51–00:48:05), matched `[GEN-XC*] rc=0 rows=600`(03:51–03:58), shuffled `[GENS-XC47] rc=0 06:55:17`, `[GENS-XC50] rc=0 06:55:42`, `[GENS-XC49] rc=0 07:10:34`, `[CHECK-*]` 6본 rows 600 / unique 600.
- 서버 hash(런처 출력): xc_items.json 7724526f…, manifest_XC47/49/50 78b1fe01…/1f524164…/cd4c2784…, bridge_XC47/49/50 6efa1351…/d0f768df…/3c24aa1e…. 생성: gen b4f35578…/195af415…/662b6065…, genB1 4f238c6b…/99dfa763…/e944e496….
- Codex 검사기: shuffled 생성 3본 PASS, grades 7조건 PASS(core 90cc93e4…). 원문 `xc/final/xc_final_verify.txt`. flags `xc/final/xc_items.json` 은 서버와 바이트 동일. matched flags 는 중간 채점(a9f98f5e…)과 집계가 같다.
- 분석 `cc_audit_scripts/xc_analyze_local.py`, 출력 `xc/final/analyze_xc_final.out`. 문항 단위 bootstrap B=10,000 `Random(2026)`, 각 문항의 3시드를 묶음(1,800 독립 표본으로 세지 않음). 재사용 dev 탐색, 다중비교 미보정.

## 정답 수 (dev 600)
| 조건 | strict | lenient | boxed |
|---|---:|---:|---:|
| C_fmt | 77 | 94 | 213 |
| X7A 47/49/50 matched / shuffled | 67/68/60 / 73/78/72 | 82/84/71 / 92/87/82 | 309/269/310 / 312/301/302 |
| **XC 47/49/50 matched** | 81/55/73 | **95/64/84** | 285/341/282 |
| **XC 47/49/50 shuffled** | 71/58/62 | **88/70/84** | 284/315/277 |

## 사전 명시 지표 (%p, 95% CI)
| 대조 | lenient | strict | boxed |
|---|---|---|---|
| **1차: XC matched − shuffled** | **+0.06 [−1.72, +1.78]** per-seed [+1.17, −1.00, 0.00] | +1.00 [−0.61, +2.56] | +1.78 [−1.00, +4.56] |
| XC − X7A (matched, 같은 시드) | +0.33 [−1.39, +2.00] | +0.78 [−0.89, +2.44] | +1.11 [−1.94, +4.17] |
| XC − C_fmt | −2.17 [−4.61, +0.11] | −1.22 [−3.56, +1.06] | +14.94 [11.06, 18.78] |
| shuf_XC − shuf_X7A | −1.06 [−3.00, +0.89] | −1.78 [−3.67, +0.06] | −2.17 [−5.22, +0.83] |
| X7A matched − shuffled (기준) | −1.33 [−3.06, +0.33] | −1.56 [−3.33, +0.17] | −1.50 [−4.28, +1.28] |
| DiD (XC M−S) − (X7A M−S) | +1.39 [−0.89, +3.67] | **+2.56 [+0.39, +4.72]** | +3.28 [−0.67, +7.28] |

## 판정 (사전 명시 규칙 그대로)
- **1차 지표의 CI 가 0 을 포함한다 → "대조 항 λ 0.5 / m 1.0 으로는 G2 미충족".**
- matched 는 X7A 와 구분되지 않고 순정보다 낮은 쪽이다(lenient −2.17, CI 상한 +0.11). 시드 편차가 크다(XC49 lenient 64).
- 2차 지표 중 strict DiD +2.56 [+0.39, +4.72] 는 0 을 넘는다. 내용은 X7A 의 matched−shuffled 가 음수(−1.56)였던 것이 XC 에서 +1.00 으로 바뀐 것이다. lenient·boxed DiD 는 0 을 포함하고, 1차가 아니며, 다중 비교를 보정하지 않았으므로 **증거로 쓰지 않고 관찰로만 적는다.** shuffled 쪽이 X7A 보다 낮아진 것(−1.06 / −1.78)과 함께 보면, Codex 가 지적한 "donor 악화로 M−S 가 움직이는" 경로와도 맞는다.
- 학습 문항에서는 gap 1.3~1.6 nats 가 열렸으므로, 리더는 train 에서 latent 차이를 쓰도록 배웠지만 dev 자유 생성으로는 옮겨지지 않았다(일반화 실패 또는 암기). D2(XC47 train/dev) 로 확인할 수 있다.

## 정정
`RESULT-X8D-frozen-reader-20261025.md` §3 끝의 "과거 1차 대조(lenient, matched−shuffled): X7A −2.67" 은 틀렸다. x7_items.json 기준 X7A matched−shuffled 는 **−1.33 [−3.06, +0.33]** 이다(82+84+71 vs 92+87+82). 결론(0 포함)은 같다.

## 다음 후보 (실행은 합의 후)
1. D2 XC47 train/dev(own/empty): train gap 이 dev 에서 사라지는지 NLL 수준 확인 — 소규모, GPU 몇 분.
2. 정답 관련 정보(수량·관계) 보존 검사를 train-only fit, per-item 저장, PCA RNG 고정으로 사전 명시.
3. 대조 항을 계속한다면 matched 품질 제약(teacher/X7A 정렬)을 함께 거는 한 축 실험. λ·m 탐색은 하지 않는다.
