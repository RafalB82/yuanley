# Security findings

[Polski](SECURITY.pl.md) · [English](SECURITY.md)

Everything below was verified on the live device 192.168.100.124
(firmware 3.5.0.10, date 2025-04-22 12:02:58) and in the image
`vmlinux-yuanley-ST3808F-250422EN.bix` (Realtek RTL9303, MIPS BE, Linux 3.18.24).

## 1. Default / weak credentials

| Item | Finding | Status |
|---|---|---|
| CLI/Web accounts | **`admin`/`admin`** (full privileges `Switch#`), **`user`/`user`** (restricted `Switch>`) | confirmed live |
| Password hashing | **Unsalted MD5** — `username "admin" secret encrypted MjEy…` = `md5("admin")` | confirmed |
| `root` (Linux layer) | no password in `etc/passwd` (`root::0:0:…`), console `ttyS0::respawn:/bin/sh` | from image |
| SSH | accepts passwordless login at the transport level; real authorization happens in the CLI | confirmed |

## 2. Credentials in the firmware

| Item | Finding |
|---|---|
| SNMP community `jGyJcd033cKS48J6U1WCHhgLC7Vso6N` | **hard-coded** 42× in `libsal.so` — used EXCLUSIVELY in `snmpget/snmpwalk/snmpset … 127.0.0.1` commands (its own RMON tools), not as a network credential. The device's default community is `public` (read-only). |
| TLS key/certificate `/etc/ssl_key.pem`, `/etc/ssl_cert.pem` | present in the image, but **NOT USED** by the web server (Boa uses `/mnt/ssh/ssl_cert.pem`) |
| SSH host key, HTTPS certificate, GUI RSA key | **generated per device** in `/mnt/ssh/` (`openssl req -new -x509 …`, `ssh-keygen`, `openssl genrsa 1024`) |
| Bootloader AES key (`gs_aesk_btld_key`) | constant array in `board_conf.ko` (`abcdef1234567890…`) |

## 3. Firmware update

- Image validation = **CRC32 only** (`sal_sys_fwImageCrc32_check`, `IMGHDR_CRC`,
  "Copy1..3: Illegal software format"). **No cryptographic signature.**
- Written via `sal_sys_fwImage_write`; guarded by "Do not allow to earse active image partition".
- Conclusion: any image with correct CRC sums can be uploaded over HTTP (no origin verification).

## 4. Other

- HTTP server: Boa 0.94 (header "Hydra/0.1.8"), runs as `User 0` (root).
- Telnet listed in `etc/inetd.conf` (`telnet … /bin/telnetd`).
- The `bin/` directory contains a full Quagga/BIND/Net-SNMP/OpenSSH/BusyBox.

## 5. Recommendations

1. Change the default passwords `admin`/`admin` and `user`/`user`.
2. Do not expose the management interface (HTTP/SSH) to an untrusted network.
3. Protect physical access to the RS-232 console (it gives a root shell).
4. Disable Telnet, use SSH/HTTPS.
