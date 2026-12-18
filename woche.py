"""Wochenvorschau fuer Hamburg: Daten (DWD ueber Bright Sky) holen, pruefen, Ton und Film bauen, Caption schreiben.

    python woche.py               # echte Vorhersage fuer die Woche ab dem kommenden Montag
    python woche.py --offline     # zuletzt geladene Woche aus out/woche_daten.json

Ergebnis in out/: woche.mp4 (Film), woche.png (Titelbild = erstes Bild mit den grossen Woertern), caption_woche.txt."""
import argparse, datetime, os, sys

import generate as g
import woche_daten as wd
import wochenwoerter as ww
from render_woche import render_woche, COVER_BILD, FPS, REIHEN
from woche_ton import baue_ton, waehle_bett

OUT = g.OUT


def pruefe(W):
    """Nichts posten, wenn die Woche unplausibel aussieht."""
    for k in ("symbole", "hi", "lo", "tage"):
        if len(W[k]) != 7:
            raise RuntimeError(f"{k}: {len(W[k])} statt 7 Tage")
    for i in range(7):
        if not (-25 <= W["lo"][i] <= W["hi"][i] <= 42):
            raise RuntimeError(f"Unplausible Temperaturen am Tag {i + 1}: {W['lo'][i]} / {W['hi'][i]}")
    for k in REIHEN:
        if k not in W["flaechen"]:
            raise RuntimeError(f"Flaeche {k} fehlt")


def baue_caption(W):
    start = datetime.date.fromisoformat(W["start"])
    ende = start + datetime.timedelta(days=6)
    mon = lambda d: wd.MONATE[d.month - 1]
    tage = [(wd.WOCHENTAGE[i], W["lo"][i], W["hi"][i]) for i in range(7)]
    namen = {"sonne": ww.flaechenwort("sonne"), "wolken": "Wolken", "naesse": ww.flaechenwort("naesse", W["schnee"]), "wind": "Wind"}
    flaechen = sorted(((namen[k], len(W["flaechen"][k])) for k in REIHEN if W["flaechen"][k]), key=lambda f: -f[1])
    return ww.caption(W["kategorie"], ww.woche_von(start), f"{start.day}. {mon(start)}", f"{ende.day}. {mon(ende)}", tage, flaechen)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="zuletzt geladene Woche aus out/woche_daten.json benutzen")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    W = wd.lade_woche(offline=a.offline) if a.offline else g.mit_neuversuch(wd.lade_woche)
    pruefe(W)
    print("Woche:", W["datum"], "| Art:", W["kategorie"])
    for i in range(7):
        print(f"  {wd.WOCHENTAGE[i][:2]} {W['namen'][i]:12s} {W['hi'][i]:3d}/{W['lo'][i]:3d}°  Wind {W['wind'][i]:2d} km/h  {W['tage'][i]}")
    ton = OUT / "woche_ton.m4a"
    bett, text = waehle_bett(datetime.date.fromisoformat(W["start"]), W["kategorie"])
    print("Ton:", text)
    print("Pops:", baue_ton(W["flaechen"], ton, bett))
    render_woche(W, ton, OUT / "woche.mp4", OUT / "woche.png", OUT)
    (OUT / "caption_woche.txt").write_text(baue_caption(W), encoding="utf-8")
    # Zeitpunkt des Titelbilds fuer Instagram (Millisekunden im Video)
    (OUT / "titelbild_ms.txt").write_text(str(round(COVER_BILD * 1000 / FPS)), encoding="utf-8")
    print("OK", OUT / "woche.mp4")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:   # nichts posten, wenn etwas nicht stimmt
        print("FEHLER:", e, file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::error::{e}")
        sys.exit(1)
