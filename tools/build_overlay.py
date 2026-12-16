#!/usr/bin/env python3
"""Build the small overlay file (gouranga-cultists.kdp) for the modloader.

The overlay is built entirely from the pristine original PCK and the patched
build_game/ source tree. It contains only encrypted blobs for modified/new
files, a rebuilt encrypted directory, and a 100-byte header prefix. The modloader
combines it with the user's original PCK at launch time.
"""
from __future__ import annotations

import hashlib
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pck_crypto as pp  # noqa: E402

ROOT = os.path.dirname(HERE)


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
STEAM_PCK = os.path.join(GAME_DIR, "killdozer_simulator.pck")
BACKUP_PCK = os.path.join(ROOT, "backup", "killdozer_simulator.pck.orig")
ORIG_PCK = BACKUP_PCK if os.path.exists(BACKUP_PCK) else STEAM_PCK
BUILD_DIR = os.path.join(ROOT, "build_game")

OVERLAY_MAGIC = b"KDGCOVL1"
OVERLAY_VERSION = 1
HEADER_FMT = "<8sIIQIIQQIIQ"
HEADER_SIZE = struct.calcsize(HEADER_FMT)
assert HEADER_SIZE == 64, HEADER_SIZE


def crc32_bytes(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def build_overlay(orig_pck: str = ORIG_PCK, build_dir: str = BUILD_DIR, out_path: str | None = None) -> dict:
    orig = open(orig_pck, "rb").read()
    fields, file_base, orig_entries, _ = pp.parse_directory(orig)
    orig_paths = {e[0] for e in orig_entries}

    # Collect every file in build_game. Extra files (not in the original
    # manifest) are the mod's new files and are appended to the directory.
    build_files: dict[str, str] = {}
    for dp, _dn, fn in os.walk(build_dir):
        for f in fn:
            fp = os.path.join(dp, f)
            rel = os.path.relpath(fp, build_dir).replace(os.sep, "/")
            build_files["res://" + rel] = fp
    missing = [e[0] for e in orig_entries if e[0] not in build_files]
    if missing:
        raise SystemExit(f"[overlay] build tree is missing {len(missing)} original file(s), e.g. {missing[:3]}")

    orig_size = len(orig)
    append_offset = orig_size - file_base
    tail = bytearray()
    changed: list[str] = []
    added: list[str] = []

    def append_blob(content: bytes) -> tuple[int, int, bytes]:
        blob = pp.encrypt_fae(pp.DERIVED_KEY, content)
        off = append_offset + len(tail)
        tail.extend(blob)
        return off, len(content), hashlib.md5(content).digest()

    new_entries = []
    for path, foff, size, flags, md5 in orig_entries:
        fp = build_files[path]
        content = open(fp, "rb").read()
        if len(content) == size and hashlib.md5(content).digest() == md5:
            new_entries.append((path, foff, size, flags, md5))
            continue
        noff, nsize, nmd5 = append_blob(content)
        new_entries.append((path, noff, nsize, 1, nmd5))
        changed.append(path)

    for path in sorted(build_files):
        if path in orig_paths:
            continue
        content = open(build_files[path], "rb").read()
        noff, nsize, nmd5 = append_blob(content)
        new_entries.append((path, noff, nsize, 1, nmd5))
        added.append(path)

    dir_plain = pp.build_directory_plain(new_entries)
    dir_blob = pp.encrypt_fae(pp.DERIVED_KEY, dir_plain)
    if 0x64 + len(dir_blob) > file_base:
        raise SystemExit("[overlay] rebuilt directory does not fit in PCK header region")

    prefix = bytearray(orig[:0x64])
    struct.pack_into("<I", prefix, 0x60, len(new_entries) ^ pp.HEADER_XOR_KEYS[7])
    pack_id = ((crc32_bytes(bytes(dir_blob)) << 32) | crc32_bytes(bytes(tail))) or 1
    orig_crc = crc32_bytes(orig)

    header = struct.pack(
        HEADER_FMT,
        OVERLAY_MAGIC,
        OVERLAY_VERSION,
        len(prefix),
        orig_size,
        orig_crc,
        len(dir_blob),
        file_base,
        append_offset,
        len(tail),
        0,
        pack_id,
    )
    out_data = header + bytes(prefix) + bytes(dir_blob) + bytes(tail)
    if out_path is None:
        out_path = os.path.join(ROOT, "dist", "gouranga-cultists.kdp")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(out_data)

    # Build the merged PCK in memory and verify every entry against build_game.
    merged = (
        bytes(prefix)
        + bytes(dir_blob)
        + b"\x00" * (file_base - len(prefix) - len(dir_blob))
        + orig[file_base:]
        + bytes(tail)
    )
    assert len(merged) == orig_size + len(tail)
    _, mbase, merged_entries, _ = pp.parse_directory(merged)
    assert len(merged_entries) == len(new_entries)
    for (ep, eoff, esz, eflags, emd5), (wpath, _woff, wsz, wflags, wmd5) in zip(merged_entries, new_entries):
        assert ep == wpath and esz == wsz and eflags == wflags and emd5 == wmd5, f"merged entry mismatch for {ep}"
        stored_len = 40 + ((esz + 15) // 16) * 16 if eflags & 1 else esz
        blob = merged[mbase + eoff:mbase + eoff + stored_len]
        assert len(blob) == stored_len
        pt = pp.decrypt_fae(pp.DERIVED_KEY, blob) if eflags & 1 else blob
        expected = open(build_files[ep], "rb").read()
        assert pt == expected, f"merged content mismatch for {ep}"

    print(f"[overlay] wrote {out_path} ({len(out_data)} bytes)")
    print(f"[overlay] original entries={len(orig_entries)} changed={len(changed)} added={len(added)} total={len(new_entries)}")
    for p in changed:
        print(f"[overlay]   changed: {p}")
    for p in added:
        print(f"[overlay]   added:   {p}")
    return {
        "out_path": out_path,
        "orig_size": orig_size,
        "orig_crc32": orig_crc,
        "file_base": file_base,
        "append_offset": append_offset,
        "dir_len": len(dir_blob),
        "tail_len": len(tail),
        "pack_id": pack_id,
        "changed": changed,
        "added": added,
        "total_entries": len(new_entries),
    }


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else None
    orig = sys.argv[2] if len(sys.argv) > 2 else ORIG_PCK
    build = sys.argv[3] if len(sys.argv) > 3 else BUILD_DIR
    build_overlay(orig, build, out)
