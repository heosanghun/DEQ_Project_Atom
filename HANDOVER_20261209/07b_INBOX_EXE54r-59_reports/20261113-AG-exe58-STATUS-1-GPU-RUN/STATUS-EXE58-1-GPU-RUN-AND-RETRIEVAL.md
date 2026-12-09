# STATUS-EXE58-1 — EXE-261113-58 (M3a-lite r2) 단계 3~5 서버 GPU 실행 및 산출물 회수 보고 (AG, 2026-11-13)

## 0. 한 줄 요약

`D:\AI\cts\AGENTS.md` 예외 부기(`42bd40d7f13a…`) 및 CC 결정 문서(`6bd897b`, `0b55852`) 확인 후 서버 GPU 5·6·7(UUID 지정)에서 EXE-58 r2(`43eb029`) 단계 3 스모크와 단계 4 본 실행(`L1`, `L0`, `L2` 각 1,500스텝 학습 및 1,593문항 잠재 추출, 비유한 0건, 중단 0건)을 마치고 단계 5 전 산출물을 로컬로 회수하여 서버 원본과 20/20 SHA256 일치를 검증했다(Q 평가·판정 미수행).

## 1. 수행한 것

1. **사전 게이트 및 서버 유휴 GPU 확인 (`shared/cts_ssh.py` 규약 준수):**
   - `D:\AI\cts\AGENTS.md` SHA256이 `42bd40d7f13af1b4493cac958778b491474e17fba373c1d6859409804a95cdf6`(2026-11-13 EXE-58 규칙 1·6 예외 부기 반영본)임을 확인하고, 코덱스 감사 의견(`1ddb4af`)에 따라 바이트 단위 동일 사본 `AGENTS_snapshot_20261113.md`를 본 폴더에 보존했다.
   - 서버 프로브(`logs/server_gpu_probe_exe58_20261113.log`)로 허용 GPU 중 GPU 5(`GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a`), GPU 6(`GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c`), GPU 7(`GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b`) 모두 사용 메모리 19 MiB, 점유 프로세스 0개, `HRM_repro` 프로세스 0개임을 확인했다(GPU 0·2·4 미접촉, 삭제·`kill`·`rm` 0건).
   - `/home/shoon/cts_e1_s5/GPU_CLAIMS.md`에 UUID 명시 `ACTIVE` 3줄을 추가 등록하고 종료 즉시 `RELEASED` 3줄을 추가 기록했다(`logs/gpu_claims_added.txt`).
2. **서버 배치 및 입력 SHA256 대조 (단계 1 서버 측 재확인):**
   - 작업 폴더 `/home/shoon/cts_e1_s5/exe58_m3alite_20261113/`에 r2 정본 `cc_m3alite_train.py`(`0920aebc…`)와 `cc_m3alite_latents.py`(`a217e848…`)를 배치하고, 실행 직전 `enc31.pt`(`576cb980…`), `s7_train_993.json`(`3088a153…`), `p6_item_order.json`(`6c76ddb7…`), `math_train_prompts_5000.jsonl`(`f2cf899a…`, 허용 id 줄만 파싱), `m1_final_frozen.pt`(`f2119bbe…`) 7개 SHA256 일치를 기계적으로 검증했다.
   - 서버 재부팅으로 `/tmp/cts_x_stage`가 비워진 상태였으므로 `/home/shoon/cts_e1_s5/scripts/`의 읽기 전용 의존 모듈 사본을 `deps/`에 두고 `PYTHONPATH`에 추가했으며, r2 스크립트 두 파일은 1바이트도 수정하지 않았다.
3. **단계 3 스모크 (`--max_items 8 --max_steps 5` 학습 + `--max_items 5` 잠재 추출):**
   - `L1`(GPU 5), `L0`(GPU 6), `L2`(GPU 7) 병렬 스모크 실행 후 `verify_smoke_gate.py`로 손실·잔차 유한성, `trainable_keys` 436개 일치, 체크포인트·잠재 텐서 저장·로드 및 `meta` SHA 연결을 확인했다(`smoke_verification_summary.json`, `all_ok: true`, 비유한 0건).
4. **단계 4 본 실행 (시드 2047, 1,500스텝 `batch_size=4` 학습 + `train993 ∪ dev600` 1,593문항 잠재 추출):**
   - 5분 주기 메모리·GPU 모니터(`logs/mem_gpu_monitor.log`)와 단일 연결 대기 규약(R7-4, `logs/server_wait_full_exe58_20261113.log`) 아래 3개 조건을 병렬 완주했다.
