"""Spielt assets/hamburg.riv im Browser ab und nimmt daraus ein MP4 auf (1080x1920, 15,25 s, 60 fps).

Die Rive-Datei bringt Layout, Icon-Loops, den Vorspann (Icon und Temperatur gross, ab 4,1 s Schwenk zur
Uebersicht) und die Aufbau-Animation mit. Hier pro Bild gesetzt werden: die Gradzahl im Vorspann,
sowie das Hochzaehlen von Wind und Feuchte, mit der gleichen Zeitachse wie Rive."""
import array, base64, json, re, shutil, subprocess, tempfile, wave
from pathlib import Path

import effekte

ROOT = Path(__file__).parent
# Tageszeit -> Name des Datenfelds in Rive (Namen stammen aus dem alten Layout, die Anbindung blieb)
ZEIT_KEY = {6: "Altona", 12: "Mitte", 16: "Eimsbuettel", 20: "Bergedorf", 23: "Wandsbek"}
TAG_KEY = "Nord"   # grosses Icon oben (Tageswetter)
SYMBOL_IDX = {"Sonne": 0, "Sonne_Wolke": 1, "Wolke": 2, "Regen": 3, "Schnee": 4, "Gewitter": 5,
              "Nebel": 6, "Mond": 7, "Schneeregen": 8,
              "Nieselregen": 9, "Starkregen": 10, "Mond_Wolke": 11}   # nur in der Tagesleiste, je nach Regenmenge
FPS = 60
MAX_SATZ = 30   # Zeichen: so viel passt bei 53 pt in die 904 px breite Zeile
SEKUNDEN = 15.25
# Zeitachse in Bildern bei 60 fps. VORSPANN = Laenge von "Warten" in Rive, danach laeuft "Intro"
VORSPANN = 266
# Ruhiges Wetter (Sonne, Wolke, Sonne/Wolke ohne Effekt): im Standbild vor dem Schwenk werden ab Bild KUERZEN_AB so viele Bilder
# uebersprungen, der Schwenk kommt frueher; die Gesamtlaenge bleibt (am Ende steht das Bild laenger). Bild 84 bis 246 steht still (Zaehlen fertig, Ueberschrift da).
KUERZEN_AB = 150
KUERZEN = 72
KUERZEN_AUDIO_UEBERBLENDUNG = 0.15   # s
# Hochzaehlen der grossen Tagestemperatur: erst die linke Zahl, kurze Pause, dann die rechte (Startbild je Zahl)
ZAEHL_START = (54, 100)
ZAEHL_DAUER = 38


def zaehl_start(tages_temp):
    """Startbilder der linken und rechten Zahl; steht links 0, zaehlt nur die rechte, und zwar gleich ab dem ersten Start."""
    zahlen = re.findall(r"\d+", tages_temp)
    return (ZAEHL_START[0],) * 2 if zahlen and int(zahlen[0]) == 0 else ZAEHL_START
WIND_ZAEHLEN = (VORSPANN + 147, VORSPANN + 180)    # startet nach einer kurzen Pause hinter dem Niederschlag
FEUCHTE_ZAEHLEN = (VORSPANN + 96, VORSPANN + 138)
# Start der Icon-Loops in Bildern (60 fps): zusammen mit dem Einblenden des Icons (wie in "Intro"), dadurch versetzt
LOOP_START = {"Nord": 34, **{k: VORSPANN + b for k, b in
                             (("Altona", 22), ("Mitte", 33), ("Eimsbuettel", 44), ("Bergedorf", 55), ("Wandsbek", 66))}}
# nur zum Messen der Wortbreiten (gleiche Schrift wie in Rive)
SCHRIFT = "assets/dmsans_extrabold.ttf"      # Ueberschrift (optische Groesse 14)
SCHRIFT_GRAD = "assets/dmsans_gradzahl.ttf"   # grosse Gradzahl (optische Groesse 9)


