"""Instagram-Caption fuer das Hamburg-Wetter: regelbasiert, aber mit viel Abwechslung.

Jeder Baustein hat mehrere Fassungen; gewaehlt wird aus dem Datum (gleicher Tag = gleiche Caption, Folgetage anders).
Keine KI, keine Token. Zusatzzeilen kommen nur, wenn die Daten sie hergeben (Wind, Regenrisiko, grosse Spanne, Anlass ...)."""
import random

KOPF = {
    "Sonne": ["Sonniger Start in den Tag ☀️", "Hamburg zeigt sich von der hellen Seite ☀️", "Heute darf die Sonnenbrille mit 😎",
              "Strahlender Tag an der Elbe ☀️", "Blauer Himmel über Hamburg 💙", "Heute wird's hell und freundlich ☀️",
              "Sonne satt in der Hansestadt ☀️", "Genau das Wetter für einen Spaziergang an der Alster ☀️"],
    "Sonne_Wolke": ["Sonne und Wolken im Wechsel ⛅", "Heute ein bisschen von allem ⛅", "Mal hell, mal wolkig in Hamburg ⛅",
                    "Der Himmel kann sich nicht entscheiden ⛅", "Wolkenschieben mit Sonnenpausen ⛅", "Zwischen Sonnenstrahlen und Wolkenfeldern ⛅",
                    "Hamburger Mischwetter ⛅", "Sonne gibt's, aber nicht durchgehend ⛅"],
    "Wolke": ["Bewölkter Tag ☁️", "Hamburg trägt heute Grau ☁️", "Der Himmel bleibt zu ☁️", "Wolkendecke über der Stadt ☁️",
              "Heute eher gedeckt als glänzend ☁️", "Ein Tag im Wolkenmodus ☁️", "Grau in Grau, aber gemütlich ☁️",
              "Die Sonne hat heute frei ☁️", "Typisch Hamburg: Wolken zum Frühstück ☁️"],
    "Regen": ["Regenschirm nicht vergessen ☔", "Schietwetter-Alarm ☔", "Heute fällt Wasser vom Himmel ☔", "Hamburg macht auf Regentag ☔",
              "Nasser Tag an der Elbe ☔", "Der Schirm geht heute mit ☔", "Regen, Regen, Regen ☔", "Heute ist Pfützenwetter ☔",
              "Wasser von oben, Hamburg ist's gewohnt ☔"],
    "Schneeregen": ["Schneeregen in Hamburg 🌨️", "Matschwetter lässt grüßen 🌨️", "Zwischen Regen und Schnee 🌨️", "Heute weder noch, sondern beides 🌨️",
                    "Nasskalter Mix von oben 🌨️", "Schneeregen zum Tagesstart 🌨️"],
    "Schnee": ["Schnee in Hamburg ❄️", "Weiß wird's heute ❄️", "Flocken über der Hansestadt ❄️", "Winterzauber an der Elbe ❄️",
               "Heute fällt Schnee ❄️", "Hamburg im Schneekleid ❄️", "Schneetag: Mütze auf ❄️"],
    "Gewitter": ["Gewitter möglich ⛈️", "Heute kann's krachen ⛈️", "Gewitterlage über Hamburg ⛈️", "Donner im Anmarsch ⛈️",
                 "Blitz und Donner sind heute im Programm ⛈️", "Unruhiger Himmel über der Stadt ⛈️"],
    "Nebel": ["Nebliger Tag 🌫️", "Hamburg im Nebel 🌫️", "Sicht auf Sparflamme 🌫️", "Der Hafen verschwindet im Grau 🌫️",
              "Heute alles ein bisschen verschwommen 🌫️", "Nebelsuppe über der Elbe 🌫️"],
    "Mond": ["Klare Nacht 🌙", "Sternenhimmel über Hamburg 🌙", "Eine klare Nacht liegt vor uns 🌙"],
}

KOPF["Sonne"] += ["Heute scheint's richtig ☀️", "Licht an über Hamburg ☀️", "Ein Tag zum Blinzeln ☀️", "Die Stadt glänzt heute ☀️",
                  "Helle Aussichten für Hamburg ☀️", "Sonnenstrahlen auf den Dächern ☀️", "So darf's gern bleiben ☀️"]
