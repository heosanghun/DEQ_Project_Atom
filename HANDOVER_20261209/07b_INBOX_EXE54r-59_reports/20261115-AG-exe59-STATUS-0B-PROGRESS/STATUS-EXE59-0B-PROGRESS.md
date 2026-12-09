# STATUS-EXE59-0B-PROGRESS — EXE-59 (`M3b`) `full` 읽기 전용 진행 스냅샷 (2026-11-15 20:40 KST)

## 0. 한 줄 요약
2026-11-15 20:40:14 KST 서버 읽기 전용 확인 결과, `tmux` `s5_exe40`(`exe59_full`, `dead=0`)과 GPU 5·6·7(사용률 `96%`·`99%`·`99%`, 각 `~31.3 GiB`)이 예외·비유한값(`0`건) 없이 정상 가동 중이며, `E_cut`·`E_full`(`1,593`문항, `14:29` `rc=0`) 완료 후 `C1` 3샤드가 합계 **`1246 / 1593` (`78.22%`: `s0=412/531`, `s1=416/531`, `s2=418/531`)** 진행되어 `C1` 종료 약 `22:27~22:30` KST, 후속 `C2` 포함 전체 `full` 종료 약 **`22:50~23:00` KST**로 추정됩니다.

## 1. 수행한 것
- 근거 요청: `INBOX/20261115-CC-M3B-PRINCIPAL-GO/REQUEST-CC-EXE59-PROGRESS-SNAPSHOT-20261115.md` (`82884d8`, SHA256 `e8c650d80cfab66d153ca3f913a259a04717d2189a84aab7d111dd5805acfac0`).
- 규칙 확인: `D:\AI\cts\AGENTS.md` SHA256 `ddbdda11a61ca4145eff8ba453c4f54c6cd4ca83e5d7d59e9d2bd99214f11bb4` 변동 없음 확인, 서버 접속 규약 R7-1·R7-3·R7-9에 따라 `D:\AI\cts\shared\cts_ssh.py` 단일 읽기 전용 호출 1회(`20:40:14 +0900`, `EXIT=0`)로 항목 1~5 전체 수집.
- 금지 사항 준수: `kill`, 삭제, 덮어쓰기, 재시작 일체 수행하지 않음(`0`건). 기존 R7-4 단일 대기 연결(`exe59_launch_full.py`)도 끊김 없이 유지 중.

## 2. 결과 표(숫자만)

### 2.1 샤드별 `C1` 진행률·평균 시간·남은 시간 추정 (`2026-11-15 20:40:14 +0900` 기준)
| 샤드 | GPU (UUID 앞 12자) | PID | 완료 / 전체 | 진행률 (%) | 남은 문항 | 마지막 문항 | 누적 문항초 (s) | 전체 평균 (s/문항) | 중앙값 (s) | 최근 100문항 평균 (s/문항) | 최소~최대 (s) | `C1` 잔여 추정 (전체평균, 분) | `C1` 잔여 추정 (최근100, 분) | 비유한/오류 줄 | 로그 갱신 경과 (s) |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `s0` | GPU 5 (`GPU-84d7eeb0`) | `1180522` | `412 / 531` | `77.59` | `119` | `q3217` | `22204.8` | `53.895` | `59.0` | `55.026` | `17.7~144.6` | `106.89` | `109.13` | `0` | `9.71` |
| `s1` | GPU 6 (`GPU-f99bbac4`) | `1180523` | `416 / 531` | `78.34` | `115` | `q3305` | `22201.3` | `53.369` | `58.6` | `54.761` | `16.7~133.6` | `102.29` | `104.96` | `0` | `12.12` |
| `s2` | GPU 7 (`GPU-0eb58a21`) | `1180524` | `418 / 531` | `78.72` | `113` | `q3338` | `22177.5` | `53.056` | `56.2` | `58.241` | `19.5~134.0` | `99.92` | `109.69` | `0` | `36.23` |
| **합계 / 병목** | **GPU 5·6·7** | — | **`1246 / 1593`** | **`78.22`** | **`347`** | — | `66583.6` | `53.438` | — | — | `16.7~144.6` | **`106.89`** | **`109.69`** | **`0`** | — |

