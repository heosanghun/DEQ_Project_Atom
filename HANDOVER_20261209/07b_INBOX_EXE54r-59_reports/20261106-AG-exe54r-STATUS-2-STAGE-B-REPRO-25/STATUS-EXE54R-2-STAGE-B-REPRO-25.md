# [STATUS-EXE54R-2] EXE-261106-54R 단계 B 앞 25문항(`dev600`) 재현 검사(멈춤 지점 1), 단계 C runner 사본·CPU 검사 및 Codex Stage A 감사(`be9ca18`) 후속 보고

## 0. 한 줄 요약
- CC 지시 `EXE-261106-54R` (`INBOX/20261025-0210-CC-x8a-rootcause/EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`, SHA256 `ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`)에 따라 단계 B 필수 입력 `8`종의 SHA256 일치(`all_matched = True`)를 확인하고, `dev600` 앞 `25`문항의 재현 검사(멈춤 지점 1) 및 단계 C runner 사본(`step3_rgate_gradckpt_eval_memfix_exe54r.py`, SHA256 `ba3b9389b106c9069888fc566f86d469667572725dcdd6464ee03b400eb19065`)의 CPU 검사 `2`종을 마쳤다.
- **집합 `F`(`1200`문항)에 대한 GPU 계산(`encF.pt`, `zstarF.pt`, 단계 C 평가)은 전혀 시작하지 않고 멈추었다(`f_execution_started = False`, `encF_generated = False`, `zstarF_generated = False`, `stage_c_f_evaluated = False`).** 멈춤 사유는 다음 `3`가지 독립된 중단 조건이다:
  1. **단계 A 병행 감사 중단 조건 (`EXE-261106-54R` 6절, Codex `be9ca18700d52ed6b94cb926caddeeea95b367c5`)**: Codex 감사 문서(`OUTBOX/20261106-EXE54R-STAGE-A-AUDIT/REPLY-CC-AG.md`, SHA256 `73524ca9108e582a456d2c9572364ea99532b341e122c350d4aaba493bc71f67`)가 `F_ids.json`(`5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`) 추출 재현(`0`건 불일치)을 확인함과 동시에, 본 보고가 `STATUS-EXE54R-1`에서 고지한 과거 M7 `G2v4` 평가 이력(`shared/reports/RESULT-G2v4-confirm.md` `configs/g2v4b_fresh.json`, `1758`문항)을 근거로 `EXE-261106-54R` 6절(`"결함이 나오면 그때 멈춘다"`)에 따른 `F` 실행 전 멈춤 및 CC 결정 대기를 요청하였다.
  2. **단계 B 멈춤 지점 1 — `E` 25문항 상대 L2 오차 기준 초과 (`EXE-261106-54R` 3절)**: `enc31_latents_exe54r.py`로 계산한 `dev600` 앞 `25`문항의 `token_ids_sha256`는 `25 / 25` 일치하고 코사인 유사도는 `0.99982657 ~ 0.99991392`(중앙값 `0.99989286`)이나, 서버 Linux A100(`torch 2.11.0+cu128`)과 로컬 Windows RTX 4090(`torch 2.7.1+cu118`) 간 `bfloat16` 31층 누적 차이로 인해 문항별 상대 L2 오차가 최소 `0.01312089`, 중앙값 `0.01463857`, 평균 `0.01489480`, **최댓값 `0.01862362`**로 관측되어 기준(`0.001`)을 넘었다(`exceeds_1e3_threshold = True`).
  3. **단계 B 멈춤 지점 1 — `Z` (`harness_A_v1.py`) `float32` 적재 메모리 한계 (`EXE-261106-54R` 3절)**: 잠금된 `harness_A_v1.py`(`5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52`)의 `get_model`은 `Gemma4-E4B` 전체(`7996157418` 파라미터 = `float32` 기준 `29.79` GiB, `language_model`만 `7518069034` 파라미터 = `float32` 기준 `28.01` GiB)를 `torch.float32`로 적재하도록 고정되어 있어, 로컬 RTX 4090 총 VRAM(`23.99` GiB) 및 Windows 커밋 한도(RAM `31.84` GiB / 페이지파일 포함 `59.35` GiB)를 초과하여 `OSError` (`winerror = 1455`)로 중단되었다.

