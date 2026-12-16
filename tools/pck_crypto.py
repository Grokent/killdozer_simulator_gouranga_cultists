#!/usr/bin/env python3
"""Minimal PCK crypto helpers for reading and writing Killdozer overlays."""
from __future__ import annotations

import hashlib
import os
import struct

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

try:
    from cryptography.hazmat.decrepit.ciphers.modes import CFB
except ImportError:  # cryptography < 43
    from cryptography.hazmat.primitives.ciphers.modes import CFB

DERIVED_KEY = bytes.fromhex(
    "ea183e08a9b8667d5407345b2475bcf9b2c0611b0a472cf22d7a9782ae676871"
)
HEADER_XOR_KEYS = [
    0xcd0aceaf, 0x7d93a99a, 0xf3441d61, 0x6b2cd387,
    0x71f95a1c, 0x99b9533f, 0xce361a5c, 0x31d42193,
]
MAGIC = 0xb05b8f50


def aes_cfb_encrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    enc = Cipher(algorithms.AES(key), CFB(iv)).encryptor()
    return enc.update(data) + enc.finalize()


def aes_cfb_decrypt(key: bytes, iv: bytes, ct: bytes) -> bytes:
    dec = Cipher(algorithms.AES(key), CFB(iv)).decryptor()
    return dec.update(ct) + dec.finalize()


def encrypt_fae(key: bytes, pt: bytes) -> bytes:
    md5 = hashlib.md5(pt).digest()
    plen = len(pt)
    iv = os.urandom(16)
    pad = (-plen) % 16
    ct = aes_cfb_encrypt(key, iv, pt + b"\x00" * pad)
    return md5 + struct.pack("<Q", plen) + iv + ct


def decrypt_fae(key: bytes, blob: bytes) -> bytes:
    md5 = blob[0:16]
    plen = struct.unpack_from("<Q", blob, 16)[0]
    iv = blob[24:40]
    pt = aes_cfb_decrypt(key, iv, blob[40:])[:plen]
    if hashlib.md5(pt).digest() != md5:
        raise ValueError("md5 mismatch in encrypted blob")
    return pt


def parse_directory(data: bytes):
    assert struct.unpack_from("<I", data, 0)[0] == MAGIC
    fields = [
        struct.unpack_from("<I", data, 4 + i * 4)[0] ^ HEADER_XOR_KEYS[i]
        for i in range(5)
    ]
    f64 = struct.unpack_from("<Q", data, 0x18)[0]
    file_base = f64 ^ ((HEADER_XOR_KEYS[6] << 32) | HEADER_XOR_KEYS[5])
    file_count = struct.unpack_from("<I", data, 0x60)[0] ^ HEADER_XOR_KEYS[7]
    dir_start = 0x64
    dir_len = struct.unpack_from("<Q", data, dir_start + 16)[0]
    dir_ct_len = ((dir_len + 15) // 16) * 16
    dir_blob = data[dir_start:dir_start + 40 + dir_ct_len]
    dir_pt = decrypt_fae(DERIVED_KEY, dir_blob)
    entries = []
    off = 0
    for _ in range(file_count):
        plen = struct.unpack_from("<I", dir_pt, off)[0]
        off += 4
        path = dir_pt[off:off + plen].decode("utf-8")
        off += plen
        foff, size = struct.unpack_from("<QQ", dir_pt, off)
        off += 16
        md5 = dir_pt[off:off + 16]
        off += 16
        flags = struct.unpack_from("<I", dir_pt, off)[0]
        off += 4
        entries.append((path, foff, size, flags, md5))
    assert off == len(dir_pt)
    return fields, file_base, entries, dir_pt


def build_directory_plain(entries) -> bytes:
    out = bytearray()
    for path, foff, size, flags, md5 in entries:
        pb = path.encode("utf-8")
        out += struct.pack("<I", len(pb)) + pb
        out += struct.pack("<QQ", foff, size)
        out += md5
        out += struct.pack("<I", flags)
    return bytes(out)
