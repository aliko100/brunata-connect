# Prüfprotokoll

## App 0.2.1 · Lokaler Stand vom 31. Dezember 2026

**100 von 100 Tests bestanden.** Der Ausgangsstand enthielt 20 Tests. Die App wurde lokal mit synthetischen Konten, Tarifen und Verbräuchen geprüft. Der [Design- und Abnahmebericht](docs/qa/2026-12-31-designreview.md) enthält die Ergebnisse der unabhängigen Prüfungen. Die Prüfung unter Supervisor und mit einem echten Konto steht aus.

| Bereich | Geprüft |
| --- | --- |
| Daten und Tarif | Januar und Vorjahr, spätester Ist-Monat, fehlender Vormonat, 0 kWh, Vorrang von Ist-Werten vor Prognosen, offene Monate, Tarif mit zwei Preisbestandteilen, Dezimalformate, Cent-Rundung, Löschen, Reset mit erneutem Import und Neustart |
| Abruf | Kalenderkorrektur, Login-Fehler, HTTP-Konflikt, Wartestatus, Wiederholung, Wiederanlauf und Ausfall der Verbindung |
| Weboberfläche | Einrichtung, Import, Einstellungen, verzögerte Antworten, Teileinrichtung ohne gespeicherten Zugang, Entwürfe während des Speicherns, Anmeldung und Löschung, Tarifwechsel in zwei geöffneten Fenstern mit und ohne Entwurf, gleichzeitiger Eingabefehler, Zeitplan, Sensorenausgabe und Farbschema |
| Browser | Chrome 159.0.8154.113 und Playwright-WebKit 27.2 auf macOS. 76 bzw. 62 vollständige Aufnahmen mit Layoutmessung und axe-core 4.14.1. Die acht festgelegten Breiten wurden pro Engine hell und dunkel geprüft. |
| Darstellung | Touch, Tastatur, Maus, Wechsel des Diagrammjahrs, Monatsdetails und Tabelle. Chrome zusätzlich mit 125, 150, 200 und 400 % Seitenzoom, verdoppelter Standardschrift sowie erzwungenen Farben in beiden Modi |
| Einbettung | Reale lokale HTTP-Server, relativer Ingress-Sitzungspfad, isolierter Eltern-Frame, verweigerter Browserspeicher, reduzierter Bewegungsumfang und Farbschemawechsel in einem zugänglichen Test-Host |
| Ausgabe | Temporärer lokaler aMQTT-Broker, Discovery und retained Zustand. Separater Test mit verzögerter Quittung bei Wechsel der Ausgabe und Reset. Geräteabruf vor und nach Kopplung, erlaubte Messfelder und Widerruf des Codes. Keine Preise im Sensorvertrag. |
| Portal und Start | Synthetische HTML-, SVG- und Diagrammdaten. Zusätzlicher Durchlauf mit lokalem Highcharts 10.3.3. Smoke-Test am lokalen App-Server in Chrome. |
| Statisch | Ruff mit E9, F, I und B für App und Tests, JS-Syntax, YAML, JSON, TOML sowie Git-Diff |

Die Zeitzone `Factory` war in der lokalen Zeitzonendatenbank und in Chrome verfügbar. Die verwendete WebKit-Version lehnte sie ab. Die Prüfung kontrolliert, dass letzter und nächster Abruf sowie Protokollzeiten in diesem Fall als UTC erkennbar sind. Ein weiterer Browsertest erzeugt gezielt eine unbekannte Zone, damit die Kontrolle auch bei übereinstimmenden Zeitzonendaten greift.

Als zusätzlicher Durchlauf wurde jeweils in WebKit und Chrome ein gespeicherter Testzugang gelöscht, die App zurückgesetzt, ein neuer Zeitplan mit deaktivierter Automatik gespeichert, der Tarif eingerichtet und der erste Import mit einem zweiten Testkonto ausgeführt. Auch nach dem Neustart des Servers mit derselben temporären Datenbank blieben die 150 kWh und 27,25 € sichtbar. Die simulierte Portalabfrage lief pro Browser genau einmal.

