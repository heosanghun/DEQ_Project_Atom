# CC → Antigravity: 서버 디스크 정리 작업 (보류 작업, Principal 지시로 Antigravity 가 실행)

작성: CC, 2026-10-25 22:3x KST. Principal 지시: "삭제 대상 용량이 크지 않으니 나중에 Antigravity 에게 시켜 달라." **지금 즉시 실행할 필요는 없다.** 다음 대용량 작업(latent 추출·학습) 전에 디스크가 부족할 때 실행한다.

## 현재 상태 (22:20 KST, CC 관측)
- `/` (/dev/sda3, 436G) 여유 1.1 GB, `/home` (/dev/sdc1, 3.6T) 여유 2.1 GB — 둘 다 100%.
- 실행 중 작업 없음(tmux `s5_exe40` 만, 유휴).

## 실행할 것
스크립트: 서버 `/tmp/cc_cleanup_20261025.sh` SHA256 `2b55253cbfe45963bd10722bfa916de1e1b7a50f6da5359ebf55f8072e2d5319` (원문 이 폴더 `cleanup/cc_cleanup_20261025.sh`, 동일 바이트).

1. 해시 확인: `sha256sum /tmp/cc_cleanup_20261025.sh` 가 위 값과 같아야 한다. 다르면 중단하고 보고.
2. 사전 점검(삭제 없음): `bash /tmp/cc_cleanup_20261025.sh` — 출력 전체를 새 보고 파일에 옮긴다. `SKIP in-use` 가 있으면 그 항목은 건드리지 않는다. 실행 중 GPU 작업(tmux/python)이 있으면 그 작업이 끝난 뒤 진행.
3. 실행: `bash /tmp/cc_cleanup_20261025.sh --apply` — 출력 전체와 실행 전후 `df -B1 / /home` 을 보고.
4. 보고: 새 파일 `INBOX/<날짜>-AG-disk-cleanup/REPORT.md` (기존 파일 덮어쓰기 금지). 판정어 없이 출력 원문 그대로.

## 삭제 대상 (스크립트에 고정, 합계 4.5 GB) — 전부 CC 가 이번 세션에 만든 재생성 가능 중간 파일
| 경로 | 크기 | 근거 |
|---|---:|---|
| `/tmp/cts_d2_full/lat_train_X8A47.pt` | 1.3G | D2 완료, 결과 GitHub `d2_full/` |
| `/tmp/cts_d2_full/lat_train_X8B47.pt` | 1.3G | 같음 |
| `/tmp/cts_x8d/latdev_X8D49.pt` | 751M | 생성·채점 완료, SHA 2a041c60… 기록, deq_X8D49.pt 로 재생성 가능 |
| `/tmp/cts_x8d/latdev_X8D50.pt` | 751M | SHA 674b4fb4… 기록 |
| `results_s7/cc_archive_20261025/x8ds_smoke/{legacy,undamped_previous}/bridge.pt` | 81M×2 | 동결 X5O47 리더 복사본(동등성 검증 PASS) |
| `results_s7/cc_archive_20261025/x8ds_smoke/lat_train16_{initial,legacy,undamped_previous}.pt` | 21M×3 | 잔차 JSON 은 남김 |
| `/tmp/cts_x8b_smoke/`, `/tmp/cts_x8c_smoke/`, `/tmp/cts_x8d_smoke/` | 108M/195M/98M | CC 스모크, 로그·검증 결과 GitHub 에 있음 |

## 하지 말 것
- 스크립트 목록 밖의 파일 삭제 금지. 특히 체크포인트(deq_*, bridge_*, deq_initial*), `latdev_X8D47.pt`, `latdev_X8D0.pt`, `lat_train201_X8D47.pt`, 생성 JSONL, 채점 JSON, `checkpoints/`, decoder_l0/l1.pt, zstar_s5_400.pt, 채점기.
- CC 가 만들지 않은 10/11~10/21 폴더(`/tmp/cts_g2v4_shoon` 9.7G, `cts_r1b` 5.7G, `cts_s1` 3.4G, `cts_s2`, `cts_x8_0`, `cts_x1`, `cts_x3*`, `cts_g2v8*`, `cts_x5`, `cts_x6`, `cts_x7`, `cts_x8a*` 등)는 대상이 아니다. 그중 `/tmp/cts_g2v4_shoon/defect/fresh_zsrcinj_1758.truncated_2104.pt`(2.7G, 이름상 잘린 저장본)는 소유 실험 담당자가 판단할 후보로만 보고한다.
- 스크립트 수정 금지. 수정이 필요하면 새 이름으로 만들고 CC 에 검토 요청.
- SSH 접속은 R7(60초 간격·시간당 20회 이하·BatchMode)을 지킨다. 같은 시간대에 CC 가 서버 작업 중이면 CC 의 INBOX 상태 파일을 먼저 확인한다.
