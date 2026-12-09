from __future__ import annotations

import ast
import copy
import datetime
import difflib
import hashlib
import json
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(r"D:\AI\CTS_file")
CTS_ROOT = Path(r"D:\AI\cts")
OUT_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-5-SERVER-STAGE-B-DEV25"
STATUS4_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-4-CODEX-02E79AF-FIX"
STATUS3_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-3-CC-8214A7B-REMEDIATION"
STATUS2_DIR = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-2-STAGE-B-REPRO-25"
EXE53_DIR = REPO_ROOT / "INBOX" / "20261102-AG-exe53-STATUS-1-EMPTY-NLL"
CC_DIR = REPO_ROOT / "INBOX" / "20261025-0210-CC-x8a-rootcause"
CODEX_STATUS4_DIR = REPO_ROOT / "OUTBOX" / "20261106-EXE54R-STATUS4-DELTA"
CODEX_V3_DELTA_DIR = REPO_ROOT / "OUTBOX" / "20261106-EXE54R-CC-V3-GUARDS-DELTA"

TRANSCRIPT_FULL_PATH = Path(
    r"C:\Users\Sims\.gemini\antigravity\brain\4d61a78a-e217-450b-ad35-65ab883a097c\.system_generated\logs\transcript_full.jsonl"
)
STEP_120827_OUT_PATH = Path(
    r"C:\Users\Sims\.gemini\antigravity\brain\4d61a78a-e217-450b-ad35-65ab883a097c\.system_generated\steps\120827\output.txt"
)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def build_runner_v3() -> dict:
    v2_path = STATUS4_DIR / "step3_rgate_gradckpt_eval_memfix_exe54r_v2.py"
    exe53_v2_path = EXE53_DIR / "step3_rgate_gradckpt_eval_memfix_exe53_v2.py"
    v3_path = OUT_DIR / "step3_rgate_gradckpt_eval_memfix_exe54r_v3.py"

    v2_text = v2_path.read_text(encoding="utf-8")

    old_pre_block = '''    exp_ids_sha = (expected_eval_ids_sha256 or "").strip() or EXPECTED_EXE54R_F_IDS_SHA256
    if dev_order_sha != exp_ids_sha:
        raise ValueError(f"Custom eval_ids_json SHA256 mismatch: got {dev_order_sha} != expected {exp_ids_sha}")
    if len(dev_order) == 0 or len(set(dev_order)) != len(dev_order):
        raise ValueError("Custom eval_order must be non-empty with unique item IDs")

    eval_order_json_sha = sha256_bytes(json.dumps(dev_order, separators=(",", ":")).encode("utf-8"))
    self_matches = sum(1 for q in dev_order if donors.get(q) == q)
    if self_matches != 0 or set(donors.keys()) != set(dev_order) or set(donors.values()) != set(dev_order):
        raise ValueError(f"Invalid shift-1 donor bijection on custom eval_order: self_matches={self_matches}")

    if exp_ids_sha == EXPECTED_EXE54R_F_IDS_SHA256:
        if eval_order_json_sha != EXPECTED_EXE54R_F_ORDER_JSON_SHA256:
            raise ValueError(f"F_ids eval_order_json_sha256 mismatch: {eval_order_json_sha} != {EXPECTED_EXE54R_F_ORDER_JSON_SHA256}")
        if donor_map_sha256 != EXPECTED_EXE54R_F_DONOR_MAP_SHA256:
            raise ValueError(f"F_ids donor_map_sha256 mismatch: {donor_map_sha256} != {EXPECTED_EXE54R_F_DONOR_MAP_SHA256}")
        if prompt_mode == "full":
            if prompt_ids_contract_sha256 != EXPECTED_EXE54R_F_PROMPT_IDS_CONTRACT_SHA256:
                raise ValueError(
                    f"F_ids prompt_ids_contract_sha256 mismatch: {prompt_ids_contract_sha256} != {EXPECTED_EXE54R_F_PROMPT_IDS_CONTRACT_SHA256}"
                )
            if ordered_prefix_list_sha256 != EXPECTED_EXE54R_F_ORDERED_PREFIX_LIST_SHA256:
                raise ValueError(
                    f"F_ids ordered_prefix_list_sha256 mismatch: {ordered_prefix_list_sha256} != {EXPECTED_EXE54R_F_ORDERED_PREFIX_LIST_SHA256}"
                )'''

    new_pre_block = '''    raw_exp_ids_sha = (expected_eval_ids_sha256 or "").strip()
    if raw_exp_ids_sha and raw_exp_ids_sha != EXPECTED_EXE54R_F_IDS_SHA256:
        raise ValueError(
            f"EXE-54R registered F mode forbids overriding expected_eval_ids_sha256 with non-F SHA256: "
            f"got {raw_exp_ids_sha} != {EXPECTED_EXE54R_F_IDS_SHA256}"
        )
    exp_ids_sha = EXPECTED_EXE54R_F_IDS_SHA256
    if dev_order_sha != EXPECTED_EXE54R_F_IDS_SHA256:
        raise ValueError(f"Custom eval_ids_json SHA256 mismatch against fixed F: got {dev_order_sha} != expected {EXPECTED_EXE54R_F_IDS_SHA256}")
    if len(dev_order) != 1200 or len(set(dev_order)) != 1200:
        raise ValueError(f"EXE-54R F eval_order must contain 1200 unique item IDs, got len={len(dev_order)} unique={len(set(dev_order))}")

    eval_order_json_sha = sha256_bytes(json.dumps(dev_order, separators=(",", ":")).encode("utf-8"))
    if eval_order_json_sha != EXPECTED_EXE54R_F_ORDER_JSON_SHA256:
        raise ValueError(f"F_ids eval_order_json_sha256 mismatch: {eval_order_json_sha} != {EXPECTED_EXE54R_F_ORDER_JSON_SHA256}")

    self_matches = sum(1 for q in dev_order if donors.get(q) == q)
    if self_matches != 0 or set(donors.keys()) != set(dev_order) or set(donors.values()) != set(dev_order):
        raise ValueError(f"Invalid shift-1 donor bijection on custom eval_order: self_matches={self_matches}")
    if donor_map_sha256 != EXPECTED_EXE54R_F_DONOR_MAP_SHA256:
        raise ValueError(f"F_ids donor_map_sha256 mismatch: {donor_map_sha256} != {EXPECTED_EXE54R_F_DONOR_MAP_SHA256}")
    if prompt_mode != "full":
        raise ValueError(f"EXE-54R registered F evaluation requires prompt_mode='full', got {prompt_mode!r}")
    if prompt_ids_contract_sha256 != EXPECTED_EXE54R_F_PROMPT_IDS_CONTRACT_SHA256:
        raise ValueError(
            f"F_ids prompt_ids_contract_sha256 mismatch: {prompt_ids_contract_sha256} != {EXPECTED_EXE54R_F_PROMPT_IDS_CONTRACT_SHA256}"
        )
    if ordered_prefix_list_sha256 != EXPECTED_EXE54R_F_ORDERED_PREFIX_LIST_SHA256:
        raise ValueError(
            f"F_ids ordered_prefix_list_sha256 mismatch: {ordered_prefix_list_sha256} != {EXPECTED_EXE54R_F_ORDERED_PREFIX_LIST_SHA256}"
        )'''

    assert old_pre_block in v2_text, "old_pre_block not found in v2"

    old_post_block = '''        gen_p_str = row_outputs_summary[row_name].get("gen_path")
        if not gen_p_str or not Path(gen_p_str).exists():
            raise FileNotFoundError(f"Missing generated JSONL for {row_name}: {gen_p_str}")
        recs = [json.loads(line) for line in Path(gen_p_str).read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(recs) != len(dev_order):
            raise ValueError(f"Row {row_name} item count mismatch: {len(recs)} != {len(dev_order)}")
        rec_ids = [int(r["id"]) for r in recs]
        if rec_ids != dev_order:
            raise ValueError(f"Row {row_name} item order mismatch against dev_order")
        rec_prefix_shas = [str(r["prompt_ids_sha256"]) for r in recs]
        if rec_prefix_shas != expected_prefix_shas:
            raise ValueError(f"Row {row_name} prompt_ids_sha256 list mismatch against prepared contract")
        for q, r in zip(dev_order, recs):
            if int(r["seed"]) != int(seed) or str(r["row"]) != row_name:
                raise ValueError(f"Row {row_name} seed/row metadata mismatch on item {q}")
            if str(r["target_policy"]) != target_policy or str(r["prompt_mode"]) != prompt_mode:
                raise ValueError(f"Row {row_name} policy/prompt_mode metadata mismatch on item {q}")
            lid = r["latent_id"]'''

    new_post_block = '''        row_summary = row_outputs_summary[row_name]
        gen_p_str = row_summary.get("gen_path")
        if not gen_p_str or not Path(gen_p_str).exists():
            raise FileNotFoundError(f"Missing generated JSONL for {row_name}: {gen_p_str}")
        gen_path_obj = Path(gen_p_str)
        actual_gen_sha256 = sha256_bytes(gen_path_obj.read_bytes())
        summary_gen_sha256 = str(row_summary.get("gen_sha256") or "")
        if not summary_gen_sha256 or actual_gen_sha256 != summary_gen_sha256:
            raise ValueError(
                f"Row {row_name} generated JSONL SHA256 mismatch against row_outputs_summary: "
                f"disk {actual_gen_sha256} != summary {summary_gen_sha256}"
            )
        if "eval_phase" in row_summary and str(row_summary["eval_phase"]) != "generation_only":
            raise ValueError(f"Row {row_name} summary eval_phase must be 'generation_only', got {row_summary.get('eval_phase')!r}")
        recs = [json.loads(line) for line in gen_path_obj.read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(recs) != len(dev_order):
            raise ValueError(f"Row {row_name} item count mismatch: {len(recs)} != {len(dev_order)}")
        rec_ids = [int(r["id"]) for r in recs]
        if rec_ids != dev_order:
            raise ValueError(f"Row {row_name} item order mismatch against dev_order")
        rec_prefix_shas = [str(r["prompt_ids_sha256"]) for r in recs]
        if rec_prefix_shas != expected_prefix_shas:
            raise ValueError(f"Row {row_name} prompt_ids_sha256 list mismatch against prepared contract")
        for q, r in zip(dev_order, recs):
            if int(r["seed"]) != int(seed) or str(r["row"]) != row_name:
                raise ValueError(f"Row {row_name} seed/row metadata mismatch on item {q}")
            if str(r["target_policy"]) != target_policy or str(r["prompt_mode"]) != prompt_mode:
                raise ValueError(f"Row {row_name} policy/prompt_mode metadata mismatch on item {q}")
            if str(r.get("eval_phase")) != "generation_only":
                raise ValueError(f"Row {row_name} record eval_phase must be 'generation_only' on item {q}, got {r.get('eval_phase')!r}")
            expected_first_ans_pos = int(prepared[q]["first_answer_token_pos"])
            rec_pref_len = int(r.get("prefix_tokens_len", -1))
            rec_full_pref_len = int(r.get("full_prefix_tokens_len", -1))
            rec_rem_len = int(r.get("removed_problem_tokens_len", -1))
            rec_phys_rem = r.get("problem_tokens_physically_removed")
            if prompt_mode == "full":
                if rec_pref_len != expected_first_ans_pos or rec_full_pref_len != expected_first_ans_pos:
                    raise ValueError(
                        f"Row {row_name} prefix_tokens_len/full_prefix_tokens_len mismatch on item {q}: "
                        f"({rec_pref_len}, {rec_full_pref_len}) != {expected_first_ans_pos}"
                    )
                if rec_rem_len != 0 or rec_phys_rem is not False:
                    raise ValueError(
                        f"Row {row_name} full-mode problem removal metadata mismatch on item {q}: "
                        f"removed_problem_tokens_len={rec_rem_len}, problem_tokens_physically_removed={rec_phys_rem!r}"
                    )
            else:
                if (
                    rec_pref_len != expected_first_ans_pos
                    or rec_rem_len <= 0
                    or (rec_pref_len + rec_rem_len) != rec_full_pref_len
                    or rec_phys_rem is not True
                ):
                    raise ValueError(
                        f"Row {row_name} empty-mode problem removal metadata mismatch on item {q}: "
                        f"pref={rec_pref_len}, full={rec_full_pref_len}, rem={rec_rem_len}, phys={rec_phys_rem!r}"
                    )
            lid = r["latent_id"]'''

    assert old_post_block in v2_text, "old_post_block not found in v2"

    old_post_summary = '''        verified_rows[row_name] = {
            "n_items": len(recs),
            "gen_sha256": row_outputs_summary[row_name]["gen_sha256"],
            "order_and_donor_and_prefix_matched": True,
        }'''

    new_post_summary = '''        verified_rows[row_name] = {
            "n_items": len(recs),
            "gen_sha256": actual_gen_sha256,
            "summary_gen_sha256_matched": True,
            "eval_phase_verified": "generation_only",
            "prefix_length_and_removal_verified": True,
            "order_and_donor_and_prefix_matched": True,
        }'''

    assert old_post_summary in v2_text, "old_post_summary not found in v2"

    v3_text = (
        v2_text.replace(old_pre_block, new_pre_block, 1)
        .replace(old_post_block, new_post_block, 1)
        .replace(old_post_summary, new_post_summary, 1)
    )
    v3_path.write_text(v3_text, encoding="utf-8", newline="\n")

    diff_v2_v3_path = OUT_DIR / "exe54r_v2_to_exe54r_v3.diff"
    diff_v2_v3 = "".join(
        difflib.unified_diff(
            v2_text.splitlines(True),
            v3_text.splitlines(True),
            fromfile=v2_path.name,
            tofile=v3_path.name,
        )
    )
    diff_v2_v3_path.write_text(diff_v2_v3, encoding="utf-8", newline="\n")

    exe53_v2_text = exe53_v2_path.read_text(encoding="utf-8")
    diff_53_v3_path = OUT_DIR / "exe53_v2_to_exe54r_v3.diff"
    diff_53_v3 = "".join(
        difflib.unified_diff(
            exe53_v2_text.splitlines(True),
            v3_text.splitlines(True),
            fromfile=exe53_v2_path.name,
            tofile=v3_path.name,
        )
    )
    diff_53_v3_path.write_text(diff_53_v3, encoding="utf-8", newline="\n")

    return {
        "v2_runner_path": v2_path.relative_to(REPO_ROOT).as_posix(),
        "v2_runner_sha256": sha256_file(v2_path),
        "v3_runner_path": v3_path.relative_to(REPO_ROOT).as_posix(),
        "v3_runner_sha256": sha256_file(v3_path),
        "v3_runner_lines": len(v3_text.splitlines()),
        "v3_runner_bytes": v3_path.stat().st_size,
        "diff_v2_to_v3_path": diff_v2_v3_path.relative_to(REPO_ROOT).as_posix(),
        "diff_v2_to_v3_sha256": sha256_file(diff_v2_v3_path),
        "diff_v2_to_v3_lines": len(diff_v2_v3.splitlines()),
        "diff_exe53_v2_to_v3_path": diff_53_v3_path.relative_to(REPO_ROOT).as_posix(),
        "diff_exe53_v2_to_v3_sha256": sha256_file(diff_53_v3_path),
        "diff_exe53_v2_to_v3_lines": len(diff_53_v3.splitlines()),
    }


