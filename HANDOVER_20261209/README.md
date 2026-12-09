# HANDOVER_20261209

대용량 파일을 포함한 전체 묶음은 Release에 있습니다: https://github.com/heosanghun/DEQ_Project_Atom/releases/tag/handover-20261209-data

이 폴더에는 문서·코드(2번, 5번, 7a, 7b, 정리 문서)가 있습니다. 저장소 .gitignore가 제외하는 파일(.npy, __pycache__, ssh_log.csv)은 Release의 zip에만 들어 있습니다.

## CTS 자료 전달 묶음 (2026-12-09)

요청하신 7개 항목 전체입니다. 파일 2,532개, 40.26 GB.
GitHub은 파일 하나를 2 GiB까지만 받기 때문에, 큰 파일은 1,900 MiB 조각(`.partNN`)으로 나누어 올렸습니다.

### 받는 방법

1. 아래 Assets의 파일을 **모두** 한 폴더에 내려받습니다.
   GitHub CLI가 있으면 한 줄로 받을 수 있습니다: `gh release download handover-20261209-data -R heosanghun/DEQ_Project_Atom -D cts_assets`
2. 그 폴더에서 실행합니다(Python 3.8 이상, 추가 설치 없음).
   - `python join_and_verify.py --check` : 아무것도 쓰지 않고 전체 2,532개 파일의 SHA256만 대조
   - `python join_and_verify.py` : `CTS_handover_20261209/` 폴더로 원래 구조를 복원하고 대조(약 41 GB 필요)
3. 마지막 줄에 `ALL OK`가 나오면 원본과 같습니다.

Windows에서는 경로가 길어지므로 `D:\cts` 같은 짧은 폴더에서 실행해 주십시오.

### 내용

| 요청 항목 | Assets 파일 | 복원 위치 |
|---|---|---|
| 1. m1_final_frozen.pt (16,037,272,221 B) | `m1_final_frozen.pt.part01`~`part09` | `01_m1_final_frozen/` |
| 2. harness_A_v1.py | `CTS_handover_A_small_02_05_07a_08.zip` | `02_harness_A_v1/` |
| 3. enc31_a.pt, zstar31_a.pt | `enc31_a.pt`, `zstar31_a.pt.part01`~`part02` | `03_enc31_zstar31/` |
| 4. latents_C1.pt | `latents_C1.pt.part01`~`part02` | `04_latents_C1/` |
| 5. INBOX/20261025-0210-CC-x8a-rootcause 전체 | `CTS_handover_A_small_02_05_07a_08.zip` | `05_INBOX_…/` |
| 6. cts_step3_local 나머지 (980개 파일) | `06_cts_step3_local_rest.tar.part01`~`part11` | `06_cts_step3_local_rest/` |
| 7. 10/28 이후 문서·결과 보고서 | zip A(`07a`), zip B1·B2(`07b`, EXE-54r~59 폴더 39개) | `07a_…/`, `07b_…/` |
| 정리 문서(57쪽, 확장판 122쪽) | zip A | `08_summary_documents/` |

- `SHA256SUMS.txt` : 복원된 파일 2,532개의 SHA256 (원본 PC에서 계산)
- `PARTS_SHA256SUMS.txt` : 여기 올린 Assets 각각의 SHA256

### 주요 파일 SHA256

| 파일 | SHA256 |
|---|---|
| m1_final_frozen.pt | f2119bbe5c0ad914ee00c34e9109674d15de07c5e028e288ab05b88dd448d1f9 |
| harness_A_v1.py | 5fb768a8f56add15c7cdca069f5e1a7f80d16fd231f8ecae1fca4fcf6920bf52 |
| enc31_a.pt | 576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d |
| zstar31_a.pt | 12510efb89b42ecbbda307d6eb22394eed83b65e271883f1d9f57373d1b3230d |
| latents_C1.pt | cc177b6c5bed48b2dd724ecebb5a2216cd84616205dd745a2756ae44ab3023fc |

### 알아두실 점

- 서버에만 있는 자료(Stage-1 체크포인트, X5~X8-A 브리지 체크포인트, held-out 520 텐서, pip freeze 전체)는 이 묶음에 없습니다. 경로와 SHA256은 `08_summary_documents/`의 PDF에 있습니다.
- `STATE.md`는 PC 공인 IP 두 곳만 가린 사본(`STATE_IP_masked.md`)입니다.
- `06_…/source_root/data/stage2/math_train_prompts_5000.jsonl`에는 아직 평가에 쓰지 않은 문항이 있습니다. 평가에 쓰실 때는 사전등록 문서의 사용 범위를 먼저 확인해 주십시오.
- 이 묶음에는 서버 비밀번호·키 파일·IP 주소·메일 주소가 없습니다(전체 텍스트 검사 0건).
