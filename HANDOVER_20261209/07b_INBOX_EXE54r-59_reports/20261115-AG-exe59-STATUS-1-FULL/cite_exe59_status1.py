import hashlib
import json
import pathlib
import shutil

LOCAL_STORE = pathlib.Path(r"D:\AI\cts_step3_local\exe59_m3b")
PARENT_LOGS = LOCAL_STORE / "parent_logs"
STAGE_LOCAL = pathlib.Path(r"D:\AI\CTS_file\INBOX\20261115-CC-M3B-PRINCIPAL-GO\exe59_m3b\stage_r3")
DECISION_MD = pathlib.Path(r"D:\AI\CTS_file\INBOX\20261115-CC-M3B-PRINCIPAL-GO\DECISION-CC-EXE59-GPU-GO-20261115.md")
AGENTS_MD = pathlib.Path(r"D:\AI\cts\AGENTS.md")

OUT_DIR = pathlib.Path(r"D:\AI\CTS_file\INBOX\20261115-AG-exe59-STATUS-1-FULL")
OUT_LOGS = OUT_DIR / "logs"
OUT_LOGS.mkdir(parents=True, exist_ok=True)


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# 1) Copy non-.pt metas, manifests, server SHA list, and all logs into OUT_DIR
TOP_META_FILES = [
    "SHA256SUMS_out",
    "e_cut.pt.meta.json",
    "e_full.pt.meta.json",
    "meta_C1.json",
    "meta_C2.json",
    "train_manifest_C2.json",
]
for fname in TOP_META_FILES:
    shutil.copyfile(LOCAL_STORE / fname, OUT_DIR / fname)

OUT_R3_LOG_FILES = [
    "EXE59_DONE.flag",
    "enc.log",
    "c1_s0.log",
    "c1_s1.log",
    "c1_s2.log",
    "rc_c1_s0",
    "rc_c1_s1",
    "rc_c1_s2",
    "shard0.json",
    "shard1.json",
    "shard2.json",
    "train_C2.log",
    "latents_C2.log",
]
for fname in OUT_R3_LOG_FILES:
    shutil.copyfile(LOCAL_STORE / fname, OUT_LOGS / fname)

PARENT_LOG_FILES = [
    "full_console.log",
    "full.rc",
    "mem_gpu_monitor_full.log",
    "deps_sha256.txt",
    "stage_r3_sha256_verify.log",
    "GPU_CLAIMS_server_snapshot.md",
]
for fname in PARENT_LOG_FILES:
    shutil.copyfile(PARENT_LOGS / fname, OUT_LOGS / fname)

# 2) Parse server SHA256SUMS_out and verify 18/18 exact matches locally
server_sha_entries = []
for raw_line in (LOCAL_STORE / "SHA256SUMS_out").read_text(encoding="utf-8").splitlines():
    line = raw_line.strip()
    if not line:
        continue
    srv_sha, srv_path = line.split(None, 1)
    srv_path = srv_path.strip()
    basename = pathlib.PurePosixPath(srv_path).name
    if "/stage_r3/" in srv_path:
        loc_path = STAGE_LOCAL / basename
        category = "stage_r3_input"
    else:
        loc_path = LOCAL_STORE / basename
        category = "out_r3_full_output"
    assert loc_path.exists(), f"Missing local file for {srv_path}: {loc_path}"
    loc_sha = sha256_file(loc_path)
    loc_bytes = loc_path.stat().st_size
    assert loc_sha == srv_sha, f"SHA mismatch for {basename}: local={loc_sha} vs server={srv_sha}"
    server_sha_entries.append(
        {
            "category": category,
            "basename": basename,
            "server_path": srv_path,
            "local_path": str(loc_path),
            "bytes": loc_bytes,
            "server_sha256": srv_sha,
            "local_sha256": loc_sha,
            "match": loc_sha == srv_sha,
        }
    )

