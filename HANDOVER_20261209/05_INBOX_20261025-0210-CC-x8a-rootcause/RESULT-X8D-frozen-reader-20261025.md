# RESULT X8-D — 동결 오라클 리더(bridge_X5O47) + DEQ 단독 FP32 학습, dev600 자유 생성 (CC, 2026-10-25 16:1x KST)

X8D0(학습 전 DEQ 대조군)은 15:56 KST 에 GPU 5 에서 시작했고 아직 진행 중이다. 이 문서는 X8D 3시드 7조건의 **최종 채점값**이며, X8D0 과 D2 는 뒤따르는 ADDENDUM 으로 낸다. 모든 숫자는 locked grader 출력(문항별 flags)에서 재계산한 것이다.

## 1. 설계 (요약; 상세는 `STATUS-X8D-RUNNING-20261025.md`, `x8d_candidate/`)
- 리더: `/tmp/cts_x5/bridge_X5O47.pt`(X5 오라클 리더, SHA 는 manifest `bridge_init_sha256`) 를 strict 로드 후 전부 `requires_grad=False`, `eval()`. 학습 파라미터 = DEQ(LoRA A/B·routing_proj·gamma)만, FP32 마스터(X8-B 와 같은 `x8b_runtime` 승격). repair_mode T(답 구간만 CE), K_unroll 2, 1,500 step, bs 4, lr 3e-5, 시드 2047/2049/2050, GPU 5/6/7.
- 학습 종료: ans_ce 2.4519 / 2.4488 / 2.4401, res(ρ) 0.1397 (세 시드 동일 소수점 4자리). gates [0.001, −0.008, −0.033, 0.024] 세 시드 동일(리더 동결이므로 당연).
- dev latents: `g2v12_x8b_latents.py`(FP32 평가기) → `latdev_X8D{47,49,50}.pt`(786,789,159 B 각; SHA bec33478…/2a041c60…/674b4fb4…), res_last mean 0.13553/0.13551/0.13553.
- 생성: `g2v9_gen.py --cond matched|shuffled`, 리더 = 각 시드의 `bridge_X8D*.pt`(= 동결된 X5O47 복사본; SHA e88c30a2…/159f0d7d…/a7ea806f… — 세 파일이 다른 것은 manifest 필드 때문이며 텐서 동등성은 `verify_frozen_reader.py` 로 별도 확인 예정).
- 채점: 런처가 `g2v5_s0_grade.py` 로 7조건 채점(`[GRADER-VERIFIED] s5_eval_grader_v2.py 90cc93e4…`), 출력 `/tmp/cts_x8d/x8d_items.json` SHA `8758d463280bb5e22add83ed438e0a9b156968ba7c01d0c7a010d32fde0420af` → 이 폴더 `x8d_full/x8d_items.json`(바이트 동일).
- Codex 검사기 `verify_artifacts.py`(4064a196…): 생성 JSONL 6본 모두 PASS(matched 3 + shuffled 3), grades 7조건 PASS. 원문 `x8d_verify/verify_matched_codex.txt`, `x8d_verify/verify_final_codex.txt`. 생성 JSONL SHA: gen 783c476b…/2380aeb8…/257fdabc…, genB1 17a34604…/234425a3…/017918de….
- 실행 로그: `x8d_full/cts_x8d_master.log`(원 실행, ENOSPC 로 LAT-50·GEN-47 실패), `x8d_full/cts_x8d_resume_master.log`(재개, 09:48:47→15:54:00). ENOSPC 경위는 `INCIDENT-ENOSPC-20261025.md`.

## 2. 집계 (dev 600, 정답 수)
| 조건 | strict | lenient | boxed |
|---|---:|---:|---:|
| C_fmt (순정) | 77 | 94 | 213 |
| X5O47 (오라클 리더+오라클 latent) / shuf_X5O47 | 73 / 61 | 94 / 73 | 258 / 286 |
| X8D47 / shuf_X8D47 | 100 / 104 | 117 / 116 | 274 / 290 |
| X8D49 / shuf_X8D49 | 100 / 93 | 111 / 104 | 283 / 281 |
| X8D50 / shuf_X8D50 | 97 / 100 | 110 / 110 | 282 / 297 |
| (참고) X8A47/49/50 | 67/83/70 | 89/95/83 | 301/306/314 |
| (참고) X8B47/49/50 | 80/72/65 | 84/78/69 | 344/357/331 |

