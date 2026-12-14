"""Spielt assets/hamburg.riv im Browser ab und nimmt daraus ein MP4 auf (1080x1920, 10 s, 60 fps).

Die Rive-Datei bringt Layout, Icon-Loops und die Aufbau-Animation (2 s) mit. Nur das Hochzaehlen von
Wind und Feuchte (inkl. Fuellung des Kreises) wird hier pro Bild gesetzt, mit der gleichen Zeitachse
wie die Rive-Animation."""
import base64, json, shutil, subprocess, tempfile
from pathlib import Path

import effekte

ROOT = Path(__file__).parent
# Tageszeit -> Name des Datenfelds in Rive (Namen stammen aus dem alten Layout, die Anbindung blieb)
ZEIT_KEY = {6: "Altona", 12: "Mitte", 16: "Eimsbuettel", 20: "Bergedorf", 23: "Wandsbek"}
TAG_KEY = "Nord"   # grosses Icon oben (Tageswetter)
SYMBOL_IDX = {"Sonne": 0, "Sonne_Wolke": 1, "Wolke": 2, "Regen": 3, "Schnee": 4, "Gewitter": 5,
              "Nebel": 6, "Mond": 7, "Schneeregen": 8}
FPS = 60
MAX_SATZ = 30   # Zeichen: so viel passt bei 53 pt in die 904 px breite Zeile
SEKUNDEN = 10
# Zeitachse der Aufbau-Animation in Bildern bei 60 fps (muss zu "Intro" in Rive passen)
WIND_ZAEHLEN = (92, 125)
FEUCHTE_ZAEHLEN = (72, 114)
# Start der Icon-Loops in Bildern (60 fps): zusammen mit dem Einblenden des Icons (wie in "Intro"), dadurch versetzt
LOOP_START = {"Nord": 10, "Altona": 22, "Mitte": 33, "Eimsbuettel": 44, "Bergedorf": 55, "Wandsbek": 66}


TEMP_GROESSE = 64   # Gradzahlen in der Liste
TAG_GROESSE = 144   # grosse Tagestemperatur
# Linke Tintenkante jedes Icons in seinem 140er-Feld (fuer das grosse Icon: buendig bei x = 88)
ICON_KANTE = {"Sonne": 33.6, "Sonne_Wolke": 25.4, "Wolke": 19.7, "Regen": 21.9, "Schnee": 21.9, "Gewitter": 21.9,
              "Nebel": 22.6, "Mond": 35.7, "Schneeregen": 21.9}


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
TAG_INNEN_X = -107.8   # Icon im Halter: der Halter sitzt genau in der Icon-Mitte
GELB = 0xFFFFE680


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


# Hamburg-Silhouette hinter der Tabelle: liegt zwischen Verlauf und Rive, in der Farbe des Verlaufs, laeuft nach unten aus
SIL_DECKUNG = 0.16
SIL_HINTEN = 1.0      # beide Ebenen im selben Ton, damit die Flaeche durchgaengig bleibt; Tiefe entsteht durch das Tempo
# (Datei, Staerke, Weg in Pixeln ueber das ganze Video: negativ = nach links, Mitte = Grundposition) - hinten zuerst
SIL_EBENEN = (("silhouette_hinten.svg", SIL_HINTEN, -17), ("silhouette_vorne.svg", 1.0, -84))
SIL_TIEFER = 0        # Silhouette samt Ausblendung um so viele Pixel nach unten
SIL_GOLD = 0xE9A93A   # auf dem hellen Sonnen-Verlauf, dessen obere Farbe zu blass waere


HELL_MITTE, HELL_KACHELN, HELL_UNTEN = 0.10, 0.13, 0.0   # dunkle Verlaeufe aufhellen (Anteil Weiss): Tabelle, Kacheln, unterer Rand


def verlauf(oben, unten, dunkel):
    """CSS-Verlauf oben -> unten; bei weisser Schrift in der Mitte und unten etwas heller."""
    if dunkel:
        return "linear-gradient(#%06X,#%06X)" % (oben, unten)
    teile = lambda c: ((c >> 16) & 255, (c >> 8) & 255, c & 255)
    heller = lambda c, a: "#%02X%02X%02X" % tuple(round(x + (255 - x) * a) for x in c)
    o, u = teile(oben), teile(unten)
    mitte = [(a + b) / 2 for a, b in zip(o, u)]
    kacheln = [a + (b - a) * 0.72 for a, b in zip(o, u)]
    return f"linear-gradient(#{oben:06X},{heller(mitte, HELL_MITTE)} 55%,{heller(kacheln, HELL_KACHELN)} 72%,{heller(u, HELL_UNTEN)})"


