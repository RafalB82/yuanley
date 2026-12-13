# Budowanie obrazu OpenWrt dla YuanLey YS100-0008MS

[Polski](BUILD.pl.md) · [English](BUILD.md)

## Środowisko

- Host: zimaboard (Debian, x86_64, 4 rdzenie, 7,5 GB RAM)
- Osobny klon OpenWrt: `/home/rafal/yuanley/openwrt` (branch `yuanley-ys100-0008ms`,
  `git clone --depth 1`, commit `bab613b`), **nie miesza** się z drzewami
  OpenWrt dla BananaPi BPI-R4 w `/home/rafal/OpenWRT`.
- Drzewo OpenWrt jest w `.gitignore` (nie trafia do tego repo).

## Odtworzenie

```bash
tools/build_openwrt.sh --jobs 4
```

Skrypt:
1. kopiuje `openwrt-port/rtl9303_yuanley_ys100-0008ms.dts` do `target/linux/realtek/dts/`,
2. dopisuje profil `Device/yuanley_ys100-0008ms` do `rtl930x.mk`,
3. robi `feeds update/install`,
4. ustawia konfigurację:
   ```
   CONFIG_TARGET_realtek=y
   CONFIG_TARGET_realtek_rtl930x=y
   CONFIG_TARGET_realtek_rtl930x_DEVICE_yuanley_ys100-0008ms=y
   ```
5. `make -j4`.

## Wynik (build z 2026-12-08)

- Wersja: `SNAPSHOT` (`r0-bab613b`), jądro **Linux 6.18.66**
- Arch pakietów: `mips_24kc`
- Target: `realtek/rtl930x`, profil `yuanley_ys100-0008ms`
- `supported_devices`: `yuanley,ys100-0008ms`

Obrazy w `openwrt/bin/targets/realtek/rtl930x/`:

| Plik | Rozmiar | sha256 |
|---|---|---|
| `…-initramfs-kernel.bin` | 5 362 144 B | `97b282cf…8b12` |
| `…-squashfs-sysupgrade.bin` | 5 767 445 B | `7180b852…daec` |

`IMAGE_SIZE` = 13 MiB (`13631488` B), więc oba obrazy się mieszczą.

## Nagłówek zbudowanego uImage (initramfs)

```
magic     : 0x93000000   ← zgodny z firmware producenta
size      : 0x0051d1a0
load_addr : 0x80100000
entry     : 0x80100000
os/arch/type/comp : 05 05 02 03  (Linux / MIPS / kernel / LZMA)
name      : "MIPS OpenWrt Linux-6.18.66"
```

Uwaga: `load_addr`/`entry` = `0x80100000`, podczas gdy stock YuanLey ma
`0x80000000` / `0x80299090`. Bootloader ładuje obraz według nagłówka uImage,
ale to warto potwierdzić na sprzęcie.

## Status

- [x] DTS kompiluje się (brak ostrzeżeń DTS w logu)
- [x] Obrazy zbudowane z poprawnymi sumami
- [ ] **NIE przetestowano na sprzęcie** (192.168.100.124)
- [ ] Do zrobienia: RAM-boot initramfs przez konsolę/U-Boota, test portów/LED/MAC,
      backup stocka, dopiero potem `sysupgrade`