## 3. 3시드 pooled 차이 (%p, 95% CI; 문항 단위 bootstrap B=10,000, `random.Random(2026)`; `cc_audit_scripts/x8d_analyze_local.py`, 출력 `x8d_full/analyze_x8d_local.out`)
| 대조 | lenient (1차) | strict | boxed |
|---|---|---|---|
| **X8D − shuf_X8D** (문항 내용 효과) | **+0.44 [−1.50, +2.50]** per-seed [0.17, 1.17, 0.00] | 0.00 [−1.94, 2.06] | −1.61 [−4.78, 1.61] |
| X8D − C_fmt | +3.11 [0.50, 5.72] | +3.67 [1.11, 6.22] | +11.11 [6.89, 15.22] |
| shuf_X8D − C_fmt | +2.67 [0.11, 5.17] | +3.67 [1.11, 6.28] | +12.72 [8.72, 16.67] |
| X8D − X5O47 | +3.11 [0.28, 6.06] | +4.33 [1.44, 7.22] | +3.61 [−0.61, 7.94] |
| shuf_X8D − shuf_X5O47 | +6.17 [3.22, 9.17] | +6.33 [3.39, 9.33] | +0.56 [−3.89, 4.94] |
| X5O47 − shuf_X5O47 (오라클의 내용 효과, 1시드) | +3.50 [0.50, 6.50] | +2.00 [−0.83, 4.83] | −4.67 [−9.33, 0.00] |
| X5O47 − C_fmt | 0.00 [−3.00, 3.00] | −0.67 [−3.67, 2.33] | +7.50 [2.83, 12.17] |
| X8D − X7E / − X8A / − X8B | +4.56 [2.39, 6.78] / +3.94 [1.72, 6.22] / +5.94 [3.50, 8.44] | | |

비교용 과거 1차 대조(lenient, matched−shuffled): X7A −2.67 (CI 0 포함), X7E −1.17, X8A +1.28 [CI 0 포함], X8B +0.56 [CI 0 포함], **X8D +0.44 [CI 0 포함]**.

## 4. 읽기
1. **사전등록 1차 대조(matched − shuffled)는 X8-D 에서도 0 과 구분되지 않는다.** 즉 학습된 DEQ 가 만든 latent 를 문항에 맞게 주든 다른 문항 것을 주든 정답 수가 같다. 문항 내용이 latent 를 거쳐 답에 반영된다는 증거는 자유 생성에서 아직 없다. D2(RESULT-D2) 의 "문항 유래 latent 는 train 에서만 NLL 을 낮춘다(dev ≈ 0)" 와 같은 방향이다.
2. **C_fmt 대비 +3.11 은 내용 효과가 아니다.** shuffled 도 +2.67 로 CI 가 0 을 제외한다. 같은 동결 리더에 오라클 latent 를 주면(X5O47) C_fmt 와 같고(0.00), 오라클 latent 를 섞어 주면 −3.50 이다. 그런데 X8-D 의 DEQ 가 낸 latent 는 섞어 줘도 +2.67 이다. 따라서 학습이 바꾼 것은 "latent 의 **분포**" 이고, 그 분포가 동결 리더를 통해 답 형식/행동을 일괄적으로 바꾼 것(boxed +11~13 과 함께)이다. 이것은 "학습된 접두 벡터(prefix)" 효과로 보는 것이 가장 단순한 설명이다. 리더를 같이 학습했던 X8-A/X8-B 에서는 이 효과가 리더 쪽으로 흡수되어 dev 에서 안 보였거나(X8-A) 음수였다(X8-B).
3. **DEQ 학습 자체의 기여**는 X8D0(학습 전 DEQ latent + 같은 동결 리더)이 가른다. X8D0 ≈ X8D 이면 효과는 "z\*′ 입력에 대한 X5O47 리더의 반응" 일 뿐이고, X8D0 ≈ X5O47/C_fmt 수준이면 1,500 step 학습이 분포를 옮긴 것이다. 어느 쪽이든 1 번 결론은 바뀌지 않는다.
4. ρ 0.14 는 고정점 기준(G1 r<1e-2)에서 멀다. X8-D 의 latent 는 2-unroll 출력이며 DEQ 고정점이 아니다. 보고서에서 "DEQ" 로 적을 때 이 사실을 병기해야 한다.
5. 시드 간 lenient 일치 563~570/600. 리더가 동결되어 시드는 DEQ 초기화·데이터 순서에만 작용하므로 세 시드는 준복제이고, CI 의 폭은 문항 재표집에서 온다(Codex 의 지적대로 "독립 3반복" 으로 읽지 않는다).

## 5. 무엇이 남는가
- X8D0 → ADDENDUM-X8D0(초기 텐서 동등성 2047/2049 + 2050 보완, latents, gen matched/shuffled, 채점, `verify_artifacts.py` 3종).
- `verify_frozen_reader.py` 를 `bridge_X8D47/49/50.pt` 에 적용(X5O47 과 텐서 동등성).
- D2 를 X8D47 로: dev200·train200, own/shuffled/none — 내용 효과가 NLL 수준에서도 0 인지. train latents(~1.3 GB)가 필요하므로 디스크 여유를 보고 `/home/.../cc_archive_20261025/` 에 쓴다.
- Principal 판단 사항(ESC): 사전등록의 1차 대조가 X7A~X8D 다섯 변형에서 전부 0 과 구분되지 않는 상태에서 다음 변형을 더 돌릴지, 아니면 "문항 유래 latent 가 자유 생성 정답에 기여한다는 증거 없음" 으로 Table 을 닫고 분포 효과(+3.11, 내용 무관)를 별도 행으로 적을지.
