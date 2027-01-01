# 0.7.0 · Heizverbrauch bei vergleichbarem Wetter

Entwurf für die [Roadmap](../../../ROADMAP.md). [Produkt](../../../PRODUCT.md) und [Designsystem](../../../DESIGN.md) gelten für die getrennt umgesetzte Darstellung. Alle folgenden Grenzen für Abrufe und Vergleiche sind Produktentscheidungen.

## Nutzerbedarf und Abnahme

1. **Station wählen.** Als Bewohner möchte ich eine Wetterstation in meiner Nähe auswählen, damit ich selbst entscheide, welche Region zum Vergleich passt. Wetter ist anfangs aus. Die Stationssuche braucht eine bewusste Aktion. Sie zeigt Name und Kennung, wählt nichts vor und lässt sich erneut ausführen. Erst die Wahl startet automatische Monatsabrufe. Abschalten verwirft Auswahl und Wetterdaten.
2. **Heizbedarf vergleichen.** Als Bewohner möchte ich erkennen, ob ein kalter Winter den Mehrverbrauch erklären könnte. Messung und Schätzung stehen getrennt mit Einheit, Bezugszeitraum und Richtung der Umrechnung. Verglichen werden identische Monatsnummern aus zwei Jahren. Anzahl und Namen der verwendeten Monate sind erkennbar. Ausgelassene Monate werden begründet. Der Vergleich ändert weder Messungen noch Kosten, Prognosen oder Sensorwerte.
3. **Ergebnisse einordnen.** Als Bewohner möchte ich eine Abweichung prüfen können. Die App nennt Station, Datenstand, Quelle, Lizenz, Berechnung und Aussagegrenzen. Ein Ausfall lässt den Verbrauch lesbar und die letzte verwertbare Wetterreihe derselben Station erhalten. Bei einem Stationswechsel erscheinen keine Daten der alten Station. Der Vergleich macht keine Aussagen über garantierte Einsparungen.

## Datenwahl und Stichprobe am 1. Januar 2027

Empfohlen sind die [Monatsdateien des DWD Climate Data Center](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/). Eine Datei enthält die Daten aller verfügbaren Stationen. Eine Anfrage übermittelt dem DWD die IP-Adresse des Anschlusses und den Dateimonat. Die Wahl der Station bleibt lokal. Monatliche Gradtage nach VDI 3807 summieren für Tage mit Außentagesmittel unter 15 °C jeweils die Differenz zu 20 °C in Kelvin mal Tag (K·d). Laut [Datensatzbeschreibung](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/BESCHREIBUNG_derivgermany_techn_monthly_heating_degreedays_hdd_3807_recent_de.pdf) setzt die Berechnung vollständige Tagesmittel voraus. Die Qualitätsprüfung der Reihe `recent` kann noch laufen.

Die Beschreibung nennt Januar 2019 als Beginn. Das Verzeichnis listete Januar 2018 bis November 2026. Veröffentlichungen erfolgten häufig erst einige Tage nach Monatsende. Ein API-Vertrag zur Verfügbarkeit wird nicht vorausgesetzt. Die direkt geladenen Dateien für [Januar 2025](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/gradtage_202501.csv), [Juli 2025](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/gradtage_202507.csv), [Januar 2026](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/gradtage_202601.csv) und [November 2026](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/gradtage_202611.csv) enthielten jeweils 482 bis 486 Stationszeilen. Berlin-Tempelhof (00433) meldete in dieser Reihenfolge 524,7, 0,0, 671,6 und 484,8 K·d. Die Abdeckung variiert.

[Tagessummen](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/daily/heating_degreedays/hdd_3807/recent/) erlauben tagesgenaue Teilzeiträume, benötigen größere Dateien und eine eigene Vollständigkeitsprüfung. BRUNATA liefert ganze Monate. Tagesmittel der Lufttemperatur wären für andere Heizgrenzen sinnvoll. Die verfügbare Monatsreihe vermeidet eine zusätzliche eigene Klimaberechnung. Ein zehnjähriger Mittelwert in derselben Datei beantwortet eine andere Frage als der direkte Vergleich zweier gewählter Jahre.