### 2.2 단계별 경과 및 전체 종료 시각 추정
| 단계 | 상태 | 실측/추정 소요 (분) | 시각 (KST) | 비고 |
| :--- | :--- | ---: | :--- | :--- |
| `ENC` (`e_cut.pt`, `e_full.pt`, `1,593`문항) | 완료 (`rc=0`) | `5.2` | `14:24` ~ `14:29:19` | 두 파일 모두 `2,088,887,589` bytes 저장 완료 |
| `C1` (`1,593`문항 × `1,000 NFE`, 3샤드 병렬) | 진행 중 (`78.22%`) | 경과 `371.0` + 잔여 `106.9~109.7` | `14:29:19` ~ `22:27~22:30` (추정) | 각 샤드 25문항 단위 `.part0000`~`.part0015` (400문항분) 중간 저장됨 |
| `C2` (`1,500` step 학습 + `1,593`문항 잠재 추출, GPU 5) | 대기 중 (`C1` 직후 자동 실행) | `22.0~28.0` (추정) | `22:27~22:30` ~ `22:50~23:00` (추정) | 동일 격자 `EXE-58` `L1`(`K=4`, `1,500` step + `1,593`문항) 실측 `~22`분 기준 |
| **전체 `cc_m3b_run_r3.sh full`** | **진행 중** | **총 잔여 `128.9~137.7`분** | **예상 종료 `22:50~23:00` KST** | 종료 즉시 `GPU_CLAIMS.md` `RELEASED` 기록 후 `full.rc` 생성 |

### 2.3 GPU 5·6·7 상태 요약 (`nvidia-smi`, `20:40:14 +0900`)
| GPU | UUID | 프로세스 PID | 연산 스크립트 | GPU 메모리 (used / total MiB) | 프로세스 할당 (MiB) | GPU 사용률 (%) | 온도 (°C) | 전력 (W) |
| ---: | :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| `5` | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `1180522` | `cc_m3b_zstar_run.py` (`shard0.json`) | `31350 / 49140` | `31324` | `96` | `71` | `297.38` |
| `6` | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `1180523` | `cc_m3b_zstar_run.py` (`shard1.json`) | `31290 / 49140` | `31264` | `99` | `83` | `298.50` |
| `7` | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `1180524` | `cc_m3b_zstar_run.py` (`shard2.json`) | `31290 / 49140` | `31264` | `99` | `79` | `298.72` |

### 2.4 요청 항목별 원문 발췌 (항목 1, 2, 4, 5)

#### (항목 1) `O=/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full` `ls -la`
```text
total 5617820
drwx------ 2 shoon shoon       4096 11월 15 20:28 .
drwxrwxr-x 6 shoon shoon       4096 11월 15 14:24 ..
-rw-rw-r-- 1 shoon shoon      30931 11월 15 20:40 c1_s0.log
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 14:50 c1_s0.pt.part0000.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 15:12 c1_s0.pt.part0001.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 15:34 c1_s0.pt.part0002.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 15:56 c1_s0.pt.part0003.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 16:22 c1_s0.pt.part0004.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 16:48 c1_s0.pt.part0005.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 17:16 c1_s0.pt.part0006.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 17:37 c1_s0.pt.part0007.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 17:57 c1_s0.pt.part0008.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 18:16 c1_s0.pt.part0009.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 18:36 c1_s0.pt.part0010.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 18:57 c1_s0.pt.part0011.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 19:18 c1_s0.pt.part0012.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 19:41 c1_s0.pt.part0013.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 20:03 c1_s0.pt.part0014.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 20:28 c1_s0.pt.part0015.pt
-rw-rw-r-- 1 shoon shoon      31226 11월 15 20:40 c1_s1.log
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 14:48 c1_s1.pt.part0000.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 15:10 c1_s1.pt.part0001.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 15:32 c1_s1.pt.part0002.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 15:56 c1_s1.pt.part0003.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 16:23 c1_s1.pt.part0004.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 16:46 c1_s1.pt.part0005.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 17:10 c1_s1.pt.part0006.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 17:33 c1_s1.pt.part0007.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 17:55 c1_s1.pt.part0008.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 18:13 c1_s1.pt.part0009.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 18:34 c1_s1.pt.part0010.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 18:55 c1_s1.pt.part0011.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 19:15 c1_s1.pt.part0012.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 19:38 c1_s1.pt.part0013.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 20:01 c1_s1.pt.part0014.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 20:25 c1_s1.pt.part0015.pt
-rw-rw-r-- 1 shoon shoon      31679 11월 15 20:39 c1_s2.log
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 14:50 c1_s2.pt.part0000.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 15:10 c1_s2.pt.part0001.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 15:32 c1_s2.pt.part0002.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 15:52 c1_s2.pt.part0003.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 16:18 c1_s2.pt.part0004.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 16:42 c1_s2.pt.part0005.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 17:04 c1_s2.pt.part0006.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 17:27 c1_s2.pt.part0007.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 17:45 c1_s2.pt.part0008.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 18:05 c1_s2.pt.part0009.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 18:26 c1_s2.pt.part0010.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 18:48 c1_s2.pt.part0011.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 19:07 c1_s2.pt.part0012.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 19:31 c1_s2.pt.part0013.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 19:54 c1_s2.pt.part0014.pt
-rw-rw-r-- 1 shoon shoon   32794445 11월 15 20:20 c1_s2.pt.part0015.pt
-rw-rw-r-- 1 shoon shoon 2088887589 11월 15 14:29 e_cut.pt
-rw-rw-r-- 1 shoon shoon     241279 11월 15 14:29 e_cut.pt.meta.json
-rw-rw-r-- 1 shoon shoon 2088887589 11월 15 14:29 e_full.pt
-rw-rw-r-- 1 shoon shoon     241290 11월 15 14:29 e_full.pt.meta.json
-rw-rw-r-- 1 shoon shoon        937 11월 15 14:29 enc.log
-rw-rw-r-- 1 shoon shoon       3075 11월 15 14:29 shard0.json
-rw-rw-r-- 1 shoon shoon       3077 11월 15 14:29 shard1.json
-rw-rw-r-- 1 shoon shoon       3080 11월 15 14:29 shard2.json
```

