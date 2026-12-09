#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_exe58_step12_cpu_v2.py - EXE-58 Step 1 (SHA256 verification) & Step 2 (CPU gold_answer check on train993).

Strictly adheres to D:\\AI\\cts\\AGENTS.md:
  - CPU only (zero GPU, zero server access, torch.no_grad()).
  - Preserves v1 untouched (v1 pointed to D:\\AI\\cts\\results_s7\\p6_item_order.json; v2 uses the canonical local copy
    D:\\AI\\CTS_file\\INBOX\\20261020-0750-pkg-b\\data\\p6_item_order.json, SHA 6c76ddb7...).
  - Parses ONLY 0-based line indices belonging to configs/s7_train_993.json (993 items) from math_train_prompts_5000.jsonl.
  - Compares g2v10_train.gold_answer (extracted via AST from scripts/g2v10_train.py without Linux server imports)
    against self_v1.gold_answer across all 993 train items, and verifies non-empty tokenization, target centering norms,
    and enc31_a coverage on CPU.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import time

import torch
from safetensors import safe_open
from tokenizers import Tokenizer

OUT_DIR = Path(__file__).resolve().parent
EXE58_DIR = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\exe58_m3alite")
P_DECISION = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause\EXE-261113-58-M3ALITE-LATENT-ANSWER-INFO.md")
P_AGENTS = Path(r"D:\AI\cts\AGENTS.md")
P_G2V10 = Path(r"D:\AI\cts\scripts\g2v10_train.py")
P_SELF = Path(r"D:\AI\CTS_file\INBOX\20261109-AG-exe55-STATUS-0-STAGE0-CPU-PREP\self_v1.py")
P_TRAIN_IDS = Path(r"D:\AI\cts\configs\s7_train_993.json")
P_DEV_IDS = Path(r"D:\AI\CTS_file\INBOX\20261020-0750-pkg-b\data\p6_item_order.json")
P_5000 = Path(r"D:\AI\cts\data\stage2\math_train_prompts_5000.jsonl")
P_ENC31 = Path(r"D:\AI\cts_step3_local\inputs\raw_download\enc31_a.pt")
SNAP = Path(r"D:\home\shoon\.cache\huggingface\hub\models--google--gemma-4-e4b\snapshots\58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def load_g2v10_gold_answer_ast(p_g2v10: Path):
    src = p_g2v10.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(p_g2v10))
    keep = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if "BOX" in names:
                keep.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in ("last_boxed_span", "gold_answer"):
            keep.append(node)
    mod_ast = ast.Module(body=keep, type_ignores=[])
    ast.fix_missing_locations(mod_ast)
    ns: dict = {}
    exec(compile(mod_ast, filename=str(p_g2v10), mode="exec"), ns)
    assert callable(ns.get("gold_answer")) and ns.get("BOX") == "\\boxed{"
    return ns["gold_answer"]


def norm_ans(s: str) -> str:
    s = "".join(s.split())
    for t in ("\\left", "\\right", "\\!", "\\,"):
        s = s.replace(t, "")
    return s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")


