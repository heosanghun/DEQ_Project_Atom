#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-11C-STAGE-B-4090-DEV25-E-FP32-V3R3.md, CITATION-LEDGER.json, and SHA256SUMS.txt
from dev25_v3r3_e_v2_z_comparison_summary.json, dev25_v2_fp32_comparison_summary.json, and status11_dev25_4090_bf16_manifest.json
per CC 357810d (DECISION-CC-EXE54R-E-FP32-AFTER-DIAG-20261107)."""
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


class MultiCitationBuilder:
    def __init__(self, sources: dict[str, tuple[Path, dict]]) -> None:
        self.sources = {
            alias: (path, sha256_file(path), data)
            for alias, (path, data) in sources.items()
        }
        self.entries: list[dict] = []

    def cite(self, alias: str, json_pointer: str, fmt: str | None = None) -> str:
        path, sha, data = self.sources[alias]
        parts = [p.replace("~1", "/").replace("~0", "~") for p in json_pointer.strip("/").split("/") if p]
        cur = data
        for p in parts:
            if isinstance(cur, list):
                cur = cur[int(p)]
            else:
                cur = cur[p]
        rendered = fmt.format(cur) if fmt else str(cur)
        self.entries.append(
            {
                "index": len(self.entries) + 1,
                "source_alias": alias,
                "source_file": path.name,
                "source_sha256": sha,
                "json_pointer": json_pointer,
                "raw_value": cur,
                "rendered": rendered,
            }
        )
        return rendered


def main() -> None:
    here = Path(__file__).resolve().parent
    man_11c_path = here / "dev25_v3r3_e_v2_z_comparison_summary.json"
    man_11c = json.loads(man_11c_path.read_text(encoding="utf-8"))

    man_11b_path = (
        here.parent
        / "20261107-AG-exe54r-STATUS-11B-STAGE-B-4090-DEV25-FP32-V2"
        / "dev25_v2_fp32_comparison_summary.json"
    )
    man_11b = json.loads(man_11b_path.read_text(encoding="utf-8"))

    man_s11_path = (
        here.parent
        / "20261107-AG-exe54r-STATUS-11-STAGE-B-4090-DEV25"
        / "status11_dev25_4090_bf16_manifest.json"
    )
    man_s11 = json.loads(man_s11_path.read_text(encoding="utf-8"))

    mcb = MultiCitationBuilder(
        {
            "c11c": (man_11c_path, man_11c),
            "c11b": (man_11b_path, man_11b),
            "s11": (man_s11_path, man_s11),
        }
    )
    c = lambda ptr, fmt=None: mcb.cite("c11c", ptr, fmt)
    c11b = lambda ptr, fmt=None: mcb.cite("c11b", ptr, fmt)
    cs11 = lambda ptr, fmt=None: mcb.cite("s11", ptr, fmt)

    lines = [
        "# [STATUS-EXE54R-11C] CC 결정 `357810d` 후속 — `bf16` Stage F 중단·보존 기록, `enc31_latents_exe54r_v3_r3.py` (`float32` E) 사본·diff 및 `dev25` 전체 경로(`v3_r3` E + `v2` Z) 대조 보고",
        "",
        "## 0. 한 줄 요약",
        (
            f"- CC 결정 `{c('/directive_commit')}` (Codex 감사 `{c('/codex_audit_commit')}`)에 따라, "
            f"(1) 로컬 PC에서 실행 중이던 `bf16` Stage F 프로세스(부모 PID `{c('/bf16_f_stop_record_s2_1/stopped_parent_pid')}`, 자식 PID `{c('/bf16_f_stop_record_s2_1/stopped_child_pid')}`)를 `{c('/bf16_f_stop_record_s2_1/stopped_at_kst')}`에 종료(종료 확인 `{c('/bf16_f_stop_record_s2_1/verified_gone_at_kst')}`)하고 부분 출력 `{c('/bf16_f_stop_record_s2_1/preserved_part_count')}`개(`{c('/bf16_f_stop_record_s2_1/preserved_first_part')}`~`{c('/bf16_f_stop_record_s2_1/preserved_last_part')}`) 및 로그 `{c('/bf16_f_stop_record_s2_1/preserved_log_file')}` (SHA256 `{c('/bf16_f_stop_record_s2_1/preserved_log_sha256')}`)를 삭제 없이 보존·미사용 처리하였으며(2.1절), "
            f"(2) 기존 `enc31_latents_exe54r_v3_r2.py` (SHA256 `{c('/files_and_diffs_s2_2/v3r2_e_script_sha256')}`)를 수정 없이 보존한 채 언어 모델 전 층(`layers[0..41]`, `layers[31]` 및 내부 norm 포함), `rotary_emb`, `norm`, `per_layer_model_projection`, `per_layer_projection_norm`을 `torch.float32`로 변환하고 실행 시점에 검증하는 `enc31_latents_exe54r_v3_r3.py` (SHA256 `{c('/files_and_diffs_s2_2/v3r3_e_script_sha256')}`, 원본 대비 diff `{c('/files_and_diffs_s2_2/diff_orig_vs_v3r3_e_sha256')}`, `v3_r2` 대비 diff `{c('/files_and_diffs_s2_2/diff_v3r2_vs_v3r3_e_sha256')}`)를 작성하였고(2.2절), "
            f"(3) `dev25` 전체 경로 확인(`v3_r3` E + `v2` Z, 2.3절) 결과 E 상대 L2 `min = {c('/full_path_dev25_s2_3/e_rel_l2_min', '{:.8f}')}`, `median = {c('/full_path_dev25_s2_3/e_rel_l2_median', '{:.8f}')}`, `max = {c('/full_path_dev25_s2_3/e_rel_l2_max', '{:.8f}')}`, "
            f"Z 상대 L2 `min = {c('/full_path_dev25_s2_3/z_rel_l2_min', '{:.8f}')}`, `median = {c('/full_path_dev25_s2_3/z_rel_l2_median', '{:.8f}')}`, `mean = {c('/full_path_dev25_s2_3/z_rel_l2_mean', '{:.8f}')}`, `max = {c('/full_path_dev25_s2_3/z_rel_l2_max', '{:.8f}')}` (`> 0.1` 문항 수 `{c('/full_path_dev25_s2_3/z_rel_l2_gt_0p1_count')}`, 비유한값 `{c('/full_path_dev25_s2_3/non_finite_z_count')}`, 수렴 `{c('/full_path_dev25_s2_3/conv_count_4090_lt_1e2')}/{c('/full_path_dev25_s2_3/n_items')}`, `any_stop_triggered = {c('/full_path_dev25_s2_3/stop_conditions/any_stop_triggered')}`)을 확인하고, "
            f"`357810d` 2.4절 분기 규칙에 따라 `{c('/branch_selection_357810d_s2_4/selected_branch')}` (`e_copy = {c('/branch_selection_357810d_s2_4/selected_e_copy_for_stage_f')}`, `z_copy = {c('/branch_selection_357810d_s2_4/selected_z_copy_for_stage_f')}`)로 `F` 1,200문항 생성을 즉시 시작한다."
        ),
        "",
        "## 1. 수행한 것",
        (
            f"1. **`bf16` Stage F 실행 중단 및 부분 산출물 보존 (`357810d` 2.1절)**: "
            f"부모 PID `{c('/bf16_f_stop_record_s2_1/stopped_parent_pid')}` 및 자식 PID `{c('/bf16_f_stop_record_s2_1/stopped_child_pid')}`만 `{c('/bf16_f_stop_record_s2_1/stopped_at_kst')}`에 종료하고(`{c('/bf16_f_stop_record_s2_1/verified_gone_at_kst')}` 프로세스 소멸 확인), `{c('/bf16_f_stop_record_s2_1/preserved_dir')}` 내 부분 출력 `{c('/bf16_f_stop_record_s2_1/preserved_part_count')}`개와 로그 `{c('/bf16_f_stop_record_s2_1/preserved_log_file')}` (SHA256 `{c('/bf16_f_stop_record_s2_1/preserved_log_sha256')}`)를 삭제 없이 보존하되 Stage F 본 실행에는 사용하지 않는다."
        ),
        (
            f"2. **`float32` E 사본 `enc31_latents_exe54r_v3_r3.py` 작성 및 실행 시점 검증 (`357810d` 2.2절)**: "
            f"`enc31_latents_exe54r_v3_r3.py` (SHA256 `{c('/files_and_diffs_s2_2/v3r3_e_script_sha256')}`)는 `load_gemma4_e4b(..., torch_dtype=torch.bfloat16, offload_vision_audio=True)` 적재 직후 `embed_tokens_per_layer`를 CPU로 이동하고 `embed_tokens`와 `embed_tokens_per_layer`의 lookup 출력을 `torch.float32`로 반환하며, `lm.layers[0..41]` (`layers[31]` 및 내부 norm 전원 포함), `lm.rotary_emb`, `lm.norm`, `lm.per_layer_model_projection`, `lm.per_layer_projection_norm`을 `torch.float32`로 변환하고 실행 시점에 12개 대상 모듈 전원의 dtype이 `torch.float32`임을 검증·기록한다."
        ),
        (
            f"3. **`dev25` 전체 경로 확인 1회 (`v3_r3` E + `v2` Z, `357810d` 2.3절)**: "
            f"`enc_dev25_4090_v3r3_fp32.pt` (SHA256 `{c('/full_path_dev25_s2_3/e_out_sha256')}`, 소요 `{c('/full_path_dev25_s2_3/e_elapsed_sec', '{:.2f}')}`초, 문항당 `{c('/full_path_dev25_s2_3/e_sec_per_item', '{:.2f}')}`초)를 생성한 뒤 이를 `v2` Z 스크립트(`g2v13_enc_zstar_run_r3_exe54r_v3_v2_fp32_layer31.py`, SHA256 `{c('/files_and_diffs_s2_2/v2_z_script_sha256')}`)에 넣어 `zstar_dev25_4090_v3r3_e_v2_z_fp32.pt` (SHA256 `{c('/full_path_dev25_s2_3/z_out_sha256')}`, 소요 `{c('/full_path_dev25_s2_3/z_elapsed_sec', '{:.2f}')}`초, 문항당 `{c('/full_path_dev25_s2_3/z_sec_per_item', '{:.2f}')}`초)를 생성하고 기준 `enc31.pt` (SHA256 `{c('/files_and_diffs_s2_2/ref_enc31_sha256')}`) 및 `zstar31.pt` (SHA256 `{c('/files_and_diffs_s2_2/ref_zstar31_sha256')}`)와 문항별로 대조하였다."
        ),
        "",
        "## 2. 결과 표 (숫자만)",
        "",
        "### 표 1: 중단 기록(2.1절) 및 원본·사본·diff SHA256(2.2절)",
        "| 구분 | 항목 / 파일명 | 값 / SHA256 |",
        "| --- | --- | --- |",
        f"| 종료 부모 PID / 자식 PID | `run_f1200_encf_zstarf_4090_bf16.py` / `enc31_latents_exe54r_v3_r2.py` | `{c('/bf16_f_stop_record_s2_1/stopped_parent_pid')}` / `{c('/bf16_f_stop_record_s2_1/stopped_child_pid')}` |",
        f"| 종료 시각 / 소멸 확인 시각 (KST) | `stopped_at_kst` / `verified_gone_at_kst` | `{c('/bf16_f_stop_record_s2_1/stopped_at_kst')}` / `{c('/bf16_f_stop_record_s2_1/verified_gone_at_kst')}` |",
        f"| 보존 부분 출력 수 / 범위 | `{c('/bf16_f_stop_record_s2_1/preserved_dir')}` | `{c('/bf16_f_stop_record_s2_1/preserved_part_count')}`개 (`{c('/bf16_f_stop_record_s2_1/preserved_first_part')}`~`{c('/bf16_f_stop_record_s2_1/preserved_last_part')}`) |",
        f"| 보존 로그 파일 | `{c('/bf16_f_stop_record_s2_1/preserved_log_file')}` | `{c('/bf16_f_stop_record_s2_1/preserved_log_sha256')}` |",
        f"| 원본 E 스크립트 | `enc31_latents.py` | `{c('/files_and_diffs_s2_2/orig_e_script_sha256')}` |",
        f"| 기존 `v3_r2` E 스크립트 (보존) | `enc31_latents_exe54r_v3_r2.py` | `{c('/files_and_diffs_s2_2/v3r2_e_script_sha256')}` |",
        f"| 신규 `v3_r3` E 스크립트 (`fp32`) | `enc31_latents_exe54r_v3_r3.py` | `{c('/files_and_diffs_s2_2/v3r3_e_script_sha256')}` |",
        f"| diff (원본 대비 `v3_r3`) | `enc31_latents_vs_v3_r3_fp32.diff` | `{c('/files_and_diffs_s2_2/diff_orig_vs_v3r3_e_sha256')}` |",
        f"| diff (`v3_r2` 대비 `v3_r3`) | `enc31_v3_r2_vs_v3_r3_fp32.diff` | `{c('/files_and_diffs_s2_2/diff_v3r2_vs_v3r3_e_sha256')}` |",
        "",
        "### 표 2: `v3_r3` E 실행 시점 모듈 `torch.float32` 검증 결과 (`e_fp32_module_audit`)",
        "| 순번 | 모듈 이름 (`module_name`) | `dtype` | 파라미터 수 (`param_count`) | 버퍼 수 (`buffer_count`) |",
        "| --- | --- | --- | --- | --- |",
    ]

    e_audit = man_11c["full_path_dev25_s2_3"]["e_fp32_module_audit"]
    for idx in range(len(e_audit)):
        lines.append(
            f"| `{idx + 1}` | `{c(f'/full_path_dev25_s2_3/e_fp32_module_audit/{idx}/module_name')}` | "
            f"`{c(f'/full_path_dev25_s2_3/e_fp32_module_audit/{idx}/dtype')}` | "
            f"`{c(f'/full_path_dev25_s2_3/e_fp32_module_audit/{idx}/param_count')}` | "
            f"`{c(f'/full_path_dev25_s2_3/e_fp32_module_audit/{idx}/buffer_count')}` |"
        )

    lines.extend(
        [
            "",
            "### 표 3: `dev25` 4개 행 (`STATUS-11` `bf16` vs `STATUS-11B` 결정·진단 vs `STATUS-11C` `v3_r3` E + `v2` Z) 요약 대조",
            "| 지표 | `STATUS-11` (`v3_r2` `bf16` E + `bf16` Z) | `STATUS-11B` 결정 (`v3_r2` `bf16` E + `v2` Z) | `STATUS-11B` 진단 (기준 `enc31.pt` + `v2` Z) | `STATUS-11C` 전체 경로 (`v3_r3` `fp32` E + `v2` Z) |",
            "| --- | --- | --- | --- | --- |",
            f"| E 산출 `.pt` SHA256 | `{cs11('/e_run/out_pt_sha256')}` | `{c11b('/files_and_diffs/enc_status11_sha256')}` | `{c11b('/files_and_diffs/ref_enc31_sha256')}` | `{c('/full_path_dev25_s2_3/e_out_sha256')}` |",
            f"| Z 산출 `.pt` SHA256 | `{cs11('/z_run/out_pt_sha256')}` | `{c11b('/decision_row_s2_2/out_sha256')}` | `{c11b('/diagnostic_row_s2_3/out_sha256')}` | `{c('/full_path_dev25_s2_3/z_out_sha256')}` |",
            f"| E 소요 / 문항당 (초) | `{cs11('/e_run/elapsed_seconds', '{:.2f}')}` / `{cs11('/e_run/mean_seconds_per_item', '{:.2f}')}` | 기존 사용 | 기준 사용 | `{c('/full_path_dev25_s2_3/e_elapsed_sec', '{:.2f}')}` / `{c('/full_path_dev25_s2_3/e_sec_per_item', '{:.2f}')}` |",
            f"| Z 소요 / 문항당 (초) | `{cs11('/z_run/elapsed_seconds', '{:.2f}')}` / `{cs11('/z_run/mean_seconds_per_item_wall', '{:.2f}')}` | `{c11b('/decision_row_s2_2/elapsed_sec', '{:.2f}')}` / `{c11b('/decision_row_s2_2/sec_per_item', '{:.2f}')}` | `{c11b('/diagnostic_row_s2_3/elapsed_sec', '{:.2f}')}` / `{c11b('/diagnostic_row_s2_3/sec_per_item', '{:.2f}')}` | `{c('/full_path_dev25_s2_3/z_elapsed_sec', '{:.2f}')}` / `{c('/full_path_dev25_s2_3/z_sec_per_item', '{:.2f}')}` |",
            f"| 비유한값 (`E` / `Z`) | `{cs11('/summary/e_non_finite_count')}` / `{cs11('/summary/z_non_finite_count')}` | `{c11b('/decision_row_s2_2/non_finite_e_count')}` / `{c11b('/decision_row_s2_2/non_finite_z_count')}` | `{c11b('/diagnostic_row_s2_3/non_finite_e_count')}` / `{c11b('/diagnostic_row_s2_3/non_finite_z_count')}` | `{c('/full_path_dev25_s2_3/non_finite_e_count')}` / `{c('/full_path_dev25_s2_3/non_finite_z_count')}` |",
            f"| 수렴(`r_1000 < 0.01`) (`4090` / `ref`) | `{cs11('/summary/conv_new_lt_1e2_count')}` / `{cs11('/summary/conv_ref_lt_1e2_count')}` | `{c11b('/decision_row_s2_2/conv_count_4090_lt_1e2')}` / `{c11b('/decision_row_s2_2/conv_count_ref_lt_1e2')}` | `{c11b('/diagnostic_row_s2_3/conv_count_4090_lt_1e2')}` / `{c11b('/diagnostic_row_s2_3/conv_count_ref_lt_1e2')}` | `{c('/full_path_dev25_s2_3/conv_count_4090_lt_1e2')}` / `{c('/full_path_dev25_s2_3/conv_count_ref_lt_1e2')}` |",
            f"| E 상대 L2 (`min` / `median` / `mean` / `max`) | `{cs11('/summary/e_rel_l2_min', '{:.8f}')}` / `{cs11('/summary/e_rel_l2_median', '{:.8f}')}` / `{cs11('/summary/e_rel_l2_mean', '{:.8f}')}` / `{cs11('/summary/e_rel_l2_max', '{:.8f}')}` | `{c11b('/decision_row_s2_2/e_rel_l2_min', '{:.8f}')}` / `{c11b('/decision_row_s2_2/e_rel_l2_median', '{:.8f}')}` / `{c11b('/decision_row_s2_2/e_rel_l2_mean', '{:.8f}')}` / `{c11b('/decision_row_s2_2/e_rel_l2_max', '{:.8f}')}` | `0.00000000` / `0.00000000` / `0.00000000` / `0.00000000` | `{c('/full_path_dev25_s2_3/e_rel_l2_min', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/e_rel_l2_median', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/e_rel_l2_mean', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/e_rel_l2_max', '{:.8f}')}` |",
            f"| E 코사인 유사도 (`min` / `median` / `max`) | `{cs11('/summary/e_cosine_min', '{:.8f}')}` / `{cs11('/summary/e_cosine_median', '{:.8f}')}` / `{cs11('/summary/e_cosine_max', '{:.8f}')}` | 동일 | `1.00000000` | `{c('/full_path_dev25_s2_3/e_cos_min', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/e_cos_median', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/e_cos_max', '{:.8f}')}` |",
            f"| Z 상대 L2 (`min` / `median` / `mean` / `max`) | `{cs11('/summary/z_rel_l2_min', '{:.8f}')}` / `{cs11('/summary/z_rel_l2_median', '{:.8f}')}` / `{cs11('/summary/z_rel_l2_mean', '{:.8f}')}` / `{cs11('/summary/z_rel_l2_max', '{:.8f}')}` | `{c11b('/decision_row_s2_2/z_rel_l2_min', '{:.8f}')}` / `{c11b('/decision_row_s2_2/z_rel_l2_median', '{:.8f}')}` / `{c11b('/decision_row_s2_2/z_rel_l2_mean', '{:.8f}')}` / `{c11b('/decision_row_s2_2/z_rel_l2_max', '{:.8f}')}` | `{c11b('/diagnostic_row_s2_3/z_rel_l2_min', '{:.8f}')}` / `{c11b('/diagnostic_row_s2_3/z_rel_l2_median', '{:.8f}')}` / `{c11b('/diagnostic_row_s2_3/z_rel_l2_mean', '{:.8f}')}` / `{c11b('/diagnostic_row_s2_3/z_rel_l2_max', '{:.8f}')}` | `{c('/full_path_dev25_s2_3/z_rel_l2_min', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/z_rel_l2_median', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/z_rel_l2_mean', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/z_rel_l2_max', '{:.8f}')}` |",
            f"| Z 코사인 유사도 (`min` / `median` / `max`) | `{cs11('/summary/z_cosine_min', '{:.8f}')}` / `{cs11('/summary/z_cosine_median', '{:.8f}')}` / `{cs11('/summary/z_cosine_max', '{:.8f}')}` | `{c11b('/decision_row_s2_2/z_cos_min', '{:.8f}')}` / `{c11b('/decision_row_s2_2/z_cos_median', '{:.8f}')}` / `{c11b('/decision_row_s2_2/z_cos_max', '{:.8f}')}` | `{c11b('/diagnostic_row_s2_3/z_cos_min', '{:.8f}')}` / `{c11b('/diagnostic_row_s2_3/z_cos_median', '{:.8f}')}` / `{c11b('/diagnostic_row_s2_3/z_cos_max', '{:.8f}')}` | `{c('/full_path_dev25_s2_3/z_cos_min', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/z_cos_median', '{:.8f}')}` / `{c('/full_path_dev25_s2_3/z_cos_max', '{:.8f}')}` |",
            f"| Z 상대 L2 `> 0.1` 문항 수 | `2` (`q0088`, `q0185`) | `{c11b('/decision_row_s2_2/z_rel_l2_gt_0p1_count')}` (`q0088`, `q0185`, `q0187`) | `{c11b('/diagnostic_row_s2_3/z_rel_l2_gt_0p1_count')}` | `{c('/full_path_dev25_s2_3/z_rel_l2_gt_0p1_count')}` |",
            f"| 중단 조건 1 / 2 / 3 / 종합 (`any_stop_triggered`) | `{cs11('/summary/stop_non_finite')}` / `{cs11('/summary/stop_conv_fail_gt_5')}` / `{cs11('/summary/stop_z_rel_l2_gt_0p1')}` / `{cs11('/summary/any_stop_triggered')}` | `{c11b('/decision_row_s2_2/stop_conditions/stop_1_non_finite')}` / `{c11b('/decision_row_s2_2/stop_conditions/stop_2_conv_fail_gt_5')}` / `{c11b('/decision_row_s2_2/stop_conditions/stop_3_z_rel_l2_gt_0p1')}` / `{c11b('/decision_row_s2_2/stop_conditions/any_stop_triggered')}` | `{c11b('/diagnostic_row_s2_3/stop_conditions/stop_1_non_finite')}` / `{c11b('/diagnostic_row_s2_3/stop_conditions/stop_2_conv_fail_gt_5')}` / `{c11b('/diagnostic_row_s2_3/stop_conditions/stop_3_z_rel_l2_gt_0p1')}` / `{c11b('/diagnostic_row_s2_3/stop_conditions/any_stop_triggered')}` | `{c('/full_path_dev25_s2_3/stop_conditions/stop_1_non_finite')}` / `{c('/full_path_dev25_s2_3/stop_conditions/stop_2_conv_fail_gt_5')}` / `{c('/full_path_dev25_s2_3/stop_conditions/stop_3_z_rel_l2_gt_0p1')}` / `{c('/full_path_dev25_s2_3/stop_conditions/any_stop_triggered')}` |",
            "",
            "### 표 4: `dev25` 25문항 문항별 전체 경로(`v3_r3` `fp32` E + `v2` `fp32` Z) 대조 (`357810d` 2.3절)",
            "| 순번 | 문항 (`item`) | `v3_r3` `e_rel_l2` | `v3_r3` `e_cos` | `v3_r3+v2` `z_rel_l2` | `v3_r3+v2` `z_cos` | `v3_r3+v2` `r_1000` | `v3_r3+v2` `k*` | 기준 `r_1000` | 기준 `k*` |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )

    for i in range(25):
        lines.append(
            f"| `{i + 1}` | `{c(f'/full_path_dev25_s2_3/per_item/{i}/item')}` | "
            f"`{c(f'/full_path_dev25_s2_3/per_item/{i}/e_rel_l2', '{:.8f}')}` | "
            f"`{c(f'/full_path_dev25_s2_3/per_item/{i}/e_cos', '{:.8f}')}` | "
            f"`{c(f'/full_path_dev25_s2_3/per_item/{i}/z_rel_l2', '{:.8f}')}` | "
            f"`{c(f'/full_path_dev25_s2_3/per_item/{i}/z_cos', '{:.8f}')}` | "
            f"`{c(f'/full_path_dev25_s2_3/per_item/{i}/r_1000_4090', '{:.8f}')}` | "
            f"`{c(f'/full_path_dev25_s2_3/per_item/{i}/k_star_4090')}` | "
            f"`{c(f'/full_path_dev25_s2_3/per_item/{i}/r_1000_ref', '{:.8f}')}` | "
            f"`{c(f'/full_path_dev25_s2_3/per_item/{i}/k_star_ref')}` |"
        )

    lines.extend(
        [
            "",
            "## 3. 불일치·결함 목록 (파일, 줄, 재현 조건) 및 세 번의 `dev25` 수치·한계 기록 (`357810d` 2.4절)",
            (
                f"- `STATUS-11C` 전체 경로(`v3_r3` `fp32` E + `v2` `fp32` Z)에서 `any_stop_triggered = {c('/full_path_dev25_s2_3/stop_conditions/any_stop_triggered')}` "
                f"(`e_rel_l2_max = {c('/full_path_dev25_s2_3/e_rel_l2_max', '{:.8f}')}`, `z_rel_l2_max = {c('/full_path_dev25_s2_3/z_rel_l2_max', '{:.8f}')}`, `z_rel_l2_gt_0p1_count = {c('/full_path_dev25_s2_3/z_rel_l2_gt_0p1_count')}`)."
            ),
            (
                f"- 세 번의 `dev25` 판정 수치 요약(표 3 상세): "
                f"(1) `STATUS-11` (`v3_r2` `bf16` E + `bf16` Z): `z_rel_l2` `median = {cs11('/summary/z_rel_l2_median', '{:.8f}')}`, `max = {cs11('/summary/z_rel_l2_max', '{:.8f}')}`, `> 0.1` 문항 `2`개 (`q0088`, `q0185`); "
                f"(2) `STATUS-11B` 결정 행 (`v3_r2` `bf16` E + `v2` `fp32` Z): `z_rel_l2` `median = {c11b('/decision_row_s2_2/z_rel_l2_median', '{:.8f}')}`, `max = {c11b('/decision_row_s2_2/z_rel_l2_max', '{:.8f}')}`, `> 0.1` 문항 `{c11b('/decision_row_s2_2/z_rel_l2_gt_0p1_count')}`개 (`q0088`, `q0185`, `q0187`); "
                f"(3) `STATUS-11C` 전체 경로 (`v3_r3` `fp32` E + `v2` `fp32` Z): `z_rel_l2` `median = {c('/full_path_dev25_s2_3/z_rel_l2_median', '{:.8f}')}`, `max = {c('/full_path_dev25_s2_3/z_rel_l2_max', '{:.8f}')}`, `> 0.1` 문항 `{c('/full_path_dev25_s2_3/z_rel_l2_gt_0p1_count')}`개."
            ),
            (
                "- **등록 한계 명시 (`fd6d441` 2.2절, `49b7e40` 2.2절, `357810d` 2.4절)**: "
                "4090 Z 는 서버 Z 와 문항에 따라 최대 약 20% 다르다(dev25). H1 의 matched 와 shuffled 는 같은 4090 Z 를 쓴다. 이 차이 때문에 H1 이 미충족이 되더라도 사후 재시험을 하지 않는다."
            ),
            "",
            "## 4. 하지 못한 것과 이유",
            (
                f"- `357810d` 2.4절에 따라 `dev25` 전체 경로 확인 직후 `{c('/branch_selection_357810d_s2_4/selected_branch')}` (`e_copy = {c('/branch_selection_357810d_s2_4/selected_e_copy_for_stage_f')}`, `z_copy = {c('/branch_selection_357810d_s2_4/selected_z_copy_for_stage_f')}`)로 `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성을 이어서 실행하며, `F` 생성 및 H1 6행·`row1_pure`는 순차 실행 후 별도 STATUS로 보고한다."
            ),
            "",
            "## 5. 재현 명령",
            "```powershell",
            "python -B -u D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-11C-STAGE-B-4090-DEV25-E-FP32-V3R3\\run_dev25_v3r3_e_v2_z_full_path.py",
            "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-11C-STAGE-B-4090-DEV25-E-FP32-V3R3\\cite_exe54r_status11c.py",
            "```",
            "",
            "## 6. 산출물 SHA256",
            "- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.",
            "",
            "## 7. 의견 (판정 아님)",
            (
                f"- `357810d` 2.4절 분기 결과(`selected_branch = {c('/branch_selection_357810d_s2_4/selected_branch')}`, `e_copy = {c('/branch_selection_357810d_s2_4/selected_e_copy_for_stage_f')}`, `z_copy = {c('/branch_selection_357810d_s2_4/selected_z_copy_for_stage_f')}`)에 따라 사본을 더 만들거나 확인을 반복하지 않고, Codex 감사 대기 없이 즉시 Stage F (`encF.pt`·`zstarF.pt`) -> H1 6행 -> `row1_pure`를 연속 진행한다."
            ),
            "",
        ]
    )

    md_text = "\n".join(lines)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in md_text:
            raise ValueError(f"Forbidden substring {bad!r} found in generated markdown")

    md_path = here / "STATUS-EXE54R-11C-STAGE-B-4090-DEV25-E-FP32-V3R3.md"
    md_path.write_text(md_text, encoding="utf-8", newline="\n")

    ledger = {
        "report_file": md_path.name,
        "report_sha256": sha256_file(md_path),
        "generated_at_kst": datetime.now(KST).isoformat(),
        "total_citations": len(mcb.entries),
        "forbidden_substrings_checked": list(FORBIDDEN_SUBSTRINGS),
        "forbidden_substrings_found": 0,
        "citations": mcb.entries,
    }
    ledger_path = here / "CITATION-LEDGER.json"
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    sums_lines = []
    for f in sorted(here.iterdir(), key=lambda x: x.name):
        if f.is_file() and f.name != "SHA256SUMS.txt":
            sums_lines.append(f"{sha256_file(f)}  {f.name}")
    sums_path = here / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-OK] {md_path.name} citations={len(mcb.entries)} files={len(sums_lines)}", flush=True)


if __name__ == "__main__":
    main()
