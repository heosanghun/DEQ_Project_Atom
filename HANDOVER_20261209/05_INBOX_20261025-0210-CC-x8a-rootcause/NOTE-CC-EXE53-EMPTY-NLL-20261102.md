# CC 확인 — EXE-53 1단계: 문제 가림(empty) NLL 탐색 (86ba784) (2026-11-02)

**탐색이며 판정이 아니다.** 원 NLL JSONL 을 Node 로 다시 계산했다. 3시드의 문항별 평균을 내고 독립 bootstrap 으로 구간을 구했다(정본 난수는 Codex 가 계산). 이 탐색의 주 지표는 AO2 답+EOS NLL(`box_plus_eos`, 메타의 `primary_strict_diag_metric` 와 같다)이다.

`problem_tokens_physically_removed=true` 를 확인했다. prefix 는 82 토큰에서 18 토큰으로 줄었고, 시드 2047 의 첫 문항 기준으로 문제 토큰 64개가 실제로 빠졌다.

## A (답만으로 학습한 R) — 문제 없이 메모만 있을 때 (NLL, 낮을수록 좋음)
- 평균: E matched 0.975, E shuffled 1.061, Z matched 0.977, Z shuffled 1.054, P_const 1.046
- **E matched − shuffled: −0.085 [−0.100, −0.071]**
- **Z matched − shuffled: −0.077 [−0.091, −0.063]**
- E matched − P_const: −0.071 [−0.082, −0.059]
- Z matched − P_const: −0.069 [−0.080, −0.057]

→ 문제를 빼면 내 메모가 남의 메모와 상수 쪽지보다 정답을 더 잘 예측한다. 구간이 0 에서 확실히 떨어져 있다. 크기는 문제를 포함한 Step 3 의 차이(−0.0098)보다 **약 8~9배** 크다. **R 이 메모의 문항별 내용을 읽는다는 직접 증거다(A 에서, teacher-forcing NLL 기준).**

## B (풀이로 학습한 R) — 같은 AO2 답+EOS 지표
- 평균: E matched 2.947, E shuffled 2.966, Z matched 2.939, Z shuffled 2.957, P_const 2.042
- E matched − shuffled: −0.019 [−0.049, +0.010]. 0 을 포함한다.
- Z matched − shuffled: −0.018 [−0.050, +0.013]. 0 을 포함한다.
- matched − P_const: +0.90. P_const 쪽이 더 낮다.

→ B 는 풀이를 생성하도록 학습되었다. 그래서 풀이 없이 곧바로 답을 쓰는 이 지표에서는 확률이 낮게 나온다(NLL 이 높다). 이 지표는 B 에 잘 맞지 않는다. B 가 내용을 쓰는지는 2단계 자유 생성(empty) 결과로 판단한다.

## 해석 범위
- teacher-forcing NLL 이다. 자유 생성으로 정답을 복원했는지는 2단계에서 본다.
- dev 를 다시 쓴 탐색 결과다. 고정된 E/Z 위에서 R 만 학습한 결과이며 DEQ 학습 효과가 아니다.
- 함의: **"메모에 정보가 있고 R 은 그것을 읽을 수 있다"**는 것이 확인되었다. 그러나 문제 문장이 함께 있으면 그 정보가 정답률로 이어지지 않는다. 문제 문장과 메모가 같은 정보를 담고 있어서 겹친다는 가설과 맞는다(확정은 아님).

## 다음
EXE-53 2단계(B 자유 생성, empty)를 Codex 1cb0191 의 보완 사항을 반영해 진행한다.