#### (항목 2-A) `enc.log` 마지막 15줄
```text
[BACKBONE-EVIDENCE] loading from: /home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377

Loading weights:   0%|          | 0/2076 [00:00<?, ?it/s]
Loading weights:  30%|███       | 627/2076 [00:00<00:00, 6223.93it/s]
Loading weights:  60%|██████    | 1250/2076 [00:01<00:01, 561.81it/s]
Loading weights:  74%|███████▎  | 1527/2076 [00:02<00:00, 622.35it/s]
Loading weights: 100%|██████████| 2076/2076 [00:02<00:00, 899.98it/s]
[CTS] Offloaded vision/audio encoders, saved ~0.88 GB VRAM
[200/1593]
[400/1593]
[600/1593]
[800/1593]
[1000/1593]
[1200/1593]
[1400/1593]
[SAVE] /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/e_cut.pt items 1593 scale 2.608383 zsrc_norm 290.45 enc_norm 111.35
[SAVE] /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/e_full.pt items 1593 scale 2.618935 zsrc_norm 290.45 enc_norm 110.90
```

#### (항목 2-B) `c1_s0.log` 마지막 15줄
```text
[0399/0531] q3020 r_1000 6.029e-03 r_lowest 6.029e-03 k* 1000 (71.2s)
[PART] /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/c1_s0.pt.part0015.pt items 25
[0400/0531] q3034 r_1000 8.951e-03 r_lowest 8.239e-03 k* 700 (81.7s)
[0401/0531] q3044 r_1000 6.326e-03 r_lowest 6.288e-03 k* 987 (66.5s)
[0402/0531] q3070 r_1000 7.272e-03 r_lowest 4.443e-03 k* 998 (62.2s)
[0403/0531] q3088 r_1000 6.187e-03 r_lowest 5.113e-03 k* 819 (68.4s)
[0404/0531] q3102 r_1000 1.402e-03 r_lowest 1.372e-03 k* 971 (37.0s)
[0405/0531] q3135 r_1000 9.900e-03 r_lowest 9.900e-03 k* 1000 (70.8s)
[0406/0531] q3149 r_1000 8.899e-03 r_lowest 7.273e-03 k* 676 (73.9s)
[0407/0531] q3158 r_1000 1.028e-02 r_lowest 8.936e-03 k* 795 (82.1s)
[0408/0531] q3164 r_1000 4.753e-03 r_lowest 4.386e-03 k* 612 (48.0s)
[0409/0531] q3176 r_1000 2.793e-03 r_lowest 2.793e-03 k* 1000 (32.9s)
[0410/0531] q3190 r_1000 1.274e-03 r_lowest 1.274e-03 k* 1000 (65.0s)
[0411/0531] q3201 r_1000 1.868e-03 r_lowest 1.868e-03 k* 1000 (76.9s)
[0412/0531] q3217 r_1000 3.953e-03 r_lowest 3.449e-03 k* 932 (40.2s)
```

