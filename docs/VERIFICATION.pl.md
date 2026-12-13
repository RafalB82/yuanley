# Weryfikacja hardkodowanych kluczy na żywym urządzeniu

[Polski](VERIFICATION.pl.md) · [English](VERIFICATION.md)

Cel: `192.168.100.124` (YuanLey YS100-0008MS).
Narzędzie: `python3 tools/verify_keys.py`

## Wyniki

| Test | Wynik | Szczegóły |
|---|---|---|
| Otwarte porty | info | tcp/22 OPEN, tcp/80 OPEN; 23, 443, 161 zamknięte (stan wyjściowy) |
| CLI `admin`/`admin` | **PASS** | prompt `Switch#` (admin) |
| CLI `user`/`user` | **PASS** | prompt `Switch>` (ograniczone) |
| Web `admin`/`admin` | **PASS** | `set.cgi?cmd=home_loginAuth` → `{"status":"ok"}` |
| Hasła jako MD5 | **PASS** | `admin`→`21232f29…`, `user`→`ee11cbb1…` |
| Klucz hosta SSH | info | `SHA256:EkU21Q…`; **nieobecny** w obrazie → generowany per urządzenie |
| Klucz RSA GUI współdzielony | **NIE** | obraz `C7E0A7…` ≠ urządzenie `E7EAE3…` → per urządzenie |
| Certyfikat TLS współdzielony | **NIE** | obraz `45:B6:26…` ≠ urządzenie `B4:11:07…` → per urządzenie |
| Społeczność SNMP hardkodowana | info | jedynie loopback (127.0.0.1); agent nie odpowiada z zewnątrz |

## Wersja firmware na urządzeniu

```
Loader Version   : 3.6.8.55120
Loader Date      : May 29 2024 - 15:22:14
Firmware Version : 3.5.0.10
Firmware Date    : Apr 22 2025 - 12:02:58
```

Data `Apr 22 2025 - 12:02:58` = timestamp z nagłówka `.bix`
(`0x68078572` = 1745323378) → **analizowany obraz odpowiada firmware na urządzeniu**.

## Zmiany konfiguracji wykonane podczas testów i ich cofnięcie

Podczas weryfikacji SNMP włączano/wyłączano i dodawano społeczność testową,
włączano też HTTPS:

| Zmiana | Cofnięcie |
|---|---|
| `snmp` (enable) | `no snmp` → `SNMP is disabled` |
| `ip https` (enable) | `no ip https` → `HTTPS daemon : disabled` |
| `snmp community "jGyJcd033cKS48J6U1WC"` | usuwane; **wpis nie daje się usunąć przez API/CLI** („Invalid entry index"), pozostaje jako nieaktywny read-only |
| `snmp community "public"` (przypadkowo usunięte) | przywrócone |

Konfiguracja zapisana (`save` → `Success`). Stan końcowy: SNMP i HTTPS wyłączone,
społeczności `jGy…` (bezużyteczna, read-only) + `public` (domyślna).

## Jak odtworzyć

```bash
python3 tools/verify_keys.py
```
