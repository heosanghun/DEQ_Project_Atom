# 사전 명시 — XB: 바이패스 제거 (리더가 문제 문장을 보지 않는 조건) (CC, 2026-10-29; 실행 전 게시)

Principal 지시: "바이패스 제거 실험 사전 명시하고 바로 실행". 이 문서와 코드(`xb/`)를 커밋한 **뒤에** 서버 실행을 시작한다.

## 근거 (HRM 비교 분석, 2026-10-29)
HRM 은 잠재 상태가 문제에서 답으로 가는 **유일한 경로**다(출력 머리가 z_H 만 읽는다). CTS 는 동결 LM 이 문제 문장 전체를 직접 읽으므로 latent 는 보조 입력이고, 문항 내용을 실어 나를 압력이 없다. 관측: X8-D 의 순정 대비 +3.11 은 섞은 latent 에서도 +2.67, D2 matched−none 은 크지만 matched−shuffled ≈ 0, 7개 변형 모두 G2 0.
정정: 앞선 답변에서 "D2 empty prefix = 프롬프트 제거" 라고 한 것은 틀렸다. D2 의 empty 는 **모델 자신의 풀이 문장**을 지운 조건이며 문제 문장은 남아 있다. 이 실험이 처음으로 문제 문장 자체를 지운다.

## 설계 (한 축: 리더 학습·평가에서 문제 문장 제거)
- 기준 레시피 = **X7A**: `g2v10_train.py`(48b71ffb…), 동결 LM, 리더(LatentXAttnBridge)만 학습, 1,500 step, bs 4, lr 3e-4, answer_weight 5, 표적 = 순정 LM 자기 생성 + `\boxed{gold}`.
- 처치 = **`--text_drop 1.0`** (기존 옵션, 코드 변경 없음): 학습 입력이 `build_prompt_ids(tok, "")` = **형식 지시문만**, 문제 문장 없음. 리더가 문제를 알 길은 latent 뿐이다.
- 팔(arm):
  - **XBZ47, XBZ49**: latent = 캐시 고정점 z\*′ (`zstar_zsrcinj_train1000.pt` / `_dev600.pt`; G1 통과 상태, DEQ 학습 없음). **주 대상.**
  - **XBO47**: latent = 오라클 latent(`/tmp/cts_s2/oracle_latents.pt`, X5O47 이 학습에 쓴 파일). **양성 대조** — 이것도 실패하면 바이패스 제거 파이프라인 자체가 정보를 못 옮기는 것으로 보고 XBZ 를 판정하지 않는다.
- 참고(학습 없음): X7A47·X5O47(문제 문장을 보고 학습한 리더)을 같은 무-문장 조건으로 평가.

## 평가 도구 (옵션 1개 추가, 차이 전문 `xb/make_np_tools.py`)
- `d2_np.py`(9e08f7bd…) = `d2_fixed_prefix_nll.py`(1216fad9…) + `--prompt_mode {full,empty}`. 이번에는 `--prompt_mode empty --prefix_mode empty`: 입력 = 형식 지시문 + 답 구간(`\boxed{gold}`)만.
- `g2v9_gen_np.py`(8804f42d…) = `g2v9_gen.py`(14e46600…) + `--prompt_mode`. 자유 생성도 문제 문장 없이.

## 판정 기준 (결과 보기 전 고정)
- **1차: XBZ47 과 XBZ49 각각의 D2 무-문장 dev200 matched − shuffled (답 구간 NLL, nats) 95% CI 상한 < 0.** 두 시드 모두 만족하면 "바이패스를 제거하면 고정점 z\*′ 의 문항 내용이 답 예측에 쓰인다". 하나라도 0 포함이면 "z\*′ 로는 바이패스 제거 후에도 dev 내용 효과 없음".
- 전제: XBO47 dev M−S CI 상한 < 0 (양성 대조 통과). 불통과면 1차는 판정 보류.
- 암기 점검: 같은 조건의 train200 M−S 와 비교해 보고한다(train 만 크면 암기로 기록).
- 2차: 무-문장 자유 생성 dev600 matched − shuffled(lenient, locked grader). 문제를 안 보고 MATH 를 풀기는 어려우므로 정답률이 바닥일 수 있다 — 그 경우에도 수치를 그대로 보고하고 1차는 D2 로 판정한다.
- 참고 비교: 같은 무-문장 D2 에서 X7A47(문장 보고 학습) 대비 XBZ 의 M−S 차이.
- 다중 비교 미보정, 재사용 dev 탐색.

## 실행 환경
GPU 5/6/7, 출력 전부 `/home`(루트 파일시스템 잔여 288 MB). 서버 접속은 시작 1회 + 확인 최소(10분 이상 간격) + 회수 1회.
