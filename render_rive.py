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
ICONS = {"Eimsbuettel": (286, 710), "Nord": (580, 724), "Wandsbek": (830, 859), "Altona": (215, 990),
         "Mitte": (535, 1052), "Bergedorf": (835, 1275), "Harburg": (510, 1375)}
VERSATZ_MS = 430   # Abstand der Startzeiten (eine Schleife dauert 3 s -> 7 Orte gleichmaessig verteilt)
R = 76             # Radius des Rundfensters um ein Symbol

HTML = """<html><body style="margin:0;background:#EEF1F3;position:relative;width:1080px;height:1920px;overflow:hidden">
<script src="https://unpkg.com/@rive-app/canvas@2.59.0/rive.js"></script>
<script>
const DATA = __DATA__;
const ICONS = __ICONS__, VERSATZ = __VERSATZ__, R = __R__;
const bytes = Uint8Array.from(atob("__RIV__"), c => c.charCodeAt(0));
window.ready = false;
const namen = Object.keys(ICONS);
let geladen = 0;
function starte(k) {
  const c = document.createElement('canvas');
  c.width = 1080; c.height = 1920;
  c.style.cssText = 'position:absolute;width:1080px;height:1920px;';
  if (k === 0) {
    c.style.left = '0px'; c.style.top = '0px';
    document.body.appendChild(c);
  } else {
    // kleines Rundfenster um das Symbol, in dem die (versetzt laufende) Instanz sichtbar ist
    const [cx, cy] = ICONS[namen[k]];
    const f = document.createElement('div');
    f.style.cssText = `position:absolute;left:${cx - R}px;top:${cy - R}px;width:${2 * R}px;height:${2 * R}px;overflow:hidden;border-radius:50%;`;
    c.style.left = `${-(cx - R)}px`; c.style.top = `${-(cy - R)}px`;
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
      for (const [key, v] of Object.entries(DATA.orte)) {
        const o = inst.viewModel(key);
        o.number('symbol').value = v.symbol;
        o.string('temperatur').value = v.temp;
      }
      r.bindViewModelInstance(inst);
      try { r.setTextRunValue('Quelle', DATA.quelle); } catch (e) {}
      if (++geladen === namen.length) setTimeout(() => { window.ready = true; }, 1500);
    }
  });
}
// Instanz 0 zuerst (Vollbild), die anderen nacheinander, jede um VERSATZ spaeter
namen.forEach((n, k) => setTimeout(() => starte(k), k * VERSATZ));
</script></body></html>"""


def render_rive(daten, datum, mp4, sekunden=10):
    import json
    from playwright.sync_api import sync_playwright
    orte = {RIV_KEY[d["name"]]: {"symbol": SYMBOL_IDX[d["symbol"]],
                                 "temp": d["temp_text"]} for d in daten}
    riv = base64.b64encode((ROOT / "assets/hamburg.riv").read_bytes()).decode()
    from datetime import datetime
    from zoneinfo import ZoneInfo
    stand = datetime.now(ZoneInfo("Europe/Berlin")).strftime("%H:%M")
    quelle = f"Wetterdaten: Deutscher Wetterdienst (DWD), Abruf {stand} Uhr\nKarte: © OpenStreetMap-Mitwirkende"
    html = (HTML.replace("__DATA__", json.dumps({"datum": datum, "orte": orte, "quelle": quelle}, ensure_ascii=False))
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
        pg.wait_for_timeout(int(sekunden * 1000))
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
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-ss", f"{offset:.2f}", "-t", "7",
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-movflags", "+faststart", str(mp4)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
