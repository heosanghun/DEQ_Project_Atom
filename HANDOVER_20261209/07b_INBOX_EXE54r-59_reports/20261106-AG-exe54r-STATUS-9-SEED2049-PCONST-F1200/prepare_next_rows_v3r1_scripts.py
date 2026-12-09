#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prepare Seed 2050 row6_R_P_const and Seed 2047 row1_pure runner scripts calling codex_grade_local_exe54r_v3_r1.py + diffs (CC f6b827e §2.4)."""
from __future__ import annotations

import difflib
from pathlib import Path

INBOX = Path(r"D:\AI\CTS_file\INBOX")
S9_DIR = INBOX / "20261106-AG-exe54r-STATUS-9-SEED2049-PCONST-F1200"
S10_DIR = INBOX / "20261106-AG-exe54r-STATUS-10-SEED2050-PCONST-F1200"
S11_DIR = INBOX / "20261106-AG-exe54r-STATUS-11-ROW1-PURE-F1200"


def make_runner_text(seed: int, row_name: str, header_desc: str) -> str:
    src = (S9_DIR / "run_and_grade_seed2049_pconst_f1200_r1.py").read_text(encoding="utf-8")
    out = src.replace(
        '"""Run and grade EXE-54R Stage C auxiliary row 2: Seed 2049 row6_R_P_const on F_ids.json (1,200 items, RTX 4090)."""',
        f'"""{header_desc}"""',
    )
    out = out.replace(
        '    status7c_dir = inbox_root / "20261106-AG-exe54r-STATUS-7C-WATCHER-NUL-AND-GRADER-PIN-FIX"',
        '    status8b_dir = inbox_root / "20261106-AG-exe54r-STATUS-8B-GRADER-V3-REGRESSION"',
    )
    out = out.replace(
        '    grader_py = pkg_dir / "codex_grade_local_exe54r_v2.py"\n'
        '    if not grader_py.exists():\n'
        '        shutil.copy2(status7c_dir / "codex_grade_local_exe54r_v2.py", grader_py)',
        '    grader_py = pkg_dir / "codex_grade_local_exe54r_v3_r1.py"\n'
        '    if not grader_py.exists():\n'
        '        shutil.copy2(status8b_dir / "codex_grade_local_exe54r_v3_r1.py", grader_py)',
    )
    out = out.replace(
        '    seed = 2049\n    row_name = "row6_R_P_const"',
        f'    seed = {seed}\n    row_name = "{row_name}"',
    )
    out = out.replace(
        "    # Step 2: Grade with locked grader via codex_grade_local_exe54r_v2.py\n"
        '    grade_spec_p = pkg_dir / f"grade_spec_{row_name}_seed{seed}_{run_id}_v2.json"\n'
        '    grade_out_p = pkg_dir / f"grade_out_{row_name}_seed{seed}_{run_id}_v2.json"\n'
        '    grade_log_p = pkg_dir / f"grade_seed{seed}_{row_name}_{run_id}_v2.log"\n'
        '    grade_prov_p = pkg_dir / f"grade_provenance_seed{seed}_{row_name}_{run_id}_v2.json"',
        "    # Step 2: Grade with locked grader via codex_grade_local_exe54r_v3_r1.py\n"
        '    grade_spec_p = pkg_dir / f"grade_spec_{row_name}_seed{seed}_{run_id}_v3_r1.json"\n'
        '    grade_out_p = pkg_dir / f"grade_out_{row_name}_seed{seed}_{run_id}_v3_r1.json"\n'
        '    grade_timeouts_p = Path(str(grade_out_p) + ".timeouts.json")\n'
        '    grade_log_p = pkg_dir / f"grade_seed{seed}_{row_name}_{run_id}_v3_r1.log"\n'
        '    grade_prov_p = pkg_dir / f"grade_provenance_seed{seed}_{row_name}_{run_id}_v3_r1.json"',
    )
    out = out.replace(
        '        "grade_out_file": grade_out_p.name if grade_out_p.exists() else None,\n'
        '        "grade_out_sha256": sha256_file(grade_out_p) if grade_out_p.exists() else None,\n'
        '        "grade_log_file": grade_log_p.name,\n'
        '        "grade_log_sha256": sha256_file(grade_log_p),\n'
        '    }',
        '        "grade_out_file": grade_out_p.name if grade_out_p.exists() else None,\n'
        '        "grade_out_sha256": sha256_file(grade_out_p) if grade_out_p.exists() else None,\n'
        '        "grade_timeouts_sidecar_file": grade_timeouts_p.name if grade_timeouts_p.exists() else None,\n'
        '        "grade_timeouts_sidecar_sha256": sha256_file(grade_timeouts_p) if grade_timeouts_p.exists() else None,\n'
        '        "grade_log_file": grade_log_p.name,\n'
        '        "grade_log_sha256": sha256_file(grade_log_p),\n'
        '    }',
    )
    return out


def main() -> None:
    S10_DIR.mkdir(parents=True, exist_ok=True)
    S11_DIR.mkdir(parents=True, exist_ok=True)

    s9_lines = (S9_DIR / "run_and_grade_seed2049_pconst_f1200_r1.py").read_text(encoding="utf-8").splitlines(keepends=True)

    # Seed 2050 row6_R_P_const
    s10_py = S10_DIR / "run_and_grade_seed2050_pconst_f1200_r1_v3r1.py"
    s10_diff = S10_DIR / "seed2049_to_seed2050_v3r1.diff"
    s10_txt = make_runner_text(
        2050,
        "row6_R_P_const",
        "Run and grade EXE-54R Stage C auxiliary row 3: Seed 2050 row6_R_P_const on F_ids.json (1,200 items, RTX 4090, v3_r1 grader).",
    )
    if not s10_py.exists():
        s10_py.write_text(s10_txt, encoding="utf-8", newline="\n")
    if not s10_diff.exists():
        s10_diff.write_text(
            "".join(
                difflib.unified_diff(
                    s9_lines,
                    s10_txt.splitlines(keepends=True),
                    fromfile="run_and_grade_seed2049_pconst_f1200_r1.py",
                    tofile="run_and_grade_seed2050_pconst_f1200_r1_v3r1.py",
                )
            ),
            encoding="utf-8",
            newline="\n",
        )

    # Seed 2047 row1_pure
    s11_py = S11_DIR / "run_and_grade_row1_pure_seed2047_f1200_r1_v3r1.py"
    s11_diff = S11_DIR / "seed2049_to_row1_pure_v3r1.diff"
    s11_txt = make_runner_text(
        2047,
        "row1_pure",
        "Run and grade EXE-54R Stage C auxiliary row 4: Seed 2047 row1_pure on F_ids.json (1,200 items, RTX 4090, v3_r1 grader).",
    )
    if not s11_py.exists():
        s11_py.write_text(s11_txt, encoding="utf-8", newline="\n")
    if not s11_diff.exists():
        s11_diff.write_text(
            "".join(
                difflib.unified_diff(
                    s9_lines,
                    s11_txt.splitlines(keepends=True),
                    fromfile="run_and_grade_seed2049_pconst_f1200_r1.py",
                    tofile="run_and_grade_row1_pure_seed2047_f1200_r1_v3r1.py",
                )
            ),
            encoding="utf-8",
            newline="\n",
        )

    print("Prepared:", s10_py.name, s10_diff.name, s11_py.name, s11_diff.name)


if __name__ == "__main__":
    main()
