# Arbeitsplan · BRUNATA Connect 0.3.1

Grundlage ist die [abgestimmte Einrichtung](../specs/2026-12-31-marketplace-design.md). Alle Testpfade sind relativ zu `brunata_connect/`. Superpowers strukturiert die Arbeit. Impeccable begleitet die Oberfläche vom Ist-Zustand bis zur Abnahme.

- [x] **App bereitstellen.** In `../custom_components/brunata_connect/provision.py` und `tests/test_provision.py` die Supervisor-Gegenstelle isolieren. Vorhandene Installationen, zulässige Quelle, Verfügbarkeit, einmaliger Build und Start sowie Fehler und Zeitgrenzen mit `python -m unittest discover -s tests -p test_provision.py -v` prüfen.
- [x] **Import und Verbindung.** In `app/server.py`, `tests/test_setup.py` und `tests/test_discovery.py` für automatische Erkennung erst nach erfolgreichem Erstimport sorgen. Bei fehlgeschlagener Anmeldung, Unterbrechung und Neustart kontrollieren, dass kein vorzeitiger Abschluss erfolgt. Beide Testmodule einzeln ausführen.
- [x] **Native Einrichtung.** In `../custom_components/brunata_connect/config_flow.py`, `translations/{de,en}.json` und `tests/test_ha_flow.py` Freigabe, Fortschritt, geschützte Anmeldung, Rückkehr zur Sensorauswahl und Wiederholung absichern. Ohne Freigabe keine Installation. Keine parallelen Dialoge und keine Geheimnisse in URLs. Dialoge mit `tests/ha_core.py` zusätzlich in Home Assistant Core ausführen.
- [x] **Ingress.** In `app/static/{index.html,app.js,style.css}`, `tests/test_dashboard_ui.py` und `tests/visual_qa.py` den zusätzlichen Verbindungsschritt entfernen. Rückkehr, überspringbare Einrichtung und Problemhilfe in beiden Farbschemata und acht Breiten in Chromium und WebKit prüfen. Sichtprüfung in Home Assistant und unabhängiges Review ergänzen.
- [x] **Auslieferung.** Beide Versionsangaben, Startmeldung, `README.md`, `DOCS.md`, `CHANGELOG.md` sowie Produkt-, Roadmap- und Prüfhinweise abgleichen. `python -m unittest discover -s tests -v`, `python - < tests/smoke.py`, Ruff, Node, Manifest, Marketplace-Erkennung und `git diff --check` prüfen.

Für die Veröffentlichung gilt zusätzlich die Freigabe des Hauptzweigs. Erst bei erfolgreichem GitHub-Lauf für Tests und beide Container den geprüften Stand übernehmen.
