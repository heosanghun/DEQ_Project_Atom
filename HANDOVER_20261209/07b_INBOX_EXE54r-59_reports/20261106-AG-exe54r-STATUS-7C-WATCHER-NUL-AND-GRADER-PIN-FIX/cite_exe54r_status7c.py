from __future__ import annotations

import hashlib
import json
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX")
STATUS7B_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX")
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
CODEX_AUDIT_7B = Path(r"D:\AI\CTS_file\OUTBOX\20261106-EXE54R-STATUS7B-DELTA\REPLY-CC-AG.md")
CODEX_AUDIT_CC_DELTA = Path(r"D:\AI\CTS_file\OUTBOX\20261106-EXE54R-CC-GRADER-WATCH-DELTA\REPLY-CC-AG.md")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    path.write_bytes(b)


def main() -> None:
    selftest = json.loads((OUT_DIR / "stage_b_v6_and_grader_v2_selftest.json").read_text(encoding="utf-8"))
    poll = json.loads((OUT_DIR / "server_stage_b_v6_upload_and_gpu_poll.json").read_text(encoding="utf-8"))
    exec_meta = json.loads((OUT_DIR / "upload_and_poll_exec_meta.json").read_text(encoding="utf-8"))

    manifest = {
        "directive": "EXE-261106-54R",
        "phase": "STATUS-EXE54R-7C-WATCHER-NUL-AND-GRADER-PIN-FIX",
        "cc_decision_no_server_reorder_commit": "122f7838a3b4598be0c59792a9a7fd981c5a468c",
        "cc_note_resume_fix_commit": "d6db558250a49d643d57b760d822ab24064d6d22",
        "codex_audit_7b_commit": "1647dc9bb79ca0ae2b495ad0c1fa3c02d089ae21",
        "cc_note_grader_watcher_commit": "a1724e38934f6d38b469c3d902692b460a3268e4",
        "codex_audit_cc_delta_commit": "4d8490336366c6c563f4eb7bcc9e85cfc5965850",
        "hashes": {
            "agents_md_sha256": sha256_file(AGENTS_MD),
            "exe54r_md_sha256": sha256_file(EXE54R_MD),
            "cc_decision_no_server_reorder_sha256": sha256_file(CC_DECISION_NO_SERVER_REORDER),
            "cc_note_resume_fix_sha256": sha256_file(CC_NOTE_RESUME_FIX),
            "cc_note_grader_watcher_sha256": sha256_file(CC_NOTE_GRADER_WATCHER),
            "codex_audit_7b_sha256": sha256_file(CODEX_AUDIT_7B),
            "codex_audit_cc_delta_sha256": sha256_file(CODEX_AUDIT_CC_DELTA),
            "f_ids_json_sha256": sha256_file(STATUS1_DIR / "F_ids.json"),
            "launcher_v5_auto_sha256": sha256_file(STATUS7B_DIR / "exe54r_stage_b_server_v5_auto.sh"),
            "launcher_v6_auto_sha256": sha256_file(OUT_DIR / "exe54r_stage_b_server_v6_auto.sh"),
            "diff_v5_to_v6_sha256": sha256_file(OUT_DIR / "v5_auto_to_v6_auto.diff"),
            "stage_sums_v6_sha256": sha256_file(OUT_DIR / "SHA256SUMS_stage_b_v6_auto.txt"),
            "grader_v1_sha256": sha256_file(STATUS7B_DIR / "codex_grade_local_exe54r.py"),
            "grader_v2_sha256": sha256_file(OUT_DIR / "codex_grade_local_exe54r_v2.py"),
            "diff_grader_v1_to_v2_sha256": sha256_file(OUT_DIR / "codex_grade_exe54r_v1_to_v2.diff"),
            "prepare_script_sha256": sha256_file(OUT_DIR / "prepare_and_test_stage_b_v6.py"),
            "selftest_json_sha256": sha256_file(OUT_DIR / "stage_b_v6_and_grader_v2_selftest.json"),
            "selftest_log_sha256": sha256_file(OUT_DIR / "stage_b_v6_and_grader_v2_selftest.log"),
            "upload_script_sha256": sha256_file(OUT_DIR / "upload_v6_and_poll_server_gpus.py"),
            "sftp_batch_sha256": sha256_file(OUT_DIR / "sftp_upload_stage_b_v6.batch"),
            "exec_meta_json_sha256": sha256_file(OUT_DIR / "upload_and_poll_exec_meta.json"),
            "poll_json_sha256": sha256_file(OUT_DIR / "server_stage_b_v6_upload_and_gpu_poll.json"),
            "poll_log_sha256": sha256_file(OUT_DIR / "server_stage_b_v6_upload_and_gpu_poll.log"),
        },
        "selftest": selftest,
        "exec_meta": exec_meta,
        "server_poll": poll,
    }
    manifest_p = OUT_DIR / "status7c_watcher_nul_and_grader_pin_manifest.json"
    write_lf(manifest_p, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    ledger: list[dict] = []

    def c(json_path: str, val: object, fmt: str | None = None) -> str:
        s = fmt.format(val) if fmt else str(val)
        ledger.append(
            {
                "index": len(ledger) + 1,
                "source_file": "INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/status7c_watcher_nul_and_grader_pin_manifest.json",
                "json_path": json_path,
                "value": val,
                "rendered": s,
            }
        )
        return s

    g_cases = selftest["grader_pin_cases"]
    env_cases = selftest["environ_script_bytes_cases"]
    w_cases = selftest["bash_watcher_cases"]
    t_cases = selftest["termination_order_cases"]
    gpus = poll["gpus"]

    md_lines = [
        "# STATUS-EXE54R-7C — 채점 래퍼 F SHA 고정값 정정(`v2`) 및 서버 단계 B 감시 스크립트 NUL·종료 순서 수리(`v6`) 보고",
        "",
        "## 0. 한 줄 요약",
        f"- CC 부기 `a1724e38`([NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md](file:///D:/AI/CTS_file/INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md)) 및 Codex 감사 `1647dc9`·`4d84903` 지적 사항을 반영하여, (1) 로컬 채점 래퍼 사본 [codex_grade_local_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/codex_grade_local_exe54r_v2.py)에서 등록된 `F_ids.json` 파일 SHA256(`{c('$.selftest.f_ids_file_sha256', selftest['f_ids_file_sha256'])}`)만 정정하고 CPU 양성(`{c('$.selftest.grader_pin_accepted_count', selftest['grader_pin_accepted_count'])}`건)·음성(`{c('$.selftest.grader_pin_rejected_count', selftest['grader_pin_rejected_count'])}`건) 시험을 마쳤으며, (2) 서버 단계 B 런처 [exe54r_stage_b_server_v6_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/exe54r_stage_b_server_v6_auto.sh)에서 물리적 `0x00` NUL 바이트를 `{c('$.selftest.launcher_v6_nul_byte_count', selftest['launcher_v6_nul_byte_count'])}`개로 제거하고 텍스트 이스케이프(`tr '\\000' ' '` `{c('$.selftest.launcher_v6_tr_octal_escape_count', selftest['launcher_v6_tr_octal_escape_count'])}`곳, `nul_sep = \"\\x00\"` `{c('$.selftest.launcher_v6_py_hex_escape_count', selftest['launcher_v6_py_hex_escape_count'])}`곳), 감시 루프 내부 `$BASHPID` 자기 제외, 소유 Python 자식 PID 기록(`owned_python_pids.list`) 및 종료 순서(Python 자식 먼저 → 셸 wrapper 나중 `SIGTERM`, 최대 `30`초 종료 확인 뒤에만 `~/GPU_CLAIMS.md` 해제)를 구현·검증한 뒤 서버 스테이징 업로드 및 `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 30분 주기 GPU 폴링(가용 허용 GPU `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개)을 기록함.",
        "",
        "## 1. 수행한 것",
        f"1. **로컬 채점 래퍼 F SHA 고정값 정정(`codex_grade_local_exe54r_v2.py`, CC `a1724e38` §1 & Codex `1647dc9` §3.5)**:",
        f"   - [codex_grade_local_exe54r.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX/codex_grade_local_exe54r.py)의 L16 `EXPECTED_F_IDS_SHA256` 값(`ce0fc9fe...`)을 등록된 `F_ids.json` 파일 SHA256(`5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`)로만 변경한 새 사본 [codex_grade_local_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/codex_grade_local_exe54r_v2.py)(`{c('$.selftest.grader_v2_lines', selftest['grader_v2_lines'])}`행, `{c('$.selftest.grader_v2_bytes', selftest['grader_v2_bytes'])}` bytes, `0x00` 바이트 `{c('$.selftest.launcher_v6_nul_byte_count', selftest['launcher_v6_nul_byte_count'])}`개)와 unified diff [codex_grade_exe54r_v1_to_v2.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/codex_grade_exe54r_v1_to_v2.diff)를 작성함.",
        "   - 잠금 채점기 `s5_eval_grader_v2.py` SHA256 검사(`L41-L43`), `math_train_prompts_5000.jsonl` SHA256 검사(`L45-L48`), `1,200`개 고유 ID 수 검사(`L58-L60`), 지정된 `1,200`개 ID만 로드하는 경계 검사(`L64-L77`)는 그대로 유지함.",
        f"   - CPU 자체 시험(`G-PIN` `{c('$.selftest.grader_pin_case_count', selftest['grader_pin_case_count'])}`사례): 등록된 `F_ids.json`(`5ef0cb9f...`) 입력 시 `{c('$.selftest.grader_pin_cases[0].authorized_ids_count', g_cases[0]['authorized_ids_count'])}`개 ID 정상 수락(`accepted = {c('$.selftest.grader_pin_cases[0].accepted', g_cases[0]['accepted'])}`), 다른 SHA 목록(`{c('$.selftest.grader_pin_cases[1].order_sha256', g_cases[1]['order_sha256'])}`) 입력 시 `ValueError`로 즉시 거부(`accepted = {c('$.selftest.grader_pin_cases[1].accepted', g_cases[1]['accepted'])}`)됨을 확인함.",
        "   - 회사 PC RTX 4090에서 진행 중인 `Seed 2047 row6_R_P_const` 생성(`task-121189`)은 중단하지 않고 유지함. 생성 종료 직후 정정 사본(`codex_grade_local_exe54r_v2.py`)으로 채점할 예정이며, 기존 래퍼 호출 실패 기록이 남을 경우 보존하고 즉시 정정 사본으로 재채점함.",
        f"2. **서버 단계 B 감시 스크립트 NUL 바이트 제거 및 종료 순서·자기 제외 수리(`exe54r_stage_b_server_v6_auto.sh`, CC `a1724e38` §2 & Codex `1647dc9` §3.3~3.4)**:",
        f"   - **물리적 `0x00` 바이트 0개 강제**: [exe54r_stage_b_server_v6_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/exe54r_stage_b_server_v6_auto.sh)(`{c('$.selftest.launcher_v6_lines', selftest['launcher_v6_lines'])}`행, `{c('$.selftest.launcher_v6_bytes', selftest['launcher_v6_bytes'])}` bytes)에서 `/proc/$pid/cmdline` NUL 변환은 `L63` `tr '\\000' ' ' < \"$cfile\"` 텍스트 8진수 이스케이프로(`{c('$.selftest.launcher_v6_tr_octal_escape_count', selftest['launcher_v6_tr_octal_escape_count'])}`곳), `/proc/[0-9]*/environ` 및 `cmdline` 파싱은 `L273` `nul_sep = \"\\x00\"` Python 16진수 텍스트 이스케이프로(`{c('$.selftest.launcher_v6_py_hex_escape_count', selftest['launcher_v6_py_hex_escape_count'])}`곳) 작성하여 스크립트 파일 내 `0x00` 바이트 개수가 정확히 `{c('$.selftest.launcher_v6_nul_byte_count', selftest['launcher_v6_nul_byte_count'])}`개임을 로컬 및 서버 양쪽에서 검증함.",
        "   - **감시 루프 내부 `$BASHPID` 자기 제외**: 백그라운드 감시 서브셸(`L327-L355`) 시작 직후 `L328`에서 `WATCHER_SELF_PID=$BASHPID`로 감시 프로세스 자신의 실제 PID를 얻어 `terminate_owned_children \"$WATCHER_SELF_PID\" \"/proc\" 30`(`L339`, `L349`)에 전달하고, `terminate_owned_children`(`L92-L185`)에서 `$LAUNCHER_PID`, `$WATCHER_PID`, `$caller_pid`, `$$`, `${BASHPID:-$$}`를 모두 제외함.",
        "   - **소유 Python 자식 PID 직접 기록 및 Python → 셸 wrapper 순서 종료·최대 30초 대기**: `enc31_latents_exe54r.py`(`L375-L383`, `L560-L568`)와 `g2v13_enc_zstar_run_r3.py`(`L425-L434`, `L610-L619`) 실행 서브셸에서 `exec` 직전 `echo \"$BASHPID\" >> \"$O/owned_python_pids.list\"` 및 부모 `$!` 기록으로 실제 Python 자식 PID를 기록하고, 셸 wrapper 함수(`run_dev25_deq` `L417`/`L444`, `run_f_deq` `L602`/`L629`)의 PID는 `$O/owned_wrapper_pids.list`에 기록함.",
        "   - **종료 순서 및 `~/GPU_CLAIMS.md` 해제 조건(`L103-L204`)**: `terminate_owned_children`는 (1) `owned_python_pids.list`의 Python 자식들에 먼저 `kill -TERM`을 보내고(`L141-L145`), (2) `owned_wrapper_pids.list` 및 `/proc` 하위 셸 wrapper들에 두 번째로 `kill -TERM`을 보낸 뒤(`L146-L150`), (3) 최대 `30`초 동안 1초 간격으로 모든 대상 PID의 `/proc/$p` 소멸 여부를 확인함(`L155-L167`). 만약 `30`초 후에도 살아 있는 소유 자식이 1개라도 남아 있으면 `ORPHAN_REMAINING=1` 및 `$O/ORPHAN_OWNED_CHILD.flag`를 기록하고 `1`을 반환하며(`L179-L183`), `cleanup_and_release_claim`(`L187-L204`)은 `~/GPU_CLAIMS.md`에 `- released_at:`을 기록하지 않고 즉시 실패 종료(`exit 1`)함.",
        "   - **실제 `v6` 스크립트 바이트를 읽는 CPU 자체 시험**:",
        f"     - `/proc/*/environ`·`cmdline` NUL 구분 시험(`{c('$.selftest.environ_script_bytes_case_count', selftest['environ_script_bytes_case_count'])}`사례): `v6` 파일 바이트에서 추출한 Python 코드가 실제 `0x00` 구분 `environ`/`cmdline` 파일에서 유휴 허용 GPU(`rc = {c('$.selftest.environ_script_bytes_cases[0].rc', env_cases[0]['rc'])}`), UUID 충돌(`rc = {c('$.selftest.environ_script_bytes_cases[1].rc', env_cases[1]['rc'])}`), 정수 인덱스 충돌(`rc = {c('$.selftest.environ_script_bytes_cases[2].rc', env_cases[2]['rc'])}`)을 정확히 구분함.",
        f"     - 감시 명령줄·PID 허용/거부 시험(`{c('$.selftest.bash_watcher_case_count', selftest['bash_watcher_case_count'])}`사례): `v6` 파일 바이트에서 추출한 bash 함수(`read_proc_cmdline_spaces`, `is_owned_stage_b_cmd_and_pid`)가 실제 `0x00` 구분 `cmdline` 파일과 `owned_python_pids.list`를 읽어 소유 자식 `{c('$.selftest.bash_watcher_accepted_count', selftest['bash_watcher_accepted_count'])}`건을 허용(조상 사슬 유무와 무관하게 `owned_python_pids.list` 등재 시 허용 포함)하고 비소유·타출력경로·비관련 프로세스 `{c('$.selftest.bash_watcher_rejected_count', selftest['bash_watcher_rejected_count'])}`건을 거부함.",
        f"     - 종료 순서 및 잔여 자식 차단 시험(`python_first_then_wrapper_verified = {c('$.selftest.python_first_then_wrapper_verified', selftest['python_first_then_wrapper_verified'])}`, `orphan_blocks_claim_release_verified = {c('$.selftest.orphan_blocks_claim_release_verified', selftest['orphan_blocks_claim_release_verified'])}`): `v6` 파일 바이트의 `terminate_owned_children` 실행 시 신호 전송 로그가 Python 자식(`1020`, `1021`) → 셸 wrapper(`1010`) 순서(`{c('$.selftest.termination_order_cases[1]', t_cases[1])}`)로 기록되고 감시 자신(`caller=1099`)은 제외되며, 자식이 종료된 경우 `{c('$.selftest.termination_order_cases[0]', t_cases[0])}`으로 해제되나 미종료 자식이 남으면 `{c('$.selftest.termination_order_cases[4]', t_cases[4])}`(`{c('$.selftest.termination_order_cases[3]', t_cases[3])}`)로 `ORPHAN_OWNED_CHILD.flag`를 생성하고 클레임 해제를 차단함을 확인함.",
        f"3. **서버 스테이징 업로드 및 `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 30분 주기 GPU 폴링**:",
        f"   - `shared/cts_ssh.py`를 통해 `exe54r_stage_b_server_v6_auto.sh`와 `SHA256SUMS_stage_b_v6_auto.txt`를 서버 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/`에 업로드(`sftp_rc = {c('$.exec_meta.sftp_rc', exec_meta['sftp_rc'])}`)하고, 62초 대기 후 단일 SSH 호출(`ssh_rc = {c('$.exec_meta.ssh_rc', exec_meta['ssh_rc'])}`)로 서버상 `sha256sum -c`, `bash -n`, 원격 파일 `0x00` 바이트 수(`{c('$.server_poll.remote_v6_nul_byte_count', poll['remote_v6_nul_byte_count'])}`개) 검증 및 GPU `0~7` 상태 폴링을 수행함.",
        f"   - `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 기준 허용 GPU(`1, 3, 4, 5, 6, 7`) 6개 모두 외부 작업이 점유 중이어서 가용 허용 GPU 수는 `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개이며 자동 시작은 트리거되지 않음(`autostart_triggered = {c('$.server_poll.autostart_triggered', poll['autostart_triggered'])}`).",
        "",
        "## 2. 결과 표(숫자만)",
        "",
        "### 2.1 채점 래퍼 `codex_grade_local_exe54r_v2.py` CPU 양성·음성 시험 결과",
        "| 시험 사례 ID | 입력 문항 순서 파일 SHA256 | 허용 여부 (`accepted`) | 로드된 승인 문항 수 (`authorized_ids_count`) |",
        "|---|---|---:|---:|",
    ]

    for idx_g, gc in enumerate(g_cases):
        md_lines.append(
            f"| `{gc['case']}` | `{c(f'$.selftest.grader_pin_cases[{idx_g}].order_sha256', gc['order_sha256'])}` | `{c(f'$.selftest.grader_pin_cases[{idx_g}].accepted', gc['accepted'])}` | `{c(f'$.selftest.grader_pin_cases[{idx_g}].authorized_ids_count', gc['authorized_ids_count'])}` |"
        )

    md_lines.extend(
        [
            "",
            "### 2.2 `exe54r_stage_b_server_v6_auto.sh` 실제 스크립트 바이트 기반 CPU 자체 시험 요약",
            "| 시험 구분 | 사례 수 | 수락/거부 또는 확인 지표 | 수치 |",
            "|---|---:|---|---:|",
            f"| 스크립트 물리적 `0x00` NUL 바이트 검사 | `{c('$.selftest.launcher_v6_lines', selftest['launcher_v6_lines'])}`행 | 로컬 및 서버 `0x00` 바이트 수 | `{c('$.selftest.launcher_v6_nul_byte_count', selftest['launcher_v6_nul_byte_count'])}` / `{c('$.server_poll.remote_v6_nul_byte_count', poll['remote_v6_nul_byte_count'])}` |",
            f"| 텍스트 이스케이프 토큰 검사 | `{c('$.selftest.launcher_v6_bytes', selftest['launcher_v6_bytes'])}`B | `tr '\\000' ' '` 수 / `nul_sep = \"\\x00\"` 수 | `{c('$.selftest.launcher_v6_tr_octal_escape_count', selftest['launcher_v6_tr_octal_escape_count'])}` / `{c('$.selftest.launcher_v6_py_hex_escape_count', selftest['launcher_v6_py_hex_escape_count'])}` |",
            f"| `/proc/*/environ`·`cmdline` NUL 바이트 파싱 | `{c('$.selftest.environ_script_bytes_case_count', selftest['environ_script_bytes_case_count'])}` | 유휴 `rc` / UUID 충돌 `rc` / 인덱스 충돌 `rc` | `{c('$.selftest.environ_script_bytes_cases[0].rc', env_cases[0]['rc'])}` / `{c('$.selftest.environ_script_bytes_cases[1].rc', env_cases[1]['rc'])}` / `{c('$.selftest.environ_script_bytes_cases[2].rc', env_cases[2]['rc'])}` |",
            f"| 감시 루프 `cmdline`·`owned_python_pids.list` 판별 | `{c('$.selftest.bash_watcher_case_count', selftest['bash_watcher_case_count'])}` | 소유 허용 수 / 비소유·외부 거부 수 | `{c('$.selftest.bash_watcher_accepted_count', selftest['bash_watcher_accepted_count'])}` / `{c('$.selftest.bash_watcher_rejected_count', selftest['bash_watcher_rejected_count'])}` |",
            f"| 종료 순서(`Python → wrapper`) 및 클레임 해제 | `2` | 순서 검증 / 미종료 자식 클레임 해제 차단 검증 | `{c('$.selftest.python_first_then_wrapper_verified', selftest['python_first_then_wrapper_verified'])}` / `{c('$.selftest.orphan_blocks_claim_release_verified', selftest['orphan_blocks_claim_release_verified'])}` |",
            "",
            f"### 2.3 서버 `cts-server` GPU `0~7` 상태 폴링표 (`{c('$.server_poll.poll_ts', poll['poll_ts'])}`)",
            "| GPU index | GPU UUID | PCI bus ID | 정책 허용 (`allowed`) | 사용 메모리 (MiB) | 전체 메모리 (MiB) | compute-apps 수 | `/proc/*/environ` 매칭 수 | 가용 판정 (`eligible`) |",
            "|---:|---|---|---|---:|---:|---:|---:|---|",
        ]
    )

    for i, g in enumerate(gpus):
        md_lines.append(
            f"| `{c(f'$.server_poll.gpus[{i}].index', g['index'])}` | `{g['uuid']}` | `{g['pci_bus_id']}` | `{c(f'$.server_poll.gpus[{i}].allowed_by_policy', g['allowed_by_policy'])}` | `{c(f'$.server_poll.gpus[{i}].mem_used_mib', g['mem_used_mib'])}` | `{c(f'$.server_poll.gpus[{i}].mem_total_mib', g['mem_total_mib'])}` | `{c(f'$.server_poll.gpus[{i}].compute_apps_count', g['compute_apps_count'])}` | `{c(f'$.server_poll.gpus[{i}].matching_environ_count', g['matching_environ_count'])}` | `{c(f'$.server_poll.gpus[{i}].eligible_for_autostart', g['eligible_for_autostart'])}` |"
        )

    md_lines.extend(
        [
            "",
            "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
            "- 직전 `STATUS-7B`의 [codex_grade_local_exe54r.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX/codex_grade_local_exe54r.py) L16 `EXPECTED_F_IDS_SHA256`(`ce0fc9fe...`) 불일치 및 [exe54r_stage_b_server_v5_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7B-STAGE-B-V5-RESUME-WATCH-FIX/exe54r_stage_b_server_v5_auto.sh) L179·L181·L239의 물리적 `0x00` 바이트 3개와 감시 종료 순서 문제는 본 보고의 [codex_grade_local_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/codex_grade_local_exe54r_v2.py) 및 [exe54r_stage_b_server_v6_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/exe54r_stage_b_server_v6_auto.sh)에서 모두 수리되었으며, 기존 파일은 규칙 3에 따라 수정하지 않고 보존함.",
            "- 현재 회사 PC RTX 4090에서 실행 중인 `task-121189`([run_and_grade_seed2047_pconst_f1200_r1.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200/run_and_grade_seed2047_pconst_f1200_r1.py))는 생성 종료 후 내부 2단계에서 구 래퍼(`codex_grade_local_exe54r.py`)를 호출하도록 작성되어 있어 해당 호출은 `EXPECTED_F_IDS_SHA256` 불일치로 종료될 예정임. CC `a1724e38` §1 지시에 따라 생성 중인 프로세스는 중단하지 않고, 생성 종료 직후 해당 실패 로그를 보존한 채 정정 사본([codex_grade_local_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200/codex_grade_local_exe54r_v2.py))으로 즉시 채점함.",
            "",
            "## 4. 하지 못한 것과 이유",
            f"- **서버 단계 B 자동 시작 대기**: `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 폴링 시점에 허용 GPU(`1, 3, 4, 5, 6, 7`) 6개 모두 외부 작업이 점유 중이어서(가용 `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개) 단계 B를 시작하지 못함. 30분 주기 폴링을 계속 수행하여 가용 허용 GPU가 생기는 즉시 `exe54r_stage_b_server_v6_auto.sh`로 자동 시작함.",
            "- **회사 PC 단계 C `Z_matched` / `Z_shuffled` 6행 및 H2 비교 통계 미산출**: 서버 단계 B의 `encF.pt`·`zstarF.pt` 산출 전이므로 `Z_matched`·`Z_shuffled` 6행은 대기 중이며, CC `122f783` §2.2에 따라 H1 6행이 모두 나오기 전까지 H2(`P_const - pure`) 비교 통계는 계산하지 않음.",
            "",
            "## 5. 재현 명령",
            "```powershell",
            "# 1. 로컬 v6 런처 및 v2 채점 래퍼 생성·diff·CPU 자체 시험",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX\\prepare_and_test_stage_b_v6.py",
            "",
            "# 2. 서버 스테이징 업로드 및 30분 주기 GPU 가용성 폴링",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX\\upload_v6_and_poll_server_gpus.py",
            "",
            "# 3. STATUS-7C 보고서 및 CITATION-LEDGER 생성",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX\\cite_exe54r_status7c.py",
            "```",
            "",
            "## 6. 산출물 SHA256",
            f"- `AGENTS.md`: `{c('$.hashes.agents_md_sha256', manifest['hashes']['agents_md_sha256'])}`",
            f"- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `{c('$.hashes.exe54r_md_sha256', manifest['hashes']['exe54r_md_sha256'])}`",
            f"- `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md`: `{c('$.hashes.cc_decision_no_server_reorder_sha256', manifest['hashes']['cc_decision_no_server_reorder_sha256'])}`",
            f"- `NOTE-CC-EXE54R-RESUME-FIX-BEFORE-AUTOSTART-20261106.md`: `{c('$.hashes.cc_note_resume_fix_sha256', manifest['hashes']['cc_note_resume_fix_sha256'])}`",
            f"- `NOTE-CC-EXE54R-GRADER-PIN-AND-WATCHER-NUL-20261106.md`: `{c('$.hashes.cc_note_grader_watcher_sha256', manifest['hashes']['cc_note_grader_watcher_sha256'])}`",
            f"- `OUTBOX/20261106-EXE54R-STATUS7B-DELTA/REPLY-CC-AG.md`: `{c('$.hashes.codex_audit_7b_sha256', manifest['hashes']['codex_audit_7b_sha256'])}`",
            f"- `OUTBOX/20261106-EXE54R-CC-GRADER-WATCH-DELTA/REPLY-CC-AG.md`: `{c('$.hashes.codex_audit_cc_delta_sha256', manifest['hashes']['codex_audit_cc_delta_sha256'])}`",
            f"- `exe54r_stage_b_server_v6_auto.sh`: `{c('$.hashes.launcher_v6_auto_sha256', manifest['hashes']['launcher_v6_auto_sha256'])}`",
            f"- `v5_auto_to_v6_auto.diff`: `{c('$.hashes.diff_v5_to_v6_sha256', manifest['hashes']['diff_v5_to_v6_sha256'])}`",
            f"- `SHA256SUMS_stage_b_v6_auto.txt`: `{c('$.hashes.stage_sums_v6_sha256', manifest['hashes']['stage_sums_v6_sha256'])}`",
            f"- `codex_grade_local_exe54r_v2.py`: `{c('$.hashes.grader_v2_sha256', manifest['hashes']['grader_v2_sha256'])}`",
            f"- `codex_grade_exe54r_v1_to_v2.diff`: `{c('$.hashes.diff_grader_v1_to_v2_sha256', manifest['hashes']['diff_grader_v1_to_v2_sha256'])}`",
            f"- `prepare_and_test_stage_b_v6.py`: `{c('$.hashes.prepare_script_sha256', manifest['hashes']['prepare_script_sha256'])}`",
            f"- `stage_b_v6_and_grader_v2_selftest.json`: `{c('$.hashes.selftest_json_sha256', manifest['hashes']['selftest_json_sha256'])}`",
            f"- `stage_b_v6_and_grader_v2_selftest.log`: `{c('$.hashes.selftest_log_sha256', manifest['hashes']['selftest_log_sha256'])}`",
            f"- `upload_v6_and_poll_server_gpus.py`: `{c('$.hashes.upload_script_sha256', manifest['hashes']['upload_script_sha256'])}`",
            f"- `sftp_upload_stage_b_v6.batch`: `{c('$.hashes.sftp_batch_sha256', manifest['hashes']['sftp_batch_sha256'])}`",
            f"- `upload_and_poll_exec_meta.json`: `{c('$.hashes.exec_meta_json_sha256', manifest['hashes']['exec_meta_json_sha256'])}`",
            f"- `server_stage_b_v6_upload_and_gpu_poll.json`: `{c('$.hashes.poll_json_sha256', manifest['hashes']['poll_json_sha256'])}`",
            f"- `server_stage_b_v6_upload_and_gpu_poll.log`: `{c('$.hashes.poll_log_sha256', manifest['hashes']['poll_log_sha256'])}`",
            f"- `status7c_watcher_nul_and_grader_pin_manifest.json`: `{sha256_file(manifest_p)}`",
            "",
            "## 7. 의견(판정 아님)",
            "- CC `a1724e38` 및 Codex `1647dc9`·`4d84903`에서 요구된 채점 래퍼 F 고정값 정정(`v2`)과 서버 단계 B 감시 스크립트(`v6`)의 물리적 NUL 바이트 제거·자기 제외·종료 순서·클레임 해제 보호가 모두 구현 및 검증되어 서버 스테이징에 반영되었음.",
            "- 이어서 30분 주기로 서버 GPU 가용성을 계속 감시하는 동시에, 회사 PC RTX 4090에서 진행 중인 `Seed 2047 row6_R_P_const` 생성이 끝나는 대로 `codex_grade_local_exe54r_v2.py`로 채점하고 다음 보조 행(`Seed 2049 row6_R_P_const`)을 연속 실행하겠음.",
            "",
        ]
    )

    md_text = "\n".join(md_lines)
    for forbidden in ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]:
        if forbidden in md_text:
            raise ValueError(f"Forbidden word '{forbidden}' found in markdown!")

    md_p = OUT_DIR / "STATUS-EXE54R-7C-WATCHER-NUL-AND-GRADER-PIN-FIX.md"
    write_lf(md_p, md_text)

    ledger_obj = {
        "report_file": "INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/STATUS-EXE54R-7C-WATCHER-NUL-AND-GRADER-PIN-FIX.md",
        "report_sha256": sha256_file(md_p),
        "manifest_file": "INBOX/20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX/status7c_watcher_nul_and_grader_pin_manifest.json",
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
    print(json.dumps({"status": "OK", "report_sha256": ledger_obj["report_sha256"], "citations": len(ledger), "sha256sums_entries": len(sums_lines)}))


if __name__ == "__main__":
    main()
