#!/usr/bin/env python3
"""Pack the patched Killdozer Simulator build into a custom-obfuscated PCK.

Reads the pristine PCK only to copy header parameters (format version, reserved
bytes, file_base) and uses the original directory manifest (dir_entries.json),
replacing contents from build_game/ and appending new mod files. Output is
verified by decrypting it back with the same format parser.
"""
import os, sys, json, struct, hashlib, argparse
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME_DIR = os.environ.get(
    "KILLDOZER_GAME_DIR",
    os.path.expanduser("~/.local/share/Steam/steamapps/common/KILLDOZER SIMULATOR"),
)
STEAM_PCK = os.path.join(GAME_DIR, "killdozer_simulator.pck")
BACKUP_PCK = os.path.join(ROOT, "backup", "killdozer_simulator.pck.orig")
# Prefer the pristine backup so repacking still works after the mod is installed.
ORIG_PCK = BACKUP_PCK if os.path.exists(BACKUP_PCK) else STEAM_PCK
BUILD_DIR = os.path.join(ROOT, "build_game")
DEFAULT_OUT = os.path.join(ROOT, "dist", "killdozer_simulator.pck")
DEFAULT_MANIFEST = "/tmp/dir_entries.json"

DERIVED_KEY = bytes.fromhex("ea183e08a9b8667d5407345b2475bcf9b2c0611b0a472cf22d7a9782ae676871")
HEADER_XOR_KEYS = [
    0xcd0aceaf, 0x7d93a99a, 0xf3441d61, 0x6b2cd387,
    0x71f95a1c, 0x99b9533f, 0xce361a5c, 0x31d42193,
]
MAGIC = 0xb05b8f50

# New files added by the mod (not present in the original manifest).
NEW_FILES = [
    "res://src/gouranga_cultists.gd",
    "res://assets/sounds/cultist_chant.ogg",
    "res://assets/sounds/kartal.ogg",
    "res://assets/sounds/gouranga.ogg",
]


def aes_cfb_encrypt(key, iv, data):
    enc = Cipher(algorithms.AES(key), modes.CFB(iv)).encryptor()
    return enc.update(data) + enc.finalize()


def aes_cfb_decrypt(key, iv, ct):
    dec = Cipher(algorithms.AES(key), modes.CFB(iv)).decryptor()
    return dec.update(ct) + dec.finalize()


def encrypt_fae(key, pt):
    md5 = hashlib.md5(pt).digest()
    plen = len(pt)
    iv = os.urandom(16)
    pad = (-plen) % 16
    ct = aes_cfb_encrypt(key, iv, pt + b"\x00" * pad)
    return md5 + struct.pack("<Q", plen) + iv + ct


def decrypt_fae(key, blob):
    md5 = blob[0:16]
    plen = struct.unpack_from("<Q", blob, 16)[0]
    iv = blob[24:40]
    pt = aes_cfb_decrypt(key, iv, blob[40:])[:plen]
    if hashlib.md5(pt).digest() != md5:
        raise ValueError("md5 mismatch in encrypted blob")
    return pt


def parse_directory(data):
    assert struct.unpack_from("<I", data, 0)[0] == MAGIC
    fields = [struct.unpack_from("<I", data, 4 + i * 4)[0] ^ HEADER_XOR_KEYS[i] for i in range(5)]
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
        plen = struct.unpack_from("<I", dir_pt, off)[0]; off += 4
        path = dir_pt[off:off + plen].decode("utf-8"); off += plen
        foff, size = struct.unpack_from("<QQ", dir_pt, off); off += 16
        md5 = dir_pt[off:off + 16]; off += 16
        flags = struct.unpack_from("<I", dir_pt, off)[0]; off += 4
        entries.append((path, foff, size, flags, md5))
    assert off == len(dir_pt)
    return fields, file_base, entries, dir_pt


def build_directory_plain(entries):
    out = bytearray()
    for path, foff, size, flags, md5 in entries:
        pb = path.encode("utf-8")
        out += struct.pack("<I", len(pb)) + pb
        out += struct.pack("<QQ", foff, size)
        out += md5
        out += struct.pack("<I", flags)
    return bytes(out)


