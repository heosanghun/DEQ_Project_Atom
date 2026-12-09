#!/usr/bin/env python3
"""codex_grade_server_linux_exe54r_v1.py - Canonical Linux CPU grading wrapper for EXE-54R (8b960d6 §2.2).
Minimal server-path copy of codex_grade_local_exe54r_v3_r1.py:
- On POSIX (Linux), keeps math-verify's native signal.alarm(5) timeout completely unmodified.
- Verifies locked grader s5_eval_grader_v2.py SHA256 (90cc93e4...), math_train_prompts_5000.jsonl SHA256 (f2cf899a...),
  and F_ids.json SHA256 (5ef0cb9f...).
- Parses ONLY the 1,200 authorized F_ids.json lines from math_train_prompts_5000.jsonl (Rule 4 boundary guard).
- Exports canonical per-item [strict, lenient, boxed] JSON and companion .timeouts.json sidecar.
Usage: nice -n 10 /home/shoon/venv_eval/bin/python -B codex_grade_server_linux_exe54r_v1.py <spec.json> <out.json>
"""
import ctypes, json, os, platform, sys, hashlib, threading, time

CTS_S5_ROOT = "/home/shoon/cts_e1_s5"
CTS_E1_ROOT = "/home/shoon/cts_e1"
HANDOFF_SCRIPTS = os.path.join(CTS_S5_ROOT, "scripts")
sys.path.insert(0, HANDOFF_SCRIPTS)

EXPECTED_GRADER_SHA256 = "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13"
EXPECTED_PROMPTS_5000_SHA256 = "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df"
EXPECTED_F_IDS_SHA256 = "5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21"

CURRENT_CTX = {"label": None, "item_id": None, "order_index": None}
TIMEOUT_EVENTS = []


