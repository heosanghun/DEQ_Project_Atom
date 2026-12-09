#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP.md, CITATION-LEDGER.json, and SHA256SUMS.txt
from status9c_stage_b_4090_bf16_prep_manifest.json per CC 350577d and 2bf2cdc."""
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
    man_path = here / "status9c_stage_b_4090_bf16_prep_manifest.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    cb = CitationBuilder(man_path, man)

    c = cb.cite

    lines = [
        "# [STATUS-EXE54R-9C] CC 결정 `350577d` 후속 — 서버 단계 B 자동 시작 차단(`STOP`) 및 로컬 RTX 4090용 Z 하네스 `bfloat16` 사본·diff·H1 양방향 가드 runner 준비 보고",
        "",
        "## 0. 한 줄 요약",
        (
            f"- Principal 승인 및 CC 결정 `{c('/cc_decision_commit')}` (`{c('/cc_decision_file')}`, SHA256 `{c('/cc_decision_sha256')}`)에 따라, "
            f"(1) 로컬 RTX 4090에서 진행 중인 `Seed 2050 row6_R_P_const` 생성을 중단 없이 유지하고, "
            f"(2) 서버 단계 B 30분 자동 시작을 차단하기 위해 `cts-server`의 `exe54r_stage_b_out_v8_r3/STOP` 및 `exe54r_stage_b_out_v8_r4/STOP` 파일을 생성(`ssh_rc = {c('/server_stop_activation/ssh_rc')}`, SHA256 `{c('/server_stop_activation/remote_stop_files/0/stop_sha256')}`)하고 30분 폴링을 종료하였으며, "
            f"(3) CPU 전용으로 Z 하네스 사본 `{c('/scripts_and_diffs/harness_bf16_file')}` (SHA256 `{c('/scripts_and_diffs/harness_bf16_sha256')}`, `torch.float32` -> `torch.bfloat16` `{c('/invariants/harness_changed_lines')}`줄 변경, diff SHA256 `{c('/scripts_and_diffs/harness_diff/diff_sha256')}`), "
            f"`{c('/scripts_and_diffs/zstar_v3_bf16_file')}` (SHA256 `{c('/scripts_and_diffs/zstar_v3_bf16_sha256')}`), "
            f"`{c('/scripts_and_diffs/enc31_v3_r2_file')}` (SHA256 `{c('/scripts_and_diffs/enc31_v3_r2_sha256')}`), "
            f"그리고 H1 실행 시 `encF.pt`와 `zstarF.pt`의 SHA256·`1200`개 키 순서·문항별 `z_src == encF` 텐서 일치를 동시에 검증하는 `{c('/scripts_and_diffs/runner_exe54r_v4_r1_file')}` (SHA256 `{c('/scripts_and_diffs/runner_exe54r_v4_r1_sha256')}`) 및 단계 B 잠금 입력 `13`종 전수 일치(`all_13_locked_inputs_matched = {c('/invariants/all_13_locked_inputs_matched')}`)를 확인하였다."
        ),
        "",
        "## 1. 수행한 것",
        (
            f"1. **서버 단계 B 자동 시작 차단 (`350577d` 3절)**: `shared/cts_ssh.py`로 `cts-server`의 `{c('/server_stop_activation/remote_stop_files/0/stop_path')}` (존재 여부 `{c('/server_stop_activation/remote_stop_files/0/stop_exists')}`, SHA256 `{c('/server_stop_activation/remote_stop_files/0/stop_sha256')}`) 및 `{c('/server_stop_activation/remote_stop_files/1/stop_path')}` (존재 여부 `{c('/server_stop_activation/remote_stop_files/1/stop_exists')}`, SHA256 `{c('/server_stop_activation/remote_stop_files/1/stop_sha256')}`)를 생성하고 로컬 30분 주기 서버 GPU 폴링을 비활성화(`polling_30min_disabled = {c('/server_stop_activation/polling_30min_disabled')}`)하였다."
        ),
        (
            f"2. **Z 하네스 `bfloat16` 사본 및 diff 생성 (`350577d` 2.2절)**: 원본 `harness_A_v1.py` (SHA256 `{c('/scripts_and_diffs/harness_orig_sha256')}`, `{c('/locked_inputs/harness_A_v1.py/bytes')}` 바이트)의 33번째 줄 `torch_dtype=torch.float32`만 `torch_dtype={c('/invariants/harness_load_dtype')}`로 바꾼 `{c('/scripts_and_diffs/harness_bf16_file')}` (SHA256 `{c('/scripts_and_diffs/harness_bf16_sha256')}`, `{c('/scripts_and_diffs/harness_bf16_bytes')}` 바이트)와 `{c('/scripts_and_diffs/harness_diff/diff_file')}` (SHA256 `{c('/scripts_and_diffs/harness_diff/diff_sha256')}`, 추가 `{c('/scripts_and_diffs/harness_diff/added_lines')}`줄 / 삭제 `{c('/scripts_and_diffs/harness_diff/removed_lines')}`줄)를 생성하였다."
        ),
        (
            f"3. **단계 B Z/E 계산 스크립트 사본 및 diff 생성 (`350577d` 2.2~2.4절)**: `{c('/scripts_and_diffs/zstar_v3_bf16_file')}` (SHA256 `{c('/scripts_and_diffs/zstar_v3_bf16_sha256')}`, `{c('/scripts_and_diffs/zstar_v3_bf16_bytes')}` 바이트)는 `scratch/` 경로를 참조하지 않고 같은 폴더의 `{c('/scripts_and_diffs/harness_bf16_file')}`을 import하며 `harness_sha256`를 provenance 메타데이터에 기록한다(원본 `g2v13_enc_zstar_run_r3.py` 대비 diff `{c('/scripts_and_diffs/zstar_diff_from_orig/diff_sha256')}`, `v3` 대비 diff `{c('/scripts_and_diffs/zstar_diff_from_v3/diff_sha256')}`). DEQ 반복 수(`max_nfe = {c('/invariants/max_nfe')}`), 허용오차(`tol = {c('/invariants/tol')}`), `sigma_noise = {c('/invariants/sigma_noise')}`, `alpha = {c('/invariants/alpha')}`, `g0 = {c('/invariants/g0')}`, `seed = {c('/invariants/seed')}`, `inject_mode = {c('/invariants/inject_mode')}`, 층(`layer = {c('/invariants/layer')}`), 스케일(`scale_s = {c('/invariants/scale_s')}`), 조각 크기(`chunk_size = {c('/invariants/chunk_size')}`)는 그대로 보존하였다."
        ),
        (
            f"4. **H1 실행용 양방향 `encF`/`zstarF` 가드 runner 사본 생성 (`350577d` 2.5절, Codex `{c('/codex_audit_commit')}`)**: `{c('/scripts_and_diffs/runner_exe54r_v4_r1_file')}` (SHA256 `{c('/scripts_and_diffs/runner_exe54r_v4_r1_sha256')}`)은 `F` 문항에 대해 `Z_matched`/`Z_shuffled`를 실행할 때 `--expected_enc_latents_sha256`와 `--expected_zstar_latents_sha256`를 모두 필수로 요구하며, `encF.pt`와 `zstarF.pt` 양쪽의 SHA256, `F_ids.json` `1200`개 키 일치, 유한·비영 `(64, 2560)` 텐서, 그리고 `1200`문항 전수에서 `torch.equal(zstarF[q]['z_src'], encF[q]['z_src'])` 일치를 모델 적재 전에 강제 검증한다(`v4` 대비 diff `{c('/scripts_and_diffs/runner_diff_from_v4/diff_sha256')}`, `v3` 대비 diff `{c('/scripts_and_diffs/runner_diff_from_v3/diff_sha256')}`)."
        ),
        "",
        "## 2. 결과 표 (숫자만)",
        "",
        "### 표 1: 단계 B/C 스크립트 원본·사본 및 diff SHA256",
        "| 구분 | 파일명 | 바이트 | 원본 SHA256 | 사본/diff SHA256 | 추가 줄 | 삭제 줄 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        f"| Z 하네스 사본 | `{c('/scripts_and_diffs/harness_bf16_file')}` | `{c('/scripts_and_diffs/harness_bf16_bytes')}` | `{c('/scripts_and_diffs/harness_orig_sha256')}` | `{c('/scripts_and_diffs/harness_bf16_sha256')}` | - | - |",
        f"| Z 하네스 diff | `{c('/scripts_and_diffs/harness_diff/diff_file')}` | `{c('/scripts_and_diffs/harness_diff/diff_bytes')}` | `{c('/scripts_and_diffs/harness_orig_sha256')}` | `{c('/scripts_and_diffs/harness_diff/diff_sha256')}` | `{c('/scripts_and_diffs/harness_diff/added_lines')}` | `{c('/scripts_and_diffs/harness_diff/removed_lines')}` |",
        f"| Z 실행기 사본 | `{c('/scripts_and_diffs/zstar_v3_bf16_file')}` | `{c('/scripts_and_diffs/zstar_v3_bf16_bytes')}` | `{c('/scripts_and_diffs/zstar_orig_sha256')}` | `{c('/scripts_and_diffs/zstar_v3_bf16_sha256')}` | - | - |",
        f"| Z 실행기 diff (원본 대비) | `{c('/scripts_and_diffs/zstar_diff_from_orig/diff_file')}` | `{c('/scripts_and_diffs/zstar_diff_from_orig/diff_bytes')}` | `{c('/scripts_and_diffs/zstar_orig_sha256')}` | `{c('/scripts_and_diffs/zstar_diff_from_orig/diff_sha256')}` | `{c('/scripts_and_diffs/zstar_diff_from_orig/added_lines')}` | `{c('/scripts_and_diffs/zstar_diff_from_orig/removed_lines')}` |",
        f"| Z 실행기 diff (`v3` 대비) | `{c('/scripts_and_diffs/zstar_diff_from_v3/diff_file')}` | `{c('/scripts_and_diffs/zstar_diff_from_v3/diff_bytes')}` | `{c('/scripts_and_diffs/zstar_v3_sha256')}` | `{c('/scripts_and_diffs/zstar_diff_from_v3/diff_sha256')}` | `{c('/scripts_and_diffs/zstar_diff_from_v3/added_lines')}` | `{c('/scripts_and_diffs/zstar_diff_from_v3/removed_lines')}` |",
        f"| E 실행기 사본 | `{c('/scripts_and_diffs/enc31_v3_r2_file')}` | `{c('/scripts_and_diffs/enc31_v3_r2_bytes')}` | `{c('/scripts_and_diffs/enc31_orig_sha256')}` | `{c('/scripts_and_diffs/enc31_v3_r2_sha256')}` | - | - |",
        f"| E 실행기 diff (원본 대비) | `{c('/scripts_and_diffs/enc31_diff_from_orig/diff_file')}` | `{c('/scripts_and_diffs/enc31_diff_from_orig/diff_bytes')}` | `{c('/scripts_and_diffs/enc31_orig_sha256')}` | `{c('/scripts_and_diffs/enc31_diff_from_orig/diff_sha256')}` | `{c('/scripts_and_diffs/enc31_diff_from_orig/added_lines')}` | `{c('/scripts_and_diffs/enc31_diff_from_orig/removed_lines')}` |",
        f"| 단계 C runner 사본 | `{c('/scripts_and_diffs/runner_exe54r_v4_r1_file')}` | `{c('/scripts_and_diffs/runner_exe54r_v4_r1_bytes')}` | `{c('/scripts_and_diffs/runner_exe53_v2_sha256')}` | `{c('/scripts_and_diffs/runner_exe54r_v4_r1_sha256')}` | - | - |",
        f"| 단계 C diff (`v4` 대비) | `{c('/scripts_and_diffs/runner_diff_from_v4/diff_file')}` | `{c('/scripts_and_diffs/runner_diff_from_v4/diff_bytes')}` | `{c('/scripts_and_diffs/runner_exe54r_v4_sha256')}` | `{c('/scripts_and_diffs/runner_diff_from_v4/diff_sha256')}` | `{c('/scripts_and_diffs/runner_diff_from_v4/added_lines')}` | `{c('/scripts_and_diffs/runner_diff_from_v4/removed_lines')}` |",
        f"| 단계 C diff (`v3` 대비) | `{c('/scripts_and_diffs/runner_diff_from_v3/diff_file')}` | `{c('/scripts_and_diffs/runner_diff_from_v3/diff_bytes')}` | `{c('/scripts_and_diffs/runner_exe54r_v3_sha256')}` | `{c('/scripts_and_diffs/runner_diff_from_v3/diff_sha256')}` | `{c('/scripts_and_diffs/runner_diff_from_v3/added_lines')}` | `{c('/scripts_and_diffs/runner_diff_from_v3/removed_lines')}` |",
        f"| 단계 C diff (`exe53_v2` 대비) | `{c('/scripts_and_diffs/runner_diff_from_exe53_v2/diff_file')}` | `{c('/scripts_and_diffs/runner_diff_from_exe53_v2/diff_bytes')}` | `{c('/scripts_and_diffs/runner_exe53_v2_sha256')}` | `{c('/scripts_and_diffs/runner_diff_from_exe53_v2/diff_sha256')}` | `{c('/scripts_and_diffs/runner_diff_from_exe53_v2/added_lines')}` | `{c('/scripts_and_diffs/runner_diff_from_exe53_v2/removed_lines')}` |",
        "",
        "### 표 2: 단계 B 보존 상수 및 잠금 입력 13종 SHA256 대조",
        "| 항목 / 입력 파일 | 바이트 / 설정값 | 기대 SHA256 | 실제 SHA256 | 일치 |",
        "| --- | --- | --- | --- | --- |",
        f"| `layer` / `scale_s` / `chunk_size` | `{c('/invariants/layer')}` / `{c('/invariants/scale_s')}` / `{c('/invariants/chunk_size')}` | - | - | `1` |",
        f"| `max_nfe` / `tol` / `sigma_noise` | `{c('/invariants/max_nfe')}` / `{c('/invariants/tol')}` / `{c('/invariants/sigma_noise')}` | - | - | `1` |",
        f"| `alpha` / `g0` / `seed` / `inject_mode` | `{c('/invariants/alpha')}` / `{c('/invariants/g0')}` / `{c('/invariants/seed')}` / `{c('/invariants/inject_mode')}` | - | - | `1` |",
        f"| `enc_helpers.py` | `{c('/locked_inputs/enc_helpers.py/bytes')}` | `{c('/locked_inputs/enc_helpers.py/expected_sha256')}` | `{c('/locked_inputs/enc_helpers.py/actual_sha256')}` | `{c('/locked_inputs/enc_helpers.py/matched')}` |",
        f"| `cts/deq/zstar_inject_v2.py` | `{c('/locked_inputs/cts~1deq~1zstar_inject_v2.py/bytes')}` | `{c('/locked_inputs/cts~1deq~1zstar_inject_v2.py/expected_sha256')}` | `{c('/locked_inputs/cts~1deq~1zstar_inject_v2.py/actual_sha256')}` | `{c('/locked_inputs/cts~1deq~1zstar_inject_v2.py/matched')}` |",
        f"| `configs/zstar_canonical.yaml` | `{c('/locked_inputs/configs~1zstar_canonical.yaml/bytes')}` | `{c('/locked_inputs/configs~1zstar_canonical.yaml/expected_sha256')}` | `{c('/locked_inputs/configs~1zstar_canonical.yaml/actual_sha256')}` | `{c('/locked_inputs/configs~1zstar_canonical.yaml/matched')}` |",
        f"| `checkpoints/m1_final_frozen.pt` | `{c('/locked_inputs/checkpoints~1m1_final_frozen.pt/bytes')}` | `{c('/locked_inputs/checkpoints~1m1_final_frozen.pt/expected_sha256')}` | `{c('/locked_inputs/checkpoints~1m1_final_frozen.pt/actual_sha256')}` | `{c('/locked_inputs/checkpoints~1m1_final_frozen.pt/matched')}` |",
        f"| `harness_A_v1.py` | `{c('/locked_inputs/harness_A_v1.py/bytes')}` | `{c('/locked_inputs/harness_A_v1.py/expected_sha256')}` | `{c('/locked_inputs/harness_A_v1.py/actual_sha256')}` | `{c('/locked_inputs/harness_A_v1.py/matched')}` |",
        f"| `gemma4_e4b_snapshot_config.json` | `{c('/locked_inputs/gemma4_e4b_snapshot_config.json/bytes')}` | `{c('/locked_inputs/gemma4_e4b_snapshot_config.json/expected_sha256')}` | `{c('/locked_inputs/gemma4_e4b_snapshot_config.json/actual_sha256')}` | `{c('/locked_inputs/gemma4_e4b_snapshot_config.json/matched')}` |",
        f"| `gemma4_e4b_tokenizer.json` | `{c('/locked_inputs/gemma4_e4b_tokenizer.json/bytes')}` | `{c('/locked_inputs/gemma4_e4b_tokenizer.json/expected_sha256')}` | `{c('/locked_inputs/gemma4_e4b_tokenizer.json/actual_sha256')}` | `{c('/locked_inputs/gemma4_e4b_tokenizer.json/matched')}` |",
        f"| `gemma4_e4b_tokenizer_config.json` | `{c('/locked_inputs/gemma4_e4b_tokenizer_config.json/bytes')}` | `{c('/locked_inputs/gemma4_e4b_tokenizer_config.json/expected_sha256')}` | `{c('/locked_inputs/gemma4_e4b_tokenizer_config.json/actual_sha256')}` | `{c('/locked_inputs/gemma4_e4b_tokenizer_config.json/matched')}` |",
        f"| `math_train_prompts_5000.jsonl` | `{c('/locked_inputs/math_train_prompts_5000.jsonl/bytes')}` | `{c('/locked_inputs/math_train_prompts_5000.jsonl/expected_sha256')}` | `{c('/locked_inputs/math_train_prompts_5000.jsonl/actual_sha256')}` | `{c('/locked_inputs/math_train_prompts_5000.jsonl/matched')}` |",
        f"| `dev25_ids.json` | `{c('/locked_inputs/dev25_ids.json/bytes')}` | `{c('/locked_inputs/dev25_ids.json/expected_sha256')}` | `{c('/locked_inputs/dev25_ids.json/actual_sha256')}` | `{c('/locked_inputs/dev25_ids.json/matched')}` |",
        f"| `F_ids.json` | `{c('/locked_inputs/F_ids.json/bytes')}` | `{c('/locked_inputs/F_ids.json/expected_sha256')}` | `{c('/locked_inputs/F_ids.json/actual_sha256')}` | `{c('/locked_inputs/F_ids.json/matched')}` |",
        f"| `enc31.pt` (dev25 대조 기준) | `{c('/locked_inputs/enc31.pt/bytes')}` | `{c('/locked_inputs/enc31.pt/expected_sha256')}` | `{c('/locked_inputs/enc31.pt/actual_sha256')}` | `{c('/locked_inputs/enc31.pt/matched')}` |",
        f"| `zstar31.pt` (dev25 대조 기준) | `{c('/locked_inputs/zstar31.pt/bytes')}` | `{c('/locked_inputs/zstar31.pt/expected_sha256')}` | `{c('/locked_inputs/zstar31.pt/actual_sha256')}` | `{c('/locked_inputs/zstar31.pt/matched')}` |",
        "",
        "### 표 3: 서버 단계 B 자동 시작 차단(`STOP`) 기록",
        "| 서버 경로 | 존재 여부 | SHA256 | SSH 종료 코드 | 실행 시각 (KST) |",
        "| --- | --- | --- | --- | --- |",
        f"| `{c('/server_stop_activation/remote_stop_files/0/stop_path')}` | `{c('/server_stop_activation/remote_stop_files/0/stop_exists')}` | `{c('/server_stop_activation/remote_stop_files/0/stop_sha256')}` | `{c('/server_stop_activation/ssh_rc')}` | `{c('/server_stop_activation/executed_at_kst')}` |",
        f"| `{c('/server_stop_activation/remote_stop_files/1/stop_path')}` | `{c('/server_stop_activation/remote_stop_files/1/stop_exists')}` | `{c('/server_stop_activation/remote_stop_files/1/stop_sha256')}` | `{c('/server_stop_activation/ssh_rc')}` | `{c('/server_stop_activation/executed_at_kst')}` |",
        "",
        "## 3. 불일치·결함 목록 (파일, 줄, 재현 조건)",
        "- 준비된 사본 및 잠금 입력 `13`종 SHA256 대조에서 불일치 `0`건.",
        "",
        "## 4. 하지 못한 것과 이유",
        "- 로컬 RTX 4090에서 현재 `Seed 2050 row6_R_P_const` 1,200문항 생성이 진행 중이므로(`350577d` 2.1절: 중단하지 않고 끝까지 진행), `dev25` E·Z GPU 확인(2.3절) 및 `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성(2.4절), H1 6행(2.5절), 보조 순정 행(2.6절)은 `Seed 2050 row6_R_P_const` 종료 직후 순서대로 실행한다.",
        "",
        "## 5. 재현 명령",
        "```powershell",
        "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP\\build_and_verify_stage_b_4090_bf16_prep.py",
        "python -B D:\\AI\\CTS_file\\INBOX\\20261107-AG-exe54r-STATUS-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP\\cite_exe54r_status9c.py",
        "```",
        "",
        "## 6. 산출물 SHA256",
        "- 본 패키지 폴더의 `SHA256SUMS.txt` 및 `CITATION-LEDGER.json` 참조.",
        "",
        "## 7. 의견 (판정 아님)",
        "- `Seed 2050 row6_R_P_const` 종료 즉시 `STATUS-EXE54R-10`을 게시하고, Codex 대기 없이(`350577d` 4절) 로컬 RTX 4090에서 `dev25` E·Z 확인 -> `F` 1,200문항 `encF.pt`·`zstarF.pt` 생성 -> H1 6행(`2047 -> 2049 -> 2050`, `Z matched -> Z shuffled`) -> `row1_pure` 순으로 실행한다.",
        "",
    ]

    md_text = "\n".join(lines)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in md_text:
            raise ValueError(f"Forbidden substring {bad!r} found in generated markdown")

    md_path = here / "STATUS-EXE54R-9C-STAGE-B-4090-BF16-PREP-AND-SERVER-STOP.md"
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
