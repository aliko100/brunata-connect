# BRUNATA Connect

![Projektlogo](brunata_connect/logo.png)

Unabhängige Home-Assistant-App für den monatlichen Heizverbrauch einer Wohnung im BRUNATA-METRONA-Portal Köln/Hürth. Die App ruft die Heizmonate direkt über HTTPS ab und speichert den Verlauf lokal in SQLite. Die Integration stellt die ausgewählten Sensoren und eine [Lovelace-Karte](brunata_connect/DOCS.md#lovelace-karte) in Home Assistant bereit.

**[BRUNATA Connect im Marketplace öffnen](https://my.home-assistant.io/redirect/marketplace_repository/?owner=aliko100&repository=brunata-connect&category=integration)**

Dieses Quellpaket enthält **1.0.0-RC1**, den ersten Testkandidaten für 1.0. Der Marketplace zeigt die dort veröffentlichte Version. Prüfe für einen RC-Test die Versionsnummer von App und Integration.

Installiere die Integration und bestätige die Einrichtung der App. Melde dich im neuen Tab mit deinem BRUNATA-Zugang an. Nach dem Import wählst du im ersten Tab deine Sensoren aus. Für die Karte muss **Heizverbrauch im letzten Abrechnungsmonat** aktiv sein. Wer diesen Sensor lesen darf, kann auch Verlauf, Prognosen, geschätzte Kosten, die Summe gezahlter Abschläge, die Differenz und bei aktivierter Wetterbereinigung die Gradtage abrufen.

- Die Karte bietet im visuellen Editor die Startansichten **Monate**, **Summe** und **Wetter**. Bestehende Karten starten weiterhin mit dem Monatsvergleich.
- In der App kannst du [Hinweise in Home Assistant](brunata_connect/DOCS.md#benachrichtigungen) aktivieren und [Monate als CSV exportieren](brunata_connect/DOCS.md#monatswerte-als-csv-exportieren). Kosten und Zahlungen kommen nur auf Wunsch in die Datei.
- Für den [Wettervergleich](brunata_connect/DOCS.md#wetterbereinigung) wählst du eine DWD-Station. Das ist freiwillig. Die App berechnet die Schätzung lokal. Sie hat keinen Einfluss auf Kosten oder Sensorwerte.

**Beim Umstieg von 0.2.x** endet die MQTT-Ausgabe. [Bisherige Sensoren und Automationen prüfen](brunata_connect/DOCS.md#umstieg-von-02x).

- [Einrichtung, Migration und Rücknahme](brunata_connect/DOCS.md)
- [Prüfprotokoll und offene Live-Tests](TESTS.md)
- [Roadmap bis 1.0](ROADMAP.md) · [Produkt](PRODUCT.md) · [Designsystem](DESIGN.md) · [Entwicklungsablauf](AGENTS.md)
- [Änderungen](brunata_connect/CHANGELOG.md) · [MIT-Lizenz](LICENSE)

## Architektur

| Modul | Aufgabe |
| --- | --- |
| app/account.py | Anmeldung mit einer frischen Sitzung, Prüfung der Bewohnerrolle und der Heizungsübersicht |
| app/portal.py | Koordiniert den Zugriff und meldet eine noch unbestätigte Anmeldung |
| app/monthly_client.py und app/monthly_http.py | Begrenzter HTTPS-Abruf, Jahresauswahl und Nachladen verfügbarer Lückenjahre |
| app/monthly.py | Prüfung von Abrechnungszeitraum, Einheit, Messwerten und Prognosemerkmalen |
| app/model.py | Kalenderlogik, SQLite, Lückenerkennung und Jahresvergleich |
| app/tariff.py | Tarife nach Gültigkeitsmonat, Abschläge und centgenaue Rundung der Schätzungen |
| app/export.py | Geschützter CSV-Download für einen gewählten Bereich von bis zu 120 Monaten |
| app/notifications.py | Ereignisse für neue Messungen und anhaltende Abrufstörungen |
| app/weather.py | DWD-Monatsdateien, Stationswahl und lokaler Bestand für maximal fünf Jahre |
| app/static/analysis.js | Gemeinsame Vergleichsrechnung von App und Lovelace-Karte |
| app/server.py | Ingress, Eingabeprüfung, Zeitplan, Sperre für parallele Aufträge und Fehlerbehandlung |
| app/discovery.py | Verbindung über die Geräteerkennung des Supervisors mit separatem Leseschlüssel |
| app/static | Deutsche Ingress-Oberfläche, Darstellung und interaktiver Monatsvergleich |
| custom_components/brunata_connect | Einrichtung, Verbindung, wählbare Sensoren und Berechtigungsprüfung für die Karte |
| dashboard | Quellcode und lokaler Build der Lovelace-Karte mit den Farben und dem Monatsvergleich der App |
| custom_components/brunata_connect/provision.py | Prüft die App-Quelle, verwendet vorhandene Installationen und lässt den Supervisor die App bei Bedarf installieren und starten |

Die App meldet sich für jeden Abruf einmal am [Kölner Bewohnerportal](https://online.brunata-koeln.de/legacy/login) an. Sie liest die Daten aus der Antwort des [Heizungsvergleichs](https://online.brunata-koeln.de/legacy/Uvi/Nutzer/MonthCompare?mediumType=Heizung), ohne Skripte der Website auszuführen. Bei einer zusätzlichen Bestätigung, unklarer Zuordnung oder einem veränderten Datenformat bleibt der bisherige Verlauf erhalten. Es gibt keinen zweiten Anmeldeweg. [Abgleich beider Importer](docs/qa/2027-01-01-importvergleich.md)

## In Home Assistant installieren

Voraussetzungen sind Home Assistant OS mit Supervisor, Administratorzugriff, ein mit GitHub verbundener [Marketplace](https://www.home-assistant.io/integrations/marketplace/) und ein Portalzugang für Köln/Hürth. Den Marketplace gibt es ab Home Assistant 2026.11.

Falls der Direktlink nicht funktioniert, füge unter **Einstellungen → Marketplace** die Adresse `https://github.com/aliko100/brunata-connect` als benutzerdefiniertes Repository hinzu. Wähle **Integration**. Die Einrichtung übernimmt nach deiner Bestätigung auch die App-Installation. [Vollständige Anleitung](brunata_connect/DOCS.md)

**Schon eingerichtet?** Wenn beide Komponenten als 1.0.0-RC1 bereitstehen, kannst du von 0.9.0 aus nach einer gemeinsamen Sicherung direkt wechseln. Für alle Funktionen brauchst du die neue App und die neue Integration. [Hinweise zum Update](brunata_connect/DOCS.md#vorhandene-installationen)

## Entwicklung

Die [Prüfanleitung](TESTS.md) beschreibt die Python-Tests, den lokalen Starttest und die Interaktionstests in `qa/`. Nach Änderungen an Kartencode, gemeinsamen Farben oder Diagramm im Projektstamm `python dashboard/build.py` ausführen. Die CI prüft die ausgelieferte Datei auf Übereinstimmung. Das App-Image enthält die Python-Anwendung und ihre statischen Dateien. Node.js und die Testpakete gehören ausschließlich zur Entwicklung.

Für jede neue Version `brunata_connect/config.yaml`, `brunata_connect/app/__init__.py`, `custom_components/brunata_connect/manifest.json` und `brunata_connect/CHANGELOG.md` gemeinsam aktualisieren. Das Repository und der App-Slug sollten stabil bleiben. Der Workflow baut und prüft beide Plattformen, ohne Pakete zu veröffentlichen.

Grundlagen sind die offiziellen Anleitungen für [App-Repositories](https://contributors.home-assistant.io/apps/guides/repository/), [Konfiguration](https://contributors.home-assistant.io/apps/reference/configuration/), [Ingress](https://contributors.home-assistant.io/apps/guides/ingress/), [Supervisor-Kommunikation](https://contributors.home-assistant.io/apps/guides/communication/) und [Geräteerkennung](https://contributors.home-assistant.io/apps/supervisor-api/services/#discovery).
