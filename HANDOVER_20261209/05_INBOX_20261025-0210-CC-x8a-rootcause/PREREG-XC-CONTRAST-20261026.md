# 사전 명시 — XC: 리더 학습에 latent 내용 대조 항 1개 추가 (CC, 2026-10-26 00:0x KST, 실행 전 작성·게시)

Principal 지시: "(b) 대조 항 추가 실험부터 바로 실행". 실행 시작 00:05:10 KST(tmux `cc_xc`, 로그 `/tmp/cts_xc_master.log`). 이 문서는 결과를 보기 전에 올린다.

## 근거
- D2: 현재 리더는 matched 와 shuffled latent 를 답 NLL 에서 구분하지 않는다(X8D47 dev −0.033, train −0.012 nats; CI 0 포함).
- 내용 판독 검사: z\*′ 에는 과목 정보가 남아 있다(0.61 vs 다수 0.33). 학습 목적에는 리더가 latent 내용을 쓸 이유가 없다(matched 만 학습).
- z\*′ 는 초기 map 의 고정점이다(fresh r 0.0015, 600/600 < 0.01). DEQ 를 학습하지 않으므로 G1 은 유지된다.

## 설계 (한 축)
- 기준 = **X7A**(이미 있음): `g2v10_train.py`(48b71ffb…), 동결 LM, 리더(LatentXAttnBridge, 층 10/20/30/40)만 학습, 입력 latent = 캐시 z\*′ train993, 표적 = 순정 LM 의 자기 생성 + `\boxed{gold}`, answer_weight 5, 1,500 step, bs 4, lr 3e-4, 시드 2047/2049/2050.
- 처치 = **XC**: `g2v16_contrast_train.py`(44c16788…) = 위 코드 + 항 1개. 답이 있는 각 표본마다 같은 토큰에서 다른 학습 문항 latent(Z[d], d≠q, 별도 RNG)로 두 번째 forward 를 하고
  `loss += λ · relu(m − (ansCE_donor − ansCE_matched)) / batch_size`, ansCE = `\boxed{gold}` 구간 평균 CE. **λ = 0.5, m = 1.0 nats, 고정(탐색 없음).** λ=0 이면 원 코드와 같은 경로(두 번째 forward 없음, 원래 RNG 흐름 불변). 차이 전문 `xc/g2v16_vs_g2v10.diff`.
- 평가: dev600, 생성 `g2v9_gen.py` matched / shuffled(기존 규칙), latent `zstar_zsrcinj_dev600.pt`, 채점 `g2v5_s0_grade.py`(core 90cc93e4…), bootstrap B=10,000 `Random(2026)`.

## 1차 지표와 판독 기준 (결과 보기 전 고정)
1. **1차: XC matched − XC shuffled (lenient, 3시드 pooled).** CI 하한 > 0 이면 "자유 생성에서 latent 내용 사용" 증거.
2. 2차: XC − X7A(matched, 같은 시드), XC − C_fmt(순정), (XC m−s) − (X7A m−s).
3. 보조: D2(같은 prefix 답 NLL) XC47 dev/train — 학습 지표가 train 에서만 열리면 암기로 본다.
4. 실패의 정의: 1차 CI 가 0 포함 → "대조 항 λ0.5/m1.0 으로는 G2 미충족" 으로 보고. matched 가 순정보다 낮아지면 그 수치도 그대로 보고.
- 스모크(5 step, 16문항)에서 대조 항이 한 번도 활성되지 않으면 본 실행은 시작하지 않는다(런처에 내장).
