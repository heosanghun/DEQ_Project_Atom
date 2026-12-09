#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild and verify the CTS hand-over set from the GitHub Release assets.

Usage (run in the folder that holds the downloaded assets):

    python join_and_verify.py            # rebuild into ./CTS_handover_20261209 and verify every file
    python join_and_verify.py --check    # verify only, writes nothing (no extra disk space)

Needs Python 3.8+, standard library only. Disk space for a rebuild: about 41 GB.
"""
import hashlib
import os
import re
import sys
import tarfile
import zipfile

HERE = os.getcwd()
OUT = os.path.join(HERE, "CTS_handover_20261209")
BUF = 16 * 2**20
RAW = {  # joined file -> folder inside the set
    "m1_final_frozen.pt": "01_m1_final_frozen",
    "enc31_a.pt": "03_enc31_zstar31",
    "zstar31_a.pt": "03_enc31_zstar31",
    "latents_C1.pt": "04_latents_C1",
}
TAR = "06_cts_step3_local_rest.tar"
ZIPS = ["CTS_handover_A_small_02_05_07a_08.zip",
        "CTS_handover_B1_07b_EXE54r-59_reports.zip",
        "CTS_handover_B2_07b_EXE54r-59_reports.zip"]


def lp(path):
    """Long-path form on Windows."""
    path = os.path.abspath(path)
    if os.name == "nt" and not path.startswith("\\\\?\\"):
        return "\\\\?\\" + path
    return path


def parts_of(base):
    if os.path.exists(os.path.join(HERE, base)):
        return [base]
    found = sorted(f for f in os.listdir(HERE) if re.fullmatch(re.escape(base) + r"\.part\d\d", f))
    if not found:
        raise SystemExit("missing asset: %s (or %s.partNN)" % (base, base))
    nums = [int(f[-2:]) for f in found]
    if nums != list(range(1, len(nums) + 1)):
        raise SystemExit("missing part of %s: have %s" % (base, nums))
    return found


class Chain:
    """Read several part files as one stream."""
    def __init__(self, names):
        self.names = list(names)
        self.f = None

    def read(self, n=-1):
        out = b""
        while n < 0 or len(out) < n:
            if self.f is None:
                if not self.names:
                    break
                self.f = open(os.path.join(HERE, self.names.pop(0)), "rb")
            b = self.f.read(BUF if n < 0 else n - len(out))
            if not b:
                self.f.close()
                self.f = None
                continue
            out += b
        return out


def sink(rel, stream, write, got):
    """Hash a stream; optionally write it under OUT. rel uses forward slashes."""
    if rel.startswith("/") or ".." in rel.split("/"):
        raise SystemExit("unsafe path in archive: " + rel)
    h = hashlib.sha256()
    f = None
    if write:
        dst = lp(os.path.join(OUT, *rel.split("/")))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        f = open(dst, "wb")
    try:
        while True:
            b = stream.read(BUF)
            if not b:
                break
            h.update(b)
            if f:
                f.write(b)
    finally:
        if f:
            f.close()
    got[rel] = h.hexdigest()


def main():
    write = "--check" not in sys.argv[1:]
    if write and os.path.exists(OUT):
        raise SystemExit("output folder already exists, not overwriting: " + OUT)

    # 1. every downloaded asset against PARTS_SHA256SUMS.txt
    bad = 0
    with open(os.path.join(HERE, "PARTS_SHA256SUMS.txt"), encoding="utf-8") as fh:
        plist = [l.rstrip("\n").split("  ", 1) for l in fh if l.strip()]
    for sha, name in plist:
        p = os.path.join(HERE, name)
        if not os.path.exists(p):
            print("MISSING asset", name)
            bad += 1
            continue
        h = hashlib.sha256()
        with open(p, "rb") as f:
            while True:
                b = f.read(BUF)
                if not b:
                    break
                h.update(b)
        if h.hexdigest() != sha:
            print("BAD asset", name)
            bad += 1
    print("assets checked: %d, problems: %d" % (len(plist), bad))
    if bad:
        raise SystemExit("download the listed assets again, then rerun")

    # 2. rebuild (or stream) every file of the set
    got = {}
    for base, folder in RAW.items():
        sink(folder + "/" + base, Chain(parts_of(base)), write, got)
        print("ok", base, flush=True)
    with tarfile.open(fileobj=Chain(parts_of(TAR)), mode="r|") as tf:
        n = 0
        for m in tf:
            if not m.isfile():
                continue
            sink(m.name, tf.extractfile(m), write, got)
            n += 1
    print("ok", TAR, n, "files", flush=True)
    for z in ZIPS:
        with zipfile.ZipFile(os.path.join(HERE, z)) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                if info.filename in ("SHA256SUMS.txt", "00_README.md"):
                    if write:
                        with zf.open(info) as s, open(lp(os.path.join(OUT, info.filename)), "wb") as o:
                            o.write(s.read())
                    continue
                with zf.open(info) as s:
                    sink(info.filename, s, write, got)
        print("ok", z, flush=True)

    # 3. compare with SHA256SUMS.txt (the list made on the source PC)
    want = {}
    with open(os.path.join(HERE, "SHA256SUMS.txt"), encoding="utf-8") as fh:
        for l in fh:
            if l.strip():
                sha, rel = l.rstrip("\n").split("  ", 1)
                want[rel] = sha
    missing = [r for r in want if r not in got]
    wrong = [r for r in want if r in got and got[r] != want[r]]
    extra = [r for r in got if r not in want]
    print("files expected: %d, rebuilt: %d, missing: %d, mismatched: %d, unexpected: %d"
          % (len(want), len(got), len(missing), len(wrong), len(extra)))
    for r in (missing + wrong + extra)[:20]:
        print("  problem:", r)
    if missing or wrong or extra:
        raise SystemExit(1)
    print("ALL OK" + ("" if write else " (check only, nothing written)"))


if __name__ == "__main__":
    main()
