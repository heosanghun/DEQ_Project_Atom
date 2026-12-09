from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(r"D:\AI\CTS_file")
OUT_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-6-GPU-CLAIMS-AND-GPU13-READY"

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
    return hashlib.sha256(p.read_bytes()).hexdigest()


def resolve_json_path(obj: Any, path_str: str) -> Any:
    cur = obj
    for part in path_str.split("."):
        if isinstance(cur, list):
            cur = cur[int(part)]
        else:
            cur = cur[part]
    return cur


def main() -> None:
    man_path = OUT_DIR / "status6_gpu_claims_and_gpu13_ready_manifest.json"
    cache: dict[str, Any] = {}

    def load_rel(rel_file: str) -> Any:
        if rel_file not in cache:
            cache[rel_file] = json.loads((OUT_DIR / rel_file).read_text(encoding="utf-8"))
        return cache[rel_file]

    citations: list[dict[str, Any]] = []

    def c(rel_file: str, json_path: str, fmt: str | None = None) -> str:
        raw = resolve_json_path(load_rel(rel_file), json_path)
        rendered = format(raw, fmt) if fmt is not None else str(raw)
        citations.append(
            {
                "index": len(citations) + 1,
                "file": rel_file,
                "json_path": json_path,
                "raw_value": raw,
                "rendered": rendered,
            }
        )
        return rendered

    M = "status6_gpu_claims_and_gpu13_ready_manifest.json"

    lines: list[str] = []
    lines.append("# STATUS-EXE54R-6 — 서버 `~/GPU_CLAIMS.md` 1·3번 등록 확인 보고 및 GPU 1·3 실행 스크립트 준비")
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append("")
    lines.append(
        f"CC 결정(`d29e254` §2.3)에 따라 시작 전 서버 `~/GPU_CLAIMS.md`를 읽은 결과, `nvidia-smi`에서는 GPU `{c(M, 'gpu_1_and_3_live_status.0.gpu_index')}`번(PCI `{c(M, 'gpu_1_and_3_live_status.0.pci_bus_id')}`, `{c(M, 'gpu_1_and_3_live_status.0.memory_used_mib')}` MiB, 앱 `{c(M, 'gpu_1_and_3_live_status.0.compute_apps_count')}`개)과 GPU `{c(M, 'gpu_1_and_3_live_status.1.gpu_index')}`번(PCI `{c(M, 'gpu_1_and_3_live_status.1.pci_bus_id')}`, `{c(M, 'gpu_1_and_3_live_status.1.memory_used_mib')}` MiB, 앱 `{c(M, 'gpu_1_and_3_live_status.1.compute_apps_count')}`개)이 비어 있으나 `~/GPU_CLAIMS.md`의 `[HRM_repro]` 항목(`claimed_at: {c(M, 'gpu_claims_inspection.conflicting_claim_claimed_at')}`)에 `gpu_index: {c(M, 'gpu_claims_inspection.conflicting_claim_gpu_index_field')}`로 등록되어 있어 `d29e254` §2.3 규정(\"1·3번이 다른 작업에 등록돼 있으면 시작하지 않고 보고한다\")에 따라 GPU 기동 전에 정지하고, 즉시 기동 가능한 `{c(M, 'staged_v3_gpu13_files.num_shards')}`-샤드 런처(`exe54r_stage_b_server_v3_gpu13.sh`)와 병합 스크립트(`merge_and_manifest_f1200_server_v2.py`)를 서버에 스테이징(종료 코드 `{c(M, 'staged_v3_gpu13_files.sftp_upload_exit_code')}`)했습니다."
    )
    lines.append("")
    lines.append("## 1. 수행한 것")
    lines.append("")
    lines.append(
        f"- **서버 `~/GPU_CLAIMS.md` 및 GPU `{c(M, 'gpu_1_and_3_live_status.0.gpu_index')}`·`{c(M, 'gpu_1_and_3_live_status.1.gpu_index')}`번 PCI 버스 확인 (`d29e254` §2.1~§2.4)**: `shared/cts_ssh.py`를 통해 `~/GPU_CLAIMS.md` 전문과 GPU `{c(M, 'gpu_1_and_3_live_status.0.gpu_index')}`·`{c(M, 'gpu_1_and_3_live_status.1.gpu_index')}`번의 UUID·PCI 버스 번호·메모리·프로세스를 조회하여 `server_gpu_claims_and_gpu13_check.txt`(SHA256 `{c(M, 'gpu_claims_inspection.check_output_sha256')}`)에 보존했습니다."
    )
    lines.append(
        f"- **GPU `{c(M, 'gpu_1_and_3_live_status.0.gpu_index')}`·`{c(M, 'gpu_1_and_3_live_status.1.gpu_index')}`번 전용 `{c(M, 'staged_v3_gpu13_files.num_shards')}`-샤드 런처·병합 스크립트 서버 업로드 (`d29e254` §2.1~§2.6)**: `exe54r_stage_b_server_v3_gpu13.sh`(`{c(M, 'staged_v3_gpu13_files.exe54r_stage_b_server_v3_gpu13_lines')}`줄, SHA256 `{c(M, 'staged_v3_gpu13_files.exe54r_stage_b_server_v3_gpu13_sha256')}`)와 `merge_and_manifest_f1200_server_v2.py`(`{c(M, 'staged_v3_gpu13_files.merge_and_manifest_f1200_server_v2_lines')}`줄, SHA256 `{c(M, 'staged_v3_gpu13_files.merge_and_manifest_f1200_server_v2_sha256')}`) 및 `SHA256SUMS_stage_b_v3_gpu13.txt`(SHA256 `{c(M, 'staged_v3_gpu13_files.sha256sums_stage_b_v3_gpu13_sha256')}`)를 작성해 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/`에 업로드했습니다."
    )
    lines.append("")
    lines.append("## 2. 결과 표(숫자만)")
    lines.append("")
    lines.append("### 표 1 — 서버 GPU 1·3 실시간 상태 및 `~/GPU_CLAIMS.md` 대조 (`server_gpu_claims_and_gpu13_check.txt`)")
    lines.append("")
    lines.append("| GPU 번호 | GPU UUID | PCI 버스 번호 | 사용 메모리 (MiB) | 전체 메모리 (MiB) | 계산 앱 수 | `~/GPU_CLAIMS.md` 등록 여부 |")
    lines.append("|---|---|---|---|---|---|---|")
    for i in range(2):
        p = f"gpu_1_and_3_live_status.{i}"
        lines.append(
            f"| `{c(M, f'{p}.gpu_index')}` | `{c(M, f'{p}.gpu_uuid')}` | `{c(M, f'{p}.pci_bus_id')}` | `{c(M, f'{p}.memory_used_mib')}` | `{c(M, f'{p}.memory_total_mib')}` | `{c(M, f'{p}.compute_apps_count')}` | `{c(M, f'{p}.listed_in_gpu_claims_md')}` |"
        )
    lines.append("")
    lines.append("### 표 2 — `~/GPU_CLAIMS.md` 점검 및 스테이징 요약 (`status6_gpu_claims_and_gpu13_ready_manifest.json`)")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---|")
    lines.append(f"| 수신 지시 문서 (`DECISION-CC-EXE54R-STAGE-B-GPU13-20261106.md`) 줄 수 / 바이트 | `{c(M, 'directive.lines')}` / `{c(M, 'directive.bytes')}` |")
    lines.append(f"| `~/GPU_CLAIMS.md` 내 등록 섹션 수 | `{c(M, 'gpu_claims_inspection.claims_entries_count')}` |")
    lines.append(f"| `[HRM_repro]` 섹션의 `claimed_at` / `gpu_index` 기록값 | `{c(M, 'gpu_claims_inspection.conflicting_claim_claimed_at')}` / `{c(M, 'gpu_claims_inspection.conflicting_claim_gpu_index_field')}` |")
    lines.append(f"| `d29e254` §2.3에 따른 기동 전 정지 여부 | `{c(M, 'gpu_claims_inspection.stopped_before_gpu_start_per_d29e254_sec2_3')}` |")
    lines.append(f"| 스테이징된 샤드 수 / `dev25` 샤드 문항 수 (`s0` / `s1`) / `F` 샤드당 문항 수 | `{c(M, 'staged_v3_gpu13_files.num_shards')}` / `{c(M, 'staged_v3_gpu13_files.dev25_shard0_items')}`·`{c(M, 'staged_v3_gpu13_files.dev25_shard1_items')}` / `{c(M, 'staged_v3_gpu13_files.items_per_f_shard')}` |")
    lines.append(f"| 서버 스테이징 SFTP 업로드 종료 코드 | `{c(M, 'staged_v3_gpu13_files.sftp_upload_exit_code')}` |")
    lines.append("")
    lines.append("## 3. 불일치·결함 목록(파일, 줄, 재현 조건)")
    lines.append("")
    lines.append(
        f"- **`~/GPU_CLAIMS.md` 내 `[HRM_repro]`의 `gpu_index: {c(M, 'gpu_claims_inspection.conflicting_claim_gpu_index_field')}` 등록 (`server_gpu_claims_and_gpu13_check.txt` L22~L27)**: 실제 `nvidia-smi`에서는 `HRM_repro`가 4개 GPU(4·5·6·7번)만 사용 중이고 `{c(M, 'gpu_1_and_3_live_status.0.gpu_index')}`·`{c(M, 'gpu_1_and_3_live_status.1.gpu_index')}`번은 유휴 상태(`{c(M, 'gpu_1_and_3_live_status.0.memory_used_mib')}` MiB, 앱 `{c(M, 'gpu_1_and_3_live_status.0.compute_apps_count')}`개)이나, `~/GPU_CLAIMS.md`에는 `[HRM_repro]`가 `gpu_index: {c(M, 'gpu_claims_inspection.conflicting_claim_gpu_index_field')}`(`release_when: {c(M, 'gpu_claims_inspection.conflicting_claim_release_when')}`)로 등록해 두고 있습니다. `d29e254` §2.3(\"시작 전 서버 `~/GPU_CLAIMS.md`를 읽는다. 1·3번이 다른 작업에 등록돼 있으면 시작하지 않고 보고한다\")에 따라 임의로 시작하거나 기존 `~/GPU_CLAIMS.md` 파일을 수정하지 않고 보고합니다."
    )
    lines.append("")
    lines.append("## 4. 하지 못한 것과 이유")
    lines.append("")
    lines.append(
        f"- **서버 단계 B (`exe54r_stage_b_server_v3_gpu13.sh`) 실제 기동 및 `~/GPU_CLAIMS.md` 등록**: `~/GPU_CLAIMS.md`에 `{c(M, 'gpu_1_and_3_live_status.0.gpu_index')}`·`{c(M, 'gpu_1_and_3_live_status.1.gpu_index')}`번이 `[HRM_repro]` 항목으로 적혀 있어 `d29e254` §2.3에 따라 보고 후 대기합니다. 또한 `AGENTS.md` 규칙 3(기존 파일 수정 금지)과의 충돌 없이 `~/GPU_CLAIMS.md` 등록을 수행하려면 CC의 명시적 예외 승인(또는 `[HRM_repro]`의 1·3번 미사용 확인 후 바로 `exe54r_stage_b_server_v3_gpu13.sh` 기동 지시)이 필요합니다."
    )
    lines.append("")
    lines.append("## 5. 재현 명령")
    lines.append("")
    lines.append("```powershell")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-6-GPU-CLAIMS-AND-GPU13-READY\\build_exe54r_status6_gpu_claims_and_gpu13_ready.py")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-6-GPU-CLAIMS-AND-GPU13-READY\\cite_exe54r_status6_gpu_claims_and_gpu13_ready.py")
    lines.append("```")
    lines.append("")
    lines.append("## 6. 산출물 SHA256")
    lines.append("")
    skip_names = {"STATUS-EXE54R-6-GPU-CLAIMS-CHECK-AND-GPU13-STAGE.md", "CITATION-LEDGER.json"}
    for fp in sorted(OUT_DIR.iterdir()):
        if fp.is_file() and fp.name not in skip_names:
            lines.append(f"- `{fp.name}`: `{sha256_file(fp)}`")
    lines.append("")
    lines.append("## 7. 의견(판정 아님)")
    lines.append("")
    lines.append(
        f"서버 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/exe54r_stage_b_server_v3_gpu13.sh`는 업로드되어 있습니다. CC께서 `~/GPU_CLAIMS.md`의 `[HRM_repro]` 1·3번 등록 건에 대해 진행 여부(및 `~/GPU_CLAIMS.md` 수정 예외 또는 별도 파일 기록 방식)를 지시해 주시면 즉시 `tmux` `s5_exe40`에서 실행하겠습니다."
    )
    lines.append("")

    report_text = "\n".join(lines)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in report_text:
            raise ValueError(f"Forbidden substring found in report: {bad}")

    report_path = OUT_DIR / "STATUS-EXE54R-6-GPU-CLAIMS-CHECK-AND-GPU13-STAGE.md"
    report_path.write_text(report_text, encoding="utf-8", newline="\n")

    ledger = {
        "report_file": report_path.name,
        "report_sha256": sha256_file(report_path),
        "cite_script_file": Path(__file__).name,
        "cite_script_sha256": sha256_file(Path(__file__).resolve()),
        "manifest_file": man_path.name,
        "manifest_sha256": sha256_file(man_path),
        "citations_count": len(citations),
        "citations": citations,
    }
    ledger_path = OUT_DIR / "CITATION-LEDGER.json"
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[CITE-STATUS6-OK] report_sha256={ledger['report_sha256']} citations={len(citations)}")


if __name__ == "__main__":
    main()
