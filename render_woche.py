"""Wochenvorschau: spielt die Artboard "Hamburg_Woche" aus assets/hamburg_woche.riv im Browser ab und nimmt daraus
ein MP4 auf (1080x1920, 30 fps, 22,5 s). Der Ton kommt fertig aus woche_ton.py.

Die Rive-Datei bringt den ganzen Ablauf mit (vier Farbflaechen Sonne, Wolken, Regen, Wind, Zusammenschieben,
Temperaturpillen). Hier werden nur die Daten gesetzt: Woerter, Zahlen, Pillenhoehen, Farben, Symbole."""
import base64, json, os, pathlib, subprocess
from playwright.sync_api import sync_playwright

import effekte
import wochenwoerter as ww
import woche_look

ROOT = pathlib.Path(__file__).parent
FPS, BILDER = 30, 675
COVER_BILD = 75    # Titelbild = erstes Bild mit den sieben grossen Woertern (2,5 s)
NAVY = 0xFF0B1A52
FARBE = {'wolken': 0xFFD3D9E3, 'naesse': 0xFFC9BEF0, 'wind': 0xFFBCD0F7, 'sonne': 0xFFFFE680}
REIHEN = ('sonne', 'wolken', 'naesse', 'wind')
# Beschriftung der Zeilen 2 und 3 (Wolken, Regen): Bild (60 fps), ab dem die Tagesschrift in Navy einblendet (erst "auf", bei
# durchgehender Reihe "spaet"). Davor sind ALLE Tage ausgestanzt; ein gefaerbter Tag gibt sein Loch erst dann frei.
AUF_AB = {2: (735, 741, 746, 753, 758, 764, 769), 3: (783, 789, 794, 801, 806, 812, 817)}
SPAET_AB = {2: (756, 761, 767, 773, 779, 785), 3: (804, 809, 815, 821, 827, 833)}
YT, YB = 1090, 1470         # Pillen: oberster und unterster Punkt der Skala
GRUPPE_Y = 784.5            # Ursprung der Gruppe "Inhalt_oben" in Rive; gebundene Hoehen sind relativ dazu

HTML = """<html><body style="margin:0;position:relative;width:1080px;height:1920px;overflow:hidden">
<script>window.__t=0;window.__q=[];window.requestAnimationFrame=c=>{__q.push(c);return __q.length};window.cancelAnimationFrame=()=>{};
performance.now=()=>window.__t;window.__step=ms=>{window.__t+=ms;__q.splice(0).forEach(c=>c(window.__t))};</script>
<script src="https://unpkg.com/@rive-app/canvas@2.59.0/rive.js"></script>
<canvas id="c" width="1080" height="1920" style="position:relative;width:1080px;height:1920px"></canvas>
<canvas id="s" width="1080" height="1920" style="position:absolute;left:0;top:0;width:1080px;height:1920px"></canvas>
<div id="b" style="position:absolute;display:none"></div>
<script>
const D = __DATA__;
__EFFEKTE__
const bytes = Uint8Array.from(atob("__RIV__"), c => c.charCodeAt(0));
window.ready = false; let r;
const messen = document.createElement('canvas').getContext('2d');
const breite = (t, px) => { messen.font = px + 'px Mess'; messen.letterSpacing = (-0.023 * px) + 'px'; return messen.measureText(t).width; };
const schrift = new FontFace('Mess', Uint8Array.from(atob("__SCHRIFT__"), c => c.charCodeAt(0)));
schrift.load().then(() => { document.fonts.add(schrift); r = new rive.Rive({buffer: bytes.buffer.slice(0), canvas: document.getElementById('c'),
  artboard: 'Hamburg_Woche', stateMachine: 'State Machine 1', autoplay: true, autoBind: false,
  onLoad: () => {
    r.resizeDrawingSurfaceToCanvas();
    const inst = window.inst = r.viewModelByName('HamburgWoche').instance(); window.fehlt = [];
    const setz = (art, name, wert) => { const p = inst[art](name); if (p) p.value = wert; else fehlt.push(name); };
    for (const art of ['string', 'number', 'color']) for (const [k, v] of Object.entries(D[art])) setz(art, k, v);
    const W = [1,2,3,4,5,6,7].map(i => D.string['wort' + i]);
    setz('number', 'wortGroesse', 100 * Math.min(1, 420 / Math.max(...W.map(w => breite(w, 100)))));
    setz('number', 'kopfGroesse', Math.min(72, 72 * 870 / breite(D.string.spruch, 72)));
    D.symbol.forEach((s, i) => { const o = inst.viewModel('icon' + (i + 1));
      o.number('symbol').value = s; o.boolean('laeuft').value = false; o.number('hintenGroesse').value = 0;   // keine blasse Zweitwolke hinter der Wolke
      o.color('tinte').value = D.ink[0]; o.color('tinteHalb').value = D.ink[1]; o.color('tinteZahl').value = D.ink[0]; });
    r.bindViewModelInstance(inst);
    window.ready = true;
  }}); });
// Pillen wachsen in der Hoehe (Rundung bleibt): Bild 990 + 8 je Pille, 18 Bilder bis 108 %, 8 Bilder zurueck auf 100 % (60 fps)
const ease = x => { x = Math.min(1, Math.max(0, x)); let a = 0, b = 1; const f = (p, q, t) => 3 * p * t * (1 - t) * (1 - t) + 3 * q * t * t * (1 - t) + t * t * t;
  for (let k = 0; k < 30; k++) { const t = (a + b) / 2; if (f(0.42, 0.58, t) < x) a = t; else b = t; } return f(0, 1, (a + b) / 2); };
window.pillen = fr => { for (let i = 1; i <= 7; i++) { const st = 990 + 8 * (i - 1), d = fr - st;
  const k = d <= 0 ? 0 : d < 18 ? 1.08 * ease(d / 18) : d < 26 ? 1.08 - 0.08 * (d - 18) / 8 : 1;
  inst.number('pilleH' + i).value = D.number['pilleH' + i] * k; } };
window.blass = fr => { for (const w of D.blassWechsel) if (fr >= w[1] && !w[2]) { w[2] = 1; inst.color(w[0]).value = 0; } };
window.bild = ms => { __step(ms); window.n = (window.n || 0) + 1; effekt(2 * window.n); pillen(2 * window.n); blass(2 * window.n); };
window.vorlauf = () => { window.n = 0; effekt(0); pillen(0); for (let i = 0; i < 180; i++) __step(1000 / 60); r.stop(); r.play('State Machine 1'); };
</script></body></html>"""


