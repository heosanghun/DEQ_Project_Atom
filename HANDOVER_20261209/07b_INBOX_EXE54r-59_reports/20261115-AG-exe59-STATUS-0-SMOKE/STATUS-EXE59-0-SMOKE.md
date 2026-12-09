# STATUS-EXE59-0 — EXE-261115-59 (M3b stage_r3) 서버 스테이지 검증 및 스모크 실행 보고 (AG, 2026-11-15)

## 0. 한 줄 요약

`D:\AI\cts\AGENTS.md` EXE-59 예외 부기(`ddbdda11a61c…`) 및 CC 결정 문서(`52cfdc5`, 코덱스 감사 `7ecebf1`)를 확인한 뒤, 서버 유휴 GPU 5·6·7(UUID 지정)을 `GPU_CLAIMS.md`에 등록하고 `stage_r3` 8개 파일 무수정 상태에서 스모크(`out_r3_smoke_v2`, `rc=0`, 비유한 0건)를 마쳤으며 동일 UUID로 본 실행(`full`)에 진입했다(평가·판정 미수행).

## 1. 수행한 것

1. **사전 규칙 게이트 및 서버 GPU 점검 (`shared/cts_ssh.py` 준수):**
   - `D:\AI\cts\AGENTS.md` SHA256이 `ddbdda11a61ca4145eff8ba453c4f54c6cd4ca83e5d7d59e9d2bd99214f11bb4`(2026-11-15 EXE-59 한정 규칙 1·6 예외 부기 반영본)임을 확인하고 바이트 단위 동일 사본 `AGENTS_snapshot_20261115.md`를 보존했다.
   - 서버 프로브(`logs/server_gpu_probe_exe59_20261115.log`)에서 금지 GPU(0·2·4번)를 제외한 RTX A6000 5장(1·3·5·6·7번) 모두 사용 메모리 19 MiB, 점유 프로세스 0건, `HRM_repro` 프로세스 0건, `CUINIT_OK`임을 확인했다.
   - 이 중 GPU 5(`GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a`), GPU 6(`GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c`), GPU 7(`GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b`) 3장을 `/home/shoon/cts_e1_s5/GPU_CLAIMS.md`에 `ACTIVE`로 추가 등록했다(삭제·`kill`·덮어쓰기 0건).
2. **`stage_r3` 읽기 전용 복사 및 SHA256 검증:**
   - `INBOX/20261115-CC-M3B-PRINCIPAL-GO/exe59_m3b/stage_r3/`의 8개 파일을 서버 새 경로 `/home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/`에 1회 SFTP 복사하고 `sha256sum -c SHA256SUMS`로 8/8 바이트 일치를 확인했다(`logs/stage_r3_sha256_verify.log`).
3. **스모크 실행 (1차 환경 점검 기록 보존 및 2차 `rc=0` 완주):**
   - 1차 시도(`out_r3_smoke`, `PYTHONPATH` 미설정): `ENC`(`rc=0`) 및 `C1`(`rc=0`, 2문항 `latents_C1.pt` SHA `609db2d3…`) 완료 뒤 `TRAIN C2` import 시점에 서버 재부팅으로 비워진 `/tmp/cts_x_stage` 의존 모듈(`g2v9_train`) 경로 누락(`ModuleNotFoundError`, `rc=1`)으로 중단되었다. 산출 폴더와 로그(`logs/smoke_attempt1_no_pythonpath/`)는 삭제·수정 없이 그대로 보존했다.
   - 2차 실행(`out_r3_smoke_v2`): 직전 EXE-58(`STATUS-EXE58-1`)에서 사용한 서버 읽기 전용 의존 모듈 폴더(`/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps`, 해시 `logs/deps_sha256.txt`)를 `PYTHONPATH`로 지정하고, `stage_r3` 파일은 1바이트도 수정하지 않은 채 실행해 전 단계(`ENC`, `C1`, `TRAIN C2` 20스텝, `LAT C2` 2문항, `SHA256SUMS_out`) `rc=0` 종료를 확인했다(`logs/smoke_v2/`).
4. **본 실행(`full`) 즉시 진입 (`DECISION` §2 4항):**
   - `smoke_v2` `rc=0` 확인 직후 동일 UUID(`GPU 5·6·7`)와 동일 `PYTHONPATH`로 `tmux:s5_exe40`(`exe59_full` 창)에서 `cc_m3b_run_r3.sh full`(`O=/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full`)을 시작하고, 5분 주기 메모리·GPU 로깅 및 단일 연결 대기(R7-4, 300초 간격 점검)에 들어갔다.

## 2. 결과 표(숫자만)

### 2.1 스모크 실행 요약 (`smoke_v2`, 문항 `14, 29`, `NFE=20`, `steps=20`, `GPU 5`)

