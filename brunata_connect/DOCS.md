# Installation und Betrieb

## Vor dem ersten Start

Du brauchst Home Assistant OS mit Supervisor, einen laufenden Mosquitto-Broker, die eingerichtete MQTT-Integration mit Discovery-Präfix `homeassistant` und ein eigenes Konto für Köln/Hürth. Die App liest Heizenergie in kWh für die Wohnung. Einzelne TELMETRIC-star-Heizkörper lassen sich mit der bekannten Ansicht nicht getrennt auslesen.

1. Sichere Home Assistant einschließlich Mosquitto. Notiere die aktuellen Zustände der beiden Sensoren. Bewahre vorhandene retained MQTT-Nachrichten für Konfiguration und Zustand lokal auf. Sie können private Verbrauchsdaten enthalten.
2. Prüfe, dass nur eine Quelle dasselbe State-Topic beschreibt. Pausiere einen bisherigen Publisher vor dem ersten Import. Lösche keine Geräte, Entitäten oder Discovery-Nachrichten.
3. Prüfe im Portal den letzten tatsächlichen Monat und die Summe seit Januar. Deaktiviere dort für den Vergleich die kumulierte und die witterungsbereinigte Anzeige. Achte auf Sterne an Prognosen.

## Installation als benutzerdefiniertes Repository

1. Verwende die Adresse `https://github.com/aliko100/brunata-connect`. Ein lokaler Mac-Pfad oder ein ZIP-Link genügt für diese Installationsart nicht.
2. Gehe als Administrator zu **Einstellungen → Apps → App-Store**. In älteren Versionen heißt der Bereich Add-ons.
3. Öffne das Menü oben rechts und wähle **Repositories**. Füge die Git-URL hinzu, schließe das Fenster und aktualisiere den Store.
4. Öffne **BRUNATA Connect → Installieren**. Der Supervisor baut das Image lokal. Für Debian, Chromium und die Python-Pakete werden Internetzugriff, freier Speicher und beim ersten Build etwas Zeit benötigt.
5. Aktiviere **Beim Booten starten** und **Watchdog**. Aktiviere auf Wunsch **In der Seitenleiste anzeigen**. Starte die App und öffne die Weboberfläche. Der Schutzmodus bleibt aktiv. Es muss kein Port freigegeben werden.

## Lokaler Test ohne Git-Server

Entpacke das lokale Installationspaket. Kopiere den Ordner **brunata_connect** über einen vorhandenen Zugriff auf die Home-Assistant-Freigabe **addons**. Im System muss die Datei `/addons/brunata_connect/config.yaml` liegen. Aktualisiere den App-Store und installiere unter **Lokale Apps**. Fahre ab Schritt 5 fort.

Lokale und per Git installierte Apps erhalten verschiedene Supervisor-IDs. Betreibe sie nicht gleichzeitig. Sichere vor einem Wechsel den Verlauf. Eine automatische Übernahme zwischen diesen Installationsarten ist nicht implementiert.

## Konto und erster Abgleich

1. Die Anzeige **MQTT online** bestätigt eine Verbindung zum Broker. Bei „offline“ zuerst Mosquitto und seine Registrierung als Supervisor-Dienst prüfen. Die App verwendet dessen Zugangsdaten automatisch.
2. Falls du zuerst manuell prüfen möchtest, deaktiviere die Automatik und speichere den Zeitplan.
3. Gib Benutzername oder E-Mail und Passwort nur in der Ingress-Oberfläche ein. **Verbindung testen** versucht die normale Anmeldung und prüft, ob die Diagrammdaten lesbar sind. Die Meldung „HTTP“ steht für direkt aus der Monatsantwort gelesene Daten. „Diagramm“ steht für die Auswertung im Browser. Beide Wege verwenden dieselbe normale Anmeldung in Chromium. Der Test speichert keine neuen Zugangsdaten und veröffentlicht keine neuen Messwerte.
4. **Speichern** hinterlegt die Zugangsdaten lokal. Wähle **Verlauf importieren** für alle erkannten Jahre. Dieser Schritt kann mehrere Minuten dauern und veröffentlicht nach Erfolg automatisch an MQTT. **Jetzt abrufen** berücksichtigt die aktive Ansicht und bei erkannter Jahresauswahl die letzten beiden Jahre.
5. Vergleiche Datum, Monat, Jahressumme und mindestens einen Null- und einen Prognosemonat mit dem Portal, soweit vorhanden. Wähle im Diagramm ein früheres Jahr. Ein Strich bedeutet fehlend. Die Zahl 0 ist ein tatsächlicher Wert.
6. Prüfe unter **Einstellungen → Geräte & Dienste → MQTT** die beiden bestehenden Entitäten. Stelle sicher, dass keine zusätzlichen Entitäten mit Suffix _2 erschienen sind. Bei Abweichungen stoppe die App und stelle die bisherige Quelle wieder her.
7. Aktiviere die Automatik nach der Prüfung und kontrolliere den angezeigten nächsten Termin.

