# Prüfprotokoll · 21. Dezember 2026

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

## Reproduzieren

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

Der Browser-Test verwendet standardmäßig ein simuliertes Diagrammobjekt. Für die zusätzliche Prüfung mit der echten Bibliothek vor dem Test HIGHCHARTS_JS auf den absoluten Pfad einer lokalen highcharts.js der Version 10.3.3 setzen. Die Bibliothek wird nicht mitgeliefert. CHROMIUM kann auf einen installierten Chromium-Browser zeigen. Die CI ist eingerichtet, wurde auf GitHub bisher nicht ausgeführt.

## Abnahme vor dem Dauerbetrieb

- [ ] Native amd64-Ausführung und Installation über den Supervisor auf der Zielhardware testen. Ingress über Seitenleiste, Watchdog, Start nach Neustart und Wiederherstellung aus verschlüsseltem Backup prüfen.
- [ ] Normalen Login mit eigenem Konto einschließlich Weiterleitungen und eventuell zusätzlicher Bestätigung testen. Niemals Zugangsdaten in Issues einfügen.
- [ ] In der geschützten Ansicht Jahresauswahl, Frames, Schalter für kumulierte und witterungsbereinigte Werte, Zuordnung zur Wohnung, kWh und Sternchen an den tatsächlichen Portalwerten prüfen.
- [ ] Alle sichtbaren Jahre mit dem Portal vergleichen. Den Test bei fehlendem Monat, Nullwert, Prognose und einer Korrektur wiederholen. Auf Zeitverzögerung beim Umschalten achten.
- [ ] Supervisor-Dienst und Mosquitto mit den gesicherten Bestandsnachrichten prüfen. Identische IDs, Namen und Gerät, keine Duplikate oder Verbrauchsspitzen, unveränderte Discovery-Konfiguration und vollständiger Verlauf.
- [ ] Kontrolltermin bei vorhandenem Vormonat sowie Verhalten nach Broker-Ausfall und Neustart unter realen Bedingungen beobachten.
