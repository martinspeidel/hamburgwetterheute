"""Effekte als Ebene ueber dem ganzen Bild: Schnee, Regen, Sturmblaetter, Gewitterblitz, Feuerwerk, Konfetti, Sterne, Adventskerzen.

Jede Bewegung dauert 10 s (oder eine ganze Zahl von Durchlaeufen).
Feste Startwerte: das gleiche Wetter sieht jeden Tag gleich aus."""
import random


def schneeflocken(anzahl=42, wind=0):
    """[x, y_start, radius, deckkraft, fallweg je Video, pendelweite, phase, versatz]
    Tiefe: nah = gross, schnell, deckend; fern = klein, langsam, blass."""
    z = random.Random(12)
    flocken = []
    for i in range(anzahl):
        tiefe = z.random() ** 1.7                            # 0 = fern (viele), 1 = nah (wenige)
        r = 2.5 + 13 * tiefe
        weg = 550 + 2600 * tiefe                             # 55 bis 315 Pixel je Sekunde
        flocken.append([round(z.uniform(0, 1080 + wind * weg)), round((i + z.random()) * 1920 / anzahl - weg / 2), round(r, 1),
                        round(0.3 + 0.7 * tiefe ** 0.6, 2), round(weg), round(4 + 16 * tiefe),
                        round(z.uniform(0, 6.28), 2), round(z.random(), 3)])
    return flocken


def regentropfen(anzahl=40, breite=1250):
    """[x, y_start, laenge, breite, deckkraft, durchlaeufe]"""
    z = random.Random(7)
    tropfen = []
    for i in range(anzahl):
        tiefe = z.random() ** 1.5
        tropfen.append([round(z.uniform(0, breite)), round((i + z.random()) * 2000 / anzahl), round(18 + 50 * tiefe),
                        round(1.5 + 3 * tiefe, 1), round(0.2 + 0.5 * tiefe, 2), 5 + round(4 * tiefe)])
    z.shuffle(tropfen)
    return tropfen


def blaetter(anzahl=5):
    """[x_start, y, groesse, durchlaeufe, hub, huebe, drehungen, phase, farbe, kurvenradius, kurven]
    Die Kurven sind Kreisbewegungen ueber dem Flug nach rechts, dadurch Boegen und Schleifen."""
    z = random.Random(3)
    farben = ["#D98E32", "#B5562B", "#E0B13F", "#8C8A3A", "#C9702E"]
    liste = []
    for i in range(anzahl):
        liste.append([round((i * 0.618 % 1) * 1600), round(250 + (i + z.random()) * 1400 / anzahl), round(z.uniform(22, 46)),
                      z.randint(4, 6), round(z.uniform(100, 260)), z.randint(1, 2),
                      z.choice([-5, -4, 4, 5, 6]), round(z.uniform(0, 6.28), 2), farben[i % len(farben)],
                      round(z.uniform(90, 180)), z.randint(5, 8)])
    return liste


def boeen():
    """[Startbild, y, x des Kringels, Radius, Pixel je Bild, Schweiflaenge, Strichbreite, Kringel nach oben (1) oder unten (-1)]
    Windlinien kommen in Schueben von zwei bis drei, ueber das ganze Video."""
    z = random.Random(17)
    liste, t, nr = [], 4, 0
    while t < 900:
        for k in range(z.randint(2, 3)):
            liste.append([t + k * z.randint(9, 18), round(150 + ((nr * 0.618) % 1) * 1600), round(z.uniform(260, 800)), round(z.uniform(34, 70)),
                          round(z.uniform(26, 36), 1), round(z.uniform(420, 640)), round(z.uniform(7, 12)), 1 if nr % 3 else -1])
            nr += 1
        t += z.randint(52, 78)
    return liste


# Weggewehtes: [Startbild, y, Dauer in Bildern, Art (0 Schirm, 1 Moewe, 2 Zeitung), Groesse]
FLUGZEUG = [[20, 1420, 215, 1, 92], [120, 620, 120, 0, 96], [190, 1650, 115, 2, 88], [360, 330, 115, 2, 72], [480, 1720, 120, 0, 82], [640, 300, 230, 1, 72], [770, 1300, 120, 2, 76]]


def blitzfolgen():
    """[Startbild, Dauer in Bildern]: je Folge drei Blitze in knapp 0,6 s (nie mehr als 3 pro Sekunde), nur vor dem Schwenk."""
    liste = []
    for start in (66,):
        liste += [[start, 3], [start + 20, 2], [start + 34, 4]]
    return liste


def raketen(anzahl=10):
    """[Bild der Explosion, x, y, Farbe 0-4, Funken, Radius, Start-x der Rakete]: Feuerwerk, jede Rakete steigt 64 Bilder lang."""
    z = random.Random(31)
    liste, t = [], 90
    for i in range(anzahl):
        x = round(z.uniform(220, 860))
        liste.append([t, x, round(z.uniform(380, 1000)), z.randrange(5), z.randint(36, 48), round(z.uniform(360, 480)),
                      x + round(z.uniform(-100, 100))])
        t += z.randint(60, 95)
    return liste


def konfetti(anzahl=130):
    """[x, Fallgeschwindigkeit je Bild, Breite, Hoehe, Farbe 0-5, Pendelweite, Phase, Startbild, Drehung je Bild]"""
    z = random.Random(5)
    return [[round(z.uniform(0, 1080)), round(z.uniform(4.5, 9), 2), round(z.uniform(14, 26)), round(z.uniform(8, 14)),
             z.randrange(6), round(z.uniform(20, 70)), round(z.uniform(0, 6.28), 2), z.randint(-260, 380),
             round(z.uniform(-0.12, 0.12), 3)] for _ in range(anzahl)]


# Fallende und steigende Motive: Anzahl, Groesse von/bis, Varianten (Reihenfolge), steigt?
SORTEN = {
    "nikolaus": (22, (30, 52), [0, 1, 2], False),
    "herzen": (7, (30, 56), [0, 1, 2], True),
    "blueten": (7, (40, 66), [0, 1, 2], True),
    "eier": (6, (46, 70), [0, 1, 2, 3], False),
    "bluetenblaetter": (14, (24, 42), [0, 1, 2], False),
    "herbst": (9, (36, 62), [0, 1, 2, 0, 1, 3], False),
    "ernte": (9, (38, 62), [0, 1, 3, 3, 2, 3], False),
    "kristalle": (8, (34, 58), [0], False),
    "laternen": (12, (56, 86), [0, 1, 2, 3], True),
    "kaffee": (8, (26, 40), [0], False),
    "kugeln": (5, (38, 58), [0, 1, 2], False),
}


def dinge(sorte):
    """[x, y_start, Groesse, Variante, Weg je Durchlauf (+ faellt, - steigt), Pendelweite, Phase, Versatz, Drehung]"""
    anz, (g0, g1), varianten, steigt = SORTEN[sorte]
    z = random.Random(21 + len(sorte))
    liste = []
    for i in range(anz):
        weg = round(z.uniform(1400, 2300)) * (-1 if steigt else 1)
        y = round((i + z.random()) * 1920 / anz + (700 if steigt else -700))
        liste.append([round(z.uniform(40, 1040)), y, round(z.uniform(g0, g1)), varianten[i % len(varianten)], weg,
                      round(z.uniform(10, 40)), round(z.uniform(0, 6.28), 2), round(z.random(), 3), round(z.uniform(0.3, 0.9), 2)])
    return liste


def nebelbaender():
    """[x_start, y, Breite, Hoehe, Tempo je Bild (+/-), Deckkraft]: flache, runde Schwaden"""
    z = random.Random(4)
    return [[round(z.uniform(0, 1900)), round(60 + (i + z.random()) * 1800 / 9), round(z.uniform(700, 1200)), round(z.uniform(90, 170)),
             round(z.uniform(0.25, 0.6) * (1 if i % 2 else -1), 2), round(z.uniform(0.14, 0.28), 2)] for i in range(9)]


