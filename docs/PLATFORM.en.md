# Platform and firmware image format

[Polski](PLATFORM.md) · [English](PLATFORM.en.md)

## 1. Hardware identification

| Element | Value | Source |
|---|---|---|
| Model | YuanLey YS100-0008MS | `get.cgi?cmd=home_login` → `"title":"YS100-0008MS"` |
| SoC | **Realtek RTL9303-CG** ("Longan" family, `MODEL_NAME_INFO` = `0x93030001`) — Layer3 Managed 8×10G switch | `RTL9303` + `GS9303-8` in `board_conf.ko`; 160 Gbps capacity |
| CPU | MIPS **34Kc** (one core, two VPE0/VPE1 threads), big-endian, up to 800 MHz | `mips-linux-gnu-objdump` → `ELF 32-bit MSB, MIPS32 rel2`; svanheule.net |
| RAM | 512 MB (DDR3 controller supports up to 1 GB) | `console=ttyS0,115200 mem=512M` |
| Flash | SPI NOR (NOR/SFGI3), MTD partitions | `RTK_NORSFG3`, `RTK_SPI_FLASH_MIO` in the kernel |
| System | Linux **3.18.24** | banner in `bix_payload.bin` @ `0x2a5084` |
| Toolchain | **Realtek MSDK-4.8.5p1** (build 2536), gcc 4.8.5 | kernel banner |
| libc | uClibc 0.9.33 | `lib/libuClibc-0.9.33.so` |
| Rootfs | SquashFS 4.0 (xz) | `sqfs_full.img` → `Squashfs filesystem … xz compressed` |
| Configuration | JFFS2 on `/dev/mtdblock3` | `etc/rc`: `mount -t jffs2 … /dev/mtdblock3` |
| Management | Boa 0.94 (server "Hydra/0.1.8"), CLI (`/bin/cli`) | `Server: Hydra/0.1.8`, `bin/boa` |
| OpenSSH | 6.2 | SSH banner from the live device |

## 2. `.bix` file format

Realtek MSDK container — 64 B uImage-style header + LZMA payload.

```
+0x00  magic          = 0x93000000   (uImage uses 0x27051956 — here the Realtek variant)
+0x04  hdr_crc        = raw_crc32(header with this field zeroed)
+0x08  timestamp      = unix time (big-endian)
+0x0C  size           = payload size (without header)
+0x10  load_addr      = 0x80000000   (MIPS base address)
+0x14  entry_addr     = 0x80299090   (kernel entry point)
+0x18  payload_crc    = raw_crc32(payload)
+0x1C  os/arch/type/comp = 05 05 02 03 = Linux / MIPS / kernel / LZMA
+0x20  name[32]       = zero bytes
+0x40  payload        = LZMA stream (props=0x5d, dict=64 MB, unknown size)
```

`raw_crc32` = CRC-32 with `init=0` and **no** final XOR (this is not the standard CRC-32).
The image uses **big** endian for all numeric fields.

Verification of `vmlinux-yuanley-ST3808F-250422EN.bix`:

```
magic            : 0x93000000  OK
hdr_crc          : 0xcae4de5b  OK
timestamp        : 1745323378 = 2025-04-22 12:02:58 UTC
size             : 10722812    OK  (file length − 64)
payload_crc      : 0xef7ba44a  OK
os/arch/type/comp: 05 05 02 03
```

The header's agreement with the timestamp confirms that **the file corresponds
exactly to the firmware running on the device** (see `VERIFICATION.en.md`).

## 3. Payload structure

```
payload.bin (13 115 832 B)
├── 0x000000 … 0x2a5084   MIPS kernel code (vmlinux, .text/.rodata/.data sections)
│                          banner "Linux version 3.18.24 … #16 Tue Apr 22 12:02:51 CST 2025"
├── 0x2a5084 …            kernel .rodata / .data
└── 0x39ac28 …            gzip → cpio "newc" (initramfs, 11 771 904 B)
    ├── bin/*, lib/*, etc/*, usr/*   base layer (overlay)
    ├── sqfs.img   (6 537 216 B)   the actual SquashFS rootfs
    │   └── home/web/  GUI (Boa) + CGI, ~50 HTML/JS files
    ├── modsqfs.img (1 441 792 B)   kernel modules
    │   └── kernel/…/rtdrv.ko, rtk.ko, rtcore.ko, board_conf.ko, custom.ko,
    │       ski.ko, defdb.ko, ksi.ko, net.ko, osal.ko + 20× l2g_*.ko
    └── init, dev/*, var/*, proc, sys, sbin, mnt
```

`etc/rc` mounts:
- `/sqfs.img` → `/sqfs` (loop), `/modsqfs.img` → `/modsqfs` (loop)
- `/dev/mtdblock3` → JFFS2 (configuration)

