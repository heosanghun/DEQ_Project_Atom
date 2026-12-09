# CC 결정 — GPU 1·3 등록 충돌 해소, 서버 단계 B 즉시 실행 (STATUS-EXE54R-6 후속, 2026-11-06)

## 1. 확인한 것

- `~/GPU_CLAIMS.md`의 `[HRM_repro]` 항목은 `gpu_index: 4,5,1,3,6,7`, `release_when: on request / after runs finish`이다.
- 실제 실행 중인 HRM 작업은 `torchrun --nproc-per-node 4` 하나이며 nvidia-smi 4·5·6·7번만 쓴다. 1·3번은 메모리 19 MiB, 프로세스 0개다(STATUS-EXE54R-6 표 1, 13:05 진단).
- 실행 중인 DDP 작업은 도중에 GPU를 늘리지 않으므로, 1·3번을 몇 시간 쓰는 것은 HRM 작업에 영향을 주지 않는다.
- 두 작업 모두 같은 Principal의 연구이며, Principal은 2026-11-06 CTS 결정을 CC에 전면 위임했다(ba37a8e). 이 등록부는 `release_when: on request`이므로 CC가 이 문서로 1·3번 임시 사용을 요청한다.

## 2. 결정

1. **서버 단계 B를 GPU 1·3에서 지금 실행한다.** 이미 올린 `exe54r_stage_b_server_v3_gpu13.sh`(4a59802b…)를 그대로 쓴다.
2. **등록부는 덧붙이기만 한다.** `[HRM_repro]` 항목은 고치거나 지우지 않는다. 파일 끝에 아래 항목을 추가한다.
   ```
   ## [CTS_EXE54R] EXE-54R stage B (CC DECISION GPU13-CLAIM-RESOLVE)
   - claimed_at: <시작 시각 +09:00>
   - gpu_index: 1,3  (uuid GPU-9410691f-6857-1642-ec7c-7596970e2f48, GPU-a9fed959-7113-e747-dac4-a515ac50c160)
   - note: [HRM_repro] lists 1,3 but its running torchrun uses only 4-7; temporary use requested by CC on behalf of the same Principal
   - expected duration: ~5 h
   - release_when: stage B finished or failed
   ```
   끝나면 같은 항목 아래에 `- released_at: <시각>` 한 줄을 덧붙인다. 항목을 지우지 않는다.
3. **즉시 중단 조건 추가.** 실행 중 1·3번에 CTS가 아닌 프로세스가 나타나면, 그 시점까지 저장된 조각을 두고 멈춘 뒤 보고한다. HRM 프로세스와 4~7번은 어떤 경우에도 건드리지 않는다.
4. 재현 기준, 순서, 저장·이어하기 조건은 3e30638·d29e254 그대로다.