def zahl(v):
    return str(v).replace('-', '−')


def baue_daten(W):
    """Wochendaten (woche_daten.lade_woche) -> Werte fuer das Rive-Datenmodell."""
    woche = ww.woche_von(__import__('datetime').date.fromisoformat(W['start']))
    SYMBOL, HI, LO, KAT, TAGE = W['symbole'], W['hi'], W['lo'], W['tage'], W['flaechen']
    worte = ww.tageswoerter(KAT, woche)
    _, oben, unten, dunkel = woche_look.thema_fuer(W)
    tinte = NAVY if dunkel else 0xFFFFFFFF
    karten = [(FARBE[k], 'Wolken' if k == 'wolken' else ww.flaechenwort(k, W['schnee']), TAGE[k]) for k in REIHEN]
    daten = {'string': {'datum': W['datum'], 'spruch': ww.spruch(W['kategorie'], woche)},
             'number': {}, 'color': {'tinte': tinte, 'navy': tinte, 'himmelOben': 0xFF000000 | oben, 'himmelUnten': 0xFF000000 | unten},
             'symbol': SYMBOL}
    daten.update(effekte.daten(woche_look.effekte_fuer_woche(W)))
    daten['tinte'] = '#0B1A52' if dunkel else '#FFFFFF'
    daten['ink'] = [0xFF0B1A52, 0x990B1A52] if dunkel else [0xFFFFFFFF, 0x99FFFFFF]
    for i in range(7):
        daten['string'][f'wort{i + 1}'] = worte[i]
        daten['string'][f'temp{i + 1}'] = f'{zahl(HI[i])}° / {zahl(LO[i])}°'
    for k, (farbe, wort, tage) in enumerate(karten, 1):
        daten['string'][f'karteWort{k}'] = wort
        daten['color'][f'karteFarbe{k}'] = farbe
        for i in range(7):
            an = i in tage
            daten['color'][f'voll{k}{i + 1}'] = farbe if an and (i - 1) not in tage else farbe & 0x00FFFFFF
            daten['color'][f'auf{k}{i + 1}'] = NAVY if an and (i - 1) not in tage else 0x000B1A52
            if i:
                daten['color'][f'spaet{k}{i + 1}'] = NAVY if an and (i - 1) in tage else 0x000B1A52
        for i in range(6):
            daten['color'][f'br{k}{i + 1}'] = farbe if (i in tage and i + 1 in tage) else farbe & 0x00FFFFFF
        daten['number'][f'karteGroesse{k}'] = 72
    # nicht gefaerbte Wochentage wirken ausgestanzt: sie zeigen den Himmelsverlauf an der Stelle ihrer Zeile (Zeilenmitten in px von 1920)
    daten['color']['navyBlass'] = 0x590B1A52
    wechsel = daten['blassWechsel'] = []
    for k, ((_, _, tage), zeile_y) in enumerate(zip(karten, (566, 672, 778, 884)), 1):
        t = zeile_y / 1919
        mix = lambda s: round(((oben >> s) & 255) * (1 - t) + ((unten >> s) & 255) * t)
        loch = 0xFF000000 | mix(16) << 16 | mix(8) << 8 | mix(0)
        for i in range(7):
            daten['color'][f'blass{k}{i + 1}'] = loch
            if k in (2, 3) and i in tage:
                ab = AUF_AB[k][i] if (i - 1) not in tage else SPAET_AB[k][i - 1]
                wechsel.append([f'blass{k}{i + 1}', ab + 3])
    daten['number']['nullH'] = 2
    tmin, tmax = min(LO), max(HI)
    daten['number']['nullY'] = (YB - (0 - tmin) / max(1, tmax - tmin) * (YB - YT)) if tmin <= 0 <= tmax else 3000
    Y = lambda t: YB - (t - tmin) / max(1, tmax - tmin) * (YB - YT)
    for i in range(7):
        top, bot = Y(HI[i]), Y(LO[i])
        if bot - top < 80:
            m = (top + bot) / 2; top, bot = m - 40, m + 40
        daten['number'][f'pilleY{i + 1}'] = (top + bot) / 2
        daten['number'][f'pilleH{i + 1}'] = bot - top
        daten['number'][f'hiY{i + 1}'] = top - 68
        ly = bot + 18
        y0 = daten['number']['nullY']
        if y0 < 3000 and abs(ly + 42 - y0) < 34:
            ly = y0 + 10        # Zahl nicht auf die Nulllinie legen
        daten['number'][f'loY{i + 1}'] = ly
        daten['string'][f'hiT{i + 1}'] = zahl(HI[i]) + '°'
        daten['string'][f'loT{i + 1}'] = zahl(LO[i]) + '°'
    for k in list(daten['number']):
        if k.startswith(('pilleY', 'hiY', 'loY', 'nullY')) and daten['number'][k] != 3000:
            daten['number'][k] -= GRUPPE_Y
    if daten['number']['nullY'] == 3000:
        daten['number']['nullY'] = 3000 - GRUPPE_Y      # ausserhalb des Bildes
    return daten


