#!/usr/bin/env python3
"""Build the distributable Gouranga cultist sideload mod package.

Outputs:
  dist/gouranga-cultists-mod/
    overlay.kdp
    libkdmod_preload.so
    run.sh
    README.md
    source/gouranga_cultists.gd
    source/kdmod_preload.c
  dist/gouranga-cultists-mod-linux-x86_64.tar.gz
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import build_overlay  # noqa: E402

ROOT = os.path.dirname(HERE)
MOD = os.path.join(ROOT, "mod")
DIST = os.path.join(ROOT, "dist")
PKG = os.path.join(DIST, "gouranga-cultists-mod")
TARBALL = os.path.join(DIST, "gouranga-cultists-mod-linux-x86_64.tar.gz")
LOADER_SRC = os.path.join(MOD, "loader", "kdmod_preload.c")
LOADER_OUT = os.path.join(PKG, "libkdmod_preload.so")
LAUNCHER_SRC = os.path.join(MOD, "launcher", "run.sh")
README_SRC = os.path.join(MOD, "launcher", "PACKAGE_README.md")


def md5_file(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    if os.path.isdir(PKG):
        shutil.rmtree(PKG)
    os.makedirs(PKG, exist_ok=True)

    info = build_overlay.build_overlay(
        build_overlay.ORIG_PCK, build_overlay.BUILD_DIR, os.path.join(PKG, "overlay.kdp")
    )

    print("[package] compiling preload loader...")
    subprocess.run(
        ["gcc", "-shared", "-fPIC", "-O2", "-Wall", "-Wextra", LOADER_SRC, "-o", LOADER_OUT, "-ldl"],
        check=True,
    )
    os.chmod(LOADER_OUT, 0o755)

    shutil.copy2(LAUNCHER_SRC, os.path.join(PKG, "run.sh"))
    os.chmod(os.path.join(PKG, "run.sh"), 0o755)
    shutil.copy2(README_SRC, os.path.join(PKG, "README.md"))

    src_dir = os.path.join(PKG, "source")
    os.makedirs(src_dir, exist_ok=True)
    shutil.copy2(os.path.join(MOD, "src", "gouranga_cultists.gd"), os.path.join(src_dir, "gouranga_cultists.gd"))
    shutil.copy2(LOADER_SRC, os.path.join(src_dir, "kdmod_preload.c"))

    with tarfile.open(TARBALL, "w:gz") as tf:
        tf.add(PKG, arcname="gouranga-cultists-mod", recursive=True)

    print("[package] contents:")
    for name in sorted(os.listdir(PKG)):
        p = os.path.join(PKG, name)
        if os.path.isfile(p):
            print(f"  {name:24s} {os.path.getsize(p):>10d} bytes  md5={md5_file(p)}")
    print(f"[package] tarball: {TARBALL} ({os.path.getsize(TARBALL)} bytes, md5={md5_file(TARBALL)})")
    print(f"[package] overlay crc32={info['orig_crc32']:08x} pack_id={info['pack_id']:016x} entries={info['total_entries']}")


if __name__ == "__main__":
    main()
