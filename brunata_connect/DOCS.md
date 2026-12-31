# Installation und Betrieb

## Eine Einrichtung über den Marketplace

Du brauchst Home Assistant OS mit Supervisor, Administratorzugriff und ein Konto im BRUNATA-METRONA-Portal Köln/Hürth. BRUNATA Connect liest den monatlichen Heizverbrauch einer Wohnung in kWh. Einzelne Heizkörper sind in dieser Ansicht nicht enthalten.

**Beginne im [Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=aliko100&repository=brunata-connect&category=integration).** Ab Home Assistant 2026.11 findest du ihn unter **Einstellungen → Marketplace**. Für ein [eigenes Repository](https://www.home-assistant.io/integrations/marketplace/#custom-repositories) benötigt der Marketplace eine GitHub-Verbindung. Eine Aufnahme in den öffentlichen Katalog ist für die Installation über den Link nicht nötig.

1. Installiere **BRUNATA Connect** als **Integration**. Falls der Link das Projekt nicht direkt öffnet, füge unter **Einstellungen → Marketplace** die GitHub-Adresse `https://github.com/aliko100/brunata-connect` als benutzerdefiniertes Repository hinzu. Starte Home Assistant neu, falls er dich dazu auffordert.
2. Öffne die Einrichtung. Falls du sie geschlossen hast, wähle **Einstellungen → Geräte & Dienste → Integration hinzufügen → BRUNATA Connect**. Bestätige, dass Home Assistant bei Bedarf die App-Quelle hinzufügen und die App installieren und starten darf. Das kann einige Minuten dauern. Lass diesen Tab geöffnet.
3. Im neuen Tab öffnet sich die App. Falls dein Browser den Tab blockiert, wähle **Website öffnen**. Gib den Benutzernamen oder die E-Mail-Adresse und das Passwort für das BRUNATA-Portal ein. Wähle **Anmelden und importieren**. Die App speichert die Zugangsdaten lokal und importiert die verfügbaren Jahre.
4. Wechsle nach dem Import zurück zum ersten Tab. Dort erscheint die **Sensorauswahl** automatisch. Wähle mindestens einen Sensor aus und bestätige mit **OK**. Monats- und Jahresverbrauch sind vorausgewählt. Home Assistant bietet anschließend die Zuordnung zu einem Bereich an.
5. Die geöffnete App wechselt nach dem ersten Sensorabruf zur Verbrauchsübersicht. Prüfe Messmonat, kWh und den nächsten Abruf. In den Einstellungen der App findest du den Heiztarif, den Zeitplan und die Darstellung.

Die Integration legt ein Gerät mit den ausgewählten Sensoren an. Die App übernimmt den Portalzugriff, die lokale Historie und die Verbrauchsübersicht. Der Supervisor vermittelt einen Leseschlüssel. Du musst keinen Code kopieren und kein zweites Repository von Hand im App-Store eintragen. Im laufenden Betrieb bleiben App und Integration getrennt aktualisierbar.

## Vorhandene Installationen

- **0.3.0 ist bereits eingerichtet.** Erstelle eine [Sicherung](#sicherheit-backups-und-rücknahme). Aktualisiere die App unter **Einstellungen → Apps** und die Integration im Marketplace auf **0.3.1**. Starte Home Assistant nach dem Update der Integration neu. Bestehende Geräte und die Sensorauswahl bleiben erhalten. Die App muss nicht gelöscht werden.
- **Nur die App ist vorhanden.** Aktualisiere sie auf 0.3.1 und installiere die Integration über den oben genannten Link. Bei erkannter Verbindung siehst du die Sensorauswahl direkt. Eine vorhandene Installation wird weiterverwendet. Der Assistent aktualisiert oder entfernt eine vorhandene App nicht selbst.
- **Ältere Version mit MQTT.** Beachte vor dem Wechsel den [Hinweis zum Umstieg](#umstieg-von-02x).

Zum Ändern der Sensorauswahl öffne **Einstellungen → Geräte & Dienste → BRUNATA Connect → Konfigurieren**. Abgewählte Sensoren werden aus dem Gerät entfernt. Prüfe vor dem Abwählen, ob eine Automation oder ein Dashboard den Sensor nutzt.

## Wenn die Einrichtung unterbrochen wurde

- **Falsches Passwort oder abgebrochener Import.** Korrigiere im App-Tab die Anmeldung. Wähle nach einer Unterbrechung **Erneut versuchen** oder **Zugang ändern**. Die Sensorauswahl erscheint erst nach einem erfolgreichen Import.
- **Erster Tab geschlossen.** Gehe zu **Einstellungen → Geräte & Dienste**. Richte BRUNATA Connect unter **Entdeckt** ein oder suche über **Integration hinzufügen** nach BRUNATA Connect. Bei einem laufenden Build warte, bis die Installation abgeschlossen ist. Nach 30 Minuten endet das Warten auf die Anmeldung. Du kannst die Einrichtung erneut öffnen.
- **App-Tab geschlossen.** Wähle im ersten Tab **Website öffnen**. Alternativ öffne unter **Einstellungen → Apps → BRUNATA Connect** die Weboberfläche. Über **Zum Verbrauch** kannst du den Verlauf auch schon vor der Auswahl ansehen.
- **Die Verbindung schlägt fehl.** Prüfe, ob die App läuft und der Import abgeschlossen ist. Nutze bei einem Verbindungsfehler **Erneut verbinden**. Bei einer abgelaufenen Verbindung melde dich erneut über die App an.
- **Quelle oder Installation fehlt.** Der Supervisor benötigt Zugang zu GitHub und für den lokalen Build Internetzugriff sowie freien Speicherplatz. Die App unterstützt AMD64 und ARM64. Die erwartete Quelle heißt genau `https://github.com/aliko100/brunata-connect`. Eine abweichende Adresse kann eine andere App-ID ergeben. Prüfe den App-Store und das Supervisor-Protokoll. Bei veralteten Katalogdaten kann der Assistent den App-Store einmal aktualisieren.
- **Mehrere Installationen.** Eine lokale App und eine aus dem Git-Repository haben unterschiedliche Datenverzeichnisse. Prüfe vor dem Wechsel die Sicherung und welche Instanz deine Daten enthält. Es erfolgt keine automatische Übernahme zwischen diesen Instanzen.

<a id="installation-ohne-hacs"></a>

### Manuelle Installation der Integration

Falls der Marketplace nicht verfügbar ist, lade das [Repository als ZIP](https://github.com/aliko100/brunata-connect/archive/refs/heads/main.zip) herunter und entpacke es. Kopiere den Ordner `custom_components/brunata_connect` mit seinen Unterordnern in das Konfigurationsverzeichnis von Home Assistant. Die Datei `/config/custom_components/brunata_connect/manifest.json` muss dort direkt neben `__init__.py` liegen. Starte Home Assistant neu und beginne bei **Integration hinzufügen** in Schritt 2.

### Lokaler App-Test

Für einen isolierten Entwicklungstest kopiere den App-Ordner `brunata_connect` in die Home-Assistant-Freigabe `addons`. Die Datei `/addons/brunata_connect/config.yaml` muss direkt im App-Ordner liegen. Aktualisiere den App-Store, installiere unter **Lokale Apps** und öffne anschließend die Einrichtung der Integration. Betreibe keine zweite App desselben Projekts parallel.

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

Bei einem normalen App-Update bleiben Portalzugang, Zeitplan, Heiztarif und Verlauf bestehen. Eine frische Installation startet mit einer leeren Datenbank. Installiere oder aktualisiere die zugehörige Integration und folge der [Einrichtung](#eine-einrichtung-über-den-marketplace). Kontrolliere zuletzt die verwendeten Entitäts-IDs in deinen Dashboards und Automationen. Die neuen Sensoren können andere IDs haben als die bisherigen.

## Sicherheit, Backups und Rücknahme

Die Weboberfläche akzeptiert nur den Supervisor als direkten Netzwerkpartner. Schreibzugriffe erfordern JSON und einen CSRF-Header. Der Browser verwendet die reguläre HTTPS-Prüfung, einen flüchtigen Kontext und auf die Kölner Domain begrenzte Anfragen. Playwright startet Chromium mit seiner üblichen Container-Konfiguration ohne zusätzliche Chromium-Sandbox. Die App läuft ohne privilegierte Hostrechte. Halte die App und das Basisimage aktuell.

Die SQLite-Datei unter `/data/brunata/connect.sqlite` enthält Verbrauch und das für die Anmeldung benötigte Passwort lokal im Klartext. Das Verzeichnis hat Modus 0700 und die Datenbank 0600. Beschränke den Zugriff auf Ingress, System und Sicherungen auf vertrauenswürdige Personen. Der separate Leseschlüssel der Geräteintegration liegt in der App und in Home Assistant. Er erlaubt ausschließlich den Abruf der vorgesehenen Sensorwerte einschließlich ihres Zeitraums. Portalzugang und Preise sind dort nicht enthalten.

Nimm die App in Home-Assistant-Sicherungen auf. Die Sicherung enthält die Zugangsdaten. Verwende verschlüsselte Backups, verwahre den Wiederherstellungsschlüssel getrennt und prüfe eine Wiederherstellung zunächst isoliert. Nach dem Wiederherstellen können automatische Abfragen wieder anlaufen.

**Zugangsdaten löschen** entfernt den gespeicherten Portalzugang. Messwerte, Tarif, Gerätekopplung und vorhandene Sicherungen bleiben erhalten. Zum Kontowechsel wähle danach zusätzlich **Lokale Daten zurücksetzen**. Das entfernt Verlauf, Tarif, Gerätekopplung, Fehlerprotokoll und Einstellungen. Der alte Leseschlüssel verliert seine Gültigkeit. Einträge in Home Assistant und externe Sicherungen gehören nicht zum lokalen Reset.

Für eine Rücknahme stelle die zusammengehörenden gesicherten Versionen der App und der Integration wieder her. Prüfe danach Messmonat, Sensorauswahl und den nächsten Termin.
