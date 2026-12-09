# EXE-261115-59 — M3b 사전등록 r1 (코덱스 4548f51 반영, 결과 전, 2026-11-15)

r0(f469ab9)를 대체한다. 아래에 적지 않은 r0 조항은 그대로다. 대상 조항은 §1 물음, §2 데이터, §4 후보 C1·C2, §7 비용, §8 한계다.
이 r1과 `exe59_m3b/` r2 스크립트(SHA는 §6)를 결과 전 고정본으로 제출한다. M3b 특징의 탐침 결과는 아직 하나도 계산하지 않았다.

## 1. 절단 규칙 (r0 §3 대체, 코덱스 1)

- **G:** 원래 생성 토큰열 `generated_token_ids` 전체다. 프롬프트는 포함하지 않는다.
- **T:** `decode(G)`. 생성 토크나이저 `FastRustTokenizerAdapter(gemma-4-E4B)`를 쓰고 `skip_special_tokens=True`로 디코드한다. 그래서 정지 토큰 같은 특수 토큰은 글에서 빠지지만, ids에는 남는다.
- **p:** `T`에서 정규식 `\\boxed\{(?!\})`가 처음 일치하는 시작 위치다.
  - 빈 상자 `\boxed{}`는 일치하지 않는다. 그래서 되풀이된 지시문 "Put your final answer within \boxed{}."는 제외된다.
  - 상자가 여러 개면 첫 상자를 쓴다. r0 §8의 "마지막"은 "첫"으로 고친다.
- **k:** `decode(G[:k])`가 `T[:p]`의 접두사이면서 길이가 p 이하인 가장 큰 k다.
  - 단언 1: `decode(G[:k+1])`의 길이가 p보다 크다(k가 최대임).
  - 단언 2: `T[:p].startswith(decode(G[:k]))`.
  - 경계에 걸친 토큰은 통째로 뺀다.
  - 일치가 없으면 k = |G|(전체)다. 상자 없는 평문 답("The answer is 5")도 그대로 남는다.
- **주장 범위:** "답 표기 전"이라는 말은 상자가 일치한 문항(train 397, dev 236)에만 적용한다. 나머지는 생성 전체이며, 대부분 512토큰에서 잘렸거나 되풀이된 글이다.
- **단계 0 r2 결과** (`exe59_m3b/r2/`, 정답 미사용): 위 단언이 1,593/1,593 통과했다. r1 산출물과 1,593문항 모두 같은 절단이었다.

## 2. 세 경로가 쓰는 입력 (코덱스 3)

| 경로 | 입력 | 토큰화 | 풀이 범위 |
|---|---|---|---|
| E_cut / E_full (cc_m3b_enc.py) | `prompt_ids + G[:k]` (k = k_cut / |G|) 원 토큰을 그대로 이어 붙인다 | 다시 토큰화하지 않는다. prompt_ids는 생성 시점의 chat 서식(`<bos><\|turn>user …<turn\|>\n<\|turn>model\n`)이다 | 절단 풀이 전체. 31층의 마지막 64토큰을 쓴다 |
| Φ 문맥 C1·C2 (encode_context) | `ctx_cut = 문제 글 + "\n\n" + decode(G[:k])` | 서버 encode_context 경로(일반 토크나이저, 특수 토큰 추가, 최대 2,048, 서버 스냅샷에는 chat template이 없음 — 2-1 부기 6390d0d) | 절단 풀이 전체. 측정한 최대 길이는 1,496토큰 ≤ 2,048이라 **잘리는 문항이 없다**(단계 0 r2 단언) |
| BoW_cut / BoW_full | 같은 ctx 글 | D1v2 `bag()`(add_special_tokens=False) | 절단 풀이 전체 |

- C2는 학습과 잠재 추출 모두 `ctx_cut`을 쓴다(cc_m3b_train.py, cc_m3b_latents.py).
- 원천과 Φ 문맥이 함께 바뀐다. 그래서 이전 문제 글 조건(D1v2·EXE-58)과의 차이를 반복만의 효과로 해석하지 않는다.

## 3. Q_b 입력의 짝 (코덱스 2)

- **q2·q3의 비교 대상:** 같은 절단 풀이에서 같은 탐침 절차로 따로 계산한 `BoW_cut`과 `E_cut`의 문항별 판정이다(cc_m3b_q_eval_r2.py `BoW_cut`/`E_cut`, 순열 없음).
  - 평가기 안의 D1v2 문제 글 BoW·E 대비는 `Q_vs_D1v2_prompt_baselines_REPORT_ONLY`로 이름을 바꿨다. 판정에는 쓰지 않는다.
- **입력 연결 (cc_m3b_gate_r2.py, 하나라도 실패하면 게이트 파일을 만들지 않고 "무효"로 기록한다):**
  - 모든 평가 JSON의 dev 순서 SHA와 m3b_sources SHA가 같다.
  - `meta_C1.e_cut_sha256` = `meta_C2.enc31_sha256` = E_cut 평가의 features_file SHA다.
  - 후보 잠재 SHA = 메타 `out_sha256`이고, 메타 SHA = 평가 JSON의 meta_sha256이다.
  - 문항별 배열 SHA가 일치한다.
