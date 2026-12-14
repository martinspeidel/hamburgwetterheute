"""Wetter-Effekte als Ebene ueber dem ganzen Bild: Schnee, Regen, Sturmblaetter.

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


def daten(namen):
    return {"flocken": schneeflocken() if "schnee" in namen else [],
            "tropfen": regentropfen() if "regen" in namen else [],
            "blaetter": blaetter() if "sturm" in namen else []}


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
};
"""