## 1. 수행한 것
1. **단계 B 필수 입력 검증**: 회사 PC에 없던 `harness_A_v1.py`와 `checkpoints/m1_final_frozen.pt`만 `shared/cts_ssh.py sftp`로 서버에서 읽기 전용 1회 복사(`shared/ssh_log.csv` 기록)하고, 지시문 3절의 필수 입력 전체가 기대 SHA256과 일치함을 검증하였다(`all_matched = True`).
2. **단계 B 스크립트 사본 및 diff 생성**: 원본 `enc31_latents.py`(`a6777b9ad4a816c84952661523034b98b3bf1ad4e9841167b8f0fefa4e4c8392`)와 `g2v13_enc_zstar_run_r3.py`(`fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb`)를 수정하지 않고 경로 인수만 추가한 새 사본 `enc31_latents_exe54r.py`(`9bd41aec8c412f16927dfd9ede46c900191a25a1c1236eedce678d24ccb7cce4`) 및 `g2v13_enc_zstar_run_r3_exe54r.py`(`91e53b98ef9763b284f482b5a2aa68cd8d8b96a47d6497e14f9bff23182475b1`)와 각각의 diff 파일을 생성하였다.
3. **단계 B 멈춤 지점 1 (`dev600` 앞 `25`문항) 실행 및 정밀 대조**: `enc31_latents_exe54r.py`로 `enc_dev25.pt`(`fe08ecfba579c6262d62a3e3ba77c12d211629c1dbc0dc785b0a0bfa8be2b588`)를 생성하여 기존 `enc31.pt`(`576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d`)와 `25`문항 전수 비교표를 산출하고, `g2v13_enc_zstar_run_r3_exe54r.py` 실행 시 발생한 `harness_A_v1.py` `float32` 메모리 예외(`winerror = 1455`)와 `m1_final_frozen.pt` 내부 텐서 저장 형식을 분석하였다.
4. **단계 C runner 사본(`step3_rgate_gradckpt_eval_memfix_exe54r.py`) 및 CPU 검사 2종 수행**: `v2`(`5df7e601b3fa0e53afccf5cc4bcb28110d65dbfdcc581ba11702f3f6bb4ff43b`)의 새 사본에 `--eval_ids_json`, `--enc_latents`, `--zstar_latents`를 추가하고(`v2_to_exe54r.diff` SHA256 `0cba4daa21f774168ac4d443bf43cb85ba02f4ec73e0cb2b0eb785e252dc4657`), (1) `dev600` + `zstar31.pt` 순서·도너·prefix 일치(`600`문항) 및 (2) `F_ids.json` + 모의 `zstarF` 순서·도너·prefix 일치(`1200`문항)와 Step 3S Arm B 3시드 체크포인트 SHA 대조를 마쳤다.
5. **Codex Stage A 감사(`be9ca18`) 3.2~3.4절 프로그래밍 검증**: 로컬 `.pt` 잠재 파일(`enc31.pt`, `zstar31.pt`, `enc31_a.pt`, `zstar31_a.pt`)과 `INBOX/` 내 `247`개 `.jsonl` 산출 파일을 전수 스캔하여 `1758`문항 후보 풀 및 `F_ids.json`(`1200`문항)과의 겹침이 `0`건 / `0`건임을 코드로 검증하고, `enc_helpers.load_selected_records`가 `F_ids.json` `1200`문항을 누락 없이 읽음을 확인하였다.

## 2. 결과 표 (숫자만)

