"""Spielt assets/hamburg.riv im Browser ab und nimmt daraus ein MP4 auf (1080x1920, 10 s, 60 fps).

Die Rive-Datei bringt Layout, Icon-Loops und die Aufbau-Animation (2 s) mit. Nur das Hochzaehlen von
Wind und Feuchte (inkl. Fuellung des Kreises) wird hier pro Bild gesetzt, mit der gleichen Zeitachse
wie die Rive-Animation."""
import base64, json, shutil, subprocess, tempfile
from pathlib import Path

import effekte

ROOT = Path(__file__).parent
# Tageszeit -> Name des Datenfelds in Rive (Namen stammen aus dem alten Layout, die Anbindung blieb)
ZEIT_KEY = {6: "Altona", 12: "Mitte", 18: "Eimsbuettel", 22: "Wandsbek"}
SYMBOL_IDX = {"Sonne": 0, "Sonne_Wolke": 1, "Wolke": 2, "Regen": 3, "Schnee": 4, "Gewitter": 5,
              "Nebel": 6, "Mond": 7, "Schneeregen": 8}
FPS = 60
MAX_SATZ = 30   # Zeichen: so viel passt bei 52 pt in die 960 px breite Zeile
SEKUNDEN = 10
# Zeitachse der Aufbau-Animation in Bildern bei 60 fps (muss zu "Intro" in Rive passen)
WIND_ZAEHLEN = (64, 126)
FEUCHTE_ZAEHLEN = (123, 168)
# Start der Icon-Loops je Spalte in Bildern (60 fps): die Loops laufen versetzt, nicht im Gleichtakt
LOOP_START = {"Altona": 42, "Mitte": 66, "Eimsbuettel": 90, "Wandsbek": 114}


def temp_breite(txt):
    """Grobe Breite in Schrift-Einheiten (Ziffer 0.64, Grad 0.45, Minus 0.42)."""
    return sum(0.45 if c == "°" else 0.42 if c in "-−" else 0.64 for c in txt)


def temp_groesse(temps, maxbreite=200, gross=170):
    """Eine gemeinsame Schriftgroesse fuer alle Gradzahlen: zweistellige und negative werden kleiner."""
    return min(gross, int(maxbreite / max(temp_breite(t) for t in temps)))


NAVY = (0x0B, 0x1A, 0x52)
WEISS = (0xFF, 0xFF, 0xFF)
HELL_AB = 165   # Hintergrund heller als das -> dunkelblaue Schrift (positiv), sonst weisse (negativ)


WIND_STUFEN = (6, 12, 20, 29, 39)   # km/h: ab hier 2 ... 6 volle Punkte (etwa Beaufort-Stufen)


def wind_punkte(wind):
    """Sechs Punkte: so viele voll dunkelblau wie die Windstaerke, der Rest blass."""
    voll = 1 + sum(wind >= s for s in WIND_STUFEN)
    navy = (NAVY[0] << 16) | (NAVY[1] << 8) | NAVY[2]
    return {f"punkt{i}": (0xFF000000 if i <= voll else 0x2E000000) | navy for i in range(1, 7)}


# Sichtbarer Rand je Symbol (links, rechts) ab der x-Position des Icons; damit stehen die aeusseren
# Icons buendig mit "Wind" (x=88) bzw. dem rechten Rand (x=992), so wie die Uhrzeit und Temperatur darunter.
ICON_RAND = {"Sonne": (31, 109), "Sonne_Wolke": (24, 115), "Wolke": (20, 116), "Regen": (22, 114), "Schnee": (22, 114),
             "Gewitter": (22, 114), "Nebel": (22, 118), "Mond": (36, 113), "Schneeregen": (22, 114)}
SPALTE_RAND = 452   # linker/rechter Rand in Koordinaten der Gruppe "Inhalt" (Mitte = 540)


def icon_x(zeiten):
    links = ICON_RAND.get(zeiten[6]["symbol"])
    rechts = ICON_RAND.get(zeiten[22]["symbol"])
    return {"iconLinks": -SPALTE_RAND - links[0] if links else -430,
            "iconRechts": SPALTE_RAND - rechts[1] if rechts else 290}


def tinten(argb, dunkel=False, zahl_weiss=False):
    """Icons, Uhrzeiten, Titel weiss (auf hellem Verlauf dunkelblau); Gradzahlen dunkelblau (ARGB-Ints)."""
    navy = 0xFF000000 | (NAVY[0] << 16) | (NAVY[1] << 8) | NAVY[2]
    weiss = navy if dunkel else 0xFFFFFFFF
    return {"tinte": weiss, "tinteHalb": (0x99000000 | (navy & 0xFFFFFF)) if dunkel else 0x99FFFFFF, "tinteZahl": 0xFFFFFFFF if zahl_weiss else navy}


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
<canvas id="c" width="1080" height="1920" style="width:1080px;height:1920px"></canvas>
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
    inst.string('feiertag').value = D.feiertag;
    inst.string('sonnenaufgang').value = D.auf;
    inst.string('sonnenuntergang').value = D.unter;
    inst.string('wind').value = '0';
    inst.string('feuchte').value = '0 %';
    inst.number('feuchteFuellung').value = 0;
    inst.number('tempGroesse').value = D.tempGroesse;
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
                sekunden=SEKUNDEN, fps=FPS):
    """zeiten: {6|12|18|22: {"symbol": name, "temp": "3°"}}; farben: {"farbe6": 0xAARRGGBB, ...}"""
    from playwright.sync_api import sync_playwright
    if len(satz) > MAX_SATZ or "\n" in satz:
        raise RuntimeError(f"Satz passt nicht in eine Zeile ({len(satz)} Zeichen, max {MAX_SATZ}): {satz!r}")
    orte = {ZEIT_KEY[h]: {"symbol": SYMBOL_IDX[z["symbol"]], "temp": z["temp"], **tinten(farben[f"farbe{h}"], dunkel, zahl_weiss)} for h, z in zeiten.items()}
    daten = {"datum": datum, "orte": orte, "satz": satz, "feiertag": feiertag, "wind": int(wind), "feuchte": int(feuchte),
             "auf": sonnenaufgang, "unter": sonnenuntergang, "farben": {**{k: v & 0x00FFFFFF for k, v in farben.items()}, **wind_punkte(wind)},
             "start": LOOP_START, **icon_x(zeiten), "tempGroesse": temp_groesse([z["temp"] for z in zeiten.values()])}
    daten.update(effekte.daten(effekte_namen))
    daten["bilder"] = int(round(sekunden * fps))
    riv = base64.b64encode((ROOT / "assets/hamburg.riv").read_bytes()).decode()
    hg = "linear-gradient(#%06X,#%06X)" % hintergrund
    html = (HTML.replace("__HG__", hg).replace("__EFFEKTE__", effekte.JS).replace("__DATA__", json.dumps(daten, ensure_ascii=False)).replace("__RIV__", riv)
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
