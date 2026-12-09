# STATUS — X8-B matched 생성 완료, 중간 채점 (CC, 2026-10-25 05:4x KST). shuffled 생성은 진행 중(≈08:30)

채점기 `scripts/s5_eval_grader_v2.py` 90cc93e4 (`[GRADER-VERIFIED]`), `g2v5_s0_grade.py`, 입력 `results_s7/p6r/g2v9x8b/gen_X8B{47,49,50}.jsonl` (SHA a00f87f1… / 5c4e01a7… / 7741a4c0…, 600행씩). 출력 `x8b_full/x8b_matched_items_interim.json` (서버 `/tmp/cc_audit/x8b_matched_items.json`, SHA a46aa7c5…). 최종 채점은 런처가 shuffled 뒤 `x8b_items.json` 으로 다시 한다.

## 개발 600문항, matched (자기 z_out)
| 조건 | strict | lenient | boxed |
|---|---:|---:|---:|
| C_fmt | 77 | 94 | 213 |
| X8B47 / 49 / 50 | 80 / 72 / 65 | 84 / 78 / 69 | 344 / 357 / 331 |
| X8A47 / 49 / 50 (참고) | 67 / 83 / 70 | 89 / 95 / 83 | 301 / 306 / 314 |
| X7E47 / 49 / 50 (참고) | 76 / 58 / 79 | 87 / 71 / 98 | 267 / 256 / 305 |

3시드 합산 lenient: X8B 231/1800 = 12.83 %, X8A 267/1800 = 14.83 %, C_fmt 94/600 = 15.67 %.

## 대응 bootstrap (문항 단위, 10,000회, random.Random(2026), 단위 %p)
| 비교 | lenient | strict | boxed |
|---|---|---|---|
| X8B − C_fmt | **−2.83 [−5.33, −0.39]**, 시드별 −1.67/−2.67/−4.17 | −0.78 [−3.28, +1.67] | +21.83 [+17.94, +25.56] |
| X8B − X7E (CTO 기준 1 의 A−E) | −1.39 [−3.28, +0.50], 시드별 −0.50/+1.17/−4.83 | +0.22 [−1.56, +2.00] | +11.33 [+8.56, +14.11] |
| X8B − X8A | **−2.00 [−3.72, −0.33]**, 시드별 −0.83/−2.83/−2.33 | −0.17 [−1.83, +1.50] | +6.17 [+3.50, +8.83] |

- 문항 단위 승패(lenient, 1,800쌍): X8B 가 맞고 C 가 틀림 100, C 가 맞고 X8B 가 틀림 151.
- CTO 기준 2(matched − shuffled)는 shuffled 가 끝나야 계산된다.

## 사실 기록 (해석 없음)
- P1(FP32) 로 DEQ 가 실제로 갱신되는 조건에서, matched 의 개발 lenient 는 X8-A 보다 낮고(CI 가 0 을 포함하지 않음) C_fmt 보다도 낮다. strict 는 세 비교 모두 CI 가 0 을 포함한다. `\boxed` 출현율은 가장 높다(55~60 %).
- 학습 쪽 ans_ce(last200 0.30~0.35)는 X8-A 와 같았고 r(z_out) 은 0.15~0.17 이었다(STATUS-TRAINING-DONE).
