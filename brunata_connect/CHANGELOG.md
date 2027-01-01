# Änderungen

## 0.9.0 – Einrichtung und Bedienung

- Die Einrichtung führt von der Anmeldung direkt zurück zur Sensorauswahl in Home Assistant. Wenn nach einer Unterbrechung der Zugang fehlt, öffnet sich das passende Formular.
- Die Einstellungen sind nach Aufgaben gruppiert. Du kannst direkt aus dem Bericht Abschläge ändern, den Tarif bearbeiten oder die Wetterstation wählen.
- Der Bericht trennt den letzten Messmonat vom Zeitpunkt des letzten Abrufs. Er zeigt fehlende Monate vor der Kostenübersicht und bietet bei einer gesperrten Anmeldung zuerst die Korrektur des Zugangs an.
- App, Diagramm und Karte runden Prozentwerte einheitlich. Selbst bei Änderungen, die auf 0 % gerundet würden, bleibt die Richtung erkennbar.
- Wenn du in zwei Tabs unterschiedliche Hinweise einstellst, bleiben beide Änderungen erhalten.
- Aktualisiere für alle Funktionen App und Integration gemeinsam. Ein direktes Update von 0.5.1 ist vorgesehen. Benachrichtigungen und Wetterbereinigung bleiben aus, bis du sie einschaltest.

## 0.8.0 – Lovelace-Karte

- Im Karteneditor kannst du zwischen Monaten, Summen und Wetter als Startansicht wählen. Prognosen und Einsparhinweise lassen sich getrennt einstellen.
- Kartenleser mit Zugriff auf den Monatsverbrauch erhalten bei eingeschalteter Wetterbereinigung die Gradtage. Sie können Rückschlüsse auf die Region zulassen. Stationsname und Kennung bleiben in der App.

## 0.7.0 – Wetter und Verbrauchstrend

- Der Bericht vergleicht dieselben gemessenen Monate zweier Jahre. Die optionale Wetterbereinigung bezieht die Heizenergie auf das Wetter des Vergleichsjahres. Messwerte und Kosten bleiben unverändert.
- Wähle auf Wunsch unter **Einstellungen** eine Wetterstation. Die App liest [monatliche Gradtage des DWD CDC](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/) und wertet sie lokal aus. Vorläufige Daten unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## 0.6.0 – Benachrichtigungen und CSV

- Unter **Einstellungen → Benachrichtigungen** wählst du Hinweise in der Home-Assistant-Glocke für neue Messwerte oder anhaltende Abruffehler. Beide sind zunächst aus. Die Hinweise enthalten keine Messwerte oder Zahlungen.
- Im Verbrauchsbericht kannst du bis zu 120 Monate als CSV herunterladen. Monat, Datenstatus und kWh bleiben getrennt. Geschätzte Kosten und einzelne Abschläge kommen nur auf Wunsch hinzu.

## 0.5.1 – Direkter Abruf der Heizmonate

