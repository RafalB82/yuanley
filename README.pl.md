# YuanLey YS100-0008MS — analiza firmware `vmlinux-yuanley-ST3808F-250422EN.bix`

[Polski](README.pl.md) · [English](README.md)

Repozytorium zawiera firmware, kompletnie rozpakowany obraz systemu, narzędzia
do rozpakowywania/pakowania obrazu oraz skrypt weryfikujący hardkodowane
klucze/hasła względem żywego urządzenia.

```
firmware/20250425/   oryginalne pliki od producenta (.bix, PDF, Update Log)
analysis/             rozpakowany obraz (payload, initramfs, sqfs, certy)
analysis/unpacked/    wynik tools/unpack_bix.py (nagłówek + payload + initramfs)
docs/                 dokumentacja (PLATFORM.pl.md, SECURITY.pl.md, VERIFICATION.pl.md, OPENWRT.pl.md, COMPARISON.pl.md, OPENWRT-PR.pl.md, BUILD.pl.md)
tools/                unpack_bix.py, pack_bix.py, verify_keys.py
```

## Szybki start

```bash
# 1. rozpakuj obraz i zweryfikuj sumy kontrolne
python3 tools/unpack_bix.py firmware/20250425/vmlinux-yuanley-ST3808F-250422EN.bix analysis/unpacked

# 2. sprawdź hardkodowane klucze względem żywego switcha
python3 tools/verify_keys.py          # domyślnie 192.168.100.124

# 3. zbuduj własny obraz .bix
python3 tools/pack_bix.py --from-unpacked analysis/unpacked -o moj.bix
```

## Krótkie podsumowanie

| Kwestia | Odpowiedź |
|---|---|
| Platforma | **Realtek RTL9303-CG** (8×10G L3 managed switch), MIPS-34Kc big-endian 800 MHz, RAM 512 MB, SPI NOR |
| System | Linux **3.18.24**, Realtek **MSDK-4.8.5p1** (build 2536), uClibc 0.9.33, SquashFS + JFFS2 |
| Format obrazu | 64 B nagłówek (styl uImage, magic `0x93000000`) + ładunek LZMA |
| Kontroler | Web: Boa 0.94 („Hydra/0.1.8”), CLI: przełącznikowy tryb `Switch#`/`Switch>` |
| Domyślne hasła | **`admin`/`admin`** (pełne uprawnienia) i **`user`/`user`** (ograniczone) — **potwierdzone na żywym urządzeniu** |
| Hashowanie haseł | **MD5 bez soli** (`md5("admin")` = `21232f297a57a5a743894a0e4a801fc3`) |
| Społeczność SNMP | Hardkodowana, ale **tylko do zapytań loopback** (`127.0.0.1`) — RMON własny |
| Klucze SSH/HTTPS | **Generowane per urządzenie** w `/mnt/ssh/` — nie są w obrazie |
| Podpis kryptograficzny obrazu | **Brak** — walidacja to tylko CRC32 |
| OpenWrt | **Wspiera ten SoC** (`realtek/rtl930x`); bliźniacze 8×10G RTL9303 już obsługiwane → [`docs/OPENWRT.pl.md`](docs/OPENWRT.pl.md) |

## Ważna korekta poprzednich ustaleń

Wczesniejsza analiza sugerowała, że `/etc/ssl_key.pem` i `/etc/ssl_cert.pem`
z obrazu są „wspólnym kluczem TLS dla wszystkich urządzeń". **To nieprawda.**

- Serwer web używa `/mnt/ssh/ssl_cert.pem` + `/mnt/ssh/ssl_key.pem` (potwierdzone
  w `bin/boa`).
- Pliki `/etc/ssl_*.pem` w obrazie **nie są używane** przez żaden binarny
  (przeszukanie wszystkich bibliotek i binariów: zero odwołań).
- Żywy switch prezentuje certyfikat o odcinku palca
  `B4:11:07:EA:…` (self-signed, CN=„My Name", ważny od 2024-11-22),
  a obraz zawiera zupełnie inny (`45:B6:26:2D:…`, ważny od 2025-04-22).
  Oba są generowane poleceniami `openssl req -new -x509 -sha256 -days 365 -nodes`
  i `openssl genrsa -out … 1024` — czyli **per urządzenie**, nie współdzielone.

## Dokumentacja

- [`docs/PLATFORM.pl.md`](docs/PLATFORM.pl.md) — platforma, format obrazu, mapa flasha, budowa systemu
- [`docs/SECURITY.pl.md`](docs/SECURITY.pl.md) — lista ustaleń bezpieczeństwa (obraz vs. żywe urządzenie)
- [`docs/VERIFICATION.pl.md`](docs/VERIFICATION.pl.md) — wyniki weryfikacji na 192.168.100.124
- [`docs/OPENWRT.pl.md`](docs/OPENWRT.pl.md) — wsparcie OpenWrt dla RTL9303 i bliźniaczych urządzeń
- [`docs/COMPARISON.pl.md`](docs/COMPARISON.pl.md) — porównanie firmware YuanLey vs Vimin VM-S100-0800MS
- [`docs/OPENWRT-PR.pl.md`](docs/OPENWRT-PR.pl.md) — jak zgłosić PR i dodać YuanLey do oficjalnego OpenWrt
- [`docs/BUILD.pl.md`](docs/BUILD.pl.md) — budowanie obrazu OpenWrt dla YS100-0008MS (wyniki)

## Uwagi etyczne

Weryfikacja wykonywana jest wyłącznie na urządzeniu w sieci LAN właściciela
(192.168.100.124) i ogranicza się do odczytu stanu oraz operacji odwracalnych
(`configure` → `snmp` / `ip https`). Zmiany konfiguracji zostały cofnięte —
patrz `docs/VERIFICATION.pl.md`.
