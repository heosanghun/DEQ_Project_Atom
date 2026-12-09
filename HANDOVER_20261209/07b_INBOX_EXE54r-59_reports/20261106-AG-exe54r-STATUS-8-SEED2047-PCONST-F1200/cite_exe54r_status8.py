import hashlib
import json
from pathlib import Path

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200")
MANIFEST_PATH = OUT_DIR / "status8_seed2047_pconst_f1200_manifest.json"
REPORT_PATH = OUT_DIR / "STATUS-EXE54R-8-SEED2047-PCONST-F1200.md"
LEDGER_PATH = OUT_DIR / "CITATION-LEDGER.json"
SHA256SUMS_PATH = OUT_DIR / "SHA256SUMS.txt"

FORBIDDEN_WORDS = ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest() -> dict:
    v4_prep = json.loads((OUT_DIR / "v4_prep_summary.json").read_text(encoding="utf-8"))
    eval_man = json.loads((OUT_DIR / "eval_manifest_seed2047_full_row6_R_P_const_f1200_exe54r_r1.json").read_text(encoding="utf-8"))
    proc_fail = json.loads((OUT_DIR / "process_provenance_eval_seed2047_full_row6_R_P_const_f1200_exe54r.json").read_text(encoding="utf-8"))
    proc_ok = json.loads((OUT_DIR / "process_provenance_eval_seed2047_full_row6_R_P_const_f1200_exe54r_r1.json").read_text(encoding="utf-8"))
    grade_v1_prov = json.loads((OUT_DIR / "grade_provenance_seed2047_row6_R_P_const_f1200_exe54r_r1.json").read_text(encoding="utf-8"))
    grade_v3_prov = json.loads((OUT_DIR / "grade_provenance_seed2047_row6_R_P_const_f1200_exe54r_r1_v3.json").read_text(encoding="utf-8"))
    poll_1754 = json.loads((OUT_DIR / "server_gpu_poll_20261106T175414_0900.json").read_text(encoding="utf-8"))
    poll_1823 = json.loads((OUT_DIR / "server_gpu_poll_20261106T182326_0900.json").read_text(encoding="utf-8"))

    row_grade = grade_v3_prov["summary"]
    row_eval = eval_man["rows"]["row6_R_P_const"]

    manifest = {
        "directives": {
            "exe54r_sha256": sha256_file(Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md")),
            "reorder_decision_sha256": sha256_file(Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md")),
            "agents_md_sha256": sha256_file(Path(r"D:\AI\cts\AGENTS.md")),
            "h2_comparison_computed": 0,
        },
        "v4_prep": v4_prep,
        "eval_attempt_1": {
            "child_pid": proc_fail["child_pid"],
            "returncode": proc_fail["returncode"],
            "elapsed_seconds": proc_fail["elapsed_seconds"],
            "log_sha256": proc_fail["log_sha256"],
        },
        "eval_attempt_2": {
            "child_pid": proc_ok["child_pid"],
            "returncode": proc_ok["returncode"],
            "elapsed_seconds": proc_ok["elapsed_seconds"],
            "manifest_elapsed_seconds": eval_man["elapsed_seconds"],
            "log_sha256": proc_ok["log_sha256"],
            "gen_sha256": proc_ok["gen_jsonl_sha256"],
            "eval_manifest_sha256": proc_ok["eval_manifest_sha256"],
            "startup_sidecar_sha256": proc_ok["startup_sidecar_sha256"],
            "sitecustomize_loaded": int(eval_man["sitecustomize_loaded"]),
            "usercustomize_loaded": int(eval_man["usercustomize_loaded"]),
            "runtime_loaded_modules_unchanged": int(eval_man["runtime_loaded_modules_unchanged"]),
            "pre_binding_verified": int(eval_man["custom_eval_pre_binding"]["verified"]),
            "post_binding_verified": int(eval_man["custom_eval_post_gen_binding"]["verified"]),
            "donor_self_matches": eval_man["custom_eval_pre_binding"]["donor_self_matches"],
            "n_items": row_eval["n_items"],
            "prefix_tokens_len_min": row_eval["prefix_tokens_len_min"],
            "prefix_tokens_len_median": row_eval["prefix_tokens_len_median"],
            "prefix_tokens_len_max": row_eval["prefix_tokens_len_max"],
            "removed_problem_tokens_len_max": row_eval["removed_problem_tokens_len_max"],
            "prefix_ids_sha256_unique_count": row_eval["prefix_ids_sha256_unique_count"],
            "tokens_mean": row_eval["tokens_mean"],
            "tokens_median": row_eval["tokens_median"],
            "tokens_max": row_eval["tokens_max"],
            "eos_stop_rate": row_eval["eos_stop_rate"],
            "r_ckpt_sha256": eval_man["r_ckpt_sha256"],
            "p_ckpt_sha256": eval_man["p_ckpt_sha256"],
            "eval_ids_sha256": eval_man["custom_eval_pre_binding"]["eval_ids_sha256"],
            "gpu_memory_used_mib": eval_man["gpu"]["selected_gpu"]["memory_used_mib"],
            "gpu_memory_total_mib": eval_man["gpu"]["selected_gpu"]["memory_total_mib"],
            "post_init_bus_verified": int(eval_man["gpu"]["post_init_bus_verification"]["verified"]),
        },
        "grading": {
            "v1_returncode": grade_v1_prov["returncode"],
            "v1_elapsed_seconds": grade_v1_prov["elapsed_seconds"],
            "v1_wrapper_sha256": grade_v1_prov["grader_wrapper_sha256"],
            "v1_log_sha256": grade_v1_prov["grade_log_sha256"],
            "v2_wrapper_sha256": sha256_file(OUT_DIR / "codex_grade_local_exe54r_v2.py"),
            "v2_timeout_hang_items": [4595, 3515, 3444, 4681],
            "v2_timeout_hang_count": 4,
            "v3_returncode": grade_v3_prov["returncode"],
            "v3_elapsed_seconds": grade_v3_prov["elapsed_seconds"],
            "v3_wrapper_sha256": grade_v3_prov["grader_wrapper_sha256"],
            "v2_to_v3_diff_sha256": grade_v3_prov["grader_v2_to_v3_diff_sha256"],
            "v3_locked_grader_sha256": grade_v3_prov["locked_grader_sha256"],
            "v3_out_sha256": grade_v3_prov["grade_out_sha256"],
            "v3_log_sha256": grade_v3_prov["grade_log_sha256"],
            "timeout_seconds_per_comparison": 5,
            "n_graded": row_grade["n"],
            "strict_correct": row_grade["strict_correct"],
            "strict_rate": row_grade["strict_rate"],
            "strict_pct": row_grade["strict_pct"],
            "lenient_correct": row_grade["lenient_correct"],
            "lenient_rate": row_grade["lenient_rate"],
            "lenient_pct": row_grade["lenient_pct"],
            "boxed_extracted": row_grade["boxed_extracted"],
            "boxed_rate": row_grade["boxed_rate"],
            "boxed_pct": row_grade["boxed_pct"],
            "order_sha256": row_grade["order_sha256"],
        },
        "server_polls": {
            "poll_1754": {
                "poll_ts": poll_1754["poll_ts"],
                "gpu_count": poll_1754["gpu_count"],
                "cuda_probed_gpu_count": poll_1754["cuda_probed_gpu_count"],
                "eligible_gpu_count": poll_1754["eligible_gpu_count"],
                "autostart_triggered": int(poll_1754["autostart_triggered"]),
                "gpu1_mem_mib": poll_1754["gpus"][1]["mem_used_mib"],
                "gpu1_probe_rc": poll_1754["gpus"][1]["cuda_probe_rc"],
                "gpu3_mem_mib": poll_1754["gpus"][3]["mem_used_mib"],
                "gpu3_probe_rc": poll_1754["gpus"][3]["cuda_probe_rc"],
                "sha256": sha256_file(OUT_DIR / "server_gpu_poll_20261106T175414_0900.json"),
            },
            "poll_1823": {
                "poll_ts": poll_1823["poll_ts"],
                "gpu_count": poll_1823["gpu_count"],
                "cuda_probed_gpu_count": poll_1823["cuda_probed_gpu_count"],
                "eligible_gpu_count": poll_1823["eligible_gpu_count"],
                "autostart_triggered": int(poll_1823["autostart_triggered"]),
                "gpu1_mem_mib": poll_1823["gpus"][1]["mem_used_mib"],
                "gpu1_probe_rc": poll_1823["gpus"][1]["cuda_probe_rc"],
                "gpu3_mem_mib": poll_1823["gpus"][3]["mem_used_mib"],
                "gpu3_probe_rc": poll_1823["gpus"][3]["cuda_probe_rc"],
                "sha256": sha256_file(OUT_DIR / "server_gpu_poll_20261106T182326_0900.json"),
            },
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def generate_report(manifest: dict):
    citations = []

    def cite(json_rel_path: str, json_pointer: str, value, fmt=None) -> str:
        formatted = fmt.format(value) if fmt else str(value)
        citations.append(
            {
                "index": len(citations) + 1,
                "source_file": json_rel_path,
                "json_pointer": json_pointer,
                "raw_value": value,
                "rendered": formatted,
            }
        )
        return formatted

    M = "status8_seed2047_pconst_f1200_manifest.json"
    pf0 = manifest["v4_prep"]["preflight_checks"][0]
    pf1 = manifest["v4_prep"]["preflight_checks"][1]
    pf2 = manifest["v4_prep"]["preflight_checks"][2]
    pf3 = manifest["v4_prep"]["preflight_checks"][3]
    ea1 = manifest["eval_attempt_1"]
    ea2 = manifest["eval_attempt_2"]
    gr = manifest["grading"]
    p1 = manifest["server_polls"]["poll_1754"]
    p2 = manifest["server_polls"]["poll_1823"]

    lines = []
    lines.append("# STATUS-EXE54R-8 — 로컬 RTX 4090 Stage C 보조 행 `Seed 2047 row6_R_P_const` 1,200문항 생성·채점 및 서버 30분 주기 점검 보고")
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append(
        f"`DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2에 따라 로컬 RTX 4090에서 집합 `F` ({cite(M, '/eval_attempt_2/n_items', ea2['n_items'])}문항) 대상 Stage C 보조 행 첫 번째인 `Seed 2047 row6_R_P_const` 자유생성을 수행(`returncode={cite(M, '/eval_attempt_2/returncode', ea2['returncode'])}`, 소요 `{cite(M, '/eval_attempt_2/manifest_elapsed_seconds', ea2['manifest_elapsed_seconds'], '{:.2f}')}`초)하고 Linux `signal.alarm(5)`와 동일한 {cite(M, '/grading/timeout_seconds_per_comparison', gr['timeout_seconds_per_comparison'])}초 타임아웃 shim을 갖춘 `codex_grade_local_exe54r_v3.py`로 단일 행 채점을 마쳤으며(`strict={cite(M, '/grading/strict_correct', gr['strict_correct'])}/{cite(M, '/grading/n_graded', gr['n_graded'])}` (`{cite(M, '/grading/strict_pct', gr['strict_pct'], '{:.2f}')}%`), `lenient={cite(M, '/grading/lenient_correct', gr['lenient_correct'])}/{cite(M, '/grading/n_graded', gr['n_graded'])}` (`{cite(M, '/grading/lenient_pct', gr['lenient_pct'], '{:.2f}')}%`), `boxed={cite(M, '/grading/boxed_extracted', gr['boxed_extracted'])}/{cite(M, '/grading/n_graded', gr['n_graded'])}` (`{cite(M, '/grading/boxed_pct', gr['boxed_pct'], '{:.2f}')}%`), H2 비교 통계 미산출 `{cite(M, '/directives/h2_comparison_computed', manifest['directives']['h2_comparison_computed'])}`건), 서버 30분 주기 점검 2회(`17:54:14+09:00`, `18:23:26+09:00`) 모두 적격 유휴 GPU `{cite(M, '/server_polls/poll_1754/eligible_gpu_count', p1['eligible_gpu_count'])}`개·`{cite(M, '/server_polls/poll_1823/eligible_gpu_count', p2['eligible_gpu_count'])}`개로 확인되었습니다."
    )
    lines.append("")
    lines.append("## 1. 수행한 것")
    lines.append(
        f"1. **보조 행 4개(`row6_R_P_const` × 3시드 + `row1_pure`) 전용 러너 `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py` 사전 점검**: `E`/`Z` 잠재 파일 없이 동작하는 보조 행 실행 시 `enc31.pt`·`zstar31.pt` 로드를 건너뛰도록 최소 수정한 `step3_rgate_gradckpt_eval_memfix_exe54r_v4.py`(`SHA256: {manifest['v4_prep']['v4_runner_sha256']}`)로 CPU 사전 점검 4건을 수행하여 모두 `returncode={cite(M, '/v4_prep/preflight_checks/0/rc', pf0['rc'])}` 및 문항 수 `{cite(M, '/v4_prep/preflight_checks/0/n_items', pf0['n_items'])}`개를 확인했습니다."
    )
    lines.append(
        f"2. **로컬 RTX 4090 `Seed 2047 row6_R_P_const` 1,200문항 자유생성**: `run_and_grade_seed2047_pconst_f1200_r1.py`(`CUDA_VISIBLE_DEVICES=GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65` 지정, `child_pid={cite(M, '/eval_attempt_2/child_pid', ea2['child_pid'])}`)를 실행하여 `{cite(M, '/eval_attempt_2/manifest_elapsed_seconds', ea2['manifest_elapsed_seconds'], '{:.2f}')}`초 만에 `gen_row6_R_P_const_seed2047_full_f1200_exe54r_r1.jsonl` (`SHA256: {ea2['gen_sha256']}`, `{cite(M, '/eval_attempt_2/n_items', ea2['n_items'])}`문항)과 `eval_manifest_seed2047_full_row6_R_P_const_f1200_exe54r_r1.json` (`SHA256: {ea2['eval_manifest_sha256']}`)을 산출했습니다."
    )
    lines.append(
        f"3. **`codex_grade_local_exe54r_v3.py` 기반 단일 행 채점 및 H2 비교 통계 유보 준수**: `v2` 래퍼(`codex_grade_local_exe54r_v2.py`)의 Windows `_no_timeout` shim이 심볼릭 비교 중 무한 대기하는 문항 {cite(M, '/grading/v2_timeout_hang_count', gr['v2_timeout_hang_count'])}개(`q={cite(M, '/grading/v2_timeout_hang_items/0', gr['v2_timeout_hang_items'][0])}`, `q={cite(M, '/grading/v2_timeout_hang_items/1', gr['v2_timeout_hang_items'][1])}`, `q={cite(M, '/grading/v2_timeout_hang_items/2', gr['v2_timeout_hang_items'][2])}`, `q={cite(M, '/grading/v2_timeout_hang_items/3', gr['v2_timeout_hang_items'][3])}`)를 확인하고, Linux(`posix`)의 `signal.alarm(timeout_seconds=5)`와 동일하게 {cite(M, '/grading/timeout_seconds_per_comparison', gr['timeout_seconds_per_comparison'])}초 후 `TimeoutException`을 발생시키는 데몬 스레드 타임아웃 shim을 적용한 `codex_grade_local_exe54r_v3.py` (`SHA256: {gr['v3_wrapper_sha256']}`, 불변 채점기 `s5_eval_grader_v2.py` `SHA256: {gr['v3_locked_grader_sha256']}`)로 `{cite(M, '/grading/v3_elapsed_seconds', gr['v3_elapsed_seconds'], '{:.2f}')}`초 만에 1,200문항 단일 행 채점을 마쳤습니다(`returncode={cite(M, '/grading/v3_returncode', gr['v3_returncode'])}`). `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2에 따라 H2 비교 통계(`P_const - pure`)는 계산하지 않았습니다(`{cite(M, '/directives/h2_comparison_computed', manifest['directives']['h2_comparison_computed'])}`건)."
    )
    lines.append(
        "4. **30분 주기 서버 GPU 점검 2회(`17:54:14+09:00`, `18:23:26+09:00`) 및 차기 보조 행(`Seed 2049 row6_R_P_const`) 착수**: `poll_server_gpus_v8_r3.py`로 서버 GPU 상태를 2회 점검했으며, 로컬 RTX 4090에서는 두 번째 보조 행인 `Seed 2049 row6_R_P_const` 1,200문항 자유생성을 진행 중입니다."
    )
    lines.append("")
    lines.append("## 2. 결과 표(숫자만)")
    lines.append("")
    lines.append("### 2-1. `v4` 러너 CPU 사전 점검 요약 (`v4_prep_summary.json`)")
    lines.append("")
    lines.append("| 행 (`row`) | 시드 (`seed`) | 종료 코드 (`rc`) | 문항 수 (`n_items`) | `E` 로드 수 | `Z` 로드 수 | `eval_order_json_sha256` 앞 16자 |")
    lines.append("|---|---:|---:|---:|---:|---:|---|")
    lines.append(
        f"| `row6_R_P_const` | {cite(M, '/v4_prep/preflight_checks/0/seed', pf0['seed'])} | {cite(M, '/v4_prep/preflight_checks/0/rc', pf0['rc'])} | {cite(M, '/v4_prep/preflight_checks/0/n_items', pf0['n_items'])} | {cite(M, '/v4_prep/preflight_checks/0/e_latents_loaded_count', pf0['e_latents_loaded_count'])} | {cite(M, '/v4_prep/preflight_checks/0/z_latents_loaded_count', pf0['z_latents_loaded_count'])} | `{pf0['eval_order_json_sha256'][:16]}` |"
    )
    lines.append(
        f"| `row6_R_P_const` | {cite(M, '/v4_prep/preflight_checks/1/seed', pf1['seed'])} | {cite(M, '/v4_prep/preflight_checks/1/rc', pf1['rc'])} | {cite(M, '/v4_prep/preflight_checks/1/n_items', pf1['n_items'])} | {cite(M, '/v4_prep/preflight_checks/1/e_latents_loaded_count', pf1['e_latents_loaded_count'])} | {cite(M, '/v4_prep/preflight_checks/1/z_latents_loaded_count', pf1['z_latents_loaded_count'])} | `{pf1['eval_order_json_sha256'][:16]}` |"
    )
    lines.append(
        f"| `row6_R_P_const` | {cite(M, '/v4_prep/preflight_checks/2/seed', pf2['seed'])} | {cite(M, '/v4_prep/preflight_checks/2/rc', pf2['rc'])} | {cite(M, '/v4_prep/preflight_checks/2/n_items', pf2['n_items'])} | {cite(M, '/v4_prep/preflight_checks/2/e_latents_loaded_count', pf2['e_latents_loaded_count'])} | {cite(M, '/v4_prep/preflight_checks/2/z_latents_loaded_count', pf2['z_latents_loaded_count'])} | `{pf2['eval_order_json_sha256'][:16]}` |"
    )
    lines.append(
        f"| `row1_pure` | {cite(M, '/v4_prep/preflight_checks/3/seed', pf3['seed'])} | {cite(M, '/v4_prep/preflight_checks/3/rc', pf3['rc'])} | {cite(M, '/v4_prep/preflight_checks/3/n_items', pf3['n_items'])} | {cite(M, '/v4_prep/preflight_checks/3/e_latents_loaded_count', pf3['e_latents_loaded_count'])} | {cite(M, '/v4_prep/preflight_checks/3/z_latents_loaded_count', pf3['z_latents_loaded_count'])} | `{pf3['eval_order_json_sha256'][:16]}` |"
    )
    lines.append("")
    lines.append("### 2-2. `Seed 2047 row6_R_P_const` 1,200문항 자유생성 무결성 및 토큰 통계")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---:|")
    lines.append(f"| 1차 시도 (`run_id=f1200_exe54r`, `CUDA_VISIBLE_DEVICES` 미지정) PID / 종료 코드 / 소요(초) | {cite(M, '/eval_attempt_1/child_pid', ea1['child_pid'])} / {cite(M, '/eval_attempt_1/returncode', ea1['returncode'])} / {cite(M, '/eval_attempt_1/elapsed_seconds', ea1['elapsed_seconds'], '{:.2f}')} |")
    lines.append(f"| 2차 시도 (`run_id=f1200_exe54r_r1`, UUID 지정) PID / 종료 코드 / 소요(초) | {cite(M, '/eval_attempt_2/child_pid', ea2['child_pid'])} / {cite(M, '/eval_attempt_2/returncode', ea2['returncode'])} / {cite(M, '/eval_attempt_2/manifest_elapsed_seconds', ea2['manifest_elapsed_seconds'], '{:.2f}')} |")
    lines.append(f"| `sitecustomize_loaded` / `usercustomize_loaded` / `runtime_loaded_modules_unchanged` | {cite(M, '/eval_attempt_2/sitecustomize_loaded', ea2['sitecustomize_loaded'])} / {cite(M, '/eval_attempt_2/usercustomize_loaded', ea2['usercustomize_loaded'])} / {cite(M, '/eval_attempt_2/runtime_loaded_modules_unchanged', ea2['runtime_loaded_modules_unchanged'])} |")
    lines.append(f"| `pre_binding_verified` / `post_binding_verified` / `post_init_bus_verified` | {cite(M, '/eval_attempt_2/pre_binding_verified', ea2['pre_binding_verified'])} / {cite(M, '/eval_attempt_2/post_binding_verified', ea2['post_binding_verified'])} / {cite(M, '/eval_attempt_2/post_init_bus_verified', ea2['post_init_bus_verified'])} |")
    lines.append(f"| 문항 수 (`n_items`) / 고유 프롬프트 해시 수 (`prefix_ids_sha256_unique_count`) / `donor_self_matches` | {cite(M, '/eval_attempt_2/n_items', ea2['n_items'])} / {cite(M, '/eval_attempt_2/prefix_ids_sha256_unique_count', ea2['prefix_ids_sha256_unique_count'])} / {cite(M, '/eval_attempt_2/donor_self_matches', ea2['donor_self_matches'])} |")
    lines.append(f"| 입력 프롬프트 토큰 길이 (`min` / `median` / `max`) / 제거된 문제 토큰 최대치 | {cite(M, '/eval_attempt_2/prefix_tokens_len_min', ea2['prefix_tokens_len_min'])} / {cite(M, '/eval_attempt_2/prefix_tokens_len_median', ea2['prefix_tokens_len_median'])} / {cite(M, '/eval_attempt_2/prefix_tokens_len_max', ea2['prefix_tokens_len_max'])} / {cite(M, '/eval_attempt_2/removed_problem_tokens_len_max', ea2['removed_problem_tokens_len_max'])} |")
    lines.append(f"| 생성 토큰 길이 (`tokens_mean` / `tokens_median` / `tokens_max`) | {cite(M, '/eval_attempt_2/tokens_mean', ea2['tokens_mean'], '{:.2f}')} / {cite(M, '/eval_attempt_2/tokens_median', ea2['tokens_median'])} / {cite(M, '/eval_attempt_2/tokens_max', ea2['tokens_max'])} |")
    lines.append(f"| EOS 정지 비율 (`eos_stop_rate`) | {cite(M, '/eval_attempt_2/eos_stop_rate', ea2['eos_stop_rate'], '{:.4f}')} |")
    lines.append(f"| 초기 GPU 메모리 사용량 / 전체 용량 (MiB) | {cite(M, '/eval_attempt_2/gpu_memory_used_mib', ea2['gpu_memory_used_mib'])} / {cite(M, '/eval_attempt_2/gpu_memory_total_mib', ea2['gpu_memory_total_mib'])} |")
    lines.append("")
    lines.append("### 2-3. `Seed 2047 row6_R_P_const` 1,200문항 단일 행 채점 결과 (H2 비교 통계 미산출)")
    lines.append("")
    lines.append("| 행 (`row`) | 시드 (`seed`) | 문항 수 (`n`) | `strict` 정답 수 | `strict` 비율 (%) | `lenient` 정답 수 | `lenient` 비율 (%) | `boxed` 추출 수 | `boxed` 비율 (%) | `v1` 종료 코드 | `v3` 종료 코드 | `v3` 채점 소요(초) |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    lines.append(
        f"| `row6_R_P_const` | {cite(M, '/v4_prep/preflight_checks/0/seed', pf0['seed'])} | {cite(M, '/grading/n_graded', gr['n_graded'])} | {cite(M, '/grading/strict_correct', gr['strict_correct'])} | {cite(M, '/grading/strict_pct', gr['strict_pct'], '{:.2f}')} | {cite(M, '/grading/lenient_correct', gr['lenient_correct'])} | {cite(M, '/grading/lenient_pct', gr['lenient_pct'], '{:.2f}')} | {cite(M, '/grading/boxed_extracted', gr['boxed_extracted'])} | {cite(M, '/grading/boxed_pct', gr['boxed_pct'], '{:.2f}')} | {cite(M, '/grading/v1_returncode', gr['v1_returncode'])} | {cite(M, '/grading/v3_returncode', gr['v3_returncode'])} | {cite(M, '/grading/v3_elapsed_seconds', gr['v3_elapsed_seconds'], '{:.2f}')} |"
    )
    lines.append("")
    lines.append("### 2-4. 30분 주기 서버 GPU 점검 요약 (`17:54:14+09:00`, `18:23:26+09:00`)")
    lines.append("")
    lines.append("| 점검 시각 (`poll_ts`) | 전체 GPU 수 | CUDA 프로브 실행 수 | GPU 1 메모리(MiB) / 프로브 `rc` | GPU 3 메모리(MiB) / 프로브 `rc` | 적격 유휴 GPU 수 (`eligible_gpu_count`) | 자동 기동 여부 (`autostart_triggered`) |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    lines.append(
        f"| `{p1['poll_ts']}` | {cite(M, '/server_polls/poll_1754/gpu_count', p1['gpu_count'])} | {cite(M, '/server_polls/poll_1754/cuda_probed_gpu_count', p1['cuda_probed_gpu_count'])} | {cite(M, '/server_polls/poll_1754/gpu1_mem_mib', p1['gpu1_mem_mib'])} / {cite(M, '/server_polls/poll_1754/gpu1_probe_rc', p1['gpu1_probe_rc'])} | {cite(M, '/server_polls/poll_1754/gpu3_mem_mib', p1['gpu3_mem_mib'])} / {cite(M, '/server_polls/poll_1754/gpu3_probe_rc', p1['gpu3_probe_rc'])} | {cite(M, '/server_polls/poll_1754/eligible_gpu_count', p1['eligible_gpu_count'])} | {cite(M, '/server_polls/poll_1754/autostart_triggered', p1['autostart_triggered'])} |"
    )
    lines.append(
        f"| `{p2['poll_ts']}` | {cite(M, '/server_polls/poll_1823/gpu_count', p2['gpu_count'])} | {cite(M, '/server_polls/poll_1823/cuda_probed_gpu_count', p2['cuda_probed_gpu_count'])} | {cite(M, '/server_polls/poll_1823/gpu1_mem_mib', p2['gpu1_mem_mib'])} / {cite(M, '/server_polls/poll_1823/gpu1_probe_rc', p2['gpu1_probe_rc'])} | {cite(M, '/server_polls/poll_1823/gpu3_mem_mib', p2['gpu3_mem_mib'])} / {cite(M, '/server_polls/poll_1823/gpu3_probe_rc', p2['gpu3_probe_rc'])} | {cite(M, '/server_polls/poll_1823/eligible_gpu_count', p2['eligible_gpu_count'])} | {cite(M, '/server_polls/poll_1823/autostart_triggered', p2['autostart_triggered'])} |"
    )
    lines.append("")
    lines.append("## 3. 불일치·결함 목록(파일, 줄, 재현 조건)")
    lines.append(
        f"1. **1차 실행 래퍼(`run_and_grade_seed2047_pconst_f1200.py`)의 `CUDA_VISIBLE_DEVICES` 미지정 종료**: `eval_seed2047_armb_full_row6_R_P_const_f1200_exe54r.log` (`SHA256: {ea1['log_sha256']}`)에서 `CUDA_VISIBLE_DEVICES`에 로컬 RTX 4090 UUID(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)가 지정되지 않아 러너의 호스트 프로필 검증에 의해 `{cite(M, '/eval_attempt_1/elapsed_seconds', ea1['elapsed_seconds'], '{:.2f}')}`초 만에 `returncode={cite(M, '/eval_attempt_1/returncode', ea1['returncode'])}`로 중단되었습니다. 규칙 3에 따라 1차 로그와 프로비넌스 파일을 보존하고 `run_and_grade_seed2047_pconst_f1200_r1.py`에서 UUID를 명시하여 재실행했습니다."
    )
    lines.append(
        f"2. **`r1` 래퍼 내 구버전 `codex_grade_local_exe54r.py` (`v1`)의 `F_ids.json` SHA256 핀 불일치**: `run_and_grade_seed2047_pconst_f1200_r1.py`는 `STATUS-7C` 이전(`14:29+09:00`)에 기동되어 내부에서 `codex_grade_local_exe54r.py` (`v1`, `SHA256: {gr['v1_wrapper_sha256']}`)를 호출했으며, 생성 종료 직후 `grade_seed2047_row6_R_P_const_f1200_exe54r_r1.log` (`SHA256: {gr['v1_log_sha256']}`)에서 `Order file SHA256 mismatch`로 `returncode={cite(M, '/grading/v1_returncode', gr['v1_returncode'])}` (소요 `{cite(M, '/grading/v1_elapsed_seconds', gr['v1_elapsed_seconds'], '{:.2f}')}`초)을 기록했습니다. 규칙 3에 따라 `v1` 채점 로그 및 프로비넌스를 그대로 보존했습니다."
    )
    lines.append(
        f"3. **`codex_grade_local_exe54r_v2.py`의 Windows `_no_timeout` shim으로 인한 `math_verify` 심볼릭 비교 무한 대기**: `handoff/codex/scripts/codex_grade_local.py`에서 계승한 `_windows_timeout_shim()`(줄 27~34)은 Windows에서 `math_verify`의 타임아웃 데코레이터(`_g.timeout`, `_p.timeout`)를 무동작(`lambda f: f`)으로 치환합니다. 그러나 집합 `F` (1,200문항) 중 {cite(M, '/grading/v2_timeout_hang_count', gr['v2_timeout_hang_count'])}개 문항(`q={cite(M, '/grading/v2_timeout_hang_items/0', gr['v2_timeout_hang_items'][0])}`, `q={cite(M, '/grading/v2_timeout_hang_items/1', gr['v2_timeout_hang_items'][1])}`, `q={cite(M, '/grading/v2_timeout_hang_items/2', gr['v2_timeout_hang_items'][2])}`, `q={cite(M, '/grading/v2_timeout_hang_items/3', gr['v2_timeout_hang_items'][3])}`)에서 `sympy` 심볼릭 비교가 종료되지 않아 `v2` 채점 프로세스가 첫 번째 해당 문항(`q={cite(M, '/grading/v2_timeout_hang_items/0', gr['v2_timeout_hang_items'][0])}`)에서 무한 대기했습니다. 이에 불변 채점기(`s5_eval_grader_v2.py`, `SHA256: {gr['v3_locked_grader_sha256']}`)는 전혀 건드리지 않고, 래퍼 `codex_grade_local_exe54r_v3.py` (`SHA256: {gr['v3_wrapper_sha256']}`, diff `codex_grade_local_v2_to_v3.diff` `SHA256: {gr['v2_to_v3_diff_sha256']}`)에서 Linux `signal.alarm(timeout_seconds=5)`와 동일하게 {cite(M, '/grading/timeout_seconds_per_comparison', gr['timeout_seconds_per_comparison'])}초 경과 시 데몬 스레드에 비동기 종료를 주입하고 `TimeoutException`을 발생시키도록 수정하여 `{cite(M, '/grading/v3_elapsed_seconds', gr['v3_elapsed_seconds'], '{:.2f}')}`초 만에 채점을 마쳤습니다."
    )
    lines.append("")
    lines.append("## 4. 하지 못한 것과 이유")
    lines.append(
        f"1. **H2(`P_const - pure`) 비교 통계 산출 보류**: `DECISION-CC-EXE54R-NO-SERVER-GPU-REORDER-20261106.md` §2.2(\"H2 비교 통계(P_const − pure)는 H1 6행이 모두 끝난 뒤에 함께 계산합니다\") 지시에 따라, 본 보고서에서는 단일 행 정답 수(`strict`, `lenient`, `boxed`)만 보고하고 비교 통계는 `{cite(M, '/directives/h2_comparison_computed', manifest['directives']['h2_comparison_computed'])}`건 산출했습니다."
    )
    lines.append(
        f"2. **서버 Stage B(`E_F.pt`, `Z_F.pt`) 자동 기동 미발생**: `17:54:14+09:00` 및 `18:23:26+09:00` 점검 시 서버 GPU 1·3의 CUDA 컨텍스트 생성 프로브가 `returncode={cite(M, '/server_polls/poll_1754/gpu1_probe_rc', p1['gpu1_probe_rc'])}`을 반환하고 나머지 허용 GPU(4, 5, 6, 7)는 타 프로세스가 점유 중이어서 `eligible_gpu_count={cite(M, '/server_polls/poll_1823/eligible_gpu_count', p2['eligible_gpu_count'])}`이었습니다."
    )
    lines.append(
        "3. **나머지 Stage C 보조 행 3개(`Seed 2049 row6_R_P_const`, `Seed 2050 row6_R_P_const`, `row1_pure`) 미마무리**: 로컬 RTX 4090에서 순차 실행 중이며, 현재 `Seed 2049 row6_R_P_const` 1,200문항 자유생성(`INBOX/20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200/`)이 진행 중입니다."
    )
    lines.append("")
    lines.append("## 5. 재현 명령")
    lines.append("```powershell")
    lines.append("# 1. Seed 2047 row6_R_P_const 1,200문항 생성 (로컬 RTX 4090)")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200\\run_and_grade_seed2047_pconst_f1200_r1.py")
    lines.append("")
    lines.append("# 2. codex_grade_local_exe54r_v3.py 기반 단일 행 채점 (CPU)")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200\\grade_seed2047_pconst_v3.py")
    lines.append("")
    lines.append("# 3. STATUS-8 보고서 및 CITATION-LEDGER 생성")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200\\cite_exe54r_status8.py")
    lines.append("```")
    lines.append("")
    lines.append("## 6. 산출물 SHA256")
    lines.append("{{SHA256_TABLE_PLACEHOLDER}}")
    lines.append("")
    lines.append("## 7. 의견(판정 아님)")
    lines.append(
        f"- 집합 `F` ({cite(M, '/eval_attempt_2/n_items', ea2['n_items'])}문항)에서 `Seed 2047 row6_R_P_const`의 단일 행 집계는 `lenient={cite(M, '/grading/lenient_correct', gr['lenient_correct'])}/{cite(M, '/grading/n_graded', gr['n_graded'])}` (`{cite(M, '/grading/lenient_pct', gr['lenient_pct'], '{:.2f}')}%`), `strict={cite(M, '/grading/strict_correct', gr['strict_correct'])}/{cite(M, '/grading/n_graded', gr['n_graded'])}` (`{cite(M, '/grading/strict_pct', gr['strict_pct'], '{:.2f}')}%`), `boxed={cite(M, '/grading/boxed_extracted', gr['boxed_extracted'])}/{cite(M, '/grading/n_graded', gr['n_graded'])}` (`{cite(M, '/grading/boxed_pct', gr['boxed_pct'], '{:.2f}')}%`)로 기록되었습니다."
    )
    lines.append(
        "- 차기 보조 행(`Seed 2049 row6_R_P_const`, `Seed 2050 row6_R_P_const`, `row1_pure`) 채점 시에도 `codex_grade_local_exe54r_v3.py`를 사용하여 Windows에서 Linux `signal.alarm(5)`와 동일하게 타임아웃이 작동하도록 하겠습니다."
    )
    lines.append("")

    LEDGER_PATH.write_text(
        json.dumps(
            {
                "report_file": REPORT_PATH.name,
                "manifest_file": MANIFEST_PATH.name,
                "total_citations": len(citations),
                "citations": citations,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    prelim_text = "\n".join(lines)
    for w in FORBIDDEN_WORDS:
        if w in prelim_text:
            raise ValueError(f"Forbidden word '{w}' found in report!")

    table_lines = [
        "| 파일명 | SHA256 |",
        "|---|---|",
    ]
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file() and p.name not in (REPORT_PATH.name, SHA256SUMS_PATH.name):
            table_lines.append(f"| `{p.name}` | `{sha256_file(p)}` |")

    final_text = prelim_text.replace("{{SHA256_TABLE_PLACEHOLDER}}", "\n".join(table_lines))
    for w in FORBIDDEN_WORDS:
        if w in final_text:
            raise ValueError(f"Forbidden word '{w}' found in final report!")

    REPORT_PATH.write_text(final_text, encoding="utf-8")

    sums_lines = []
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file() and p.name != SHA256SUMS_PATH.name:
            sums_lines.append(f"{sha256_file(p)}  {p.name}")
    SHA256SUMS_PATH.write_text("\n".join(sums_lines) + "\n", encoding="utf-8")
    print(f"Generated {REPORT_PATH.name} with {len(citations)} citations and {len(sums_lines)} SHA256 entries.")


if __name__ == "__main__":
    m = build_manifest()
    generate_report(m)
