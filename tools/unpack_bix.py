#!/usr/bin/env python3
"""
Rozpakuj obraz firmware YuanLey YS100-0008MS (.bix) do plików analitycznych.

Kontener .bix = nagłówek 64 B + ładunek LZMA.

Nagłówek (wielki endian, 8 × uint32):
    [0x00] magic         = 0x93000000 (wariant Realtek, nie 0x27051956 jak w uImage)
    [0x04] hdr_crc       = raw_crc32(nagłówek z tym polem wyzerowanym)
    [0x08] timestamp     = uniksowy czas budowy
    [0x0C] size          = rozmiar ładunku (bez nagłówka)
    [0x10] load_addr     = 0x80000000 (bazowy adres MIPS)
    [0x14] entry_addr    = punkt wejścia jądra
    [0x18] payload_crc   = raw_crc32(ładunek)
    [0x1C] os/arch/type/comp = 05 05 02 03 (Linux/MIPS/kernel/LZMA)
    [0x20] name[32]      = nazwa obrazu

raw_crc32 = CRC-32 z init=0 i bez final XOR (odmienne od standardowego CRC-32).

Użycie:
    python3 unpack_bix.py firmware.bix [katalog_wyjściowy]
"""

import hashlib
import lzma
import struct
import sys
import zlib
from pathlib import Path

MAGIC = 0x93000000
HEADER_SIZE = 64


def raw_crc32(data: bytes) -> int:
    """CRC-32 z init=0, bez final XOR — tak jak liczy sprzęt MSDK."""
    return zlib.crc32(data, 0) & 0xFFFFFFFF


def parse_header(hdr: bytes) -> dict:
    (magic, hdr_crc, ts, size, load, entry, pay_crc, ver) = struct.unpack(">8I", hdr[:32])
    return {
        "magic": magic,
        "hdr_crc": hdr_crc,
        "timestamp": ts,
        "size": size,
        "load_addr": load,
        "entry_addr": entry,
        "payload_crc": pay_crc,
        "os_arch_type_comp": hdr[28:32],
        "name": hdr[32:64].split(b"\0")[0].decode("latin1"),
    }


def verify(hdr: bytes, payload: bytes) -> dict:
    """Sprawdźsumy obrazu; zwraca dict z wynikami."""
    h = parse_header(hdr)
    h2 = bytearray(hdr)
    h2[4:8] = b"\0\0\0\0"
    return {
        "hdr": h,
        "magic_ok": h["magic"] == MAGIC,
        "hdr_crc_ok": h["hdr_crc"] == raw_crc32(bytes(h2)),
        "size_ok": h["size"] == len(payload),
        "payload_crc_ok": h["payload_crc"] == raw_crc32(payload),
    }


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2

    src = Path(sys.argv[1])
    outdir = Path(sys.argv[2]) if len(sys.argv) > 2 else src.parent / (src.stem + ".unpacked")

    data = src.read_bytes()
    if len(data) < HEADER_SIZE:
        print(f"ERR: plik za krótki ({len(data)} B)")
        return 1

    hdr, payload = data[:HEADER_SIZE], data[HEADER_SIZE:]
    res = verify(hdr, payload)

    print(f"plik      : {src}  ({len(data)} B)")
    print(f"md5       : {hashlib.md5(data).hexdigest()}")
    print(f"sha256    : {hashlib.sha256(data).hexdigest()}")
    h = res["hdr"]
    print()
    print("nagłówek:")
    print(f"  magic            : {h['magic']:#010x}  {'OK' if res['magic_ok'] else 'BŁĄD'}")
    print(f"  hdr_crc          : {h['hdr_crc']:#010x}  {'OK' if res['hdr_crc_ok'] else 'BŁĄD'}")
    print(f"  timestamp        : {h['timestamp']} (unix)")
    print(f"  size             : {h['size']}  {'OK' if res['size_ok'] else 'BŁĄD'}")
    print(f"  load_addr        : {h['load_addr']:#010x}")
    print(f"  entry_addr       : {h['entry_addr']:#010x}")
    print(f"  payload_crc      : {h['payload_crc']:#010x}  {'OK' if res['payload_crc_ok'] else 'BŁĄD'}")
    print(f"  os/arch/type/comp: {h['os_arch_type_comp'].hex(' ')}")
    print(f"  name             : {h['name']!r}")

    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "header.bin").write_bytes(hdr)

    try:
        raw = lzma.decompress(payload, format=lzma.FORMAT_ALONE)
    except lzma.LZMAError as exc:
        print(f"\nERR: nie udało się rozpakować LZMA: {exc}")
        return 1

    (outdir / "payload.bin").write_bytes(raw)
    print()
    print(f"rozpakowano: {len(raw)} B -> {outdir/'payload.bin'}")

    # initramfs bywa osadzony jako gzip w ładunku — wytnij go, jeśli jest.
    # Szukamy magic gzip szybkim find() (C-speed); kandydatów sprawdzamy
    # dekompresją zlib i sygnaturą cpio "newc" (070701).
    import zlib

    pos = 0
    attempts = 0
    while attempts < 64:
        cand = raw.find(b"\x1f\x8b\x08", pos)
        if cand == -1:
            break
        pos = cand + 1
        attempts += 1
        try:
            dobj = zlib.decompressobj(31)
            blob = dobj.decompress(raw[cand:])
        except zlib.error:
            continue
        if blob[:6] == b"070701":  # cpio "newc"
            (outdir / "initramfs.cpio").write_bytes(blob)
            print(f"initramfs   : {len(blob)} B @offset {cand:#x} -> {outdir/'initramfs.cpio'}")
            break

    print()
    print("Status weryfikacji:",
          "WSZYSTKO OK" if all(res[k] for k in ("magic_ok", "hdr_crc_ok", "size_ok", "payload_crc_ok")) else "BŁĄD")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