def wolkenbild():
    """[x, y, Radius, Tempo je Bild (+/-), Deckkraft]: zwei sehr grosse, dezente Wolken (Icon-Form), am Bildrand angeschnitten, ziehen langsam"""
    return [[-150, 420, 460, 0.18, 0.12], [900, 1000, 540, -0.14, 0.1]]


def frostkristalle():
    """[x, y, Groesse, Drehung, Startbild]: wachsen von den Raendern ins Bild"""
    return [[40, 60, 190, 0.2, 0], [1040, 50, 220, 0.9, 10], [30, 1880, 230, 0.5, 20], [1050, 1890, 200, 0.1, 6],
            [-30, 960, 130, 0.4, 30], [1110, 1000, 140, 0.7, 26], [540, 2000, 190, 0.3, 14]]


def moewen():
    """[y, Start-x, Tempo je Bild, Groesse, Phase, Richtung]"""
    return [[330, 100, 2.6, 100, 0.0, 1], [1120, 900, 3.1, 76, 1.7, -1], [1560, 400, 2.2, 88, 3.1, 1]]


def sternschnuppen():
    """[Startbild, x, y]: Schweif zieht nach links unten"""
    z = random.Random(8)
    return [[s, round(z.uniform(500, 1000)), round(z.uniform(80, 700))] for s in (40, 150, 270, 430, 610, 780)]


def daten(namen):
    kerzen = next((int(n[6:]) for n in namen if n.startswith("kerzen")), 0)
    sorte = next((n for n in namen if n in SORTEN), "")
    windig = "windig" in namen      # Regen oder Schnee im Sturm: schraeger, schneller, dichter (ohne Sturmblaetter)
    return {"windig": windig,
            "flocken": schneeflocken(90, 0.55) if windig and "schnee" in namen else schneeflocken() if "schnee" in namen else [],
            "tropfen": regentropfen(70, 2300) if windig and "regen" in namen else regentropfen() if "regen" in namen else [],
            "blaetter": blaetter() if "sturm" in namen else [],
            "boeen": boeen() if "boeen" in namen else [],
            "weg": FLUGZEUG if "boeen" in namen else [],
            "blitze": blitzfolgen() if "blitz" in namen else [],
            "raketen": raketen() if "feuerwerk" in namen or "alster" in namen else [],
            "konfetti": konfetti(35) if "einheit" in namen else konfetti() if "konfetti" in namen else [],
            "kf": ["#1A1A1A", "#DD0000", "#FFCE00"] if "einheit" in namen else None,
            "sorte": sorte, "dinge": dinge(sorte) if sorte else [],
            "nebel": nebelbaender() if "nebel" in namen else [],
            "wolken": wolkenbild() if "wolken" in namen else [],
            "frost": frostkristalle() if "frost" in namen else [],
            "moewen": moewen() if "moewen" in namen else [],
            "lichter": "lichter" in namen,
            "flut": "sturmflut" in namen, "hafen": "hafen" in namen,
            **{n: n in namen for n in ("mai", "bollerwagen", "halloween", "dom", "alster", "katze")},
            "dampf": "dampf" in namen,
            "schnuppen": sternschnuppen() if "sternschnuppen" in namen else [],
            "kopf": "kopf" in namen,
            "uhr": 1 if "uhr+" in namen else -1 if "uhr-" in namen else 0,
            "kerzen": kerzen}


