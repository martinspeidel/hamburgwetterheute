"""Ton der Wochenvorschau (22,5 s): Woerter (Marimba), Swooshes, Pops beim Fuellen der Farbflaechen und Pillen-Ticks,
darunter wie beim Tagesfilm Atmo und/oder Musik (waehle_bett: Jahreszeit, Wetter der Woche, Weihnachtszeit, Fassung im Wechsel).
Die Pops richten sich nach den Tagen, die in den vier Flaechen gefuellt werden.

Die lizenzierten Swooshes liegen nur verschluesselt im Repository (siehe verschluesseln.py); der Workflow entschluesselt sie."""
import subprocess
from pathlib import Path

import datetime, random

import numpy as np

import generate as g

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


def schleife(p, dauer, ab=0.0):
    """Bett auf die gewuenschte Laenge bringen. Die Stuecke des Tagesfilms (15,25 s) blenden vorn ein und hinten aus; damit es beim
    Wiederholen keine Delle gibt, wird das Ausblenden abgeschnitten und der Rest ueber 2,5 s in den Stueckkoerper (ohne Einblenden) ueberblendet."""
    x = lies(p); ende, kopf, ueb = int(1.5 * SR), int(1.0 * SR), int(2.5 * SR)
    koerper = x[kopf:len(x) - ende]
    if len(x) < dauer * SR:
        x = x[:len(x) - ende]
        while len(x) < dauer * SR:
            k = np.linspace(0, 1, ueb)[:, None]
            x = np.concatenate([x[:-ueb], x[-ueb:] * np.cos(k * np.pi / 2) + koerper[:ueb] * np.sin(k * np.pi / 2), koerper[ueb:]])
    return blende(x[:int(dauer * SR)].copy(), .25, 1.4)


def lufs(x):
    """Integrierte Lautheit (ffmpeg ebur128) in LUFS."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128", "-f", "null", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    zeilen = [z for z in r.stderr.decode(errors="replace").splitlines() if z.strip().startswith("I:")]
    return float(zeilen[-1].split()[1])


KATEGORIE_THEMA = {"sturm": "Sturm", "nass": "Regen", "schnee": "Schnee", "frost": "Frost", "hitze": "Hitze",
                   "sonne": "Sonne", "grau": "Wolke", "gemischt": "gemischt"}


def waehle_bett(start, kategorie):
    """Fassung und Stuecke der Woche wie beim Tagesfilm (generate.tonspuren): je drei Wochen jede Fassung einmal in zufaelliger
    Reihenfolge ('atmo' = nur Atmo, 'beides' = leisere Atmo mit Musik, 'musik' = nur Musik). Die Atmo passt zu Wetter und Jahreszeit
    (die Hafen-Tonspur des Tagesfilms enthaelt dessen Swooshes und entfaellt), die Musik zur Jahreszeit; Sturm, Regen und
    Weihnachtszeit haben eigene Stuecke. Aus der Woche berechnet: ein zweiter Lauf ergibt denselben Ton.
    Rueckgabe: ((Atmo-Datei oder None, Musik-Datei oder None), Beschreibung)"""
    woche = start.toordinal() // 7
    block, stelle = divmod(woche, 3)
    fassungen = list(g.BETT)
    random.Random(block).shuffle(fassungen)
    fassung = fassungen[stelle]
    th = KATEGORIE_THEMA.get(kategorie, "gemischt")
    jahreszeit = ("winter", "fruehling", "sommer", "herbst")[start.month % 12 // 3]
    atmo = musik = None
    if fassung != "musik":
        atmo = "atmo/" + g.natur_atmo(jahreszeit, th, start, fassung == "beides") + ("_leise" if fassung == "beides" else "") + ".m4a"
    if fassung != "atmo":
        lieder = g.MUSIK[jahreszeit][fassung == "musik"]
        stueck = lieder[(block + (fassung == "musik")) % len(lieder)]
        if th == "Sturm":
            stueck = g.STURM
        elif th == "Regen" and woche % 2 == 0:
            stueck = g.REGEN[woche // 2 % len(g.REGEN)]
        if g.weihnachtszeit(start) and block % 2 == 0:
            stueck = g.WEIHNACHT[(block // 2 + (fassung == "musik")) % len(g.WEIHNACHT)]
        musik = f"musik/{stueck}.m4a"
    return (atmo, musik), f"{fassung}: Atmo {atmo or '-'}, Musik {musik or '-'}"


def tick(k):                              # rauschfrei: abklingende Sinustoene, wie der tiefe Tabellen-Tick
    tt = np.arange(int(.11 * SR)) / SR; f = 2 ** (k / 24)
    y = sum(a * np.sin(2 * np.pi * hz * f * tt) * np.exp(-tt / tau) for hz, a, tau in ((195, .5, .022), (307, 1.0, .020), (563, .6, .012), (1126, .12, .006)))
    y *= np.minimum(1, tt / .0015); return np.stack([y, y], 1)


def baue_ton(flaechen, ziel, bett=(None, "musik/holizna_winter_first_snow.m4a")):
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
    swo(.45, 1.5, 8.95, -13, 1)              # Tabelle faehrt Zeile fuer Zeile aus dem Bild
    swo(4.75, 5.8, 9.8, -9)                  # Sonne, Wolken, Regen, Wind fahren ein
    swo(.45, 1.5, 15.875, -11, -2)           # Balken schieben sich zusammen
    for i in range(7):                       # Temperaturpillen wachsen, Tonleiter hoch
        setz(s, norm(tick(i * 4), -13), 16.5 + .1333 * i + .2)
    # Bett darunter: Atmo ab Anfang, Musik ab 3,2 s (nach dem Vorspann)
    atmo, musik = bett
    if atmo:
        setz(s, schleife(A / atmo, DAUER), 0)
    if musik:
        lang = A / musik.replace('musik/', 'musik/woche/')      # vom Original frisch geschnitten (19,8 s), sonst das 15-s-Stueck als Schleife
        m = schleife(lang if lang.exists() else A / musik, DAUER - 3.2, ab=0)
        m *= db(-24 if not atmo else -26.5) / np.sqrt((m ** 2).mean())
        setz(s, m, 3.2)
    # Lautheit wie die abgenommene Fassung (-18 LUFS), Spitzen begrenzt
    s *= db(-18.1 - lufs(s))
    s = np.clip(s, -.79, .79) if np.abs(s).max() > .79 else s
    raw = Path(ziel).with_suffix(".raw")
    s.astype(np.float32).tofile(raw)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw),
                    "-c:a", "aac", "-b:a", "256k", str(ziel)], check=True)
    raw.unlink()
    return n


if __name__ == "__main__":
    import json, sys
    W = json.load(open(sys.argv[1], encoding="utf-8"))
    b, text = waehle_bett(datetime.date.fromisoformat(W["start"]), W["kategorie"])
    print(text)
    print("Pops:", baue_ton(W["flaechen"], sys.argv[2], b))
