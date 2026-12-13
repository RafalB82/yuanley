# Verification of hard-coded keys on the live device

[Polski](VERIFICATION.md) · [English](VERIFICATION.en.md)

Target: `192.168.100.124` (YuanLey YS100-0008MS).
Tool: `python3 tools/verify_keys.py`

## Results

| Test | Result | Details |
|---|---|---|
| Open ports | info | tcp/22 OPEN, tcp/80 OPEN; 23, 443, 161 closed (initial state) |
| CLI `admin`/`admin` | **PASS** | prompt `Switch#` (admin) |
| CLI `user`/`user` | **PASS** | prompt `Switch>` (restricted) |
| Web `admin`/`admin` | **PASS** | `set.cgi?cmd=home_loginAuth` → `{"status":"ok"}` |
| Passwords as MD5 | **PASS** | `admin`→`21232f29…`, `user`→`ee11cbb1…` |
| SSH host key | info | `SHA256:EkU21Q…`; **absent** from the image → generated per device |
| GUI RSA key shared | **NO** | image `C7E0A7…` ≠ device `E7EAE3…` → per device |
| TLS certificate shared | **NO** | image `45:B6:26…` ≠ device `B4:11:07…` → per device |
| Hard-coded SNMP community | info | loopback only (127.0.0.1); agent does not answer from outside |

## Firmware version on the device

```
Loader Version   : 3.6.8.55120
Loader Date      : May 29 2024 - 15:22:14
Firmware Version : 3.5.0.10
Firmware Date    : Apr 22 2025 - 12:02:58
```

The date `Apr 22 2025 - 12:02:58` = timestamp from the `.bix` header
(`0x68078572` = 1745323378) → **the analyzed image matches the firmware on the device**.

## Configuration changes made during testing and their reversal

During SNMP verification, SNMP was enabled/disabled and a test community was
added; HTTPS was also enabled:

| Change | Reversal |
|---|---|
| `snmp` (enable) | `no snmp` → `SNMP is disabled` |
| `ip https` (enable) | `no ip https` → `HTTPS daemon : disabled` |
| `snmp community "jGyJcd033cKS48J6U1WC"` | deleted; **the entry cannot be removed via API/CLI** ("Invalid entry index"), it remains as an inactive read-only entry |
| `snmp community "public"` (accidentally deleted) | restored |

Configuration saved (`save` → `Success`). Final state: SNMP and HTTPS disabled,
communities `jGy…` (useless, read-only) + `public` (default).

## How to reproduce

```bash
python3 tools/verify_keys.py
```
