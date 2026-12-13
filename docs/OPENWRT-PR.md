# Dodanie YuanLey YS100-0008MS do oficjalnego OpenWrt (PR)

[Polski](OPENWRT-PR.md) · [English](OPENWRT-PR.en.md)

**Tak, to możliwe.** SoC (RTL9303) i rodzinny port (`realtek/rtl930x`) są już
wspierane, a bliźniacze urządzenie (Vimin VM-S100-0800MS) jest w oficjalnej
liście. Brakuje tylko wpisu dla YuanLey.

Źródła: <https://openwrt.org/submitting-patches>,
`.github/pull_request_template`, `.github/formalities.json`,
`target/linux/realtek/image/rtl930x.mk`, commit `realtek: add support for
Horaco ZX510S-7T1XS` (PR #26090).

---

## 1. Gdzie wysłać

- **GitHub pull request** na `openwrt/openwrt` (tak robiono z Horaco/Zyxel/TP-Link), albo
- list mailowy `openwrt-devel@lists.openwrt.org` (`git send-email`).

Patche do rdzenia i dodające obsługę nowych urządzeń idą do głównego repo.

## 2. Wymagania formalne (DCO + styl)

Z `formalities.json` i wiki:

- **`Signed-off-by:` obowiązkowe** (`git commit -s`), imię i e-mail muszą być
  prawdziwe i zgodne z autorem commita.
- osobny branch dla każdego PR (GitHub robi to sam).
- brak commitów scalających, brak adresów `noreply`.
- **subject** w trybie rozkazującym, z prefiksem architektury, bez kropki na końcu:
  - dobre: `realtek: add support for YuanLey YS100-0008MS`
  - limit: „miękko" 60, „twardo" 80 znaków (wiki: docelowo < 50).
- **body**: akapit po pustej linii, każde wiersz < 75 znaków (formalities: max 100).
- „release notes" wymagane (formalities `require_release_notes`).
- Jeden commit = jedna logiczna zmiana (dodanie urządzenia = DTS + wpis w `rtl930x.mk`).

## 3. Checklista DTS (z wiki)

- [ ] licencja: `// SPDX-License-Identifier: GPL-2.0-or-later`
- [ ] brak `default-state = "off"` w węzłach LED
- [ ] partycja firmware ma `compatible = "openwrt,uimage", "denx,uimage";`
      i `openwrt,ih-magic = <0x93000000>;`
- [ ] LED systemowe w `diag.sh` (jeśli możliwe)
- [ ] generyczne nazwy węzłów (funkcja, nie model)
- [ ] brak `device_type` poza `memory` i `cpu`

## 4. Co musi zawierać commit dodający urządzenie

Według realnych commitów (np. Horaco):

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
 * ... (LED, przycisk reset, konsola, zasilanie)

MAC address
-----------
Jedna MAC w środowisku U-Boot (ethaddr), odczyt przez nvmem.

Installation
------------
Metoda 1 (Web UI producenta, bez konsoli):
1. Zaloguj się do 192.168.100.1 (admin/admin).
2. Zrób backup firmware.
3. Wgraj factory image przez Management -> Firmware -> Manual Upgrade.
4. Po restarcie uruchom sysupgrade.

Metoda 2 (konsola szeregowa 115200 8N1):
1. Zatrzymaj autoboot, ustaw sieć: `rtk network on`
2. `tftpboot 0x84f00000 <initramfs>`
3. `bootm 0x84f00000`
4. `sysupgrade -n <sysupgrade.bin>`

Return to stock
---------------
`sysupgrade -F -n <stock.bin>` (najpierw sprawdzić magic 0x93000000).

Tested on N devices:
 - wszystkie porty SFP+, LED, reset, konsola, overlay persistence,
   LuCI i sysupgrade

Signed-off-by: Imię Nazwisko <email>
```

**Wymagane sekcje:** opis sprzętu, MAC, **instalacja**, **powrót do stocka**,
lista przetestowanych funkcji. Uwaga: bez przetestowanego urządzenia PR
w praktyce nie zostanie przyjęty.

## 5. Warunki, które musimy spełnić dla YuanLey

Mamy fizyczny egzemplarz (192.168.100.124, login `admin`), więc testy są możliwe:

1. **Zweryfikować sprzęt** na żywym urządzeniu:
   `cat /proc/mtd`, `printenv` (U-Boot), GPIO LED/reset, mapowanie SFP+.
2. **Przygotować DTS** (szkic: `openwrt-port/rtl9303_yuanley_ys100-0008ms.dts`,
   bazuje na Vimin).
3. **Dodać profil** w `rtl930x.mk` (szkic: `openwrt-port/rtl930x.mk.fragment`).
4. **Zbudować** obraz (potrzebne środowisko build OpenWrt, np. `ubuntu-vm`).
5. **Przetestować**: najpierw RAM-boot initramfs przez konsolę/U-Boota,
   potem trwały `sysupgrade`.
6. **Backup** wszystkich partycji stocka i udokumentowany powrót.
7. Napisać commit `-s` i otworzyć PR; oznaczyć maintainerów realtek
   (Jonas Jelonek, Markus Stockhausen).
8. (Zalecane) dodać stronę urządzenia w wiki OpenWrt (Table of Hardware).

## 6. Ryzyko

Wgrywanie obcego obrazu bez konsoli szeregowej i backupu grozi „brick". Zawsze:
backup → RAM-boot → test → dopiero zapis. Nie używać `sysupgrade -F`.

## 7. Alternatywa minimalna

Skoro sprzęt jest identyczny z Vimin, można zamiast nowego DTS zgłosić YuanLey
jako wariant urządzenia Vimin (`DEVICE_ALT0_VENDOR/MODEL`). To mniejszy patch,
ale maintainerzy często wolą osobny DTS/profil dla innej marki.

## 8. Pliki lokalne

```
openwrt-port/rtl9303_yuanley_ys100-0008ms.dts   szkic DTS (nieprzetestowany)
openwrt-port/rtl930x.mk.fragment                szkic wpisu profilu
```
