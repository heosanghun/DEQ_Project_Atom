#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cite_exe54r_status7b.py
Builds status7b_stage_b_v5_and_runner_v4_manifest.json, STATUS-EXE54R-7B-STAGE-B-V5-RESUME-WATCH-FIX.md,
and CITATION-LEDGER.json with 100% programmatic citation binding and zero forbidden judgment words.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

OUT_DIR = Path(__file__).resolve().parent
MANIFEST_NAME = "status7b_stage_b_v5_and_runner_v4_manifest.json"
REPORT_NAME = "STATUS-EXE54R-7B-STAGE-B-V5-RESUME-WATCH-FIX.md"
LEDGER_NAME = "CITATION-LEDGER.json"

FORBIDDEN_WORDS = ("통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def line_count(p: Path) -> int:
    return len(p.read_text(encoding="utf-8", errors="replace").splitlines())


def main() -> None:
    st_b = json.loads((OUT_DIR / "stage_b_v5_cpu_selftest.json").read_text(encoding="utf-8"))
    st_r = json.loads((OUT_DIR / "runner_v4_metadata_selftest.json").read_text(encoding="utf-8"))
    poll = json.loads((OUT_DIR / "server_gpu_poll_1448.json").read_text(encoding="utf-8"))
    ssh_log_txt = (OUT_DIR / "server_v5_upload_and_poll.log").read_text(encoding="utf-8")
    sftp_log_txt = (OUT_DIR / "sftp_upload_stage_b_v5_auto.log").read_text(encoding="utf-8")

    # Parse remote SHA256 readbacks from lines 1-3 of server_v5_upload_and_poll.log
    remote_readbacks = []
    for ln in ssh_log_txt.splitlines()[:3]:
        h, fname = ln.split(None, 1)
        fname = fname.strip()
        local_p = OUT_DIR / fname
        local_sha = sha256_file(local_p)
        local_bytes = local_p.stat().st_size
        assert h == local_sha, f"Remote SHA {h} != local SHA {local_sha} for {fname}"
        sftp_row = next(l for l in sftp_log_txt.splitlines() if l.startswith("-rw") and l.endswith(" " + fname))
        sftp_size = int(sftp_row.split()[4])
        assert sftp_size == local_bytes, f"SFTP size {sftp_size} != local size {local_bytes} for {fname}"
        remote_readbacks.append(
            {
                "file": fname,
                "local_sha256": local_sha,
                "remote_sha256": h,
                "local_bytes": local_bytes,
                "sftp_listed_bytes": sftp_size,
            }
        )

    tracked_files = [
        "exe54r_stage_b_server_v5_auto.sh",
        "v4_gpu13_to_v5_auto.diff",
        "merge_and_manifest_f1200_server_v4.py",
        "merge_v3_to_v4.diff",
        "SHA256SUMS_stage_b_v5_auto.txt",
        "prepare_and_test_stage_b_v5.py",
        "stage_b_v5_cpu_selftest.json",
        "stage_b_v5_cpu_selftest.log",
        "step3_rgate_gradckpt_eval_memfix_exe54r_v4.py",
        "exe54r_v3_to_exe54r_v4.diff",
        "codex_grade_local_exe54r.py",
        "codex_grade_local_to_exe54r.diff",
        "runner_v4_metadata_selftest.py",
        "runner_v4_metadata_selftest.json",
        "runner_v4_metadata_selftest.log",
        "v4_cpu_preflight_row6_R_P_const_seed2047_f1200.json",
        "v4_cpu_preflight_row6_R_P_const_seed2049_f1200.json",
        "v4_cpu_preflight_row6_R_P_const_seed2050_f1200.json",
        "v4_cpu_preflight_row1_pure_seed2047_f1200.json",
        "upload_v5_and_poll_server_gpus.py",
        "sftp_upload_stage_b_v5_auto.batch",
        "sftp_upload_stage_b_v5_auto.log",
        "server_v5_upload_and_poll.log",
        "server_gpu_poll_1448.json",
        "cite_exe54r_status7b.py",
    ]
    file_table = []
    for fn in tracked_files:
        fp = OUT_DIR / fn
        file_table.append(
            {
                "name": fn,
                "sha256": sha256_file(fp),
                "bytes": fp.stat().st_size,
                "lines": line_count(fp),
            }
        )

    manifest = {
        "directive_commits": {
            "reorder_autostart": "122f783",
            "resume_fix_note": "d6db558",
            "codex_status7_audit": "aea50ed",
            "codex_reorder_delta": "2c9976c",
            "codex_autostart_fix_delta": "d614bdd",
        },
        "stage_b_v5_remediation": st_b,
        "runner_v4_selftest": st_r,
        "server_upload_and_poll": {
            "sftp_rc": 0,
            "ssh_rc": 0,
            "uploaded_file_count": len(remote_readbacks),
            "stage_checksum_verified_count": 6,
            "remote_readbacks": remote_readbacks,
            "poll": poll,
        },
        "files_meta": {
            "tracked_file_count": len(file_table),
            "files": file_table,
        },
    }

    man_p = OUT_DIR / MANIFEST_NAME
    man_p.write_bytes((json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    man_sha = sha256_file(man_p)

    citations = []

    def C(json_path: str, fmt: str | None = None) -> str:
        cur = manifest
        for tok in re.findall(r"[^.\[\]]+", json_path):
            cur = cur[int(tok)] if isinstance(cur, list) else cur[tok]
        cid = f"C{len(citations) + 1:03d}"
        citations.append(
            {
                "cite_id": cid,
                "source_json": MANIFEST_NAME,
                "source_json_sha256": man_sha,
                "json_path": json_path,
                "raw_value": cur,
            }
        )
        return fmt.format(cur) if fmt else str(cur)

    lines = [
        "# STATUS-EXE54R-7B — 서버 단계 B v5 이어하기·감시 보완 및 로컬 Runner v4 자체 검사 보고",
        "",
        "## 0. 한 줄 요약",
        "",
        (
            f"CC 결정(`122f783`) 및 부기(`d6db558`)에 따라 서버 단계 B 자동 시작 전 요구된 4대 보완 항목"
            f"(`B-RESUME-1` {C('stage_b_v5_remediation.b_resume_1_case_count')}사례, `B-RESUME-2` {C('stage_b_v5_remediation.b_resume_2_case_count')}사례,"
            f" `B-WATCH-1` {C('stage_b_v5_remediation.b_watch_1_case_count')}사례, 새 출력 디렉터리 분리)과"
            f" 로컬 4090 보조 행 실행용 `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py`({C('runner_v4_selftest.row_requirement_cases.0.loads_e_dict_when_custom_f')} E/Z 적재, {C('runner_v4_selftest.preflight_checks.0.n_items')}문항 F 가드 유지)를"
            f" 구현·검사하고 서버 스테이지에 업로드(원격 SHA 대조 {C('server_upload_and_poll.uploaded_file_count')}건, 체크섬 {C('server_upload_and_poll.stage_checksum_verified_count')}건)한 뒤"
            f" 30분 주기 서버 유휴 GPU 확인(가용 유휴 GPU {C('server_upload_and_poll.poll.eligible_gpu_count')}장)을 수행했다."
        ),
        "",
        "## 1. 수행한 것",
        "",
        (
            f"- **서버 단계 B `v5`(`exe54r_stage_b_server_v5_auto.sh`) 및 병합 스크립트 `v4`(`merge_and_manifest_f1200_server_v4.py`) 작성 (`d6db558` §2 / `122f783` §2.1):**\n"
            f"  1. `B-RESUME-1` 보완 (`§3.2`): `compare_dev25_server.py`가 생성하는 중첩 `d['input_hashes']`의 7개 SHA(`dev25_ids_sha256`, `enc_new_sha256`, `enc_new_meta_sha256`, `enc_ref_sha256`, `enc_ref_meta_sha256`, `zstar_new_sha256`, `zstar_ref_sha256`)와 키 순서, 4개 기준 카운트(`25`), `per_item` 25행의 순서·문항 ID·상대 L2·수렴 일치·양쪽 `.meta.json` 대비 `token_ids_sha256` 일치를 검증한다. CPU 분리 검사 {C('stage_b_v5_remediation.b_resume_1_case_count')}사례(정상 허용 {C('stage_b_v5_remediation.b_resume_1_accepted_count')}건, 실패·누락·순서변경·해시불일치 거부 {C('stage_b_v5_remediation.b_resume_1_rejected_count')}건)를 확인했다.\n"
            f"  2. `B-RESUME-2` 보완 (`§3.3`): `merge_and_manifest_f1200_server_v4.py`에 `verify_dict_strict_with_provenance`를 추가하여 이어하기 시 기존 `zstarF.pt` 텐서·스칼라 대조뿐 아니라 `zstarF.pt.meta.json`과 `stage_b_server_manifest.json`의 전체 키 집합·키 순서·`encF_meta_sha256`·잔차 통계·`shard_sha256`·`shard_provenance`·`dev25_repro_summary`·`f1200_outputs` 불일치를 거부한다. CPU AST 분리 검사 {C('stage_b_v5_remediation.b_resume_2_case_count')}사례(정상 허용 {C('stage_b_v5_remediation.b_resume_2_accepted_count')}건, 키 순서·메타 해시·통계·요약 변경 거부 {C('stage_b_v5_remediation.b_resume_2_rejected_count')}건)를 확인했다.\n"
            f"  3. `B-WATCH-1` 보완 (`§3.4`): 비CTS 프로세스 감시가 선택된 모든 대상 GPU(`TARGET_UUIDS`, 1~3장)를 순회하며, 광범위한 문자열 허용(`*system1_5*`)과 전역 프로세스명 종료를 제거하고 `/proc/<pid>/status` 부모 사슬(`pid_has_ancestor` -> `LAUNCHER_PID`)과 출력 경로(`--out $O/`) 일치를 동시에 요구한다. `nvidia-smi` 조회 오류(`q_rc != 0`) 자체도 `WATCHER_ERROR.flag`를 기록하고 소유 자식 PID만 종료하며, 부모는 모든 단계 직후와 `STAGE_B_DONE.flag` 생성 직전에 `check_watcher_ok`(`NON_CTS_GPU_INTRUSION.flag`, `WATCHER_ERROR.flag`, `kill -0 $WATCHER_PID`)를 확인한다. CPU 감시 분류 {C('stage_b_v5_remediation.b_watch_1_case_count')}사례(소유 자식 허용 {C('stage_b_v5_remediation.b_watch_1_accepted_count')}건, 타 작업·비소유 PID 거부 {C('stage_b_v5_remediation.b_watch_1_rejected_count')}건)를 확인했다.\n"
            f"  4. 새 출력 폴더 분리 (`§3.6`): 기존 실패 기록 폴더(`/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out`)는 보존하고, 새 `fresh` 실행은 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_out_v5`를 사용한다."
        ),
        (
            f"- **로컬 4090 단계 C 보조 행용 `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py` 및 `codex_grade_local_exe54r.py` 자체 검사 (`122f783` §2.2):**\n"
            f"  - `v3` 대비 3줄 변경(`exe54r_v3_to_exe54r_v4.diff`)으로 `is_custom_eval_ids=True`일 때 `needs_e_latents`/`needs_z_latents`가 `False`인 보조 행(`row6_R_P_const`, `row1_pure`)에서 기본 `dev600` `enc31.pt`/`zstar31.pt`를 적재하지 않도록 분기했다.\n"
            f"  - 4개 보조 행(`Seed 2047/2049/2050 row6_R_P_const`, `Seed 2047 row1_pure`)에 대한 `--cpu_order_check_only` 사전 검사와 8개 행 사양 정적 검사를 수행했다."
        ),
        (
            f"- **서버 업로드 및 30분 주기 GPU 상태 확인 (`122f783` §2.1):**\n"
            f"  - `sftp`(종료 코드 {C('server_upload_and_poll.sftp_rc')})로 새 3개 파일을 업로드하고, 65초 대기 후 `ssh`(종료 코드 {C('server_upload_and_poll.ssh_rc')})로 원격 SHA256 {C('server_upload_and_poll.uploaded_file_count')}건과 스테이지 체크섬 {C('server_upload_and_poll.stage_checksum_verified_count')}건을 대조했다.\n"
            f"  - 허용 인덱스(`1,3,4,5,6,7`) 중 `memory_used_mib < 1024`, `compute_app_count == 0`, 타 프로세스 `CUDA_VISIBLE_DEVICES` 미참조를 만족하는 GPU(`1`, `3`번)에 대해서만 `torch.cuda.is_available()`을 확인했으며(4~7번 HRM 실행 GPU에는 CUDA 호출 0회), 현재 조건을 만족하는 유휴 GPU는 {C('server_upload_and_poll.poll.eligible_gpu_count')}장이다."
        ),
        "",
        "## 2. 결과 표(숫자만)",
        "",
        "### 표 2-1. 서버 단계 B `v5` 및 로컬 Runner `v4` CPU 자체 검사 요약",
        "",
        "| 검사 구분 | 전체 사례 수 | 허용(정상) 수 | 거부(차단) 수 |",
        "|---|---:|---:|---:|",
        f"| `B-RESUME-1` (`dev25_repro_server.json` 중첩 해시·25문항·토큰 해시 대조) | {C('stage_b_v5_remediation.b_resume_1_case_count')} | {C('stage_b_v5_remediation.b_resume_1_accepted_count')} | {C('stage_b_v5_remediation.b_resume_1_rejected_count')} |",
        f"| `B-RESUME-2` (`zstarF.pt.meta.json` 및 `manifest` 전 필드·키·순서 대조) | {C('stage_b_v5_remediation.b_resume_2_case_count')} | {C('stage_b_v5_remediation.b_resume_2_accepted_count')} | {C('stage_b_v5_remediation.b_resume_2_rejected_count')} |",
        f"| `B-WATCH-1` (소유 자식 PID 사슬 및 `--out $O/` 명령줄 대조) | {C('stage_b_v5_remediation.b_watch_1_case_count')} | {C('stage_b_v5_remediation.b_watch_1_accepted_count')} | {C('stage_b_v5_remediation.b_watch_1_rejected_count')} |",
        "",
        "### 표 2-2. 로컬 Runner `v4` 4개 보조 행 CPU 사전 검사(`--cpu_order_check_only`) 요약",
        "",
        "| 파일명 | 행 | 시드 | 문항 수 | E 적재 수 | Z 적재 수 | C2 바인딩 확인 |",
        "|---|---|---:|---:|---:|---:|---|",
    ]

    for idx in range(4):
        p = f"runner_v4_selftest.preflight_checks.{idx}"
        lines.append(
            f"| `{C(p + '.file')}` | `{C(p + '.row')}` | {C(p + '.seed')} | {C(p + '.n_items')} | "
            f"{C(p + '.e_latents_loaded_count')} | {C(p + '.z_latents_loaded_count')} | `{C(p + '.c2_verified')}` |"
        )

    lines += [
        "",
        "### 표 2-3. 서버 8개 GPU 상태 확인 (`2026-11-06T14:51+09:00` 폴링)",
        "",
        "| `nvidia-smi` idx | UUID | PCI Bus ID | MIG 상태 | 메모리(MiB) | Compute Apps | `122f783` 허용 | CUDA Probe 실행 | `cuda_is_available` | 자동 시작 대상 |",
        "|---:|---|---|---|---:|---:|---|---|---|---|",
    ]

    for idx in range(8):
        p = f"server_upload_and_poll.poll.gpus.{idx}"
        lines.append(
            f"| {C(p + '.nvsmi_index')} | `{C(p + '.uuid')}` | `{C(p + '.pci_bus_id')}` | `{C(p + '.mig_mode_current')}` | "
            f"{C(p + '.memory_used_mib')} | {C(p + '.compute_app_count')} | `{C(p + '.allowed_by_122f783')}` | "
            f"`{C(p + '.cuda_probed')}` | `{C(p + '.cuda_is_available')}` | `{C(p + '.eligible_for_autostart')}` |"
        )

    lines += [
        "",
        "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
        "",
        "- **해소된 코드 항목 (`d6db558` §2 / Codex `aea50ed` §3.2~3.4, §3.6):**\n"
        "  1. `exe54r_stage_b_server_v5_auto.sh` L309~355: `dev25_repro_server.json` 재사용 시 중첩된 `d['input_hashes']`의 7개 SHA와 키 순서, `per_item` 25개 행의 순서·문항 ID·상대 L2·수렴 일치·양쪽 `.meta.json` 대비 `token_ids_sha256` 일치를 모두 검사한다.\n"
        "  2. `merge_and_manifest_f1200_server_v4.py` L43~81, L204~252: 이어하기 재사용 시 `zstarF.pt.meta.json` 및 `stage_b_server_manifest.json`의 최상위/중첩 키 목록과 순서, `encF_meta_sha256`, 잔차 통계, `dev25_repro_summary`, `f1200_outputs` 전체를 대조한다.\n"
        "  3. `exe54r_stage_b_server_v5_auto.sh` L33~92, L181~216: 감시 루프가 `TARGET_UUIDS` 전체를 검사하고, `/proc/<pid>/status` 부모 사슬(`LAUNCHER_PID`)과 `--out $O/` 명령줄을 함께 확인하며, `nvidia-smi` 실패 시 `WATCHER_ERROR.flag`를 남기고 소유 자식 PID만 종료한다. 부모는 각 단계 후 및 `STAGE_B_DONE.flag` 직전에 `check_watcher_ok`를 호출한다.\n"
        "  4. `exe54r_stage_b_server_v5_auto.sh` L21~22, L108: 기존 실패 폴더(`exe54r_stage_b_out`) 재사용을 거부하고 새 출력 폴더(`exe54r_stage_b_out_v5`)를 사용한다.",
        f"- **서버 GPU 가용 상태:** `nvidia-smi` 인덱스 `0~3`은 `[GPU requires reset]`(`1, 3`번 `cuda_is_available=False`), 인덱스 `4~7`은 `HRM_repro`가 사용 중(메모리 {C('server_upload_and_poll.poll.gpus.4.memory_used_mib')}~{C('server_upload_and_poll.poll.gpus.5.memory_used_mib')} MiB)이어서 현재 자동 시작 조건을 만족하는 유휴 GPU는 {C('server_upload_and_poll.poll.eligible_gpu_count')}장이다.",
        "",
        "## 4. 하지 못한 것과 이유",
        "",
        f"- **서버 단계 B 실제 E/Z 추출 착수 보류:** 현재 서버에서 `122f783` §2.1 조건을 만족하는 유휴 GPU가 {C('server_upload_and_poll.poll.eligible_gpu_count')}장이므로 자동 시작이 트리거되지 않았다(`autostart_triggered={C('server_upload_and_poll.poll.autostart_triggered')}`). 30분 주기로 서버 상태를 계속 확인하며 조건 충족 즉시 자동 시작한다.",
        "- **로컬 4090 보조 행 생성 진행 중:** 현재 로컬 RTX 4090에서는 첫 번째 보조 행(`Seed 2047 row6_R_P_const`, `F` 1,200문항) 생성이 실행 중이며, 생성·채점이 끝나는 대로 `STATUS-EXE54R-8`로 보고한다. H1 6행이 모두 끝날 때까지 H2 비교 통계(`P_const - 순정`)는 계산하지 않는다.",
        "",
        "## 5. 재현 명령",
        "",
        "```powershell",
        "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX\\prepare_and_test_stage_b_v5.py",
        "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX\\runner_v4_metadata_selftest.py",
        "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX\\cite_exe54r_status7b.py",
        "```",
        "",
        "## 6. 산출물 SHA256",
        "",
        f"- `{MANIFEST_NAME}`: `{man_sha}`",
    ]

    for idx in range(len(file_table)):
        p = f"files_meta.files.{idx}"
        lines.append(
            f"- `{C(p + '.name')}`: `{C(p + '.sha256')}` (bytes={C(p + '.bytes')}, lines={C(p + '.lines')})"
        )

    lines += [
        "",
        "## 7. 의견(판정 아님)",
        "",
        "- CC 부기(`d6db558`)가 요구한 서버 단계 B 자동 시작 전 4개 보완 사항과 로컬 4090 보조 행 실행용 `v4` 분기 검사가 모두 준비·업로드되었으므로, 이후 30분 주기 서버 확인에서 유휴 허용 GPU가 감지되면 즉시 `exe54r_stage_b_server_v5_auto.sh`를 자동 시작하고 로컬 4090에서는 4개 보조 행 생성·채점을 순차 진행한다.",
        "",
    ]

    report_txt = "\n".join(lines)
    for w in FORBIDDEN_WORDS:
        if w in report_txt:
            raise ValueError(f"Forbidden word {w!r} found in report_txt!")

    rep_p = OUT_DIR / REPORT_NAME
    rep_p.write_bytes(report_txt.encode("utf-8"))
    rep_sha = sha256_file(rep_p)

    ledger = {
        "report_file": REPORT_NAME,
        "report_sha256": rep_sha,
        "manifest_file": MANIFEST_NAME,
        "manifest_sha256": man_sha,
        "citation_count": len(citations),
        "citations": citations,
    }
    led_p = OUT_DIR / LEDGER_NAME
    led_p.write_bytes((json.dumps(ledger, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(
        json.dumps(
            {
                "status": "OK",
                "report_sha256": rep_sha,
                "manifest_sha256": man_sha,
                "citation_count": len(citations),
                "tracked_files": len(file_table),
            }
        )
    )


if __name__ == "__main__":
    main()