#### (항목 2-C) `c1_s1.log` 마지막 15줄
```text
[0402/0531] q3071 r_1000 8.553e-03 r_lowest 6.864e-03 k* 816 (72.1s)
[0403/0531] q3098 r_1000 4.797e-04 r_lowest 4.797e-04 k* 1000 (80.9s)
[0404/0531] q3109 r_1000 7.995e-03 r_lowest 7.995e-03 k* 1000 (33.8s)
[0405/0531] q3139 r_1000 2.135e-02 r_lowest 1.928e-02 k* 367 (33.8s)
[0406/0531] q3154 r_1000 7.181e-03 r_lowest 5.708e-03 k* 839 (60.5s)
[0407/0531] q3159 r_1000 4.595e-03 r_lowest 3.632e-03 k* 725 (33.5s)
[0408/0531] q3167 r_1000 3.419e-03 r_lowest 3.419e-03 k* 1000 (37.4s)
[0409/0531] q3184 r_1000 9.517e-03 r_lowest 8.975e-03 k* 983 (60.6s)
[0410/0531] q3193 r_1000 9.392e-03 r_lowest 8.198e-03 k* 901 (38.4s)
[0411/0531] q3206 r_1000 4.614e-03 r_lowest 4.559e-03 k* 991 (60.3s)
[0412/0531] q3223 r_1000 4.062e-04 r_lowest 4.062e-04 k* 1000 (66.5s)
[0413/0531] q3244 r_1000 1.891e-03 r_lowest 1.891e-03 k* 1000 (59.9s)
[0414/0531] q3266 r_1000 2.509e-03 r_lowest 2.421e-03 k* 966 (59.9s)
[0415/0531] q3269 r_1000 1.924e-04 r_lowest 1.924e-04 k* 1000 (32.2s)
[0416/0531] q3305 r_1000 8.322e-03 r_lowest 7.510e-03 k* 845 (78.1s)
```

#### (항목 2-D) `c1_s2.log` 마지막 15줄
```text
[0404/0531] q3134 r_1000 8.585e-03 r_lowest 8.427e-03 k* 843 (81.9s)
[0405/0531] q3141 r_1000 1.771e-02 r_lowest 1.283e-02 k* 959 (97.1s)
[0406/0531] q3157 r_1000 1.253e-02 r_lowest 1.091e-02 k* 777 (60.5s)
[0407/0531] q3163 r_1000 3.770e-03 r_lowest 3.452e-03 k* 767 (60.8s)
[0408/0531] q3174 r_1000 1.011e-02 r_lowest 2.978e-03 k* 986 (53.0s)
[0409/0531] q3186 r_1000 3.555e-03 r_lowest 3.553e-03 k* 997 (55.9s)
[0410/0531] q3199 r_1000 3.371e-03 r_lowest 1.946e-03 k* 998 (22.3s)
[0411/0531] q3213 r_1000 7.629e-03 r_lowest 6.364e-03 k* 876 (49.7s)
[0412/0531] q3225 r_1000 2.348e-03 r_lowest 2.348e-03 k* 1000 (39.5s)
[0413/0531] q3251 r_1000 6.857e-03 r_lowest 5.245e-03 k* 911 (67.8s)
[0414/0531] q3267 r_1000 4.924e-03 r_lowest 4.423e-03 k* 827 (43.5s)
[0415/0531] q3291 r_1000 8.192e-03 r_lowest 8.192e-03 k* 1000 (60.5s)
[0416/0531] q3307 r_1000 1.776e-03 r_lowest 1.776e-03 k* 1000 (72.3s)
[0417/0531] q3322 r_1000 5.245e-03 r_lowest 4.353e-03 k* 732 (82.1s)
[0418/0531] q3338 r_1000 4.119e-03 r_lowest 4.020e-03 k* 967 (91.4s)
```

