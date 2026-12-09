#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""codex_grade_exe55_dev600_v1.py - Canonical Linux CPU & Local Windows dev600 grading wrapper for EXE-55.

Complies with:
- EXE-261109-55-SELF-TARGET-STEP3T.md §4 (c50b5c3)
- DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md §3.4 (ffc11de)
- DECISION-CC-EXE54R-CLOSE-AFTER-CODEX-AUDIT-20261109.md §3.3 (16f4abb)
- AGENTS.md Rules 3, 4, 5 (locked grader 90cc93e4..., dev600 boundary only, no file overwrite).

Key audit guarantees:
1. Never opens math_train_prompts_5000.jsonl; reads gold solutions strictly from dev600_records.jsonl
   (SHA256: 6ed3b4478db7e62759767d60464dc9bd41c0295b46fc93c5f700215d2277b543) and verifies p6_item_order.json
   (SHA256: 6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c, 600 unique dev600 IDs).
2. On POSIX (canonical server Linux CPU), keeps math-verify's native signal.alarm(5) completely unmodified.
   On Windows (local cross-check), uses the 5s daemon-thread timeout shim so symbolic equivalence stays active.
3. At startup (before grading item 0), writes <out.json>.startup.json recording:
   - Exact package versions via importlib.metadata.version: math-verify, sympy, antlr4-python3-runtime,
     latex2sympy2-extended
   - Actual imported helper module file paths (realpath) and SHA256s (s5_eval_grader_v2, s7_eval_score_p6_v36,
     math_verify, math_verify.grader, math_verify.parser, math_verify.errors, sympy, antlr4)
   - Verbatim raw sys.argv, python executable, python version, OS/platform
4. Separates timeout labels into:
   - "관측된 경보" ("observed_alarm"): timeout exception event directly observed by wrapper
   - "시간 추정" ("time_estimated"): no direct alarm event observed by wrapper, inferred from item_elapsed >= 4.0s
