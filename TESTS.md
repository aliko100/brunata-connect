# Prüfprotokoll

## App und Integration 0.5.0 · 1. Januar 2027

**224 Tests und der lokale Chromium-Starttest bestanden.** Darunter ein unabhängiger Cent-Abgleich mit 4.200 deterministischen Fällen. Der Bericht in Ingress und die Karte lieferten für dieselben Zeiträume übereinstimmende Beträge. Die [Abrechnung](docs/qa/2027-01-01-abschlaege.md) und die [integrierte Ansicht](docs/qa/2027-01-01-integration-050.md) wurden erneut technisch und visuell geprüft.

270 App- und 104 Kartenansichten in Chromium und WebKit wurden mit Layoutmessungen und axe-core geprüft. Dazu kamen 21 Aufnahmen im echten Home-Assistant-Frontend. Sowohl 0.3.1 → 0.5.0 als auch 0.3.1 → 0.4.0 → 0.5.0 liefen in getrennten Prozessen mit derselben temporären Datenbank und demselben HA-Verzeichnis. Keine Tests an produktiven Installationen.

## App und Integration 0.4.0 · 1. Januar 2027

**193 lokale Tests und der Starttest bestanden.** Der [Jahresvergleich](docs/qa/2027-01-01-jahresvergleich.md) und die [Lovelace-Karte](docs/qa/2027-01-01-lovelace.md) sind unabhängig visuell abgenommen. 224 Ingress- und 90 Kartenansichten in Chromium und WebKit wurden mit Layoutmessungen und axe-core geprüft. Zusätzlich wurde die Karte im echten Frontend von Home Assistant gerendert, im Editor hinzugefügt und nach dem Neuladen geprüft. Portal, Supervisor, Messwerte und Konten waren lokal simuliert.

Der Wechsel von 0.3.1 aus dem veröffentlichten Commit `16193b3` auf 0.4.0 in zwei getrennten Core-Prozessen erhielt Gerät, Auswahl, umbenannte Entität, Messungen, Prognose, Tarif und Schlüssel. Der Test betraf den lokalen Datenbestand. Ein Test über den Marketplace auf Zielhardware bleibt offen.

## App und Integration 0.3.1 · 31. Dezember 2026

**173 lokale Tests und der Starttest bestanden.** Für die App wurde eine frische Python-3.12-Umgebung verwendet. Die zusätzlichen Integrationstests liefen mit Home Assistant Core 2026.12.3 in eigenen temporären Verzeichnissen. Konten und Messwerte sind synthetisch. Portal und Supervisor wurden simuliert. Die Prüfung auf der Zielhardware bleibt offen.

| Bereich | Geprüft |
| --- | --- |
| Marketplace | Erkennung des Integrationsordners, Laden in einem laufenden Core, Bestätigung vor Änderungen, Prüfung der Quelle, einmalige Installation und Start, vorhandene oder veraltete App, Zeitgrenzen und Fehler |
| Neuinstallation | Anmeldung im eigenen Tab, automatischer Erstimport, Wiederaufnahme bei verlorenem Tab, falsches Passwort, erneuter Versuch und Abschluss beim ersten Sensorabruf |
| Parallelität | Zweiter Anmeldeversuch während eines Imports, verspätete HTTP-Anfrage, Reset während der Verbindung, Neuladen und unveränderte Eingaben |
| Messwerte | Echte Nullen, aktive Altjahre, fehlende Monate, Korrekturen, neue Messwerte, Prognosekennzeichen bei gleichzeitig vorhandenem SVG und Highcharts, Kalenderwechsel und Rollback |
| Verbindungsaufbau | Berechtigter App-Slug, kein Leseschlüssel im Ingress, Ablehnung unberechtigter Abrufe und Weiterleitungen, Widerruf, gleicher Schlüssel nach Wiederanmeldung beim Supervisor |
| Home Assistant | Ein Gerät, zwei voreingestellte Sensoren, alle sieben aktivieren, auf zwei reduzieren, Zustände und Gerätezuordnung prüfen, erneute Erkennung und Neuladen ohne Duplikate |
| Update | Eine Testinstallation mit 0.3.0 einrichten und mit 0.3.1 in einem zweiten Prozess starten. Gerätezuordnung, ausgewählte Sensoren, Entitäts-IDs, Messwerte und Leseschlüssel blieben erhalten. |
| Browser | 116 Aufnahmen in Chromium und 100 in WebKit mit axe-core. Weitere 67 Aufnahmen im Home-Assistant-Frontend und in der eingebetteten App. [Visuelle Abnahme und Grenzen](docs/qa/2026-12-31-marketplace.md) |
| Betrieb | Reale lokale HTTP-Server, relativer Ingress-Sitzungspfad, isolierte Einbettung, gesperrter Browserspeicher, Sichtbarkeit des erneuten Versuchs, Zeitzonen und begrenzte Wiederholungen |

