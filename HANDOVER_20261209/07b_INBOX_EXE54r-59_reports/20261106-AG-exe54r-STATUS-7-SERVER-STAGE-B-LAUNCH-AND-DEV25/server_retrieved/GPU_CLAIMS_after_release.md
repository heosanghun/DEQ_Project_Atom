# GPU 점유 등록부

규칙: 잡기 전에 적고, 놓으면 지운다. 남의 claim 이 있는 GPU 는 건드리지 않는다.
주의: claim 이 없다는 것이 "비어 있다"는 증거는 아니다. nvidia-smi 확인을 대체하지 못한다.

## claim
gpu: 0
owner: system3
container: system3_gpu0
job: E4-diag EWC targeting (2 streams, ~10min)
started: 2026-07-25T16:20+09:00
release_when: CTS 요청 시 즉시. 짧은 작업이라 중단해도 손실 없음.

## [S4] System 4 track - instrumented fairness audit (diagnostic)
- claimed_at: 2026-07-25T16:07:12+09:00
- gpu_index: 7  (uuid GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b) -- CORRECTED: container is pinned to exactly this one device (nvidia-smi -L inside container), earlier claim of 6 was wrong and never ran on GPU
- container: system4_controls_gpu7  (name is historical; container-local device 0 == host GPU 7, verified by UUID not by name)
- workspace: /home/shoon/shoon_system4_v3 -> /ws
- basis [M]: docker ps shows cts_eval_container running only "tail -f /dev/null";
  nvidia-smi compute-apps lists exactly one PID (3956601, sys15_deltaw_gpu3) on GPU 3.
  GPU 6 = 19 MiB / 0 %. No CTS GPU memory anywhere.
- expected duration: ~20 min, checkpointed by task

## [HRM_repro] HRM paper reproduction (sims via Antigravity)
- claimed_at: 2026-10-30T00:03+09:00
- gpu_index: 4,5,1,3,6,7  (GPU 2 excluded - thermal; GPU 0 not CUDA-usable; pinned by UUID)
- workspace: /home/shoon/HRM_repro (separate venv; does not touch system1_5/harness_gdec/SEALED)
- job: HRM Sudoku/Maze/ARC training (torchrun DDP), multi-day
- release_when: on request / after runs finish

## [CTS_EXE54R] EXE-54R stage B (CC DECISION GPU13-CLAIM-RESOLVE)
- claimed_at: 2026-11-06T13:45:05+09:00
- gpu_index: 1,3  (uuid GPU-9410691f-6857-1642-ec7c-7596970e2f48, GPU-a9fed959-7113-e747-dac4-a515ac50c160)
- note: [HRM_repro] lists 1,3 but its running torchrun uses only 4-7; temporary use requested by CC on behalf of the same Principal
- expected duration: ~5 h
- release_when: stage B finished or failed
- released_at: 2026-11-06T13:45:56+09:00