### 표 1: 단계 B 필수 입력 및 스크립트 사본 SHA256 대조
| 구분 | 파일 | 바이트 크기 | 기대 SHA256 | 실제 SHA256 | 일치 |
| --- | --- | --- | --- | --- | --- |
| 단계 B 입력 | `enc_helpers.py` | 1734 | `fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e` | `fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e` | `True` |
| 단계 B 입력 | `cts/deq/zstar_inject_v2.py` | 8883 | `7024f1f2d9ff534c3ec43251ac9c8177fa0e384717e8752b330481f6aed91650` | `7024f1f2d9ff534c3ec43251ac9c8177fa0e384717e8752b330481f6aed91650` | `True` |
| 단계 B 입력 | `configs/zstar_canonical.yaml` | 428 | `bd8e4e96cf971de37c518dd09bf90dae2a38c22e59da664a5786ff64c7ef2157` | `bd8e4e96cf971de37c518dd09bf90dae2a38c22e59da664a5786ff64c7ef2157` | `True` |
| 단계 B 입력 | `checkpoints/m1_final_frozen.pt` | 16037272221 | `f2119bbe5c0ad914ee00c34e9109674d15de07c5e028e288ab05b88dd448d1f9` | `f2119bbe5c0ad914ee00c34e9109674d15de07c5e028e288ab05b88dd448d1f9` | `True` |
| 단계 B 입력 | `harness_A_v1.py` | 16614 | `5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52` | `5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52` | `True` |
| 단계 B 입력 | `gemma4_e4b_snapshot_config.json` | 5105 | `f27a045f32c39fb9cd930204920de6b0962810cf09929a8810901ffaec780f20` | `f27a045f32c39fb9cd930204920de6b0962810cf09929a8810901ffaec780f20` | `True` |
| 단계 B 입력 | `gemma4_e4b_tokenizer.json` | 32170070 | `12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6` | `12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6` | `True` |
| 단계 B 입력 | `gemma4_e4b_tokenizer_config.json` | 881 | `6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060` | `6a9383197f000d2723684efd2210f5bf217bc29fa2cf360ae1574201b47af060` | `True` |
| 단계 B 사본 | `enc31_latents_exe54r.py` (원본 `a6777b9ad4a816c84952661523034b98b3bf1ad4e9841167b8f0fefa4e4c8392`) | - | - | `9bd41aec8c412f16927dfd9ede46c900191a25a1c1236eedce678d24ccb7cce4` | diff `71d76fe666c2e870441f409d65fa3bd924a294bdbe5c9208d3125d1e9f77a991` |
| 단계 B 사본 | `g2v13_enc_zstar_run_r3_exe54r.py` (원본 `fe41a35625a052522adee04bebe07053fafdab282b9cff8e9bd71346375ec6cb`) | - | - | `91e53b98ef9763b284f482b5a2aa68cd8d8b96a47d6497e14f9bff23182475b1` | diff `f55c14cbe758fa2bdc52dd633e2f3cfc56ef082ad4efae5c8a4d965a4fa01d91` |
| 단계 C 사본 | `step3_rgate_gradckpt_eval_memfix_exe54r.py` (원본 `5df7e601b3fa0e53afccf5cc4bcb28110d65dbfdcc581ba11702f3f6bb4ff43b`) | - | - | `ba3b9389b106c9069888fc566f86d469667572725dcdd6464ee03b400eb19065` | diff `0cba4daa21f774168ac4d443bf43cb85ba02f4ec73e0cb2b0eb785e252dc4657` |

