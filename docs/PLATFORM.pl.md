# Platforma i format obrazu firmware

[Polski](PLATFORM.pl.md) · [English](PLATFORM.md)

## 1. Identyfikacja sprzętu

| Element | Wartość | Źródło |
|---|---|---|
| Model | YuanLey YS100-0008MS | `get.cgi?cmd=home_login` → `"title":"YS100-0008MS"` |
| SoC | **Realtek RTL9303-CG** (rodzina „Longan", `MODEL_NAME_INFO` = `0x93030001`) — Layer3 Managed 8×10G switch | `RTL9303` + `GS9303-8` w `board_conf.ko`; 160 Gbps pojemności |
| CPU | MIPS **34Kc** (jeden rdzeń, dwa wątki VPE0/VPE1), big-endian, do 800 MHz | `mips-linux-gnu-objdump` → `ELF 32-bit MSB, MIPS32 rel2`; svanheule.net |
| RAM | 512 MB (kontroler DDR3 obsługuje do 1 GB) | `console=ttyS0,115200 mem=512M` |
| Flash | SPI NOR (NOR/SFGI3), partycje MTD | `RTK_NORSFG3`, `RTK_SPI_FLASH_MIO` w jądrze |
| System | Linux **3.18.24** | banner w `bix_payload.bin` @ `0x2a5084` |
| Toolchain | **Realtek MSDK-4.8.5p1** (build 2536), gcc 4.8.5 | banner jądra |
| libc | uClibc 0.9.33 | `lib/libuClibc-0.9.33.so` |
| Rootfs | SquashFS 4.0 (xz) | `sqfs_full.img` → `Squashfs filesystem … xz compressed` |
| Konfiguracja | JFFS2 na `/dev/mtdblock3` | `etc/rc`: `mount -t jffs2 … /dev/mtdblock3` |
| Zarządzanie | Boa 0.94 (serwer „Hydra/0.1.8"), CLI (`/bin/cli`) | `Server: Hydra/0.1.8`, `bin/boa` |
| OpenSSH | 6.2 | banner SSH z żywego urządzenia |

## 2. Format pliku `.bix`

Kontener Realtek MSDK — nagłówek 64 B w stylu uImage + ładunek LZMA.

```
+0x00  magic          = 0x93000000   (uImage używa 0x27051956 — tu wariant Realtek)
+0x04  hdr_crc        = raw_crc32(nagłówek z tym polem wyzerowanym)
+0x08  timestamp      = unix time (big-endian)
+0x0C  size           = rozmiar ładunku (bez nagłówka)
+0x10  load_addr      = 0x80000000   (bazowy adres MIPS)
+0x14  entry_addr     = 0x80299090   (punkt wejścia jądra)
+0x18  payload_crc    = raw_crc32(ładunek)
+0x1C  os/arch/type/comp = 05 05 02 03 = Linux / MIPS / kernel / LZMA
+0x20  name[32]       = bajty zerowe
+0x40  payload        = strumień LZMA (props=0x5d, dict=64 MB, rozmiar nieznany)
```

`raw_crc32` = CRC-32 z `init=0` i **bez** final XOR (nie jest to standardowy CRC-32).
Obraz używa **wielkiego** endianu we wszystkich polach liczbowych.

Weryfikacja pliku `vmlinux-yuanley-ST3808F-250422EN.bix`:

```
magic            : 0x93000000  OK
hdr_crc          : 0xcae4de5b  OK
timestamp        : 1745323378 = 2025-04-22 12:02:58 UTC
size             : 10722812    OK  (długość pliku − 64)
payload_crc      : 0xef7ba44a  OK
os/arch/type/comp: 05 05 02 03
```

Zgodność nagłówka z timestampem potwierdza, że **plik odpowiada dokładnie
firmware działającemu na urządzeniu** (patrz `VERIFICATION.pl.md`).

## 3. Budowa ładunku

```
payload.bin (13 115 832 B)
├── 0x000000 … 0x2a5084   kod jądra MIPS (vmlinux, sekcje .text/.rodata/.data)
│                           banner "Linux version 3.18.24 … #16 Tue Apr 22 12:02:51 CST 2025"
├── 0x2a5084 …             .rodata / .data jądra
└── 0x39ac28 …             gzip → cpio "newc" (initramfs, 11 771 904 B)
    ├── bin/*, lib/*, etc/*, usr/*   warstwa bazowa (overlay)
    ├── sqfs.img   (6 537 216 B)   właściwy rootfs SquashFS
    │   └── home/web/  GUI (Boa) + CGI, ~50 plików HTML/JS
    ├── modsqfs.img (1 441 792 B)   moduły jądra
    │   └── kernel/…/rtdrv.ko, rtk.ko, rtcore.ko, board_conf.ko, custom.ko,
    │       ski.ko, defdb.ko, ksi.ko, net.ko, osal.ko + 20× l2g_*.ko
    └── init, dev/*, var/*, proc, sys, sbin, mnt
```

`etc/rc` montuje:
- `/sqfs.img` → `/sqfs` (loop), `/modsqfs.img` → `/modsqfs` (loop)
- `/dev/mtdblock3` → JFFS2 (konfiguracja)

## 4. Partycje flasha (z jądra)

Nazwy z `mtd_inodefs` w jądrze: `LOADER`, `BDINFO`, `SYSINFO`,
`JFFS2 CFG`, `JFFS2 LOG`, `RUNTIME` (+ `rootfs`). Numeracja `/dev/mtdchar0..13`,
`/dev/mtdblock0..13`.

| Partycja | Rola |
|---|---|
| `LOADER` | bootloader (u-boot podobny) — **poza obrazem .bix** |
| `BDINFO` | **model ID płyty** — tu siedzi wybór konfiguracji |
| `SYSINFO` | informacje systemowe |
| `JFFS2 CFG` | konfiguracja (tu `/dev/mtdblock3`) |
| `JFFS2 LOG` | logi |
| `RUNTIME` | dane runtime (partycja firmware) |
| `rootfs` | system plików |

Offsety (z DTS bliźniaczego urządzenia w OpenWrt, do potwierdzenia na naszym
egzemplarzu przez `cat /proc/mtd`):

```text
0x000000 LOADER     0xe0000    (= u-boot)
0x0e0000 BDINFO     0x10000    (= u-boot-env)
0x0f0000 SYSINFO    0x10000    (= u-boot-env2)
0x100000 JFFS2 CFG  0x100000   (= jffs)
0x200000 JFFS2 LOG  0x100000   (= jffs2)
0x300000 RUNTIME    0xd00000   (firmware; obraz .bix tu trafia)  ← wariant Vimin
```

Uwaga: wariant Horaco/Sodola ma `RUNTIME` tylko 12 MiB (`0xc00000`) plus osobną
`OEMINFO` 1 MiB pod `0xf00000`. Nasze jądro wymienia **6** partycji i **nie
zawiera** `OEMINFO`, więc pasuje do wariantu Vimin/Sirivision (13 MiB firmware,
`IMAGE_SIZE 13312k`), nie Horaco.

## 5. Model ID i tabela płytek

`board_conf.ko` zawiera tabelę 15 obsługiwanych płytek (wpis = 320 B):
`GS9300-28`, `GS9300-20` ×2, `GS9303-8` ×6, `GS9303-5`, `GS9302C-12`,
`GS9302C-20`, `GS9303-26` ×2, `GS9303-18`, `GS9303-10`, `GS9300-28` (×2).

Model ID to wskaźnik na nazwę w `.rodata` (`0x008de827`…`0x008de844`).

**Model ID nie jest częścią obrazu `.bix`.** Jest odczytywany z flasha
(`BDINFO`) przez `sys_boardModel_init`, który porównuje go z tabelą
i dobiera konfigurację (porty, PHY, LED-y, SerDes).

Konsekwencja: **ten sam obraz firmware obsługuje wiele modeli** — obraz jest
wspólny dla całej rodziny RTL930x, a właściwa konfiguracja płytki pochodzi
z flasha.

## 6. Ścieżka aktualizacji firmware

```
Web UI → Tools → Firmware Update → Loader Mode
  → HTTP Firmware Upload  (/cgi-bin/httpupload.cgi)
  → zapis do /tmp/tmp_vmlinux.bix
  → sal_sys_fwImageCrc32_check()  → "IMGHDR_CRC" / "Copy1..3: Illegal software format"
  → sal_sys_fwImage_write()       → zapis do partycji
```

Walidacja = **wyłącznie CRC32**. **Brak podpisu kryptograficznego**
(RSA/ECDSA), brak MAC. Każdy, kto ma dostęp do HTTP, może wgrać dowolny obraz
o poprawnych sumach — w tym obraz innego producenta, o ile przejdzie kontrolę
zgodności w bootloaderze.

## 7. Wymagania przy wgrywaniu obrazu z innej platformy

| Warunek | Konsekwencja braku |
|---|---|
| Identyczny format kontenera (64 B nagłówek + LZMA, magic `0x93000000`) | odrzucenie: „Illegal software format" |
| Identyczny SoC (RTL930x, MIPS BE) i ABI modułów (`l2g_*.ko`, `rtdrv.ko`) | kernel nie załaduje modułów → switch nie działa |
| Zgodność flasha (rozmiar, partycje) | błędne adresy → uszkodzenie flasha |
| Zgodność `BDINFO` (model ID) | konfiguracja płytki pochodzi ze starego flasha → złe porty/LED-y |

**Realne wnioski:** obraz z innego producenta na **tym samym SoC Realtek
RTL930x** (np. inny OEM na RTL9303) jest technicznie możliwy do wgrania —
kontener jest identyczny. Obraz z **innej rodziny SoC** (Marvell 88E6xxx,
Broadcom, Realtek RTL83xx) jest bezużyteczny: inny format, inny ABI, inny
bootloader.

**OpenWrt wspiera ten SoC** (target `realtek`, podtarget `rtl930x`, jądro 6.18)
i ma już obsługę bliźniaczych urządzeń 8×10G na RTL9303 (m.in. Vimin
VM-S100-0800MS, Sirivision SR-ST3808F, KeepLiNK KP-9000-8XM) z magic
`0x93000000`. Szczegóły, układ partycji i procedura dodania własnego profilu:
[`OPENWRT.pl.md`](OPENWRT.pl.md).

## 8. Narzędzia

```bash
python3 tools/unpack_bix.py <plik.bix> [katalog]   # rozpakuj + zweryfikuj CRC
python3 tools/pack_bix.py <payload.bin> -o out.bix  # zbuduj obraz
```

`unpack_bix.py` sprawdza magic, `hdr_crc`, `size` i `payload_crc`, wypakowuje
payload LZMA oraz — jeśli znajdzie — osadzony initramfs (gzip → cpio).

## 9. Dane referencyjne SoC RTL93xx (uzupełnione 2026-12-08)

Źródło: <https://svanheule.net/switches/rtl93xx> (projekt Linux support for Realtek
switches). Strona zastrzega, że informacje pochodzą z SDK i testów, więc mogą
zawierać błędy. Poniżej tylko dane, które zgadzają się z naszym obrazem.

### RTL930x („Longan") — wspólne cechy
- jeden rdzeń **MIPS 34Kc z dwoma wątkami** (VPE0/VPE1), do **800 MHz**
- **1,5 MB** bufora pakietów
- kod nazw „Longan"; RTL931x to „Mango" (dwa rdzenie MIPS 1004Kc/InterAptiv @1 GHz, 2 MB bufora)

### RTL9303
| Model | MODEL_NAME_INFO | Porty | Przepustowość |
|---|---|---|---|
| **9303** | **`0x93030001`** | **8× 10G** | **160 Gb/s** |

Co ciekawe, prefiks `0x93…` w `MODEL_NAME_INFO` RTL930x odpowiada magic
`0x93000000` naszego obrazu `.bix` — to rodzina RTL930x w nagłówku.

### Mapowanie SerDes RTL9303 (z kodu, wg svanheule)
| SerDes | Porty przełącznika | MII | Uwaga |
|---|---|---|---|
| 0–1 | x | QSGMII? | brak danych |
| 2 | 0–7 | XSGMII | 10G, m.in. SFP fiber |
| 3 | 8–15 | XSGMII | |
| 4 | 16–19 | XSGMII | tylko 4 porty |
| 5 | 20–23 | XSGMII | tylko 4 porty |
| 6 | 24 | XSGMII | |
| 7 | 25 | XSGMII | |
| 8 | 26 | XSGMII | |
| 9 | 27 | XSGMII | |

(W naszym jądrze widać sterowniki `rtk.ko`/`rtdrv.ko` oraz tabelę płytek
`GS9303-8 … RTL9303-8XGE` w `board_conf.ko`.)

### Mapa pamięci (RTL930x)
| Szyna | Start | Koniec | Funkcja |
|---|---|---|---|
| OCP | `0x0000_0000` | `0x0800_0000` | DDR (RAM jądra; u nas `mem=512M`) |
| OCP | `0x1400_0000` | `0x17ff_ffff` | QSPI NOR memory-mapped |
| Lexra Peripheral | `0x1800_0000` | `0x1820_0000` | rejestry peryferii SoC |
| Lexra LX0 | `0x1b00_0000` | `0x1d00_0000` | SwitchCore |
| OCP | `0x1f00_0000` | `0x1f01_0000` | SRAM |
| OCP | `0x1fc0_0000` | `0x1fe0_0000` | CPU Boot ROM / ROM |

Jądro linkuje się pod `0x80000000` (MIPS KSEG0), stąd `load_addr=0x80000000`
i `entry=0x80299090` w nagłówku obrazu.

Wybrane peryferia (przestrzeń `0x1800_0000`): UART0 `+0x2000`, UART1 `+0x2100`,
kontroler przerwań `+0x3000`, Timer0–5 `+0x3200`, GPIO0 `+0x3300`, SPI0 `+0x1200`.

### Pinout (RTL9301, prawdopodobnie identyczny dla całej rodziny 930x)
- Konsola: **złącze RJ45 opisane „Console"** (potwierdzone na obudowie),
  wewnętrznie **UART0**, `115200 8N1`, `/dev/ttyS0`
  - Piny SoC: **UART0_TXD = B1, UART0_RXD = B2** (RTS = C3, CTS = D4)
  - Typowy pinout RJ45 konsoli (styl Cisco, **do weryfikacji miernikiem**):
    `3 = TX`, `6 = RX`, `4/5 = GND`, `1 = RTS`, `2 = DTR`, `7 = DSR`, `8 = CTS`
  - Uwaga: trzeba ustalić, czy na RJ45 jest **TTL 3,3 V**, czy **RS-232**
    (wtedy potrzebny konwerter USB–RS232) — to zależy od obecności transceivera
    na PCB i nie wynika z firmware.
  - `inittab` uruchamia shell na `ttyS0` (`ttyS0::respawn:/bin/sh`) → po podłączeniu
    konsoli dostajemy shell roota bez logowania.
- QSPI NOR: CS0 = E2, CS1 = E1, SCK = H1, SIO0–3 = G2/G1/F2/F1, RSTN = H2
- USB: DM = F4, DP = G4

### Clock tree (skrót)
Ref CLK 25 MHz → OCP PLL (450–900 MHz) → CPU (112,5–900 MHz);
MEM PLL (500–1200 MHz) → DDR; SWCore PLL (1,2–1,6 GHz) → Lexra (max 200 MHz),
SPI-NOR/SPI-NAND (max 100 MHz po dzielniku), Switch Core.