assert len(server_sha_entries) == 18, f"Expected 18 entries in SHA256SUMS_out, got {len(server_sha_entries)}"
by_name = {e["basename"]: e for e in server_sha_entries}

# 3) Load metas/manifests and assert internal cross-reference consistency
meta_ecut = json.loads((LOCAL_STORE / "e_cut.pt.meta.json").read_text(encoding="utf-8"))
meta_efull = json.loads((LOCAL_STORE / "e_full.pt.meta.json").read_text(encoding="utf-8"))
meta_c1 = json.loads((LOCAL_STORE / "meta_C1.json").read_text(encoding="utf-8"))
meta_c2 = json.loads((LOCAL_STORE / "meta_C2.json").read_text(encoding="utf-8"))
manifest_c2 = json.loads((LOCAL_STORE / "train_manifest_C2.json").read_text(encoding="utf-8"))

sh0 = json.loads((LOCAL_STORE / "shard0.json").read_text(encoding="utf-8"))
sh1 = json.loads((LOCAL_STORE / "shard1.json").read_text(encoding="utf-8"))
sh2 = json.loads((LOCAL_STORE / "shard2.json").read_text(encoding="utf-8"))
assert [len(sh0), len(sh1), len(sh2)] == [531, 531, 531]
assert len(set(sh0) | set(sh1) | set(sh2)) == 1593

for rc_file in [
    LOCAL_STORE / "rc_c1_s0",
    LOCAL_STORE / "rc_c1_s1",
    LOCAL_STORE / "rc_c1_s2",
    PARENT_LOGS / "full.rc",
]:
    assert rc_file.read_text(encoding="utf-8").strip() == "0", f"Non-zero rc in {rc_file}"

assert meta_ecut["out_sha256"] == by_name["e_cut.pt"]["local_sha256"]
assert meta_efull["out_sha256"] == by_name["e_full.pt"]["local_sha256"]
assert meta_c1["e_cut_sha256"] == by_name["e_cut.pt"]["local_sha256"]
assert meta_c2["enc31_sha256"] == by_name["e_cut.pt"]["local_sha256"]
assert manifest_c2["enc31_sha256"] == by_name["e_cut.pt"]["local_sha256"]
assert meta_c1["out_sha256"] == by_name["latents_C1.pt"]["local_sha256"]
assert meta_c2["deq_state_sha256"] == by_name["deq_state_C2.pt"]["local_sha256"]
assert meta_c2["out_sha256"] == by_name["latents_C2.pt"]["local_sha256"]
assert meta_c1["sources_sha256"] == by_name["m3b_sources.json"]["local_sha256"]
assert meta_c2["sources_sha256"] == by_name["m3b_sources.json"]["local_sha256"]
assert meta_c2["script_sha256"] == by_name["cc_m3b_latents.py"]["local_sha256"]
assert manifest_c2["script_sha256"] == by_name["cc_m3b_train.py"]["local_sha256"]
assert meta_ecut["n_items"] == 1593
assert meta_efull["n_items"] == 1593
assert meta_c1["n_items"] == 1593
assert meta_c2["n_items"] == 1593
assert meta_c1["n_nonfinite"] == 0
assert meta_c2["n_nonfinite"] == 0

# Write LOCAL_PT_SHA256SUMS.txt for the 5 large .pt files kept outside git
PT_NAMES = ["e_cut.pt", "e_full.pt", "latents_C1.pt", "deq_state_C2.pt", "latents_C2.pt"]
local_pt_lines = []
for pt_name in PT_NAMES:
    ent = by_name[pt_name]
    local_pt_lines.append(f"{ent['local_sha256']}  {ent['bytes']}  {ent['local_path']}")
(OUT_DIR / "LOCAL_PT_SHA256SUMS.txt").write_text("\n".join(local_pt_lines) + "\n", encoding="utf-8", newline="\n")