Gemäß [Nutzungsbedingungen](https://opendata.dwd.de/climate_environment/CDC/Nutzungsbedingungen_German.pdf) Quelle und [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) verlinken. Beispiel für den sichtbaren Nachweis mit tatsächlichem Abrufdatum und verlinktem Datensatz im jeweiligen Produktkontext

> Deutscher Wetterdienst (DWD), Climate Data Center · Monatliche Gradtage nach VDI 3807, 20/15 °C · vorläufige Daten · zuletzt abgerufen am … · CC BY 4.0 · Stationsauswahl und Verbrauchsvergleich durch BRUNATA Connect.

## Vertrag und Ablauf

`brunata_connect/app/weather.py` kapselt den DWD-Zugriff. Die Integration erzeugt einmal `Weather(db)` mit dem bestehenden Store. `today` ist das lokale Kalenderdatum der App. Die Stationsauswahl erfolgt über eine geschützte Ingress-Aktion. Wetter erhält eine eigene HTTP-Sitzung ohne Portal-Cookies, Anmeldedaten, standortbezogene Anfragen oder Weiterleitungen. Nur HTTPS an den festen DWD-Pfad oben, Dateiname `gradtage_YYYYMM.csv` aus einem gültigen Kalenderdatum. Pro Antwort maximal 128 KiB und acht Sekunden. Keine Rohantworten oder Stationsnamen in Fehlerprotokollen.

- `await stations(today)` lädt auf ausdrückliche Anfrage die Datei des Vormonats. Bei 404 folgt der Monat davor. Rückgabe ist eine nach Namen geordnete Liste aus Objekten mit `id` und `name`. Nur im Arbeitsspeicher zur Auswahl vorhalten. Bei Ausfall `WeatherUnavailable` für eine neutrale 503-Antwort.
- `select(station_id, today)` akzeptiert fünfstellige Kennungen als Text ausschließlich aus der geladenen Liste. Unbekannte oder manipulierte Werte lösen `ValueError` ohne Zustandsänderung aus. Ein Wechsel verwirft den bisherigen Cache und startet das Nachladen. `None` deaktiviert den Dienst und entfernt die Daten. Eine laufende Anfrage darf nach Wechsel, Deaktivierung und Reset keine alten Ergebnisse schreiben.
- `refresh(today, *, force=False)` startet synchron höchstens einen Hintergrundauftrag. Der Timer darf regelmäßig aufrufen. Nur abgeschlossene Ist-Monate der letzten 60 Kalendermonate bis einschließlich Vormonat ab Januar 2018, jüngste zuerst. Keine Abrufe bei ausstehender Kalenderreparatur oder fehlender Wahl. Sequenziell laden. Fehlende Monate nach 24 Stunden erneut prüfen, gültige nach 30 Tagen. Erster Transportfehler beendet den Lauf. 404 oder fehlende Station betrifft nur den jeweiligen Monat. Explizites `force=True` darf vorzeitig aktualisieren. Wiederanlauf berücksichtigt gespeicherte Fristen. Portal-Wiederholungen bleiben unabhängig.
- `status()` liest lokal ohne Netz. `None` bedeutet aus. `pending` gilt während des Ladens, `ok` bei vollständiger Abdeckung, `partial` bei Lücken oder fehlgeschlagener Aktualisierung mit nutzbarem Bestand, `unavailable` ohne nutzbare Werte. `updated_at` ist der letzte erfolgreiche Datenabruf als UTC-Zeitpunkt, sonst null. Ein fehlender Monat hat keinen Schlüssel. Die Berechnung verwendet ausschließlich vorhandene Werte. Ein Fehler verschiebt keinen erfolgreichen Zeitstempel.
- `await stop()` beendet laufende Arbeit und verwirft die Auswahlliste vor Reset und beim Herunterfahren. Die Generation wird vor dem Abbruch ungültig. Persistente Daten liegen in SQLite unter `meta`, bleiben bei regulärem Neustart erhalten und verschwinden beim vollständigen Reset.

Beispiel für das additive Feld neben `monthly_kwh` in der App, mit exemplarischem Zeitstempel. Die Karte darf eine Projektion ohne Stationskennung und Namen erhalten. Die Stationsliste bleibt in Ingress.

```json
{
  "weather": {
    "source": "DWD CDC",
    "station_id": "00433",
    "station_name": "BERLIN-TEMPELHOF",
    "method": "VDI 3807 20/15",
    "updated_at": "2027-01-01T10:00:00+00:00",
    "status": "ok",
    "monthly_degree_days": {"2025-01": 524.7, "2025-07": 0.0, "2026-01": 671.6}
  }
}
```

Die Stichproben waren ASCII-Text mit vier Kommentarzeilen. Spalten anhand der mit `#ID` beginnenden Kopfzeile prüfen, am Semikolon trennen und Leerzeichen entfernen. Nur eindeutige Station, angeforderter Monat, korrekte Kalendertagszahl, plausible Heiztage und endliche nichtnegative Monatsgradtage sind verwertbar. Die letzte Spalte enthält einen gleitenden Mittelwert. Dort ist auch `-999.9` zulässig und ohne Bedeutung für die Monatsgradtage. Geografische Spalten verwerfen.

## Lokale Auswertung und Grenzen

Das gemeinsame Dashboard-Modul rechnet Jahr A auf das Wetter von Vergleichsjahr B um. Für jedes verwendete Monatspaar müssen beide abgeschlossenen Heizungsmessungen einschließlich möglicher Nullen und beide vollständigen Wetterwerte derselben Station vorliegen. Liegt einer der Wetterwerte unter 100 K·d, kann ein kleiner Nenner den Vergleich stark verzerren. Diese konservative Schwelle der App ist keine DWD-Vorgabe. Mildes Wetter, fehlendes Wetter und fehlende Messung getrennt kennzeichnen.

Für jedes Paar gilt `Schätzung A = Messung A × Gradtage B / Gradtage A`. Messung A, Schätzung A und Messung B jeweils über genau dieselbe Teilmenge summieren und erst für die Anzeige runden. Abweichung in kWh ist die jeweilige Summe A abzüglich Summe B. Prozentangaben beziehen sich auf B und entfallen bei B = 0. Keine Paare bedeuten keine Summe. Die bestehende ungefilterte Messübersicht bleibt eigenständig.

Bei mehreren Paaren etwa „In drei vergleichbaren Monaten lag dein Verbrauch auf das Wetter von 2025 umgerechnet 8 % niedriger.“ Bei einem Paar nur den Monat nennen. Bei Mehrverbrauch kann ein Hinweis zum Prüfen von Heizzeiten, Raumtemperatur und Belegung folgen. Ein geringerer Messwert bei höherem bereinigten Wert erlaubt keine Einsparbehauptung. Das Modell nimmt proportionalen Heizbedarf an. Sonnenlicht, Wind, Lage der Wohnung, Stationswechsel des DWD und Heizverhalten können die Aussage verzerren. Keine Berechnung von Geldersparnissen oder Effizienznachweisen.

## Prüfszenarien

Alle automatischen Tests verwenden synthetische Antworten und eine kontrollierte Uhr. Die ersten fünf Fälle betreffen Backend und Integration, die übrigen das gemeinsame Dashboard.

| Rolle und Ausgangslage | Handlung | Erwartetes Ergebnis |
| --- | --- | --- |
| Bewohner, Wetter aus | Status und Timer aufrufen, dann Stationen laden, Vormonat 404 | Vor der Aktion null Requests, danach genau zwei feste Monats-URLs, keine automatische Wahl |
| Bewohner, Liste geladen | Fremde ID senden, dann bekannte ID wählen und erneut laden | Erst unveränderter Bestand, dann nur Ist-Monate im Fenster, keine parallelen Jobs |
| Betreiber, aktive Wahl | Februar mit 28 statt 29 Tagen, doppelter ID, falschem Monat, ungültiger Zahl oder unbekanntem Format liefern | Kein erfundener Wert, korrekte Monate bleiben verfügbar, fehlender Mittelwert allein schadet nicht |
| Betreiber, Cache gefüllt | Timeout simulieren, neustarten, Timer nach 23 und 24 Stunden auslösen | Bestand und Datenstand bleiben erkennbar, begrenzte Wiederholung, keine Portalfehler |
| Bewohner, Abruf läuft | Station wechseln, ausschalten oder zurücksetzen, alte Antwort verspätet ausliefern | Keine Übernahme aus der alten Generation, nach Reset keine Reaktivierung |
| Bewohner, Januar A 600 kWh bei 600 K·d, B 500 kWh bei 400 K·d | Jahre vergleichen | Gemessen +20 %, geschätzt 400 kWh und −20 %, Bezug auf Wetter B eindeutig |
| Bewohner, B hat 0 kWh oder A hat 0 kWh | Vergleich mit hinreichend kalten Monaten öffnen | Bei B = 0 absolute Differenz ohne Prozent, bei A = 0 und B positiv −100 % |
| Bewohner, Wetter 0, 99,9, 100 K·d oder fehlend | Paar mit jeweils 300 K·d im anderen Jahr vergleichen | Nur 100 wird verwendet, milde Werte und Lücken getrennt erklärt |
| Bewohner, offene Monate, Prognosen, Messlücken | Zeitraum mit und ohne verbleibende Paare wählen | Keine Prognose oder offene Messung in der Rechnung, Teilmenge benannt, bei leerer Menge keine Nullsumme |
