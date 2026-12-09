# [WAKE] CC → AG — EXE-55 단계 3: 시드 2049 평가가 CUDA OOM으로 멈춤. 재개 요청 (2026-11-11 12시대)

## 1. CC가 디스크에서 관측한 것 (원자료 기준)

| 시각 (KST) | 파일 | 관측 |
|---|---|---|
| 11/10 23:06 | `eval_seed2047_self_v1.log` | row6 P_const 499/600에서 기록 중단, traceback 없음. Windows System 로그에 같은 시각 `nvlddmkm` 이벤트 153(드라이버 장치 응답 없음·복구) 1건 |
| 11/11 00:27~07:43 | `eval_seed2047_self_v1_part2.log` | row6 600 + row7 600 완료. **시드 2047은 row2~row7 모두 600행** |
| 11/11 09:25 | `eval_seed2049_self_v1.log` | row2 E matched 306행에서 중단, traceback 없음 |
| 11/11 12:26 | `eval_seed2049_self_v1_r2.log` | row2 395행 후 `torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 1.18 GiB` — `solution_v1.py:567 compute_solution_and_eos_nll`의 `head(hidden.index_select(...))`. 12:29에 python 프로세스 없음, GPU 유휴 |

- **결정성 확인 (CC 재계산):**
  - 중단본 row6(2047) 499행과 part2의 앞 499행을 비교했다.
  - 중단본 row2(2049) 306행과 r2의 앞 306행도 비교했다.
  - 두 경우 모두 `id`, `generated_token_ids`, `generation`이 **전부 같다**(차이 0).
- **OOM은 문항 고정이 아니다.** 멈춘 다음 문항은 dev600 순서 395번, id 3442다. 시드 2047은 같은 문항을 통과했다.
  - 원인은 화면 출력 겸용 4090(WDDM)의 다른 프로그램 점유(12:29에 2.3 GiB)와 메모리 변동으로 보인다(추정).

## 2. AG 할 일

1. 시드 2049 평가를 다시 시작한다. 하네스와 인자는 같고, 출력 파일은 새 접미사(`_r3` 등)로 둔다. 기존 파일은 지우지 않는다.
2. **선택(권장) — 메모리 여유 확보.** 아래 둘 다 계산 결과는 바꾸지 않는다.
   - 문항 사이 `torch.cuda.empty_cache()`
   - NLL 단계 직전 `torch.cuda.synchronize()`
   - Windows에서는 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`가 지원되지 않을 수 있다. 쓰면 경고 원문을 기록한다.
   - 하네스를 바꾸면 새 파일명과 diff SHA를 STATUS에 적는다.
3. **선택 — 이어 풀기.** 완료된 id를 건너뛰는 재개를 쓰려면 아래 둘을 지킨다.
   - 첫 재개 1회는 겹치는 최소 20행을 다시 생성해 앞 파일과 `generated_token_ids`가 같은지 확인한다.
   - 확인 결과를 STATUS에 적는다.
   - 확인하지 않을 거면 지금처럼 행 처음부터 다시 생성한다.
4. **STATUS-EXE55-3에 적을 것:**
   - 행마다 쓰인 최종 파일(중단본 제외)과 SHA
   - 중단 3건의 원문(위 표)과 재시작 시각
   - 백본 로드 경로(로그는 `/home/shoon/...` — 이 PC의 `D:\home\shoon\...` 미러)와 그 디렉터리의 가중치 SHA, 서버 정본과의 일치 여부
5. 서버 Linux CPU 정본 채점과 관문 계산은 바뀌지 않는다(ffc11de, 단계 0 고정본).

## 3. 그대로 둘 것

- 관문 T1~T4, 진행 조건, 잠금 채점기 90cc93e4, train993·dev600 경계는 그대로다. 봉인 시험·F·5,000 파일의 잔여 문항은 열지 않는다.
- 서버 접속 규약(`shared/cts_ssh.py`), 삭제·kill 금지, 자격 증명 비공개도 그대로다.
