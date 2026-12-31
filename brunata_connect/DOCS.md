# Installation und Betrieb

## Vor dem ersten Start

Du brauchst Home Assistant OS mit Supervisor und einen Zugang zum BRUNATA-METRONA-Portal Köln/Hürth. Die App importiert monatliche Heizenergie für eine Wohnung in kWh. Einzelne Heizkörper sind in dieser Ansicht nicht enthalten.

Für die Sensoren gehören zwei Teile zusammen. Die **App** liest das Portal und zeigt den Verlauf. Die **Integration** legt in Home Assistant das Gerät mit den ausgewählten Sensoren an. Verwende beide in Version **0.3.0**. Die Verbrauchsübersicht funktioniert schon vor dem Verbinden.

Bei einem Update oder einer Neuinstallation mit vorhandenen Daten zuerst eine [Sicherung](#sicherheit-backups-und-rücknahme) anlegen. Den bisherigen Übertragungsweg erläutert der [Hinweis zum Umstieg](#umstieg-von-02x).

## Installation als benutzerdefiniertes Repository

1. Verwende die Adresse `https://github.com/aliko100/brunata-connect`. Ein lokaler Mac-Pfad oder ein ZIP-Link genügt für diese Installationsart nicht.
2. Gehe als Administrator zu **Einstellungen → Apps → App-Store**. In älteren Versionen heißt der Bereich Add-ons.
3. Öffne das Menü oben rechts und wähle **Repositories**. Füge die Git-URL hinzu, schließe das Fenster und aktualisiere den Store.
4. Öffne **BRUNATA Connect → Installieren**. Der Supervisor baut das Image lokal. Für Debian, Chromium und die Python-Pakete werden Internetzugriff, freier Speicher und beim ersten Build etwas Zeit benötigt.
5. Aktiviere **Beim Booten starten** und **Watchdog**. Aktiviere auf Wunsch **In der Seitenleiste anzeigen**. Starte die App und öffne die Weboberfläche. Der Schutzmodus bleibt aktiv. Es muss kein Port freigegeben werden.

## Lokaler Test ohne Git-Server

Entpacke das lokale Installationspaket. Kopiere den Ordner **brunata_connect** über einen vorhandenen Zugriff auf die Home-Assistant-Freigabe **addons**. Im System muss die Datei `/addons/brunata_connect/config.yaml` liegen. Aktualisiere den App-Store und installiere unter **Lokale Apps**. Fahre ab Schritt 5 fort.

Lokale und per Git installierte Apps erhalten verschiedene Supervisor-IDs. Betreibe sie nicht gleichzeitig. Sichere vor einem Wechsel den Verlauf. Eine automatische Übernahme zwischen diesen Installationsarten ist nicht implementiert.

## Schritt 1 · Portalzugang einrichten

1. Öffne die Weboberfläche der App und gib deinen Benutzernamen oder deine E-Mail-Adresse und dein Passwort ein.
2. Wähle **Anmelden und importieren**. Die App speichert die Zugangsdaten lokal und lädt die verfügbaren Jahre. Das kann einige Minuten dauern. Nach dem Neuladen der Seite siehst du den aktuellen Schritt.
3. Bei falschen Zugangsdaten korrigiere die Anmeldung. Nach einer Unterbrechung wähle **Erneut versuchen** oder **Zugang ändern**. Bei Erfolg erscheint der zuletzt gemessene Monat.
4. Über **Zum Verbrauch** kannst du bereits den Verlauf prüfen. Die Sensoreinrichtung lässt sich jederzeit unter **Einstellungen → Sensoren für Home Assistant** fortsetzen.

## Schritt 2 · Sensoren auswählen

1. Wähle in der App **Integration in HACS öffnen**. Lade **BRUNATA Connect** als Integration herunter. Falls nötig, füge in HACS unter **Benutzerdefinierte Repositories** das Repository `https://github.com/aliko100/brunata-connect` als **Integration** hinzu. Die [Anleitung von HACS](https://www.hacs.xyz/docs/faq/custom_repositories/) beschreibt den Vorgang. Alternativ ist eine [Installation ohne HACS](#installation-ohne-hacs) möglich.
2. **Starte Home Assistant neu.** Öffne die App wieder und wähle **Verbindung starten**. Die App gibt dem Supervisor einen lokalen Leseschlüssel. Du brauchst keinen Code einzugeben.
3. Wähle **Geräte & Dienste öffnen**. Richte **BRUNATA Connect** unter **Entdeckt** ein. Fehlt der Eintrag, wähle **Integration hinzufügen → BRUNATA Connect**. Falls die Integration gar nicht erscheint, prüfe die Installation, den Neustart und ob genau eine App läuft.
4. Markiere mindestens einen Sensor. Der Verbrauch des letzten gemessenen Monats und der Verbrauch seit Januar sind vorausgewählt. Bestätige die Auswahl. Alle gewählten Sensoren gehören zu einem Gerät.
5. Kehre über **Zum Verbrauch** zur Übersicht zurück. Prüfe den Messmonat, die kWh und den nächsten Abruf. In den Einstellungen der App findest du den Heiztarif, den Zeitplan und die Darstellung.

Zum Ändern der Auswahl öffne **Einstellungen → Geräte & Dienste → BRUNATA Connect → Konfigurieren** in Home Assistant. Abgewählte Sensoren werden aus dem Gerät entfernt. Prüfe vor dem Abwählen, ob eine Automation oder ein Dashboard den Sensor nutzt.

### Installation ohne HACS

1. Lade das [Repository als ZIP](https://github.com/aliko100/brunata-connect/archive/refs/heads/main.zip) herunter und entpacke es.
2. Kopiere nur den Ordner `custom_components/brunata_connect` mit seinen Unterordnern in das Konfigurationsverzeichnis von Home Assistant. Die Datei `/config/custom_components/brunata_connect/manifest.json` muss dort direkt neben `__init__.py` liegen.
3. Starte Home Assistant neu, öffne die App und wähle **Verbindung starten**. Fahre in [Schritt 2](#schritt-2--sensoren-auswählen) bei **Geräte & Dienste öffnen** fort.

### Verfügbare Sensoren

| Sensor | Inhalt |
| --- | --- |
| Heizverbrauch im letzten Abrechnungsmonat | Jüngster abgeschlossener Monat mit Messwert, in kWh |
| Heizverbrauch seit Jahresbeginn | Summe seit Januar bis zu diesem Messmonat, in kWh |
| Heizverbrauch im Vorjahreszeitraum | Gleiche Monate im Vorjahr, in kWh |
| Änderung zum Vorjahreszeitraum | Prozentuale Abweichung bei vollständiger Basis und Vorjahreswert über null |
| Jahresprognose | kWh für das laufende Berichtsjahr bei vollständiger Abdeckung durch Messungen und Prognosen |
| Letzter Verbrauchsmonat | Jahr und Monat des jüngsten Messwerts |
| Letzter erfolgreicher Abruf | Zeitpunkt des letzten erfolgreichen Imports |

Die Integration liest die App einmal pro Minute über das interne Netz. Dadurch entstehen keine zusätzlichen Portalabrufe. Bei einer Lücke bleibt die entsprechende Summe unbekannt. Die Sensoren liefern zeitversetzte Periodenwerte mit möglichen Korrekturen. Sie sind keine fortlaufenden Zähler für das Energie-Dashboard. Die Integration schreibt keine rückdatierten Recorder-Statistiken.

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

Es gilt ein gemeinsamer, lokal gespeicherter Tarif für alle berücksichtigten Monate und alle Geräte, die diese App öffnen. Ein neuer Preis ändert auch die Schätzung für vergangene Monate. Bei einer Lücke zwischen Januar und dem jüngsten Messmonat entfällt der Gesamtbetrag. Prognosen fließen nicht in die Kosten ein. Die Schätzung bildet weder unterjährige Tarifwechsel noch die Verteilung weiterer Heizkosten ab und ersetzt keine Abrechnung. Tarif und Kosten bleiben in der App.

Wenn du den Tarif auf einem anderen Gerät änderst, übernimmt ein geöffnetes Fenster die neuen Preise bei der nächsten Statusabfrage. Hast du dort bereits andere Werte eingetragen, bleibt dein Entwurf erhalten. Ein Hinweis informiert dich über die zwischenzeitliche Änderung. Die Übersicht verwendet weiterhin den zuletzt gespeicherten Tarif. Mit **Tarif speichern** übernimmst du beide Werte aus deinem Entwurf.

### Darstellung

Unter **Einstellungen → Darstellung** wählst du automatisch, hell oder dunkel. Automatisch übernimmt ein zugängliches Farbschema von Home Assistant und fällt sonst auf die Systemeinstellung zurück. Die Auswahl gilt für diesen Browser. Bei gesperrtem Browserspeicher gilt sie nur für die aktuelle Seite.

## Zeitplan und Störungen

**Jetzt abrufen** berücksichtigt bei einer Jahresauswahl die zwei neuesten angebotenen Jahre und zusätzlich die verfügbaren Jahre mit Lücken. Die App sucht ab dem ersten gespeicherten Messmonat bis einschließlich des Vormonats. Ein echter Nullwert zählt als Messung. Eine Prognose lässt die Lücke offen. Für frühere Jahre vor dem ersten bekannten Wert nutze **Verlauf importieren**.

Unter **Synchronisierung** erkennst du, ob beim letzten erfolgreichen Abruf Werte hinzukamen, korrigiert wurden oder unverändert blieben. Ein später eintreffender Monat löst beim nächsten erfolgreichen Import die Prognose ab. Ein Abruffehler bleibt separat sichtbar. Der nächste Termin nennt den Grund.

Die Standardtermine liegen am 16. und 26. um 06:00 Uhr in Europe/Berlin. Die Eingabe ist auf die Tage 1 bis 28 begrenzt, damit jeder Termin in jedem Monat existiert. Die zweite Abfrage entfällt, wenn ein tatsächlicher Vormonatswert vorliegt. Die Zeitzone muss ein gültiger IANA-Name sein. Die interne Prüfung alle 15 Sekunden greift nur lokal auf SQLite zu.

Kennt dein Browser die gewählte Zeitzone nicht, zeigt die App Abrufzeiten und Protokolleinträge in koordinierter Weltzeit an. Du erkennst das am Zusatz **UTC**. Die geplanten Abrufe richten sich weiterhin nach der gespeicherten Zeitzone.

Nach dem Neustart wird der letzte relevante versäumte Termin aus dem laufenden oder vorigen Monat nachgeholt. Beim erstmaligen Speichern von Zugang oder Zeitplan werden frühere Termine übersprungen. Ein manueller Abruf ist auch bei ausgeschalteter Automatik möglich. Ein technischer Fehler bei einem geplanten Abruf löst höchstens zwei Wiederholungen nach 15 und weiteren 60 Minuten aus. Ein Abruf hat fünf Minuten Zeit. Bei erkanntem Anmeldefehler bleibt die Automatik gesperrt. Prüfe das Login im Portal und speichere die korrigierten Daten erneut. Es gibt keine Umgehung zusätzlicher Anmeldebestätigungen.

Bei einem Formatfehler werden keine neuen Daten übernommen. Die App liest Kalenderjahre als vollständigen Datumsbereich oder Jahreszahl und verarbeitet Zeitstempel und deutsche Monatsnamen. Beim Jahreswechsel wartet sie auf das passende Diagramm. Andere Auswahlfelder, abweichende Abrechnungsperioden, zusätzliche Domains, verzögert aktualisierte Diagramme oder anders markierte Prognosen können Anpassungen erfordern. Unbeschriftete oder benutzerdefinierte Schalter für Bereinigungen sind nicht zuverlässig erkennbar. Kontrolliere diese Punkte bei der Live-Abnahme. Übermittle zur Fehlersuche keine vollständigen Seiten, Cookies oder Netzwerkprotokolle.

## Protokoll in Home Assistant

Öffne **Einstellungen → Apps → BRUNATA Connect → Protokoll**. Die App schreibt direkt in den Container-Log. Die Zeitstempel mit Z sind UTC. Der kurze Code in den eckigen Klammern verbindet die Meldungen desselben Abrufs. Hintergrundmeldungen tragen ein Minuszeichen.

Für die Diagnose einmal **Verbindung testen** ausführen und das Protokoll aktualisieren. Der Test liest das Portal ohne Messwerte zu speichern. Ein Wechsel von HTTP zum Diagramm kann normal sein. Entscheidend ist das Ergebnis am Ende des Abrufs. Bei einem Fehler zeigen die Zeilen davor unter anderem den HTTP-Status, die Anzahl der Zeiträume und die Erkennung von Datenblöcken, Diagrammen und SVG-Beschriftungen. Für einen vollständigen Abgleich danach **Verlauf importieren** wählen.

Die App protokolliert weder Login-Daten noch Cookies, Antworttexte, vollständige URLs oder kWh-Werte. Bei einem fehlgeschlagenen Abruf öffnet **Fehlerprotokoll öffnen** die zuletzt gespeicherten Meldungen in den Einstellungen. Der daneben angezeigte Abrufzeitpunkt bezieht sich auf den letzten Erfolg.

## Korrektur der Monatszuordnung ab 0.1.3

Bei vorhandenen Daten aus älteren Versionen lädt die App einmalig alle verfügbaren Jahre neu, wenn die Automatik eingeschaltet und das Konto freigegeben ist. Ein erneuter Import ersetzt die alten Werte erst, wenn für jedes zuvor gespeicherte Jahr mindestens genauso viele Ist-Werte vorliegen. Die alte Tabelle bleibt als readings_before_013 in derselben SQLite-Datei erhalten. Bei einem Fehler bleiben die alten Daten unverändert und die Anzeige wartet auf die Korrektur. In diesem Fall oder bei deaktivierter Automatik **Verlauf importieren** wählen. Ein Verbindungstest ändert keine Daten.

Die Monatsnamen auf der Diagrammachse haben Vorrang bei der Auswertung im Browser. Zeitstempel werden unabhängig von der Zeitzone des Servers in Europe/Berlin ausgewertet. Die Messdaten liegen lokal in SQLite. Die Reparatur verändert keine früheren Recorder-Einträge.

## Umstieg von 0.2.x

**Mit 0.3.0 endet die MQTT-Unterstützung vollständig.** Bisherige MQTT-Entitäten erhalten keine neuen Werte. Gespeicherte Nachrichten und vorhandene Geräte bleiben auf deinem System bestehen. Der letzte angezeigte Wert einer alten Entität kann deshalb veraltet sein.

Bei einem normalen App-Update bleiben Portalzugang, Zeitplan, Heiztarif und Verlauf bestehen. Eine frische Installation startet mit einer leeren Datenbank. Installiere oder aktualisiere die zugehörige Integration und folge [Schritt 2](#schritt-2--sensoren-auswählen). Kontrolliere zuletzt die verwendeten Entitäts-IDs in deinen Dashboards und Automationen. Die neuen Sensoren können andere IDs haben als die bisherigen.

## Sicherheit, Backups und Rücknahme

Die Weboberfläche akzeptiert nur den Supervisor als direkten Netzwerkpartner. Schreibzugriffe erfordern JSON und einen CSRF-Header. Der Browser verwendet die reguläre HTTPS-Prüfung, einen flüchtigen Kontext und auf die Kölner Domain begrenzte Anfragen. Playwright startet Chromium mit seiner üblichen Container-Konfiguration ohne zusätzliche Chromium-Sandbox. Die App läuft ohne privilegierte Hostrechte. Halte die App und das Basisimage aktuell.

Die SQLite-Datei unter `/data/brunata/connect.sqlite` enthält Verbrauch und das für die Anmeldung benötigte Passwort lokal im Klartext. Das Verzeichnis hat Modus 0700 und die Datenbank 0600. Beschränke den Zugriff auf Ingress, System und Sicherungen auf vertrauenswürdige Personen. Der separate Leseschlüssel der Geräteintegration liegt in der App und in Home Assistant. Er erlaubt ausschließlich den Abruf der vorgesehenen Sensorwerte einschließlich ihres Zeitraums. Portalzugang und Preise sind dort nicht enthalten.

Nimm die App in Home-Assistant-Sicherungen auf. Die Sicherung enthält die Zugangsdaten. Verwende verschlüsselte Backups, verwahre den Wiederherstellungsschlüssel getrennt und prüfe eine Wiederherstellung zunächst isoliert. Nach dem Wiederherstellen können automatische Abfragen wieder anlaufen.

**Zugangsdaten löschen** entfernt den gespeicherten Portalzugang. Messwerte, Tarif, Gerätekopplung und vorhandene Sicherungen bleiben erhalten. Zum Kontowechsel wähle danach zusätzlich **Lokale Daten zurücksetzen**. Das entfernt Verlauf, Tarif, Gerätekopplung, Fehlerprotokoll und Einstellungen. Der alte Leseschlüssel verliert seine Gültigkeit. Einträge in Home Assistant und externe Sicherungen gehören nicht zum lokalen Reset.

Für eine Rücknahme stelle die zusammengehörenden gesicherten Versionen der App und der Integration wieder her. Prüfe danach Messmonat, Sensorauswahl und den nächsten Termin.