def silhouette(farbe):
    ebenen = ""
    for datei, staerke, weg in SIL_EBENEN:
        svg = (ROOT / "assets" / datei).read_text(encoding="utf-8")
        ebenen += svg.replace("<svg", f'<svg data-weg="{weg}" style="position:absolute;left:-118px;top:{577.8 + SIL_TIEFER}px;width:1473.9px;height:737px;'
                                      f'overflow:visible;opacity:{staerke}"', 1)
    maske = f"linear-gradient(#000 {670 + SIL_TIEFER}px,rgba(0,0,0,.9) {1220 + SIL_TIEFER}px,transparent {1620 + SIL_TIEFER}px)"
    return (f'<style>#silhouette svg,#silhouette svg *{{fill:#{farbe:06X}!important}}</style>'
            f'<div id="silhouette" style="position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden;'
            f'opacity:{SIL_DECKUNG};-webkit-mask-image:{maske};mask-image:{maske}">{ebenen}</div>')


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
__SIL__
<canvas id="c" width="1080" height="1920" style="position:relative;width:1080px;height:1920px"></canvas>
<canvas id="s" width="1080" height="1920" style="position:absolute;left:0;top:0;width:1080px;height:1920px"></canvas>
<script>
const D = __DATA__;
const bytes = Uint8Array.from(atob("__RIV__"), c => c.charCodeAt(0));
window.ready = false; let inst, r;
r = new rive.Rive({buffer: bytes.buffer.slice(0), canvas: document.getElementById('c'),
  artboard: 'Hamburg_Karte', stateMachine: 'State Machine 1', autoplay: true, autoBind: false,
  onLoad: () => {
    r.resizeDrawingSurfaceToCanvas();
    inst = r.viewModelByName('HamburgWetter').instance();
    inst.string('datum').value = D.datum;
    inst.string('satz').value = D.satz;
    for (const [k, v] of Object.entries(D.ereignisse)) inst.string(k).value = v;
    inst.string('feiertag').value = D.feiertag;
    inst.string('sonnenaufgang').value = D.auf;
    inst.string('sonnenuntergang').value = D.unter;
    inst.string('wind').value = '0';
    inst.string('feuchte').value = '0 %';
    inst.number('feuchteFuellung').value = 0;
    inst.number('tempGroesse').value = D.tempGroesse;
    inst.number('tagGroesse').value = D.tagGroesse;
    inst.number('tagX').value = D.tagX;
    inst.number('tagInnenX').value = D.tagInnenX;
    inst.string('tagesTemp').value = D.tagesTemp;
    inst.number('iconLinks').value = D.iconLinks;
    inst.number('iconRechts').value = D.iconRechts;
    for (const [k, v] of Object.entries(D.farben)) inst.color(k).value = v;
    for (const [k, v] of Object.entries(D.orte)) {
      const o = inst.viewModel(k);
      o.number('symbol').value = v.symbol;
      o.string('temperatur').value = v.temp;
      o.boolean('laeuft').value = false;
      o.color('tinte').value = v.tinte; o.color('tinteHalb').value = v.tinteHalb; o.color('tinteZahl').value = v.tinteZahl;
    }
    r.bindViewModelInstance(inst);
    window.ready = true;
  }});
