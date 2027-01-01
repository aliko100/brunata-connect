# Arbeitsplan · BRUNATA Connect 0.4.0 und 0.5.0

Grundlage sind die [Nutzeraufgaben und Freigabegrenzen](../specs/2027-01-01-verbrauch-design.md). Getrennte Worktrees starten beim veröffentlichten Stand 0.3.1. Die 173 Tests und der Chromium-Starttest der Ausgangsversion sind grün. Keine produktive Installation oder Veröffentlichung.

| Paket | Dateien | Abnahme und Prüfung |
| --- | --- | --- |
| Portaluntersuchung | `brunata_connect/app/portal.py`, `app/monthly.py`, zugehörige Offline-Tests im Untersuchungszweig | Monatswerte ohne Browser aus synthetischem HTML lesen, falsche Einheiten und Zeiträume abweisen. Grenzen von Anmeldung und Fallback getrennt dokumentieren. |
| Freie Jahre | `brunata_connect/app/static/chart.js`, `chart.css` und `tests/test_year_comparison.py` | Beliebige verfügbare Jahre, Datenlücken und Nullwerte über Grafik, Tooltip und Tabelle abgleichen. Fokus und Wahl nach Aktualisierung prüfen. |
| Datenfreigabe | `brunata_connect/app/server.py`, `custom_components/brunata_connect/__init__.py`, `dashboard.py` | Authentifizierter Dienst und WebSocket prüfen die richtige Berechtigung. Ohne Auswahl keine Ausgabe. Tests in `tests/test_dashboard_data.py` und `tests/ha_core.py`. |
| Lovelace | `dashboard/card.js`, `dashboard/card.css`, `dashboard/build.py` und das ausgelieferte Modul der Integration | Karte in der Kartenauswahl finden, konfigurieren, speichern, neu laden. `tests/test_card_ui.py`, reale Home-Assistant-Oberfläche und Browsermatrix. |
| Tarife und Abschläge | `brunata_connect/app/tariff.py`, `app/server.py`, `tests/test_billing.py` | Tarifwechsel, echte Null, unvollständiges Jahr, Korrektur, Löschen, Neustart und konkurrierende Eingaben. Rundung pro Zeitraum. |
| Bedienung und Kontostand | `brunata_connect/app/static/index.html`, `app.js`, `style.css`, `dashboard/card.js` | Tarifwechsel und Zahlungen erfassen, ändern und entfernen. Gleicher Zeitraum und gleiche Differenz in Ingress und Karte. Keine Hochrechnung. |
| Abnahme | `TESTS.md`, `brunata_connect/DOCS.md`, `docs/qa/`, Versionsdateien und Roadmap | Je Versionsstand vollständige Tests und Starttest, HA Core, Ruff, JavaScript, Screenshots in acht Breiten, hell/dunkel, Zoom, Touch und Tastatur. Unabhängige technische und visuelle Nachprüfung. |

Die Befehle stehen in [TESTS.md](../../../TESTS.md). Je Paket zuerst die fehlschlagende Prüfung, danach gezielt und integriert prüfen. Versionszweige bleiben bis zur Freigabe lokal.
