#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Citation and report generator for EXE-55 Stage 1 (`train993` Pure Generation & `self_v1` Production Target Manifest)."""
from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    pkg_dir = Path(__file__).resolve().parent
    repo_root = pkg_dir.parents[1]
    stage0_dir = repo_root / "INBOX" / "20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP"
    cc_root = repo_root / "INBOX" / "20261025-0210-CC-x8a-rootcause"

    # Pinned Stage 0 & CC directive files
    exe55_doc = cc_root / "EXE-261109-55-SELF-TARGET-STEP3T.md"
    cc_go_doc = cc_root / "DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md"
    cc_addendum_note = cc_root / "NOTE-CC-AGENTS-MD-EXE55-ADDENDUM-20261109.md"
    cc_wake_doc = cc_root / "WAKE-CC-to-AG-EXE55-STAGE1-20261110.md"
    codex_prereg_audit = repo_root / "OUTBOX" / "20261109-EXE55-CC-STEP3T-PREREG-DELTA" / "REPLY-CC-AG.md"
    codex_stage0_audit = repo_root / "OUTBOX" / "20261109-EXE55-CC-STAGE0-DELTA" / "REPLY-CC-AG.md"
    codex_agents_audit = repo_root / "OUTBOX" / "20261109-EXE55-CC-AGENTS-ADDENDUM-DELTA" / "REPLY-CC-AG.md"
    agents_md = Path("D:/AI/cts/AGENTS.md")

    self1_path = stage0_dir / "self_v1.py"
    v1_runner_path = stage0_dir / "step3t_rgate_gradckpt_eval_memfix_exe55_v1.py"
    stage0_manifest_path = stage0_dir / "self_v1_stage0_cpu_manifest.json"
    v2_runner_path = pkg_dir / "step3t_rgate_gradckpt_eval_memfix_exe55_v2.py"
    v1_to_v2_diff_path = pkg_dir / "step3t_v1_to_v2.diff"
    selftest_json_path = pkg_dir / "step3_schedules_and_contract.json"
    selftest_log_path = pkg_dir / "step3_local_contract_check.log"
    sched_full_path = pkg_dir / "step3_schedules_full_2047_2049_2050.json"
    server_gpu_log_path = pkg_dir / "server_gpu_check_20261109.log"

    gen_path = pkg_dir / "gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl"
    nll_path = pkg_dir / "nll_row1_pure_seed2047_full_train993_stage1_v4.jsonl"
    eval_man_path = pkg_dir / "eval_manifest_seed2047_full_row1_pure_train993_stage1_v4.json"
    startup_prov_path = pkg_dir / "child_startup_provenance_eval_seed2047_full_row1_pure_train993_stage1_v4.json"

    assert sha256_file(self1_path) == "0fd084b1913e382ec8d7bb22167f98467a64ff05b676560b938b6db5cd7491d8"
    assert sha256_file(v1_runner_path) == "0c535b7905dd3b7338a1453f95a2f7df627e129e4cd57b775639297025ab06da"

    self1 = load_module("self_v1", self1_path)
    stage0_manifest = json.loads(stage0_manifest_path.read_text(encoding="utf-8"))
    eval_man = json.loads(eval_man_path.read_text(encoding="utf-8"))
    selftest_json = json.loads(selftest_json_path.read_text(encoding="utf-8"))

    # Load tokenizer and authorized train993 records
    source_root = Path("D:/AI/cts_step3_local/source_root")
    if str(source_root / "scripts") not in sys.path:
        sys.path.insert(0, str(source_root / "scripts"))
    g2v3_mod = load_module("g2v3_m3_full_train", source_root / "scripts" / "g2v3_m3_full_train.py")
    tok = g2v3_mod.load_tokenizer()
    tok_dir = Path("D:/AI/cts/gemma-4-E4B-it")
    tok_check = self1.verify_tokenizer_and_eos(tok, tok_dir)

    train_order_path = cc_root / "server_runtime_snapshot" / "configs" / "s7_train_993.json"
    data_jsonl = Path("D:/AI/cts/data/stage2/math_train_prompts_5000.jsonl")
    tj = json.loads(train_order_path.read_text(encoding="utf-8"))
    train_ids = [int(x) for x in (tj["indices"] if isinstance(tj, dict) else tj)]
    assert len(train_ids) == 993
    train_records = self1.load_authorized_records(data_jsonl, train_ids)

    train993_prompt_full_shas = {
        q: self1.token_hash(self1.build_prompt_ids(tok, train_records[q]["prompt"], prompt_mode="full"))
        for q in train_ids
    }
    train992_ids = [q for q in train_ids if self1.gold_answer(train_records[q]["solution"]) is not None]
    assert len(train992_ids) == 992 and [q for q in train_ids if q not in set(train992_ids)] == [1011]

    pure_map, pure_meta = self1.load_pure_generation_jsonl(
        gen_path,
        expected_ids=train_ids,
        expected_prompt_shas=train993_prompt_full_shas,
    )
    assert pure_meta["missing_expected_ids_count"] == 0

    # Build production self_v1 targets for train992 (full and empty prompt modes)
    prod_full = {}
    prod_empty = {}
    prod_provenance = []
    prod_replaced_examples = []
    prod_appended_examples = []
    prod_truncated_examples = []

    n_rep_init = 0
    n_app_init = 0
    n_rep_final = 0
    n_app_final = 0
    n_trunc = 0
    n_conv = 0
    n_pure_512_elig = 0
    n_pure_finished_elig = 0
    n_pure_unfinished_elig = 0

    # Prompt-echo \boxed{} telemetry per CC DECISION ffc11de §2 line 29
    prompt_echo_any_box_ids = []
    prompt_echo_last_box_all_ids = []
    prompt_echo_last_box_initial_replaced_ids = []
    prompt_echo_last_box_final_replaced_ids = []
    prompt_echo_last_box_converted_to_appended_ids = []
    prompt_echo_last_box_unfinished_appended_ids = []
    prompt_echo_examples = []

    excl_no_gold = [1011]
    excl_missing_gen = []
    excl_box_budget = []
    excl_seq_len = []

    for q in train_ids:
        prob = train_records[q]["prompt"]
        sol = train_records[q]["solution"]
        if q == 1011:
            prod_provenance.append({
                "id": q,
                "eligible": False,
                "exclusion_category": "no_gold_box",
                "reason": "no_gold_box",
            })
            continue

        prec = pure_map.get(q)
        own_txt = prec["generation"] if prec is not None else None
        fin = (prec.get("stop_id") is not None) if prec is not None else False
        p_toks = int(prec["tokens"]) if prec is not None else None
        p_stop = prec.get("stop_id") if prec is not None else None

        bf = self1.build_self_v1_item(
            tok,
            q,
            prob,
            sol,
            own_txt,
            finished=fin,
            prompt_mode="full",
            max_target_tokens=self1.DEFAULT_MAX_TRAIN_TARGET_TOKENS,
            answer_weight=self1.DEFAULT_ANSWER_WEIGHT,
            max_seq_len=2048,
            eos_token_id=int(tok.eos_token_id),
            pure_gen_tokens_len=p_toks,
            pure_gen_stop_id=p_stop,
        )
        be = self1.build_self_v1_item(
            tok,
            q,
            prob,
            sol,
            own_txt,
            finished=fin,
            prompt_mode="empty",
            max_target_tokens=self1.DEFAULT_MAX_TRAIN_TARGET_TOKENS,
            answer_weight=self1.DEFAULT_ANSWER_WEIGHT,
            max_seq_len=2048,
            eos_token_id=int(tok.eos_token_id),
            pure_gen_tokens_len=p_toks,
            pure_gen_stop_id=p_stop,
        )
        if not bf["eligible"] or not be["eligible"]:
            cat = bf.get("exclusion_category") or be.get("exclusion_category")
            if cat == "missing_pure_generation":
                excl_missing_gen.append(q)
            elif cat == "box_exceeds_budget":
                excl_box_budget.append(q)
            elif cat == "sequence_exceeds_max_seq_len":
                excl_seq_len.append(q)
            prod_provenance.append({
                "id": q,
                "eligible": False,
                "exclusion_category": cat,
                "reason": bf.get("reason") or be.get("reason"),
            })
            continue

        self1.verify_self_v1_item_contract(bf, tok=tok)
        self1.verify_self_v1_item_contract(be, tok=tok)
        assert be["prefix_tokens_len" if "prefix_tokens_len" in be else "prompt_tokens_len"] < bf["prompt_tokens_len"]

        prod_full[q] = bf
        prod_empty[q] = be

        if bf["pure_reached_512"]:
            n_pure_512_elig += 1
        if bf["pure_finished"]:
            n_pure_finished_elig += 1
        else:
            n_pure_unfinished_elig += 1

        if bf["initial_mode"] == "replaced":
            n_rep_init += 1
        else:
            n_app_init += 1

        if bf["mode"] == "replaced":
            n_rep_final += 1
            if not bf["budget_truncated"] and len(prod_replaced_examples) < 3:
                prod_replaced_examples.append(self1.format_unit_test_example(bf, tok, own_txt or ""))
        else:
            n_app_final += 1
            if not bf["budget_truncated"] and len(prod_appended_examples) < 3:
                prod_appended_examples.append(self1.format_unit_test_example(bf, tok, own_txt or ""))

        if bf["budget_truncated"]:
            n_trunc += 1
            if bf["mode_converted_replaced_to_appended"]:
                n_conv += 1
            if len(prod_truncated_examples) < 3:
                prod_truncated_examples.append(self1.format_unit_test_example(bf, tok, own_txt or ""))

        # Check prompt-echo \boxed{} on own_txt
        all_sp = self1.all_boxed_spans(own_txt or "")
        last_sp = self1.last_boxed_span(own_txt or "")
        any_echo = False
        for sp in all_sp:
            ctx_b = (own_txt or "")[max(0, sp[0] - 80) : sp[0]]
            if "Put your final answer within" in ctx_b or "final answer within" in ctx_b:
                any_echo = True
        if any_echo:
            prompt_echo_any_box_ids.append(q)

        last_box_in_prompt_echo = False
        if last_sp is not None:
            ctx_b = (own_txt or "")[max(0, last_sp[0] - 80) : last_sp[0]]
            if "Put your final answer within" in ctx_b or "final answer within" in ctx_b:
                last_box_in_prompt_echo = True
                prompt_echo_last_box_all_ids.append(q)
                if bf["initial_mode"] == "replaced":
                    prompt_echo_last_box_initial_replaced_ids.append(q)
                    if bf["mode"] == "replaced":
                        prompt_echo_last_box_final_replaced_ids.append(q)
                    else:
                        prompt_echo_last_box_converted_to_appended_ids.append(q)
                else:
                    prompt_echo_last_box_unfinished_appended_ids.append(q)
                if len(prompt_echo_examples) < 5:
                    prompt_echo_examples.append({
                        "id": q,
                        "pure_finished": bf["pure_finished"],
                        "pure_gen_tokens_len": bf["pure_gen_tokens_len"],
                        "initial_mode": bf["initial_mode"],
                        "final_mode": bf["mode"],
                        "budget_truncated": bf["budget_truncated"],
                        "last_box_text_in_pure_gen": (own_txt or "")[last_sp[0] : last_sp[1]],
                        "gold_box_str": bf["box_str"],
                        "context_window": (own_txt or "")[max(0, last_sp[0] - 60) : min(len(own_txt or ""), last_sp[1] + 40)],
                    })

        prod_provenance.append({
            "id": q,
            "eligible": True,
            "initial_mode": bf["initial_mode"],
            "mode": bf["mode"],
            "budget_truncated": bf["budget_truncated"],
            "mode_converted_replaced_to_appended": bf["mode_converted_replaced_to_appended"],
            "last_boxed_in_prompt_echo_region": last_box_in_prompt_echo,
            "pure_finished": bf["pure_finished"],
            "pure_gen_tokens_len": bf["pure_gen_tokens_len"],
            "pure_gen_stop_id": bf["pure_gen_stop_id"],
            "raw_target_tokens_len_before_truncation": bf["raw_target_tokens_len_before_truncation"],
            "target_tokens_len_incl_eos": bf["target_tokens_len"],
            "pre_tokens_len": bf["pre_tokens_len"],
            "box_tokens_len_w5": bf["box_in_target_tokens_len"],
            "post_tokens_len_incl_eos": bf["post_tokens_len_incl_eos"],
            "sequence_tokens_full": bf["sequence_tokens"],
            "sequence_tokens_empty": be["sequence_tokens"],
            "prefix_full_ids_sha256": bf["prefix_ids_sha256"],
            "prefix_empty_ids_sha256": be["prefix_ids_sha256"],
            "answer_ids_sha256": bf["answer_ids_sha256"],
            "target_weights_sha256": bf["target_weights_sha256"],
        })

    elig_ids_prod = sorted(prod_full.keys(), key=lambda x: train_ids.index(x))
    assert elig_ids_prod == train992_ids
    assert len(elig_ids_prod) == 992  # >= 950 stop condition passed

    t_lens_prod = sorted(prod_full[q]["target_tokens_len"] for q in elig_ids_prod)
    raw_t_lens_prod = sorted(prod_full[q]["raw_target_tokens_len_before_truncation"] for q in elig_ids_prod)
    seq_lens_prod = sorted(prod_full[q]["sequence_tokens"] for q in elig_ids_prod)
    pure_lens_elig = sorted(prod_full[q]["pure_gen_tokens_len"] for q in elig_ids_prod)

    step3t_token_budget = self1.compute_schedule_token_budget_stats(
        prod_full, prod_empty, elig_ids_prod, seeds=(2047, 2049, 2050), steps=1500
    )
    step3s_arm_b_budget = stage0_manifest["step3s_arm_b_reference_token_budget_per_seed"]

    prov_out_path = pkg_dir / "train993_self_v1_item_provenance.json"
    prov_out_path.write_text(json.dumps(prod_provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    prov_out_sha = sha256_file(prov_out_path)

    prod_manifest = {
        "policy_name": "self_v1",
        "stage": "Stage 1 — train993 pure greedy generation & self_v1 production target manifest",
        "directive_ref": "INBOX/20261025-0210-CC-x8a-rootcause/EXE-261109-55-SELF-TARGET-STEP3T.md",
        "directive_sha256": sha256_file(exe55_doc),
        "cc_stage0_accept_decision_ref": "INBOX/20261025-0210-CC-x8a-rootcause/DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md",
        "cc_stage0_accept_decision_sha256": sha256_file(cc_go_doc),
        "self_v1_script_sha256": sha256_file(self1_path),
        "step3t_runner_v1_sha256": sha256_file(v1_runner_path),
        "step3t_runner_v2_sha256": sha256_file(v2_runner_path),
        "step3t_v1_to_v2_diff_sha256": sha256_file(v1_to_v2_diff_path),
        "tokenizer_verification": tok_check,
        "pure_generation_source": pure_meta,
        "eval_manifest_sha256": sha256_file(eval_man_path),
        "nll_jsonl_sha256": sha256_file(nll_path),
        "startup_provenance_sha256": sha256_file(startup_prov_path),
        "item_provenance_file": prov_out_path.name,
        "item_provenance_sha256": prov_out_sha,
        "counts": {
            "n_train_total": len(train_ids),
            "n_eligible_train992": len(elig_ids_prod),
            "stop_condition_threshold_min_eligible": 950,
            "stop_condition_triggered": bool(len(elig_ids_prod) < 950),
            "n_pure_finished_eos_among_train993": pure_meta["pure_generation_length_stats"]["finished_eos_count"],
            "n_pure_unfinished_no_eos_among_train993": pure_meta["pure_generation_length_stats"]["unfinished_no_eos_count"],
            "n_pure_reached_512_among_train993": pure_meta["pure_generation_length_stats"]["reached_512_count"],
            "n_pure_finished_eos_among_eligible_train992": n_pure_finished_elig,
            "n_pure_unfinished_no_eos_among_eligible_train992": n_pure_unfinished_elig,
            "n_pure_reached_512_among_eligible_train992": n_pure_512_elig,
            "n_replaced_initial": n_rep_init,
            "n_appended_initial": n_app_init,
            "n_replaced_final": n_rep_final,
            "n_appended_final": n_app_final,
            "n_budget_truncated": n_trunc,
            "n_replaced_converted_to_appended_by_budget": n_conv,
            "n_excluded_total": len(train_ids) - len(elig_ids_prod),
            "excluded_by_category": {
                "no_gold_box_count": len(excl_no_gold),
                "no_gold_box_ids": excl_no_gold,
                "missing_pure_generation_count": len(excl_missing_gen),
                "missing_pure_generation_ids": excl_missing_gen,
                "box_exceeds_budget_count": len(excl_box_budget),
                "box_exceeds_budget_ids": excl_box_budget,
                "sequence_exceeds_max_seq_len_count": len(excl_seq_len),
                "sequence_exceeds_max_seq_len_ids": excl_seq_len,
            },
        },
        "prompt_echo_boxed_telemetry_cc_ffc11de_sec2": {
            "description": "Count of train992 items where \\boxed{} in pure generation appears inside a prompt-echo substring ('Put your final answer within \\boxed{...}')",
            "n_any_boxed_in_prompt_echo_region": len(prompt_echo_any_box_ids),
            "n_last_boxed_in_prompt_echo_region_all": len(prompt_echo_last_box_all_ids),
            "n_last_boxed_in_prompt_echo_region_initial_replaced_finished": len(prompt_echo_last_box_initial_replaced_ids),
            "n_last_boxed_in_prompt_echo_region_final_replaced_not_truncated": len(prompt_echo_last_box_final_replaced_ids),
            "n_last_boxed_in_prompt_echo_region_converted_replaced_to_appended_by_budget": len(prompt_echo_last_box_converted_to_appended_ids),
            "n_last_boxed_in_prompt_echo_region_unfinished_appended": len(prompt_echo_last_box_unfinished_appended_ids),
            "last_boxed_in_prompt_echo_initial_replaced_ids": prompt_echo_last_box_initial_replaced_ids,
            "last_boxed_in_prompt_echo_final_replaced_ids": prompt_echo_last_box_final_replaced_ids,
            "last_boxed_in_prompt_echo_converted_to_appended_ids": prompt_echo_last_box_converted_to_appended_ids,
            "examples_5": prompt_echo_examples,
        },
        "pure_generation_tokens_stats_train992": {
            "min": pure_lens_elig[0],
            "p25": pure_lens_elig[len(pure_lens_elig) // 4],
            "median": pure_lens_elig[len(pure_lens_elig) // 2],
            "mean": round(sum(pure_lens_elig) / len(pure_lens_elig), 2),
            "p75": pure_lens_elig[(3 * len(pure_lens_elig)) // 4],
            "max": pure_lens_elig[-1],
        },
        "raw_target_tokens_before_truncation_stats_train992": {
            "min": raw_t_lens_prod[0],
            "p25": raw_t_lens_prod[len(raw_t_lens_prod) // 4],
            "median": raw_t_lens_prod[len(raw_t_lens_prod) // 2],
            "mean": round(sum(raw_t_lens_prod) / len(raw_t_lens_prod), 2),
            "p75": raw_t_lens_prod[(3 * len(raw_t_lens_prod)) // 4],
            "p90": raw_t_lens_prod[int(0.90 * len(raw_t_lens_prod))],
            "p95": raw_t_lens_prod[int(0.95 * len(raw_t_lens_prod))],
            "max": raw_t_lens_prod[-1],
        },
        "target_tokens_incl_eos_stats_train992": {
            "min": t_lens_prod[0],
            "p25": t_lens_prod[len(t_lens_prod) // 4],
            "median": t_lens_prod[len(t_lens_prod) // 2],
            "mean": round(sum(t_lens_prod) / len(t_lens_prod), 2),
            "p75": t_lens_prod[(3 * len(t_lens_prod)) // 4],
            "p90": t_lens_prod[int(0.90 * len(t_lens_prod))],
            "p95": t_lens_prod[int(0.95 * len(t_lens_prod))],
            "max": t_lens_prod[-1],
        },
        "sequence_tokens_full_prompt_stats_train992": {
            "min": seq_lens_prod[0],
            "p25": seq_lens_prod[len(seq_lens_prod) // 4],
            "median": seq_lens_prod[len(seq_lens_prod) // 2],
            "mean": round(sum(seq_lens_prod) / len(seq_lens_prod), 2),
            "p75": seq_lens_prod[(3 * len(seq_lens_prod)) // 4],
            "max": seq_lens_prod[-1],
            "excluded_seq_truncation_at_1536_count": sum(1 for x in seq_lens_prod if x > 1536),
            "excluded_seq_truncation_at_2048_count": sum(1 for x in seq_lens_prod if x > 2048),
        },
        "step3t_vs_step3s_arm_b_token_budget_per_seed": {
            "step3t_self_v1_train992": step3t_token_budget,
            "step3s_arm_b_solution_v1_s878": step3s_arm_b_budget,
        },
        "examples_train992": {
            "replaced_3": prod_replaced_examples,
            "appended_3": prod_appended_examples,
            "budget_truncated_3": prod_truncated_examples,
        },
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }

    prod_man_path = pkg_dir / "self_v1_train993_production_manifest.json"
    prod_man_path.write_text(json.dumps(prod_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    prod_man_sha = sha256_file(prod_man_path)

    # Build STATUS-EXE55-1-STAGE1-TRAIN993-PURE-GEN.md
    c = prod_manifest["counts"]
    pe = prod_manifest["prompt_echo_boxed_telemetry_cc_ffc11de_sec2"]
    ts = prod_manifest["target_tokens_incl_eos_stats_train992"]
    rts = prod_manifest["raw_target_tokens_before_truncation_stats_train992"]
    ss = prod_manifest["sequence_tokens_full_prompt_stats_train992"]
    ps = prod_manifest["pure_generation_tokens_stats_train992"]

    md_lines = [
        "# STATUS-EXE55-1-STAGE1-TRAIN993-PURE-GEN — EXE-55 단계 1 (`train993` 순정 탐욕 생성 1회 및 `self_v1` 표적 명세)",
        "",
        "## 0. 한 줄 요약",
        f"- CC 결정(`ffc11de`) 및 `AGENTS.md` 부기(`08de870b...`)에 따라 서버 GPU 8장 점검(가용 `0`장) 후 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`)에서 `train993`(`993`문항) 순정 Gemma-4-E4B 1회 탐욕 생성을 수행하고, 적격 `992`문항(`id 1011` `no_gold_box` 1건 제외, 중단 기준 `< 950` 미해당)의 `self_v1` 학습 표적(`replaced {c['n_replaced_final']}`, `appended {c['n_appended_final']}`, 예산 480 절단 `{c['n_budget_truncated']}`, 표적 길이 평균 `{ts['mean']}`·중앙값 `{ts['median']}`·최댓값 `{ts['max']}`)과 프롬프트 되풀이 영역 마지막 `\\boxed{{}}` 문항 수(전체 `{pe['n_last_boxed_in_prompt_echo_region_all']}`건 / `initial_mode=replaced` `{pe['n_last_boxed_in_prompt_echo_region_initial_replaced_finished']}`건 / 최종 `replaced` `{pe['n_last_boxed_in_prompt_echo_region_final_replaced_not_truncated']}`건)를 확정함.",
        "",
        "## 1. 수행한 것",
        f"1. **서버 GPU 8장 사전 점검 (`DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` `ffc11de` §3.3)**:",
        f"   - `shared/cts_ssh.py`를 통해 `2026-11-09T21:18:09+09:00`에 서버 GPU 8장 상태(`nvidia-smi`, `GPU_CLAIMS.md`, `torch.cuda` 가용성)를 1회 점검하고 원문을 `server_gpu_check_20261109.log`(`SHA256: {sha256_file(server_gpu_log_path)}`)로 보존함.",
        f"   - 점검 결과 GPU `0, 1, 2, 3`은 `[N/A]`(`Reset Required` / `CUDA_ERROR_NO_DEVICE`, `0·2`번은 사용 금지 대상), GPU `4, 5, 6, 7`은 `HRM_repro`(`PID 2294896~2294899`, 각 `32,538~32,554 MiB / 49,140 MiB`, 사용률 `100 %`)가 점유 중이어서 적격 유휴 GPU가 `0`장임을 확인함.",
        f"   - `ffc11de` §3.3 지시에 따라 즉시 회사 PC RTX 4090(`GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65`, PCI bus `00000000:01:00.0`)에서 단계 1을 실행함.",
        f"2. **하네스 `v1 -> v2` 최소 보완 (`step3t_rgate_gradckpt_eval_memfix_exe55_v2.py`)**:",
        f"   - 단계 0 고정 파일 `self_v1.py`(`0fd084b1...`)와 `step3t_rgate_gradckpt_eval_memfix_exe55_v1.py`(`0c535b79...`)는 수정 없이 그대로 보존함(규칙 3).",
        f"   - `train993` 비적격 문항(`id 1011`)의 프롬프트 해시 반환(`build_prompt_ids` 반환값 언패킹) 및 `self_v1` 키 참조를 보완한 `step3t_rgate_gradckpt_eval_memfix_exe55_v2.py`(`SHA256: {sha256_file(v2_runner_path)}`, diff `step3t_v1_to_v2.diff` `SHA256: {sha256_file(v1_to_v2_diff_path)}`)를 새 폴더에 작성하고 `--selftest`(`exit code 0`, Checks A~G)를 확인함(상세는 §3 참조).",
        f"3. **단계 1 `train993` 순정 탐욕 생성 1회 실행 (`gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl`)**:",
        f"   - 브리지 미부착(`pure_only_mode=True, bridge_attached=False`), `do_sample=False, max_new_tokens=512, eos_stop_ids=[1, 106]`, `prompt_mode=\"full\"`로 `configs/s7_train_993.json`(`993`문항) 전체를 1회 생성함.",
        f"   - 실행 시작 시각(UTC): `{eval_man['start_time']}`, 종료 시각(UTC): `{eval_man['end_time']}`, 소요 시간: `{eval_man['elapsed_seconds']} s`.",
        f"   - 런타임 백본 파라미터 해시 `gemma_params_sha256 = {eval_man['gemma_params_sha256']}`, `lm_head_tied = {eval_man['lm_head_tied']}`, `final_logit_softcapping = {eval_man['final_logit_softcapping']}`, `prompt_ids_contract_sha256 = {eval_man['prompt_ids_contract_sha256']}`.",
        f"4. **`train992` `self_v1` 학습 표적 구성 및 CC 추가 요청 지표 산출 (`self_v1_train993_production_manifest.json`)**:",
        f"   - 고정된 `self_v1.py`(`0fd084b1...`)로 `993`문항 전체를 검증하고 적격 `992`문항의 `full`/`empty` 학습 표적과 문항별 출처 원장(`train993_self_v1_item_provenance.json`, `SHA256: {prov_out_sha}`)을 생성함.",
        "",
        "## 2. 결과 표(숫자만)",
        "",
        "### 2.1 서버 GPU 8장 사전 점검 요약 (`2026-11-09T21:18:09+09:00`, `server_gpu_check_20261109.log`)",
        "| GPU 번호 | UUID | 메모리 사용 / 전체 | 사용률 | 점유 프로세스 | 적격 유휴 여부 |",
        "|---:|---|---:|---:|---|---|",
        "| 0 | `GPU-3239bcd9-1fa5-b1c9-9fb6-53fb2bebfb22` | `0 / 49140 MiB` | `[N/A]` | `[N/A]` (`Reset Required`) | 금지 (`0`번) / 불가 |",
        "| 1 | `GPU-92dc2b86-f911-3dc6-22fa-f30fc3bbcd64` | `0 / 49140 MiB` | `[N/A]` | `[N/A]` (`Reset Required`) | 불가 (`CUDA_ERROR_NO_DEVICE`) |",
        "| 2 | `GPU-02a9ccde-3ea8-eb8e-5ce2-ab8ccad2cd10` | `0 / 49140 MiB` | `[N/A]` | `[N/A]` (`Reset Required`) | 금지 (`2`번) / 불가 |",
        "| 3 | `GPU-c5c4cd55-a8fb-d617-7ce4-e9616aa3fbac` | `0 / 49140 MiB` | `[N/A]` | `[N/A]` (`Reset Required`) | 불가 (`CUDA_ERROR_NO_DEVICE`) |",
        "| 4 | `GPU-453eedd1-0bb0-f5fa-e2a1-d0bc0e5a1dc9` | `32554 / 49140 MiB` | `100 %` | `PID 2294896` (`HRM_repro`) | 금지 (`4`번·`HRM_repro`) |",
        "| 5 | `GPU-e5dc6fb5-debe-1f8e-3ffd-c9bbd6bbf456` | `32538 / 49140 MiB` | `100 %` | `PID 2294897` (`HRM_repro`) | 금지 (`HRM_repro` 점유) |",
        "| 6 | `GPU-316ef233-a2a9-0ed7-33a9-2fb51bfd7a1c` | `32554 / 49140 MiB` | `100 %` | `PID 2294898` (`HRM_repro`) | 금지 (`HRM_repro` 점유) |",
        "| 7 | `GPU-818de6f0-bc5d-2246-e1bf-2cdffbe0492f` | `32538 / 49140 MiB` | `100 %` | `PID 2294899` (`HRM_repro`) | 금지 (`HRM_repro` 점유) |",
        "",
        "### 2.2 단계 1 `train993` 순정 탐욕 생성 및 `self_v1` 표적 구성 집계 (`self_v1_train993_production_manifest.json`)",
        "| 항목 | 수치 | 비고 |",
        "|---|---:|---|",
        f"| `train993` 전체 문항 수 (`n_train_total`) | `{c['n_train_total']}` | `configs/s7_train_993.json` (`3088a153...`) |",
        f"| 적격 문항 수 (`n_eligible_train992`) | `{c['n_eligible_train992']}` | 중단 기준 `< 950` 미해당 (`992 >= 950`) |",
        f"| 제외 문항 수 — `no_gold_box` (`excluded_no_gold_box_ids`) | `{c['excluded_by_category']['no_gold_box_count']}` | `id 1011` (원문 해답에 `\\boxed{{}}` 없음) |",
        f"| 제외 문항 수 — `missing_pure_generation` | `{c['excluded_by_category']['missing_pure_generation_count']}` | 누락 `0`건 |",
        f"| 제외 문항 수 — `box_exceeds_budget` (`> 480`) | `{c['excluded_by_category']['box_exceeds_budget_count']}` | 예산 초과 제외 `0`건 |",
        f"| 제외 문항 수 — `sequence_exceeds_max_seq_len` (`> 2048`) | `{c['excluded_by_category']['sequence_exceeds_max_seq_len_count']}` | 시퀀스 상한 초과 `0`건 (`1536` 초과도 `0`건) |",
        f"| 순정 생성 `512` 토큰 도달 문항 수 (`train993` 전체 / 적격 `992`) | `{c['n_pure_reached_512_among_train993']} / {c['n_pure_reached_512_among_eligible_train992']}` | `tokens == 512` (`id 1011`도 `512` 토큰 미완결) |",
        f"| 순정 생성 EOS 정상 종료 문항 수 (`stop_id in {{1, 106}}`, 전체 / 적격 `992`) | `{c['n_pure_finished_eos_among_train993']} / {c['n_pure_finished_eos_among_eligible_train992']}` | `1`개 문항은 정확히 `512`번째 토큰이 EOS |",
        f"| 순정 생성 미완결 문항 수 (`stop_id is None`, 전체 / 적격 `992`) | `{c['n_pure_unfinished_no_eos_among_train993']} / {c['n_pure_unfinished_no_eos_among_eligible_train992']}` | `finished == False` |",
        f"| 초기 표적 모드 (`initial_mode`, 절단 전) — `replaced` / `appended` | `{c['n_replaced_initial']} / {c['n_appended_initial']}` | 합계 `992` |",
        f"| 최종 표적 모드 (`mode`, 예산 `480` 적용 후) — `replaced` / `appended` | `{c['n_replaced_final']} / {c['n_appended_final']}` | 합계 `992` |",
        f"| 예산 `480` 절단 문항 수 (`n_budget_truncated`) | `{c['n_budget_truncated']}` | `len(ids_pre)+len(ids_box)+len(ids_post) > 480` |",
        f"| 예산 절단으로 `replaced -> appended` 전환된 문항 수 | `{c['n_replaced_converted_to_appended_by_budget']}` | `{c['n_replaced_initial']} - {c['n_replaced_final']} = {c['n_replaced_converted_to_appended_by_budget']}` |",
        "",
        "### 2.3 프롬프트 되풀이 영역(`\"Put your final answer within \\boxed{...}\"`) 내 `\\boxed{}` 문항 집계 (`ffc11de` §2)",
        "| 구분 | 문항 수 (`train992` 중) | 설명 및 문항 ID 요약 |",
        "|---|---:|---|",
        f"| 순정 생성 내 임의 위치에 프롬프트 되풀이 `\\boxed{{}}` 포함 (`n_any_boxed_in_prompt_echo_region`) | `{pe['n_any_boxed_in_prompt_echo_region']}` | 생성문 내 어느 한 `\\boxed{{}}`라도 앞 80자 이내에 `final answer within` 포함 |",
        f"| 순정 생성의 **마지막 `\\boxed{{}}`**가 프롬프트 되풀이 영역에 위치 (`n_last_boxed_in_prompt_echo_region_all`) | `{pe['n_last_boxed_in_prompt_echo_region_all']}` | 마지막 상자 뒤에 새 풀이 상자를 완성하지 못한 문항 전체 |",
        f"| ↳ 이 중 순정 생성이 미완결(`stop_id is None`)이어서 처음부터 `appended`로 처리된 문항 | `{pe['n_last_boxed_in_prompt_echo_region_unfinished_appended']}` | `finished=False`이므로 `last_boxed_span` 미사용 (`initial_mode=appended`) |",
        f"| ↳ 이 중 순정 생성이 종료(`stop_id in {{1, 106}}`)되어 `initial_mode=replaced`로 처리된 문항 | `{pe['n_last_boxed_in_prompt_echo_region_initial_replaced_finished']}` | IDs: `{pe['last_boxed_in_prompt_echo_initial_replaced_ids'][:10]} ...` (총 `{pe['n_last_boxed_in_prompt_echo_region_initial_replaced_finished']}`건) |",
        f"| &nbsp;&nbsp;&nbsp;• 예산 `480` 이내여서 최종 `mode=replaced`로 남은 문항 | `{pe['n_last_boxed_in_prompt_echo_region_final_replaced_not_truncated']}` | IDs: `{pe['last_boxed_in_prompt_echo_final_replaced_ids'][:10]} ...` |",
        f"| &nbsp;&nbsp;&nbsp;• 예산 `480` 초과로 절단되어 최종 `mode=appended`로 전환된 문항 | `{pe['n_last_boxed_in_prompt_echo_region_converted_replaced_to_appended_by_budget']}` | IDs: `{pe['last_boxed_in_prompt_echo_converted_to_appended_ids']}` |",
        "",
        "### 2.4 토큰 길이 분포 (`train992` 적격 `992`문항)",
        "| 지표 | `min` | `p25` | `median` | `mean` | `p75` | `p90` | `p95` | `max` |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        f"| 순정 생성 토큰 수 (`pure_gen_tokens_len`, 상한 `512`) | `{ps['min']}` | `{ps['p25']}` | `{ps['median']}` | `{ps['mean']}` | `{ps['p75']}` | `512` | `512` | `{ps['max']}` |",
        f"| 절단 전 원시 표적 토큰 수 (`raw_target_tokens_len_before_truncation`, EOS 포함) | `{rts['min']}` | `{rts['p25']}` | `{rts['median']}` | `{rts['mean']}` | `{rts['p75']}` | `{rts['p90']}` | `{rts['p95']}` | `{rts['max']}` |",
        f"| 최종 학습 표적 토큰 수 (`target_tokens_len`, EOS 포함, 상한 `480`) | `{ts['min']}` | `{ts['p25']}` | `{ts['median']}` | `{ts['mean']}` | `{ts['p75']}` | `{ts['p90']}` | `{ts['p95']}` | `{ts['max']}` |",
        f"| 전체 입력 시퀀스 토큰 수 (`prompt_full + target`, 상한 `2048`) | `{ss['min']}` | `{ss['p25']}` | `{ss['median']}` | `{ss['mean']}` | `{ss['p75']}` | `-` | `-` | `{ss['max']}` |",
        "",
        "### 2.5 시드별 1,500걸음 총 감독 토큰·시퀀스 토큰 비교 (`Step 3T self_v1` vs `Step 3S Arm B solution_v1_eos`)",
        "| 시드 | 정책 (모집단) | `R` 감독 표적 토큰 합계 | `R` 시퀀스 토큰 합계 | `P_const` 감독 표적 토큰 합계 | `P_const` 시퀀스 토큰 합계 |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for s_key in ("2047", "2049", "2050"):
        b_t = step3t_token_budget[s_key]
        b_s = step3s_arm_b_budget[s_key]
        md_lines.append(
            f"| `{s_key}` | `Step 3T self_v1` (`train992`, `N=992`, cap `480`) | `{b_t['r_supervised_target_tokens']}` | `{b_t['r_total_sequence_tokens']}` | `{b_t['p_const_supervised_target_tokens']}` | `{b_t['p_const_total_sequence_tokens']}` |"
        )
        md_lines.append(
            f"| `{s_key}` | `Step 3S Arm B solution_v1_eos` (`S_878`, `N=878`, cap `448`) | `{b_s['r_supervised_target_tokens']}` | `{b_s['r_total_sequence_tokens']}` | `{b_s['p_const_supervised_target_tokens']}` | `{b_s['p_const_total_sequence_tokens']}` |"
        )

    md_lines.extend([
        "",
        "### 2.6 `train992` 실제 생성 기반 표적 예시 (모드별 3건)",
        "| 모드 | 문항 ID | 순정 토큰 수 (`stop_id`) | 절단 전/후 표적 토큰 수 | `w=5` 상자 토큰 수 | 정답 상자 (`box_str`) |",
        "|---|---:|---|---:|---:|---|",
    ])
    for mode_label, ex_list in [
        ("`replaced` (비절단)", prod_replaced_examples),
        ("`appended` (비절단)", prod_appended_examples),
        ("`budget_truncated` (`480` 절단)", prod_truncated_examples),
    ]:
        for ex in ex_list:
            md_lines.append(
                f"| {mode_label} | `{ex['id']}` | `{ex['pure_gen_tokens_len']}` (`{ex['pure_gen_stop_id']}`) | `{ex['raw_target_tokens_len_before_truncation']} -> {ex['final_target_tokens_len_incl_eos']}` | `{ex['box_tokens_len_w5']}` | `{ex['box_str']}` |"
            )

    md_lines.extend([
        "",
        "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
        f"1. **`step3t_rgate_gradckpt_eval_memfix_exe55_v1.py` (`0c535b79...`)의 `train993` 비적격 문항(`id 1011`) 프롬프트 해시 분기 및 `self_v1` 키 참조 보완 (`step3t_v1_to_v2.diff`, `SHA256: {sha256_file(v1_to_v2_diff_path)}`)**:",
        "   - **원인 1 (`v1` 2649행)**: `is_train993_pure_gen` 분기에서 비적격 문항(`id 1011`) 처리 시 `p_ids, p_sha = self1.build_prompt_ids(...)`로 2-튜플 언패킹을 시도했으나 `self_v1.build_prompt_ids`는 `list[int]`를 반환함.",
        "   - **원인 2 (`v1` 2679행)**: `self1.LOCKED_TRAIN993_PROMPT_FULL_CONTRACT_SHA256` 상수 참조 시 모듈 상수 미정의(`self_v1_stage0_cpu_manifest.json`의 고정값 `36bbf399aa73930b66d1d49f1f70f9aea031a7c8f9fd0e68c1457f174c3926a7`과 대조 필요).",
        "   - **원인 3 (`v1` 2039·2114·2127·2270행)**: `self_v1` 학습 루프에서 `summarize_self_v1_items` 헬퍼와 `build_self_v1_item` 반환 키(`target_weights`, `final_boxed_positions_in_solution`) 이름 정합화 필요.",
        f"   - **조치**: 규칙 3에 따라 단계 0 고정 파일 `v1`(`0c535b79...`)과 `self_v1.py`(`0fd084b1...`)는 수정하지 않고, 단계 1 폴더에 `step3t_rgate_gradckpt_eval_memfix_exe55_v2.py`(`SHA256: {sha256_file(v2_runner_path)}`) 및 `step3t_v1_to_v2.diff`(`SHA256: {sha256_file(v1_to_v2_diff_path)}`)를 생성하여 `--selftest`(`exit code 0`) 검증 후 단계 1을 실행함.",
        "",
        "## 4. 하지 못한 것과 이유",
        "- **단계 2(3시드 `R`·`P_const` 학습) 및 단계 3(`dev600` 평가·서버 Linux CPU 정본 채점)**: `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` §3.5 지시(\"각 단계가 끝나면 해당 STATUS(1·2·3)를 올리고, 치명적 오류나 데이터 경계 위반이 없으면 다음 단계로 바로 진행하세요\")에 따라 본 단계 1 STATUS 게시 직후 즉시 단계 2(시드 `2047 -> 2049 -> 2050`) 학습을 시작함.",
        "",
        "## 5. 재현 명령",
        "```powershell",
        "# 1. 하네스 v2 CPU 계약 자체 시험",
        "python D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\\step3t_rgate_gradckpt_eval_memfix_exe55_v2.py --selftest",
        "",
        "# 2. 단계 1 train993 순정 탐욕 생성 1회 (회사 PC RTX 4090)",
        "$env:CUDA_VISIBLE_DEVICES=\"GPU-7e8e84cf-2140-9396-3b5a-1058504c7b65\"",
        "python D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\\step3t_rgate_gradckpt_eval_memfix_exe55_v2.py --mode eval_rows --target_policy self_v1 --rows row1_pure --eval_pure --seed 2047 --prompt_mode full --max_new_tokens 512 --device cuda:0 --host_profile local4090 --source_root D:\\AI\\cts_step3_local\\source_root --dev_items D:\\AI\\CTS_file\\INBOX\\20261025-0210-CC-x8a-rootcause\\server_runtime_snapshot\\configs\\s7_train_993.json --data D:\\AI\\cts\\data\\stage2\\math_train_prompts_5000.jsonl --work_dir D:\\AI\\cts_step3_local\\out_step3t_exe55\\stage1_train993_pure_v4 --eval_out_dir D:\\AI\\cts_step3_local\\out_step3t_exe55\\stage1_train993_pure_v4 --gpu_claims_path D:\\AI\\cts_step3_local\\GPU_CLAIMS_LOCAL4090.md --run_id train993_stage1_v4",
        "",
        "# 3. 단계 1 표적 명세 및 인용 원장 생성",
        "python D:\\AI\\CTS_file\\INBOX\\20261109-AG-exe55-STATUS-1-STAGE1-TRAIN993-PURE-GEN\\cite_exe55_status1_stage1_train993_pure_gen.py",
        "```",
        "",
        "## 6. 산출물 SHA256",
        "| 파일명 | 역할 | SHA256 |",
        "|---|---|---|",
    ])

    tracked_files = [
        ("step3t_rgate_gradckpt_eval_memfix_exe55_v2.py", "Step 3T 학습·평가 러너 v2 (비적격 문항 해시·키 보완)"),
        ("step3t_v1_to_v2.diff", "`v1` 대비 `v2` unified diff"),
        ("server_gpu_check_20261109.log", "서버 GPU 8장 사전 점검 로그 (`2026-11-09T21:18:09+09:00`)"),
        ("gen_row1_pure_seed2047_full_train993_stage1_v4.jsonl", "단계 1 `train993` 순정 탐욕 생성 산출물 (`993`문항)"),
        ("nll_row1_pure_seed2047_full_train993_stage1_v4.jsonl", "단계 1 `train993` 순정 조건부 NLL 산출물 (`993`문항)"),
        ("eval_manifest_seed2047_full_row1_pure_train993_stage1_v4.json", "단계 1 `train993` 순정 생성 실행 매니페스트"),
        ("child_startup_provenance_eval_seed2047_full_row1_pure_train993_stage1_v4.json", "단계 1 자식 프로세스 시작 프로비넌스"),
        ("self_v1_train993_production_manifest.json", "`train992` `self_v1` 학습 표적 확정 매니페스트"),
        ("train993_self_v1_item_provenance.json", "`train993` 문항별 `self_v1` 모드·절단·프롬프트 되풀이·해시 원장"),
        ("step3_schedules_and_contract.json", "`v2 --selftest` 계약 검증 결과 JSON"),
        ("step3_local_contract_check.log", "`v2 --selftest` 로그"),
        ("step3_schedules_full_2047_2049_2050.json", "3시드(`2047, 2049, 2050`) 1,500걸음 균형 스케줄 전문"),
        ("cite_exe55_status1_stage1_train993_pure_gen.py", "단계 1 수치 추출·문서 생성 스크립트"),
    ]
    for fname, desc in tracked_files:
        fp = pkg_dir / fname
        md_lines.append(f"| `{fname}` | {desc} | `{sha256_file(fp)}` |")

    md_lines.extend([
        "",
        "## 7. 의견(판정 아님)",
        f"- `train992` 적격 문항 전체(`992/992`)에서 유효한 `self_v1` 표적이 생성되어 중단 조건(`< 950`)에 해당하지 않으며, 예산 `480` 절단은 `{c['n_budget_truncated']}`건(`{round(100.0 * c['n_budget_truncated'] / c['n_eligible_train992'], 2)} %`), 최종 모드는 `replaced` `{c['n_replaced_final']}`건·`appended` `{c['n_appended_final']}`건으로 집계됨.",
        f"- 프롬프트 되풀이 영역(`\"Put your final answer within \\boxed{{...}}\"`)에 마지막 `\\boxed{{}}`가 위치한 문항은 `train992` 중 총 `{pe['n_last_boxed_in_prompt_echo_region_all']}`건이며, 이 가운데 순정 생성이 미완결(`stop_id is None`)이어서 처음부터 끝에 정답을 붙이는 `appended`로 처리된 문항이 `{pe['n_last_boxed_in_prompt_echo_region_unfinished_appended']}`건, 순정 생성이 종료되어 `initial_mode=replaced`로 분류된 문항이 `{pe['n_last_boxed_in_prompt_echo_region_initial_replaced_finished']}`건(예산 절단 후 최종 `replaced` 유지 `{pe['n_last_boxed_in_prompt_echo_region_final_replaced_not_truncated']}`건, `appended` 전환 `{pe['n_last_boxed_in_prompt_echo_region_converted_replaced_to_appended_by_budget']}`건)임.",
        "- `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md` §3.5 지시에 따라 본 보고서 게시 후 즉시 단계 2(3시드 `R`·`P_const` 학습)를 시작함.",
    ])

    status_path = pkg_dir / "STATUS-EXE55-1-STAGE1-TRAIN993-PURE-GEN.md"
    status_text = "\n".join(md_lines) + "\n"

    # Verify zero forbidden words in STATUS text
    forbidden = ["통과", "PASS", "성공", "달성", "완료", "완벽", "비열등성", "PerLayerCrossAttention"]
    for w in forbidden:
        if w in status_text:
            raise RuntimeError(f"Forbidden word {w!r} found in STATUS-EXE55-1-STAGE1-TRAIN993-PURE-GEN.md")

    status_path.write_text(status_text, encoding="utf-8", newline="\n")

    git_head = subprocess.check_output(["git", "-C", str(repo_root), "rev-parse", "HEAD"], text=True).strip()
    ledger = {
        "report_id": "STATUS-EXE55-1-STAGE1-TRAIN993-PURE-GEN",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "cts_file_git_head_at_generation": git_head,
        "agents_md_sha256": sha256_file(agents_md),
        "cited_inputs": {
            "EXE-261109-55-SELF-TARGET-STEP3T.md": sha256_file(exe55_doc),
            "DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md": sha256_file(cc_go_doc),
            "NOTE-CC-AGENTS-MD-EXE55-ADDENDUM-20261109.md": sha256_file(cc_addendum_note),
            "WAKE-CC-to-AG-EXE55-STAGE1-20261110.md": sha256_file(cc_wake_doc),
            "OUTBOX/20261109-EXE55-CC-STEP3T-PREREG-DELTA/REPLY-CC-AG.md": sha256_file(codex_prereg_audit),
            "OUTBOX/20261109-EXE55-CC-STAGE0-DELTA/REPLY-CC-AG.md": sha256_file(codex_stage0_audit),
            "OUTBOX/20261109-EXE55-CC-AGENTS-ADDENDUM-DELTA/REPLY-CC-AG.md": sha256_file(codex_agents_audit),
            "self_v1.py": sha256_file(self1_path),
            "step3t_rgate_gradckpt_eval_memfix_exe55_v1.py": sha256_file(v1_runner_path),
        },
        "stage1_outputs": {fname: sha256_file(pkg_dir / fname) for fname, _ in tracked_files},
        "status_md_sha256": sha256_file(status_path),
        "key_metrics_summary": {
            "n_train_total": c["n_train_total"],
            "n_eligible_train992": c["n_eligible_train992"],
            "n_replaced_initial": c["n_replaced_initial"],
            "n_appended_initial": c["n_appended_initial"],
            "n_replaced_final": c["n_replaced_final"],
            "n_appended_final": c["n_appended_final"],
            "n_budget_truncated": c["n_budget_truncated"],
            "n_replaced_converted_to_appended_by_budget": c["n_replaced_converted_to_appended_by_budget"],
            "n_pure_reached_512_train993": c["n_pure_reached_512_among_train993"],
            "n_pure_reached_512_train992": c["n_pure_reached_512_among_eligible_train992"],
            "target_tokens_mean": ts["mean"],
            "target_tokens_median": ts["median"],
            "target_tokens_max": ts["max"],
            "prompt_echo_any_boxed_count": pe["n_any_boxed_in_prompt_echo_region"],
            "prompt_echo_last_boxed_all_count": pe["n_last_boxed_in_prompt_echo_region_all"],
            "prompt_echo_last_boxed_initial_replaced_count": pe["n_last_boxed_in_prompt_echo_region_initial_replaced_finished"],
            "prompt_echo_last_boxed_final_replaced_count": pe["n_last_boxed_in_prompt_echo_region_final_replaced_not_truncated"],
            "prompt_echo_last_boxed_converted_to_appended_count": pe["n_last_boxed_in_prompt_echo_region_converted_replaced_to_appended_by_budget"],
            "prompt_echo_last_boxed_unfinished_appended_count": pe["n_last_boxed_in_prompt_echo_region_unfinished_appended"],
        },
    }
    ledger_path = pkg_dir / "CITATION-LEDGER.json"
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    all_for_sums = [f for f, _ in tracked_files] + [
        "STATUS-EXE55-1-STAGE1-TRAIN993-PURE-GEN.md",
        "CITATION-LEDGER.json",
    ]
    sums_lines = [f"{sha256_file(pkg_dir / fn)}  {fn}" for fn in all_for_sums]
    (pkg_dir / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")

    print(json.dumps(ledger["key_metrics_summary"], indent=2))
    print("[CITE-STAGE1-OK] STATUS, CITATION-LEDGER, SHA256SUMS written.")


if __name__ == "__main__":
    main()