### Lokal wiederholen

Im Verzeichnis `brunata_connect/` mit Python 3.12 ausführen. Für die dokumentierten Läufe wurden Python 3.12.16 und Playwright 1.66.1 verwendet. `CHROMIUM` kann auf ein vorhandenes Chrome- oder Chromium-Binary zeigen. Für den lokalen Smoke-Test muss der Pfad gesetzt sein.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m playwright install chromium webkit
python -m unittest discover -s tests -v
node --check app/static/app.js
node --check app/static/chart.js
ruff check --select E9,F,I,B app tests
git diff --check
```

Ruff und Node sind lokale Entwicklungswerkzeuge. Für die zusätzliche Portalprüfung kann `HIGHCHARTS_JS` auf eine lokale `highcharts.js` der Version 10.3.3 gesetzt werden. Das Projekt liefert die Bibliothek nicht aus. Für den Smoke-Test auf dem lokalen Computer kann der Browserpfad auch aus Playwright übernommen werden.

```sh
export CHROMIUM="${CHROMIUM:-$(python -c 'from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    print(p.chromium.executable_path)')}"
python - < tests/smoke.py
```

### Visuelle Prüfung mit eigenen Testverzeichnissen

```sh
qa_dir="$(mktemp -d)"
npm install --prefix "$qa_dir" --ignore-scripts --no-audit --no-fund axe-core@4.14.1
axe="$qa_dir/node_modules/axe-core/axe.min.js"
python tests/visual_qa.py --output "$qa_dir/chrome" --axe "$axe"
python tests/visual_qa.py --output "$qa_dir/webkit" --engine webkit --axe "$axe"
```

Ohne `--axe` laufen die Layout- und Interaktionsprüfungen separat. Der Test startet die echten App-Routen auf Loopback ohne Hintergrundjob und mit einer SQLite-Datenbank im Arbeitsspeicher. Er beendet sich bei festgestellten Fehlern mit einem Fehlercode. Zu den automatischen Prüfungen gehören horizontale Überbreite, überlappende Textbereiche, geteilte Zahlen, zu kleine Ziele, abgeschnittene Auswahltexte und die Stabilität nach einer Statusabfrage. Unter macOS wird für die Tastaturnavigation in WebKit auch die Wahltaste verwendet.

Alle PNGs neben der jeweiligen `layout.json` sichten. Bei einer Korrektur neu aufnehmen. Prüfen, ob der gewählte Monat und seine Werte zusammenpassen, der Fokus sichtbar bleibt und die komplette Seite abgebildet ist. Eine automatische Prüfung erfasst nur einen Teil der Anforderungen an die Barrierefreiheit.

### Grenzen vor einer Veröffentlichung

Für diesen Stand war lokal keine Container-Laufzeit verfügbar. Die historischen Docker-Ergebnisse unten beziehen sich ausschließlich auf 0.1.0. Für die Freigabe auf der Zielhardware gelten die [offenen Betriebspunkte](#abnahme-vor-dem-dauerbetrieb). Zusätzlich die optionale Geräteintegration mit einem Testgerät, neuer Kopplung, Sensorauswahl und Wechsel der Ausgabe unter Home Assistant prüfen. Erzwungene Farben und Touch wurden im Browser emuliert. Ein Test mit physischem Mobilgerät, einem Screenreader und eigenen HA-Themes steht aus.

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
- [ ] Supervisor-Dienst und Mosquitto mit den gesicherten Bestandsnachrichten prüfen. Identische IDs, Namen und Gerät, keine Duplikate oder Verbrauchsspitzen, unveränderte Discovery-Konfiguration und vollständiger Verlauf.
- [ ] Kontrolltermin bei vorhandenem Vormonat sowie Verhalten nach Broker-Ausfall und Neustart unter realen Bedingungen beobachten.
