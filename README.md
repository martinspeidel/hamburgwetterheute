# Hamburg Wetter – tägliches Reel

Jede Nacht holt GitHub Actions das Wetter für Hamburg (Deutscher Wetterdienst, über Bright Sky), prüft es,
spielt `assets/hamburg.riv` (die Rive-Datei) im Browser ab, setzt Wetterdaten, Datum und Effekte (zum Beispiel Regen, Gewitter, Feuerwerk, Frost)
und nimmt daraus ein Reel auf (1080x1920, 60 fps, 15,25 s) mit Ton (Musik und Atmo je nach Wetter und Jahreszeit).
Die Caption wird regelbasiert gebaut (`captions.py`, `sprueche.py`). Reel und Story werden über Buffer bei Instagram eingeplant (`buffer_post.py`).

## Ablauf
- `.github/workflows/daily.yml`: Zeitplan (mehrere Versuche pro Nacht, gepostet wird nur einmal pro Tag, siehe `public/gepostet.txt`) und manueller Start (Actions → Run workflow).
- Das fertige Video liegt im Zweig `video` (ein einziger Commit, jeden Tag überschrieben, Datei `wetter-JJJJ-MM-TT.mp4`), damit das Hauptrepository nicht wächst. Buffer lädt es von dort.
- Das Repository muss öffentlich bleiben, weil Buffer das Video über `raw.githubusercontent.com` abholt.
- Secret `BUFFER_TOKEN` (Settings → Secrets and variables → Actions) wird für Buffer gebraucht.

## Dateien
- `generate.py`: Daten holen und prüfen, Ton wählen, Effekte wählen, Caption, Ablauf.
- `render_rive.py`: Rive-Film (Playwright und ffmpeg). `effekte.py`: Effekte über dem Bild.
- `captions.py`, `sprueche.py`: Texte. `buffer_post.py`: Einplanen bei Buffer.
- `assets/`: Rive-Datei, Schriften, Ton und Musik (Quellen in `assets/QUELLEN.md`), Karte und Symbole für die einfache Variante.

## Lokaler Test
    pip install -r requirements.txt
    python -m playwright install chromium
    python generate.py --demo                       # Beispielwerte
    python generate.py --demo --thema Gewitter      # bestimmtes Wetter
    python generate.py --demo --effekt nebel        # bestimmter Effekt
    python generate.py                              # echte Daten (bricht bei unplausiblen Werten ab)
    python generate.py --static                     # einfache Standbild-Variante ohne Rive

## Rive-Datei aktualisieren
In Rive: Export → For Runtime, Datei als `assets/hamburg.riv` ersetzen.

## Daten und Quellen
Wetterdaten: Deutscher Wetterdienst (Open Data, mit Quellenangabe), abgerufen über die Schnittstelle Bright Sky.
Hamburg-Umriss und Karte: OpenStreetMap. Schrift: Host Grotesk und DM Sans (SIL OFL).

## Wochenvorschau (jeden Sonntag)
`.github/workflows/woche.yml` baut jeden Sonntag eine Vorschau für Montag bis Sonntag (22,5 s, 1080x1920, 30 fps) und plant sie bei Buffer für 17 Uhr ein.
- Zeitplan: drei Starts (13:20, 14:20, 15:20 UTC), durchgelassen wird nur Sonntag 15 bis 19 Uhr Berliner Zeit und nur einmal pro Tag (`public/gepostet_woche.txt`). Ist 17 Uhr schon vorbei, geht der Post wie beim Tagesfilm in 3 Minuten raus. Manuell: Actions → Run workflow (postet immer).
- `woche.py`: Daten (`woche_daten.py`, DWD über Bright Sky, Woche ab dem kommenden Montag), Wörter und Caption (`wochenwoerter.py`), Ton (`woche_ton.py`), Film (`render_woche.py`, Artboard `Hamburg_Woche` in `assets/hamburg_woche.riv`).
- Ton: wie beim Tagesfilm je drei Wochen jede Fassung einmal (nur Atmo, leise Atmo mit Musik, nur Musik); Atmo und Musik richten sich nach Jahreszeit, Wetter der Woche und Weihnachtszeit (`waehle_bett` in `woche_ton.py`, nutzt die Tabellen aus `generate.py`). Die Hafen-Tonspur des Tagesfilms entfällt, sie enthält dessen Swooshes.
- Titelbild bei Instagram: das Schlussbild, die Temperaturansicht (letztes Bild des Films; `woche.png` ist dasselbe Bild).
- Der Film liegt im Zweig `video-woche` (ein Commit, jede Woche überschrieben). Gleiche Secrets wie beim Tagesfilm (`BUFFER_TOKEN`, `SWOOSH_KEY`).
- Lokal: `python woche.py` (echte Daten) oder `python woche.py --offline` (letzte Woche aus `out/woche_daten.json`).
- Wenn die Rive-Datei überarbeitet wird: Export → For Runtime als `assets/hamburg_woche.riv`. Gebundene Höhen der Pillen, Zahlen und der Nulllinie sind relativ zur Gruppe "Inhalt_oben" (Ursprung y = 784,5, siehe `GRUPPE_Y` in `render_woche.py`).
