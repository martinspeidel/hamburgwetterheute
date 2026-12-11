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
ICONS = {"Altona": (174, 968), "Mitte": (426, 968), "Eimsbuettel": (678, 968), "Wandsbek": (930, 968)}
VERSATZ_MS = 750   # Abstand der Startzeiten, damit die vier Symbole versetzt animieren
R = 70             # Radius des Rundfensters um ein Symbol

HTML = """<html><body style="margin:0;background:#FCFDFE;position:relative;width:1080px;height:1920px;overflow:hidden">
<script src="https://unpkg.com/@rive-app/canvas@2.59.0/rive.js"></script>
<script>
const DATA = __DATA__;
const ICONS = __ICONS__, VERSATZ = __VERSATZ__, R = __R__;
const bytes = Uint8Array.from(atob("__RIV__"), c => c.charCodeAt(0));
window.ready = false;
const namen = Object.keys(ICONS);
const ANZAHL = namen.length + (DATA.hero ? 1 : 0);
const HERO = {cx: 200, cy: 360, R: 92, z: 1.2};
let geladen = 0;
function starte(k) {
  const hero = (k === namen.length);  // Symbol neben dem Satz (nur wenn DATA.hero gesetzt)
  const c = document.createElement('canvas');
  const z = hero ? HERO.z : 1;
  c.width = Math.round(1080 * z); c.height = Math.round(1920 * z);
  c.style.cssText = `position:absolute;width:${c.width}px;height:${c.height}px;`;
  if (k === 0) {
    c.style.left = '0px'; c.style.top = '0px';
    document.body.appendChild(c);
  } else {
    // kleines Rundfenster um ein Symbol, in dem die (versetzt laufende) Instanz sichtbar ist
    const [cx, cy] = hero ? ICONS[DATA.hero] : ICONS[namen[k]];
    const Rr = hero ? HERO.R : R;
    const f = document.createElement('div');
    const fx = hero ? HERO.cx : cx, fy = hero ? HERO.cy : cy;
    f.style.cssText = `position:absolute;left:${fx - Rr}px;top:${fy - Rr}px;width:${2 * Rr}px;height:${2 * Rr}px;overflow:hidden;border-radius:50%;`;
    c.style.left = `${Rr - cx * z}px`; c.style.top = `${Rr - cy * z}px`;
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
      if (++geladen === ANZAHL) setTimeout(() => { window.ready = true; }, 1500);
    }
  });
}
// Instanz 0 zuerst (Vollbild), die anderen nacheinander, jede um VERSATZ spaeter
for (let k = 0; k < ANZAHL; k++) setTimeout(() => starte(k), k * VERSATZ);
</script></body></html>"""


def render_rive(zeiten, datum, mp4, satz, hero, wind="", feuchte="", sonnenaufgang="", sonnenuntergang="", sekunden=10):
    import json
    from playwright.sync_api import sync_playwright
    orte = {ZEIT_KEY[h]: {"symbol": SYMBOL_IDX[z["symbol"]], "temp": z["temp"]} for h, z in zeiten.items()}
    riv = base64.b64encode((ROOT / "assets/hamburg.riv").read_bytes()).decode()
    html = (HTML.replace("__DATA__", json.dumps({"datum": datum, "orte": orte, "satz": satz, "hero": hero,
                                                 "wind": wind, "feuchte": feuchte,
                                                 "sonnenaufgang": sonnenaufgang, "sonnenuntergang": sonnenuntergang}, ensure_ascii=False))
            .replace("__ICONS__", json.dumps(ICONS)).replace("__VERSATZ__", str(VERSATZ_MS)).replace("__R__", str(R))
            .replace("__RIV__", riv))
    tmp = Path(tempfile.mkdtemp())
    page_file = tmp / "rive.html"
    page_file.write_text(html, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1080, "height": 1920},
                            record_video_dir=str(tmp), record_video_size={"width": 1080, "height": 1920})
        t0 = time.time()
        pg = ctx.new_page()
        pg.goto(page_file.as_uri())
        pg.wait_for_function("window.ready === true", timeout=30000)
        # Ladezeit merken: alles davor (schwarzes Rive-Logo) wird abgeschnitten
        offset = time.time() - t0 + 2.5
        # Puffer: der Anfang (Ladezeit, Logo) wird abgeschnitten, danach sollen noch volle `sekunden` uebrig sein
        pg.wait_for_timeout(int((sekunden + 5) * 1000))
        pg.screenshot(path=str(mp4.with_suffix(".png")))
        ctx.close()   # schliesst das Video
        b.close()
    webm = next(tmp.glob("*.webm"))
    # Schwarzes Rive-Logo am Anfang: erstes helles Bild suchen (Hintergrund ist hell, Logo-Bild dunkel)
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(webm), "-vf",
                        "fps=10,signalstats,metadata=print:file=-",
                        "-f", "null", "-"], capture_output=True, text=True)
    zeit = ymin = None
    for zeile in r.stdout.splitlines():
        if "pts_time:" in zeile:
            zeit = float(zeile.split("pts_time:")[1])
        elif "lavfi.signalstats.YMIN=" in zeile:
            ymin = float(zeile.split("=")[1])
        elif "lavfi.signalstats.YAVG=" in zeile and zeit is not None and ymin is not None:
            # Inhalt: hell insgesamt (YAVG) UND dunkle Schrift/Badges vorhanden (YMIN klein)
            if float(zeile.split("=")[1]) > 150 and ymin < 80:
                offset = max(offset, zeit + 0.1)
                break
    else:
        raise RuntimeError("Rive-Seite wurde im Video nie sichtbar")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-ss", f"{offset:.2f}", "-t", str(sekunden),
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-movflags", "+faststart", str(mp4)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
