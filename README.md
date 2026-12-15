# Hamburg Wetter – tägliches Reel

Jeden Morgen um ca. 6:30 Uhr holt GitHub Actions das Wetter (Deutscher Wetterdienst, über Bright Sky), prüft es,
spielt `assets/hamburg.riv` (die Rive-Datei, mit allen Animationen) im Browser ab, setzt Symbole, Temperaturen und Datum und nimmt daraus ein Reel auf (1080x1920, ca. 6 s) und legt es im Zweig `video` ab (ein einziger Commit, jeden Tag ueberschrieben, Datei `wetter-JJJJ-MM-TT.mp4`); das Hauptrepository waechst dadurch nicht.
Um 8:00 Uhr kommt eine Push-Nachricht aufs Handy (ntfy) zur Freigabe.

## Einrichten (einmalig)
1. Neues GitHub-Repository anlegen und diesen Ordner hochladen.
2. Handy: App **ntfy** installieren, ein schwer erratbares Thema abonnieren (z. B. `hh-wetter-<zufall>`).
3. Im Repository: Settings → Secrets and variables → Actions → Secret `NTFY_TOPIC` = dieses Thema.
4. Actions → „Hamburg Wetter taeglich" → Run workflow (Testlauf).

## Lokaler Test
    pip install -r requirements.txt
    python -m playwright install chromium
    python generate.py --demo     # Beispielwerte
    python generate.py            # echte Daten (bricht bei unplausiblen Werten ab)

## Offen
- Posten über Buffer ist noch nicht angebunden: erst Freigabe per Push, dann manuell oder per Buffer-Entwurf.
- Datenquelle: DWD-Open-Data (frei, mit Quellenangabe), abgerufen über die kostenlose Schnittstelle Bright Sky.
- Umland-Karte (echte Grenzen) fehlt noch; Hamburg-Umriss stammt aus OpenStreetMap.
- Schrift: Host Grotesk (SIL OFL).

## Rive-Datei aktualisieren
In Rive: Export → For Runtime, Datei als `assets/hamburg.riv` ersetzen. Das Skript setzt per Datenbindung (ViewModel `HamburgWetter`): `datum`, je Ort `symbol` (0 Sonne, 1 Sonne_Wolke, 2 Wolke, 3 Regen, 4 Schnee, 5 Gewitter, 6 Nebel, 7 Mond) und `temperatur`.
`python generate.py --static` erzeugt die einfache Standbild-Variante ohne Rive.