KOPF["Sonne_Wolke"] += ["Wolken ziehen, die Sonne bleibt dran ⛅", "Heiter bis wolkig, wie bestellt ⛅", "Ein Himmel mit zwei Gesichtern ⛅",
                        "Mal Licht, mal Schatten über Hamburg ⛅", "Heute lohnt sich ein Blick nach oben ⛅", "Sonnenfenster zwischen den Wolken ⛅",
                        "Aprilwetter, auch wenn es nicht April ist ⛅"]
KOPF["Wolke"] += ["Heute hängt der Himmel durch ☁️", "Ein Tag unter der Wolkendecke ☁️", "Hamburg im Grau-Modus ☁️", "Die Wolken haben heute das Sagen ☁️",
                  "Kein Sonnenbrillen-Tag ☁️", "Himmel in Betongrau ☁️", "Trocken, aber trüb ☁️"]
KOPF["Regen"] += ["Der Regen ist wieder da ☔", "Heute ist Gummistiefel-Wetter ☔", "Hamburg badet im Regen ☔", "Nass, nässer, Hamburg ☔",
                  "Heute regnet's, wir bleiben gelassen ☔", "Ein Tag zum Reinkuscheln, draußen regnet's ☔", "Pfützen-Alarm in der Stadt ☔"]
KOPF["Schnee"] += ["Heute rieselt's ❄️", "Weiße Flocken über Hamburg ❄️", "Schneewetter, Schlitten raus ❄️"]
KOPF["Gewitter"] += ["Heute grollt's ⛈️", "Gewitterwolken über Hamburg ⛈️", "Aufgepasst: Gewitter im Spiel ⛈️"]
KOPF["Nebel"] += ["Heute ist alles weich gezeichnet 🌫️", "Nebel hüllt die Stadt ein 🌫️", "Hamburg im Dunst 🌫️"]
KOPF["Schneeregen"] += ["Es regnet und schneit gleichzeitig 🌨️", "Matsch-Alarm in Hamburg 🌨️"]

UMLAND = {
    "Sonne": ["Viel Sonne im ganzen Raum Hamburg.", "Im ganzen Umland scheint die Sonne.", "Von Harburg bis Norderstedt: freundlich und hell.",
              "Auch im Umland bleibt es sonnig.", "Der Himmel zeigt sich im ganzen Raum Hamburg von seiner besten Seite.",
              "Sonne, wohin man schaut, auch außerhalb der Stadt."],
    "Sonne_Wolke": ["Ein Mix aus Sonne und Wolken im ganzen Raum.", "Im Umland sieht es ähnlich aus: wechselhaft, aber freundlich.",
                    "Zwischen den Wolken schauen immer wieder Sonnenstrahlen durch.", "Überall im Raum Hamburg dasselbe Spiel aus Hell und Wolkig.",
                    "Die Wolken ziehen durch, die Sonne bleibt dran."],
    "Wolke": ["Es bleibt meist grau und bewölkt.", "Im ganzen Raum Hamburg hängen die Wolken tief.", "Auch im Umland bleibt der Himmel zu.",
              "Von Wedel bis Ahrensburg: Wolken, Wolken, Wolken.", "Viel Grau am Himmel, aber trocken.", "Die Sonne lässt sich heute nicht blicken."],
    "Regen": ["Es regnet im ganzen Raum Hamburg, nimm den Schirm mit.", "Auch im Umland ist es nass, der Schirm gehört heute dazu.",
              "Von der Elbe bis ins Umland: Regen.", "Regenjacke an, dann ist alles halb so wild.", "Immer wieder Schauer, im ganzen Raum Hamburg.",
              "Nass von oben, überall, aber wir sind ja Hamburger."],
    "Schneeregen": ["Es gibt Schneeregen, Vorsicht auf glatten Wegen.", "Nass, kalt und rutschig: im ganzen Raum Hamburg.",
                    "Schneeregen im Umland, plant etwas mehr Zeit ein.", "Wetterfeste Schuhe sind heute die beste Wahl."],
    "Schnee": ["Es schneit, Vorsicht auf glatten Wegen.", "Im ganzen Raum Hamburg fallen Flocken.", "Schnee im Umland: Mütze auf, Schal um.",
               "Alles wird weiß, plant mehr Zeit für den Weg ein.", "Warm anziehen und langsam fahren."],
    "Gewitter": ["Gewittergefahr, bleib im Zweifel drinnen.", "Im Umland kann es kräftig krachen, Vorsicht draußen.",
                 "Gewitter und Schauer sind möglich, hab die Warn-Apps im Blick.", "Wenn es donnert: lieber ein Dach über dem Kopf."],
    "Nebel": ["Es ist neblig, fahr vorsichtig.", "Im ganzen Raum Hamburg ist die Sicht eingeschränkt.", "Nebel im Umland, Licht an und Abstand halten.",
              "Die Sicht ist schlecht, nimm dir Zeit."],
    "Mond": ["Der Himmel ist klar.", "Im ganzen Raum Hamburg ist es klar.", "Beste Sicht für alle, die nach oben schauen."],
}