def main() -> None:
    torch.set_grad_enabled(False)
    t0 = time.time()

    # 1. Verify SHA256SUMS (r2) in exe58_m3alite/
    sha_manifest_path = EXE58_DIR / "SHA256SUMS"
    sha_checks = []
    for raw_line in sha_manifest_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        exp_sha, rel_raw = line.split(None, 1)
        rel_clean = rel_raw.lstrip("*").strip()
        target = (EXE58_DIR / rel_clean).resolve()
        act_sha = sha256_file(target)
        sha_checks.append({
            "entry": rel_clean,
            "resolved_path": str(target),
            "expected_sha256": exp_sha.lower(),
            "actual_sha256": act_sha.lower(),
            "match": exp_sha.lower() == act_sha.lower(),
        })
    assert all(c["match"] for c in sha_checks), f"SHA256 mismatch in exe58_m3alite/SHA256SUMS: {sha_checks}"

    # 2. Load g2v10_train.gold_answer (AST) and self_v1.gold_answer (importlib)
    g2v10_sha = sha256_file(P_G2V10)
    self_v1_sha = sha256_file(P_SELF)
    assert g2v10_sha == "48b71ffb94263284f611a35ce4a58bc9fb7609d9b74c18fe31cc95c8c3afe48f", g2v10_sha
    assert self_v1_sha == "0fd084b1913e382ec8d7bb22167f98467a64ff05b676560b938b6db5cd7491d8", self_v1_sha

    gold_g2v10 = load_g2v10_gold_answer_ast(P_G2V10)
    spec = importlib.util.spec_from_file_location("self_v1", P_SELF)
    assert spec is not None and spec.loader is not None
    self_v1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(self_v1)
    gold_self_v1 = self_v1.gold_answer

    # 3. Parse ONLY train993 lines from math_train_prompts_5000.jsonl (0-based line index, no blank filtering)
    j_tr = json.loads(P_TRAIN_IDS.read_text(encoding="utf-8"))
    train_ids = [int(x) for x in (j_tr["indices"] if isinstance(j_tr, dict) else j_tr)]
    assert len(train_ids) == 993 and len(set(train_ids)) == 993

    dev_sha = sha256_file(P_DEV_IDS)
    assert dev_sha == "6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c", dev_sha
    j_dv = json.loads(P_DEV_IDS.read_text(encoding="utf-8"))
    dev_ids = [int(x) for x in (j_dv["indices"] if isinstance(j_dv, dict) else j_dv)]
    assert len(dev_ids) == 600 and len(set(dev_ids)) == 600
    assert not (set(train_ids) & set(dev_ids))

    want_train = set(train_ids)
    train_rows: dict[int, dict[str, str]] = {}
    total_lines_seen = 0
    with P_5000.open("r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            total_lines_seen += 1
            if idx in want_train:
                obj = json.loads(line)
                train_rows[idx] = {"solution": obj["solution"]}
    assert set(train_rows.keys()) == want_train

    diff_raw_ids = []
    diff_norm_ids = []
    no_gold_g2v10_ids = []
    no_gold_self_v1_ids = []
    empty_after_norm_ids = []
    norm_answers_by_q: dict[int, str] = {}

    for q in train_ids:
        sol = train_rows[q]["solution"]
        ga = gold_g2v10(sol)
        gb = gold_self_v1(sol)
        if ga != gb:
            diff_raw_ids.append(q)
        na = None if ga is None else norm_ans(ga)
        nb = None if gb is None else norm_ans(gb)
        if na != nb:
            diff_norm_ids.append(q)
        if ga is None:
            no_gold_g2v10_ids.append(q)
        elif not na:
            empty_after_norm_ids.append(q)
        else:
            norm_answers_by_q[q] = na
        if gb is None:
            no_gold_self_v1_ids.append(q)

    # 4. CPU preflight on tokenization, target centering norms, and enc31_a coverage
    tok = Tokenizer.from_file(str(SNAP / "tokenizer.json"))
    with safe_open(str(SNAP / "model.safetensors"), framework="pt", device="cpu") as sf:
        emb_w = sf.get_tensor("model.language_model.embed_tokens.weight").float()

    enc = torch.load(P_ENC31, map_location="cpu", weights_only=False)
    enc_sha = sha256_file(P_ENC31)
    assert enc_sha == "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d", enc_sha

    valid_items = []
    no_memo_ids = []
    empty_tok_ids = []
    Y_list = []
    E_slot_norms = []
    for q in train_ids:
        if q not in norm_answers_by_q:
            continue
        k = f"q{q:04d}"
        if k not in enc:
            no_memo_ids.append(q)
            continue
        t_ids = tok.encode(norm_answers_by_q[q], add_special_tokens=False).ids
        if not t_ids:
            empty_tok_ids.append(q)
            continue
        yq = emb_w[torch.tensor(t_ids, dtype=torch.long)].mean(0)
        eq = enc[k]["z_src"].float().reshape(64, 2560)
        Y_list.append(yq)
        E_slot_norms.append(eq.norm(dim=-1).mean())
        valid_items.append(q)

    Y_mat = torch.stack(Y_list, dim=0)
    mu_y = Y_mat.mean(dim=0)
    yc_norms = (Y_mat - mu_y).norm(dim=-1)
    s_e = float(torch.stack(E_slot_norms).mean().item())

    all_1593_keys_in_enc = all(f"q{q:04d}" in enc for q in (train_ids + dev_ids))

    # 5. Check AGENTS.md exception status
    agents_text = P_AGENTS.read_text(encoding="utf-8")
    agents_sha = sha256_file(P_AGENTS)
    has_exe58_exception = ("EXE-58" in agents_text) or ("EXE-261113-58" in agents_text) or ("M3a-lite" in agents_text)

    summary = {
        "script_sha256": sha256_file(Path(__file__)),
        "inputs_sha256": {
            "EXE-261113-58-M3ALITE-LATENT-ANSWER-INFO.md": sha256_file(P_DECISION),
            "exe58_SHA256SUMS_r2": sha256_file(sha_manifest_path),
            "g2v10_train.py": g2v10_sha,
            "self_v1.py": self_v1_sha,
            "s7_train_993.json": sha256_file(P_TRAIN_IDS),
            "p6_item_order.json": dev_sha,
            "math_train_prompts_5000.jsonl (whole-file hash; only train993 rows parsed)": sha256_file(P_5000),
            "enc31_a.pt": enc_sha,
            "tokenizer.json": sha256_file(SNAP / "tokenizer.json"),
            "model.safetensors": sha256_file(SNAP / "model.safetensors"),
            "AGENTS.md": agents_sha,
        },
        "step1_sha256sums_r2_verified_count": len(sha_checks),
        "step1_sha256sums_r2_all_match": all(c["match"] for c in sha_checks),
        "step1_sha256sums_r2_details": sha_checks,
        "step2_gold_answer_comparison": {
            "n_train_ids_checked": len(train_ids),
            "n_lines_in_5000_file": total_lines_seen,
            "n_lines_parsed_from_5000_file": len(train_rows),
            "diff_raw_count": len(diff_raw_ids),
            "diff_raw_ids": diff_raw_ids,
            "diff_norm_count": len(diff_norm_ids),
            "diff_norm_ids": diff_norm_ids,
            "no_gold_g2v10_ids": no_gold_g2v10_ids,
            "no_gold_self_v1_ids": no_gold_self_v1_ids,
            "empty_after_norm_ids": empty_after_norm_ids,
            "stop_condition_triggered": len(diff_raw_ids) != 0,
        },
        "cpu_preflight_train_targets_and_enc31": {
            "n_valid_train_items": len(valid_items),
            "no_memo_ids": no_memo_ids,
            "empty_tok_ids": empty_tok_ids,
            "all_1593_train_plus_dev_keys_in_enc31": bool(all_1593_keys_in_enc),
            "s_e_train992": round(s_e, 6),
            "yc_norm_finite_all": bool(torch.isfinite(yc_norms).all().item()),
            "yc_norm_min": float(yc_norms.min().item()),
            "yc_norm_max": float(yc_norms.max().item()),
        },
        "agents_md_gate": {
            "agents_md_sha256": agents_sha,
            "has_exe58_rule1_rule6_exception": has_exe58_exception,
        },
        "elapsed_s": round(time.time() - t0, 2),
    }

    out_json = OUT_DIR / "step12_cpu_verification_summary.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "step1_all_match": summary["step1_sha256sums_r2_all_match"],
        "diff_raw_count": summary["step2_gold_answer_comparison"]["diff_raw_count"],
        "diff_norm_count": summary["step2_gold_answer_comparison"]["diff_norm_count"],
        "no_gold_ids": summary["step2_gold_answer_comparison"]["no_gold_g2v10_ids"],
        "n_valid_train_items": summary["cpu_preflight_train_targets_and_enc31"]["n_valid_train_items"],
        "s_e_train992": summary["cpu_preflight_train_targets_and_enc31"]["s_e_train992"],
        "yc_norm_min": round(summary["cpu_preflight_train_targets_and_enc31"]["yc_norm_min"], 6),
        "all_1593_in_enc31": summary["cpu_preflight_train_targets_and_enc31"]["all_1593_train_plus_dev_keys_in_enc31"],
        "has_exe58_rule1_rule6_exception": has_exe58_exception,
        "elapsed_s": summary["elapsed_s"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
