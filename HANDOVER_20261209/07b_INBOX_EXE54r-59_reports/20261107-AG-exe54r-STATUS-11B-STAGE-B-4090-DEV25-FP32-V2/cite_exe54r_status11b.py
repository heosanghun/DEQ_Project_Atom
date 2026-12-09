#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-11B-STAGE-B-4090-DEV25-FP32-V2.md, CITATION-LEDGER.json, and SHA256SUMS.txt
from dev25_v2_fp32_comparison_summary.json and status11_dev25_4090_bf16_manifest.json
per CC 882061b, fd6d441, 49b7e40, and 5add55b."""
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
    man_v2_path = here / "dev25_v2_fp32_comparison_summary.json"
    man_v2 = json.loads(man_v2_path.read_text(encoding="utf-8"))

    man_s11_path = (
        here.parent
        / "20261107-AG-exe54r-STATUS-11-STAGE-B-4090-DEV25"
        / "status11_dev25_4090_bf16_manifest.json"
    )
    man_s11 = json.loads(man_s11_path.read_text(encoding="utf-8"))

    mcb = MultiCitationBuilder(
        {
            "v2": (man_v2_path, man_v2),
            "s11": (man_s11_path, man_s11),
        }
    )
    c = lambda ptr, fmt=None: mcb.cite("v2", ptr, fmt)
    cs11 = lambda ptr, fmt=None: mcb.cite("s11", ptr, fmt)

    lines = [
        "# [STATUS-EXE54R-11B] CC 결정 `882061b`·`fd6d441`·`49b7e40`·`5add55b` 후속 — 로컬 RTX 4090 `float32` DEQ 하네스 v2 사본·diff, 모듈/체크포인트 dtype 기록 및 `dev25` (`bf16` vs `v2` 결정 행·진단 행) 대조 보고",
        "",
        "## 0. 한 줄 요약",
        (
            f"- CC 결정 `{c('/directive_commits/0')}`, `{c('/directive_commits/1')}`, `{c('/directive_commits/2')}`에 따라, "
            f"(1) 기존 `harness_A_v1_exe54r_bf16.py` (SHA256 `{c('/files_and_diffs/bf16_harness_sha256')}`) 및 `zstar_dev25_4090_bf16.pt` (SHA256 `{c('/files_and_diffs/preserved_status11_bf16_zstar_sha256')}`)를 수정 없이 보존한 채 "
            f"`layers[31]`(내부 norm 포함), `layers[0..41]`, `rotary_emb`, `norm`, `per_layer_model_projection`, `per_layer_projection_norm`, `routing_proj`, `w_proj`, `_blend`, `gamma_param` 등 DEQ 반복·`root_fwdpass`·`routing_matrix` 호출 경로 전 모듈을 `torch.float32`로 변환하고 실행 시점에 검증하는 `harness_A_v1_exe54r_v2_fp32_layer31.py` (SHA256 `{c('/files_and_diffs/v2_harness_sha256')}`, 원본 대비 diff `{c('/files_and_diffs/diff_orig_vs_v2_harness_sha256')}`, `bf16` 대비 diff `{c('/files_and_diffs/diff_bf16_vs_v2_harness_sha256')}`) 및 `g2v13_enc_zstar_run_r3_exe54r_v3_v2_fp32_layer31.py` (SHA256 `{c('/files_and_diffs/v2_z_script_sha256')}`)를 작성하였으며, "
            f"(2) `STATUS-11`의 `enc_dev25_4090_v3r2.pt` (SHA256 `{c('/files_and_diffs/enc_status11_sha256')}`)를 넣은 **`v2` 결정 행(2.2절)** 실행 결과(`{c('/decision_row_s2_2/elapsed_sec', '{:.2f}')}`초, 문항당 `{c('/decision_row_s2_2/sec_per_item', '{:.2f}')}`초)에서 "
            f"비유한값 `{c('/decision_row_s2_2/non_finite_z_count')}`건(`stop_1_non_finite = {c('/decision_row_s2_2/stop_conditions/stop_1_non_finite')}`), "
            f"수렴(`r_1000 < 0.01`) `{c('/decision_row_s2_2/conv_count_4090_lt_1e2')}/{c('/decision_row_s2_2/n_items')}` (`stop_2_conv_fail_gt_5 = {c('/decision_row_s2_2/stop_conditions/stop_2_conv_fail_gt_5')}`), "
            f"Z 상대 L2 `min = {c('/decision_row_s2_2/z_rel_l2_min', '{:.8f}')}`, `median = {c('/decision_row_s2_2/z_rel_l2_median', '{:.8f}')}`, `mean = {c('/decision_row_s2_2/z_rel_l2_mean', '{:.8f}')}`, `max = {c('/decision_row_s2_2/z_rel_l2_max', '{:.8f}')}` (`> 0.1` 문항 수 `{c('/decision_row_s2_2/z_rel_l2_gt_0p1_count')}`, `stop_3_z_rel_l2_gt_0p1 = {c('/decision_row_s2_2/stop_conditions/stop_3_z_rel_l2_gt_0p1')}`, `any_stop_triggered = {c('/decision_row_s2_2/stop_conditions/any_stop_triggered')}`), "
            f"(3) 기준 `enc31.pt` (SHA256 `{c('/files_and_diffs/ref_enc31_sha256')}`)를 넣은 **`v2` 진단 행(2.3절)** 실행 결과(`{c('/diagnostic_row_s2_3/elapsed_sec', '{:.2f}')}`초, 문항당 `{c('/diagnostic_row_s2_3/sec_per_item', '{:.2f}')}`초)에서 "
            f"Z 상대 L2 `min = {c('/diagnostic_row_s2_3/z_rel_l2_min', '{:.8f}')}`, `median = {c('/diagnostic_row_s2_3/z_rel_l2_median', '{:.8f}')}`, `mean = {c('/diagnostic_row_s2_3/z_rel_l2_mean', '{:.8f}')}`, `max = {c('/diagnostic_row_s2_3/z_rel_l2_max', '{:.8f}')}` (`> 0.1` 문항 수 `{c('/diagnostic_row_s2_3/z_rel_l2_gt_0p1_count')}`)을 확인하고, "
            f"`49b7e40` 2.2절 분기 규칙(`{c('/branch_selection_49b7e40/selected_branch')}`, `selected_copy_for_stage_f = {c('/branch_selection_49b7e40/selected_copy_for_stage_f')}`) 및 `fd6d441` 2.1~2.2절에 따라 `bf16`과 `v2` 두 `dev25` 수치와 등록 한계 명시를 본 보고서에 기록한 뒤 `bf16` 사본으로 `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성을 즉시 시작한다."
        ),
        "",
        "## 1. 수행한 것",
        (
            f"1. **체크포인트 저장 dtype 및 호출 경로 확인 (`882061b` 2.1절)**: "
            f"디스크의 Gemma 4 E4B `model.safetensors`는 전체 `2130`개 텐서(`layers[31]` 내부 `{c('/decision_row_s2_2/checkpoint_layer31_dtype_audit/layer31_tensor_count')}`개 텐서 전원 포함)가 `BF16` (`{c('/decision_row_s2_2/checkpoint_layer31_dtype_audit/all_tensor_dtype_counts/BF16')}`개)으로 저장되어 있으며, "
            f"`m1_final_frozen.pt`는 기본 가중치 `{c('/decision_row_s2_2/checkpoint_layer31_dtype_audit/m1_final_frozen_all_dtype_counts/torch.bfloat16')}`개가 `torch.bfloat16`, LoRA 및 라우팅 가중치 `{c('/decision_row_s2_2/checkpoint_layer31_dtype_audit/m1_final_frozen_all_dtype_counts/torch.float32')}`개(`layers[31]` 내 `{c('/decision_row_s2_2/checkpoint_layer31_dtype_audit/m1_final_frozen_layer31_dtype_counts/torch.float32')}`개)가 `torch.float32`로 저장되어 있음을 확인하였다."
        ),
        (
            f"2. **하네스 사본 v2 작성 및 실행 시점 `torch.float32` 강제 검증 (`882061b` 2.1절)**: "
            f"`harness_A_v1_exe54r_v2_fp32_layer31.py` (SHA256 `{c('/files_and_diffs/v2_harness_sha256')}`)는 `load_gemma4_e4b(..., torch_dtype=torch.bfloat16, offload_vision_audio=True)` 적재 직후 `apply_paper_lora` 및 `load_state_dict` 전에 `lm.layers[0..41]` (`layers[31]` 및 내부 norm 전원 포함), `lm.rotary_emb`, `lm.norm`, `lm.per_layer_model_projection`, `lm.per_layer_projection_norm`, `bb.routing_proj`, `bb.w_proj`, `bb._blend`, `bb.gamma_param`을 `torch.float32`로 변환하여 `m1_final_frozen.pt`의 `441`개 `torch.float32` 텐서가 `bfloat16` 반올림 없이 적재되게 하고, `embed_tokens`와 `embed_tokens_per_layer`의 lookup 출력을 `torch.float32`로 반환하며, 실행 시점에 16개 감사 대상 모듈/파라미터 전원의 dtype이 `torch.float32`임을 검증하고 로그와 `.meta.json`에 기록한다."
        ),
        (
            f"3. **`dev25` 결정 행(`STATUS-11` E 입력) 및 진단 행(기준 `enc31.pt` 입력) 1회씩 실행 및 `bf16` 결과 병기 (`882061b` 2.2~2.3절, `49b7e40` 2.1~2.2절)**: "
            f"`zstar_dev25_4090_v2_fp32_decision.pt` (SHA256 `{c('/decision_row_s2_2/out_sha256')}`)와 `zstar_dev25_4090_v2_fp32_diag_ref_enc31.pt` (SHA256 `{c('/diagnostic_row_s2_3/out_sha256')}`)를 생성하고 기준 `zstar31.pt` (SHA256 `{c('/files_and_diffs/ref_zstar31_sha256')}`) 및 보존된 `STATUS-11` `bf16` 산출물 `zstar_dev25_4090_bf16.pt` (SHA256 `{cs11('/z_run/out_pt_sha256')}`)와 문항별로 대조하였다."
        ),
        "",
        "## 2. 결과 표 (숫자만)",
        "",
        "### 표 1: 원본·사본·diff 및 보존 파일 SHA256",
        "| 구분 | 파일명 | SHA256 |",
        "| --- | --- | --- |",
        f"| 원본 하네스 (`fp32`) | `harness_A_v1.py` | `{c('/files_and_diffs/orig_harness_fp32_sha256')}` |",
        f"| 기존 `bf16` 하네스 (보존) | `harness_A_v1_exe54r_bf16.py` | `{c('/files_and_diffs/bf16_harness_sha256')}` |",
        f"| 신규 `v2` 하네스 (`fp32` DEQ) | `harness_A_v1_exe54r_v2_fp32_layer31.py` | `{c('/files_and_diffs/v2_harness_sha256')}` |",
        f"| diff (원본 대비 `v2`) | `harness_A_v1_vs_v2_fp32_layer31.diff` | `{c('/files_and_diffs/diff_orig_vs_v2_harness_sha256')}` |",
        f"| diff (`bf16` 대비 `v2`) | `harness_bf16_vs_v2_fp32_layer31.diff` | `{c('/files_and_diffs/diff_bf16_vs_v2_harness_sha256')}` |",
        f"| 원본 Z 스크립트 | `g2v13_enc_zstar_run_r3.py` | `{c('/files_and_diffs/orig_z_script_sha256')}` |",
        f"| 기존 `bf16` Z 스크립트 (보존) | `g2v13_enc_zstar_run_r3_exe54r_v3_bf16.py` | `{c('/files_and_diffs/bf16_z_script_sha256')}` |",
        f"| 신규 `v2` Z 스크립트 | `g2v13_enc_zstar_run_r3_exe54r_v3_v2_fp32_layer31.py` | `{c('/files_and_diffs/v2_z_script_sha256')}` |",
        f"| diff (원본 대비 `v2` Z 스크립트) | `g2v13_enc_zstar_run_r3_vs_v2_fp32_layer31.diff` | `{c('/files_and_diffs/diff_orig_vs_v2_z_script_sha256')}` |",
        f"| diff (`bf16` 대비 `v2` Z 스크립트) | `g2v13_bf16_vs_v2_fp32_layer31.diff` | `{c('/files_and_diffs/diff_bf16_vs_v2_z_script_sha256')}` |",
        f"| `STATUS-11` `bf16` Z 산출물 (보존, 2.5절) | `zstar_dev25_4090_bf16.pt` | `{c('/files_and_diffs/preserved_status11_bf16_zstar_sha256')}` |",
        "",
        "### 표 2: 실행 시점 DEQ 호출 경로 모듈 `torch.float32` 검증 결과 (`deq_fp32_module_audit`)",
        "| 순번 | 모듈 이름 (`module_name`) | `dtype` | 파라미터 수 (`param_count`) | 버퍼 수 (`buffer_count`) |",
        "| --- | --- | --- | --- | --- |",
    ]

    audit_list = man_v2["decision_row_s2_2"]["deq_fp32_module_audit"]
    for idx in range(len(audit_list)):
        lines.append(
            f"| `{idx + 1}` | `{c(f'/decision_row_s2_2/deq_fp32_module_audit/{idx}/module_name')}` | "
            f"`{c(f'/decision_row_s2_2/deq_fp32_module_audit/{idx}/dtype')}` | "
            f"`{c(f'/decision_row_s2_2/deq_fp32_module_audit/{idx}/param_count')}` | "
            f"`{c(f'/decision_row_s2_2/deq_fp32_module_audit/{idx}/buffer_count')}` |"
        )

    lines.extend(
        [
            "",
            "### 표 3: `dev25` `STATUS-11` (`bf16`) vs `v2` 결정 행(2.2절) vs `v2` 진단 행(2.3절) 요약 통계 비교 (`49b7e40` 2.2절)",
            "| 지표 | `STATUS-11` (`bf16` E + `bf16` Z) | `v2` 결정 행 (`STATUS-11` E + `v2` Z) | `v2` 진단 행 (기준 `enc31.pt` + `v2` Z) |",
            "| --- | --- | --- | --- |",
            f"| 산출 `.pt` SHA256 | `{cs11('/z_run/out_pt_sha256')}` | `{c('/decision_row_s2_2/out_sha256')}` | `{c('/diagnostic_row_s2_3/out_sha256')}` |",
            f"| 메타 `.meta.json` SHA256 | `{cs11('/z_run/out_meta_sha256')}` | `{c('/decision_row_s2_2/meta_sha256')}` | `{c('/diagnostic_row_s2_3/meta_sha256')}` |",
            f"| 소요 시간 (`elapsed_sec`) / 문항당 (`sec_per_item`) (초) | `{cs11('/z_run/elapsed_seconds', '{:.2f}')}` / `{cs11('/z_run/mean_seconds_per_item_wall', '{:.2f}')}` (순수 `{cs11('/z_run/item_seconds_mean', '{:.2f}')}`) | `{c('/decision_row_s2_2/elapsed_sec', '{:.2f}')}` / `{c('/decision_row_s2_2/sec_per_item', '{:.2f}')}` | `{c('/diagnostic_row_s2_3/elapsed_sec', '{:.2f}')}` / `{c('/diagnostic_row_s2_3/sec_per_item', '{:.2f}')}` |",
            f"| 비유한값 수 (`non_finite_e_count` / `non_finite_z_count`) | `{cs11('/summary/e_non_finite_count')}` / `{cs11('/summary/z_non_finite_count')}` | `{c('/decision_row_s2_2/non_finite_e_count')}` / `{c('/decision_row_s2_2/non_finite_z_count')}` | `{c('/diagnostic_row_s2_3/non_finite_e_count')}` / `{c('/diagnostic_row_s2_3/non_finite_z_count')}` |",
            f"| 수렴(`r_1000 < 0.01`) 수 (`4090` / `ref`) | `{cs11('/summary/conv_new_lt_1e2_count')}` / `{cs11('/summary/conv_ref_lt_1e2_count')}` | `{c('/decision_row_s2_2/conv_count_4090_lt_1e2')}` / `{c('/decision_row_s2_2/conv_count_ref_lt_1e2')}` | `{c('/diagnostic_row_s2_3/conv_count_4090_lt_1e2')}` / `{c('/diagnostic_row_s2_3/conv_count_ref_lt_1e2')}` |",
            f"| E 상대 L2 (`min` / `median` / `mean` / `max`) | `{cs11('/summary/e_rel_l2_min', '{:.8f}')}` / `{cs11('/summary/e_rel_l2_median', '{:.8f}')}` / `{cs11('/summary/e_rel_l2_mean', '{:.8f}')}` / `{cs11('/summary/e_rel_l2_max', '{:.8f}')}` | `{c('/decision_row_s2_2/e_rel_l2_min', '{:.8f}')}` / `{c('/decision_row_s2_2/e_rel_l2_median', '{:.8f}')}` / `{c('/decision_row_s2_2/e_rel_l2_mean', '{:.8f}')}` / `{c('/decision_row_s2_2/e_rel_l2_max', '{:.8f}')}` | `{c('/diagnostic_row_s2_3/e_rel_l2_min', '{:.8f}')}` / `{c('/diagnostic_row_s2_3/e_rel_l2_median', '{:.8f}')}` / `{c('/diagnostic_row_s2_3/e_rel_l2_mean', '{:.8f}')}` / `{c('/diagnostic_row_s2_3/e_rel_l2_max', '{:.8f}')}` |",
            f"| Z 상대 L2 (`min` / `median` / `mean` / `max`) | `{cs11('/summary/z_rel_l2_min', '{:.8f}')}` / `{cs11('/summary/z_rel_l2_median', '{:.8f}')}` / `{cs11('/summary/z_rel_l2_mean', '{:.8f}')}` / `{cs11('/summary/z_rel_l2_max', '{:.8f}')}` | `{c('/decision_row_s2_2/z_rel_l2_min', '{:.8f}')}` / `{c('/decision_row_s2_2/z_rel_l2_median', '{:.8f}')}` / `{c('/decision_row_s2_2/z_rel_l2_mean', '{:.8f}')}` / `{c('/decision_row_s2_2/z_rel_l2_max', '{:.8f}')}` | `{c('/diagnostic_row_s2_3/z_rel_l2_min', '{:.8f}')}` / `{c('/diagnostic_row_s2_3/z_rel_l2_median', '{:.8f}')}` / `{c('/diagnostic_row_s2_3/z_rel_l2_mean', '{:.8f}')}` / `{c('/diagnostic_row_s2_3/z_rel_l2_max', '{:.8f}')}` |",
            f"| Z 코사인 유사도 (`min` / `median` / `max`) | `{cs11('/summary/z_cosine_min', '{:.8f}')}` / `{cs11('/summary/z_cosine_median', '{:.8f}')}` / `{cs11('/summary/z_cosine_max', '{:.8f}')}` | `{c('/decision_row_s2_2/z_cos_min', '{:.8f}')}` / `{c('/decision_row_s2_2/z_cos_median', '{:.8f}')}` / `{c('/decision_row_s2_2/z_cos_max', '{:.8f}')}` | `{c('/diagnostic_row_s2_3/z_cos_min', '{:.8f}')}` / `{c('/diagnostic_row_s2_3/z_cos_median', '{:.8f}')}` / `{c('/diagnostic_row_s2_3/z_cos_max', '{:.8f}')}` |",
            f"| Z 상대 L2 `> 0.1` 여부 / 문항 수 | `stop_z_rel_l2_gt_0p1 = {cs11('/summary/stop_z_rel_l2_gt_0p1')}` (`q0088`, `q0185`) | `{c('/decision_row_s2_2/z_rel_l2_gt_0p1_count')}` (`q0088`, `q0185`, `q0187`) | `{c('/diagnostic_row_s2_3/z_rel_l2_gt_0p1_count')}` |",
            f"| 중단 조건 1 / 2 / 3 / 종합 (`any_stop_triggered`) | `{cs11('/summary/stop_non_finite')}` / `{cs11('/summary/stop_conv_fail_gt_5')}` / `{cs11('/summary/stop_z_rel_l2_gt_0p1')}` / `{cs11('/summary/any_stop_triggered')}` | `{c('/decision_row_s2_2/stop_conditions/stop_1_non_finite')}` / `{c('/decision_row_s2_2/stop_conditions/stop_2_conv_fail_gt_5')}` / `{c('/decision_row_s2_2/stop_conditions/stop_3_z_rel_l2_gt_0p1')}` / `{c('/decision_row_s2_2/stop_conditions/any_stop_triggered')}` | `{c('/diagnostic_row_s2_3/stop_conditions/stop_1_non_finite')}` / `{c('/diagnostic_row_s2_3/stop_conditions/stop_2_conv_fail_gt_5')}` / `{c('/diagnostic_row_s2_3/stop_conditions/stop_3_z_rel_l2_gt_0p1')}` / `{c('/diagnostic_row_s2_3/stop_conditions/any_stop_triggered')}` |",
            f"| `49b7e40` 선택 분기 / Stage F 선택 사본 | `fd6d441` 2.1~2.2절 발동 대상 | `{c('/branch_selection_49b7e40/selected_branch')}` / `{c('/branch_selection_49b7e40/selected_copy_for_stage_f')}` | 기록용 (판정 관문 아님) |",
            "",
            "### 표 4: `dev25` 25문항 문항별 `STATUS-11` (`bf16`) vs `v2` 결정 행(2.2절) vs `v2` 진단 행(2.3절) 대조",
            "| 순번 | 문항 (`item`) | `e_rel_l2` | `bf16` `z_rel_l2` | `bf16` `z_cos` | `bf16` `k*` | `v2` 결정 `z_rel_l2` | `v2` 결정 `z_cos` | `v2` 결정 `r_1000` | `v2` 결정 `k*` | `v2` 진단 `z_rel_l2` | `v2` 진단 `z_cos` | `v2` 진단 `r_1000` | `v2` 진단 `k*` | 기준 `r_1000` | 기준 `k*` |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )

    for i in range(25):
        lines.append(
            f"| `{i + 1}` | `{c(f'/decision_row_s2_2/per_item/{i}/item')}` | "
            f"`{c(f'/decision_row_s2_2/per_item/{i}/e_rel_l2', '{:.8f}')}` | "
            f"`{cs11(f'/per_item/{i}/z_rel_l2', '{:.8f}')}` | "
            f"`{cs11(f'/per_item/{i}/z_cosine', '{:.8f}')}` | "
            f"`{cs11(f'/per_item/{i}/k_star_new')}` | "
            f"`{c(f'/decision_row_s2_2/per_item/{i}/z_rel_l2', '{:.8f}')}` | "
            f"`{c(f'/decision_row_s2_2/per_item/{i}/z_cos', '{:.8f}')}` | "
            f"`{c(f'/decision_row_s2_2/per_item/{i}/r_1000_4090', '{:.8f}')}` | "
            f"`{c(f'/decision_row_s2_2/per_item/{i}/k_star_4090')}` | "
            f"`{c(f'/diagnostic_row_s2_3/per_item/{i}/z_rel_l2', '{:.8f}')}` | "
            f"`{c(f'/diagnostic_row_s2_3/per_item/{i}/z_cos', '{:.8f}')}` | "
            f"`{c(f'/diagnostic_row_s2_3/per_item/{i}/r_1000_4090', '{:.8f}')}` | "
            f"`{c(f'/diagnostic_row_s2_3/per_item/{i}/k_star_4090')}` | "
            f"`{c(f'/decision_row_s2_2/per_item/{i}/r_1000_ref', '{:.8f}')}` | "
            f"`{c(f'/decision_row_s2_2/per_item/{i}/k_star_ref')}` |"
        )

    lines.extend(
        [
            "",
            "## 3. 불일치·결함 목록 (파일, 줄, 재현 조건) 및 등록 한계 명시 (`fd6d441` 2.2절, `49b7e40` 2.2절)",
            (
                f"- `v2` 결정 행(`STATUS-11` E + `v2` Z)에서 `any_stop_triggered = {c('/decision_row_s2_2/stop_conditions/any_stop_triggered')}` (`z_rel_l2_gt_0p1_count = {c('/decision_row_s2_2/z_rel_l2_gt_0p1_count')}`, `z_rel_l2_max = {c('/decision_row_s2_2/z_rel_l2_max', '{:.8f}')}`). "
                f"`v2` 진단 행(기준 `enc31.pt` + `v2` Z)에서 `z_rel_l2_gt_0p1_count = {c('/diagnostic_row_s2_3/z_rel_l2_gt_0p1_count')}`, `z_rel_l2_max = {c('/diagnostic_row_s2_3/z_rel_l2_max', '{:.8f}')}`."
            ),
            (
                "- **등록 한계 명시 (`fd6d441` 2.2절 원문 반영, `49b7e40` 2.2(b)절)**: "
                "4090 Z 는 서버 Z 와 문항에 따라 최대 약 20% 다르다(dev25). H1 의 matched 와 shuffled 는 같은 4090 Z 를 쓴다. 이 차이 때문에 H1 이 미충족이 되더라도 사후 재시험을 하지 않는다."
            ),
            "",
            "## 4. 하지 못한 것과 이유",
            (
                f"- `49b7e40` 2.2절 및 `5add55b`에 따라 `dev25` 결정 행 및 진단 행 확인 직후 `{c('/branch_selection_49b7e40/selected_copy_for_stage_f')}` 사본으로 `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성을 이어서 실행하며, `F` 생성 및 H1 6행·`row1_pure`는 순차 실행 후 별도 STATUS로 보고한다."
            ),
            "",
            "## 5. 재현 명령",
            "```powershell",
            "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-11B-STAGE-B-4090-DEV25-FP32-V2\\run_dev25_v2_fp32_decision_and_diag.py",
            "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-11B-STAGE-B-4090-DEV25-FP32-V2\\cite_exe54r_status11b.py",
            "```",
            "",
            "## 6. 산출물 SHA256",
            "- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.",
            "",
            "## 7. 의견 (판정 아님)",
            (
                f"- `49b7e40` 2.2절 분기 결과(`selected_branch = {c('/branch_selection_49b7e40/selected_branch')}`, `selected_copy_for_stage_f = {c('/branch_selection_49b7e40/selected_copy_for_stage_f')}`)에 따라 `v2`를 수정하거나 세 번째 사본을 만들지 않고, Codex 감사 대기 없이 즉시 `bf16` 사본으로 `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성(2.4절) -> H1 6행(2.5절) -> `row1_pure`(2.6절)를 연속 진행한다."
            ),
            "",
        ]
    )

    md_text = "\n".join(lines)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in md_text:
            raise ValueError(f"Forbidden substring {bad!r} found in generated markdown")

    md_path = here / "STATUS-EXE54R-11B-STAGE-B-4090-DEV25-FP32-V2.md"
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
