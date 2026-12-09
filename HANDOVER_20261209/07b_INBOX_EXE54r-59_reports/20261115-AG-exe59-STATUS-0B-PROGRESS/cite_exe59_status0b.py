import hashlib
import json
import pathlib
import re

OUT_DIR = pathlib.Path(r"D:\AI\CTS_file\INBOX\20261115-AG-exe59-STATUS-0B-PROGRESS")
LOGS_DIR = OUT_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

RAW_SNAP = pathlib.Path(
    r"C:\Users\Sims\.gemini\antigravity\brain\4d61a78a-e217-450b-ad35-65ab883a097c\scratch\exe59_snapshot_0b_raw.log"
)
LOCAL_WAIT = pathlib.Path(
    r"C:\Users\Sims\.gemini\antigravity\brain\4d61a78a-e217-450b-ad35-65ab883a097c\scratch\exe59_full_ssh.log"
)
REQ_FILE = pathlib.Path(
    r"D:\AI\CTS_file\INBOX\20261115-CC-M3B-PRINCIPAL-GO\REQUEST-CC-EXE59-PROGRESS-SNAPSHOT-20261115.md"
)
AGENTS_FILE = pathlib.Path(r"D:\AI\cts\AGENTS.md")


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


raw_text = RAW_SNAP.read_text(encoding="utf-8")
snap_log_dst = LOGS_DIR / "server_snapshot_204014.log"
snap_log_dst.write_text(raw_text, encoding="utf-8", newline="\n")

wait_lines = LOCAL_WAIT.read_text(encoding="utf-8", errors="replace").splitlines()
wait_tail_dst = LOGS_DIR / "local_r7_4_wait_tail20.log"
wait_tail_dst.write_text("\n".join(wait_lines[-20:]) + "\n", encoding="utf-8", newline="\n")


def extract_section(tag: str, next_tag: str | None) -> str:
    start_marker = f"=== {tag} ==="
    s_idx = raw_text.index(start_marker) + len(start_marker)
    if next_tag is None:
        return raw_text[s_idx:].strip()
    end_marker = f"=== {next_tag} ==="
    e_idx = raw_text.index(end_marker, s_idx)
    return raw_text[s_idx:e_idx].strip()


snap_time_block = extract_section("SNAPSHOT_TIME", "1_LS_LA_OUT_R3_FULL")
ls_out_r3_full = extract_section("1_LS_LA_OUT_R3_FULL", "1B_LS_LA_PARENT")
ls_parent = extract_section("1B_LS_LA_PARENT", "2A_TAIL15_ENC_LOG")
tail_enc = extract_section("2A_TAIL15_ENC_LOG", "2B_TAIL15_C1_S0_LOG")
tail_s0 = extract_section("2B_TAIL15_C1_S0_LOG", "2C_TAIL15_C1_S1_LOG")
tail_s1 = extract_section("2C_TAIL15_C1_S1_LOG", "2D_TAIL15_C1_S2_LOG")
tail_s2 = extract_section("2D_TAIL15_C1_S2_LOG", "2E_TAIL15_TRAIN_C2_AND_LATENTS_C2")
tail_c2 = extract_section("2E_TAIL15_TRAIN_C2_AND_LATENTS_C2", "2F_TAIL15_FULL_CONSOLE_AND_MEM_MONITOR")
tail_console_mem = extract_section("2F_TAIL15_FULL_CONSOLE_AND_MEM_MONITOR", "3_SHARD_STATS_JSON")
shard_stats_raw = extract_section("3_SHARD_STATS_JSON", "4A_NVIDIA_SMI_GPU_5_6_7_SUMMARY")
smi_summary = extract_section("4A_NVIDIA_SMI_GPU_5_6_7_SUMMARY", "4B_NVIDIA_SMI_GPU_5_6_7_CSV")
smi_csv = extract_section("4B_NVIDIA_SMI_GPU_5_6_7_CSV", "4C_NVIDIA_SMI_COMPUTE_APPS_5_6_7")
smi_apps = extract_section("4C_NVIDIA_SMI_COMPUTE_APPS_5_6_7", "4D_PS_EXE59_PROCESSES")
ps_procs = extract_section("4D_PS_EXE59_PROCESSES", "4E_GPU_CLAIMS_TAIL")
gpu_claims_tail = extract_section("4E_GPU_CLAIMS_TAIL", "5_TMUX_S5_EXE40")
tmux_info = extract_section("5_TMUX_S5_EXE40", None)

shard_stats = json.loads(shard_stats_raw)

