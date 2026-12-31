# BRUNATA Connect Verbrauch und Kosten – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Ziel** Eine bedienbare, fachlich belastbare Ingress-Übersicht samt Ersteinrichtung und Kosten.

**Architektur** Der Server stellt der App zusätzliche Daten bereit. Das Frontend bleibt statisch, die Diagrammkomponente hat eine abgegrenzte Schnittstelle. Getrennte Dateiverantwortung erlaubt paralleles Arbeiten. Der Orchestrator integriert und prüft die Ergebnisse im lokalen Worktree.

**Technik** Python 3.12, aiohttp, SQLite, Decimal, HTML, CSS, JavaScript, unittest und Playwright.

**Spezifikation** [Verbrauch und Bedienung](../specs/2026-12-31-verbrauch-design.md) und [Produkt](../../../PRODUCT.md)

## Global Constraints

- Pfade ab `brunata_connect/`, Befehle in diesem Verzeichnis. Keine neuen Laufzeitabhängigkeiten, keine externen Laufzeitressourcen oder Live-Kontodaten. CSP, CSRF, relative Ingress-Pfade, lokale Daten, Zeitplan, Kopplung, MQTT und Geräte-API erhalten.
- Deutsche Oberfläche, vorhandene Hausmarke und Petrol. Impeccable im Modus Operate, WCAG 2.2 AA als Ziel, Tastatur, Touch, System, Hell, Dunkel, zugänglicher HA-Modus, reduzierte Bewegung. Browserbreiten 320, 360, 390, 430, 768, 1024, 1440, 1920 px.
- `GET api` und POST-Antworten behalten bestehende Schlüssel. Neu auf oberster Ebene sind `forecast_kwh` (YYYY-MM → Zahl), `needs_repair` und `can_reset` (bool), `sync_error` (sicherer Meldungstext oder null), `tariff` (null oder Objekt mit Dezimalstrings `price_ct`, `base_eur`), `cost_ytd_eur` und `cost_month_eur` (String mit zwei Nachkommastellen oder null). `POST api` mit `{"action":"tariff","tariff":{"price_ct":"12,5","base_eur":"4,25"}}` oder `tariff: null`.
- `chart.js` als normales Skript vor `app.js`, `chart.css` nach `style.css`. `window.renderConsumptionChart(host, status)` besitzt den gesamten Inhalt von `<section id="chart"></section>` samt Titel, Jahreswahl `#chartyear`, Plot `#bars` und Tabelle. Aufruf nach Sichtbarwerden und bei neuen Daten. Die App besitzt die Jahresprognose. Gemeinsame CSS-Variablen `--surface`, `--text`, `--muted`, `--line`, `--accent`, `--soft`, `--focus`, `--chart-actual`, `--chart-prior`, `--chart-forecast`, `--control-border`, `--space-1` bis `--space-6` für 4/8/12/16/24/32 px, `--radius-control`, `--radius-panel`, `--text-sm`, `--text-base`, `--text-title`.
- Vor jeder Verhaltensänderung den Fehler mit einem Test reproduzieren. Erst dann minimal beheben, einzeln nachprüfen und die gesamte Suite ausführen. Änderungen nur im zugewiesenen Bereich. Keine Veröffentlichung. Getrennte lokale Commits und unabhängige Reviews.

## Review Focus

1. Datengrenze im Januar sowie fehlender Vormonat trotz erfolgreichem Abruf.
2. Nullwerte, Lücken, frühere Schätzungen und ein Vorjahreswert von null.
3. Zwei Preisbestandteile, Dezimalkomma, Rundung und unvollständiges Jahr.
4. Überlappung von Statusabfragen, Formularaktionen und Fokus im Diagramm.
5. Breite Zahlen, lange deutsche Texte, Touch und HA-Frames mit gesperrtem Zugriff.

---

### Task 1: Preise und Status im Ingress