ERÖFFNUNG = [
    "{wt}, {d}. {monat}: In Hamburg {tmin} bis {tmax}.",
    "Moin Hamburg! Heute, {wt}, zwischen {tmin} und {tmax}.",
    "{d}. {monat}, {wt}: Tief {tmin}, Hoch {tmax}.",
    "Das Thermometer zeigt heute {tmin} bis {tmax} ({wt}, {d}. {monat}).",
    "Hamburg heute: zwischen {tmin} und {tmax}.",
    "{wt}, {d}. {monat} – die Hamburger Werte: {tmin} bis {tmax}.",
    "Zahlen zum Tag ({wt}, {d}. {monat}): {tmin} bis {tmax} in Hamburg.",
    "Moin! {wt} bringt {tmin} bis {tmax} mit.",
]

TEMP = {   # nach Hoechstwert
    "frost": ["Dauerfrost, dicke Jacke Pflicht.", "Es bleibt den ganzen Tag unter null.", "Eiskalt, Handschuhe nicht vergessen.", "Der Frost bleibt, auch am Nachmittag."],
    "kalt": ["Kalt, aber machbar mit Mütze.", "Schal und Mütze sind heute gute Begleiter.", "Frisch bis kalt, zieh dich warm an.", "Heute eher Winterjacke als Übergangsjacke."],
    "kuehl": ["Kühl, die Jacke bleibt an.", "Frisch draußen, drinnen wird's gemütlich.", "Ein Tag für Pullover und Tee.", "Nicht kalt, aber auch nicht warm: Zwiebellook hilft."],
    "mild": ["Mild für die Jahreszeit.", "Angenehm mild, die Jacke darf offen bleiben.", "Gut auszuhalten draußen.", "Weder Hitze noch Frost, einfach angenehm."],
    "warm": ["Warm und angenehm.", "T-Shirt-Wetter rückt näher.", "Ein warmer Tag, genieß die Zeit draußen.", "Draußen sitzen geht heute gut."],
    "heiss": ["Heiß, trink genug Wasser.", "Sommerhitze: Schatten und Eis sind heute gefragt.", "Richtig warm, die Elbe ruft.", "Heiß heute, denk an Sonnenschutz."],
}

SPANNE = ["Zwischen Morgen und Nachmittag liegen {s} Grad Unterschied.", "Der Tag legt {s} Grad zu, Zwiebellook empfohlen.",
          "Morgens deutlich kälter als nachmittags ({s} Grad Spanne).", "{s} Grad Unterschied im Tagesverlauf: lieber Schichten anziehen."]

WIND = {
    "stark": ["Dazu weht kräftiger Wind (Ø {w} km/h), Hut festhalten.", "Der Wind legt zu: im Schnitt {w} km/h.", "Windig heute, Ø {w} km/h, Frisur ade."],
    "frisch": ["Dazu weht ein frischer Wind mit Ø {w} km/h.", "Ein frischer Wind (Ø {w} km/h) gehört zu Hamburg dazu.", "Der Wind bleibt spürbar: Ø {w} km/h."],
}

REGEN_HOCH = ["Die Regenwahrscheinlichkeit liegt bei bis zu {r} %.", "Bis zu {r} % Regenrisiko, der Schirm schadet nicht.",
              "Mit bis zu {r} % Niederschlagsrisiko im Tagesverlauf.", "Das Regenrisiko steigt auf bis zu {r} %, plan etwas Puffer ein."]
REGEN_NIEDRIG = ["Trocken bleibt es auch.", "Das Regenrisiko liegt nur bei {r} %.", "Mit nur {r} % Regenrisiko kannst du den Schirm daheim lassen.",
                 "Wenig Niederschlag zu erwarten ({r} %)."]

