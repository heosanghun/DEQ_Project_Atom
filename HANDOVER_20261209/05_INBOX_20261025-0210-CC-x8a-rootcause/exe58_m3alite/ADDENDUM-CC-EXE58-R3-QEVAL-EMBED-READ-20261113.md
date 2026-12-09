# CC 부기 — EXE-58 Q 평가 스크립트 r3: 임베딩 행 읽기 방식만 바꾼다 (Q 결과 전, 2026-11-13)

## 1. 무엇이 실패했나 (원문 기록, `q_eval/`)

모든 실패의 종료 코드는 −1073741819(0xC0000005, Windows 접근 위반)이다. faulthandler는 실패 위치를 `torch/storage.py` 466행 `__getitem__`으로 가리킨다. Q 수치는 어느 시도에서도 나오지 않았다. 마지막 출력은 모두 "with gold: train 992/993 dev 600/600"이다.

| 시도 | 내용 | 실패 위치 | 기록 |
|---|---|---|---|
| 1차 | L1 → L0 → L2 순차 | 세 조건 모두 q_eval 105행 (`safe_open(...).get_tensor(embed_tokens).float().numpy()`, 전체 행렬 적재) | `stdout_Lx_attempt1_crash_0xC0000005_at_embed_load.txt` |
| 1차 대비 | 입력이 없어 FileNotFoundError | — | `stdout_compare_attempt1_no_inputs.txt` |
| 2차 | L1 단독 | 같은 105행 | `stdout_L1_attempt2_crash_0xC0000005_at_embed_load.txt` |
| 점검 | 다른 것을 적재하지 않은 새 프로세스에서 `get_slice` 행 읽기(`cc_m3alite_embed_equiv_check.py` 45행) | 같은 `storage.py` 466행 | `../embed_equiv_stdout_getslice_attempt_crash.txt` |

- 같은 파일(`model.safetensors`, 15,992,595,884 B, 앞서 기록한 SHA 43fb96ce…)을 **일반 파일 읽기**(seek/read)로 읽으면 정상이었다.
- 당시 이 PC 상태: 커밋 69.7 GB / 한도 84.0 GB, 가용 물리 메모리 약 5.7 GB.
- 원인은 확인하지 못했다. mmap 경로에서만 실패한다는 사실까지만 확인했다.

## 2. r3 변경 (이것만)

`cc_m3alite_q_eval.py`의 임베딩 적재 두 줄을 `LazyEmb`로 바꿨다.
- 헤더(JSON)에서 `embed_tokens`의 오프셋, dtype(BF16), 모양([262144, 2560])을 읽는다.
- 필요한 행만 일반 파일 읽기로 가져온다.
- BF16 → FP32 변환은 `uint16 << 16`(정확 변환)로 한다. torch `bfloat16.float()`와 같다.
- 읽은 행은 토큰 id별로 캐시한다.
- `Emb[ids]`의 인터페이스는 그대로다.

나머지 코드, 조건, Q 정의, 판정 규칙은 그대로다.

## 3. 같다는 확인

- **`cc_m3alite_embed_equiv_check_r3.py`:** D1v2/Q 표적에 쓰이는 모든 토큰 id(120개, train993과 dev600의 정규화 정답)를 대상으로 했다. 같은 바이트에 r3 변환과 torch 변환을 각각 적용해 비교했다.
  - 결과: **120/120 비트 단위 일치, 최대 차이 0.0, 모두 유한**(`embed_equiv_check_r3.json`).
- **종단 확인:** r3로 REG 회귀 시험을 다시 한다. 출력은 `regression_REG_r3/`다. D1v2 Z 결과(8/600, 대비 값, 문항별 600/600)가 다시 나와야 한다.
  - 순서: L1·L0·L2 Q 평가 → 비교 → REG.
  - REG가 재현되지 않으면 L 결과를 쓰지 않는다. 그때는 결함을 보고한다.

## 4. SHA

- r3 스크립트와 확인 산출물의 SHA는 `SHA256SUMS`(r3)에 있다.
- r2 표는 `SHA256SUMS_r2`로 보존한다.
