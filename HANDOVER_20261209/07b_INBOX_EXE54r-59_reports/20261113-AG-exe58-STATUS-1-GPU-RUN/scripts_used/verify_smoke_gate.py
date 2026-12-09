#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Strict Step 3 Smoke verifier for EXE-261113-58 (L0, L1, L2). Exits 1 on any non-finite or save/load error."""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys
import torch

def main() -> int:
    smoke_dir = Path(sys.argv[1])
    report = {"conditions": {}, "all_ok": True}
    for cond, exp_k, exp_aux in [("L1", 4, 1.0), ("L0", 4, 0.0), ("L2", 1, 1.0)]:
        m_path = smoke_dir / f"manifest_smoke_{cond}.json"
        d_path = smoke_dir / f"deq_smoke_{cond}.pt"
        l_path = smoke_dir / f"latents_smoke_{cond}.pt"
        meta_path = smoke_dir / f"meta_smoke_{cond}.json"

        for p in (m_path, d_path, l_path, meta_path):
            if not p.is_file() or p.stat().st_size == 0:
                raise RuntimeError(f"[{cond}] missing or empty file: {p}")

        man = json.loads(m_path.read_text(encoding="utf-8"))
        assert man["condition"] == cond, man["condition"]
        assert man["k_unroll"] == exp_k and man["aux_weight"] == exp_aux
        assert man["steps"] == 5 and man["n_updates"] == 5
        tel = man["telemetry"]
        assert len(tel) == 5
        for t in tel:
            for k in ("loss", "aux", "l_fp", "res_last"):
                v = t[k]
                if v is None or not math.isfinite(float(v)):
                    raise RuntimeError(f"[{cond}] non-finite telemetry {k}={v} at step {t.get('step')}")

        st = torch.load(d_path, map_location="cpu", weights_only=False)
        assert st["condition"] == cond and int(st["k_unroll"]) == exp_k
        assert len(st["state_dict"]) > 0 and len(st["trainable_keys"]) == len(st["state_dict"])
        for k, tensor in st["state_dict"].items():
            if not bool(torch.isfinite(tensor).all()):
                raise RuntimeError(f"[{cond}] non-finite weight in deq_state: {k}")

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        assert meta["condition"] == cond and meta["n_items"] == 5 and meta["n_nonfinite"] == 0
        assert math.isfinite(float(meta["r_last_median"])) and math.isfinite(float(meta["r_last_max"]))

        lat = torch.load(l_path, map_location="cpu", weights_only=False)
        assert len(lat) == 5
        for qk, rec in lat.items():
            z = rec["z_star"]
            assert tuple(z.shape) == (64, 2560), f"[{cond}] unexpected shape {z.shape} for {qk}"
            assert z.dtype == torch.float32, f"[{cond}] unexpected dtype {z.dtype}"
            if not bool(torch.isfinite(z).all()):
                raise RuntimeError(f"[{cond}] non-finite z_star in {qk}")

        report["conditions"][cond] = {
            "n_items_trained": man["n_items_trained"],
            "steps": man["steps"],
            "last_loss": tel[-1]["loss"],
            "last_aux": tel[-1]["aux"],
            "last_l_fp": tel[-1]["l_fp"],
            "last_res": tel[-1]["res_last"],
            "latents_n_items": meta["n_items"],
            "latents_n_nonfinite": meta["n_nonfinite"],
            "latents_r_last_median": meta["r_last_median"],
            "latents_r_last_max": meta["r_last_max"],
        }

    out_summary = smoke_dir / "smoke_verification_summary.json"
    out_summary.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("SMOKE_GATE_OK", json.dumps(report))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
