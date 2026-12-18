"""Wortsammlung fuer die Wochenvorschau (Entwurf zum Durchsehen und Aendern).

TAGESWOERTER  : ein Wort pro Tag in der Tabelle; tageswoerter() waehlt sieben ohne Doppelte
FLAECHEN      : die grossen Woerter in den Farbflaechen
spruch()      : Ueberschrift 'Anfang: Schluss.', klar als Vorschau erkennbar
caption()     : Text unter dem Post, jede Woche neu
waehle()      : zieht reihum, ein Wort kommt erst wieder, wenn alle anderen der Liste dran waren
"""
import datetime
import random


def _liste(text):
    return [w.strip() for w in text.split(",") if w.strip()]


# Reihenfolge = Vorrang: das Auffaelligste gewinnt
TAGESWOERTER = {   # klar benannt; je Wetterart ein paar gleichwertige Woerter, pro Woche wird eines gezogen
    "glatt": _liste("Glatt, Rutschig, Eisglatt"),
    "sturm": _liste("Stürmisch, Windig, Böig"),
    "schnee": _liste("Schneefall, Verschneit, Schnee"),
    "starkregen": _liste("Starkregen, Regenguss, Dauerregen"),
    "regen": _liste("Regnerisch, Regen, Nass"),
    "niesel": _liste("Nieselregen, Nieselig, Sprühregen"),
    "extremhitze": _liste("Gluthitze, Extrem heiß, Hitzewelle"),
    "hitze": _liste("Heiß, Hitze, Sehr warm"),
    "frost": _liste("Frost, Frostig, Eiskalt"),
    "sonne": _liste("Sonnig, Heiter, Sonne"),
    "kalt": _liste("Kalt, Kühl, Frisch"),
    "mild": _liste("Mild, Gemäßigt, Lau"),
    "warm": _liste("Warm, Sommerlich, Angenehm"),
    "grau": _liste("Bewölkt, Wolkig, Bedeckt"),
}

# Die drei Flaechen entsprechen den drei Kacheln der Tagesansicht, immer alle drei:
# "naesse" (lila): Tag mit Regen oder Schnee, "wind" (blau): Tagesmittel ab WIND_AB, "sonne" (gelb): Sonnentag
WIND_AB = 16
FLAECHEN = {"naesse": "Regen", "wind": "Wind", "sonne": "Sonne"}   # immer in der Reihenfolge Sonne, Regen, Wind


def flaechenwort(kategorie: str, schnee: bool = False) -> str:
    """Grosses Wort der Farbflaeche; bei Schneetagen heisst die Niederschlagsflaeche 'Schnee'."""
    return "Schnee" if schnee and kategorie == "naesse" else FLAECHEN[kategorie]


# Ueberschrift = kurzer Anfang mit Doppelpunkt + Schlusswort, z. B. "Ab Montag: Bibbern."
ANFAENGE = ["Ab Montag:", "Ab morgen:", "Vorschau:", "Nächste Woche:", "Neue Woche:", "Ausblick:", "Im Anmarsch:", "Bald:"]
SCHLUSS = {
    "frost": _liste("Frost., Bibbern., klirrend., Brr., eisig., knackig., Raureif., Schal raus., frostig., Eiszeit."),
    "schnee": _liste("Schnee?, weiß., Flocken., Puderzucker., Schlitten?, winterlich., Winterwunder?, es rieselt., Schneeball?, leise."),
    "sturm": _liste("Sturm., Wind., pustig., Gegenwind., Frisur ade., es weht., festhalten!, böig., zerzaust., Drachenwetter."),
    "nass": _liste("nass., Schirm!, Regen., Pfützen., Gummistiefel., Plitschplatsch., tropfig., Kapuze auf., Hamburg halt."),
    "sonne": _liste("Sonne!, hell., heiter., Sonnenbrille., Lichtblicke., goldig., freundlich., raus mit euch., strahlend., Glück gehabt."),
    "hitze": _liste("heiß!, Hitze., Eis essen., Freibad., schwitzen., Sommer pur., Elbstrand!, Ventilator an., tropisch., Schatten suchen."),
    "grau": _liste("grau., trüb., Wolken., Nebel., Kuschelwetter., Deckel drauf., Teewetter., Sofazeit., matt., viel Grau."),
    "gemischt": _liste("bunt., von allem., naja., gemischt., solide., mal sehen., Wundertüte., hin und her., Überraschung., typisch."),
}


def woche_von(datum: datetime.date) -> int:
    """Fortlaufende Nummer der Kalenderwoche (Montag bis Sonntag)."""
    return (datum.toordinal() - 1) // 7


def waehle(liste, schluessel: str, woche: int, nummer: int = 0, je_woche: int = 2) -> str:
    """Zieht reihum aus der gemischten Liste; jede Runde wird neu gemischt."""
    runde, platz = divmod(woche * je_woche + nummer, len(liste))
    gemischt = list(liste)
    random.Random(f"{schluessel}-{runde}").shuffle(gemischt)
    return gemischt[platz]