TEMP_GROESSE = 64   # Gradzahlen in der Liste
TAG_GROESSE = 144   # grosse Tagestemperatur
# Linke Tintenkante jedes Icons in seinem 140er-Feld (fuer das grosse Icon: buendig bei x = 88)
ICON_KANTE = {"Sonne": 33.6, "Sonne_Wolke": 25.4, "Wolke": 19.7, "Regen": 21.9, "Schnee": 21.9, "Gewitter": 21.9,
              "Nebel": 22.6, "Mond": 35.7, "Schneeregen": 21.9, "Mond_Wolke": 25.4}


NAVY = (0x0B, 0x1A, 0x52)
WEISS = (0xFF, 0xFF, 0xFF)
HELL_AB = 165   # Hintergrund heller als das -> dunkelblaue Schrift (positiv), sonst weisse (negativ)


WIND_STUFEN = (12, 20, 29, 39)   # km/h: ab hier 2 ... 5 volle Punkte (etwa Beaufort-Stufen)


def wind_punkte(wind):
    """Fuenf Punkte: so viele voll dunkelblau wie die Windstaerke, der Rest blass."""
    voll = 1 + sum(wind >= s for s in WIND_STUFEN)
    navy = (NAVY[0] << 16) | (NAVY[1] << 8) | NAVY[2]
    return {f"punkt{i}": (0xFF000000 if i <= voll else 0x2E000000) | navy for i in range(1, 6)}


# Alle Listen-Icons stehen in einer Spalte
# (x relativ zum Halter in der Icon-Mitte, um den sie beim Aufbau wachsen)
ICON_X = {"iconLinks": -42, "iconRechts": -42}
TAG_VERSATZ = {"Sonne_Wolke": -64, "Wolke": 20, "Regen": 50, "Schnee": 50, "Schneeregen": 50, "Gewitter": 50}   # nur im Vorspann: Verschiebung des grossen Icons in Pixeln (+ = nach rechts), damit es mittig sitzt
TAG_INNEN_X = -107.8   # Icon im Halter: der Halter sitzt genau in der Icon-Mitte
GELB = 0xFFFFE680
# Unter diesen Wolken haengt etwas (Tropfen, Flocken, Blitz): im Vorspann Icon hoeher und Temperatur tiefer
MIT_ANHAENGSEL = ("Regen", "Schnee", "Schneeregen", "Gewitter")


def tag_x(symbol):
    """x-Position des Halters (Mitte) vom grossen Icon (154 %), linke Tintenkante bei x = 88."""
    return round(88 - 540 - ICON_KANTE[symbol] * 1.54 - TAG_INNEN_X, 1)


def hell(rgb):
    return 0.299 * ((rgb >> 16) & 255) + 0.587 * ((rgb >> 8) & 255) + 0.114 * (rgb & 255) >= HELL_AB


def tinten(dunkel=False):
    """Alles ausserhalb der Kacheln hat eine Farbe: weiss, auf hellem Verlauf dunkelblau (ARGB-Ints)."""
    navy = 0xFF000000 | (NAVY[0] << 16) | (NAVY[1] << 8) | NAVY[2]
    farbe = navy if dunkel else 0xFFFFFFFF
    return {"tinte": farbe, "tinteHalb": (0x99000000 | (farbe & 0xFFFFFF)), "tinteZahl": farbe}


