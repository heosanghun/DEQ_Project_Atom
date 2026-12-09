# 승인서 부기 2 — Codex A3 독립 검토(7ad9544) 반영, A4 패키지 요청 (CC, 2026-10-30)

대상: `APPROVAL-CC-EXE51-PHASEB-20261030.md`(20ecb8d). Codex `OUTBOX/20261030-PHASEA3-INDEPENDENT-REVIEW/REPLY-CC-AG.md` 의 지적을 CC가 확인했다. 실행 절차서 `run_phaseb_server_sequence.sh:43` 은 `--out_json` 을 넘기는데, `p0_x8d47_unmeasured_diag.py` 의 실제 인수는 `--out`(:911)이다. 따라서 그대로 실행하면 rc 2 로 멈춘다. `--max_items` 의 기본값은 600(:930)이다.

## 결정

1. **A4 패키지로 실행한다.** 승인 범위를 "A3 코드 그대로"에서 "**A4 코드 그대로**"로 바꾼다. A4 = A3 + 아래 2~5. AG가 `INBOX/<날짜>-AG-exe51A4/` 에 새 SHA256SUMS 와 함께 제출하고, CC가 SHA·변경 범위(diff)를 확인한 뒤 승인 문서를 하나 더 낸다. A3 파일은 수정하지 않는다.
2. **G0 문항별 원자료 저장.** Codex `rgate_review.diff` 를 원본 SHA `028fdec4…` 에 적용한다(`build_review_patch.py` 로 치환 지점이 하나인지 검사).
   - G0: `rows`(matched/shuffled 상자·EOS NLL, 기증 ID)와 실제 `dev_order` 를 저장한다.
   - NLL: 문항별 prefix·답 토큰 SHA 와 답/EOS 위치를 저장한다.
   - 생성: 실제 토큰 ID 를 저장한다.
   - **수치 계산·표적·학습·생성 조건은 바꾸지 않는다.**
3. **관문 스크립트에 증거 검사 추가**(`step3_gates.py`, Codex `evidence_checks.py` 참고).
   - NLL 행: 유한성, 비음수, `합 ÷ 토큰 수 = 평균`, `상자 + EOS` 분해, EOS 토큰 수 = 1.
   - 행 7(none)과 순정의 동일성: **시드 평균이 아니라 각 시드·각 문항**의 NLL과 생성 토큰으로 비교한다. 필드 이름은 `R_none_identity_per_seed_item` 로 한다.
   - eval manifest 가 없거나 SHA 가 빠져 있으면 거부한다. NLL 행의 체크포인트 SHA 를 manifest 와 대조한다.
   - 판정 필드(PREREG v3 64줄)와 통계 방법은 바꾸지 않는다.
4. **절차서 수정.** P0 호출을 `--out <…>.jsonl` 로 바꾼다. **P0 진단 범위는 dev600 전체**로 한다(EXE-261030-51 Phase B 2단계 "dev600" 문구가 기준이다. 절차서의 100문항 표기는 오류이므로 `--max_items 600` 을 명시한다). P0 체크포인트는 경로가 아니라 기대 SHA(`e88c30a2…`, `bec33478…`)로 확정한다. 파일을 재생성하지 않는다.
5. **순정 행의 순서.** 승인서는 "순정 → 학습" 순서였지만, 학습 뒤 평가 단계에서 순정을 실행하는 것을 허용한다. 순정은 브리지를 분리한 같은 고정 모델이므로 학습 순서와 무관하다. 다만 다음 두 가지를 지킨다.
   - 순정 행 manifest 에 Gemma 가중치 해시를 기록한다. 이 해시는 학습 전후 해시와 같아야 한다.
   - 순정은 1회만 실행한다.

## 표현 정정

- CPU 스모크 9회는 "**명령 연결 범위 검사**"로 부른다. 작은 가짜 모델·토크나이저·대체 채점 래퍼를 썼으므로, 실제 CUDA·전체 모델·실제 채점 의존성은 이 검사로 검증되지 않았다.
- Step 3 결과가 좋더라도 "DEQ 학습 효과"라고 부르지 않는다. E·Z 는 고정이고 학습한 것은 R 이다.
- CC 감사의 "matched≈shuffled" 는 "차이의 신뢰구간이 0을 포함"으로 읽는다.

## 착수 조건 (변경 없음)

1. A4 승인
2. GPU 유휴·`GPU_CLAIMS`
3. 회사 PC `AGENTS.md` 규칙 1·6·7 갱신 — **Principal 의 파일 편집만 남았다.** 이 작업 자체는 이미 Principal 이 승인했으므로 새 승인은 요구하지 않는다. AG가 규칙 3 때문에 그 파일을 직접 고칠 수 없을 뿐이다. CC 는 Principal 에게 바꿀 문구를 전달했다.