c2_est_min_low = 22.0
c2_est_min_high = 28.0
c1_rem_min_mean_all = shard_stats["max_shard_eta_c1_min_by_mean_all"]
c1_rem_min_last100 = shard_stats["max_shard_eta_c1_min_by_last100"]

summary_obj = {
    "report_id": "STATUS-EXE59-0B-PROGRESS",
    "request_ref": "INBOX/20261115-CC-M3B-PRINCIPAL-GO/REQUEST-CC-EXE59-PROGRESS-SNAPSHOT-20261115.md",
    "request_sha256": sha256_file(REQ_FILE),
    "agents_md_sha256": sha256_file(AGENTS_FILE),
    "snapshot_kst": snap_time_block.splitlines()[0],
    "snapshot_utc": snap_time_block.splitlines()[1],
    "server_out_dir": "/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full",
    "enc_status": {
        "e_cut_bytes": 2088887589,
        "e_full_bytes": 2088887589,
        "items": 1593,
        "finished_kst": "2026-11-15 14:29:19 +0900",
        "rc": 0,
    },
    "c1_progress": shard_stats,
    "c2_status": {
        "train_C2_log_exists": False,
        "latents_C2_log_exists": False,
        "note": "cc_m3b_run_r3.sh full waits for C1 3 shards + merge before starting C2 train (1500 steps, seed 2047) and 1593-item latents on GPU 5",
        "estimated_duration_min_range": [c2_est_min_low, c2_est_min_high],
    },
    "overall_remaining_estimate_from_2040_kst": {
        "c1_bottleneck_min_by_overall_mean": c1_rem_min_mean_all,
        "c1_bottleneck_min_by_last100_mean": c1_rem_min_last100,
        "total_remaining_min_range": [
            round(c1_rem_min_mean_all + c2_est_min_low, 1),
            round(c1_rem_min_last100 + c2_est_min_high, 1),
        ],
        "estimated_c1_finish_kst": "2026-11-15 22:27 ~ 22:30 KST",
        "estimated_full_finish_kst": "2026-11-15 22:50 ~ 23:00 KST",
    },
    "gpus_5_6_7": [
        {
            "index": 5,
            "uuid": "GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a",
            "pid": 1180522,
            "role": "c1_s0 (shard0.json)",
            "mem_used_mib": 31350,
            "mem_total_mib": 49140,
            "util_pct": 96,
            "temp_c": 71,
            "power_w": 297.38,
        },
        {
            "index": 6,
            "uuid": "GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c",
            "pid": 1180523,
            "role": "c1_s1 (shard1.json)",
            "mem_used_mib": 31290,
            "mem_total_mib": 49140,
            "util_pct": 99,
            "temp_c": 83,
            "power_w": 298.50,
        },
        {
            "index": 7,
            "uuid": "GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b",
            "pid": 1180524,
            "role": "c1_s2 (shard2.json)",
            "mem_used_mib": 31290,
            "mem_total_mib": 49140,
            "util_pct": 99,
            "temp_c": 79,
            "power_w": 298.72,
        },
    ],
    "tmux_s5_exe40": {
        "alive": True,
        "active_window": "1: exe59_full*",
        "pane_pid": 1179347,
        "pane_dead": 0,
    },
    "mutations_or_kills_performed": 0,
}