SONNE_ZEIT = ["Sonnenaufgang {auf}, Sonnenuntergang {unter}.", "Die Sonne geht um {auf} auf und um {unter} unter.", "Hell ist es von {auf} bis {unter} Uhr.",
              "Licht von {auf} bis {unter}."]
SONNE_FRUEH_DUNKEL = ["Um {unter} ist die Sonne schon weg.", "Früh dunkel: Sonnenuntergang schon um {unter}.", "Nur bis {unter} Uhr hell, nutz das Tageslicht."]
SONNE_SPAET = ["Bis {unter} Uhr bleibt es hell, lange Abende sind drin.", "Sonnenuntergang erst um {unter}: Feierabendrunde inklusive."]

WOCHENTAG = {
    0: ["Montag, ihr schafft das.", "Der Wochenstart steht an, Kaffee hilft."],
    4: ["Freitag, das Wochenende ist in Sicht!", "Fast geschafft, es ist Freitag."],
    5: ["Samstag: Zeit für den Wochenmarkt oder die Couch.", "Endlich Wochenende!"],
    6: ["Sonntag: Brunch, Spaziergang oder Sofa, du hast die Wahl.", "Ein Sonntag zum Durchatmen."],
}

MILDESTE = ["Am mildesten: {ort} mit {t}.", "Die Wärmste im Raum: {ort} mit {t}.", "Am wärmsten wird's in {ort}: {t}.", "Spitzenreiter bei der Wärme: {ort} mit {t}."]

FEST = {
    "Silvester": ["Heute ist Silvester: einen guten Rutsch!", "Silvester: Feuerwerk ja, Regenschirm nein?"],
    "Neujahr": ["Frohes neues Jahr, Hamburg!", "Neujahr: ein frischer Start."],
    "Nikolaus": ["Heute ist Nikolaus, sind die Stiefel gefüllt?", "Nikolaustag: Mandarine, Nuss und Lebkuchen."],
    "Heiligabend": ["Heiligabend: schöne Feiertage!", "Heute ist Heiligabend, frohes Fest!"],
    "1. Weihnachtstag": ["Frohe Weihnachten an alle!"], "2. Weihnachtstag": ["Zweiter Weihnachtstag: gemütlich bleiben."],
    "Valentinstag": ["Valentinstag: Zeit für einen kleinen Spaziergang zu zweit.", "Heute ist Valentinstag."],
    "Muttertag": ["Muttertag: ruf an oder komm vorbei!", "Heute ist Muttertag, Blumen nicht vergessen."],
    "Ostersonntag": ["Frohe Ostern, Hamburg!"], "Ostermontag": ["Ostermontag: gemütlich ausklingen lassen."],
    "Tag der Arbeit": ["Heute ist Tag der Arbeit, genieß den freien Tag."], "Tag der Einheit": ["Heute ist der Tag der Deutschen Einheit."],
    "Frühlingsanfang": ["Heute beginnt der Frühling!"], "Sommeranfang": ["Heute beginnt der Sommer!"],
    "Herbstanfang": ["Heute beginnt der Herbst."], "Winteranfang": ["Heute beginnt der Winter."],
    "Erntedank": ["Heute ist Erntedank."], "Laternelaufen": ["Heute ist Laternelaufen."], "1. April": ["Heute ist der 1. April, trau nicht jeder Meldung."],
    "Tag des Kaffees": ["Heute ist der Tag des Kaffees: eine Tasse geht immer."],
    "Sommerzeit": ["Heute beginnt die Sommerzeit: Uhren eine Stunde vor!"], "Winterzeit": ["Heute endet die Sommerzeit: Uhren eine Stunde zurück!"],
}
FEST_ALLGEMEIN = ["Heute ist {fest}.", "Heute im Kalender: {fest}."]

CTA = [
    "Wie ist das Wetter bei euch im Viertel? 👇", "Speichern für später 📌", "Schick das jemandem, der morgens den Schirm vergisst ☂️",
    "Welches Wetter wünscht ihr euch morgen? 👇", "Folgt für den täglichen Hamburger Wetter-Blick 🔔", "Wer ist heute draußen unterwegs? 👇",
    "Teilen, wenn du heute noch rausgehst 🧥", "Wie war dein Weg zur Arbeit? 👇", "Tag eine Person, die bei jedem Wetter rausgeht 🚶",
    "Euer Tipp für das Wetter heute? 👇", "Täglich neu, jeden Morgen um dieselbe Zeit ⏰", "Moin und einen guten Tag euch allen!",
]

