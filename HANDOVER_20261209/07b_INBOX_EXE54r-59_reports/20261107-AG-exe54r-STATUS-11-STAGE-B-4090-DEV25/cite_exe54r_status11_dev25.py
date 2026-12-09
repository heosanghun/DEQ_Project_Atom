#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-11-STAGE-B-4090-DEV25.md, CITATION-LEDGER.json, and SHA256SUMS.txt
from status11_dev25_4090_bf16_manifest.json per CC 350577d §2.3 and 2bf2cdc."""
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
    man_path = here / "status11_dev25_4090_bf16_manifest.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    cb = CitationBuilder(man_path, man)
    c = cb.cite

    lines = [
        "# [STATUS-EXE54R-11] 로컬 RTX 4090 `dev25` E·Z (`bfloat16` 하네스) 계산·대조 기록 및 `350577d` 2.3절 중단 조건(`z_rel_l2_max > 0.1`) 발동에 따른 정지 보고",
        "",
        "## 0. 한 줄 요약",
        (
            f"- Principal 승인 및 CC 결정 `{c('/cc_decision_commit')}` (`DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md` 2.3절)에 따라, "
            f"로컬 RTX 4090에서 `dev25` (`{c('/summary/n_items')}`문항, SHA256 `{c('/scripts/dev25_ids_sha256')}`)에 대해 E (`enc31_latents_exe54r_v3_r2.py`, 소요 `{c('/e_run/elapsed_seconds', '{:.2f}')}`초)와 "
            f"Z (`g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py` + `harness_A_v1_exe54r_bf16.py`, 소요 `{c('/z_run/elapsed_seconds', '{:.2f}')}`초, 문항당 평균 `{c('/z_run/item_seconds_mean', '{:.2f}')}`초)를 계산하여 "
            f"기준 `enc31.pt` / `zstar31.pt`와 대조한 결과, "
            f"비유한값 `0`건(`stop_non_finite = {c('/summary/stop_non_finite')}`), "
            f"수렴(`r_1000 < 0.01`) 수 `ref = {c('/summary/conv_ref_lt_1e2_count')}/{c('/summary/n_items')}`, `4090 = {c('/summary/conv_new_lt_1e2_count')}/{c('/summary/n_items')}`, 일치 `{c('/summary/conv_agreement_count')}/{c('/summary/n_items')}` (`stop_conv_fail_gt_5 = {c('/summary/stop_conv_fail_gt_5')}`), "
            f"E 상대 L2 (`min = {c('/summary/e_rel_l2_min', '{:.8f}')}`, `median = {c('/summary/e_rel_l2_median', '{:.8f}')}`, `mean = {c('/summary/e_rel_l2_mean', '{:.8f}')}`, `max = {c('/summary/e_rel_l2_max', '{:.8f}')}`), "
            f"Z 상대 L2 중앙값 `{c('/summary/z_rel_l2_median', '{:.8f}')}`, 평균 `{c('/summary/z_rel_l2_mean', '{:.8f}')}`이나 "
            f"25문항 중 2문항(`{c('/per_item/7/key')}` `z_rel_l2 = {c('/per_item/7/z_rel_l2', '{:.8f}')}`, `{c('/per_item/20/key')}` `z_rel_l2 = {c('/per_item/20/z_rel_l2', '{:.8f}')}`)에서 `> 0.1`이 발생하여 최댓값 `z_rel_l2_max = {c('/summary/z_rel_l2_max', '{:.8f}')}` (`stop_z_rel_l2_gt_0p1 = {c('/summary/stop_z_rel_l2_gt_0p1')}`, `any_stop_triggered = {c('/summary/any_stop_triggered')}`)이 기록되었으므로, "
            f"`350577d` 2.3절 지시('비유한값 발생, 수렴 실패 > 5/25, 또는 Z 상대 L2 > 0.1이면 멈추고 보고합니다')에 따라 2.4절(`F` 1,200문항 `encF.pt`·`zstarF.pt` 생성)을 기동하지 않고 즉시 정지하여 보고한다."
        ),
        "",
        "## 1. 수행한 것",
        (
            f"1. **로컬 RTX 4090 `dev25` E 계산 (`350577d` 2.3절)**: `enc31_latents_exe54r_v3_r2.py` (SHA256 `{c('/scripts/enc_script_sha256')}`)를 실행하여 `{c('/e_run/elapsed_seconds', '{:.2f}')}`초(문항당 평균 `{c('/e_run/mean_seconds_per_item', '{:.4f}')}`초, `returncode = {c('/e_run/returncode')}`) 동안 `enc_dev25_4090_v3r2.pt` (SHA256 `{c('/e_run/out_pt_sha256')}`, `{c('/e_run/out_pt_bytes')}` 바이트) 및 메타데이터(SHA256 `{c('/e_run/out_meta_sha256')}`)를 생성하였다."
        ),
        (
            f"2. **로컬 RTX 4090 `dev25` Z 계산 (`bfloat16` 하네스)**: `g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py` (SHA256 `{c('/scripts/z_script_sha256')}`) 및 `harness_A_v1_exe54r_bf16.py` (SHA256 `{c('/scripts/harness_bf16_sha256')}`)를 실행하여 `{c('/z_run/elapsed_seconds', '{:.2f}')}`초(문항당 순수 DEQ 시간 `min = {c('/z_run/item_seconds_min', '{:.2f}')}`초, `median = {c('/z_run/item_seconds_median', '{:.2f}')}`초, `mean = {c('/z_run/item_seconds_mean', '{:.2f}')}`초, `max = {c('/z_run/item_seconds_max', '{:.2f}')}`초, `returncode = {c('/z_run/returncode')}`) 동안 `zstar_dev25_4090_bf16.pt` (SHA256 `{c('/z_run/out_pt_sha256')}`, `{c('/z_run/out_pt_bytes')}` 바이트) 및 메타데이터(SHA256 `{c('/z_run/out_meta_sha256')}`)를 생성하였다."
        ),
        (
            f"3. **`enc31.pt` / `zstar31.pt` 대조 및 3대 중단 조건 확인**: `token_ids_sha256` 일치 `{c('/summary/token_ids_sha256_match_count')}/{c('/summary/n_items')}`, `z_src == e_new` 일치 `{c('/summary/z_src_matches_e_new_count')}/{c('/summary/n_items')}`, 비유한값(`e_non_finite_count = {c('/summary/e_non_finite_count')}`, `z_non_finite_count = {c('/summary/z_non_finite_count')}`), 수렴 미달(`r_1000 >= 0.01`) `{c('/summary/conv_failure_new_count')}/{c('/summary/n_items')}` (기준 `> 5` 해당 여부 `{c('/summary/stop_conv_fail_gt_5')}`), Z 상대 L2 (`median = {c('/summary/z_rel_l2_median', '{:.8f}')}`, `mean = {c('/summary/z_rel_l2_mean', '{:.8f}')}`, `max = {c('/summary/z_rel_l2_max', '{:.8f}')}`, 기준 `> 0.1` 해당 여부 `{c('/summary/stop_z_rel_l2_gt_0p1')}`)을 확인하고 `any_stop_triggered = {c('/summary/any_stop_triggered')}`에 따라 정지하였다."
        ),
        "",
        "## 2. 결과 표 (숫자만)",
        "",
        "### 표 1: `dev25` E·Z 요약 통계 및 `350577d` 2.3절 중단 조건 3종 확인",
        "| 지표 | 값 |",
        "| --- | --- |",
        f"| 문항 수 (`n_items`) / `token_ids_sha256` 일치 수 / `z_src == e_new` 일치 수 | `{c('/summary/n_items')}` / `{c('/summary/token_ids_sha256_match_count')}` / `{c('/summary/z_src_matches_e_new_count')}` |",
        f"| E 실행 시간 (`elapsed_seconds`) / 문항당 시간 (초) | `{c('/e_run/elapsed_seconds', '{:.2f}')}` / `{c('/e_run/mean_seconds_per_item', '{:.4f}')}` |",
        f"| Z 전체 실행 시간 (`elapsed_seconds`) / 벽시계 문항당 평균 (초) | `{c('/z_run/elapsed_seconds', '{:.2f}')}` / `{c('/z_run/mean_seconds_per_item_wall', '{:.2f}')}` |",
        f"| Z 문항당 DEQ 시간 (`min` / `median` / `mean` / `max`) (초) | `{c('/z_run/item_seconds_min', '{:.2f}')}` / `{c('/z_run/item_seconds_median', '{:.2f}')}` / `{c('/z_run/item_seconds_mean', '{:.2f}')}` / `{c('/z_run/item_seconds_max', '{:.2f}')}` |",
        f"| E 상대 L2 (`min` / `median` / `mean` / `max`) | `{c('/summary/e_rel_l2_min', '{:.8f}')}` / `{c('/summary/e_rel_l2_median', '{:.8f}')}` / `{c('/summary/e_rel_l2_mean', '{:.8f}')}` / `{c('/summary/e_rel_l2_max', '{:.8f}')}` |",
        f"| E 코사인 유사도 (`min` / `median` / `max`) | `{c('/summary/e_cosine_min', '{:.8f}')}` / `{c('/summary/e_cosine_median', '{:.8f}')}` / `{c('/summary/e_cosine_max', '{:.8f}')}` |",
        f"| Z 상대 L2 (`min` / `median` / `mean` / `max`) | `{c('/summary/z_rel_l2_min', '{:.8f}')}` / `{c('/summary/z_rel_l2_median', '{:.8f}')}` / `{c('/summary/z_rel_l2_mean', '{:.8f}')}` / `{c('/summary/z_rel_l2_max', '{:.8f}')}` |",
        f"| Z 코사인 유사도 (`min` / `median` / `max`) | `{c('/summary/z_cosine_min', '{:.8f}')}` / `{c('/summary/z_cosine_median', '{:.8f}')}` / `{c('/summary/z_cosine_max', '{:.8f}')}` |",
        f"| 수렴(`r_1000 < 0.01`) 수 (`ref` / `4090` / 양쪽 일치 수) | `{c('/summary/conv_ref_lt_1e2_count')}` / `{c('/summary/conv_new_lt_1e2_count')}` / `{c('/summary/conv_agreement_count')}` |",
        f"| 중단 조건 1: 비유한값 발생 여부 (`stop_non_finite`) | `{c('/summary/stop_non_finite')}` (`e_non_finite = {c('/summary/e_non_finite_count')}`, `z_non_finite = {c('/summary/z_non_finite_count')}`) |",
        f"| 중단 조건 2: 수렴 미달 `> 5` 여부 (`stop_conv_fail_gt_5`) | `{c('/summary/stop_conv_fail_gt_5')}` (`conv_failure_new_count = {c('/summary/conv_failure_new_count')}`) |",
        f"| 중단 조건 3: Z 상대 L2 `> 0.1` 여부 (`stop_z_rel_l2_gt_0p1`) | `{c('/summary/stop_z_rel_l2_gt_0p1')}` (`z_rel_l2_max = {c('/summary/z_rel_l2_max', '{:.8f}')}`) |",
        f"| 종합 중단 플래그 (`any_stop_triggered`) | `{c('/summary/any_stop_triggered')}` |",
        "",
        "### 표 2: `dev25` 25문항 개별 대조 표",
        "| 순번 | `key` | `tok_match` | `e_rel_l2` | `z_rel_l2` | `z_cosine` | `r_1000_ref` | `r_1000_new` | `k_star_ref` | `k_star_new` | `conv_agree` | `z_sec` |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    for i in range(25):
        lines.append(
            f"| `{c(f'/per_item/{i}/rank')}` | `{c(f'/per_item/{i}/key')}` | `{c(f'/per_item/{i}/token_ids_sha256_match')}` | "
            f"`{c(f'/per_item/{i}/e_rel_l2', '{:.8f}')}` | `{c(f'/per_item/{i}/z_rel_l2', '{:.8f}')}` | `{c(f'/per_item/{i}/z_cosine', '{:.8f}')}` | "
            f"`{c(f'/per_item/{i}/r_1000_ref', '{:.8f}')}` | `{c(f'/per_item/{i}/r_1000_new', '{:.8f}')}` | "
            f"`{c(f'/per_item/{i}/k_star_ref')}` | `{c(f'/per_item/{i}/k_star_new')}` | `{c(f'/per_item/{i}/conv_agreement')}` | `{c(f'/per_item/{i}/z_item_seconds', '{:.2f}')}` |"
        )

    lines.extend(
        [
            "",
            "## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)",
            (
                f"- **`350577d` 2.3절 중단 조건 3 (`stop_z_rel_l2_gt_0p1 = {c('/summary/stop_z_rel_l2_gt_0p1')}`) 발동**: "
                f"`dev25` `{c('/summary/n_items')}`문항 중 `23`문항의 Z 상대 L2는 `{c('/summary/z_rel_l2_min', '{:.8f}')}` ~ `{c('/per_item/13/z_rel_l2', '{:.8f}')}` 범위(중앙값 `{c('/summary/z_rel_l2_median', '{:.8f}')}`, 평균 `{c('/summary/z_rel_l2_mean', '{:.8f}')}`)이나, "
                f"`{c('/per_item/7/key')}` (`id = {c('/per_item/7/id')}`, `z_rel_l2 = {c('/per_item/7/z_rel_l2', '{:.8f}')}`, `z_cosine = {c('/per_item/7/z_cosine', '{:.8f}')}`, `r_1000_new = {c('/per_item/7/r_1000_new', '{:.8f}')}`)와 "
                f"`{c('/per_item/20/key')}` (`id = {c('/per_item/20/id')}`, `z_rel_l2 = {c('/per_item/20/z_rel_l2', '{:.8f}')}`, `z_cosine = {c('/per_item/20/z_cosine', '{:.8f}')}`, `r_1000_new = {c('/per_item/20/r_1000_new', '{:.8f}')}`) 2개 문항에서 `z_rel_l2 > 0.1`이 발생하여 "
                f"`z_rel_l2_max = {c('/summary/z_rel_l2_max', '{:.8f}')}`로 기록되었다. 비유한값(`stop_non_finite = {c('/summary/stop_non_finite')}`) 및 수렴 미달(`stop_conv_fail_gt_5 = {c('/summary/stop_conv_fail_gt_5')}`, 수렴 `{c('/summary/conv_new_lt_1e2_count')}/{c('/summary/n_items')}`)은 `0`건이다."
            ),
            "",
            "## 4. 하지 못한 것과 이유",
            (
                f"- **`F` 1,200문항 `encF.pt`·`zstarF.pt` 생성(2.4절) 및 후속 H1 6행(2.5절)·`row1_pure`(2.6절) 대기**: "
                f"`DECISION-CC-EXE54R-STAGE-B-ON-4090-20261107.md` 2.3절('단, 비유한값 발생, 수렴 실패 > 5/25, 또는 Z 상대 L2 > 0.1이면 멈추고 보고합니다')에 따라 `any_stop_triggered = {c('/summary/any_stop_triggered')}` 발동 즉시 정지하고 CC 지시를 대기한다."
            ),
            "",
            "## 5. 재현 명령",
            "```powershell",
            "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-11-STAGE-B-4090-DEV25\\run_dev25_and_compare_4090_bf16.py",
            "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-11-STAGE-B-4090-DEV25\\cite_exe54r_status11_dev25.py",
            "```",
            "",
            "## 6. 산출물 SHA256",
            "- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.",
            "",
            "## 7. 의견 (판정 아님)",
            (
                f"- `dev25` 25문항 전수에서 유한값 유지(`{c('/summary/n_items')}/{c('/summary/n_items')}`) 및 DEQ 수렴(`r_1000 < 0.01`, `{c('/summary/conv_new_lt_1e2_count')}/{c('/summary/n_items')}`, 기준 `zstar31.pt`와 수렴 일치 `{c('/summary/conv_agreement_count')}/{c('/summary/n_items')}`)이 확인되었고, Z 상대 L2 중앙값은 `{c('/summary/z_rel_l2_median', '{:.8f}')}`, 평균은 `{c('/summary/z_rel_l2_mean', '{:.8f}')}`이나 2개 문항(`{c('/per_item/7/key')}`, `{c('/per_item/20/key')}`)에서 최댓값 `{c('/summary/z_rel_l2_max', '{:.8f}')}` (`> 0.1`)이 관측되었다. "
                f"참고로 `harness_A_v1.py`는 실제로는 31층(`layers[31]`)과 `rotary_emb`만 사용하므로, 필요한 경우 31층만 `float32`로 유지하거나 현재 `bfloat16` 하네스(`z_rel_l2_median = {c('/summary/z_rel_l2_median', '{:.8f}')}`, `conv = {c('/summary/conv_new_lt_1e2_count')}/{c('/summary/n_items')}`)로 2.4절(`encF.pt`·`zstarF.pt` 1,200문항, 문항당 평균 `{c('/z_run/item_seconds_mean', '{:.2f}')}`초)을 계속 진행할지 CC의 지시를 대기한다."
            ),
            "",
        ]
    )

    md_text = "\n".join(lines)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in md_text:
            raise ValueError(f"Forbidden substring {bad!r} found in generated markdown")

    md_path = here / "STATUS-EXE54R-11-STAGE-B-4090-DEV25.md"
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
