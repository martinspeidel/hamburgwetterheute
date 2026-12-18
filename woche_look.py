"""Hintergrund und Overlays der Wochenvorschau: dieselben Verlaeufe und Effekte wie im Tagesvideo (generate.THEMEN, effekte.py).

Die Woche bekommt ein Thema aus ihrer Wochenart (woche_daten.wochenart) und den Tageswerten."""
import datetime

import effekte
import generate as g

# Wochenart -> Thema des Tagesvideos
ART_THEMA = {"hitze": "Hitze", "schnee": "Schnee", "sturm": "Sturm", "nass": "Regen", "frost": "Frost",
             "sonne": "Sonne_Wolke", "grau": "Wolke", "gemischt": "gemischt"}
DUNKLER = 0.45      # unten Richtung oben mischen: die Windfarbe (hellblau) muss auf dem Hintergrund lesbar bleiben


def thema_fuer(W):
    """-> (Themenname, oben, unten, dunkle Schrift)"""
    name = ART_THEMA.get(W["kategorie"], "gemischt")
    oben, unten, dunkel = g.THEMEN[name]
    if not dunkel:
        unten = sum(round(((unten >> s) & 255) * (1 - DUNKLER) + ((oben >> s) & 255) * DUNKLER) << s for s in (16, 8, 0))
    return name, oben, unten, dunkel


def effekte_fuer_woche(W):
    """Overlays: Schnee, Regen (mit Blitzen bei Gewitter), Stuerme, Frost - wie im Tagesvideo, ohne Anlaesse."""
    art, namen = W["kategorie"], W.get("namen", [])
    start = datetime.date.fromisoformat(W["start"])
    herbst = start.month in (9, 10, 11)
    if art == "schnee":
        return ["schnee"] + (["windig"] if max(W.get("wind", [0])) >= g.SCHNEE_WIND else [])
    if art == "nass":
        return ["regen"] + (["blitz"] if "Gewitter" in namen else [])
    if art == "sturm":
        return ["sturm" if herbst else "boeen"]
    if art == "frost":
        return ["frost"]
    return []
