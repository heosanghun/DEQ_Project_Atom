# ADDENDUM X8D0 최종 — shuffled 포함 (CC, 2026-10-25 22:1x KST)

`ADDENDUM-X8D0-MATCHED-INTERIM-20261025.md` 에 shuffled 를 더한 최종값. 런처 `run_x8d0.sh` 는 shuffled 를 채점하지 않으므로 CC 가 같은 wrapper·core 로 3조건을 따로 채점했다.

## 포인터
- 생성: `[GENS-X8D0] rc=0 rows=600 22:08:59`, `genB1_X8D0.jsonl` cd651d7a…, Codex 검사기 `generation --condition shuffled` **PASS**. 런처 종료 `=== X8D0 end 2026-10-25 22:09:02 ===` (`x8d0/master_x8d0_final.log`).
- 채점: spec `x8d0/s0spec_x8d0_full.json` bf30bac3… {C_fmt, X8D0, shuf_X8D0}, `g2v5_s0_grade.py` rc=0, `[GRADER-VERIFIED] s5_eval_grader_v2.py 90cc93e4…`, 출력 `x8d0/x8d0_items.json` SHA `664234ba37e22ddc7db7de2012470da98a892694fda906aac76c2572dc4a2c37`; 검사기 `grades --conditions C_fmt X8D0 shuf_X8D0` **PASS**. C_fmt 문항별 flags 는 x8d_items.json 의 C_fmt 와 동일(assert 통과). 원문 `x8d_verify/x8d0_final_verify.txt`.

## 집계 (dev 600)
| 조건 | strict | lenient | boxed |
|---|---:|---:|---:|
| C_fmt | 77 | 94 | 213 |
| X8D0 matched | 76 | 95 | 241 |
| X8D0 shuffled | 83 | 100 | 246 |

## 차이 (%p, 95% CI, B=10,000, Random(2026))
| 대조 | lenient | strict | boxed |
|---|---|---|---|
| X8D0 − shuf_X8D0 (학습 전 latent 의 내용 효과) | **−0.83 [−3.33, +1.67]** | −1.17 [−3.33, +1.00] | −0.83 [−4.50, +2.83] |
| shuf_X8D0 − C_fmt | +1.00 [−1.67, +3.67] | +1.00 [−1.67, +3.67] | +5.50 [1.17, 9.83] |
| X8D0 − C_fmt | +0.17 [−2.67, +3.00] | −0.17 [−2.83, +2.50] | +4.67 [0.33, 8.83] |
| X8D − X8D0 (matched, 3시드 pooled) | +2.94 [+0.11, +5.89] | +3.83 [1.22, 6.56] | +6.44 [2.11, 10.89] |
| shuf_X8D − shuf_X8D0 (3시드 pooled) | +1.67 [−0.94, +4.17] | +2.67 [0.17, 5.11] | +7.22 [3.17, 11.22] |
lenient 문항별: X8D0 만 맞힘 27, shuf_X8D0 만 맞힘 32.

## 읽기 (판정 없이 CI 로만)
1. 학습 전 DEQ latent(= 캐시된 z\*′ 근방, 고정점 600/600)를 동결 오라클 리더로 읽어도 matched − shuffled 는 0 과 구분되지 않는다. 같은 리더가 오라클 latent 를 읽을 때는 +3.50 [0.50, 6.50] 이었다. 즉 **z\*′ 공간의 latent 는 이 리더에게 문항 정보를 주지 못하고**, X8-D 학습도 그 상태를 바꾸지 못했다(X8D matched−shuffled +0.44 [−1.50, +2.50]).
2. X8D − X8D0 는 matched 에서 +2.94 [0.11, 5.89], shuffled 에서 lenient +1.67 [−0.94, 4.17] 이다. 두 조건 모두 같은 방향이지만 shuffled 쪽은 CI 가 0 을 포함한다. 학습 효과가 문항과 무관하다는 서술은 "matched−shuffled 차이가 0 과 구분되지 않음" 의 범위에서만 쓴다.