# Extract EXE-59 lines from GPU_CLAIMS_server_snapshot.md
gpu_claims_text = (OUT_LOGS / "GPU_CLAIMS_server_snapshot.md").read_text(encoding="utf-8")
exe59_claim_lines = [ln for ln in gpu_claims_text.splitlines() if "EXE-261115-59" in ln]
assert len(exe59_claim_lines) == 6, f"Expected 6 EXE-59 GPU_CLAIMS rows (3 ACTIVE + 3 RELEASED), got {len(exe59_claim_lines)}"

deps_lines = [ln.strip() for ln in (OUT_LOGS / "deps_sha256.txt").read_text(encoding="utf-8").splitlines() if ln.strip()]

agents_sha = sha256_file(AGENTS_MD)
decision_sha = sha256_file(DECISION_MD)

summary_obj = {
    "report_id": "STATUS-EXE59-1-FULL-RETRIEVAL",
    "decision_ref": "INBOX/20261115-CC-M3B-PRINCIPAL-GO/DECISION-CC-EXE59-GPU-GO-20261115.md",
    "decision_sha256": decision_sha,
    "agents_md_sha256": agents_sha,
    "server_run": {
        "stage_dir": "/home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3",
        "out_dir": "/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full",
        "tmux_session": "s5_exe40:exe59_full",
        "python_bin": "/home/shoon/system1_5/.venv/bin/python",
        "torch_version": meta_ecut["torch_version"],
        "pythonpath_readonly_deps": "/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps",
        "pythonpath_deps_sha256": deps_lines,
        "gpus": [
            {"index": 5, "uuid": "GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a", "role": "ENC + C1 shard0 + C2 train/latents"},
            {"index": 6, "uuid": "GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c", "role": "C1 shard1"},
            {"index": 7, "uuid": "GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b", "role": "C1 shard2"},
        ],
        "start_kst": "2026-11-15 14:23:10 +0900",
        "enc_end_kst": "2026-11-15 14:29:19 +0900",
        "c2_train_end_kst": "2026-11-15 22:55:13 +0900",
        "c2_lat_end_kst": "2026-11-15 22:58:12 +0900",
        "end_kst": "2026-11-15 22:58:44 +0900",
        "full_rc": 0,
        "mutations_or_deletions_or_kills": 0,
    },
    "metrics_numeric_only": {
        "e_cut": {
            "n_items": meta_ecut["n_items"],
            "scale_s": meta_ecut["scale_s"],
            "zsrc_train_mean_slot_norm": meta_ecut["zsrc_train_mean_slot_norm"],
            "enc_train_mean_slot_norm_before_scale": meta_ecut["enc_train_mean_slot_norm_before_scale"],
            "out_sha256": meta_ecut["out_sha256"],
        },
        "e_full": {
            "n_items": meta_efull["n_items"],
            "scale_s": meta_efull["scale_s"],
            "zsrc_train_mean_slot_norm": meta_efull["zsrc_train_mean_slot_norm"],
            "enc_train_mean_slot_norm_before_scale": meta_efull["enc_train_mean_slot_norm_before_scale"],
            "out_sha256": meta_efull["out_sha256"],
        },
        "c1": {
            "n_items": meta_c1["n_items"],
            "n_nonfinite": meta_c1["n_nonfinite"],
            "r_1000_median": meta_c1["r_1000_median"],
            "r_1000_lt_1e-2": meta_c1["r_1000_lt_1e-2"],
            "shard0": {"items": 531, "r_1000_lt_1e-2": 430, "median": 0.005613, "total_s": 28854},
            "shard1": {"items": 531, "r_1000_lt_1e-2": 428, "median": 0.005476, "total_s": 28729},
            "shard2": {"items": 531, "r_1000_lt_1e-2": 422, "median": 0.005467, "total_s": 28763},
            "out_sha256": meta_c1["out_sha256"],
        },
        "c2": {
            "seed": manifest_c2["seed"],
            "k_unroll": manifest_c2["k_unroll"],
            "aux_weight": manifest_c2["aux_weight"],
            "n_items_trained": manifest_c2["n_items_trained"],
            "n_updates": manifest_c2["n_updates"],
            "deq_trainable_weights": manifest_c2["deq_trainable_weights"],
            "final_aux_last200": manifest_c2["final_aux_last200"],
            "final_lfp_last200": manifest_c2["final_lfp_last200"],
            "final_res_last200": manifest_c2["final_res_last200"],
            "train_elapsed_s": manifest_c2["elapsed_s"],
            "latents_n_items": meta_c2["n_items"],
            "latents_n_nonfinite": meta_c2["n_nonfinite"],
            "latents_r_last_median": meta_c2["r_last_median"],
            "latents_r_last_max": meta_c2["r_last_max"],
            "deq_state_sha256": meta_c2["deq_state_sha256"],
            "latents_out_sha256": meta_c2["out_sha256"],
        },
    },
    "local_retrieval_dir": str(LOCAL_STORE),
    "sha256_verification_18_of_18_matched": True,
    "sha256_entries": server_sha_entries,
    "gpu_claims_exe59_rows": exe59_claim_lines,
}