**Dateien** `app/server.py`, neue `app/tariff.py` und `tests/test_dashboard_api.py`. Bestehende `Store`-Methoden verwenden. Liefert den oben definierten Status. Statische Routen gezielt für `chart.js` und `chart.css` freigeben.

- [x] `test_tariff` prüft bei 100 und 50 kWh den Monat 10,50 € und die Summe 27,25 €, bei null nur Grundpreis, ohne vollständige Monate keine Jahresschätzung. Weitere Tests für fehlenden Tarif, ungültige Formate, CSRF, Kalenderwechsel, Ist-Vorrang, Korrektursperre, Fehler, Tarifpersistenz und Reset.
- [x] `python -m unittest discover -s tests -p test_dashboard_api.py -v` weist den fehlenden Vertrag nach.
- [x] Preise einheitlich in SQLite-meta, Arbeitspreis in ct/kWh mit bis zu vier Nachkommastellen, Grundpreis in €/Monat mit zwei. Ziffern mit Komma oder Punkt, nichtnegativ, maximal sechs Vorkommastellen. Beide Felder sind nötig, auch 0 ist gültig. Klarer 400-Fehler ohne Datenverlust. Geschätzte Ist-Kosten mit Decimal, kaufmännisch einmal auf Cent runden. Aktuelle Abruffehler von der Historie unterscheiden, eine reine Einstellungsänderung darf einen Fehler nicht verdecken.
- [x] Testbefehl wiederholen. Keine neuen Felder in Geräte- und MQTT-Ausgabe. Lokaler Commit nur für diese Dateien.

### Task 2: Monatsvergleich

**Dateien** neu `app/static/chart.js`, `app/static/chart.css`, `tests/test_chart_ui.py`. Eingabe und DOM-Vertrag siehe oben. Layout innerhalb des Hosts, wiederverwendbare Variablen aus der Hauptdatei.

- [x] Browser-Test für 12 Monatsgruppen ab Januar, Jahrwechsel, gleiche Skala mit Vorjahr, 0, fehlend, offen, Ist vor Prognose, detaillierte Wertanzeige via Maus, Tastatur und Touch sowie Tabelle. Die Auswahl und der Fokus überleben unveränderte Statusdaten.
- [x] `python -m unittest discover -s tests -p test_chart_ui.py -v` zunächst gegen die fehlende Funktion ausführen. Getrennte Playwright-Testseite mit den echten Dateien zulässig.
- [x] Responsive, linear skalierte Vergleichssäulen mit verständlicher kWh-Achse, Textlegende und markierter Prognose. Lesbare Monate, eindeutige Null und Lücke, keine vertikalen Beschriftungen. Bedienbare Alternative mit mindestens 44 px großen Monatstasten bei engen Spalten. Finger- und Tastaturbedienung inklusive Escape. Keine Überlagerung am Rand und keine Farbabhängigkeit.
- [x] Test wiederholen, `node --check app/static/chart.js`, lokaler Commit nur für diese Dateien.

### Task 3: Verbrauch, Einrichtung und Einstellungen

**Dateien** `app/static/index.html`, `app/static/style.css`, `app/static/app.js`, `tests/test_integration.py`, `tests/smoke.py`, neu `tests/test_dashboard_ui.py`. Bindet Task 1 und 2 ein. Stabile IDs für Tests und QA sind `#email`, `#password`, `#save`, `#history`, `#manual`, `#month`, `#total`, `#cost`, `#theme`, `#price_ct`, `#base_eur`, `#tariff` (Formular), `#schedule`, `#output`, `#message` und die vorhandenen Geräteaktionen. Navigation „Verbrauch“ und „Einstellungen“.