"""

import argparse
import ctypes
import datetime
import hashlib
import importlib.metadata as importlib_metadata
import json
import os
import platform
import sys
import threading
import time
from typing import Any, Dict, List

EXPECTED_GRADER_SHA256 = "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13"
EXPECTED_DEV600_RECORDS_SHA256 = "6ed3b4478db7e62759767d60464dc9bd41c0295b46fc93c5f700215d2277b543"
EXPECTED_P6_ORDER_SHA256 = "6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c"

CURRENT_CTX: Dict[str, Any] = {"label": None, "item_id": None, "order_index": None}
TIMEOUT_EVENTS: List[Dict[str, Any]] = []


def _sha256_path(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _pkg_version(dist_name: str) -> str:
    try:
        return importlib_metadata.version(dist_name)
    except importlib_metadata.PackageNotFoundError:
        return "not_installed"
    except Exception as e:
        return f"error:{type(e).__name__}:{e}"


def _module_info(mod_name: str, mod_obj: Any) -> Dict[str, Any]:
    mod_file = getattr(mod_obj, "__file__", None)
    if not mod_file:
        return {"module_name": mod_name, "module_file": None, "realpath": None, "sha256": None}
    abs_p = os.path.abspath(mod_file)
    real_p = os.path.realpath(mod_file)
    sha = _sha256_path(real_p) if os.path.isfile(real_p) else None
    return {
        "module_name": mod_name,
        "module_file": abs_p,
        "realpath": real_p,
        "sha256": sha,
    }


def _windows_timeout_shim() -> str:
    if os.name == "posix":
        return "posix: math-verify signal.alarm(5) timeout kept completely unmodified"
    import math_verify.grader as _g
    import math_verify.parser as _p
    from math_verify.errors import TimeoutException

    ctypes.pythonapi.PyThreadState_SetAsyncExc.argtypes = [ctypes.c_ulong, ctypes.py_object]
    ctypes.pythonapi.PyThreadState_SetAsyncExc.restype = ctypes.c_int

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
                    rc_async = 0
                    if t.ident is not None:
                        rc_async = int(
                            ctypes.pythonapi.PyThreadState_SetAsyncExc(
                                ctypes.c_ulong(t.ident), ctypes.py_object(SystemExit)
                            )
                        )
                        if rc_async > 1:
                            ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(t.ident), None)
                    t.join(1.0)
                    alive_after = bool(t.is_alive())
                    TIMEOUT_EVENTS.append(
                        {
                            "timeout_label": "관측된 경보",
                            "timeout_label_code": "observed_alarm",
                            "detection_basis": "windows_daemon_thread_join_timeout_observed",
                            "label": CURRENT_CTX["label"],
                            "item_id": CURRENT_CTX["item_id"],
                            "order_index": CURRENT_CTX["order_index"],
                            "func_name": getattr(func, "__name__", str(func)),
                            "timeout_seconds": timeout_seconds,
                            "async_exc_rc": rc_async,
                            "alive_after_post_join_1s": alive_after,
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
    return (
        "windows: math-verify 5s daemon-thread timeout shim with PyThreadState_SetAsyncExc "
        "(direct events labeled '관측된 경보')"
    )


def _resolve_default_scripts_dir() -> str:
    candidates = [
        "/home/shoon/cts_e1_s5/scripts",
        r"D:\AI\cts\handoff\codex\scripts",
        r"D:\AI\cts\scripts",
        os.path.dirname(os.path.abspath(__file__)),
    ]
    for c in candidates:
        if os.path.isfile(os.path.join(c, "s5_eval_grader_v2.py")) and os.path.isfile(
            os.path.join(c, "s7_eval_score_p6_v36.py")
        ):
            return c
    return os.path.dirname(os.path.abspath(__file__))


def _resolve_default_dev600_records(spec_path: str) -> str:
    spec_dir = os.path.dirname(os.path.abspath(spec_path))
    candidates = [
        os.path.join(spec_dir, "dev600_records.jsonl"),
        r"D:\AI\cts\handoff\codex\data\dev600_records.jsonl",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "dev600_records.jsonl"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    raise FileNotFoundError(f"dev600_records.jsonl not found in candidates: {candidates}")


def main() -> None:
    started_at_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    t_total_start = time.time()
    raw_argv = list(sys.argv)

    ap = argparse.ArgumentParser(description="EXE-55 dev600 Canonical & Local Grading Wrapper (v1)")
    ap.add_argument("spec_json", help="Path to spec JSON {label: [gen_jsonl_path, p6_item_order_json_path]}")
    ap.add_argument("out_json", help="Path to output per-item flags JSON (must not already exist)")
    ap.add_argument("--scripts_dir", default=None, help="Directory containing s5_eval_grader_v2.py & s7_eval_score_p6_v36.py")
    ap.add_argument("--dev600_records", default=None, help="Path to dev600_records.jsonl (SHA256 6ed3b447...)")
    args = ap.parse_args()

    out_json_path = os.path.abspath(args.out_json)
    startup_path = out_json_path + ".startup.json"
    sidecar_path = out_json_path + ".timeouts.json"
    for p_check in (out_json_path, startup_path, sidecar_path):
        if os.path.exists(p_check):
            raise FileExistsError(f"Rule 3 guard: output file already exists, refusing to overwrite: {p_check}")

    scripts_dir = os.path.abspath(args.scripts_dir) if args.scripts_dir else _resolve_default_scripts_dir()
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)

    grader_disk_path = os.path.join(scripts_dir, "s5_eval_grader_v2.py")
    if not os.path.isfile(grader_disk_path):
        raise FileNotFoundError(f"Locked grader not found at {grader_disk_path}")
    if _sha256_path(grader_disk_path) != EXPECTED_GRADER_SHA256:
        raise ValueError(f"Grader SHA256 mismatch at {grader_disk_path}: {_sha256_path(grader_disk_path)}")

    shim_desc = _windows_timeout_shim()
    print("[SHIM]", shim_desc, flush=True)

    import s7_eval_score_p6_v36 as _s7_mod
    grade = _s7_mod.verify_grader()
    load_gen_jsonl = _s7_mod.load_gen_jsonl

    import s5_eval_grader_v2 as _s5_mod
    import math_verify as _mv_mod
    import math_verify.errors as _mv_err_mod
    import math_verify.grader as _mv_grader_mod
    import math_verify.parser as _mv_parser_mod
    import sympy as _sympy_mod
    try:
        import antlr4 as _antlr4_mod
    except Exception:
        _antlr4_mod = None

    imported_helpers = {
        "s5_eval_grader_v2": _module_info("s5_eval_grader_v2", _s5_mod),
        "s7_eval_score_p6_v36": _module_info("s7_eval_score_p6_v36", _s7_mod),
        "math_verify": _module_info("math_verify", _mv_mod),
        "math_verify.grader": _module_info("math_verify.grader", _mv_grader_mod),
        "math_verify.parser": _module_info("math_verify.parser", _mv_parser_mod),
        "math_verify.errors": _module_info("math_verify.errors", _mv_err_mod),
        "sympy": _module_info("sympy", _sympy_mod),
        "antlr4": _module_info("antlr4", _antlr4_mod) if _antlr4_mod is not None else None,
    }
    if imported_helpers["s5_eval_grader_v2"]["sha256"] != EXPECTED_GRADER_SHA256:
        raise ValueError(
            f"Imported s5_eval_grader_v2 SHA256 mismatch: {imported_helpers['s5_eval_grader_v2']}"
        )

    package_versions = {
        "math-verify": _pkg_version("math-verify"),
        "sympy": _pkg_version("sympy"),
        "antlr4-python3-runtime": _pkg_version("antlr4-python3-runtime"),
        "latex2sympy2-extended": _pkg_version("latex2sympy2-extended"),
        "math_verify_module_dunder_version": getattr(_mv_mod, "__version__", None),
        "sympy_module_dunder_version": getattr(_sympy_mod, "__version__", None),
    }

    dev600_records_path = (
        os.path.abspath(args.dev600_records)
        if args.dev600_records
        else _resolve_default_dev600_records(args.spec_json)
    )
    dev600_records_sha = _sha256_path(dev600_records_path)
    if dev600_records_sha != EXPECTED_DEV600_RECORDS_SHA256:
        raise ValueError(
            f"dev600_records.jsonl SHA256 mismatch: {dev600_records_sha} != {EXPECTED_DEV600_RECORDS_SHA256}"
        )

    startup_provenance = {
        "recorded_at_stage": "wrapper_startup_before_grading",
        "started_at_utc": started_at_utc,
        "raw_argv": raw_argv,
        "python_executable": sys.executable,
        "python_executable_realpath": os.path.realpath(sys.executable),
        "python_version": sys.version,
        "python_version_short": sys.version.split()[0],
        "os_name": os.name,
        "platform": platform.platform(),
        "cwd": os.getcwd(),
        "wrapper_file": os.path.abspath(__file__),
        "wrapper_realpath": os.path.realpath(__file__),
        "wrapper_sha256": _sha256_path(os.path.realpath(__file__)),
        "scripts_dir": scripts_dir,
        "spec_json_path": os.path.abspath(args.spec_json),
        "spec_json_sha256": _sha256_path(args.spec_json),
        "dev600_records_path": dev600_records_path,
        "dev600_records_sha256": dev600_records_sha,
        "locked_grader_expected_sha256": EXPECTED_GRADER_SHA256,
        "p6_item_order_expected_sha256": EXPECTED_P6_ORDER_SHA256,
        "shim_description": shim_desc,
        "timeout_label_definitions": {
            "관측된 경보": "observed_alarm: timeout exception event directly intercepted by wrapper",
            "시간 추정": "time_estimated: no direct alarm event intercepted by wrapper; inferred from item_elapsed_seconds >= 4.0",
        },
        "package_versions": package_versions,
        "imported_helpers": imported_helpers,
    }

    os.makedirs(os.path.dirname(out_json_path) or ".", exist_ok=True)
    with open(startup_path, "x", encoding="utf-8", newline="\n") as f_st:
        json.dump(startup_provenance, f_st, indent=2, ensure_ascii=False)
        f_st.write("\n")
    print("[STARTUP-PROVENANCE]", startup_path, json.dumps(package_versions, ensure_ascii=False), flush=True)

    ds: Dict[int, Dict[str, Any]] = {}
    with open(dev600_records_path, encoding="utf-8") as f_dev:
        for line in f_dev:
            if line.strip():
                r = json.loads(line)
                ds[int(r["id"])] = r
    if len(ds) != 600:
        raise ValueError(f"Expected 600 records in dev600_records.jsonl, got {len(ds)}")

    with open(args.spec_json, encoding="utf-8") as f_sp:
        spec = json.load(f_sp)

    spec_orders = {}
    for label, (gen_p, order_p) in spec.items():
        order_sha = _sha256_path(order_p)
        if order_sha != EXPECTED_P6_ORDER_SHA256:
            raise ValueError(f"Order SHA256 mismatch for {label}: {order_sha} != {EXPECTED_P6_ORDER_SHA256}")
        with open(order_p, encoding="utf-8") as f_ord:
            o = json.load(f_ord)
        ids = [int(x) for x in (o["indices"] if isinstance(o, dict) else o)]
        if len(ids) != 600 or len(set(ids)) != 600:
            raise ValueError(f"Expected 600 unique dev600 IDs for {label}, got {len(ids)}")
        if set(ids) != set(ds.keys()):
            raise ValueError(f"Order IDs do not match dev600_records.jsonl keys for {label}")
        gen_sha = _sha256_path(gen_p)
        spec_orders[label] = (gen_p, gen_sha, order_p, order_sha, ids)

    out: Dict[str, Dict[int, List[int]]] = {}
    timeout_sidecar: Dict[str, Any] = {
        "startup_provenance_path": os.path.basename(startup_path),
        "startup_provenance_sha256": _sha256_path(startup_path),
        "startup_provenance": startup_provenance,
        "labels": {},
    }

    for label, (gen_p, gen_sha, order_p, order_sha, ids) in spec_orders.items():
        t_row0 = time.time()
        g = load_gen_jsonl(gen_p)
        if len(g) != 600:
            raise ValueError(f"Expected 600 items in {gen_p}, got {len(g)}")
        res: Dict[int, List[int]] = {}
        observed_alarm_items: List[Dict[str, Any]] = []
        time_estimated_items: List[Dict[str, Any]] = []
        max_item_elapsed = 0.0

        for order_idx, q in enumerate(ids):
            if q not in g:
                raise KeyError(f"Missing item {q} in generation file {gen_p}")
            CURRENT_CTX["label"] = label
            CURRENT_CTX["item_id"] = int(q)
            CURRENT_CTX["order_index"] = int(order_idx)
            ev_start = len(TIMEOUT_EVENTS)
            ti0 = time.time()
            s, l, b, _ = grade(g[q].get("generation", ""), ds[q]["solution"])
            item_elapsed = round(time.time() - ti0, 3)
            if item_elapsed > max_item_elapsed:
                max_item_elapsed = item_elapsed
            res[q] = [int(bool(s)), int(bool(l)), int(bool(b))]

            direct_evs = list(TIMEOUT_EVENTS[ev_start:])
            if direct_evs:
                item_rec = {
                    "item_id": int(q),
                    "order_index": int(order_idx),
                    "timeout_label": "관측된 경보",
                    "timeout_label_code": "observed_alarm",
                    "elapsed_seconds": item_elapsed,
                    "flags": res[q],
                    "timeout_event_count": len(direct_evs),
                    "events": direct_evs,
                }
                observed_alarm_items.append(item_rec)
                print(
                    f"[S0-ITEM-TIMEOUT] {label} label_type=관측된_경보 order_idx={order_idx} "
                    f"item_id={q} events={len(direct_evs)} elapsed_s={item_elapsed} flags={res[q]}",
                    flush=True,
                )
            elif item_elapsed >= 4.0:
                inferred_ev = {
                    "timeout_label": "시간 추정",
                    "timeout_label_code": "time_estimated",
                    "detection_basis": (
                        "item_elapsed_seconds >= 4.0 without direct wrapper alarm interception "
                        "(POSIX math-verify signal.alarm(5) kept unmodified)"
                        if os.name == "posix"
                        else "item_elapsed_seconds >= 4.0 without single-call 5s thread alarm"
                    ),
                    "label": label,
                    "item_id": int(q),
                    "order_index": int(order_idx),
                    "elapsed_seconds": item_elapsed,
                }
                item_rec = {
                    "item_id": int(q),
                    "order_index": int(order_idx),
                    "timeout_label": "시간 추정",
                    "timeout_label_code": "time_estimated",
                    "elapsed_seconds": item_elapsed,
                    "flags": res[q],
                    "timeout_event_count": 1,
                    "events": [inferred_ev],
                }
                time_estimated_items.append(item_rec)
                print(
                    f"[S0-ITEM-TIMEOUT] {label} label_type=시간_추정 order_idx={order_idx} "
                    f"item_id={q} elapsed_s={item_elapsed} flags={res[q]}",
                    flush=True,
                )

        out[label] = res
        row_elapsed = round(time.time() - t_row0, 3)
        obs_ids = [r["item_id"] for r in observed_alarm_items]
        est_ids = [r["item_id"] for r in time_estimated_items]
        union_ids_in_order = [q for q in ids if q in set(obs_ids) or q in set(est_ids)]
        non_timeout_ids = [q for q in ids if q not in set(union_ids_in_order)]

        timeout_sidecar["labels"][label] = {
            "gen_jsonl_path": gen_p,
            "gen_jsonl_sha256": gen_sha,
            "order_json_path": order_p,
            "order_json_sha256": order_sha,
            "n_total": len(ids),
            "row_elapsed_seconds": row_elapsed,
            "max_item_elapsed_seconds": max_item_elapsed,
            "observed_alarm_count": len(observed_alarm_items),
            "observed_alarm_item_ids_in_order": obs_ids,
            "observed_alarm_items_detail": observed_alarm_items,
            "time_estimated_count": len(time_estimated_items),
            "time_estimated_item_ids_in_order": est_ids,
            "time_estimated_items_detail": time_estimated_items,
            "any_timeout_union_count": len(union_ids_in_order),
            "any_timeout_union_item_ids_in_order": union_ids_in_order,
            "full_600_summary": {
                "n": len(ids),
                "strict_correct": sum(res[q][0] for q in ids),
                "lenient_correct": sum(res[q][1] for q in ids),
                "boxed_extracted": sum(res[q][2] for q in ids),
            },
            "excluding_any_timeout_summary": {
                "n_non_timeout": len(non_timeout_ids),
                "strict_correct": sum(res[q][0] for q in non_timeout_ids),
                "lenient_correct": sum(res[q][1] for q in non_timeout_ids),
                "boxed_extracted": sum(res[q][2] for q in non_timeout_ids),
            },
        }
        print(
            f"[S0] {label}: n={len(res)} strict={sum(v[0] for v in res.values())} "
            f"lenient={sum(v[1] for v in res.values())} boxed={sum(v[2] for v in res.values())} "
            f"observed_alarm={obs_ids} time_estimated={est_ids} row_elapsed_s={row_elapsed}",
            flush=True,
        )

    finished_at_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    timeout_sidecar["finished_at_utc"] = finished_at_utc
    timeout_sidecar["total_elapsed_seconds"] = round(time.time() - t_total_start, 3)
    timeout_sidecar["wrapper_completed_normally"] = True

    with open(out_json_path, "x", encoding="utf-8", newline="\n") as fo:
        json.dump(out, fo)
    with open(sidecar_path, "x", encoding="utf-8", newline="\n") as fs:
        json.dump(timeout_sidecar, fs, indent=2, ensure_ascii=False)
        fs.write("\n")
    print("[S0-DONE]", out_json_path, "startup:", startup_path, "timeouts:", sidecar_path, flush=True)


if __name__ == "__main__":
    main()