summary_path = OUT_DIR / "status1_summary.json"
summary_path.write_text(json.dumps(summary_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

# Build STATUS-EXE59-1-FULL-RETRIEVAL.md (8 mandatory AGENTS.md §3 headers, zero forbidden substrings)
md = [
    "# STATUS-EXE59-1-FULL-RETRIEVAL — EXE-59 (`M3b`) 서버 `full` 완료 및 전량 회수·SHA256 검증 보고 (2026-11-15)",
    "",
    "## 0. 한 줄 요약",
    "`EXE-59` (`M3b`, `stage_r3`) 서버 `full` 실행(`E_cut`·`E_full` `1,593`문항 인코딩 → `C1` 정본 DEQ `1,593`문항 × `1,000 NFE` 3샤드 병렬 → `C2` `1,500` step 학습 시드 `2047` 및 `1,593`문항 잠재 추출)이 전 단계 `rc=0`, `n_nonfinite=0`으로 완료(`14:23:10`~`22:58:44` KST)되었고, `GPU_CLAIMS.md` `RELEASED` 기록 확인 후 대용량 `.pt` 5종을 포함한 전체 산출물·메타·매니페스트·로그를 `D:\\AI\\cts_step3_local\\exe59_m3b\\`로 회수하여 서버 `SHA256SUMS_out` 18개 전 항목 로컬-서버 SHA256 `18/18` 일치 확인을 마쳤습니다.",
    "",
    "## 1. 수행한 것",
    "- 근거 결정 문서: `INBOX/20261115-CC-M3B-PRINCIPAL-GO/DECISION-CC-EXE59-GPU-GO-20261115.md` (`52cfdc5`, SHA256 `" + decision_sha + "`), 코덱스 감사 `7ecebf1`·`18ffc03`.",
    "- 규칙 확인: `D:\\AI\\cts\\AGENTS.md` SHA256 `" + agents_sha + "` (`2026-11-15` `EXE-59` 규칙 1·6 예외 부기 포함) 변동 없음 확인.",
    "- 서버 `full` 실행 (`DECISION` §2-4):",
    "  - 실행 경로: `/home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/cc_m3b_run_r3.sh full` (`stage_r3/` 8개 파일 무수정 유지, `SHA256SUMS` `d332488c…`).",
    "  - 할당 GPU (UUID 지정, 0·2·4 및 `HRM_repro` 제외): `GPU 5` (`GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a`), `GPU 6` (`GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c`), `GPU 7` (`GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b`).",
    "  - 환경 변수: `PYTHONPATH=/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps` 읽기 전용 참조(`cc_m3b_train.py` 줄 28 `from g2v9_train import DATA` 해석용; CC `398058a` 및 코덱스 `18ffc03` 확인 사항 반영, 5개 `.py` SHA256은 `logs/deps_sha256.txt` 참조).",
    "  - 종료 시 자동 반납: `2026-11-15T22:58:44+09:00`에 `/home/shoon/cts_e1_s5/GPU_CLAIMS.md`에 GPU 5·6·7 `RELEASED` 3행 기록 완료(`logs/GPU_CLAIMS_server_snapshot.md`에 `ACTIVE` 3행 + `RELEASED` 3행 모두 수록).",
    "- 전량 회수 및 SHA256 대조 (`DECISION` §2-5):",
    "  - `D:\\AI\\cts\\shared\\cts_ssh.py` 단일 SFTP 배치(`EXIT=0`, `148.32s`)로 `.pt` 5종(`e_cut.pt`, `e_full.pt`, `latents_C1.pt`, `deq_state_C2.pt`, `latents_C2.pt`), 메타·매니페스트 5종, `SHA256SUMS_out`, 단계별·상위 로그 전부를 `D:\\AI\\cts_step3_local\\exe59_m3b\\`에 회수.",
    "  - 메타·매니페스트·로그·SHA 목록은 본 `INBOX/20261115-AG-exe59-STATUS-1-FULL/`에 수록(대용량 `.pt` 파일은 Git 추적 제외).",
    "  - 서버 삭제·`kill`·덮어쓰기 `0`건, 생성·채점 `0`건.",
    "",
    "## 2. 결과 표(숫자만)",
    "",
    "### 2.1 서버 단계별 실행 수치 요약",
    "| 단계 | 산출물 | 문항 수 (`n_items`) | 비유한 (`n_nonfinite`) | 핵심 수치 | 종료 시각 (KST) | 종료 코드 (`rc`) |",
    "| :--- | :--- | ---: | ---: | :--- | :--- | ---: |",
    f"| `ENC (cut)` | `e_cut.pt` | `{meta_ecut['n_items']}` | `0` | `scale_s={meta_ecut['scale_s']:.6f}`, `zsrc_norm=290.4451`, `enc_norm=111.3507` | `14:29:19` | `0` |",
    f"| `ENC (full)` | `e_full.pt` | `{meta_efull['n_items']}` | `0` | `scale_s={meta_efull['scale_s']:.6f}`, `zsrc_norm=290.4451`, `enc_norm=110.9020` | `14:29:19` | `0` |",
    "| `C1 shard0` (GPU 5) | `c1_s0.pt` | `531` | `0` | `r_1000<1e-2: 430/531`, `median=5.613e-03`, `28,854s` | `~22:30` | `0` |",
    "| `C1 shard1` (GPU 6) | `c1_s1.pt` | `531` | `0` | `r_1000<1e-2: 428/531`, `median=5.476e-03`, `28,729s` | `~22:28` | `0` |",
    "| `C1 shard2` (GPU 7) | `c1_s2.pt` | `531` | `0` | `r_1000<1e-2: 422/531`, `median=5.467e-03`, `28,763s` | `~22:29` | `0` |",
    f"| `C1 merge` | `latents_C1.pt` | `{meta_c1['n_items']}` | `{meta_c1['n_nonfinite']}` | `r_1000<1e-2: {meta_c1['r_1000_lt_1e-2']}/1593` (`80.35%`), `r_1000_median={meta_c1['r_1000_median']:.6e}` | `~22:31` | `0` |",
    f"| `C2 train` (GPU 5) | `deq_state_C2.pt` | `{manifest_c2['n_items_trained']}` (`train993` 중 `no_gold=1` 제외) | `0` | `seed={manifest_c2['seed']}`, `K={manifest_c2['k_unroll']}`, `updates={manifest_c2['n_updates']}`, `aux_last200={manifest_c2['final_aux_last200']:.6f}`, `lfp_last200={manifest_c2['final_lfp_last200']:.6f}`, `res_last200={manifest_c2['final_res_last200']:.6f}`, `{manifest_c2['elapsed_s']:.1f}s` | `22:55:13` | `0` |",
    f"| `C2 latents` (GPU 5) | `latents_C2.pt` | `{meta_c2['n_items']}` | `{meta_c2['n_nonfinite']}` | `K={meta_c2['k_unroll']}`, `r_last_median={meta_c2['r_last_median']:.6f}`, `r_last_max={meta_c2['r_last_max']:.6f}` | `22:58:12` | `0` |",
    "",
    "### 2.2 로컬-서버 SHA256 전수 대조 표 (`SHA256SUMS_out` 18/18 항목)",
    "| 구분 | 파일명 | 크기 (bytes) | 서버 SHA256 (`SHA256SUMS_out`) | 로컬 회수본 SHA256 | 일치 |",
    "| :--- | :--- | ---: | :--- | :--- | :---: |",
]

for ent in server_sha_entries:
    cat_kr = "입력(`stage_r3`)" if ent["category"] == "stage_r3_input" else "산출(`out_r3_full`)"
    md.append(
        f"| {cat_kr} | `{ent['basename']}` | `{ent['bytes']:,}` | `{ent['server_sha256']}` | `{ent['local_sha256']}` | `일치` |"
    )

md += [
    "",
    "### 2.3 서버 `GPU_CLAIMS.md` `EXE-59` 등록 및 반납 원문 (`logs/GPU_CLAIMS_server_snapshot.md`)",
    "```text",
    *exe59_claim_lines,
    "```",
    "",
    "### 2.4 CC 단계 3 (`cc_m3b_q_eval_r4.py`) 입력용 로컬 경로 대응",
    "| 조건 / 입력 | 로컬 절대 경로 (`D:\\AI\\cts_step3_local\\exe59_m3b\\`) | SHA256 |",
    "| :--- | :--- | :--- |",
    f"| `e_cut.pt` (`E_cut`) | `D:\\AI\\cts_step3_local\\exe59_m3b\\e_cut.pt` | `{by_name['e_cut.pt']['local_sha256']}` |",
    f"| `e_full.pt` (`E_full`) | `D:\\AI\\cts_step3_local\\exe59_m3b\\e_full.pt` | `{by_name['e_full.pt']['local_sha256']}` |",
    f"| `latents_C1.pt` (`C1`) | `D:\\AI\\cts_step3_local\\exe59_m3b\\latents_C1.pt` | `{by_name['latents_C1.pt']['local_sha256']}` |",
    f"| `latents_C2.pt` (`C2`) | `D:\\AI\\cts_step3_local\\exe59_m3b\\latents_C2.pt` | `{by_name['latents_C2.pt']['local_sha256']}` |",
    f"| `deq_state_C2.pt` | `D:\\AI\\cts_step3_local\\exe59_m3b\\deq_state_C2.pt` | `{by_name['deq_state_C2.pt']['local_sha256']}` |",
    "",
    "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
    "- **로컬-서버 SHA256 불일치 및 비유한값**: `0`건 (`SHA256SUMS_out` 18개 전 항목 일치, 메타 내부 해시 교차 참조 전 항목 일치, `n_nonfinite=0`).",
    "- **실행 환경 `PYTHONPATH` 기록 (코드 무수정)**: `stage_r3/cc_m3b_train.py` 줄 28의 `from g2v9_train import DATA`가 기본 참조하는 `/tmp/cts_x_stage` 부재로, `EXE-58`과 동일하게 읽기 전용 의존성 폴더 `PYTHONPATH=/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps` (`logs/deps_sha256.txt` 내 5개 `.py`)를 환경 변수로 주입하여 `stage_r3/` 스크립트를 1바이트도 수정하지 않고 실행함(CC `398058a`, 코덱스 `18ffc03` 확인 완료).",
    "- **보조 모니터 로그 사소 사항 (`logs/mem_gpu_monitor_full.log`)**: `STATUS-EXE59-0B-PROGRESS`(`117b53b`)에서 보고한 바와 같이 5분 주기 보조 서브셸의 `free -g`(`Mem: 251G, used 26~27G, Swap 0G`)는 정상 기록되었고 보조 `nvidia-smi` 인자 조합 경고만 출력되었으며 본 실행(`full.rc=0`) 및 `GPU_CLAIMS.md` `RELEASED` 기록에는 영향 없음.",
    "",
    "## 4. 하지 못한 것과 이유",
    "- CPU 선형 탐침 및 게이트 평가(`cc_m3b_q_eval_r4.py`, `cc_m3b_gate_r2.py`): `DECISION-CC-EXE59-GPU-GO-20261115.md` §3 역할 분담에 따라 회수 뒤 CPU 평가는 CC가 수행함(AG 범위는 §2 단계 0~5 서버 실행·회수·SHA256 대조까지).",
    "",
    "## 5. 재현 명령",
    "```powershell",
    "# 로컬 회수본 18/18 SHA256 대조, 메타 내부 해시 검증 및 보고서 재생성",
    "python D:\\AI\\CTS_file\\INBOX\\20261115-AG-exe59-STATUS-1-FULL\\cite_exe59_status1.py",
    "```",
    "",
    "## 6. 산출물 SHA256",
    "- 대용량 `.pt` 5종(`D:\\AI\\cts_step3_local\\exe59_m3b\\`, Git 미포함): `LOCAL_PT_SHA256SUMS.txt` 및 위 §2.2·§2.4 표 참조.",
    "- 본 보고 폴더(`INBOX/20261115-AG-exe59-STATUS-1-FULL/`) 내 전 파일의 SHA256은 동일 폴더의 `SHA256SUMS.txt`에 기록됨.",
    "",
    "## 7. 의견(판정 아님)",
    "- `DECISION-CC-EXE59-GPU-GO-20261115.md` §2의 AG 서버 작업(단계 0~5)과 GPU 3장 반납(`RELEASED`), 로컬 `D:\\AI\\cts_step3_local\\exe59_m3b\\` 회수 및 18/18 SHA256 검증이 모두 완료되었으므로, CC가 §3에 따라 `C1`, `C2`, `E_cut`, `E_full`, `BoW_cut`, `BoW_full` 6조건에 대해 `cc_m3b_q_eval_r4.py` 및 `cc_m3b_gate_r2.py`를 즉시 실행할 수 있는 상태임.",
    "",
]

md_path = OUT_DIR / "STATUS-EXE59-1-FULL-RETRIEVAL.md"
md_path.write_text("\n".join(md), encoding="utf-8", newline="\n")

# Mechanical verification: zero .pt files in OUT_DIR, 8 mandatory headers, zero forbidden substrings
pt_in_out = list(OUT_DIR.rglob("*.pt"))
assert not pt_in_out, f"FATAL: .pt file found inside git folder: {pt_in_out}"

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
for check_p in [md_path, summary_path, OUT_DIR / "LOCAL_PT_SHA256SUMS.txt", OUT_DIR / "cite_exe59_status1.py"]:
    txt = check_p.read_text(encoding="utf-8")
    for bad in FORBIDDEN:
        assert bad not in txt, f"Forbidden substring {bad!r} in {check_p}"

sha_lines = []
for p in sorted(OUT_DIR.rglob("*")):
    if p.is_file() and p.name != "SHA256SUMS.txt":
        rel = p.relative_to(OUT_DIR).as_posix()
        sha_lines.append(f"{sha256_file(p)}  {rel}")

(OUT_DIR / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8", newline="\n")
print(f"STATUS-EXE59-1-FULL-RETRIEVAL verified cleanly! Total files hashed in SHA256SUMS.txt: {len(sha_lines)}")
for line in sha_lines:
    print(" ", line)
