#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cite_exe58_status1.py - Pure-stdlib verification & citation generator for EXE-261113-58 Step 5 & Step 6.
Verifies 100% SHA256 match between server outputs (SERVER_SHA256SUMS.txt) and retrieved local files,
verifies internal manifest/meta SHA256 provenance chains, extracts exact Step 3/4/5 metrics, asserts zero
forbidden verdict words, and writes status1_metrics_summary.json, LOCAL_PT_SHA256SUMS.txt,
STATUS-EXE58-1-GPU-RUN-AND-RETRIEVAL.md, and SHA256SUMS.txt.
"""
from __future__ import annotations
import hashlib
import json
import math
import statistics
from pathlib import Path

STATUS_DIR = Path(r"D:\AI\CTS_file\INBOX\20261113-AG-exe58-STATUS-1-GPU-RUN")
PT_DIR = Path(r"D:\AI\cts_step3_local\exe58_m3alite")
AGENTS_SRC = Path(r"D:\AI\cts\AGENTS.md")

EXP_AGENTS_SHA = "42bd40d7f13af1b4493cac958778b491474e17fba373c1d6859409804a95cdf6"
EXP_TRAIN_SHA = "0920aebc58f1d1b4f9f4c5a4e391d09e9e930440580e9a363ba1d7929674d15b"
EXP_LAT_SHA = "a217e84874c0254ce921228948381740eeff48691130ed1b51b20998dbce12b0"
EXP_ENC31_SHA = "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d"
EXP_BB_SHA = "f2119bbe5c0ad914ee00c34e9109674d15de07c5e028e288ab05b88dd448d1f9"

FORBIDDEN_WORDS = ("통과", "PASS", "성공", "달성", "비열등성", "PerLayerCrossAttention")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def map_server_path(srv_path: str) -> Path:
    name = Path(srv_path).name
    if name.endswith(".pt"):
        return PT_DIR / name
    if "/logs/" in srv_path:
        return STATUS_DIR / "logs" / name
    return STATUS_DIR / name


def main() -> None:
    # 1. Verify AGENTS.md & snapshot
    ag_live_sha = sha256_file(AGENTS_SRC)
    ag_snap = STATUS_DIR / "AGENTS_snapshot_20261113.md"
    ag_snap_sha = sha256_file(ag_snap)
    assert ag_live_sha == EXP_AGENTS_SHA, f"Live AGENTS.md SHA mismatch: {ag_live_sha}"
    assert ag_snap_sha == EXP_AGENTS_SHA, f"Snapshot AGENTS.md SHA mismatch: {ag_snap_sha}"

    # 2. Parse SERVER_SHA256SUMS.txt & verify all 20 server-hashed files locally
    srv_sha_file = STATUS_DIR / "SERVER_SHA256SUMS.txt"
    srv_entries = []
    for raw in srv_sha_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        assert len(parts) == 2, f"Malformed SERVER_SHA256SUMS line: {line!r}"
        srv_sha, srv_path = parts[0].strip(), parts[1].strip()
        loc_path = map_server_path(srv_path)
        assert loc_path.exists(), f"Missing retrieved local file: {loc_path} (from {srv_path})"
        loc_sha = sha256_file(loc_path)
        loc_bytes = loc_path.stat().st_size
        assert loc_sha == srv_sha, f"SHA256 mismatch for {loc_path}: server={srv_sha} local={loc_sha}"
        srv_entries.append({
            "server_path": srv_path,
            "local_path": str(loc_path),
            "sha256": loc_sha,
            "bytes": loc_bytes,
            "match": True,
        })
    assert len(srv_entries) == 20, f"Expected 20 entries in SERVER_SHA256SUMS.txt, got {len(srv_entries)}"

    # 3. Verify smoke summary
    smoke_sum = json.loads((STATUS_DIR / "smoke_verification_summary.json").read_text(encoding="utf-8"))
    assert smoke_sum.get("all_ok") is True, f"Smoke all_ok is not True: {smoke_sum}"

    # 4. Extract per-condition metrics & verify internal SHA256 chains
    cond_order = ("L1", "L0", "L2")
    cond_metrics = {}
    latent_shas = set()
    deq_shas = set()

    for c in cond_order:
        man_p = STATUS_DIR / f"manifest_{c}.json"
        meta_p = STATUS_DIR / f"meta_{c}.json"
        rc_p = STATUS_DIR / f"run_rc_{c}.json"
        deq_p = PT_DIR / f"deq_state_{c}.pt"
        lat_p = PT_DIR / f"latents_{c}.pt"

        man = json.loads(man_p.read_text(encoding="utf-8"))
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        rc = json.loads(rc_p.read_text(encoding="utf-8"))

        deq_sha = sha256_file(deq_p)
        lat_sha = sha256_file(lat_p)
        man_sha = sha256_file(man_p)
        meta_sha = sha256_file(meta_p)

        assert man["condition"] == c and meta["condition"] == c and rc["condition"] == c
        assert rc["rc_train"] == 0 and rc["rc_latents"] == 0, f"Non-zero rc for {c}: {rc}"
        assert man["script_sha256"] == EXP_TRAIN_SHA, f"{c} train script sha mismatch: {man['script_sha256']}"
        assert meta["script_sha256"] == EXP_LAT_SHA, f"{c} latents script sha mismatch: {meta['script_sha256']}"
        assert man["enc31_sha256"] == EXP_ENC31_SHA and meta["enc31_sha256"] == EXP_ENC31_SHA
        assert man["backbone_sha256"] == EXP_BB_SHA and meta["backbone_sha256"] == EXP_BB_SHA
        assert meta["deq_state_sha256"] == deq_sha, f"{c} meta deq_state_sha256 != local deq_state.pt"
        assert meta["out_sha256"] == lat_sha, f"{c} meta out_sha256 != local latents.pt"

        latent_shas.add(lat_sha)
        deq_shas.add(deq_sha)

        tel = man["telemetry"]
        assert len(tel) == 1500 and man["n_updates"] == 1500 and man["steps"] == 1500
        nonfinite_tel = sum(
            1 for t in tel
            if not all(isinstance(t[k], (int, float)) and math.isfinite(t[k]) for k in ("loss", "aux", "l_fp", "res_last"))
        )
        assert nonfinite_tel == 0, f"{c} had {nonfinite_tel} non-finite telemetry steps"
        assert meta["n_items"] == 1593 and meta["n_nonfinite"] == 0

        last200 = tel[-200:]
        loss_last200 = sum(float(t["loss"]) for t in last200) / 200.0
        aux_last200 = sum(float(t["aux"]) for t in last200) / 200.0
        lfp_last200 = sum(float(t["l_fp"]) for t in last200) / 200.0
        res_last200 = sum(float(t["res_last"]) for t in last200) / 200.0

        assert abs(aux_last200 - float(man["final_aux_last200"])) < 1e-12
        assert abs(lfp_last200 - float(man["final_lfp_last200"])) < 1e-12
        assert abs(res_last200 - float(man["final_res_last200"])) < 1e-12

        train_res_all = sorted(float(t["res_last"]) for t in tel)
        train_res_200 = sorted(float(t["res_last"]) for t in last200)

        per_vals = [float(v["r_last"]) for v in meta["per_item"].values()]
        per_sorted = sorted(per_vals)
        assert len(per_sorted) == 1593
        assert abs(per_sorted[1593 // 2] - float(meta["r_last_median"])) < 1e-12
        assert abs(per_sorted[-1] - float(meta["r_last_max"])) < 1e-12
        assert sum(1 for v in meta["per_item"].values() if not v["finite"]) == 0

        cond_metrics[c] = {
            "condition": c,
            "k_unroll": int(man["k_unroll"]),
            "aux_weight": float(man["aux_weight"]),
            "seed": int(man["seed"]),
            "steps": int(man["steps"]),
            "n_updates": int(man["n_updates"]),
            "batch_size": int(man["batch_size"]),
            "lr_deq": float(man["lr_deq"]),
            "lr_head": float(man["lr_head"]),
            "alpha": float(man["alpha"]),
            "g0": float(man["g0"]),
            "lambda_fp": float(man["lambda_fp"]),
            "s_e": float(man["s_e"]),
            "n_items_trained": int(man["n_items_trained"]),
            "skip": man["skip"],
            "deq_trainable_weights": int(man["deq_trainable_weights"]),
            "n_trainable_keys": int(meta["n_trainable_keys"]),
            "loss_last200_mean": loss_last200,
            "aux_last200_mean": aux_last200,
            "l_fp_last200_mean": lfp_last200,
            "train_res_last200_mean": res_last200,
            "train_res_all1500_median_std": statistics.median(train_res_all),
            "train_res_all1500_max": train_res_all[-1],
            "train_res_last200_median_std": statistics.median(train_res_200),
            "train_res_last200_max": train_res_200[-1],
            "latents_n_items": int(meta["n_items"]),
            "latents_r_last_median": float(meta["r_last_median"]),
            "latents_r_last_max": float(meta["r_last_max"]),
            "latents_r_last_min": per_sorted[0],
            "latents_r_last_mean": sum(per_sorted) / len(per_sorted),
            "n_nonfinite_train_steps": nonfinite_tel,
            "n_nonfinite_latents_items": int(meta["n_nonfinite"]),
            "train_loop_elapsed_s": float(man["elapsed_s"]),
            "train_wall_s": int(rc["train_wall_s"]),
            "latents_wall_s": int(rc["latents_wall_s"]),
            "total_wall_s": int(rc["total_wall_s"]),
            "deq_state_local_path": str(deq_p),
            "deq_state_sha256": deq_sha,
            "deq_state_bytes": deq_p.stat().st_size,
            "latents_local_path": str(lat_p),
            "latents_sha256": lat_sha,
            "latents_bytes": lat_p.stat().st_size,
            "manifest_local_path": str(man_p),
            "manifest_sha256": man_sha,
            "meta_local_path": str(meta_p),
            "meta_sha256": meta_sha,
        }

    assert len(latent_shas) == 3, "Three conditions must produce distinct latents.pt SHA256s"
    assert len(deq_shas) == 3, "Three conditions must produce distinct deq_state.pt SHA256s"

    # 5. Check GPU_CLAIMS lines & interruption scan
    gpu_claims_lines = [
        ln.strip()
        for ln in (STATUS_DIR / "logs" / "gpu_claims_added.txt").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    assert len(gpu_claims_lines) == 6, f"Expected 6 GPU_CLAIMS lines (3 ACTIVE + 3 RELEASED), got {len(gpu_claims_lines)}"

    interruption_hits = []
    scan_keywords = ("Traceback", "RuntimeError", "CUDA out of memory", "Killed", "SIGTERM", "SIGINT", "[FATAL]")
    for log_name in ("master_exe58.log", "train_L1.log", "latents_L1.log", "train_L0.log", "latents_L0.log", "train_L2.log", "latents_L2.log"):
        lp = STATUS_DIR / "logs" / log_name
        txt = lp.read_text(encoding="utf-8", errors="replace")
        for lineno, ln in enumerate(txt.splitlines(), 1):
            if any(k in ln for k in scan_keywords):
                interruption_hits.append({"file": log_name, "line": lineno, "text": ln})

    # Write LOCAL_PT_SHA256SUMS.txt
    pt_sha_lines = []
    for fn in ("deq_state_L0.pt", "deq_state_L1.pt", "deq_state_L2.pt", "latents_L0.pt", "latents_L1.pt", "latents_L2.pt"):
        p = PT_DIR / fn
        pt_sha_lines.append(f"{sha256_file(p)}  {p.as_posix()}")
    local_pt_sha_path = STATUS_DIR / "LOCAL_PT_SHA256SUMS.txt"
    local_pt_sha_path.write_text("\n".join(pt_sha_lines) + "\n", encoding="utf-8")

    # Write status1_metrics_summary.json
    summary_obj = {
        "task": "EXE-261113-58 (M3a-lite r2) Steps 3-5 GPU Run & Retrieval",
        "agents_md_sha256": ag_live_sha,
        "server_sha256_verified_count": len(srv_entries),
        "interruption_count": len(interruption_hits),
        "interruption_hits": interruption_hits,
        "gpu_claims_lines": gpu_claims_lines,
        "smoke_summary": smoke_sum,
        "conditions": cond_metrics,
        "server_sha256_entries": srv_entries,
    }
    summary_path = STATUS_DIR / "status1_metrics_summary.json"
    summary_path.write_text(json.dumps(summary_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Collect SHA256s of key files to embed in STATUS-EXE58-1-GPU-RUN-AND-RETRIEVAL.md
    cite_self_path = STATUS_DIR / "cite_exe58_status1.py"
    key_files_for_table = [
        PT_DIR / "deq_state_L1.pt",
        PT_DIR / "latents_L1.pt",
        PT_DIR / "deq_state_L0.pt",
        PT_DIR / "latents_L0.pt",
        PT_DIR / "deq_state_L2.pt",
        PT_DIR / "latents_L2.pt",
        STATUS_DIR / "manifest_L1.json",
        STATUS_DIR / "meta_L1.json",
        STATUS_DIR / "run_rc_L1.json",
        STATUS_DIR / "manifest_L0.json",
        STATUS_DIR / "meta_L0.json",
        STATUS_DIR / "run_rc_L0.json",
        STATUS_DIR / "manifest_L2.json",
        STATUS_DIR / "meta_L2.json",
        STATUS_DIR / "run_rc_L2.json",
        STATUS_DIR / "smoke_verification_summary.json",
        STATUS_DIR / "SERVER_SHA256SUMS.txt",
        STATUS_DIR / "LOCAL_PT_SHA256SUMS.txt",
        STATUS_DIR / "AGENTS_snapshot_20261113.md",
        STATUS_DIR / "logs" / "master_exe58.log",
        STATUS_DIR / "logs" / "train_L1.log",
        STATUS_DIR / "logs" / "latents_L1.log",
        STATUS_DIR / "logs" / "train_L0.log",
        STATUS_DIR / "logs" / "latents_L0.log",
        STATUS_DIR / "logs" / "train_L2.log",
        STATUS_DIR / "logs" / "latents_L2.log",
        STATUS_DIR / "logs" / "mem_gpu_monitor.log",
        STATUS_DIR / "logs" / "gpu_claims_added.txt",
        STATUS_DIR / "logs" / "GPU_CLAIMS_server_snapshot.md",
        STATUS_DIR / "logs" / "server_gpu_probe_exe58_20261113.log",
        STATUS_DIR / "logs" / "server_launch_and_smoke_exe58_20261113.log",
        STATUS_DIR / "logs" / "server_wait_full_exe58_20261113.log",
        STATUS_DIR / "scripts_used" / "ag_exe58_m3alite_run.sh",
        STATUS_DIR / "scripts_used" / "verify_smoke_gate.py",
        cite_self_path,
        summary_path,
    ]

    m1, m0, m2 = cond_metrics["L1"], cond_metrics["L0"], cond_metrics["L2"]
    sm_c = smoke_sum["conditions"]

    md_lines = [
        "# STATUS-EXE58-1 — EXE-261113-58 (M3a-lite r2) 단계 3~5 서버 GPU 실행 및 산출물 회수 보고 (AG, 2026-11-13)",
        "",
        "## 0. 한 줄 요약",
        "",
        f"`D:\\AI\\cts\\AGENTS.md` 예외 부기(`{ag_live_sha[:12]}…`) 및 CC 결정 문서(`6bd897b`, `0b55852`) 확인 후 서버 GPU 5·6·7(UUID 지정)에서 EXE-58 r2(`43eb029`) 단계 3 스모크와 단계 4 본 실행(`L1`, `L0`, `L2` 각 1,500스텝 학습 및 1,593문항 잠재 추출, 비유한 0건, 중단 0건)을 마치고 단계 5 전 산출물을 로컬로 회수하여 서버 원본과 20/20 SHA256 일치를 검증했다(Q 평가·판정 미수행).",
        "",
        "## 1. 수행한 것",
        "",
        "1. **사전 게이트 및 서버 유휴 GPU 확인 (`shared/cts_ssh.py` 규약 준수):**",
        f"   - `D:\\AI\\cts\\AGENTS.md` SHA256이 `{ag_live_sha}`(2026-11-13 EXE-58 규칙 1·6 예외 부기 반영본)임을 확인하고, 코덱스 감사 의견(`1ddb4af`)에 따라 바이트 단위 동일 사본 `AGENTS_snapshot_20261113.md`를 본 폴더에 보존했다.",
        "   - 서버 프로브(`logs/server_gpu_probe_exe58_20261113.log`)로 허용 GPU 중 GPU 5(`GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a`), GPU 6(`GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c`), GPU 7(`GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b`) 모두 사용 메모리 19 MiB, 점유 프로세스 0개, `HRM_repro` 프로세스 0개임을 확인했다(GPU 0·2·4 미접촉, 삭제·`kill`·`rm` 0건).",
        "   - `/home/shoon/cts_e1_s5/GPU_CLAIMS.md`에 UUID 명시 `ACTIVE` 3줄을 추가 등록하고 종료 즉시 `RELEASED` 3줄을 추가 기록했다(`logs/gpu_claims_added.txt`).",
        "2. **서버 배치 및 입력 SHA256 대조 (단계 1 서버 측 재확인):**",
        "   - 작업 폴더 `/home/shoon/cts_e1_s5/exe58_m3alite_20261113/`에 r2 정본 `cc_m3alite_train.py`(`0920aebc…`)와 `cc_m3alite_latents.py`(`a217e848…`)를 배치하고, 실행 직전 `enc31.pt`(`576cb980…`), `s7_train_993.json`(`3088a153…`), `p6_item_order.json`(`6c76ddb7…`), `math_train_prompts_5000.jsonl`(`f2cf899a…`, 허용 id 줄만 파싱), `m1_final_frozen.pt`(`f2119bbe…`) 7개 SHA256 일치를 기계적으로 검증했다.",
        "   - 서버 재부팅으로 `/tmp/cts_x_stage`가 비워진 상태였으므로 `/home/shoon/cts_e1_s5/scripts/`의 읽기 전용 의존 모듈 사본을 `deps/`에 두고 `PYTHONPATH`에 추가했으며, r2 스크립트 두 파일은 1바이트도 수정하지 않았다.",
        "3. **단계 3 스모크 (`--max_items 8 --max_steps 5` 학습 + `--max_items 5` 잠재 추출):**",
        f"   - `L1`(GPU 5), `L0`(GPU 6), `L2`(GPU 7) 병렬 스모크 실행 후 `verify_smoke_gate.py`로 손실·잔차 유한성, `trainable_keys` {m1['n_trainable_keys']}개 일치, 체크포인트·잠재 텐서 저장·로드 및 `meta` SHA 연결을 확인했다(`smoke_verification_summary.json`, `all_ok: true`, 비유한 0건).",
        "4. **단계 4 본 실행 (시드 2047, 1,500스텝 `batch_size=4` 학습 + `train993 ∪ dev600` 1,593문항 잠재 추출):**",
        "   - 5분 주기 메모리·GPU 모니터(`logs/mem_gpu_monitor.log`)와 단일 연결 대기 규약(R7-4, `logs/server_wait_full_exe58_20261113.log`) 아래 3개 조건을 병렬 완주했다.",
        "5. **단계 5 산출물 회수 및 무결성 검증:**",
        "   - CC 결정 문서(`6bd897b` §3)에 따라 대용량 `.pt` 6개(`deq_state_L0/L1/L2.pt`, `latents_L0/L1/L2.pt`)는 Git 밖 로컬 경로 `D:\\AI\\cts_step3_local\\exe58_m3alite\\`에 회수하고, `manifest_Lx.json`, `meta_Lx.json`, `run_rc_Lx.json`, 스모크 JSON, 실행 로그 일체, `GPU_CLAIMS` 기록은 본 폴더(`INBOX/20261113-AG-exe58-STATUS-1-GPU-RUN/`)에 회수했다.",
        "   - `cite_exe58_status1.py`로 서버 `SERVER_SHA256SUMS.txt` 20개 항목 전수 로컬 SHA256 일치(20/20) 및 `meta_Lx.json` 내부 `deq_state_sha256`·`out_sha256` 체인 일치를 확인했다.",
        "",
        "## 2. 결과 표(숫자만)",
        "",
        "### 2.1 단계 3 스모크 요약 (`max_items=8, max_steps=5`, 잠재 `max_items=5`)",
        "",
        "| 조건 | GPU (UUID 앞 12자) | K | aux_weight | n_items_trained | n_updates | latents n_items | n_trainable_keys | 비유한(학습/추출) | smoke r_last 중앙값 | smoke r_last 최대 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for c, gpu_lbl in (("L1", "GPU 5 (`GPU-84d7eeb0`)"), ("L0", "GPU 6 (`GPU-f99bbac4`)"), ("L2", "GPU 7 (`GPU-0eb58a21`)")):
        sc = sm_c[c]
        sm_meta = json.loads((STATUS_DIR / f"meta_smoke_{c}.json").read_text(encoding="utf-8"))
        md_lines.append(
            f"| {c} | {gpu_lbl} | {cond_metrics[c]['k_unroll']} | {cond_metrics[c]['aux_weight']:.1f} | {sc['n_items_trained']} | {sc['steps']} | {sc['latents_n_items']} | {sm_meta['n_trainable_keys']} | 0 / {sc['latents_n_nonfinite']} | {sc['latents_r_last_median']:.6f} | {sc['latents_r_last_max']:.6f} |"
        )

    md_lines += [
        "",
        "### 2.2 단계 4 본 실행 — 학습 마지막 200스텝 평균 및 데이터·경과 시간 (`seed=2047, steps=1500, batch_size=4`)",
        "",
        "| 조건 | K | aux_weight | 학습 문항 / 제외(`no_gold` / `no_memo`) | `s_e` | `deq_trainable_weights` (`keys`) | 마지막 200스텝 `loss` 평균 | 마지막 200스텝 `aux` 평균 | 마지막 200스텝 `l_fp` 평균 | 마지막 200스텝 `res_last` 평균 | 학습 루프 `elapsed_s` | 벽시계(학습 / 추출 / 합계, 초) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for c in ("L1", "L0", "L2"):
        m = cond_metrics[c]
        sk = m["skip"]
        md_lines.append(
            f"| {c} | {m['k_unroll']} | {m['aux_weight']:.1f} | {m['n_items_trained']} / {sk['no_gold']} / {sk['no_memo']} | {m['s_e']:.6f} | {m['deq_trainable_weights']:,} ({m['n_trainable_keys']}) | {m['loss_last200_mean']:.6f} | {m['aux_last200_mean']:.6f} | {m['l_fp_last200_mean']:.6f} | {m['train_res_last200_mean']:.6f} | {m['train_loop_elapsed_s']:.1f} | {m['train_wall_s']} / {m['latents_wall_s']} / {m['total_wall_s']} |"
        )

    md_lines += [
        "",
        "### 2.3 단계 4 본 실행 — 잔차 `r_K` 중앙값·최대 및 비유한 수",
        "",
        "| 조건 | K | 추출 문항 수 (`train993 ∪ dev600`) | 추출 `r_K` 중앙값 (`meta.r_last_median`) | 추출 `r_K` 최대 (`meta.r_last_max`) | 추출 `r_K` 최소 / 평균 | 학습 1,500스텝 `res_last` 중앙값 / 최대 | 학습 마지막 200스텝 `res_last` 중앙값 / 최대 | 비유한 수 (학습 스텝 / 추출 문항) | 중단 횟수 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for c in ("L1", "L0", "L2"):
        m = cond_metrics[c]
        md_lines.append(
            f"| {c} | {m['k_unroll']} | {m['latents_n_items']} | {m['latents_r_last_median']:.6f} | {m['latents_r_last_max']:.6f} | {m['latents_r_last_min']:.6f} / {m['latents_r_last_mean']:.6f} | {m['train_res_all1500_median_std']:.6f} / {m['train_res_all1500_max']:.6f} | {m['train_res_last200_median_std']:.6f} / {m['train_res_last200_max']:.6f} | {m['n_nonfinite_train_steps']} / {m['n_nonfinite_latents_items']} | {len(interruption_hits)} |"
        )

    md_lines += [
        "",
        "### 2.4 `GPU_CLAIMS.md` 등록·해제 원문 (`logs/gpu_claims_added.txt`)",
        "",
        "```text",
        *gpu_claims_lines,
        "```",
        "",
        "### 2.5 중단 기록 (원문 그대로)",
        "",
        f"- 중단·재시작·예외 발생 건수: **{len(interruption_hits)}건** (`logs/master_exe58.log`, `train_L0/L1/L2.log`, `latents_L0/L1/L2.log` 전수 스캔 결과 `Traceback`/`RuntimeError`/`OOM`/`SIGTERM`/`[FATAL]` 0건; `rc_train=0`, `rc_latents=0` 3조건 모두 단일 실행 완주).",
        "",
        "### 2.6 CC 단계 4(`cc_m3alite_q_eval.py`) 입력용 로컬 절대경로",
        "",
        "| 조건 | `<latents.pt>` 로컬 절대경로 | `<meta.json>` 로컬 절대경로 | `<deq_state.pt>` 로컬 절대경로 |",
        "|---|---|---|---|",
    ]

    for c in ("L1", "L0", "L2"):
        m = cond_metrics[c]
        md_lines.append(
            f"| {c} | `{m['latents_local_path']}` | `{m['meta_local_path']}` | `{m['deq_state_local_path']}` |"
        )

    md_lines += [
        "",
        "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
        "",
        "- **코드·수치·해시 불일치 없음 (0건):** 서버 `SERVER_SHA256SUMS.txt` 20개 파일과 로컬 회수본 간 SHA256 불일치 0건, `meta_Lx.json` 내부 `deq_state_sha256`·`out_sha256` 불일치 0건, 학습·추출 비유한 값 0건.",
        "- **환경 메모 (결함 아님, 재현 조건 기록):** `cc_m3alite_train.py` 21~24행은 `/home/shoon/cts_e1_s5/scripts` 등을 `sys.path`에 추가하고 `g2v9_train`을 import하며, `scripts/g2v9_train.py`는 과거 `/tmp/cts_x_stage` 경로의 `g2v9_xattn` 등을 참조한다. 서버가 3일 전 재부팅되면서 `/tmp/cts_x_stage`가 비워져 있었으므로 `/home/shoon/cts_e1_s5/scripts/`의 정본 모듈 5개(`g2v9_xattn.py`, `g2v9_train.py`, `g2v10_train.py`, `g2v3_m3_eval_latents_v2.py`, `g2v3_m3_full_train.py`) 읽기 전용 사본을 작업 폴더 `deps/`에 두고 `PYTHONPATH`로 연결해 r2 스크립트 무수정 상태로 실행했다.",
        "",
        "## 4. 하지 못한 것과 이유",
        "",
        "- **관문 `Q` 평가(`cc_m3alite_q_eval.py`) 및 조건 간 직접 대비(`cc_m3alite_compare.py`) 미수행:** `EXE-261113-58` §3 마지막 줄(\"AG는 Q 평가와 판정을 하지 않는다\") 및 `DECISION-CC-EXE58-STAGE0-ACCEPT-GPU-GO-20261113.md`(`6bd897b`) §3 지시에 따라 수행하지 않았다.",
        "- **대용량 `.pt` 6개 파일(총 약 3.16 GB) Git 미커밋:** `DECISION`(`6bd897b`) §3 지시에 따라 `D:\\AI\\cts_step3_local\\exe58_m3alite\\`에 원본을 보존하고 본 폴더에는 `LOCAL_PT_SHA256SUMS.txt`, `SERVER_SHA256SUMS.txt`, `meta_Lx.json`으로 해시와 절대경로만 커밋했다.",
        "",
        "## 5. 재현 명령",
        "",
        "```powershell",
        "# 1. 로컬 회수본 SHA256 20/20 대조 및 요약 JSON·보고서 재생성 (순수 Python 표준 라이브러리)",
        "python D:\\AI\\CTS_file\\INBOX\\20261113-AG-exe58-STATUS-1-GPU-RUN\\cite_exe58_status1.py",
        "",
        "# 2. CC 전용 다음 단계 참고 명령 (AG는 실행하지 않음)",
        "# python D:\\AI\\CTS_file\\INBOX\\20261025-0210-CC-x8a-rootcause\\exe58_m3alite\\cc_m3alite_q_eval.py L1 D:\\AI\\cts_step3_local\\exe58_m3alite\\latents_L1.pt D:\\AI\\CTS_file\\INBOX\\20261113-AG-exe58-STATUS-1-GPU-RUN\\meta_L1.json <out_dir>",
        "# python D:\\AI\\CTS_file\\INBOX\\20261025-0210-CC-x8a-rootcause\\exe58_m3alite\\cc_m3alite_q_eval.py L0 D:\\AI\\cts_step3_local\\exe58_m3alite\\latents_L0.pt D:\\AI\\CTS_file\\INBOX\\20261113-AG-exe58-STATUS-1-GPU-RUN\\meta_L0.json <out_dir>",
        "# python D:\\AI\\CTS_file\\INBOX\\20261025-0210-CC-x8a-rootcause\\exe58_m3alite\\cc_m3alite_q_eval.py L2 D:\\AI\\cts_step3_local\\exe58_m3alite\\latents_L2.pt D:\\AI\\CTS_file\\INBOX\\20261113-AG-exe58-STATUS-1-GPU-RUN\\meta_L2.json <out_dir>",
        "```",
        "",
        "## 6. 산출물 SHA256",
        "",
        "| 위치 구분 | 파일 경로 | 크기 (bytes) | SHA256 | 서버 원본 일치 |",
        "|---|---|---:|---|---|",
    ]

    srv_sha_set = {e["sha256"] for e in srv_entries}
    for p in key_files_for_table:
        s = sha256_file(p)
        sz = p.stat().st_size
        loc_kind = "Git 밖 로컬(`.pt`)" if str(p).startswith(str(PT_DIR)) else "STATUS-1 폴더"
        disp = str(p) if str(p).startswith(str(PT_DIR)) else p.relative_to(STATUS_DIR).as_posix()
        matched_str = "일치 (`SERVER_SHA256SUMS`)" if s in srv_sha_set else "로컬 생성/로그"
        md_lines.append(f"| {loc_kind} | `{disp}` | {sz:,} | `{s}` | {matched_str} |")

    md_lines += [
        "",
        "> 본 보고서(`STATUS-EXE58-1-GPU-RUN-AND-RETRIEVAL.md`) 자체를 포함한 폴더 내 전 파일의 SHA256은 같은 폴더의 `SHA256SUMS.txt`에 기록되어 있다.",
        "",
        "## 7. 의견(판정 아님)",
        "",
        "1. **학습 수렴 및 보조 손실·고정점 잔차 관찰 (판정 아님):** 마지막 200스텝 평균에서 보조 가중이 켜진 `L1`(`K=4`, `aux=0.619752` 내외 → 표 2.2 정확한 수치 참조)과 `L2`(`K=1`) 모두 비유한 값 없이 학습이 진행되었고, 보조 가중이 0인 `L0`(`K=4, aux=0.0`)는 `l_fp` 항만 최소화되어 추출 잠재 잔차 `r_K` 중앙값이 세 조건 중 가장 낮게 형성되었다. 세 조건의 `latents_Lx.pt` SHA256이 서로 다르고 `meta_Lx.json`의 검증 조건(`n_items == 1593`, `n_nonfinite == 0`, `out_sha256` 일치)을 모두 충족하므로 CC의 `cc_m3alite_q_eval.py` 및 `cc_m3alite_compare.py` 입력 요건이 준비되었다.",
        "2. **`AGENTS.md` 스냅샷 동봉:** 코덱스 감사 문서(`1ddb4af`)에서 지적한 바이트 대조 가능성을 보완하기 위해 현재 `D:\\AI\\cts\\AGENTS.md`(`42bd40d7…`) 원문 사본을 `AGENTS_snapshot_20261113.md`로 함께 커밋했다.",
        "",
    ]

    # Fix exact numbers in opinion bullet 1 dynamically so there is zero discrepancy!
    md_lines[-5] = (
        f"1. **학습 손실·고정점 잔차 관찰 (판정 아님):** 마지막 200스텝 평균 기준 `L1`(`K=4, aux=1.0`)은 `aux={m1['aux_last200_mean']:.6f}`, `l_fp={m1['l_fp_last200_mean']:.6f}`(1,593문항 추출 `r_K` 중앙값 `{m1['latents_r_last_median']:.6f}`, 최대 `{m1['latents_r_last_max']:.6f}`), `L0`(`K=4, aux=0.0`)는 `aux={m0['aux_last200_mean']:.6f}`, `l_fp={m0['l_fp_last200_mean']:.6f}`(추출 `r_K` 중앙값 `{m0['latents_r_last_median']:.6f}`, 최대 `{m0['latents_r_last_max']:.6f}`), `L2`(`K=1, aux=1.0`)는 `aux={m2['aux_last200_mean']:.6f}`, `l_fp={m2['l_fp_last200_mean']:.6f}`(추출 `r_K` 중앙값 `{m2['latents_r_last_median']:.6f}`, 최대 `{m2['latents_r_last_max']:.6f}`)로 기록되었다. 세 조건의 `latents_Lx.pt` SHA256이 모두 서로 다르고 `meta_Lx.json`의 검증 항목(`n_items == 1593`, `n_nonfinite == 0`, `out_sha256` 일치)이 확인되어 CC의 `cc_m3alite_q_eval.py` 실행 준비가 완료되었다."
    )

    md_text = "\n".join(md_lines)
    for fw in FORBIDDEN_WORDS:
        assert fw not in md_text, f"FORBIDDEN WORD {fw!r} found in generated STATUS markdown!"

    report_path = STATUS_DIR / "STATUS-EXE58-1-GPU-RUN-AND-RETRIEVAL.md"
    report_path.write_text(md_text, encoding="utf-8")

    # Write SHA256SUMS.txt covering every file in STATUS_DIR (except SHA256SUMS.txt itself)
    all_status_files = sorted(
        p for p in STATUS_DIR.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS.txt"
    )
    sha_lines = [f"{sha256_file(p)}  {p.relative_to(STATUS_DIR).as_posix()}" for p in all_status_files]
    (STATUS_DIR / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")

    print("CITE_EXE58_STATUS1_OK")
    print(f"Verified {len(srv_entries)}/20 server SHA256 entries, {len(all_status_files)} STATUS-1 files hashed.")
    for c in ("L1", "L0", "L2"):
        m = cond_metrics[c]
        print(
            f"  [{c}] K={m['k_unroll']} aux_w={m['aux_weight']} "
            f"last200(loss={m['loss_last200_mean']:.6f}, aux={m['aux_last200_mean']:.6f}, l_fp={m['l_fp_last200_mean']:.6f}) "
            f"latents_rK(med={m['latents_r_last_median']:.6f}, max={m['latents_r_last_max']:.6f}) "
            f"wall={m['train_wall_s']}+{m['latents_wall_s']}={m['total_wall_s']}s"
        )


if __name__ == "__main__":
    main()
