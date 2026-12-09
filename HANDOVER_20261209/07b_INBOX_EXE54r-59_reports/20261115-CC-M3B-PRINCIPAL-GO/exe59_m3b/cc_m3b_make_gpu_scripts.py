"""EXE-59: derive the GPU scripts from the audited EXE-58 / 2-1 scripts by minimal, asserted text replacements (so the diff is
only the source/context change). Writes new files only: cc_m3b_zstar_run.py, cc_m3b_train.py, cc_m3b_latents.py."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
X = Path(r"D:\AI\CTS_file\INBOX\20261025-0210-CC-x8a-rootcause")


def derive(src, dst, reps):
    s = src.read_text(encoding="utf-8")
    for old, new in reps:
        assert s.count(old) == 1, (dst, old[:70], s.count(old))
        s = s.replace(old, new)
    out = HERE / dst
    if out.exists():
        raise FileExistsError(out)
    out.write_text(s, encoding="utf-8")
    print("wrote", out)


SRC_LOAD = ("    src = json.load(open(a.sources, encoding='utf-8'))  # EXE-59: m3b_sources.json (stage 0)\n"
            "    assert all(f'q{q:04d}' in src for q in items), 'sources missing items'\n")

# A) canonical DEQ from E_cut with Phi context = problem + cut self-solution (2-1 runner r3 otherwise unchanged)
derive(X / "enc21" / "g2v13_enc_zstar_run_r3.py", "cc_m3b_zstar_run.py", [
    ('"""g2v13_enc_zstar_run.py', '"""cc_m3b_zstar_run.py - EXE-59 M3b C1 (derived from g2v13_enc_zstar_run_r3.py; ONLY change: the Phi context text is\n'
     'sources[q][--ctx_field] = problem + "\\n\\n" + self-solution part, and --enc is the E_cut file). Original docstring follows.\n'
     'g2v13_enc_zstar_run.py'),
    ("    ap.add_argument('--chunk',", "    ap.add_argument('--sources', required=True); ap.add_argument('--ctx_field', required=True, choices=['ctx_cut', 'ctx_full'])\n"
     "    ap.add_argument('--chunk',"),
    ("    recs = e.load_selected_records(e.DATA, items)\n",
     SRC_LOAD + "    recs = {q: {'prompt': src[f'q{q:04d}'][a.ctx_field]} for q in items}  # EXE-59: context text replaces the problem text\n"),
])

# B) C2 training (EXE-58 L1 recipe) on E_cut with the same context text
derive(X / "exe58_m3alite" / "cc_m3alite_train.py", "cc_m3b_train.py", [
    ('"""cc_m3alite_train.py', '"""cc_m3b_train.py - EXE-59 M3b C2 (derived from cc_m3alite_train.py r2; changes: condition C2 = L1 recipe, --enc31 is the\n'
     'E_cut file, Phi context text = sources[q][--ctx_field]). Original docstring follows.\ncc_m3alite_train.py'),
    ('choices=["L0", "L1", "L2"])', 'choices=["C2"])\n    ap.add_argument("--sources", required=True); ap.add_argument("--ctx_field", default="ctx_cut", choices=["ctx_cut"])'),
    ('{"L1": (4, 1.0), "L0": (4, 0.0), "L2": (1, 1.0)}[a.condition]', '{"C2": (4, 1.0)}[a.condition]'),
    ('    recs = load_rows(items_all, ("prompt", "solution"))  # train ids only\n',
     '    recs = load_rows(items_all, ("prompt", "solution"))  # train ids only\n'
     '    src = json.load(open(a.sources, encoding="utf-8"))  # EXE-59 stage 0 sources\n'),
    ('c = bb.encode_context(recs[q]["prompt"]); ctx_by_q[q]', 'c = bb.encode_context(src[f"q{q:04d}"][a.ctx_field]); ctx_by_q[q]'),
])

# C) C2 latents for train993 U dev600 with the same context text
derive(X / "exe58_m3alite" / "cc_m3alite_latents.py", "cc_m3b_latents.py", [
    ("from cc_m3alite_train import", "from cc_m3b_train import"),
    ('    ap.add_argument("--device", default="cuda:0"); ap.add_argument("--max_items", type=int, default=0)\n    a = ap.parse_args(); dev',
     '    ap.add_argument("--device", default="cuda:0"); ap.add_argument("--max_items", type=int, default=0)\n'
     '    ap.add_argument("--sources", required=True); ap.add_argument("--ctx_field", default="ctx_cut", choices=["ctx_cut"])\n'
     '    a = ap.parse_args(); dev'),
    ('    enc = torch.load(a.enc31, map_location="cpu", weights_only=False)\n    bb, _ =',
     '    enc = torch.load(a.enc31, map_location="cpu", weights_only=False)\n'
     '    src = json.load(open(a.sources, encoding="utf-8"))  # EXE-59 stage 0 sources\n    bb, _ ='),
    ('c = bb.encode_context(recs[q]["prompt"]); ctx =', 'c = bb.encode_context(src[f"q{q:04d}"][a.ctx_field]); ctx ='),
    ('"enc31_sha256": sha256(a.enc31),', '"enc31_sha256": sha256(a.enc31), "sources_sha256": sha256(a.sources), "ctx_field": a.ctx_field,'),
])