5. **단계 5 산출물 회수 및 무결성 검증:**
   - CC 결정 문서(`6bd897b` §3)에 따라 대용량 `.pt` 6개(`deq_state_L0/L1/L2.pt`, `latents_L0/L1/L2.pt`)는 Git 밖 로컬 경로 `D:\AI\cts_step3_local\exe58_m3alite\`에 회수하고, `manifest_Lx.json`, `meta_Lx.json`, `run_rc_Lx.json`, 스모크 JSON, 실행 로그 일체, `GPU_CLAIMS` 기록은 본 폴더(`INBOX/20261113-AG-exe58-STATUS-1-GPU-RUN/`)에 회수했다.
   - `cite_exe58_status1_v2.py`로 서버 `SERVER_SHA256SUMS.txt` 20개 항목 전수 로컬 SHA256 일치(20/20) 및 `meta_Lx.json` 내부 `deq_state_sha256`·`out_sha256` 체인 일치를 확인했다(초안 `cite_exe58_status1.py`는 커밋 전 검수에서 §7 헤더 인덱스 오프셋이 발견되어 원문 그대로 보존하고 `cite_exe58_status1_v2.py`로 본 보고서를 생성함).

## 2. 결과 표(숫자만)

### 2.1 단계 3 스모크 요약 (`max_items=8, max_steps=5`, 잠재 `max_items=5`)

| 조건 | GPU (UUID 앞 12자) | K | aux_weight | n_items_trained | n_updates | latents n_items | n_trainable_keys | 비유한(학습/추출) | smoke r_last 중앙값 | smoke r_last 최대 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L1 | GPU 5 (`GPU-84d7eeb0`) | 4 | 1.0 | 8 | 5 | 5 | 436 | 0 / 0 | 0.062590 | 0.064584 |
| L0 | GPU 6 (`GPU-f99bbac4`) | 4 | 0.0 | 8 | 5 | 5 | 436 | 0 / 0 | 0.062257 | 0.064808 |
| L2 | GPU 7 (`GPU-0eb58a21`) | 1 | 1.0 | 8 | 5 | 5 | 436 | 0 / 0 | 0.090581 | 0.093728 |

### 2.2 단계 4 본 실행 — 학습 마지막 200스텝 평균 및 데이터·경과 시간 (`seed=2047, steps=1500, batch_size=4`)

| 조건 | K | aux_weight | 학습 문항 / 제외(`no_gold` / `no_memo`) | `s_e` | `deq_trainable_weights` (`keys`) | 마지막 200스텝 `loss` 평균 | 마지막 200스텝 `aux` 평균 | 마지막 200스텝 `l_fp` 평균 | 마지막 200스텝 `res_last` 평균 | 학습 루프 `elapsed_s` | 벽시계(학습 / 추출 / 합계, 초) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L1 | 4 | 1.0 | 992 / 1 / 0 | 290.446930 | 3,980,801 (436) | 0.583089 | 0.582639 | 0.004506 | 0.066828 | 1106.4 | 1157 / 145 / 1302 |
| L0 | 4 | 0.0 | 992 / 1 / 0 | 290.446930 | 3,980,801 (436) | 0.000076 | 0.000000 | 0.000764 | 0.027498 | 1108.3 | 1156 / 147 / 1303 |
| L2 | 1 | 1.0 | 992 / 1 / 0 | 290.446930 | 3,980,801 (436) | 0.597483 | 0.596567 | 0.009165 | 0.095434 | 311.0 | 361 / 65 / 426 |

### 2.3 단계 4 본 실행 — 잔차 `r_K` 중앙값·최대 및 비유한 수

| 조건 | K | 추출 문항 수 (`train993 ∪ dev600`) | 추출 `r_K` 중앙값 (`meta.r_last_median`) | 추출 `r_K` 최대 (`meta.r_last_max`) | 추출 `r_K` 최소 / 평균 | 학습 1,500스텝 `res_last` 중앙값 / 최대 | 학습 마지막 200스텝 `res_last` 중앙값 / 최대 | 비유한 수 (학습 스텝 / 추출 문항) | 중단 횟수 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L1 | 4 | 1593 | 0.067225 | 0.085791 | 0.053827 / 0.067178 | 0.064554 / 0.079576 | 0.067087 / 0.075551 | 0 / 0 | 0 |
| L0 | 4 | 1593 | 0.027022 | 0.034187 | 0.024367 / 0.027349 | 0.029008 / 0.071905 | 0.027070 / 0.038534 | 0 / 0 | 0 |
| L2 | 1 | 1593 | 0.095087 | 0.119265 | 0.071950 / 0.095763 | 0.091318 / 0.114516 | 0.094333 / 0.114516 | 0 / 0 | 0 |

### 2.4 `GPU_CLAIMS.md` 등록·해제 원문 (`logs/gpu_claims_added.txt`)

```text
| 2026-11-13T16:42:06+09:00 | AG | EXE-261113-58 (M3a-lite r2) | GPU 5 (GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a) | L1 (K=4, aux=1.0, seed=2047) smoke+1500st+1593lat | tmux:s5_exe40 | ACTIVE |
| 2026-11-13T16:42:06+09:00 | AG | EXE-261113-58 (M3a-lite r2) | GPU 6 (GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c) | L0 (K=4, aux=0.0, seed=2047) smoke+1500st+1593lat | tmux:s5_exe40 | ACTIVE |
| 2026-11-13T16:42:06+09:00 | AG | EXE-261113-58 (M3a-lite r2) | GPU 7 (GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b) | L2 (K=1, aux=1.0, seed=2047) smoke+1500st+1593lat | tmux:s5_exe40 | ACTIVE |
| 2026-11-13T17:06:09+09:00 | AG | EXE-261113-58 (M3a-lite r2) | GPU 5 (GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a) | L1 completed (rc=0) | tmux:s5_exe40 | RELEASED |
| 2026-11-13T17:06:09+09:00 | AG | EXE-261113-58 (M3a-lite r2) | GPU 6 (GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c) | L0 completed (rc=0) | tmux:s5_exe40 | RELEASED |
| 2026-11-13T17:06:09+09:00 | AG | EXE-261113-58 (M3a-lite r2) | GPU 7 (GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b) | L2 completed (rc=0) | tmux:s5_exe40 | RELEASED |
```

### 2.5 중단 기록 (원문 그대로)

- 중단·재시작·예외 발생 건수: **0건** (`logs/master_exe58.log`, `train_L0/L1/L2.log`, `latents_L0/L1/L2.log` 전수 스캔 결과 `Traceback`/`RuntimeError`/`OOM`/`SIGTERM`/`[FATAL]` 0건; `rc_train=0`, `rc_latents=0` 3조건 모두 단일 실행 완주).

### 2.6 CC 단계 4(`cc_m3alite_q_eval.py`) 입력용 로컬 절대경로

| 조건 | `<latents.pt>` 로컬 절대경로 | `<meta.json>` 로컬 절대경로 | `<deq_state.pt>` 로컬 절대경로 |
|---|---|---|---|
| L1 | `D:\AI\cts_step3_local\exe58_m3alite\latents_L1.pt` | `D:\AI\CTS_file\INBOX\20261113-AG-exe58-STATUS-1-GPU-RUN\meta_L1.json` | `D:\AI\cts_step3_local\exe58_m3alite\deq_state_L1.pt` |
| L0 | `D:\AI\cts_step3_local\exe58_m3alite\latents_L0.pt` | `D:\AI\CTS_file\INBOX\20261113-AG-exe58-STATUS-1-GPU-RUN\meta_L0.json` | `D:\AI\cts_step3_local\exe58_m3alite\deq_state_L0.pt` |
| L2 | `D:\AI\cts_step3_local\exe58_m3alite\latents_L2.pt` | `D:\AI\CTS_file\INBOX\20261113-AG-exe58-STATUS-1-GPU-RUN\meta_L2.json` | `D:\AI\cts_step3_local\exe58_m3alite\deq_state_L2.pt` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)

- **코드·수치·해시 불일치 없음 (0건):** 서버 `SERVER_SHA256SUMS.txt` 20개 파일과 로컬 회수본 간 SHA256 불일치 0건, `meta_Lx.json` 내부 `deq_state_sha256`·`out_sha256` 불일치 0건, 학습·추출 비유한 값 0건.
- **환경 메모 (결함 아님, 재현 조건 기록):** `cc_m3alite_train.py` 21~24행은 `/home/shoon/cts_e1_s5/scripts` 등을 `sys.path`에 추가하고 `g2v9_train`을 import하며, `scripts/g2v9_train.py`는 과거 `/tmp/cts_x_stage` 경로의 `g2v9_xattn` 등을 참조한다. 서버가 3일 전 재부팅되면서 `/tmp/cts_x_stage`가 비워져 있었으므로 `/home/shoon/cts_e1_s5/scripts/`의 정본 모듈 5개(`g2v9_xattn.py`, `g2v9_train.py`, `g2v10_train.py`, `g2v3_m3_eval_latents_v2.py`, `g2v3_m3_full_train.py`) 읽기 전용 사본을 작업 폴더 `deps/`에 두고 `PYTHONPATH`로 연결해 r2 스크립트 무수정 상태로 실행했다.
- **보조 인용 스크립트 초안 보존:** `cite_exe58_status1.py` 288행의 리스트 인덱스(`md_lines[-5]`)가 `## 7. 의견(판정 아님)` 제목 줄을 덮어쓴 것을 커밋 전 검수에서 확인하여, 기존 파일을 고치지 않고 `cite_exe58_status1_v2.py`에서 수정·검증(`REQUIRED_HEADERS` 8개 어설션 추가)했다.

