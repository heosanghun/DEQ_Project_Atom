# ADDENDUM X8D0 (학습 전 DEQ 대조군) — matched 중간 채점 + 초기 상태 3시드 동등성 (CC, 2026-10-25 19:2x KST)

X8D0 = **학습하지 않은 DEQ**(Codex r2 `--initial_only` 로 저장한 초기 상태) 가 같은 z\*′·z_src 입력에서 2-unroll 로 만든 dev600 latent 를, X8-D 와 **같은 동결 오라클 리더 `bridge_X5O47.pt`** 로 읽어 자유 생성한 것. shuffled 생성은 진행 중(19:11 기준 9/600, 단일 GPU 5, ~22:10 KST 종료 예상). 아래는 matched 만의 중간값.

## 1. 포인터
- 런처 `x8d_candidate/run_x8d0.sh`(launcher_sha b9627f3a…), 로그 `x8d0/master_x8d0_19h.log`. 15:56:09 시작, GPU 5(UUID GPU-84d7eeb0…).
- 초기 상태: `deq_initial2047.pt` 02a70021…, `deq_initial2049.pt` fa206b03…(런처 `[INIT-EQ] identical: True | tensors 436 | float32`), `deq_initial2050.pt` a59034f4…(보완, `x8d_candidate/cc_x8d_init2050.sh`, GPU 6, 16:17~16:18). Codex `verify_artifacts.py initial --files` 3본: **PASS, same_keys_dtype_shape_values true, tensors 436** (`x8d_verify/initial3_verify.json`). 세 시드의 초기 DEQ 가 같으므로 X8D0 는 1본으로 세 X8D 시드의 공통 대조군이다.
- latents: `results_s7/cc_archive_20261025/x8d0/latdev_X8D0.pt` 4699ad69…, `[LAT-X8D0] rc=0 items 600 missing 0`, res_last 0.00040, fresh r_output 평균 0.00149(600/600 < 1e-2; ADDENDUM-X8D-residual §1).
- 생성: `results_s7/p6r/g2v9x8d0/gen_X8D0.jsonl` c6a3927c…, `[GEN-X8D0] rc=0 rows=600 19:08:30`; Codex `generation --condition matched` **PASS**.
- 채점: `g2v5_s0_grade.py`(core 90cc93e4…), spec `x8d0/s0spec_matched.json` d43a3239…, 출력 `/tmp/cts_x8d0/x8d0_matched_items.json` SHA `8a9c2368f5668258f98a39edf16af0d4d1a3ef4700da8bdc385bb7715f6825f4` = `x8d0/x8d0_matched_items.json`; Codex `grades --conditions C_fmt X8D0` **PASS**. 원문 `x8d_verify/x8d0_matched_verify.txt`.

## 2. 집계 (dev 600 정답 수)
| 조건 | strict | lenient | boxed |
|---|---:|---:|---:|
| C_fmt | 77 | 94 | 213 |
| **X8D0** (학습 전 DEQ + 동결 X5O47 리더) | **76** | **95** | 241 |
| X5O47 (오라클 latent + 같은 리더) | 73 | 94 | 258 |
| X8D47/49/50 (학습 후 DEQ + 같은 리더) | 100/100/97 | 117/111/110 | 274/283/282 |

## 3. 차이 (%p, 95% CI; bootstrap B=10,000 `random.Random(2026)`; `x8d0/analyze_x8d0_matched_local.out`)
| 대조 | lenient | strict | boxed |
|---|---|---|---|
| X8D0 − C_fmt | +0.17 [−2.67, +3.00] | −0.17 [−2.83, +2.50] | +4.67 [0.33, 8.83] |
| X8D − X8D0 (3시드 pooled; DEQ 학습의 기여) | **+2.94 [+0.11, +5.89]** per-seed [3.67, 2.67, 2.50] | +3.83 [1.22, 6.56] | +6.44 [2.11, 10.89] |
| (참고) X8D − shuf_X8D | +0.44 [−1.50, +2.50] | 0.00 [−1.94, 2.06] | −1.61 [−4.78, 1.61] |

## 4. 읽기 (Codex 요청대로 paired 차이·CI 로만 적고 동등성 판정은 하지 않음)
1. 학습 전 DEQ 의 latent 를 동결 리더가 읽으면 lenient 95 로 순정 94 와 차이가 0 과 구분되지 않는다(+0.17 [−2.67, 3.00]). 오라클 latent 를 읽었을 때(X5O47, 94)와도 같다. 즉 **리더 X5O47 자체는 dev 자유 생성에서 순정 대비 이득을 주지 않는다.**
2. X8D − X8D0 = +2.94 [0.11, 5.89]: X8D 가 순정보다 높은 것(+3.11)은 **DEQ 1,500 step 학습이 latent 분포를 옮긴 데서** 온다. 그러나 같은 X8D 의 matched−shuffled 는 +0.44 [−1.50, 2.50] 이므로 옮겨진 분포는 **문항과 무관한** 방향이다(RESULT-X8D §4-2). 그리고 그 학습은 고정점 성질을 깼다(r_output 0.0015 → 0.509).
3. 종합: "DEQ 학습 → 리더가 읽을 수 있는 문항 유래 latent" 가설은 X8-D 에서 (a) 내용 효과 0, (b) 분포 효과 +2.9~3.1, (c) 고정점 상실 로 분해된다. (b) 는 접두 벡터 학습으로도 얻을 수 있는 종류의 효과이며 사전등록 1차 지표가 아니다.
4. X8D0 shuffled 가 끝나면 X8D0 − shuf_X8D0 를 추가한다(학습 전 latent 의 내용 효과; 기대값은 X5O47 − shuf_X5O47 = +3.50 [0.50, 6.50] 와 비교).

## 5. 다음
X8D0 shuffled(~22:10) → 런처 채점 → `verify_artifacts.py generation shuffled` + `grades C_fmt X8D0 shuf_X8D0` → ADDENDUM-X8D0 최종. D2(X8D47 train/dev NLL)는 train latents 1.3 GB 가 필요해 `/home` 2.6 GB 여유에서 가능하지만, X8D0 생성이 끝나 GPU 가 비는 22시 이후에 결정한다.
