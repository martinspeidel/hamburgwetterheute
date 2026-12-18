"""Ton der Wochenvorschau (22,5 s): Woerter (Marimba), Swooshes, Pops beim Fuellen der Farbflaechen,
Pillen-Ticks und leise Musik (HoliznaCC0, CC0). Die Pops richten sich nach den Tagen, die in den vier Flaechen gefuellt werden.

Die lizenzierten Swooshes liegen nur verschluesselt im Repository (siehe verschluesseln.py); der Workflow entschluesselt sie."""
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent
A = ROOT / "assets"
SR = 48000
DAUER = 22.5
LEITER = [0, 2, 4, 7, 9, 12, 14]          # Pentatonik
REIHEN = ("sonne", "wolken", "naesse", "wind")


def lies(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(float).copy()


def db(x): return 10 ** (x / 20)
def norm(x, spitze): return x / max(1e-9, np.abs(x).max()) * db(spitze)


def hoehe(x, halbtoene):                  # umspulen: hoeher und kuerzer
    f = 2 ** (halbtoene / 12); n = int(len(x) / f); i = np.arange(n) * f
    return np.stack([np.interp(i, np.arange(len(x)), x[:, c]) for c in range(2)], 1)


def spitze_bei(x):                        # Zeitpunkt der groessten Energie
    e = np.convolve((x ** 2).sum(1), np.ones(2400) / 2400, "same"); return np.argmax(e) / SR


def setz(spur, x, t):
    i = int(t * SR); a = max(0, -i); i = max(0, i); n = min(len(x) - a, len(spur) - i)
    if n > 0: spur[i:i + n] += x[a:a + n]


def blende(x, ein, aus):
    n, m = int(ein * SR), int(aus * SR)
    if n: x[:n] *= np.linspace(0, 1, n)[:, None]
    if m: x[-m:] *= np.linspace(1, 0, m)[:, None]
    return x


def tick(k):                              # rauschfrei: abklingende Sinustoene, wie der tiefe Tabellen-Tick
    tt = np.arange(int(.11 * SR)) / SR; f = 2 ** (k / 24)
    y = sum(a * np.sin(2 * np.pi * hz * f * tt) * np.exp(-tt / tau) for hz, a, tau in ((195, .5, .022), (307, 1.0, .020), (563, .6, .012), (1126, .12, .006)))
    y *= np.minimum(1, tt / .0015); return np.stack([y, y], 1)


def baue_ton(flaechen, ziel):
    """flaechen: {'sonne': [Tage], 'wolken': [...], 'naesse': [...], 'wind': [...]}; schreibt eine AAC-Datei nach ziel."""
    s = np.zeros((int(DAUER * SR), 2))
    sw = lies(A / "ton/swooshes.m4a")

    def swo(a, b, t, pegel, hz=0):
        x = blende(sw[int(a * SR):int(b * SR)].copy(), .02, .08)
        if hz: x = hoehe(x, hz)
        x = norm(x, pegel); setz(s, x, t - spitze_bei(x))

    # Vorspann: Woerter wandern ein, Tabelle laeuft an
    x = blende(sw[int(.45 * SR):int(1.5 * SR)].copy(), .02, .08); x = norm(x, -12); setz(s, x, 3.1 + .55 - spitze_bei(x))
    setz(s, norm(lies(A / "ton/tabelle.wav"), -17), 3.95)
    s *= db(3)
    for i in range(7):
        setz(s, blende(norm(lies(A / f"ton/woche/s{i}.flac"), -8)[:int(1.2 * SR)].copy(), 0, .4), i * .28)
    # Farbflaechen fuellen sich: ein Pop je Tag, die Tonleiter hoch
    pop = lies(A / "ton/woche/pop.flac")
    start, n = 567 / 60, 0
    for k, name in enumerate(REIHEN):
        tage = flaechen[name]
        for i in tage:
            setz(s, norm(hoehe(pop, LEITER[n % len(LEITER)]), -10), start + (2.0 + .8 * k + .0933 * i) + (.2533 if i - 1 in tage else 0)); n += 1
    swo(4.75, 5.8, 9.8, -9)                  # weisse Flaeche faehrt ein
    swo(.45, 1.5, 15.875, -11, -2)           # Balken schieben sich zusammen
    for i in range(7):                       # Temperaturpillen wachsen, Tonleiter hoch
        setz(s, norm(tick(i * 4), -13), 16.5 + .1333 * i + .2)
    # leise Musik ab 3,2 s
    ab = 3.2
    m = lies(A / "musik/holizna_winter_first_snow_woche.m4a")[:int((DAUER - ab) * SR)].copy()
    m *= db(-24) / np.sqrt((m ** 2).mean()); m = blende(m, .7, 1.6)
    setz(s, m, ab)
    s *= db(-2.0) / np.abs(s).max()
    raw = Path(ziel).with_suffix(".raw")
    s.astype(np.float32).tofile(raw)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw),
                    "-c:a", "aac", "-b:a", "256k", str(ziel)], check=True)
    raw.unlink()
    return n


if __name__ == "__main__":
    import json, sys
    w = json.load(open(sys.argv[1], encoding="utf-8"))["flaechen"]
    print("Pops:", baue_ton(w, sys.argv[2]))
