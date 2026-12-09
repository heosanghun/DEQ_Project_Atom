#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate STATUS-EXE54R-7E report, CITATION-LEDGER.json, and SHA256SUMS.txt (CC b84c0b12, Codex 944bf4b/3c8375f)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP")
STATUS7D_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7D-WATCHER-OWNERSHIP-AND-POLL-NA-FIX")
STATUS7C_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX")
STATUS5_STAGE = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25\server_stage")
STATUS1_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT")
ENC21_DIR = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\enc21")
AGENTS_MD = Path(r"D:\AI\cts\AGENTS.md")
EXE54R_MD = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md")
CC_DECISION_NO_SERVER_REORDER = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md"
)
CC_NOTE_WATCHER_OWNERSHIP = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md"
)
CC_DECISION_COOPERATIVE_STOP = Path(
    r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md"
)
CODEX_AUDIT_7D = Path(r"D:\AI\CTS_file\OUTBOX\20261106-EXE54R-STATUS7D-DELTA\REPLY-CC-AG.md")
CODEX_AUDIT_CC_V8 = Path(r"D:\AI\CTS_file\OUTBOX\20261106-EXE54R-CC-COOPERATIVE-STOP-DELTA\REPLY-CC-AG.md")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_lf(path: Path, text: str) -> None:
    b = text.replace("\r\n", "\n").encode("utf-8")
    if b"\x00" in b:
        raise ValueError(f"Refusing to write NUL byte into {path}")
    path.write_bytes(b)


