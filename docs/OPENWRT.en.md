# OpenWrt and YuanLey YS100-0008MS (RTL9303)

[Polski](OPENWRT.md) · [English](OPENWRT.en.md)

Conclusion: **OpenWrt supports this SoC**, and devices of practically identical
construction are already supported. Our model has no profile of its own, but
adding one is mainly a new DTS + a profile entry.

Sources (`main` state, checked 2026-12-08):
- <https://github.com/openwrt/openwrt/tree/main/target/linux/realtek>
- `target/linux/realtek/rtl930x/target.mk`
- `target/linux/realtek/image/rtl930x.mk`
- `target/linux/realtek/dts/rtl9303_vimin_vm-s100-0800ms.dts`
- `target/linux/realtek/dts/rtl9303_sirivision_sr-st3808f.dts`
- OpenWrt wiki / forum / Table of Hardware

## 1. Target and sub-target

| Element | Value |
|---|---|
| Target | `realtek` |
| Sub-target | **`rtl930x`** (there is also `rtl930x_nand`) |
| `ARCH` | `mips` |
| `CPU_TYPE` | `24kc` (in the Makefile; the SoC itself is 34Kc) |
| Kernel | Linux **6.18** (`config-6.18`, `patches-6.18`, `files-6.18`) |
| `KERNEL_LOADADDR` | **`0x80100000`** (our vendor image: `0x80000000`) |
| Default kernel | `uImage gzip`; `kernel-lzma` variant → `lzma | uImage lzma` |

Our vendor image is an LZMA payload under a `0x93000000` header — exactly the
`kernel-lzma` variant with `UIMAGE_MAGIC := 0x93000000`.

## 2. Supported "twin" devices (RTL9303, magic 0x93000000)

| Device | SOC | UIMAGE_MAGIC | IMAGE_SIZE |
|---|---|---|---|
| **Vimin VM-S100-0800MS** (in ToH: supported, 25.12.1) | rtl9303 | `0x93000000` | 13312k |
| Sirivision SR-ST3808F | rtl9303 | `0x93000000` | 13312k |
| Sirivision SR-ST3408F (4× RJ45 + 4× SFP) | rtl9303 | `0x93000000` | 13312k |
| KeepLiNK KP-9000-8XM | rtl9303 | `0x93000000` | 14336k |
| NicGiga S100-0800S-M | rtl9303 | `0x93030000` | 13312k |
| TP-Link TL-ST1008F v2 | rtl9303 | `0x93030000` | 29696k |

The names "**VM-S100-0800MS**" and "**YS100-0008MS**" are almost identical, and
both are 8×10G SFP+ on RTL9303 with 512 MB RAM. This strongly suggests the same
OEM base.

## 3. Hardware layout per DTS (Vimin VM-S100-0800MS)

- **RAM:** 512 MiB in two banks: `0x00000000` (256 MiB) and `0x20000000` (256 MiB)
  — consistent with `mem=512M` from our kernel.
- **Ports:** 8× SFP+ on switch ports **0, 8, 16, 20, 24, 25, 26, 27**
  (SerDes 2–9), CPU port 28 = internal 1G (`phy-mode = "internal"`).
- **GPIO:** an **RTL8231** expander on `mdio_aux` handles SFP module presence
  (`mod-def0`), `los` and `tx-disable`; SFP EEPROMs over I²C.
- **Reset:** button on GPIO0 7.
- **Console:** `serial0:115200n8`.

## 4. Flash partition layout per OpenWrt DTS

```
0x000000  u-boot       0xe0000   (read-only)
0x0e0000  u-boot-env   0x10000
0x0f0000  u-boot-env2  0x10000   (read-only)
0x100000  jffs         0x100000
0x200000  jffs2        0x100000
0x300000  firmware     0xd00000  (13 MiB, uimage, magic 0x93000000)
```

16 MiB in total. `IMAGE_SIZE := 13312k` = 13 MiB of the `firmware` partition.

## 5. ⚠️ Important caveat: vendor partition names

In our firmware (MSDK kernel) the MTD partitions are named
`LOADER, BDINFO, SYSINFO, JFFS2 CFG, JFFS2 LOG, RUNTIME` (table built into
U-Boot), not `u-boot / jffs / jffs2 / firmware` as in the OpenWrt DTS. The names
alone need not mean different offsets, but **the actual layout must be checked
before flashing**:

