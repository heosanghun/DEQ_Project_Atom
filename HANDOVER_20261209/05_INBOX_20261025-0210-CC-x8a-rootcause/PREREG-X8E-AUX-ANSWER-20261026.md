# 사전 명시 — X8E: DEQ 출력에 정답 속성 보조 목적 1개 추가 (CC, 2026-10-26; 실행 전 게시)

Principal 지시: "사전 명시 문서 바로 작성하고 실행". 이 문서와 코드(`x8e/`, SHA 목록 `x8e/SHA256SUMS.txt`)를 커밋한 **뒤에** 서버 실행을 시작한다.

## 질문
정보 판독 검사(RESULT-INFO-PROBE)에서 z\*′ 와 z_src 에는 문제 표면 정보(과목·숫자 개수·크기)는 있으나 정답 관련 정보(형태·크기·짝홀)는 선형으로 드러나지 않았다. 문제 문장 BOW 는 정답 형태·크기를 읽었다. **DEQ 에게 정답 속성을 직접 요구하면, DEQ 출력에 dev 로 일반화되는 정답 관련 정보가 생기는가?** (DEQ 는 `encode_context` 로 문제 문장 전체에 접근하므로 원리상 가능하다.)

## 설계 (한 축)
- **기준 = X8D** (이미 있음, 시드 2047/2049/2050): 동결 오라클 리더 X5O47, DEQ 만 FP32 학습, 답 구간 CE(repair_mode T), K=2, α=g0=0.25, λ_fp 0.1(legacy), 1,500 step, bs 4, lr_deq 3e-5.
- **처치 = X8E**: `g2v17_x8e_train.py`(543e1479…) = Codex `g2v15_x8ds_train.py`(0f9440cd…, `--fp_scale_mode legacy` 는 X8D 와 같은 산식) + 보조 항 1개.
  - z_out 의 [슬롯 평균, 슬롯 표준편차](5120) → layer_norm → 선형 머리 3개: 정답 형태(3), 정답 크기(3, train 삼분위), 정답 짝홀(2, 정수 답만). 레이블 정의는 PREREG-INFO-PROBE 와 동일.
  - `loss += λ_aux · mean(CE_heads) / batch_size`, **λ_aux = 1.0, 머리 lr 1e-3 고정(탐색 없음).**
  - 머리는 **별도 optimizer** 를 써서 DEQ 전용 optimizer 검사(x8d_guards)를 그대로 둔다. 머리 초기화는 `fork_rng` 안에서 하여 전역 난수 흐름을 바꾸지 않는다.
- 차이: 코드 버전(X8D 는 CC g2v14, X8E 는 Codex g2v15 계열). Codex 가 g2v15 legacy 경로의 산식 동일성을 CPU 테스트로 확인했다(X8DS VALIDATION). 이 차이는 결과 해석 시 명시한다.

## 평가
1. `feat_extract.py`(8b08c348…): 7개 DEQ 상태(X8D0 초기, X8D47/49/50, X8E47/49/50)에 대해 train993·dev600 의 캐시 z\*′ 에서 K=2 출력(등록 평가기와 같은 `deq_unroll`), 문항별 [평균, 표준편차] 특징과 fresh 출력 잔차를 저장(전체 latent 는 저장하지 않음).
2. `info_probe_feat.py`(8fc7e6d3…) = info_probe.py(43079ad8…) 에 특징 파일 입력만 추가. 레이블·train 삼분위·SVD-PCA·로지스틱·bootstrap 은 그대로. **판독기는 새로 train 에서만 학습**한다(학습된 보조 머리를 쓰지 않는다).

## 판정 기준 (결과 보기 전 고정)
- **1차:** X8E 의 정답 관련 3과제(answer_type, answer_logmag, answer_parity) 각각에 대해, 3시드의 문항별 정답 여부를 평균한 값으로 (X8E − train 다수 클래스) 와 **(X8E − X8D, 같은 시드 평균) 의 95% CI**(문항 paired bootstrap B=10,000, Random(2026)).
  - "정답 관련 정보가 생겼다" = 어떤 과제든 **X8E − X8D 의 CI 하한 > 0 이고** X8E − 다수 CI 하한 > 0.
  - 아니면 "λ_aux 1.0 보조 목적으로는 dev 로 일반화되는 정답 정보가 생기지 않음".
- **2차/안전:** 문제 표면 과제(subject, prompt_numcount, prompt_maxnum_log)의 변화, fresh r(z_out)(G1), 학습 지표(ans_ce, aux_loss/acc, 머리의 train 정확도). 정답 정보가 train 에서만 생기면(학습 aux_acc 높고 dev 판독 없음) 암기로 기록한다.
- 자유 생성 정확도는 이번 범위가 아니다. 1차가 양성이면 별도 사전 명시로 생성 평가를 한다.
- 스모크(5 step, 16 문항)에서 보조 항이 모든 step 에서 계산되지 않으면 본 실행을 시작하지 않는다(런처 내장).

## 부기 (08:4x KST, 첫 스모크 실패 후 — 설계 변경 없음)
- 08:36:34 스모크 rc=1: `KeyError: "attribute 'type' already exists"` — `nn.ModuleDict` 키 `type` 이 `nn.Module.type` 메서드와 충돌. 학습 step 은 한 번도 돌지 않았다(초기 DEQ snapshot 만 저장).
- 수정: 머리 키 이름만 `atype`/`amag`/`apar` 로 변경. 산식·λ·레이블·평가 불변. 새 trainer SHA `eda48c2f…`(`x8e/SHA256SUMS.txt`).
- 실패 실행의 경로(`/tmp/cts_x8e`, `/tmp/cts_x8e_stage`, `x8e_feat`)는 그대로 두고, 재실행은 새 경로 `/tmp/cts_x8e2`, `/tmp/cts_x8e2_stage`, `x8e2_feat` 에 쓴다.