## Lokal wiederholen

Im Verzeichnis `brunata_connect/` mit Python 3.12 ausführen. Für die dokumentierten Läufe wurden Python 3.12.16 und Playwright 1.66.1 verwendet. `CHROMIUM` kann auf ein vorhandenes Chrome- oder Chromium-Binary zeigen. Für den lokalen Smoke-Test muss der Pfad gesetzt sein.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m playwright install chromium webkit
python -m unittest discover -s tests -v
node --check app/static/app.js
node --check app/static/chart.js
python ../dashboard/build.py --check
node --check ../custom_components/brunata_connect/www/brunata-connect-card.js
ruff check --select E9,F,I,B app tests ../custom_components ../dashboard
git diff --check
```

Ruff und Node sind lokale Entwicklungswerkzeuge. Für die zusätzliche Portalprüfung kann `HIGHCHARTS_JS` auf eine lokale `highcharts.js` der Version 10.3.3 gesetzt werden. Das Projekt liefert die Bibliothek nicht aus. Für den Smoke-Test auf dem lokalen Computer kann der Browserpfad auch aus Playwright übernommen werden.

```sh
export CHROMIUM="${CHROMIUM:-$(python -c 'from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    print(p.chromium.executable_path)')}"
python - < tests/smoke.py
```

### Sensoren in Home Assistant Core

Dieser gesonderte Test läuft in einer zweiten virtuellen Umgebung mit Python 3.14.2 oder neuer aus der 3.14-Reihe. Er verwendet die originale Geräte- und Entitätsverwaltung sowie die Konfigurationsdialoge von Home Assistant. Lediglich die Gegenstellen für Portal und Supervisor sowie die Zuordnung des App-Hostnamens werden durch lokale Testdaten und Loopback ersetzt. Es werden keine vorhandenen Home-Assistant-Dateien geöffnet.

```sh
python3.14 -m venv .venv/ha
.venv/ha/bin/python -m pip install homeassistant==2026.12.3 aiohasupervisor==0.11.0 playwright==1.66.1
PYTHONPATH=. .venv/ha/bin/python tests/ha_core.py
PYTHONPATH=. .venv/ha/bin/python tests/ha_core.py --discovery
.venv/ha/bin/python -m pip install home-assistant-frontend==20261125.7 SQLAlchemy==2.1.9 fnv-hash-fast==2.0.3 psutil-home-assistant==0.0.1 aiogithubapi==26.0.0
PYTHONPATH=. .venv/ha/bin/python tests/ha_lovelace.py --output "$(mktemp -d)"
previous="$(mktemp -d)"
git -C .. archive 16193b3 brunata_connect custom_components | tar -xf - -C "$previous"
PYTHONPATH=. .venv/ha/bin/python -B tests/ha_upgrade.py "$previous"
```

Der erste Lauf beginnt vor der Bestätigung und prüft die einmalige Bereitstellung sowie die Wiederaufnahme bei geschlossenem Tab. Mit `--discovery` beginnt die Einrichtung bei einer vorhandenen App. Beide Wege prüfen das einzige Auswahlfeld, die Voreinstellungen, zwei, sieben und wieder zwei Sensoren, eine echte Null, ein unvollständiges Vorjahr, Geräteeintrag, erneute Erkennung und Neuladen.

Der zusätzliche Frontend-Test startet eine temporäre Core-Instanz auf Loopback. Er benutzt ausschließlich lokale Testkonten. Mit dem Lesekonto und einem Konto ohne Rechte werden echte WebSocket-Antworten geprüft. Der Upgrade-Test startet für jeden Quellbaum einen separaten Prozess mit demselben temporären Datenverzeichnis. Vor dem aktuellen Quellbaum können mehrere ältere Projektverzeichnisse angegeben werden.

### Visuelle Prüfung mit eigenen Testverzeichnissen

```sh
qa_dir="$(mktemp -d)"
npm install --prefix "$qa_dir" --ignore-scripts --no-audit --no-fund axe-core@4.14.1
axe="$qa_dir/node_modules/axe-core/axe.min.js"
python tests/visual_qa.py --output "$qa_dir/chrome" --axe "$axe"
python tests/visual_qa.py --output "$qa_dir/webkit" --engine webkit --axe "$axe"
python tests/card_qa.py --output "$qa_dir/card-chrome" --axe "$axe"
python tests/card_qa.py --output "$qa_dir/card-webkit" --engine webkit --axe "$axe"
```

Ohne `--axe` laufen die Layout- und Interaktionsprüfungen separat. Der Test startet die echten App-Routen auf Loopback ohne Hintergrundjob und mit einer SQLite-Datenbank im Arbeitsspeicher. Er beendet sich bei festgestellten Fehlern mit einem Fehlercode. Zu den automatischen Prüfungen gehören horizontale Überbreite, überlappende Textbereiche, geteilte Zahlen, zu kleine Ziele, abgeschnittene Auswahltexte und die Stabilität nach einer Statusabfrage. Unter macOS wird für die Tastaturnavigation in WebKit auch die Wahltaste verwendet.

Alle PNGs neben der jeweiligen `layout.json` sichten. Bei einer Korrektur neu aufnehmen. Prüfen, ob der gewählte Monat und seine Werte zusammenpassen, der Fokus sichtbar bleibt und die komplette Seite abgebildet ist. Eine automatische Prüfung erfasst nur einen Teil der Anforderungen an die Barrierefreiheit.

### Grenzen der lokalen Prüfung

Lokaler Chrome, WebKit und der Originalcode von Home Assistant Core laufen hier auf macOS. Der isolierte Core-Test ersetzt den Supervisor im echten Heimnetz nicht. Die Plattform-Container werden im GitHub-Workflow gebaut. Die [Abnahme auf dem Zielgerät](#abnahme-vor-dem-dauerbetrieb) umfasst zusätzlich Login und Datenvergleich mit dem Portal, Hardware-Neustart und Wiederherstellung. Physische Touchgeräte, Screenreader und eigene Home-Assistant-Themes bleiben manuell zu prüfen.

### Frühere Stände

Die Berichte zu [0.3.0](docs/qa/2026-12-31-sensoren.md) und [0.2.1](docs/qa/2026-12-31-designreview.md) beschreiben die vorherigen Einrichtungswege. Die folgenden Ergebnisse zu 0.1.0 gelten nur für die damalige Version.

## Historisches Prüfprotokoll · 21. Dezember 2026

**Stand 0.1.0** · 11 von 11 automatisierten Tests bestanden. Keine Freigabe für unbeaufsichtigten Produktivbetrieb vor dem Konto- und Supervisor-Test.

| Bereich | Geprüft |
| --- | --- |
| Python 3.12 | Zahlenformate, fehlende Werte, Null, Konflikte, Prognosen, Korrekturen, Monatswechsel, Schaltjahr, Vorjahresbezug und SQLite nach erneutem Öffnen |
| Zeitplan | Berlin im Sommer und Winter, regulärer Abruf, Bedingung für Kontrolltermin, Nachholen, deaktivierter Plan, Sperre und begrenzte Wiederholungen |
| HTTP | POST ohne CSRF abgewiesen, Passwort in Statusantwort und Fehlerprotokoll geprüft, simulierter Anmeldefehler und paralleler Abruf |
| Browser | Chrome mit isoliertem Profil, Zugang speichern, Zeitplan deaktivieren, synthetischer Import, 12 Balken und kein horizontaler Überlauf bei 360 px dunkel und 1200 px hell |
| Portal | Öffentliche Seite ohne Anmeldung aufgerufen. Benutzername, Passwortfeld und Schaltfläche bestätigt. Simulierter Jahreswechsel im DOM. Highcharts 10.3.3 aus npm lokal mit synthetischen Daten und Prognosehinweis ausschließlich im Tooltip ausgeführt |
| MQTT | Lokaler aMQTT-Testbroker auf Loopback. Zweiter Client empfängt beide retained Discovery-Nachrichten und den Zustand. Älterer Zustand wird abgewehrt. Keine Veröffentlichung an den produktiven Broker |
| Home Assistant | Die beiden vorhandenen Sensoren, Einheit kWh und Geräteklasse energy sowie das Periodenformat lesend abgeglichen. Die retained Discovery-Rohdaten wurden nicht aus dem echten Broker ausgelesen |
| Linux arm64 | Docker-Build in ARM-VM, Startskript, SQLite-Modus 0600, Ablehnung eines direkten HTTP-Aufrufs mit 403, separater UI-Test als App-Benutzer in Chromium 156 ohne externes Netzwerk |
| Linux amd64 | Docker-Build unter QEMU erfolgreich. Standardstart von Chromium in der Emulation scheiterte an CPU-/GPU-Prozessanforderungen. Der UI-Test gelang mit QEMU_CPU=max, direktem Chromium-Binary, Single-Process-Modus, deaktivierter GPU und längerem Timeout. Diese Hilfen sind nicht Teil des ausgelieferten Images. Nativer amd64-Test ausstehend |
| Statisch | Python-Prüfung mit Ruff E9, F, I und B, JavaScript-Syntaxprüfung mit Node und YAML-Leseprüfung |

### Frühere Containerprüfung wiederholen

Im Ordner brunata_connect mit Python 3.12 und Docker ausführen.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-test.txt
python -m playwright install chromium
python -m unittest discover -s tests -v
docker build -t brunata:test .
docker run --rm --network none -i --user brunata brunata:test python - < tests/smoke.py
```

