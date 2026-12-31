# BRUNATA Connect

![Projektlogo](brunata_connect/logo.png)

Unabhängige Home-Assistant-App für den monatlichen Heizverbrauch einer Wohnung im BRUNATA-METRONA-Portal Köln/Hürth. Die App liest die Monatsansicht über Chromium und hält den Verlauf in SQLite. Sie funktioniert lokal. Wer Sensoren in Home Assistant nutzen möchte, kann die Geräteintegration oder MQTT Discovery wählen.

**Testversion der App 0.2.1** · Die Übersicht zeigt den jüngsten Ist-Monat, den Jahresstand und den Vergleich zum Vorjahr. Ein optionaler Tarif aus Arbeitspreis und monatlichem Grundpreis ergänzt geschätzte Kosten. Für verbindliche Werte gelten das Portal und die Abrechnung. Die Abnahme dieses Stands am echten Portal und unter Supervisor steht aus.

- [Einrichtung, Migration und Rücknahme](brunata_connect/DOCS.md)
- [Prüfprotokoll und offene Live-Tests](TESTS.md)
- [Roadmap bis 1.0](ROADMAP.md) · [Produkt](PRODUCT.md) · [Designsystem](DESIGN.md) · [Entwicklungsablauf](AGENTS.md)
- [Änderungen](brunata_connect/CHANGELOG.md) · [MIT-Lizenz](LICENSE)

## Architektur

| Modul | Aufgabe |
| --- | --- |
| app/portal.py | Ein frisches Playwright-Profil je Abruf, gewöhnliches Login, Highcharts und Jahresauswahl |
| app/model.py | Kalenderlogik, SQLite, Jahresvergleich und MQTT-Datenmodell |
| app/tariff.py | Tarifprüfung und centgenaue Rundung der Schätzungen |
| app/server.py | Ingress, Eingabeprüfung, Zeitplan, Sperre für parallele Aufträge und Fehlerbehandlung |
| app/broker.py | Supervisor-Dienst, MQTT Discovery, Veröffentlichung und Wiederverbindung |
| app/static | Deutsche Ingress-Oberfläche, Darstellung und interaktiver Monatsvergleich |
| custom_components/brunata_connect | Optionale lokale Home-Assistant-Integration für ein Gerät mit wählbaren Sensoren |

Der öffentlich zugängliche Login wird dynamisch geladen. Nach der Anmeldung liest die App zunächst die HTML-Antwort des Monatsvergleichs per HTTP. Bei nicht unterstützten Diagrammoptionen wertet sie die gerenderte Ansicht einschließlich SVG-Beschriftungen aus. Der Abruf lässt sich im Protokoll der App nachvollziehen. Der Client verwendet die bekannte [Anmeldung](https://online.brunata-koeln.de/legacy/login?returnUrl=/dashboard) und den [Monatsvergleich](https://online.brunata-koeln.de/legacy/Uvi/Nutzer/MonthCompare?mediumType=Heizung). Er sucht auch in eingebetteten Frames. Es werden keine internen Anmeldeanfragen nachgebaut.

## In Home Assistant installieren

[Repository in Home Assistant hinzufügen](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Faliko100%2Fbrunata-connect)

Alternativ unter **Einstellungen → Apps → App-Store → ⋮ → Repositories** diese Adresse eintragen.

`https://github.com/aliko100/brunata-connect`

Anschließend **BRUNATA Connect** suchen und installieren. Der Store bezieht die veröffentlichte Fassung. Die [Anleitung](brunata_connect/DOCS.md) beschreibt den lokalen Test eines Entwicklungsstands, den Erstimport und die Übernahme vorhandener MQTT-Sensoren.

## Entwicklung

Zum lokalen Test genügt der einzelne Ordner brunata_connect. Der Dockerfile verwendet ein explizites Python-Basisimage und das Debian-Chromium der Zielarchitektur. Eine build.yaml wird dafür nicht benötigt.

Bei Änderungen die Version in config.yaml erhöhen und CHANGELOG.md ergänzen. Das Repository und der App-Slug sollten stabil bleiben. Der Workflow baut und prüft beide Plattformen, ohne Pakete zu veröffentlichen.

Grundlagen sind die offiziellen Anleitungen für [App-Repositories](https://contributors.home-assistant.io/apps/guides/repository/), [Konfiguration](https://contributors.home-assistant.io/apps/reference/configuration/), [Ingress](https://contributors.home-assistant.io/apps/guides/ingress/), [Supervisor-Kommunikation](https://contributors.home-assistant.io/apps/guides/communication/) und [MQTT-Sensoren](https://www.home-assistant.io/integrations/sensor.mqtt/).
