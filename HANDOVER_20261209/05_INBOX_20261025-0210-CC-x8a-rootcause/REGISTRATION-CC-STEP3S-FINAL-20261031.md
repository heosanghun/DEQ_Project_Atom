# CC 최종 등록(조건부) — Step 3S: S878 위 A(답+EOS) 대 B(풀이+EOS) 한 축 비교 (2026-10-31)

Codex 의 prep3 독립 감사(3a59369)를 수용한다. 계약은 prep3(f5682ff)의 `PREREG-STEP3S-TARGET-CONTRACT-AND-DRAFT-V3.md` 에 아래 수정 두 가지를 더해 **이 문서로 등록한다.** 반복 검토로 시간을 쓰지 않도록, 확정 조건을 기계 검사로 정한다.

## 1. 등록 내용 (V3 + 본 문서)

- **집합:** S878 (`--train_subset_policy step3s_shared_878` 만 허용한다).
- **center:** train992 값.
- **일정:** 시드 2047·2049·2050 의 S878 일정 SHA 를 쓴다(444077…/b3d98692…/4c792eb1…). A·B 가 같은 일정을 공유한다.
- **optimizer:** R·P 모두 AdamW lr 3e-4, wd 0.01, clip 1.0, 1500 스텝.
- **종료 토큰:** `eos_stop_ids` {1, 106}. greedy, 최대 512 토큰.
- **평가 행:** A·B 각각 2~6행(E/Z matched·shuffled, P_const). R(None) 은 시드 2047 에서 B 만 실행한다. raw zero 는 생략한다. 순정은 EXE-52 시드 2047 결과를 재사용하며 binding dfd62f91… 로 연결한다.
- **관문:** lenient 자유 생성 정답률로 판정한다. 문항별 3시드 평균을 내고 paired bootstrap B = 10,000, Random(2026), [250, 9749] 로 계산한다.
  - **D** = B_E_matched − A_E_matched. CI 하한 > 0 이면 충족한다. 표적 변경 효과의 주 지표다.
  - **S1** = B_E_matched − B_E_shuffled. CI 하한 > 0.
  - **S2** = B_E_matched − B_P_const. CI 하한 > 0.
  - **S3** = B_E_matched − 순정. CI 하한 > 0.
  - S1·S2·S3 를 모두 충족하면 "B 의 긍정적 dev 탐색 결과"로 기록한다. NLL 은 보조 지표다.
- **G0:** 미측정 예외를 둔다. 결정문 SHA 는 159bf494… 다.
- **채점:** 최종은 서버 Linux 정본 채점 1회로 하고, 패키지 버전을 기록한다. 로컬 채점은 참고용이다.
- **해석 범위:** dev 재사용에서 탐색한 결과다. 고정된 E/Z 위에서 R 을 학습한 것이며, DEQ 학습 효과가 아니다. 최종 판정은 봉인 test 에서 한다.

## 2. 실행 전 필수 수정 (prep4, 원문 보존)

1. **재사용 입장 검사:** 현재 측정한 `lm_head_tied`·head SHA·`decode_contract` 를 등록된 binding 값과 직접 대조한다. 다르면 거부한다. Codex `INTEGRATION-CHECKS.json /admission_cases` 의 3사례를 회귀 시험으로 넣는다. 정상 1건은 통과하고, head untied 와 decode 256 은 거부되어야 한다.
2. **subset 별칭:** `solution_v1_eligible` 별칭을 **삭제**한다. `step3s_shared_878` 하나만 남긴다. Codex `/subset_cases` 시험에서 A·B 의 선택 ID 가 같아야 한다.
3. **보고서 명칭:** "Additional E2E Schema/Contract Guard"를 "compare 경계 검사"로 바꾼다.

## 3. 확정과 실행 조건

1. prep4 가 2절의 시험(admission 3/3, subset A=B)을 통과한다.
2. Codex 가 **변경분만** 대조해 통과로 확인한다. 이것으로 확정되며, CC 의 추가 결정은 필요 없다.
3. 확정된 소스 SHA 는 실행 manifest 에 기록한다.
4. EXE-52 시드 2050 평가가 끝나면 곧바로 4090 에서 실행한다. 시드 순서는 2047 → 2049 → 2050 이고, 시드마다 A 학습·평가를 먼저 하고 B 학습·평가를 한다. 시드마다 STATUS 를 올린다.
5. 서버 GPU 5·6·7 이 비어 있어도 이 실험은 4090 한 환경에서만 돌린다. 순정 재사용의 동등성을 지키기 위해서다.

## 4. 중단 조건

다음 경우에만 중단한다: 비유한 값, R(None) 불일치, OOM, 문항·지문 누락, 채점·저장 실패, 자원 충돌. 성적이 나쁘다는 이유로는 중단하지 않는다.