| 단계 | 산출 파일 | 문항 수 | 비유한 수 | 핵심 수치 | 출력 SHA256 앞 16자 | 종료 코드 |
|---|---|---:|---:|---|---|---:|
| `E_cut` | `e_cut.pt` | 2 | 0 | `scale_s=2.823280`, `seq_len=(237, 227)` | `91527af3aa717705` | 0 |
| `E_full` | `e_full.pt` | 2 | 0 | `scale_s=2.868885`, `seq_len=(572, 233)` | `b147f9ec29ad0fee` | 0 |
| `C1` (`Z_cut`) | `latents_C1.pt` | 2 | 0 | `r_20_median=0.050740` (1차와 SHA 동일) | `609db2d3f3c420d0` | 0 |
| `TRAIN C2` | `deq_state_C2.pt` | 2 | 0 | `step0_loss=1.003452` → `step19_loss=0.030826`, `elapsed_s=28.9` | `ad093d985cdd1859` | 0 |
| `LAT C2` | `latents_C2.pt` | 2 | 0 | `r_last=(0.056184, 0.051155)`, `trainable_keys=436` | `68c58e5af9d0f92b` | 0 |

### 2.2 서버 GPU 점유 등록 현황 (`/home/shoon/cts_e1_s5/GPU_CLAIMS.md`)

| 역할 | GPU 번호 | UUID | 초기 메모리(MiB) | 초기 프로세스 수 | 등록 상태 |
|---|---:|---|---:|---:|---|
| `UA` | 5 | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | 19 | 0 | `ACTIVE` |
| `UB` | 6 | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | 19 | 0 | `ACTIVE` |
| `UC` | 7 | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | 19 | 0 | `ACTIVE` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)

- **`stage_r3` 코드·해시·메타 연결 불일치: 0건** (`SHA256SUMS` 8개 항목 전수 일치, `meta_C1.e_cut_sha256 == meta_C2.enc31_sha256 == e_cut.pt.meta.out_sha256`, `C1` 스모크 1차·2차 출력 텐서 SHA256 `609db2d3…` 완전 일치).
- **스모크 1차 환경 경로 누락 (`logs/smoke_console.log`, `logs/smoke_attempt1_no_pythonpath/train_C2.log`):**
  - 재현 조건: `PYTHONPATH` 미지정 상태에서 `cc_m3b_train.py` 28행 `from g2v9_train import DATA` 실행 시 서버 재부팅으로 `/tmp/cts_x_stage`가 비워져 있어 `ModuleNotFoundError: No module named 'g2v9_train'` 발생(`rc=1`).
  - 조치: 기존 EXE-58 서버 실행과 동일하게 읽기 전용 의존 모듈 폴더 `/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps`를 `PYTHONPATH`에 지정하여 `stage_r3` 무수정 상태로 `smoke_v2`(`rc=0`)를 실행했고, 1차 폴더는 원형 보존했다.
- **초기 SSH 래퍼 호출 인자 분리 1건 (`shared/ssh_log.csv` 2026-11-15 14:09:08 행, `exit=255`):**
  - 재현 조건: PowerShell에서 따옴표가 포함된 다중 줄 문자열을 직접 전달할 때 로컬 인자 분리로 호스트명 해석 오류(`exit=255`, 원격 패킷 미전송)가 1회 기록되었다. 이후 60초 대기 규약(R7-1)을 지킨 뒤 Python `subprocess.run` 단일 인자 호출로 전환해 후속 SSH/SFTP 연결은 모두 `exit=0`으로 수행되었다.

## 4. 하지 못한 것과 이유

