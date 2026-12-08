#!/usr/bin/env python3
"""
Zbuduj plik .bix (obraz firmware) z nagłówka + ładunku LZMA.

Format jest identyczny z tym, który używa YuanLey dla YS100-0008MS:
nagłówek 64 B (wielki endian) + strumień LZMA "alone".

KRYTYCZNE: obraz musi pochodzić z tego samego SoC (Realtek RTL930x, MIPS BE).
Kontrola modelu (model ID w partycji BDINFO flasha) NIE jest częścią tego obrazu —
patrz docs/PLATFORM.md.

Użycie:
    python3 pack_bix.py <payload.bin> -o obraz.bix [--timestamp N] [--name NAME]

    python3 pack_bix.py --from-unpacked katalog/ -o obraz.bix
"""

import argparse
import struct
import sys
import time
import zlib
from pathlib import Path

MAGIC = 0x93000000
HEADER_SIZE = 64
LOAD_ADDR = 0x80000000
ENTRY_ADDR = 0x80299090
# Linux(5) / MIPS(5) / kernel(2) / LZMA(3)
VER_BYTES = bytes([0x05, 0x05, 0x02, 0x03])


def raw_crc32(data: bytes) -> int:
    return zlib.crc32(data, 0) & 0xFFFFFFFF


def build_header(payload: bytes, timestamp: int, name: str) -> bytes:
    hdr = bytearray(HEADER_SIZE)
    struct.pack_into(">I", hdr, 0, MAGIC)
    struct.pack_into(">I", hdr, 8, timestamp)
    struct.pack_into(">I", hdr, 12, len(payload))
    struct.pack_into(">I", hdr, 16, LOAD_ADDR)
    struct.pack_into(">I", hdr, 20, ENTRY_ADDR)
    struct.pack_into(">I", hdr, 24, raw_crc32(payload))
    hdr[28:32] = VER_BYTES
    name_b = name.encode("latin1")[:31]
    hdr[32:32 + len(name_b)] = name_b
    # hdr_crc liczony z polem zerowym
    struct.pack_into(">I", hdr, 4, raw_crc32(bytes(hdr)))
    return bytes(hdr)


def main() -> int:
    ap = argparse.ArgumentParser(description="Zbuduj obraz .bix")
    ap.add_argument("payload", nargs="?", help="plik z ładunkiem (wariant 1)")
    ap.add_argument("--from-unpacked", metavar="DIR",
                    help="katalog z payload.bin + header.bin (wariant 2)")
    ap.add_argument("-o", "--output", required=True, help="plik wyjściowy .bix")
    ap.add_argument("--timestamp", type=int, default=None,
                    help="unix timestamp (domyślnie: teraz)")
    ap.add_argument("--name", default="", help="nazwa obrazu (pole name[32])")
    args = ap.parse_args()

    if args.from_unpacked:
        d = Path(args.from_unpacked)
        payload = (d / "payload.bin").read_bytes()
        name = args.name or "vmlinux-custom"
    elif args.payload:
        payload = Path(args.payload).read_bytes()
        name = args.name or Path(args.payload).stem
    else:
        ap.error("podaj payload albo --from-unpacked")

    ts = args.timestamp if args.timestamp is not None else int(time.time())

    import lzma
    # FORMAT_ALONE: props(1) + dictsize(4) + uncompressed_size(8) + dane
    comp = lzma.compress(payload, format=lzma.FORMAT_ALONE,
                         filters=[{"id": lzma.FILTER_LZMA1, "preset": 6}])

    hdr = build_header(comp, ts, name)
    out = Path(args.output)
    out.write_bytes(hdr + comp)

    print(f"zapisano  : {out}  ({len(hdr) + len(comp)} B)")
    print(f"nagłówek  : {hdr[:32].hex(' ')}")
    print(f"timestamp : {ts}")
    print(f"ładunek  : {len(payload)} B -> LZMA {len(comp)} B")
    print()
    print("UWAGA: obraz zawiera TYLKO kernel+initramfs. Partycje flasha")
    print("(LOADER, BDINFO, SYSINFO, JFFS2 CFG/LOG, RUNTIME) pozostają")
    print("bez zmian — patrz docs/PLATFORM.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
