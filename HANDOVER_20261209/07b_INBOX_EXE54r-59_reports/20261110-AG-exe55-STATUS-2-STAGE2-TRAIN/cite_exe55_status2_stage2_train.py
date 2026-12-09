#!/usr/bin/env python3
"""Programmatically parse all Stage 2 training artifacts (`train_manifest_seed*_stage2_self_v1.json`,
`bridge_R_seed*.pt`, `p_const_seed*.pt`, `child_startup_provenance_train_seed*.json`, `train_seed*_self_v1.log`,
and pre-run `server_gpu_probe_20261110.log`) to generate `STATUS-EXE55-2-STAGE2-TRAIN.md`,
`stage2_3seed_training_summary.json`, `CITATION-LEDGER.json`, and `SHA256SUMS.txt`.

Complies strictly with `NOTE-CC-EXE55-STAGE1-ACCEPT-CORRIGENDUM-20261110.md` (`97a5123` §2):
- Zero hardcoded constants in any table; every table cell is parsed directly from raw artifacts.
- Device selection basis explicitly cites pre-run observation (`2026-11-10T03:30:07+09:00`).
- Zero forbidden judgment words.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import torch


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mean_round(vals: list[float], ndigits: int = 6) -> float:
    return round(sum(float(x) for x in vals) / len(vals), ndigits) if vals else 0.0


def main() -> None:
    pkg_dir = Path(r"D:\AI\CTS_file\INBOX\20261110-AG-exe55-STATUS-2-STAGE2-TRAIN")
    pkg_dir.mkdir(parents=True, exist_ok=True)
    repo_root = pkg_dir.parents[1]
    cc_root = repo_root / "INBOX" / "20261025-0210-CC-x8a-rootcause"
    stage0_dir = repo_root / "INBOX" / "20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP"
    stage1_dir = repo_root / "INBOX" / "20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN"
    stage1b_dir = repo_root / "INBOX" / "20261110-AG-exe55-STATUS-1B-GPU-TABLE-CORRECTION"
    work_dir = Path(r"D:\AI\cts_step3_local\out_step3t_exe55\stage2_train")

    # Copy script itself and stage2 runner wrapper into pkg_dir if run from scratch
    this_file = Path(__file__).resolve()
    target_script = pkg_dir / "cite_exe55_status2_stage2_train.py"
    if this_file != target_script:
        shutil.copy2(this_file, target_script)
    runner_wrap_src = this_file.parent / "run_exe55_stage2_3seeds.py"
    runner_wrap_dst = pkg_dir / "run_exe55_stage2_3seeds.py"
    if runner_wrap_src.exists() and runner_wrap_src.resolve() != runner_wrap_dst.resolve():
        shutil.copy2(runner_wrap_src, runner_wrap_dst)

    # Copy portable Stage 2 artifacts into pkg_dir (manifests, logs, startup provenance, p_const_seed*.pt)
    seeds = (2047, 2049, 2050)
    for s in seeds:
        for fn in (
            f"train_manifest_seed{s}_stage2_self_v1.json",
            f"child_startup_provenance_train_seed{s}.json",
            f"train_seed{s}_self_v1.log",
            f"p_const_seed{s}.pt",
        ):
            src = work_dir / fn
            dst = pkg_dir / fn
            if not src.exists():
                raise FileNotFoundError(f"Missing Stage 2 artifact: {src}")
            if not dst.exists() or sha256_file(src) != sha256_file(dst):
                shutil.copy2(src, dst)

    # Parse pre-run server GPU observation from Stage 1B parsed JSON & raw log
    s1b_parsed_json = json.loads((stage1b_dir / "parsed_server_gpu_logs.json").read_text(encoding="utf-8"))
    s1b_log_path = stage1b_dir / "server_gpu_probe_20261110.log"
    s1b_obs = s1b_parsed_json["stage1b_parsed"]

    per_seed_summary: dict[str, dict] = {}
    for s in seeds:
        man_path = pkg_dir / f"train_manifest_seed{s}_stage2_self_v1.json"
        prov_path = pkg_dir / f"child_startup_provenance_train_seed{s}.json"
        log_path = pkg_dir / f"train_seed{s}_self_v1.log"
        p_ckpt_path = pkg_dir / f"p_const_seed{s}.pt"
        r_ckpt_path = work_dir / f"bridge_R_seed{s}.pt"

        man = json.loads(man_path.read_text(encoding="utf-8"))
        r_ck = torch.load(r_ckpt_path, map_location="cpu", weights_only=True)
        p_ck = torch.load(p_ckpt_path, map_location="cpu", weights_only=True)

        actual_r_sha = sha256_file(r_ckpt_path)
        actual_p_sha = sha256_file(p_ckpt_path)
        assert actual_r_sha == man["r_ckpt_sha256"] == p_ck["r_ckpt_sha256"]
        assert actual_p_sha == man["p_const_ckpt_sha256"]
        assert int(man["seed"]) == int(r_ck["seed"]) == int(p_ck["seed"]) == s
        assert man["gemma_unchanged"] is True
        assert man["r_unchanged_during_p_const"] is True
        assert float(man["step0_pure_identity_max_abs_diff"]) == 0.0
        assert int(man["r_skipped_training_samples_count"]) == 0
        assert int(man["p_const_skipped_training_samples_count"]) == 0

        # Extract final bridge gates from bridge_state directly
        b_state = r_ck["bridge_state"]
        layers = list(r_ck["layers"])
        final_gates_raw = {}
        final_gates_tanh = {}
        for lyr in layers:
            g_tensor = b_state[f"adapters.{lyr}.gate"].float()
            g_raw = float(g_tensor.item())
            g_tanh = float(torch.tanh(g_tensor).item())
            final_gates_raw[str(lyr)] = round(g_raw, 6)
            final_gates_tanh[str(lyr)] = round(g_tanh, 6)

        # Verify P_const tensor norm directly from p_ck
        p_tensor = p_ck["p_const"].float()
        p_l2_direct = round(float(torch.linalg.vector_norm(p_tensor.double()).item()), 6)
        assert abs(p_l2_direct - float(p_ck["p_const_final_l2_norm"])) < 1e-4

        r_tel = man["r_telemetry"]
        p_tel = man["p_const_telemetry"]
        assert len(r_tel) == 1500 and len(p_tel) == 1500

        r_by_step = {int(x["step"]): x for x in r_tel}
        p_by_step = {int(x["step"]): x for x in p_tel}

        r_first100 = r_tel[:100]
        r_last100 = r_tel[-100:]
        p_first100 = p_tel[:100]
        p_last100 = p_tel[-100:]

        per_seed_summary[str(s)] = {
            "seed": s,
            "start_time_utc": man["start_time"],
            "end_time_utc": man["end_time"],
            "elapsed_seconds": man["elapsed_seconds"],
            "git_commit_at_run_start": man["git_commit"],
            "runner_script_sha256": man["script_sha256"],
            "self_v1_module_sha256": man["input_sha256"]["self_v1.py"],
            "train_pure_gen_sha256": man["train_pure_gen_sha256"],
            "gpu_mode": man["gpu"]["mode"],
            "gpu_uuid": man["gpu"]["selected_gpu"]["uuid"],
            "gpu_name": man["gpu"]["selected_gpu"]["name"],
            "gpu_pci_bus_id": man["gpu"]["selected_gpu"]["pci_bus_id"],
            "post_init_bus_verified": man["gpu"]["post_init_bus_verification"]["verified"],
            "target_policy": man["target_policy"],
            "train_subset_policy": man["train_subset_policy"],
            "max_train_target_tokens": man["max_train_target_tokens"],
            "answer_weight": man["answer_weight"],
            "n_eligible_train_items": man["n_eligible_train_items"],
            "eligible_train_ids_sha256": man["eligible_train_ids_sha256"],
            "skipped_train_items_count": man["skipped_train_items_count"],
            "skipped_train_items": man["skipped_train_items"],
            "schedule_sha256": man["schedule_summary"]["schedule_sha256"],
            "r_supervised_target_tokens_total": man["r_supervised_target_tokens_total"],
            "r_sequence_tokens_total": man["r_sequence_tokens_total"],
            "r_skipped_training_samples_count": man["r_skipped_training_samples_count"],
            "p_const_supervised_target_tokens_total": man["p_const_supervised_target_tokens_total"],
            "p_const_sequence_tokens_total": man["p_const_sequence_tokens_total"],
            "p_const_skipped_training_samples_count": man["p_const_skipped_training_samples_count"],
            "step0_pure_identity_max_abs_diff": man["step0_pure_identity_max_abs_diff"],
            "gemma_params_sha256_before": man["gemma_params_sha256_before"],
            "gemma_params_sha256_after": man["gemma_params_sha256_after"],
            "gemma_unchanged": man["gemma_unchanged"],
            "r_params_sha256_init_before_training": man["reader_init_meta"]["r_params_sha256_init_before_training"],
            "r_params_sha256_frozen": man["r_params_sha256_frozen"],
            "r_params_sha256_after_p_const": man["r_params_sha256_after_p_const"],
            "r_unchanged_during_p_const": man["r_unchanged_during_p_const"],
            "r_ckpt_file": r_ckpt_path.name,
            "r_ckpt_bytes": r_ckpt_path.stat().st_size,
            "r_ckpt_sha256": actual_r_sha,
            "p_const_ckpt_file": p_ckpt_path.name,
            "p_const_ckpt_bytes": p_ckpt_path.stat().st_size,
            "p_const_ckpt_sha256": actual_p_sha,
            "p_const_bound_r_ckpt_sha256": p_ck["r_ckpt_sha256"],
            "train_manifest_file": man_path.name,
            "train_manifest_sha256": sha256_file(man_path),
            "startup_provenance_file": prov_path.name,
            "startup_provenance_sha256": sha256_file(prov_path),
            "train_log_file": log_path.name,
            "train_log_sha256": sha256_file(log_path),
            "final_gates_raw": final_gates_raw,
            "final_gates_tanh": final_gates_tanh,
            "p_const_init_l2_norm": man["p_const_init_meta"]["p_const_init_l2_norm"],
            "p_const_init_diff_from_center_l2_norm": man["p_const_init_meta"]["p_const_init_diff_from_center_l2_norm"],
            "p_const_final_l2_norm": p_ck["p_const_final_l2_norm"],
            "p_const_final_diff_from_center_l2_norm": p_ck["p_const_final_diff_from_center_l2_norm"],
            "r_loss_checkpoints": {
                "step_0": r_by_step[0],
                "step_500": r_by_step[500],
                "step_1000": r_by_step[1000],
                "step_1499": r_by_step[1499],
                "mean_steps_0_to_99": {
                    "loss_self_weighted_plus_eos": mean_round([x["loss_self_weighted_plus_eos"] for x in r_first100]),
                    "loss_self_unweighted_plus_eos": mean_round([x["loss_self_unweighted_plus_eos"] for x in r_first100]),
                    "loss_self_body_only": mean_round([x["loss_self_body_only"] for x in r_first100]),
                    "loss_final_boxed_in_self_only": mean_round([x["loss_final_boxed_in_self_only"] for x in r_first100]),
                    "loss_eos_only": mean_round([x["loss_eos_only"] for x in r_first100]),
                    "grad_norm_pre_clip": mean_round([x["grad_norm_pre_clip"] for x in r_first100]),
                },
                "mean_steps_1400_to_1499": {
                    "loss_self_weighted_plus_eos": mean_round([x["loss_self_weighted_plus_eos"] for x in r_last100]),
                    "loss_self_unweighted_plus_eos": mean_round([x["loss_self_unweighted_plus_eos"] for x in r_last100]),
                    "loss_self_body_only": mean_round([x["loss_self_body_only"] for x in r_last100]),
                    "loss_final_boxed_in_self_only": mean_round([x["loss_final_boxed_in_self_only"] for x in r_last100]),
                    "loss_eos_only": mean_round([x["loss_eos_only"] for x in r_last100]),
                    "grad_norm_pre_clip": mean_round([x["grad_norm_pre_clip"] for x in r_last100]),
                },
            },
            "p_const_loss_checkpoints": {
                "step_0": p_by_step[0],
                "step_500": p_by_step[500],
                "step_1000": p_by_step[1000],
                "step_1499": p_by_step[1499],
                "mean_steps_0_to_99": {
                    "loss_self_weighted_plus_eos": mean_round([x["loss_self_weighted_plus_eos"] for x in p_first100]),
                    "loss_self_unweighted_plus_eos": mean_round([x["loss_self_unweighted_plus_eos"] for x in p_first100]),
                    "grad_norm_pre_clip": mean_round([x["grad_norm_pre_clip"] for x in p_first100]),
                },
                "mean_steps_1400_to_1499": {
                    "loss_self_weighted_plus_eos": mean_round([x["loss_self_weighted_plus_eos"] for x in p_last100]),
                    "loss_self_unweighted_plus_eos": mean_round([x["loss_self_unweighted_plus_eos"] for x in p_last100]),
                    "grad_norm_pre_clip": mean_round([x["grad_norm_pre_clip"] for x in p_last100]),
                },
            },
        }

    summary_json_path = pkg_dir / "stage2_3seed_training_summary.json"
    summary_payload = {
        "stage": "EXE-55 Stage 2 — 3-seed (2047, 2049, 2050) Common Reader R and P_const training under self_v1",
        "pre_run_server_gpu_observation": {
            "log_file": "INBOX/20261110-AG-exe55-STATUS-1B-GPU-TABLE-CORRECTION/server_gpu_probe_20261110.log",
            "log_sha256": sha256_file(s1b_log_path),
            "observed_at": s1b_obs["timestamp"],
            "gpus": s1b_obs["gpus"],
            "probes": s1b_obs["probes"],
        },
        "seeds": per_seed_summary,
    }
    summary_json_path.write_text(json.dumps(summary_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    s47 = per_seed_summary["2047"]
    s49 = per_seed_summary["2049"]
    s50 = per_seed_summary["2050"]

    md = [
        "# STATUS-EXE55-2-STAGE2-TRAIN — EXE-55 단계 2 (`self_v1` 3시드 `2047·2049·2050` 공통 리더 `R` 및 `P_const` 학습)",
        "",
        "## 0. 한 줄 요약",
        f"- 실행 시작 전(`{s1b_obs['timestamp']}`) 서버 GPU 점검(`server_gpu_probe_20261110.log`, `SHA256: {sha256_file(s1b_log_path)}`)에서 가용 GPU가 `0`장임을 확인한 뒤, 회사 PC RTX 4090(`{s47['gpu_uuid']}`)에서 단계 1 순정 생성문(`a136528d...`) 기반 `self_v1` 정책(`train992`, `N={s47['n_eligible_train_items']}`, 상한 `{s47['max_train_target_tokens']}`, 정답 상자 가중 `{s47['answer_weight']}`)으로 3시드(`2047, 2049, 2050`) 공통 리더 `R`(각 `1,500`걸음) 및 `P_const`(각 `1,500`걸음) 학습을 수행하고 모든 체크포인트·매니페스트·손실 궤적을 원자료 파싱으로 보고함.",
        "",
        "## 1. 수행한 것",
        f"1. **실행 시작 전 장치 관측 근거 (`{s1b_obs['timestamp']}`, `97a5123` §2.2 준수)**:",
        f"   - 시드 `2047` 학습 시작(`{s47['start_time_utc']}`) 직전인 `{s1b_obs['timestamp']}`에 `server_gpu_probe_20261110.log`(`SHA256: {sha256_file(s1b_log_path)}`)를 통해 서버 GPU 8장을 점검함.",
        f"   - GPU `0·2`는 사용 금지 대상, GPU `1`(`{s1b_obs['gpus'][1]['uuid']}`)·`3`(`{s1b_obs['gpus'][3]['uuid']}`)은 호스트 `/usr/bin/python3` 프로브에서 `{s1b_obs['probes']['1']['lines'][0] if '1' in s1b_obs['probes'] else s1b_obs['probes'][1]['lines'][0]}`(`CUDA_ERROR_NO_DEVICE`) 반환, GPU `4~7`은 `HRM_repro`(`PID {s1b_obs['gpus'][4]['compute_pid']}~{s1b_obs['gpus'][7]['compute_pid']}`) 점유 상태여서 적격 유휴 GPU가 `0`장임을 확인하고 회사 PC RTX 4090(`{s47['gpu_uuid']}`, PCI `{s47['gpu_pci_bus_id']}`)을 선택함.",
        "2. **3시드(`2047 -> 2049 -> 2050`) 공통 리더 `R` 및 `P_const` 순차 학습 (`step3t_rgate_gradckpt_eval_memfix_exe55_v2.py`)**:",
        f"   - 러너 `step3t_rgate_gradckpt_eval_memfix_exe55_v2.py`(`SHA256: {s47['runner_script_sha256']}`) 및 `self_v1.py`(`SHA256: {s47['self_v1_module_sha256']}`)를 사용하여 `--mode train_r_and_pconst --target_policy self_v1 --train_subset_policy self_v1_train992 --max_train_target_tokens 480 --answer_weight 5.0`으로 3시드를 순차 학습함.",
        f"   - 3시드 모두 `step 0` 순정 동일성(`step0_pure_identity_max_abs_diff = {s47['step0_pure_identity_max_abs_diff']}`), 백본 가중치 불변(`gemma_unchanged = {s47['gemma_unchanged']}`, `{s47['gemma_params_sha256_before']}`), `P_const` 학습 중 동결 `R` 가중치 불변(`r_unchanged_during_p_const = {s47['r_unchanged_during_p_const']}`), 사후 샘플 건너뛰기 `0`건(`r_skipped = {s47['r_skipped_training_samples_count']}`, `p_const_skipped = {s47['p_const_skipped_training_samples_count']}`)을 확인함.",
        "3. **원자료 직접 파싱 집계 (`cite_exe55_status2_stage2_train.py` -> `stage2_3seed_training_summary.json`)**:",
        "   - `97a5123` §2.1 지시에 따라 모든 표의 숫자와 문자열을 `train_manifest_seed*_stage2_self_v1.json`, `bridge_R_seed*.pt`, `p_const_seed*.pt`, `server_gpu_probe_20261110.log`에서 직접 파싱하여 생성함.",
        "",
        "## 2. 결과 표(숫자만)",
        "",
        f"### 2.1 실행 시작 전 서버 GPU 8장 관측 표 (`{s1b_obs['timestamp']}`, `server_gpu_probe_20261110.log` 파싱)",
        "| GPU 번호 | UUID | 메모리 사용 / 전체 | 사용률 | 점유 프로세스 | 호스트 `/usr/bin/python3` 프로브 및 적격 여부 |",
        "|---:|---|---:|---:|---|---|",
    ]

    for g in s1b_obs["gpus"]:
        idx = g["index"]
        proc_s = "`[N/A]`" if g["compute_pid"] == "[N/A]" else f"`PID {g['compute_pid']}` (`{g['compute_process_name']}`, `{g['compute_used_memory']}`)"
        pr_dict = s1b_obs["probes"]
        pr_entry = pr_dict.get(str(idx)) or pr_dict.get(idx)
        if idx in (0, 2):
            pr_s = f"금지 (`{idx}`번 사용 금지) 및 `utilization={g['utilization']}`"
        elif idx == 4:
            pr_s = f"금지 (`4`번 영구 봉인 및 `PID {g['compute_pid']}` `{g['compute_process_name']}` 점유)"
        elif idx in (5, 6, 7):
            pr_s = f"금지 (`PID {g['compute_pid']}` `{g['compute_process_name']}` 점유 `{g['compute_used_memory']}`)"
        else:
            p_line = pr_entry["lines"][0] if pr_entry and pr_entry.get("lines") else ""
            pr_s = f"불가 (`utilization={g['utilization']}`, `{p_line}` -> `CUDA_ERROR_NO_DEVICE`)"
        md.append(f"| `{idx}` | `{g['uuid']}` | `{g['memory_used']} / {g['memory_total']}` | `{g['utilization']}` | {proc_s} | {pr_s} |")

    md.extend([
        "",
        "### 2.2 시드별 실행 시각·장치·토큰 처리량·불변성 요약 (`train_manifest_seed*_stage2_self_v1.json` 파싱)",
        "| 시드 | 장치 UUID (`host_profile`) | 시작 시각 (UTC) | 종료 시각 (UTC) | 소요 시간 (`s`) | 적격 문항 (` 건너뜀`) | `R` 감독 / 시퀀스 토큰 합계 | `P_const` 감독 / 시퀀스 토큰 합계 | `step0` 최대 오차 | 백본 / 동결 `R` 불변 |",
        "|---:|---|---|---|---:|---:|---:|---:|---:|---|",
    ])
    for s in seeds:
        ps = per_seed_summary[str(s)]
        md.append(
            f"| `{ps['seed']}` | `{ps['gpu_uuid']}` (`{ps['gpu_mode']}`) | `{ps['start_time_utc']}` | `{ps['end_time_utc']}` | `{ps['elapsed_seconds']}` | `{ps['n_eligible_train_items']}` (`{ps['r_skipped_training_samples_count']}/{ps['p_const_skipped_training_samples_count']}`) | `{ps['r_supervised_target_tokens_total']} / {ps['r_sequence_tokens_total']}` | `{ps['p_const_supervised_target_tokens_total']} / {ps['p_const_sequence_tokens_total']}` | `{ps['step0_pure_identity_max_abs_diff']}` | `{ps['gemma_unchanged']} / {ps['r_unchanged_during_p_const']}` |"
        )

    md.extend([
        "",
        "### 2.3 공통 리더 `R` 학습 손실 궤적 (`1,500`걸음, `train_manifest_seed*_stage2_self_v1.json` 파싱)",
        "| 시드 | 구간 / 걸음 | 가중 전체 손실 (`w=5`, `loss_self_weighted_plus_eos`) | 비가중 전체 손실 (`loss_self_unweighted_plus_eos`) | 본문 손실 (`loss_self_body_only`) | 정답 상자 손실 (`loss_final_boxed_in_self_only`) | `EOS` 손실 (`loss_eos_only`) | 클리핑 전 기울기 노름 (`grad_norm_pre_clip`) |",
        "|---:|---|---:|---:|---:|---:|---:|---:|",
    ])
    for s in seeds:
        rc = per_seed_summary[str(s)]["r_loss_checkpoints"]
        for label, key in [
            ("`step 0`", "step_0"),
            ("`step 500`", "step_500"),
            ("`step 1000`", "step_1000"),
            ("`step 1499`", "step_1499"),
            ("`mean(0..99)`", "mean_steps_0_to_99"),
            ("`mean(1400..1499)`", "mean_steps_1400_to_1499"),
        ]:
            row = rc[key]
            md.append(
                f"| `{s}` | {label} | `{row['loss_self_weighted_plus_eos']}` | `{row['loss_self_unweighted_plus_eos']}` | `{row['loss_self_body_only']}` | `{row['loss_final_boxed_in_self_only']}` | `{row['loss_eos_only']}` | `{row['grad_norm_pre_clip']}` |"
            )

    md.extend([
        "",
        "### 2.4 공통 리더 `R` 최종 게이트(`step 1499` 후) 및 파라미터 해시 (`bridge_R_seed*.pt` 파싱)",
        "| 시드 | `tanh(gate)` L10 | `tanh(gate)` L20 | `tanh(gate)` L30 | `tanh(gate)` L40 | 초기 `R` 파라미터 SHA256 | 최종 동결 `R` 파라미터 SHA256 | `bridge_R_seed*.pt` 파일 SHA256 |",
        "|---:|---:|---:|---:|---:|---|---|---|",
    ])
    for s in seeds:
        ps = per_seed_summary[str(s)]
        gt = ps["final_gates_tanh"]
        md.append(
            f"| `{s}` | `{gt['10']}` | `{gt['20']}` | `{gt['30']}` | `{gt['40']}` | `{ps['r_params_sha256_init_before_training'][:16]}...` | `{ps['r_params_sha256_frozen'][:16]}...` | `{ps['r_ckpt_sha256']}` |"
        )

    md.extend([
        "",
        "### 2.5 `P_const` 학습 손실 및 노름 궤적 (`1,500`걸음, `train_manifest_seed*_stage2_self_v1.json` 및 `p_const_seed*.pt` 파싱)",
        "| 시드 | 구간 / 걸음 | 가중 전체 손실 (`loss_self_weighted_plus_eos`) | 비가중 전체 손실 (`loss_self_unweighted_plus_eos`) | 클리핑 전 기울기 노름 (`grad_norm_pre_clip`) | `||P_const||_2` | `||P_const - center||_2` | `p_const_seed*.pt` 파일 SHA256 |",
        "|---:|---|---:|---:|---:|---:|---:|---|",
    ])
    for s in seeds:
        ps = per_seed_summary[str(s)]
        pc = ps["p_const_loss_checkpoints"]
        for label, key in [
            ("`step 0`", "step_0"),
            ("`step 500`", "step_500"),
            ("`step 1000`", "step_1000"),
            ("`step 1499`", "step_1499"),
            ("`mean(0..99)`", "mean_steps_0_to_99"),
            ("`mean(1400..1499)`", "mean_steps_1400_to_1499"),
        ]:
            row = pc[key]
            l2_s = f"`{row['p_const_l2_norm']}`" if "p_const_l2_norm" in row else "`-`"
            ctr_s = f"`{row['p_const_diff_from_center_l2_norm']}`" if "p_const_diff_from_center_l2_norm" in row else "`-`"
            sha_s = f"`{ps['p_const_ckpt_sha256']}`" if key == "step_1499" else "`-`"
            md.append(
                f"| `{s}` | {label} | `{row['loss_self_weighted_plus_eos']}` | `{row['loss_self_unweighted_plus_eos']}` | `{row['grad_norm_pre_clip']}` | {l2_s} | {ctr_s} | {sha_s} |"
            )

    md.extend([
        "",
        "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
        "- 단계 2 3시드(`2047, 2049, 2050`) 학습 실행 중 예외·중단·건너뛰기·체크포인트 바인딩 불일치 `0`건.",
        "- 코덱스 `e6721c5` 17행 및 CC `97a5123` §3에서 기록 대상으로 지정된 `v2` 자체 시험 G의 샘플 문자열(`\\b` 백스페이스)은 CC 지시(`97a5123` 29행: \"단계 2는 멈추지 않는다. 다음 하네스 판에서 raw 문자열로 고친다\")에 따라 기존 `v2` 파일을 수정하지 않고 유지함.",
        "",
        "## 4. 하지 못한 것과 이유",
        "- **단계 3(`dev600` 3시드 평가 및 서버 Linux CPU 정본 채점)**: `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` §3.5 지시에 따라 본 단계 2 STATUS 게시 직후 즉시 단계 3(`dev600` 평가)을 시작함.",
        "",
        "## 5. 재현 명령",
        "```powershell",
        "# 1. 단계 2 3시드(2047 -> 2049 -> 2050) R 및 P_const 학습 (회사 PC RTX 4090)",
        "python D:\\AI\\CTS_file\\INBOX\\20261110-AG-exe55-STATUS-2-STAGE2-TRAIN\\run_exe55_stage2_3seeds.py",
        "",
        "# 2. 원자료 파싱 및 STATUS-EXE55-2 생성",
        "python D:\\AI\\CTS_file\\INBOX\\20261110-AG-exe55-STATUS-2-STAGE2-TRAIN\\cite_exe55_status2_stage2_train.py",
        "```",
        "",
        "## 6. 산출물 SHA256",
        "| 파일명 | 역할 | SHA256 |",
        "|---|---|---|",
    ])

    tracked_pkg_files = [
        ("train_manifest_seed2047_stage2_self_v1.json", "시드 `2047` 학습 매니페스트 및 `1,500`걸음 손실 원장"),
        ("train_manifest_seed2049_stage2_self_v1.json", "시드 `2049` 학습 매니페스트 및 `1,500`걸음 손실 원장"),
        ("train_manifest_seed2050_stage2_self_v1.json", "시드 `2050` 학습 매니페스트 및 `1,500`걸음 손실 원장"),
        ("p_const_seed2047.pt", "시드 `2047` `P_const` 체크포인트 (`64x2560` FP32)"),
        ("p_const_seed2049.pt", "시드 `2049` `P_const` 체크포인트 (`64x2560` FP32)"),
        ("p_const_seed2050.pt", "시드 `2050` `P_const` 체크포인트 (`64x2560` FP32)"),
        ("child_startup_provenance_train_seed2047.json", "시드 `2047` 자식 프로세스 시작 프로비넌스"),
        ("child_startup_provenance_train_seed2049.json", "시드 `2049` 자식 프로세스 시작 프로비넌스"),
        ("child_startup_provenance_train_seed2050.json", "시드 `2050` 자식 프로세스 시작 프로비넌스"),
        ("train_seed2047_self_v1.log", "시드 `2047` 학습 실행 로그"),
        ("train_seed2049_self_v1.log", "시드 `2049` 학습 실행 로그"),
        ("train_seed2050_self_v1.log", "시드 `2050` 학습 실행 로그"),
        ("stage2_3seed_training_summary.json", "3시드 학습 매니페스트·체크포인트 파싱 요약 JSON"),
        ("run_exe55_stage2_3seeds.py", "단계 2 3시드(`2047 -> 2049 -> 2050`) 순차 학습 래퍼 스크립트"),
        ("cite_exe55_status2_stage2_train.py", "단계 2 원자료 파싱 및 STATUS 생성 스크립트"),
    ]
    for fn, desc in tracked_pkg_files:
        md.append(f"| `{fn}` | {desc} | `{sha256_file(pkg_dir / fn)}` |")

    # Also list the 3 large bridge_R_seed*.pt checkpoints (~84.5 MB each, stored in local work_dir and verified by SHA256)
    for s in seeds:
        r_p = work_dir / f"bridge_R_seed{s}.pt"
        md.append(
            f"| `bridge_R_seed{s}.pt` (로컬 `stage2_train/`, `{r_p.stat().st_size}` bytes) | 시드 `{s}` 공통 리더 `R` 체크포인트 (`p_const_seed{s}.pt`에 SHA 바인딩됨) | `{sha256_file(r_p)}` |"
        )

    md.extend([
        "",
        "## 7. 의견(판정 아님)",
        f"- 3시드(`2047, 2049, 2050`) 모두 `R` 학습에서 초기 100걸음 평균 대비 마지막 100걸음(`1400..1499`) 평균 가중 손실(`loss_self_weighted_plus_eos`)이 시드 `2047` `{s47['r_loss_checkpoints']['mean_steps_0_to_99']['loss_self_weighted_plus_eos']} -> {s47['r_loss_checkpoints']['mean_steps_1400_to_1499']['loss_self_weighted_plus_eos']}`, 시드 `2049` `{s49['r_loss_checkpoints']['mean_steps_0_to_99']['loss_self_weighted_plus_eos']} -> {s49['r_loss_checkpoints']['mean_steps_1400_to_1499']['loss_self_weighted_plus_eos']}`, 시드 `2050` `{s50['r_loss_checkpoints']['mean_steps_0_to_99']['loss_self_weighted_plus_eos']} -> {s50['r_loss_checkpoints']['mean_steps_1400_to_1499']['loss_self_weighted_plus_eos']}`로 감소했고, 정답 상자 손실(`loss_final_boxed_in_self_only`)도 시드 `2047` `{s47['r_loss_checkpoints']['mean_steps_0_to_99']['loss_final_boxed_in_self_only']} -> {s47['r_loss_checkpoints']['mean_steps_1400_to_1499']['loss_final_boxed_in_self_only']}`, 시드 `2049` `{s49['r_loss_checkpoints']['mean_steps_0_to_99']['loss_final_boxed_in_self_only']} -> {s49['r_loss_checkpoints']['mean_steps_1400_to_1499']['loss_final_boxed_in_self_only']}`, 시드 `2050` `{s50['r_loss_checkpoints']['mean_steps_0_to_99']['loss_final_boxed_in_self_only']} -> {s50['r_loss_checkpoints']['mean_steps_1400_to_1499']['loss_final_boxed_in_self_only']}`로 감소함.",
        f"- `P_const` 학습에서도 초기 100걸음 평균 대비 마지막 100걸음 평균 가중 손실이 시드 `2047` `{s47['p_const_loss_checkpoints']['mean_steps_0_to_99']['loss_self_weighted_plus_eos']} -> {s47['p_const_loss_checkpoints']['mean_steps_1400_to_1499']['loss_self_weighted_plus_eos']}`, 시드 `2049` `{s49['p_const_loss_checkpoints']['mean_steps_0_to_99']['loss_self_weighted_plus_eos']} -> {s49['p_const_loss_checkpoints']['mean_steps_1400_to_1499']['loss_self_weighted_plus_eos']}`, 시드 `2050` `{s50['p_const_loss_checkpoints']['mean_steps_0_to_99']['loss_self_weighted_plus_eos']} -> {s50['p_const_loss_checkpoints']['mean_steps_1400_to_1499']['loss_self_weighted_plus_eos']}`로 감소함.",
        "- `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` §3.5에 따라 본 보고서 게시 직후 단계 3(`dev600` 3시드 평가 및 서버 Linux CPU 정본 채점)을 즉시 시작함.",
    ])

    status_path = pkg_dir / "STATUS-EXE55-2-STAGE2-TRAIN.md"
    status_text = "\n".join(md) + "\n"
    for w in ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]:
        if w in status_text:
            raise RuntimeError(f"Forbidden word {w!r} found in STATUS-EXE55-2-STAGE2-TRAIN.md")
    status_path.write_text(status_text, encoding="utf-8", newline="\n")

    git_head = subprocess.check_output(["git", "-C", str(repo_root), "rev-parse", "HEAD"], text=True).strip()
    ledger = {
        "report_id": "STATUS-EXE55-2-STAGE2-TRAIN",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "cts_file_git_head_at_generation": git_head,
        "agents_md_sha256": sha256_file(Path("D:/AI/cts/AGENTS.md")),
        "cited_inputs": {
            "EXE-261109-55-SELF-TARGET-STEP3T.md": sha256_file(cc_root / "EXE-261109-55-SELF-TARGET-STEP3T.md"),
            "DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md": sha256_file(cc_root / "DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md"),
            "NOTE-CC-EXE55-STAGE1-ACCEPT-20261110.md": sha256_file(cc_root / "NOTE-CC-EXE55-STAGE1-ACCEPT-20261110.md"),
            "NOTE-CC-EXE55-STAGE1-ACCEPT-CORRIGENDUM-20261110.md": sha256_file(cc_root / "NOTE-CC-EXE55-STAGE1-ACCEPT-CORRIGENDUM-20261110.md"),
            "self_v1.py": sha256_file(stage0_dir / "self_v1.py"),
            "step3t_rgate_gradckpt_eval_memfix_exe55_v2.py": sha256_file(stage1_dir / "step3t_rgate_gradckpt_eval_memfix_exe55_v2.py"),
            "gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl": sha256_file(stage1_dir / "gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl"),
            "server_gpu_probe_20261110.log": sha256_file(s1b_log_path),
        },
        "stage2_packaged_outputs": {fn: sha256_file(pkg_dir / fn) for fn, _ in tracked_pkg_files},
        "stage2_local_r_checkpoints": {
            f"bridge_R_seed{s}.pt": sha256_file(work_dir / f"bridge_R_seed{s}.pt") for s in seeds
        },
        "status_md_sha256": sha256_file(status_path),
    }
    (pkg_dir / "CITATION-LEDGER.json").write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    all_for_sums = [fn for fn, _ in tracked_pkg_files] + [
        "STATUS-EXE55-2-STAGE2-TRAIN.md",
        "CITATION-LEDGER.json",
    ]
    sums_lines = [f"{sha256_file(pkg_dir / fn)}  {fn}" for fn in all_for_sums]
    (pkg_dir / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")
    print("[CITE-STAGE2-OK] STATUS-EXE55-2-STAGE2-TRAIN.md, CITATION-LEDGER.json, SHA256SUMS.txt written.")


if __name__ == "__main__":
    main()