def tageswoerter(kategorien: list, woche: int) -> list:
    """Sieben Kategorien (Mo bis So) -> sieben Woerter. Gleiches Wetter = gleicher Begriff in der ganzen Woche;
    verschiedene Kategorien bekommen verschiedene Woerter."""
    benutzt, pro_kat = set(), {}
    for k in kategorien:
        if k in pro_kat:
            continue
        gemischt = list(TAGESWOERTER[k])
        random.Random(f"tag-{k}").shuffle(gemischt)
        n = woche * 7
        while gemischt[n % len(gemischt)] in benutzt:
            n += 1
        pro_kat[k] = gemischt[n % len(gemischt)] + "."
        benutzt.add(gemischt[n % len(gemischt)])
    return [pro_kat[k] for k in kategorien]


def spruch(kategorie: str, woche: int) -> str:
    """Anfang und Schlusswort laufen getrennt reihum, so wiederholt sich eine Paarung erst spaet."""
    return f"{waehle(ANFAENGE, 'anfang', woche, je_woche=1)} {waehle(SCHLUSS[kategorie], 'schluss' + kategorie, woche, je_woche=1)}"


CAP_KOPF = {
    "frost": ["Die Woche wird frostig ❄️", "Warm einpacken, es wird kalt 🧣", "Frostwoche in Hamburg 🥶"],
    "schnee": ["Flocken in Sicht ❄️", "Es könnte weiß werden ☃️", "Schneewoche in Hamburg 🌨️"],
    "sturm": ["Es wird pustig 💨", "Festhalten, die Woche wird windig 🌬️", "Stürmische Aussichten 💨"],
    "nass": ["Schirm einpacken ☔", "Nasse Aussichten für Hamburg 🌧️", "Die Woche wird nass ☔"],
    "sonne": ["Sonne in Sicht ☀️", "Helle Aussichten 😎", "Die Woche wird freundlich ☀️"],
    "hitze": ["Heiße Woche voraus 🥵", "Eis bereitlegen 🍦", "Schwitzwoche in Hamburg ☀️"],
    "grau": ["Viel Grau voraus ☁️", "Wolkenwoche in Hamburg ☁️", "Gemütliche graue Tage ☕"],
    "gemischt": ["Von allem etwas 🌦️", "Hamburger Mischung voraus ⛅", "Die Woche bleibt abwechslungsreich 🌤️"],
}
CAP_EINSTIEG = ["Vom {von} bis {bis} in Hamburg: {tmin} bis {tmax} Grad.", "Deine Woche vom {von} bis {bis}: zwischen {tmin} und {tmax} Grad.",
                "{von} bis {bis}: Die Temperaturen liegen zwischen {tmin} und {tmax} Grad.", "Ausblick auf den {von} bis {bis}: {tmin} bis {tmax} Grad."]
CAP_WARM = ["Am mildesten wird der {tag} mit {t} Grad.", "Höchstwert der Woche: {t} Grad am {tag}.", "Der {tag} bringt mit {t} Grad das Maximum."]
CAP_KALT = ["Am kältesten wird es am {tag} mit {t} Grad.", "Tiefpunkt: {t} Grad am {tag}.", "Der {tag} wird mit {t} Grad der frischeste."]
CAP_FLAECHE = ["{wort}: an {n} von 7 Tagen.", "An {n} Tagen gefragt: {wort}.", "{wort} einplanen, {n} mal diese Woche."]
CAP_FRAGE = ["Welcher Tag wird deiner? 👇", "Speichern für die Wochenplanung 📌", "Schick das jemandem, der nie auf die Vorhersage schaut 😉",
             "Was hast du nächste Woche draußen vor? 👇", "Folge für dein Hamburg-Wetter jeden Tag 🌤️"]
CAP_TAGS = ["#hamburg", "#hamburgwetter", "#wetter", "#wochenvorschau"]
CAP_TAGS_POOL = ["#hamburgliebe", "#moin", "#hh", "#welovehh", "#hamburgcity", "#alster", "#elbe", "#norddeutschland", "#wetterbericht", "#dwd"]


def caption(kategorie: str, woche: int, von: str, bis: str, tage: list, flaechen: list) -> str:
    """tage: [(Wochentag, tmin, tmax)] von Montag bis Sonntag; flaechen: [(Wort, Anzahl Tage)] groesste zuerst."""
    z = random.Random(f"wochencaption-{woche}")
    zahl = lambda v: str(int(round(v))).replace("-", "−")
    warm, kalt = max(tage, key=lambda t: t[2]), min(tage, key=lambda t: t[1])
    zeilen = [z.choice(CAP_KOPF[kategorie]),
              z.choice(CAP_EINSTIEG).format(von=von, bis=bis, tmin=zahl(kalt[1]), tmax=zahl(warm[2]))]
    extras = [z.choice(CAP_WARM).format(tag=warm[0], t=zahl(warm[2])), z.choice(CAP_KALT).format(tag=kalt[0], t=zahl(kalt[1]))]
    if flaechen:
        extras.append(z.choice(CAP_FLAECHE).format(wort=flaechen[0][0], n=flaechen[0][1]))
    z.shuffle(extras)
    zeilen += extras[:2]
    zeilen += ["", z.choice(CAP_FRAGE), "", "Tief / Hoch in °C", "Quelle: Deutscher Wetterdienst (DWD)", "", " ".join(CAP_TAGS + z.sample(CAP_TAGS_POOL, 4))]
    return "\n".join(zeilen)