- [x] Gegen die bestehende UI zuerst fehlende oder falsche Ergebnisse für Einrichtung, echte letzte Messung trotz fehlendem Vormonat, Kosten, Abrufprobleme und Darstellungswahl beweisen. Vorhandene Browser- und Containerprüfungen an die tatsächlichen Abläufe anpassen, fachliche Abdeckung erhalten.
- [x] `python -m unittest discover -s tests -p test_dashboard_ui.py -v` rot belegen.
- [x] Zusammenhängende Übersicht und getrennte Einstellungen gemäß Spezifikation. App-Icon als eigenes SVG aufgreifen, Tokens zentral definieren, System/HA und explizit hell/dunkel anbieten. Keine leeren Diagramme vor der Einrichtung. Jahresprognose und letzte Synchronisierung erhalten. Fehler am Handlungsort, Wiederholen, nicht blockierendes Polling, kein Eingabe- oder Fokusverlust. Kein Zugang oder Verbindungscode in Logs. Aktionsbestätigung nur bei Verlustgefahr.
- [x] Browserabläufe, `node --check app/static/app.js`, alle Tests und `python - < tests/smoke.py` prüfen. Lokaler Commit nur für diese Dateien.

### Task 4: Visuelle Abnahme, Betrieb und Integration

**Dateien** `tests/visual_qa.py`, `tests/test_ingress_ui.py`, `../TESTS.md`, `../DESIGN.md`, `../.impeccable/design.json`, `../.impeccable/surfaces/brunata-connect-app-static-index-html.md`, `../AGENTS.md`, `../README.md`, `DOCS.md`, `README.md`, `config.yaml`, `app/__main__.py`, `CHANGELOG.md`, `../docs/qa/2026-12-31-designreview.md` und der Fortschritt in diesem Plan. Verantwortlich für die Zusammenführung ist der Orchestrator.

**Ergänzung nach der ersten Browserprüfung** Die Ingress-Pfade unter einer Sitzungs-URL testen. In einem Frame fremden Ursprungs bei gesperrtem Speicher die Theme-Auswahl, die lokal gehaltene Tarifangabe und die Trennung zur Geräteausgabe prüfen. Die zweite Browser-Engine WebKit, 200 % Standardschrift, erzwungene Farben und die tatsächlichen PNG-Maße bei Zoom ergänzen die Abnahme.

- [x] Aus realem Ingress-Testserver mit synthetischer SQLite-Datenbank die vereinbarten Breiten und Sonderfälle als PNG schreiben, Layout und Interaktionen prüfen. `python tests/visual_qa.py --output /tmp/brunata-qa` muss bei echten Darstellungsfehlern fehlschlagen.
- [x] Bilder visuell auswerten. Impeccable-Audit, unabhängige Kritik und technische Kontrolle, priorisierte Korrekturen und erneute Abnahme. Sichtbare Änderungen erst nach dem finalen Rendering abschließen.
- [x] Preisgrenzen, Abgrenzung zur Abrechnung, Bedienung und Integrationsgrenzen dokumentieren. Lokalen Versionsstand 0.2.1 der App einheitlich führen. Für künftige Änderungen die Verantwortlichkeiten und Abnahmebedingungen im Repository hinterlegen.
- [x] `python -m unittest discover -s tests -v`, `python - < tests/smoke.py`, JS-Syntaxprüfungen, `git diff --check`, Ganzprüfung der Änderung und lokaler Commit. Ungeprüfte Plattformen ausdrücklich benennen. Keine Publikation.

### Task 5: Gegenproben aus dem Integrationsreview

**Dateien** `tests/visual_qa.py`, `tests/test_ingress_ui.py` und der Fortschritt in diesem Plan. Die Anwendung und ihre Testdaten bleiben unverändert.

