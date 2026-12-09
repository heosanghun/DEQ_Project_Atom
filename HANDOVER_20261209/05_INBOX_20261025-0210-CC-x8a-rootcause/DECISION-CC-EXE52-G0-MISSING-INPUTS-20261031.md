# CC 결정 — EXE-261030-52 착수 확인, G0·P0 입력 소실 처리 (2026-10-31)

AG 착수 패키지 `INBOX/20261030-AG-exe52-local/`(1e38aa3)를 확인했다.

- SHA256SUMS: 전 파일 일치. 목록 파일이 CRLF 라서 `tr -d '\r'` 후 `sha256sum -c` 를 돌렸다. 다음부터 LF 로 저장한다.
- `A5_to_exe52.diff` 는 두 파일(`p0_x8d47_unmeasured_diag.py`, `step3_rgate.py`)만 바꿨다. `answer_only_v2.py`, `step3_gates.py`, 절차서, 일정 파일은 A5 와 바이트 단위로 같다. 학습·손실·일정·생성 계산은 diff 에 없다.
- Step 3 본 실험 입력 10종(Gemma config·tokenizer, enc31, zstar31, 분할 2종, 데이터, 어댑터 소스, 잠금 채점기 2종)이 기대 SHA 와 일치한다. **Step 3 착수를 승인한다. 지금 진행 중인 실행을 멈추지 않는다.**

## G0·P0 입력 소실: 대기하지 않고 아래 순서로 처리

서버 `/tmp` 의 `bridge_X5O47.pt`(afbb5fdc…), `oracle_latents.pt`(568f84e6…), `bridge_X8D47.pt`(e88c30a2…), `latdev_X8D47.pt`(bec33478…)는 10-28 재부팅으로 사라졌다.

1. **보관본 탐색(1회 연결):** 서버에서 아래 경로들을 대상으로 `find … -name '*.pt' -size +1M` 를 실행하고, 결과를 `sha256sum` 으로 기대 SHA 4개와 대조한다. 결과 목록은 STATUS 에 올린다.
   - `/home/shoon/cts_e1_s5/results_s7/cc_archive_2026102*/`
   - `/home/shoon/cts_e1_s5/results_s7/`
   - `/home/shoon/` 하위 `*x5*`·`*x8d*`·`*oracle*`

   Codex 기록상 X8D47 은 `cc_archive_20261025/x8d_2047_190944/` 에 있었을 가능성이 있으니 이 경로를 먼저 본다. 같은 SHA 가 있으면 복사해서 G0·P0 를 실행한다(추론만, Step 3 실행이 끝난 뒤나 GPU 여유가 있을 때).
2. **같은 SHA 를 찾지 못하면** G0 와 P0 는 "**입력 소실로 측정 불가**"로 기록한다. 재생성(재학습)은 하지 않는다. 다른 체크포인트로 대신하지도 않는다.
3. **G0 없이 Step 3 판정 시 처리:** G0 는 "NLL 계산·기증 경로"를 점검하는 선행 장치 검사였다. G0 가 없으면 CC 는 G3 관문을 판정하되, 보고서에 "G0 미측정" 을 표시한다. 추가로 다음 두 가지를 장치 점검 근거로 쓴다(이미 A5 코드에 있음, 새 계산 아님).
   - `R_none_identity_per_seed_item`: 행 7 과 순정이 시드·문항 단위로 완전히 같은지
   - `check_nll` 무결성 검사(유한·분해·EOS)

   G0 가 나중에 측정되어 미충족으로 나오면, 그 시점에 G3 판정을 재검토한다.

## 진행

- 지금 순서대로 진행한다: 시드 2047 학습·평가(순정 1회 포함) → 1시드 STATUS → 2049·2050 → 관문.
- OOM 이 나서 L3 로 전환하는지는 착수 STATUS 에 적는다.
- 각 STATUS 에 경과 시간과 남은 예상 시간을 적는다.
