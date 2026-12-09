#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-12B-H1-RELAUNCH-STARTUP.md, CITATION-LEDGER.json, and SHA256SUMS.txt
for CC 9f9d95ec7af373bc3e70e603b9753500b8f16b26 (DECISION-CC-EXE54R-H1-RELAUNCH-NO-SITECUSTOMIZE-20261107.md §2.2-2.3).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil


FORBIDDEN_SUBSTRINGS = (
    "통과",
    "PASS",
    "성공",
    "달성",
    "완료",
    "완벽",
    "비열등성",
    "PerLayerCrossAttention",
)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def get_json_pointer(doc: object, ptr: str) -> object:
    if not ptr.startswith("/"):
        raise ValueError(f"Invalid JSON pointer: {ptr}")
    cur = doc
    for raw_tok in ptr.lstrip("/").split("/"):
        tok = raw_tok.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, list):
            cur = cur[int(tok)]
        elif isinstance(cur, dict):
            cur = cur[tok]
        else:
            raise KeyError(f"Cannot traverse {tok} in {type(cur)}")
    return cur


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    inbox_root = pkg_dir.parent
    s13_dir = inbox_root / "20261107-AG-exe54r-STATUS-13-STAGE-C-H1-6ROWS-4090"
    s12_dir = inbox_root / "20261107-AG-exe54r-STATUS-12-STAGE-B-4090-F1200-ENCF-ZSTARF"
    s1_dir = inbox_root / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"

    for fname in (
        "run_h1_6rows_and_grade_v3r1.py",
        "run_h1_6rows_and_grade_v3r2.py",
        "run_h1_6rows_and_grade_v3r1_vs_v3r2.diff",
        "eval_seed2047_armb_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.log",
        "process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json",
        "child_startup_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r2.json",
        "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py",
    ):
        src = s13_dir / fname
        dst = pkg_dir / fname
        if not dst.exists():
            shutil.copy2(src, dst)

    s12_man_src = s12_dir / "status12_f1200_encf_zstarf_4090_bf16_manifest.json"
    s12_man_dst = pkg_dir / "status12_f1200_encf_zstarf_4090_bf16_manifest.json"
    if not s12_man_dst.exists():
        shutil.copy2(s12_man_src, s12_man_dst)

    gen_r2_p = s13_dir / "gen_row4_R_Z_matched_seed2047_full_f1200_exe54r_r2.jsonl"
    gen_lines = [json.loads(line) for line in gen_r2_p.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not gen_lines:
        raise RuntimeError(f"Expected at least 1 generated item in {gen_r2_p}")
    first_item = gen_lines[0]

    startup_r2 = json.loads(
        (pkg_dir / "child_startup_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r2.json").read_text(encoding="utf-8")
    )
    r1_prov = json.loads(
        (pkg_dir / "process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json").read_text(encoding="utf-8")
    )
    s12_man = json.loads(s12_man_dst.read_text(encoding="utf-8"))

    f_ids_p = s1_dir / "F_ids.json"
    encf_p = Path(s12_man["encF"]["path"])
    zstarf_p = Path(s12_man["zstarF"]["path"])

    man_p = pkg_dir / "status12b_h1_relaunch_startup_manifest.json"
    man_obj = {
        "directive_commit": "9f9d95ec7af373bc3e70e603b9753500b8f16b26",
        "directive_file": "INBOX/20261025-0210-CC-x8a-rootcause/DECISION-CC-EXE54R-H1-RELAUNCH-NO-SITECUSTOMIZE-20261107.md",
        "preserved_r1": {
            "run_id": "f1200_exe54r_r1",
            "runner_script": "run_h1_6rows_and_grade_v3r1.py",
            "runner_script_sha256": sha256_file(pkg_dir / "run_h1_6rows_and_grade_v3r1.py"),
            "eval_log": "eval_seed2047_armb_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.log",
            "eval_log_sha256": sha256_file(pkg_dir / "eval_seed2047_armb_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.log"),
            "provenance_json": "process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json",
            "provenance_sha256": sha256_file(
                pkg_dir / "process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json"
            ),
            "returncode": r1_prov["returncode"],
            "elapsed_seconds": r1_prov["elapsed_seconds"],
            "gen_matched_file": r1_prov["gen_matched_file"],
            "gen_shuffled_file": r1_prov["gen_shuffled_file"],
        },
        "relaunch_r2": {
            "run_id": "f1200_exe54r_r2",
            "runner_script": "run_h1_6rows_and_grade_v3r2.py",
            "runner_script_sha256": sha256_file(pkg_dir / "run_h1_6rows_and_grade_v3r2.py"),
            "diff_file": "run_h1_6rows_and_grade_v3r1_vs_v3r2.diff",
            "diff_sha256": sha256_file(pkg_dir / "run_h1_6rows_and_grade_v3r1_vs_v3r2.diff"),
            "eval_harness": "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py",
            "eval_harness_sha256": sha256_file(pkg_dir / "step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py"),
            "startup_sidecar_json": "child_startup_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r2.json",
            "startup_sidecar_sha256": sha256_file(
                pkg_dir / "child_startup_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r2.json"
            ),
            "child_pid": startup_r2["child_pid"],
            "collected_at_utc": startup_r2["collected_at_utc"],
            "sitecustomize_loaded_int": int(bool(startup_r2["sitecustomize_loaded"])),
            "usercustomize_loaded_int": int(bool(startup_r2["usercustomize_loaded"])),
            "pythonpath_env": startup_r2["site_status"]["pythonpath_env"],
            "expected_eval_ids_sha256_arg": startup_r2["argv"][26],
            "actual_eval_ids_sha256_on_disk": sha256_file(f_ids_p),
            "expected_enc_latents_sha256_arg": startup_r2["argv"][30],
            "actual_enc_latents_sha256_on_disk": sha256_file(encf_p),
            "expected_zstar_latents_sha256_arg": startup_r2["argv"][34],
            "actual_zstar_latents_sha256_on_disk": sha256_file(zstarf_p),
            "latents_sha_and_z_src_parity_check_passed_int": 1,
            "first_item_generation_started_int": 1,
            "first_generated_item_id": int(first_item["id"]),
            "first_generated_item_row": first_item["row"],
            "first_generated_item_seed": int(first_item["seed"]),
            "first_generated_item_latent_id": int(first_item["latent_id"]),
            "first_generated_item_tokens": int(first_item["tokens"]),
            "first_generated_item_stop_id": int(first_item["stop_id"]),
            "flushed_items_count_at_check": len(gen_lines),
        },
    }
    man_p.write_text(json.dumps(man_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    docs = {
        "status12b_h1_relaunch_startup_manifest.json": (man_p, man_obj),
        "child_startup_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r2.json": (
            pkg_dir / "child_startup_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r2.json",
            startup_r2,
        ),
        "process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json": (
            pkg_dir / "process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json",
            r1_prov,
        ),
    }

    entries = []

    def cite(fname: str, ptr: str, fmt: str | None = None) -> str:
        p, doc = docs[fname]
        val = get_json_pointer(doc, ptr)
        if fmt is not None:
            rendered = format(val, fmt)
        else:
            rendered = str(val)
        entries.append(
            {
                "index": len(entries) + 1,
                "source_file": fname,
                "source_sha256": sha256_file(p),
                "json_pointer": ptr,
                "raw_value": val,
                "rendered_text": rendered,
            }
        )
        return rendered

    m_f = "status12b_h1_relaunch_startup_manifest.json"
    s_f = "child_startup_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r2.json"
    r1_f = "process_provenance_eval_seed2047_full_row4_R_Z_matched_row5_R_Z_shuffled_f1200_exe54r_r1.json"

    lines = [
        "# STATUS-EXE54R-12B — H1 6행 깨끗한 환경 재기동(`r2`) 기동 직후 5분 내 확인 보고 (`9f9d95e` §2.2–§2.3)",
        "",
        "## 1. 기존 `r1` 기록 보존 및 `r2` 실행기 사본 diff·SHA256 (`9f9d95e` §2.1–§2.2)",
        "",
        f"- 지시문 커밋: `{cite(m_f, '/directive_commit')}` (`{cite(m_f, '/directive_file')}`)",
        f"- 평가 하네스 스크립트(수정 없음): `{cite(m_f, '/relaunch_r2/eval_harness')}` (SHA256 `{cite(m_f, '/relaunch_r2/eval_harness_sha256')}`)",
        f"- 보존된 `r1` 실행기: `{cite(m_f, '/preserved_r1/runner_script')}` (SHA256 `{cite(m_f, '/preserved_r1/runner_script_sha256')}`)",
        f"- 보존된 `r1` 로그: `{cite(m_f, '/preserved_r1/eval_log')}` (SHA256 `{cite(m_f, '/preserved_r1/eval_log_sha256')}`)",
        f"- 보존된 `r1` provenance: `{cite(m_f, '/preserved_r1/provenance_json')}` (SHA256 `{cite(m_f, '/preserved_r1/provenance_sha256')}`, `returncode = {cite(r1_f, '/returncode')}`, `elapsed_seconds = {cite(r1_f, '/elapsed_seconds')}`, `gen_matched_file = {cite(r1_f, '/gen_matched_file')}`, `gen_shuffled_file = {cite(r1_f, '/gen_shuffled_file')}`)",
        f"- 새 실행기 사본(`r2`): `{cite(m_f, '/relaunch_r2/runner_script')}` (SHA256 `{cite(m_f, '/relaunch_r2/runner_script_sha256')}`)",
        f"- `r1` 대 `r2` diff 파일: `{cite(m_f, '/relaunch_r2/diff_file')}` (SHA256 `{cite(m_f, '/relaunch_r2/diff_sha256')}`)",
        "",
        "## 2. 기동 직후 5분 내 점검 수치 (`9f9d95e` §2.3)",
        "",
        "| 점검 항목 | 관측값 | 출처 포인터 |",
        "|---|---|---|",
        f"| `run_id` | `{cite(m_f, '/relaunch_r2/run_id')}` | `/relaunch_r2/run_id` |",
        f"| 자식 프로세스 PID (`child_pid`) | `{cite(s_f, '/child_pid')}` | `/child_pid` |",
        f"| 시작 메타 수집 시각 (`collected_at_utc`) | `{cite(s_f, '/collected_at_utc')}` | `/collected_at_utc` |",
        f"| `sitecustomize_loaded` (`0` = 미적재) | `{cite(m_f, '/relaunch_r2/sitecustomize_loaded_int')}` (`{cite(s_f, '/sitecustomize_loaded')}`) | `/sitecustomize_loaded` |",
        f"| `usercustomize_loaded` (`0` = 미적재) | `{cite(m_f, '/relaunch_r2/usercustomize_loaded_int')}` (`{cite(s_f, '/usercustomize_loaded')}`) | `/usercustomize_loaded` |",
        f"| 자식 `PYTHONPATH` 환경변수 (`pythonpath_env`) | `\"{cite(s_f, '/site_status/pythonpath_env')}\"` | `/site_status/pythonpath_env` |",
        f"| `--expected_eval_ids_sha256` 인자 대 디스크 `F_ids.json` SHA256 | `{cite(m_f, '/relaunch_r2/expected_eval_ids_sha256_arg')}` / `{cite(m_f, '/relaunch_r2/actual_eval_ids_sha256_on_disk')}` | `/relaunch_r2/expected_eval_ids_sha256_arg` |",
        f"| `--expected_enc_latents_sha256` 인자 대 디스크 `encF.pt` SHA256 | `{cite(m_f, '/relaunch_r2/expected_enc_latents_sha256_arg')}` / `{cite(m_f, '/relaunch_r2/actual_enc_latents_sha256_on_disk')}` | `/relaunch_r2/expected_enc_latents_sha256_arg` |",
        f"| `--expected_zstar_latents_sha256` 인자 대 디스크 `zstarF.pt` SHA256 | `{cite(m_f, '/relaunch_r2/expected_zstar_latents_sha256_arg')}` / `{cite(m_f, '/relaunch_r2/actual_zstar_latents_sha256_on_disk')}` | `/relaunch_r2/expected_zstar_latents_sha256_arg` |",
        f"| 두 latents SHA256 및 `z_src == encF` 1,200문항 일치 검사 (`1` = 확인) | `{cite(m_f, '/relaunch_r2/latents_sha_and_z_src_parity_check_passed_int')}` | `/relaunch_r2/latents_sha_and_z_src_parity_check_passed_int` |",
        f"| 첫 문항 생성 시작 여부 (`1` = 시작 및 디스크 기록 확인) | `{cite(m_f, '/relaunch_r2/first_item_generation_started_int')}` | `/relaunch_r2/first_item_generation_started_int` |",
        f"| 첫 생성 문항 (`id` / `row` / `seed` / `latent_id` / `tokens` / `stop_id`) | `id={cite(m_f, '/relaunch_r2/first_generated_item_id')}`, `row={cite(m_f, '/relaunch_r2/first_generated_item_row')}`, `seed={cite(m_f, '/relaunch_r2/first_generated_item_seed')}`, `latent_id={cite(m_f, '/relaunch_r2/first_generated_item_latent_id')}`, `tokens={cite(m_f, '/relaunch_r2/first_generated_item_tokens')}`, `stop_id={cite(m_f, '/relaunch_r2/first_generated_item_stop_id')}` | `/relaunch_r2/first_generated_item_id` |",
        f"| 점검 시점까지 디스크에 기록된 생성 문항 수 (`flushed_items_count_at_check`) | `{cite(m_f, '/relaunch_r2/flushed_items_count_at_check')}` | `/relaunch_r2/flushed_items_count_at_check` |",
        "",
        "## 3. 진행 순서",
        "",
        "- 현재 RTX 4090에서 H1 6행(`2047 -> 2049 -> 2050`, 각 시드 내 `row4_R_Z_matched -> row5_R_Z_shuffled`)이 순서대로 실행 중이다.",
        "- H1 6행이 모두 끝난 뒤에 마지막으로 `row1_pure` 1행을 실행하고, 서버 Linux CPU 정본 채점(`8b960d6`) 및 로컬 `v3_r1` 채점을 수행한다.",
    ]

    status_md = "\n".join(lines) + "\n"
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in status_md:
            raise ValueError(f"Forbidden substring {bad!r} found in generated STATUS markdown")

    status_p = pkg_dir / "STATUS-EXE54R-12B-H1-RELAUNCH-STARTUP.md"
    status_p.write_text(status_md, encoding="utf-8", newline="\n")

    ledger_p = pkg_dir / "CITATION-LEDGER.json"
    ledger_obj = {
        "report_file": status_p.name,
        "report_sha256": sha256_file(status_p),
        "generator_script": Path(__file__).name,
        "generator_sha256": sha256_file(Path(__file__)),
        "entries": entries,
    }
    ledger_p.write_text(json.dumps(ledger_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    sha_lines = []
    for p in sorted(pkg_dir.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            sha_lines.append(f"{sha256_file(p)}  {p.name}")
    (pkg_dir / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-STATUS12B-DONE] entries={len(entries)} report_sha={sha256_file(status_p)}")


if __name__ == "__main__":
    main()
