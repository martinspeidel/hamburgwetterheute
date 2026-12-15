"""Effekte als Ebene ueber dem ganzen Bild: Schnee, Regen, Sturmblaetter, Gewitterblitz, Feuerwerk, Konfetti, Sterne, Adventskerzen.

Jede Bewegung dauert 10 s (oder eine ganze Zahl von Durchlaeufen).
Feste Startwerte: das gleiche Wetter sieht jeden Tag gleich aus."""
import random


def schneeflocken(anzahl=42):
    """[x, y_start, radius, deckkraft, fallweg je Video, pendelweite, phase, versatz]
    Tiefe: nah = gross, schnell, deckend; fern = klein, langsam, blass."""
    z = random.Random(12)
    flocken = []
    for i in range(anzahl):
        tiefe = z.random() ** 1.7                            # 0 = fern (viele), 1 = nah (wenige)
        r = 2.5 + 13 * tiefe
        weg = 550 + 2600 * tiefe                             # 55 bis 315 Pixel je Sekunde
        flocken.append([round(z.uniform(0, 1080)), round((i + z.random()) * 1920 / anzahl - weg / 2), round(r, 1),
                        round(0.3 + 0.7 * tiefe ** 0.6, 2), round(weg), round(4 + 16 * tiefe),
                        round(z.uniform(0, 6.28), 2), round(z.random(), 3)])
    return flocken


