"""Builds the two prompt-free evaluation tools for PREREG-XB-20261029 by exact patches (one added option each):
d2_np.py   = d2_fixed_prefix_nll.py (1216fad9...) + --prompt_mode {full,empty}
g2v9_gen_np.py = g2v9_gen.py (14e46600...) + --prompt_mode {full,empty}
prompt_mode=empty renders build_prompt_ids(tok, "") = format instruction only (same as g2v10 --text_drop path)."""
import io


def patch(src_path, out_path, reps):
    s = io.open(src_path, encoding="utf-8").read()
    for old, new in reps:
        assert s.count(old) == 1, (out_path, old[:60], s.count(old))
        s = s.replace(old, new)
    io.open(out_path, "w", encoding="utf-8", newline="\n").write(s)
    print("written", out_path)


patch("../stage2/d2/d2_fixed_prefix_nll.py", "d2_np.py", [
    ("    ap.add_argument('--prefix_mode',choices=['own','empty'],default='own')\n",
     "    ap.add_argument('--prefix_mode',choices=['own','empty'],default='own')\n"
     "    ap.add_argument('--prompt_mode',choices=['full','empty'],default='full',help='empty: problem text removed (format instruction only)')\n"),
    ("pids=build_prompt_ids(tok,records[q]['prompt'])",
     "pids=build_prompt_ids(tok,records[q]['prompt'] if a.prompt_mode=='full' else '')"),
    ("'split':a.split,'prefix_mode':a.prefix_mode,", "'split':a.split,'prefix_mode':a.prefix_mode,'prompt_mode':a.prompt_mode,"),
])
patch("../server_src/tmp/cts_x_stage/g2v9_gen.py", "g2v9_gen_np.py", [
    ('ap.add_argument("--shift", type=int, default=1)',
     'ap.add_argument("--shift", type=int, default=1)\n    ap.add_argument("--prompt_mode", choices=["full", "empty"], default="full", help="empty: problem text removed (format instruction only)")'),
    ('ids = build_prompt_ids(tok, recs[q]["prompt"])', 'ids = build_prompt_ids(tok, recs[q]["prompt"] if a.prompt_mode == "full" else "")'),
])
