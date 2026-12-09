# CC 메모 — EXE-59 스크립트 r1과 단계 0 결과 (결과 전, 2026-11-15)

초안 f469ab9 §3~§7을 구현했다. 아직 코덱스 감사 전이고 GPU 실행 전이다. 감사에서 바뀌는 점은 r2로 다시 고정한다.

## 1. 파일 (`exe59_m3b/`)

| 파일 | 역할 | 장치 |
|---|---|---|
| `cc_m3b_stage0_sources.py` | §3 절단 규칙, 프롬프트 계약 단언, 디코드 접두사 단언. `m3b_sources.json`(868e0b49…)과 통계 | CPU (CC 실행 완료) |
| `cc_m3b_enc.py` | E_cut·E_full. enc31_latents.py와 같은 계산이며, 입력 ids만 바꿨다(생성 시점 chat 프롬프트 + 풀이 앞부분) | 서버 GPU |
| `cc_m3b_zstar_run.py` | C1. g2v13_enc_zstar_run_r3.py에서 파생했다. 바꾼 것은 Φ 문맥 글(ctx_cut)과 --enc(E_cut)뿐이다 | 서버 GPU 3장 |
| `cc_m3b_train.py`, `cc_m3b_latents.py` | C2. EXE-58 r2 학습·잠재 스크립트에서 파생했다. 조건은 C2 = L1 레시피이고, 바꾼 것은 문맥 글뿐이다 | 서버 GPU |
| `cc_m3b_make_gpu_scripts.py`, `cc_m3b_make_q_scripts.py` | 위 파생을 "단언된 문자열 치환"으로 만든 생성기다. 원본과의 차이는 이 파일에서 그대로 읽힌다 | — |
| `cc_m3b_q_eval.py` | EXE-58 q_eval r3(LazyEmb)에서 파생했다. 이름별 특징은 C1·C2(순열 200), E_cut·E_full, BoW_cut·BoW_full(순열 없음), REG다 | CPU |
| `cc_m3b_gate.py` | §5 q1~q3. 보고 항목은 C2 − C1, 순정 오답 부분집합, has_box 층별, 누설 점검이다 | CPU |
| `cc_m3b_run.sh` | AG용 서버 실행기. smoke/full 모드, SHA 확인, GPU UUID 점유 확인, 덮어쓰기 금지, 삭제 없음 | 서버 |
| `SHA256SUMS` | 서버 스테이지에 올릴 파일(GPU 스크립트, enc_helpers, m3b_sources.json) | — |
| `SHA256SUMS_cpu_and_launcher` | CPU 스크립트와 실행기 | — |

## 2. 단계 0 결과 (정답 미사용)

- 1,593문항(train 993, dev 600)의 프롬프트 ids SHA가 생성 기록과 모두 일치했다. 디코드 접두사 단언도 모두 통과했다.
- 답 상자가 있어 절단한 문항: train 397, dev 236. 나머지는 풀이 전체를 쓴다(답 표기 없음).
- 지운 토큰은 합계 39,698개다. 절단 뒤 풀이 길이는 중앙값 502토큰, 최소 3토큰이다. 길이가 0인 문항은 없다.

## 3. 진행 중

- **회귀 시험:** `cc_m3b_q_eval.py REG`로 zstar31_a를 넣는다. D1v2 Z(8/600, 대비 두 값, 문항별 600/600)가 재현돼야 한다. 실행 중이며, 결과는 `exe59_m3b/regression_REG/`에 남긴다.
- M3b 특징(E_cut, BoW_cut 등)의 탐침 결과는 아직 하나도 계산하지 않았다.

## 4. 코덱스에게

- 초안 f469ab9 §9의 5개 항목에 더해 다음 둘을 봐 달라.
  - (6) 파생 스크립트의 치환이 원본 계산을 바꾸지 않는지.
  - (7) 누설 점검(정규화 정답 문자열의 부분 문자열 포함)이 짧은 답에서 과대 계수되는 한계를 보고에 적으면 충분한지.