## 4. Flash partitions (from the kernel)

Names from `mtd_inodefs` in the kernel: `LOADER`, `BDINFO`, `SYSINFO`,
`JFFS2 CFG`, `JFFS2 LOG`, `RUNTIME` (+ `rootfs`). Numbering `/dev/mtdchar0..13`,
`/dev/mtdblock0..13`.

| Partition | Role |
|---|---|
| `LOADER` | bootloader (u-boot-like) — **outside the .bix image** |
| `BDINFO` | **board model ID** — the configuration selection lives here |
| `SYSINFO` | system information |
| `JFFS2 CFG` | configuration (`/dev/mtdblock3` here) |
| `JFFS2 LOG` | logs |
| `RUNTIME` | runtime data (firmware partition) |
| `rootfs` | file system |

Offsets (from the DTS of a twin device in OpenWrt; to be confirmed on our unit
via `cat /proc/mtd`):

```text
0x000000 LOADER     0xe0000    (= u-boot)
0x0e0000 BDINFO     0x10000    (= u-boot-env)
0x0f0000 SYSINFO    0x10000    (= u-boot-env2)
0x100000 JFFS2 CFG  0x100000   (= jffs)
0x200000 JFFS2 LOG  0x100000   (= jffs2)
0x300000 RUNTIME    0xd00000   (firmware; the .bix image goes here)  ← Vimin variant
```

Note: the Horaco/Sodola variant has `RUNTIME` only 12 MiB (`0xc00000`) plus a
separate `OEMINFO` 1 MiB at `0xf00000`. Our kernel lists **6** partitions and
**does not contain** `OEMINFO`, so it matches the Vimin/Sirivision variant
(13 MiB firmware, `IMAGE_SIZE 13312k`), not Horaco.

## 5. Model ID and board table

`board_conf.ko` contains a table of 15 supported boards (entry = 320 B):
`GS9300-28`, `GS9300-20` ×2, `GS9303-8` ×6, `GS9303-5`, `GS9302C-12`,
`GS9302C-20`, `GS9303-26` ×2, `GS9303-18`, `GS9303-10`, `GS9300-28` (×2).

The Model ID is a pointer to a name in `.rodata` (`0x008de827`…`0x008de844`).

**The model ID is not part of the `.bix` image.** It is read from flash
(`BDINFO`) by `sys_boardModel_init`, which compares it with the table and
selects the configuration (ports, PHY, LEDs, SerDes).

Consequence: **the same firmware image supports many models** — the image is
shared across the whole RTL930x family, and the actual board configuration
comes from flash.

## 6. Firmware update path

```
Web UI → Tools → Firmware Update → Loader Mode
  → HTTP Firmware Upload  (/cgi-bin/httpupload.cgi)
  → saved to /tmp/tmp_vmlinux.bix
  → sal_sys_fwImageCrc32_check()  → "IMGHDR_CRC" / "Copy1..3: Illegal software format"
  → sal_sys_fwImage_write()       → write to partition
```

Validation = **CRC32 only**. **No cryptographic signature** (RSA/ECDSA), no MAC.
Anyone with HTTP access can upload any image with correct sums — including an
image from another vendor, as long as it passes the compatibility check in the
bootloader.

## 7. Requirements when flashing an image from another platform

| Condition | Consequence if missing |
|---|---|
| Identical container format (64 B header + LZMA, magic `0x93000000`) | rejected: "Illegal software format" |
| Identical SoC (RTL930x, MIPS BE) and module ABI (`l2g_*.ko`, `rtdrv.ko`) | kernel won't load the modules → switch doesn't work |
| Flash compatibility (size, partitions) | wrong addresses → flash corruption |
| `BDINFO` compatibility (model ID) | board configuration comes from the old flash → wrong ports/LEDs |

**Practical conclusions:** an image from another vendor on **the same Realtek
RTL930x SoC** (e.g. another OEM on RTL9303) is technically flashable — the
container is identical. An image from **another SoC family** (Marvell 88E6xxx,
Broadcom, Realtek RTL83xx) is useless: different format, different ABI,
different bootloader.

**OpenWrt supports this SoC** (target `realtek`, sub-target `rtl930x`, kernel
6.18) and already supports twin 8×10G devices on RTL9303 (e.g. Vimin
VM-S100-0800MS, Sirivision SR-ST3808F, KeepLiNK KP-9000-8XM) with magic
`0x93000000`. Details, partition layout and how to add your own profile:
[`OPENWRT.en.md`](OPENWRT.en.md).

## 8. Tools

