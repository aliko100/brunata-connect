# BRUNATA Connect 0.6.0 bis 0.9.0 · Implementation Plan

> **For agentic workers:** superpowers:subagent-driven-development und dispatching-parallel-agents mit klar getrennten Dateien verwenden. Der Orchestrator integriert und versioniert die vier Stände.

[Prüfergebnisse und Grenzen der zusammengeführten Version](../../qa/2027-01-01-auswertung-090.md)

**Goal** — Neue Messungen melden, Daten exportieren, Verbrauch nach Wetter einordnen und in App und Karte übersichtlich bedienen.

**Architecture** — Bestehende Ingress-App und lokale, lesende HA-Integration. Die App hält Einstellungen, Ereignisse und Wetterdaten. App und Kartenmodul verwenden dieselbe Vergleichsfunktion.

**Tech Stack** — Python 3.12, aiohttp, SQLite, Home Assistant Core 2026.12.3, Vanilla JS, Node 26 und DOM-Tests.

**Spec** — [Anforderungen, Nutzerrollen und Abnahme](../specs/2027-01-01-auswertung-design.md) samt den drei Fachentwürfen.

## Global Constraints

- Kein Produktivzugriff, kein Push. Nur synthetische Verbrauchswerte. Bestehende Sensoren, Schlüssel, Tarifverlauf, direkte HTTPS-Anmeldung und Ingress-Grenze beibehalten.
- Abgeschlossene Messpaare inklusive echter Null. Keine Prognosen, offenen Monate und Lücken in Ist-Summen. Keine Wertung von fehlenden Daten als Null.
- Oberflächen mit Impeccable im bestehenden Designsystem. Keine externen Browserressourcen. Details und Wetter bleiben freiwillig. Bedienelemente per Touch und Tastatur.
- Alle Pakete beginnen mit einem fehlschlagenden Verhaltenstest. Nach Umsetzung den gezielten Test und die zugehörige Suite erneut ausführen. Die gemeinsame Datei server.py, Smoke-Test, Versionierung, Buildskript und alle Commits gehören dem Orchestrator.

## Review Focus

- Prognose wird Nullmessung, Korrektur oder bloße Wiederholung. Nur die erste Übernahme ist neu.
- Unterschiedliche Berechtigungen. Die HA-Glocke enthält keine Verbrauchs- und Zahlungsdaten, die Karte keine Einzelbeträge oder Stationsdaten.
- Wetterstation während eines HTTP-Abrufs wechseln. Späte Ergebnisse dürfen den Wechsel nicht rückgängig machen.
- Eine Prozentänderung bei Vergleichswert null ist undefiniert. Nur gemeinsame Monate mit ausreichenden Gradtagen bereinigen.
- Mobil, große Schrift oder gesperrter Speicher. Kein Fokusverlust durch Polling, kein ausgeblendetes Eingabefeld als Sprungziel.

### Task 1: Meldungen und Export · 0.6.0

- [x] In `brunata_connect/tests/test_export.py`, `test_notifications.py` und dem lokalen Core-Test `ha_dashboard.py` die Grenzen prüfen. Bei 0 kWh und 4,25 € Grundpreis kostet der Monat 4,25 €. Ohne Zahlungsfreigabe keine Eurospalten. Ohne CSRF 403. Bei 121 Monaten 400. Nach Neustart und Schließen eines Hinweises kein zweites Ereignis.
- [x] In `app/export.py`, `tariff.py` und `server.py` CSV als Ingress-POST `export.csv` mit start/end (YYYY-MM) und booleschem include_costs liefern. Tarifwechsel und Dezimalpräzision übernehmen. 120 Monate inklusive beider Grenzen.
- [x] Ereignisse in `app/notifications.py`, `model.py` und `server.py` beim Speichern der Messmonate und bei Fehlern führen. API-Aktion notifications mit readings/errors unter notifications. Beide standardmäßig false. Getrennte zufällige Ereignis-IDs nur bei ausdrücklich angefordertem, authentifiziertem Geräteabruf. In `custom_components/brunata_connect/{__init__,notifications}.py` neutral mit HA-Glocke und lokaler Duplikatsperre zustellen. Ältere App ohne Ereignisse zulassen.
- [x] Unter `brunata_connect` mit `python -m unittest discover -s tests -v` und in der Core-Umgebung mit `PYTHONPATH=. python tests/ha_dashboard.py` prüfen. Mit dem ersten App-Stand aus Aufgabe 4 lokal als 0.6.0 sichern.

### Task 2: DWD-Daten · 0.7.0

- [x] Gemäß [Stations- und Cachevertrag](../specs/2027-01-01-wetter-070-design.md) in `brunata_connect/tests/test_weather.py` Station, fehlender Monat, 0, defekte Antwort, Fristen, Fehler, Wechsel und Abbruch testen. `python -m unittest discover -s tests -p test_weather.py` im App-Ordner.
- [x] Nur `brunata_connect/app/weather.py` und eigene Tests anlegen. Weather(db) erhält den Store. await stations(today) liefert id und name oder WeatherUnavailable. select(station_id, today) prüft lokal, None löscht. refresh(today, *, force=False) startet nur einen Hintergrundauftrag. status() und await stop() gemäß Entwurf. Tageswert vom Typ datetime.date. Abruf der DWD-Daten ab 2018 für maximal 60 abgeschlossene Monate. Keine externe Abfrage ohne Nutzeraktion.
- [x] Tests offline und vollständige Python-Suite ausführen. Öffentliche Monatsdatei getrennt mit synthetischen Messmonaten gegenprüfen. Für den zweiten App-Stand bereitstellen.