## Zeitplan und Störungen

Die Standardtermine liegen am 16. und 26. um 06:00 Uhr in Europe/Berlin. Die Eingabe ist auf die Tage 1 bis 28 begrenzt, damit jeder Termin in jedem Monat existiert. Die zweite Abfrage entfällt, wenn ein tatsächlicher Vormonatswert vorliegt. Die Zeitzone muss ein gültiger IANA-Name sein. Die interne Prüfung alle 15 Sekunden greift nur lokal auf SQLite zu.

Nach dem Neustart wird der letzte relevante versäumte Termin aus dem laufenden oder vorigen Monat nachgeholt. Beim erstmaligen Speichern von Zugang oder Zeitplan werden frühere Termine übersprungen. Ein manueller Abruf ist auch bei ausgeschalteter Automatik möglich. Ein technischer Fehler bei einem geplanten Abruf löst höchstens zwei Wiederholungen nach 15 und weiteren 60 Minuten aus. Ein Abruf hat fünf Minuten Zeit. Bei erkanntem Anmeldefehler bleibt die Automatik gesperrt. Prüfe das Login im Portal und speichere die korrigierten Daten erneut. Es gibt keine Umgehung zusätzlicher Anmeldebestätigungen.

Bei einem Formatfehler werden keine neuen Daten übernommen. Die App liest Kalenderjahre als vollständigen Datumsbereich oder Jahreszahl und verarbeitet Zeitstempel und deutsche Monatsnamen. Beim Jahreswechsel wartet sie auf das passende Diagramm. Andere Auswahlfelder, abweichende Abrechnungsperioden, zusätzliche Domains, verzögert aktualisierte Diagramme oder anders markierte Prognosen können Anpassungen erfordern. Unbeschriftete oder benutzerdefinierte Schalter für Bereinigungen sind nicht zuverlässig erkennbar. Kontrolliere diese Punkte bei der Live-Abnahme. Übermittle zur Fehlersuche keine vollständigen Seiten, Cookies oder Netzwerkprotokolle.

## Protokoll in Home Assistant

Öffne **Einstellungen → Apps → BRUNATA Connect → Protokoll**. Die App schreibt direkt in den Container-Log. Die Zeitstempel mit Z sind UTC. Der kurze Code in den eckigen Klammern verbindet die Meldungen desselben Abrufs. Hintergrundmeldungen wie die MQTT-Bestätigung tragen ein Minuszeichen.

Für die Diagnose einmal **Verbindung testen** ausführen und das Protokoll aktualisieren. Der Test liest das Portal ohne Messwerte zu speichern oder an MQTT zu senden. Ein Wechsel von HTTP zum Diagramm kann normal sein. Entscheidend ist das Ergebnis am Ende des Abrufs. Bei einem Fehler zeigen die Zeilen davor unter anderem den HTTP-Status, die Anzahl der Zeiträume und die Erkennung von Datenblöcken, Diagrammen und SVG-Beschriftungen. Für einen vollständigen Abgleich danach **Verlauf importieren** wählen.

Die App protokolliert weder Login-Daten noch Cookies, Antworttexte, vollständige URLs oder kWh-Werte. Die letzten Fehler stehen weiterhin in der Weboberfläche.

## Korrektur der Monatszuordnung ab 0.1.3

Bei vorhandenen Daten aus älteren Versionen lädt die App einmalig alle verfügbaren Jahre neu, wenn die Automatik eingeschaltet und das Konto freigegeben ist. Ein erneuter Import ersetzt die alten Werte erst, wenn für jedes zuvor gespeicherte Jahr mindestens genauso viele Ist-Werte vorliegen. Die alte Tabelle bleibt als readings_before_013 in derselben SQLite-Datei erhalten. Bei einem Fehler bleiben die alten Daten unverändert und die MQTT-Ausgabe pausiert. In diesem Fall oder bei deaktivierter Automatik **Verlauf importieren** wählen. Ein Verbindungstest ändert keine Daten.

Die Monatsnamen auf der Diagrammachse haben Vorrang bei der Auswertung im Browser. Zeitstempel werden unabhängig von der Zeitzone des Servers in Europe/Berlin ausgewertet. MQTT dient nur der Übertragung an Home Assistant. Die Messdaten liegen lokal in SQLite. Die Reparatur verändert keine früheren Recorder-Einträge.

## MQTT-Migration

| Entität | Discovery-Topic |
| --- | --- |
| sensor.brunata_koeln_heizung_jahr | homeassistant/sensor/brunata_koeln/heizung_jahr/config |
| sensor.brunata_koeln_heizung_monat | homeassistant/sensor/brunata_koeln/heizung_monat/config |

