# OpenWrt a YuanLey YS100-0008MS (RTL9303)

Wniosek: **OpenWrt wspiera ten SoC**, a urządzenia o praktycznie identycznej
konstrukcji są już obsługiwane. Nasz model nie ma własnego profilu, ale dodanie
go to głównie nowy DTS + wpis w profilu.

Źródła (stan `main`, sprawdzone 2026-12-08):
- <https://github.com/openwrt/openwrt/tree/main/target/linux/realtek>
- `target/linux/realtek/rtl930x/target.mk`
- `target/linux/realtek/image/rtl930x.mk`
- `target/linux/realtek/dts/rtl9303_vimin_vm-s100-0800ms.dts`
- `target/linux/realtek/dts/rtl9303_sirivision_sr-st3808f.dts`
- OpenWrt wiki / forum / Table of Hardware

## 1. Target i podtarget

| Element | Wartość |
|---|---|
| Target | `realtek` |
| Podtarget | **`rtl930x`** (jest też `rtl930x_nand`) |
| `ARCH` | `mips` |
| `CPU_TYPE` | `24kc` (w Makefile; sam SoC to 34Kc) |
| Jądro | Linux **6.18** (pliki `config-6.18`, `patches-6.18`, `files-6.18`) |
| `KERNEL_LOADADDR` | **`0x80100000`** (nasz obraz producenta: `0x80000000`) |
| Domyślny kernel | `uImage gzip`; wariant `kernel-lzma` → `lzma | uImage lzma` |

Nasz obraz producenta to ładunek LZMA pod nagłówkiem `0x93000000` — dokładnie
wariant `kernel-lzma` z `UIMAGE_MAGIC := 0x93000000`.

## 2. Obsługiwane urządzenia „bliźniacze" (RTL9303, magic 0x93000000)

| Urządzenie | SOC | UIMAGE_MAGIC | IMAGE_SIZE |
|---|---|---|---|
| **Vimin VM-S100-0800MS** (w ToH: wspierane, 25.12.1) | rtl9303 | `0x93000000` | 13312k |
| Sirivision SR-ST3808F | rtl9303 | `0x93000000` | 13312k |
| Sirivision SR-ST3408F (4× RJ45 + 4× SFP) | rtl9303 | `0x93000000` | 13312k |
| KeepLiNK KP-9000-8XM | rtl9303 | `0x93000000` | 14336k |
| NicGiga S100-0800S-M | rtl9303 | `0x93030000` | 13312k |
| TP-Link TL-ST1008F v2 | rtl9303 | `0x93030000` | 29696k |

Nazwy „**VM-S100-0800MS**" i „**YS100-0008MS**" są niemal identyczne, a oba to
8×10G SFP+ na RTL9303 z 512 MB RAM. To silnie wskazuje na tę samą bazę OEM-ową.

## 3. Budowa sprzętowa wg DTS (Vimin VM-S100-0800MS)

- **RAM:** 512 MiB w dwóch bankach: `0x00000000` (256 MiB) i `0x20000000` (256 MiB)
  — zgodne z `mem=512M` z naszego jądra.
- **Porty:** 8× SFP+ na portach przełącznika **0, 8, 16, 20, 24, 25, 26, 27**
  (SerDes 2–9), port CPU 28 = wewnętrzny 1G (`phy-mode = "internal"`).
- **GPIO:** ekspander **RTL8231** na `mdio_aux` obsługuje obecność modułu
  (`mod-def0`), `los` i `tx-disable` gniazd SFP; EEPROM-y SFP przez I²C.
- **Reset:** przycisk na GPIO0 7.
- **Konsola:** `serial0:115200n8`.

## 4. Układ partycji flash wg DTS OpenWrt

```
0x000000  u-boot       0xe0000   (read-only)
0x0e0000  u-boot-env   0x10000
0x0f0000  u-boot-env2  0x10000   (read-only)
0x100000  jffs         0x100000
0x200000  jffs2        0x100000
0x300000  firmware     0xd00000  (13 MiB, uimage, magic 0x93000000)
```

Razem 16 MiB. `IMAGE_SIZE := 13312k` = 13 MiB partycji `firmware`.

## 5. ⚠️ Ważne zastrzeżenie: nazwy partycji producenta

W naszym firmwarze (jądro MSDK) partycje MTD mają nazwy
`LOADER, BDINFO, SYSINFO, JFFS2 CFG, JFFS2 LOG, RUNTIME` (tablica wbudowana
w U-Boot), a nie `u-boot / jffs / jffs2 / firmware` z DTS OpenWrt. Same nazwy
nie muszą oznaczać różnych offsetów, ale **przed wgraniem trzeba sprawdzić
rzeczywisty układ**:

```text
cat /proc/mtd            # offsety i rozmiary rzeczywistych partycji
printenv                 # albo w U-Boot: zmienne bootcmd, mtdparts, ethaddr
```

Jeśli układ zgadza się z DTS (U-Boot na 0x0, firmware na 0x300000), obraz
OpenWrt dla bliźniaka można wgrać; jeśli nie — najpierw własny DTS, potem flash.

## 6. Jak instaluje się OpenWrt na tej rodzinie

Wg wiki NicGiga S100-0800S-M i PR KeepLiNK:

1. **Backup** oryginalnego firmware (przez Web UI lub `dd` z U-Boota).
2. **RAM-boot** obrazu initramfs przez **TFTP** z U-Boota (próba bez zapisu do flasha).
3. Sprawdzenie, że działa (porty, LED, MAC).
4. Trwała instalacja przez `sysupgrade` (zapis do flasha).
5. MAC pochodzi ze zmiennej U-Boot `ethaddr`; bootloader to **Realtek U-Boot
   (dla KP-9000-8XM: 2011.12)**.

Uwaga z PR KeepLiNK: OpenWrt bierze oba obszary runtime jako jedną partycję
28 MiB, więc **obraz producenta trzymany w Image1 przepada** po pierwszym
uruchomieniu OpenWrt. Backup jest obowiązkowy.

## 7. Co by trzeba zrobić, żeby dodać YS100-0008MS

1. Zweryfikować na żywym urządzeniu `/proc/mtd`, U-Boot env, GPIO (LED, reset, SFP).
2. Skopiować `rtl9303_vimin_vm-s100-0800ms.dts` → `rtl9303_yuanley_ys100-0008ms.dts`,
   dopasować `compatible`, `model`, partycje i mapowanie SFP.
3. Dodać wpis `Device/yuanley_ys100-0008ms` w `rtl930x.mk`
   (`SOC := rtl9303`, `UIMAGE_MAGIC := 0x93000000`, `IMAGE_SIZE := 13312k`,
   `$(Device/kernel-lzma)`).
4. Zbudować i przetestować przez RAM-boot, zanim cokolwiek zostanie zapisane.

## 8. Zgodność z naszą analizą obrazu

| Fakt | Nasz obraz producenta | OpenWrt | Zgoda |
|---|---|---|---|
| SoC | RTL9303 (`GS9303-8`) | rtl9303 | ✔ |
| Architektura | MIPS BE | `ARCH=mips` | ✔ |
| RAM | `mem=512M` | 2×256 MiB | ✔ |
| Magic obrazu jądra | `0x93000000` | `0x93000000` (dla tej rodziny) | ✔ |
| Kompresja jądra | LZMA | `kernel-lzma` | ✔ |
| Konsola | `ttyS0,115200` | `serial0:115200n8` | ✔ |
| Adres ładowania | `0x80000000` | `0x80100000` | ✗ (różny) |
| Nazwy partycji | LOADER/BDINFO/… | u-boot/jffs/firmware | ✗ (do weryfikacji) |