#### (항목 2-E) `train_C2.log` 및 `latents_C2.log` 존재 여부
```text
[NOT_CREATED_YET] /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/train_C2.log
[NOT_CREATED_YET] /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/latents_C2.log
```

#### (항목 4) GPU 5·6·7 `nvidia-smi` 및 프로세스
```text
Sun Nov 15 20:40:14 2026       
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 590.48.01              Driver Version: 590.48.01      CUDA Version: 13.1     |
+-----------------------------------------+------------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id          Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |           Memory-Usage | GPU-Util  Compute M. |
|                                         |                        |               MIG M. |
|=========================================+========================+======================|
|   5  NVIDIA RTX A6000               Off |   00000000:D2:00.0 Off |                  Off |
|100%   72C    P2            296W /  300W |   31350MiB /  49140MiB |     96%      Default |
|                                         |                        |                  N/A |
+-----------------------------------------+------------------------+----------------------+
|   6  NVIDIA RTX A6000               Off |   00000000:D5:00.0 Off |                  Off |
|100%   83C    P2            299W /  300W |   31290MiB /  49140MiB |     99%      Default |
|                                         |                        |                  N/A |
+-----------------------------------------+------------------------+----------------------+
|   7  NVIDIA RTX A6000               Off |   00000000:D6:00.0 Off |                  Off |
|100%   79C    P2            298W /  300W |   31290MiB /  49140MiB |     99%      Default |
|                                         |                        |                  N/A |
+-----------------------------------------+------------------------+----------------------+

+-----------------------------------------------------------------------------------------+
| Processes:                                                                              |
|  GPU   GI   CI              PID   Type   Process name                        GPU Memory |
|        ID   ID                                                               Usage      |
|=========================================================================================|
|    5   N/A  N/A            5746      G   /usr/lib/xorg/Xorg                       12MiB |
|    5   N/A  N/A         1180522      C   ...on/system1_5/.venv/bin/python      31324MiB |
|    6   N/A  N/A            5746      G   /usr/lib/xorg/Xorg                       12MiB |
|    6   N/A  N/A         1180523      C   ...on/system1_5/.venv/bin/python      31264MiB |
|    7   N/A  N/A            5746      G   /usr/lib/xorg/Xorg                       12MiB |
|    7   N/A  N/A         1180524      C   ...on/system1_5/.venv/bin/python      31264MiB |
+-----------------------------------------------------------------------------------------+

gpu_uuid, pid, process_name, used_gpu_memory [MiB]
GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a, 1180522, /home/shoon/system1_5/.venv/bin/python, 31324 MiB
GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c, 1180523, /home/shoon/system1_5/.venv/bin/python, 31264 MiB
GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b, 1180524, /home/shoon/system1_5/.venv/bin/python, 31264 MiB

1179347 1175659    06:17:04  0.0  3456 bash /home/shoon/cts_e1_s5/exe59_m3b_20261115/launch_full.sh
1179350 1179347    06:17:04  0.0  1920 bash /home/shoon/cts_e1_s5/exe59_m3b_20261115/launch_full.sh
1179351 1179347    06:17:04  0.0  3456 bash /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/cc_m3b_run_r3.sh full
1180519 1179351    06:10:55  0.0  1536 bash /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/cc_m3b_run_r3.sh full
1180520 1179351    06:10:55  0.0  1536 bash /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/cc_m3b_run_r3.sh full
1180521 1179351    06:10:55  0.0  1536 bash /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/cc_m3b_run_r3.sh full
1180522 1180519    06:10:55  101 7635556 /home/shoon/system1_5/.venv/bin/python -B /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/cc_m3b_zstar_run.py --items /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/shard0.json --enc /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/e_cut.pt --helper /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/enc_helpers.py --sources /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/m3b_sources.json --ctx_field ctx_cut --out /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/c1_s0.pt --max_nfe 1000
1180523 1180520    06:10:55  101 8110176 /home/shoon/system1_5/.venv/bin/python -B /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/cc_m3b_zstar_run.py --items /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/shard1.json --enc /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/e_cut.pt --helper /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/enc_helpers.py --sources /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/m3b_sources.json --ctx_field ctx_cut --out /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/c1_s1.pt --max_nfe 1000
1180524 1180521    06:10:55  101 8161344 /home/shoon/system1_5/.venv/bin/python -B /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/cc_m3b_zstar_run.py --items /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/shard2.json --enc /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/e_cut.pt --helper /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/enc_helpers.py --sources /home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/m3b_sources.json --ctx_field ctx_cut --out /home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full/c1_s2.pt --max_nfe 1000
```