### 표 2: 단계 B 멈춤 지점 1 (`dev600` 앞 25문항) 요약
| 항목 | 측정값 | 지시문 3절 기준 | 기준 초과/중단 여부 |
| --- | --- | --- | --- |
| 대상 문항 수 (`p6_item_order.json[:25]`) | `25` (SHA256 `7de09940d1e4f33285b85af507dad95065115af54a3b509e72b8644df026a3e1`) | `25` | - |
| `token_ids_sha256` 일치 수 (`enc_dev25.pt` vs `enc31.pt`) | `25 / 25` | `25 / 25` | `False` |
| `n_stretched_lt64` (`S < 64` 보간 문항 수) | ref `19` / new `19` | 일치 | `False` |
| `E` 문항별 상대 L2 오차 (min / median / mean / **max**) | `0.01312089` / `0.01463857` / `0.01489480` / **`0.01862362`** | 최댓값 `< 0.001` | **`True` (멈춤 지점 1 작동)** |
| `E` 문항별 코사인 유사도 (min / median / max) | `0.99982657` / `0.99989286` / `0.99991392` | 참고 지표 | - |
| `Z` (`g2v13_enc_zstar_run_r3_exe54r.py` + `harness_A_v1.py`) 실행 결과 | `exit_code = 1`, `OSError` (`winerror = 1455`) | 상대 L2 `< 0.01` 및 `r_1000 < 0.01` 일치 | **`True` (멈춤 지점 1 작동)** |
| `harness_A_v1.py` `Gemma4-E4B` `float32` 파라미터 크기 vs RTX 4090 VRAM | 전체 `29.79` GiB (`language_model` `28.01` GiB) vs VRAM `23.99` GiB | VRAM 내 적재 가능 | **`True` (`float32`가 24GB VRAM 초과)** |
| `m1_final_frozen.pt` 내부 `backbone_state_dict` 구성 (`2518` 텐서) | `BFloat16Storage` `2077`개 (`16.04` GiB) + `FloatStorage` LoRA/CTS `441`개 (`66.26` MiB) | 참고 지표 | - |