```bash
python3 tools/unpack_bix.py <file.bix> [directory]   # unpack + verify CRC
python3 tools/pack_bix.py <payload.bin> -o out.bix  # build image
```

`unpack_bix.py` checks the magic, `hdr_crc`, `size` and `payload_crc`, unpacks
the LZMA payload and — if found — the embedded initramfs (gzip → cpio).

## 9. RTL93xx SoC reference data (added 2026-12-08)

Source: <https://svanheule.net/switches/rtl93xx> (Linux support for Realtek
switches project). The page warns that the information comes from the SDK and
from testing, so it may contain errors. Below only data that agrees with our
image.

### RTL930x ("Longan") — common features
- one **MIPS 34Kc core with two threads** (VPE0/VPE1), up to **800 MHz**
- **1.5 MB** packet buffer
- codename "Longan"; RTL931x is "Mango" (two MIPS 1004Kc/InterAptiv cores @1 GHz, 2 MB buffer)

### RTL9303
| Model | MODEL_NAME_INFO | Ports | Throughput |
|---|---|---|---|
| **9303** | **`0x93030001`** | **8× 10G** | **160 Gb/s** |

Interestingly, the `0x93…` prefix in the RTL930x `MODEL_NAME_INFO` corresponds
to the magic `0x93000000` of our `.bix` image — it is the RTL930x family in the
header.

### RTL9303 SerDes mapping (from code, per svanheule)
| SerDes | Switch ports | MII | Note |
|---|---|---|---|
| 0–1 | x | QSGMII? | no data |
| 2 | 0–7 | XSGMII | 10G, e.g. SFP fiber |
| 3 | 8–15 | XSGMII | |
| 4 | 16–19 | XSGMII | only 4 ports |
| 5 | 20–23 | XSGMII | only 4 ports |
| 6 | 24 | XSGMII | |
| 7 | 25 | XSGMII | |
| 8 | 26 | XSGMII | |
| 9 | 27 | XSGMII | |

(Our kernel shows the `rtk.ko`/`rtdrv.ko` drivers and the board table
`GS9303-8 … RTL9303-8XGE` in `board_conf.ko`.)

### Memory map (RTL930x)
| Bus | Start | End | Function |
|---|---|---|---|
| OCP | `0x0000_0000` | `0x0800_0000` | DDR (kernel RAM; `mem=512M` here) |
| OCP | `0x1400_0000` | `0x17ff_ffff` | QSPI NOR memory-mapped |
| Lexra Peripheral | `0x1800_0000` | `0x1820_0000` | SoC peripheral registers |
| Lexra LX0 | `0x1b00_0000` | `0x1d00_0000` | SwitchCore |
| OCP | `0x1f00_0000` | `0x1f01_0000` | SRAM |
| OCP | `0x1fc0_0000` | `0x1fe0_0000` | CPU Boot ROM / ROM |

The kernel links at `0x80000000` (MIPS KSEG0), hence `load_addr=0x80000000`
and `entry=0x80299090` in the image header.

Selected peripherals (space `0x1800_0000`): UART0 `+0x2000`, UART1 `+0x2100`,
interrupt controller `+0x3000`, Timer0–5 `+0x3200`, GPIO0 `+0x3300`, SPI0 `+0x1200`.

### Pinout (RTL9301, probably identical across the 930x family)
- Console: **RJ45 connector labelled "Console"** (confirmed on the enclosure),
  internally **UART0**, `115200 8N1`, `/dev/ttyS0`
  - SoC pins: **UART0_TXD = B1, UART0_RXD = B2** (RTS = C3, CTS = D4)
  - Typical RJ45 console pinout (Cisco style, **to be verified with a meter**):
    `3 = TX`, `6 = RX`, `4/5 = GND`, `1 = RTS`, `2 = DTR`, `7 = DSR`, `8 = CTS`
  - Note: one must determine whether the RJ45 carries **TTL 3.3 V** or **RS-232**
    (then a USB–RS232 converter is needed) — this depends on a transceiver on
    the PCB and does not follow from the firmware.
  - `inittab` starts a shell on `ttyS0` (`ttyS0::respawn:/bin/sh`) → connecting the
    console gives a root shell without login.
- QSPI NOR: CS0 = E2, CS1 = E1, SCK = H1, SIO0–3 = G2/G1/F2/F1, RSTN = H2
- USB: DM = F4, DP = G4

### Clock tree (summary)
Ref CLK 25 MHz → OCP PLL (450–900 MHz) → CPU (112.5–900 MHz);
MEM PLL (500–1200 MHz) → DDR; SWCore PLL (1.2–1.6 GHz) → Lexra (max 200 MHz),
SPI-NOR/SPI-NAND (max 100 MHz after divider), Switch Core.