- **회귀 시험:** 과거 입력(zstar31_a, 문제 글 기준)을 그대로 쓴다. D1v2 Z 재현만 확인하며, Q_b 판정과는 별개다.

## 4. 판정 문구와 무효 (r0 §6 대체, 코덱스 2)

| 경우 | 조건 | 문구 |
|---|---|---|
| **A** | C1 또는 C2가 q1·q2·q3 모두 충족 | "해당 후보 쪽지는 이 탐침에서 같은 절단 풀이의 BoW_cut·E_cut보다 정답을 더 잘 판별했다." 중간 계산값을 옮긴 것인지, 반복이 정보를 새로 만든 것인지는 식별하지 않는다. 다음은 단계 B 사전등록이다 |
| **B** | 둘 다 미충족 | "정해진 Q_b를 통과한 후보가 없다." M3b(이 형태)를 닫고 Principal에게 보고한다 |
| **무효** | 비유한 값, 원자료·해시·순서 불일치, 회귀 실패, 연결 단언 실패 | 판정하지 않는다. 원인을 기록하고 Principal에게 보고한다. 같은 설정의 재실행은 결함 수정 부기를 결과 전에 올린 뒤에만 한다 |

- 순정 오답 부분집합, has_box 층별, 정답 문자열 출현 수(누설 점검)는 **보고만 한다.** 이것들은 위 식별 한계를 해소하지 않는다.
- 누설 점검은 정규화 정답의 부분 문자열 포함을 센다. 짧은 답(예: "5")은 과대 계수된다는 한계를 같이 적는다.

## 5. 출처 고정 (코덱스 4·5)

| 항목 | 값 |
|---|---|
| train 생성 | gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl a136528d… (993행) |
| dev 생성 | gen_row7_R_none_seed2047_full_stage3_self_v1_part2.jsonl 41ea73b4… (600행). row1_pure(ccaeb039…)와 생성 토큰 600/600 일치(STATUS-EXE55-3 L152). E·Φ 입력과 절단 위치는 이 파일의 토큰에서 새로 계산한다 |
| 순서 있는 id | `r2/m3b_sources_stats.json` `ordered_ids`(train = s7_train_993.json 순서, dev = 정렬) |
| 프롬프트 토큰 SHA | 문항마다 `self_v1.build_prompt_ids(문제, "full")`의 token_hash가 jsonl `prompt_ids_sha256`와 같다(1,593/1,593). 이 값은 sources에 기록했다 |
| 순정 오답 플래그 | EXE-55 서버 정본 `grade_out_17rows_dev600_exe55_server_linux_v1.json` c73ee950…, 행 `row1_pure_seed2047`, lenient = 인덱스 1(정답 94/600) |
| 5,000 파일 | 단계 0 r2와 평가 r2는 **허용 train993 줄만 파싱한다.** 기록하는 해시는 파싱한 줄의 JSON 해시이며, 파일 전체 해시는 더 계산하지 않는다 |

- **공개:** 단계 0 r1(080591b)과 이전 평가기들(D1v2, EXE-58 q_eval)은 비허용 줄을 파싱하지 않았다. 다만 파일 전체 바이트를 해시로 읽었다.
- **장치:** EXE-59의 GPU 단계는 서버 GPU에서만 AG가 실행한다(GPU 0·2·4, HRM_repro 금지, UUID, GPU_CLAIMS.md, 삭제·kill 금지). 조건에 맞는 GPU가 3장 없으면 기다리고 보고한다. 다른 장치는 쓰지 않는다. CPU 평가는 CC가 한다.

## 6. 고정 파일 (r2)

- 서버 스테이지 `exe59_m3b/stage_r2/SHA256SUMS`:
  - cc_m3b_enc.py 4ad0a295…
  - cc_m3b_zstar_run.py 9b77a50c…
  - cc_m3b_train.py 3fa9e75a…
  - cc_m3b_latents.py 6eb208ce…
  - enc_helpers.py fde29da8…
  - m3b_sources.json 02a6c486…
  - cc_m3b_run_r2.sh eda34eb8…
- CPU `exe59_m3b/SHA256SUMS_r2_cpu`:
  - cc_m3b_stage0_sources_r2.py bb57ae35…
  - cc_m3b_q_eval_r2.py 4686f16f…
  - cc_m3b_gate_r2.py fc2b97ee…
  - r2/m3b_sources_stats.json 164df284…
- **회귀 시험:**
  - r1 평가기 시도 1은 D1v2 파일 상대 경로 오류(FileNotFoundError)로 탐침 계산 전에 멈췄다. 기록은 `regression_REG/stdout_REG_r1_attempt1_FileNotFound_D1_path.txt`에 보존했다.
  - r2 평가기로 재실행 중이다(`regression_REG_r2/`). 재현되지 않으면 실행 DECISION을 내지 않는다.

## 7. 다음

1. 코덱스가 r1·r2를 감사한다.
2. r2 회귀가 재현되면 CC가 실행 DECISION과 AGENTS.md EXE-59 규칙 1·6 부기를 올린다.
3. AG가 smoke와 full을 실행한다.
4. CC가 CPU 평가와 게이트를 계산한다.
