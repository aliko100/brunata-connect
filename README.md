# BRUNATA Connect

![Projektlogo](brunata_connect/logo.png)

Unabhängige Home-Assistant-App für den monatlichen Heizverbrauch einer Wohnung im BRUNATA-METRONA-Portal Köln/Hürth. Die App liest die Monatsansicht über Chromium und hält den Verlauf in SQLite. Die Geräteintegration stellt die ausgewählten Sensoren direkt in Home Assistant bereit.

**App und Integration 0.3.0** · Gib zuerst den Portalzugang ein. Nach dem automatischen Import wählst du in Home Assistant die gewünschten Sensoren aus. Die App lädt verfügbare Lückenjahre nach und zeigt an, ob neue oder korrigierte Messwerte vorliegen. Der Monatsvergleich und die optionale Kostenschätzung bleiben erhalten.

**Beim Umstieg** endet die MQTT-Ausgabe. [Bisherige Sensoren und Automationen prüfen](brunata_connect/DOCS.md#umstieg-von-02x).

- [Einrichtung, Migration und Rücknahme](brunata_connect/DOCS.md)
- [Prüfprotokoll und offene Live-Tests](TESTS.md)
- [Roadmap bis 1.0](ROADMAP.md) · [Produkt](PRODUCT.md) · [Designsystem](DESIGN.md) · [Entwicklungsablauf](AGENTS.md)
- [Änderungen](brunata_connect/CHANGELOG.md) · [MIT-Lizenz](LICENSE)

## Architektur

| Modul | Aufgabe |
| --- | --- |
| app/portal.py | Ein frisches Playwright-Profil je Abruf, gewöhnliches Login, Highcharts und Jahresauswahl |
| app/model.py | Kalenderlogik, SQLite, Lückenerkennung und Jahresvergleich |
| app/tariff.py | Tarifprüfung und centgenaue Rundung der Schätzungen |
| app/server.py | Ingress, Eingabeprüfung, Zeitplan, Sperre für parallele Aufträge und Fehlerbehandlung |
| app/discovery.py | Verbindung über die Geräteerkennung des Supervisors mit separatem Leseschlüssel |
| app/static | Deutsche Ingress-Oberfläche, Darstellung und interaktiver Monatsvergleich |
| custom_components/brunata_connect | Optionale lokale Home-Assistant-Integration für ein Gerät mit wählbaren Sensoren |

Der öffentlich zugängliche Login wird dynamisch geladen. Nach der Anmeldung liest die App zunächst die HTML-Antwort des Monatsvergleichs per HTTP. Bei nicht unterstützten Diagrammoptionen wertet sie die gerenderte Ansicht einschließlich SVG-Beschriftungen aus. Der Abruf lässt sich im Protokoll der App nachvollziehen. Der Client verwendet die bekannte [Anmeldung](https://online.brunata-koeln.de/legacy/login?returnUrl=/dashboard) und den [Monatsvergleich](https://online.brunata-koeln.de/legacy/Uvi/Nutzer/MonthCompare?mediumType=Heizung). Er sucht auch in eingebetteten Frames. Es werden keine internen Anmeldeanfragen nachgebaut.

## In Home Assistant installieren

[Repository in Home Assistant hinzufügen](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Faliko100%2Fbrunata-connect)

Alternativ unter **Einstellungen → Apps → App-Store → ⋮ → Repositories** diese Adresse eintragen.

`https://github.com/aliko100/brunata-connect`

Anschließend **BRUNATA Connect** suchen und installieren. Der Store bezieht die veröffentlichte Fassung. Die [Anleitung](brunata_connect/DOCS.md) beschreibt den lokalen Test eines Entwicklungsstands, den Erstimport und die [Sensorauswahl](brunata_connect/DOCS.md#schritt-2--sensoren-auswählen).

## Entwicklung

Zum lokalen Test genügt der einzelne Ordner brunata_connect. Der Dockerfile verwendet ein explizites Python-Basisimage und das Debian-Chromium der Zielarchitektur. Eine build.yaml wird dafür nicht benötigt.

Bei Änderungen die Version in config.yaml erhöhen und CHANGELOG.md ergänzen. Das Repository und der App-Slug sollten stabil bleiben. Der Workflow baut und prüft beide Plattformen, ohne Pakete zu veröffentlichen.

Grundlagen sind die offiziellen Anleitungen für [App-Repositories](https://contributors.home-assistant.io/apps/guides/repository/), [Konfiguration](https://contributors.home-assistant.io/apps/reference/configuration/), [Ingress](https://contributors.home-assistant.io/apps/guides/ingress/), [Supervisor-Kommunikation](https://contributors.home-assistant.io/apps/guides/communication/) und [Geräteerkennung](https://contributors.home-assistant.io/apps/supervisor-api/services/#discovery).
