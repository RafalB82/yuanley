# Porównanie firmware: YuanLey YS100-0008MS vs Vimin VM-S100-0800MS

[Polski](COMPARISON.pl.md) · [English](COMPARISON.md)

Pliki (lokalnie, nie commitowane — `*.bix` w `.gitignore`):

```
firmware/20250425/vmlinux-yuanley-ST3808F-250422EN.bix   10 722 876 B  (YuanLey)
VM-S100-0800MS.bix                                      10 720 334 B  (Vimin)
HRRF_F11131_SL-SWTGW3C8F_0104_en.bix                      8 786 408 B  (Sodola, dla odniesienia)
```

## 1. Nagłówki obrazów

| Urządzenie | magic | data (UTC) | size | load | entry | ver | CRC ok |
|---|---|---|---|---|---|---|---|
| YuanLey YS100-0008MS | `0x93000000` | 2025-04-22 12:02 | 10722812 | `0x80000000` | `0x80299090` | `05 05 02 03` | tak |
| **Vimin VM-S100-0800MS** | `0x93000000` | 2025-04-22 14:02 | 10720270 | `0x80000000` | `0x80299090` | `05 05 02 03` | tak |
| Sodola SL-SWTGW3C8F | `0x83800000` | 2026-01-04 06:43 | 8786344 | `0x80000000` | `0x80334410` | `05 05 02 03` | tak |

YuanLey i Vimin: **identyczny magic, load i entry (`0x80299090`)** — ten sam
build jądra. Sodola: inny magic i entry.

## 2. Wersje systemu

| | YuanLey | Vimin |
|---|---|---|
| `/etc/version` | `Realtek/Switch Version 3.2.0 -- Tue Apr 22 11:54:24 CST 2025` | `Realtek/Switch Version 3.2.0 -- Tue Apr 22 13:54:17 CST 2025` |
| banner jądra | `Linux 3.18.24 … #16 Tue Apr 22 12:02:51 CST 2025` | `Linux 3.18.24 … #20 Tue Apr 22 14:02:44 CST 2025` |

Ta sama wersja i toolchain, build **2 godziny później** (ten sam dzień, ta sama
maszyna budująca: `wushangcong@ubuntu`).

## 3. Porównanie rootfs (SquashFS) — różnią się 4 pliki

```
bin/boa                        ten sam rozmiar, różna zawartość
bin/vtysh                      ten sam rozmiar, różna zawartość
lib/libsal.so.0.0              ten sam rozmiar, różna zawartość
home/web/images/logo/logo.png  6011 B (YuanLey) vs 4256 B (Vimin)
```

Kluczowa różnica w `libsal.so`:

```
YuanLey : string "YS100-0008MS"
Vimin   : string "VM-S100-0800MS"
```

Czyli różnica to **nazwa modelu i logo** (branding), reszta rootfs jest
bit-w-bit identyczna — **łącznie z całym web UI** (`/home/web/html`, `js`, `css`).
To dosłownie wyjaśnia obserwację, że interfejs wygląda identycznie.

## 4. Porównanie modułów jądra (modsqfs) — różni się 1 plik

```
extra/ski.ko   ten sam rozmiar; różnica tylko w stringu build:
               "#15 Tue Apr 22 11:53:53 CST 2025"  (YuanLey)
               "#19 Tue Apr 22 13:53:46 CST 2025"  (Vimin)
```

`board_conf.ko` (tabela modeli płytek, klucz AES bootloadera) jest **identyczny**.

## 5. Wniosek

YuanLey YS100-0008MS i Vimin VM-S100-0800MS to **ten sam produkt OEM**:
ta sama platforma (RTL9303, 512 MiB RAM, 16 MiB SPI NOR), to samo oprogramowanie
MSDK zbudowane tego samego dnia, różniące się wyłącznie brandingiem (nazwa w
`libsal`, logo PNG). To potwierdza wcześniejsze wnioskowanie z `docs/OPENWRT.pl.md`
§10 i uzasadnia użycie profilu Vimin (`vimin_vm-s100-0800ms`) jako punktu wyjścia
dla portu OpenWrt na YS100-0008MS.

## 6. Uwaga o Sodoli

`HRRF_F11131_SL-SWTGW3C8F_0104_en.bix` ma magic `0x83800000` i inne `entry`,
więc `tools/unpack_bix.py` (napisany pod YuanLey) zaraportuje `BŁĄD` na kontroli
magic, choć sumy CRC się zgadzają. Ładunek LZMA rozpakowuje się poprawnie.
