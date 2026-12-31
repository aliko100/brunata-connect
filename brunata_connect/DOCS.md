# Installation und Betrieb

## Vor dem ersten Start

Du brauchst Home Assistant OS mit Supervisor und ein eigenes Konto für Köln/Hürth. Die App liest Heizenergie in kWh für die Wohnung. Die bekannte Ansicht weist keine einzelnen TELMETRIC-star-Heizkörper aus. Neue Installationen speichern die Werte zunächst nur in der App. Für die optionale MQTT-Ausgabe brauchst du einen als Supervisor-Dienst eingerichteten Broker und die MQTT-Integration mit Discovery-Präfix `homeassistant`.

1. Sichere Home Assistant und gegebenenfalls Mosquitto. Bei einem Wechsel von einem bisherigen MQTT-Publisher beachte zuerst die [Hinweise zur Migration](#mqtt-migration).
2. Prüfe im Portal den letzten tatsächlichen Monat und die Summe seit Januar. Deaktiviere dort für den Vergleich die kumulierte und die witterungsbereinigte Anzeige. Achte auf Sterne an Prognosen.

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

1. Beim ersten Start öffnet sich die Einrichtung. Falls du zuerst manuell prüfen möchtest, deaktiviere die Automatik unter **Zeitplan** und speichere die Änderung.
2. Gib Benutzername oder E-Mail und Passwort nur in der Ingress-Oberfläche ein. **Verbindung testen** prüft die Anmeldung und den Zugriff auf die Monatsdaten. Der Test speichert keine neuen Zugangsdaten oder Messwerte. „HTTP“ steht für direkt aus der Monatsantwort gelesene Daten, „Diagramm“ für die Auswertung im Browser.
3. **Speichern** hinterlegt den Zugang lokal. Wähle in **Verbrauch** den Befehl **Verlauf importieren** für alle erkannten Jahre. Das kann mehrere Minuten dauern. **Jetzt abrufen** berücksichtigt die aktive Ansicht und bei erkannter Jahresauswahl die letzten beiden Jahre.
4. Vergleiche Datum, Monat, Jahressumme und nach Möglichkeit einen Null- und einen Prognosemonat mit dem Portal. Überprüfe auch ein früheres Jahr. Aktiviere die Automatik nach der Prüfung und kontrolliere den nächsten Termin unter **Synchronisierung**.

## Verbrauch und Jahresvergleich

Oben steht der jüngste abgeschlossene Monat mit Messwert. Fehlt der direkte Vormonat, siehst du einen eigenen Hinweis. Der Zeitstempel des letzten erfolgreichen Abrufs kann neuer sein als der Messmonat. Die Jahressumme reicht von Januar bis zum angezeigten Monat. Als Vergleich dienen dieselben Monate des Vorjahres. Fehlt ein Monat, entfällt die betroffene Summe. Bei einer Vorjahressumme von 0 kWh ist keine prozentuale Änderung definiert.

Die Jahreswahl im **Monatsvergleich** gilt für das Diagramm und die Tabelle. Die Kennzahlen oben bleiben beim neuesten Stand. Beide Jahre verwenden dieselbe kWh-Skala ab null.

Mit **Tab** erreichst du den gewählten Monat. Die Pfeiltasten links und rechts wechseln den Monat. **Pos1** und **Ende** springen zum Januar und Dezember. Mit **Escape** blendest du die Details aus. Beim Zeigen mit der Maus siehst du eine Vorschau. Klicke oder tippe, um den Monat auszuwählen. Auf kleinen Bildschirmen kannst du auch die beiden Pfeile neben den Werten nutzen.

| Darstellung | Bedeutung |
| --- | --- |
| Breite und schmale Säulen | Ausgewähltes Jahr und Vorjahr |
| Schraffur | Vom Portal gelieferte Prognose. Ein Messwert hat Vorrang. |
| Ring an der Grundlinie | Tatsächlich 0 kWh. Ein gestrichelter Ring kennzeichnet eine Nullprognose. |
| Kreuz | Abgeschlossener Monat ohne Wert |
| Kurzer Strich | Noch offener Monat ohne Prognose |

Die aufklappbare Tabelle enthält die Zahlen und Zustände auch als Text. Die Jahresprognose erscheint beim jüngsten Messjahr, wenn es noch nicht abgeschlossen ist und für alle zwölf Monate Messungen oder Prognosen vorliegen. Beim Wechsel zu einem anderen Jahr verschwindet sie.

### Geschätzte Kosten

Unter **Einstellungen → Heiztarif** trägst du den Arbeitspreis in Cent je kWh und den monatlichen Grundpreis in Euro ein. Beide Angaben sind erforderlich. Null ist jeweils zulässig. Verwende höchstens sechs Vorkommastellen und ein Komma oder einen Punkt als Dezimalzeichen. Beim Arbeitspreis sind bis zu vier Nachkommastellen möglich, beim Grundpreis bis zu zwei. **Tarif entfernen** löscht die Preisangaben und erhält die Messwerte.

Für den Januar mit 100 kWh und den Februar mit 50 kWh bei 12,5 ct/kWh und 4,25 € Grundpreis ergeben sich für Februar 10,50 € und für beide Monate zusammen 27,25 €. Die App berechnet jeden angezeigten Zeitraum getrennt und rundet erst die jeweilige Summe auf Cent. Auch in einem Monat mit 0 kWh fällt der Grundpreis an.

Es gilt ein gemeinsamer, lokal gespeicherter Tarif für alle berücksichtigten Monate und alle Geräte, die diese App öffnen. Ein neuer Preis ändert auch die Schätzung für vergangene Monate. Bei einer Lücke zwischen Januar und dem jüngsten Messmonat entfällt der Gesamtbetrag. Prognosen fließen nicht in die Kosten ein. Die Schätzung bildet weder unterjährige Tarifwechsel noch die Verteilung weiterer Heizkosten ab und ersetzt keine Abrechnung. Tarif und Kosten werden nicht an MQTT oder die Geräteintegration übertragen.

Wenn du den Tarif auf einem anderen Gerät änderst, übernimmt ein geöffnetes Fenster die neuen Preise bei der nächsten Statusabfrage. Hast du dort bereits andere Werte eingetragen, bleibt dein Entwurf erhalten. Ein Hinweis informiert dich über die zwischenzeitliche Änderung. Die Übersicht verwendet weiterhin den zuletzt gespeicherten Tarif. Mit **Tarif speichern** übernimmst du beide Werte aus deinem Entwurf.

### Darstellung

Unter **Einstellungen → Darstellung** wählst du automatisch, hell oder dunkel. Automatisch übernimmt ein zugängliches Farbschema von Home Assistant und fällt sonst auf die Systemeinstellung zurück. Die Auswahl gilt für diesen Browser. Bei gesperrtem Browserspeicher gilt sie nur für die aktuelle Seite.

## Gerät ohne MQTT

1. Wähle unter **Einstellungen → Gerät & Sensoren** die Ausgabe **Gerät ohne MQTT** und speichere sie.
2. Installiere die Integration über HACS, sofern die passende Fassung dort verfügbar ist. Für diesen lokalen Stand kannst du den vollständigen Ordner `custom_components/brunata_connect` nach `/config/custom_components/brunata_connect` kopieren. Prüfe, dass dort direkt die Datei `manifest.json` liegt. Starte Home Assistant anschließend neu.
3. Erstelle in der App einen **Verbindungscode**. Kopiere ihn direkt und behandle ihn wie ein Passwort. Die App zeigt den Code nur nach der Erstellung an.
4. Öffne in Home Assistant **Einstellungen → Geräte & Dienste → Integration hinzufügen → BRUNATA Connect**. Gib den Code ein und wähle mindestens einen Sensor aus. Voreingestellt sind der letzte Verbrauchsmonat in kWh und die Jahressumme. Außerdem stehen Vorjahreszeitraum, prozentuale Änderung, Jahresprognose, Monatsbezeichnung und letzte Synchronisierung zur Auswahl.
5. Die Integration liest den gespeicherten Stand lokal im Minutentakt. Das löst keinen Portalabruf aus. Über **Konfigurieren** kannst du die Auswahl oder den Code ändern. Ein neuer Code oder ein Wechsel der Ausgabe macht den alten Code ungültig.

## Zeitplan und Störungen

Die Standardtermine liegen am 16. und 26. um 06:00 Uhr in Europe/Berlin. Die Eingabe ist auf die Tage 1 bis 28 begrenzt, damit jeder Termin in jedem Monat existiert. Die zweite Abfrage entfällt, wenn ein tatsächlicher Vormonatswert vorliegt. Die Zeitzone muss ein gültiger IANA-Name sein. Die interne Prüfung alle 15 Sekunden greift nur lokal auf SQLite zu.

Kennt dein Browser die gewählte Zeitzone nicht, zeigt die App Abrufzeiten und Protokolleinträge in koordinierter Weltzeit an. Du erkennst das am Zusatz **UTC**. Die geplanten Abrufe richten sich weiterhin nach der gespeicherten Zeitzone.

Nach dem Neustart wird der letzte relevante versäumte Termin aus dem laufenden oder vorigen Monat nachgeholt. Beim erstmaligen Speichern von Zugang oder Zeitplan werden frühere Termine übersprungen. Ein manueller Abruf ist auch bei ausgeschalteter Automatik möglich. Ein technischer Fehler bei einem geplanten Abruf löst höchstens zwei Wiederholungen nach 15 und weiteren 60 Minuten aus. Ein Abruf hat fünf Minuten Zeit. Bei erkanntem Anmeldefehler bleibt die Automatik gesperrt. Prüfe das Login im Portal und speichere die korrigierten Daten erneut. Es gibt keine Umgehung zusätzlicher Anmeldebestätigungen.

Bei einem Formatfehler werden keine neuen Daten übernommen. Die App liest Kalenderjahre als vollständigen Datumsbereich oder Jahreszahl und verarbeitet Zeitstempel und deutsche Monatsnamen. Beim Jahreswechsel wartet sie auf das passende Diagramm. Andere Auswahlfelder, abweichende Abrechnungsperioden, zusätzliche Domains, verzögert aktualisierte Diagramme oder anders markierte Prognosen können Anpassungen erfordern. Unbeschriftete oder benutzerdefinierte Schalter für Bereinigungen sind nicht zuverlässig erkennbar. Kontrolliere diese Punkte bei der Live-Abnahme. Übermittle zur Fehlersuche keine vollständigen Seiten, Cookies oder Netzwerkprotokolle.

## Protokoll in Home Assistant

Öffne **Einstellungen → Apps → BRUNATA Connect → Protokoll**. Die App schreibt direkt in den Container-Log. Die Zeitstempel mit Z sind UTC. Der kurze Code in den eckigen Klammern verbindet die Meldungen desselben Abrufs. Hintergrundmeldungen wie die MQTT-Bestätigung tragen ein Minuszeichen.

Für die Diagnose einmal **Verbindung testen** ausführen und das Protokoll aktualisieren. Der Test liest das Portal ohne Messwerte zu speichern oder an MQTT zu senden. Ein Wechsel von HTTP zum Diagramm kann normal sein. Entscheidend ist das Ergebnis am Ende des Abrufs. Bei einem Fehler zeigen die Zeilen davor unter anderem den HTTP-Status, die Anzahl der Zeiträume und die Erkennung von Datenblöcken, Diagrammen und SVG-Beschriftungen. Für einen vollständigen Abgleich danach **Verlauf importieren** wählen.

Die App protokolliert weder Login-Daten noch Cookies, Antworttexte, vollständige URLs oder kWh-Werte. Bei einem fehlgeschlagenen Abruf öffnet **Fehlerprotokoll öffnen** die zuletzt gespeicherten Meldungen in den Einstellungen. Der daneben angezeigte Abrufzeitpunkt bezieht sich auf den letzten Erfolg.

## Korrektur der Monatszuordnung ab 0.1.3

Bei vorhandenen Daten aus älteren Versionen lädt die App einmalig alle verfügbaren Jahre neu, wenn die Automatik eingeschaltet und das Konto freigegeben ist. Ein erneuter Import ersetzt die alten Werte erst, wenn für jedes zuvor gespeicherte Jahr mindestens genauso viele Ist-Werte vorliegen. Die alte Tabelle bleibt als readings_before_013 in derselben SQLite-Datei erhalten. Bei einem Fehler bleiben die alten Daten unverändert und die MQTT-Ausgabe pausiert. In diesem Fall oder bei deaktivierter Automatik **Verlauf importieren** wählen. Ein Verbindungstest ändert keine Daten.

Die Monatsnamen auf der Diagrammachse haben Vorrang bei der Auswertung im Browser. Zeitstempel werden unabhängig von der Zeitzone des Servers in Europe/Berlin ausgewertet. MQTT dient nur der Übertragung an Home Assistant. Die Messdaten liegen lokal in SQLite. Die Reparatur verändert keine früheren Recorder-Einträge.

## MQTT-Migration

Bei vorhandenen Daten aus der bisherigen MQTT-App bleibt MQTT beim Umstieg vorausgewählt. Prüfe vor dem ersten Import den Modus. Sichere die bisherigen Sensorzustände und retained Nachrichten für Konfiguration und Zustand lokal. Sie können private Verbräuche enthalten. Pausiere einen bisherigen Publisher, damit nur eine Quelle dasselbe State-Topic beschreibt. Lösche keine Geräte, Entitäten oder Discovery-Nachrichten.

Wähle bei Bedarf **Einstellungen → Gerät & Sensoren → MQTT Discovery** und speichere die Ausgabe. Die App bezieht die Broker-Zugangsdaten vom Supervisor. Bei **MQTT offline** prüfe Mosquitto und seine Registrierung als Dienst. Kontrolliere nach dem Import unter **Geräte & Dienste → MQTT**, ob die beiden Entitäten ohne Duplikate vorhanden sind. Bei Abweichungen stoppe die App und stelle die vorige Quelle wieder her.

| Entität | Discovery-Topic |
| --- | --- |
| sensor.brunata_koeln_heizung_jahr | homeassistant/sensor/brunata_koeln/heizung_jahr/config |
| sensor.brunata_koeln_heizung_monat | homeassistant/sensor/brunata_koeln/heizung_monat/config |

Die Unique ID entspricht jeweils dem Teil nach `sensor.`. Gerät ist `brunata_koeln_uvi`. Beide lesen `brunata_koeln/uvi/heizung`. Die App abonniert zunächst alle drei Topics. Während des Verbindungsaufbaus empfangene Discovery-Konfigurationen bleiben bestehen. Für fehlende Konfigurationen sendet sie nach einer Sekunde die bekannten IDs, energy und kWh. Die Konfigurationen sollten deshalb retained verfügbar sein. Der Zustand wird mit QoS 1 und retain gesendet. Geht die Verbindung verloren, wird sie unabhängig vom Portal erneut aufgebaut.

Erkennt die App beim Verbinden einen neueren retained Stand oder dort enthaltene Monate, die lokal fehlen, hält sie die Veröffentlichung zurück. Prüfe dann das Fehlerprotokoll und importiere den vollständigen Verlauf. Bei **MQTT · Übertragung ausstehend** ist der lokale Import noch nicht als gesendet bestätigt.

Wenn du von MQTT auf eine andere Ausgabe wechselst oder die lokalen Daten zurücksetzt, beendet die App den alten Sendeauftrag. Nach der Bestätigung übergibt sie daraus keine weiteren Nachrichten an den MQTT-Client. Bereits übergebene Nachrichten können noch eintreffen. Auf dem Broker gespeicherte Nachrichten bleiben bestehen.

- **last_month** und **last_month_period** bezeichnen den letzten verfügbaren abgeschlossenen Ist-Monat. **through** ist dessen letzter Kalendertag.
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

**Zugangsdaten löschen** entfernt die lokale Anmeldung. Messwerte, Tarif und vorhandene Sicherungen bleiben erhalten. Zum Kontowechsel nach dem Löschen zusätzlich **Lokale Daten zurücksetzen** wählen. Das entfernt die lokale Historie, Tarif, Gerätekopplung, Fehlerprotokoll und Einstellungen. Alte MQTT-Daten bleiben unverändert. Kontrolliere die Zuordnung vor jedem Kontowechsel.

Sobald ohne gespeicherten Zugang noch Daten oder Einstellungen vorhanden sind, kannst du die App zurücksetzen. Das gilt auch bei einer begonnenen Einrichtung ohne erste Messung, etwa nach Auswahl der Geräteausgabe. Bei einer leeren Installation ist die Aktion ausgeblendet.

Für die Rücknahme App stoppen, automatischen Start ausschalten und den vorherigen Publisher mit seinen gesicherten Einstellungen und Nachrichten wiederherstellen. Die App löscht beim Stoppen keine MQTT-Entitäten. Vor einem Update eine Sicherung anlegen, den Store aktualisieren und anschließend den letzten Monat und die nächsten Termine prüfen.
