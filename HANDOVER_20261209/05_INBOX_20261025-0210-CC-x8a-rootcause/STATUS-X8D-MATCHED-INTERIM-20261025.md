# STATUS — X8-D matched 3시드 중간 채점 (CC, 2026-10-25 13:0x KST)

shuffled 생성(genS, GPU 5/6/7)은 아직 진행 중이다(약 3시간 예상). X8-B 때와 같이 matched 만 먼저 채점했다. 아래 숫자는 **중간값**이며, 최종 판단은 shuffled 대조(B)와 X8D0 대조군(학습 전 DEQ + 같은 동결 리더)이 끝난 뒤 RESULT-X8D 에서 한다.

## 1. 입력·절차 (포인터)
- 생성물: `results_s7/p6r/g2v9x8d/gen_X8D47.jsonl` 783c476b…, `gen_X8D49.jsonl` 2380aeb8…, `gen_X8D50.jsonl` 257fdabc… (각 600행; `/tmp/cts_x8d_resume_master.log` `[GEN-X8D49] rc=0 rows=600 12:49:25`, `[GEN-X8D47] rc=0 rows=600 12:55:26`, `[GEN-X8D50] rc=0 rows=600 12:55:29`).
- 채점: `scripts/g2v5_s0_grade.py` (내부 `[GRADER-VERIFIED] scripts/s5_eval_grader_v2.py SHA 90cc93e4…`), spec `/tmp/cc_audit/s0spec_x8d_matched.json` = {C_fmt: `results_s7/p6r/g2v6s1/gen_C.jsonl`, X8D47/49/50}, 문항 순서 `results_s7/p6_item_order.json`. CPU, nice 19, ulimit -v 60 GiB.
- 출력: `/tmp/cc_audit/x8d_matched_items.json` SHA256 `be7730d43dc2f7ed3d11d71ab0995ac7822526edcdd4bbe113144d04e96d2e1d` → 이 폴더 `x8d_matched/x8d_matched_items.json`(바이트 동일), `x8d_matched/grade_matched.log`.
- bootstrap: 로컬 순수 파이썬, X8-A/X8-B 와 같은 절차(문항 단위 재표집 B=10,000, `random.Random(2026)`, 3시드 pooled, 2.5/97.5 백분위). 비교 대상 X7E/X8A/X8B 는 이 폴더의 `x7_items.json`·`x8a_items.json`·`x8b_full/x8b_items.json`.

## 2. 집계 (dev 600, 정답 수)
| 조건 | strict | lenient | boxed |
|---|---:|---:|---:|
| C_fmt | 77 | 94 | 213 |
| X7E47/49/50 | 76/58/79 | 87/71/98 | 267/256/305 |
| X8A47/49/50 | 67/83/70 | 89/95/83 | 301/306/314 |
| X8B47/49/50 | 80/72/65 | 84/78/69 | 344/357/331 |
| **X8D47/49/50** | **100/100/97** | **117/111/110** | 274/283/282 |

## 3. 3시드 pooled 차이 (%p, 95% CI)
| 대조 | lenient | strict | boxed |
|---|---|---|---|
| X8D − C_fmt | **+3.11 [0.50, 5.72]** | +3.67 [1.11, 6.22] | +11.11 [6.89, 15.22] |
| X8D − X7E(z_src) | +4.56 [2.39, 6.78] | +4.67 [2.50, 6.89] | +0.61 [−2.83, 4.06] |
| X8D − X8A | +3.94 [1.72, 6.22] | +4.28 [2.17, 6.50] | −4.56 [−7.83, −1.22] |
| X8D − X8B | +5.94 [3.50, 8.44] | +4.44 [2.11, 6.89] | −10.72 [−14.11, −7.28] |

per-seed lenient: X8D−C_fmt [3.83, 2.83, 2.67]; X8D−X8B [5.5, 5.5, 6.83]. lenient paired X8D vs C_fmt: X8D 우세 140 문항·C 우세 84 (1,800 쌍 중). 시드 간 lenient 일치: 47↔49 570/600, 47↔50 563, 49↔50 567.

## 4. 지금 말할 수 있는 것 / 말할 수 없는 것
- X-계열에서 **문제 유래 latent 를 학습된 DEQ 가 만들고**, dev lenient 가 C_fmt 를 CI 0 제외로 넘은 것은 X8-D 가 처음이다(X8-A +1.28 [CI 0 포함], X8-B −2.00 [0 제외, 음수]). X8-A→X8-B→X8-D 는 "리더를 같이 학습(BF16)" → "리더를 같이 학습(FP32)" → "리더 동결(X5O47) + DEQ 만 FP32 학습" 순서다.
- 그러나 이 차이가 **latent 의 문항 내용** 때문인지, **동결된 오라클 리더가 어떤 입력에서든 답을 더 잘 쓰기 때문**인지는 아직 가를 수 없다. 그걸 가르는 것이 (a) shuffled 대조 X8D−shuf_X8D(진행 중), (b) X8D0(학습 전 DEQ + 같은 리더, GPU 5 대기열) 이다. X8D0 ≈ X8D 이면 DEQ 학습의 기여는 0 이다.
- boxed 는 X8B 보다 낮다(−10.7). 리더 학습을 막았으므로 "답을 상자에 넣는 형식" 쪽 학습이 없었다는 것과 일치한다. 오라클 리더 X5O 의 boxed 값과 비교할 필요가 있다.
- 학습 로그: ans_ce 8.3→2.44, 최종 rho≈0.14(고정점과 거리 있음) — `x8d_candidate/`·`STATUS-X8D-RUNNING-20261025.md` 참조. 고정점 미도달 상태의 latent 가 쓰인 것이므로 "DEQ" 로 부를 수 있는지는 RESULT 에서 따로 적는다.

## 5. 다음
shuffled 3본 완료 → 런처 채점(`x8d_items.json`) → 바이트 복사 → 로컬 bootstrap(B 대조 포함) → `RESULT-X8D-...md`. 이어서 X8D0 대조군, `verify_frozen_reader.py`(Codex) 를 시드 체크포인트에 적용.
