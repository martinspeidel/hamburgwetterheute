#!/usr/bin/env python3
"""Holt das Wetter fuer Hamburg + Umland, prueft es, baut ein Reel (1080x1920 MP4).

Aufruf:  python generate.py            -> out/wetter.mp4 + out/wetter.png
         python generate.py --demo     -> feste Beispielwerte (Test ohne Internet)
Bricht mit Fehlercode ab, wenn Daten fehlen oder unplausibel sind (dann wird nichts gepostet).
"""
import argparse, json, re, subprocess, sys, urllib.request, base64
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parent
OUT = ROOT / "out"
TZ = ZoneInfo("Europe/Berlin")

# Name, Latitude, Longitude, Position relativ zur Kartenmitte (px im 1080x1920-Bild)
ORTE = [
    ("PINNEBERG",   53.666, 9.798,  -300, -100),
    ("ELMSHORN",    53.753, 9.654,  -270, -380),
    ("NORDERSTEDT", 53.706, 9.998,    40, -365),
    ("AHRENSBURG",  53.674, 10.237,  290, -230),
    ("HAMBURG",     53.551, 9.994,     0,  -10),
    ("GEESTHACHT",  53.436, 10.375,  295,  185),
    ("BUCHHOLZ",    53.327, 9.874,   -30,  310),
]
CX, CY = 540, 1000  # Kartenmitte im Bild

WOCHENTAGE = ["MONTAG", "DIENSTAG", "MITTWOCH", "DONNERSTAG", "FREITAG", "SAMSTAG", "SONNTAG"]
MONATE = ["JANUAR", "FEBRUAR", "MÄRZ", "APRIL", "MAI", "JUNI", "JULI", "AUGUST",
          "SEPTEMBER", "OKTOBER", "NOVEMBER", "DEZEMBER"]


# Bright Sky liefert die offenen DWD-Daten (MOSMIX-Vorhersage) als einfache JSON-Schnittstelle.
# Wichtigkeit der Symbole: das schlimmste Wetter zwischen 6 und 20 Uhr gewinnt.
RANG = ["clear-day", "clear-night", "partly-cloudy-day", "partly-cloudy-night", "cloudy",
        "wind", "fog", "rain", "sleet", "snow", "hail", "thunderstorm"]
SYMBOL = {"clear-day": "Sonne", "clear-night": "Sonne", "partly-cloudy-day": "Sonne_Wolke",
          "partly-cloudy-night": "Sonne_Wolke", "cloudy": "Wolke", "wind": "Wolke", "fog": "Nebel",
          "rain": "Regen", "sleet": "Regen", "snow": "Schnee", "hail": "Gewitter", "thunderstorm": "Gewitter"}


SCHWERE = ["Sonne", "Sonne_Wolke", "Wolke", "Nebel", "Regen", "Schnee", "Gewitter"]   # aufsteigend "schlechter"


def waehle_symbol(icons):
    """Tagessymbol aus den Stunden-Icons (6-20 Uhr): das haeufigste Wetter gewinnt,
    bei Gleichstand das schlechtere; Gewitter schon ab 2 Stunden."""
    from collections import Counter
    zaehler = Counter(SYMBOL[i] for i in icons)
    if zaehler["Gewitter"] >= 2:
        return "Gewitter"
    return max(zaehler, key=lambda s: (zaehler[s], SCHWERE.index(s)))


