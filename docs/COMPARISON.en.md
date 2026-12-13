# Firmware comparison: YuanLey YS100-0008MS vs Vimin VM-S100-0800MS

[Polski](COMPARISON.md) · [English](COMPARISON.en.md)

Files (local, not committed — `*.bix` is in `.gitignore`):

```
firmware/20250425/vmlinux-yuanley-ST3808F-250422EN.bix   10 722 876 B  (YuanLey)
VM-S100-0800MS.bix                                      10 720 334 B  (Vimin)
HRRF_F11131_SL-SWTGW3C8F_0104_en.bix                      8 786 408 B  (Sodola, for reference)
```

## 1. Image headers

| Device | magic | date (UTC) | size | load | entry | ver | CRC ok |
|---|---|---|---|---|---|---|---|
| YuanLey YS100-0008MS | `0x93000000` | 2025-04-22 12:02 | 10722812 | `0x80000000` | `0x80299090` | `05 05 02 03` | yes |
| **Vimin VM-S100-0800MS** | `0x93000000` | 2025-04-22 14:02 | 10720270 | `0x80000000` | `0x80299090` | `05 05 02 03` | yes |
| Sodola SL-SWTGW3C8F | `0x83800000` | 2026-01-04 06:43 | 8786344 | `0x80000000` | `0x80334410` | `05 05 02 03` | yes |

YuanLey and Vimin: **identical magic, load and entry (`0x80299090`)** — the same
kernel build. Sodola: different magic and entry.

## 2. System versions

| | YuanLey | Vimin |
|---|---|---|
| `/etc/version` | `Realtek/Switch Version 3.2.0 -- Tue Apr 22 11:54:24 CST 2025` | `Realtek/Switch Version 3.2.0 -- Tue Apr 22 13:54:17 CST 2025` |
| kernel banner | `Linux 3.18.24 … #16 Tue Apr 22 12:02:51 CST 2025` | `Linux 3.18.24 … #20 Tue Apr 22 14:02:44 CST 2025` |

Same version and toolchain, build **2 hours later** (same day, same build
machine: `wushangcong@ubuntu`).

## 3. Rootfs comparison (SquashFS) — 4 files differ

```
bin/boa                        same size, different content
bin/vtysh                      same size, different content
lib/libsal.so.0.0              same size, different content
home/web/images/logo/logo.png  6011 B (YuanLey) vs 4256 B (Vimin)
```

Key difference in `libsal.so`:

```
YuanLey : string "YS100-0008MS"
Vimin   : string "VM-S100-0800MS"
```

So the difference is the **model name and logo** (branding); the rest of the
rootfs is bit-for-bit identical — **including the entire web UI**
(`/home/web/html`, `js`, `css`). This literally explains the observation that
the interface looks identical.

## 4. Kernel modules comparison (modsqfs) — 1 file differs

```
extra/ski.ko   same size; difference only in the build string:
               "#15 Tue Apr 22 11:53:53 CST 2025"  (YuanLey)
               "#19 Tue Apr 22 13:53:46 CST 2025"  (Vimin)
```

`board_conf.ko` (board model table, bootloader AES key) is **identical**.

## 5. Conclusion

YuanLey YS100-0008MS and Vimin VM-S100-0800MS are **the same OEM product**:
the same platform (RTL9303, 512 MiB RAM, 16 MiB SPI NOR), the same MSDK
software built the same day, differing only in branding (name in `libsal`, PNG
logo). This confirms the earlier reasoning in `docs/OPENWRT.en.md` §10 and
justifies using the Vimin profile (`vimin_vm-s100-0800ms`) as the starting point
for the OpenWrt port to YS100-0008MS.

## 6. Note on Sodola

`HRRF_F11131_SL-SWTGW3C8F_0104_en.bix` has magic `0x83800000` and a different
`entry`, so `tools/unpack_bix.py` (written for YuanLey) will report `ERROR` on
the magic check, even though the CRC sums match. The LZMA payload unpacks
correctly.