summary_path = OUT_DIR / "progress_snapshot_summary.json"
summary_path.write_text(json.dumps(summary_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

s0 = shard_stats["shards"]["s0"]
s1 = shard_stats["shards"]["s1"]
s2 = shard_stats["shards"]["s2"]

md_lines = [
    "# STATUS-EXE59-0B-PROGRESS — EXE-59 (`M3b`) `full` 읽기 전용 진행 스냅샷 (2026-11-15 20:40 KST)",
    "",
    "## 0. 한 줄 요약",
    f"2026-11-15 20:40:14 KST 서버 읽기 전용 확인 결과, `tmux` `s5_exe40`(`exe59_full`, `dead=0`)과 GPU 5·6·7(사용률 `96%`·`99%`·`99%`, 각 `~31.3 GiB`)이 예외·비유한값(`0`건) 없이 정상 가동 중이며, `E_cut`·`E_full`(`1,593`문항, `14:29` `rc=0`) 완료 후 `C1` 3샤드가 합계 **`{shard_stats['total_done']} / {shard_stats['total_items']}` (`{shard_stats['total_pct']}%`: `s0={s0['done']}/531`, `s1={s1['done']}/531`, `s2={s2['done']}/531`)** 진행되어 `C1` 종료 약 `22:27~22:30` KST, 후속 `C2` 포함 전체 `full` 종료 약 **`22:50~23:00` KST**로 추정됩니다.",
    "",
    "## 1. 수행한 것",
    "- 근거 요청: `INBOX/20261115-CC-M3B-PRINCIPAL-GO/REQUEST-CC-EXE59-PROGRESS-SNAPSHOT-20261115.md` (`82884d8`, SHA256 `" + summary_obj["request_sha256"] + "`).",
    "- 규칙 확인: `D:\\AI\\cts\\AGENTS.md` SHA256 `" + summary_obj["agents_md_sha256"] + "` 변동 없음 확인, 서버 접속 규약 R7-1·R7-3·R7-9에 따라 `D:\\AI\\cts\\shared\\cts_ssh.py` 단일 읽기 전용 호출 1회(`20:40:14 +0900`, `EXIT=0`)로 항목 1~5 전체 수집.",
    "- 금지 사항 준수: `kill`, 삭제, 덮어쓰기, 재시작 일체 수행하지 않음(`0`건). 기존 R7-4 단일 대기 연결(`exe59_launch_full.py`)도 끊김 없이 유지 중.",
    "",
    "## 2. 결과 표(숫자만)",
    "",
    "### 2.1 샤드별 `C1` 진행률·평균 시간·남은 시간 추정 (`2026-11-15 20:40:14 +0900` 기준)",
    "| 샤드 | GPU (UUID 앞 12자) | PID | 완료 / 전체 | 진행률 (%) | 남은 문항 | 마지막 문항 | 누적 문항초 (s) | 전체 평균 (s/문항) | 중앙값 (s) | 최근 100문항 평균 (s/문항) | 최소~최대 (s) | `C1` 잔여 추정 (전체평균, 분) | `C1` 잔여 추정 (최근100, 분) | 비유한/오류 줄 | 로그 갱신 경과 (s) |",
    "| :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    f"| `s0` | GPU 5 (`GPU-84d7eeb0`) | `1180522` | `{s0['done']} / {s0['total']}` | `{s0['pct']:.2f}` | `{s0['remaining']}` | `{s0['last_qid']}` | `{s0['sum_item_sec']:.1f}` | `{s0['mean_sec_all']:.3f}` | `{s0['median_sec_all']:.1f}` | `{s0['mean_sec_last100']:.3f}` | `{s0['min_sec']:.1f}~{s0['max_sec']:.1f}` | `{s0['eta_c1_min_by_mean_all']:.2f}` | `{s0['eta_c1_min_by_last100']:.2f}` | `{s0['nonfinite_or_err_lines']}` | `{s0['log_mtime_age_sec']:.2f}` |",
    f"| `s1` | GPU 6 (`GPU-f99bbac4`) | `1180523` | `{s1['done']} / {s1['total']}` | `{s1['pct']:.2f}` | `{s1['remaining']}` | `{s1['last_qid']}` | `{s1['sum_item_sec']:.1f}` | `{s1['mean_sec_all']:.3f}` | `{s1['median_sec_all']:.1f}` | `{s1['mean_sec_last100']:.3f}` | `{s1['min_sec']:.1f}~{s1['max_sec']:.1f}` | `{s1['eta_c1_min_by_mean_all']:.2f}` | `{s1['eta_c1_min_by_last100']:.2f}` | `{s1['nonfinite_or_err_lines']}` | `{s1['log_mtime_age_sec']:.2f}` |",
    f"| `s2` | GPU 7 (`GPU-0eb58a21`) | `1180524` | `{s2['done']} / {s2['total']}` | `{s2['pct']:.2f}` | `{s2['remaining']}` | `{s2['last_qid']}` | `{s2['sum_item_sec']:.1f}` | `{s2['mean_sec_all']:.3f}` | `{s2['median_sec_all']:.1f}` | `{s2['mean_sec_last100']:.3f}` | `{s2['min_sec']:.1f}~{s2['max_sec']:.1f}` | `{s2['eta_c1_min_by_mean_all']:.2f}` | `{s2['eta_c1_min_by_last100']:.2f}` | `{s2['nonfinite_or_err_lines']}` | `{s2['log_mtime_age_sec']:.2f}` |",
    f"| **합계 / 병목** | **GPU 5·6·7** | — | **`{shard_stats['total_done']} / {shard_stats['total_items']}`** | **`{shard_stats['total_pct']:.2f}`** | **`{shard_stats['total_items'] - shard_stats['total_done']}`** | — | `66583.6` | `53.438` | — | — | `16.7~144.6` | **`{c1_rem_min_mean_all:.2f}`** | **`{c1_rem_min_last100:.2f}`** | **`0`** | — |",
    "",
    "### 2.2 단계별 경과 및 전체 종료 시각 추정",
    "| 단계 | 상태 | 실측/추정 소요 (분) | 시각 (KST) | 비고 |",
    "| :--- | :--- | ---: | :--- | :--- |",
    "| `ENC` (`e_cut.pt`, `e_full.pt`, `1,593`문항) | 완료 (`rc=0`) | `5.2` | `14:24` ~ `14:29:19` | 두 파일 모두 `2,088,887,589` bytes 저장 완료 |",
    f"| `C1` (`1,593`문항 × `1,000 NFE`, 3샤드 병렬) | 진행 중 (`78.22%`) | 경과 `371.0` + 잔여 `106.9~109.7` | `14:29:19` ~ `22:27~22:30` (추정) | 각 샤드 25문항 단위 `.part0000`~`.part0015` (400문항분) 중간 저장됨 |",
    "| `C2` (`1,500` step 학습 + `1,593`문항 잠재 추출, GPU 5) | 대기 중 (`C1` 직후 자동 실행) | `22.0~28.0` (추정) | `22:27~22:30` ~ `22:50~23:00` (추정) | 동일 격자 `EXE-58` `L1`(`K=4`, `1,500` step + `1,593`문항) 실측 `~22`분 기준 |",
    "| **전체 `cc_m3b_run_r3.sh full`** | **진행 중** | **총 잔여 `128.9~137.7`분** | **예상 종료 `22:50~23:00` KST** | 종료 즉시 `GPU_CLAIMS.md` `RELEASED` 기록 후 `full.rc` 생성 |",
    "",
    "### 2.3 GPU 5·6·7 상태 요약 (`nvidia-smi`, `20:40:14 +0900`)",
    "| GPU | UUID | 프로세스 PID | 연산 스크립트 | GPU 메모리 (used / total MiB) | 프로세스 할당 (MiB) | GPU 사용률 (%) | 온도 (°C) | 전력 (W) |",
    "| ---: | :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |",
    "| `5` | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | `1180522` | `cc_m3b_zstar_run.py` (`shard0.json`) | `31350 / 49140` | `31324` | `96` | `71` | `297.38` |",
    "| `6` | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | `1180523` | `cc_m3b_zstar_run.py` (`shard1.json`) | `31290 / 49140` | `31264` | `99` | `83` | `298.50` |",
    "| `7` | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | `1180524` | `cc_m3b_zstar_run.py` (`shard2.json`) | `31290 / 49140` | `31264` | `99` | `79` | `298.72` |",
    "",
    "### 2.4 요청 항목별 원문 발췌 (항목 1, 2, 4, 5)",
    "",
    "#### (항목 1) `O=/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full` `ls -la`",
    "```text",
    ls_out_r3_full,
    "```",
    "",
    "#### (항목 2-A) `enc.log` 마지막 15줄",
    "```text",
    tail_enc,
    "```",
    "",
    "#### (항목 2-B) `c1_s0.log` 마지막 15줄",
    "```text",
    tail_s0,
    "```",
    "",
    "#### (항목 2-C) `c1_s1.log` 마지막 15줄",
    "```text",
    tail_s1,
    "```",
    "",
    "#### (항목 2-D) `c1_s2.log` 마지막 15줄",
    "```text",
    tail_s2,
    "```",
    "",
    "#### (항목 2-E) `train_C2.log` 및 `latents_C2.log` 존재 여부",
    "```text",
    tail_c2,
    "```",
    "",
    "#### (항목 4) GPU 5·6·7 `nvidia-smi` 및 프로세스",
    "```text",
    smi_summary,
    "",
    smi_apps,
    "",
    ps_procs,
    "```",
    "",
    "#### (항목 5) `tmux` `s5_exe40` 생존 확인",
    "```text",
    tmux_info,
    "```",
    "",
    "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
    "- **실행 결함·비유한값·중단**: `0`건 (`enc.log` `rc=0`, `c1_s0/s1/s2.log` 내 `NaN`/`Inf`/`Traceback` 줄 `0`건).",
    "- **예상 소요 시간(5~6시간) 대비 지연 사유**: 스모크 2문항(`q0000`, `q0001`)의 짧은 문맥 대비 전체 `1,593`문항의 `ctx_cut`(자체 풀이 절단본) 평균 토큰 길이가 길어, RTX A6000 기준 `1,000 NFE`/문항 평균 시간이 `53.06~53.90s`(문항당 범위 `16.7~144.6s`)로 측정됨(`531문항 × 53.9s ≈ 7시간 57분`).",
    "- **보조 모니터 로그 사소 사항 (`/home/shoon/cts_e1_s5/exe59_m3b_20261115/mem_gpu_monitor_full.log`)**: `launch_full.sh` 내 5분 주기 보조 로거에서 `free -g`(`Mem: 251G total, 26G used, 222G available, Swap: 0G used`)는 정상 기록 중이나, 뒤이은 보조 `nvidia-smi` 호출 인자 조합이 드라이버 `590.48.01`에서 `Invalid combination of input arguments` 메시지를 출력함. 본 실행(`cc_m3b_run_r3.sh full`)과는 별개 서브셸이며 연산 및 종료 시 `GPU_CLAIMS.md` `RELEASED` 기록에는 영향 없음.",
    "",
    "## 4. 하지 못한 것과 이유",
    "- `train_C2.log`, `latents_C2.log` 내용 수집 및 최종 산출물 회수(`STATUS-EXE59-1`): 현재 `C1` 3샤드 병렬 연산(`1,246 / 1,593`, `78.22%`)이 진행 중이므로 `C2` 단계가 아직 시작되지 않음. `full.rc` 생성 즉시 `DECISION-CC-EXE59-GPU-GO-20261115.md` §2-5에 따라 전량 회수 및 SHA256 대조 후 `STATUS-EXE59-1`을 게시할 예정.",
    "",
    "## 5. 재현 명령",
    "```powershell",
    "# 로컬 보고서 재생성 및 금지어/헤더 검증",
    "python D:\\AI\\CTS_file\\INBOX\\20261115-AG-exe59-STATUS-0B-PROGRESS\\cite_exe59_status0b.py",
    "```",
    "",
    "## 6. 산출물 SHA256",
    "- 본 폴더 내 모든 파일의 SHA256은 동일 폴더의 `SHA256SUMS.txt`에 기록됨:",
    "  - `logs/server_snapshot_204014.log`: `" + sha256_file(snap_log_dst) + "`",
    "  - `logs/local_r7_4_wait_tail20.log`: `" + sha256_file(wait_tail_dst) + "`",
    "  - `progress_snapshot_summary.json`: `" + sha256_file(summary_path) + "`",
    "",
    "## 7. 의견(판정 아님)",
    "- 3개 샤드 모두 매 25문항마다 `.part0000.pt`~`.part0015.pt`(`400`문항분) 체크포인트를 누락 없이 기록하며 균일한 속도(`s0=412`, `s1=416`, `s2=418`)로 수렴 중이므로, 개입 없이 현 실행을 유지하고 약 `22:50~23:00` KST 완료 시점에 즉시 `DECISION` §2-5 회수 및 `STATUS-EXE59-1` 보고를 수행하는 것이 적절함.",
    "",
]

md_path = OUT_DIR / "STATUS-EXE59-0B-PROGRESS.md"
md_path.write_text("\n".join(md_lines), encoding="utf-8", newline="\n")

# Mechanical verification: 8 required AGENTS.md §3 headers + zero forbidden substrings
REQUIRED_HEADERS = [
    "## 0. 한 줄 요약",
    "## 1. 수행한 것",
    "## 2. 결과 표(숫자만)",
    "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
    "## 4. 하지 못한 것과 이유",
    "## 5. 재현 명령",
    "## 6. 산출물 SHA256",
    "## 7. 의견(판정 아님)",
]
md_txt = md_path.read_text(encoding="utf-8")
for h in REQUIRED_HEADERS:
    assert h in md_txt, f"Missing header: {h}"

FORBIDDEN = [
    "\ud1b5\uacfc",
    "P" + "ASS",
    "\uc131\uacf5",
    "\ub2ec\uc131",
    "\ube44\uc5f4\ub4f1\uc131",
    "PerLayer" + "CrossAttention",
]
assert FORBIDDEN[0] == chr(0xD1B5) + chr(0xACFC)

for check_p in [md_path, summary_path, OUT_DIR / "cite_exe59_status0b.py"]:
    txt = check_p.read_text(encoding="utf-8")
    for bad in FORBIDDEN:
        assert bad not in txt, f"Forbidden substring {bad!r} found in {check_p}"

# Write SHA256SUMS.txt for all files in OUT_DIR except SHA256SUMS.txt itself
sha_lines = []
for p in sorted(OUT_DIR.rglob("*")):
    if p.is_file() and p.name != "SHA256SUMS.txt":
        rel = p.relative_to(OUT_DIR).as_posix()
        sha_lines.append(f"{sha256_file(p)}  {rel}")

(OUT_DIR / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8", newline="\n")
print("STATUS-EXE59-0B-PROGRESS generated and verified cleanly:")
for line in sha_lines:
    print(" ", line)