HTML = """<html><body style="margin:0;background:__HG__;position:relative;width:1080px;height:1920px;overflow:hidden">
<script>
// Eigene, schrittweise Uhr: jeder Aufruf von __step() ist genau ein Bild. So laeuft die Animation
// gleichmaessig und jedes Bild wird einzeln abfotografiert.
window.__t = 0; window.__q = [];
window.requestAnimationFrame = cb => { __q.push(cb); return __q.length; };
window.cancelAnimationFrame = () => {};
performance.now = () => window.__t;
window.__step = ms => { window.__t += ms; const cbs = __q.splice(0); cbs.forEach(cb => cb(window.__t)); };
</script>
<script src="https://unpkg.com/@rive-app/canvas@2.59.0/rive.js"></script>
<canvas id="c" width="1080" height="1920" style="position:relative;width:1080px;height:1920px"></canvas>
<canvas id="s" width="1080" height="1920" style="position:absolute;left:0;top:0;width:1080px;height:1920px"></canvas>
<div id="b" style="position:absolute;left:0;top:0;width:1080px;height:1920px;background:#fff;mix-blend-mode:difference;opacity:0"></div>
<script>
const D = __DATA__;
const bytes = Uint8Array.from(atob("__RIV__"), c => c.charCodeAt(0));
window.ready = false; let inst, r, F = 1;
// Schwenk vom Vorspann zur Uebersicht (Bild 247 bis 298), gleiche Kurve wie in Rive
const bez = (x1, y1, x2, y2) => x => {
  if (x <= 0) return 0; if (x >= 1) return 1;
  const v = (p, q, t) => 3 * p * t * (1 - t) * (1 - t) + 3 * q * t * t * (1 - t) + t * t * t;
  let a = 0, b = 1;
  for (let i = 0; i < 30; i++) { const t = (a + b) / 2; if (v(x1, x2, t) < x) a = t; else b = t; }
  return v(y1, y2, (a + b) / 2);
};
const schwenk = bez(0.75, 0, 0.15, 1);
const WIND_X0 = 190.6;   // linke Kante der Windzahl (x von Wind_Wert in Rive)
const messer = document.createElement('canvas').getContext('2d');
const breite = (text, px, abstand = -1, art = 'Messschrift') => { messer.font = '800 ' + px + 'px ' + art; messer.letterSpacing = abstand + 'px'; return messer.measureText(text).width; };
const schrift = new FontFace('Messschrift', Uint8Array.from(atob("__SCHRIFT__"), c => c.charCodeAt(0)), {weight: '800'});
const grad = new FontFace('Gradschrift', Uint8Array.from(atob("__GRAD__"), c => c.charCodeAt(0)), {weight: '800'});
Promise.all([schrift.load(), grad.load()]).then(() => { document.fonts.add(schrift); document.fonts.add(grad); r = new rive.Rive({buffer: bytes.buffer.slice(0), canvas: document.getElementById('c'),
  artboard: 'Hamburg_Karte', stateMachine: 'State Machine 1', autoplay: true, autoBind: false,
  onLoad: () => {
    r.resizeDrawingSurfaceToCanvas();
    inst = r.viewModelByName('HamburgWetter').instance();
    // Ueberschrift: ein Textfeld je Wort (hoechstens 6), damit die Woerter nacheinander erscheinen
    const w = D.satz.split(' '), teile = w.length > 6 ? [...w.slice(0, 5), w.slice(5).join(' ')] : w;
    for (let i = 0; i < 6; i++) {
      inst.string('satzWort' + (i + 1)).value = teile[i] || '';
      inst.number('satzX' + (i + 1)).value = i && i < teile.length ? breite(teile.slice(0, i).join(' ') + ' ', 58) : 0;
    }
    F = Math.min(1.69, 904 / breite(D.satz, 58));   // Vergroesserung im Vorspann, lange Saetze weniger
    for (const [k, v] of Object.entries(D.ereignisse)) inst.string(k).value = v;
    inst.string('feiertag').value = D.feiertag;
    inst.string('sonnenaufgang').value = D.auf;
    inst.string('sonnenuntergang').value = D.unter;
    inst.string('niederschlagTitel').value = D.niederschlagTitel;
    inst.string('wind').value = '0';
    inst.string('windEinheit').value = 'km/h';
    // "km/h" steht fest dort, wo es beim Hoechstwert stehen wuerde; die Zahl davor ist rechtsbuendig und waechst nach links
    const wb = t => breite(t, 58, -1, 'Gradschrift');   // die Windzahl ist in der Schrift mit optischer Groesse 9 gesetzt
    inst.number('windEinheitX').value = WIND_X0 + wb(D.wind + ' km/h') - wb('km/h');
    inst.number('windZahlX').value = WIND_X0 + wb(String(D.wind)) - 300;   // 300 = Breite des Zahlenfeldes
    inst.string('feuchte').value = '0 %';
    inst.number('feuchteFuellung').value = 0;
    inst.number('tempGroesse').value = D.tempGroesse;
    inst.number('tagGroesse').value = D.tagGroesse;
    inst.number('tagX').value = D.tagX;
    inst.number('tagInnenX').value = D.tagInnenX;
    inst.number('iconLinks').value = D.iconLinks;
    inst.number('iconRechts').value = D.iconRechts;
    for (const [k, v] of Object.entries(D.farben)) inst.color(k).value = v;
    for (const [k, v] of Object.entries(D.orte)) {
      const o = inst.viewModel(k);
      o.number('symbol').value = v.symbol;
      o.string('temperatur').value = v.temp;
      o.boolean('laeuft').value = false;
      o.number('hintenGroesse').value = HINTEN;
      o.color('tinte').value = v.tinte; o.color('tinteHalb').value = v.tinteHalb; o.color('tinteZahl').value = v.tinteZahl;
    }
    r.bindViewModelInstance(inst);
    window.ready = true;
  }}); });
// Ease-out (stark abbremsend): schneller Start, weiches Ende
const ease = (a, b, f) => { const t = Math.min(1, Math.max(0, (f - a) / (b - a))); return 1 - Math.pow(1 - t, 3); };
__EFFEKTE__
// Der hintere Kreis der Wolke waechst mit derselben Kurve wie der vordere, aber VERSATZ Bilder spaeter
const HINTEN = 0;   // Groesse der zweiten, blassen Wolke hinter der Wolke in Prozent: 0 = nur eine einzelne Wolke (100 = wie frueher)
const VERSATZ = 6;
const POP = [[34,0],[36,100],[38,186],[40,250],[42,303],[44,336],[46,357],[50,371],[58,364],[68,357]];
const pop = f => { if (f <= 34) return 0; if (f >= 68) return 357;
  const i = POP.findIndex(p => p[0] >= f), [a, va] = POP[i - 1], [b, vb] = POP[i]; return va + (vb - va) * (f - a) / (b - a); };
// Wolkenkugeln gleiten wie in der Referenz langsam nach rechts und bremsen ab (nur das grosse Icon, Sonne bleibt stehen).
// Referenz: Mittelpunkt der weissen Kugel in Pixeln je Referenzbild (Pixel/Einheit = 5.46); unser Zeitstrahl liegt 22 Bilder spaeter.
const REF = [[12,417.3],[48,429.5],[54,431.5],[60,433],[66,435],[72,437],[78,439],[84,441],[90,442.5],[96,444.5],[102,446.5],[108,448],[114,450],[120,451.5],[126,453.5],[132,455],[138,456.5],[144,458.5],[150,460],[156,461.5],[162,463],[168,464.5],[174,466],[180,467.5],[186,468.5],[192,470],[198,471],[204,472.5],[210,473.5],[216,474.5],[222,475.5],[228,476],[234,477],[240,477.5],[246,478.5],[252,478.5]];
const GLEIT_FAKTOR = 0.4;   // Strecke im Verhaeltnis zur Referenz
const GLEIT_LINKS = -8;   // Versatz der Wolke am Anfang (Einheiten, ca. 5.5 px; negativ = nach rechts): ohne die blasse Zweitwolke sitzt die einzelne Wolke sonst links von der Gradzahl
const gleit = f => { const r = f - 22; if (r >= 252) return 0; if (r <= 12) return (478.5 - 417.3) / 5.46;
  const i = REF.findIndex(p => p[0] >= r), [a, ca] = REF[i - 1], [b, cb] = REF[i];
  return (478.5 - (ca + (cb - ca) * (r - a) / (b - a))) / 5.46; };
window.zaehl = f => {
  if (D.gleiten) { const n = inst.viewModel('Nord'); const g = GLEIT_FAKTOR * gleit(f), l = GLEIT_LINKS * (1 - schwenk((f - 247) / 51)); n.number('parallaxVorne').value = -g - l; n.number('parallaxHinten').value = -g / 10 - l; }
  inst.viewModel('Nord').number('hintenGroesse').value = HINTEN ? (f >= 68 + VERSATZ ? 100 : (pop(f) ? 100 * pop(f - VERSATZ) / pop(f) : 0)) : 0;
  const p = schwenk((f - 247) / 51);
  inst.string('datum').value = D.datum;   // steht von Anfang an da
  inst.number('tagY').value = -400 - 50 * D.platz * (1 - p);
  inst.number('tempDy').value = 40 * D.platz * (1 - p);
  // Gradzahl zaehlt von 0 hoch bzw. runter: schnell los, dann abbremsen
  const kz = a => 1 - Math.pow(1 - Math.min(1, Math.max(0, (f - a) / __ZD__)), 2);
  let nr = 0;
  const jetzt = D.tagesTemp.replace(/([-\u2212])?(\\d+)/g, (m, vz, z) => { const v = Math.round(z * kz([__ZS__][Math.min(nr++, 1)])); return (vz && v ? vz : '') + v; });
  // Zwei Textfelder: links der Tiefstwert (rechtsbuendig), rechts "/ Hoechstwert" (linksbuendig). Der Trennstrich
  // haengt nur am Endwert und wird beim Zaehlen gar nicht verschoben; die Zahlen wachsen nach aussen.
  const trenn = jetzt.indexOf(' /');
  inst.string('tagesTemp').value = jetzt.slice(0, trenn);
  inst.string('tagesTempRechts').value = jetzt.slice(trenn);
  const ganz = t => breite(t, 1440, -20, 'Gradschrift') / 10, strich = -ganz(D.tagesTemp.slice(D.tagesTemp.indexOf(' /')));
  inst.number('tempStrich').value = strich;
  inst.number('tempStrichLinks').value = strich - 700;   // 700 = Breite des linken Textfelds
  // im Vorspann mittig (nach dem Endwert)
  inst.number('tempDx').value = (ganz(D.tagesTemp) - ganz('0 / 7\u00b0')) / 2 * (1 - p);
  // Die Rive-Animation (Elternskalierung 1,69 -> 1) liegt gegenueber diesem Wert ein Bild zurueck; mit demselben Bild
  // gerechnet heben sich beide Skalierungen genau auf, sonst ruckelt ein langer Satz beim Schwenk.
  const pa = schwenk((f - 1 - 247) / 51);
  inst.number('tagX').value = D.tagX + D.tagVersatz * (1 - pa);   // Versatz des grossen Icons nur im Vorspann, beim Schwenk wieder auf 0
  inst.number('satzAnpassung').value = 100 * (F + (1 - F) * pa) / (1.69 - 0.69 * pa);
  for (const [k, start] of Object.entries(D.start)) if (f >= start) inst.viewModel(k).boolean('laeuft').value = true;
  inst.string('wind').value = String(Math.round(D.wind * ease(__WZ0__, __WZ1__, f)));
  const e = ease(__FZ0__, __FZ1__, f);
  inst.string('feuchte').value = Math.round(D.feuchte * e) + ' %';
  inst.number('feuchteFuellung').value = D.feuchte * e;
};
// Vorlauf (nicht im Video): kurz laufen lassen, damit das Rive-Logo verschwindet, dann von vorn starten
window.vorlauf = () => {
  for (let i = 0; i < 180; i++) __step(1000 / 60);
  r.stop(); r.play('State Machine 1'); window.__t = 0; zaehl(0); effekt(0);
};
window.bild = (i, ms) => { const s = i >= D.kuerzenAb ? D.kuerzen : 0; if (D.kuerzen && i === D.kuerzenAb) __step(ms * D.kuerzen); zaehl(i + 1 + s); __step(ms); effekt(i + s); };
</script></body></html>"""