def render_woche(W, ton, mp4, cover_png, out_dir):
    daten = baue_daten(W)
    riv = base64.b64encode((pathlib.Path(os.environ.get('WOCHE_RIV') or ROOT / 'assets/hamburg_woche.riv')).read_bytes()).decode()
    font = base64.b64encode((ROOT / 'assets/dmsans_extrabold.ttf').read_bytes()).decode()
    html = out_dir / 'woche.html'
    html.write_text(HTML.replace('__EFFEKTE__', effekte.JS).replace('__DATA__', json.dumps(daten, ensure_ascii=False)).replace('__RIV__', riv).replace('__SCHRIFT__', font),
                    encoding='utf-8')
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 1080, 'height': 1920})
        fehler = []
        pg.on('pageerror', lambda e: fehler.append(str(e)))
        pg.goto(html.resolve().as_uri())
        for _ in range(600):
            if pg.evaluate('window.ready === true'):
                break
            pg.evaluate('window.__step(16)')
            pg.wait_for_timeout(100)
        else:
            raise RuntimeError(f'Rive nicht geladen {fehler}')
        pg.evaluate('window.vorlauf()')
        if os.environ.get('WOCHE_STILLS'):      # Entwicklung: nur Standbilder (Sekunden, durch Komma getrennt)
            t0 = 0
            for t in [float(x) for x in os.environ['WOCHE_STILLS'].split(',')]:
                for _ in range(round((t - t0) * FPS)):
                    pg.evaluate(f'window.bild({1000 / FPS})')
                t0 = t
                pg.screenshot(path=str(out_dir / f'still_{t}.png'))
            b.close()
            return
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-i', '-',
                               '-i', str(ton), '-map', '0:v', '-map', '1:a',
                               '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '18',
                               '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                               '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-shortest', str(mp4)], stdin=subprocess.PIPE)
        for i in range(BILDER):
            pg.evaluate(f'window.bild({1000 / FPS})')
            png = pg.screenshot(type='png')
            if i == COVER_BILD:
                pathlib.Path(cover_png).write_bytes(png)
            ff.stdin.write(png)
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError('ffmpeg fehlgeschlagen')
        fehlt = pg.evaluate('window.fehlt')
        b.close()
    if fehler or fehlt:
        print('Hinweis: Seitenfehler', fehler, 'fehlende Datenfelder', fehlt)