### Task 3: Gemeinsame Auswertung · 0.7.0

- [x] In `qa/analysis.test.cjs` die 600/500-kWh-Rechnung aus der Spezifikation, 0, 99,9 und 100 K·d, Teilmengen und vertauschte Jahre prüfen. Die Moduldatei zusätzlich in `tests/smoke.py` unter dem Sitzungspfad prüfen.
- [x] `brunata_connect/app/static/analysis.js` stellt heatingAnalysis(report, year, priorYear) für numerische und vierstellige Jahresangaben bereit. Ergebnis measured mit months, current, prior, change sowie normalized zusätzlich mit measured und rows. Monat als Zahl 1–12, change in Prozent oder null. Zeile mit month, measured, current, prior, degreeDays, priorDegreeDays. hint ist eine konkrete kurze Prüfung ohne Sparversprechen oder leer.
- [x] In `app/server.py` die Aktionen weather, weather_refresh, geschützte POST-Route weather/stations und Timer, Reset und Shutdown anbinden. In `tests/test_weather_api.py` unerlaubte Abfragen und Ausfall prüfen. In `tests/preview.py` reproduzierbare synthetische Daten für die visuelle Prüfung bereitstellen.
- [x] `node --test qa/analysis.test.cjs`, Python-Suite, Snapshot 0.7.0 mit Aufgaben 2 und 4.

### Task 4: Ingress · 0.6.0, 0.7.0, 0.9.0

- [x] [Befunde und konkrete Nutzerwege](../specs/2027-01-01-app-090-design.md) in eigenen DOM-Tests unter `qa/` abdecken. Helfer `qa/dashboard-helpers.cjs` und App-Tests bei Bedarf anpassen. Test vor jeder Erweiterung ausführen. Keine Änderungen an Karten-, Chart- oder Analysedateien.
- [x] In `brunata_connect/app/static/index.html`, `style.css`, `app.js` und `extras.js` Export und Hinweise aus Aufgabe 1 integrieren. Reihenfolge der Skripte chart.js, extras.js, app.js. Snapshot 0.6.0 sichern.
- [x] Vor app.js zusätzlich analysis.js und weather.js laden. Wahl über weather/stations mit leerem JSON und X-CSRF, Antwort stations mit id/name. Aktionen weather mit station_id oder null und weather_refresh. Vergleich, Datenstand, DWD-Attribution, Grenze und Details gemäß Entwurf. Snapshot 0.7.0 sichern.
- [x] Für 0.9.0 Einstellungen gruppieren, direkte Sprünge, Einrichtung, Sensorübergabe und Fehlerkorrektur vereinfachen. `DESIGN.md` fortführen. `node --test qa/*.test.cjs` und synthetische Browserprüfungen, alle acht Breiten. Keine Nutzerkonten.

### Task 5: Lovelace · 0.8.0

- [x] Gemäß [Kartenkonzept](../specs/2027-01-01-karte-080-design.md) in `qa/card.test.cjs` Alt-Konfiguration, Beschriftungen, Umschaltung, Jahreswechsel, Basis null, fehlende Wetterdaten und Rechteentzug nachweisen.
- [x] `dashboard/card.js` und `dashboard/card.css` um chart_view (months, comparison, weather), show_forecast (true) und show_tips (false) ergänzen. Gemeinsame heatingAnalysis-Funktion, Jahresfelder und HA-Themes nutzen. Sichtbarer Datenbezug für jede Teilmenge. Optionale Werte in report.weather mit source, method, updated_at, status, monthly_degree_days.
- [x] Orchestrator liefert Benutzerschutz in `custom_components/brunata_connect/dashboard.py`, `server.py`, `tests/ha_dashboard.py` und bindet analysis.js in `dashboard/build.py` ein. Karte mit `python dashboard/build.py` erzeugen, `python dashboard/build.py --check` und `node --test qa/card.test.cjs`. Vollständige Suite und visueller Test. Für 0.8.0 sichern.

### Task 6: Zusammenführung und Abnahme · 0.9.0

- [x] App-Version in `brunata_connect/config.yaml` und Integration in `custom_components/brunata_connect/manifest.json` für alle vier Stände synchronisieren. `brunata_connect/CHANGELOG.md` und `DOCS.md`, `PRODUCT.md`, `ROADMAP.md`, `README.md`, `TESTS.md` und CI auf den tatsächlichen Umfang bringen.
- [x] Pro Zwischenstand App-Start, Python-, DOM- und Buildtests. In isoliertem Core `tests/ha_core.py`, `tests/ha_dashboard.py` und `tests/ha_upgrade.py <0.5.1>` direkt und über alle Stände prüfen. Bestehenden umbenannten Sensor, Einstellungen, Preise, Abschläge, Messungen und Schlüssel bewahren.
- [x] Unabhängige technische und visuelle Prüfung nach AGENTS.md mit Rücklauf. Acht Breiten, Systemfarben, 200 % Grundschrift, Zoom, Browser-Engines, Touch und echte HA-Einbettung. Nachweise und Grenzen in `docs/qa/` dokumentieren, `git diff --check` und wiederholbarer lokaler Git-Stand.
