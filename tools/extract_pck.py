#!/usr/bin/env python3
"""Extract Killdozer Simulator .pck (custom-obfuscated Godot 4.3 PCK format v2)."""
from __future__ import annotations

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pck_crypto as pc  # noqa: E402

def _default_game_dir() -> str:
    env = os.environ.get("KILLDOZER_GAME_DIR")
    if env:
        return os.path.expanduser(env)
    if os.name == "nt":
        candidates = []
        for key in ("ProgramFiles(x86)", "ProgramFiles"):
            base = os.environ.get(key)
            if base:
                candidates.append(
                    os.path.join(base, "Steam", "steamapps", "common", "KILLDOZER SIMULATOR")
                )
        for cand in candidates:
            if os.path.isdir(cand):
                return cand
        if candidates:
            return candidates[0]
        return os.path.join(
            "C:\\Program Files (x86)", "Steam", "steamapps", "common", "KILLDOZER SIMULATOR"
        )
    return os.path.expanduser("~/.local/share/Steam/steamapps/common/KILLDOZER SIMULATOR")


GAME_DIR = _default_game_dir()
PCK_PATH = os.path.join(GAME_DIR, "killdozer_simulator.pck")
DEFAULT_OUT = os.path.join(os.path.dirname(HERE), "extracted_game")


def extract(pck_path: str = PCK_PATH, out_dir: str = DEFAULT_OUT) -> None:
    with open(pck_path, "rb") as f:
        data = f.read()
    fields, file_base, entries, dir_pt = pc.parse_directory(data)
    fmt_ver, ver_major, ver_minor, ver_patch, flags = fields
    print(
        f"PCK magic ok: fmt={fmt_ver} ver={ver_major}.{ver_minor}.{ver_patch} "
        f"flags={flags} file_base={file_base:#x} file_count={len(entries)}"
    )
    if not flags & 1:
        raise SystemExit("expected encrypted directory")
    dir_md5 = data[0x64:0x74]
    print(f"Directory decrypted: {len(dir_pt)} bytes, md5={dir_md5.hex()}")

    os.makedirs(out_dir, exist_ok=True)
    total_written = 0
    for idx, (path, file_off, size, eflags, md5) in enumerate(entries):
        abs_off = file_base + file_off
        if eflags & 1:
            stored_len = 40 + ((size + 15) // 16) * 16
            blob = data[abs_off:abs_off + stored_len]
            try:
                content = pc.decrypt_fae(pc.DERIVED_KEY, blob)
            except Exception as e:
                print(f"[{idx}] FAILED {path}: {e}")
                continue
        else:
            stored_len = size
            content = data[abs_off:abs_off + stored_len]
        assert len(content) == size, f"size mismatch for {path}: {len(content)} vs {size}"
        if hashlib.md5(content).digest() != md5:
            print(f"[{idx}] dir md5 mismatch for {path}")
        rel = path[6:] if path.startswith("res://") else path
        out_path = os.path.join(out_dir, rel.lstrip("/"))
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(content)
        total_written += len(content)
        if idx < 5:
            print(f"  {path} ({size} bytes) head={content[:16]!r}")
    print(f"Extracted {len(entries)} files, {total_written} bytes to {out_dir}")


def main() -> None:
    out_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    extract(PCK_PATH, out_dir)


if __name__ == "__main__":
    main()
