#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CC 980ecc3 Condition 2 & Condition 3:
1. Re-grade server-graded dev600 generation files (s0spec_x1.json -> gen_X1O47.jsonl and all 7 rows)
   using the exact v3 5-second daemon-thread timeout shim, and compare per-item [strict, lenient, boxed]
   against server grading (x1_items_CC.json) and local _no_timeout grading (x1_items_localcheck2.json).
2. Write the companion timeout item log (grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json)
   for Seed 2047 row6_R_P_const on F (1,200 items).
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys
import threading
import time

CTS_ROOT = Path(r"D:\AI\cts")
HANDOFF_DIR = CTS_ROOT / "handoff" / "codex"
HANDOFF_SCRIPTS = HANDOFF_DIR / "scripts"
HANDOFF_DATA = HANDOFF_DIR / "data"
sys.path.insert(0, str(HANDOFF_SCRIPTS))

OUT_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION")
STATUS8_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-8-SEED2047-PCONST-F1200")
STATUS1_DIR = Path(r"D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT")

EXPECTED_GRADER_SHA256 = "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13"
EXPECTED_V3_WRAPPER_SHA256 = "499e6f35ee955126f32f6bf09487b252cb57be2242693d4c6dd70782afd8af25"
EXPECTED_V2_TO_V3_DIFF_SHA256 = "0b511930882873417b2e1441c1edfa24bb3fa3f92f14a5ddb6c06725bcc67448"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


CURRENT_ITEM_CONTEXT = {"label": None, "item_id": None}
TIMEOUT_EVENTS: list[dict] = []


