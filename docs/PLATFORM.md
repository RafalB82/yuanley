# Platforma i format obrazu firmware

## 1. Identyfikacja sprzętu

| Element | Wartość | Źródło |
|---|---|---|
| Model | YuanLey YS100-0008MS | `get.cgi?cmd=home_login` → `"title":"YS100-0008MS"` |
| SoC | **Realtek RTL9303-CG** — Layer3 Managed 8×10G switch | `RTL9303` + `GS9303-8` w `board_conf.ko`; 160 Gbps pojemności |
| CPU | MIPS-34Kc big-endian, do 800 MHz | `mips-linux-gnu-objdump` → `ELF 32-bit MSB, MIPS32 rel2` |
| RAM | 512 MB | `console=ttyS0,115200 mem=512M` |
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
firmware działającemu na urządzeniu** (patrz `VERIFICATION.md`).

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
| `RUNTIME` | dane runtime |
| `rootfs` | system plików |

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

## 8. Narzędzia

```bash
python3 tools/unpack_bix.py <plik.bix> [katalog]   # rozpakuj + zweryfikuj CRC
python3 tools/pack_bix.py <payload.bin> -o out.bix  # zbuduj obraz
```

`unpack_bix.py` sprawdza magic, `hdr_crc`, `size` i `payload_crc`, wypakowuje
payload LZMA oraz — jeśli znajdzie — osadzony initramfs (gzip → cpio).