- Die App meldet sich über HTTPS am Kölner Portal an und liest die Heizmonate direkt aus. Das App-Image benötigt keinen Browser mehr.
- Ein abgebrochener Anmeldeversuch oder eine angeforderte Bestätigung pausiert die Automatik. Prüfe den Zugang im Portal und speichere ihn in der App erneut.
- Unvollständige Auswahllisten, widersprüchliche Prognosehinweise und unklare Einheiten stoppen den Import. Der letzte gültige Verlauf bleibt erhalten.
- Ein normales [Update von 0.5.0](DOCS.md#vorhandene-installationen) übernimmt Zugang, Verlauf, Sensoren, Tarife und Abschläge. Die Lovelace-Karte bleibt unverändert.

## 0.5.0 – Heizkosten und Abschläge

- Unter [Grundtarif und Tarifwechsel](DOCS.md#grundtarif-und-tarifwechsel) Arbeits- und Grundpreis hinterlegen oder ab einem gewählten Monat ändern. Der bisherige Tarif bleibt als Grundtarif erhalten.
- [Gezahlte Abschläge](DOCS.md#gezahlte-abschläge) monatsweise eintragen. 0 € bedeutet keine Zahlung. Ein leeres Feld bleibt unbekannt. Die App berücksichtigt ausschließlich Monate bis zum letzten Messwert.
- App und Lovelace-Karte zeigen die gezahlte Summe und die geschätzte Nachzahlung oder das Guthaben für denselben Zeitraum. Fehlende Angaben verhindern eine unvollständige Schätzung.
- **Zugriff** – Mit Leserecht für den Monatsverbrauch sind auch der Verlauf, Prognosen, geschätzte Kosten, die Summe gezahlter Abschläge und die Differenz abrufbar. Einzelzahlungen und Preisangaben werden nicht an die Karte übermittelt.
- Die App prüft bei mehreren offenen Fenstern, ob der betreffende Eintrag inzwischen geändert wurde. Ein Konflikt stoppt den Speichervorgang und erhält offene Eingaben. Bereits gespeicherte Monate bleiben bestehen.
- Bei bestehendem Konto verhindert die App eine Vermischung von Tarifen und Abschlägen mit einem anderen Konto. Vor dem Wechsel sichern und die lokalen Daten zurücksetzen. Beim normalen Update App und Integration aktualisieren und Home Assistant neu starten.

## 0.4.0 – Lovelace-Karte und Jahresvergleich

- Die [BRUNATA-Connect-Karte](DOCS.md#lovelace-karte) lässt sich über **Karte hinzufügen → Nach Karte** direkt im eigenen Dashboard einrichten. Titel, Monatsvergleich und Kosten sind im visuellen Editor einstellbar. Vorhandene Dashboards bleiben unverändert.
- Jahr und Vergleichsjahr lassen sich für Diagramm und Tabelle frei wählen. Die Summen verwenden ausschließlich Monate mit Messungen in beiden Jahren. Der jüngste Stand bleibt darüber sichtbar.
- Die Integration liefert die Karte mit der App ab 0.4.0. Mit Leserecht für den Monatsverbrauch sind auch der Verlauf, Prognosen und geschätzte Kosten abrufbar. Abwahl oder deaktivierter Monatssensor sperren den Kartenzugriff. Angaben zur Anmeldung und gespeicherte Preise bleiben in der App.
- Nach einer Sicherung App und Integration aktualisieren, Home Assistant neu starten und das Dashboard neu laden. Die Geräte und die Auswahl der Sensoren bleiben erhalten.

## 0.3.1 – Geführte Installation über den Marketplace

- [BRUNATA Connect im Marketplace öffnen](https://my.home-assistant.io/redirect/marketplace_repository/?owner=aliko100&repository=brunata-connect&category=integration) und die Integration installieren. Nach Bestätigung fügt der Supervisor bei Bedarf die App-Quelle hinzu, installiert die App und startet sie. Eine vorhandene geeignete App wird weiterverwendet.
- Im neuen Tab anmelden und den Verlauf importieren. Die Sensorauswahl erscheint danach im ursprünglichen Dialog. Die separate Schaltfläche zum Verbinden entfällt bei der normalen Einrichtung.
- Wenn ein Tab verloren geht, lässt sich die Einrichtung unter **Geräte & Dienste** erneut öffnen. Während einer laufenden Installation ist kein zweiter Build möglich.
- Nach erfolgreicher Sensorauswahl zeigt die App beim ersten Lesezugriff die Verbrauchsübersicht. Die Hilfe erklärt, wie eine unterbrochene Einrichtung fortgesetzt wird.
- Bei einem Wechsel von 0.3.0 beide Teile aktualisieren. Ein erneuter Import oder das Löschen vorhandener Geräte ist dafür nicht nötig. [Anleitung](DOCS.md#vorhandene-installationen)

## 0.3.0 – Einrichtung und Sensoren

- **Die MQTT-Unterstützung entfällt vollständig.** Vorhandene MQTT-Entitäten erhalten keine weiteren Messwerte. Die App löscht keine fremden Geräte oder gespeicherten Nachrichten. Prüfe die verwendeten Entitäten in Automationen und Dashboards.
- App und Geräteintegration auf 0.3.0 aktualisieren. Der Supervisor vermittelt die Verbindung. In Home Assistant wählst du nur die Sensoren aus. Monats- und Jahresverbrauch sind vorausgewählt. [Anleitung](DOCS.md)
- Nach der ersten Anmeldung importiert der Assistent die verfügbaren Jahre. Nach einer Unterbrechung lässt sich der Import wiederholen. Bereits vorhandene Verbrauchsdaten bleiben beim Update erhalten.
- Automatische und manuelle Abrufe berücksichtigen zusätzlich verfügbare ältere Jahre mit fehlenden Messwerten. Die Übersicht trennt neue, korrigierte und unveränderte Messwerte von einem fehlgeschlagenen Abruf und erklärt den nächsten Termin.
- Ein gleichzeitig eintreffender zweiter Anmeldeversuch kann die Zugangsdaten eines laufenden Imports nicht mehr überschreiben.

## 0.2.1 – Testversion

- Die Verbrauchsübersicht zeigt den letzten gemessenen Monat, die Summe seit Januar, den Vergleich zum selben Vorjahreszeitraum und den Zeitpunkt des letzten erfolgreichen Abrufs. Fehlende Monate und Abruffehler bleiben sichtbar.
- Optionaler Heiztarif aus Arbeitspreis und monatlichem Grundpreis. Die App schätzt damit Monats- und bisherige Jahreskosten. Bei Lücken entfällt die Jahresschätzung. Preise und Kosten bleiben in der App.
- Interaktiver Monatsvergleich mit eigener Jahreswahl, gemeinsamer kWh-Achse, Vorjahr, markierten Prognosen und einer aufklappbaren Tabelle. Tastatur, Maus und Touch werden unterstützt.
- Eigene Ansicht für Einrichtung und Einstellungen. Die automatische Darstellung übernimmt ein zugängliches Home-Assistant-Farbschema oder die Systemeinstellung. Hell und dunkel sind auch direkt wählbar.
- Hintergrundabfragen erhalten Eingaben und Fokus. Verbindungsfehler bieten einen erneuten Leseversuch. Ein fehlgeschlagener Test eines anderen Zugangs sperrt den gespeicherten Zugang nicht.
- Ein in einem zweiten Fenster geänderter Tarif aktualisiert die Kostenschätzung und unberührte Eingabefelder. Offene Entwürfe bleiben auch nach einem Eingabefehler mit Hinweis erhalten.
- Die App zeigt Zeiten mit dem Zusatz UTC an, wenn der Browser die geplante Zeitzone nicht kennt. Der Zeitplan bleibt erhalten.
- Auch eine teilweise eingerichtete App lässt sich ohne gespeicherten Zugang zurücksetzen. Nach Reset, neuem Import und Neustart bleiben die neuen Messwerte sichtbar.
- Beim Wechsel von MQTT zu einer anderen Ausgabe sowie beim Reset stoppt die App den bisherigen Sendeauftrag. Bereits an den MQTT-Client übergebene Nachrichten können noch zugestellt werden.

## 0.2.0 – lokaler Vorgängerstand

- Neue Installationen starten mit lokaler Ausgabe. Vorhandene Installationen mit einem gespeicherten Abruf behalten beim Umstieg die MQTT-Ausgabe.
- Optionale Geräteintegration mit Verbindungscode und wählbaren Home-Assistant-Sensoren. App und Integration haben eigene Versionsnummern.

## 0.1.3

- Korrektur der um einen Monat verschobenen Werte. Die beschriftete Monatsachse hat Vorrang. Zeitstempel werden in Europe/Berlin ausgewertet.
- Bei gespeicherten Werten aus früheren Versionen einmaliger Neuimport aller Jahre nach dem Start, wenn Automatik und Zugang aktiv sind. Alte Daten werden separat gesichert.
- Bei deaktivierter Automatik oder fehlgeschlagener Reparatur bitte „Verlauf importieren“ wählen. Bis zur Reparatur werden keine alten Daten an MQTT gesendet.

## 0.1.2

- Protokoll im App-Bereich mit Abrufkennung, HTTP-Status, Jahreswechsel, Diagrammprüfung, Datenbank- und MQTT-Status.
- Getrennte Fehlermeldungen für fehlende Monatsansicht und unlesbare Reihen. Erneuter Aufruf über die Verbrauchsübersicht bei fehlender Ansicht.
- Zusätzliche Auswertung der SVG-Beschriftungen für den ausgewählten Zeitraum, einschließlich doppelter Texte und Prognosesterne.

## 0.1.1

- Kölner Monatsvergleich mit vollständigen Kalenderzeiträumen, Zeitstempelachse und getrennter Vorjahresreihe.
- Abruf der HTML-Diagrammdaten per HTTP nach regulärem Browser-Login. Bei nicht lesbaren Daten wird die gerenderte Ansicht verwendet.
- Erkennung von Hochrechnungen je Datenpunkt. Der Verbindungstest zeigt den erfolgreichen Abrufweg.
- Nach dem Update einmal den Verlauf importieren.

## 0.1.0 – 21.12.2026

Erste Testversion mit deutscher Ingress-Oberfläche, Zugriff über Chromium, SQLite-Verlauf, Zeitplan und MQTT Discovery. Live-Abnahme im Portal und unter Supervisor steht aus.
