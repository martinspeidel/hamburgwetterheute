"""Wochenvorschau: spielt die Artboard "Hamburg_Woche" aus assets/hamburg_woche.riv im Browser ab und nimmt daraus
ein MP4 auf (1080x1920, 30 fps, 22,5 s). Der Ton kommt fertig aus woche_ton.py.

Die Rive-Datei bringt den ganzen Ablauf mit (vier Farbflaechen Sonne, Wolken, Regen, Wind, Zusammenschieben,
Temperaturpillen). Hier werden nur die Daten gesetzt: Woerter, Zahlen, Pillenhoehen, Farben, Symbole."""
import base64, json, pathlib, subprocess
from playwright.sync_api import sync_playwright

import wochenwoerter as ww

ROOT = pathlib.Path(__file__).parent
FPS, BILDER = 30, 675
COVER_BILD = 629            # 21 s: Titelbild = letztes Bild mit der Temperaturansicht (die Pillen stehen ab etwa 17,5 s)
NAVY = 0xFF0B1A52
FARBE = {'wolken': 0xFFD3D9E3, 'naesse': 0xFFC9BEF0, 'wind': 0xFFBCD0F7, 'sonne': 0xFFFFE680}
REIHEN = ('sonne', 'wolken', 'naesse', 'wind')
YT, YB = 1090, 1470         # Pillen: oberster und unterster Punkt der Skala
GRUPPE_Y = 784.5            # Ursprung der Gruppe "Inhalt_oben" in Rive; gebundene Hoehen sind relativ dazu

HTML = """<html><body style="margin:0;width:1080px;height:1920px;overflow:hidden">
<script>window.__t=0;window.__q=[];window.requestAnimationFrame=c=>{__q.push(c);return __q.length};window.cancelAnimationFrame=()=>{};
performance.now=()=>window.__t;window.__step=ms=>{window.__t+=ms;__q.splice(0).forEach(c=>c(window.__t))};</script>
<script src="https://unpkg.com/@rive-app/canvas@2.59.0/rive.js"></script>
<canvas id="c" width="1080" height="1920" style="width:1080px;height:1920px"></canvas>
<script>
const D = __DATA__;
const bytes = Uint8Array.from(atob("__RIV__"), c => c.charCodeAt(0));
window.ready = false; let r;
const messen = document.createElement('canvas').getContext('2d');
const breite = (t, px) => { messen.font = px + 'px Mess'; messen.letterSpacing = (-0.023 * px) + 'px'; return messen.measureText(t).width; };
const schrift = new FontFace('Mess', Uint8Array.from(atob("__SCHRIFT__"), c => c.charCodeAt(0)));
schrift.load().then(() => { document.fonts.add(schrift); r = new rive.Rive({buffer: bytes.buffer.slice(0), canvas: document.getElementById('c'),
  artboard: 'Hamburg_Woche', stateMachine: 'State Machine 1', autoplay: true, autoBind: false,
  onLoad: () => {
    r.resizeDrawingSurfaceToCanvas();
    const inst = r.viewModelByName('HamburgWoche').instance(); window.fehlt = [];
    const setz = (art, name, wert) => { const p = inst[art](name); if (p) p.value = wert; else fehlt.push(name); };
    for (const art of ['string', 'number', 'color']) for (const [k, v] of Object.entries(D[art])) setz(art, k, v);
    const W = [1,2,3,4,5,6,7].map(i => D.string['wort' + i]);
    setz('number', 'wortGroesse', 100 * Math.min(1, 420 / Math.max(...W.map(w => breite(w, 100)))));
    setz('number', 'kopfGroesse', Math.min(72, 72 * 870 / breite(D.string.spruch, 72)));
    D.symbol.forEach((s, i) => { const o = inst.viewModel('icon' + (i + 1));
      o.number('symbol').value = s; o.boolean('laeuft').value = false; o.number('hintenGroesse').value = 100;
      o.color('tinte').value = 0xFFFFFFFF; o.color('tinteHalb').value = 0x99FFFFFF; o.color('tinteZahl').value = 0xFFFFFFFF; });
    r.bindViewModelInstance(inst);
    window.ready = true;
  }}); });
window.vorlauf = () => { for (let i = 0; i < 180; i++) __step(1000 / 60); r.stop(); r.play('State Machine 1'); };
</script></body></html>"""


def zahl(v):
    return str(v).replace('-', '−')


def baue_daten(W):
    """Wochendaten (woche_daten.lade_woche) -> Werte fuer das Rive-Datenmodell."""
    woche = ww.woche_von(__import__('datetime').date.fromisoformat(W['start']))
    SYMBOL, HI, LO, KAT, TAGE = W['symbole'], W['hi'], W['lo'], W['tage'], W['flaechen']
    worte = ww.tageswoerter(KAT, woche)
    karten = [(FARBE[k], 'Wolken' if k == 'wolken' else ww.flaechenwort(k, W['schnee']), TAGE[k]) for k in REIHEN]
    daten = {'string': {'datum': W['datum'], 'spruch': ww.spruch(W['kategorie'], woche)},
             'number': {}, 'color': {'tinte': 0xFFFFFFFF, 'navy': NAVY, 'himmelOben': 0xFF4A5870, 'himmelUnten': 0xFFBCC5D3},
             'symbol': SYMBOL}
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
    daten['color']['navyBlass'] = 0x590B1A52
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
    riv = base64.b64encode((ROOT / 'assets/hamburg_woche.riv').read_bytes()).decode()
    font = base64.b64encode((ROOT / 'assets/dmsans_extrabold.ttf').read_bytes()).decode()
    html = out_dir / 'woche.html'
    html.write_text(HTML.replace('__DATA__', json.dumps(daten, ensure_ascii=False)).replace('__RIV__', riv).replace('__SCHRIFT__', font),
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
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-i', '-',
                               '-i', str(ton), '-map', '0:v', '-map', '1:a',
                               '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '18',
                               '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                               '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-shortest', str(mp4)], stdin=subprocess.PIPE)
        for i in range(BILDER):
            pg.evaluate(f'window.__step({1000 / FPS})')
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