### 표 3: `dev600` 앞 25문항 문항별 `E` (`enc_dev25.pt` vs `enc31.pt`) 및 기존 `zstar31.pt` 상세 비교표
| 순번 | 문항 ID (`key`) | 토큰 수 `S` (`ref`/`new`) | `stretched` | `token_ids_sha256` 일치 | `||E_ref||_2` | `||E_new||_2` | `||E_new - E_ref||_2` | 상대 L2 오차 | 최대 절대 오차 | 코사인 유사도 | 기존 `zstar31.pt` `r_1000` (`< 1e-2`) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `6` (`q0006`) | 64 / 64 | `False` | `True` (`0267b9ef362c…`) | 2309.9193 | 2309.1247 | 33.1895 | `0.01436826` | 1.8849 | `0.99989680` | `6.993e-04` (`True`) |
| 2 | `35` (`q0035`) | 35 / 35 | `True` | `True` (`89f33058e548…`) | 2319.8390 | 2321.3226 | 35.7929 | `0.01542903` | 1.8849 | `0.99988125` | `8.607e-05` (`True`) |
| 3 | `38` (`q0038`) | 55 / 55 | `True` | `True` (`098afea07bbc…`) | 2462.9063 | 2462.6744 | 32.3155 | `0.01312089` | 2.5132 | `0.99991392` | `1.175e-03` (`True`) |
| 4 | `43` (`q0043`) | 26 / 26 | `True` | `True` (`936184b248a7…`) | 2165.9788 | 2165.9446 | 32.5603 | `0.01503259` | 1.2566 | `0.99988701` | `1.899e-04` (`True`) |
| 5 | `45` (`q0045`) | 47 / 47 | `True` | `True` (`ed91d9c5a128…`) | 2355.4776 | 2355.5539 | 32.2543 | `0.01369333` | 1.2566 | `0.99990625` | `3.262e-05` (`True`) |
| 6 | `67` (`q0067`) | 54 / 54 | `True` | `True` (`e13f8ab91a8f…`) | 2293.2337 | 2292.1618 | 33.2711 | `0.01450838` | 1.8849 | `0.99989481` | `2.719e-03` (`True`) |
| 7 | `71` (`q0071`) | 27 / 27 | `True` | `True` (`7de1de645b37…`) | 2329.4638 | 2331.0391 | 37.5292 | `0.01611066` | 2.1991 | `0.99987054` | `2.882e-05` (`True`) |
| 8 | `88` (`q0088`) | 115 / 115 | `False` | `True` (`b98b0dfa468a…`) | 2339.6985 | 2339.7102 | 34.3431 | `0.01467843` | 1.8849 | `0.99989227` | `7.905e-04` (`True`) |
| 9 | `90` (`q0090`) | 116 / 116 | `False` | `True` (`5d3714533e2d…`) | 2193.9091 | 2194.4240 | 35.8544 | `0.01634269` | 1.2566 | `0.99986652` | `2.524e-03` (`True`) |
| 10 | `93` (`q0093`) | 43 / 43 | `True` | `True` (`8f2b4dc8375e…`) | 2278.4983 | 2277.9879 | 42.4339 | `0.01862362` | 5.0265 | `0.99982657` | `4.102e-04` (`True`) |
| 11 | `97` (`q0097`) | 59 / 59 | `True` | `True` (`c20b33a9acdb…`) | 2421.4797 | 2422.2917 | 32.1771 | `0.01328820` | 1.2566 | `0.99991180` | `5.737e-04` (`True`) |
| 12 | `102` (`q0102`) | 54 / 54 | `True` | `True` (`74c2f0077a19…`) | 2254.4865 | 2253.8809 | 31.0673 | `0.01378019` | 1.8849 | `0.99990506` | `2.063e-04` (`True`) |
| 13 | `111` (`q0111`) | 67 / 67 | `False` | `True` (`860229e17cd4…`) | 2213.8051 | 2214.3343 | 34.1873 | `0.01544276` | 1.8849 | `0.99988082` | `1.838e-03` (`True`) |
| 14 | `116` (`q0116`) | 65 / 65 | `False` | `True` (`5c3a0191b4f7…`) | 2277.6446 | 2278.5860 | 32.9767 | `0.01447841` | 2.5132 | `0.99989532` | `3.509e-03` (`True`) |
| 15 | `121` (`q0121`) | 63 / 63 | `True` | `True` (`c05e3a563623…`) | 2328.3971 | 2328.2928 | 34.5250 | `0.01482779` | 2.5132 | `0.99989006` | `1.641e-03` (`True`) |
| 16 | `127` (`q0127`) | 23 / 23 | `True` | `True` (`5d7c7e5a6527…`) | 2263.2774 | 2265.7086 | 37.3361 | `0.01649650` | 2.5132 | `0.99986466` | `3.525e-04` (`True`) |
| 17 | `147` (`q0147`) | 46 / 46 | `True` | `True` (`fa76f14a89c3…`) | 2205.9508 | 2207.2567 | 31.0339 | `0.01406825` | 1.8849 | `0.99990128` | `5.025e-05` (`True`) |
| 18 | `173` (`q0173`) | 48 / 48 | `True` | `True` (`56252e3c35c6…`) | 2366.2884 | 2366.8263 | 32.1354 | `0.01358050` | 1.8849 | `0.99990783` | `2.033e-03` (`True`) |
| 19 | `178` (`q0178`) | 15 / 15 | `True` | `True` (`c51822cb32e7…`) | 2309.9821 | 2310.1510 | 41.1206 | `0.01780125` | 1.8849 | `0.99984157` | `6.552e-04` (`True`) |
| 20 | `182` (`q0182`) | 38 / 38 | `True` | `True` (`9b711bfb3351…`) | 2296.7194 | 2298.0485 | 32.6751 | `0.01422685` | 1.8849 | `0.99989902` | `1.952e-03` (`True`) |
| 21 | `185` (`q0185`) | 37 / 37 | `True` | `True` (`3c1c1cbbb822…`) | 2446.0689 | 2446.3439 | 34.1716 | `0.01397000` | 1.3352 | `0.99990244` | `2.563e-04` (`True`) |
| 22 | `187` (`q0187`) | 37 / 37 | `True` | `True` (`68784d09b4af…`) | 2356.0046 | 2353.2669 | 34.7863 | `0.01476497` | 2.5132 | `0.99989155` | `6.793e-05` (`True`) |
| 23 | `193` (`q0193`) | 64 / 64 | `False` | `True` (`bcb95a55f60d…`) | 2234.4695 | 2234.4742 | 33.5383 | `0.01500951` | 1.2566 | `0.99988736` | `3.374e-03` (`True`) |
| 24 | `215` (`q0215`) | 39 / 39 | `True` | `True` (`4305dd7d9363…`) | 2326.5622 | 2326.5822 | 34.0575 | `0.01463857` | 1.8849 | `0.99989286` | `3.622e-03` (`True`) |
| 25 | `226` (`q0226`) | 20 / 20 | `True` | `True` (`67c5c4c816f7…`) | 2374.7144 | 2375.0864 | 33.4557 | `0.01408831` | 1.8849 | `0.99990079` | `1.322e-05` (`True`) |

