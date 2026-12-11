"""Spielt assets/hamburg.riv im Browser ab (mit allen Animationen), setzt die Tageswerte
und nimmt daraus ein MP4 auf (1080x1920, ca. 7 s)."""
import base64, shutil, subprocess, tempfile, time
from pathlib import Path

ROOT = Path(__file__).parent
RIV_KEY = {"PINNEBERG": "Altona", "ELMSHORN": "Eimsbuettel", "NORDERSTEDT": "Nord", "AHRENSBURG": "Wandsbek",
           "HAMBURG": "Mitte", "GEESTHACHT": "Bergedorf", "BUCHHOLZ": "Harburg"}
SYMBOL_IDX = {"Sonne": 0, "Sonne_Wolke": 1, "Wolke": 2, "Regen": 3, "Schnee": 4, "Gewitter": 5, "Nebel": 6, "Mond": 7}

# Mittelpunkte der Wetter-Symbole auf der 1080x1920-Flaeche (muessen zum Layout in Rive passen).
# Jedes Symbol ausser dem ersten wird von einer eigenen Rive-Instanz in einem kleinen Rundfenster
# gezeigt, die etwas spaeter gestartet wurde -> die Animationen laufen versetzt.
# Vier Tageszeiten-Karten: Altona = 6 Uhr, Mitte = 12 Uhr, Eimsbuettel = 18 Uhr, Wandsbek = 22 Uhr
# (die Namen stammen noch aus dem alten Karten-Layout, die Datenanbindung in Rive blieb gleich)
ZEIT_KEY = {6: "Altona", 12: "Mitte", 18: "Eimsbuettel", 22: "Wandsbek"}
ICONS = {"Altona": (171, 999), "Mitte": (417, 999), "Eimsbuettel": (663, 999), "Wandsbek": (909, 999)}
VERSATZ_MS = 375   # Abstand der Startzeiten, damit die vier Symbole versetzt animieren
R = 70             # Radius des Rundfensters um ein Symbol

