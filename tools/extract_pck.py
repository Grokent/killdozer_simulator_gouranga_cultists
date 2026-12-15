#!/usr/bin/env python3
"""Extract Killdozer Simulator .pck (custom-obfuscated Godot 4.3 PCK format v2)."""
import os, sys, struct, hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

GAME_DIR = os.environ.get(
    "KILLDOZER_GAME_DIR",
    os.path.expanduser("~/.local/share/Steam/steamapps/common/KILLDOZER SIMULATOR"),
)
PCK_PATH = os.path.join(GAME_DIR, "killdozer_simulator.pck")
BIN_PATH = os.path.join(GAME_DIR, "killdozer_simulator.x86_64")
OUT_DIR = (
    sys.argv[1]
    if len(sys.argv) > 1
    else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "extracted_game")
)

# Derived AES-256 key (from 74d6b0 key derivation in killdozer_simulator.x86_64)
DERIVED_KEY = bytes.fromhex("ea183e08a9b8667d5407345b2475bcf9b2c0611b0a472cf22d7a9782ae676871")
HEADER_XOR_KEYS = [
    0xcd0aceaf, 0x7d93a99a, 0xf3441d61, 0x6b2cd387,
    0x71f95a1c, 0x99b9533f, 0xce361a5c, 0x31d42193,
]

def aes_cfb_decrypt(key, iv, ct, plen):
    dec = Cipher(algorithms.AES(key), modes.CFB(iv)).decryptor()
    pt = dec.update(ct) + dec.finalize()
    return pt[:plen]

def decrypt_file_access_encrypted(key, blob):
    if len(blob) < 40:
        raise ValueError("blob too short")
    md5_expected = blob[0:16]
    plen = struct.unpack_from('<Q', blob, 16)[0]
    iv = blob[24:40]
    ct = blob[40:]
    pt = aes_cfb_decrypt(key, iv, ct, plen)
    if hashlib.md5(pt).digest() != md5_expected:
        raise ValueError(f"md5 mismatch: {hashlib.md5(pt).hexdigest()} != {md5_expected.hex()}")
    return pt

def main():
    data = open(PCK_PATH, 'rb').read()
    magic = struct.unpack_from('<I', data, 0)[0]
    assert magic == 0xb05b8f50, f"unexpected magic {magic:#x}"
    fields = [struct.unpack_from('<I', data, 4 + i*4)[0] ^ HEADER_XOR_KEYS[i] for i in range(5)]
    fmt_ver, ver_major, ver_minor, ver_patch, flags = fields
    f64 = struct.unpack_from('<Q', data, 0x18)[0]
    key64 = (HEADER_XOR_KEYS[6] << 32) | HEADER_XOR_KEYS[5]
    file_base = f64 ^ key64
    file_count = struct.unpack_from('<I', data, 0x60)[0] ^ HEADER_XOR_KEYS[7]
    print(f"PCK magic ok: fmt={fmt_ver} ver={ver_major}.{ver_minor}.{ver_patch} flags={flags} file_base={file_base:#x} file_count={file_count}")
    assert flags & 1, "expected encrypted directory"

    # encrypted directory blob starts right after file_count (0x64)
    dir_start = 0x64
    dir_md5 = data[dir_start:dir_start+16]
    dir_len = struct.unpack_from('<Q', data, dir_start+16)[0]
    dir_iv = data[dir_start+24:dir_start+40]
    dir_ct_len = ((dir_len + 15) // 16) * 16
    dir_blob = data[dir_start:dir_start + 40 + dir_ct_len]
    dir_pt = decrypt_file_access_encrypted(DERIVED_KEY, dir_blob)
    print(f"Directory decrypted: {len(dir_pt)} bytes, md5={dir_md5.hex()}")

    entries = []
    off = 0
    for i in range(file_count):
        path_len = struct.unpack_from('<I', dir_pt, off)[0]; off += 4
        path = dir_pt[off:off+path_len].decode('utf-8'); off += path_len
        file_off, size = struct.unpack_from('<QQ', dir_pt, off); off += 16
        md5 = dir_pt[off:off+16]; off += 16
        eflags = struct.unpack_from('<I', dir_pt, off)[0]; off += 4
        entries.append((path, file_off, size, eflags, md5))
    assert off == len(dir_pt), f"dir parse mismatch: {off} != {len(dir_pt)}"

    os.makedirs(OUT_DIR, exist_ok=True)
    total_written = 0
    for idx, (path, file_off, size, eflags, md5) in enumerate(entries):
        abs_off = file_base + file_off
        # stored size: 40-byte header + padded plaintext size if encrypted (flags & 1)
        if eflags & 1:
            stored_len = 40 + ((size + 15) // 16) * 16
            blob = data[abs_off:abs_off + stored_len]
            try:
                content = decrypt_file_access_encrypted(DERIVED_KEY, blob)
            except Exception as e:
                print(f"[{idx}] FAILED {path}: {e}")
                continue
        else:
            stored_len = size
            content = data[abs_off:abs_off + size]
        assert len(content) == size, f"size mismatch for {path}: {len(content)} vs {size}"
        if hashlib.md5(content).digest() != md5:
            print(f"[{idx}] dir md5 mismatch for {path}")
        rel = path
        if rel.startswith("res://"):
            rel = rel[6:]
        out_path = os.path.join(OUT_DIR, rel.lstrip("/"))
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, 'wb') as f:
            f.write(content)
        total_written += len(content)
        if idx < 5:
            print(f"  {path} ({size} bytes) head={content[:16]!r}")
    print(f"Extracted {len(entries)} files, {total_written} bytes to {OUT_DIR}")

if __name__ == "__main__":
    main()