```text
cat /proc/mtd            # offsets and sizes of the actual partitions
printenv                 # or in U-Boot: bootcmd, mtdparts, ethaddr
```

If the layout matches the DTS (U-Boot at 0x0, firmware at 0x300000), the
OpenWrt image for a twin device can be flashed; if not — a custom DTS first,
then flash.

## 6. How OpenWrt is installed on this family

Per the NicGiga S100-0800S-M wiki and the KeepLiNK PR:

1. **Back up** the original firmware (via the Web UI or `dd` from U-Boot).
2. **RAM-boot** the initramfs image via **TFTP** from U-Boot (no write to flash).
3. Check that it works (ports, LEDs, MAC).
4. Permanent installation via `sysupgrade` (write to flash).
5. The MAC comes from the U-Boot variable `ethaddr`; the bootloader is **Realtek
   U-Boot (for the KP-9000-8XM: 2011.12)**.

Note from the KeepLiNK PR: OpenWrt treats both runtime areas as a single 28 MiB
partition, so **the vendor image kept in Image1 is lost** on the first OpenWrt
boot. A backup is mandatory.

## 7. What would be needed to add YS100-0008MS

1. Verify on the live device: `/proc/mtd`, U-Boot env, GPIO (LED, reset, SFP).
2. Copy `rtl9303_vimin_vm-s100-0800ms.dts` → `rtl9303_yuanley_ys100-0008ms.dts`,
   adjust `compatible`, `model`, partitions and SFP mapping.
3. Add a `Device/yuanley_ys100-0008ms` entry in `rtl930x.mk`
   (`SOC := rtl9303`, `UIMAGE_MAGIC := 0x93000000`, `IMAGE_SIZE := 13312k`,
   `$(Device/kernel-lzma)`).
4. Build and test via RAM-boot before anything is written.

## 8. Agreement with our image analysis

| Fact | Our vendor image | OpenWrt | Match |
|---|---|---|---|
| SoC | RTL9303 (`GS9303-8`) | rtl9303 | ✔ |
| Architecture | MIPS BE | `ARCH=mips` | ✔ |
| RAM | `mem=512M` | 2×256 MiB | ✔ |
| Kernel image magic | `0x93000000` | `0x93000000` (for this family) | ✔ |
| Kernel compression | LZMA | `kernel-lzma` | ✔ |
| Console | `ttyS0,115200` | `serial0:115200n8` | ✔ |
| Load address | `0x80000000` | `0x80100000` | ✗ (differs) |
| Partition names | LOADER/BDINFO/… | u-boot/jffs/firmware | ✗ (to verify) |

## 9. Sodola SL-SWTGW3C8F repo (Necrosiak) — supplementary information

<https://github.com/Necrosiak/openwrt-sodola-sl-swtgw3c8f>
(local clone: `/tmp/opencode/sodola`, 1.2 MB)

This is a community OpenWrt build (not official) for the **Sodola SL-SWTGW3C8F**:
RTL9303, 8× SFP+, **128 MiB RAM**, **16 MiB SPI flash**. It contains its own
board profile, a LuCI theme and SFP driver fixes.

### Profile (patches/sodola.patch)
```make
define Device/sodola_sl-swtgw3c8f
  SOC := rtl9303
  UIMAGE_MAGIC := 0x83800000      # note: different from our 0x93000000
  DEVICE_PACKAGES := rtl826x-firmware
  IMAGE_SIZE := 12288k
  $(Device/kernel-lzma)
```
The Sodola DTS includes `rtl9303_horaco_zx-swtgw2c8f.dtsi` (Horaco
ZX-SWTGW2C8F, also present in OpenWrt main).

### ★ Most important: partition layout matching our vendor firmware

`rtl9303_horaco_zx-swtgw2c8f.dtsi` defines the partitions:

