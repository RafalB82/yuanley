# Ustalenia bezpieczeństwa

[Polski](SECURITY.md) · [English](SECURITY.en.md)

Wszystko poniżej zweryfikowane na żywym urządzeniu 192.168.100.124
(firmware 3.5.0.10, data 2025-04-22 12:02:58) i w obrazie
`vmlinux-yuanley-ST3808F-250422EN.bix` (Realtek RTL9303, MIPS BE, Linux 3.18.24).

## 1. Domyślne / słabe poświadczenia

| Pozycja | Ustalenie | Status |
|---|---|---|
| Konta CLI/Web | **`admin`/`admin`** (pełne uprawnienia `Switch#`), **`user`/`user`** (ograniczone `Switch>`) | potwierdzone na żywo |
| Hashowanie haseł | **MD5 bez soli** — `username "admin" secret encrypted MjEy…` = `md5("admin")` | potwierdzone |
| `root` (warstwa Linux) | brak hasła w `etc/passwd` (`root::0:0:…`), konsola `ttyS0::respawn:/bin/sh` | z obrazu |
| SSH | akceptuje logowanie bez hasła na poziomie transportu; właściwa autoryzacja w CLI | potwierdzone |

## 2. Poświadczenia w firmware

| Pozycja | Ustalenie |
|---|---|
| Społeczność SNMP `jGyJcd033cKS48J6U1WCHhgLC7Vso6N` | **hardkodowana** 42× w `libsal.so` — używana WYŁĄCZNIE w poleceniach `snmpget/snmpwalk/snmpset … 127.0.0.1` (własne narzędzia RMON), nie jako poświadczenie sieciowe. Domyślna społeczność urządzenia to `public` (read-only). |
| Klucz/certyfikat TLS `/etc/ssl_key.pem`, `/etc/ssl_cert.pem` | w obrazie, ale **NIEUŻYWANE** przez serwer web (Boa korzysta z `/mnt/ssh/ssl_cert.pem`) |
| Klucz SSH hosta, certyfikat HTTPS, klucz RSA GUI | **generowane per urządzenie** w `/mnt/ssh/` (`openssl req -new -x509 …`, `ssh-keygen`, `openssl genrsa 1024`) |
| Klucz AES bootloadera (`gs_aesk_btld_key`) | stała tablica w `board_conf.ko` (`abcdef1234567890…`) |

## 3. Aktualizacja firmware

- Walidacja obrazu = **tylko CRC32** (`sal_sys_fwImageCrc32_check`, `IMGHDR_CRC`,
  „Copy1..3: Illegal software format"). **Brak podpisu kryptograficznego.**
- Zapis przez `sal_sys_fwImage_write`; blokada „Do not allow to earse active image partition".
- Wniosek: każdy obraz o poprawnych sumach CRC można wgrać przez HTTP (bez weryfikacji pochodzenia).

## 4. Inne

- Serwer HTTP: Boa 0.94 (nagłówek „Hydra/0.1.8"), uruchamiany jako `User 0` (root).
- Telnet wpisany w `etc/inetd.conf` (`telnet … /bin/telnetd`).
- Katalog `bin/` zawiera pełny Quagga/BIND/Net-SNMP/OpenSSH/BusyBox.

## 5. Rekomendacje

1. Zmienić domyślne hasła `admin`/`admin` i `user`/`user`.
2. Nie wystawiać interfejsu zarządzania (HTTP/SSH) do niezaufanej sieci.
3. Zabezpieczyć fizyczny dostęp do konsoli RS-232 (daje shell roota).
4. Wyłączyć Telnet, używać SSH/HTTPS.