CTA_WETTER = {
    "Sonne": ["Wo genießt du heute die Sonne? 👇", "Welcher Platz in Hamburg ist bei Sonne dein liebster? 👇", "Wie war dein Weg zur Arbeit? Sonnenbrille dabei? 👇",
              "Draußen Mittag essen oder Spaziergang an der Alster? 👇"],
    "Sonne_Wolke": ["Sonne oder Wolken: Was bekommt ihr gerade bei euch ab? 👇", "Wie war dein Weg zur Arbeit? Jacke an oder aus? 👇",
                    "Zwiebellook oder nur Jacke? Verrate es uns 👇"],
    "Wolke": ["Wie war dein Weg zur Arbeit? 👇", "Wie hältst du dich bei Grau bei Laune? 👇", "Was ist euer Rezept gegen Wolkentage? 👇",
              "Kaffee, Tee oder Kakao bei Grau? 👇"],
    "Regen": ["Wie war dein Weg zur Arbeit? Schirm oder Kapuze? 👇", "Schirm oder Regenjacke: Wer ist dabei? 👇", "Wie nass seid ihr heute angekommen? 👇",
              "Was machst du bei Regen am liebsten? 👇"],
    "Schneeregen": ["Wie war dein Weg zur Arbeit? Rutschig? 👇", "Matsch oder Mütze: Wie kommt ihr durch den Tag? 👇"],
    "Schnee": ["Wie war dein Weg zur Arbeit im Schnee? 👇", "Schneemann oder Schlitten: Was baut ihr heute? 👇", "Zeigt uns euren Schnee! 👇"],
    "Gewitter": ["Habt ihr es trocken zur Arbeit geschafft? 👇", "Wie war dein Weg zur Arbeit? Alles heil geblieben? 👇",
                 "Habt ihr Blitz und Donner gesehen? 👇"],
    "Nebel": ["Wie war dein Weg zur Arbeit im Nebel? 👇", "Wie weit konntet ihr heute sehen? 👇", "Fahrt vorsichtig, wie sieht es bei euch aus? 👇"],
    "Mond": ["Wie sieht der Himmel bei euch aus? 👇", "Sterne schon gesehen? 👇"],
}

CTA_WETTER["Sonne"] += ["Habt ihr heute Pause draußen gemacht? 👇"]
CTA_WETTER["Sonne_Wolke"] += ["Wie war dein Weg zur Arbeit? Eher hell oder wolkig? 👇", "Wann habt ihr heute die Sonne gesehen? 👇"]
CTA_WETTER["Wolke"] += ["Habt ihr heute trotz Grau etwas Schönes entdeckt? 👇"]
CTA_WETTER["Regen"] += ["Wie war dein Weg zur Arbeit? Trocken geblieben? 👇"]
CTA_WETTER["Schneeregen"] += ["Wie war dein Weg zur Arbeit? Pfützen ausgewichen? 👇", "Was hilft euch gegen Nasskalt: Tee oder Decke? 👇",
                             "Gummistiefel oder Winterschuhe: Was habt ihr an? 👇"]
CTA_WETTER["Schnee"] += ["Seid ihr heute schon durch den Schnee gestapft? 👇", "Wer hat schon Schneeflocken gefangen? 👇"]
CTA_WETTER["Gewitter"] += ["Wo hat euch das Gewitter erwischt? 👇", "Seid ihr bei Gewitter lieber drinnen geblieben? 👇"]
CTA_WETTER["Nebel"] += ["Wie war dein Weg zur Arbeit? Licht an gehabt? 👇", "Wo ist der Nebel bei euch am dichtesten? 👇"]
CTA_WETTER["Mond"] += ["Wie war dein Abend, Mond oder Sterne gesehen? 👇", "Was macht ihr bei klarem Himmel noch draußen? 👇",
                       "Wer ist noch wach und schaut nach oben? 👇"]

HASHTAGS_BASIS = ["#hamburg", "#hamburgwetter", "#wetter", "#wetterheute"]
HASHTAGS_POOL = ["#moin", "#hamburgliebe", "#norddeutschland", "#hansestadt", "#hamburgcity", "#elbe", "#hafencity", "#nordlicht",
                 "#wetterbericht", "#instahamburg", "#hamburgmeineperle", "#alster"]