def regentropfen(anzahl=40):
    """[x, y_start, laenge, breite, deckkraft, durchlaeufe]"""
    z = random.Random(7)
    tropfen = []
    for i in range(anzahl):
        tiefe = z.random() ** 1.5
        tropfen.append([round(z.uniform(0, 1250)), round((i + z.random()) * 2000 / anzahl), round(18 + 50 * tiefe),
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


def sterne(anzahl=22):
    """[x, y_start, Groesse, Art 0-2 (Lebkuchen, Tannenzweig, Mandarine), Fallweg je Durchlauf, Pendelweite, Phase, Versatz, Drehung]"""
    z = random.Random(21)
    return [[round(z.uniform(40, 1040)), round((i + z.random()) * 1920 / anzahl - 700), round(z.uniform(30, 52)), i % 3,
             round(z.uniform(1400, 2300)), round(z.uniform(10, 40)), round(z.uniform(0, 6.28), 2), round(z.random(), 3),
             round(z.uniform(0.3, 0.9), 2)] for i in range(anzahl)]


def daten(namen):
    kerzen = next((int(n[6:]) for n in namen if n.startswith("kerzen")), 0)
    return {"flocken": schneeflocken() if "schnee" in namen else [],
            "tropfen": regentropfen() if "regen" in namen else [],
            "blaetter": blaetter() if "sturm" in namen else [],
            "blitze": blitzfolgen() if "blitz" in namen else [],
            "raketen": raketen() if "feuerwerk" in namen else [],
            "konfetti": konfetti() if "konfetti" in namen else [],
            "sterne": sterne() if "sterne" in namen else [],
            "kerzen": kerzen}


# Zeichnet Bild i; erwartet die Daten in D (flocken, tropfen, blaetter, bilder) und die Leinwand "s".
JS = """
const sx = document.getElementById('s').getContext('2d');
const TAU = 2 * Math.PI;
window.effekt = i => {
  sx.clearRect(0, 0, 1080, 1920);
  const t = i / 600;   // ein Durchlauf = 10 s (das Video ist laenger, das Tempo bleibt)
  for (const [x, y, r, a, weg, amp, phase, versatz] of D.flocken) {
    const u = (t + versatz) % 1, sicht = Math.min(1, u / 0.1, (1 - u) / 0.1);
    sx.fillStyle = 'rgba(255,255,255,' + a * sicht + ')';
    sx.beginPath(); sx.arc(x + amp * Math.sin(TAU * u + phase), y + weg * u, r, 0, TAU); sx.fill();
  }
  sx.lineCap = 'round';
  for (const [x, y, l, b, a, k] of D.tropfen) {
    const py = (y + k * 2000 * t) % 2000 - 40, px = x - py * 0.12;
    sx.strokeStyle = 'rgba(255,255,255,' + a + ')'; sx.lineWidth = b;
    sx.beginPath(); sx.moveTo(px, py); sx.lineTo(px - l * 0.12, py + l); sx.stroke();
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
  const KF = ['#FF5A5F', '#FFD23F', '#3BCEAC', '#4EA8FF', '#B66DFF', '#FFFFFF'];
  for (const [x, v, w, h, c, pendel, phase, start, dreh] of D.konfetti) {
    const a = i - start; if (a < 0) continue;
    const py = -40 + (a * v) % 2100, px = x + pendel * Math.sin(a * 0.03 + phase);
    sx.save(); sx.translate(px, py); sx.rotate(a * dreh + phase); sx.scale(1, Math.cos(a * 0.08 + phase));
    sx.fillStyle = KF[c]; sx.fillRect(-w / 2, -h / 2, w, h); sx.restore();
  }
  // Nikolaus: Lebkuchenmaennchen, Tannenzweige und Mandarinen fallen langsam (flach, ohne Schatten)
  for (const [x, y, g, art, weg, amp, phase, versatz, dreh] of D.sterne) {
    const u = (t + versatz) % 1, sicht = Math.min(1, u / 0.08, (1 - u) / 0.08);
    const px = x + amp * Math.sin(TAU * u * 1.5 + phase), py = y + weg * u;
    sx.save(); sx.globalAlpha = sicht; sx.translate(px, py); sx.rotate(Math.sin(TAU * u + phase) * dreh);
    sx.lineCap = 'round';
    if (art === 0) {
      sx.strokeStyle = '#B8683A'; sx.fillStyle = '#B8683A'; sx.lineCap = 'round';
      sx.lineWidth = g * 0.3;
      sx.beginPath(); sx.moveTo(0, -g * 0.25); sx.lineTo(-g * 0.72, -g * 0.55); sx.moveTo(0, -g * 0.25); sx.lineTo(g * 0.72, -g * 0.55);
      sx.moveTo(0, g * 0.2); sx.lineTo(-g * 0.42, g * 0.95); sx.moveTo(0, g * 0.2); sx.lineTo(g * 0.42, g * 0.95); sx.stroke();
      sx.lineWidth = g * 0.55; sx.beginPath(); sx.moveTo(0, -g * 0.3); sx.lineTo(0, g * 0.3); sx.stroke();
      sx.beginPath(); sx.arc(0, -g * 0.82, g * 0.36, 0, TAU); sx.fill();
      sx.fillStyle = '#FFF4E0';
      for (const dy of [-0.15, 0.1, 0.35]) { sx.beginPath(); sx.arc(0, g * dy, g * 0.07, 0, TAU); sx.fill(); }
      for (const dx of [-0.13, 0.13]) { sx.beginPath(); sx.arc(g * dx, -g * 0.86, g * 0.05, 0, TAU); sx.fill(); }
      for (const [dx, dy] of [[-0.72, -0.55], [0.72, -0.55], [-0.42, 0.95], [0.42, 0.95]]) { sx.beginPath(); sx.arc(g * dx, g * dy, g * 0.07, 0, TAU); sx.fill(); }
    } else if (art === 1) {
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
    sx.restore();
  }
  // Advent: vier dicke Kerzen unten, so viele brennen wie Adventssonntage; die Flamme besteht aus zwei Kreisen,
  // die unten an ihrem Rand verankert sind und unabhaengig voneinander leicht drehen und skalieren
  if (D.kerzen) for (let k = 0; k < 4; k++) {
    const cx = 540 + (k - 1.5) * 132, top = 1700, br = 76, hoehe = 170;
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