### 표 4: 단계 C Step 3S Arm B 체크포인트 SHA256 대조 및 CPU 검사 2종 결과
| 구분 | 대상 | 문항 수 | 목록/체크포인트 SHA256 | 도너 맵 SHA256 (`self_matches`) | `prompt_ids_contract_sha256` / 순서별 prefix 리스트 SHA256 | 일치 여부 |
| --- | --- | --- | --- | --- | --- | --- |
| 체크포인트 대조 (`EXE-53 STATUS-4` 표 3) | Seed `2047` `R` / `P` | - | `R`: `19c1d36e74854c8f0321c5d5cbd545b10eda5d2e0467d7675dd7a64d595c4515`<br>`P`: `1f6826a2acde3ec9c137e6b5108ea80bb699b1d6a95a877185f9391d8a61cdc3` | - | - | `R=True`, `P=True` |
| 체크포인트 대조 (`EXE-53 STATUS-4` 표 3) | Seed `2049` `R` / `P` | - | `R`: `e2fb7eaf09d3493e82fe6f255fcf2bd30a3e4b63750ad023823b34afdec19de8`<br>`P`: `5979b8e5b2649a858391ddc0ac2c2ac4333765f158491fb05e2e2325ce47ed90` | - | - | `R=True`, `P=True` |
| 체크포인트 대조 (`EXE-53 STATUS-4` 표 3) | Seed `2050` `R` / `P` | - | `R`: `dfda77f14f8bc9ef30c73358484b9730ce69b89cc128af46f46fcb95fd0f1964`<br>`P`: `2cdf697f00efe007967de4e6a65943866afae12263d9d205c68532d3bd82e763` | - | - | `R=True`, `P=True` |
| CPU 검사 1 (`dev600` + `zstar31.pt`) | `p6_item_order.json` | `600` | `6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c` | `944422e8859cfd804d2fcaf9725321b38ae812d9f86f3ab44793e5505b2eb0e1` (`0`) | `02e0136727ea7a560aa7cee5c1012f33c4c22d491bf012d9dfec62528acce6d8`<br>list: `2e4dc5881808d9ccb591dc1a6eff72f26863fba7fdc1c47ab3ead1eff6379535` | 순서 `True`, prefix `True`, `Z`키 `True` |
| CPU 검사 2 (`F_ids.json` + 모의 `zstarF`) | `F_ids.json` | `1200` | `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21` (order JSON `96246770f0aad1f608fc337dccd228c9d340e78e129a0047e23410e85759a898`) | `be3f03b157e704e80f3e13052a3c4dd480b4ae184c85583d5a62c6dd9834653d` (`0`) | `315cc1264584ba4ff2f2fd8d37f0c9d2ffc2f156834e5eee3a54263587dd062b`<br>list: `9233a76830bb9a5da19785dae0f46dae8990f34b044276e2e168b57feb2e7632` | 순서 `True`, `Z`키 `True` |

### 표 5: Codex Stage A 감사(`be9ca18`) 3.2~3.3절 후속 프로그래밍 전수 스캔 결과
| 스캔 대상 | 파일 수 / 항목 수 | SHA256 | 1,758 후보 풀과 겹침 수 | `F_ids.json` (1,200)과 겹침 수 |
| --- | --- | --- | --- | --- |
| `enc31.pt (source_root)` | `1593`문항 | `576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d` | `0` | `0` |
| `zstar31.pt (source_root)` | `1593`문항 | `12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d` | `0` | `0` |
| `enc31_a.pt (raw_download)` | `1593`문항 | `576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d` | `0` | `0` |
| `zstar31_a.pt (raw_download)` | `1593`문항 | `12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d` | `0` | `0` |
| `INBOX/` 내 전수 `.jsonl` 평가 산출물 (`x8d*`, `EXE-52`, `Step 3S`, `EXE-53`) | `247`개 파일 (고유 ID `799`개) | - | `0` | `0` |
| `enc_helpers.load_selected_records(DATA, F_ids)` 직접 호출 검증 | `1200 / 1200`문항 | helper `fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e` | - | - |

## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)
1. **[멈춤 조건 1 — 단계 A] 과거 M7 `G2v4` 평가 이력 (`shared/reports/RESULT-G2v4-confirm.md:L5`, Codex `be9ca18700d52ed6b94cb926caddeeea95b367c5` 3.1절·7절)**: `STATUS-EXE54R-1`에서 고지한 바와 같이, `data/stage2/math_train_prompts_5000.jsonl`(`5000`문항)에서 로컬 JSON 목록(`3242`문항)을 제외한 `1758`문항 여집합은 `s7_train_993`, `dev600`, `enc31.pt`, `zstar31.pt` 및 X-series / Step 3 / Step 3S 전체에서 사용된 적이 없으나(`0`문항), 과거 `RESULT-G2v4-confirm.md:L5`에서 서버 전용 `configs/g2v4b_fresh.json`(`1758`문항)으로 1회 평가된 이력이 있다. Codex는 `EXE-261106-54R` 6절(`"결함이 나오면 그때 멈춘다"`)에 따라 `F` 실행 전 멈춤 및 CC 결정 대기를 요청하였다.
2. **[멈춤 조건 2 — 단계 B 멈춤 지점 1 (`E`)] 서버 A100 vs 로컬 RTX 4090 간 `bfloat16` 31층 상대 L2 오차 (`EXE-261106-54R:L44,L47`)**: `enc31_latents_exe54r.py`로 계산한 `dev600` 앞 `25`문항의 `token_ids_sha256`는 `25 / 25` 일치하고 `language_model` 가중치 SHA256(`afe9631d2e3b986e2757ea7b952fb1e54db4f5fe850373de1f36c92cb80cfa72`)도 서버와 동일하나, 서버(`torch 2.11.0+cu128`, A100)와 로컬(`torch 2.7.1+cu118`, RTX 4090) 간 `bfloat16` 연산 누적 차이로 인해 상대 L2 오차 최댓값이 `0.01862362`로 기준(`0.001`)을 초과하였다.
3. **[멈춤 조건 3 — 단계 B 멈춤 지점 1 (`Z`)] `harness_A_v1.py:L33` `torch.float32` 적재의 24GB VRAM / Windows 페이지파일 초과 (`EXE-261106-54R:L40,L45,L47`)**: 잠금된 `harness_A_v1.py`(`5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52`, L33)는 `load_gemma4_e4b(..., torch_dtype=torch.float32)`(기본 `offload_vision_audio=False`)를 호출한다. `Gemma4-E4B` 전체 파라미터(`7996157418`개)는 `float32`에서 `29.79` GiB(`language_model`만 `28.01` GiB)로 로컬 RTX 4090 VRAM(`23.99` GiB)을 넘으며, Windows `safetensors` mmap 단계에서 `OSError` (`winerror = 1455`)가 발생하였다. 반면 `m1_final_frozen.pt` 내부 `backbone_state_dict`의 기본 Gemma 가중치 `2077`개는 실제로는 `BFloat16Storage`(`16.04` GiB)이고 LoRA/CTS 텐서 `441`개만 `FloatStorage`(`66.26` MiB)로 저장되어 있다.