def _sha256_path(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _windows_timeout_shim():
    if os.name == "posix":
        return "posix: math-verify signal.alarm timeout kept"
    import math_verify.grader as _g, math_verify.parser as _p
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
    return "windows: math-verify 5s daemon-thread timeout shim with PyThreadState_SetAsyncExc rc check, post-join check, and per-item timeout ID export"


def main():
    t_total_start = time.time()
    shim_desc = _windows_timeout_shim()
    print("[LOCAL-SHIM]", shim_desc, flush=True)
    from s7_eval_score_p6_v36 import verify_grader, load_gen_jsonl
    grade = verify_grader()
    grader_path = os.path.join(HANDOFF_SCRIPTS, "s5_eval_grader_v2.py")
    if _sha256_path(grader_path) != EXPECTED_GRADER_SHA256:
        raise ValueError(f"Grader SHA mismatch: {_sha256_path(grader_path)}")

    prompts_path = os.path.join(CTS_E1_ROOT, "data", "stage2", "math_train_prompts_5000.jsonl")
    prompts_sha = _sha256_path(prompts_path)
    if prompts_sha != EXPECTED_PROMPTS_5000_SHA256:
        raise ValueError(f"math_train_prompts_5000.jsonl SHA mismatch: {prompts_sha} != {EXPECTED_PROMPTS_5000_SHA256}")

    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    authorized_ids = set()
    spec_orders = {}
    for label, (path, order) in spec.items():
        order_sha = _sha256_path(order)
        if order_sha != EXPECTED_F_IDS_SHA256:
            raise ValueError(f"Order file SHA256 mismatch for {label}: {order_sha} != {EXPECTED_F_IDS_SHA256}")
        o = json.load(open(order, encoding="utf-8"))
        ids = [int(x) for x in (o["indices"] if isinstance(o, dict) else o)]
        if len(ids) != 1200 or len(set(ids)) != 1200:
            raise ValueError(f"Expected 1200 unique F IDs for {label}, got {len(ids)}")
        spec_orders[label] = (path, ids)
        authorized_ids.update(ids)

    ds = {}
    with open(prompts_path, encoding="utf-8") as f:
        for idx, l in enumerate(f):
            if not l.strip():
                continue
            if idx in authorized_ids:
                r = json.loads(l)
                rec_id = int(r.get("id", idx))
                if rec_id != idx:
                    raise ValueError(f"Line index {idx} != record id {rec_id}")
                ds[idx] = r

    if len(ds) != len(authorized_ids):
        raise ValueError(f"Loaded {len(ds)} gold records != {len(authorized_ids)} authorized F IDs")

    import math_verify, sympy
    out = {}
    timeout_sidecar = {
        "grader_wrapper": os.path.basename(__file__),
        "grader_wrapper_sha256": _sha256_path(__file__),
        "locked_grader_sha256": EXPECTED_GRADER_SHA256,
        "shim_description": shim_desc,
        "os_name": os.name,
        "platform": platform.platform(),
        "python_version": sys.version.split()[0],
        "math_verify_version": getattr(math_verify, "__version__", "unknown"),
        "sympy_version": getattr(sympy, "__version__", "unknown"),
        "labels": {},
    }

    for label, (path, ids) in spec_orders.items():
        t_row0 = time.time()
        g = load_gen_jsonl(path)
        res = {}
        label_timed_out_items = []
        max_item_elapsed = 0.0
        for order_idx, q in enumerate(ids):
            if q not in g:
                raise KeyError(f"Missing item {q} in generation file {path}")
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
            item_evs = list(TIMEOUT_EVENTS[ev_start:])
            if os.name == "posix" and not item_evs and item_elapsed >= 4.0:
                item_evs.append(
                    {
                        "label": label,
                        "item_id": int(q),
                        "order_index": int(order_idx),
                        "func_name": "posix_signal_alarm_5s",
                        "timeout_seconds": 5,
                        "async_exc_rc": 0,
                        "alive_after_post_join_1s": False,
                    }
                )
            if item_evs:
                item_rec = {
                    "item_id": int(q),
                    "order_index": int(order_idx),
                    "elapsed_seconds": item_elapsed,
                    "flags": res[q],
                    "timeout_event_count": len(item_evs),
                    "events": item_evs,
                }
                label_timed_out_items.append(item_rec)
                print(
                    f"[S0-ITEM-TIMEOUT] {label} order_idx={order_idx} item_id={q} "
                    f"events={len(item_evs)} elapsed_s={item_elapsed} flags={res[q]}",
                    flush=True,
                )
        out[label] = res
        row_elapsed = round(time.time() - t_row0, 3)
        timeout_ids_in_order = [r["item_id"] for r in label_timed_out_items]
        timeout_set = set(timeout_ids_in_order)
        non_timeout_ids = [q for q in ids if q not in timeout_set]
        timeout_sidecar["labels"][label] = {
            "n_total": len(ids),
            "row_elapsed_seconds": row_elapsed,
            "max_item_elapsed_seconds": max_item_elapsed,
            "timeout_item_count": len(label_timed_out_items),
            "timeout_item_ids_in_order": timeout_ids_in_order,
            "timeout_item_ids_sorted": sorted(timeout_ids_in_order),
            "timed_out_items_detail": label_timed_out_items,
            "full_1200_summary": {
                "n": len(ids),
                "strict_correct": sum(res[q][0] for q in ids),
                "lenient_correct": sum(res[q][1] for q in ids),
                "boxed_extracted": sum(res[q][2] for q in ids),
            },
            "excluding_row_timeouts_summary": {
                "n_non_timeout": len(non_timeout_ids),
                "strict_correct": sum(res[q][0] for q in non_timeout_ids),
                "lenient_correct": sum(res[q][1] for q in non_timeout_ids),
                "boxed_extracted": sum(res[q][2] for q in non_timeout_ids),
            },
        }
        print(
            f"[S0] {label}: n {len(res)} strict {sum(v[0] for v in res.values())} "
            f"lenient {sum(v[1] for v in res.values())} boxed {sum(v[2] for v in res.values())} "
            f"timeout_items {len(label_timed_out_items)} ids={timeout_ids_in_order} row_elapsed_s={row_elapsed}",
            flush=True,
        )
    timeout_sidecar["total_elapsed_seconds"] = round(time.time() - t_total_start, 3)
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as fo:
        json.dump(out, fo)
    sidecar_path = sys.argv[2] + ".timeouts.json"
    with open(sidecar_path, "w", encoding="utf-8", newline="\n") as fs:
        json.dump(timeout_sidecar, fs, indent=2, ensure_ascii=False)
        fs.write("\n")
    print("[S0-DONE]", sys.argv[2], "timeouts_sidecar:", sidecar_path, flush=True)


if __name__ == "__main__":
    main()