def main() -> None:
    selftest = json.loads((OUT_DIR / "stage_b_v8_selftest.json").read_text(encoding="utf-8"))
    poll = json.loads((OUT_DIR / "server_stage_b_v8_upload_and_gpu_poll.json").read_text(encoding="utf-8"))
    exec_meta = json.loads((OUT_DIR / "upload_v8_and_poll_exec_meta.json").read_text(encoding="utf-8"))

    v8_sh_p = OUT_DIR / "exe54r_stage_b_server_v8_auto.sh"
    enc_v2_p = OUT_DIR / "enc31_latents_exe54r_v2.py"
    g2v13_v2_p = OUT_DIR / "g2v13_enc_zstar_run_r3_exe54r_v2.py"

    file_stats = {
        "v8_sh_lines": len(v8_sh_p.read_text(encoding="utf-8").splitlines()),
        "v8_sh_bytes": v8_sh_p.stat().st_size,
        "enc_v2_lines": len(enc_v2_p.read_text(encoding="utf-8").splitlines()),
        "enc_v2_bytes": enc_v2_p.stat().st_size,
        "g2v13_v2_lines": len(g2v13_v2_p.read_text(encoding="utf-8").splitlines()),
        "g2v13_v2_bytes": g2v13_v2_p.stat().st_size,
    }

    manifest = {
        "directive": "EXE-261106-54R",
        "phase": "STATUS-EXE54R-7E-STAGE-B-V8-COOPERATIVE-STOP",
        "cc_decision_no_server_reorder_commit": "122f7836359d32e90aa37c43a20d58124932c3af",
        "cc_note_watcher_ownership_commit": "598f3d9368ca584df517b57c485baaadaf84211e",
        "ag_status7d_commit": "76c230bf891a27f3e4cacfb0d5e3e66b1095f5c0",
        "codex_audit_7d_commit": "944bf4bea60a0e16d3906c813001074466e3f32a",
        "cc_decision_cooperative_stop_commit": "b84c0b121e7e864f131b915dc15b948935c1a794",
        "codex_audit_cc_v8_commit": "3c8375f07c1f9d3c0650c271bd7358053d925f39",
        "file_stats": file_stats,
        "hashes": {
            "agents_md_sha256": sha256_file(AGENTS_MD),
            "exe54r_md_sha256": sha256_file(EXE54R_MD),
            "cc_decision_no_server_reorder_sha256": sha256_file(CC_DECISION_NO_SERVER_REORDER),
            "cc_note_watcher_ownership_sha256": sha256_file(CC_NOTE_WATCHER_OWNERSHIP),
            "cc_decision_cooperative_stop_sha256": sha256_file(CC_DECISION_COOPERATIVE_STOP),
            "codex_audit_7d_sha256": sha256_file(CODEX_AUDIT_7D),
            "codex_audit_cc_v8_sha256": sha256_file(CODEX_AUDIT_CC_V8),
            "f_ids_json_sha256": sha256_file(STATUS1_DIR / "F_ids.json"),
            "enc31_v1_sha256": sha256_file(STATUS5_STAGE / "enc31_latents_exe54r.py"),
            "enc31_v2_sha256": sha256_file(enc_v2_p),
            "diff_enc31_v1_to_v2_sha256": sha256_file(OUT_DIR / "enc31_v1_to_v2.diff"),
            "g2v13_r3_sha256": sha256_file(ENC21_DIR / "g2v13_enc_zstar_run_r3.py"),
            "g2v13_v2_sha256": sha256_file(g2v13_v2_p),
            "diff_g2v13_r3_to_v2_sha256": sha256_file(OUT_DIR / "g2v13_r3_to_exe54r_v2.diff"),
            "launcher_v7_r3_auto_sha256": sha256_file(STATUS7D_DIR / "exe54r_stage_b_server_v7_r3_auto.sh"),
            "launcher_v8_auto_sha256": sha256_file(v8_sh_p),
            "diff_v7_r3_to_v8_sha256": sha256_file(OUT_DIR / "v7_r3_auto_to_v8_auto.diff"),
            "diff_v6_to_v8_sha256": sha256_file(OUT_DIR / "v6_auto_to_v8_auto.diff"),
            "stage_sums_v8_sha256": sha256_file(OUT_DIR / "SHA256SUMS_stage_b_v8_auto.txt"),
            "prepare_script_v8_sha256": sha256_file(OUT_DIR / "prepare_and_test_stage_b_v8.py"),
            "selftest_v8_json_sha256": sha256_file(OUT_DIR / "stage_b_v8_selftest.json"),
            "selftest_v8_log_sha256": sha256_file(OUT_DIR / "stage_b_v8_selftest.log"),
            "upload_script_v8_sha256": sha256_file(OUT_DIR / "upload_v8_and_poll_server_gpus.py"),
            "sftp_batch_v8_sha256": sha256_file(OUT_DIR / "sftp_upload_stage_b_v8.batch"),
            "exec_meta_json_sha256": sha256_file(OUT_DIR / "upload_v8_and_poll_exec_meta.json"),
            "poll_json_sha256": sha256_file(OUT_DIR / "server_stage_b_v8_upload_and_gpu_poll.json"),
            "poll_log_sha256": sha256_file(OUT_DIR / "server_stage_b_v8_upload_and_gpu_poll.log"),
        },
        "selftest": selftest,
        "exec_meta": exec_meta,
        "server_poll": poll,
    }
    manifest_p = OUT_DIR / "status7e_stage_b_v8_cooperative_stop_manifest.json"
    write_lf(manifest_p, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    ledger: list[dict] = []

    def c(json_path: str, val: object, fmt: str | None = None) -> str:
        s = fmt.format(val) if fmt else str(val)
        ledger.append(
            {
                "index": len(ledger) + 1,
                "source_file": "INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/status7e_stage_b_v8_cooperative_stop_manifest.json",
                "json_path": json_path,
                "value": val,
                "rendered": s,
            }
        )
        return s

    t1 = selftest["test1_static_audit"]
    t2 = selftest["test2_cooperative_stop_sequence"]
    t3 = selftest["test3_alive_pid_blocks_release"]
    t4 = selftest["test4_fresh_pretrap_rejection"]
    t5 = selftest["test5_watcher_stop_creation"]
    t6 = selftest["test6_actual_scripts_stop_and_resume"]
    gpus = poll["gpus"]

    md_lines = [
        "# STATUS-EXE54R-7E — 서버 단계 B 중단 방식 `STOP` 파일 기반 자진 종료(`v8`) 전환·CPU 자체 시험 및 30분 주기 GPU 폴링 보고",
        "",
        "## 0. 한 줄 요약",
        f"- CC 결정 `b84c0b12`([DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md](file:///D:/AI/CTS_file/INBOX/20261025-0210-CC-x8a-rootcause/DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md)) 및 Codex 감사 `944bf4b`·`3c8375f`에 따라, 신호 기반 종료(`terminate_owned_children` 및 `kill`/`pkill`)를 전면 제거하고 `STOP` 파일 기반 자진 종료(`rc = 3`)·Python 직접 실행(`nohup \"$PY\" -B ... &`)·자기 PID/run ID 기록(`$O/pids/<shard>.pid`)·모든 기록 PID `/proc/<pid>` 소멸 확인(최대 `{c('$.selftest.test1_static_audit.wait_max_sec_default', t1['wait_max_sec_default'])}`초 = 30분 대기) 후 등록부 해제 구조로 전환한 [exe54r_stage_b_server_v8_auto.sh](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/exe54r_stage_b_server_v8_auto.sh)(`{c('$.file_stats.v8_sh_lines', file_stats['v8_sh_lines'])}`행, `{c('$.file_stats.v8_sh_bytes', file_stats['v8_sh_bytes'])}` bytes, `0x00` 바이트 `{c('$.selftest.test1_static_audit.v8_sh_nul_byte_count', t1['v8_sh_nul_byte_count'])}`개, `kill`/`pkill` `{c('$.selftest.test1_static_audit.v8_sh_kill_or_pkill_token_count', t1['v8_sh_kill_or_pkill_token_count'])}`개)와 E·Z 계산 사본 [enc31_latents_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/enc31_latents_exe54r_v2.py)·[g2v13_enc_zstar_run_r3_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/g2v13_enc_zstar_run_r3_exe54r_v2.py) 및 diff를 작성·검증한 뒤, 서버 스테이징 업로드 및 `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 폴링(GPU `1, 3` 실측 `cuda_probe_rc = {c('$.server_poll.gpus[1].cuda_probe_rc', gpus[1]['cuda_probe_rc'])}`, `cuda_is_available = {c('$.server_poll.gpus[1].cuda_is_available', gpus[1]['cuda_is_available'])}`, 가용 허용 GPU `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개)을 기록함.",
        "",
        "## 1. 수행한 것",
        "1. **E·Z 계산 사본에 자기 PID/run ID 기록 및 25문항 조각 저장 직후 `STOP` 확인 자진 종료(`rc = 3`) 추가 (CC `b84c0b12` §2.2~§2.3)**:",
        f"   - [enc31_latents_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/enc31_latents_exe54r_v2.py)(`{c('$.file_stats.enc_v2_lines', file_stats['enc_v2_lines'])}`행, `{c('$.file_stats.enc_v2_bytes', file_stats['enc_v2_bytes'])}` bytes, diff: [enc31_v1_to_v2.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/enc31_v1_to_v2.diff))와 [g2v13_enc_zstar_run_r3_exe54r_v2.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/g2v13_enc_zstar_run_r3_exe54r_v2.py)(`{c('$.file_stats.g2v13_v2_lines', file_stats['g2v13_v2_lines'])}`행, `{c('$.file_stats.g2v13_v2_bytes', file_stats['g2v13_v2_bytes'])}` bytes, diff: [g2v13_r3_to_exe54r_v2.diff](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/g2v13_r3_to_exe54r_v2.diff))를 작성함.",
        "   - 두 스크립트 모두 시작 시(`main()` 초반, GPU 모델 적재 전) 출력 폴더 내 `$O/pids/<shard>.pid` 파일에 `{\"pid\": os.getpid(), \"run_id\": os.environ.get(\"CTS_STAGE_B_RUN_ID\", \"\"), \"shard\": shard_tag, \"out\": ...}`를 기록함.",
        "   - 두 스크립트 모두 `--chunk 25` 단위로 `<out>.partNNNN.pt` 조각을 저장한 직후 `$O/STOP` 파일 존재 여부를 확인하여, 존재하면 `[STOP] ... exiting with rc=3`을 출력하고 `sys.exit(3)`으로 종료함. 계산식·입력·최종 저장 형식(`q{idx:04d}`, `meta.json`)은 변경하지 않음.",
        "2. **런처 `exe54r_stage_b_server_v8_auto.sh` 신호 제거·직접 실행·30분 대기 후 등록부 해제 구현 (CC `b84c0b12` §2.1, §2.4~§2.6 & Codex `3c8375f` L27~L36)**:",
        "   - **감시(`L325-L361`)**: 30초마다 사용 중인 허용 GPU(`TARGET_UUIDS`)를 조회하여 비CTS 프로세스가 발견되거나 `nvidia-smi` 조회가 실패하면 이번 실행 출력 폴더에 `$O/STOP`(및 `NON_CTS_GPU_INTRUSION.flag` 또는 `WATCHER_ERROR.flag`) 파일만 만들고 종료함. 어떤 프로세스에도 신호를 보내지 않음.",
        f"   - **wrapper 함수 제거 및 직접 실행(`L377`, `L424`, `L533`, `L579`)**: 옛 `run_dev25_deq`, `run_f_deq` 셸 함수와 서브셸 래퍼를 모두 제거(출현 횟수 `{c('$.selftest.test1_static_audit.v8_sh_wrapper_function_count', t1['v8_sh_wrapper_function_count'])}`회)하고, 4개 실행 지점(`DEV25_E`, `DEV25_Z`, `F_E`, `F_Z`) 모두 `CUDA_VISIBLE_DEVICES=... CTS_STAGE_B_RUN_ID=\"$RUN_INSTANCE_ID\" nohup \"$PY\" -B \"$STAGE/...\" ... &`로 직접 실행(출현 횟수 `{c('$.selftest.test1_static_audit.v8_sh_direct_nohup_python_launch_count', t1['v8_sh_direct_nohup_python_launch_count'])}`회)함.",
        "   - **`rc = 3` 중단 상태 구분(`L389`, `L445`, `L545`, `L600`)**: Codex `3c8375f` L34에 따라 계산 프로세스가 `rc = 3`으로 종료되면 `STOP`에 의한 의도된 중단으로 기록하고 즉시 실패 종료하며, 정상 종료(`rc = 0`)나 재현 기준 충족으로 취급하지 않음. 또한 `merge_and_manifest_f1200_server_v4.py` 호출 인수(`--out_dir`, `--stage_dir`, `--f_ids`, `--enc_f`, `--zstar_f`, `--num_shards`, `--gpus_used_csv`)와 `--chunk 25`를 정합하게 고정함.",
        f"   - **등록부 해제 조건(`L135-L189`)**: `terminate_owned_children` 및 모든 `kill`/`pkill` 호출을 제거(출현 횟수 `{c('$.selftest.test1_static_audit.v8_sh_kill_or_pkill_token_count', t1['v8_sh_kill_or_pkill_token_count'])}`회, 부분 문자열 `'kill'` `{c('$.selftest.test1_static_audit.v8_sh_kill_substring_count', t1['v8_sh_kill_substring_count'])}`회)함. `cleanup_and_release_claim`은 `$O/pids/*.pid`에 기록된 모든 PID에 대해 `/proc/<pid>` 디렉터리가 모두 없어질 때까지 최대 `{c('$.selftest.test1_static_audit.wait_max_sec_default', t1['wait_max_sec_default'])}`초(30분) 대기한 뒤에만 `~/GPU_CLAIMS.md`에 `- released_at:`을 덧붙임. 대기 한도 후에도 살아 있는 PID가 남으면 `$O/STILL_ALIVE_PID.flag`를 기록하고 등록부를 해제하지 않은 채 `rc = 1`로 실패함.",
        "   - **기존 보호 조건 유지**: `fresh` 모드에서 기존 출력 폴더 거부 시 `EXIT` 트랩 설치 전 즉시 종료(`L209-L227`), `[N/A]` 응답의 `unavailable_NA` 분리 기록 및 `< 1024` MiB + `torch.cuda.is_available()` 유휴 판정(`L245-L301`)을 그대로 유지함.",
        "3. **CC `b84c0b12` §3 요구 자체 검사 6건 수행 ([prepare_and_test_stage_b_v8.py](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/prepare_and_test_stage_b_v8.py) → [stage_b_v8_selftest.json](file:///D:/AI/CTS_file/INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/stage_b_v8_selftest.json))**:",
        f"   - **검사 1 (`test1_static_audit`)**: `bash -n` 구문 검사 `rc = {c('$.selftest.test1_static_audit.bash_syntax_rc', t1['bash_syntax_rc'])}`, `v8` 런처·`enc31_v2`·`g2v13_v2` 내 `0x00` NUL 바이트 각 `{c('$.selftest.test1_static_audit.v8_sh_nul_byte_count', t1['v8_sh_nul_byte_count'])} / {c('$.selftest.test1_static_audit.enc31_v2_nul_byte_count', t1['enc31_v2_nul_byte_count'])} / {c('$.selftest.test1_static_audit.g2v13_v2_nul_byte_count', t1['g2v13_v2_nul_byte_count'])}`개, `kill`/`pkill` 토큰 `{c('$.selftest.test1_static_audit.v8_sh_kill_or_pkill_token_count', t1['v8_sh_kill_or_pkill_token_count'])}`개(부분 문자열 `{c('$.selftest.test1_static_audit.v8_sh_kill_substring_count', t1['v8_sh_kill_substring_count'])}`개), `terminate_owned_children` `{c('$.selftest.test1_static_audit.v8_sh_terminate_owned_children_count', t1['v8_sh_terminate_owned_children_count'])}`개, 셸 wrapper 함수 `{c('$.selftest.test1_static_audit.v8_sh_wrapper_function_count', t1['v8_sh_wrapper_function_count'])}`개.",
        f"   - **검사 2 (`test2_cooperative_stop_sequence`)**: 가짜 계산 스크립트(`mock_compute_shard.py`)를 `nohup \"$PY\" -B ... &`로 띄운 뒤 `STOP` 파일 생성 시, 사건 순서가 `{c('$.selftest.test2_cooperative_stop_sequence.event_sequence', t2['event_sequence'])}`(단조 증가 타임스탬프 `{c('$.selftest.test2_cooperative_stop_sequence.chronological_order_verified', t2['chronological_order_verified'])}`)로 일어나며, `{c('$.selftest.test2_cooperative_stop_sequence.saved_part_items_count', t2['saved_part_items_count'])}`문항 조각(`.part0000.pt`) 저장 직후 `rc = {c('$.selftest.test2_cooperative_stop_sequence.shard_exit_rc', t2['shard_exit_rc'])}`으로 종료(최종 `.pt` 미생성 `{c('$.selftest.test2_cooperative_stop_sequence.final_pt_exists', t2['final_pt_exists'])}`)되고 `/proc/<pid>` 소멸 후 등록부에 `- released_at:`이 `{c('$.selftest.test2_cooperative_stop_sequence.claims_released_at_count', t2['claims_released_at_count'])}`회 기록됨(`cleanup_rc = {c('$.selftest.test2_cooperative_stop_sequence.cleanup_rc', t2['cleanup_rc'])}`).",
        f"   - **검사 3 (`test3_alive_pid_blocks_release`)**: `$O/pids/zstarF_s0.pid`의 PID(`{c('$.selftest.test3_alive_pid_blocks_release.alive_pid', t3['alive_pid'])}`)가 대기 한도 후에도 `/proc`에 남아 있을 때, `cleanup_and_release_claim`이 `rc = {c('$.selftest.test3_alive_pid_blocks_release.cleanup_rc', t3['cleanup_rc'])}`을 반환하고 `STILL_ALIVE_PID.flag` 작성(`{c('$.selftest.test3_alive_pid_blocks_release.still_alive_flag_written', t3['still_alive_flag_written'])}`) 및 등록부 해제를 차단(`released_at` 추가 `{c('$.selftest.test3_alive_pid_blocks_release.claims_released_at_count', t3['claims_released_at_count'])}`회, 파일 무변경 `{c('$.selftest.test3_alive_pid_blocks_release.claims_file_unmodified', t3['claims_file_unmodified'])}`)함을 확인함.",
        f"   - **검사 4 (`test4_fresh_pretrap_rejection`)**: 기존 폴더가 있는 상태에서 `fresh` 실행 시 `rc = {c('$.selftest.test4_fresh_pretrap_rejection.fresh_existing_dir_rc', t4['fresh_existing_dir_rc'])}`로 종료되고 `cleanup` 미호출(`{c('$.selftest.test4_fresh_pretrap_rejection.cleanup_called', t4['cleanup_called'])}`), 등록부 무변경(`{c('$.selftest.test4_fresh_pretrap_rejection.claims_file_unmodified', t4['claims_file_unmodified'])}`)을 확인함.",
        f"   - **검사 5 (`test5_watcher_stop_creation`)**: 감시 함수가 소유 PID(`11111`)는 수락(`{c('$.selftest.test5_watcher_stop_creation.owned_pid_11111_accepted', t5['owned_pid_11111_accepted'])}`)하고 비CTS 외부 PID(`99999`) 발견 시 신호 `{c('$.selftest.test5_watcher_stop_creation.signals_sent_count', t5['signals_sent_count'])}`회로 `$O/STOP` 파일만 생성(`{c('$.selftest.test5_watcher_stop_creation.stop_file_created_on_foreign_pid', t5['stop_file_created_on_foreign_pid'])}`)함을 확인함.",
        f"   - **검사 6 (`test6_actual_scripts_stop_and_resume`)**: 실제 `enc31_latents_exe54r_v2.py` 및 `g2v13_enc_zstar_run_r3_exe54r_v2.py`를 CPU 스텁 환경(50문항, `--chunk 25`)에서 실행하여, `STOP` 존재 시 두 스크립트 모두 `{c('$.selftest.test6_actual_scripts_stop_and_resume.enc_v2_part0_items', t6['enc_v2_part0_items'])}`문항 조각 저장 직후 `rc = {c('$.selftest.test6_actual_scripts_stop_and_resume.enc_v2_stop_rc', t6['enc_v2_stop_rc'])} / {c('$.selftest.test6_actual_scripts_stop_and_resume.g2v13_v2_stop_rc', t6['g2v13_v2_stop_rc'])}`으로 종료하고, `STOP` 제거 후 재실행 시 기존 25문항 조각을 이어받아 나머지 25문항 계산 후 최종 `{c('$.selftest.test6_actual_scripts_stop_and_resume.enc_v2_final_items', t6['enc_v2_final_items'])} / {c('$.selftest.test6_actual_scripts_stop_and_resume.g2v13_v2_final_items', t6['g2v13_v2_final_items'])}`문항 파일을 `rc = {c('$.selftest.test6_actual_scripts_stop_and_resume.enc_v2_resume_rc', t6['enc_v2_resume_rc'])} / {c('$.selftest.test6_actual_scripts_stop_and_resume.g2v13_v2_resume_rc', t6['g2v13_v2_resume_rc'])}`으로 저장함을 확인함.",
        f"4. **서버 스테이징 업로드 및 `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 30분 주기 GPU 폴링 (`cuda_probe_rc` 직접 기록 포함)**:",
        f"   - `enc31_latents_exe54r_v2.py`, `g2v13_enc_zstar_run_r3_exe54r_v2.py`, `exe54r_stage_b_server_v8_auto.sh`, `SHA256SUMS_stage_b_v8_auto.txt`를 서버에 업로드(`sftp_rc = {c('$.exec_meta.sftp_rc', exec_meta['sftp_rc'])}`)하고 62초 대기 후 단일 SSH 호출(`ssh_rc = {c('$.exec_meta.ssh_rc', exec_meta['ssh_rc'])}`)로 원격 `sha256sum -c`, `bash -n`, 원격 `0x00` 바이트 `{c('$.server_poll.remote_v8_nul_byte_count', poll['remote_v8_nul_byte_count'])}`개 및 `kill` `{c('$.server_poll.remote_v8_kill_token_count', poll['remote_v8_kill_token_count'])}`개 검증과 GPU 폴링을 수행함.",
        f"   - Codex `944bf4b` §3.3 권고를 반영하여 이번 폴링 JSON부터 `cuda_probe_rc`, `cuda_probe_stdout`, `cuda_probe_stderr`를 원자료에 직접 기록함. 허용 GPU `1, 3`은 메모리 `{c('$.server_poll.gpus[1].mem_used_mib', gpus[1]['mem_used_mib'])}` MiB, 숫자 PID `{c('$.server_poll.gpus[1].numeric_compute_pids_count', gpus[1]['numeric_compute_pids_count'])}`개(`unavailable_NA`)로 CUDA 프로브가 수행되었으며(`cuda_probe_executed = {c('$.server_poll.gpus[1].cuda_probe_executed', gpus[1]['cuda_probe_executed'])}`), 두 GPU 모두 `cuda_probe_rc = {c('$.server_poll.gpus[1].cuda_probe_rc', gpus[1]['cuda_probe_rc'])}`, `cuda_probe_stdout = \"{gpus[1]['cuda_probe_stdout']}\"`, `cuda_is_available = {c('$.server_poll.gpus[1].cuda_is_available', gpus[1]['cuda_is_available'])}`로 확인됨. 허용 GPU `4, 5, 6, 7`은 외부 작업(숫자 PID `357229~357232`) 사용 중이어서 전체 가용 허용 GPU는 `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개이며 자동 시작은 트리거되지 않음(`autostart_triggered = {c('$.server_poll.autostart_triggered', poll['autostart_triggered'])}`).",
        "",
        "## 2. 결과 표(숫자만)",
        "",
        "### 2.1 `v8` 자진 종료 패키지 CPU 자체 시험 요약 (`stage_b_v8_selftest.json`)",
        "| 시험 구분 | 검증 항목 | 측정값 |",
        "|---|---|---|",
        f"| `test1_static_audit` | `bash -n` 종료 코드 / `0x00` 바이트(`v8_sh`, `enc_v2`, `g2v13_v2`) | `{c('$.selftest.test1_static_audit.bash_syntax_rc', t1['bash_syntax_rc'])}` / `{c('$.selftest.test1_static_audit.v8_sh_nul_byte_count', t1['v8_sh_nul_byte_count'])}`, `{c('$.selftest.test1_static_audit.enc31_v2_nul_byte_count', t1['enc31_v2_nul_byte_count'])}`, `{c('$.selftest.test1_static_audit.g2v13_v2_nul_byte_count', t1['g2v13_v2_nul_byte_count'])}` |",
        f"| `test1_static_audit` | `kill`·`pkill` 토큰 수 / `'kill'` 부분 문자열 수 / `terminate_owned_children` 수 | `{c('$.selftest.test1_static_audit.v8_sh_kill_or_pkill_token_count', t1['v8_sh_kill_or_pkill_token_count'])}` / `{c('$.selftest.test1_static_audit.v8_sh_kill_substring_count', t1['v8_sh_kill_substring_count'])}` / `{c('$.selftest.test1_static_audit.v8_sh_terminate_owned_children_count', t1['v8_sh_terminate_owned_children_count'])}` |",
        f"| `test1_static_audit` | 셸 wrapper 함수 수 / 직접 `nohup \"$PY\" -B` 실행 지점 수 / 기본 대기 한도(초) | `{c('$.selftest.test1_static_audit.v8_sh_wrapper_function_count', t1['v8_sh_wrapper_function_count'])}` / `{c('$.selftest.test1_static_audit.v8_sh_direct_nohup_python_launch_count', t1['v8_sh_direct_nohup_python_launch_count'])}` / `{c('$.selftest.test1_static_audit.wait_max_sec_default', t1['wait_max_sec_default'])}` |",
        f"| `test2_cooperative_stop` | 조각 저장 문항 수 / 샤드 종료 `rc` / 최종 `.pt` 존재 / 등록부 `released_at` 추가 수 | `{c('$.selftest.test2_cooperative_stop_sequence.saved_part_items_count', t2['saved_part_items_count'])}` / `{c('$.selftest.test2_cooperative_stop_sequence.shard_exit_rc', t2['shard_exit_rc'])}` / `{c('$.selftest.test2_cooperative_stop_sequence.final_pt_exists', t2['final_pt_exists'])}` / `{c('$.selftest.test2_cooperative_stop_sequence.claims_released_at_count', t2['claims_released_at_count'])}` |",
        f"| `test3_alive_pid_blocks` | 잔여 생존 PID / `cleanup_rc` / `STILL_ALIVE_PID.flag` / 등록부 `released_at` 추가 수 | `{c('$.selftest.test3_alive_pid_blocks_release.alive_pid', t3['alive_pid'])}` / `{c('$.selftest.test3_alive_pid_blocks_release.cleanup_rc', t3['cleanup_rc'])}` / `{c('$.selftest.test3_alive_pid_blocks_release.still_alive_flag_written', t3['still_alive_flag_written'])}` / `{c('$.selftest.test3_alive_pid_blocks_release.claims_released_at_count', t3['claims_released_at_count'])}` |",
        f"| `test4_fresh_reject` | 기존 `$O` `fresh` 거부 `rc` / `cleanup` 호출 여부 / 등록부 무변경 | `{c('$.selftest.test4_fresh_pretrap_rejection.fresh_existing_dir_rc', t4['fresh_existing_dir_rc'])}` / `{c('$.selftest.test4_fresh_pretrap_rejection.cleanup_called', t4['cleanup_called'])}` / `{c('$.selftest.test4_fresh_pretrap_rejection.claims_file_unmodified', t4['claims_file_unmodified'])}` |",
        f"| `test5_watcher_stop` | 소유 PID(`11111`) 수락 / 외부 PID(`99999`) 거부 및 `STOP` 생성 / 전송 신호 수 | `{c('$.selftest.test5_watcher_stop_creation.owned_pid_11111_accepted', t5['owned_pid_11111_accepted'])}` / `{c('$.selftest.test5_watcher_stop_creation.stop_file_created_on_foreign_pid', t5['stop_file_created_on_foreign_pid'])}` / `{c('$.selftest.test5_watcher_stop_creation.signals_sent_count', t5['signals_sent_count'])}` |",
        f"| `test6_actual_scripts` | `enc31_v2` `STOP` `rc` (조각 문항) → 재실행 `rc` (최종 문항) | `{c('$.selftest.test6_actual_scripts_stop_and_resume.enc_v2_stop_rc', t6['enc_v2_stop_rc'])}` (`{c('$.selftest.test6_actual_scripts_stop_and_resume.enc_v2_part0_items', t6['enc_v2_part0_items'])}`) → `{c('$.selftest.test6_actual_scripts_stop_and_resume.enc_v2_resume_rc', t6['enc_v2_resume_rc'])}` (`{c('$.selftest.test6_actual_scripts_stop_and_resume.enc_v2_final_items', t6['enc_v2_final_items'])}`) |",
        f"| `test6_actual_scripts` | `g2v13_v2` `STOP` `rc` (조각 문항) → 재실행 `rc` (최종 문항) | `{c('$.selftest.test6_actual_scripts_stop_and_resume.g2v13_v2_stop_rc', t6['g2v13_v2_stop_rc'])}` (`{c('$.selftest.test6_actual_scripts_stop_and_resume.g2v13_v2_part0_items', t6['g2v13_v2_part0_items'])}`) → `{c('$.selftest.test6_actual_scripts_stop_and_resume.g2v13_v2_resume_rc', t6['g2v13_v2_resume_rc'])}` (`{c('$.selftest.test6_actual_scripts_stop_and_resume.g2v13_v2_final_items', t6['g2v13_v2_final_items'])}`) |",
        "",
        f"### 2.2 서버 `cts-server` GPU `0~7` 상태 폴링표 (`{c('$.server_poll.poll_ts', poll['poll_ts'])}`, CC `b84c0b12` & `598f3d9` 기준)",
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
            "- CC `b84c0b12` §2.1~§2.6 및 §3(자체 검사 3건), Codex `944bf4b` §3.2(wrapper 경계 사례 → `v8` 직접 실행·`STOP` 자진 종료로 대체) 및 §3.3(`cuda_probe_rc`·출력 직접 기록), Codex `3c8375f` §3(`rc = 3` 의도된 중단 상태 구분, 30분 종료 대기 한도와 30분 가용성 폴링 간격 구분) 사항을 모두 반영함.",
            "- 또한 `v7_r2`/`v7_r3` 하단의 `merge_and_manifest_f1200_server_v4.py` 호출 인수 및 `F` 샤드의 `--chunk 25` 지정을 `v8`에서 `v6_auto.sh` 기준으로 정합하게 복원함.",
            "",
            "## 4. 하지 못한 것과 이유",
            f"- **서버 단계 B 자동 시작 대기**: `{c('$.server_poll.poll_ts', poll['poll_ts'])}` 폴링에서 허용 GPU `1, 3`은 메모리 `{c('$.server_poll.gpus[1].mem_used_mib', gpus[1]['mem_used_mib'])}` MiB, 숫자 compute PID `{c('$.server_poll.gpus[1].numeric_compute_pids_count', gpus[1]['numeric_compute_pids_count'])}`개(`unavailable_NA`)로 확인되어 `torch.cuda.is_available()` 프로브를 실행했으나 두 GPU 모두 `cuda_probe_rc = {c('$.server_poll.gpus[1].cuda_probe_rc', gpus[1]['cuda_probe_rc'])}` (`cuda_is_available = {c('$.server_poll.gpus[1].cuda_is_available', gpus[1]['cuda_is_available'])}`)를 반환했고, 허용 GPU `4, 5, 6, 7`은 외부 작업(숫자 PID `357229~357232`, 메모리 `32402~32418` MiB)이 사용 중이어서 가용 허용 GPU가 `{c('$.server_poll.eligible_gpu_count', poll['eligible_gpu_count'])}`개였음. 30분 주기 폴링을 계속 유지함.",
            "- **회사 PC 단계 C 보조 행 및 H1·H2 미산출**: 회사 PC RTX 4090에서는 현재 `Seed 2047 row6_R_P_const` 1,200문항 생성이 진행 중이며, CC `122f7836` §2.2에 따라 H1 6행이 모두 나오기 전까지 H2(`P_const - pure`) 비교 통계는 계산하지 않음.",
            "",
            "## 5. 재현 명령",
            "```powershell",
            "# 1. 로컬 v8 패키지(enc31_v2, g2v13_v2, launcher_v8) 생성·diff·CPU 자체 시험 6건",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP\\prepare_and_test_stage_b_v8.py",
            "",
            "# 2. 서버 스테이징 업로드 및 30분 주기 GPU 가용성 폴링 (CC b84c0b12 & 598f3d9 기준)",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP\\upload_v8_and_poll_server_gpus.py",
            "",
            "# 3. STATUS-7E 보고서, CITATION-LEDGER 및 SHA256SUMS 생성",
            "python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP\\cite_exe54r_status7e.py",
            "```",
            "",
            "## 6. 산출물 SHA256",
            f"- `AGENTS.md`: `{c('$.hashes.agents_md_sha256', manifest['hashes']['agents_md_sha256'])}`",
            f"- `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md`: `{c('$.hashes.exe54r_md_sha256', manifest['hashes']['exe54r_md_sha256'])}`",
            f"- `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md`: `{c('$.hashes.cc_decision_no_server_reorder_sha256', manifest['hashes']['cc_decision_no_server_reorder_sha256'])}`",
            f"- `NOTE-CC-EXE54R-WATCHER-OWNERSHIP-20261106.md`: `{c('$.hashes.cc_note_watcher_ownership_sha256', manifest['hashes']['cc_note_watcher_ownership_sha256'])}`",
            f"- `DECISION-CC-EXE54R-COOPERATIVE-STOP-20261106.md`: `{c('$.hashes.cc_decision_cooperative_stop_sha256', manifest['hashes']['cc_decision_cooperative_stop_sha256'])}`",
            f"- `OUTBOX/20261106-EXE54R-STATUS7D-DELTA/REPLY-CC-AG.md`: `{c('$.hashes.codex_audit_7d_sha256', manifest['hashes']['codex_audit_7d_sha256'])}`",
            f"- `OUTBOX/20261106-EXE54R-CC-COOPERATIVE-STOP-DELTA/REPLY-CC-AG.md`: `{c('$.hashes.codex_audit_cc_v8_sha256', manifest['hashes']['codex_audit_cc_v8_sha256'])}`",
            f"- `enc31_latents_exe54r_v2.py`: `{c('$.hashes.enc31_v2_sha256', manifest['hashes']['enc31_v2_sha256'])}`",
            f"- `enc31_v1_to_v2.diff`: `{c('$.hashes.diff_enc31_v1_to_v2_sha256', manifest['hashes']['diff_enc31_v1_to_v2_sha256'])}`",
            f"- `g2v13_enc_zstar_run_r3_exe54r_v2.py`: `{c('$.hashes.g2v13_v2_sha256', manifest['hashes']['g2v13_v2_sha256'])}`",
            f"- `g2v13_r3_to_exe54r_v2.diff`: `{c('$.hashes.diff_g2v13_r3_to_v2_sha256', manifest['hashes']['diff_g2v13_r3_to_v2_sha256'])}`",
            f"- `exe54r_stage_b_server_v8_auto.sh`: `{c('$.hashes.launcher_v8_auto_sha256', manifest['hashes']['launcher_v8_auto_sha256'])}`",
            f"- `v7_r3_auto_to_v8_auto.diff`: `{c('$.hashes.diff_v7_r3_to_v8_sha256', manifest['hashes']['diff_v7_r3_to_v8_sha256'])}`",
            f"- `v6_auto_to_v8_auto.diff`: `{c('$.hashes.diff_v6_to_v8_sha256', manifest['hashes']['diff_v6_to_v8_sha256'])}`",
            f"- `SHA256SUMS_stage_b_v8_auto.txt`: `{c('$.hashes.stage_sums_v8_sha256', manifest['hashes']['stage_sums_v8_sha256'])}`",
            f"- `prepare_and_test_stage_b_v8.py`: `{c('$.hashes.prepare_script_v8_sha256', manifest['hashes']['prepare_script_v8_sha256'])}`",
            f"- `stage_b_v8_selftest.json`: `{c('$.hashes.selftest_v8_json_sha256', manifest['hashes']['selftest_v8_json_sha256'])}`",
            f"- `stage_b_v8_selftest.log`: `{c('$.hashes.selftest_v8_log_sha256', manifest['hashes']['selftest_v8_log_sha256'])}`",
            f"- `upload_v8_and_poll_server_gpus.py`: `{c('$.hashes.upload_script_v8_sha256', manifest['hashes']['upload_script_v8_sha256'])}`",
            f"- `sftp_upload_stage_b_v8.batch`: `{c('$.hashes.sftp_batch_v8_sha256', manifest['hashes']['sftp_batch_v8_sha256'])}`",
            f"- `upload_v8_and_poll_exec_meta.json`: `{c('$.hashes.exec_meta_json_sha256', manifest['hashes']['exec_meta_json_sha256'])}`",
            f"- `server_stage_b_v8_upload_and_gpu_poll.json`: `{c('$.hashes.poll_json_sha256', manifest['hashes']['poll_json_sha256'])}`",
            f"- `server_stage_b_v8_upload_and_gpu_poll.log`: `{c('$.hashes.poll_log_sha256', manifest['hashes']['poll_log_sha256'])}`",
            f"- `status7e_stage_b_v8_cooperative_stop_manifest.json`: `{sha256_file(manifest_p)}`",
            "",
            "## 7. 의견(판정 아님)",
            "- CC `b84c0b12`에서 지시된 `STOP` 파일 기반 자진 종료(`rc = 3`), Python 직접 실행(`nohup`), `$O/pids/<shard>.pid` 기록, 모든 기록 PID 소멸 확인(최대 30분 대기) 후 등록부 해제 및 `kill`/`pkill` 호출 0개가 모두 구현·검증되어 서버 스테이징에 반영되었음.",
            "- 이어서 30분 주기 서버 GPU 가용성 폴링과 회사 PC RTX 4090 보조 행 생성(`Seed 2047 row6_R_P_const`) 및 정정 래퍼(`codex_grade_local_exe54r_v2.py`) 채점을 계속 진행하겠음.",
            "",
        ]
    )

    md_text = "\n".join(md_lines)
    for forbidden in ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]:
        if forbidden in md_text:
            raise ValueError(f"Forbidden word '{forbidden}' found in markdown!")

    md_p = OUT_DIR / "STATUS-EXE54R-7E-STAGE-B-V8-COOPERATIVE-STOP.md"
    write_lf(md_p, md_text)

    ledger_obj = {
        "report_file": "INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/STATUS-EXE54R-7E-STAGE-B-V8-COOPERATIVE-STOP.md",
        "report_sha256": sha256_file(md_p),
        "manifest_file": "INBOX/20261106-AG-exe54r-STATUS-7E-STAGE-B-V8-COOPERATIVE-STOP/status7e_stage_b_v8_cooperative_stop_manifest.json",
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