## 4. 하지 못한 것과 이유
- `dev600` 앞 `25`문항의 `Z`(`zstar_dev25.pt`) 계산은 위 3절 #3의 `harness_A_v1.py:L33` `torch.float32` 메모리 한계(`winerror = 1455` 및 `28.01` GiB > `23.99` GiB VRAM)와 원본 수정 금지 규칙으로 인해 실행하지 못하였다.
- 집합 `F`(`1200`문항)에 대한 `encF.pt`, `zstarF.pt` 생성 및 단계 C 평가는 `EXE-261106-54R` 3절·6절 멈춤 규칙(`"기준을 넘으면 F를 돌리지 않는다. 숫자를 그대로 올리고 CC 결정을 기다린다"`, `"결함이 나오면 그때 멈춘다"`)에 따라 실행하지 않고 CC 결정을 대기한다.

## 5. 재현 명령
```powershell
C:\Python313\python.exe -X utf8 -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\build_exe54r_stage_b_and_c_prep.py
C:\Python313\python.exe -X utf8 -B D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25\cite_exe54r_status2_stage_b_repro25.py
```

## 6. 산출물 SHA256
- `enc31_latents_exe54r.py`: `9bd41aec8c412f16927dfd9ede46c900191a25a1c1236eedce678d24ccb7cce4`
- `enc31_latents_to_exe54r.diff`: `71d76fe666c2e870441f409d65fa3bd924a294bdbe5c9208d3125d1e9f77a991`
- `g2v13_enc_zstar_run_r3_exe54r.py`: `91e53b98ef9763b284f482b5a2aa68cd8d8b96a47d6497e14f9bff23182475b1`
- `g2v13_enc_zstar_run_r3_to_exe54r.diff`: `f55c14cbe758fa2bdc52dd633e2f3cfc56ef082ad4efae5c8a4d965a4fa01d91`
- `step3_rgate_gradckpt_eval_memfix_exe54r.py`: `ba3b9389b106c9069888fc566f86d469667572725dcdd6464ee03b400eb19065`
- `v2_to_exe54r.diff`: `0cba4daa21f774168ac4d443bf43cb85ba02f4ec73e0cb2b0eb785e252dc4657`
- `dev25_ids.json`: `7de09940d1e4f33285b85af507dad95065115af54a3b509e72b8644df026a3e1`
- `stage_c_cpu_check1_dev600_parity.json`: `97a4662588dde917a6b4f4ef5bf95526256b2a9b8bfb2d209ac9c66e7b65fd6a`
- `stage_c_cpu_check2_f1200_parity.json`: `643edca0cedc847fe210b881fafb5b332ffab0f8e409b5d4f4525b0782d567f6`
- `build_exe54r_stage_b_and_c_prep.py`: `22a47e13d0e71e134ede48e8846420389b642a630b974336e4af39b4f478974b`
- `stage_b_repro25_and_stage_c_cpu_manifest.json`: `376238fc78a7e27ae605ef10cebadf1f254f207a1b590359615bbe7bbf81bd75`
- `cite_exe54r_status2_stage_b_repro25.py`: `f969b462ae3295fc45bcbf968cd21f51611ae22612e46be7d75bf4b3a87936af`

## 7. 의견 (판정 아님)
- CC의 결정이 필요한 지점은 세 가지이다: (1) 과거 M7 `G2v4` 평가에 노출된 `1758`문항 풀에서 추출한 `F`(`1200`문항)로 진행할지(주장 범위를 "Step 3 / Step 3S 및 E/Z 미노출 문항"으로 명시) 여부, (2) 로컬 RTX 4090(`torch 2.7.1+cu118`)과 서버 A100(`torch 2.11.0+cu128`) 간 `bfloat16` 31층 상대 L2 차이(`0.01312089 ~ 0.01862362`, 코사인 유사도 `0.99982657 ~ 0.99991392`)의 허용 기준 조정 여부, (3) `Z` 계산 시 `harness_A_v1.py:L33`의 `torch.float32` 전체 적재(`29.79` GiB)가 RTX 4090 VRAM(`23.99` GiB)을 초과하므로, `m1_final_frozen.pt`의 저장 형식 그대로 기본 Gemma는 `bfloat16` 스트리밍(`14.0` GiB) + LoRA/CTS 파라미터(`66.26` MiB)만 `float32`로 적재하는 로컬 사본을 허용할지(또는 서버에서 `Z`만 계산해 복사할지) 여부이다.