// Ease-out (stark abbremsend): schneller Start, weiches Ende
const ease = (a, b, f) => { const t = Math.min(1, Math.max(0, (f - a) / (b - a))); return 1 - Math.pow(1 - t, 3); };
__EFFEKTE__
window.zaehl = f => {
  for (const s of document.querySelectorAll('#silhouette svg')) s.style.transform = `translateX(${(f / D.bilder - 0.5) * s.dataset.weg}px)`;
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
window.bild = (i, ms) => { __step(ms); zaehl(i + 1); effekt(i); };
</script></body></html>"""


def render_rive(zeiten, datum, mp4, satz, wind, feuchte, sonnenaufgang, sonnenuntergang, farben, dunkel=False, zahl_weiss=False, feiertag="", effekte_namen=(), hintergrund=(0x0B1A52, 0x0B1A52),
                sekunden=SEKUNDEN, fps=FPS, tag_symbol="Wolke", tages_temp="", gelb=True):
    """zeiten: {6|12|16|20|23: {"symbol": name, "temp": "3°", "ereignis": "Regen"|""}}; farben: {"farbe6": 0xAARRGGBB, ...} (Rive-Kachel, unsichtbar)
    tag_symbol/tages_temp: grosses Icon und "tief / hoch" oben; gelb: Feiertag in Gelb statt Textfarbe"""
    from playwright.sync_api import sync_playwright
    if len(satz) > MAX_SATZ or "\n" in satz:
        raise RuntimeError(f"Satz passt nicht in eine Zeile ({len(satz)} Zeichen, max {MAX_SATZ}): {satz!r}")
    orte = {ZEIT_KEY[h]: {"symbol": SYMBOL_IDX[z["symbol"]], "temp": z["temp"], **tinten(dunkel)} for h, z in zeiten.items()}
    orte[TAG_KEY] = {"symbol": SYMBOL_IDX[tag_symbol], "temp": "", **tinten(dunkel)}
    navy = 0xFF000000 | (NAVY[0] << 16) | (NAVY[1] << 8) | NAVY[2]
    textfarben = {"feiertagFarbe": GELB if gelb and not dunkel else tinten(dunkel)["tinte"],
                  "quelleFarbe": tinten(dunkel)["tinte"]}  # Quellenzeile wie der uebrige Text
    ereignisse = {f"ereignis{h}": z.get("ereignis", "") for h, z in zeiten.items()}
    daten = {"datum": datum, "orte": orte, "ereignisse": ereignisse, "satz": satz, "feiertag": feiertag, "wind": int(wind), "feuchte": int(feuchte),
             "auf": sonnenaufgang, "unter": sonnenuntergang, "farben": {**{k: v & 0x00FFFFFF for k, v in farben.items()}, **wind_punkte(wind), **textfarben},
             "start": LOOP_START, **ICON_X, "tempGroesse": TEMP_GROESSE, "tagGroesse": TAG_GROESSE,
             "tagX": tag_x(tag_symbol), "tagInnenX": TAG_INNEN_X, "tagesTemp": tages_temp}
    daten.update(effekte.daten(effekte_namen))
    daten["bilder"] = int(round(sekunden * fps))
    riv = base64.b64encode((ROOT / "assets/hamburg.riv").read_bytes()).decode()
    hg = verlauf(*hintergrund, dunkel)
    sil = silhouette(SIL_GOLD if dunkel else hintergrund[0])
    html = (HTML.replace("__SIL__", sil).replace("__HG__", hg).replace("__EFFEKTE__", effekte.JS).replace("__DATA__", json.dumps(daten, ensure_ascii=False)).replace("__RIV__", riv)
            .replace("__WZ0__", str(WIND_ZAEHLEN[0])).replace("__WZ1__", str(WIND_ZAEHLEN[1]))
            .replace("__FZ0__", str(FEUCHTE_ZAEHLEN[0])).replace("__FZ1__", str(FEUCHTE_ZAEHLEN[1])))
    tmp = Path(tempfile.mkdtemp())
    page_file = tmp / "rive.html"
    page_file.write_text(html, encoding="utf-8")
    bilder = tmp / "bilder"
    bilder.mkdir()
    n = int(round(sekunden * fps))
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
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(bilder / "b_%04d.png"),
                    "-vf", "format=yuv420p", "-r", str(fps), "-c:v", "libx264", "-crf", "14",
                    "-movflags", "+faststart", str(mp4)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    pruefe_video(mp4, n, fps)


def pruefe_video(mp4, n, fps):
    """Stellt sicher, dass das Video wirklich mit der erwarteten Bildrate und Bildzahl herauskommt."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
                          "-show_entries", "stream=r_frame_rate,avg_frame_rate,nb_read_frames,width,height",
                          "-of", "json", str(mp4)], check=True, capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    if num / den != fps or int(s["nb_read_frames"]) != n or (s["width"], s["height"]) != (1080, 1920):
        raise RuntimeError(f"Video hat nicht das erwartete Format: {s}")
    print(f"Video geprueft: {s['width']}x{s['height']}, {num / den:g} fps, {s['nb_read_frames']} Bilder")