TICK_ABSTAND = 3        # Bilder: hoechstens 20 Ticks pro Sekunde
TICK_DB = -22                            # Spitzenpegel des Zaehl-Ticks in dBFS
TABELLE_AB = 290                         # Videobild der ersten Tabellenzeile; tabelle.wav enthaelt alle fuenf


def tick_bilder(n, tages_temp, wind, feuchte, kuerzen=0):
    """Videobilder, in denen sich eine hochzaehlende Zahl aendert. Gleiche Formeln wie window.zaehl."""
    teil = lambda a, b, f: min(1.0, max(0.0, (f - a) / (b - a)))
    rund = lambda x: int(x + 0.5)
    def zahlen(i):
        f = i + 1 + (kuerzen if i >= KUERZEN_AB else 0)       # Bild i zeigt zaehl(i + 1), nach dem Kuerzen entsprechend spaeter
        ks = [1 - (1 - teil(a, a + ZAEHL_DAUER, f)) ** 2 for a in zaehl_start(tages_temp)]
        grad = [rund(int(z) * ks[min(j, 1)]) for j, z in enumerate(re.findall(r"\d+", tages_temp))]
        w = rund(wind * (1 - (1 - teil(*WIND_ZAEHLEN, f)) ** 3))
        r = rund(feuchte * (1 - (1 - teil(*FEUCHTE_ZAEHLEN, f)) ** 3))
        return grad + [w, r]
    wechsel = [i for i in range(1, n) if zahlen(i) != zahlen(i - 1)]
    ticks = []
    for i in wechsel:
        if not ticks or i - ticks[-1] >= TICK_ABSTAND:
            ticks.append(i)
    # jede Zahlengruppe endet hoerbar auf dem Endwert
    for j, i in enumerate(wechsel):
        if (j + 1 == len(wechsel) or wechsel[j + 1] - i > 10) and i not in ticks:
            ticks[max(k for k, t in enumerate(ticks) if t < i)] = i
    return ticks


