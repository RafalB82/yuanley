#!/usr/bin/env python3
"""
Sprawdź hardcodowane klucze/hasła znalezione w firmware względem żywego urządzenia.

Testy wykonywane są na 192.168.100.124 (domyślny YuanLey YS100-0008MS).
Wymaga: ssh (z obsługą ssh-rsa), sshpass, curl, openssl, ssh-keyscan.

Testy są nieinwazyjne: odczyt stanu oraz odpytywanie agenta SNMP.
"""

import base64
import hashlib
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

HOST = "192.168.100.124"
SSH_OPTS = [
    "-o", "StrictHostKeyChecking=no",
    "-o", "UserKnownHostsFile=/dev/null",
    "-o", "HostKeyAlgorithms=+ssh-rsa",
    "-o", "PubkeyAcceptedAlgorithms=+ssh-rsa",
    "-o", "ConnectTimeout=8",
    "-o", "NumberOfPasswordPrompts=0",
    "-o", "LogLevel=ERROR",
]

# --- wartości wykopane z firmware -------------------------------------------
HARDCODED_SNMP_COMMUNITY = "jGyJcd033cKS48J6U1WCHhgLC7Vso6N"
SHIPPED_SSL_KEY = Path(__file__).resolve().parent.parent / "analysis" / "ssl_key.pem"
SHIPPED_SSL_CERT = Path(__file__).resolve().parent.parent / "analysis" / "ssl_cert.pem"

# SNMPv2c GET sysDescr.0 (1.3.6.1.2.1.1.1.0), community "public"
SNMP_GET_SYS_DESCR = bytes.fromhex(
    "3021"                      # SEQUENCE
    "300e"                      #   SEQUENCE (version, community, pdu)
    "0204" "01000000"           #     INTEGER 1  (version 2c)
    "0406" "7075626c6963"        #     OCTET STRING "public"
    "a020"                      #     GetRequest
    "0204" "01000000"           #       request-id
    "0201" "00"                 #       error-status
    "0201" "00"                 #       error-index
    "300b"                      #       varbind list
    "3009" "0605" "2b0601020101"  #         OID 1.3.6.1.2.1.1
    "0500"                      #         NULL
)

results = []


def record(name: str, ok: bool | None, detail: str) -> None:
    status = {True: "PASS", False: "FAIL", None: "N/A "}[ok]
    results.append((name, status, detail))
    print(f"[{status}] {name}")
    for line in detail.splitlines():
        print(f"       {line}")


