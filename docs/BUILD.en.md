# Building the OpenWrt image for YuanLey YS100-0008MS

[Polski](BUILD.md) · [English](BUILD.en.md)

## Environment

- Host: zimaboard (Debian, x86_64, 4 cores, 7.5 GB RAM)
- Separate OpenWrt clone: `/home/rafal/yuanley/openwrt` (branch `yuanley-ys100-0008ms`,
  `git clone --depth 1`, commit `bab613b`), does **not** mix with the OpenWrt trees
  for BananaPi BPI-R4 in `/home/rafal/OpenWRT`.
- The OpenWrt tree is in `.gitignore` (not part of this repo).

## Reproduction

```bash
tools/build_openwrt.sh --jobs 4
```

The script:
1. copies `openwrt-port/rtl9303_yuanley_ys100-0008ms.dts` into `target/linux/realtek/dts/`,
2. appends the `Device/yuanley_ys100-0008ms` profile to `rtl930x.mk`,
3. runs `feeds update/install`,
4. sets the configuration:
   ```
   CONFIG_TARGET_realtek=y
   CONFIG_TARGET_realtek_rtl930x=y
   CONFIG_TARGET_realtek_rtl930x_DEVICE_yuanley_ys100-0008ms=y
   ```
5. `make -j4`.

## Result (build from 2026-12-08)

- Version: `SNAPSHOT` (`r0-bab613b`), kernel **Linux 6.18.66**
- Package arch: `mips_24kc`
- Target: `realtek/rtl930x`, profile `yuanley_ys100-0008ms`
- `supported_devices`: `yuanley,ys100-0008ms`

Images in `openwrt/bin/targets/realtek/rtl930x/`:

| File | Size | sha256 |
|---|---|---|
| `…-initramfs-kernel.bin` | 5 362 144 B | `97b282cf…8b12` |
| `…-squashfs-sysupgrade.bin` | 5 767 445 B | `7180b852…daec` |

`IMAGE_SIZE` = 13 MiB (`13631488` B), so both images fit.

## Header of the built uImage (initramfs)

```
magic     : 0x93000000   ← matches the vendor firmware
size      : 0x0051d1a0
load_addr : 0x80100000
entry     : 0x80100000
os/arch/type/comp : 05 05 02 03  (Linux / MIPS / kernel / LZMA)
name      : "MIPS OpenWrt Linux-6.18.66"
```

Note: `load_addr`/`entry` = `0x80100000`, while stock YuanLey has
`0x80000000` / `0x80299090`. The bootloader loads the image according to the
uImage header, but this is worth confirming on hardware.

## Status

- [x] DTS compiles (no DTS warnings in the log)
- [x] Images built with correct checksums
- [ ] **NOT tested on hardware** (192.168.100.124)
- [ ] TODO: RAM-boot initramfs via console/U-Boot, test ports/LED/MAC,
      stock backup, only then `sysupgrade`
