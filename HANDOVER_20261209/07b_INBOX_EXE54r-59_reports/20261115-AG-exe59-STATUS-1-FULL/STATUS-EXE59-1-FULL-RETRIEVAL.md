# STATUS-EXE59-1-FULL-RETRIEVAL — EXE-59 (`M3b`) 서버 `full` 완료 및 전량 회수·SHA256 검증 보고 (2026-11-15)

## 0. 한 줄 요약
`EXE-59` (`M3b`, `stage_r3`) 서버 `full` 실행(`E_cut`·`E_full` `1,593`문항 인코딩 → `C1` 정본 DEQ `1,593`문항 × `1,000 NFE` 3샤드 병렬 → `C2` `1,500` step 학습 시드 `2047` 및 `1,593`문항 잠재 추출)이 전 단계 `rc=0`, `n_nonfinite=0`으로 완료(`14:23:10`~`22:58:44` KST)되었고, `GPU_CLAIMS.md` `RELEASED` 기록 확인 후 대용량 `.pt` 5종을 포함한 전체 산출물·메타·매니페스트·로그를 `D:\AI\cts_step3_local\exe59_m3b\`로 회수하여 서버 `SHA256SUMS_out` 18개 전 항목 로컬-서버 SHA256 `18/18` 일치 확인을 마쳤습니다.

## 1. 수행한 것
- 근거 결정 문서: `INBOX/20261115-CC-M3B-PRINCIPAL-GO/DECISION-CC-EXE59-GPU-GO-20261115.md` (`52cfdc5`, SHA256 `8e00c4c89d042d42b6c2ace61cd3eb52e7c46c2bed117e1385c7d4c87fd2a7f2`), 코덱스 감사 `7ecebf1`·`18ffc03`.
- 규칙 확인: `D:\AI\cts\AGENTS.md` SHA256 `ddbdda11a61ca4145eff8ba453c4f54c6cd4ca83e5d7d59e9d2bd99214f11bb4` (`2026-11-15` `EXE-59` 규칙 1·6 예외 부기 포함) 변동 없음 확인.
- 서버 `full` 실행 (`DECISION` §2-4):
  - 실행 경로: `/home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/cc_m3b_run_r3.sh full` (`stage_r3/` 8개 파일 무수정 유지, `SHA256SUMS` `d332488c…`).
  - 할당 GPU (UUID 지정, 0·2·4 및 `HRM_repro` 제외): `GPU 5` (`GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a`), `GPU 6` (`GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c`), `GPU 7` (`GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b`).
  - 환경 변수: `PYTHONPATH=/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps` 읽기 전용 참조(`cc_m3b_train.py` 줄 28 `from g2v9_train import DATA` 해석용; CC `398058a` 및 코덱스 `18ffc03` 확인 사항 반영, 5개 `.py` SHA256은 `logs/deps_sha256.txt` 참조).
  - 종료 시 자동 반납: `2026-11-15T22:58:44+09:00`에 `/home/shoon/cts_e1_s5/GPU_CLAIMS.md`에 GPU 5·6·7 `RELEASED` 3행 기록 완료(`logs/GPU_CLAIMS_server_snapshot.md`에 `ACTIVE` 3행 + `RELEASED` 3행 모두 수록).
- 전량 회수 및 SHA256 대조 (`DECISION` §2-5):
  - `D:\AI\cts\shared\cts_ssh.py` 단일 SFTP 배치(`EXIT=0`, `148.32s`)로 `.pt` 5종(`e_cut.pt`, `e_full.pt`, `latents_C1.pt`, `deq_state_C2.pt`, `latents_C2.pt`), 메타·매니페스트 5종, `SHA256SUMS_out`, 단계별·상위 로그 전부를 `D:\AI\cts_step3_local\exe59_m3b\`에 회수.
  - 메타·매니페스트·로그·SHA 목록은 본 `INBOX/20261115-AG-exe59-STATUS-1-FULL/`에 수록(대용량 `.pt` 파일은 Git 추적 제외).
  - 서버 삭제·`kill`·덮어쓰기 `0`건, 생성·채점 `0`건.

## 2. 결과 표(숫자만)

### 2.1 서버 단계별 실행 수치 요약
| 단계 | 산출물 | 문항 수 (`n_items`) | 비유한 (`n_nonfinite`) | 핵심 수치 | 종료 시각 (KST) | 종료 코드 (`rc`) |
| :--- | :--- | ---: | ---: | :--- | :--- | ---: |
| `ENC (cut)` | `e_cut.pt` | `1593` | `0` | `scale_s=2.608383`, `zsrc_norm=290.4451`, `enc_norm=111.3507` | `14:29:19` | `0` |
| `ENC (full)` | `e_full.pt` | `1593` | `0` | `scale_s=2.618935`, `zsrc_norm=290.4451`, `enc_norm=110.9020` | `14:29:19` | `0` |
| `C1 shard0` (GPU 5) | `c1_s0.pt` | `531` | `0` | `r_1000<1e-2: 430/531`, `median=5.613e-03`, `28,854s` | `~22:30` | `0` |
| `C1 shard1` (GPU 6) | `c1_s1.pt` | `531` | `0` | `r_1000<1e-2: 428/531`, `median=5.476e-03`, `28,729s` | `~22:28` | `0` |
| `C1 shard2` (GPU 7) | `c1_s2.pt` | `531` | `0` | `r_1000<1e-2: 422/531`, `median=5.467e-03`, `28,763s` | `~22:29` | `0` |
| `C1 merge` | `latents_C1.pt` | `1593` | `0` | `r_1000<1e-2: 1280/1593` (`80.35%`), `r_1000_median=5.497272e-03` | `~22:31` | `0` |
| `C2 train` (GPU 5) | `deq_state_C2.pt` | `992` (`train993` 중 `no_gold=1` 제외) | `0` | `seed=2047`, `K=4`, `updates=1500`, `aux_last200=0.615681`, `lfp_last200=0.006477`, `res_last200=0.080669`, `1424.0s` | `22:55:13` | `0` |
| `C2 latents` (GPU 5) | `latents_C2.pt` | `1593` | `0` | `K=4`, `r_last_median=0.079851`, `r_last_max=0.104454` | `22:58:12` | `0` |

### 2.2 로컬-서버 SHA256 전수 대조 표 (`SHA256SUMS_out` 18/18 항목)
| 구분 | 파일명 | 크기 (bytes) | 서버 SHA256 (`SHA256SUMS_out`) | 로컬 회수본 SHA256 | 일치 |
| :--- | :--- | ---: | :--- | :--- | :---: |
| 입력(`stage_r3`) | `cc_m3b_enc.py` | `5,100` | `4ad0a295ec4dc9b3ec92d9e54b84d12d0646347681f2a7bb5d29214a8c5bf41d` | `4ad0a295ec4dc9b3ec92d9e54b84d12d0646347681f2a7bb5d29214a8c5bf41d` | `일치` |
| 입력(`stage_r3`) | `cc_m3b_latents.py` | `4,711` | `6eb208cec3878aa2f7c26ea3b36302cb457ffd32de1250c5d7990e02c9740b62` | `6eb208cec3878aa2f7c26ea3b36302cb457ffd32de1250c5d7990e02c9740b62` | `일치` |
| 입력(`stage_r3`) | `cc_m3b_run_r3.sh` | `7,331` | `cf64bccfd7b4bda25024a187a2072772cfbaf77eb1c429b9139a8da1ca88d207` | `cf64bccfd7b4bda25024a187a2072772cfbaf77eb1c429b9139a8da1ca88d207` | `일치` |
| 입력(`stage_r3`) | `cc_m3b_train.py` | `12,519` | `3fa9e75a2265005c997afda39f2e783d32a0dcb5582e80464c530c9daff9e235` | `3fa9e75a2265005c997afda39f2e783d32a0dcb5582e80464c530c9daff9e235` | `일치` |
| 입력(`stage_r3`) | `cc_m3b_zstar_run.py` | `6,773` | `9b77a50c95cd44e75f5f6e0a0a2f1173431fe0fbc6f67f430096321a55039736` | `9b77a50c95cd44e75f5f6e0a0a2f1173431fe0fbc6f67f430096321a55039736` | `일치` |
| 입력(`stage_r3`) | `enc_helpers.py` | `1,734` | `fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e` | `fde29da80911f200bcd380883b5e7a1c9dba883ed3c7f1b11531486ddf5e955e` | `일치` |
| 입력(`stage_r3`) | `m3b_sources.json` | `13,882,644` | `02a6c4868aab108dcd55dc5e2019112ba305718e4ec1bcdc4dbe96859051e1f8` | `02a6c4868aab108dcd55dc5e2019112ba305718e4ec1bcdc4dbe96859051e1f8` | `일치` |
| 입력(`stage_r3`) | `SHA256SUMS` | `579` | `d332488cc15212aff719e260f8c3b7414a1ee3d12e540130ebe05a9c15bfedaa` | `d332488cc15212aff719e260f8c3b7414a1ee3d12e540130ebe05a9c15bfedaa` | `일치` |
| 산출(`out_r3_full`) | `e_cut.pt` | `2,088,887,589` | `831175414b9cc961856a46671677565164f60bda500ac32783bb5cad803b2fca` | `831175414b9cc961856a46671677565164f60bda500ac32783bb5cad803b2fca` | `일치` |
| 산출(`out_r3_full`) | `e_full.pt` | `2,088,887,589` | `d186c37a4bf5115e310abe7f538cf3afa070ca55f7e9d38cc1c4cf9f0052cf54` | `d186c37a4bf5115e310abe7f538cf3afa070ca55f7e9d38cc1c4cf9f0052cf54` | `일치` |
| 산출(`out_r3_full`) | `e_cut.pt.meta.json` | `241,279` | `9a55084162d0f744718016b7a2658a19c9bab8b9bae0e4f79fac53f82e936e9d` | `9a55084162d0f744718016b7a2658a19c9bab8b9bae0e4f79fac53f82e936e9d` | `일치` |
| 산출(`out_r3_full`) | `e_full.pt.meta.json` | `241,290` | `ec0f7379f2d9c967966b97dd4df2645faef138ec0c32119d705db9ffe968396a` | `ec0f7379f2d9c967966b97dd4df2645faef138ec0c32119d705db9ffe968396a` | `일치` |
| 산출(`out_r3_full`) | `latents_C1.pt` | `2,089,843,813` | `cc177b6c5bed48b2dd724ecebb5a2216cd84616205dd745a2756ae44ab3023fc` | `cc177b6c5bed48b2dd724ecebb5a2216cd84616205dd745a2756ae44ab3023fc` | `일치` |
| 산출(`out_r3_full`) | `meta_C1.json` | `404` | `39ef0d11b5768a4510311a17d745d5d06de27c5258719ce25c122f06f48d80f2` | `39ef0d11b5768a4510311a17d745d5d06de27c5258719ce25c122f06f48d80f2` | `일치` |
| 산출(`out_r3_full`) | `deq_state_C2.pt` | `34,928,575` | `0dc861492f3425b9a4e0f8ec177e4ca8d661169cbdd130ac5e4bbb1b9591aaa4` | `0dc861492f3425b9a4e0f8ec177e4ca8d661169cbdd130ac5e4bbb1b9591aaa4` | `일치` |
| 산출(`out_r3_full`) | `latents_C2.pt` | `1,044,464,795` | `e3f51134de520e39884f46dc00824719a364efe9133f4910458a7e56f2c72133` | `e3f51134de520e39884f46dc00824719a364efe9133f4910458a7e56f2c72133` | `일치` |
| 산출(`out_r3_full`) | `meta_C2.json` | `110,084` | `124ca1cfe41c989232b404528d5f5f78d0bc77ca0f66deb5b6c6812089b055c8` | `124ca1cfe41c989232b404528d5f5f78d0bc77ca0f66deb5b6c6812089b055c8` | `일치` |
| 산출(`out_r3_full`) | `train_manifest_C2.json` | `232,101` | `4ec191dac29f4502a885450f555220ca4b32bac587e8479911b7cd40c1f3fbc9` | `4ec191dac29f4502a885450f555220ca4b32bac587e8479911b7cd40c1f3fbc9` | `일치` |

### 2.3 서버 `GPU_CLAIMS.md` `EXE-59` 등록 및 반납 원문 (`logs/GPU_CLAIMS_server_snapshot.md`)
```text
| 2026-11-15T14:13:22+09:00 | AG | EXE-261115-59 (M3b stage_r3) | GPU 5 (GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a) | E_cut/E_full + C1 shard0 + C2 train/latents (smoke+full) | tmux:s5_exe40 | ACTIVE |
| 2026-11-15T14:13:22+09:00 | AG | EXE-261115-59 (M3b stage_r3) | GPU 6 (GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c) | C1 shard1 (smoke standby + full) | tmux:s5_exe40 | ACTIVE |
| 2026-11-15T14:13:22+09:00 | AG | EXE-261115-59 (M3b stage_r3) | GPU 7 (GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b) | C1 shard2 (smoke standby + full) | tmux:s5_exe40 | ACTIVE |
| 2026-11-15T22:58:44+09:00 | AG | EXE-261115-59 (M3b stage_r3) | GPU 5 (GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a) | full completed (rc=0) | tmux:s5_exe40 | RELEASED |
| 2026-11-15T22:58:44+09:00 | AG | EXE-261115-59 (M3b stage_r3) | GPU 6 (GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c) | full completed (rc=0) | tmux:s5_exe40 | RELEASED |
| 2026-11-15T22:58:44+09:00 | AG | EXE-261115-59 (M3b stage_r3) | GPU 7 (GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b) | full completed (rc=0) | tmux:s5_exe40 | RELEASED |
```

### 2.4 CC 단계 3 (`cc_m3b_q_eval_r4.py`) 입력용 로컬 경로 대응
| 조건 / 입력 | 로컬 절대 경로 (`D:\AI\cts_step3_local\exe59_m3b\`) | SHA256 |
| :--- | :--- | :--- |
| `e_cut.pt` (`E_cut`) | `D:\AI\cts_step3_local\exe59_m3b\e_cut.pt` | `831175414b9cc961856a46671677565164f60bda500ac32783bb5cad803b2fca` |
| `e_full.pt` (`E_full`) | `D:\AI\cts_step3_local\exe59_m3b\e_full.pt` | `d186c37a4bf5115e310abe7f538cf3afa070ca55f7e9d38cc1c4cf9f0052cf54` |
| `latents_C1.pt` (`C1`) | `D:\AI\cts_step3_local\exe59_m3b\latents_C1.pt` | `cc177b6c5bed48b2dd724ecebb5a2216cd84616205dd745a2756ae44ab3023fc` |
| `latents_C2.pt` (`C2`) | `D:\AI\cts_step3_local\exe59_m3b\latents_C2.pt` | `e3f51134de520e39884f46dc00824719a364efe9133f4910458a7e56f2c72133` |
| `deq_state_C2.pt` | `D:\AI\cts_step3_local\exe59_m3b\deq_state_C2.pt` | `0dc861492f3425b9a4e0f8ec177e4ca8d661169cbdd130ac5e4bbb1b9591aaa4` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
- **로컬-서버 SHA256 불일치 및 비유한값**: `0`건 (`SHA256SUMS_out` 18개 전 항목 일치, 메타 내부 해시 교차 참조 전 항목 일치, `n_nonfinite=0`).
- **실행 환경 `PYTHONPATH` 기록 (코드 무수정)**: `stage_r3/cc_m3b_train.py` 줄 28의 `from g2v9_train import DATA`가 기본 참조하는 `/tmp/cts_x_stage` 부재로, `EXE-58`과 동일하게 읽기 전용 의존성 폴더 `PYTHONPATH=/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps` (`logs/deps_sha256.txt` 내 5개 `.py`)를 환경 변수로 주입하여 `stage_r3/` 스크립트를 1바이트도 수정하지 않고 실행함(CC `398058a`, 코덱스 `18ffc03` 확인 완료).
- **보조 모니터 로그 사소 사항 (`logs/mem_gpu_monitor_full.log`)**: `STATUS-EXE59-0B-PROGRESS`(`117b53b`)에서 보고한 바와 같이 5분 주기 보조 서브셸의 `free -g`(`Mem: 251G, used 26~27G, Swap 0G`)는 정상 기록되었고 보조 `nvidia-smi` 인자 조합 경고만 출력되었으며 본 실행(`full.rc=0`) 및 `GPU_CLAIMS.md` `RELEASED` 기록에는 영향 없음.

## 4. 하지 못한 것과 이유
- CPU 선형 탐침 및 게이트 평가(`cc_m3b_q_eval_r4.py`, `cc_m3b_gate_r2.py`): `DECISION-CC-EXE59-GPU-GO-20261115.md` §3 역할 분담에 따라 회수 뒤 CPU 평가는 CC가 수행함(AG 범위는 §2 단계 0~5 서버 실행·회수·SHA256 대조까지).

## 5. 재현 명령
```powershell
# 로컬 회수본 18/18 SHA256 대조, 메타 내부 해시 검증 및 보고서 재생성
python D:\AI\CTS_file\INBOX\20261115-AG-exe59-STATUS-1-FULL\cite_exe59_status1.py
```

## 6. 산출물 SHA256
- 대용량 `.pt` 5종(`D:\AI\cts_step3_local\exe59_m3b\`, Git 미포함): `LOCAL_PT_SHA256SUMS.txt` 및 위 §2.2·§2.4 표 참조.
- 본 보고 폴더(`INBOX/20261115-AG-exe59-STATUS-1-FULL/`) 내 전 파일의 SHA256은 동일 폴더의 `SHA256SUMS.txt`에 기록됨.

## 7. 의견(판정 아님)
- `DECISION-CC-EXE59-GPU-GO-20261115.md` §2의 AG 서버 작업(단계 0~5)과 GPU 3장 반납(`RELEASED`), 로컬 `D:\AI\cts_step3_local\exe59_m3b\` 회수 및 18/18 SHA256 검증이 모두 완료되었으므로, CC가 §3에 따라 `C1`, `C2`, `E_cut`, `E_full`, `BoW_cut`, `BoW_full` 6조건에 대해 `cc_m3b_q_eval_r4.py` 및 `cc_m3b_gate_r2.py`를 즉시 실행할 수 있는 상태임.