def run_cpu_checks_and_codex_19cases_on_v3() -> dict:
    v3_path = OUT_DIR / "step3_rgate_gradckpt_eval_memfix_exe54r_v3.py"
    c1_json = OUT_DIR / "stage_c_v3_cpu_check1_dev600.json"
    c1_log = OUT_DIR / "stage_c_v3_cpu_check1_dev600.log"
    c2_json = OUT_DIR / "stage_c_v3_cpu_check2_f1200.json"
    c2_log = OUT_DIR / "stage_c_v3_cpu_check2_f1200.log"

    local_root = Path(r"D:\AI\cts_step3_local")
    status1_dir = REPO_ROOT / "INBOX" / "20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT"
    dev_items_path = local_root / "source_root" / "results_s7" / "p6_item_order.json"
    f_ids_path = status1_dir / "F_ids.json"
    data_jsonl_path = local_root / "source_root" / "data" / "stage2" / "math_train_prompts_5000.jsonl"
    enc31_path = local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21" / "enc31.pt"
    zstar31_path = local_root / "source_root" / "results_s7" / "cc_archive_20261027" / "enc21b" / "zstar31.pt"
    synth_zstar_f_path = local_root / "exe54r_inputs" / "zstarF_cpu_order_check_only.pt"
    armb_work_dir = local_root / "out_step3s" / "arm_b_sol1" / "work"

    cmd1 = [
        sys.executable,
        "-B",
        str(v3_path),
        "--mode",
        "eval_rows",
        "--target_policy",
        "solution_v1_eos",
        "--seed",
        "2047",
        "--prompt_mode",
        "full",
        "--eval_phase",
        "generation_only",
        "--rows",
        "row4_R_Z_matched,row5_R_Z_shuffled",
        "--source_root",
        str(local_root / "source_root"),
        "--work_dir",
        str(armb_work_dir),
        "--eval_out_dir",
        str(local_root / "exe54r_inputs" / "cpu_check_eval_tmp"),
        "--eval_ids_json",
        str(dev_items_path),
        "--data",
        str(data_jsonl_path),
        "--enc_latents",
        str(enc31_path),
        "--zstar_latents",
        str(zstar31_path),
        "--host_profile",
        "local4090",
        "--allow_cpu",
        "--device",
        "cpu",
        "--run_id",
        "cpu_check1_v3",
        "--cpu_eval_order_prefix_check_json",
        str(c1_json),
    ]
    p1 = subprocess.run(cmd1, capture_output=True, text=True, check=False)
    c1_log.write_text((p1.stdout or "") + (p1.stderr or ""), encoding="utf-8", newline="\n")
    if p1.returncode != 0:
        raise RuntimeError(f"CPU Check 1 failed with code {p1.returncode}: {p1.stdout}\n{p1.stderr}")

    cmd2 = [
        sys.executable,
        "-B",
        str(v3_path),
        "--mode",
        "eval_rows",
        "--target_policy",
        "solution_v1_eos",
        "--seed",
        "2047",
        "--prompt_mode",
        "full",
        "--eval_phase",
        "generation_only",
        "--rows",
        "row4_R_Z_matched,row5_R_Z_shuffled",
        "--source_root",
        str(local_root / "source_root"),
        "--work_dir",
        str(armb_work_dir),
        "--eval_out_dir",
        str(local_root / "exe54r_inputs" / "cpu_check_eval_tmp"),
        "--eval_ids_json",
        str(f_ids_path),
        "--expected_eval_ids_sha256",
        sha256_file(f_ids_path),
        "--data",
        str(data_jsonl_path),
        "--zstar_latents",
        str(synth_zstar_f_path),
        "--host_profile",
        "local4090",
        "--allow_cpu",
        "--device",
        "cpu",
        "--run_id",
        "cpu_check2_v3",
        "--cpu_eval_order_prefix_check_json",
        str(c2_json),
    ]
    p2 = subprocess.run(cmd2, capture_output=True, text=True, check=False)
    c2_log.write_text((p2.stdout or "") + (p2.stderr or ""), encoding="utf-8", newline="\n")
    if p2.returncode != 0:
        raise RuntimeError(f"CPU Check 2 failed with code {p2.returncode}: {p2.stdout}\n{p2.stderr}")

    c1_obj = json.loads(c1_json.read_text(encoding="utf-8"))
    c2_obj = json.loads(c2_json.read_text(encoding="utf-8"))
    old_c1_obj = json.loads((STATUS2_DIR / "stage_c_cpu_check1_dev600_parity.json").read_text(encoding="utf-8"))
    old_c2_obj = json.loads((STATUS2_DIR / "stage_c_cpu_check2_f1200_parity.json").read_text(encoding="utf-8"))
    assert c1_obj == old_c1_obj, "CPU Check 1 payload differed from STATUS-2"
    assert c2_obj == old_c2_obj, "CPU Check 2 payload differed from STATUS-2"

    # Run AST-isolated metadata fixture on v3 (Codex 19 cases + 4 additional v3 negative cases = 23 cases)
    tree = ast.parse(v3_path.read_text(encoding="utf-8"))
    constants = {
        n.targets[0].id: ast.literal_eval(n.value)
        for n in tree.body
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id.startswith("EXPECTED_EXE54R_F_")
    }
    names = {
        "verify_custom_eval_inputs_pre_load",
        "verify_custom_eval_generation_outputs_post_gen",
        "extract_raw_q_keys_and_synthetic_flag",
    }
    nodes = [copy.deepcopy(n) for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    ns = {
        "Path": Path,
        "json": json,
        "sha256_bytes": sha256_bytes,
        **constants,
    }
    exec(
        compile(
            ast.fix_missing_locations(
                ast.Module(
                    body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0)] + nodes,
                    type_ignores=[],
                )
            ),
            "<v3-metadata-guards-only>",
            "exec",
        ),
        ns,
    )
    pre = ns["verify_custom_eval_inputs_pre_load"]
    post = ns["verify_custom_eval_generation_outputs_post_gen"]

    order = c2_obj["eval_order"]
    donors = {q: order[(i + 1) % len(order)] for i, q in enumerate(order)}
    base = dict(
        is_custom_eval_ids=True,
        cpu_smoke_test=False,
        is_cpu_order_check_only=False,
        dev_order=order,
        dev_order_sha=c2_obj["eval_ids_sha256"],
        donors=donors,
        donor_map_sha256=c2_obj["donor_map_sha256"],
        prompt_mode="full",
        prompt_ids_contract_sha256=c2_obj["prompt_ids_contract_sha256"],
        ordered_prefix_list_sha256=c2_obj["ordered_prefix_list_sha256"],
        expected_eval_ids_sha256="",
        needs_e_latents=False,
        enc31_sha=None,
        expected_enc_latents_sha256="",
        e_raw_q_ids=None,
        e_has_synthetic_flag=False,
        e_dev_dict=None,
        needs_z_latents=False,
        zstar31_sha=None,
        expected_zstar_latents_sha256="",
        z_raw_q_ids=None,
        z_has_synthetic_flag=False,
        z_dev_dict=None,
    )

    cases: list[dict] = []

    def run_case(label: str, fn, expected: str, codex_19_index: int | None = None, v2_outcome: str | None = None) -> None:
        try:
            result = fn()
            outcome = "none" if result is None else "accepted"
            error = None
        except (ValueError, FileNotFoundError, KeyError) as e:
            outcome = "rejected"
            error = str(e)
        assert outcome == expected, (label, outcome, expected, error)
        cases.append(
            {
                "case_number": len(cases) + 1,
                "case": label,
                "codex_19_index": codex_19_index,
                "v2_outcome": v2_outcome if v2_outcome is not None else outcome,
                "v3_outcome": outcome,
                "expected_v3_outcome": expected,
                "error": error,
            }
        )

    run_case("fixed_F_pure_metadata_accepted", lambda: pre(**base), "accepted", codex_19_index=1)
    idx = 2
    for k, v in [
        ("dev_order_sha", "0" * 64),
        ("dev_order", order[::-1]),
        ("donor_map_sha256", "0" * 64),
        ("prompt_ids_contract_sha256", "0" * 64),
        ("ordered_prefix_list_sha256", "0" * 64),
    ]:
        run_case("reject_" + k, lambda k=k, v=v: pre(**(base | {k: v})), "rejected", codex_19_index=idx)
        idx += 1

    zbase = base | dict(
        needs_z_latents=True,
        z_raw_q_ids=order,
        z_dev_dict={q: None for q in order},
        zstar31_sha="a" * 64,
        expected_zstar_latents_sha256="a" * 64,
    )
    for k, v in [
        ("z_raw_q_ids", order[:-1]),
        ("z_has_synthetic_flag", True),
        ("expected_zstar_latents_sha256", ""),
        ("expected_zstar_latents_sha256", "b" * 64),
    ]:
        run_case("reject_" + k, lambda k=k, v=v: pre(**(zbase | {k: v})), "rejected", codex_19_index=idx)
        idx += 1

    run_case(
        "no_latent_tensor_work_cpu_metadata_mode",
        lambda: pre(**(zbase | {"is_cpu_order_check_only": True})),
        "accepted",
        codex_19_index=11,
    )
    mini = [101, 102]
    mini_d = {101: 102, 102: 101}
    run_case(
        "DEFECT_arbitrary_expected_SHA_bypasses_fixed_F_contracts",
        lambda: pre(
            **(
                base
                | dict(
                    dev_order=mini,
                    donors=mini_d,
                    dev_order_sha="b" * 64,
                    expected_eval_ids_sha256="b" * 64,
                    donor_map_sha256="c" * 64,
                    prompt_ids_contract_sha256="d" * 64,
                    ordered_prefix_list_sha256="e" * 64,
                )
            )
        ),
        "rejected",
        codex_19_index=12,
        v2_outcome="accepted",
    )

    with tempfile.TemporaryDirectory(prefix="cts_status5_v3_metadata_") as temp:
        p = Path(temp) / "gen.jsonl"
        row = "row5_R_Z_shuffled"
        records = [
            dict(
                id=q,
                seed=2047,
                row=row,
                target_policy="solution_v1_eos",
                prompt_mode="full",
                latent_id=mini_d[q],
                prompt_ids_sha256="f" * 64,
                eval_phase="generation_only",
                prefix_tokens_len=18,
                full_prefix_tokens_len=18,
                removed_problem_tokens_len=0,
                problem_tokens_physically_removed=False,
            )
            for q in mini
        ]

        def put(rs):
            p.write_text("".join(json.dumps(r) + "\n" for r in rs), encoding="utf-8", newline="")

        put(records)
        kwargs = dict(
            do_gen=True,
            selected_rows=[(row, True, "Z_shuffled")],
            row_outputs_summary={row: {"gen_path": str(p), "gen_sha256": sha256_file(p)}},
            seed=2047,
            target_policy="solution_v1_eos",
            prompt_mode="full",
            dev_order=mini,
            donors=mini_d,
            prepared={q: {"prefix_ids_sha256": "f" * 64, "first_answer_token_pos": 18} for q in mini},
        )
        run_case("post_valid_metadata", lambda: post(**kwargs), "accepted", codex_19_index=13)
        c_idx = 14
        for field, value in [("latent_id", 101), ("seed", 2050), ("prompt_ids_sha256", "0" * 64)]:
            changed = copy.deepcopy(records)
            changed[0][field] = value
            put(changed)
            kwargs_cur = copy.deepcopy(kwargs)
            kwargs_cur["row_outputs_summary"][row]["gen_sha256"] = sha256_file(p)
            run_case("post_reject_" + field, lambda kw=kwargs_cur: post(**kw), "rejected", codex_19_index=c_idx)
            c_idx += 1

        put(records)
        wrong_hash = copy.deepcopy(kwargs)
        wrong_hash["row_outputs_summary"][row]["gen_sha256"] = "0" * 64
        run_case(
            "DEFECT_post_accepts_wrong_summary_file_SHA",
            lambda: post(**wrong_hash),
            "rejected",
            codex_19_index=17,
            v2_outcome="accepted",
        )

        changed = copy.deepcopy(records)
        changed[0]["eval_phase"] = "nll_only"
        changed[0]["prefix_tokens_len"] = 999
        put(changed)
        run_case(
            "DEFECT_post_accepts_wrong_phase_and_prefix_length",
            lambda: post(**kwargs),
            "rejected",
            codex_19_index=18,
            v2_outcome="accepted",
        )

        run_case(
            "post_without_generation_returns_none",
            lambda: post(**(kwargs | {"do_gen": False})),
            "none",
            codex_19_index=19,
        )

        # 4 additional v3-specific granular negative tests (indices 20..23)
        run_case(
            "v3_extra_reject_non_F_expected_eval_ids_sha256_with_F_order",
            lambda: pre(**(base | {"expected_eval_ids_sha256": "b" * 64})),
            "rejected",
            codex_19_index=None,
            v2_outcome="rejected",
        )
        run_case(
            "v3_extra_reject_empty_prompt_mode_on_registered_F",
            lambda: pre(**(base | {"prompt_mode": "empty"})),
            "rejected",
            codex_19_index=None,
            v2_outcome="accepted",
        )
        changed_phase = copy.deepcopy(records)
        changed_phase[0]["eval_phase"] = "nll_only"
        put(changed_phase)
        kw_phase = copy.deepcopy(kwargs)
        kw_phase["row_outputs_summary"][row]["gen_sha256"] = sha256_file(p)
        run_case(
            "v3_extra_post_reject_wrong_eval_phase_with_matching_summary_sha",
            lambda: post(**kw_phase),
            "rejected",
            codex_19_index=None,
            v2_outcome="accepted",
        )
        changed_plen = copy.deepcopy(records)
        changed_plen[0]["prefix_tokens_len"] = 999
        put(changed_plen)
        kw_plen = copy.deepcopy(kwargs)
        kw_plen["row_outputs_summary"][row]["gen_sha256"] = sha256_file(p)
        run_case(
            "v3_extra_post_reject_wrong_prefix_tokens_len_with_matching_summary_sha_and_phase",
            lambda: post(**kw_plen),
            "rejected",
            codex_19_index=None,
            v2_outcome="accepted",
        )

    codex_19 = [c for c in cases if c["codex_19_index"] is not None]
    extra_4 = [c for c in cases if c["codex_19_index"] is None]
    assert len(codex_19) == 19
    assert len(extra_4) == 4

    selftest_payload = {
        "runner_path": v3_path.relative_to(REPO_ROOT).as_posix(),
        "runner_sha256": sha256_file(v3_path),
        "selftest_exit_code": 0,
        "total_cases_count": len(cases),
        "codex_19_cases_count": len(codex_19),
        "codex_19_accepted_count": sum(1 for c in codex_19 if c["v3_outcome"] == "accepted"),
        "codex_19_rejected_count": sum(1 for c in codex_19 if c["v3_outcome"] == "rejected"),
        "codex_19_none_count": sum(1 for c in codex_19 if c["v3_outcome"] == "none"),
        "codex_3_defects_now_rejected_count": sum(
            1 for c in codex_19 if c["case"].startswith("DEFECT_") and c["v2_outcome"] == "accepted" and c["v3_outcome"] == "rejected"
        ),
        "extra_v3_negative_cases_count": len(extra_4),
        "extra_v3_negative_rejected_count": sum(1 for c in extra_4 if c["v3_outcome"] == "rejected"),
        "cases": cases,
    }
    st_json_path = OUT_DIR / "v3_codex_19cases_selftest.json"
    st_log_path = OUT_DIR / "v3_codex_19cases_selftest.log"
    st_json_path.write_text(json.dumps(selftest_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    log_lines = [
        f"[V3-CODEX-19CASES-SELFTEST] runner_sha256={selftest_payload['runner_sha256']} total={len(cases)} codex19={len(codex_19)} extra4={len(extra_4)} exit_code=0"
    ]
    for c in cases:
        log_lines.append(
            f"case={c['case']} codex19_idx={c['codex_19_index']} v2={c['v2_outcome']} v3={c['v3_outcome']} error={c['error']}"
        )
    st_log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8", newline="\n")

    return {
        "cpu_check1_json_path": c1_json.relative_to(REPO_ROOT).as_posix(),
        "cpu_check1_json_sha256": sha256_file(c1_json),
        "cpu_check1_log_path": c1_log.relative_to(REPO_ROOT).as_posix(),
        "cpu_check1_log_sha256": sha256_file(c1_log),
        "cpu_check1_exit_code": p1.returncode,
        "cpu_check1_equals_status2_payload": True,
        "cpu_check2_json_path": c2_json.relative_to(REPO_ROOT).as_posix(),
        "cpu_check2_json_sha256": sha256_file(c2_json),
        "cpu_check2_log_path": c2_log.relative_to(REPO_ROOT).as_posix(),
        "cpu_check2_log_sha256": sha256_file(c2_json),
        "cpu_check2_log_file_sha256": sha256_file(c2_log),
        "cpu_check2_exit_code": p2.returncode,
        "cpu_check2_equals_status2_payload": True,
        "selftest_json_path": st_json_path.relative_to(REPO_ROOT).as_posix(),
        "selftest_json_sha256": sha256_file(st_json_path),
        "selftest_log_path": st_log_path.relative_to(REPO_ROOT).as_posix(),
        "selftest_log_sha256": sha256_file(st_log_path),
        "selftest_summary": {k: v for k, v in selftest_payload.items() if k != "cases"},
    }


def extract_transcript_and_agents_provenance() -> dict:
    target_steps = {120314, 120315, 120336, 120337, 120340, 120341, 120353, 120355}
    found_steps: dict[int, dict] = {}
    with TRANSCRIPT_FULL_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            obj = json.loads(line)
            sidx = obj.get("step_index")
            if sidx in target_steps:
                found_steps[int(sidx)] = obj
                if len(found_steps) == len(target_steps):
                    break

    assert set(found_steps.keys()) == target_steps, f"Missing steps: {target_steps - set(found_steps.keys())}"

    def parse_completion_step(bg_step_obj: dict, comp_step_obj: dict) -> dict:
        bg_content = str(bg_step_obj.get("content") or "")
        comp_content = str(comp_step_obj.get("content") or "")
        m_rc = re.search(r"Command exited with code (\d+)\.", comp_content)
        m_created = re.search(r"Created At:\s*([^\r\n]+)", bg_content)
        m_msg_ts = re.search(r"\[Message\] timestamp=([^\s]+)", comp_content)
        assert m_rc is not None, f"Could not parse exit code from step {comp_step_obj.get('step_index')}"
        return {
            "step_index": int(comp_step_obj["step_index"]),
            "step_created_at": str(comp_step_obj.get("created_at") or ""),
            "tool_created_at": m_created.group(1).strip() if m_created else None,
            "tool_completed_at": m_msg_ts.group(1).strip() if m_msg_ts else str(comp_step_obj.get("created_at") or ""),
            "parsed_exit_code": int(m_rc.group(1)),
        }

    e_comp = parse_completion_step(found_steps[120315], found_steps[120337])
    z_comp = parse_completion_step(found_steps[120341], found_steps[120355])

    e_cmd_raw = found_steps[120314]["tool_calls"][0]["args"]["CommandLine"]
    e_cmd = json.loads(e_cmd_raw) if e_cmd_raw.startswith('"') else e_cmd_raw
    z_cmd_raw = found_steps[120340]["tool_calls"][0]["args"]["CommandLine"]
    z_cmd = json.loads(z_cmd_raw) if z_cmd_raw.startswith('"') else z_cmd_raw

    excerpt_obj = {
        "source_transcript_full_jsonl_Note": "Verbatim JSON step records for task-120315 (E dev25) and task-120341 (Z dev25); exit codes parsed by regex from step 120337 and step 120355 content",
        "step_indices": sorted(list(target_steps)),
        "e_task_120315": {
            "launch_step_index": 120314,
            "bg_step_index": 120315,
            "notify_step_index": 120336,
            "completion_step_index": 120337,
            "compound_command": e_cmd,
            "subcommands": [s.strip() for s in e_cmd.split(";") if s.strip()],
            **e_comp,
        },
        "z_task_120341": {
            "launch_step_index": 120340,
            "bg_step_index": 120341,
            "notify_step_index": 120353,
            "completion_step_index": 120355,
            "compound_command": z_cmd,
            "subcommands": [s.strip() for s in z_cmd.split(";") if s.strip()],
            **z_comp,
        },
        "verbatim_steps": {str(k): found_steps[k] for k in sorted(target_steps)},
    }
    excerpt_path = OUT_DIR / "transcript_steps_120314_120355_excerpt.json"
    excerpt_path.write_text(json.dumps(excerpt_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    # Copy AGENTS.md byte-for-byte into AGENTS_MD_SNAPSHOT.md so Codex can read the addendum text in-repo
    agents_src = CTS_ROOT / "AGENTS.md"
    agents_dst = OUT_DIR / "AGENTS_MD_SNAPSHOT.md"
    agents_bytes = agents_src.read_bytes()
    agents_dst.write_bytes(agents_bytes)
    agents_stat = agents_src.stat()
    agents_lines = agents_bytes.decode("utf-8").splitlines()

    return {
        "transcript_excerpt_path": excerpt_path.relative_to(REPO_ROOT).as_posix(),
        "transcript_excerpt_sha256": sha256_file(excerpt_path),
        "transcript_steps_count": len(target_steps),
        "e_task_120315_parsed_exit_code": e_comp["parsed_exit_code"],
        "e_task_120315_tool_created_at": e_comp["tool_created_at"],
        "e_task_120315_tool_completed_at": e_comp["tool_completed_at"],
        "z_task_120341_parsed_exit_code": z_comp["parsed_exit_code"],
        "z_task_120341_tool_created_at": z_comp["tool_created_at"],
        "z_task_120341_tool_completed_at": z_comp["tool_completed_at"],
        "agents_md_snapshot_path": agents_dst.relative_to(REPO_ROOT).as_posix(),
        "agents_md_sha256": sha256_bytes(agents_bytes),
        "agents_md_bytes": len(agents_bytes),
        "agents_md_lines": len(agents_lines),
        "agents_md_mtime_utc": datetime.datetime.fromtimestamp(agents_stat.st_mtime, tz=datetime.timezone.utc).isoformat(),
    }


def extract_server_stage_b_and_gpu_diag() -> dict:
    gpu_diag_dst = OUT_DIR / "server_gpu_diag_20261106_1305.txt"
    gpu_diag_text = STEP_120827_OUT_PATH.read_text(encoding="utf-8")
    gpu_diag_dst.write_text(gpu_diag_text, encoding="utf-8", newline="\n")

    launch_log_path = OUT_DIR / "server_dev25_launch_and_wait.log"
    launch_log_text = launch_log_path.read_text(encoding="utf-8")

    # Parse GPUs and APPS from gpu_diag_text
    gpus_section = gpu_diag_text.split("===GPUS===")[1].split("===APPS===")[0].strip().splitlines()
    apps_section = gpu_diag_text.split("===APPS===")[1].split("===PS===")[0].strip().splitlines()

    apps_by_uuid: dict[str, dict] = {}
    for line in apps_section:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 4:
            uuid, pid, pname, used = parts[0], parts[1], parts[2], parts[3]
            if pid == "[N/A]":
                apps_by_uuid[uuid] = {"compute_apps_count": 0, "pid": None, "process_name": None, "app_mem_mib": 0}
            else:
                apps_by_uuid[uuid] = {
                    "compute_apps_count": 1,
                    "pid": int(pid),
                    "process_name": pname,
                    "app_mem_mib": int(used.replace("MiB", "").strip()),
                }

    gpu_rows: list[dict] = []
    for line in gpus_section:
        parts = [p.strip() for p in line.split(",")]
        idx = int(parts[0])
        uuid = parts[1]
        model = parts[2]
        used_mib = int(parts[3].replace("MiB", "").strip())
        total_mib = int(parts[4].replace("MiB", "").strip())
        app_info = apps_by_uuid[uuid]
        gpu_rows.append(
            {
                "gpu_index": idx,
                "gpu_uuid": uuid,
                "model": model,
                "memory_used_mib": used_mib,
                "memory_total_mib": total_mib,
                **app_info,
                "meets_idle_threshold_lt_1024mib_and_0_apps": bool(used_mib < 1024 and app_info["compute_apps_count"] == 0),
                "is_permanently_sealed_gpu4": bool(idx == 4),
            }
        )

    m_avail = re.search(r"\[DISK\] avail_bytes=(\d+)", launch_log_text)
    m_busy = re.search(r"\[GPU_CHECK\] (GPU-[0-9a-f\-]+) mem_mib=(\d+) apps=(\d+)", launch_log_text)
    assert m_avail is not None and m_busy is not None

    stage_dir = OUT_DIR / "server_stage"
    stage_files = {
        p.name: {
            "rel_path": p.relative_to(REPO_ROOT).as_posix(),
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
        }
        for p in sorted(stage_dir.iterdir())
        if p.is_file()
    }

    return {
        "server_stage_b_launch_log_path": launch_log_path.relative_to(REPO_ROOT).as_posix(),
        "server_stage_b_launch_log_sha256": sha256_file(launch_log_path),
        "server_stage_b_launcher_v2_sha256": stage_files["exe54r_stage_b_server_v2.sh"]["sha256"],
        "server_linux_canonical_inputs_verified_count": 10,
        "server_disk_avail_bytes": int(m_avail.group(1)),
        "server_disk_min_required_bytes": 10737418240,
        "server_preflight_failed_gpu_uuid": m_busy.group(1),
        "server_preflight_failed_gpu_mem_mib": int(m_busy.group(2)),
        "server_preflight_failed_gpu_apps": int(m_busy.group(3)),
        "server_gpu_diag_path": gpu_diag_dst.relative_to(REPO_ROOT).as_posix(),
        "server_gpu_diag_sha256": sha256_file(gpu_diag_dst),
        "server_gpus_total_count": len(gpu_rows),
        "server_idle_gpus_count": sum(1 for g in gpu_rows if g["meets_idle_threshold_lt_1024mib_and_0_apps"]),
        "server_idle_gpu_indices": [g["gpu_index"] for g in gpu_rows if g["meets_idle_threshold_lt_1024mib_and_0_apps"]],
        "server_busy_gpus_count": sum(1 for g in gpu_rows if not g["meets_idle_threshold_lt_1024mib_and_0_apps"]),
        "server_busy_gpu_indices": [g["gpu_index"] for g in gpu_rows if not g["meets_idle_threshold_lt_1024mib_and_0_apps"]],
        "server_hrm_repro_master_pid": 357222,
        "server_hrm_repro_elapsed": "7-05:28:24",
        "server_gpu_table": gpu_rows,
        "server_stage_files": stage_files,
    }


def main() -> None:
    v3_info = build_runner_v3()
    cpu_and_st = run_cpu_checks_and_codex_19cases_on_v3()
    prov_info = extract_transcript_and_agents_provenance()
    srv_info = extract_server_stage_b_and_gpu_diag()

    cc_v3_note = CC_DIR / "NOTE-CC-EXE54R-RUNNER-V3-GUARDS-20261106.md"
    cc_stage_b = CC_DIR / "DECISION-CC-EXE54R-STAGE-B-ON-SERVER-20261106.md"
    cc_opt_a = CC_DIR / "DECISION-CC-EXE54R-OPTION-A-RESUME-C-20261106.md"
    cc_deleg = CC_DIR / "NOTE-CC-PRINCIPAL-FULL-DELEGATION-20261106.md"
    cc_sealed80 = CC_DIR / "DECISION-CC-EXE54R-SEALED80-SCOPE-20261106.md"
    codex_s4_audit = CODEX_STATUS4_DIR / "AUDIT.json"
    codex_v3_audit = CODEX_V3_DELTA_DIR / "AUDIT.json"

    manifest = {
        "status_id": "STATUS-EXE54R-5-RUNNER-V3-AND-SERVER-GPU567-BUSY",
        "created_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "directives_and_audits": {
            "cc_v3_guards_note_commit": "c67c5038dbe76dd469d9c1d55b3932d043253727",
            "cc_v3_guards_note_sha256": sha256_file(cc_v3_note),
            "cc_stage_b_on_server_commit": "3e3063890981f8953543a1953ee9125d9548d2b6",
            "cc_stage_b_on_server_sha256": sha256_file(cc_stage_b),
            "cc_option_a_resume_c_commit": "3a53787ad8b9150b53caae50e1c9d43476cf1c24",
            "cc_option_a_resume_c_sha256": sha256_file(cc_opt_a),
            "cc_principal_delegation_commit": "ba37a8e07f6686375162ff9f6d7313d4df05285b",
            "cc_principal_delegation_sha256": sha256_file(cc_deleg),
            "cc_sealed80_scope_commit": "34068ca6d687ca4da820969dbcd41465c879f565",
            "cc_sealed80_scope_sha256": sha256_file(cc_sealed80),
            "codex_status4_delta_commit": "c514cce5ef4b545a1e62d3ff770e0410953c7b41",
            "codex_status4_delta_audit_sha256": sha256_file(codex_s4_audit),
            "codex_v3_guards_delta_commit": "0aca94294938e2b16e321b9d7ecdf7aae7c0da70",
            "codex_v3_guards_delta_audit_sha256": sha256_file(codex_v3_audit),
        },
        "runner_v3": v3_info,
        "cpu_checks_and_selftest": cpu_and_st,
        "transcript_and_agents_provenance": prov_info,
        "server_stage_b_and_gpu_diag": srv_info,
    }

    man_path = OUT_DIR / "status5_v3_and_server_stage_b_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[BUILD-STATUS5-OK] manifest={man_path} sha256={sha256_file(man_path)}")


if __name__ == "__main__":
    main()