- [x] In einem isolierten Kontrolllauf positive Säulen ausblenden. Die Prüfung in erzwungenen Farben muss den Ausfall erkennen. Die erwarteten Zeichen aus den Testdaten bestimmen, um vollständig unsichtbare Reihen zu erfassen.
- [x] In einem getrennten Lauf per Testbrowser einen HTTP-Fehler für `chart.css` simulieren. Der Ingress-Test muss die fehlgeschlagene Auslieferung erkennen und im Normalfall alle vier statischen Ressourcen erfolgreich laden.
- [x] Die Navigation vor Zoomaufnahmen ihren Farbwechsel abschließen lassen. Den endgültigen Zustand in zwei unabhängigen Aufnahmen vergleichen.
- [x] `python -m unittest discover -s tests -p test_ingress_ui.py -v` und die relevanten Aufnahmen erneut prüfen. Anschließend die gesamte Testsuite und die beiden regulären Aufnahmeserien ohne Eingriff wiederholen.

### Task 6: Tarif auf zwei Geräten

**Dateien** `app/static/app.js` und `tests/test_dashboard_ui.py`. Der Orchestrator ergänzt `tests/visual_qa.py`, den [Prüfbericht](../../qa/2026-12-31-designreview.md), `../TESTS.md`, den Plan, `../DESIGN.md` samt Fingerabdruck in `../.impeccable/design.json` und die Hinweise zur Tarifeingabe in `DOCS.md`.

- [x] Fehler mit zwei Fenstern am selben lokalen Testkonto reproduzieren. Der Status zeigt nach einem Tarifwechsel neue Eurobeträge, aber im unberührten Formular noch die alten Preise.
- [x] Nach einer Statusaktualisierung Anlage, Änderung und Entfernung eines Tarifs in ein unverändertes Formular übernehmen. Bei einem eigenen abweichenden Entwurf beide Felder und Fokus erhalten, die zwischenzeitliche Änderung erklären und veraltete Bestätigungen entfernen. Keine weitere Bestätigung oder zusätzliche Serveraktion.
- [x] Gezielte Tests zu Tarif und späten Antworten, `node --check app/static/app.js`, Gesamtprüfung in beiden Browsern einschließlich der mobilen Rückmeldung und unabhängige Nachprüfung.

## Nachträge aus dem Gesamt-Review

Ein gemeinsamer Korrekturdurchgang für die beim Zusammenspiel der Pakete aufgefallenen Fälle. Die frühere Geräteintegration ist Teil des lokalen Ausgangsstands. Ihre Ausgabefelder bleiben unverändert.

- [x] **Reset und Neustart.** `app/server.py`, `app/static/app.js`, `tests/test_dashboard_api.py`, `tests/test_dashboard_ui.py`. Nach Reset, Neuimport und Neustart dürfen neue Daten keine Altdatenkorrektur auslösen. Auch ohne erste Messung muss eine bereits gespeicherte Teilauswahl ohne Zugang löschbar sein. Leerer Erststart ohne Löschaktion. Mit den API-, Kalender- und Browserfällen gegen eine temporäre Datenbank prüfen.
- [x] **Zeitzonen.** `app/static/app.js`, `tests/test_dashboard_ui.py`, `tests/visual_qa.py`. Kann eine vom Server akzeptierte Zone im Browser nicht dargestellt werden, UTC klar angeben. Den Abrufplan erhalten. Unbekannte Zone im Browser simulieren und `Factory` im echten Browser bei 320 und 1440 px prüfen.
- [x] **MQTT beim Umschalten.** `app/broker.py`, `app/server.py` und `tests/test_output_switch.py`. Mit einer verzögerten Bestätigung für die erste Discovery-Nachricht prüfen, dass nach Wechsel oder Reset keine weitere Nachricht des alten Auftrags angestoßen wird. Den regulären Versand mit lokalem Testbroker wiederholen.
- [x] **Zusammenführung.** `tests/visual_qa.py`, `DOCS.md`, `CHANGELOG.md`, `../DESIGN.md` samt Fingerabdruck, `../TESTS.md` und Prüfbericht. Beide Aufnahmeserien, unabhängige Nachprüfung, `python -m unittest discover -s tests -v`, `python - < tests/smoke.py`, JS-Syntax, Ruff und `git diff --check`. Die entpackte lokale Fassung und die Offline-Galerie separat prüfen.