def hole_ort(lat, lon, heute):
    from datetime import timedelta
    morgen = (datetime.fromisoformat(heute) + timedelta(days=1)).date().isoformat()
    url = (f"https://api.brightsky.dev/weather?lat={lat}&lon={lon}&date={heute}"
           f"&last_date={morgen}&tz=Europe%2FBerlin")
    req = urllib.request.Request(url, headers={"User-Agent": "hamburg-wetter-reel"})
    with urllib.request.urlopen(req, timeout=30) as r:
        w = json.load(r)["weather"]
    tag = [h for h in w if h["timestamp"].startswith(heute)]
    if len(tag) < 20 or any(h["temperature"] is None for h in tag):
        raise RuntimeError("Unvollstaendige Stundenwerte")
    tag_h = [h for h in tag if 6 <= int(h["timestamp"][11:13]) <= 20 and h.get("icon")]
    if not tag_h:
        raise RuntimeError("Keine Symbole fuer den Tag")
    sym_tag = waehle_symbol([h["icon"] for h in tag_h])
    winde = [h["wind_speed"] for h in tag_h if h.get("wind_speed") is not None]     # km/h
    feuchten = [h["relative_humidity"] for h in tag_h if h.get("relative_humidity") is not None]
    if not winde or not feuchten:
        raise RuntimeError("Keine Wind- oder Feuchtewerte fuer den Tag")
    return (min(h["temperature"] for h in tag), max(h["temperature"] for h in tag), sym_tag,
            sum(winde) / len(winde), sum(feuchten) / len(feuchten))


def hole_daten():
    heute = datetime.now(TZ).date().isoformat()
    ergebnis = []
    for name, lat, lon, x, y in ORTE:
        tmin, tmax, sym, wind, feuchte = hole_ort(lat, lon, heute)
        ergebnis.append(dict(name=name, x=x, y=y, tmin=tmin, tmax=tmax, symbol=sym, wind=wind, feuchte=feuchte))
    return ergebnis


def demo_daten():
    beispiel = [("Wolke", 3, 8), ("Wolke", 3, 7), ("Regen", 3, 7), ("Schnee", 2, 7),
                ("Sonne_Wolke", 4, 8), ("Nebel", 2, 7), ("Gewitter", 2, 8)]
    return [dict(name=o[0], x=o[3], y=o[4], tmin=b[1], tmax=b[2], symbol=b[0], wind=18, feuchte=82)
            for o, b in zip(ORTE, beispiel)]


def pruefe(daten):
    monat = datetime.now(TZ).month
    for d in daten:
        for t in (d["tmin"], d["tmax"]):
            if t is None or not (-30 <= t <= 42):
                raise RuntimeError(f"Unplausible Temperatur bei {d['name']}: {t}")
        if d["tmin"] > d["tmax"]:
            raise RuntimeError(f"Tiefst > Hoechst bei {d['name']}")
        if not (0 <= d["wind"] <= 150):
            raise RuntimeError(f"Unplausible Windgeschwindigkeit bei {d['name']}: {d['wind']}")
        if not (0 <= d["feuchte"] <= 100):
            raise RuntimeError(f"Unplausible Luftfeuchte bei {d['name']}: {d['feuchte']}")
    # Gegenprobe: alle Orte duerfen nicht stark auseinanderliegen (Hamburg ist klein)
    if max(d["tmax"] for d in daten) - min(d["tmax"] for d in daten) > 8:
        raise RuntimeError("Hoechstwerte der Orte liegen unplausibel weit auseinander")


def fmt(t):
    r = int(round(t))
    return ("−%d" % abs(r) if r < 0 else str(r)) + "°"


def lade_symbole():
    """Liest die Symbolgruppen (Wetter_*) ohne ihre Position aus symbole.svg."""
    import xml.etree.ElementTree as ET
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.parse(ROOT / "assets/symbole.svg").getroot()
    symbole = {}
    for g in root.iter("{http://www.w3.org/2000/svg}g"):
        gid = g.get("id", "")
        if gid.startswith("Wetter_"):
            inner = "".join(ET.tostring(c, encoding="unicode") for c in g)
            inner = inner.replace(' xmlns="http://www.w3.org/2000/svg"', "")
            symbole[gid[len("Wetter_"):]] = inner
    return symbole


def lade_karte():
    k = (ROOT / "assets/karte.svg").read_text(encoding="utf-8")
    k = re.sub(r'<g id="Hintergrund">.*?</g>', "", k, flags=re.S)
    inner = re.search(r"<svg[^>]*>(.*)</svg>", k, flags=re.S).group(1)
    inner = re.sub(r"<style>.*?</style>", "", inner, flags=re.S)
    return inner