def pack(orig_pck, manifest_path, build_dir, out_path):
    orig = open(orig_pck, "rb").read()
    fields, orig_base, orig_entries, _ = parse_directory(orig)
    orig_header = orig[0:0x100000]
    print(f"Original: fmt={fields[0]} ver={fields[1]}.{fields[2]}.{fields[3]} flags={fields[4]} base={orig_base:#x} count={len(orig_entries)}")

    if manifest_path and os.path.exists(manifest_path):
        m = json.load(open(manifest_path))
        manifest_entries = [(p, off, sz, fl, bytes.fromhex(md)) for p, off, sz, fl, md in m]
        assert len(manifest_entries) == len(orig_entries)
        for a, b in zip(manifest_entries, orig_entries):
            assert a[0] == b[0] and a[2] == b[2] and a[3] == b[3]
        base_entries = manifest_entries
    else:
        base_entries = orig_entries

    paths = [e[0] for e in base_entries]
    for p in NEW_FILES:
        assert p not in paths, f"duplicate new file {p}"

    all_paths = paths + NEW_FILES
    data_chunks = []
    new_entries = []
    cursor = 0
    for path in all_paths:
        rel = path[6:] if path.startswith("res://") else path
        fp = os.path.join(build_dir, rel.lstrip("/"))
        if not os.path.isfile(fp):
            raise FileNotFoundError(fp)
        content = open(fp, "rb").read()
        blob = encrypt_fae(DERIVED_KEY, content)
        md5 = hashlib.md5(content).digest()
        new_entries.append((path, cursor, len(content), 1, md5))
        data_chunks.append(blob)
        cursor += len(blob)
    total_data = cursor

    dir_plain = build_directory_plain(new_entries)
    dir_blob = encrypt_fae(DERIVED_KEY, dir_plain)

    file_base = len(orig_header)  # 0x100000
    assert 0x64 + len(dir_blob) <= file_base, "directory blob exceeds file_base"
    header = bytearray(orig_header)
    struct.pack_into("<I", header, 0, MAGIC)
    for i, v in enumerate(fields):
        struct.pack_into("<I", header, 4 + i * 4, v ^ HEADER_XOR_KEYS[i])
    key64 = (HEADER_XOR_KEYS[6] << 32) | HEADER_XOR_KEYS[5]
    struct.pack_into("<Q", header, 0x18, file_base ^ key64)
    struct.pack_into("<I", header, 0x60, len(new_entries) ^ HEADER_XOR_KEYS[7])
    header[0x64:0x64 + len(dir_blob)] = dir_blob
    # Zero anything between directory blob and file data.
    header[0x64 + len(dir_blob):] = b"\x00" * (file_base - 0x64 - len(dir_blob))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(header)
        for c in data_chunks:
            f.write(c)
    size = file_base + total_data
    print(f"Packed {len(new_entries)} files ({len(NEW_FILES)} added) -> {out_path} ({size} bytes, data={total_data})")
    verify(out_path, new_entries, build_dir)


def verify(pck_path, expected_entries, build_dir):
    data = open(pck_path, "rb").read()
    fields, file_base, entries, _ = parse_directory(data)
    assert len(entries) == len(expected_entries), (len(entries), len(expected_entries))
    changed = 0
    for (ep, eoff, esz, efl, emd5), (ap, aoff, asz, aflags, amd5) in zip(expected_entries, entries):
        assert ap == ep and asz == esz and aflags == efl and amd5 == emd5
        rel = ap[6:] if ap.startswith("res://") else ap
        fp = os.path.join(build_dir, rel.lstrip("/"))
        src = open(fp, "rb").read()
        stored_len = 40 + ((esz + 15) // 16) * 16 if efl & 1 else esz
        blob = data[file_base + aoff:file_base + aoff + stored_len]
        assert len(blob) == stored_len, f"truncated {ap}"
        pt = decrypt_fae(DERIVED_KEY, blob) if efl & 1 else blob
        assert pt == src, f"verify content mismatch {ap}"
        changed += 1
    print(f"Verified {changed} entries (all decrypt and match build_game), header flags={fields[4]}, file_base={file_base:#x}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig", default=ORIG_PCK)
    ap.add_argument("--manifest", default=DEFAULT_MANIFEST)
    ap.add_argument("--build", default=BUILD_DIR)
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args()
    pack(a.orig, a.manifest, a.build, a.out)


if __name__ == "__main__":
    main()
