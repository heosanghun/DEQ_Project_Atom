#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-7F report, CITATION-LEDGER.json, and SHA256SUMS.txt (CC 6d0d840, b84c0b12, Codex 2ec2006 / 53fbdcf)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX")
STATUS7E_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP")
STATUS5_STAGE = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25\server_stage")
STATUS1_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT")
ENC21_DIR = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc21")
AGENTS_MD = Path(r"D:\AI\cts\AGENTS.md")
EXE54R_MD = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md")
CC_DECISION_NO_SERVER_REORDER = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md"
)
CC_DECISION_COOPERATIVE_STOP = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md"
)
CC_NOTE_V8_LIFECYCLE = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\NOTE-CC-EXE54R-V8-LIFECYCLE-20261106.md"
)
CODEX_AUDIT_7E = Path(r"D:\AI\CTS_file\OUTBOX\20261106-EXE54R-STATUS7E-DELTA\REPLY-CC-AG.md")
CODEX_AUDIT_CC_V8_LIFECYCLE = Path(r"D:\AI\CTS_file\OUTBOX\20261106-EXE54R-CC-V8-LIFECYCLE-DELTA\REPLY-CC-AG.md")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    path.write_bytes(b)


def main() -> None:
    selftest = json.loads((OUT_DIR / "stage_b_v8_r3_selftest.json").read_text(encoding="utf-8"))
    poll = json.loads((OUT_DIR / "server_stage_b_v8_r3_upload_and_gpu_poll.json").read_text(encoding="utf-8"))
    exec_meta = json.loads((OUT_DIR / "upload_v8_r3_and_poll_exec_meta.json").read_text(encoding="utf-8"))

    v8_r3_sh_p = OUT_DIR / "exe54r_stage_b_server_v8_r3_auto.sh"
    enc_v3_r2_p = OUT_DIR / "enc31_latents_exe54r_v3_r2.py"
    g2v13_v3_p = OUT_DIR / "g2v13_enc_zstar_run_r3_exe54r_v3.py"

    file_stats = {
        "v8_r3_sh_lines": len(v8_r3_sh_p.read_text(encoding="utf-8").splitlines()),
        "v8_r3_sh_bytes": v8_r3_sh_p.stat().st_size,
        "enc_v3_r2_lines": len(enc_v3_r2_p.read_text(encoding="utf-8").splitlines()),
        "enc_v3_r2_bytes": enc_v3_r2_p.stat().st_size,
        "g2v13_v3_lines": len(g2v13_v3_p.read_text(encoding="utf-8").splitlines()),
        "g2v13_v3_bytes": g2v13_v3_p.stat().st_size,
    }

    manifest = {
        "directive": "EXE-261106-54R",
        "phase": "STATUS-EXE54R-7F-V8R3-PID-WATCH-EPART-FIX",
        "cc_decision_no_server_reorder_commit": "122f7836359d32e90aa37c43a20d58124932c3af",
        "cc_decision_cooperative_stop_commit": "b84c0b121e7e864f131b915dc15b948935c1a794",
        "ag_status7e_commit": "29e12979e6d27df90ee28cb86091de2031d566e9",
        "codex_audit_7e_commit": "2ec200699be875dfc7d146ed34f369c7fa3bb0de",
        "cc_note_v8_lifecycle_commit": "6d0d8405993882d47757491e7308874cb91c5b43",
        "codex_audit_cc_v8_lifecycle_commit": "53fbdcfa2449d7375c65018735d7a0b5005db406",
        "file_stats": file_stats,
        "hashes": {
            "agents_md_sha256": sha256_file(AGENTS_MD),
            "exe54r_md_sha256": sha256_file(EXE54R_MD),
            "cc_decision_no_server_reorder_sha256": sha256_file(CC_DECISION_NO_SERVER_REORDER),
            "cc_decision_cooperative_stop_sha256": sha256_file(CC_DECISION_COOPERATIVE_STOP),
            "cc_note_v8_lifecycle_sha256": sha256_file(CC_NOTE_V8_LIFECYCLE),
            "codex_audit_7e_sha256": sha256_file(CODEX_AUDIT_7E),
            "codex_audit_cc_v8_lifecycle_sha256": sha256_file(CODEX_AUDIT_CC_V8_LIFECYCLE),
            "f_ids_json_sha256": sha256_file(STATUS1_DIR / "F_ids.json"),
            "enc31_v1_sha256": sha256_file(STATUS5_STAGE / "enc31_latents_exe54r.py"),
            "enc31_v2_sha256": sha256_file(STATUS7E_DIR / "enc31_latents_exe54r_v2.py"),
            "enc31_v3_r2_sha256": sha256_file(enc_v3_r2_p),
            "diff_enc31_v1_to_v3_r2_sha256": sha256_file(OUT_DIR / "enc31_v1_to_v3_r2.diff"),
            "diff_enc31_v2_to_v3_r2_sha256": sha256_file(OUT_DIR / "enc31_v2_to_v3_r2.diff"),
            "g2v13_r3_sha256": sha256_file(ENC21_DIR / "g2v13_enc_zstar_run_r3.py"),
            "g2v13_v2_sha256": sha256_file(STATUS7E_DIR / "g2v13_enc_zstar_run_r3_exe54r_v2.py"),
            "g2v13_v3_sha256": sha256_file(g2v13_v3_p),
            "diff_g2v13_r3_to_v3_sha256": sha256_file(OUT_DIR / "g2v13_r3_to_exe54r_v3.diff"),
            "diff_g2v13_v2_to_v3_sha256": sha256_file(OUT_DIR / "g2v13_v2_to_exe54r_v3.diff"),
            "launcher_v8_auto_sha256": sha256_file(STATUS7E_DIR / "exe54r_stage_b_server_v8_auto.sh"),
            "launcher_v8_r3_auto_sha256": sha256_file(v8_r3_sh_p),
            "diff_v8_to_v8_r3_sha256": sha256_file(OUT_DIR / "v8_auto_to_v8_r3_auto.diff"),
            "stage_sums_v8_r3_sha256": sha256_file(OUT_DIR / "SHA256SUMS_stage_b_v8_r3_auto.txt"),
            "prepare_script_v8_r3_sha256": sha256_file(OUT_DIR / "prepare_and_test_stage_b_v8_r3.py"),
            "selftest_v8_r3_json_sha256": sha256_file(OUT_DIR / "stage_b_v8_r3_selftest.json"),
            "selftest_v8_r3_log_sha256": sha256_file(OUT_DIR / "stage_b_v8_r3_selftest.log"),
            "upload_script_v8_r3_sha256": sha256_file(OUT_DIR / "upload_v8_r3_and_poll_server_gpus.py"),
            "sftp_batch_v8_r3_sha256": sha256_file(OUT_DIR / "sftp_upload_stage_b_v8_r3.batch"),
            "exec_meta_json_sha256": sha256_file(OUT_DIR / "upload_v8_r3_and_poll_exec_meta.json"),
            "poll_json_sha256": sha256_file(OUT_DIR / "server_stage_b_v8_r3_upload_and_gpu_poll.json"),
            "poll_log_sha256": sha256_file(OUT_DIR / "server_stage_b_v8_r3_upload_and_gpu_poll.log"),
        },
        "selftest": selftest,
        "exec_meta": exec_meta,
        "server_poll": poll,
    }
    manifest_p = OUT_DIR / "status7f_stage_b_v8_r3_lifecycle_manifest.json"
    write_lf(manifest_p, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    ledger: list[dict] = []

    def c(json_path: str, val: object, fmt: str | None = None) -> str:
        s = fmt.format(val) if fmt else str(val)
        ledger.append(
            {
                "index": len(ledger) + 1,
                "source_file": "INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/status7f_stage_b_v8_r3_lifecycle_manifest.json",
                "json_path": json_path,
                "value": val,
                "rendered": s,
            }
        )
        return s

    sc = selftest["static_checks"]
    t1 = selftest["tests"]["test1_pid_registration_and_release_gate"]
    t2 = selftest["tests"]["test2_watcher_lifecycle_and_stop_guard"]
    t3 = selftest["tests"]["test3_enc_provenance_positive_and_5_negative"]
    t4 = selftest["tests"]["test4_zstar_provenance_positive_and_5_negative"]
    gpus = poll["gpus"]

    md_lines = [
        "# STATUS-EXE54R-7F — 서버 단계 B `v8` 잔여 3건(런처 PID 즉시 기록, 감시자 사망 시 `STOP`, E·Z 조각 5개 출처 대조) 반영(`v8_r3`)·CPU 정상/거부 시험 및 30분 주기 GPU 폴링 보고",
        "",
        "## 0. 한 줄 요약",
        f"- CC 부기 `6d0d840`([NOTE-CC-EXE54R-V8-LIFECYCLE-20261106.md](file:///D:/AI/CTS_file/INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-EXE54R-V8-LIFECYCLE-20261106.md)) 및 Codex 감사 `2ec2006`·`53fbdcf`에 따라, (1) `nohup \"$PY\" -B ... &` 직후 `$!`를 `pids/<shard>.launcher.pid`에 즉시 기록하고 런처 기록 PID(`*.launcher.pid`)와 파이썬 자기 기록 PID(`*.pid`) 및 파일 무결성을 모두 확인하여 어느 쪽이든 살아 있거나 불완전하면 등록부를 해제하지 않는 [exe54r_stage_b_server_v8_r3_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/exe54r_stage_b_server_v8_r3_auto.sh)(`{c('$.file_stats.v8_r3_sh_lines', file_stats['v8_r3_sh_lines'])}`행, `{c('$.file_stats.v8_r3_sh_bytes', file_stats['v8_r3_sh_bytes'])}` bytes, `0x00` 바이트 `{c('$.server_poll.remote_v8_r3_nul_byte_count', poll['remote_v8_r3_nul_byte_count'])}`개, `kill` `{c('$.selftest.static_checks.kill_command_count', sc['kill_command_count'])}`개), (2) 계산 대기 루프(`wait_compute_pid_with_watcher_check`)에서 매초 감시자(`WATCHER_PID`) 생존을 확인해 사망 시 즉시 `$O/STOP`을 생성하고 실행 고유 `WATCHER_EXIT_${{RUN_INSTANCE_ID}}.flag` 분리 및 `resume` 시 기존 `STOP` 존재 거부(`rc = {c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2c_resume_refuses_existing_stop.rc', t2['case_2c_resume_refuses_existing_stop']['rc'])}`), (3) E([enc31_latents_exe54r_v3_r2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/enc31_latents_exe54r_v3_r2.py))와 Z([g2v13_enc_zstar_run_r3_exe54r_v3.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/g2v13_enc_zstar_run_r3_exe54r_v3.py)) 25문항 조각(`.partNNNN.pt` + `.partNNNN.pt.meta.json`)의 5개 출처 필드(`f_ids_sha256`, `script_sha256`, `model_snapshot_sha256`, `scale_s`, `shard_ids_sha256`) 기록·대조와 항목별 정상/거부 CPU 사례 및 diff를 제출하고 `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 서버 GPU 폴링(가용 허용 GPU `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개)을 기록함.",
        "",
        "## 1. 수행한 것",
        "1. **런처 PID 즉시 기록(`pids/<shard>.launcher.pid`) 및 이중 해제 차단 (`B-PID-REGISTRATION`, CC `6d0d840` L5 & Codex `53fbdcf` L18·L25)**:",
        "   - [exe54r_stage_b_server_v8_r3_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/exe54r_stage_b_server_v8_r3_auto.sh)의 `record_launcher_pid`(`L105-L130`)가 4개 계산 실행 지점(`DEV25_E`, `DEV25_Z`, `F_E`, `F_Z`)에서 `nohup \"$PY\" -B ... &` 직후 `$!`를 `$O/pids/<shard>.launcher.pid`에 JSON(`{\"pid\": ..., \"run_id\": ..., \"shard\": ..., \"source\": \"launcher\"}`)으로 즉시 기록하며, 쓰기 실패 또는 비숫자 PID 시 `$O/STOP`을 기록하고 즉시 실패 종료함.",
        "   - `read_recorded_pids`(`L174-L189`)와 `count_invalid_pid_files`(`L191-L205`), `wait_recorded_pids_and_check`(`L308-L384`)는 `$O/pids/*.launcher.pid`와 `$O/pids/*.pid`를 모두 읽고 `$O/launched_compute_pids.list` 및 셸 배열(`LAUNCHED_COMPUTE_PIDS`, `DEV25_PIDS`, `F_PIDS`, `PIDS_DEV`, `PIDS_F`)과 합집합으로 대조함. 파이썬이 자기 `.pid` 파일을 쓰기 전에 멈추거나 실패해도 `.launcher.pid`로 추적되며, 어느 쪽이든 `/proc/<pid>`에 살아 있거나(`alive_count > 0`) 0바이트·불완전 `.pid`/`.launcher.pid` 파일(`invalid_files > 0`)이 있으면 `STILL_ALIVE_PID.flag`를 남기고 `~/GPU_CLAIMS.md`를 해제하지 않은 채 `rc = 1`을 반환함.",
        f"   - **CPU 정상·거부 사례 (`test1_pid_registration_and_release_gate`)**: (1A) 파이썬이 `.pid`를 쓰기 전 멈추어 `.launcher.pid`만 존재하고 해당 PID가 살아 있을 때 `rc = {c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1a_alive_launcher_pid_only.rc', t1['case_1a_alive_launcher_pid_only']['rc'])}`, 해제 기록 `{c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1a_alive_launcher_pid_only.released_entries', t1['case_1a_alive_launcher_pid_only']['released_entries'])}`건으로 차단됨; (1B) 프로세스는 종료되었으나 0바이트 불완전 `.pid` 파일이 존재할 때 `rc = {c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1b_corrupt_pid_file.rc', t1['case_1b_corrupt_pid_file']['rc'])}`, 해제 기록 `{c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1b_corrupt_pid_file.released_entries', t1['case_1b_corrupt_pid_file']['released_entries'])}`건으로 차단됨; (1C) `.launcher.pid`와 `.pid` 모두 정상이고 프로세스가 종료된 경우 `rc = {c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1c_both_clean_exited.rc', t1['case_1c_both_clean_exited']['rc'])}`, 해제 기록 `{c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1c_both_clean_exited.released_entries', t1['case_1c_both_clean_exited']['released_entries'])}`건.",
        "2. **계산 대기 루프 내 감시자 생존 확인·사망 시 즉시 `STOP`, 실행별 `WATCHER_EXIT` 분리 및 기존 `STOP` 거부 (`B-WATCH-LIFECYCLE`, CC `6d0d840` L6 & Codex `53fbdcf` L19·L27)**:",
        "   - 블로킹 `wait`를 대체한 `wait_compute_pid_with_watcher_check`(`L410-L438`)가 계산 프로세스 생존 동안 1초마다 `[ -d \"$proc_root/$WATCHER_PID\" ]`를 확인하여, 감시자가 사망하면 즉시 `$O/STOP`(및 `$O/WATCHER_ERROR.flag`)을 생성함. 이에 따라 실행 중인 E·Z 샤드는 현재 25문항 조각 저장 직후 `$O/STOP`을 감지하고 `rc = 3`으로 자진 종료함.",
        "   - 감시자 종료 플래그를 실행 고유 파일(`$O/WATCHER_EXIT_${RUN_INSTANCE_ID}.flag`, `L46`)로 분리하여 이전 실행이 남긴 플래그가 새 감시자를 멈추지 않도록 함.",
        "   - `resume` 시작 시(`L441`) `OWNERSHIP_ACQUIRED=1` 및 `trap ... EXIT` 설치 전에 `[ ! -e \"$O/STOP\" ] || fail \"Refusing resume while $O/STOP exists\"`를 검사하여, 기존 `STOP` 파일이 있으면 파일을 건드리지 않고 즉시 거부함.",
        f"   - **CPU 정상·거부 사례 (`test2_watcher_lifecycle_and_stop_guard`)**: (2A) 계산 대기 중 감시자 PID 소멸 시 런처가 즉시 `$O/STOP`(`{t2['case_2a_watcher_death_during_wait']['stop_line']}`)을 생성(`stop_created = {c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2a_watcher_death_during_wait.stop_created', t2['case_2a_watcher_death_during_wait']['stop_created'])}`)하고 계산 자식이 `wait_rc = {c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2a_watcher_death_during_wait.wait_rc', t2['case_2a_watcher_death_during_wait']['wait_rc'])}`으로 종료됨; (2B) 이전 `WATCHER_EXIT.flag`·`WATCHER_EXIT_oldrun.flag`가 새 실행 플래그에 영향을 주지 않음(`prior_flags_ignored = {c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2b_run_scoped_watcher_exit_flag.prior_flags_ignored', t2['case_2b_run_scoped_watcher_exit_flag']['prior_flags_ignored'])}`); (2C) 기존 `$O/STOP`이 있을 때 `resume` 거부 `rc = {c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2c_resume_refuses_existing_stop.rc', t2['case_2c_resume_refuses_existing_stop']['rc'])}`, 기존 `STOP` 보존 `stop_preserved = {c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2c_resume_refuses_existing_stop.stop_preserved', t2['case_2c_resume_refuses_existing_stop']['stop_preserved'])}`).",
        "3. **E·Z 25문항 조각(`.partNNNN.pt`) 5개 출처 필드 기록 및 `resume` 재사용 전 전수 대조 (`B-E-PART-BINDING`, CC `6d0d840` L7 & Codex `53fbdcf` L20·L29)**:",
        f"   - E([enc31_latents_exe54r_v3_r2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/enc31_latents_exe54r_v3_r2.py), `{c('$.file_stats.enc_v3_r2_lines', file_stats['enc_v3_r2_lines'])}`행, diff: [enc31_v2_to_v3_r2.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/enc31_v2_to_v3_r2.diff))와 Z([g2v13_enc_zstar_run_r3_exe54r_v3.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/g2v13_enc_zstar_run_r3_exe54r_v3.py), `{c('$.file_stats.g2v13_v3_lines', file_stats['g2v13_v3_lines'])}`행, diff: [g2v13_v2_to_exe54r_v3.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/g2v13_v2_to_exe54r_v3.diff)) 모두 25문항 조각 저장 시 `<out>.partNNNN.pt.meta.json`(E는 `.partNNNN.pt` 내부 dict에도 동시 저장)에 CC가 지정한 5개 출처 필드(`f_ids_sha256`, `script_sha256`, `model_snapshot_sha256`, `scale_s`, `shard_ids_sha256`)와 `helper_sha256`, `data_sha256`, `layer`/`max_nfe`/`enc_sha256`을 기록함.",
        "   - `resume` 시 읽을 수 있는 모든 `.partNNNN.pt` 조각에 대해 `.meta.json` 존재 및 위 출처 필드 전수를 현재 실행 입력값과 대조하여 하나라도 다르면 `ValueError`를 발생시켜 즉시 거부(`rc = 1`)함.",
        f"   - **CPU 정상·거부 사례 (`test3_enc_provenance_positive_and_5_negative` & `test4_zstar_provenance_positive_and_5_negative`)**: E와 Z 모두 `STOP`에 의해 첫 `{c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.part0_items', t3['part0_items'])}`문항 조각 저장 후 `rc = {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.stop_chunk0_rc', t3['stop_chunk0_rc'])} / {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.stop_chunk0_rc', t4['stop_chunk0_rc'])}`으로 종료된 뒤, (정상 사례) 5개 출처 필드가 일치할 때는 `rc = {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.positive_resume_rc', t3['positive_resume_rc'])} / {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.positive_resume_rc', t4['positive_resume_rc'])}`으로 총 `{c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.positive_resume_items', t3['positive_resume_items'])} / {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.positive_resume_items', t4['positive_resume_items'])}`문항을 이어받아 무중단 실행과의 최대 절대 오차 `{c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.positive_resume_max_abs_diff', t3['positive_resume_max_abs_diff'], '{:.1f}')} / {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.positive_resume_max_abs_diff', t4['positive_resume_max_abs_diff'], '{:.1f}')}`을 보였고, (거부 사례 5×2 = 10건) `f_ids_sha256`, `script_sha256`, `model_snapshot_sha256`, `scale_s`, `shard_ids_sha256` 중 어느 하나라도 변조되면 E·Z 모두 `rc = {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.negative_rejection_cases.f_ids_sha256.rc', t3['negative_rejection_cases']['f_ids_sha256']['rc'])}`로 즉시 거부함을 확인함.",
        f"4. **서버 스테이징 업로드 및 `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 30분 주기 GPU 폴링**:",
        f"   - `enc31_latents_exe54r_v3_r2.py`, `g2v13_enc_zstar_run_r3_exe54r_v3.py`, `exe54r_stage_b_server_v8_r3_auto.sh`, `SHA256SUMS_stage_b_v8_r3_auto.txt`를 서버에 업로드(`sftp_rc = {c('$.exec_meta.sftp_rc', exec_meta['sftp_rc'])}`)하고 62초 대기 후 단일 SSH 호출(`ssh_rc = {c('$.exec_meta.ssh_rc', exec_meta['ssh_rc'])}`)로 원격 `sha256sum -c`, `bash -n`, 원격 `0x00` 바이트 `{c('$.server_poll.remote_v8_r3_nul_byte_count', poll['remote_v8_r3_nul_byte_count'])}`개 및 `kill` `{c('$.server_poll.remote_v8_r3_kill_token_count', poll['remote_v8_r3_kill_token_count'])}`개 확인과 GPU 폴링을 수행함.",
        f"   - 허용 GPU `1, 3`은 메모리 `{c('$.server_poll.gpus[1].mem_used_mib', gpus[1]['mem_used_mib'])}` MiB, 숫자 PID `{c('$.server_poll.gpus[1].numeric_compute_pids_count', gpus[1]['numeric_compute_pids_count'])}`개(`unavailable_NA`)로 CUDA 프로브가 실행되었고(`cuda_probe_rc = {c('$.server_poll.gpus[1].cuda_probe_rc', gpus[1]['cuda_probe_rc'])}`, `cuda_is_available = {c('$.server_poll.gpus[1].cuda_is_available', gpus[1]['cuda_is_available'])}`), 허용 GPU `4, 5, 6, 7`은 외부 작업이 점유 중이어서 가용 허용 GPU는 `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개(`autostart_triggered = {c('$.server_poll.autostart_triggered', poll['autostart_triggered'])}`)였음.",
        "",
        "## 2. 결과 표(숫자만)",
        "",
        "### 2.1 `v8_r3` 수명주기·출처 대조 CPU 정상/거부 시험표 (`stage_b_v8_r3_selftest.json`)",
        "| 시험 구분 | 세부 사례 | 종료 코드 (`rc`) | 핵심 측정값 |",
        "|---|---|---:|---|",
        f"| `static_checks` | `kill`/`pkill` 토큰 수 / 신호 플래그 수 / 직접 `nohup \"$PY\" -B` 수 | `0` | `{c('$.selftest.static_checks.kill_command_count', sc['kill_command_count'])}` / `{c('$.selftest.static_checks.signal_flag_count', sc['signal_flag_count'])}` / `{c('$.selftest.static_checks.nohup_direct_launch_count', sc['nohup_direct_launch_count'])}` |",
        f"| `test1` (`§3.1` PID 등록) | `1A`: 파이썬 `.pid` 미생성 + `.launcher.pid` 생존 시 해제 차단 | `{c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1a_alive_launcher_pid_only.rc', t1['case_1a_alive_launcher_pid_only']['rc'])}` | `launcher_pid_file_exists = {c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1a_alive_launcher_pid_only.launcher_pid_file_exists', t1['case_1a_alive_launcher_pid_only']['launcher_pid_file_exists'])}`, `released_entries = {c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1a_alive_launcher_pid_only.released_entries', t1['case_1a_alive_launcher_pid_only']['released_entries'])}` |",
        f"| `test1` (`§3.1` PID 등록) | `1B`: 불완전(0바이트) `.pid` 파일 존재 시 해제 차단 | `{c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1b_corrupt_pid_file.rc', t1['case_1b_corrupt_pid_file']['rc'])}` | `released_entries = {c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1b_corrupt_pid_file.released_entries', t1['case_1b_corrupt_pid_file']['released_entries'])}` |",
        f"| `test1` (`§3.1` PID 등록) | `1C`: `.launcher.pid` + `.pid` 정상 및 `/proc` 소멸 후 해제 | `{c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1c_both_clean_exited.rc', t1['case_1c_both_clean_exited']['rc'])}` | `released_entries = {c('$.selftest.tests.test1_pid_registration_and_release_gate.case_1c_both_clean_exited.released_entries', t1['case_1c_both_clean_exited']['released_entries'])}` |",
        f"| `test2` (`§3.2` 감시자) | `2A`: 계산 대기 중 감시자 사망 → 즉시 `STOP` 생성 및 샤드 중단 | `{c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2a_watcher_death_during_wait.wait_rc', t2['case_2a_watcher_death_during_wait']['wait_rc'])}` | `stop_created = {c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2a_watcher_death_during_wait.stop_created', t2['case_2a_watcher_death_during_wait']['stop_created'])}` |",
        f"| `test2` (`§3.2` 감시자) | `2B`: 실행별 `WATCHER_EXIT_${{RUN_INSTANCE_ID}}.flag` 분리 | `0` | `prior_flags_ignored = {c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2b_run_scoped_watcher_exit_flag.prior_flags_ignored', t2['case_2b_run_scoped_watcher_exit_flag']['prior_flags_ignored'])}` |",
        f"| `test2` (`§3.2` 감시자) | `2C`: `resume` 시작 시 기존 `$O/STOP` 존재 거부 및 보존 | `{c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2c_resume_refuses_existing_stop.rc', t2['case_2c_resume_refuses_existing_stop']['rc'])}` | `stop_preserved = {c('$.selftest.tests.test2_watcher_lifecycle_and_stop_guard.case_2c_resume_refuses_existing_stop.stop_preserved', t2['case_2c_resume_refuses_existing_stop']['stop_preserved'])}` |",
        f"| `test3` (`§3.3` E 조각) | 정상 사례: 25문항 조각(`rc = {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.stop_chunk0_rc', t3['stop_chunk0_rc'])}`) → 5개 출처 일치 재사용 | `{c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.positive_resume_rc', t3['positive_resume_rc'])}` | `items = {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.positive_resume_items', t3['positive_resume_items'])}`, `max_abs_diff = {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.positive_resume_max_abs_diff', t3['positive_resume_max_abs_diff'], '{:.1f}')}` |",
        f"| `test3` (`§3.3` E 조각) | 거부 사례 5건: `f_ids` / `script` / `model_snapshot` / `scale_s` / `shard_ids` 불일치 | `{c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.negative_rejection_cases.f_ids_sha256.rc', t3['negative_rejection_cases']['f_ids_sha256']['rc'])} / {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.negative_rejection_cases.script_sha256.rc', t3['negative_rejection_cases']['script_sha256']['rc'])} / {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.negative_rejection_cases.model_snapshot_sha256.rc', t3['negative_rejection_cases']['model_snapshot_sha256']['rc'])} / {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.negative_rejection_cases.scale_s.rc', t3['negative_rejection_cases']['scale_s']['rc'])} / {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.negative_rejection_cases.shard_ids_sha256.rc', t3['negative_rejection_cases']['shard_ids_sha256']['rc'])}` | `rejected = {c('$.selftest.tests.test3_enc_provenance_positive_and_5_negative.negative_rejection_cases.f_ids_sha256.rejected', t3['negative_rejection_cases']['f_ids_sha256']['rejected'])}` (5건 전수 `ValueError` 거부) |",
        f"| `test4` (`§3.3` Z 조각) | 정상 사례: 25문항 조각(`rc = {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.stop_chunk0_rc', t4['stop_chunk0_rc'])}`) → 5개 출처 일치 재사용 | `{c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.positive_resume_rc', t4['positive_resume_rc'])}` | `items = {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.positive_resume_items', t4['positive_resume_items'])}`, `max_abs_diff = {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.positive_resume_max_abs_diff', t4['positive_resume_max_abs_diff'], '{:.1f}')}` |",
        f"| `test4` (`§3.3` Z 조각) | 거부 사례 5건: `f_ids` / `script` / `model_snapshot` / `scale_s` / `shard_ids` 불일치 | `{c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.negative_rejection_cases.f_ids_sha256.rc', t4['negative_rejection_cases']['f_ids_sha256']['rc'])} / {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.negative_rejection_cases.script_sha256.rc', t4['negative_rejection_cases']['script_sha256']['rc'])} / {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.negative_rejection_cases.model_snapshot_sha256.rc', t4['negative_rejection_cases']['model_snapshot_sha256']['rc'])} / {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.negative_rejection_cases.scale_s.rc', t4['negative_rejection_cases']['scale_s']['rc'])} / {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.negative_rejection_cases.shard_ids_sha256.rc', t4['negative_rejection_cases']['shard_ids_sha256']['rc'])}` | `rejected = {c('$.selftest.tests.test4_zstar_provenance_positive_and_5_negative.negative_rejection_cases.f_ids_sha256.rejected', t4['negative_rejection_cases']['f_ids_sha256']['rejected'])}` (5건 전수 `ValueError` 거부) |",
        "",
        f"### 2.2 서버 `cts-server` GPU `0~7` 상태 폴링표 (`{c('$.server_poll.poll_ts', poll['poll_ts'])}`)",
        "| GPU index | GPU UUID | 정책 허용 (`allowed`) | 사용 메모리 (MiB) | 숫자 compute PID 수 | `[N/A]` 행 수 | 프로세스 정보 상태 (`process_info_status`) | `/proc/*/environ` 매칭 수 (고유 PID) | CUDA 프로브 실행 (`cuda_probe_executed`) | 프로브 `rc` (`cuda_probe_rc`) | 실측 `cuda_is_available` | 가용 판정 (`eligible`) |",
        "|---:|---|---|---:|---:|---:|---|---:|---|---|---|---|",
    ]

    for i, g in enumerate(gpus):
        md_lines.append(
            f"| `{c(f'$.server_poll.gpus[{i}].index', g['index'])}` | `{g['uuid']}` | `{c(f'$.server_poll.gpus[{i}].allowed_by_policy', g['allowed_by_policy'])}` | `{c(f'$.server_poll.gpus[{i}].mem_used_mib', g['mem_used_mib'])}` | `{c(f'$.server_poll.gpus[{i}].numeric_compute_pids_count', g['numeric_compute_pids_count'])}` | `{c(f'$.server_poll.gpus[{i}].na_rows_count', g['na_rows_count'])}` | `{g['process_info_status']}` | `{c(f'$.server_poll.gpus[{i}].matching_environ_count', g['matching_environ_count'])}` (`{c(f'$.server_poll.gpus[{i}].matching_environ_unique_pids', g['matching_environ_unique_pids'])}`) | `{c(f'$.server_poll.gpus[{i}].cuda_probe_executed', g['cuda_probe_executed'])}` | `{c(f'$.server_poll.gpus[{i}].cuda_probe_rc', g['cuda_probe_rc'])}` | `{c(f'$.server_poll.gpus[{i}].cuda_is_available', g['cuda_is_available'])}` | `{c(f'$.server_poll.gpus[{i}].eligible_for_autostart', g['eligible_for_autostart'])}` |"
        )

    md_lines.extend(
        [
            "",
            "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
            "- CC `6d0d840` §1~§3 및 Codex `2ec2006` §3.1~§3.3, `53fbdcf` §2~§3에서 지적된 3건(`pids/<shard>.launcher.pid` 즉시 기록 및 파이썬 `.pid`와의 이중 확인·불완전 파일 해제 차단, 계산 대기 중 감시자 사망 시 즉시 `STOP` 생성 및 실행 고유 `WATCHER_EXIT_${RUN_INSTANCE_ID}.flag` 분리·기존 `STOP` 존재 시 `resume` 거부, E·Z 조각 5개 출처 필드 기록 및 재사용 전 대조)을 모두 구현·검증함.",
            "- 규칙 3(기존 파일 덮어쓰기·삭제 금지)을 지키기 위해 `STATUS-7F` 폴더 내 초기 초안(`enc31_latents_exe54r_v3.py`, `exe54r_stage_b_server_v8_r2_auto.sh` 등)은 수정·삭제하지 않고 보존한 채 최종 `enc31_latents_exe54r_v3_r2.py`, `g2v13_enc_zstar_run_r3_exe54r_v3.py`, `exe54r_stage_b_server_v8_r3_auto.sh`를 새 파일로 작성하여 서버 스테이징에 반영함.",
            "",
            "## 4. 하지 못한 것과 이유",
            f"- **서버 단계 B 자동 시작 대기**: `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 폴링에서 허용 GPU `1, 3`은 메모리 `{c('$.server_poll.gpus[1].mem_used_mib', gpus[1]['mem_used_mib'])}` MiB, 숫자 compute PID `{c('$.server_poll.gpus[1].numeric_compute_pids_count', gpus[1]['numeric_compute_pids_count'])}`개(`unavailable_NA`)로 확인되어 `torch.cuda.is_available()` 프로브를 실행했으나 두 GPU 모두 `cuda_probe_rc = {c('$.server_poll.gpus[1].cuda_probe_rc', gpus[1]['cuda_probe_rc'])}` (`cuda_is_available = {c('$.server_poll.gpus[1].cuda_is_available', gpus[1]['cuda_is_available'])}`)를 반환했고, 허용 GPU `4, 5, 6, 7`은 외부 작업(숫자 PID `357229~357232`, 메모리 `32402~32418` MiB)이 사용 중이어서 가용 허용 GPU가 `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개였음.",
            "- **회사 PC 단계 C 보조 행 및 H1·H2 미산출**: 회사 PC RTX 4090에서는 현재 `Seed 2047 row6_R_P_const` 1,200문항 생성이 진행 중이며, CC `122f7836` §2.2에 따라 H1 6행이 모두 나오기 전까지 H2(`P_const - pure`) 비교 통계는 계산하지 않음.",
            "",
            "## 5. 재현 명령",
            "```powershell",
            "# 1. 로컬 v8_r3 패키지(enc31_v3_r2, g2v13_v3, launcher_v8_r3) 생성·diff·CPU 정상/거부 자체 시험",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX\\prepare_and_test_stage_b_v8_r3.py",
            "",
            "# 2. 서버 스테이징 업로드 및 30분 주기 GPU 가용성 폴링 (CC 6d0d840 & b84c0b12 기준)",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX\\upload_v8_r3_and_poll_server_gpus.py",
            "",
            "# 3. STATUS-7F 보고서, CITATION-LEDGER 및 SHA256SUMS 생성",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX\\cite_exe54r_status7f.py",
            "```",
            "",
            "## 6. 산출물 SHA256",
            f"- `AGENTS.md`: `{c('$.hashes.agents_md_sha256', manifest['hashes']['agents_md_sha256'])}`",
            f"- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `{c('$.hashes.exe54r_md_sha256', manifest['hashes']['exe54r_md_sha256'])}`",
            f"- `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md`: `{c('$.hashes.cc_decision_no_server_reorder_sha256', manifest['hashes']['cc_decision_no_server_reorder_sha256'])}`",
            f"- `DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md`: `{c('$.hashes.cc_decision_cooperative_stop_sha256', manifest['hashes']['cc_decision_cooperative_stop_sha256'])}`",
            f"- `NOTE-CC-EXE54R-V8-LIFECYCLE-20261106.md`: `{c('$.hashes.cc_note_v8_lifecycle_sha256', manifest['hashes']['cc_note_v8_lifecycle_sha256'])}`",
            f"- `OUTBOX/20261106-EXE54R-STATUS7E-DELTA/REPLY-CC-AG.md`: `{c('$.hashes.codex_audit_7e_sha256', manifest['hashes']['codex_audit_7e_sha256'])}`",
            f"- `OUTBOX/20261106-EXE54R-CC-V8-LIFECYCLE-DELTA/REPLY-CC-AG.md`: `{c('$.hashes.codex_audit_cc_v8_lifecycle_sha256', manifest['hashes']['codex_audit_cc_v8_lifecycle_sha256'])}`",
            f"- `enc31_latents_exe54r_v3_r2.py`: `{c('$.hashes.enc31_v3_r2_sha256', manifest['hashes']['enc31_v3_r2_sha256'])}`",
            f"- `enc31_v1_to_v3_r2.diff`: `{c('$.hashes.diff_enc31_v1_to_v3_r2_sha256', manifest['hashes']['diff_enc31_v1_to_v3_r2_sha256'])}`",
            f"- `enc31_v2_to_v3_r2.diff`: `{c('$.hashes.diff_enc31_v2_to_v3_r2_sha256', manifest['hashes']['diff_enc31_v2_to_v3_r2_sha256'])}`",
            f"- `g2v13_enc_zstar_run_r3_exe54r_v3.py`: `{c('$.hashes.g2v13_v3_sha256', manifest['hashes']['g2v13_v3_sha256'])}`",
            f"- `g2v13_r3_to_exe54r_v3.diff`: `{c('$.hashes.diff_g2v13_r3_to_v3_sha256', manifest['hashes']['diff_g2v13_r3_to_v3_sha256'])}`",
            f"- `g2v13_v2_to_exe54r_v3.diff`: `{c('$.hashes.diff_g2v13_v2_to_v3_sha256', manifest['hashes']['diff_g2v13_v2_to_v3_sha256'])}`",
            f"- `exe54r_stage_b_server_v8_r3_auto.sh`: `{c('$.hashes.launcher_v8_r3_auto_sha256', manifest['hashes']['launcher_v8_r3_auto_sha256'])}`",
            f"- `v8_auto_to_v8_r3_auto.diff`: `{c('$.hashes.diff_v8_to_v8_r3_sha256', manifest['hashes']['diff_v8_to_v8_r3_sha256'])}`",
            f"- `SHA256SUMS_stage_b_v8_r3_auto.txt`: `{c('$.hashes.stage_sums_v8_r3_sha256', manifest['hashes']['stage_sums_v8_r3_sha256'])}`",
            f"- `prepare_and_test_stage_b_v8_r3.py`: `{c('$.hashes.prepare_script_v8_r3_sha256', manifest['hashes']['prepare_script_v8_r3_sha256'])}`",
            f"- `stage_b_v8_r3_selftest.json`: `{c('$.hashes.selftest_v8_r3_json_sha256', manifest['hashes']['selftest_v8_r3_json_sha256'])}`",
            f"- `stage_b_v8_r3_selftest.log`: `{c('$.hashes.selftest_v8_r3_log_sha256', manifest['hashes']['selftest_v8_r3_log_sha256'])}`",
            f"- `upload_v8_r3_and_poll_server_gpus.py`: `{c('$.hashes.upload_script_v8_r3_sha256', manifest['hashes']['upload_script_v8_r3_sha256'])}`",
            f"- `sftp_upload_stage_b_v8_r3.batch`: `{c('$.hashes.sftp_batch_v8_r3_sha256', manifest['hashes']['sftp_batch_v8_r3_sha256'])}`",
            f"- `upload_v8_r3_and_poll_exec_meta.json`: `{c('$.hashes.exec_meta_json_sha256', manifest['hashes']['exec_meta_json_sha256'])}`",
            f"- `server_stage_b_v8_r3_upload_and_gpu_poll.json`: `{c('$.hashes.poll_json_sha256', manifest['hashes']['poll_json_sha256'])}`",
            f"- `server_stage_b_v8_r3_upload_and_gpu_poll.log`: `{c('$.hashes.poll_log_sha256', manifest['hashes']['poll_log_sha256'])}`",
            f"- `status7f_stage_b_v8_r3_lifecycle_manifest.json`: `{sha256_file(manifest_p)}`",
            "",
            "## 7. 의견(판정 아님)",
            "- CC `6d0d840`에서 지시한 잔여 3건(런처 PID 즉시 기록 및 파이썬 자기 기록 PID와의 이중 해제 검증, 감시자 사망 시 즉시 `STOP` 생성 및 기존 `STOP` 처리 제한, E·Z 조각 5개 출처 필드 대조)과 각 항목의 정상/거부 CPU 사례·diff가 모두 준비되어 서버 스테이징에 반영되었음.",
            "- 이어서 30분 주기 서버 GPU 가용성 폴링과 회사 PC RTX 4090 보조 행 생성(`Seed 2047 row6_R_P_const`) 및 정정 래퍼(`codex_grade_local_exe54r_v2.py`) 채점을 계속 진행하겠음.",
            "",
        ]
    )

    md_text = "\n".join(md_lines)
    for forbidden in ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]:
        if forbidden in md_text:
            raise ValueError(f"Forbidden word '{forbidden}' found in markdown!")

    md_p = OUT_DIR / "STATUS-EXE54R-7F-V8R3-PID-WATCH-EPART-FIX.md"
    write_lf(md_p, md_text)

    ledger_obj = {
        "report_file": "INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/STATUS-EXE54R-7F-V8R3-PID-WATCH-EPART-FIX.md",
        "report_sha256": sha256_file(md_p),
        "manifest_file": "INBOX/20261106-AG-exe54r-STATUS-7F-V8R2-PID-WATCH-EPART-FIX/status7f_stage_b_v8_r3_lifecycle_manifest.json",
        "manifest_sha256": sha256_file(manifest_p),
        "citation_count": len(ledger),
        "citations": ledger,
    }
    write_lf(OUT_DIR / "CITATION-LEDGER.json", json.dumps(ledger_obj, indent=2, ensure_ascii=False) + "\n")

    sums_lines = []
    for p_item in sorted(OUT_DIR.iterdir(), key=lambda x: x.name):
        if p_item.is_file() and p_item.name != "SHA256SUMS.txt":
            sums_lines.append(f"{sha256_file(p_item)}  {p_item.name}")
    write_lf(OUT_DIR / "SHA256SUMS.txt", "\n".join(sums_lines) + "\n")
    print(
        json.dumps(
            {
                "status": "OK",
                "report_sha256": ledger_obj["report_sha256"],
                "citations": len(ledger),
                "sha256sums_entries": len(sums_lines),
            }
        )
    )


if __name__ == "__main__":
    main()
