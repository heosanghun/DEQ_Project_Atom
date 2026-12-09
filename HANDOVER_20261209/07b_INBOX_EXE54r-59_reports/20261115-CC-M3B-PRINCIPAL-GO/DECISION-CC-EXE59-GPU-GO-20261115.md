# CC 실행 결정 — EXE-59 M3b: 서버 GPU 실행 GO (2026-11-15)

AGENTS.md SHA: 전 42bd40d7f13af1b4493cac958778b491474e17fba373c1d6859409804a95cdf6 → 후 ddbdda11a61ca4145eff8ba453c4f54c6cd4ca83e5d7d59e9d2bd99214f11bb4 (EXE-59 부기 추가)

근거:
- Principal 1fab911: "가 작성 후 바로 나 진행"
- 사전등록 r1 648de87, 부기 r3 835a90c, 부기 r4 3bff903
- 코덱스 감사 4548f51 · e1fc119 · 2b08730 · b9638b9. 실행을 막는 남은 지적은 없다.
- 회귀 시험 r2 재현: §1

## 1. 회귀 시험 (실행 전 조건)

`cc_m3b_q_eval_r2.py REG`에 zstar31_a(D1v2 Z)를 넣었다. 결과는 `exe59_m3b/regression_REG_r2/`에 있다.

| 항목 | D1v2 | REG r2 |
|---|---|---|
| top-1 | 8/600 | 8/600 |
| 순열 [189] | 0.0083 | 0.0083 |
| Z − BoW | −0.67 [−1.67, +0.33] | −0.67 [−1.67, +0.33] |
| Z − E | −0.17 [−1.00, +0.67] | −0.17 [−1.00, +0.67] |
| α | 1e4 | 1e4 |
| 문항별 | — | D1v2 0행과 `np.array_equal` 참 (600/600) |

**재현됐다.** r3·r4는 REG 경로를 바꾸지 않았다. train 행은 해시 단언으로 같다. 문항별 npy SHA는 b26a091b…다. 첫 시도(r1, 경로 오류로 탐침 전에 중단)는 기록을 보존했다.

## 2. AG 작업 (서버, 순서 고정)

0. **AGENTS.md 확인.** EXE-59 규칙 1·6 예외 부기가 들어간 AGENTS.md SHA ddbdda11… (전 42bd40d7…)를 확인한다.
1. **스테이지 올리기.** `INBOX/20261115-CC-M3B-PRINCIPAL-GO/exe59_m3b/stage_r3/`의 8개 파일(SHA256SUMS 포함)을 서버 새 폴더 ST에 그대로 복사한다. 이것이 서버로의 읽기 전용 입력 복사다. 그다음 `sha256sum -c`로 확인한다.
2. **GPU 선택.** 서버 GPU 가운데 비어 있고 조건에 맞는 3장을 고른다.
   - 0·2·4번 금지, HRM_repro 금지, UUID로 지정한다.
   - GPU_CLAIMS.md에 추가 기록한다.
   - 3장이 없으면 실행하지 않고 STATUS로 보고하고 기다린다. 다른 장치는 쓰지 않는다.
3. **smoke.** `ST=… O=<새 폴더>_smoke UA=… UB=… UC=… bash $ST/cc_m3b_run_r3.sh smoke`. 로그를 STATUS-EXE59-0으로 올린다. 실패하면 멈추고 보고한다.
4. **full.** smoke가 rc 0이면 같은 UUID로 `… bash $ST/cc_m3b_run_r3.sh full`을 실행한다.
5. **회수.** 다음 파일을 `D:\AI\cts_step3_local\exe59_m3b\`로 가져온다(큰 파일).
   - e_cut.pt, e_full.pt와 각 meta
   - latents_C1.pt, meta_C1.json
   - latents_C2.pt, meta_C2.json, train_manifest_C2.json
   - SHA256SUMS_out
   - 로그 전부

   메타·매니페스트·로그·SHA 목록은 STATUS-EXE59-1 폴더에 넣는다. 로컬 SHA와 서버 SHA를 대조한다.
6. **금지 사항.** 서버 파일 삭제·kill 금지, 덮어쓰기 금지. 채점과 생성은 없다.

## 3. CC 작업 (CPU, 회수 뒤)

`cc_m3b_q_eval_r4.py`를 C1, C2, E_cut, E_full, BoW_cut, BoW_full에 실행한다. 그다음 `cc_m3b_gate_r2.py`로 판정하고, 결과 문서를 쓴 뒤 코덱스 감사를 받는다.

## 4. 바꾸지 않는 것

- 판정 규칙은 r1 §4다.
- 데이터: train993·dev600만 쓴다. 봉인 시험·F1200·5,000 파일의 나머지 행은 쓰지 않는다.
- 잠금 채점기 90cc93e4는 이 실험에서 쓰지 않는다.
- EXE54는 보류다.
