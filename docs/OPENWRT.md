# OpenWrt a YuanLey YS100-0008MS (RTL9303)

[Polski](OPENWRT.md) · [English](OPENWRT.en.md)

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

## 9. Repo Sodola SL-SWTGW3C8F (Necrosiak) — informacje uzupełniające

<https://github.com/Necrosiak/openwrt-sodola-sl-swtgw3c8f>
(klon lokalny: `/tmp/opencode/sodola`, 1,2 MB)

To społecznościowy build OpenWrt (nie oficjalny) dla **Sodola SL-SWTGW3C8F**:
RTL9303, 8× SFP+, **128 MiB RAM**, **16 MiB SPI flash**. Zawiera własny profil
płytki, motyw LuCI i poprawki sterowników SFP.

### Profil (patches/sodola.patch)
```make
define Device/sodola_sl-swtgw3c8f
  SOC := rtl9303
  UIMAGE_MAGIC := 0x83800000      # uwaga: inne niż nasze 0x93000000
  DEVICE_PACKAGES := rtl826x-firmware
  IMAGE_SIZE := 12288k
  $(Device/kernel-lzma)
```
DTS Sodoli dołącza `rtl9303_horaco_zx-swtgw2c8f.dtsi` (Horaco ZX-SWTGW2C8F,
który jest też w OpenWrt main).

### ★ Najważniejsze: układ partycji zgodny z naszym firmware producenta

`rtl9303_horaco_zx-swtgw2c8f.dtsi` definiuje partycje:

| Offset | Rozmiar | Etykieta OpenWrt | Etykieta producenta |
|---|---|---|---|
| `0x000000` | `0xe0000` | `loader` | **LOADER** |
| `0x0e0000` | `0x10000` | `bdinfo` | **BDINFO** |
| `0x0f0000` | `0x10000` | `sysinfo` | **SYSINFO** |
| `0x100000` | `0x100000` | `jffs2-cfg` | **JFFS2 CFG** |
| `0x200000` | `0x100000` | `jffs2-log` | **JFFS2 LOG** |
| `0x300000` | `0xc00000` | `firmware` (stock: **runtime**) | **RUNTIME** |
| `0xf00000` | `0x100000` | `oeminfo` | OEMINFO |

Nasze jądro MSDK zawiera dokładnie napisy
`LOADER, BDINFO, SYSINFO, JFFS2 CFG, JFFS2 LOG, RUNTIME` (tablica MTD wbudowana
w U-Boot) — **identyczne nazwy i kolejność**. To silny dowód, że YuanLey używa
tego samego U-Boota Realtek i tej samej architektury flasha (16 MiB,
firmware od `0x300000`).

Uwaga: `oeminfo` nie wystąpiło w naszym jądrze (tablica miała 6 pozycji), ale
może istnieć w samym U-Boot. Do sprawdzenia przez `/proc/mtd`.

### Różnice między „bliźniakami" (potwierdzają, że sam SoC to za mało)
| Model | RAM | Flash | Magic obrazu |
|---|---|---|---|
| Horaco ZX-SWTGW2C8F / Sodola SL-SWTGW3C8F | 128 MiB | 16 MiB | `0x83800000` |
| Vimin VM-S100-0800MS / Sirivision SR-ST3808F | 512 MiB | 16 MiB | `0x93000000` |
| **YuanLey YS100-0008MS (nasz)** | **512 MiB** (`mem=512M`) | ? (do sprawdzenia) | **`0x93000000`** |

Nasz egzemplarz pod względem RAM i magic jest bliżej Vimin/Sirivision, a układ
partycji nazwami odpowiada Horaco/Sodola.

### Godne uwagi poprawki SFP w repo Sodola
- `mdio-smbus.c`: wydłużony timeout RollBall z 10 do 49 iteracji po 20 ms
  (moduły SFP 10G-T/RTL8261BE mają 340–360 ms).
- `sfp.c` + `realtek_main.c`: obsługa „self-managed" modułów SFP
  (np. QINIYEK BJ-SFP-10G-T), z pominięciem resetu/konfiguracji PHY.
- diagnostyka RollBall (PMA/PCS/AN/VEND2, model/version) w logach.
- `rtl826x-firmware` i `kmod-phy-realtek` w profilu.

### Zalecenia instalacyjne z tego repo
1. Zrobić backup **własnych** partycji: loader, BDINFO, SYSINFO, config,
   firmware, OEMINFO.
2. Nie nadpisywać loadera ani partycji tożsamości (BDINFO/SYSINFO/OEMINFO).
3. Nie wgrywać całego zrzutu flasha z innego urządzenia (MAC, kalibracja,
   identyfikatory).
4. Najpierw **RAM-boot initramfs**, potem `sysupgrade`.
5. Nie używać `-F` (wymuszenie niezgodnego obrazu).

## 10. Który „bliźniak" to nasz egzemplarz? (wnioskowanie)

Obserwacja użytkownika: **Vimin VM-S100-0800MS wygląda z zewnątrz identycznie
jak YuanLey YS100-0008MS** — ten sam układ frontu, portów i diod LED. To
typowy rebranding tej samej płyty OEM.

Dowody z naszego firmware zestawione z DTS OpenWrt:

| Cecha | Nasz YuanLey | Vimin VM-S100-0800MS | Horaco/Sodola |
|---|---|---|---|
| SoC | RTL9303 | RTL9303 | RTL9303 |
| RAM | 512 MiB (`mem=512M`) | 512 MiB (2×256) | 128 MiB |
| Magic obrazu jądra | `0x93000000` | `0x93000000` | `0x83800000` |
| Liczba partycji MTD | **6** | **6** | 7 |
| `OEMINFO` | **brak** | **brak** | jest |
| Partycja firmware | ? | `0xd00000` (13 MiB) | `0xc00000` (12 MiB) |
| Obudowa/układ portów | identyczny (wizualnie) | identyczny (wizualnie) | inna |

Wniosek: nasz egzemplarz jest **najbliższy Vimin VM-S100-0800MS** (a przez to
Sirivision SR-ST3808F), czyli wariantowi już wspieranemu w OpenWrt (25.12.1).
Najprawdopodobniejszy układ flasha to 16 MiB z partycją firmware 13 MiB pod
`0x300000`.

To silne wskazanie, ale **nie dowód** — przed wgraniem czegokolwiek należy
potwierdzić na żywym urządzeniu:

```text
cat /proc/mtd      # rzeczywiste offsety/rozmiary
printenv           # (U-Boot) ethaddr, bootcmd, mtdparts
```

Najbezpieczniejsza ścieżka: RAM-boot obrazu initramfs dla Vimin/Sirivision,
sprawdzić porty/LED/MAC, dopiero potem trwały zapis (`sysupgrade`).
