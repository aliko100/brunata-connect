# Prüfprotokoll

## App und Integration 1.0.0-RC1 · 1. Januar 2027

Im [Test von 0.9.1 bis 1.0.0-RC1](docs/qa/2027-01-01-stabilisierung-rc1.md) bestanden beim Kandidaten 257 Python- und 124 JavaScript-Tests. Der direkte Wechsel von 0.9.0, beide Reihenfolgen beim getrennten Update sowie die Kette über alle vier Zwischenversionen liefen in isolierten Home-Assistant-Profilen durch. Nach dem Wiederherstellen der gemeinsamen Testarchive stimmten Geräte, Einstellungen und Messwerte mit dem jeweiligen Sicherungszeitpunkt überein. Auch der direkte Wechsel von 0.5.1 mit anschließendem Neustart gelang.

Die Browserprüfung umfasst 808 Aufnahmen zum Kandidaten und 24 pro Zwischenstand. Beide Linux-Images bestanden den Starttest und die Python-Suite, AMD64 unter Emulation. Die [Abnahme vor dem Dauerbetrieb](#abnahme-vor-dem-dauerbetrieb) bleibt offen.

## App und Integration 0.9.0 · 1. Januar 2027

Die [Abnahme von 0.6.0 bis 0.9.0](docs/qa/2027-01-01-auswertung-090.md) enthält die Ergebnisse je Zwischenstand und den gemeinsamen Test von App, Integration und Lovelace-Karte. In 0.9.0 bestanden 221 Python- und 111 JavaScript-Tests. Der direkte Umstieg von 0.5.1 und die vier aufeinanderfolgenden Updates wurden in einer isolierten Home-Assistant-Instanz mit anschließendem Neustart geprüft. Beim getrennten Aktualisieren von App und Integration wurden beide Reihenfolgen durchgespielt.

Die visuelle Abnahme umfasst 742 Originalaufnahmen zu 0.9.0 und je 24 pro Zwischenstand. Beide Linux-Images wurden getestet, AMD64 unter Emulation. Ausstehende Praxistests stehen unter [Abnahme vor dem Dauerbetrieb](#abnahme-vor-dem-dauerbetrieb).

## App und Integration 0.5.1 · 1. Januar 2027

**24 abgeschlossene Messmonate und eine Prognose stimmen mit der bisherigen Auswertung überein.** Die zur selben Zeit vorliegenden sechs fachlichen Sensorwerte in Home Assistant passen ebenfalls. Der [Importvergleich](docs/qa/2027-01-01-importvergleich.md) beschreibt den Einzelabruf und die getrennten synthetischen Prüfungen.

| Prüffeld | Ergebnis |
| --- | --- |
| App und Integration | 186 Python-Tests und der Starttest ohne Browserpakete. Lokaler Anmeldungstest einschließlich HTTPS-Zertifikat, einmaliger Übermittlung, Jahresauswahl, Neustart und Fehler im letzten Jahr. |
| Oberfläche | 47 DOM-Tests in Node.js. Die [separate visuelle Abnahme](docs/qa/2027-01-01-abnahme-051.md) umfasst die unveränderte Oberfläche, die Karte und die Einbettung in Home Assistant. |
| Home Assistant | Core 2026.12.3 mit beiden Einrichtungswegen, WebSocket-Zugriffsprüfung und lokalem Neustart von 0.5.0 auf 0.5.1. Gerät, Auswahl, umbenannter Sensor, Leseschlüssel, Verlauf und Tarif blieben erhalten. |
| Container | Linux ARM64 in einer lokalen VM und AMD64 unter Emulation. Beide Images gebaut, je 186 Tests im Container, Startskript, nicht privilegierter App-Prozess, Zertifikate, Dateirechte und Ingress-Sperre geprüft. |
| Noch offen | Nativer AMD64-Lauf, Update der Zielinstallation über den Supervisor und ein späterer regulärer Portaltermin. |

## Lokal wiederholen

### App und Karte

Die folgenden Befehle beginnen im Projektstamm. Für die App genügen Python 3.12 und Zeitzonendaten. Der Test mit lokalem Zertifikat verwendet das Kommando `openssl`. Für die DOM-Prüfungen verwendet die CI Node.js 26 und das festgelegte Testpaket aus `qa/`.

```sh
cd brunata_connect
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
python - < tests/smoke.py
python ../dashboard/build.py --check
for file in app/static/*.js; do node --check "$file" || exit 1; done
node --check ../custom_components/brunata_connect/www/brunata-connect-card.js
(cd ../qa && npm ci --ignore-scripts && node --test *.test.cjs)
git diff --check
```

Die optionale statische Prüfung lautet `ruff check --select E9,F,I,B app tests experiments ../custom_components ../dashboard`. Die Tests verwenden ausschließlich synthetische Antworten und lokale Testserver. Der freiwillige [Einzeltest im Terminal](docs/qa/2027-01-01-direktabruf.md) ist davon getrennt.

### Container

Im Verzeichnis `brunata_connect/` ausführen. Die CI startet die Tests für beide Architekturen direkt im gebauten Image. Sie bindet schreibgeschützt nur die Testhilfen, das App-Icon und die Integration ein. Die App selbst bleibt die installierte Version im Container.

```sh
docker build -t brunata:test .
docker run --rm --network none -i --user brunata brunata:test python - < tests/smoke.py
```

### Home Assistant Core

Eine separate Umgebung mit Python 3.14 verwenden. In `brunata_connect/` ausführen. Der Upgradetest erwartet pro Argument einen intakten Quellbaum mit App und Integration im selben Projektordner. Die aktuelle Version und ihren Neustart ergänzt er selbst.

```sh
python3.14 -m venv .venv/ha
.venv/ha/bin/python -m pip install homeassistant==2026.12.3 aiohasupervisor==0.11.0
PYTHONPATH=. .venv/ha/bin/python -B tests/ha_core.py
PYTHONPATH=. .venv/ha/bin/python -B tests/ha_core.py --discovery
PYTHONPATH=. .venv/ha/bin/python -B tests/ha_dashboard.py
PYTHONPATH=. .venv/ha/bin/python -B tests/ha_upgrade.py --restore /pfad/0.9.0
PYTHONPATH=. .venv/ha/bin/python -B tests/ha_upgrade.py --restore /pfad/0.9.0 /pfad/0.9.1 /pfad/0.9.2 /pfad/0.9.3 /pfad/0.9.4
PYTHONPATH=. .venv/ha/bin/python -B tests/ha_upgrade.py /pfad/0.5.1
PYTHONPATH=. .venv/ha/bin/python -B tests/ha_upgrade.py /pfad/0.5.1 /pfad/0.6.0 /pfad/0.7.0 /pfad/0.8.0
```

Portal und Supervisor sind simuliert. Die Prüfung verwendet eine temporäre Instanz mit eigener Geräte- und Entitätsverwaltung. Beim Upgrade starten die Serverversionen nacheinander mit demselben lokalen Datenbestand. Das Netzwerkmodul des alten Importers ist im Wiederholungstest ersetzt. Ein Abruf wäre ein Testfehler. Geprüft werden auch Abschläge, Tarifwechsel und die einmalige Zustellung einer neuen Meldung nach einem Neustart. Der WebSocket-Test prüft Leserecht und Verweigerung mit lokaler Authentifizierung. Er registriert den Kartenbefehl direkt, daher bleibt die tatsächliche Kartenanzeige Teil der visuellen Prüfung.

Mit `--restore` sichert der Test vor dem Wechsel und nach dem ersten Start der Zielversion die geschlossene SQLite-Datei und den Core-Ordner `.storage` gemeinsam. Er verwendet die in der Core-Umgebung enthaltene Bibliothek `securetar` mit einem temporären Kennwort. Nach weiteren Messungen stellt er die beiden Stände in getrennten leeren Profilen wieder her. Neue Prozesse prüfen jeweils den passenden Code und Datenstand, die Identitäten und im Zielprofil die geschlossene Meldung. Das Testarchiv enthält nur die beiden Komponenten. Es ist kein einspielbares Supervisor-Backup.

### Visuelle Prüfung

Im Verzeichnis `brunata_connect/` mit der Python-3.12-Umgebung ausführen. Öffne die ausgegebene lokale Adresse in einem getrennten Browserprofil. Gib ausschließlich Testdaten ein. Strg+C beendet die Vorschau und verwirft Änderungen.

```sh
PYTHONPATH=. python -B tests/preview.py --help
PYTHONPATH=. python -B tests/preview.py --case dashboard
```

Die 35 Fälle enthalten unter anderem `setup`, `login-error`, `busy`, `sync-error`, `sensors-error`, `empty`, `missing`, `zero`, `full`, `long-tariff`, `comparison`, `payment-gap`, `weather` und `weather-partial`. Die Vorschau arbeitet mit einer festen Uhr, einem simulierten Portal, lokalen Beispielstationen und einer Datenbank im Arbeitsspeicher. Sie prüft keine produktive Einbettung. Verwende für die Karte zusätzlich eine isolierte Home-Assistant-Instanz mit demselben synthetischen Datenstand.

Prüfe alle acht Breiten und die Zustände aus [AGENTS.md](AGENTS.md). Halte die aufgezeichneten Ansichten mit Thema, Breite, Eingabemethode und Zoom fest. Eine unabhängige Sichtprüfung bewertet die Aufnahmen. Die DOM-Tests allein erkennen weder Beschnitt noch Kontrast- oder Touchprobleme.

## Abnahme vor dem Dauerbetrieb

- [ ] Native AMD64-Ausführung und Update über den Supervisor auf der Zielhardware nachweisen. Ingress über Seitenleiste, Watchdog, Start nach Neustart und Wiederherstellung aus einer Sicherung prüfen.
- [ ] Nach dem Update letzten Abrechnungsmonat, Jahressumme, Tarif, gezahlte Abschläge, nächste Ausführung und Kopplung prüfen.
- [ ] Den nächsten regulären Abruf sowie eine spätere Prognosekorrektur beobachten. Kontrolltermin bei vorhandenem Vormonat und Verhalten nach einer Verbindungsunterbrechung prüfen.
- [ ] In einem frischen Home Assistant OS die Integration über den Marketplace hinzufügen. App-Installation bestätigen, im zweiten Tab anmelden und im ersten Tab Sensoren wählen. Anzahl, Einheiten, Erkennung nach Neustart und Änderung der Auswahl prüfen.

## Frühere Prüfungen

Die folgenden Abschnitte dokumentieren den damaligen Stand. Die Berichte zu [0.3.0](docs/qa/2026-12-31-sensoren.md) und [0.2.1](docs/qa/2026-12-31-designreview.md) beschreiben frühere Einrichtungswege.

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
