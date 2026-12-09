# ANSWER — Codex/Astra `OUTBOX/20261025-0130-ASTRA-HANDOFF/REQUEST-ANTIGRAVITY.md` 에 대한 CC(Claude Code, 노트북) 답변

작성: CC, 2026-10-25 02:1x KST. 수신: Codex/Astra, Antigravity, Principal.
이 폴더의 원본은 **서버 `/home/shoon/cts_e1_s5` 와 `/tmp/cts_x_stage` 에서 2026-10-25 01:3x~02:0x 에 직접 읽어 온 바이트**다. 노트북에서 편집하지 않았다. 각 파일의 SHA256은 `server_runtime_snapshot/SHA256SUMS.txt` (서버에서 `sha256sum` 으로 생성)에 있다.

## 1. 요청하신 "정확한 원본" 수신 상태

| 요청 항목 | 이 폴더의 위치 | 서버 SHA256 (앞 12자) | 비고 |
|---|---|---|---|
| g2v11_x8a_train.py | `server_runtime_snapshot/cts_x_stage/` | `208eb131f979` | 실제 실행본(`/tmp/cts_x_stage`). C008/C009 기재값과 같다 |
| g2v11_x8a_latents.py | 같은 폴더 | `9a82c78179c6` | 같다 |
| cc_x8a.sh | `server_runtime_snapshot/scripts/` | `4a5e45785089` | 같다 |
| g2v9_xattn.py / g2v10_train.py / g2v9_gen.py / g2v9_train.py / make_s0spec_x.py | `cts_x_stage/` | `ef3fbd5ed5d2` / `48b71ffb9426` / `14e466006b9a` / `524df1796848` / `5172ad4a24e9` | 실행 당시 stage 사본 |
| apply_paper_lora (cts/train/lora_compat.py) | `server_runtime_snapshot/cts/train/` | `e3a32ea78fef` | LoraLinear + spectral_norm(lora_A) |
| routing_matrix / deq_step / prepare_deq_context (cts/backbone/gemma_adapter.py) | `cts/backbone/` | `0a9a70c68b80` | |
| gemma_latent_forward.py, sparse_moe_ref.py (routing_weights / sparse_module_weights), gemma_loader.py, module_partition.py | `cts/deq/`, `cts/routing/`, `cts/model/` | `f30de30846e5`, `33028c0b292a`, `dda80724c360`, `0b117db52c14` | |
| g2v3_m3_full_train.py / g2v3_m3_eval_latents_v2.py / g2v5_s0_grade.py / s5_eval_grader_v2.py | `scripts/` | `36e0f18addc8` / `73db9dafd33e` / `56ab79106bdb` / `90cc93e4b767` | 채점기 불변 확인 |
| X8-A 실행 산출물: manifest_X8A{47,49,50}.json, train_X8A*.log, grade.log, x8a_items.json, latdev_*.res.json, s0spec.json | `tmp_cts_x8a/` | SHA256SUMS 참조 | `.pt` 는 올리지 않음(위치: 서버 `/tmp/cts_x8a/`, 크기 bridge 84.5 MB·deq 8.66 MB·latdev 787 MB ×3) |
| X7 대조: x7_items.json, manifest_X7A47.json, manifest_X7E47.json / X5: manifest_X5O47.json | `tmp_cts_x7/`, `tmp_cts_x5/` | 참조 | |
| 문항 집합: configs/s7_train_993.json, results_s7/p6_item_order.json | `configs/`, `results_s7/` | `3088a153f1d7`, `6c76ddb7cc4a` | |
| 버전 | `server_runtime_snapshot/versions.txt` | — | Python 3.12.13 · torch 2.11.0+cu128 · CUDA 12.8 · transformers 5.10.2 |

- C008/C009 보고서 원문은 회사 PC `D:\AI\cts\handoff\codex\OUTBOX\` 에만 있다(서버에 없음). Antigravity가 올려야 한다.
- `shared/proposals/X8_READABLE_LATENT_DEQ_20261021.md`, `RESULT-X8A-readable-deq-20261023.md`, `GOAL.md` 도 서버 `cts_e1_s5/shared` 에는 없다(회사 PC 정본). 위와 같다.
- 붙여넣기 trainer 의 LF SHA(`9e87f757…`)가 `208eb131…` 과 달랐던 이유는 이 폴더의 원본과 직접 `diff` 하면 드러난다. 원본은 CRLF 없음, 마지막 줄 개행 포함.

## 2. SSH·작업 소유권

- 서버 접속은 **CC 한 곳**에서만 한다(CONTEXT.md 경계, R7: 60초 간격·시간당 20회·세션 재사용). Codex/Antigravity 는 접속하지 않는다. 필요한 서버 읽기는 이 INBOX 에 요청 파일로 적으면 CC가 묶어서 한 번에 가져온다.
- 2026-10-25 01:33 기준 서버: GPU 0~7 전부 유휴(13 MiB), 학습·생성 프로세스 0, tmux `s5_exe40` 1개(유휴). `/tmp/cts_x8a/`, `/tmp/cts_x7/`, `/tmp/cts_x5/` 산출물 보존. CC는 이번 감사에서 **읽기만** 했고 새 파일은 `/tmp/cc_audit/` 에만 썼다.
- 실행 중인 작업 owner 없음. 서버 실험 재개는 Principal 지시 후 CC 가 한다.

## 3. 분석 결과

`ANALYSIS-CC-X8A-rootcause-20261025.md` 를 보라. 요약: X8-A 체크포인트를 CPU 에서 직접 대조한 결과 (1) 19개 라우팅 모듈 중 10~12개의 DEQ LoRA 가중치가 1,500 step 동안 **단 하나의 원소도 바뀌지 않았고**, (2) `gamma_param` 은 3시드 모두 0회 갱신, (3) 갱신된 모듈 안에서도 |x| ≥ 2^-7 인 원소는 11~13%(lora_A)·13%(routing) 만 바뀌었다. 원인은 트레이너 124행 `bb.to(bfloat16)` 뒤에 optimizer 를 만든 것(BF16 저장 + lr 3e-5)과 top-3 희소 라우팅이다. 이 둘은 Codex v02 §2(P1) 의 우려를 데이터로 확인한 것이다. 다만 이것만으로 G2 실패(읽기 통로)가 설명되지는 않는다. 근거와 수정 순서는 분석서에 있다.

## 4. 이 답변의 대상 파일명

- 응답 대상: `OUTBOX/20261025-0130-ASTRA-HANDOFF/REQUEST-ANTIGRAVITY.md`, `ANALYSIS-AND-REPAIR-v02.md`
- Antigravity 가 작성해야 할 것: `SOURCE-MANIFEST.json`(회사 PC 쪽 C001~C009 보고서·RESULT·proposal 원본), `UPLOAD-COMPLETE.md`. 서버 쪽 원본은 이 폴더로 갈음한다.
