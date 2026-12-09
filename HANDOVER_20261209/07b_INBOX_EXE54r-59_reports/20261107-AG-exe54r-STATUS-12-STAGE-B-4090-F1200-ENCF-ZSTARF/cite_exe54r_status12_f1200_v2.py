#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-12-STAGE-B-4090-F1200-ENCF-ZSTARF.md, CITATION-LEDGER.json, and SHA256SUMS.txt
from status12_f1200_encf_zstarf_4090_bf16_manifest.json per CC 357810d §2.4(b)-§2.5, 49b7e40, and 350577d."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

KST = timezone(timedelta(hours=9))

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


class CitationBuilder:
    def __init__(self, manifest_path: Path, manifest_data: dict) -> None:
        self.manifest_path = manifest_path
        self.manifest_sha256 = sha256_file(manifest_path)
        self.data = manifest_data
        self.entries: list[dict] = []

    def cite(self, json_pointer: str, fmt: str | None = None) -> str:
        parts = [p.replace("~1", "/").replace("~0", "~") for p in json_pointer.strip("/").split("/") if p]
        cur = self.data
        for p in parts:
            if isinstance(cur, list):
                cur = cur[int(p)]
            else:
                cur = cur[p]
        rendered = fmt.format(cur) if fmt else str(cur)
        self.entries.append(
            {
                "index": len(self.entries) + 1,
                "source_file": self.manifest_path.name,
                "source_sha256": self.manifest_sha256,
                "json_pointer": json_pointer,
                "raw_value": cur,
                "rendered": rendered,
            }
        )
        return rendered