def lade_klang(datei, pegel_db):
    """Kurzer Klang aus assets/ton, auf den gewuenschten Spitzenpegel gebracht."""
    with wave.open(str(datei), "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, 48000):
            raise RuntimeError(f"{datei} muss 48 kHz, mono, 16 bit sein")
        x = array.array("h", w.readframes(w.getnframes()))
    f = 1 if pegel_db is None else 32767 * 10 ** (pegel_db / 20) / max(1, max(abs(v) for v in x))
    return [v * f for v in x]


def schreibe_ticks(ziel, bilder, sekunden, fps, tick=None, tabelle=None, tabelle_ab=TABELLE_AB):
    """Tonspur mit den Zaehl-Ticks und den Klaengen zum Aufbau der Tabelle."""
    spur = array.array("h", bytes(2 * int(sekunden * 48000)))
    for datei, pegel_db, wann in ((tick or ROOT / "assets/ton/tick.wav", TICK_DB, bilder),
                                  (tabelle or ROOT / "assets/ton/tabelle.wav", None, (tabelle_ab,))):
        klang = lade_klang(datei, pegel_db)
        for bild in wann:
            ab = bild * 48000 // fps
            for k, v in enumerate(klang[:max(0, len(spur) - ab)]):
                spur[ab + k] = max(-32768, min(32767, spur[ab + k] + int(v)))
    with wave.open(str(ziel), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes(spur.tobytes())


def render_rive(zeiten, datum, mp4, satz, wind, feuchte, sonnenaufgang, sonnenuntergang, farben, dunkel=False, zahl_weiss=False, feiertag="", effekte_namen=(), hintergrund=(0x0B1A52, 0x0B1A52),
                sekunden=SEKUNDEN, fps=FPS, tag_symbol="Wolke", tages_temp="", gelb=True, ton=(), niederschlag_titel="Regen"):
    """zeiten: {6|12|16|20|23: {"symbol": name, "temp": "3°", "ereignis": "Regen"|""}}; farben: {"farbe6": 0xAARRGGBB, ...} (Rive-Kachel, unsichtbar)
    tag_symbol/tages_temp: grosses Icon und "tief / hoch" oben; gelb: Feiertag in Gelb statt Textfarbe; ton: Tonspuren, schon fertig ausgepegelt"""
    from playwright.sync_api import sync_playwright
    if len(satz) > MAX_SATZ or "\n" in satz:
        raise RuntimeError(f"Satz passt nicht in eine Zeile ({len(satz)} Zeichen, max {MAX_SATZ}): {satz!r}")
    orte = {ZEIT_KEY[h]: {"symbol": SYMBOL_IDX[z["ereignis"] if z["symbol"] == "Regen" and z.get("ereignis") in ("Nieselregen", "Starkregen") else z["symbol"]], "temp": z["temp"], **tinten(dunkel)} for h, z in zeiten.items()}
    orte[TAG_KEY] = {"symbol": SYMBOL_IDX[tag_symbol], "temp": "", **tinten(dunkel)}
    navy = 0xFF000000 | (NAVY[0] << 16) | (NAVY[1] << 8) | NAVY[2]
    textfarben = {"feiertagFarbe": GELB if gelb and not dunkel else tinten(dunkel)["tinte"],
                  "quelleFarbe": tinten(dunkel)["tinte"]}  # Quellenzeile wie der uebrige Text
    ereignisse = {f"ereignis{h}": "\u00a0\u00a0\u00a0" + z["ereignis"] if z.get("ereignis") else "" for h, z in zeiten.items()}   # geschuetzte Leerzeichen: Abstand zur Tageszeit
    daten = {"datum": datum, "orte": orte, "ereignisse": ereignisse, "niederschlagTitel": niederschlag_titel, "satz": satz, "feiertag": feiertag, "wind": int(wind), "feuchte": int(feuchte),
             "auf": sonnenaufgang, "unter": sonnenuntergang, "farben": {**{k: v & 0x00FFFFFF for k, v in farben.items()}, **wind_punkte(wind), **textfarben},
             "start": LOOP_START, **ICON_X, "tempGroesse": TEMP_GROESSE, "tagGroesse": TAG_GROESSE,
             "tagX": tag_x(tag_symbol), "tagVersatz": TAG_VERSATZ.get(tag_symbol, 0), "tagInnenX": TAG_INNEN_X, "tagesTemp": tages_temp,
             "platz": int(tag_symbol in MIT_ANHAENGSEL)}
    daten.update(effekte.daten(effekte_namen))
    daten["tinte"] = "#0B1A52" if dunkel else "#FFFFFF"
    daten["gleiten"] = tag_symbol in ("Wolke", "Sonne_Wolke")
    kurz = KUERZEN if tag_symbol == "Sonne" and not [x for x in effekte_namen if x not in ("ruhe", "wolken")] else 0   # "ruhe" nur fuer Demos
    daten["kuerzen"], daten["kuerzenAb"] = kurz, KUERZEN_AB
    daten["bilder"] = int(round(sekunden * fps))
    if kurz:    # Icon-Schleife (Sonne pulsiert sonst) erst mit dem Schwenk, nicht im Standbild davor
        daten["start"] = {**daten["start"], "Nord": 247}
    if daten["gleiten"]:    # Wolke/Sonne+Wolke: nur die Kugeln gleiten, Sonne bleibt statisch (keine Icon-Schleife im grossen Icon)
        daten["start"] = {**daten["start"], "Nord": 10 ** 6}
    riv = base64.b64encode((ROOT / "assets/hamburg.riv").read_bytes()).decode()
    schrift = base64.b64encode((ROOT / SCHRIFT).read_bytes()).decode()
    grad = base64.b64encode((ROOT / SCHRIFT_GRAD).read_bytes()).decode()
    hg = "linear-gradient(#%06X,#%06X)" % hintergrund
    html = (HTML.replace("__HG__", hg).replace("__EFFEKTE__", effekte.JS).replace("__DATA__", json.dumps(daten, ensure_ascii=False)).replace("__RIV__", riv).replace("__SCHRIFT__", schrift).replace("__GRAD__", grad)
            .replace("__ZD__", str(ZAEHL_DAUER)).replace("__ZS__", ", ".join(map(str, zaehl_start(tages_temp)))).replace("__WZ0__", str(WIND_ZAEHLEN[0])).replace("__WZ1__", str(WIND_ZAEHLEN[1]))
            .replace("__FZ0__", str(FEUCHTE_ZAEHLEN[0])).replace("__FZ1__", str(FEUCHTE_ZAEHLEN[1])))
    tmp = Path(tempfile.mkdtemp())
    page_file = tmp / "rive.html"
    page_file.write_text(html, encoding="utf-8")
    bilder = tmp / "bilder"
    bilder.mkdir()
    n = int(round(sekunden * fps))   # Gesamtlaenge bleibt, die gewonnene Zeit steht am Ende
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_context(viewport={"width": 1080, "height": 1920}).new_page()
        pg.goto(page_file.as_uri())
        # Rive laedt (WASM) teils erst nach einem Animationsbild -> waehrend des Wartens Bilder weiterschalten
        for _ in range(600):
            if pg.evaluate("window.ready === true"):
                break
            pg.evaluate("window.__step(16)")
            pg.wait_for_timeout(100)
        else:
            raise RuntimeError("Rive-Seite wurde nicht fertig geladen")
        pg.evaluate("window.vorlauf()")
        for i in range(n):
            pg.evaluate(f"window.bild({i}, {1000 / fps})")
            pg.screenshot(path=str(bilder / f"b_{i:04d}.png"))
        pg.screenshot(path=str(mp4.with_suffix(".png")))
        b.close()
    if ton:     # zur Tonspur: ein Tick je hochgezaehlter Zahl, passend zu den Werten des Tages
        ticks = tick_bilder(n, tages_temp, int(wind), int(feuchte), kurz)
        schreibe_ticks(tmp / "ticks.wav", ticks, n / fps, fps, tabelle_ab=TABELLE_AB - kurz)
        print(f"Zaehl-Ticks: {len(ticks)}")
        ton = (*ton, tmp / "ticks.wav")
    spuren = [arg for datei in ton for arg in ("-i", str(datei))]
    mischen = []
    if ton:
        # Schwenk frueher: nur die Tonspuren mit den Swooshes (assets/ton) um dasselbe Stueck kuerzen, kurz ueberblendet; Musik und Atmo bleiben
        ue, schnitt = KUERZEN_AUDIO_UEBERBLENDUNG, []
        if kurz:
            a, b = KUERZEN_AB / fps, (KUERZEN_AB + kurz) / fps
            for k in range(len(ton) - 1):
                if Path(ton[k]).parent.name != "ton":    # Musik und Natur-Atmo bleiben unveraendert
                    continue
                schnitt.append(f"[{k + 1}:a]atrim=0:{a + ue:.4f},asetpts=PTS-STARTPTS[x{k}];[{k + 1}:a]atrim={b:.4f},asetpts=PTS-STARTPTS[y{k}];"
                               f"[x{k}][y{k}]acrossfade=d={ue}:c1=tri:c2=tri[c{k}];")
        ein = "".join(f"[c{k}]" if kurz and k < len(ton) - 1 and Path(ton[k]).parent.name == "ton" else f"[{k + 1}:a]" for k in range(len(ton)))
        mischen = ["-filter_complex", f"{''.join(schnitt)}{ein}amix=inputs={len(ton)}:duration=longest:normalize=0,alimiter=limit=0.7:level=disabled,apad[ton]",
                   "-map", "0:v", "-map", "[ton]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(bilder / "b_%04d.png"), *spuren,
                    "-vf", "format=yuv420p", "-r", str(fps), "-c:v", "libx264", "-crf", "14", *mischen,
                    "-t", str(n / fps), "-movflags", "+faststart", str(mp4)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    pruefe_video(mp4, n, fps, bool(ton))


def pruefe_video(mp4, n, fps, mit_ton=False):
    """Stellt sicher, dass das Video wirklich mit der erwarteten Bildrate und Bildzahl herauskommt."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
                          "-show_entries", "stream=r_frame_rate,avg_frame_rate,nb_read_frames,width,height",
                          "-of", "json", str(mp4)], check=True, capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    if num / den != fps or int(s["nb_read_frames"]) != n or (s["width"], s["height"]) != (1080, 1920):
        raise RuntimeError(f"Video hat nicht das erwartete Format: {s}")
    if mit_ton and not subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name",
                                       "-of", "csv=p=0", str(mp4)], check=True, capture_output=True, text=True).stdout.strip():
        raise RuntimeError("Video hat keine Tonspur")
    print(f"Video geprueft: {s['width']}x{s['height']}, {num / den:g} fps, {s['nb_read_frames']} Bilder")
