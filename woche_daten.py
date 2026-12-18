"""Echte Wetterdaten fuer die Wochenvorschau (DWD MOSMIX ueber Bright Sky, wie das Tagesvideo).

lade_woche()  -> Woche ab dem kommenden Montag (am Sonntag: morgen) mit allem, was der Film braucht:
  symbole  Symbolnummern der Wochenansicht (wie im Tagesvideo: 0 Sonne, 1 Sonne+Wolke, 2 Wolke, 3 Regen, 4 Schnee ...)
  hi, lo   Hoechst-/Tiefstwert je Tag
  tage     Wetterart je Tag fuer die Wortliste (TAGESWOERTER in wochenwoerter.py)
  flaechen {'sonne': [Tage], 'wolken': [...], 'naesse': [...], 'wind': [...]}  Tage 0 = Montag
  kategorie Wochenart fuer Spruch und Caption
Mit --offline wird die zuletzt geladene Woche aus woche_daten.json benutzt.
"""
import datetime, json, pathlib, sys, urllib.request

HIER = pathlib.Path(__file__).parent
CACHE = HIER / "out" / "woche_daten.json"
import generate as g   # Regeln des Tagesvideos: waehle_symbol, ereignis, Schwellen
import wochenwoerter as ww

SYMBOL_NR = {"Sonne": 0, "Sonne_Wolke": 1, "Wolke": 2, "Regen": 3, "Schnee": 4, "Gewitter": 5, "Nebel": 6, "Schneeregen": 8}
WIND_FLAECHE = ww.WIND_AB      # km/h Tagesmittel (6-20 Uhr): ab hier bekommt der Tag einen blauen Punkt
STURM_WORT = g.STURM_AB        # km/h Tagesmittel: ab hier heisst der Tag "Sturm"
NASS = ("Regen", "Schneeregen", "Schnee", "Gewitter")
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]


def naechster_montag(heute=None):
    heute = heute or datetime.datetime.now(g.TZ).date()
    return heute + datetime.timedelta(days=7 - heute.weekday())


def hole_stunden(start):
    ende = start + datetime.timedelta(days=7)
    url = (f"https://api.brightsky.dev/weather?lat={g.HAMBURG_LAT}&lon={g.HAMBURG_LON}&date={start.isoformat()}"
           f"&last_date={ende.isoformat()}&tz=Europe%2FBerlin")
    req = urllib.request.Request(url, headers={"User-Agent": "hamburg-wetter-reel"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["weather"]


def tag_auswerten(stunden):
    """Ein Tag aus seinen 24 Stundenwerten."""
    tag_h = [h for h in stunden if 6 <= int(h["timestamp"][11:13]) <= 20 and h.get("icon")]
    if len(tag_h) < 12:
        raise RuntimeError("zu wenige Stundenwerte")
    sym = g.waehle_symbol([h["icon"] for h in tag_h])
    temps = [h["temperature"] for h in stunden if h.get("temperature") is not None]
    winde = [h["wind_speed"] for h in tag_h if h.get("wind_speed") is not None]
    wind = sum(winde) / len(winde) if winde else 0
    ereignisse = [g.ereignis(h, stunden[max(0, i - 3):i]) for i, h in enumerate(stunden)
                  if 6 <= int(h["timestamp"][11:13]) <= 20 and h.get("icon")]
    return dict(symbol=sym, hi=max(temps), lo=min(temps), wind=wind, ereignisse=ereignisse,
                mm_max=max((h.get("precipitation") or 0) for h in tag_h))


def wetterart(t):
    """Wetterart fuer die Wortliste (Schluessel von TAGESWOERTER); Vorrang wie in der Liste."""
    e, sym, hi = t["ereignisse"], t["symbol"], t["hi"]
    if e.count("Glätte") >= 2:
        return "glatt"
    if t["wind"] >= STURM_WORT or e.count("Sturm") >= 2:
        return "sturm"
    if sym in ("Schnee", "Schneeregen"):
        return "schnee"
    if sym == "Gewitter" or e.count("Starkregen"):
        return "starkregen"
    if sym == "Regen":
        return "niesel" if t["mm_max"] <= g.NIESEL_MM else "regen"
    if hi >= g.EXTREMHITZE_GRAD:
        return "extremhitze"
    if hi >= g.HITZE_GRAD:
        return "hitze"
    if hi <= 0:
        return "frost"
    if sym in ("Sonne", "Sonne_Wolke"):
        return "warm" if hi >= 20 else "kalt" if hi <= 3 else "sonne"
    return "warm" if hi >= 22 else "kalt" if hi <= 3 else "grau"


def wochenart(tage):
    n = lambda *k: sum(1 for t in tage if wetterart(t) in k)
    if n("hitze", "extremhitze") >= 2:
        return "hitze"
    if n("schnee") >= 2:
        return "schnee"
    if n("sturm") >= 2:
        return "sturm"
    if sum(1 for t in tage if t["symbol"] in NASS) >= 4:
        return "nass"
    if n("frost", "glatt") >= 3:
        return "frost"
    if sum(1 for t in tage if t["symbol"] in ("Sonne", "Sonne_Wolke")) >= 4:
        return "sonne"
    if sum(1 for t in tage if t["symbol"] in ("Wolke", "Nebel")) >= 4:
        return "grau"
    return "gemischt"


def datum_text(start):
    ende = start + datetime.timedelta(days=6)
    if start.month == ende.month:
        return f"Vorschau für Hamburg, {start.day}. bis {ende.day}. {MONATE[ende.month - 1]}"
    return f"Vorschau für Hamburg, {start.day}. {MONATE[start.month - 1][:3]}. bis {ende.day}. {MONATE[ende.month - 1][:3]}."


def lade_woche(offline=False, start=None):
    if offline and CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))
    start = start or naechster_montag()
    alle = hole_stunden(start)
    tage = []
    for d in range(7):
        tag = (start + datetime.timedelta(days=d)).isoformat()
        st = [h for h in alle if h["timestamp"].startswith(tag)]
        if len(st) < 20:
            raise RuntimeError(f"Unvollstaendige Stundenwerte fuer {tag}")
        tage.append(tag_auswerten(st))
    flaechen = {
        "sonne": [i for i, t in enumerate(tage) if t["symbol"] in ("Sonne", "Sonne_Wolke")],
        "wolken": [i for i, t in enumerate(tage) if t["symbol"] in ("Wolke", "Nebel", "Sonne_Wolke")],
        "naesse": [i for i, t in enumerate(tage) if t["symbol"] in NASS],
        "wind": [i for i, t in enumerate(tage) if t["wind"] >= WIND_FLAECHE],
    }
    daten = dict(
        start=start.isoformat(), datum=datum_text(start), kategorie=wochenart(tage),
        symbole=[SYMBOL_NR[t["symbol"]] for t in tage], namen=[t["symbol"] for t in tage],
        hi=[round(t["hi"]) for t in tage], lo=[round(t["lo"]) for t in tage],
        wind=[round(t["wind"]) for t in tage], tage=[wetterart(t) for t in tage], flaechen=flaechen,
        schnee=any(t["symbol"] in ("Schnee", "Schneeregen") for t in tage))
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    return daten


if __name__ == "__main__":
    w = lade_woche(offline="--offline" in sys.argv)
    print(w["datum"], "| Woche:", w["kategorie"])
    for i in range(7):
        print(f"{WOCHENTAGE[i][:2]}  {w['namen'][i]:12s} {w['hi'][i]:3d}/{w['lo'][i]:3d}°  Wind {w['wind'][i]:2d} km/h  Art: {w['tage'][i]}")
    print("Flächen:", w["flaechen"])