Der historische Browser-Test verwendete standardmäßig ein simuliertes Diagrammobjekt. Die damalige Prüfung des GitHub-Workflows stand noch aus.

## Abnahme vor dem Dauerbetrieb

- [ ] Native amd64-Ausführung und Installation über den Supervisor auf der Zielhardware testen. Ingress über Seitenleiste, Watchdog, Start nach Neustart und Wiederherstellung aus verschlüsseltem Backup prüfen.
- [ ] Normalen Login mit eigenem Konto einschließlich Weiterleitungen und eventuell zusätzlicher Bestätigung testen. Niemals Zugangsdaten in Issues einfügen.
- [ ] In der geschützten Ansicht Jahresauswahl, Frames, Schalter für kumulierte und witterungsbereinigte Werte, Zuordnung zur Wohnung, kWh und Sternchen an den tatsächlichen Portalwerten prüfen.
- [ ] Alle sichtbaren Jahre mit dem Portal vergleichen. Den Test bei fehlendem Monat, Nullwert, Prognose und einer Korrektur wiederholen. Auf Zeitverzögerung beim Umschalten achten.
- [ ] In einem frischen Home Assistant OS die Integration über den Marketplace hinzufügen. App-Installation bestätigen, im zweiten Tab anmelden und im ersten Tab Sensoren wählen. Ein einziges Gerät mit den gewählten Entitäten, Einheiten, Erkennung nach Neustart und Änderung der Auswahl prüfen.
- [ ] Kontrolltermin bei vorhandenem Vormonat sowie Verhalten bei verzögerten Portalwerten und nach einer Verbindungsunterbrechung beobachten.