HTML = """<html><body style="margin:0;background:#FCFDFE;position:relative;width:1080px;height:1920px;overflow:hidden">
<script>
// Eigene, schrittweise Uhr: jeder Aufruf von __step() ist genau ein Bild. So laeuft die Animation
// gleichmaessig (kein Ruckeln durch Bildschirmaufnahme) und jedes Bild wird einzeln abfotografiert.
window.__t = 0; window.__q = [];
window.requestAnimationFrame = cb => { __q.push(cb); return __q.length; };
window.cancelAnimationFrame = () => {};
performance.now = () => window.__t;
window.__step = ms => { window.__t += ms; const cbs = __q.splice(0); cbs.forEach(cb => cb(window.__t)); };
</script>
<script src="https://unpkg.com/@rive-app/canvas@2.59.0/rive.js"></script>
<script>
const DATA = __DATA__;
const ICONS = __ICONS__, VERSATZ = __VERSATZ__, R = __R__;
const bytes = Uint8Array.from(atob("__RIV__"), c => c.charCodeAt(0));
window.ready = false;
const namen = Object.keys(ICONS);
const ANZAHL = namen.length;
const instanzen = [];   // [k] -> Rive-Instanz
const fenster = [];
let c0 = null, goZeit = -1;
const FRAME = 1000 / 60;
function schritte(ms) { for (let t = 0; t < ms - 1e-6; t += FRAME) __step(FRAME); }

// Vorlauf (nicht im Video): erst laufen lassen, damit das Rive-Logo verschwindet, dann alle anhalten.
// Die Rundfenster werden zeitlich VOR dem Hauptbild gestartet, jedes um VERSATZ frueher -> versetzte Loops.
window.vorlauf = () => {
  schritte(3000);
  instanzen.forEach(r => r.stop());
  const T0 = (ANZAHL - 1) * VERSATZ;
  for (let t = 0; t <= T0 + 1e-6; t += VERSATZ) {
    // Fenster k startet bei t = (ANZAHL-1-k)*VERSATZ
    const k = ANZAHL - 1 - Math.round(t / VERSATZ);
    if (k >= 1) instanzen[k].play('State Machine 1');
    if (t < T0 - 1e-6) schritte(VERSATZ);
  }
};
window.go = () => {
  c0.style.visibility = 'visible';
  instanzen[0].play('State Machine 1');
  goZeit = 0;
};
// Ein Bild weiterschalten; die Rundfenster blenden nach dem Intro kurz ueber die Symbole
window.tick = ms => {
  __step(ms);
  if (goZeit >= 0) {
    goZeit += ms;
    const o = Math.min(1, Math.max(0, (goZeit - 1900) / 400));
    fenster.forEach(f => f.style.opacity = o);
  }
};
function starte(k) {
  const c = document.createElement('canvas');
  c.width = 1080; c.height = 1920;
  c.style.cssText = 'position:absolute;width:1080px;height:1920px;';
  if (k === 0) {
    c.style.left = '0px'; c.style.top = '0px';
    c.style.visibility = 'hidden'; c0 = c;
    document.body.appendChild(c);
  } else {
    // kleines Rundfenster um ein Symbol, in dem die (versetzt laufende) Instanz sichtbar ist
    const [cx, cy] = ICONS[namen[k]];
    const f = document.createElement('div');
    f.style.cssText = `position:absolute;left:${cx - R}px;top:${cy - R}px;width:${2 * R}px;height:${2 * R}px;overflow:hidden;border-radius:50%;opacity:0;`;
    c.style.left = `${R - cx}px`; c.style.top = `${R - cy}px`;
    fenster.push(f);
    f.appendChild(c);
    document.body.appendChild(f);
  }
  const r = new rive.Rive({
    buffer: bytes.buffer.slice(0), canvas: c,
    artboard: 'Hamburg_Karte', stateMachines: 'State Machine 1', autoplay: true, autoBind: false,
    onLoad: () => {
      r.resizeDrawingSurfaceToCanvas();
      const vm = r.viewModelByName('HamburgWetter');
      const inst = vm.instanceByName('Instance') || vm.instance();
      inst.string('datum').value = DATA.datum;
      inst.string('wind').value = DATA.wind;
      inst.string('feuchte').value = DATA.feuchte;
      inst.string('satz').value = DATA.satz;
      inst.string('sonnenaufgang').value = DATA.sonnenaufgang;
      inst.string('sonnenuntergang').value = DATA.sonnenuntergang;
      for (const [key, v] of Object.entries(DATA.orte)) {
        const o = inst.viewModel(key);
        o.number('symbol').value = v.symbol;
        o.string('temperatur').value = v.temp;
      }
      r.bindViewModelInstance(inst);
      instanzen[k] = r;
      if (++geladen === ANZAHL) setTimeout(() => { window.ready = true; }, 1000);
    }
  });
}
let geladen = 0;
for (let k = 0; k < ANZAHL; k++) starte(k);
</script></body></html>"""


def render_rive(zeiten, datum, mp4, satz, hero, wind="", feuchte="", sonnenaufgang="", sonnenuntergang="", sekunden=10, fps=30):
    import json
    from playwright.sync_api import sync_playwright
    orte = {ZEIT_KEY[h]: {"symbol": SYMBOL_IDX[z["symbol"]], "temp": z["temp"]} for h, z in zeiten.items()}
    riv = base64.b64encode((ROOT / "assets/hamburg.riv").read_bytes()).decode()
    html = (HTML.replace("__DATA__", json.dumps({"datum": datum, "orte": orte, "satz": satz,
                                                 "wind": wind, "feuchte": feuchte,
                                                 "sonnenaufgang": sonnenaufgang, "sonnenuntergang": sonnenuntergang}, ensure_ascii=False))
            .replace("__ICONS__", json.dumps(ICONS)).replace("__VERSATZ__", str(VERSATZ_MS)).replace("__R__", str(R))
            .replace("__RIV__", riv))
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
        pg.evaluate("window.go()")
        for i in range(n):
            pg.evaluate(f"window.tick({1000 / fps})")
            pg.screenshot(path=str(bilder / f"b_{i:04d}.png"))
        pg.screenshot(path=str(mp4.with_suffix(".png")))
        b.close()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(bilder / "b_%04d.png"),
                    "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "14", "-movflags", "+faststart", str(mp4)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