HASHTAGS_WETTER = {"Sonne": ["#sonnenschein"], "Sonne_Wolke": ["#wolken"], "Wolke": ["#wolken"], "Regen": ["#regen", "#schietwetter"],
                   "Schneeregen": ["#schneeregen"], "Schnee": ["#schnee", "#winter"], "Gewitter": ["#gewitter"], "Nebel": ["#nebel"], "Mond": ["#nacht"]}
HASHTAGS_FEST = {"Silvester": ["#silvester"], "Neujahr": ["#neujahr"], "Nikolaus": ["#nikolaus"], "Heiligabend": ["#weihnachten"],
                 "1. Weihnachtstag": ["#weihnachten"], "2. Weihnachtstag": ["#weihnachten"], "Valentinstag": ["#valentinstag"],
                 "Muttertag": ["#muttertag"], "Ostersonntag": ["#ostern"], "Ostermontag": ["#ostern"], "Tag der Arbeit": ["#1mai"],
                 "Tag der Einheit": ["#tagderdeutscheneinheit"], "Frühlingsanfang": ["#frühling"], "Sommeranfang": ["#sommer"],
                 "Herbstanfang": ["#herbst"], "Winteranfang": ["#winter"], "Erntedank": ["#erntedank"], "1. April": ["#aprilscherz"],
                 "Tag des Kaffees": ["#kaffee"]}


def _band(tmax):
    return ("frost" if tmax < 0 else "kalt" if tmax < 5 else "kuehl" if tmax < 12 else "mild" if tmax < 19 else "warm" if tmax < 26 else "heiss")


def baue(sym, tmin, tmax, tmin_txt, tmax_txt, wind, regen, warm_ort, warm_txt, kalt_ort, wochentag, tag, monat, tagnummer, fest, auf, unter):
    """Gibt den Caption-Text zurueck. wochentag: 0 = Montag. warm_ort/kalt_ort: None, wenn kein nennenswerter Unterschied."""
    z = random.Random(f"caption-{tagnummer}")   # Text-Seed streut gut, auch an Folgetagen
    wt = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"][wochentag]
    zeilen = [z.choice(KOPF.get(sym, ["Das Wetter heute"]))]
    zeilen.append(z.choice(ERÖFFNUNG).format(wt=wt, d=tag, monat=monat, tmin=tmin_txt, tmax=tmax_txt) + " " + z.choice(UMLAND.get(sym, [""])))

    extras = [z.choice(TEMP[_band(tmax)])]
    if tmax - tmin >= 9:
        extras.append(z.choice(SPANNE).format(s=int(round(tmax - tmin))))
    if wind >= 38:
        extras.append(z.choice(WIND["stark"]).format(w=int(round(wind))))
    elif wind >= 24:
        extras.append(z.choice(WIND["frisch"]).format(w=int(round(wind))))
    if sym not in ("Regen", "Schneeregen", "Schnee", "Gewitter") and regen >= 65:
        extras.append(z.choice(REGEN_HOCH).format(r=int(round(regen))))
    elif sym in ("Sonne", "Sonne_Wolke", "Wolke") and regen <= 10:
        extras.append(z.choice(REGEN_NIEDRIG).format(r=int(round(regen))))
    if warm_ort:
        extras.append(z.choice(MILDESTE).format(ort=warm_ort.capitalize(), t=warm_txt))
    if wochentag in WOCHENTAG and z.random() < 0.5:
        extras.append(z.choice(WOCHENTAG[wochentag]))
    if z.random() < 0.5:
        h = int(unter[:2])
        extras.append(z.choice(SONNE_FRUEH_DUNKEL if h < 17 else SONNE_SPAET if h >= 21 else SONNE_ZEIT).format(auf=auf, unter=unter))
    z.shuffle(extras)
    gewaehlt = extras[:z.choice([2, 3])]
    if fest:
        gewaehlt.insert(0, z.choice(FEST.get(fest, FEST_ALLGEMEIN)).format(fest=fest))
    zeilen += gewaehlt
    zeilen += ["", z.choice(CTA_WETTER.get(sym, CTA)), "", "Tief / Hoch in °C", "Quelle: Deutscher Wetterdienst (DWD)", ""]
    tags = HASHTAGS_BASIS + z.sample(HASHTAGS_POOL, 3) + HASHTAGS_WETTER.get(sym, [])[:2] + HASHTAGS_FEST.get(fest, [])
    zeilen.append(" ".join(dict.fromkeys(tags)))
    return "\n".join(zeilen)