Die Unique ID entspricht jeweils dem Teil nach `sensor.`. Gerät ist `brunata_koeln_uvi`. Beide lesen `brunata_koeln/uvi/heizung`. Die App abonniert zunächst alle drei Topics. Während des Verbindungsaufbaus empfangene Discovery-Konfigurationen bleiben bestehen. Für fehlende Konfigurationen sendet sie nach einer Sekunde die bekannten IDs, energy und kWh. Die Konfigurationen sollten deshalb retained verfügbar sein. Der Zustand wird mit QoS 1 und retain gesendet. Geht die Verbindung verloren, wird sie unabhängig vom Portal erneut aufgebaut.

Erkennt die App beim Verbinden einen neueren retained Stand oder dort enthaltene Monate, die lokal fehlen, hält sie die Veröffentlichung zurück. Prüfe dann das Fehlerprotokoll und importiere den vollständigen Verlauf. Bei **MQTT · ausstehend** ist der lokale Import noch nicht als gesendet bestätigt. Ein älterer Publisher darf nicht parallel weiterlaufen.

- **last_month** und **last_month_period** bezeichnen den letzten verfügbaren abgeschlossenen Ist-Monat. **through** ist dessen letzter Kalendertag. Die erste Karte zeigt ausdrücklich den direkten Vormonat, auch wenn dieser fehlt.
- **year** bezeichnet das Jahr dieses Datenstands. **year_to_date** summiert Januar bis Datenstand. **prior_year_same_period** bildet dieselben Monate im Vorjahr ab. Bei Lücken bleibt die jeweilige Summe null im JSON-Sinn. **change_percent** benötigt eine vollständige Basis und einen von null verschiedenen Vorjahreswert.
- **monthly_kwh** enthält ausschließlich Ist-Werte je YYYY-MM. Die App aktualisiert Korrekturen und bewahrt frühere Werte, wenn ein Abruf sie auslässt.
- **forecast_year** summiert tatsächliche und ausdrücklich als Prognose erkannte Werte nur bei vollständiger Jahresabdeckung und offenem Jahr. Das dynamische Feld **forecast_YYYY** führt für 2026 das bisherige forecast_2026 weiter. **forecast_december** ist die Dezemberprognose. Fehlende Prognosen bleiben leer.
- **source**, **sync_mode**, **sync_date** und **sync_at** dokumentieren Quelle, Abrufart, lokales Datum und genauen Zeitpunkt.

### Statistik und Energie-Dashboard

Die Monats- und Jahressummen sind zeitversetzt veröffentlichte Periodenwerte mit möglichen Korrekturen. Sie werden ohne state_class gesendet. Das Energie-Dashboard sollte daraus keine Zählerdifferenzen erzeugen. MQTT setzt beim Empfang den aktuellen Zeitpunkt. Der Verlauf bleibt in SQLite und als JSON erhalten. Die App schreibt keine rückdatierten Recorder-Statistiken. Für eine spätere Erweiterung wäre ein separater Import über eine Home-Assistant-Integration mit periodengerechten externen Statistiken und Korrekturlogik nötig. Prognosen gehören nicht in diesen Import.

## Sicherheit, Backups und Rücknahme

Die Weboberfläche akzeptiert nur den Supervisor als direkten Netzwerkpartner. Schreibzugriffe erfordern JSON und einen CSRF-Header. Der Browser verwendet die reguläre HTTPS-Prüfung, einen flüchtigen Kontext und auf die Kölner Domain begrenzte Anfragen. Playwright startet Chromium mit seiner üblichen Container-Konfiguration ohne zusätzliche Chromium-Sandbox. Die App läuft ohne privilegierte Hostrechte. Halte die App und das Basisimage aktuell.

Die SQLite-Datei unter `/data/brunata/connect.sqlite` enthält Verbrauch und das für die Anmeldung benötigte Passwort lokal im Klartext. Das Verzeichnis hat Modus 0700 und die Datenbank 0600. Beschränke den Zugriff auf Ingress, System und Sicherungen auf vertrauenswürdige Personen. MQTT-Abonnenten mit Leserecht können Verbrauch und Historie sehen.

Nimm die App in Home-Assistant-Sicherungen auf. Die Sicherung enthält die Zugangsdaten. Verwende verschlüsselte Backups, verwahre den Wiederherstellungsschlüssel getrennt und prüfe eine Wiederherstellung zunächst isoliert. Nach dem Wiederherstellen können automatische Abfragen wieder anlaufen.

**Zugangsdaten löschen** entfernt das lokale Login. Messwerte und bereits vorhandene Sicherungen bleiben erhalten. Zum Kontowechsel nach dem Löschen zusätzlich **Lokale Daten zurücksetzen** wählen. Das entfernt die lokale Historie und Einstellungen. Alte MQTT-Daten bleiben unverändert. Kontrolliere die Zuordnung vor jedem Kontowechsel.

Für die Rücknahme App stoppen, automatischen Start ausschalten und den vorherigen Publisher mit seinen gesicherten Einstellungen und Nachrichten wiederherstellen. Die App löscht beim Stoppen keine MQTT-Entitäten. Vor einem Update eine Sicherung anlegen, den Store aktualisieren und anschließend den letzten Monat und die nächsten Termine prüfen.
