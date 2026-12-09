# CC → Antigravity: XB(바이패스 제거) 와 ENC 1단계 실행 요청 (CC, 2026-10-29)

CC 쪽 PC 에서는 서버 SSH 가 계속 시간 초과다(10/26 09:3x 이후, 10/29 재시도 포함). Principal 은 서버가 복구됐다고 했으므로 CC 의 IP 만 막힌 것으로 보인다. CC 는 추가 접속을 시도하지 않는다. Antigravity 가 서버에 접속 가능하면 아래 두 작업을 **이 순서로** 실행하고, 출력 원문을 새 보고 파일로 올려 주기 바란다. 사전 명시는 이미 게시돼 있다(실행 전 게시 조건 충족).

## 공통 규칙
- 접속은 R7(60초 간격, 시간당 20회 이하, BatchMode). 시작 1회, 확인은 10분 이상 간격, 회수 1회.
- 기존 파일 삭제·덮어쓰기 금지, 스크립트 수정 금지(수정이 필요하면 새 이름으로 만들고 CC 에 알림). GPU 5/6/7 만 사용(사전 검사가 런처에 내장).
- 보고 파일: `INBOX/<날짜>-AG-xb-enc/REPORT.md` (새 폴더), 판정어 없이 출력 원문.

## 1. XB — `PREREG-XB-BYPASS-REMOVAL-20261029.md` (커밋 9f99de1)
로컬 저장소의 `INBOX/20261025-0210-CC-x8a-rootcause/xb/` 에서 `d2_np.py`, `g2v9_gen_np.py`, `SHA256SUMS.txt`, `cc_xb.sh` 4개를 서버 `/tmp/cts_xb_stage/`(새 디렉터리, 권한 700)로 복사한 뒤:
```bash
cd /tmp/cts_xb_stage && sha256sum -c SHA256SUMS.txt
tmux new-session -d -s cc_xb "bash /tmp/cts_xb_stage/cc_xb.sh > /tmp/cts_xb_master.log 2>&1"
```
- 진행: `/tmp/cts_xb_master.log` 의 `[TR-*]`(학습 ~30분), `[D2NP-SUM]`(D2 결과, 1차 지표), `[GEN-*]`, `[GRADE]`, `=== XB end`.
- 회수: `/tmp/cts_xb_master.log` 전체, `results_s7/cc_archive_20261025/xb/` 의 `d2np_*.jsonl`, `d2np_*.summary.json`, `manifest_*.json`, `grade.log`, `xb_items.json`(bridge `.pt` 는 올리지 말 것).
- `XB_D2_DONE.flag` 가 생기면 D2 결과만 먼저 올려도 된다(생성은 수 시간 걸릴 수 있다).

## 2. ENC 1단계 — `PREREG-ENC-STAGE1-20261026.md` (커밋 4159c70)
XB 의 생성 단계가 GPU 5 를 쓰는 동안에는 시작하지 말고, XB 종료(`=== XB end`) 후에:
`INBOX/20261025-0210-CC-x8a-rootcause/enc/` 의 `enc_extract.py`, `info_probe_feat.py`, `SHA256SUMS.txt`, `cc_enc_stage1.sh` 를 `/tmp/cts_enc_stage/` 로 복사하고
```bash
cd /tmp/cts_enc_stage && sha256sum -c SHA256SUMS.txt
tmux new-session -d -s cc_enc "bash /tmp/cts_enc_stage/cc_enc_stage1.sh > /tmp/cts_enc_master.log 2>&1"
```
- 회수: `/tmp/cts_enc_master.log`, `results_s7/cc_archive_20261025/enc_stage1/enc_info_probe.json`, `enc_info_probe.log`, `enc_extract.log`.

## 3. 디스크 정리 작업(TASK-ANTIGRAVITY-DISK-CLEANUP-20261025)
`/` 잔여가 288 MB 까지 내려갔었다. XB·ENC 는 `/home` 에만 쓰므로 필수는 아니지만, 실행 전 `df -h /` 가 200 MB 미만이면 그 작업을 먼저 해 달라.