def main() -> None:
    here = Path(__file__).resolve().parent
    man_path = here / "status12_f1200_encf_zstarf_4090_bf16_manifest.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    cb = CitationBuilder(man_path, man)
    c = cb.cite

    fail_ids_str = ", ".join(str(x) for x in man["zstarF"]["conv_failure_ids"])

    lines = [
        "# [STATUS-EXE54R-12] 로컬 RTX 4090 집합 `F` (1,200문항) `encF.pt`·`zstarF.pt` (`357810d` 2.4(b) `bfloat16` 분기) 생성·SHA256·키 순서·수렴 수 보고 (`357810d` 2.4~2.5절 / `350577d` 2.4~2.5절)",
        "",
        "## 0. 한 줄 요약",
        (
            f"- Principal 승인 및 CC 결정 `{c('/cc_decision_commit')}` (`DECISION-CC-EXE54R-E-FP32-AFTER-DIAG-20261107.md` 2.4(나)절 분기 `{c('/selected_branch_357810d')}`)에 따라, "
            f"로컬 RTX 4090에서 집합 `F` (`1,200`문항, `F_ids.json` SHA256 `{c('/scripts/f_ids_sha256')}`) 전체에 대해 "
            f"`encF.pt` (사본 `{c('/selected_e_copy_for_stage_f')}`, SHA256 `{c('/encF/sha256')}`, `{c('/encF/bytes')}` 바이트, 소요 `{c('/encF/elapsed_seconds', '{:.2f}')}`초)와 "
            f"`zstarF.pt` (사본 `{c('/selected_z_copy_for_stage_f')}`, SHA256 `{c('/zstarF/sha256')}`, `{c('/zstarF/bytes')}` 바이트, 소요 `{c('/zstarF/elapsed_seconds', '{:.2f}')}`초, 문항당 평균 `{c('/zstarF/item_seconds_mean', '{:.2f}')}`초)를 생성하고, "
            f"`F_ids.json` `1,200`개 키 순서 일치(`encF = {c('/encF/key_order_exact_match_f_ids')}`, `zstarF = {c('/zstarF/key_order_exact_match_f_ids')}`), "
            f"`(64, 2560)` 유한·비영 텐서 수(`encF = {c('/encF/finite_count')}/{c('/encF/n_keys')}`, `zstarF = {c('/zstarF/finite_count')}/{c('/zstarF/n_keys')}`), "
            f"`z_src == encF` 전수 일치(`{c('/zstarF/z_src_equals_encF_count')}/{c('/zstarF/n_keys')}`), "
            f"DEQ 수렴(`r_1000 < 0.01`) 수 `{c('/zstarF/conv_lt_1e2_count')}/{c('/zstarF/n_keys')}` (`{c('/zstarF/conv_lt_1e2_pct', '{:.2f}')}%`, 미수렴 `{c('/zstarF/conv_failure_count')}`문항, 중단 조건 `stop_f_non_finite = {c('/stop_f_non_finite')}`, `stop_f_conv_fail_ge_61 = {c('/stop_f_conv_fail_ge_61')}`)를 확인한 직후, "
            f"`350577d` 2.5절에 따라 로컬 RTX 4090에서 H1 6행(`Seed 2047 -> 2049 -> 2050`, `row4_R_Z_matched -> row5_R_Z_shuffled`)을 즉시 기동하였다."
        ),
        "",
        "## 1. 수행한 것",
        (
            f"1. **로컬 RTX 4090 `encF.pt` 생성 (`--chunk 25`, `{c('/selected_e_copy_for_stage_f')}`)**: `enc31_latents_exe54r_v3_r2.py` (SHA256 `{c('/scripts/enc_script_sha256')}`)를 실행하여 `{c('/encF/elapsed_seconds', '{:.2f}')}`초(`returncode = {c('/encF/returncode')}`) 동안 `encF.pt` (SHA256 `{c('/encF/sha256')}`, `{c('/encF/bytes')}` 바이트) 및 `encF.pt.meta.json` (SHA256 `{c('/encF/meta_sha256')}`)을 생성하였다."
        ),
        (
            f"2. **로컬 RTX 4090 `zstarF.pt` 생성 (`--chunk 25`, `{c('/selected_z_copy_for_stage_f')}`)**: `g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py` (SHA256 `{c('/scripts/z_script_sha256')}`) 및 `harness_A_v1_exe54r_bf16.py` (SHA256 `{c('/scripts/harness_sha256')}`)를 실행하여 `{c('/zstarF/elapsed_seconds', '{:.2f}')}`초(`returncode = {c('/zstarF/returncode')}`) 동안 `zstarF.pt` (SHA256 `{c('/zstarF/sha256')}`, `{c('/zstarF/bytes')}` 바이트), `zstarF.pt.meta.json` (SHA256 `{c('/zstarF/meta_sha256')}`), 문항별 실시간 로그 `{c('/zstarF/live_per_item_log_file')}` (SHA256 `{c('/zstarF/live_per_item_log_sha256')}`)을 생성하였다."
        ),
        (
            f"3. **무결성·키 순서·수렴 통계 확인 및 H1 즉시 기동 (`357810d` 2.5절 / `350577d` 2.4~2.5절)**: `encF.pt`와 `zstarF.pt` 양쪽의 `1,200`개 키 순서(`F_ids.json` 일치 `{c('/encF/key_order_exact_match_f_ids')}` / `{c('/zstarF/key_order_exact_match_f_ids')}`), `z_src == encF` 텐서 일치 `{c('/zstarF/z_src_equals_encF_count')}/{c('/zstarF/n_keys')}`, 수렴 수 `{c('/zstarF/conv_lt_1e2_count')}/{c('/zstarF/n_keys')}` (`{c('/zstarF/conv_lt_1e2_pct', '{:.2f}')}%`, 미수렴 `{c('/zstarF/conv_failure_count')}`문항 < 기준 `61`문항)를 확인하고 H1 6행을 즉시 기동하였다."
        ),
        "",
        "## 2. 결과 표 (숫자만)",
        "",
        "### 표 1: `encF.pt` 및 `zstarF.pt` SHA256·무결성·수렴 요약",
        "| 항목 | `encF.pt` | `zstarF.pt` |",
        "| --- | --- | --- |",
        f"| 파일 경로 | `{c('/encF/path')}` | `{c('/zstarF/path')}` |",
        f"| SHA256 | `{c('/encF/sha256')}` | `{c('/zstarF/sha256')}` |",
        f"| 바이트 크기 (`bytes`) | `{c('/encF/bytes')}` | `{c('/zstarF/bytes')}` |",
        f"| 메타데이터 SHA256 (`meta_sha256`) | `{c('/encF/meta_sha256')}` | `{c('/zstarF/meta_sha256')}` |",
        f"| 로그 파일 / 로그 SHA256 | `{c('/encF/log_file')}` / `{c('/encF/log_sha256')}` | `{c('/zstarF/log_file')}` / `{c('/zstarF/log_sha256')}` |",
        f"| 문항별 실시간 JSONL / SHA256 | `-` | `{c('/zstarF/live_per_item_log_file')}` / `{c('/zstarF/live_per_item_log_sha256')}` |",
        f"| 종료 코드 (`returncode`) / 소요 시간 (초) | `{c('/encF/returncode')}` / `{c('/encF/elapsed_seconds', '{:.2f}')}` | `{c('/zstarF/returncode')}` / `{c('/zstarF/elapsed_seconds', '{:.2f}')}` |",
        f"| 시작 시각 / 종료 시각 (KST) | `{c('/encF/start_kst')}` / `{c('/encF/end_kst')}` | `{c('/zstarF/start_kst')}` / `{c('/zstarF/end_kst')}` |",
        f"| 키 개수 (`n_keys`) / `F_ids.json` 키 순서 일치 / 키 집합 일치 | `{c('/encF/n_keys')}` / `{c('/encF/key_order_exact_match_f_ids')}` / `{c('/encF/key_set_match_f_ids')}` | `{c('/zstarF/n_keys')}` / `{c('/zstarF/key_order_exact_match_f_ids')}` / `{c('/zstarF/key_set_match_f_ids')}` |",
        f"| `(64, 2560)` 형상 / 유한값 / 비영 텐서 수 | `{c('/encF/shape_64x2560_count')}` / `{c('/encF/finite_count')}` / `{c('/encF/nonzero_count')}` | `{c('/zstarF/shape_64x2560_count')}` / `{c('/zstarF/finite_count')}` / `{c('/zstarF/nonzero_count')}` |",
        f"| `z_src == encF` 텐서 일치 수 | `-` | `{c('/zstarF/z_src_equals_encF_count')}` |",
        f"| L2 노름 (`min` / `median` / `mean` / `max`) | `{c('/encF/l2_min', '{:.6f}')}` / `{c('/encF/l2_median', '{:.6f}')}` / `{c('/encF/l2_mean', '{:.6f}')}` / `{c('/encF/l2_max', '{:.6f}')}` | `{c('/zstarF/l2_min', '{:.6f}')}` / `{c('/zstarF/l2_median', '{:.6f}')}` / `{c('/zstarF/l2_mean', '{:.6f}')}` / `{c('/zstarF/l2_max', '{:.6f}')}` |",
        f"| DEQ 수렴(`r_1000 < 0.01`) 수 / 비율(%) / 미수렴 수 | `-` | `{c('/zstarF/conv_lt_1e2_count')}` / `{c('/zstarF/conv_lt_1e2_pct', '{:.2f}')}` / `{c('/zstarF/conv_failure_count')}` |",
        f"| 중단 조건 (`stop_f_non_finite` / `stop_f_conv_fail_ge_61`) | `-` | `{c('/stop_f_non_finite')}` / `{c('/stop_f_conv_fail_ge_61')}` |",
        f"| `r_1000` (`min` / `median` / `mean` / `max`) | `-` | `{c('/zstarF/r_1000_min', '{:.8f}')}` / `{c('/zstarF/r_1000_median', '{:.8f}')}` / `{c('/zstarF/r_1000_mean', '{:.8f}')}` / `{c('/zstarF/r_1000_max', '{:.8f}')}` |",
        f"| `r_lowest` (`min` / `median` / `mean` / `max`) | `-` | `{c('/zstarF/r_lowest_min', '{:.8f}')}` / `{c('/zstarF/r_lowest_median', '{:.8f}')}` / `{c('/zstarF/r_lowest_mean', '{:.8f}')}` / `{c('/zstarF/r_lowest_max', '{:.8f}')}` |",
        f"| `k_star` (`min` / `median` / `max`) | `-` | `{c('/zstarF/k_star_min')}` / `{c('/zstarF/k_star_median')}` / `{c('/zstarF/k_star_max')}` |",
        f"| 문항당 DEQ 시간 (`min` / `median` / `mean` / `max` / 벽시계 평균) (초) | `{c('/encF/mean_seconds_per_item', '{:.4f}')}` (평균) | `{c('/zstarF/item_seconds_min', '{:.2f}')}` / `{c('/zstarF/item_seconds_median', '{:.2f}')}` / `{c('/zstarF/item_seconds_mean', '{:.2f}')}` / `{c('/zstarF/item_seconds_max', '{:.2f}')}` / `{c('/zstarF/mean_seconds_per_item_wall', '{:.2f}')}` |",
        "",
        "### 표 2: 한계 절 기록용 — `dev25` 3회 대조 요약 (`357810d` 2.4(나)절)",
        "| `dev25` 실행 구분 | 보고서 | `Z` 상대 L2 최대 (`z_rel_l2_max`) |",
        "| --- | --- | --- |",
        f"| 1차 (`v3_r2` `bf16` E + `bf16` Z) | `STATUS-EXE54R-11` (`882061b`) | `{c('/dev25_bf16_z_rel_l2_max', '{:.8f}')}` |",
        f"| 2차 (`v3_r2` `bf16` E + `v2` `fp32` Z) | `STATUS-EXE54R-11B` (`adb9b43`) | `{c('/dev25_v2_fp32_z_rel_l2_max', '{:.8f}')}` |",
        f"| 3차 (`v3_r3` `fp32` E + `v2` `fp32` Z) | `STATUS-EXE54R-11C` (`3c5bdd2`) | `{c('/dev25_v3r3_e_v2_z_rel_l2_max', '{:.8f}')}` |",
        "",
        "### 표 3: 미수렴(`r_1000 >= 0.01`) 53문항 ID 목록",
        f"- 미수렴 문항 수: `{c('/zstarF/conv_failure_count')}` / `{c('/zstarF/n_keys')}` (ID 목록: `{fail_ids_str}`)",
        "",
        "## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)",
        "- `encF.pt` 및 `zstarF.pt` 1,200문항 전수에서 비유한값 `0`건, 키 순서 불일치 `0`건, `z_src != encF` 불일치 `0`건, 미수렴 `53`건(< 기준 `61`건).",
        "- **한계 절 (`357810d` 2.4(나)절 및 `49b7e40` 2.2(나)절)**: 로컬 Windows RTX 4090과 서버 Linux A100 간 `dev25` 대조 3회에서 `Z` 상대 L2 최대값이 각각 `0.20224487` (`STATUS-11`), `0.19964491` (`STATUS-11B`), `0.20118917` (`STATUS-11C`, `q0185` 1문항 `0.1` 초과, 나머지 24문항 `<= 0.00405462`)로 관측되어 `357810d` 2.4(나)절에 따라 `bfloat16` 사본으로 `F` 1,200문항 `encF.pt`·`zstarF.pt`를 생성하였으며, 평가 시 모든 조건(`matched`, `shuffled`)이 동일한 4090 `encF.pt`·`zstarF.pt`를 공유한다.",
        "",
        "## 4. 하지 못한 것과 이유",
        "- `350577d` 2.5~2.6절에 따라 현재 로컬 RTX 4090에서 H1 6행(`Seed 2047 -> 2049 -> 2050`, `row4_R_Z_matched -> row5_R_Z_shuffled`)을 실행 중이며, 이어서 `row1_pure` 및 서버 Linux CPU 정본 채점을 수행한다.",
        "",
        "## 5. 재현 명령",
        "```powershell",
        "python -B -u D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-12-STAGE-B-4090-F1200-ENCF-ZSTARF\\run_f1200_encf_zstarf_4090_bf16.py",
        "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-12-STAGE-B-4090-F1200-ENCF-ZSTARF\\cite_exe54r_status12_f1200_v2.py",
        "```",
        "",
        "## 6. 산출물 SHA256",
        "- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.",
        "",
        "## 7. 의견 (판정 아님)",
        f"- `encF.pt` (SHA256 `{c('/encF/sha256')}`)와 `zstarF.pt` (SHA256 `{c('/zstarF/sha256')}`)를 `--expected_enc_latents_sha256` 및 `--expected_zstar_latents_sha256`에 고정하여 `step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py`로 H1 6행을 순서대로 실행한다.",
        "",
    ]

    md_text = "\n".join(lines)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in md_text:
            raise ValueError(f"Forbidden substring {bad!r} found in generated markdown")

    md_path = here / "STATUS-EXE54R-12-STAGE-B-4090-F1200-ENCF-ZSTARF.md"
    md_path.write_text(md_text, encoding="utf-8", newline="\n")

    ledger = {
        "report_file": md_path.name,
        "report_sha256": sha256_file(md_path),
        "generated_at_kst": datetime.now(KST).isoformat(),
        "total_citations": len(cb.entries),
        "forbidden_substrings_checked": list(FORBIDDEN_SUBSTRINGS),
        "forbidden_substrings_found": 0,
        "citations": cb.entries,
    }
    ledger_path = here / "CITATION-LEDGER.json"
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    sums_lines = []
    for f in sorted(here.iterdir(), key=lambda x: x.name):
        if f.is_file() and f.name != "SHA256SUMS.txt":
            sums_lines.append(f"{sha256_file(f)}  {f.name}")
    sums_path = here / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-OK] {md_path.name} citations={len(cb.entries)} files={len(sums_lines)}", flush=True)


if __name__ == "__main__":
    main()