def baue_svg(daten):
    jetzt = datetime.now(TZ)
    datum = f"{WOCHENTAGE[jetzt.weekday()]} · {jetzt.day}. {MONATE[jetzt.month-1]} {jetzt.year}"
    font = base64.b64encode((ROOT / "assets/HostGrotesk.ttf").read_bytes()).decode()
    symbole = lade_symbole()
    teile = []
    for d in daten:
        px, py = CX + d["x"], CY + d["y"]
        sym = symbole[d["symbol"]]
        teile.append(f'<g transform="translate({px} {py}) scale(1.15)">{sym}</g>')
        teile.append(f'<text x="{px}" y="{py+98}" class="n">{d["name"]}</text>')
        teile.append(f'<text x="{px}" y="{py+152}" class="t">{fmt(d["tmin"])} / {fmt(d["tmax"])}</text>')
    karte = (f'<g transform="translate({CX-300} {CY-300}) scale(0.6)">{lade_karte()}</g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920">
<style>
@font-face {{ font-family:"HG"; src:url(data:font/ttf;base64,{font}); font-weight:100 900; }}
text {{ font-family:"HG",sans-serif; fill:#13283D; text-anchor:middle; }}
.h {{ font-size:120px; font-weight:500; letter-spacing:10px; }}
.d {{ font-size:48px; font-weight:500; letter-spacing:2px; }}
.n {{ font-size:32px; font-weight:500; letter-spacing:3px; paint-order:stroke; stroke:#EEF1F3; stroke-width:8px; stroke-linejoin:round; }}
.t {{ font-size:54px; font-weight:500; paint-order:stroke; stroke:#EEF1F3; stroke-width:10px; stroke-linejoin:round; }}
.q {{ font-size:22px; font-weight:400; fill:#4A5F72; }}
</style>
<rect width="1080" height="1920" fill="#EEF1F3"/>
{karte}
<text x="540" y="380" class="h">HAMBURG</text>
<text x="540" y="470" class="d">{datum}</text>
{"".join(teile)}
<text x="540" y="1540" class="q">Wetterdaten: Deutscher Wetterdienst (Vorhersage)</text>
<text x="540" y="1572" class="q">Karte: © OpenStreetMap-Mitwirkende</text>
</svg>'''


def render(svg, png, mp4):
    from playwright.sync_api import sync_playwright
    html = OUT / "frame.html"
    html.write_text(f'<html><body style="margin:0">{svg}</body></html>', encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(html.as_uri())
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(png))
        b.close()
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(png), "-t", "7",
        "-vf", "zoompan=z='1+0.0003*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=210:s=1080x1920:fps=30,"
               "fade=t=in:st=0:d=0.6,format=yuv420p",
        "-c:v", "libx264", "-movflags", "+faststart", str(mp4)], check=True)


TEXTE = {  # Symbol -> (Ueberschrift, Satz fuers Umland)
    "Sonne": ("Sonniger Start in den Tag ☀️", "Viel Sonne im ganzen Raum Hamburg."),
    "Sonne_Wolke": ("Sonne und Wolken im Wechsel ⛅", "Ein Mix aus Sonne und Wolken."),
    "Wolke": ("Bewölkter Tag ☁️", "Es bleibt meist grau und bewölkt."),
    "Regen": ("Regenschirm nicht vergessen ☔", "Es regnet im ganzen Raum Hamburg, nimm den Schirm mit."),
    "Schnee": ("Schnee in Hamburg ❄️", "Es schneit, Vorsicht auf glatten Wegen."),
    "Gewitter": ("Gewitter möglich ⛈️", "Gewittergefahr, bleib im Zweifel drinnen."),
    "Nebel": ("Nebliger Tag 🌫️", "Es ist neblig, fahr vorsichtig."),
    "Mond": ("Klare Nacht 🌙", "Der Himmel ist klar."),
}


SAETZE = {  # Symbol -> Satz fuers Video (zwei Zeilen, kurz und gross)
    "Sonne": "Heute scheint\ndie Sonne",
    "Sonne_Wolke": "Mal Sonne,\nmal Wolken",
    "Wolke": "Heute bleibt\nes grau",
    "Regen": "Nimm heute\nden Schirm mit",
    "Schnee": "Heute fällt\nSchnee",
    "Gewitter": "Heute kann es\ngewittern",
    "Nebel": "Heute ist es\nneblig",
    "Mond": "Klare Nacht",
}


SATZ_STATT_HAMBURG = False   # True: oben Satz zum Wetter + Symbol, False: Titel "Hamburg"


def haupt_symbol(daten):
    from collections import Counter
    return Counter(d["symbol"] for d in daten).most_common(1)[0][0]


def baue_caption(daten, jetzt):
    """Regelbasierte Caption aus den Wetterdaten (keine KI, keine Token)."""
    from collections import Counter
    haeufigstes = Counter(d["symbol"] for d in daten).most_common(1)[0][0]
    kopf, satz = TEXTE.get(haeufigstes, ("Das Wetter heute", ""))
    hh = next(d for d in daten if d["name"] == "HAMBURG")
    warm = max(daten, key=lambda d: d["tmax"])
    kalt = min(daten, key=lambda d: d["tmin"])
    tag = WOCHENTAGE[jetzt.weekday()].capitalize()
    monat = MONATE[jetzt.month - 1].capitalize()
    zeilen = [
        f"{kopf}",
        f"{tag}, {jetzt.day}. {monat}: In Hamburg {fmt(hh['tmin'])} bis {fmt(hh['tmax'])}.",
        satz,
    ]
    if warm["tmax"] - kalt["tmax"] >= 1.5:
        zeilen.append(f"Am mildesten: {warm['name'].capitalize()} mit {fmt(warm['tmax'])}.")
    zeilen += ["", "Tief / Hoch in °C", "Quelle: Deutscher Wetterdienst (DWD)",
               "", "#hamburg #hamburgwetter #wetter #wetterheute #moin #hamburgliebe #norddeutschland"]
    return "\n".join(zeilen)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--static", action="store_true", help="Standbild-Variante statt Rive")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    daten = demo_daten() if a.demo else hole_daten()
    pruefe(daten)
    (OUT / "daten.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    for d in daten:
        d["temp_text"] = f"{fmt(d['tmin'])} / {fmt(d['tmax'])}"
    if (ROOT / "assets/hamburg.riv").exists() and not a.static:
        from render_rive import render_rive
        jetzt = datetime.now(TZ)
        datum = f"{WOCHENTAGE[jetzt.weekday()]} · {jetzt.day}. {MONATE[jetzt.month-1]} {jetzt.year}"
        from render_rive import RIV_KEY
        sym = haupt_symbol(daten)
        if SATZ_STATT_HAMBURG:
            hero = RIV_KEY[next(d["name"] for d in daten if d["symbol"] == sym)]
            satz = SAETZE.get(sym, "Das Wetter\nheute")
        else:
            hero, satz = None, "Hamburg"
        mitte = next(d for d in daten if d["name"] == "HAMBURG")
        render_rive(daten, datum, OUT / "wetter.mp4", satz, hero,
                    wind=f"{int(round(mitte['wind']))} km/h", feuchte=f"{int(round(mitte['feuchte']))} %")
    else:
        render(baue_svg(daten), OUT / "wetter.png", OUT / "wetter.mp4")
    (OUT / "caption.txt").write_text(baue_caption(daten, datetime.now(TZ)), encoding="utf-8")
    print("OK", OUT / "wetter.mp4")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # nichts posten, wenn etwas nicht stimmt
        print("FEHLER:", e, file=sys.stderr)
        sys.exit(1)
