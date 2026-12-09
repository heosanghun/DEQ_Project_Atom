#!/usr/bin/env python3
"""Resume runner for EXE-55 Stage 3 (`dev600`) 3-seed evaluation on RTX 4090 (`local4090`).

Without deleting or overwriting any existing files (Rule 3):
- Seed 2047 (`row2..row5` already completed 600/600 under `run_id=stage3_self_v1`):
  evaluates remaining `--rows row6_R_P_const,row7_R_none` with `--run_id stage3_self_v1_part2`
  and binds reused `row1_pure`, then writes combined `eval_manifest_seed2047_full_step3s_auto_stage3_self_v1.json`
  alongside `eval_manifest_seed2047_full_row6_R_P_const_row7_R_none_stage3_self_v1_part2.json`.
- Seed 2049: evaluates `--rows step3s_auto` (`row2..row6`) with `--run_id stage3_self_v1`.
- Seed 2050: evaluates `--rows step3s_auto` (`row2..row6`) with `--run_id stage3_self_v1`.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

RUNNER = Path(r"D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\step3t_rgate_gradckpt_eval_memfix_exe55_v2.py")
WORK_DIR = Path(r"D:\AI\cts_step3_local\out_step3t_exe55\stage2_train")
EVAL_OUT_DIR = Path(r"D:\AI\cts_step3_local\out_step3t_exe55\stage3_eval")
SOURCE_ROOT = Path(r"D:\AI\cts_step3_local\source_root")
DEV_ITEMS = Path(r"D:\AI\cts_step3_local\source_root\results_s7\p6_item_order.json")
DATA_JSONL = Path(r"D:\AI\cts\data\stage2\math_train_prompts_5000.jsonl")
ENC31 = Path(r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21\enc31.pt")
ZSTAR31 = Path(r"D:\AI\cts_step3_local\source_root\results_s7\cc_archive_20261027\enc21b\zstar31.pt")
GPU_CLAIMS = Path(r"D:\AI\cts_step3_local\GPU_CLAIMS_LOCAL4090.md")

REUSE_PURE_GEN = Path(r"D:\AI\CTS_file\INBOX\20261030-AG-exe52-STATUS\gen_row1_pure_seed2047_full.jsonl")
REUSE_PURE_NLL = Path(r"D:\AI\CTS_file\INBOX\20261030-AG-exe52-STATUS\nll_row1_pure_seed2047_full.jsonl")
REUSE_PURE_MAN = Path(r"D:\AI\CTS_file\INBOX\20261030-AG-exe52-STATUS\eval_manifest_seed2047_full_all.json")
EXPECTED_PURE_GEN_SHA = "ccaeb0399652067c3b076c0387ea5c7924904c2ea9f20f4376fcc2c7c9b8284b"
EXPECTED_PURE_NLL_SHA = "514f44cffbf408812939507240a7cd5f39fe449c80297d6179ca7823f3117b97"
REUSE_PURE_BINDING = Path(r"D:\AI\CTS_file\INBOX\20261031-AG-step3s-prep4\pure_seed2047_reuse_binding.json")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def summarize_completed_part1_row(row_name: str, r_ckpt_sha: str, p_ckpt_sha: str) -> dict:
    gen_path = EVAL_OUT_DIR / f"gen_{row_name}_seed2047_full_stage3_self_v1.jsonl"
    nll_path = EVAL_OUT_DIR / f"nll_{row_name}_seed2047_full_stage3_self_v1.jsonl"
    gen_lines = [json.loads(line) for line in gen_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    nll_lines = [json.loads(line) for line in nll_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(gen_lines) != 600 or len(nll_lines) != 600:
        raise RuntimeError(f"Part 1 row {row_name} does not have 600 items: gen={len(gen_lines)}, nll={len(nll_lines)}")
    tok_lens = [int(x["tokens"]) for x in gen_lines]
    eos_cnt = sum(1 for x in gen_lines if x.get("stop_id") is not None)
    tok_sorted = sorted(tok_lens)
    return {
        "gen_jsonl": gen_path.name,
        "gen_path": str(gen_path),
        "gen_sha256": sha256_file(gen_path),
        "nll_jsonl": nll_path.name,
        "nll_path": str(nll_path),
        "nll_sha256": sha256_file(nll_path),
        "r_ckpt_sha256": r_ckpt_sha,
        "p_ckpt_sha256": p_ckpt_sha,
        "n_items": len(tok_lens),
        "tokens_mean": round(sum(tok_lens) / len(tok_lens), 2),
        "tokens_median": tok_sorted[len(tok_sorted) // 2],
        "tokens_max": tok_sorted[-1],
        "eos_stop_rate": round(eos_cnt / len(tok_lens), 4),
    }


def build_combined_seed2047_manifest(part2_manifest_path: Path, combined_manifest_path: Path) -> None:
    part2 = json.loads(part2_manifest_path.read_text(encoding="utf-8"))
    part1_prov_path = EVAL_OUT_DIR / "child_startup_provenance_eval_seed2047_full_step3s_auto_stage3_self_v1.json"
    part1_prov = json.loads(part1_prov_path.read_text(encoding="utf-8"))
    r_sha = part2["r_ckpt_sha256"]
    p_sha = part2["p_ckpt_sha256"]

    rows_combined = {}
    if "row1_pure" in part2["rows"]:
        rows_combined["row1_pure"] = part2["rows"]["row1_pure"]
    for rname in ("row2_R_E_matched", "row3_R_E_shuffled", "row4_R_Z_matched", "row5_R_Z_shuffled"):
        rows_combined[rname] = summarize_completed_part1_row(rname, r_sha, p_sha)
    for rname in ("row6_R_P_const", "row7_R_none"):
        rows_combined[rname] = part2["rows"][rname]

    combined = dict(part2)
    combined["rows_evaluated"] = [
        "row2_R_E_matched",
        "row3_R_E_shuffled",
        "row4_R_Z_matched",
        "row5_R_Z_shuffled",
        "row6_R_P_const",
        "row7_R_none",
    ]
    combined["unmeasured_rows"] = []
    combined["omitted_rows"] = ["row7b_R_raw_zero"]
    combined["run_id"] = "stage3_self_v1"
    combined["resumed_two_part_execution"] = {
        "part1_run_id": "stage3_self_v1",
        "part1_startup_provenance_json": part1_prov_path.name,
        "part1_startup_provenance_sha256": sha256_file(part1_prov_path),
        "part1_collected_at_utc": part1_prov.get("collected_at_utc"),
        "part1_completed_rows": [
            "row2_R_E_matched",
            "row3_R_E_shuffled",
            "row4_R_Z_matched",
            "row5_R_Z_shuffled",
        ],
        "part1_interrupted_partial_files_preserved_untouched": {
            "gen_row6_R_P_const_seed2047_full_stage3_self_v1.jsonl": {
                "lines": 499,
                "sha256": sha256_file(EVAL_OUT_DIR / "gen_row6_R_P_const_seed2047_full_stage3_self_v1.jsonl"),
            },
            "nll_row6_R_P_const_seed2047_full_stage3_self_v1.jsonl": {
                "lines": 500,
                "sha256": sha256_file(EVAL_OUT_DIR / "nll_row6_R_P_const_seed2047_full_stage3_self_v1.jsonl"),
            },
        },
        "part2_run_id": "stage3_self_v1_part2",
        "part2_eval_manifest_json": part2_manifest_path.name,
        "part2_eval_manifest_sha256": sha256_file(part2_manifest_path),
        "part2_completed_rows": ["row6_R_P_const", "row7_R_none"],
    }
    combined["rows"] = rows_combined
    combined["rows_summary"] = rows_combined
    combined_manifest_path.write_text(
        json.dumps(combined, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"[STAGE3-COMBINED-MANIFEST] Wrote {combined_manifest_path}", flush=True)


def run_step(seed: int, rows_arg: str, run_id: str, log_path: Path, expected_manifest: Path, env: dict[str, str], include_pure_reuse: bool) -> int:
    train_manifest = WORK_DIR / f"train_manifest_seed{seed}_stage2_self_v1.json"
    r_ckpt = WORK_DIR / f"bridge_R_seed{seed}.pt"
    p_ckpt = WORK_DIR / f"p_const_seed{seed}.pt"

    cmd = [
        sys.executable,
        str(RUNNER),
        "--mode",
        "eval_rows",
        "--seed",
        str(seed),
        "--target_policy",
        "self_v1",
        "--rows",
        rows_arg,
        "--prompt_mode",
        "full",
        "--max_new_tokens",
        "512",
        "--device",
        "cuda:0",
        "--host_profile",
        "local4090",
        "--source_root",
        str(SOURCE_ROOT),
        "--dev_items",
        str(DEV_ITEMS),
        "--data",
        str(DATA_JSONL),
        "--enc31_latents",
        str(ENC31),
        "--zstar31_latents",
        str(ZSTAR31),
        "--work_dir",
        str(WORK_DIR),
        "--eval_out_dir",
        str(EVAL_OUT_DIR),
        "--out_r_ckpt",
        str(r_ckpt),
        "--out_p_ckpt",
        str(p_ckpt),
        "--train_manifest_json",
        str(train_manifest),
        "--gpu_claims_path",
        str(GPU_CLAIMS),
        "--run_id",
        run_id,
    ]
    if include_pure_reuse:
        cmd.extend([
            "--reuse_pure_gen_jsonl",
            str(REUSE_PURE_GEN),
            "--reuse_pure_nll_jsonl",
            str(REUSE_PURE_NLL),
            "--reuse_pure_eval_manifest_json",
            str(REUSE_PURE_MAN),
            "--expected_pure_gen_sha256",
            EXPECTED_PURE_GEN_SHA,
            "--expected_pure_nll_sha256",
            EXPECTED_PURE_NLL_SHA,
            "--reuse_pure_binding_json",
            str(REUSE_PURE_BINDING),
        ])

    print(f"[STAGE3-START] Seed {seed} rows={rows_arg} run_id={run_id} -> {log_path}", flush=True)
    t0 = time.time()
    with log_path.open("x", encoding="utf-8", newline="\n") as flog:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            flog.write(line)
            flog.flush()
            if any(
                k in line
                for k in (
                    "[EVAL-ROW-PROGRESS]",
                    "[EVAL-ROW-DONE]",
                    "[EVAL-MANIFEST-DONE]",
                    "Traceback",
                    "Error",
                    "Exception",
                )
            ):
                print(f"[seed={seed}] {line}", end="", flush=True)
        rc = proc.wait()
    dt = round(time.time() - t0, 2)
    if rc != 0:
        print(f"[STAGE3-FAIL] Seed {seed} exited with code {rc} after {dt}s", flush=True)
        return rc
    if not expected_manifest.exists():
        print(f"[STAGE3-FAIL] Seed {seed} missing expected manifest {expected_manifest}", flush=True)
        return 2
    print(f"[STAGE3-DONE] Seed {seed} ({run_id}) completed in {dt}s", flush=True)
    return 0


def main() -> int:
    EVAL_OUT_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = "GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65"
    env.pop("PYTORCH_CUDA_ALLOC_CONF", None)

    # 1. Seed 2047 remaining rows (row6_R_P_const, row7_R_none)
    combined_2047 = EVAL_OUT_DIR / "eval_manifest_seed2047_full_step3s_auto_stage3_self_v1.json"
    part2_2047 = EVAL_OUT_DIR / "eval_manifest_seed2047_full_row6_R_P_const_row7_R_none_stage3_self_v1_part2.json"
    if not combined_2047.exists():
        if not part2_2047.exists():
            rc = run_step(
                seed=2047,
                rows_arg="row6_R_P_const,row7_R_none",
                run_id="stage3_self_v1_part2",
                log_path=EVAL_OUT_DIR / "eval_seed2047_self_v1_part2.log",
                expected_manifest=part2_2047,
                env=env,
                include_pure_reuse=True,
            )
            if rc != 0:
                return rc
        build_combined_seed2047_manifest(part2_2047, combined_2047)
    else:
        print(f"[STAGE3-SKIP] Seed 2047 already has {combined_2047.name}", flush=True)

    # 2. Seeds 2049 and 2050
    for seed in (2049, 2050):
        em = EVAL_OUT_DIR / f"eval_manifest_seed{seed}_full_step3s_auto_stage3_self_v1.json"
        if em.exists():
            print(f"[STAGE3-SKIP] Seed {seed} already has {em.name}", flush=True)
            continue
        rc = run_step(
            seed=seed,
            rows_arg="step3s_auto",
            run_id="stage3_self_v1",
            log_path=EVAL_OUT_DIR / f"eval_seed{seed}_self_v1.log",
            expected_manifest=em,
            env=env,
            include_pure_reuse=False,
        )
        if rc != 0:
            return rc

    print("[STAGE3-ALL-3-SEEDS-DONE] Seeds 2047, 2049, 2050 dev600 evaluation completed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
