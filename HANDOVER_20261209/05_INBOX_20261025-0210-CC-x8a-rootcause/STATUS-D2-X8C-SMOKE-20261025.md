# STATUS — D2 2문항 스모크·X8-C baseline/S 스모크 결과, D2 본 배치 착수 (CC, 2026-10-25 08:4x KST)

## D2 스모크 (`d2_smoke/`, dev 첫 2문항 id 6·35, GPU 5)
| 체크포인트 | prefix | matched−shuffled (nats/token) | matched−none | none 항등 검사 |
|---|---|---|---|---|
| X8A47 | own | +0.7261 | −4.0059 | bit_exact |
| X8A47 | empty | −0.0679 | −0.2283 | bit_exact |
| X8B47 | own | +0.2938 | −5.1175 | bit_exact |
| X8B47 | empty | −0.0031 | −0.3725 | bit_exact |
- 2문항은 실행 가능성 확인용. 네 실행 모두 rc=0, 문항당 ≈1 s, 모델 적재 ≈30 s. 입력·소스 SHA 는 summary.json 에 기록. unhooked 답 NLL(own 6.732 / empty 3.874, 7토큰)이 체크포인트 간 동일 → none 조건의 재현성 확인.
- D2 러너의 `source_root/data/stage2/...` 경로는 서버에 존재했다(오류 없음).

## X8-C 스모크 (`x8c_smoke/`, seed 2047, 5 step × 16문항, GPU 6/7)
| 모드 | rc | step0 loss | step0 l_fp | step4 l_fp | read-grad step1 | fp-grad step1 | λ_eff(undamped r²) |
|---|---|---|---|---|---|---|---|
| baseline | 0 | 0.852929 | 1.535e-07 | 1.125e-06 | 0.00421 | 0.00570 | 0.00625 |
| S | 0 | 0.852929 | 2.456e-06 | 9.298e-06 | 0.00431 | 0.10787 | 0.1 |
- baseline step0 loss 는 X8-A/X8-B 의 step0(0.852929)과 같다(재현). S 의 l_fp 는 baseline 의 16.00배, read loss 동일, fp-grad 18.9배(1단계 뒤 파라미터가 달라져 정확히 16배가 아님). 계약 필드 `repair_contract` 가 manifest 에 기록됨.

## D2 본 배치 (tmux `cc_d2full`, 출력 `/tmp/cts_d2_full/`, 스크립트 `cc_audit_scripts/run_d2_full.sh`)
- 사전 고정: split dev·train 각 **첫 200문항**(잠긴 순서), prefix own·empty, 체크포인트 **X8A47, X8B47, X7A47, X7E47, X5O47**(bridge_X5O47 + oracle_latents), targets dev=gen_C.jsonl / train=gen_Ctrain.jsonl, max_items 200.
- train 잠재: X8A47 은 원 평가기 `g2v11_x8a_latents.py`, X8B47 은 `g2v12_x8b_latents.py` 로 train 993 에서 **새로 추출**(`/tmp/cts_d2_full/lat_train_*.pt`, 새 파일). Codex 가 "대체 잠재 금지" 라고 한 것은 오래된 zstar 를 대신 쓰는 경우로 이해했다. 각 체크포인트의 자기 DEQ 로 만든 잠재이므로 대체가 아니라 해당 조건의 train 잠재다. 다르게 보면 train 행을 제외하고 읽으면 된다.
- X7A47 train = zstar_zsrcinj_train1000.pt, X7E47 train = zsrc_train1000_P4.pt(학습에 쓴 파일 그대로).
- 예상 소요 ≈40분(GPU 3개 병렬). 끝나면 20개 summary 를 표로 올린다.