- **본 실행(`full`) 완료 산출물 회수:** 현재 서버 `tmux:s5_exe40`(`exe59_full`)에서 `GPU 5·6·7`로 실행 중이며, 종료 즉시 `D:\AI\cts_step3_local\exe59_m3b\` 및 `STATUS-EXE59-1`로 회수·대조할 예정이다.
- **CPU 탐침·관문 평가(`cc_m3b_q_eval_r4.py`, `cc_m3b_gate_r2.py`) 미수행:** `DECISION-CC-EXE59-GPU-GO-20261115.md` §3 지시에 따라 회수 후 CC가 수행한다.

## 5. 재현 명령

```powershell
# 로컬에서 STATUS-EXE59-0 요약·검증 및 SHA256 목록 재생성
python D:\AI\CTS_file\INBOX\20261115-AG-exe59-STATUS-0-SMOKE\cite_exe59_status0.py
```

```bash
# 서버 스모크 실행 명령 (stage_r3 무수정, 읽기 전용 deps PYTHONPATH 연결)
export PYTHONPATH=/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps
export ST=/home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3
export O=/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_smoke_v2
export UA=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
export UB=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
export UC=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
bash "$ST/cc_m3b_run_r3.sh" smoke
```

## 6. 산출물 SHA256

| 상대 경로 (`INBOX/20261115-AG-exe59-STATUS-0-SMOKE/` 기준) | 크기 (bytes) | SHA256 |
|---|---:|---|
| `AGENTS_snapshot_20261115.md` | 9,729 | `ddbdda11a61ca4145eff8ba453c4f54c6cd4ca83e5d7d59e9d2bd99214f11bb4` |
| `cite_exe59_status0.py` | 16,254 | `6980db6194cd851c8cdd040eaa74646b515dc84bebf6338c6d3668ec492ca7d0` |
| `logs/deps_sha256.txt` | 672 | `22d09559103904c1c85336378091bca434b2cbef1846c17c1b0946435d1b93f2` |
| `logs/server_gpu_probe_exe59_20261115.log` | 2,366 | `35c36988d81a2371cb43d47390afd32eff95936d5f613775f276797e8436a236` |
| `logs/smoke_attempt1_no_pythonpath/c1_s0.log` | 1,201 | `fa4755693e059a7f14777d2881194ea489226645400f2e794a4d5210c227a4a5` |
| `logs/smoke_attempt1_no_pythonpath/e_cut.pt.meta.json` | 1,034 | `3b312490a78d36eea7d1e3f23e1b73781475b028e500641fa9af17724d1614c8` |
| `logs/smoke_attempt1_no_pythonpath/e_full.pt.meta.json` | 1,034 | `a9d11fc03e9c725100be65d15b9a36a71f5ac919e920f7dbdab073e6d4fccd59` |
| `logs/smoke_attempt1_no_pythonpath/enc.log` | 851 | `1bff4bdf5c63648cd0a16c197a06d09d1746f930eb58e61f942dd159d2299245` |
| `logs/smoke_attempt1_no_pythonpath/meta_C1.json` | 397 | `109f68776505f8407483d917ae5e5e778db3dceb29767b07eb0713e6d9044a3d` |
| `logs/smoke_attempt1_no_pythonpath/train_C2.log` | 214 | `04dcf8a47e9ba264d12a60b0e2fa29e821cdc6b4e946eda20604e865f6a20aaf` |
| `logs/smoke_console.log` | 1,696 | `e800b6e3f692b6987c8b348985f0c2f7f7525d4860a789a38f85e4d55f27f5c4` |
| `logs/smoke_v2/SHA256SUMS_out` | 2,437 | `f37fbc0196b2ae8de99a01845d7b7fc1de9f07fd8cecc39862353dd2a8175149` |
| `logs/smoke_v2/c1_s0.log` | 1,207 | `f5973906a2b16c0ef89502c6347d8ba99533ae52105a55da00e66510d146dd54` |
| `logs/smoke_v2/e_cut.pt.meta.json` | 1,034 | `3b312490a78d36eea7d1e3f23e1b73781475b028e500641fa9af17724d1614c8` |
| `logs/smoke_v2/e_full.pt.meta.json` | 1,034 | `a9d11fc03e9c725100be65d15b9a36a71f5ac919e920f7dbdab073e6d4fccd59` |
| `logs/smoke_v2/enc.log` | 857 | `b8c27483211a1d8ee5005b606701f54cd904e70e4b734dd51876114e2fce45e5` |
| `logs/smoke_v2/latents_C2.log` | 757 | `8de9555fee239f56445fa8974fd28cae6329aa3b90c0c2fe867ca11cf3b6a1d7` |
| `logs/smoke_v2/meta_C1.json` | 397 | `109f68776505f8407483d917ae5e5e778db3dceb29767b07eb0713e6d9044a3d` |
| `logs/smoke_v2/meta_C2.json` | 868 | `977efc10d02394b9c2fb46ad77e7f27bccd8eb8a6691ac02ed95a86c886dee4b` |
| `logs/smoke_v2/train_C2.log` | 1,061 | `eaa361523588072d489c1657bbe91db3fe957fb565e16efc88fd282c9a016818` |
| `logs/smoke_v2/train_manifest_C2.json` | 4,049 | `812a96d3d3382e12d96936bf6ef2ed11be1f7c9922b1b2cd95fafec71e1a178d` |
| `logs/smoke_v2_console.log` | 1,624 | `eb445f968bb078d2e003096d535bf5a5c41f089bf9a3778ed7e39db43b2bdb7f` |
| `logs/stage_r3_sha256_verify.log` | 222 | `17067e092c6b5283e8f77717ad9e17064e05d1ac575959bd759676a1ea941409` |
| `smoke_summary.json` | 2,290 | `d25b4c3ea883b259325acc43adffb1286dbd5dab11ee3a32bc11f8aaedb0dc23` |

## 7. 의견(판정 아님)

- 스모크 2문항(`q0014`, `q0029`)에서 답 상자 절단 전후 시퀀스 길이(`572 → 237`, `233 → 227`), `E_cut`·`C1`·`C2` 간 메타 해시 체인, 비유한 텐서 `0`건이 모두 확인되었으며, 현재 진행 중인 `full` 실행이 끝나는 대로 `STATUS-EXE59-1`로 전체 산출물과 SHA256 대조표를 제출하겠다.
