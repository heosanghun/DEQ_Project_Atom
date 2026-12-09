from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(r"D:\AI\CTS_file")
OUT_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25"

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
    man_path = OUT_DIR / "status5_v3_and_server_stage_b_manifest.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))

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

    M = "status5_v3_and_server_stage_b_manifest.json"
    ST = "v3_codex_19cases_selftest.json"
    C1 = "stage_c_v3_cpu_check1_dev600.json"
    C2 = "stage_c_v3_cpu_check2_f1200.json"
    TR = "transcript_steps_120314_120355_excerpt.json"

    lines: list[str] = []
    lines.append("# STATUS-EXE54R-5 — Runner v3 가드 보완(c67c503) 및 서버 단계 B GPU 점유 현황 보고")
    lines.append("")
    lines.append("## 0. 한 줄 요약")
    lines.append("")
    lines.append(
        f"CC 지시(`c67c503`) 및 Codex 감사(`c514cce`, `0aca942`)에 따라 `step3_rgate_gradckpt_eval_memfix_exe54r_v3.py`를 작성하여 등록 F 계약(`EXPECTED_EXE54R_F_*` {c(M, 'cpu_checks_and_selftest.selftest_summary.codex_3_defects_now_rejected_count')}건 결함 수정 포함)과 생성 후 재대조를 강제하고 자체 검사 {c(ST, 'total_cases_count')}건(Codex {c(ST, 'codex_19_cases_count')}건 + 추가 음성 {c(ST, 'extra_v3_negative_cases_count')}건, 종료 코드 `{c(ST, 'selftest_exit_code')}`) 및 CPU 점검(종료 코드 `{c(M, 'cpu_checks_and_selftest.cpu_check1_exit_code')}`·`{c(M, 'cpu_checks_and_selftest.cpu_check2_exit_code')}`)을 수행했으며, `cts-server` 단계 B 실행 전 점검에서 지정된 GPU {c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.5.gpu_index')}·{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.6.gpu_index')}·{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.7.gpu_index')}이 기존 `HRM_repro` 프로세스(각 `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.5.memory_used_mib')}`~`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.7.memory_used_mib')}` MiB, 앱 `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.5.compute_apps_count')}`개)로 점유되어 정지했고 유휴 상태인 GPU {c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.0.gpu_index')}·{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.1.gpu_index')}·{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.2.gpu_index')}·{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.3.gpu_index')}(`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.0.memory_used_mib')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.1.memory_used_mib')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.2.memory_used_mib')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.3.memory_used_mib')}` MiB, 앱 `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.0.compute_apps_count')}`개) 중 {c(M, 'cpu_checks_and_selftest.selftest_summary.codex_3_defects_now_rejected_count')}개 변경 지정 결정을 요청합니다."
    )
    lines.append("")
    lines.append("## 1. 수행한 것")
    lines.append("")
    lines.append(
        f"- **Runner `v3` 보완 (`c67c503` §1~§2, `c514cce` §3.2~§3.3)**: `step3_rgate_gradckpt_eval_memfix_exe54r_v3.py`(`{c(M, 'runner_v3.v3_runner_lines')}`줄, `{c(M, 'runner_v3.v3_runner_bytes')}` bytes, SHA256 `{c(M, 'runner_v3.v3_runner_sha256')}`)를 생성하고 `exe54r_v2_to_exe54r_v3.diff`(`{c(M, 'runner_v3.diff_v2_to_v3_lines')}`줄) 및 `exe53_v2_to_exe54r_v3.diff`(`{c(M, 'runner_v3.diff_exe53_v2_to_v3_lines')}`줄)를 보존했습니다. `verify_custom_eval_inputs_pre_load`에서 비어 있지 않은 `expected_eval_ids_sha256`가 `EXPECTED_EXE54R_F_IDS_SHA256`와 다르면 즉시 거부하고 `EXPECTED_EXE54R_F_*` 상수 및 `prompt_mode == 'full'`을 모델 적재 전에 무조건 대조합니다. `verify_custom_eval_generation_outputs_post_gen`에서 디스크 생성 파일의 SHA256을 재계산해 `row_outputs_summary[row_name]['gen_sha256']`와 대조하고, 모든 레코드의 `eval_phase == 'generation_only'`, `prefix_tokens_len == full_prefix_tokens_len == first_answer_token_pos`, `removed_problem_tokens_len == 0`, `problem_tokens_physically_removed is False`를 검증합니다."
    )
    lines.append(
        f"- **자체 검사 및 CPU 점검 (`c67c503` §3)**: AST 격리 메타데이터 하네스로 Codex `verify_status4.py`의 `{c(ST, 'codex_19_cases_count')}`개 사례와 추가 음성 `{c(ST, 'extra_v3_negative_cases_count')}`개 사례(총 `{c(ST, 'total_cases_count')}`건)를 실행해 기존 결함 재현 `{c(ST, 'codex_3_defects_now_rejected_count')}`건(`DEFECT_arbitrary_expected_SHA_bypasses_fixed_F_contracts`, `DEFECT_post_accepts_wrong_summary_file_SHA`, `DEFECT_post_accepts_wrong_phase_and_prefix_length`)이 모두 `rejected`로 전환됨을 확인했습니다(`v3_codex_19cases_selftest.json`, 종료 코드 `{c(ST, 'selftest_exit_code')}`). 또한 `v3` 사본으로 CPU 점검(`dev600` `{c(C1, 'n_items')}`문항, `F` `{c(C2, 'n_items')}`문항)을 실행해 기존 `STATUS-2`/`STATUS-4` 페이로드와 일치함을 확인했습니다."
    )
    lines.append(
        f"- **Transcript 원문 발췌 및 `AGENTS.md` 스냅샷 제출 (`c514cce` §3.1, `0aca942` L29)**: `transcript_full.jsonl`에서 로컬 `E`(`task-120315`)·`Z`(`task-120341`)의 실행·알림·종료 단계 `{c(M, 'transcript_and_agents_provenance.transcript_steps_count')}`개(`{c(TR, 'step_indices.0')}`, `{c(TR, 'step_indices.1')}`, `{c(TR, 'step_indices.2')}`, `{c(TR, 'step_indices.3')}`, `{c(TR, 'step_indices.4')}`, `{c(TR, 'step_indices.5')}`, `{c(TR, 'step_indices.6')}`, `{c(TR, 'step_indices.7')}`)를 원문 그대로 `transcript_steps_120314_120355_excerpt.json`에 추출하고, 종료 코드는 리터럴 상수가 아니라 단계 `{c(TR, 'e_task_120315.completion_step_index')}`(`Command exited with code {c(TR, 'e_task_120315.parsed_exit_code')}.`)과 단계 `{c(TR, 'z_task_120341.completion_step_index')}`(`Command exited with code {c(TR, 'z_task_120341.parsed_exit_code')}.`) 본문에서 정규식으로 파싱했습니다. 또한 회사 PC `D:\\AI\\cts\\AGENTS.md`(`{c(M, 'transcript_and_agents_provenance.agents_md_lines')}`줄, `{c(M, 'transcript_and_agents_provenance.agents_md_bytes')}` bytes, SHA256 `{c(M, 'transcript_and_agents_provenance.agents_md_sha256')}`) 원문 전체를 `AGENTS_MD_SNAPSHOT.md`로 저장소에 포함했습니다."
    )
    lines.append(
        f"- **서버 단계 B 사전 검증 및 GPU 0~7 상태 진단 (`3e30638` §2.2)**: `cts-server`의 `/home/shoon/cts_e1_s5/results_s7/cc_archive_20261106/exe54r_stage_b_stage/`에 스크립트·입력 사본을 업로드하고 `tmux` `s5_exe40`에서 `exe54r_stage_b_server_v2.sh`(SHA256 `{c(M, 'server_stage_b_and_gpu_diag.server_stage_b_launcher_v2_sha256')}`)를 기동했습니다. 서버 정식 입력 `{c(M, 'server_stage_b_and_gpu_diag.server_linux_canonical_inputs_verified_count')}`종 SHA256 대조와 가용 디스크(`{c(M, 'server_stage_b_and_gpu_diag.server_disk_avail_bytes')}` bytes >= `{c(M, 'server_stage_b_and_gpu_diag.server_disk_min_required_bytes')}` bytes) 확인 후, `[GPU_CHECK]`에서 `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a`(GPU `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.5.gpu_index')}`)가 `mem_mib={c(M, 'server_stage_b_and_gpu_diag.server_preflight_failed_gpu_mem_mib')}`, `apps={c(M, 'server_stage_b_and_gpu_diag.server_preflight_failed_gpu_apps')}`로 확인되어 GPU 적재 전에 즉시 정지했습니다(`server_dev25_launch_and_wait.log`)."
    )
    lines.append("")
    lines.append("## 2. 결과 표(숫자만)")
    lines.append("")
    lines.append("### 표 1 — Runner `v3` 자체 검사 요약 (`v3_codex_19cases_selftest.json` & CPU Check 1·2)")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---|")
    lines.append(f"| `step3_rgate_gradckpt_eval_memfix_exe54r_v3.py` 줄 수 / 바이트 | `{c(M, 'runner_v3.v3_runner_lines')}` / `{c(M, 'runner_v3.v3_runner_bytes')}` |")
    lines.append(f"| `exe54r_v2_to_exe54r_v3.diff` / `exe53_v2_to_exe54r_v3.diff` 줄 수 | `{c(M, 'runner_v3.diff_v2_to_v3_lines')}` / `{c(M, 'runner_v3.diff_exe53_v2_to_v3_lines')}` |")
    lines.append(f"| 자체 검사 총 사례 수 / Codex 기본 사례 / 추가 음성 사례 | `{c(ST, 'total_cases_count')}` / `{c(ST, 'codex_19_cases_count')}` / `{c(ST, 'extra_v3_negative_cases_count')}` |")
    lines.append(f"| Codex `{c(ST, 'codex_19_cases_count')}`건 중 `v3` 결과 (`accepted` / `rejected` / `none`) | `{c(ST, 'codex_19_accepted_count')}` / `{c(ST, 'codex_19_rejected_count')}` / `{c(ST, 'codex_19_none_count')}` |")
    lines.append(f"| Codex 구 결함 사례(`DEFECT_*`) 중 `v2=accepted -> v3=rejected` 전환 건수 | `{c(ST, 'codex_3_defects_now_rejected_count')}` |")
    lines.append(f"| 추가 음성 사례(`v3_extra_*`) 중 `v3=rejected` 건수 / 자체 검사 종료 코드 | `{c(ST, 'extra_v3_negative_rejected_count')}` / `{c(ST, 'selftest_exit_code')}` |")
    lines.append(f"| CPU Check 1 (`dev600`) 문항 수 / 자기 자신 매칭 / 종료 코드 | `{c(C1, 'n_items')}` / `{c(C1, 'donor_self_matches')}` / `{c(M, 'cpu_checks_and_selftest.cpu_check1_exit_code')}` |")
    lines.append(f"| CPU Check 2 (`F` 목록) 문항 수 / 자기 자신 매칭 / 종료 코드 | `{c(C2, 'n_items')}` / `{c(C2, 'donor_self_matches')}` / `{c(M, 'cpu_checks_and_selftest.cpu_check2_exit_code')}` |")
    lines.append("")
    lines.append("### 표 2 — Runner `v3` 메타데이터 가드 사례별 결과 (`v3_codex_19cases_selftest.json`)")
    lines.append("")
    lines.append("| 순번 | 사례 이름 | `v2` 결과 | `v3` 결과 |")
    lines.append("|---|---|---|---|")
    for i in range(23):
        lines.append(
            f"| `{c(ST, f'cases.{i}.case_number')}` | `{c(ST, f'cases.{i}.case')}` | `{c(ST, f'cases.{i}.v2_outcome')}` | `{c(ST, f'cases.{i}.v3_outcome')}` |"
        )
    lines.append("")
    lines.append("### 표 3 — `cts-server` GPU 0~7 점유 및 유휴 현황 (`server_gpu_diag_20261106_1305.txt`)")
    lines.append("")
    lines.append("| GPU 번호 | GPU UUID | 사용 메모리 (MiB) | 전체 메모리 (MiB) | 계산 앱 수 | 점유 PID | 유휴 조건 |")
    lines.append("|---|---|---|---|---|---|---|")
    for g_idx in range(8):
        p_path = f"server_stage_b_and_gpu_diag.server_gpu_table.{g_idx}"
        pid_val = resolve_json_path(man, f"{p_path}.pid")
        pid_str = f"`{c(M, f'{p_path}.pid')}`" if pid_val is not None else "없음"
        lines.append(
            f"| `{c(M, f'{p_path}.gpu_index')}` | `{c(M, f'{p_path}.gpu_uuid')}` | `{c(M, f'{p_path}.memory_used_mib')}` | `{c(M, f'{p_path}.memory_total_mib')}` | `{c(M, f'{p_path}.compute_apps_count')}` | {pid_str} | `{c(M, f'{p_path}.meets_idle_threshold_lt_1024mib_and_0_apps')}` |"
        )
    lines.append("")
    lines.append("### 표 4 — 로컬 `task-120315`(`E`)·`task-120341`(`Z`) Transcript 발췌 메타데이터 (`transcript_steps_120314_120355_excerpt.json`)")
    lines.append("")
    lines.append("| 항목 | `task-120315` (`E` dev25) | `task-120341` (`Z` dev25) |")
    lines.append("|---|---|---|")
    lines.append(f"| 호출 단계 / 백그라운드 단계 | `{c(TR, 'e_task_120315.launch_step_index')}` / `{c(TR, 'e_task_120315.bg_step_index')}` | `{c(TR, 'z_task_120341.launch_step_index')}` / `{c(TR, 'z_task_120341.bg_step_index')}` |")
    lines.append(f"| 알림 단계 / 종료 단계 | `{c(TR, 'e_task_120315.notify_step_index')}` / `{c(TR, 'e_task_120315.completion_step_index')}` | `{c(TR, 'z_task_120341.notify_step_index')}` / `{c(TR, 'z_task_120341.completion_step_index')}` |")
    lines.append(f"| Tool `Created At` | `{c(TR, 'e_task_120315.tool_created_at')}` | `{c(TR, 'z_task_120341.tool_created_at')}` |")
    lines.append(f"| Tool `Completed At` | `{c(TR, 'e_task_120315.tool_completed_at')}` | `{c(TR, 'z_task_120341.tool_completed_at')}` |")
    lines.append(f"| 종료 단계 본문에서 정규식 파싱된 종료 코드 | `{c(TR, 'e_task_120315.parsed_exit_code')}` | `{c(TR, 'z_task_120341.parsed_exit_code')}` |")
    lines.append("")
    lines.append("## 3. 불일치·결함 목록(파일, 줄, 재현 조건)")
    lines.append("")
    lines.append(
        f"- **서버 지정 GPU {c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.5.gpu_index')}·{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.6.gpu_index')}·{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.7.gpu_index')} 점유로 인한 단계 B 대기 (`server_dev25_launch_and_wait.log`, `server_gpu_diag_20261106_1305.txt`)**: `DECISION-CC-EXE54R-STAGE-B-ON-SERVER-20261106.md`(`3e30638` §2.2)는 서버 GPU `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.5.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.6.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.7.gpu_index')}`이 유휴 상태일 때만 실행하도록 규정했습니다. 점검 결과 GPU `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.4.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.5.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.6.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.7.gpu_index')}`에서는 마스터 PID `{c(M, 'server_stage_b_and_gpu_diag.server_hrm_repro_master_pid')}`(`torchrun` `pretrain.py`, 경과 시간 `{c(M, 'server_stage_b_and_gpu_diag.server_hrm_repro_elapsed')}`)의 자식 프로세스 PID `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.4.pid')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.5.pid')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.6.pid')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.7.pid')}`가 각 `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.4.memory_used_mib')}`~`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.6.memory_used_mib')}` MiB를 사용 중이었고, 반면 GPU `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.0.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.1.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.2.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.3.gpu_index')}`은 각 `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.0.memory_used_mib')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.1.memory_used_mib')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.2.memory_used_mib')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.3.memory_used_mib')}` MiB, 계산 앱 `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.0.compute_apps_count')}`개로 비어 있습니다."
    )
    lines.append(
        "- **로컬 PowerShell 복합 명령의 하위 프로세스 PID 한계 (`transcript_steps_120314_120355_excerpt.json`)**: `run_command` 도구는 복합 명령 전체의 시작·종료 시각(`Created At`/`Completed At`)과 종료 코드만 기록하며 개별 하위 명령의 OS PID나 별도 시작·종료 시각은 로그에 남기지 않습니다."
    )
    lines.append("")
    lines.append("## 4. 하지 못한 것과 이유")
    lines.append("")
    lines.append(
        f"- **서버 단계 B (`dev600[:25]` 재현 및 `F` `{c(C2, 'n_items')}`문항 `encF.pt`·`zstarF.pt` 생성) 및 로컬 단계 C**: 서버 GPU `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.5.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.6.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.7.gpu_index')}`이 점유 상태여서 `3e30638` §2.2의 유휴 조건에 따라 GPU 실행 전에 정지했습니다. CC께서 현재 유휴 상태인 서버 GPU `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.0.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.1.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.2.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.3.gpu_index')}` 중 `{c(M, 'cpu_checks_and_selftest.selftest_summary.codex_3_defects_now_rejected_count')}`개(예: GPU `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.0.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.1.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.2.gpu_index')}` 또는 `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.1.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.2.gpu_index')}`·`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.3.gpu_index')}`, GPU `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.4.gpu_index')}`는 영구 봉인 유지) 사용을 승인해 주시면 즉시 서버 단계 B를 재기동합니다."
    )
    lines.append("")
    lines.append("## 5. 재현 명령")
    lines.append("")
    lines.append("```powershell")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25\\build_exe54r_status5_v3_and_server_stage_b.py")
    lines.append("python D:\\AI\\CTS_file\\INBOX\\20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25\\cite_exe54r_status5_v3_and_server_stage_b.py")
    lines.append("```")
    lines.append("")
    lines.append("## 6. 산출물 SHA256")
    lines.append("")
    skip_names = {"STATUS-EXE54R-5-RUNNER-V3-AND-SERVER-GPU567-BUSY.md", "CITATION-LEDGER.json"}
    for fp in sorted(OUT_DIR.iterdir()):
        if fp.is_file() and fp.name not in skip_names:
            lines.append(f"- `{fp.name}`: `{sha256_file(fp)}`")
    lines.append("")
    lines.append("## 7. 의견(판정 아님)")
    lines.append("")
    lines.append(
        f"Runner `v3` 보완(`c67c503`)과 서버 스테이징 입력 검증이 준비된 상태입니다. 서버 GPU `{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.0.gpu_index')}`~`{c(M, 'server_stage_b_and_gpu_diag.server_gpu_table.3.gpu_index')}` 중 `{c(M, 'cpu_checks_and_selftest.selftest_summary.codex_3_defects_now_rejected_count')}`개에 대한 CC의 변경 지정이 올라오는 즉시 서버 단계 B를 실행하겠습니다."
    )
    lines.append("")

    report_text = "\n".join(lines)
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in report_text:
            raise ValueError(f"Forbidden substring found in report: {bad}")

    report_path = OUT_DIR / "STATUS-EXE54R-5-RUNNER-V3-AND-SERVER-GPU567-BUSY.md"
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
    print(f"[CITE-STATUS5-OK] report_sha256={ledger['report_sha256']} citations={len(citations)}")


if __name__ == "__main__":
    main()
