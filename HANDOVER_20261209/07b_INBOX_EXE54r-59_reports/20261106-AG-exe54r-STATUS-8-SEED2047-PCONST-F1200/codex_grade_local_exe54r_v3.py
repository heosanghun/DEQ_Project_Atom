#!/usr/bin/env python3
"""codex_grade_local_exe54r_v3.py - per-item strict/lenient/boxed flags with the LOCKED grader (s5_eval_grader_v2.py, SHA 90cc93e4...).
Copy of codex_grade_local_exe54r_v2.py with Windows thread-based 5s timeout shim matching POSIX signal.alarm(timeout_seconds=5) in math_verify.utils.timeout.
Verifies s5_eval_grader_v2.py SHA256 (90cc93e4...), math_train_prompts_5000.jsonl SHA256 (f2cf899a...), and F_ids.json SHA256 (5ef0cb9f...).
Loads gold solutions ONLY for the 1,200 authorized item IDs in F_ids.json.
Usage: python codex_grade_local_exe54r_v3.py <spec.json> <out.json>   spec = {label: [gen_jsonl_path, order_json_path]}
"""
import ctypes, json, os, sys, hashlib, threading

CTS_ROOT = r"D:\AI\cts"
HANDOFF_SCRIPTS = os.path.join(CTS_ROOT, "handoff", "codex", "scripts")
sys.path.insert(0, HANDOFF_SCRIPTS)

EXPECTED_GRADER_SHA256 = "90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13"
EXPECTED_PROMPTS_5000_SHA256 = "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df"
EXPECTED_F_IDS_SHA256 = "5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21"


def _sha256_path(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _windows_timeout_shim():
    if os.name == "posix":
        return "posix: math-verify signal.alarm timeout kept (same as server)"
    import math_verify.grader as _g, math_verify.parser as _p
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
                    raise TimeoutException("Operation timed out!")
                if exc[0] is not None:
                    raise exc[0]
                return res[0]

            return wrapper

        return decorator

    _g.timeout = _win_thread_timeout
    _p.timeout = _win_thread_timeout
    return "windows: math-verify 5s daemon-thread timeout shim (matches POSIX signal.alarm timeout_seconds=5)"


def main():
    print("[LOCAL-SHIM]", _windows_timeout_shim(), flush=True)
    from s7_eval_score_p6_v36 import verify_grader, load_gen_jsonl
    grade = verify_grader()
    grader_path = os.path.join(HANDOFF_SCRIPTS, "s5_eval_grader_v2.py")
    if _sha256_path(grader_path) != EXPECTED_GRADER_SHA256:
        raise ValueError(f"Grader SHA mismatch: {_sha256_path(grader_path)}")

    prompts_path = os.path.join(CTS_ROOT, "data", "stage2", "math_train_prompts_5000.jsonl")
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

    out = {}
    for label, (path, ids) in spec_orders.items():
        g = load_gen_jsonl(path)
        res = {}
        for q in ids:
            if q not in g:
                raise KeyError(f"Missing item {q} in generation file {path}")
            s, l, b, _ = grade(g[q].get("generation", ""), ds[q]["solution"])
            res[q] = [int(bool(s)), int(bool(l)), int(bool(b))]
        out[label] = res
        print(
            f"[S0] {label}: n {len(res)} strict {sum(v[0] for v in res.values())} "
            f"lenient {sum(v[1] for v in res.values())} boxed {sum(v[2] for v in res.values())}",
            flush=True,
        )
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as fo:
        json.dump(out, fo)
    print("[S0-DONE]", sys.argv[2], flush=True)


if __name__ == "__main__":
    main()
