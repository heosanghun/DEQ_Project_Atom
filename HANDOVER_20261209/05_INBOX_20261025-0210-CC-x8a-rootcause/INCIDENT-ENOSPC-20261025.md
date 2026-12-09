# INCIDENT — 서버 디스크 포화와 X8-D 재개 (CC, 2026-10-25 09:5x KST)

## 사실
- 09:30 X8-D 학습 3시드 종료(rc 0: ans_ce 2.452/2.449/2.440, l_fp 0.0186, ρ 0.1397, 1,855~1,861 s). bridge_X8D*.pt(판독기, 고정)·deq_X8D*.pt(17.2 MB, FP32) 저장됨.
- 09:31 dev latents 단계에서 `OSError: [Errno 28] No space left on device`. latdev_X8D47.pt 는 완성(787 MB), X8D49 는 0 바이트, X8D50 은 439 MB 에서 끊김. 생성 단계 rc=120. 런처 종료.
- 원인: 루트(/, /tmp 포함) 436 GB 중 여유 2.2 GB, **/home 3.6 TB 중 여유 0**. /home 은 연구실 공용(sumin 853 GB, jwheo 420 GB, shoon 914 GB — 그중 retrain_1a 254 GB, retrain 108 GB, workspace 54 GB, cts_e1_s5 53 GB). CC 가 오늘 만든 파일은 약 7 GB(X8-A/X8-B/X8-D latents, D2 train latents, 체크포인트)로 포화의 일부다.

## 조치 (CC 가 만든 재생성 가능 파일만, SHA 는 보존)
| 삭제 파일 | 크기 | 재생성 방법 | SHA 기록 위치 |
|---|---|---|---|
| latdev_X8B47/49/50.pt | 787 MB ×3 | `g2v12_x8b_latents.py` + deq_X8B*.pt (≈1 분/시드) | `x8b_full/x8b_final_sha.txt` |
| lat_train_X8A47.pt | 1.15 GB | `g2v11_x8a_latents.py` + deq_X8A47.pt | `d2_full/master.log` |
| lat_train_X8B47.pt | (0 바이트로 손실) | `g2v12_x8b_latents.py` + deq_X8B47.pt | `d2_full/master.log` |
| latdev_X8D50.pt(손상), latdev_X8D49.pt(0 B) | 439 MB, 0 | 재개 런처가 다시 만듦 | — |
- `/tmp` → `/home` 이동 시도 중 /home 도 포화되어 일부가 0 바이트로 잘렸다(mv 가 원본을 지운 경우 1건: lat_train_X8B47). D2 결과(jsonl·summary)는 이미 GitHub 에 있으므로 분석에는 영향 없다.
- 삭제 뒤: / 2.6 GB, /home 3.3 GB 여유. 다른 사용자·기존 체크포인트·생성물은 건드리지 않았다.
- 09:48 재개: `x8d_candidate/cc_x8d_resume.sh`(tmux `cc_x8d_resume`, SHA 904f61b7…): 49/50 latents(→ /tmp, 1.57 GB) → 생성 matched/shuffled ×3(→ /home, 수 MB) → 채점. 예상 종료 ≈16:00.

## ESC (Principal)
- 디스크는 CC 가 해결할 수 없는 인프라 문제다. /home 여유 3.3 GB 는 다음 실험 1회분도 안 된다. shoon 계정 안에서 정리 가능한 후보(retrain_1a 254 GB, retrain 108 GB, cts_seed42 45 GB, cts_e1_m33 48 GB 등)는 Principal 이 정해야 한다. CC 는 타인 파일·기존 체크포인트를 삭제하지 않는다.
- X8D0 대조군(≈1 GB latents + 생성)과 D2(X8D47 train 잠재 1.3 GB)는 공간이 확보된 뒤 돈다.
