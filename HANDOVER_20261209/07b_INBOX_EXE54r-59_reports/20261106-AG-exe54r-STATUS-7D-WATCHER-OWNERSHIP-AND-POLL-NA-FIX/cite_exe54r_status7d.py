from __future__ import annotations

import hashlib
import json
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX")
STATUS7C_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX")
STATUS1_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT")
AGENTS_MD = Path(r"D:\AI\cts\AGENTS.md")
EXE54R_MD = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md")
CC_DECISION_NO_SERVER_REORDER = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md"
)
CC_NOTE_RESUME_FIX = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\NOTE-CC-EXE54R-RESUME-FIX-BEFORE-AUTOSTART-20261106.md"
)
CC_NOTE_GRADER_WATCHER = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md"
)
CC_NOTE_WATCHER_OWNERSHIP = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md"
)
CODEX_AUDIT_7C = Path(r"D:\AI\CTS_file\OUTBOX\20261106-EXE54R-STATUS7C-DELTA\REPLY-CC-AG.md")
CODEX_AUDIT_CC_OWNERSHIP = Path(r"D:\AI\CTS_file\OUTBOX\20261106-EXE54R-CC-WATCHER-OWNERSHIP-DELTA\REPLY-CC-AG.md")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    path.write_bytes(b)


def main() -> None:
    selftest = json.loads((OUT_DIR / "stage_b_v7_r2_selftest.json").read_text(encoding="utf-8"))
    poll = json.loads((OUT_DIR / "server_stage_b_v7_r2_upload_and_gpu_poll.json").read_text(encoding="utf-8"))
    exec_meta = json.loads((OUT_DIR / "upload_v7_r2_and_poll_exec_meta.json").read_text(encoding="utf-8"))

    manifest = {
        "directive": "EXE-261106-54R",
        "phase": "STATUS-EXE54R-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX",
        "cc_decision_no_server_reorder_commit": "122f7836359d32e90aa37c43a20d58124932c3af",
        "cc_note_resume_fix_commit": "d6db5589d484c9e07f252879195542eed116fd2e",
        "codex_audit_7b_commit": "1647dc9bb79ca0ae2b495ad0c1fa3c02d089ae21",
        "cc_note_grader_watcher_commit": "a1724e38934f6d38b469c3d902692b460a3268e4",
        "codex_audit_cc_delta_commit": "4d8490336366c6c563f4eb7bcc9e85cfc5965850",
        "ag_status7c_commit": "a81585a438e2375a617b113e96eec98754100e93",
        "codex_audit_7c_commit": "17f0381d2c55ef039c15eaf780d2473c8858acbc",
        "cc_note_watcher_ownership_commit": "598f3d9368ca584df517b57c485baaadaf84211e",
        "codex_audit_cc_ownership_commit": "5411b82ce9fc4302c36013c8b1bd36c0d9aa4883",
        "hashes": {
            "agents_md_sha256": sha256_file(AGENTS_MD),
            "exe54r_md_sha256": sha256_file(EXE54R_MD),
            "cc_decision_no_server_reorder_sha256": sha256_file(CC_DECISION_NO_SERVER_REORDER),
            "cc_note_resume_fix_sha256": sha256_file(CC_NOTE_RESUME_FIX),
            "cc_note_grader_watcher_sha256": sha256_file(CC_NOTE_GRADER_WATCHER),
            "cc_note_watcher_ownership_sha256": sha256_file(CC_NOTE_WATCHER_OWNERSHIP),
            "codex_audit_7c_sha256": sha256_file(CODEX_AUDIT_7C),
            "codex_audit_cc_ownership_sha256": sha256_file(CODEX_AUDIT_CC_OWNERSHIP),
            "f_ids_json_sha256": sha256_file(STATUS1_DIR / "F_ids.json"),
            "launcher_v6_auto_sha256": sha256_file(STATUS7C_DIR / "exe54r_stage_b_server_v6_auto.sh"),
            "launcher_v7_r3_auto_sha256": sha256_file(OUT_DIR / "exe54r_stage_b_server_v7_r3_auto.sh"),
            "diff_v6_to_v7_r3_sha256": sha256_file(OUT_DIR / "v6_auto_to_v7_r3_auto.diff"),
            "stage_sums_v7_r3_sha256": sha256_file(OUT_DIR / "SHA256SUMS_stage_b_v7_r3_auto.txt"),
            "prepare_script_v7_r2_sha256": sha256_file(OUT_DIR / "prepare_and_test_stage_b_v7_r2.py"),
            "selftest_v7_r2_json_sha256": sha256_file(OUT_DIR / "stage_b_v7_r2_selftest.json"),
            "selftest_v7_r2_log_sha256": sha256_file(OUT_DIR / "stage_b_v7_r2_selftest.log"),
            "upload_script_v7_r2_sha256": sha256_file(OUT_DIR / "upload_v7_r2_and_poll_server_gpus.py"),
            "sftp_batch_v7_r2_sha256": sha256_file(OUT_DIR / "sftp_upload_stage_b_v7_r2.batch"),
            "exec_meta_json_sha256": sha256_file(OUT_DIR / "upload_v7_r2_and_poll_exec_meta.json"),
            "poll_json_sha256": sha256_file(OUT_DIR / "server_stage_b_v7_r2_upload_and_gpu_poll.json"),
            "poll_log_sha256": sha256_file(OUT_DIR / "server_stage_b_v7_r2_upload_and_gpu_poll.log"),
        },
        "selftest": selftest,
        "exec_meta": exec_meta,
        "server_poll": poll,
    }
    manifest_p = OUT_DIR / "status7d_watcher_ownership_and_poll_na_manifest.json"
    write_lf(manifest_p, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    ledger: list[dict] = []

    def c(json_path: str, val: object, fmt: str | None = None) -> str:
        s = fmt.format(val) if fmt else str(val)
        ledger.append(
            {
                "index": len(ledger) + 1,
                "source_file": "INBOX/20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX/status7d_watcher_ownership_and_poll_na_manifest.json",
                "json_path": json_path,
                "value": val,
                "rendered": s,
            }
        )
        return s

    s33 = selftest["sec33_ownership_before_term"]
    s34 = selftest["sec34_fresh_reject_no_cleanup"]
    s35 = selftest["sec35_na_and_cuda_eligibility"]
    s35_cases = s35["cases"]
    gpus = poll["gpus"]

    md_lines = [
        "# STATUS-EXE54R-7D — 서버 단계 B 감시 스크립트 잔여 3건(소유 확인 후 종료·fresh 거부 무동작·`[N/A]` 유휴 판정) 보완(`v7_r3`) 및 30분 주기 GPU 폴링 보고",
        "",
        "## 0. 한 줄 요약",
        f"- CC 부기 `598f3d9`([NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md](file:///D:/AI/CTS_file/INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md)) 및 Codex 감사 `17f0381`·`5411b82` 지적 사항 3건을 반영하여, [exe54r_stage_b_server_v7_r3_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX/exe54r_stage_b_server_v7_r3_auto.sh)(`{c('$.selftest.launcher_v7_r2_lines', selftest['launcher_v7_r2_lines'])}`행, `{c('$.selftest.launcher_v7_r2_bytes', selftest['launcher_v7_r2_bytes'])}` bytes, 물리적 `0x00` 바이트 `{c('$.selftest.launcher_v7_r2_nul_byte_count', selftest['launcher_v7_r2_nul_byte_count'])}`개)에서 (1) `SIGTERM` 전송 직전 생존·현재 `/proc/<pid>/cmdline` 내 이번 출력 폴더 경로·이번 런처 부모 사슬 3조건 재확인 및 미충족 시 신호 생략 로그 기록(재부모화된 소유 자식은 신호 생략 후 잔여 확인·클레임 해제 차단과 연결), (2) `fresh` 모드 기존 출력 폴더 거부 시 `EXIT` 트랩 설치 전 즉시 종료하여 종료 처리 함수 미호출·등록부 무변경 보장, (3) `nvidia-smi` `[N/A]` 응답을 `'프로세스 정보 확인 불가'`(`unavailable_NA`, 숫자 PID `{c('$.server_poll.gpus[1].numeric_compute_pids_count', gpus[1]['numeric_compute_pids_count'])}`개)로 기록하고 메모리 `1024` MiB 미만 및 해당 UUID의 `torch.cuda.is_available()` 검사로 유휴 판정하도록 수정·검증한 뒤, 서버 업로드 및 `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 폴링(GPU `1, 3` 실제 CUDA 프로브 `{c('$.server_poll.cuda_probed_gpu_count', poll['cuda_probed_gpu_count'])}`건 수행, `cuda_is_available = {c('$.server_poll.gpus[1].cuda_is_available', gpus[1]['cuda_is_available'])}`, 가용 허용 GPU `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개)을 기록함.",
        "",
        "## 1. 수행한 것",
        "1. **§3.3 소유 확인 후 종료 및 재부모화 소유 자식 잔여 보호(`exe54r_stage_b_server_v7_r3_auto.sh` L104-L285, CC `598f3d9` L5 & Codex `5411b82` L25-L27)**:",
        "   - `verify_term_preconditions_cc_l5`(`L104-L129`) 함수를 두어, 기록된 PID(`owned_python_pids.list`, `owned_wrapper_pids.list`) 수집 시(`L150`, `L182`)와 `kill -TERM` 호출 직전(`L226`, `L236`) 두 번에 걸쳐 (a) `/proc/$pid` 디렉터리 존재(생존), (b) `/proc/$pid/cmdline` 내 이번 실행 출력 폴더 경로(`$O/`) 포함, (c) `/proc/*/status` 부모 사슬 내 이번 `$LAUNCHER_PID` 존재의 3가지 조건을 모두 재확인함. 하나라도 아니면 `SIGTERM`을 보내지 않고 `[SKIP_TERM]` 로그를 남김.",
        "   - 또한 Codex `5411b82` L27 지침에 따라, 부모 사슬에서 `$LAUNCHER_PID`가 빠져 `SIGTERM`을 생략한 PID라도 현재 살아 있고 `/proc/$pid/cmdline`에 `$O/`가 있으며 `/proc/$pid/environ`에 이번 실행의 `CTS_STAGE_B_RUN_ID=$RUN_INSTANCE_ID`가 들어 있는 진짜 재부모화 소유 자식인 경우(`L158-L167`, `L189-L198`), `[SKIP_TERM_REPARENTED_OWNED]`를 기록함과 동시에 `all_owned_to_wait` 대기 목록에 포함하여 30초 후에도 살아 있으면 `$O/ORPHAN_OWNED_CHILD.flag`를 쓰고 `~/GPU_CLAIMS.md` 해제를 차단하며 실패 종료(`rc = 1`)하도록 연결함. 반면 다른 작업이나 이전 실행의 재사용 PID는 `SIGTERM`도 보내지 않고 `all_owned_to_wait`에도 넣지 않음.",
        f"   - CPU 자체 시험(`sec33` 2사례): (사례 A) 소유 Python(`1020`)·wrapper(`1010`)와 비소유/타경로/소멸 PID `{c('$.selftest.sec33_ownership_before_term.clean_case_skipped_unowned_count', s33['clean_case_skipped_unowned_count'])}`개(`7201, 7202, 7203, 7204`)가 섞인 목록에서 오직 `1020 → 1010` 순서(`{c('$.selftest.sec33_ownership_before_term.clean_case_signaled_order', s33['clean_case_signaled_order'])}`)로만 신호를 보내고 비소유 4건은 신호 없이 건너뛰어 `rc = {c('$.selftest.sec33_ownership_before_term.clean_case_rc', s33['clean_case_rc'])}`으로 해제됨을 확인함. (사례 B) 재부모화된 소유 자식(`1025`, `PPid=1`)은 신호를 `{c('$.selftest.sec33_ownership_before_term.reparented_owned_signals_sent', s33['reparented_owned_signals_sent'])}`회 보내고 `[SKIP_TERM_REPARENTED_OWNED]`로 기록한 뒤, 잔여 생존이 확인되어 클레임 해제를 차단(`reparented_owned_blocks_claim_release = {c('$.selftest.sec33_ownership_before_term.reparented_owned_blocks_claim_release', s33['reparented_owned_blocks_claim_release'])}`, `rc = {c('$.selftest.sec33_ownership_before_term.reparented_owned_case_rc', s33['reparented_owned_case_rc'])}`)함을 확인함.",
        "2. **§3.4 `fresh` 거부 시 종료 처리 함수 미호출 및 무간섭 보장(`exe54r_stage_b_server_v7_r3_auto.sh` L290-L333, CC `598f3d9` L6 & Codex `5411b82` L29)**:",
        "   - 출력 폴더 `$O` 검사(`L291`) 및 `fresh` 모드 기존 폴더 존재 여부 검사·생성(`L316-L322`)을 `trap 'cleanup_and_release_claim ...' EXIT` 설치(`L326`)보다 먼저 수행함. 따라서 `fresh` 실행이 기존 출력 폴더 때문에 거부되면 `EXIT` 트랩 자체가 등록되지 않은 상태에서 즉시 종료되어 `cleanup_and_release_claim`과 `terminate_owned_children`를 아예 호출하지 않으며 기존 폴더와 `~/GPU_CLAIMS.md`를 전혀 건드리지 않음.",
        f"   - CPU 자체 시험(`sec34` 양성·음성 2사례): 기존 폴더가 있는 상태에서 `fresh` 실행 시 `rc = {c('$.selftest.sec34_fresh_reject_no_cleanup.existing_dir_reject_rc', s34['existing_dir_reject_rc'])}`로 거부되고 `cleanup_and_release_claim` 호출 여부 `{c('$.selftest.sec34_fresh_reject_no_cleanup.existing_dir_cleanup_called', s34['existing_dir_cleanup_called'])}`, 기존 폴더 파일 무변경 `{c('$.selftest.sec34_fresh_reject_no_cleanup.existing_dir_files_untouched', s34['existing_dir_files_untouched'])}`, 등록부 해시 무변경 `{c('$.selftest.sec34_fresh_reject_no_cleanup.existing_dir_claims_untouched', s34['existing_dir_claims_untouched'])}`를 확인함. 새 폴더로 `fresh` 실행 시에는 `rc = {c('$.selftest.sec34_fresh_reject_no_cleanup.new_dir_accept_rc', s34['new_dir_accept_rc'])}`, `OWNERSHIP_ACQUIRED = {c('$.selftest.sec34_fresh_reject_no_cleanup.new_dir_ownership_acquired', s34['new_dir_ownership_acquired'])}`로 정상 진입함을 확인함.",
        "3. **§3.5 `[N/A]` 프로세스 정보 처리 및 유휴 판정 기준 갱신(`exe54r_stage_b_server_v7_r3_auto.sh` L342-L398 & `upload_v7_r2_and_poll_server_gpus.py`, CC `598f3d9` L7 & Codex `5411b82` L31-L33)**:",
        "   - `nvidia-smi --query-compute-apps` 출력이 `[N/A]`인 경우 외부 프로세스 1개로 세지 않고 `numeric_compute_pids_count = 0`, `process_info_status = \"unavailable_NA\"`(`\"프로세스 정보 확인 불가\"`)로 분리 기록함.",
        "   - 허용 GPU(`1, 3, 4, 5, 6, 7`)에서 숫자 compute PID가 `0`개이고 `/proc/*/environ` 충돌이 `0`건이면(`unavailable_NA` 포함), 메모리 `1024` MiB(`1` GiB) 미만 여부와 해당 UUID의 `torch.cuda.is_available()` 실측(`cuda_probe_executed = True`) 두 가지로 유휴 가용성을 판정함. 미검사 GPU는 `cuda_probe_executed = False`, `cuda_is_available = None`으로 기록하여 실측 실패와 구분함.",
        f"   - CPU 자체 시험(`sec35` `{c('$.selftest.sec35_na_and_cuda_eligibility.case_count', s35['case_count'])}`사례): (1) `[N/A]` + `19` MiB + `CUDA True` → 가용 수락(`rc = {c('$.selftest.sec35_na_and_cuda_eligibility.cases[0].rc', s35_cases[0]['rc'])}`), (2) `[N/A]` + `19` MiB + `CUDA False` → 비가용 거부(`rc = {c('$.selftest.sec35_na_and_cuda_eligibility.cases[1].rc', s35_cases[1]['rc'])}`), (3) 숫자 PID `357229` + `32402` MiB → 외부 점유 거부(`rc = {c('$.selftest.sec35_na_and_cuda_eligibility.cases[2].rc', s35_cases[2]['rc'])}`).",
        f"4. **서버 스테이징 업로드 및 `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 30분 주기 GPU 폴링**:",
        f"   - `exe54r_stage_b_server_v7_r3_auto.sh` 및 `SHA256SUMS_stage_b_v7_r3_auto.txt`를 서버에 업로드(`sftp_rc = {c('$.exec_meta.sftp_rc', exec_meta['sftp_rc'])}`)하고 62초 대기 후 단일 SSH 호출(`ssh_rc = {c('$.exec_meta.ssh_rc', exec_meta['ssh_rc'])}`)로 원격 `sha256sum -c`, `bash -n`, 원격 `0x00` 바이트 `{c('$.server_poll.remote_v7_r2_nul_byte_count', poll['remote_v7_r2_nul_byte_count'])}`개 확인 및 새 기준 GPU 폴링을 수행함.",
        f"   - 폴링 결과: 허용 GPU 중 GPU `1, 3`은 메모리 각 `{c('$.server_poll.gpus[1].mem_used_mib', gpus[1]['mem_used_mib'])}` MiB, 숫자 compute PID `{c('$.server_poll.gpus[1].numeric_compute_pids_count', gpus[1]['numeric_compute_pids_count'])}`개, `process_info_status = \"{gpus[1]['process_info_status']}\"`, `/proc/*/environ` 매칭 `{c('$.server_poll.gpus[1].matching_environ_count', gpus[1]['matching_environ_count'])}`건이어서 실제로 `torch.cuda.is_available()` 프로브가 수행되었으나(`cuda_probe_executed = {c('$.server_poll.gpus[1].cuda_probe_executed', gpus[1]['cuda_probe_executed'])}`), 두 GPU 모두 실측 `cuda_is_available = {c('$.server_poll.gpus[1].cuda_is_available', gpus[1]['cuda_is_available'])}`로 나와 가용 조건을 충족하지 못함. 허용 GPU `4, 5, 6, 7`은 각 숫자 compute PID `1`개(`357229~357232`) 및 메모리 `32402~32418` MiB 사용 중이어서 CUDA 프로브 미수행(`cuda_probe_executed = {c('$.server_poll.gpus[4].cuda_probe_executed', gpus[4]['cuda_probe_executed'])}`, `cuda_is_available = {c('$.server_poll.gpus[4].cuda_is_available', gpus[4]['cuda_is_available'])}`) 상태로 비가용 처리됨. 따라서 전체 가용 허용 GPU 수는 `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개이며 자동 시작은 트리거되지 않음(`autostart_triggered = {c('$.server_poll.autostart_triggered', poll['autostart_triggered'])}`).",
        "",
        "## 2. 결과 표(숫자만)",
        "",
        "### 2.1 `exe54r_stage_b_server_v7_r3_auto.sh` CC `598f3d9` 3대 항목 CPU 자체 시험 결과",
        "| 항목 | 사례 구분 | 입력/조건 요약 | 종료 코드 (`rc`) | 핵심 검증 지표 |",
        "|---|---|---|---:|---|",
        f"| §3.3 종료 직전 소유 확인 | 정상 (`sec33_A`) | 소유 `1020(py), 1010(wrap)` + 비소유/타경로/소멸 `{c('$.selftest.sec33_ownership_before_term.clean_case_skipped_unowned_count', s33['clean_case_skipped_unowned_count'])}`건 | `{c('$.selftest.sec33_ownership_before_term.clean_case_rc', s33['clean_case_rc'])}` | 신호 순서 `{c('$.selftest.sec33_ownership_before_term.clean_case_signaled_order', s33['clean_case_signaled_order'])}`, 비소유 `{c('$.selftest.sec33_ownership_before_term.clean_case_skipped_unowned_count', s33['clean_case_skipped_unowned_count'])}`건 신호 생략 |",
        f"| §3.3 재부모화 소유 잔여 | 거부 (`sec33_B`) | 재부모화 소유 `1025(PPid=1)` + 비소유 `7201, 7202` | `{c('$.selftest.sec33_ownership_before_term.reparented_owned_case_rc', s33['reparented_owned_case_rc'])}` | 신호 전송 `{c('$.selftest.sec33_ownership_before_term.reparented_owned_signals_sent', s33['reparented_owned_signals_sent'])}`회, 클레임 해제 차단 `{c('$.selftest.sec33_ownership_before_term.reparented_owned_blocks_claim_release', s33['reparented_owned_blocks_claim_release'])}` |",
        f"| §3.4 `fresh` 폴더 검사 | 거부 (`sec34_neg`) | 이미 존재하는 `$O`로 `fresh` 실행 | `{c('$.selftest.sec34_fresh_reject_no_cleanup.existing_dir_reject_rc', s34['existing_dir_reject_rc'])}` | `cleanup` 호출 `{c('$.selftest.sec34_fresh_reject_no_cleanup.existing_dir_cleanup_called', s34['existing_dir_cleanup_called'])}`, 폴더·클레임 무변경 `{c('$.selftest.sec34_fresh_reject_no_cleanup.existing_dir_claims_untouched', s34['existing_dir_claims_untouched'])}` |",
        f"| §3.4 `fresh` 폴더 검사 | 정상 (`sec34_pos`) | 새 폴더 `$O`로 `fresh` 실행 | `{c('$.selftest.sec34_fresh_reject_no_cleanup.new_dir_accept_rc', s34['new_dir_accept_rc'])}` | `OWNERSHIP_ACQUIRED = {c('$.selftest.sec34_fresh_reject_no_cleanup.new_dir_ownership_acquired', s34['new_dir_ownership_acquired'])}` |",
        f"| §3.5 `[N/A]` 및 유휴 판정 | 정상 (`sec35_0`) | `[N/A]`, `{c('$.selftest.sec35_na_and_cuda_eligibility.cases[0].mem_mib', s35_cases[0]['mem_mib'])}` MiB, `CUDA = {c('$.selftest.sec35_na_and_cuda_eligibility.cases[0].cuda_is_available', s35_cases[0]['cuda_is_available'])}` | `{c('$.selftest.sec35_na_and_cuda_eligibility.cases[0].rc', s35_cases[0]['rc'])}` | 가용 수락 (`CLAIMED_INDICES_CSV=1`) |",
        f"| §3.5 `[N/A]` 및 유휴 판정 | 거부 (`sec35_1`) | `[N/A]`, `{c('$.selftest.sec35_na_and_cuda_eligibility.cases[1].mem_mib', s35_cases[1]['mem_mib'])}` MiB, `CUDA = {c('$.selftest.sec35_na_and_cuda_eligibility.cases[1].cuda_is_available', s35_cases[1]['cuda_is_available'])}` | `{c('$.selftest.sec35_na_and_cuda_eligibility.cases[1].rc', s35_cases[1]['rc'])}` | CUDA 사용 불가로 비가용 거부 |",
        f"| §3.5 `[N/A]` 및 유휴 판정 | 거부 (`sec35_2`) | 숫자 PID `357229`, `{c('$.selftest.sec35_na_and_cuda_eligibility.cases[2].mem_mib', s35_cases[2]['mem_mib'])}` MiB | `{c('$.selftest.sec35_na_and_cuda_eligibility.cases[2].rc', s35_cases[2]['rc'])}` | 외부 프로세스·메모리 점유로 거부 |",
        "",
        f"### 2.2 서버 `cts-server` GPU `0~7` 상태 폴링표 (`{c('$.server_poll.poll_ts', poll['poll_ts'])}`, CC `598f3d9` L7 기준)",
        "| GPU index | GPU UUID | 정책 허용 (`allowed`) | 사용 메모리 (MiB) | 숫자 compute PID 수 | `[N/A]` 행 수 | 프로세스 정보 상태 (`process_info_status`) | `/proc/*/environ` 매칭 수 (고유 PID) | CUDA 프로브 실행 (`cuda_probe_executed`) | 실측 `cuda_is_available` | 가용 판정 (`eligible`) |",
        "|---:|---|---|---:|---:|---:|---|---:|---|---|---|",
    ]

    for i, g in enumerate(gpus):
        md_lines.append(
            f"| `{c(f'$.server_poll.gpus[{i}].index', g['index'])}` | `{g['uuid']}` | `{c(f'$.server_poll.gpus[{i}].allowed_by_policy', g['allowed_by_policy'])}` | `{c(f'$.server_poll.gpus[{i}].mem_used_mib', g['mem_used_mib'])}` | `{c(f'$.server_poll.gpus[{i}].numeric_compute_pids_count', g['numeric_compute_pids_count'])}` | `{c(f'$.server_poll.gpus[{i}].na_rows_count', g['na_rows_count'])}` | `{g['process_info_status']}` | `{c(f'$.server_poll.gpus[{i}].matching_environ_count', g['matching_environ_count'])}` (`{c(f'$.server_poll.gpus[{i}].matching_environ_unique_pids', g['matching_environ_unique_pids'])}`) | `{c(f'$.server_poll.gpus[{i}].cuda_probe_executed', g['cuda_probe_executed'])}` | `{c(f'$.server_poll.gpus[{i}].cuda_is_available', g['cuda_is_available'])}` | `{c(f'$.server_poll.gpus[{i}].eligible_for_autostart', g['eligible_for_autostart'])}` |"
        )

    md_lines.extend(
        [
            "",
            "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
            "- Codex `17f0381` §3.3(`B-WATCH-OWNERSHIP`), §3.4(`B-FRESH-CLEANUP`), §3.5(`POLL-NA`) 및 §3.6(과거 CC 커밋 40자 전체 해시 표기) 지적 사항을 모두 반영함.",
            "- 본 폴더 내 `exe54r_stage_b_server_v7_auto.sh` 및 `exe54r_stage_b_server_v7_r2_auto.sh`는 로컬 자체 시험 과정에서 생성된 중간 초안이며(규칙 3에 따라 삭제·덮어쓰기 없이 보존하고 `SHA256SUMS.txt`에 모두 등록함), 최종 검증 및 서버 스테이징에 업로드된 정본은 [exe54r_stage_b_server_v7_r3_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX/exe54r_stage_b_server_v7_r3_auto.sh)임.",
            "",
            "## 4. 하지 못한 것과 이유",
            f"- **서버 단계 B 자동 시작 대기**: `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 폴링에서 허용 GPU `1, 3`은 메모리 `{c('$.server_poll.gpus[1].mem_used_mib', gpus[1]['mem_used_mib'])}` MiB 미만 및 숫자 compute PID `{c('$.server_poll.gpus[1].numeric_compute_pids_count', gpus[1]['numeric_compute_pids_count'])}`개(`unavailable_NA`)로 확인되어 `torch.cuda.is_available()` 실측 프로브를 실행했으나 두 GPU 모두 `cuda_is_available = {c('$.server_poll.gpus[1].cuda_is_available', gpus[1]['cuda_is_available'])}`를 반환했고, 허용 GPU `4, 5, 6, 7`은 외부 작업(숫자 PID `357229~357232`, 메모리 `32402~32418` MiB)이 사용 중이어서 가용 허용 GPU가 `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개였음. 30분 주기 폴링을 계속 유지함.",
            "- **회사 PC 단계 C `Z_matched` / `Z_shuffled` 6행 및 H2 비교 통계 미산출**: 서버 단계 B 산출물 대기 중이며, CC `122f7836` §2.2에 따라 H1 6행이 모두 나오기 전까지 H2(`P_const - pure`) 비교 통계는 계산하지 않음.",
            "",
            "## 5. 재현 명령",
            "```powershell",
            "# 1. 로컬 v7_r3 런처 생성·diff·CC 598f3d9 3대 항목 CPU 자체 시험",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX\\prepare_and_test_stage_b_v7_r2.py",
            "",
            "# 2. 서버 스테이징 업로드 및 30분 주기 GPU 가용성 폴링 (CC 598f3d9 L7 기준)",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX\\upload_v7_r2_and_poll_server_gpus.py",
            "",
            "# 3. STATUS-7D 보고서, CITATION-LEDGER 및 SHA256SUMS 생성",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX\\cite_exe54r_status7d.py",
            "```",
            "",
            "## 6. 산출물 SHA256",
            f"- `AGENTS.md`: `{c('$.hashes.agents_md_sha256', manifest['hashes']['agents_md_sha256'])}`",
            f"- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `{c('$.hashes.exe54r_md_sha256', manifest['hashes']['exe54r_md_sha256'])}`",
            f"- `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md`: `{c('$.hashes.cc_decision_no_server_reorder_sha256', manifest['hashes']['cc_decision_no_server_reorder_sha256'])}`",
            f"- `NOTE-CC-EXE54R-RESUME-FIX-BEFORE-AUTOSTART-20261106.md`: `{c('$.hashes.cc_note_resume_fix_sha256', manifest['hashes']['cc_note_resume_fix_sha256'])}`",
            f"- `NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md`: `{c('$.hashes.cc_note_grader_watcher_sha256', manifest['hashes']['cc_note_grader_watcher_sha256'])}`",
            f"- `NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md`: `{c('$.hashes.cc_note_watcher_ownership_sha256', manifest['hashes']['cc_note_watcher_ownership_sha256'])}`",
            f"- `OUTBOX/20261106-EXE54R-STATUS7C-DELTA/REPLY-CC-AG.md`: `{c('$.hashes.codex_audit_7c_sha256', manifest['hashes']['codex_audit_7c_sha256'])}`",
            f"- `OUTBOX/20261106-EXE54R-CC-WATCHER-OWNERSHIP-DELTA/REPLY-CC-AG.md`: `{c('$.hashes.codex_audit_cc_ownership_sha256', manifest['hashes']['codex_audit_cc_ownership_sha256'])}`",
            f"- `exe54r_stage_b_server_v7_r3_auto.sh`: `{c('$.hashes.launcher_v7_r3_auto_sha256', manifest['hashes']['launcher_v7_r3_auto_sha256'])}`",
            f"- `v6_auto_to_v7_r3_auto.diff`: `{c('$.hashes.diff_v6_to_v7_r3_sha256', manifest['hashes']['diff_v6_to_v7_r3_sha256'])}`",
            f"- `SHA256SUMS_stage_b_v7_r3_auto.txt`: `{c('$.hashes.stage_sums_v7_r3_sha256', manifest['hashes']['stage_sums_v7_r3_sha256'])}`",
            f"- `prepare_and_test_stage_b_v7_r2.py`: `{c('$.hashes.prepare_script_v7_r2_sha256', manifest['hashes']['prepare_script_v7_r2_sha256'])}`",
            f"- `stage_b_v7_r2_selftest.json`: `{c('$.hashes.selftest_v7_r2_json_sha256', manifest['hashes']['selftest_v7_r2_json_sha256'])}`",
            f"- `stage_b_v7_r2_selftest.log`: `{c('$.hashes.selftest_v7_r2_log_sha256', manifest['hashes']['selftest_v7_r2_log_sha256'])}`",
            f"- `upload_v7_r2_and_poll_server_gpus.py`: `{c('$.hashes.upload_script_v7_r2_sha256', manifest['hashes']['upload_script_v7_r2_sha256'])}`",
            f"- `sftp_upload_stage_b_v7_r2.batch`: `{c('$.hashes.sftp_batch_v7_r2_sha256', manifest['hashes']['sftp_batch_v7_r2_sha256'])}`",
            f"- `upload_v7_r2_and_poll_exec_meta.json`: `{c('$.hashes.exec_meta_json_sha256', manifest['hashes']['exec_meta_json_sha256'])}`",
            f"- `server_stage_b_v7_r2_upload_and_gpu_poll.json`: `{c('$.hashes.poll_json_sha256', manifest['hashes']['poll_json_sha256'])}`",
            f"- `server_stage_b_v7_r2_upload_and_gpu_poll.log`: `{c('$.hashes.poll_log_sha256', manifest['hashes']['poll_log_sha256'])}`",
            f"- `status7d_watcher_ownership_and_poll_na_manifest.json`: `{sha256_file(manifest_p)}`",
            "",
            "## 7. 의견(판정 아님)",
            "- CC `598f3d9` 및 Codex `17f0381`·`5411b82`에서 제시된 종료 직전 3조건 재확인·재부모화 소유 자식 잔여 보호, `fresh` 거부 시 무동작 보장, `[N/A]` 프로세스 정보 처리 및 CUDA 가용성 실측 기준이 `exe54r_stage_b_server_v7_r3_auto.sh`와 폴링 스크립트에 모두 반영·검증되었음.",
            "- 이어서 30분 주기 서버 GPU 폴링과 회사 PC RTX 4090 보조 행 생성(`Seed 2047 row6_R_P_const`) 및 정정 래퍼(`codex_grade_local_exe54r_v2.py`) 채점을 계속 진행하겠음.",
            "",
        ]
    )

    md_text = "\n".join(md_lines)
    for forbidden in ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]:
        if forbidden in md_text:
            raise ValueError(f"Forbidden word '{forbidden}' found in markdown!")

    md_p = OUT_DIR / "STATUS-EXE54R-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX.md"
    write_lf(md_p, md_text)

    ledger_obj = {
        "report_file": "INBOX/20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX/STATUS-EXE54R-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX.md",
        "report_sha256": sha256_file(md_p),
        "manifest_file": "INBOX/20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX/status7d_watcher_ownership_and_poll_na_manifest.json",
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
