# BRUNATA Connect 0.9.1 bis 1.0.0-RC1 · Implementation Plan

> **For agentic workers:** Superpowers mit subagent-driven-development und dispatching-parallel-agents in getrennten Git-Arbeitsverzeichnissen, anschließend gemeinsame Prüfung.

**Goal** — Meldungen, Wiederanlauf, nutzbare Messwerte und verlässliche Monatswechsel aus [Anforderungen und Akzeptanz](../specs/2027-01-01-stabilisierung-design.md) als einen Kandidaten bereitstellen.

**Architecture** — Lokaler HTTPS-Import, SQLite, Home-Assistant-Integration und geteiltes Diagramm. Jeder der vier Arbeitsbereiche beginnt auf 0.9.0. Die Integration führt getestete Änderungen in Versionsreihenfolge zusammen. Der Orchestrator koordiniert den einzigen Überschneidungspunkt in `server.py`.

**Tech Stack** — Python 3.12, aiohttp, Node 26, Home Assistant Core 2026.12.3 unter Python 3.14. Browser nur in separater Prüfungsumgebung.

## Global Constraints

- Kein Produktivzugriff und keine Veröffentlichung. Keine neue Laufzeitabhängigkeit. Zugriff auf Kosten wie auf Monatsverbrauch. Keine automatischen Wiederholungen einer unbestätigten Anmeldung.
- Tests zuerst, kleinster nachgewiesener Eingriff, Prüfung des Verhaltens und der betroffenen Schnittstellen. Jeder Stand hat dieselbe Versionsangabe in Manifest, App-Konfiguration, Laufzeit und Änderungsübersicht.
- Für jeden Stand unter `brunata_connect` mit `python -m unittest discover -s tests -v`, `python - < tests/smoke.py`, `python ../dashboard/build.py --check` und unter `qa` mit `node --test *.test.cjs` prüfen. Danach in der Core-Umgebung `PYTHONPATH=. python tests/ha_upgrade.py <0.9.0>` mit eigenem Konfigurationsordner.

## Review Focus

- Schreibfehler und sofortiges Neuladen nach geschlossener Meldung, keine erneute Zustellung oder unterdrückte Folgemeldung.
- Unbestätigtes Passwort, technischer Fehler, Prozessabbruch und abweichender Passwortentwurf unterscheidbar.
- Positive Kleinstwerte, echte Null, Prognose, Monatsauswahl und Tastaturfokus auf 320 px und bei Vergrößerung.
- Veralteter Wiederholungstermin, verspätete Messung, übersprungene Uhrzeit, Jahreswechsel und Schaltjahr.
- Ersteinrichtung mit RC-Version, Zugriffsschutz, unveränderte Identitäten bei Wiederherstellung und Rücknahme.

### Task 1: Zustellstatus · 0.9.1

- [x] In `brunata_connect/tests/ha_dashboard.py` einen fehlgeschlagenen Schreibversuch mit Schließen und sofortigem Neuladen vor dem nächsten Abruf reproduzieren. Gespeicherte Messwerte und die nächste neue Meldung prüfen. Fehler beim Schreiben und fehlende Bestätigung unterscheiden.
- [x] In `custom_components/brunata_connect/notifications.py` ausstehende Zustellung beim geordneten Beenden nachspeichern, in `__init__.py` den Lebenszyklus anbinden. In `brunata_connect/tests/test_ha_flow.py` oder eigenen Integrationstests den Wiederholungs- und Abmeldepfad abdecken.
- [x] `PYTHONPATH=. python tests/ha_dashboard.py` in Core und die allgemeinen Prüfungen ausführen. Ereignis-ID bleibt anonym und bei Wiederholung gleich.

### Task 2: Wiederanlauf · 0.9.2

- [x] In `brunata_connect/tests/test_interruption.py` und `test_recovery.py` die Wartezeiten, abgebrochene Anmeldung, Passwortentwurf, Wetterausfall, Gesundheit und Stopp prüfen.
- [x] `brunata_connect/app/server.py` auf die bestätigten Fehler begrenzen. Vorprüfung und verifizierte Datensitzung dürfen mit dem verbleibenden Budget fortfahren. Ohne bestätigte Anmeldung pausieren.
- [x] In `brunata_connect/tests/ha_upgrade.py` den gesicherten gemeinsamen Stand aus App und Core in einem zweiten temporären Verzeichnis wiederherstellen und mit neuem Prozess prüfen. Messungen nach dem Sicherungszeitpunkt dürfen nicht mitkommen. `python -m unittest discover -s tests -p test_recovery.py` und den Core-Wechsel mit Wiederherstellung ausführen.

### Task 3: App und Karte · 0.9.3

- [x] App und Karte in beiden Browsern analysieren. Vorbefunde, Entscheidung und Abnahme in `docs/superpowers/specs/2027-01-01-bedienung-093.md` festhalten. DOM-Tests in `qa` vor der Korrektur ausführen.
- [x] `brunata_connect/app/static`, gegebenenfalls `dashboard/card.js` und `dashboard/card.css` sowie `DESIGN.md` prüfen und verbessern. Skala erhalten, die Wirkung bei 0,01 kWh gegenüber 44,72 kWh und den Fokus nach der Aktualisierung prüfen. Karte mit `python dashboard/build.py` erstellen.
- [x] In Chrome und WebKit mit kontrollierten Daten rendern, Git-Prüfungen ausführen. Unabhängige Sichtprüfung nach AGENTS.md mit Rücklauf.

### Task 4: Monatssimulation · 0.9.4

- [x] In `brunata_connect/tests/test_long_term.py` den Wechsel über mehrere Monate und Neustarts mit SQLite, Kalendergrenzen, Ersatzterminen und Korrekturen automatisieren. Fehlende Werte nie zu Null machen.
- [x] `brunata_connect/app/model.py` und die zugehörigen Terminabfragen in `server.py` abstimmen. `scheduled_retry(db, due)` liefert nur die aktive Wiederholung. Eine reine spätere Prognose darf eine tatsächliche Messung nicht verdrängen.
- [x] Mit `python -m unittest discover -s tests -p test_long_term.py` und allen Tests der ersten drei Pakete verifizieren. Kein Portalzugriff.

### Task 5: Zusammenführung · 1.0.0-RC1

- [x] In `qa/versions.test.cjs` und `brunata_connect/tests/test_provision.py` den Kandidaten und abgelehnte Vorabversionen prüfen. `custom_components/brunata_connect/provision.py` auf ausdrücklich passende Vorabversion beschränken. Beide Einrichtungswege mit lokalem Core verifizieren.
- [x] Status und Versionshinweise in `brunata_connect/CHANGELOG.md`, `brunata_connect/DOCS.md`, `README.md`, `ROADMAP.md` und `TESTS.md` synchronisieren. Bestehende Quellen zu 0.9.0 unverändert lassen.
- [x] Vollständige Suite, direkte und schrittweise Updates, Kombinationen von alter und neuer Komponente, Rücknahme, Container, Browser und unabhängige technische sowie visuelle Schlussprüfung. Prüfumfang und Grenzen in `docs/qa/2027-01-01-stabilisierung-rc1.md` veröffentlichungsfertig festhalten. Lokale Archive aus den geprüften Git-Ständen erstellen.
