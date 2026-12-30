#!/usr/bin/env python3
"""Holt das Wetter fuer Hamburg + Umland, prueft es, baut ein Reel (1080x1920 MP4).

Aufruf:  python generate.py            -> out/wetter.mp4 + out/wetter.png
         python generate.py --demo     -> feste Beispielwerte (Test ohne Internet)
Bricht mit Fehlercode ab, wenn Daten fehlen oder unplausibel sind (dann wird nichts gepostet).
"""
import argparse, json, math, os, random, re, subprocess, sys, time, urllib.request, base64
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


MONATE_KURZ = ["Jan.", "Feb.", "März", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sept.", "Okt.", "Nov.", "Dez."]


# Bright Sky liefert die offenen DWD-Daten (MOSMIX-Vorhersage) als einfache JSON-Schnittstelle.
# Wichtigkeit der Symbole: das schlimmste Wetter zwischen 6 und 20 Uhr gewinnt.
RANG = ["clear-day", "clear-night", "partly-cloudy-day", "partly-cloudy-night", "cloudy",
        "wind", "fog", "rain", "sleet", "snow", "hail", "thunderstorm"]
SYMBOL = {"clear-day": "Sonne", "clear-night": "Sonne", "partly-cloudy-day": "Sonne_Wolke",
          "partly-cloudy-night": "Sonne_Wolke", "cloudy": "Wolke", "wind": "Wolke", "fog": "Nebel",
          "rain": "Regen", "sleet": "Schneeregen", "snow": "Schnee", "hail": "Gewitter", "thunderstorm": "Gewitter"}


SCHWERE = ["Sonne", "Sonne_Wolke", "Wolke", "Nebel", "Regen", "Schneeregen", "Schnee", "Gewitter"]   # aufsteigend "schlechter"


NASS_STUNDEN, SONNIG_STUNDEN = 4, 4   # ab so vielen Stunden (6-20 Uhr) ist es ein Regen-/Schneetag bzw. "Sonne + Wolke"


def waehle_symbol(icons):
    """Tagessymbol aus den Stunden-Icons (6-20 Uhr): das haeufigste Wetter gewinnt,
    bei Gleichstand das schlechtere. Vorrang haben Gewitter (ab 2 Stunden) und
    Regen/Schneeregen/Schnee (ab NASS_STUNDEN Stunden, die haeufigste Art). Ein sonst
    bewoelkter Tag mit mindestens SONNIG_STUNDEN Stunden Sonne oder Sonne+Wolke zeigt "Sonne + Wolke"."""
    from collections import Counter
    zaehler = Counter(SYMBOL[i] for i in icons)
    if zaehler["Gewitter"] >= 2:
        return "Gewitter"
    if sum(zaehler[s] for s in ("Regen", "Schneeregen", "Schnee")) >= NASS_STUNDEN:
        return max(("Schnee", "Schneeregen", "Regen"), key=lambda s: (zaehler[s], SCHWERE.index(s)))
    sieger = max(zaehler, key=lambda s: (zaehler[s], SCHWERE.index(s)))
    sonnig = sum(1 for i in icons if i in ("clear-day", "partly-cloudy-day"))   # Abendstunden im Winter (Nacht-Icons) zaehlen nicht
    if sieger == "Wolke" and sonnig >= SONNIG_STUNDEN:
        return "Sonne_Wolke"
    return sieger


def niederschlag(h):
    """Niederschlagswahrscheinlichkeit der Stunde in % (DWD MOSMIX ueber Bright Sky).
    Schon gemessene Stunden haben keine Vorhersage mehr: dann aus der gefallenen Menge geschaetzt
    (0 mm = 0 %, 0,1 mm = 36 %, 0,5 mm = 62 %, ab 1 mm = 95 %), damit ein Post am Nachmittag
    dem Morgenwert ungefaehr entspricht und nicht wegen einer Spur Niederschlag auf 100 springt."""
    p = h.get("precipitation_probability")
    if p is not None:
        return p
    mm = h.get("precipitation")
    if mm is None:
        return None
    return 0 if mm < 0.1 else round(min(95, 30 + 65 * min(1, mm)))


def tages_niederschlag(werte):
    """Tageswert wie bei anderen Wetterseiten: die Wahrscheinlichkeit, dass es irgendwann am Tag regnet
    (hoechster Stundenwert zwischen 6 und 20 Uhr)."""
    return round(max(werte))


def ueberwiegend_schnee(stunden):
    """True, wenn am Tag mehr Schnee als Regen faellt (nach Menge, ohne Mengen nach Stunden)."""
    schnee, regen = [0.0, 0], [0.0, 0]
    for h in stunden:
        art = h.get("condition")
        if art in (None, "dry", "fog"):
            art = h.get("icon")
        ziel = schnee if art == "snow" else regen if art in ("rain", "hail", "thunderstorm") else None
        if ziel:
            ziel[0] += h.get("precipitation") or 0
            ziel[1] += 1
    if schnee[0] or regen[0]:
        return schnee[0] > regen[0]
    return schnee[1] > regen[1]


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
    # intern heisst der Wert weiter "feuchte" wie die Rive-Eigenschaft; gezeigt wird das Niederschlagsrisiko
    feuchten = [p for p in (niederschlag(h) for h in tag_h) if p is not None]
    if not winde or not feuchten:
        raise RuntimeError("Keine Wind- oder Niederschlagswerte fuer den Tag")
    return (min(h["temperature"] for h in tag), max(h["temperature"] for h in tag), sym_tag,
            sum(winde) / len(winde), tages_niederschlag(feuchten), ueberwiegend_schnee(tag_h))


SYMBOL_ZEIT = dict(SYMBOL, **{"clear-night": "Mond", "partly-cloudy-night": "Mond_Wolke"})
ZEITEN = (6, 12, 16, 20, 23)
HAMBURG_LAT, HAMBURG_LON = 53.551, 9.994
# Besondere Ereignisse fuer die Spalte neben Morgen, Mittag ...; Sonne und Wolken bleiben leer
EREIGNIS = {"thunderstorm": "Gewitter", "hail": "Hagel", "sleet": "Schneeregen", "snow": "Schnee",
            "rain": "Regen", "fog": "Nebel"}
STURMBOE = 62   # km/h, ab Windstaerke 8


NIESEL_MM, STARK_MM = 0.5, 4.0   # Regenmenge in der Stunde
GLAETTE_GRAD = 1.0               # bis hier kann Naesse gefrieren (eigene Schaetzung, keine amtliche Warnung)
HITZE_GRAD, EXTREMHITZE_GRAD = 30, 35   # gemessene Temperatur der Stunde (eigene Schwellen, keine amtliche Warnung)


def ereignis(h, davor=()):
    """Ein Wort fuer die Stunde; Gewitter geht vor Sturm, Sturm vor Glaette, Glaette vor Niederschlag, Hitze nur sonst.
    davor: die Stunden kurz davor, weil auch nach dem Regen noch Glaette herrschen kann. Bei Schneefall bleibt es "Schnee"."""
    icon = h["icon"]
    if icon != "thunderstorm" and (icon == "wind" or (h.get("wind_gust_speed") or 0) >= STURMBOE):
        return "Sturm"
    temp, mm = h.get("temperature"), h.get("precipitation")
    if icon not in ("thunderstorm", "hail", "snow") and temp is not None and temp <= GLAETTE_GRAD:
        if icon in ("rain", "sleet") or any((v.get("precipitation") or 0) > 0 for v in (h, *davor)):
            return "Glätte"
    if icon == "rain" and mm is not None:
        if mm <= NIESEL_MM:
            return "Nieselregen"
        if mm >= STARK_MM:
            return "Starkregen"
    wort = EREIGNIS.get(icon, "")
    if wort or temp is None or round(temp) < HITZE_GRAD:
        return wort
    return "Extremhitze" if round(temp) >= EXTREMHITZE_GRAD else "Hitze"


def hole_zeiten(heute):
    """Temperatur und Symbol von Hamburg um 6, 12, 16, 20 und 23 Uhr (stuendliche DWD-Werte)."""
    from datetime import timedelta
    morgen = (datetime.fromisoformat(heute) + timedelta(days=1)).date().isoformat()
    url = (f"https://api.brightsky.dev/weather?lat={HAMBURG_LAT}&lon={HAMBURG_LON}&date={heute}"
           f"&last_date={morgen}&tz=Europe%2FBerlin")
    req = urllib.request.Request(url, headers={"User-Agent": "hamburg-wetter-reel"})
    with urllib.request.urlopen(req, timeout=30) as r:
        w = json.load(r)["weather"]
    stunden = {int(h["timestamp"][11:13]): h for h in w if h["timestamp"].startswith(heute)}
    zeiten = {}
    for std in ZEITEN:
        h = stunden.get(std)
        if not h or h.get("temperature") is None or not h.get("icon"):
            raise RuntimeError(f"Wert fuer {std} Uhr fehlt")
        if not (-30 <= h["temperature"] <= 42):
            raise RuntimeError(f"Unplausible Temperatur um {std} Uhr: {h['temperature']}")
        zeiten[std] = {"symbol": SYMBOL_ZEIT[h["icon"]], "temp": fmt(h["temperature"]), "grad": h["temperature"],
                       "ereignis": ereignis(h, [stunden[i] for i in range(std - 3, std) if i in stunden])}
    return zeiten


def sonnenzeiten(datum, lat=HAMBURG_LAT, lon=HAMBURG_LON):
    """Sonnenauf- und -untergang (Ortszeit Berlin, 'HH:MM') nach der NOAA-Naeherung."""
    import math
    from datetime import date, timedelta
    d = datum if isinstance(datum, date) else date.fromisoformat(datum)
    n = d.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqz = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    la = math.radians(lat)
    cosh = (math.cos(math.radians(90.833)) / (math.cos(la) * math.cos(decl))) - math.tan(la) * math.tan(decl)
    h = math.degrees(math.acos(max(-1, min(1, cosh))))
    utc_auf = 720 - 4 * (lon + h) - eqz      # Minuten ab 0 Uhr UTC
    utc_unter = 720 - 4 * (lon - h) - eqz
    mitternacht = datetime(d.year, d.month, d.day, tzinfo=ZoneInfo("UTC"))

    def hhmm(m):
        t = (mitternacht + timedelta(minutes=round(m))).astimezone(TZ)
        return t.strftime("%H:%M")
    return hhmm(utc_auf), hhmm(utc_unter)


def ostersonntag(jahr):
    """Gregorianischer Ostersonntag (Algorithmus nach Meeus/Jones/Butcher)."""
    from datetime import date
    a, b, c = jahr % 19, jahr // 100, jahr % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    monat, tag = divmod(h + l - 7 * m + 114, 31)
    return date(jahr, monat, tag + 1)


def feiertag(tag):
    """Name des gesetzlichen Feiertags in Hamburg an diesem Datum, sonst ''."""
    from datetime import date, timedelta
    ostern, j = ostersonntag(tag.year), tag.year
    namen = {
        date(j, 1, 1): "Neujahr",
        ostern - timedelta(days=2): "Karfreitag",
        ostern + timedelta(days=1): "Ostermontag",
        date(j, 5, 1): "Tag der Arbeit",
        ostern + timedelta(days=39): "Christi Himmelfahrt",
        ostern + timedelta(days=50): "Pfingstmontag",
        date(j, 10, 3): "Tag der Einheit",
        date(j, 10, 31): "Reformationstag",
        date(j, 12, 25): "1. Weihnachtstag",
        date(j, 12, 26): "2. Weihnachtstag",
    }
    return namen.get(tag, "")


def jahreszeit_beginn(jahr, k):
    """Datum (Hamburger Zeit) von Fruehlings-, Sommer-, Herbst- oder Winteranfang, k = 0..3 (nach Meeus, Kap. 27)."""
    from datetime import timedelta, timezone
    y = (jahr - 2000) / 1000
    mittel = [(2451623.80984, 365242.37404, 0.05169, -0.00411, -0.00057), (2451716.56767, 365241.62603, 0.00325, 0.00888, -0.00030),
              (2451810.21715, 365242.01767, -0.11575, 0.00337, 0.00078), (2451900.05952, 365242.74049, -0.06223, -0.00823, 0.00032)][k]
    jde = sum(c * y ** i for i, c in enumerate(mittel))
    t = (jde - 2451545.0) / 36525
    w = math.radians(35999.373 * t - 2.47)
    dl = 1 + 0.0334 * math.cos(w) + 0.0007 * math.cos(2 * w)
    s = sum(a * math.cos(math.radians(b + c * t)) for a, b, c in STOERUNGEN)
    utc = datetime(2000, 1, 1, 12, tzinfo=timezone.utc) + timedelta(days=jde + 0.00001 * s / dl - 2451545.0, seconds=-69)
    return utc.astimezone(TZ).date()


STOERUNGEN = [(485, 324.96, 1934.136), (203, 337.23, 32964.467), (199, 342.08, 20.186), (182, 27.85, 445267.112),
              (156, 73.14, 45036.886), (136, 171.52, 22518.443), (77, 222.54, 65928.934), (74, 296.72, 3034.906),
              (70, 243.58, 9037.513), (58, 119.81, 33718.147), (52, 297.17, 150.678), (50, 21.02, 2281.226),
              (45, 247.54, 29929.562), (44, 325.15, 31555.956), (29, 60.93, 4443.417), (18, 155.12, 67555.328),
              (17, 288.79, 4562.452), (16, 198.04, 62894.029), (14, 199.76, 31436.921), (12, 95.39, 14577.848),
              (12, 287.11, 31931.756), (12, 320.81, 34777.259), (9, 227.73, 1222.114), (8, 15.45, 16859.074)]


def besonderer_tag(tag):
    """Anlass ohne arbeitsfrei (Advent, Nikolaus ...), sonst ''. Treffen zwei zusammen, gilt der obere."""
    from datetime import date, timedelta
    j, t = tag.year, lambda n: timedelta(days=n)
    ostern = ostersonntag(j)
    sonntag_bis = lambda d: d - t((d.weekday() + 1) % 7)        # letzter Sonntag bis einschliesslich d
    sonntag_ab = lambda d: d + t(6 - d.weekday())               # erster Sonntag ab d
    advent4 = sonntag_bis(date(j, 12, 24))
    anlaesse = [
        (ostern, "Ostersonntag"), (ostern + t(49), "Pfingstsonntag"),
        (date(j, 12, 24), "Heiligabend"), (date(j, 12, 31), "Silvester"), (date(j, 12, 6), "Nikolaus"),
        *[(advent4 - t(7 * (4 - n)), f"{n}. Advent") for n in range(1, 5)],
        (sonntag_ab(date(j, 5, 1)) + t(7), "Muttertag"), (sonntag_ab(date(j, 10, 1)), "Erntedank"),
        (ostern - t(3), "Gründonnerstag"), (date(j, 2, 14), "Valentinstag"), (ostern - t(46), "Aschermittwoch"),
        (sonntag_bis(date(j, 3, 31)), "Sommerzeit"), (sonntag_bis(date(j, 10, 31)), "Winterzeit"),
        *[(jahreszeit_beginn(j, k), n) for k, n in enumerate(("Frühlingsanfang", "Sommeranfang", "Herbstanfang", "Winteranfang"))],
        (date(j, 3, 8), "Weltfrauentag"), (date(j, 4, 1), "1. April"), (date(j, 4, 30), "Tanz in den Mai"),
        (date(j, 10, 1), "Tag des Kaffees"), (date(j, 11, 11), "Laternelaufen"),
    ]
    if j % 4 == 0 and (j % 100 or not j % 400):
        anlaesse.append((date(j, 2, 29), "Schalttag"))
    if tag.day == 13 and tag.weekday() == 4:
        anlaesse.append((tag, "Freitag der 13."))
    return next((name for wann, name in anlaesse if wann == tag), "")


# Termine laut hamburg.de, jedes Jahr neu eintragen (kein festes Datum)
HAFENGEBURTSTAG = {2027: (5, 6, 9)}   # Jahr: (Monat, erster Tag, letzter Tag)


def hafengeburtstag(tag):
    m, von, bis = HAFENGEBURTSTAG.get(tag.year, (0, 0, 0))
    return tag.month == m and von <= tag.day <= bis


def anlass(tag):
    """Text neben dem Datum: Hafengeburtstag, sonst der gesetzliche Feiertag, sonst ein besonderer Tag."""
    return "Hafengeburtstag" if hafengeburtstag(tag) else termin(tag) or feiertag(tag) or besonderer_tag(tag)


# Termine ohne festes Datum: erst eintragen, wenn der Veranstalter sie bestaetigt hat, z. B. date(2027, 8, 27): "Alstervergnügen"
TERMINE = {}   # date -> Name
# Hamburger DOM laut hamburg.de: (Jahr, Monat, Tag) von bis; jedes Jahr neu eintragen
DOM = [((2027, 3, 19), (2027, 4, 18)), ((2027, 7, 23), (2027, 8, 29)), ((2027, 11, 5), (2027, 12, 5))]


def termin(tag):
    return TERMINE.get(tag, "")


def dom(tag):
    """"Fruehlingsdom", "Sommerdom" oder "Winterdom", solange der DOM laeuft, sonst ''."""
    if not any(von <= (tag.year, tag.month, tag.day) <= bis for von, bis in DOM):
        return ""
    return "Frühlingsdom" if tag.month < 6 else "Sommerdom" if tag.month < 10 else "Winterdom"


# Sturmflut: amtliche Wasserstandsvorhersage des BSH fuer St. Pauli (CC BY 4.0)
PEGEL_URL = "https://wasserstand.bsh.de/data/nordsee/DE__508P.json"
STURMFLUT_CM = 150   # laut BSH ab 1,5 m ueber dem mittleren Hochwasser


def sturmflut_aus(pegel, heute):
    """(Uhrzeit, Meter ueber dem mittleren Hochwasser) des hoechsten Hochwassers am Tag, wenn Sturmflut, sonst None."""
    mhw = pegel["mean_high_water"]
    werte = [(h["forecast"]["value"], h["event_timestamp"][11:16]) for h in pegel["high_water_low_water"]
             if h["event"] == "HW" and h["event_timestamp"].startswith(heute) and (h.get("forecast") or {}).get("value")]
    if not werte:
        return None
    cm, zeit = max(werte)
    return (zeit, (cm - mhw) / 100) if cm - mhw >= STURMFLUT_CM else None


def hole_sturmflut(heute):
    """Faellt die Abfrage aus, erscheint der Post trotzdem, nur ohne Sturmflut-Hinweis."""
    try:
        req = urllib.request.Request(PEGEL_URL, headers={"User-Agent": "hamburg-wetter-reel"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return sturmflut_aus(json.load(r), heute)
    except Exception as e:
        print("Pegel nicht abrufbar:", e, file=sys.stderr)
        return None


def hole_daten(nur_hamburg=False):
    heute = datetime.now(TZ).date().isoformat()
    ergebnis = []
    for name, lat, lon, x, y in ORTE:
        if nur_hamburg and name != "HAMBURG":
            continue
        tmin, tmax, sym, wind, feuchte, schnee = hole_ort(lat, lon, heute)
        ergebnis.append(dict(name=name, x=x, y=y, tmin=tmin, tmax=tmax, symbol=sym, wind=wind, feuchte=feuchte, schnee=schnee))
    return ergebnis


PAUSEN = (30, 60, 120, 240)   # Sekunden vor dem 2. bis 5. Versuch, zusammen 7,5 Minuten


def beschreibungen(zeiten, modus):
    """Fuer die Tabelle: auch Sonne, Wolken und klaren Himmel mit einem Wort beschreiben.
    modus 'alle' = jede Zeile, 'aenderung' = nur die erste Zeile und jede, deren Wort sich gegenueber der Zeile davor aendert,
    sonst unveraendert (nur besondere Ereignisse)."""
    if modus not in ("alle", "aenderung"):
        return zeiten
    wort = {"Sonne": "Sonnig", "Sonne_Wolke": "Heiter", "Wolke": "Bewölkt", "Mond": "Klar", "Mond_Wolke": "Bewölkt"}
    neu, davor = {}, None
    for h in ZEITEN:
        z = dict(zeiten[h]); w = z.get("ereignis") or wort.get(z["symbol"], "")
        if not z.get("ereignis") and (modus == "alle" or w != davor):
            z["ereignis"] = w
        davor = w
        neu[h] = z
    return neu


def mit_neuversuch(holen):
    """Holt Daten; klappt es nicht (Dienst weg, Werte unvollstaendig oder unplausibel), nach einer Pause noch einmal."""
    for versuch, pause in enumerate(PAUSEN, start=1):
        try:
            return holen()
        except Exception as e:
            print(f"Versuch {versuch} fehlgeschlagen: {e}. Neuer Versuch in {pause} s.", file=sys.stderr, flush=True)
            time.sleep(pause)
    return holen()   # letzter Versuch: ein Fehler bricht jetzt ab


def demo_daten():
    beispiel = [("Wolke", 3, 8), ("Wolke", 3, 7), ("Regen", 3, 7), ("Schnee", 2, 7),
                ("Sonne_Wolke", 4, 8), ("Nebel", 2, 7), ("Gewitter", 2, 8)]
    return [dict(name=o[0], x=o[3], y=o[4], tmin=b[1], tmax=b[2], symbol=b[0], wind=18, feuchte=82, schnee=False)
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
            raise RuntimeError(f"Unplausibles Niederschlagsrisiko bei {d['name']}: {d['feuchte']}")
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
    "Schneeregen": ("Schneeregen in Hamburg 🌨️", "Es gibt Schneeregen, Vorsicht auf glatten Wegen."),
    "Schnee": ("Schnee in Hamburg ❄️", "Es schneit, Vorsicht auf glatten Wegen."),
    "Gewitter": ("Gewitter möglich ⛈️", "Gewittergefahr, bleib im Zweifel drinnen."),
    "Nebel": ("Nebliger Tag 🌫️", "Es ist neblig, fahr vorsichtig."),
    "Mond": ("Klare Nacht 🌙", "Der Himmel ist klar."),
}


from sprueche import SAETZE, satz_fuer

# Verlaufsfarben je Tageszeit (ARGB). Bei Wolken/Niederschlag: mittags weiss statt gelb, abends weisshellblau statt lila.
FARBEN = {6: 0xFFE6EEFB, 12: 0xFFA4B2D6, 18: 0xFF6176B1, 22: 0xFF1F3A8C}   # senkrechter Verlauf: unten hell, oben dunkel
TRUEB = {"Wolke", "Nebel", "Regen", "Schneeregen", "Schnee", "Gewitter"}
TRUEB_FARBEN = {12: 0xFFF4F6FA, 18: 0xFFE2EAF9}


# Verlauf je Tageswetter: (oben, unten, Schrift dunkel?). Er fuellt den ganzen Hintergrund; Schrift und Icons
# ausserhalb der unteren Kacheln sind je nach Verlauf komplett dunkelblau oder komplett weiss.
THEMEN = {
    "gemischt": (0x1F3A8C, 0xE6EEFB, False),
    "Sonne": (0x2F6FD0, 0xBFDDF8, False),            # schoener Tag: blauer Himmel, gelb gibt es nur noch in der Sonne
    "Sonne_Wolke": (0x3A78D6, 0xC9E0F8, False),
    "Wolke": (0x4A5870, 0xBCC5D3, False),
    "Regen": (0x3E4856, 0xB7BFCA, False),
    "Schneeregen": (0x3E4856, 0xB7BFCA, False),
    "Schnee": (0x52617A, 0xAAB8CC, False),
    "Nebel": (0x74818B, 0xBFC5C6, False),
    "Gewitter": (0x2B2A4A, 0xB9B2D6, False),
    "Sturm": (0x1F4E5A, 0xA9C9CC, False),
    "Sturm_Regen": (0x304B58, 0xB1C4CB, False),     # Regen im Sturm: einen Tick grauer als der gruene Sturm
    "Schnee_wind": (0x7C8798, 0xCCD1D9, False),     # windiger Schnee (ab SCHNEE_WIND km/h): hell, grau-weiss, die Sicht ist eingeschraenkt
    "Frost": (0x2A6A9E, 0xA6CBE6, False),
    "Hitze": (0xE4572E, 0xFFD8A8, False),
}


STURM_AB = 24   # km/h Tagesmittel; im Jahr rund 15 Tage


def waehle_thema(sym, tmin, tmax, wind):
    """Besondere Tage gehen vor dem Wetter-Symbol: Sturm (ab STURM_AB), dann Frost (nur bei Sonne oder leicht bewoelkt), dann Hitze."""
    if wind >= STURM_AB:
        return "Sturm"
    if tmin < 0 and sym in ("Sonne", "Sonne_Wolke"):    # sonst passt der Eis-Verlauf nicht zum Satz
        return "Frost"
    if tmax >= 25:
        return "Hitze"
    return sym


def thema(sym):
    return THEMEN.get(sym, THEMEN["gemischt"])


def verlauf_farben(zeiten, sym="gemischt"):
    oben, unten, _ = thema(sym)
    stufe = {22: 0.0, 18: 1 / 3, 12: 2 / 3, 6: 1.0}    # 22 Uhr oben ... 6 Uhr unten
    def mische(t):
        return 0xFF000000 | sum(round(((oben >> sh) & 255) * (1 - t) + ((unten >> sh) & 255) * t) << sh for sh in (16, 8, 0))
    return {f"farbe{h}": mische(t) for h, t in stufe.items()}


SCHNEE_WIND = 16   # km/h Tagesmittel (zwischen zweitem und drittem Windpunkt): ab hier windiger Schnee mit hellem Hintergrund und Sturmwind


SATZ_STATT_HAMBURG = False   # True: oben Satz zum Wetter + Symbol, False: Titel "Hamburg"


# Ton: jeden Tag eine von drei Fassungen, die Musik richtet sich nach der Jahreszeit (assets/QUELLEN.md).
#   "atmo"   = Meeresrauschen und Swooshes   "beides" = leisere Atmo mit Musik   "musik" = Swooshes und Musik
# Die Zaehl-Ticks mischt render_rive passend zu den Werten immer dazu.
BETT = {"atmo": "spur.m4a", "beides": "atmo_leise.m4a", "musik": "swooshes.m4a"}
GITARREN = ("gitarrenduett", "gitarre_blumen")
# je Jahreszeit: (Stuecke mit Atmo, Stuecke ohne Atmo)
HOLIZNA = {"fruehling": ("feeling_human_again", "hope_on_repeat", "spring_in_sight"),
           "sommer": ("faded_in_sunlight", "roof_tops", "summer_felt_longer"),
           "winter": ("fire_place", "first_snow", "winter_blues"),
           "natur": ("kitsune", "kodama", "yuki_onna")}      # Lo-fi und Ambient von HoliznaCC0 (CC0)
holizna = lambda art: tuple(f"holizna_{art}_{n}" for n in HOLIZNA[art])
WEIHNACHT = ("weihnacht_wintery", "holizna_weihnacht_angels", "holizna_weihnacht_holy_night", "holizna_weihnacht_silent_night")
SILVESTER = "holizna_silvester_auld_lang_syne"
NOCTURNES = ("chopin_nocturne_9_2", "chopin_nocturne_15_1")
MAZURKEN = ("chopin_mazurka_7_4", "chopin_mazurka_24_2")
WINTER = (("klavier_sonate7", "klavier_sonate4") + GITARREN + NOCTURNES + holizna("winter") + holizna("natur")
          + ("winter_chillwave", "winter_snowcakes"))
REGEN = ("regen_waves", "regen_noneed")   # an Regentagen jedes zweite Mal statt des Stuecks der Jahreszeit
STURM = "sturm_wind"
MUSIK = {"winter": (WINTER, WINTER),
         "fruehling": (("mandoline_1", "mandoline_2", "ukulele_hop") + MAZURKEN + holizna("fruehling") + holizna("natur"),) * 2,
         "sommer": (("gitarre_sommer", "gitarre_blues", "ukulele_redhair", "sommer_cliffroad") + MAZURKEN + holizna("sommer") + holizna("natur"),) * 2,
         # die Melodica-Stuecke haben Pausen und brauchen die Atmo darunter
         "herbst": (("melodika_1", "melodika_2", "ukulele_road") + NOCTURNES + holizna("natur"),
                    GITARREN + ("ukulele_road",) + NOCTURNES + holizna("natur"))}


def weihnachtszeit(tag):
    """1. bis 26. Dezember: Weihnachtsmusik und Schellenkranz. Danach nicht mehr."""
    return tag.month == 12 and tag.day <= 26


def natur_atmo(jahreszeit, th, tag=None, mit_musik=False):
    """Atmo zum Tag: Regen bei Regen, Wind bei Sturm, Schnee und Frost, sonst nach Jahreszeit
    (Fruehling Voegel, Sommer Voegel oder Zirpen, Herbst und Winter Wind; in der Weihnachtszeit oft der Schellenkranz)."""
    if tag is not None and not mit_musik and weihnachtszeit(tag) and random.Random(tag.toordinal() * 13 + 5).random() < 0.5:
        return "schellen"
    if th in ("Regen", "Schneeregen", "Gewitter"):
        return "regen"
    if th in ("Sturm", "Schnee", "Frost"):
        return "wind"
    if jahreszeit == "sommer" and tag is not None and random.Random(tag.toordinal() * 17 + 2).random() < 0.5:
        return "zirpen"
    return "voegel" if jahreszeit in ("fruehling", "sommer") else "wind"


def sondermusik(tag):
    """Eigene Musik: Grusel an Halloween (31.10.) und Freitag dem 13., Kirmesorgel freitags bis sonntags im DOM."""
    if (tag.month, tag.day) == (10, 31):
        return "grusel_halloween"
    if tag.day == 13 and tag.weekday() == 4:
        return "grusel_freitag13"
    if dom(tag) and tag.weekday() >= 4:
        return "kirmes_orgel"
    return ""


def tonspuren(tag, th=None, sym=None, schneewind=False):
    """Fassung und Stueck fuer einen Tag: je drei Tage jede Fassung einmal, in zufaelliger Reihenfolge.
    In den Fassungen mit Atmo kommt abwechselnd die eigene Hafen-Tonspur oder die Atmo zu Wetter und Jahreszeit
    (assets/atmo). Aus dem Datum berechnet, damit ein zweiter Lauf am selben Tag denselben Ton ergibt."""
    block, stelle = divmod(tag.toordinal(), 3)
    fassungen = list(BETT)
    random.Random(block).shuffle(fassungen)
    fassung = fassungen[stelle]
    jahreszeit = ("winter", "fruehling", "sommer", "herbst")[tag.month % 12 // 3]
    spuren = [ROOT / "assets/ton" / BETT[fassung]]
    if th == "Sturm" and sym == "Regen" and fassung != "musik":
        # Regen im Sturm (mit und ohne Laub): nur Regen-Atmo, keine Hafen-Tonspur und kein Sturmwind darunter; Swooshes bleiben
        spuren = [ROOT / "assets/ton/swooshes.m4a", ROOT / "assets/atmo" / ("regen_leise.m4a" if fassung == "beides" else "regen.m4a")]
    elif schneewind and fassung != "musik":
        # windiger Schnee (ab 20 km/h): echter Sturmwind statt der ruhigen Wind-Atmo
        spuren = [ROOT / "assets/ton/swooshes.m4a", ROOT / "assets/atmo" / ("sturmwind_leise.m4a" if fassung == "beides" else "sturmwind.m4a")]
    elif fassung != "musik" and th is not None and random.Random(tag.toordinal() * 7 + 1).random() < 2 / 3:
        # Swooshes bleiben, das Meer der eigenen Tonspur wird durch die Natur-Atmo ersetzt
        spuren = [ROOT / "assets/ton/swooshes.m4a",
                  ROOT / "assets/atmo" / (natur_atmo(jahreszeit, th, tag, fassung == "beides") + ("_leise" if fassung == "beides" else "") + ".m4a")]
    if fassung != "atmo":
        lieder = MUSIK[jahreszeit][fassung == "musik"]
        stueck = lieder[(block + (fassung == 'musik')) % len(lieder)]
        if th == "Sturm":
            stueck = STURM
        elif sym == "Regen" and tag.toordinal() % 2 == 0:
            stueck = REGEN[tag.toordinal() // 2 % len(REGEN)]
        if weihnachtszeit(tag) and block % 2 == 0:
            stueck = WEIHNACHT[(block // 2 + (fassung == "musik")) % len(WEIHNACHT)]
        if tag.month == 12 and tag.day == 31:
            stueck = SILVESTER
        spuren.append(ROOT / "assets/musik" / f"{stueck}.m4a")

    sonder = sondermusik(tag)
    if sonder:   # Anlass-Musik ersetzt Hafen-Tonspur, Natur-Atmo und Tagesmusik; die Swooshes bleiben
        spuren = [ROOT / "assets/ton/swooshes.m4a", ROOT / "assets/musik" / f"{sonder}.m4a"]

    if th == "Gewitter":   # Donner folgt den drei Blitzen (Bild 66 bis 100), immer dabei
        spuren.append(ROOT / "assets/atmo/donner.m4a")
    return tuple(spuren)


# Ein besonderer Tag zeigt seinen eigenen Effekt und geht vor dem Wetter; es laeuft nie beides.
ANLASS_EFFEKT = {
    "Silvester": ["feuerwerk"], "Neujahr": ["konfetti"], "Nikolaus": ["nikolaus"], "Heiligabend": ["lichter"],
    "1. Weihnachtstag": ["lichter"], "2. Weihnachtstag": ["lichter"],
    "Valentinstag": ["herzen"], "Muttertag": ["blueten"], "Ostersonntag": ["eier"], "Ostermontag": ["eier"],
    "Frühlingsanfang": ["bluetenblaetter"], "Herbstanfang": ["herbst"], "Erntedank": ["ernte"], "Winteranfang": ["kristalle"],
    "1. April": ["kopf"], "Tag des Kaffees": ["kaffee", "dampf"], "Tag der Einheit": ["einheit"],
    "Sommerzeit": ["uhr+"], "Winterzeit": ["uhr-"],
    "Hafengeburtstag": ["hafen"],
    "Tag der Arbeit": ["mai"], "Christi Himmelfahrt": ["bollerwagen"],
    "Reformationstag": ["halloween"], "Alstervergnügen": ["alster"], "Freitag der 13.": ["katze"],
}
SCHNUPPEN_TAGE = {(1, 3), (4, 22), (8, 12), (10, 21), (11, 17), (12, 14)}   # Quadrantiden, Lyriden, Perseiden, Orioniden, Leoniden, Geminiden


def effekte_fuer(sym, th, fest, tmin=10, tag=None, wind=0):
    """Effekte des Tages: erst der Anlass, dann Wetter (Gewitter, Schnee, Regen, Sturm, Nebel), sonst
    Sternschnuppen in klaren Naechten der Meteorstroeme und Frost unter 0 Grad."""
    if fest in ANLASS_EFFEKT:
        return list(ANLASS_EFFEKT[fest])
    if fest.endswith(". Advent"):
        return ["kerzen" + fest[0]]
    herbst = bool(tag) and tag.month in (9, 10, 11)     # Sturm im Herbst: Blaetter; sonst Windlinien und weggewehte Sachen
    wetter = [n for n, an in (("schnee", sym == "Schnee"), ("regen", sym == "Regen"),
                              ("sturm", th == "Sturm" and herbst and sym != "Schnee"),
                              ("boeen", th == "Sturm" and not herbst and sym != "Schnee"),
                              ("blitz", sym == "Gewitter"), ("nebel", sym == "Nebel")) if an]
    if wetter:
        # Schnee im Sturm, Regen im Sturm ausser im Herbst: dieselben Tropfen und Flocken, nur schraeger und schneller
        return wetter + (["windig"] if (sym == "Schnee" and wind >= SCHNEE_WIND) or (th == "Sturm" and sym == "Regen" and not herbst) else [])
    if tag and (tag.month, tag.day) in SCHNUPPEN_TAGE and sym in ("Sonne", "Sonne_Wolke"):
        return ["sternschnuppen"]
    if tmin < 0:
        return ["frost"]
    return []


def haupt_symbol(daten):
    from collections import Counter
    return Counter(d["symbol"] for d in daten).most_common(1)[0][0]


def baue_caption(daten, jetzt):
    """Regelbasierte Caption aus den Wetterdaten (keine KI, keine Token); viel Abwechslung, siehe captions.py."""
    from collections import Counter
    import captions
    haeufigstes = Counter(d["symbol"] for d in daten).most_common(1)[0][0]
    hh = next(d for d in daten if d["name"] == "HAMBURG")
    warm = max(daten, key=lambda d: d["tmax"])
    kalt = min(daten, key=lambda d: d["tmax"])
    auf, unter = sonnenzeiten(jetzt.date())
    return captions.baue(
        haeufigstes, hh["tmin"], hh["tmax"], fmt(hh["tmin"]), fmt(hh["tmax"]), hh.get("wind") or 0, hh.get("feuchte") or 0,
        warm["name"] if warm["tmax"] - kalt["tmax"] >= 1.5 else None, fmt(warm["tmax"]), kalt["name"],
        jetzt.weekday(), jetzt.day, MONATE[jetzt.month - 1].capitalize(), jetzt.date().toordinal(), anlass(jetzt.date()), auf, unter)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--thema", help="nur mit --demo: Symbolname des Tageswetters")
    ap.add_argument("--feiertag", help="nur mit --demo: Text der zweiten Datumszeile")
    ap.add_argument("--effekt", help="nur mit --demo: Effekte, durch Komma getrennt (zum Beispiel nebel oder uhr+)")
    ap.add_argument("--sturm", action="store_true", help="nur mit --demo: Thema Sturm zum Symbol (zum Beispiel --thema Regen --sturm)")
    ap.add_argument("--bunt", action="store_true", help="nur mit --demo: moeglichst viele verschiedene Icons in der Tagesleiste")
    ap.add_argument("--beschr", choices=("alle", "aenderung", "keine"), default="alle", help="Tabelle: auch Sonne/Wolken beschreiben (alle Zeilen, nur bei Aenderung oder keine); Standard: alle")
    ap.add_argument("--static", action="store_true", help="Standbild-Variante statt Rive")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    rive = (ROOT / "assets/hamburg.riv").exists() and not a.static
    def holen():
        daten = demo_daten() if a.demo else hole_daten(nur_hamburg=rive)
        if a.demo and rive:
            daten = [d for d in daten if d["name"] == "HAMBURG"]
        pruefe(daten)
        return daten

    daten = holen() if a.demo else mit_neuversuch(holen)
    (OUT / "daten.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    for d in daten:
        d["temp_text"] = f"{fmt(d['tmin'])} / {fmt(d['tmax'])}"
    if rive:
        from render_rive import render_rive
        jetzt = datetime.now(TZ)
        datum = f"Hamburg, {WOCHENTAGE[jetzt.weekday()][:2].capitalize()}. {jetzt.day}. {MONATE_KURZ[jetzt.month-1]} {jetzt.year}"
        heute = jetzt.date().isoformat()
        if a.demo and a.bunt:   # moeglichst viele verschiedene Icons in der Tagesleiste
            zeiten = {6: {"symbol": "Nebel", "temp": "3°", "ereignis": "Nebel"}, 12: {"symbol": "Sonne_Wolke", "temp": "12°"},
                      16: {"symbol": "Gewitter", "temp": "14°", "ereignis": "Gewitter"},
                      20: {"symbol": "Regen", "temp": "8°", "ereignis": "Starkregen"}, 23: {"symbol": "Mond_Wolke", "temp": "5°"}}
        elif a.demo:
            zeiten = {6: {"symbol": "Sonne", "temp": "3°"}, 12: {"symbol": "Sonne_Wolke", "temp": "12°"},
                      16: {"symbol": "Regen", "temp": "10°", "ereignis": "Regen"}, 20: {"symbol": "Wolke", "temp": "6°"},
                      23: {"symbol": "Mond", "temp": "3°"}}
        else:
            zeiten = mit_neuversuch(lambda: hole_zeiten(heute))
        sym = (a.thema if a.thema in SAETZE else "Wolke" if a.thema else "Regen") if a.demo else haupt_symbol(daten)
        fest = (a.feiertag or "") if a.demo else anlass(jetzt.date())
        satz = satz_fuer(sym, jetzt.date(), fest)
        auf, unter = sonnenzeiten(jetzt.date())
        mitte = next(d for d in daten if d["name"] == "HAMBURG")
        th = ("Sturm" if a.sturm else a.thema or sym) if a.demo else waehle_thema(sym, mitte["tmin"], mitte["tmax"], mitte["wind"])
        schnee = (a.thema in ("Schnee",)) if a.demo else mitte["schnee"]
        namen = a.effekt.split(',') if a.demo and a.effekt else effekte_fuer(sym, th, fest, mitte['tmin'], jetzt.date(), 40 if a.sturm else mitte["wind"])
        flut = None if a.demo else hole_sturmflut(heute)
        if flut:   # zusaetzlich zum Wetter
            namen = namen + ["sturmflut"]
        ist_dom = "" if a.demo else dom(jetzt.date())
        if ist_dom:   # laeuft wochenlang, deshalb zusaetzlich zum Wetter
            namen = namen + ["dom"]
        schneewind = "schnee" in namen and "windig" in namen
        ton = tonspuren(jetzt.date(), th, sym, schneewind)
        bg = "Schnee_wind" if schneewind else f"Sturm_{sym}" if th == "Sturm" and sym == "Regen" else th    # Farbverlauf
        print("Ton:", " ".join(t.name for t in ton))
        render_rive(beschreibungen(zeiten, a.beschr), datum, OUT / "wetter.mp4", satz, ton=ton, niederschlag_titel="Schnee" if schnee else "Regen",
                    wind=int(round(mitte["wind"])), feuchte=int(round(mitte["feuchte"])),
                    sonnenaufgang=auf, sonnenuntergang=unter, farben=verlauf_farben(zeiten, bg), dunkel=thema(bg)[2], feiertag="Sturmflut" if flut else fest or ist_dom, zahl_weiss=not thema(bg)[2], hintergrund=thema(bg)[:2],
                    tag_symbol=sym, tages_temp=f"{fmt(mitte['tmin']).rstrip('°')} / {fmt(mitte['tmax'])}", gelb=th != "Hitze",
                    effekte_namen=namen)
    else:
        render(baue_svg(daten), OUT / "wetter.png", OUT / "wetter.mp4")
    text = baue_caption(daten, datetime.now(TZ))
    if flut:
        hoehe = f"{flut[1]:.1f}".replace(".", ",")
        text = (f"🌊 Sturmflut: Hochwasser in St. Pauli gegen {flut[0]} Uhr, etwa {hoehe} m über dem mittleren Hochwasser. "
                f"Maßgeblich sind die aktuellen Warnungen. Quelle: BSH (CC BY 4.0)\n\n" + text)
    (OUT / "caption.txt").write_text(text, encoding="utf-8")
    print("OK", OUT / "wetter.mp4")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # nichts posten, wenn etwas nicht stimmt
        print("FEHLER:", e, file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS"):   # steht dann direkt auf der Lauf-Seite, auch ohne Anmeldung
            print(f"::error::FEHLER: {e}", flush=True)
        sys.exit(1)