## 4. 하지 못한 것과 이유

- **관문 `Q` 평가(`cc_m3alite_q_eval.py`) 및 조건 간 직접 대비(`cc_m3alite_compare.py`) 미수행:** `EXE-261113-58` §3 마지막 줄("AG는 Q 평가와 판정을 하지 않는다") 및 `DECISION-CC-EXE58-STAGE0-ACCEPT-GPU-GO-20261113.md`(`6bd897b`) §3 지시에 따라 수행하지 않았다.
- **대용량 `.pt` 6개 파일(총 약 3.16 GB) Git 미커밋:** `DECISION`(`6bd897b`) §3 지시에 따라 `D:\AI\cts_step3_local\exe58_m3alite\`에 원본을 보존하고 본 폴더에는 `LOCAL_PT_SHA256SUMS.txt`, `SERVER_SHA256SUMS.txt`, `meta_Lx.json`으로 해시와 절대경로만 커밋했다.

## 5. 재현 명령

```powershell
# 1. 로컬 회수본 SHA256 20/20 대조 및 요약 JSON·보고서 재생성 (순수 Python 표준 라이브러리)
python D:\AI\CTS_file\INBOX\20261113-AG-exe58-STATUS-1-GPU-RUN\cite_exe58_status1_v2.py

# 2. CC 전용 다음 단계 참고 명령 (AG는 실행하지 않음)
# python D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\exe58_m3alite\cc_m3alite_q_eval.py L1 D:\AI\cts_step3_local\exe58_m3alite\latents_L1.pt D:\AI\CTS_file\INBOX\20261113-AG-exe58-STATUS-1-GPU-RUN\meta_L1.json <out_dir>
# python D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\exe58_m3alite\cc_m3alite_q_eval.py L0 D:\AI\cts_step3_local\exe58_m3alite\latents_L0.pt D:\AI\CTS_file\INBOX\20261113-AG-exe58-STATUS-1-GPU-RUN\meta_L0.json <out_dir>
# python D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\exe58_m3alite\cc_m3alite_q_eval.py L2 D:\AI\cts_step3_local\exe58_m3alite\latents_L2.pt D:\AI\CTS_file\INBOX\20261113-AG-exe58-STATUS-1-GPU-RUN\meta_L2.json <out_dir>
```

## 6. 산출물 SHA256

| 위치 구분 | 파일 경로 | 크기 (bytes) | SHA256 | 서버 원본 일치 |
|---|---|---:|---|---|
| Git 밖 로컬(`.pt`) | `D:\AI\cts_step3_local\exe58_m3alite\deq_state_L1.pt` | 34,928,575 | `9bcbbeded36fa44658598dee1d97709216a3562d1f8f05a516e65f7c57822fd0` | 일치 (`SERVER_SHA256SUMS`) |
| Git 밖 로컬(`.pt`) | `D:\AI\cts_step3_local\exe58_m3alite\latents_L1.pt` | 1,044,464,795 | `7cfbded8e1fdf6904f71bbc0ef691162a56caf93c2b2c5e5daa21bddf7a716ce` | 일치 (`SERVER_SHA256SUMS`) |
| Git 밖 로컬(`.pt`) | `D:\AI\cts_step3_local\exe58_m3alite\deq_state_L0.pt` | 8,703,225 | `53fd3404959fab76f412d9714a832fad9417df070086a636683282d27d1932b8` | 일치 (`SERVER_SHA256SUMS`) |
| Git 밖 로컬(`.pt`) | `D:\AI\cts_step3_local\exe58_m3alite\latents_L0.pt` | 1,044,464,795 | `c45aaf5fdf517b23bd2f2e748cb2c1f4f974dc7085ec5f51f1b8fc68e24eedcc` | 일치 (`SERVER_SHA256SUMS`) |
| Git 밖 로컬(`.pt`) | `D:\AI\cts_step3_local\exe58_m3alite\deq_state_L2.pt` | 34,928,575 | `ec2d9c761c6b6100e60d3e43b6139dcc0de0c44721f35d2be41e7881b2ceb728` | 일치 (`SERVER_SHA256SUMS`) |
| Git 밖 로컬(`.pt`) | `D:\AI\cts_step3_local\exe58_m3alite\latents_L2.pt` | 1,044,464,795 | `4413451c4115d9b8ff486feb3275e6405a0a21fa6531936d8b0bfa258555a8cc` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `manifest_L1.json` | 232,285 | `dba4e59664fdcad056ba336bd276285387c981b783e833927b4342b37c697abc` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `meta_L1.json` | 110,050 | `5e170a530ae927078ee3ba0fa6d7f458a6afc207943494764dc1c7ff16cf1bec` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `run_rc_L1.json` | 108 | `ac6b9b5c5b4c87d15c71b69e5df7a518d923ad24f5ac7ee1addacc85bcc77306` | 로컬 생성/로그 |
| STATUS-1 폴더 | `manifest_L0.json` | 216,398 | `5187117709ddc56a7b7f8a27111dd0fa859ecd8207055a2a594ec8dee8d6d33d` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `meta_L0.json` | 111,157 | `84405ef92f18614ac0f699a922464b580d14563c44dc540fe1d99ac544f76174` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `run_rc_L0.json` | 108 | `15a2098be1c23baf31acc0883994fc05df33d7c0861fd946ce72c6fa23ab5964` | 로컬 생성/로그 |
| STATUS-1 폴더 | `manifest_L2.json` | 231,679 | `898d4f17cc060ac54c25afa34fc01e82bc395818194d89be0e096e7a7b46fa76` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `meta_L2.json` | 109,933 | `d579ff21986d94ab2d4315d57b32609f412a25c4d2418c16e1c6c1ddb89d3e29` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `run_rc_L2.json` | 105 | `731a3bafd7d3b4077f01a6d260cd189f74e9c84b056d709cd6dcdfb85b26e533` | 로컬 생성/로그 |
| STATUS-1 폴더 | `smoke_verification_summary.json` | 1,174 | `1f5a5f568ac65ef224b49f3ebeda167b5513eb866057721598ac4005ff71f679` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `SERVER_SHA256SUMS.txt` | 2,626 | `176a731b4b443273127f25d9f9e3c203294b5bb2c3258310d248067bea449dd0` | 로컬 생성/로그 |
| STATUS-1 폴더 | `LOCAL_PT_SHA256SUMS.txt` | 708 | `23e7f11f113fce464b9477d0ed72a8385361527c65a988f2cf881bdc16297eff` | 로컬 생성/로그 |
| STATUS-1 폴더 | `AGENTS_snapshot_20261113.md` | 8,408 | `42bd40d7f13af1b4493cac958778b491474e17fba373c1d6859409804a95cdf6` | 로컬 생성/로그 |
| STATUS-1 폴더 | `logs/master_exe58.log` | 6,478 | `1bb56233461208a0587d8a91a36258b6e2af3b2429c9f934f7a17254ceb215dc` | 로컬 생성/로그 |
| STATUS-1 폴더 | `logs/train_L1.log` | 5,328 | `6e1fb7c388e975f2aabe6651608f6040a4b5c83a3499f276fd798998488374ed` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `logs/latents_L1.log` | 1,285 | `9ed4c6119ee674c1e1cad1d330ec59e4b8cc24e0e6018e75eabb9bbe59ceef9b` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `logs/train_L0.log` | 5,322 | `b48896ba1a1bda1922aa2896a8c4e11f6eb56d3657635be44ad8dc07fbc36115` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `logs/latents_L0.log` | 1,367 | `9692d922cd4aa9c557863d1586ddcbcb94cbd6b7670912152fd8baf1cbebc534` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `logs/train_L2.log` | 5,226 | `c3e0b2cd14a88aaa8149ede27a7b960d70d52ea200c8a8005d0e369b01746614` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `logs/latents_L2.log` | 1,367 | `b021348cdc13ce613bc47265a851a1363d9a0d97f356e84edef630d7d6fb7f48` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `logs/mem_gpu_monitor.log` | 3,821 | `5a3b890d70dfa5a524de3a6702756abc09b11fc10ce4b30355a7c2417794bf72` | 로컬 생성/로그 |
| STATUS-1 폴더 | `logs/gpu_claims_added.txt` | 1,074 | `53cf1421435bb5c2aab26cef1684f7ee44fd2f583f1abedd390524c4028c39be` | 일치 (`SERVER_SHA256SUMS`) |
| STATUS-1 폴더 | `logs/GPU_CLAIMS_server_snapshot.md` | 1,074 | `53cf1421435bb5c2aab26cef1684f7ee44fd2f583f1abedd390524c4028c39be` | 로컬 생성/로그 |
| STATUS-1 폴더 | `logs/server_gpu_probe_exe58_20261113.log` | 8,292 | `d946a6ac14ecef3ffdcd204466e5a5275969aeabe17d3cf2ecc09b6388852a1d` | 로컬 생성/로그 |
| STATUS-1 폴더 | `logs/server_launch_and_smoke_exe58_20261113.log` | 5,393 | `dba1a8da4ef3a7e5a5e134b8087ed55e438e748ff71f5ffe0fbb3593a13d9111` | 로컬 생성/로그 |
| STATUS-1 폴더 | `logs/server_wait_full_exe58_20261113.log` | 16,973 | `2a7ce8aa38ec8ba4855dfdbd042c6f70c35d491fb4c2dd0ac480f0af1da87c0e` | 로컬 생성/로그 |
| STATUS-1 폴더 | `logs/sftp_download_exe58_20261113.log` | 9,918 | `b650687cd6549dc4733abc47ae6e16cfe47de2ede3848152ef67b3565f8a1e55` | 로컬 생성/로그 |
| STATUS-1 폴더 | `scripts_used/ag_exe58_m3alite_run.sh` | 8,779 | `974fac66d59d31f009e009ecf9740b1cb10b7d714495486939a3ee2e38f7756b` | 로컬 생성/로그 |
| STATUS-1 폴더 | `scripts_used/verify_smoke_gate.py` | 3,402 | `ae2fb0c466131e46e25d7585d719bf6950550c5e1e33a1a4714318161b137c71` | 로컬 생성/로그 |
| STATUS-1 폴더 | `cite_exe58_status1.py` | 28,941 | `486641d41698480928280888021df5eda15a1f9aa1a83da6f0f46c717cd94a7d` | 로컬 생성/로그 |
| STATUS-1 폴더 | `cite_exe58_status1_v2.py` | 28,747 | `68361c51bcbe64a8d4b8d7eeb8467cb3b39020161ae213e6ccc00410b017d5f2` | 로컬 생성/로그 |
| STATUS-1 폴더 | `status1_metrics_summary.json` | 16,088 | `65803091984a93fd7d2cc9190aa82b285fd70f531c2d93c63e289f21e1d667e5` | 로컬 생성/로그 |

> 본 보고서(`STATUS-EXE58-1-GPU-RUN-AND-RETRIEVAL.md`) 자체를 포함한 폴더 내 전 파일의 SHA256은 같은 폴더의 `SHA256SUMS.txt`에 기록되어 있다.

## 7. 의견(판정 아님)

1. **학습 손실·고정점 잔차 관찰 (판정 아님):** 마지막 200스텝 평균 기준 `L1`(`K=4, aux=1.0`)은 `loss=0.583089`, `aux=0.582639`, `l_fp=0.004506`(1,593문항 추출 `r_K` 중앙값 `0.067225`, 최대 `0.085791`), `L0`(`K=4, aux=0.0`)는 `loss=0.000076`, `aux=0.000000`, `l_fp=0.000764`(추출 `r_K` 중앙값 `0.027022`, 최대 `0.034187`), `L2`(`K=1, aux=1.0`)는 `loss=0.597483`, `aux=0.596567`, `l_fp=0.009165`(추출 `r_K` 중앙값 `0.095087`, 최대 `0.119265`)로 기록되었다. 세 조건의 `latents_Lx.pt` SHA256이 모두 서로 다르고 `meta_Lx.json`의 검증 항목(`n_items == 1593`, `n_nonfinite == 0`, `out_sha256` 일치)이 확인되어 CC의 `cc_m3alite_q_eval.py` 실행 준비가 완료되었다.
2. **`AGENTS.md` 스냅샷 동봉:** 코덱스 감사 문서(`1ddb4af`)에서 지적한 바이트 대조 가능성을 보완하기 위해 현재 `D:\AI\cts\AGENTS.md`(`42bd40d7…`) 원문 사본을 `AGENTS_snapshot_20261113.md`로 함께 커밋했다.