| Offset | Size | OpenWrt label | Vendor label |
|---|---|---|---|
| `0x000000` | `0xe0000` | `loader` | **LOADER** |
| `0x0e0000` | `0x10000` | `bdinfo` | **BDINFO** |
| `0x0f0000` | `0x10000` | `sysinfo` | **SYSINFO** |
| `0x100000` | `0x100000` | `jffs2-cfg` | **JFFS2 CFG** |
| `0x200000` | `0x100000` | `jffs2-log` | **JFFS2 LOG** |
| `0x300000` | `0xc00000` | `firmware` (stock: **runtime**) | **RUNTIME** |
| `0xf00000` | `0x100000` | `oeminfo` | OEMINFO |

Our MSDK kernel contains exactly the strings
`LOADER, BDINFO, SYSINFO, JFFS2 CFG, JFFS2 LOG, RUNTIME` (MTD table built into
U-Boot) — **identical names and order**. This is strong evidence that YuanLey
uses the same Realtek U-Boot and the same flash architecture (16 MiB,
firmware from `0x300000`).

Note: `oeminfo` did not appear in our kernel (the table had 6 entries), but it
may exist in the U-Boot itself. To be checked via `/proc/mtd`.

### Differences between "twins" (confirming that the SoC alone is not enough)
| Model | RAM | Flash | Image magic |
|---|---|---|---|
| Horaco ZX-SWTGW2C8F / Sodola SL-SWTGW3C8F | 128 MiB | 16 MiB | `0x83800000` |
| Vimin VM-S100-0800MS / Sirivision SR-ST3808F | 512 MiB | 16 MiB | `0x93000000` |
| **YuanLey YS100-0008MS (ours)** | **512 MiB** (`mem=512M`) | ? (to check) | **`0x93000000`** |

In terms of RAM and magic, our unit is closer to Vimin/Sirivision, while its
partition names match Horaco/Sodola.

### Noteworthy SFP fixes in the Sodola repo
- `mdio-smbus.c`: RollBall timeout extended from 10 to 49 iterations of 20 ms
  (10G-T/RTL8261BE SFP modules take 340–360 ms).
- `sfp.c` + `realtek_main.c`: support for "self-managed" SFP modules
  (e.g. QINIYEK BJ-SFP-10G-T), skipping PHY reset/configuration.
- RollBall diagnostics (PMA/PCS/AN/VEND2, model/version) in the logs.
- `rtl826x-firmware` and `kmod-phy-realtek` in the profile.

### Installation recommendations from that repo
1. Back up **your own** partitions: loader, BDINFO, SYSINFO, config,
   firmware, OEMINFO.
2. Never overwrite the loader or the identity partitions (BDINFO/SYSINFO/OEMINFO).
3. Never flash a whole flash dump from another device (MAC, calibration,
   identifiers).
4. **RAM-boot initramfs** first, then `sysupgrade`.
5. Do not use `-F` (forcing an incompatible image).

## 10. Which "twin" is our unit? (reasoning)

User observation: **Vimin VM-S100-0800MS looks identical from the outside to
YuanLey YS100-0008MS** — the same front layout, ports and LEDs. That is typical
rebranding of the same OEM board.

Evidence from our firmware compared with the OpenWrt DTS:

| Feature | Our YuanLey | Vimin VM-S100-0800MS | Horaco/Sodola |
|---|---|---|---|
| SoC | RTL9303 | RTL9303 | RTL9303 |
| RAM | 512 MiB (`mem=512M`) | 512 MiB (2×256) | 128 MiB |
| Kernel image magic | `0x93000000` | `0x93000000` | `0x83800000` |
| MTD partition count | **6** | **6** | 7 |
| `OEMINFO` | **absent** | **absent** | present |
| Firmware partition | ? | `0xd00000` (13 MiB) | `0xc00000` (12 MiB) |
| Enclosure/port layout | identical (visually) | identical (visually) | different |

Conclusion: our unit is **closest to the Vimin VM-S100-0800MS** (and through it
Sirivision SR-ST3808F), i.e. to the variant already supported in OpenWrt
(25.12.1). The most likely flash layout is 16 MiB with a 13 MiB firmware
partition at `0x300000`.

This is strong evidence, but **not proof** — before flashing anything, confirm
on the live device:

```text
cat /proc/mtd      # actual offsets/sizes
printenv           # (U-Boot) ethaddr, bootcmd, mtdparts
```

Safest path: RAM-boot the initramfs image for Vimin/Sirivision, check
ports/LEDs/MAC, and only then write permanently (`sysupgrade`).
