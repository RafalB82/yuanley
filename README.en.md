# YuanLey YS100-0008MS — firmware analysis of `vmlinux-yuanley-ST3808F-250422EN.bix`

[Polski](README.md) · [English](README.en.md)

This repository contains the firmware, a fully unpacked system image, tools
for unpacking/packing the image, and a script that verifies hard-coded
keys/passwords against the live device.

```
firmware/20250425/   original vendor files (.bix, PDF, Update Log)
analysis/            unpacked image (payload, initramfs, sqfs, certificates)
analysis/unpacked/   output of tools/unpack_bix.py (header + payload + initramfs)
docs/                documentation (PLATFORM.md, SECURITY.md, VERIFICATION.md, OPENWRT.md, COMPARISON.md, OPENWRT-PR.md, BUILD.md)
tools/               unpack_bix.py, pack_bix.py, verify_keys.py
```

## Quick start

```bash
# 1. unpack the image and verify checksums
python3 tools/unpack_bix.py firmware/20250425/vmlinux-yuanley-ST3808F-250422EN.bix analysis/unpacked

# 2. check hard-coded keys against the live switch
python3 tools/verify_keys.py          # defaults to 192.168.100.124

# 3. build your own .bix image
python3 tools/pack_bix.py --from-unpacked analysis/unpacked -o my.bix
```

## Short summary

| Topic | Answer |
|---|---|
| Platform | **Realtek RTL9303-CG** (8×10G L3 managed switch), MIPS-34Kc big-endian 800 MHz, 512 MB RAM, SPI NOR |
| System | Linux **3.18.24**, Realtek **MSDK-4.8.5p1** (build 2536), uClibc 0.9.33, SquashFS + JFFS2 |
| Image format | 64 B header (uImage style, magic `0x93000000`) + LZMA payload |
| Management | Web: Boa 0.94 ("Hydra/0.1.8"), CLI: switch modes `Switch#`/`Switch>` |
| Default passwords | **`admin`/`admin`** (full privileges) and **`user`/`user`** (restricted) — **confirmed on the live device** |
| Password hashing | **Unsalted MD5** (`md5("admin")` = `21232f297a57a5a743894a0e4a801fc3`) |
| SNMP community | Hard-coded, but **only for loopback queries** (`127.0.0.1`) — its own RMON |
| SSH/HTTPS keys | **Generated per device** in `/mnt/ssh/` — not present in the image |
| Image cryptographic signature | **None** — validation is CRC32 only |
| OpenWrt | **Supports this SoC** (`realtek/rtl930x`); twin 8×10G RTL9303 devices already supported → [`docs/OPENWRT.en.md`](docs/OPENWRT.en.md) |

## Important correction of earlier findings

An earlier analysis suggested that `/etc/ssl_key.pem` and `/etc/ssl_cert.pem`
from the image are a "shared TLS key for all devices". **That is not true.**

- The web server uses `/mnt/ssh/ssl_cert.pem` + `/mnt/ssh/ssl_key.pem`
  (confirmed in `bin/boa`).
- The `/etc/ssl_*.pem` files in the image are **not used** by any binary
  (search across all libraries and binaries: zero references).
- The live switch presents a certificate with fingerprint
  `B4:11:07:EA:…` (self-signed, CN="My Name", valid from 2024-11-22),
  while the image contains a completely different one (`45:B6:26:2D:…`,
  valid from 2025-04-22). Both are generated with
  `openssl req -new -x509 -sha256 -days 365 -nodes` and
  `openssl genrsa -out … 1024` — i.e. **per device**, not shared.

## Documentation

- [`docs/PLATFORM.en.md`](docs/PLATFORM.en.md) — platform, image format, flash map, system structure
- [`docs/SECURITY.en.md`](docs/SECURITY.en.md) — list of security findings (image vs. live device)
- [`docs/VERIFICATION.en.md`](docs/VERIFICATION.en.md) — verification results on 192.168.100.124
- [`docs/OPENWRT.en.md`](docs/OPENWRT.en.md) — OpenWrt support for RTL9303 and twin devices
- [`docs/COMPARISON.en.md`](docs/COMPARISON.en.md) — YuanLey vs Vimin VM-S100-0800MS firmware comparison
- [`docs/OPENWRT-PR.en.md`](docs/OPENWRT-PR.en.md) — how to submit a PR and add YuanLey to official OpenWrt
- [`docs/BUILD.en.md`](docs/BUILD.en.md) — building the OpenWrt image for YS100-0008MS (results)

## Ethical notes

Verification is performed only on a device on the owner's LAN
(192.168.100.124) and is limited to reading state and reversible operations
(`configure` → `snmp` / `ip https`). Configuration changes were reverted —
see `docs/VERIFICATION.en.md`.