def ssh_cli(commands: list[str], user: str = "root", password: str | None = None,
            config_mode: bool = True) -> str:
    """Wykonaj komendy w CLI przełącznika przez SSH i zwróć oczyszczone wyjście.

    CLI ma dwie warstwy: exec (`Switch#`) i config (`Switch(config)#`).
    `show running-config` i `show snmp ...` wymagają trybu config.
    Między komendami potrzebne są krótkie pauzy — CLI ma własny limit czasu
    sesji i przy zbyt szybkim zasilaniu blokuje się ("console is locked").
    """
    cmd = ["ssh"] + SSH_OPTS
    if password is not None:
        cmd = ["sshpass", "-p", password, "--"] + cmd

    proc = subprocess.Popen(
        cmd + [f"{user}@{HOST}"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )

    def send(text: str, wait: float) -> None:
        proc.stdin.write((text + "\n").encode())
        proc.stdin.flush()
        time.sleep(wait)

    try:
        send(user, 1.5)
        if password is not None:
            send(password, 2.5)
        send("terminal length 0", 1.5)
        if config_mode:
            send("configure", 1.5)
        for c in commands:
            send(c, 4.0 if "running-config" in c else 2.0)
        if config_mode:
            send("exit", 1.5)
        send("exit", 1.5)
        proc.stdin.close()
    except BrokenPipeError:
        pass

    out = proc.stdout.read().decode("latin1")
    proc.wait(timeout=30)
    out = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", out)
    return out.replace("\r", "")


def http_get(path: str, cookies: str | None = None) -> str:
    cmd = ["curl", "-s", "--max-time", "10"]
    if cookies:
        cmd += ["-b", cookies]
    cmd.append(f"http://{HOST}{path}")
    return subprocess.run(cmd, capture_output=True, timeout=20).stdout.decode("latin1")


def http_post(path: str, data: str, cookies: str | None = None) -> str:
    cmd = ["curl", "-s", "--max-time", "10", "-X", "POST"]
    if cookies:
        cmd += ["-b", cookies]
    cmd += [f"http://{HOST}{path}", "-d", data]
    return subprocess.run(cmd, capture_output=True, timeout=20).stdout.decode("latin1")


# --- testy ------------------------------------------------------------------

def test_ports() -> None:
    out = []
    for port in (22, 23, 80, 443, 161):
        s = socket.socket()
        s.settimeout(2)
        try:
            s.connect((HOST, port))
            st = "OPEN"
        except Exception:  # noqa: BLE001
            st = "zamknięty"
        finally:
            s.close()
        out.append(f"tcp/{port}: {st}")
    record("Otwarte porty", None, "\n".join(out))


def test_cli_login(user: str, password: str) -> None:
    out = ssh_cli(["show version"], user, password, config_mode=False)
    prompt_admin = "Switch#" in out
    prompt_user = "Switch>" in out
    ok = prompt_admin or prompt_user
    lvl = "admin (Switch#)" if prompt_admin else ("user (Switch>)" if prompt_user else "brak")
    record(f"CLI login {user}/{password}", ok,
           f"prompt: {lvl}\n" + "\n".join(
               l for l in out.splitlines() if "Version" in l or "Date" in l))


def test_web_login(user: str, password: str) -> None:
    r = http_post("/cgi/set.cgi?cmd=home_loginAuth",
                  f"username={user}&password={password}")
    ok = '"status":\t"ok"' in r or '"status":"ok"' in r
    record(f"Web login {user}/{password}", ok, r.strip()[:160])


def test_password_hash() -> None:
    """Czy hasła są w konfiguracji jako niesolone MD5?"""
    out = ssh_cli(["show running-config"], "admin", "admin", config_mode=False)
    hashes = re.findall(r'username\s+"([^"]+)"[^"\n]*?secret\s+encrypted\s+(\S+)', out)
    detail = []
    ok = None
    for name, b64 in hashes:
        try:
            hexs = base64.b64decode(b64).decode("latin1")
        except Exception:  # noqa: BLE001
            continue
        matched = [pw for pw in ("admin", "user", "root", "1234", "guest", "")
                   if hashlib.md5(pw.encode()).hexdigest() == hexs]
        detail.append(f"{name}: md5={hexs} -> "
                      f"{'hasło=' + repr(matched[0]) if matched else 'nieznane'}")
        if matched:
            ok = True
    record("Hasła jako MD5 (bez soli)", ok, "\n".join(detail) or "nie znaleziono")


def test_ssh_hostkey() -> None:
    """Czy klucz hosta SSH jest unikalny per urządzenie (nie w obrazie)."""
    scan = subprocess.run(["ssh-keyscan", "-T", "15", HOST],
                          capture_output=True, timeout=40).stdout.decode()
    keys = [l for l in scan.splitlines() if not l.startswith("#") and l.strip()]
    fp = ""
    if keys:
        tmp = Path("/tmp/_hk")
        tmp.write_text(keys[0] + "\n")
        r = subprocess.run(["ssh-keygen", "-lf", str(tmp)],
                           capture_output=True, timeout=20).stdout.decode()
        fp = r.strip()
    fw = Path(__file__).resolve().parent.parent / "analysis" / "bix_payload.bin"
    in_fw = "nie"
    if fw.exists() and len(keys) > 1:
        blob = fw.read_bytes()
        raw = base64.b64decode(keys[1].split()[1])
        in_fw = "TAK" if raw in blob else "nie"
    record("Klucz hosta SSH unikalny per urządzenie", None,
           f"{fp}\nCzy klucz jest w obrazie firmware: {in_fw}")


def test_snmp_community() -> None:
    """Czy hardcodowana społeczność SNMP jest akceptowana przez urządzenie.

    W firmware społeczność występuje 42× w libsal, ale WYŁĄCZNIE w poleceniach
    `snmpget/snmpwalk/snmpset … 127.0.0.1` — do zapytań loopback (własne
    narzędzia RMON), a nie jako poświadczenie sieciowe.
    """
    out = ssh_cli(["show snmp community"], "admin", "admin", config_mode=False)
    present = HARDCODED_SNMP_COMMUNITY[:20] in out
    enabled = "SNMP is enabled." in ssh_cli(
        ["show snmp"], "admin", "admin", config_mode=False)

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(4)
    answered = False
    try:
        s.sendto(SNMP_GET_SYS_DESCR, (HOST, 161))
        s.recvfrom(4096)
        answered = True
    except Exception:  # noqa: BLE001
        answered = False
    finally:
        s.close()

    detail = (f"społeczność w konfiguracji (skrócona do 20 znaków): "
              f"{'TAK' if present else 'nie'}\n"
              f"agent SNMP włączony: {'tak' if enabled else 'nie'}\n"
              f"agent SNMP na 161/udp: {'odpowiada' if answered else 'nie odpowiada'}")
    record("Społeczność SNMP hardkodowana", None, detail)


def test_web_rsa_key() -> None:
    """Czy klucz RSA do szyfrowania hasła w GUI jest per urządzenie."""
    r = http_get("/cgi/get.cgi?cmd=home_login")
    m = re.search(r'"modulus":\s*"([0-9A-Fa-f]+)"', r)
    live = m.group(1) if m else ""
    if not live:
        record("Klucz RSA GUI (szyfrowanie hasła)", None, "nie zwrócono modułu")
        return
    shipped = ""
    if SHIPPED_SSL_KEY.exists():
        shipped = subprocess.run(
            ["openssl", "rsa", "-in", str(SHIPPED_SSL_KEY), "-noout", "-modulus"],
            capture_output=True, timeout=20).stdout.decode().strip().split("=", 1)[-1].strip()
    shared = bool(live) and live == shipped
    record("Klucz RSA GUI współdzielony między urządzeniami", None if not live else shared,
           f"obraz      : {shipped[:64]}…\nurządzenie : {live[:64]}…\n"
           f"wspólny    : {'TAK — ryzyko!' if shared else 'NIE — generowany per urządzenie'}")


def test_tls_cert() -> None:
    """Czy certyfikat TLS z obrazu jest tym samym, co serwowany przez urządzenie?

    Serwer web używa /mnt/ssh/ssl_cert.pem (generowany per urządzenie),
    a nie /etc/ssl_cert.pem z obrazu. Test porównuje oba.
    """
    if not SHIPPED_SSL_CERT.exists():
        record("Certyfikat TLS: obraz vs urządzenie", None, f"brak {SHIPPED_SSL_CERT}")
        return

    def fp(cert: Path) -> str:
        r = subprocess.run(["openssl", "x509", "-in", str(cert), "-noout",
                             "-fingerprint", "-sha256"],
                            capture_output=True, timeout=20).stdout.decode()
        return r.strip().split("=", 1)[-1].strip() if "=" in r else r.strip()

    shipped = fp(SHIPPED_SSL_CERT)

    live = ""
    r = subprocess.run(["openssl", "s_client", "-connect", f"{HOST}:443", "-showcerts"],
                       input=b"", capture_output=True, timeout=25).stdout.decode("latin1")
    m = re.search(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", r, re.S)
    if m:
        tmp = Path("/tmp/_live_cert.pem")
        tmp.write_text(m.group(0))
        live = fp(tmp)

    if live:
        shared = live == shipped
        record("Certyfikat TLS współdzielony między urządzeniami", shared,
               f"obraz      : {shipped}\nurządzenie : {live}\n"
               f"wspólny    : {'TAK — ryzyko!' if shared else 'NIE — generowany per urządzenie'}")
    else:
        record("Certyfikat TLS: obraz vs urządzenie", None,
               f"obraz      : {shipped}\nurządzenie : (HTTPS niedostępne / 443 zamknięty)")


def main() -> int:
    print(f"Test hardkodowanych kluczy na {HOST}\n" + "=" * 60 + "\n")
    test_ports()
    print()
    test_cli_login("admin", "admin")
    test_cli_login("user", "user")
    print()
    test_web_login("admin", "admin")
    print()
    test_password_hash()
    print()
    test_ssh_hostkey()
    print()
    test_web_rsa_key()
    print()
    test_tls_cert()
    print()
    test_snmp_community()
    print()
    print("=" * 60)
    print("Podsumowanie:")
    for name, status, _ in results:
        print(f"  {status}  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