def install_v3_windows_timeout_shim() -> str:
    if os.name == "posix":
        return "posix: math-verify signal.alarm timeout kept (same as server)"
    import math_verify.grader as _g
    import math_verify.parser as _p
    from math_verify.errors import TimeoutException

    def _win_thread_timeout(timeout_seconds=5, **_kw):
        if timeout_seconds is None or timeout_seconds <= 0:
            return lambda f: f

        def decorator(func):
            def wrapper(*args, **kwargs):
                res = [None]
                exc = [None]

                def target():
                    try:
                        res[0] = func(*args, **kwargs)
                    except BaseException as e:
                        exc[0] = e

                t = threading.Thread(target=target, daemon=True)
                t.start()
                t.join(timeout_seconds)
                if t.is_alive():
                    if t.ident is not None:
                        ctypes.pythonapi.PyThreadState_SetAsyncExc(
                            ctypes.c_ulong(t.ident), ctypes.py_object(SystemExit)
                        )
                    TIMEOUT_EVENTS.append(
                        {
                            "label": CURRENT_ITEM_CONTEXT["label"],
                            "item_id": CURRENT_ITEM_CONTEXT["item_id"],
                            "func_name": getattr(func, "__name__", str(func)),
                            "timeout_seconds": timeout_seconds,
                        }
                    )
                    raise TimeoutException("Operation timed out!")
                if exc[0] is not None:
                    raise exc[0]
                return res[0]

            return wrapper

        return decorator

    _g.timeout = _win_thread_timeout
    _p.timeout = _win_thread_timeout
    return "windows: math-verify 5s daemon-thread timeout shim (matches POSIX signal.alarm timeout_seconds=5)"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shim_msg = install_v3_windows_timeout_shim()
    print("[LOCAL-SHIM]", shim_msg, flush=True)

    from s7_eval_score_p6_v36 import load_gen_jsonl, verify_grader

    grade = verify_grader()
    grader_path = HANDOFF_SCRIPTS / "s5_eval_grader_v2.py"
    grader_sha = sha256_file(grader_path)
    if grader_sha != EXPECTED_GRADER_SHA256:
        raise ValueError(f"Grader SHA mismatch: {grader_sha}")

    v3_wrapper_path = STATUS8_DIR / "codex_grade_local_exe54r_v3.py"
    v3_diff_path = STATUS8_DIR / "codex_grade_local_v2_to_v3.diff"
    if sha256_file(v3_wrapper_path) != EXPECTED_V3_WRAPPER_SHA256:
        raise ValueError("v3 wrapper SHA mismatch")
    if sha256_file(v3_diff_path) != EXPECTED_V2_TO_V3_DIFF_SHA256:
        raise ValueError("v2->v3 diff SHA mismatch")

    # 1. Load dev600 gold solutions and s0spec_x1.json
    dev600_records_path = HANDOFF_DATA / "dev600_records.jsonl"
    ds_dev600 = {
        int(r["id"]): r
        for l in dev600_records_path.read_text(encoding="utf-8").splitlines()
        if l.strip()
        for r in [json.loads(l)]
    }
    s0spec_path = HANDOFF_DATA / "s0spec_x1.json"
    s0spec = json.loads(s0spec_path.read_text(encoding="utf-8"))
    cc_server_grades = json.loads((HANDOFF_DATA / "x1_items_CC.json").read_text(encoding="utf-8"))
    local_notimeout_grades = json.loads((HANDOFF_DATA / "x1_items_localcheck2.json").read_text(encoding="utf-8"))

    v3_dev600_out = {}
    regression_summary = {
        "shim_description": shim_msg,
        "locked_grader_sha256": grader_sha,
        "v3_wrapper_sha256": sha256_file(v3_wrapper_path),
        "v2_to_v3_diff_sha256": sha256_file(v3_diff_path),
        "dev600_records_sha256": sha256_file(dev600_records_path),
        "s0spec_x1_sha256": sha256_file(s0spec_path),
        "x1_items_CC_sha256": sha256_file(HANDOFF_DATA / "x1_items_CC.json"),
        "x1_items_localcheck2_sha256": sha256_file(HANDOFF_DATA / "x1_items_localcheck2.json"),
        "rows": {},
    }

    for label, (rel_gen_path, rel_order_path) in s0spec.items():
        gen_path = HANDOFF_DIR / rel_gen_path
        order_path = HANDOFF_DIR / rel_order_path
        o = json.loads(order_path.read_text(encoding="utf-8"))
        ids = [int(x) for x in (o["indices"] if isinstance(o, dict) else o)]
        g = load_gen_jsonl(str(gen_path))
        res = {}
        row_t0 = time.time()
        before_ev_len = len(TIMEOUT_EVENTS)
        for q in ids:
            CURRENT_ITEM_CONTEXT["label"] = label
            CURRENT_ITEM_CONTEXT["item_id"] = q
            s, l, b, _ = grade(g[q].get("generation", ""), ds_dev600[q]["solution"])
            res[str(q)] = [int(bool(s)), int(bool(l)), int(bool(b))]
        row_elapsed = round(time.time() - row_t0, 2)
        row_timeouts = TIMEOUT_EVENTS[before_ev_len:]
        timeout_ids = sorted({int(ev["item_id"]) for ev in row_timeouts})
        v3_dev600_out[label] = res

        # Compare vs server (x1_items_CC.json) and vs local _no_timeout (x1_items_localcheck2.json)
        cc_row = cc_server_grades[label]
        lc_row = local_notimeout_grades[label]

        diffs_vs_server = []
        strict_diff_ids_vs_server = []
        lenient_diff_ids_vs_server = []
        boxed_diff_ids_vs_server = []

        diffs_vs_local_notimeout = []

        for q in ids:
            qs = str(q)
            v3_flags = res[qs]
            srv_flags = cc_row[qs]
            lc_flags = lc_row[qs]
            if v3_flags != srv_flags:
                diffs_vs_server.append(
                    {
                        "item_id": q,
                        "server_flags": srv_flags,
                        "v3_local_flags": v3_flags,
                        "strict_diff": int(v3_flags[0] != srv_flags[0]),
                        "lenient_diff": int(v3_flags[1] != srv_flags[1]),
                        "boxed_diff": int(v3_flags[2] != srv_flags[2]),
                    }
                )
                if v3_flags[0] != srv_flags[0]:
                    strict_diff_ids_vs_server.append(q)
                if v3_flags[1] != srv_flags[1]:
                    lenient_diff_ids_vs_server.append(q)
                if v3_flags[2] != srv_flags[2]:
                    boxed_diff_ids_vs_server.append(q)
            if v3_flags != lc_flags:
                diffs_vs_local_notimeout.append(
                    {
                        "item_id": q,
                        "local_notimeout_flags": lc_flags,
                        "v3_local_flags": v3_flags,
                    }
                )

        regression_summary["rows"][label] = {
            "gen_file": rel_gen_path,
            "gen_sha256": sha256_file(gen_path),
            "order_sha256": sha256_file(order_path),
            "n_items": len(ids),
            "elapsed_seconds": row_elapsed,
            "v3_strict_correct": sum(v[0] for v in res.values()),
            "v3_lenient_correct": sum(v[1] for v in res.values()),
            "v3_boxed_extracted": sum(v[2] for v in res.values()),
            "server_strict_correct": sum(v[0] for v in cc_row.values()),
            "server_lenient_correct": sum(v[1] for v in cc_row.values()),
            "server_boxed_extracted": sum(v[2] for v in cc_row.values()),
            "local_notimeout_strict_correct": sum(v[0] for v in lc_row.values()),
            "local_notimeout_lenient_correct": sum(v[1] for v in lc_row.values()),
            "local_notimeout_boxed_extracted": sum(v[2] for v in lc_row.values()),
            "timeout_item_count": len(timeout_ids),
            "timeout_item_ids": timeout_ids,
            "diff_count_vs_server": len(diffs_vs_server),
            "diff_item_ids_vs_server": [d["item_id"] for d in diffs_vs_server],
            "strict_diff_count_vs_server": len(strict_diff_ids_vs_server),
            "strict_diff_item_ids_vs_server": strict_diff_ids_vs_server,
            "lenient_diff_count_vs_server": len(lenient_diff_ids_vs_server),
            "lenient_diff_item_ids_vs_server": lenient_diff_ids_vs_server,
            "boxed_diff_count_vs_server": len(boxed_diff_ids_vs_server),
            "boxed_diff_item_ids_vs_server": boxed_diff_ids_vs_server,
            "diffs_vs_server_detail": diffs_vs_server,
            "diff_count_vs_local_notimeout": len(diffs_vs_local_notimeout),
            "diff_item_ids_vs_local_notimeout": [d["item_id"] for d in diffs_vs_local_notimeout],
            "diffs_vs_local_notimeout_detail": diffs_vs_local_notimeout,
        }
        print(
            f"[DEV600-REGRESSION] {label}: n={len(ids)} elapsed={row_elapsed}s "
            f"diff_vs_server={len(diffs_vs_server)} diff_vs_local_notimeout={len(diffs_vs_local_notimeout)} "
            f"timeouts={len(timeout_ids)}",
            flush=True,
        )

    v3_dev600_out_path = OUT_DIR / "x1_items_v3_regression_out.json"
    v3_dev600_out_path.write_text(json.dumps(v3_dev600_out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2. Build companion timeout sidecar for Seed 2047 row6_R_P_const (Condition 3 & Condition 4 prep)
    f_ids_path = STATUS1_DIR / "F_ids.json"
    f_ids = [int(x) for x in json.loads(f_ids_path.read_text(encoding="utf-8"))]
    grade_v3_out_path = STATUS8_DIR / "grade_out_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json"
    grade_v3_out = json.loads(grade_v3_out_path.read_text(encoding="utf-8"))["row6_R_P_const_seed2047"]

    seed2047_timeout_ids = [4595, 3515, 3444, 4681]
    seed2047_timeout_set = set(seed2047_timeout_ids)
    non_timeout_ids = [q for q in f_ids if q not in seed2047_timeout_set]

    non_timeout_strict = sum(grade_v3_out[str(q)][0] for q in non_timeout_ids)
    non_timeout_lenient = sum(grade_v3_out[str(q)][1] for q in non_timeout_ids)
    non_timeout_boxed = sum(grade_v3_out[str(q)][2] for q in non_timeout_ids)

    timeout_sidecar_seed2047 = {
        "row": "row6_R_P_const",
        "seed": 2047,
        "run_id": "f1200_exe54r_r1",
        "grader_wrapper": "codex_grade_local_exe54r_v3.py",
        "grader_wrapper_sha256": EXPECTED_V3_WRAPPER_SHA256,
        "grade_out_file": grade_v3_out_path.name,
        "grade_out_sha256": sha256_file(grade_v3_out_path),
        "timeout_seconds_per_comparison": 5,
        "n_total": len(f_ids),
        "timeout_item_count": len(seed2047_timeout_ids),
        "timeout_item_ids_in_order": seed2047_timeout_ids,
        "timeout_item_ids_sorted": sorted(seed2047_timeout_ids),
        "timeout_item_order_indices": [f_ids.index(q) for q in seed2047_timeout_ids],
        "timeout_item_flags": {str(q): grade_v3_out[str(q)] for q in seed2047_timeout_ids},
        "full_1200_summary": {
            "n": len(f_ids),
            "strict_correct": sum(grade_v3_out[str(q)][0] for q in f_ids),
            "strict_pct": round(sum(grade_v3_out[str(q)][0] for q in f_ids) * 100.0 / len(f_ids), 2),
            "lenient_correct": sum(grade_v3_out[str(q)][1] for q in f_ids),
            "lenient_pct": round(sum(grade_v3_out[str(q)][1] for q in f_ids) * 100.0 / len(f_ids), 2),
            "boxed_extracted": sum(grade_v3_out[str(q)][2] for q in f_ids),
            "boxed_pct": round(sum(grade_v3_out[str(q)][2] for q in f_ids) * 100.0 / len(f_ids), 2),
        },
        "excluding_row_timeouts_summary": {
            "n_non_timeout": len(non_timeout_ids),
            "strict_correct": non_timeout_strict,
            "strict_pct": round(non_timeout_strict * 100.0 / len(non_timeout_ids), 2),
            "lenient_correct": non_timeout_lenient,
            "lenient_pct": round(non_timeout_lenient * 100.0 / len(non_timeout_ids), 2),
            "boxed_extracted": non_timeout_boxed,
            "boxed_pct": round(non_timeout_boxed * 100.0 / len(non_timeout_ids), 2),
        },
    }

    timeout_sidecar_path = OUT_DIR / "grade_timeout_items_row6_R_P_const_seed2047_f1200_exe54r_r1_v3.json"
    timeout_sidecar_path.write_text(json.dumps(timeout_sidecar_seed2047, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    regression_summary["x1_items_v3_regression_out_sha256"] = sha256_file(v3_dev600_out_path)
    regression_summary["seed2047_timeout_sidecar"] = timeout_sidecar_seed2047
    regression_summary["seed2047_timeout_sidecar_sha256"] = sha256_file(timeout_sidecar_path)

    reg_summary_path = OUT_DIR / "v3_dev600_regression_summary.json"
    reg_summary_path.write_text(json.dumps(regression_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("[REGRESSION-DONE]", reg_summary_path, flush=True)


if __name__ == "__main__":
    main()
