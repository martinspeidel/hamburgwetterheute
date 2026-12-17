"""Verschluesselt die Tonspuren mit den lizenzierten Swooshes fuer das oeffentliche Repository.

Selbst ausfuehren. Das Passwort wird neu erzeugt, nicht angezeigt und nirgends gespeichert: es landet nur in der
Zwischenablage, von dort kommt es als Secret SWOOSH_KEY zu GitHub. Geht es verloren, einfach neu ausfuehren,
Secret ersetzen und die .enc-Dateien neu hochladen. Die offenen .m4a bleiben nur lokal (.gitignore)."""
import os
import secrets
import shutil
import subprocess
from pathlib import Path

TON = Path(__file__).parent / "assets" / "ton"
DATEIEN = ("swooshes.m4a", "spur.m4a", "atmo_leise.m4a")   # alle drei enthalten die Swooshes
OPENSSL = shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe"


def openssl(*args, key):
    subprocess.run([OPENSSL, "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-pass", "env:SWOOSH_KEY", *args],
                   check=True, env={**os.environ, "SWOOSH_KEY": key})


def main():
    key = secrets.token_urlsafe(32)
    for name in DATEIEN:
        klar, geheim = TON / name, TON / (name + ".enc")
        openssl("-salt", "-in", str(klar), "-out", str(geheim), key=key)
        probe = subprocess.run([OPENSSL, "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-pass", "env:SWOOSH_KEY",
                                "-in", str(geheim)], check=True, capture_output=True, env={**os.environ, "SWOOSH_KEY": key}).stdout
        if probe != klar.read_bytes():
            raise SystemExit(f"Probe fehlgeschlagen: {name}")
        print(f"verschluesselt und geprueft: {geheim.name}")
    subprocess.run("clip", input=key.encode("ascii"), check=True)
    print("\nDas Passwort liegt jetzt in der Zwischenablage.")
    print("GitHub > Settings > Secrets and variables > Actions > New repository secret")
    print("Name: SWOOSH_KEY   Wert: Strg+V")


if __name__ == "__main__":
    main()