# Zeichnet Bild i; erwartet die Daten in D (flocken, tropfen, blaetter, bilder) und die Leinwand "s".
JS = """
const sx = document.getElementById('s').getContext('2d');
const TAU = 2 * Math.PI;
window.effekt = i => {
  sx.clearRect(0, 0, 1080, 1920);
  const t = i / 600;   // ein Durchlauf = 10 s (das Video ist laenger, das Tempo bleibt)
  const WT = D.windig ? 1.8 : 1, SCHRAEG = D.windig ? 0.55 : 0.12;   // Sturm: schneller und schraeger
  for (const [x, y, r, a, weg, amp, phase, versatz] of D.flocken) {
    // Sturm: nahe Flocken sind bis zu 4,5-mal so schnell, alle fliegen schraeg; manche schwingen dazu in weiten Boegen aus
    const ff = D.windig ? 1.3 + 3.2 * Math.max(0, (weg - 550) / 2600) : 1;
    const u = (t * ff + versatz) % 1, sicht = Math.min(1, u / 0.1, (1 - u) / 0.1);
    const fr = v => v - Math.floor(v);
    const wirbel = D.windig && fr(phase * 3.7) < 0.35;                 // etwa jede dritte wirbelt
    const WA = 90 + 150 * fr(versatz * 13.1), WK = 0.7 + 1.1 * fr(phase * 7.3);   // weite, ruhige Bogen: ein bis zwei Schwuenge je Flocke
    const pos = w => [x + amp * Math.sin(TAU * w + phase) - (D.windig ? 0.55 * weg * w : 0) + (wirbel ? WA * Math.sin(TAU * WK * w + phase) : 0),
                      y + weg * w + (wirbel ? 0.45 * WA * Math.cos(TAU * WK * w + phase) : 0)];
    const [fx, fy] = pos(u);
    sx.fillStyle = 'rgba(255,255,255,' + a * sicht + ')';
    sx.beginPath(); sx.arc(fx, fy, r, 0, TAU); sx.fill();
  }
  sx.lineCap = 'round';
  for (const [x, y, l, b, a, k] of D.tropfen) {
    const py = (y + k * 2000 * t * WT) % 2000 - 40, px = x - py * SCHRAEG;
    sx.strokeStyle = 'rgba(255,255,255,' + a + ')'; sx.lineWidth = b;
    sx.beginPath(); sx.moveTo(px, py); sx.lineTo(px - l * SCHRAEG, py + l); sx.stroke();
  }
  for (const [x, y, g, k, hub, huebe, dreh, phase, farbe, kurve, kurven] of D.blaetter) {
    const w = TAU * kurven * t + phase;
    const px = (x + k * 1600 * t) % 1600 - 260 + kurve * Math.sin(w);
    const py = y + hub * Math.sin(TAU * huebe * t + phase) + kurve * Math.cos(w);
    sx.save(); sx.translate(px, py); sx.rotate(TAU * dreh * t + phase);
    sx.scale(1, 0.45 + 0.55 * Math.abs(Math.cos(TAU * dreh * t * 1.5 + phase)));
    sx.fillStyle = farbe; sx.strokeStyle = farbe; sx.lineWidth = g * 0.09;
    sx.beginPath(); sx.moveTo(-g, 0); sx.quadraticCurveTo(0, -g * 0.85, g, 0); sx.quadraticCurveTo(0, g * 0.85, -g, 0); sx.fill();
    sx.beginPath(); sx.moveTo(-g, 0); sx.lineTo(-g * 1.45, g * 0.12); sx.stroke();
    sx.strokeStyle = 'rgba(0,0,0,0.22)'; sx.lineWidth = g * 0.06;
    sx.beginPath(); sx.moveTo(-g, 0); sx.lineTo(g * 0.75, 0); sx.stroke();
    sx.restore();
  }
  // Sturm ausserhalb des Herbstes: Windlinien mit Kringel schiessen von links durchs Bild
  for (const [s, y, xk, r, v, len, b, dir] of D.boeen) {
    const kopf = (i - s) * v; if (kopf <= 0) continue;
    const a = xk + 300, um = TAU * r, ende = a + um + (1400 - xk);   // Anlauf, Kringel, Auslauf
    if (kopf - len >= ende) continue;
    const punkt = d => {
      const welle = x => y + 16 * Math.sin((x - xk) / 130);
      if (d <= a) return [-300 + d, welle(-300 + d)];
      if (d <= a + um) { const w = (d - a) / r; return [xk + r * Math.sin(w) + 0.16 * (d - a), y - dir * r * (1 - Math.cos(w))]; }
      const x = xk + 0.16 * um + (d - a - um); return [x, welle(x - 0.16 * um)];
    };
    const d0 = Math.max(0, kopf - len), d1 = Math.min(ende, kopf), n = Math.max(2, Math.ceil((d1 - d0) / 9));
    sx.strokeStyle = D.tinte; sx.lineCap = 'round'; sx.lineJoin = 'round';
    const leise = i < 230 ? 0.85 : 0.55;   // ueber der Tabelle zurueckhaltender
    // Schweif in vier Stuecken, zum Ende hin duenner und blasser
    for (let t = 0; t < 4; t++) {
      sx.globalAlpha = leise * (0.25 + 0.25 * t); sx.lineWidth = b * (0.4 + 0.2 * t); sx.beginPath();
      const von = Math.floor(n * t / 4), bis = Math.floor(n * (t + 1) / 4);
      for (let k = von; k <= bis; k++) { const [px, py] = punkt(d0 + (d1 - d0) * k / n); sx[k > von ? 'lineTo' : 'moveTo'](px, py); }
      sx.stroke();
    }
    sx.globalAlpha = 1;
  }
  // Weggeweht: umgeklappter Schirm, Moewe im Gegenwind und Zeitung quer durchs Bild
  for (const [s, y0, dauer, art, g] of D.weg) {
    const u = (i - s) / dauer; if (u < 0 || u > 1) continue;
    // Moewe (art 1): kaempft nach links an und wird doch nach rechts abgetrieben
    const px = -260 + 1600 * (u + (art === 1 ? 0.075 : 0.07) * Math.sin(TAU * u * (art === 1 ? 3 : 2)));
    const py = art === 1 ? y0 - 120 * u + 45 * Math.sin(TAU * u * 3 + 1.6) : y0 - 170 * u + 90 * Math.sin(TAU * u * 1.7 + art);
    sx.save(); sx.translate(px, py); sx.lineCap = 'round'; sx.lineJoin = 'round';
    if (art === 0) {          // Regenschirm, vom Wind umgeklappt: die Bespannung steht nach oben wie ein Kelch
      sx.rotate(TAU * u * 1.3 - 0.5);
      sx.strokeStyle = '#2F2A3A'; sx.lineWidth = g * 0.09;
      sx.beginPath(); sx.moveTo(0, -g * 0.15); sx.lineTo(0, g * 1.05); sx.arc(-g * 0.2, g * 1.05, g * 0.2, 0, Math.PI); sx.stroke();
      const zacken = [[-1.25, -0.95], [-0.62, -0.72], [0, -1.02], [0.62, -0.72], [1.25, -0.95]];
      sx.fillStyle = '#D8483E'; sx.beginPath(); sx.moveTo(-g * 1.25, -g * 0.95);
      for (let k = 1; k < 5; k++) { const [ax, ay] = zacken[k - 1], [bx, by] = zacken[k]; sx.quadraticCurveTo(g * (ax + bx) / 2, g * ((ay + by) / 2 + 0.3), g * bx, g * by); }
      sx.quadraticCurveTo(g * 0.75, -g * 0.05, 0, g * 0.05); sx.quadraticCurveTo(-g * 0.75, -g * 0.05, -g * 1.25, -g * 0.95); sx.fill();
      sx.strokeStyle = '#A9322C'; sx.lineWidth = g * 0.04;
      for (const [ax, ay] of zacken.slice(1, 4)) { sx.beginPath(); sx.moveTo(0, g * 0.02); sx.quadraticCurveTo(g * ax * 0.6, -g * 0.2, g * ax, g * ay); sx.stroke(); }
      sx.strokeStyle = '#2F2A3A'; sx.lineWidth = g * 0.05;
      for (const [ax, ay] of [zacken[0], zacken[4]]) { sx.beginPath(); sx.moveTo(g * ax, g * ay); sx.lineTo(g * ax * 1.13, g * ay * 1.12); sx.stroke(); }
    } else if (art === 1) {   // Moewe, schaut nach links (gegen den Wind) und schlaegt hektisch mit den Fluegeln
      sx.rotate(0.12 + 0.14 * Math.sin(TAU * u * 3));
      const f = Math.sin((i - s) * 0.42);
      const fluegel = (farbe, spitze, dx, hub) => {
        const tx = g * (0.75 + dx), ty = -g * hub * f - g * 0.15;
        sx.fillStyle = farbe; sx.beginPath(); sx.moveTo(-g * 0.3 + g * dx, -g * 0.05);
        sx.quadraticCurveTo(g * (0.05 + dx), ty * 1.25, tx, ty); sx.quadraticCurveTo(g * (0.42 + dx), ty * 0.35 + g * 0.1, g * (0.35 + dx), g * 0.05); sx.fill();
        sx.strokeStyle = spitze; sx.lineWidth = g * 0.11; sx.beginPath(); sx.moveTo(tx, ty); sx.lineTo(tx - g * 0.16, ty + (ty < 0 ? g * 0.14 : -g * 0.14)); sx.stroke();
      };
      fluegel('#B9C2CF', '#2F2A3A', 0.18, 0.95);                                    // hinterer Fluegel
      sx.fillStyle = '#FFFFFF';
      sx.beginPath(); sx.ellipse(0, g * 0.05, g * 0.72, g * 0.3, 0, 0, TAU); sx.fill();                     // Koerper
      sx.beginPath(); sx.moveTo(g * 0.5, -g * 0.08); sx.lineTo(g * 1.12, -g * 0.02); sx.lineTo(g * 0.98, g * 0.14); sx.lineTo(g * 0.5, g * 0.22); sx.fill();  // Schwanz
      sx.beginPath(); sx.arc(-g * 0.66, -g * 0.14, g * 0.25, 0, TAU); sx.fill();                            // Kopf
      sx.fillStyle = '#F29A1F'; sx.beginPath(); sx.moveTo(-g * 0.86, -g * 0.22); sx.lineTo(-g * 1.24, -g * 0.08); sx.lineTo(-g * 0.86, -g * 0.03); sx.fill();
      sx.strokeStyle = '#2F2A3A'; sx.lineWidth = g * 0.05; sx.beginPath(); sx.moveTo(-g * 0.8, -g * 0.27); sx.lineTo(-g * 0.66, -g * 0.2); sx.stroke();   // Braue
      sx.fillStyle = '#2F2A3A'; sx.beginPath(); sx.arc(-g * 0.72, -g * 0.15, g * 0.045, 0, TAU); sx.fill();
      fluegel('#8E99AB', '#2F2A3A', 0, 1.1);                                        // vorderer Fluegel
    } else {                  // Zeitung, klappt und dreht sich
      sx.rotate(TAU * u * 0.9 + 0.3 * Math.sin(i * 0.11));
      const k = 0.35 * Math.sin(i * 0.17), w = g * 1.15, h = g * 0.82;
      for (const seite of [-1, 1]) {
        sx.save(); sx.transform(1, seite * k, 0, 1, 0, 0);
        sx.fillStyle = seite < 0 ? '#F4F2EA' : '#DEDBD0'; sx.fillRect(seite < 0 ? -w : 0, -h, w, 2 * h);
        const x0 = seite < 0 ? -w * 0.85 : w * 0.15;
        sx.fillStyle = '#4A4A55'; sx.fillRect(x0, -h * 0.76, w * 0.7, h * 0.18);
        sx.fillStyle = '#A9A8A4'; for (let z = 0; z < 5; z++) sx.fillRect(x0, -h * 0.4 + z * h * 0.23, w * (z === 4 ? 0.45 : 0.7), h * 0.08);
        sx.restore();
      }
    }
    sx.restore();
  }
  // Blitz: weisse Flaeche mit "difference" ueber allem, im Takt der Blitzfolgen
  let an = 0;
  for (const [s, d] of D.blitze) if (i >= s && i < s + d) an = 1;
  document.getElementById('b').style.opacity = an;
  // Feuerwerk (flach, ohne Glanz): Rakete steigt 64 Bilder, dann oeffnet sich eine grosse Blume
  const rnd = (s, k) => { const v = Math.sin(s * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); };
  const FW = [[255, 150, 20], [232, 52, 122], [46, 139, 255], [150, 90, 255], [40, 190, 110]];
  D.raketen.forEach(([t0, x, y, c, anz, R, x0], n) => {
    const [r, g, b] = FW[c], a = i - (t0 - 64), t = i - t0;
    if (a >= 0 && a < 64) {
      const pos = u => { const e = 1 - Math.pow(1 - u, 2); return [x0 + (x - x0) * e, 1920 + (y - 1920) * e]; };
      const [p1, q1] = pos(a / 64), [p0, q0] = pos(Math.max(0, a - 7) / 64);
      sx.strokeStyle = 'rgba(255,170,60,0.95)'; sx.lineWidth = 4; sx.lineCap = 'round';
      sx.beginPath(); sx.moveTo(p0, q0); sx.lineTo(p1, q1); sx.stroke();
    }
    if (t >= 0 && t < 170) {
      const u = t / 170, ease = v => 1 - Math.pow(1 - v, 3);
      for (let k = 0; k < anz; k++) {
        const ang = TAU * (k + (rnd(n, k) - 0.5) * 0.9) / anz, sp = R * (0.4 + 0.6 * Math.pow(rnd(n + 3, k), 0.6)) * (0.9 + 0.2 * rnd(n, 99));
        const pt = v => [x + Math.cos(ang) * sp * ease(v), y + Math.sin(ang) * sp * ease(v) + 260 * v * v];
        const [px, py] = pt(u), [qx, qy] = pt(Math.max(0, u - 0.04 - 0.06 * rnd(n + 5, k)));
        const al = Math.min(1, (1 - u) * (1.6 + 1.2 * rnd(n + 11, k)));
        sx.strokeStyle = 'rgba(' + r + ',' + g + ',' + b + ',' + al + ')'; sx.lineWidth = (3.5 + 2.5 * rnd(n + 9, k)) * (1 - u * 0.5); sx.lineCap = 'round';
        sx.beginPath(); sx.moveTo(qx, qy); sx.lineTo(px, py); sx.stroke();
      }
    }
  });
  // Konfetti: bunte Plaettchen fallen, pendeln und flattern
  const KF = D.kf || ['#FF5A5F', '#FFD23F', '#3BCEAC', '#4EA8FF', '#B66DFF', '#FFFFFF'];
  for (const [x, v, w, h, c, pendel, phase, start, dreh] of D.konfetti) {
    const a = i - start; if (a < 0) continue;
    const py = -40 + (a * v) % 2100, px = x + pendel * Math.sin(a * 0.03 + phase);
    sx.save(); sx.translate(px, py); sx.rotate(a * dreh + phase); sx.scale(1, Math.cos(a * 0.08 + phase));
    const m = D.kf ? 1.9 : 1; sx.fillStyle = KF[c]; sx.fillRect(-w * m / 2, -h * m / 2, w * m, h * m); sx.restore();
  }
  // Motive, die fallen oder steigen (Nikolaus, Herzen, Blueten, Eier, Blaetter, Aepfel, Kristalle, Laternen, Bohnen, Kugeln); alles flach
  const POLY = (pts) => { sx.beginPath(); pts.forEach(([a, b], n) => sx[n ? 'lineTo' : 'moveTo'](a, b)); sx.closePath(); sx.fill(); };
  const blatt = (g, col) => {
    sx.fillStyle = col; sx.strokeStyle = col; sx.lineWidth = g * 0.09;
    sx.beginPath(); sx.moveTo(-g, 0); sx.quadraticCurveTo(0, -g * 0.85, g, 0); sx.quadraticCurveTo(0, g * 0.85, -g, 0); sx.fill();
    sx.beginPath(); sx.moveTo(-g, 0); sx.lineTo(-g * 1.4, g * 0.1); sx.stroke();
    sx.strokeStyle = 'rgba(0,0,0,0.2)'; sx.lineWidth = g * 0.06; sx.beginPath(); sx.moveTo(-g, 0); sx.lineTo(g * 0.75, 0); sx.stroke();
  };
  const apfel = (g) => {
    sx.fillStyle = '#D8483E'; sx.beginPath(); sx.arc(0, g * 0.1, g * 0.62, 0, TAU); sx.fill();
    sx.fillStyle = '#3E9B4F'; sx.beginPath(); sx.ellipse(g * 0.22, -g * 0.55, g * 0.24, g * 0.11, -0.5, 0, TAU); sx.fill();
    sx.strokeStyle = '#6B4A2B'; sx.lineWidth = g * 0.08; sx.beginPath(); sx.moveTo(0, -g * 0.45); sx.lineTo(0, -g * 0.75); sx.stroke();
  };
  const ZE = {
    nikolaus: (g, v) => {
      if (v === 0) {
        sx.strokeStyle = '#B8683A'; sx.fillStyle = '#B8683A'; sx.lineWidth = g * 0.3;
        sx.beginPath(); sx.moveTo(0, -g * 0.25); sx.lineTo(-g * 0.72, -g * 0.55); sx.moveTo(0, -g * 0.25); sx.lineTo(g * 0.72, -g * 0.55);
        sx.moveTo(0, g * 0.2); sx.lineTo(-g * 0.42, g * 0.95); sx.moveTo(0, g * 0.2); sx.lineTo(g * 0.42, g * 0.95); sx.stroke();
        sx.lineWidth = g * 0.55; sx.beginPath(); sx.moveTo(0, -g * 0.3); sx.lineTo(0, g * 0.3); sx.stroke();
        sx.beginPath(); sx.arc(0, -g * 0.82, g * 0.36, 0, TAU); sx.fill();
        sx.fillStyle = '#FFF4E0';
        for (const dy of [-0.15, 0.1, 0.35]) { sx.beginPath(); sx.arc(0, g * dy, g * 0.07, 0, TAU); sx.fill(); }
        for (const dx of [-0.13, 0.13]) { sx.beginPath(); sx.arc(g * dx, -g * 0.86, g * 0.05, 0, TAU); sx.fill(); }
        for (const [dx, dy] of [[-0.72, -0.55], [0.72, -0.55], [-0.42, 0.95], [0.42, 0.95]]) { sx.beginPath(); sx.arc(g * dx, g * dy, g * 0.07, 0, TAU); sx.fill(); }
      } else if (v === 1) {
        sx.strokeStyle = '#2F7D4F'; sx.lineWidth = g * 0.13;
        sx.beginPath(); sx.moveTo(0, g * 1.1); sx.lineTo(0, -g * 1.1); sx.stroke();
        for (let k = 0; k < 6; k++) {
          const yy = g * 0.9 - k * g * 0.36, l = g * (0.85 - k * 0.09);
          sx.beginPath(); sx.moveTo(0, yy); sx.lineTo(-l, yy - l * 0.55); sx.moveTo(0, yy); sx.lineTo(l, yy - l * 0.55); sx.stroke();
        }
      } else {
        sx.fillStyle = '#FF8A1F'; sx.beginPath(); sx.arc(0, 0, g * 0.62, 0, TAU); sx.fill();
        sx.fillStyle = '#3E9B4F'; sx.beginPath(); sx.ellipse(g * 0.18, -g * 0.66, g * 0.24, g * 0.11, -0.5, 0, TAU); sx.fill();
      }
    },
    herzen: (g, v) => {
      sx.fillStyle = ['#E8456B', '#FF7B9C', '#C93A5C'][v];
      sx.beginPath(); sx.moveTo(0, g * 0.9); sx.bezierCurveTo(-g * 1.3, g * 0.1, -g * 0.9, -g * 0.8, 0, -g * 0.3);
      sx.bezierCurveTo(g * 0.9, -g * 0.8, g * 1.3, g * 0.1, 0, g * 0.9); sx.fill();
    },
    blueten: (g, v) => {
      sx.fillStyle = ['#FF8FB1', '#B79CFF', '#FF9E5E'][v];
      for (let k = 0; k < 5; k++) { const a = TAU * k / 5; sx.beginPath(); sx.arc(Math.cos(a) * g * 0.55, Math.sin(a) * g * 0.55, g * 0.42, 0, TAU); sx.fill(); }
      sx.fillStyle = v === 2 ? '#E8873A' : '#F2B632'; sx.beginPath(); sx.arc(0, 0, g * 0.28, 0, TAU); sx.fill();
    },
    bluetenblaetter: (g, v) => {
      sx.fillStyle = ['#FFC2D4', '#F9A8C0', '#F48FB1'][v]; sx.beginPath(); sx.ellipse(0, 0, g * 0.5, g, 0, 0, TAU); sx.fill();
    },
    eier: (g, v) => {
      sx.fillStyle = ['#F7C948', '#7FC8F8', '#F78FB3', '#9BE08A'][v]; sx.beginPath(); sx.ellipse(0, 0, g * 0.7, g * 0.95, 0, 0, TAU); sx.fill();
      sx.strokeStyle = 'rgba(255,255,255,0.85)'; sx.lineWidth = g * 0.14; sx.lineJoin = 'round';
      sx.beginPath(); sx.moveTo(-g * 0.66, g * 0.1); sx.lineTo(-g * 0.33, -g * 0.12); sx.lineTo(0, g * 0.1); sx.lineTo(g * 0.33, -g * 0.12); sx.lineTo(g * 0.66, g * 0.1); sx.stroke();
    },
    herbst: (g, v) => { if (v === 3) apfel(g); else blatt(g, ['#D98E32', '#B5562B', '#E0B13F'][v]); },
    kristalle: (g) => {
      sx.strokeStyle = '#EAF4FF'; sx.lineWidth = Math.max(2.5, g * 0.1);
      for (let k = 0; k < 6; k++) {
        sx.save(); sx.rotate(TAU * k / 6);
        sx.beginPath(); sx.moveTo(0, 0); sx.lineTo(g, 0);
        for (const p of [0.45, 0.72]) { sx.moveTo(g * p, 0); sx.lineTo(g * p + g * 0.14, g * 0.24); sx.moveTo(g * p, 0); sx.lineTo(g * p + g * 0.14, -g * 0.24); }
        sx.stroke(); sx.restore();
      }
    },
    laternen: (g, v) => {
      sx.strokeStyle = 'rgba(255,255,255,0.75)'; sx.lineWidth = 3; sx.beginPath(); sx.moveTo(0, -g * 0.75); sx.lineTo(0, -g * 1.4); sx.stroke();
      sx.fillStyle = ['#F4B63F', '#E8683A', '#E8456B', '#7BC96F'][v]; sx.beginPath(); sx.roundRect(-g * 0.5, -g * 0.7, g, g * 1.4, g * 0.35); sx.fill();
      sx.fillStyle = 'rgba(255,241,194,0.9)'; sx.beginPath(); sx.roundRect(-g * 0.26, -g * 0.42, g * 0.52, g * 0.84, g * 0.2); sx.fill();
      sx.fillStyle = '#3B2F2F'; sx.fillRect(-g * 0.3, -g * 0.8, g * 0.6, g * 0.14); sx.fillRect(-g * 0.3, g * 0.66, g * 0.6, g * 0.14);
    },
    kaffee: (g) => {
      sx.fillStyle = '#6B3F27'; sx.beginPath(); sx.ellipse(0, 0, g * 0.6, g, 0, 0, TAU); sx.fill();
      sx.strokeStyle = '#3E2415'; sx.lineWidth = g * 0.14; sx.lineCap = 'round';
      sx.beginPath(); sx.moveTo(0, -g * 0.85); sx.quadraticCurveTo(g * 0.35, 0, 0, g * 0.85); sx.stroke();
    },
    kugeln: (g, v) => {
      sx.strokeStyle = '#C9A24A'; sx.lineWidth = g * 0.07; sx.beginPath(); sx.moveTo(0, -g * 0.7); sx.lineTo(0, -g * 1.2); sx.stroke();
      sx.fillStyle = ['#D8483E', '#F2B632', '#4EA8FF'][v]; sx.beginPath(); sx.arc(0, g * 0.2, g * 0.8, 0, TAU); sx.fill();
      sx.fillStyle = '#C9A24A'; sx.fillRect(-g * 0.22, -g * 0.7, g * 0.44, g * 0.2);
      sx.strokeStyle = 'rgba(255,255,255,0.5)'; sx.lineWidth = g * 0.12; sx.beginPath(); sx.arc(0, g * 0.2, g * 0.5, 0.15 * Math.PI, 0.85 * Math.PI); sx.stroke();
    },
  };
  ZE.ernte = ZE.herbst;
  const DREH = { bluetenblaetter: 1, herbst: 1, ernte: 1, kristalle: 1, kaffee: 1 };
  if (D.sorte) for (const [x, y, g, v, weg, amp, phase, versatz, dreh] of D.dinge) {
    const u = (t + versatz) % 1, sicht = Math.min(1, u / 0.08, (1 - u) / 0.08);
    const px = x + amp * Math.sin(TAU * u * 1.5 + phase), py = y + weg * u;
    sx.save(); sx.globalAlpha = sicht; sx.translate(px, py); sx.lineCap = 'round';
    sx.rotate(DREH[D.sorte] ? TAU * u * dreh * 2 + phase : Math.sin(TAU * u + phase) * dreh);
    if (D.sorte === 'bluetenblaetter') sx.scale(1, 0.45 + 0.55 * Math.abs(Math.cos(TAU * u * 3 + phase)));
    ZE[D.sorte](g, v); sx.restore();
  }
  // Wolken im Hintergrund (hinter Icon und Schrift): ziehen langsam, blenden 28 Bilder vor dem Schwenk aus, in 55 Bildern. v = Videobild, falls der Schwenk frueher kommt
  if (D.wolken.length) {
    if (!window.wk) {
      const c = document.createElement('canvas'); c.width = 1080; c.height = 1920;
      c.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px';
      document.body.insertBefore(c, document.body.firstElementChild); window.wk = c.getContext('2d');
    }
    const kz = D.kuerzen || 0, v = i >= (D.kuerzenAb || 0) + kz ? i - kz : i, ende = 247 - kz;   // ende = Beginn des Schwenks
    const st = Math.min(1, i / 40) * Math.max(0, Math.min(1, 1 - (v - (ende - 28)) / 55));
    window.wk.clearRect(0, 0, 1080, 1920);
    for (const [x0, y, r, vel, a] of D.wolken) {
      const br = r * 3.2, x = (((x0 + vel * v + br * 0.6) % (1080 + br)) + (1080 + br)) % (1080 + br) - br * 0.6, r2 = r * 0.72, bx = x + 1.05 * r, by = y + 0.3 * r;
      window.wk.fillStyle = 'rgba(255,255,255,' + a * st + ')'; window.wk.beginPath();   // eine Silhouette aus zwei Kreisen, ein Ton
      window.wk.moveTo(bx + r2, by); window.wk.arc(bx, by, r2, 0, TAU); window.wk.moveTo(x + r, y); window.wk.arc(x, y, r, 0, TAU); window.wk.fill();
    }
  }
  // Nebel: flache, runde Schwaden ziehen langsam; nach dem Schwenk schwaecher, damit die Tabelle lesbar bleibt
  if (D.nebel.length) {
    const st = Math.min(1, i / 60) * (i < 230 ? 1 : Math.max(0.35, 1 - (i - 230) / 40 * 0.65));
    for (const [x0, y, w, h, v, a] of D.nebel) {
      const x = (((x0 + v * i) % (1080 + w)) + (1080 + w)) % (1080 + w) - w;
      sx.fillStyle = 'rgba(255,255,255,' + a * st + ')'; sx.beginPath(); sx.roundRect(x, y, w, h, h / 2); sx.fill();
    }
  }
  // Frost: Eiskristalle wachsen von den Raendern ins Bild, dazu flache Ecken
  if (D.frost.length) {
    const wach = d => { const q = Math.min(1, Math.max(0, (i - d) / 50)); return 1 - Math.pow(1 - q, 3); };
    sx.fillStyle = 'rgba(235,245,255,' + 0.16 * (i < 230 ? 1 : Math.max(0.4, 1 - (i - 230) / 40 * 0.6)) + ')';
    sx.save(); sx.scale(1, 1); const e = wach(0) * 380;
    POLY([[0, 0], [e, 0], [0, e]]); POLY([[1080, 0], [1080 - e, 0], [1080, e]]); POLY([[0, 1920], [e, 1920], [0, 1920 - e]]); POLY([[1080, 1920], [1080 - e, 1920], [1080, 1920 - e]]);
    sx.restore();
    const leise = i < 230 ? 1 : Math.max(0.4, 1 - (i - 230) / 40 * 0.6);
    sx.globalAlpha = leise; sx.strokeStyle = 'rgba(235,245,255,0.85)'; sx.lineCap = 'round';
    for (const [x, y, g, rot, d] of D.frost) {
      const s = wach(d); if (s <= 0) continue;
      sx.save(); sx.translate(x, y); sx.rotate(rot + 0.03 * i / 60); sx.scale(s, s); sx.lineWidth = 6;
      for (let k = 0; k < 6; k++) {
        sx.save(); sx.rotate(TAU * k / 6); sx.beginPath(); sx.moveTo(0, 0); sx.lineTo(g, 0);
        for (const p of [0.35, 0.62, 0.84]) { const l = g * (0.3 - p * 0.16); sx.moveTo(g * p, 0); sx.lineTo(g * p + l * 0.5, l * 0.87); sx.moveTo(g * p, 0); sx.lineTo(g * p + l * 0.5, -l * 0.87); }
        sx.stroke(); sx.restore();
      }
      sx.restore();
    }
    sx.globalAlpha = 1;
  }
  // Wellenband: flache Flaeche mit Sinuskante bis zum unteren Rand
  const welle = (y, hoehe, laenge, tempo, farbe) => {
    sx.fillStyle = farbe; sx.beginPath(); sx.moveTo(0, 1920);
    for (let x = 0; x <= 1080; x += 12) sx.lineTo(x, y + hoehe * Math.sin(TAU * (x + tempo * i) / laenge));
    sx.lineTo(1080, 1920); sx.fill();
  };
  // Sturmflut: das Wasser steigt in den ersten Sekunden von unten bis knapp unter die Quellenzeile
  if (D.flut) {
    const q = Math.min(1, i / 240), steig = (1 - Math.cos(Math.PI * q)) / 2, y = 1960 - 310 * steig;
    welle(y, 22, 620, -3.2, 'rgba(120,170,200,0.55)');
    welle(y + 55, 28, 480, 4.1, 'rgba(62,118,156,0.80)');
    welle(y + 125, 24, 390, -5.2, 'rgb(30,76,112)');
  }
  // Hafengeburtstag: Wimpelketten oben, unten Wasser mit Segelschiff und Schlepper
  if (D.hafen) {
    const FARBEN = ['#D8322A', '#FFFFFF', '#1F4E9E', '#FFD23F'];
    [[-40, 40, 540, 140, 0], [540, 140, 1120, 30, 1]].forEach(([x0, y0, x1, y1, start], n) => {
      const mx = (x0 + x1) / 2, my = Math.max(y0, y1) + 90;
      const punkt = q => [(1 - q) * (1 - q) * x0 + 2 * q * (1 - q) * mx + q * q * x1, (1 - q) * (1 - q) * y0 + 2 * q * (1 - q) * my + q * q * y1];
      for (let m = 0; m < 9; m++) {
        const [ax, ay] = punkt((m + 0.12) / 9), [bx, by] = punkt((m + 0.82) / 9);
        const an = Math.min(1, Math.max(0, (i - 10 - (n * 9 + m) * 3) / 12)), wehen = 9 * Math.sin(i * 0.07 + m * 0.9 + n * 2);
        sx.fillStyle = FARBEN[(m + start) % 4];
        POLY([[ax, ay], [bx, by], [(ax + bx) / 2 + wehen, (ay + by) / 2 + 74 * an]]);
      }
      sx.strokeStyle = '#FFFFFF'; sx.lineWidth = 4; sx.beginPath(); sx.moveTo(x0, y0); sx.quadraticCurveTo(mx, my, x1, y1); sx.stroke();
    });
    // Schiffe schaukeln und fahren langsam, hinter der vorderen Welle
    const boot = (x, y, art) => {
      sx.save(); sx.translate(x, y + 6 * Math.sin(i * 0.045 + art * 2)); sx.rotate(0.025 * Math.sin(i * 0.04 + art)); sx.scale(0.74, 0.74);
      if (art === 0) {        // Dreimaster
        sx.fillStyle = '#FFFFFF';   // drei Segel: in der Mitte das groessere
        for (const [mx, h, br] of [[-88, 118, 36], [0, 186, 52], [88, 118, 36]]) POLY([[mx, -h - 14], [mx + br, -14], [mx - br, -14]]);
        sx.fillStyle = '#10203A'; POLY([[-150, -10], [150, -10], [108, 34], [-112, 34]]);
      } else {                // Schlepper
        sx.fillStyle = '#10203A'; POLY([[-90, -4], [96, -16], [70, 30], [-72, 30]]);
        sx.fillStyle = '#FFFFFF'; sx.fillRect(-48, -46, 80, 40); sx.fillStyle = '#D8322A'; sx.fillRect(-18, -78, 26, 32);
      }
      sx.restore();
    };
    welle(1790, 12, 420, -1.6, 'rgba(62,118,156,0.85)');
    boot(120 + 0.55 * i, 1776, 0);
    boot(1060 - 0.6 * i, 1822, 1);
    welle(1822, 16, 340, 2.4, 'rgb(30,76,112)');
  }
  const kreis = (x, y, r) => { sx.beginPath(); sx.arc(x, y, r, 0, TAU); sx.fill(); };
  const oval = (x, y, rx, ry, rot = 0) => { sx.beginPath(); sx.ellipse(x, y, rx, ry, rot, 0, TAU); sx.fill(); };
  const linie = (pts, breite) => { sx.lineWidth = breite; sx.beginPath(); pts.forEach(([a, b], n) => sx[n ? 'lineTo' : 'moveTo'](a, b)); sx.stroke(); };
  const rein = (start, dauer = 20) => Math.min(1, Math.max(0, (i - start) / dauer));
  // 1. Mai: Girlande in Maigruen, dazu treibende Blaetter
  if (D.mai) {
    const G = ['#7BC043', '#FFFFFF', '#4E9A3A', '#C6E377'];
    [[-40, 40, 540, 140], [540, 140, 1120, 30]].forEach(([x0, y0, x1, y1], n) => {
      const mx = (x0 + x1) / 2, my = Math.max(y0, y1) + 90;
      const punkt = q => [(1 - q) * (1 - q) * x0 + 2 * q * (1 - q) * mx + q * q * x1, (1 - q) * (1 - q) * y0 + 2 * q * (1 - q) * my + q * q * y1];
      for (let m = 0; m < 9; m++) {
        const [ax, ay] = punkt((m + 0.12) / 9), [bx, by] = punkt((m + 0.82) / 9);
        sx.fillStyle = G[(m + n) % 4];
        POLY([[ax, ay], [bx, by], [(ax + bx) / 2 + 9 * Math.sin(i * 0.07 + m), (ay + by) / 2 + 74 * rein(10 + (n * 9 + m) * 3, 12)]]);
      }
      sx.strokeStyle = '#FFFFFF'; sx.lineWidth = 4; sx.beginPath(); sx.moveTo(x0, y0); sx.quadraticCurveTo(mx, my, x1, y1); sx.stroke();
    });
    for (let k = 0; k < 18; k++) {
      const y = ((k * 397 + i * (2 + k % 3)) % 2100) - 100, x = (k * 263) % 1080 + 60 * Math.sin(i * 0.025 + k);
      sx.fillStyle = G[k % 2 ? 0 : 2]; oval(x, y, 20, 10, i * 0.02 + k);
    }
  }
  // Himmelfahrt: Bollerwagen rollt unten ueber die Wiese
  if (D.bollerwagen) {
    welle(1850, 10, 700, 0, '#3F7D3A');
    const x = -260 + 1.75 * i, y = 1800 + 3 * Math.sin(i * 0.3);
    sx.fillStyle = '#2E7D4F';
    for (let k = 0; k < 5; k++) { sx.fillRect(x - 92 + k * 40, y - 72, 24, 50); sx.fillRect(x - 86 + k * 40, y - 96, 12, 26); }
    sx.fillStyle = '#B4753C'; POLY([[x - 118, y - 40], [x + 118, y - 40], [x + 102, y + 28], [x - 102, y + 28]]);
    sx.fillStyle = '#8A5526'; sx.fillRect(x - 112, y - 14, 224, 8);
    sx.strokeStyle = '#3A2A1C'; sx.lineCap = 'round'; linie([[x + 112, y + 10], [x + 190, y - 50]], 9); linie([[x + 176, y - 62], [x + 206, y - 40]], 9);
    for (const rx of [x - 72, x + 72]) {
      sx.fillStyle = '#2B2B2B'; kreis(rx, y + 40, 32); sx.fillStyle = '#D9B98C'; kreis(rx, y + 40, 12);
      sx.strokeStyle = '#D9B98C'; const w = 1.75 * i / 32;
      for (let s = 0; s < 3; s++) { const a = w + s * Math.PI / 3; linie([[rx - 24 * Math.cos(a), y + 40 - 24 * Math.sin(a)], [rx + 24 * Math.cos(a), y + 40 + 24 * Math.sin(a)]], 4); }
    }
  }
  // Halloween: Kuerbisse unten
  if (D.halloween) {
    [[190, 1], [420, 0.7], [870, 1.12]].forEach(([x, g], n) => {
      const q = rein(20 + n * 14), s = g * (1 - Math.pow(1 - q, 3));
      sx.save(); sx.translate(x, 1920); sx.scale(s, s); sx.translate(0, -76);   // sitzen auf dem unteren Rand
      sx.fillStyle = '#4E7A32'; sx.fillRect(-9, -108, 18, 34);
      sx.fillStyle = '#E8721C'; oval(-46, 0, 58, 76); oval(46, 0, 58, 76); sx.fillStyle = '#F58A2A'; oval(0, 0, 60, 82);
      sx.fillStyle = '#3A1E05'; POLY([[-46, -14], [-18, -14], [-32, -40]]); POLY([[18, -14], [46, -14], [32, -40]]);
      POLY([[-52, 16], [-30, 30], [-16, 20], [0, 34], [16, 20], [30, 30], [52, 16], [30, 52], [-30, 52]]);
      sx.restore();
    });
  }
  // Dom: Riesenrad dreht sich unten rechts
  if (D.dom) {
    const cx = 860, cy = 1724, r = 122, w = i * 0.008, F = ['#D8322A', '#FFD23F', '#3BCEAC', '#4EA8FF'];
    sx.strokeStyle = '#FFFFFF'; sx.lineCap = 'round';
    linie([[cx - 90, 1920], [cx, cy], [cx + 90, 1920]], 10);
    sx.lineWidth = 7; sx.beginPath(); sx.arc(cx, cy, r, 0, TAU); sx.stroke();
    for (let k = 0; k < 10; k++) {
      const a = w + k * TAU / 10, px = cx + r * Math.cos(a), py = cy + r * Math.sin(a);
      sx.strokeStyle = '#FFFFFF'; linie([[cx, cy], [px, py]], 3);
      sx.fillStyle = F[k % 4]; sx.beginPath(); sx.roundRect(px - 18, py - 2, 36, 28, [4, 4, 14, 14]); sx.fill();
    }
    sx.fillStyle = '#FFFFFF'; kreis(cx, cy, 14);
  }
  // Alstervergnuegen: Segelboote auf der Alster, das Feuerwerk kommt von den Raketen
  if (D.alster) {
    welle(1815, 9, 380, -1.3, 'rgba(62,118,156,0.9)');
    [[150, 1.1, 1], [520, 0.7, 0.75], [900, -0.8, 0.9]].forEach(([x0, v, g], n) => {
      sx.save(); sx.translate(x0 + v * i, 1808 + 5 * Math.sin(i * 0.05 + n)); sx.scale(g, g); sx.rotate(0.03 * Math.sin(i * 0.04 + n));
      sx.fillStyle = '#FFFFFF'; POLY([[0, -138], [52, -16], [-48, -16]]);
      sx.fillStyle = '#10203A'; POLY([[-70, -8], [78, -8], [52, 20], [-52, 20]]);
      sx.restore();
    });
    welle(1838, 12, 330, 2, 'rgb(30,76,112)');
  }
  // Freitag der 13.: eine schwarze Katze laeuft von links nach rechts durchs Bild
  if (D.katze) {
    const x = -200 + 1.6 * i, y = 1836, t = i * 0.16;   // Pfoten auf dem unteren Rand
    sx.fillStyle = '#0B0B10'; sx.strokeStyle = '#0B0B10'; sx.lineCap = 'round';
    for (const [bx, ph] of [[-62, 0], [-34, Math.PI], [42, Math.PI * 0.5], [70, Math.PI * 1.5]])
      linie([[x + bx, y + 10], [x + bx + 22 * Math.sin(t + ph), y + 78 - 9 * Math.max(0, Math.cos(t + ph))]], 17);
    sx.lineWidth = 17; sx.beginPath(); sx.moveTo(x - 80, y - 8); sx.quadraticCurveTo(x - 168, y - 14, x - 134 + 18 * Math.sin(i * 0.07), y - 112); sx.stroke();
    oval(x, y, 92, 42); kreis(x + 98, y - 40, 40);
    POLY([[x + 66, y - 60], [x + 72, y - 106], [x + 98, y - 76]]); POLY([[x + 102, y - 78], [x + 130, y - 104], [x + 132, y - 58]]);
    if (i % 150 > 8) { sx.fillStyle = '#FFD23F'; oval(x + 100, y - 44, 7, 9); oval(x + 122, y - 44, 7, 9); }
  }
  // Moewen: weisse Fluegelschlaege ziehen durchs Bild
  for (const [y, x0, v, s, ph, dir] of D.moewen) {
    const w = 1080 + 400, x = ((((x0 + dir * v * i) % w) + w) % w) - 200;
    const flap = Math.sin(i * 0.14 + ph), by = y + 12 * Math.sin(i * 0.03 + ph);
    sx.save(); sx.translate(x, by); sx.strokeStyle = D.tinte; sx.lineWidth = s * 0.14; sx.lineCap = 'round'; sx.lineJoin = 'round';
    const tip = -s * 0.15 + flap * s * 0.32;
    sx.beginPath(); sx.moveTo(-s, tip); sx.quadraticCurveTo(-s * 0.5, -s * 0.5 + flap * s * 0.1, 0, 0); sx.quadraticCurveTo(s * 0.5, -s * 0.5 + flap * s * 0.1, s, tip); sx.stroke();
    sx.restore();
  }
  // Lichterkette (Heiligabend, Weihnachten): drei Boegen oben, Lampen leuchten der Reihe nach auf und flackern leicht
  if (D.lichter) {
    sx.strokeStyle = '#2F3B34'; sx.lineWidth = 3;
    for (let j = 0; j < 3; j++) {
      const x0 = j * 360, bx = x0 + 180;
      sx.beginPath(); sx.moveTo(x0, 40); sx.quadraticCurveTo(bx, 240, x0 + 360, 40); sx.stroke();
      for (let m = 0; m < 8; m++) {
        const q = (m + 0.5) / 8, px = (1 - q) * (1 - q) * x0 + 2 * q * (1 - q) * bx + q * q * (x0 + 360), py = (1 - q) * (1 - q) * 40 + 2 * q * (1 - q) * 240 + q * q * 40;
        const idx = j * 8 + m, an = Math.min(1, Math.max(0, (i - 20 - idx * 3) / 10)), fl = 0.8 + 0.2 * Math.sin(i * 0.09 + idx * 1.7);
        sx.fillStyle = '#2F3B34'; sx.fillRect(px - 3, py - 3, 6, 7);
        sx.globalAlpha = an * fl; sx.fillStyle = '#FFE08A'; sx.beginPath(); sx.arc(px, py + 15, 10, 0, TAU); sx.fill(); sx.globalAlpha = 1;
      }
    }
  }
  // Dampf (Tag des Kaffees): weisse Schlangenlinien steigen unten auf
  if (D.dampf) {
    sx.strokeStyle = D.tinte; sx.lineWidth = 14; sx.lineCap = 'round';
    [200, 420, 640, 860].forEach((cx, n) => {
      const up = ((i * 3 + n * 260) % 1100), y0 = 1900 - up;
      sx.globalAlpha = 0.4 * Math.min(1, up / 120, (1100 - up) / 300);
      sx.beginPath();
      for (let s = 0; s <= 240; s += 10) { const px = cx + 24 * Math.sin(s * 0.04 + i * 0.05 + n), py = y0 - s; sx[s ? 'lineTo' : 'moveTo'](px, py); }
      sx.stroke();
    });
    sx.globalAlpha = 1;
  }
  // Sternschnuppen: duenne Dreiecke mit Spitze ziehen schraeg nach links unten
  for (const [s, x0, y0] of D.schnuppen) {
    const a = (i - s) / 28; if (a < 0 || a > 1) continue;
    const dx = -0.82, dy = 0.57, hx = x0 + dx * 800 * a, hy = y0 + dy * 800 * a, L = 280 * Math.min(1, a * 3) * (a > 0.8 ? (1 - a) / 0.2 : 1);
    sx.fillStyle = D.tinte;
    POLY([[hx, hy], [hx - dx * L - dy * 7, hy - dy * L + dx * 7], [hx - dx * L + dy * 7, hy - dy * L - dx * 7]]);
    sx.beginPath(); sx.arc(hx, hy, 9, 0, TAU); sx.fill();
  }
  // Uhrzeitumstellung: ein Ziffernblatt unten, die Zeiger drehen eine Stunde vor oder zurueck
  if (D.uhr) {
    const cx = 540, cy = 1740, r = 115, a = Math.min(1, Math.max(0, (i - 30) / 20));
    const q = Math.min(1, Math.max(0, (i - 80) / 90)), e = q < 0.5 ? 2 * q * q : 1 - Math.pow(-2 * q + 2, 2) / 2;
    sx.globalAlpha = a; sx.strokeStyle = D.tinte; sx.fillStyle = D.tinte; sx.lineCap = 'round';
    sx.lineWidth = 11; sx.beginPath(); sx.arc(cx, cy, r, 0, TAU); sx.stroke();
    for (let k = 0; k < 12; k += 3) { sx.beginPath(); sx.arc(cx + Math.sin(TAU * k / 12) * (r - 24), cy - Math.cos(TAU * k / 12) * (r - 24), 6, 0, TAU); sx.fill(); }
    const hand = (ang, len, w) => { sx.lineWidth = w; sx.beginPath(); sx.moveTo(cx, cy); sx.lineTo(cx + Math.sin(ang) * len, cy - Math.cos(ang) * len); sx.stroke(); };
    hand(TAU * 2 / 12 + D.uhr * e * TAU / 12, r * 0.5, 12);
    hand(D.uhr * e * TAU, r * 0.78, 8);
    sx.beginPath(); sx.arc(cx, cy, 10, 0, TAU); sx.fill();
    sx.globalAlpha = 1;
  }
  // 1. April: das ganze Bild kippt kurz auf den Kopf und wieder zurueck
  if (D.kopf) {
    const ease = q => q < 0.5 ? 2 * q * q : 1 - Math.pow(-2 * q + 2, 2) / 2;
    const deg = i < 150 ? 0 : i < 166 ? 180 * ease((i - 150) / 16) : i < 215 ? 180 : i < 231 ? 180 + 180 * ease((i - 215) / 16) : 360;
    document.body.style.transformOrigin = '540px 960px'; document.body.style.transform = 'rotate(' + deg + 'deg)';
  }
  // Advent: vier dicke Kerzen unten, so viele brennen wie Adventssonntage; die Flamme besteht aus zwei Kreisen,
  // die unten an ihrem Rand verankert sind und unabhaengig voneinander leicht drehen und skalieren
  if (D.kerzen) for (let k = 0; k < 4; k++) {
    const cx = 540 + (k - 1.5) * 132, hoehe = 170, top = 1920 - hoehe, br = 76;   // Kerzen stehen auf der unteren Bildkante
    sx.globalAlpha = Math.min(1, Math.max(0, (i - 30 - k * 4) / 20));
    sx.fillStyle = '#D8483E'; sx.fillRect(cx - br / 2, top, br, hoehe);
    const an = k < D.kerzen ? Math.min(1, Math.max(0, (i - 60 - k * 20) / 14)) : 0;
    if (an > 0) {
      const kreis = (r, cy, f, ph, farbe) => {
        const w = 0.05 * Math.sin(i * 0.1 * f + ph) + 0.02 * Math.sin(i * 0.22 * f + ph * 2.1);
        const s = 1 + 0.05 * Math.sin(i * 0.14 * f + ph * 1.3) + 0.02 * Math.sin(i * 0.3 * f + ph);
        sx.save(); sx.translate(cx, cy + r); sx.rotate(w); sx.scale(s * an, s * an);
        sx.fillStyle = farbe; sx.beginPath(); sx.arc(0, -r, r, 0, TAU); sx.fill(); sx.restore();
      };
      kreis(34, top - 11 - 34, 1, k * 1.9, '#FFB02E');
      kreis(14, top - 11 - 34 + 11, 1.2, k * 2.7 + 1, '#FFE58A');
    }
    sx.globalAlpha = 1;
  }
};
"""
