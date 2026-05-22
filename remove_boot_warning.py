#!/usr/bin/env python3
"""
Remove the orange "bootloader unlocked" boot warning on Samsung Exynos devices.

Works on any Samsung Exynos firmware (S21, S22, A-series, Note, etc.) where the BL
firmware ships a `up_param.bin.lz4` inside the BL_*.tar.md5.

Input:  stock BL_*.tar.md5 (from Samsung firmware)
Output: BL_modded.tar.md5  -> flash via Odin to the BL slot only

Replaces these warning JPGs with same-dimension black images:
  - svb_orange.jpg          (orange verified boot state warning)
  - warning_svb.jpg
  - warning.jpg
  - booting_warning.jpg
  - device_unlock.jpg       (shown when unlock state changes)

Knox is still tripped (eFuse hardware), this only hides the cosmetic warning.

Requirements:
  pip install lz4 Pillow

Usage:
  python remove_boot_warning.py BL_G991BXXSJHZC2_..._MULTI_CERT.tar.md5
  -> creates BL_modded.tar.md5 next to the script

DO NOT flash any other slot (AP/CP/CSC). BL slot only.
If your phone bootloops after flash, re-flash the original BL via Odin to recover.

Tested on: SM-G991B (S21 Exynos, firmware HZC2 / Android 15)
"""
import sys, io, os, tarfile, hashlib, lz4.frame
from PIL import Image

WARNINGS = [
    "svb_orange.jpg",
    "warning_svb.jpg",
    "warning.jpg",
    "booting_warning.jpg",
    "device_unlock.jpg",
]


def make_black_jpg(w, h):
    im = Image.new("RGB", (w, h), (0, 0, 0))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=10)
    return buf.getvalue()


def patch_up_param(up_param_bytes: bytes) -> bytes:
    src = tarfile.open(fileobj=io.BytesIO(up_param_bytes), mode="r")
    out = io.BytesIO()
    dst = tarfile.open(fileobj=out, mode="w", format=tarfile.USTAR_FORMAT)

    replacements = {}
    for name in WARNINGS:
        try:
            data = src.extractfile(name).read()
            w, h = Image.open(io.BytesIO(data)).size
            replacements[name] = make_black_jpg(w, h)
            print(f"  patch {name}: {w}x{h}  ({len(data)} -> {len(replacements[name])} bytes)")
        except KeyError:
            print(f"  skip  {name}: not present in this firmware")

    for m in src.getmembers():
        if m.name in replacements:
            new = replacements[m.name]
            info = tarfile.TarInfo(name=m.name)
            info.size = len(new)
            info.mode = m.mode
            info.mtime = m.mtime
            info.uid = m.uid
            info.gid = m.gid
            info.uname = m.uname
            info.gname = m.gname
            dst.addfile(info, io.BytesIO(new))
        else:
            dst.addfile(m, src.extractfile(m))

    dst.close()
    src.close()
    return out.getvalue()


def lz4_samsung(data: bytes) -> bytes:
    # Samsung uses lz4 frame, 1MB max block, block-independent, content-size + content-checksum.
    # Magic: 04 22 4d 18 6c 60 ... (matches stock up_param.bin.lz4)
    return lz4.frame.compress(
        data,
        compression_level=9,
        block_size=lz4.frame.BLOCKSIZE_MAX1MB,
        block_linked=False,
        content_checksum=True,
        store_size=True,
    )


def build_tar_md5(payload_name: str, payload: bytes, out_path: str):
    tar_buf = io.BytesIO()
    with tarfile.open(fileobj=tar_buf, mode="w") as t:
        info = tarfile.TarInfo(name=payload_name)
        info.size = len(payload)
        info.mode = 0o644
        t.addfile(info, io.BytesIO(payload))
    tar_data = tar_buf.getvalue()
    digest = hashlib.md5(tar_data).hexdigest()
    suffix = f"{digest}  {os.path.basename(out_path).removesuffix('.md5')}\n".encode()
    with open(out_path, "wb") as f:
        f.write(tar_data + suffix)
    return digest


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    bl_path = sys.argv[1]
    if not os.path.exists(bl_path):
        sys.exit(f"not found: {bl_path}")

    print(f"reading {bl_path}")
    with tarfile.open(bl_path, "r") as t:
        try:
            up_lz4 = t.extractfile("up_param.bin.lz4").read()
        except KeyError:
            sys.exit("up_param.bin.lz4 not found in BL tar - is this really a Samsung Exynos BL?")

    print(f"  up_param.bin.lz4: {len(up_lz4)} bytes -> decompressing")
    up_param = lz4.frame.decompress(up_lz4)
    print(f"  up_param.bin: {len(up_param)} bytes")

    print("patching warning images:")
    patched = patch_up_param(up_param)
    print(f"  patched up_param.bin: {len(patched)} bytes")

    print("recompressing with Samsung lz4 frame params")
    recompressed = lz4_samsung(patched)
    print(f"  -> {len(recompressed)} bytes (magic: {recompressed[:6].hex()})")

    out = os.path.join(os.path.dirname(os.path.abspath(bl_path)), "BL_modded.tar.md5")
    digest = build_tar_md5("up_param.bin.lz4", recompressed, out)
    print(f"\ndone: {out}")
    print(f"md5 : {digest}")
    print("\nflash via Odin -> BL slot ONLY (leave AP/CP/CSC empty). Reset Odin first.")
    print("if it bricks, re-flash the original BL tar.md5 to recover.")


if __name__ == "__main__":
    main()
