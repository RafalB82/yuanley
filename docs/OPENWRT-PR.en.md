# Adding YuanLey YS100-0008MS to official OpenWrt (PR)

[Polski](OPENWRT-PR.md) · [English](OPENWRT-PR.en.md)

**Yes, it is possible.** The SoC (RTL9303) and the family port (`realtek/rtl930x`)
are already supported, and a twin device (Vimin VM-S100-0800MS) is on the
official list. Only the YuanLey entry is missing.

Sources: <https://openwrt.org/submitting-patches>,
`.github/pull_request_template`, `.github/formalities.json`,
`target/linux/realtek/image/rtl930x.mk`, commit `realtek: add support for
Horaco ZX510S-7T1XS` (PR #26090).

---

## 1. Where to send it

- **GitHub pull request** to `openwrt/openwrt` (as done for Horaco/Zyxel/TP-Link), or
- the mailing list `openwrt-devel@lists.openwrt.org` (`git send-email`).

Core patches and patches adding new devices go to the main repository.

## 2. Formal requirements (DCO + style)

From `formalities.json` and the wiki:

- **`Signed-off-by:` is mandatory** (`git commit -s`); the name and e-mail must
  be real and match the commit author.
- a separate branch for each PR (GitHub does this automatically).
- no merge commits, no `noreply` addresses.
- **subject** in imperative mood, with an architecture prefix, no trailing period:
  - good: `realtek: add support for YuanLey YS100-0008MS`
  - limit: "soft" 60, "hard" 80 characters (wiki: aim for < 50).
- **body**: a paragraph after a blank line, each line < 75 characters (formalities: max 100).
- "release notes" required (formalities `require_release_notes`).
- One commit = one logical change (adding a device = DTS + entry in `rtl930x.mk`).

## 3. DTS checklist (from the wiki)

- [ ] license: `// SPDX-License-Identifier: GPL-2.0-or-later`
- [ ] no `default-state = "off"` in LED nodes
- [ ] firmware partition has `compatible = "openwrt,uimage", "denx,uimage";`
      and `openwrt,ih-magic = <0x93000000>;`
- [ ] system LED in `diag.sh` (if possible)
- [ ] generic node names (function, not model)
- [ ] no `device_type` other than `memory` and `cpu`

## 4. What the device-adding commit must contain

Following real commits (e.g. Horaco):

```
realtek: add support for YuanLey YS100-0008MS

Add support for the YuanLey YS100-0008MS, an 8x 10G SFP+ managed
switch based on the Realtek RTL9303.

Hardware
--------
 * SoC: Realtek RTL9303 (MIPS 34Kc, 800 MHz)
 * RAM: 512 MiB DDR3
 * Flash: 16 MiB SPI NOR
 * Ethernet: 8x 10G SFP+
 * ... (LEDs, reset button, console, power)

MAC address
-----------
One MAC in the U-Boot environment (ethaddr), read via nvmem.

Installation
------------
Method 1 (vendor Web UI, no console):
1. Log in to 192.168.100.1 (admin/admin).
2. Back up the firmware.
3. Upload the factory image via Management -> Firmware -> Manual Upgrade.
4. After reboot, run sysupgrade.

Method 2 (serial console 115200 8N1):
1. Stop autoboot, set up the network: `rtk network on`
2. `tftpboot 0x84f00000 <initramfs>`
3. `bootm 0x84f00000`
4. `sysupgrade -n <sysupgrade.bin>`

Return to stock
---------------
`sysupgrade -F -n <stock.bin>` (check the magic 0x93000000 first).

Tested on N devices:
 - all SFP+ ports, LEDs, reset, console, overlay persistence,
   LuCI and sysupgrade

Signed-off-by: First Last <email>
```

**Required sections:** hardware description, MAC, **installation**, **return to
stock**, list of tested features. Note: without a tested device, the PR will in
practice not be accepted.

## 5. What we must do for YuanLey

We have a physical unit (192.168.100.124, login `admin`), so testing is possible:

1. **Verify the hardware** on the live device:
   `cat /proc/mtd`, `printenv` (U-Boot), LED/reset GPIO, SFP+ mapping.
2. **Prepare the DTS** (draft: `openwrt-port/rtl9303_yuanley_ys100-0008ms.dts`,
   based on Vimin).
3. **Add the profile** in `rtl930x.mk` (draft: `openwrt-port/rtl930x.mk.fragment`).
4. **Build** the image (an OpenWrt build environment is needed, e.g. `ubuntu-vm`).
5. **Test**: RAM-boot initramfs via console/U-Boot first, then a permanent
   `sysupgrade`.
6. **Back up** all stock partitions and document the return path.
7. Write a `-s` commit and open the PR; tag the realtek maintainers
   (Jonas Jelonek, Markus Stockhausen).
8. (Recommended) add a device page to the OpenWrt wiki (Table of Hardware).

## 6. Risk

Flashing a foreign image without a serial console and a backup risks "bricking".
Always: backup → RAM-boot → test → only then write. Do not use `sysupgrade -F`.

## 7. Minimal alternative

Since the hardware is identical to Vimin, instead of a new DTS one could submit
YuanLey as a device variant of Vimin (`DEVICE_ALT0_VENDOR/MODEL`). That is a
smaller patch, but maintainers often prefer a separate DTS/profile for another
brand.

## 8. Local files

```
openwrt-port/rtl9303_yuanley_ys100-0008ms.dts   DTS draft (untested)
openwrt-port/rtl930x.mk.fragment                profile entry draft
```