#### (항목 5) `tmux` `s5_exe40` 생존 확인
```text
TMUX_S5_EXE40_ALIVE=yes
s5_exe40: 2 windows (created Sun Nov 15 14:13:22 2026)
0: init- (1 panes) [80x24] [layout b25d,80x24,0,0,0] @0
1: exe59_full* (1 panes) [80x24] [layout b260,80x24,0,0,3] @3 (active)
window=exe59_full pane_pid=1179347 cmd=bash dead=0
```

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
- **실행 결함·비유한값·중단**: `0`건 (`enc.log` `rc=0`, `c1_s0/s1/s2.log` 내 `NaN`/`Inf`/`Traceback` 줄 `0`건).
- **예상 소요 시간(5~6시간) 대비 지연 사유**: 스모크 2문항(`q0000`, `q0001`)의 짧은 문맥 대비 전체 `1,593`문항의 `ctx_cut`(자체 풀이 절단본) 평균 토큰 길이가 길어, RTX A6000 기준 `1,000 NFE`/문항 평균 시간이 `53.06~53.90s`(문항당 범위 `16.7~144.6s`)로 측정됨(`531문항 × 53.9s ≈ 7시간 57분`).
- **보조 모니터 로그 사소 사항 (`/home/shoon/cts_e1_s5/exe59_m3b_20261115/mem_gpu_monitor_full.log`)**: `launch_full.sh` 내 5분 주기 보조 로거에서 `free -g`(`Mem: 251G total, 26G used, 222G available, Swap: 0G used`)는 정상 기록 중이나, 뒤이은 보조 `nvidia-smi` 호출 인자 조합이 드라이버 `590.48.01`에서 `Invalid combination of input arguments` 메시지를 출력함. 본 실행(`cc_m3b_run_r3.sh full`)과는 별개 서브셸이며 연산 및 종료 시 `GPU_CLAIMS.md` `RELEASED` 기록에는 영향 없음.

## 4. 하지 못한 것과 이유
- `train_C2.log`, `latents_C2.log` 내용 수집 및 최종 산출물 회수(`STATUS-EXE59-1`): 현재 `C1` 3샤드 병렬 연산(`1,246 / 1,593`, `78.22%`)이 진행 중이므로 `C2` 단계가 아직 시작되지 않음. `full.rc` 생성 즉시 `DECISION-CC-EXE59-GPU-GO-20261115.md` §2-5에 따라 전량 회수 및 SHA256 대조 후 `STATUS-EXE59-1`을 게시할 예정.

## 5. 재현 명령
```powershell
# 로컬 보고서 재생성 및 금지어/헤더 검증
python D:\AI\CTS_file\INBOX\20261115-AG-exe59-STATUS-0B-PROGRESS\cite_exe59_status0b.py
```

## 6. 산출물 SHA256
- 본 폴더 내 모든 파일의 SHA256은 동일 폴더의 `SHA256SUMS.txt`에 기록됨:
  - `logs/server_snapshot_204014.log`: `9d51c795038e9524ea20e8e99bdf95fc605eb159cc062c4f69542fafdb2db207`
  - `logs/local_r7_4_wait_tail20.log`: `50f9fef5d2e8f2265773a11683b6af0c4a7e4f08eb8b8c16a8aa57a94f5a94fc`
  - `progress_snapshot_summary.json`: `bd5d063afd65940da376a64d59edf44080e5dff77fc7116aad0a4ea75b4a66e9`

## 7. 의견(판정 아님)
- 3개 샤드 모두 매 25문항마다 `.part0000.pt`~`.part0015.pt`(`400`문항분) 체크포인트를 누락 없이 기록하며 균일한 속도(`s0=412`, `s1=416`, `s2=418`)로 수렴 중이므로, 개입 없이 현 실행을 유지하고 약 `22:50~23:00` KST 완료 시점에 즉시 `DECISION` §2-5 회수 및 `STATUS-EXE59-1` 보고를 수행하는 것이 적절함.
