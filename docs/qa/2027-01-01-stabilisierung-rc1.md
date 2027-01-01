# BRUNATA Connect 1.0.0-RC1 · Prüfung vom 1. Januar 2027

**Ergebnis der lokalen Abnahme.** App und Integration lassen sich von 0.9.0 direkt auf den Kandidaten aktualisieren. Auch der Weg über alle Zwischenstände sowie beide Reihenfolgen beim getrennten Wechsel von App und Integration waren im Test erfolgreich. Die Prüfung umfasst simulierte Dienste und eine echte, isolierte Home-Assistant-Core-Instanz. Die Freigabe für eine stabile 1.0.0 steht aus.

## Geprüfte Stände

Vier Arbeitsverzeichnisse basierten auf 0.9.0 (`0b2c790`). Die Änderungen wurden in Versionsreihenfolge integriert. Jede Zeile umfasst die Änderungen der vorherigen Zeilen. Die Anzahl bezeichnet die einzelnen automatisierten Tests je Stand. Wiederholungen und Prüfungen derselben Tests im Container sind nicht addiert.

| Version | Git-Stand mit Programmcode | Python | JavaScript | Hauptprüfung |
| --- | --- | ---: | ---: | --- |
| 0.9.0 | `0b2c790` | 221 | 111 | Unveränderter Ausgangsstand |
| 0.9.1 | `ebbde84` | 222 | 111 | Ausstehende Speicherung geschlossener Hinweise |
| 0.9.2 | `9cab9a1` | 238 | 111 | Neustart, Verbindungsfehler und Rücknahme |
| 0.9.3 | `ba2f043` | 238 | 121 | Kleine Verbräuche, Monatswahl und Portalzugang |
| 0.9.4 | `d16adc8` | 250 | 121 | Fälligkeit, Jahreswechsel und Messwertkorrekturen |
| 1.0.0-RC1 | `e024239` | 257 | 124 | Versionsprüfung, HTTP-Störungen, Diagrammlegende und Karteneditor |

Für jeden neuen Stand liefen zusätzlich der Starttest, die Syntaxprüfungen der ausgelieferten Skripte, der Kartenabgleich, die Einrichtung und Berechtigungsprüfung in Core, das direkte Update ab 0.9.0 und der anschließende Neustart. Die [lokale Prüfanleitung](../../TESTS.md#lokal-wiederholen) enthält die Befehle. Der finale Abgleich der Quellen mit Ruff (`E9,F,I,B`) und die Git-Prüfung auf fehlerhafte Leerzeichen waren ohne Befund.

## Nutzerverhalten und Korrekturen

**Geschlossene Hinweise.** Ein vorübergehender Schreibfehler und sofortiges Neuladen konnten einen bereits geschlossenen Hinweis erneut auslösen. In Core wurde der Fall zuerst mit doppelter Zustellung reproduziert. Nach der Korrektur speichert die Integration den ausstehenden Stand beim nächsten Abruf, beim Neuladen und beim geordneten Stoppen nach. Die Probe kontrolliert auch die gespeicherte Datei nach dem Herunterfahren sowie die Zustellung der nächsten neuen Messung. Bei dauerhaft nicht beschreibbarem Speicher oder Stromausfall vor erfolgreicher Speicherung kann eine Meldung zurückkehren.

**Anmeldung und Wiederholungen.** Bei einem geplanten Abruf mit technischem Fehler folgen höchstens zwei Wiederholungen nach 15 und weiteren 60 Minuten. Die Anzahl bleibt beim Neustart erhalten. Eine abgebrochene, abgelehnte oder unbestätigte Anmeldung mit dem gespeicherten Zugang stoppt die Automatik. Die Sperre gilt auch bei einem Test dieses Zugangs. Ein anderer Passwortentwurf ändert den gespeicherten Zugang nicht. Eine fehlende Heizungsverknüpfung nach bestätigtem Bewohnerprofil wird als Formatproblem angezeigt. Der Test lässt den bestehenden Termin in diesem Fall bestehen.

Die technische Schlussprüfung identifizierte HTTP 503 als irrtümlichen Formatfehler. Zwölf Fehlerszenarien auf der öffentlichen Anmeldeseite, der Monatsauswahl und beim letzten Jahresabruf waren vor der Korrektur reproduzierbar. Bei 500, 502, 503 und 504 greift in diesen Phasen jetzt die begrenzte Wiederholung. Eine unbestätigte Passwortübermittlung darf weiterhin keinen automatischen Folgeversuch auslösen. 401, 403 und 429 gelten hier nicht als vorübergehende Serverfehler.

Mit einem lokalen Portal und der ausgelieferten App wurden vier aufeinanderfolgende Zustände in Chrome und WebKit kontrolliert. Für jeden Schritt wurde dieselbe SQLite-Datei erneut geöffnet. Alle Zeitangaben sind Ortszeit in Berlin.

| Simulierter Abruf | Antwort | Beobachtetes Ergebnis |
| --- | --- | --- |
| 16. Februar 2026, 06:00 | HTTP 503 bei der Vorprüfung | Kein Passwort übermittelt. Vorherige Messung bleibt sichtbar. Wiederholung um 06:15 Uhr. |
| 16. Februar, 06:15 | HTTP 502 beim Lesen einer bestätigten Sitzung | Keine Teildaten. Nächster Versuch um 07:15 Uhr. |
| 16. Februar, 07:15 | Erfolgreiche Antwort mit 0 kWh für Januar | Echte Null übernommen. Fehlermeldung weg. Regulärer Folgetermin am 16. März. |
| 16. März, 06:00 | HTTP 503 bei der Passwortübermittlung | Zugang gesperrt. Kein weiterer Versuch beim nächsten simulierten Termin. |

Ein gestörter Wetterabruf oder die fehlgeschlagene Geräteerkennung darf den Monatsimport nicht verhindern. Bei beendetem Timer oder nicht speicherbarer Anmeldesperre nach Auftragsende liefert die Zustandsprüfung HTTP 503. Eine automatische Wiederherstellung setzt einen aktiven Watchdog und wieder verfügbaren Speicher voraus.

**Monatswechsel.** Elf Langzeitszenarien verwenden eine kontrollierte Uhr, lokale Datenbanken und synthetische Antworten. Der zusammenhängende Verlauf von Dezember 2023 bis Juni 2024 umfasst Schaltjahr, verpasste Termine, nachgelieferte Null, Korrekturen, fehlenden März und Schließen der Lücke. Weitere Fälle prüfen die übersprungene und die doppelte Stunde, einen Zeitzonenwechsel, Ausfälle und die IDs der Hinweise. Beim Zusammenführen zeigte der Test, dass ein überholter Termin das Wiederholungsbudget des neuen Monats verbrauchen konnte. Termin und Versuchszähler werden jetzt über denselben Schlüssel zugeordnet.

## Home Assistant und Wiederherstellung

Home Assistant Core 2026.12.3 lief mit Python 3.14.11. Portal, Supervisor und die interne Adresse der App waren lokal nachgebildet. Geprüft wurden geführte Einrichtung und Geräteerkennung, Zustimmung zur Installation, Sensorauswahl, Umbenennen, Entfernen und erneutes Laden sowie erlaubte und verweigerte WebSocket-Zugriffe. Das Zugriffsrecht auf den Monatsverbrauch gilt auch für die angezeigten Kosten und die Summe der Abschläge.

- **Katalog und Start.** Die geladene Integration liefert ihre Version. Der Einrichtungsassistent akzeptiert unterstützte stabile Apps und den genau passenden Kandidaten. Er prüft die Quelle, den Status und die Version nach der Verfügbarkeitsabfrage erneut. Der Supervisor installiert anhand der App-Kennung. Ein Versionswechsel innerhalb seines Installationsaufrufs kann nicht atomar ausgeschlossen werden. Eine dabei installierte fremde Vorabversion startet der Assistent nicht.
- **Update.** Der direkte Wechsel von 0.9.0, die Kette über 0.9.1 bis 0.9.4 sowie ein vorübergehender Mischbetrieb mit jeweils nur einer aktualisierten Komponente wurden in eigenen Prozessen durchgespielt. Ein umbenannter Sensor, Geräte- und Entitätskennungen, Sensorauswahl, Leseschlüssel, Zugang, Zeitplan, Wetterstation, Hinweise, Prognose, Tarifwechsel und Zahlungen blieben erhalten. Ein zusätzlicher Test wechselte von 0.5.1 direkt auf den Kandidaten und startete ihn erfolgreich neu.
- **Sicherung und Rücknahme.** Ab 0.9.2 entstanden vor dem Wechsel und nach dem ersten Start der Zielversion zwei verschlüsselte Testarchive mit `securetar`. Die geschlossene App-Datenbank und der Core-Ordner `.storage` wurden gemeinsam in getrennte leere Profile zurückgespielt. Der passende Code öffnete nur den damaligen Stand. Spätere Messungen fehlten wie erwartet. Der geschlossene Hinweis blieb im Zielprofil geschlossen. Der Test erzeugt kein installierbares Supervisor-Backup.

## Browser und unabhängige Sichtprüfung

Die Prüfung folgte [Designsystem](../../DESIGN.md) und [Bedienkonzept](../superpowers/specs/2027-01-01-bedienung-093.md). Chrome 159 und WebKit 27.2 renderten die Oberfläche mit synthetischen Daten. Das ausgelieferte Kartenskript im Home-Assistant-Frontend 20261125.7 entsprach dem Build. Die URL trug `?v=1.0.0-RC1`. Die SHA-256-Prüfsumme war `9eab4e15dc474c81bb5ddb1bca0e6bdd0f3b12161111b3db35262d500dec90df`.

| Aufnahmen zum Kandidaten | Anzahl |
| --- | ---: |
| App mit Bericht, Einrichtung und Fehlerzuständen | 270 |
| Bedienabläufe, CSV, Wetter, Hinweise und Einbettung | 114 |
| Isolierte Lovelace-Karte | 184 |
| Home-Assistant-Frontend und Editor einschließlich Startansicht | 148 |
| Rundung, zwei Tabs, Kleinstwerte, Fokus, Nullprognose und Wiederanlauf | 92 |
| **Insgesamt** | **808** |

Hinzu kommen je 24 Ansichten der vier Zwischenstände. Das separate Prüfarchiv umfasst 904 Originalaufnahmen mit Prüfsummen. Überprüft wurden 320, 360, 390, 430, 768, 1024, 1440 und 1920 CSS-Pixel, Hell und Dunkel, System- und HA-Farben, reduzierte Bewegung, Touch-Emulation, Tastatur, 200 % Grundschrift, erzwungene Farben und echter Chrome-Zoom von 125 bis 400 %. Die Ausgabe bei 400 % erfasst auch das Ende der Seite. Erststart, leere und vollständige Jahre, sehr lange Werte, Lücken, Anmeldung, laufende Abfrage und Verbindungsstörung wurden getrennt betrachtet.

Die unabhängige Prüfung bestätigte mit den Testdaten 2.554,2 gegenüber 2.893,7 kWh für Januar bis November und damit −11,73 %. Den geschätzten 441,65 € stehen 445,50 € Zahlungen gegenüber. Die Differenz von 3,85 € ist ein geschätztes Guthaben. Die Dezemberprognose von 590 kWh fließt ausschließlich in die Jahresprognose ein.

- Ein positiver Wert von 0,01 kWh hat auf der Skala bis 60 kWh einen kaum sichtbaren Balken. Ein Dreieck macht ihn erkennbar. Die lineare Skala bleibt erhalten. Gemessene Null und Nullprognose haben getrennte, bedarfsabhängige Ringe in der Legende.
- Beim Wechsel des Datenjahres bleibt die aktiv gewählte Periode samt Tabstopp erhalten. In WebKit löste ein beim Fokussieren unter dem Mauszeiger vorbeigeschobener Monat eine Vorschau aus. Die Aufzeichnung der Zeigerereignisse bestätigte, dass der feste Monat erhalten blieb und nach dem Verlassen wieder erschien. Die Tastaturprüfung wurde zusätzlich mit dem Zeiger außerhalb des Diagramms durchgeführt.
- Der Editor verbirgt die Startansicht bei ausgeschaltetem Vergleich. Vier Durchläufe mit Summe und Wetter, jeweils mit und ohne eingerichtete Wetterdaten, erhielten die Auswahl beim Umschalten. Sechs Konfigurationen wurden gespeichert und nach dem Neuladen kontrolliert. Bei 24 Stichproben an der Karte mit 320 und 1440 px meldete axe-core keine Verstöße. Für die Vergrößerung im Home-Assistant-Frontend wurde die Schrift am Wurzelelement zusätzlich von 14 auf 28 px gesetzt, da die Browser-Grundeinstellung dort wirkungslos blieb.
- Die Messungen ergaben keine horizontalen Überläufe oder Überschneidungen. Der Größencheck markiert unterstrichene Quellenlinks im Fließtext. Das native Auswahlfeld kürzt bei 320 px einen sehr langen Stationsnamen. Die Kennung steht vorn und die vollständige Auswahl darunter. Der äußere Home-Assistant-Dialog kürzt bei 390 px seinen Titel. Alle Bedienelemente blieben erreichbar. Die unabhängige Sichtprüfung bestätigte die Korrekturen. Ein physisches Touchgerät und ein echter Screenreader wurden nicht getestet. Eine WCAG-Zertifizierung liegt nicht vor.

## Laufzeit und Grenzen

Python 3.12.16 und Node.js 26.15.1 dienten für die lokalen Tests. Die Linux-Images liefen auf ARM64 in einer lokalen VM und auf AMD64 unter QEMU. Beide starteten ohne Browserpakete mit UID 10001, Datenverzeichnis 0700 und SQLite-Datei 0600. Direkte Zugriffe außerhalb des erlaubten Ingress-Pfads erhielten HTTP 403. Die 24 Dateien der installierten App einschließlich Startskript stimmten je Image mit der Quelle überein. Je Architektur bestanden alle 257 Python-Tests im Container ohne externes Netzwerk.

Alle Prüfungen verwendeten synthetische Daten. Bei einer frühen fehlschlagenden Testreproduktion begann eine DNS-Auflösung, nachdem ein Testdouble bereits beendet war. Der Vorgang wurde vor dem HTTP-Aufruf abgebrochen. Die betroffenen Tests sperren den Transport jetzt zusätzlich. Es gab keine echte Portalanmeldung, keinen Abruf privater Messwerte und keinen Eingriff in eine produktive Installation.

Vor der stabilen Veröffentlichung bleiben die [Praxistests](../../TESTS.md#abnahme-vor-dem-dauerbetrieb) offen. Dazu gehören die echte Installation und das Update über Marketplace und Supervisor, Wiederanlauf und gemeinsame Wiederherstellung auf Zielhardware, ein nativer AMD64-Lauf des Kandidaten und ein tatsächlicher Monatswechsel mit späterer Korrektur. Das lokale Prüfprotokoll ersetzt keine dieser Beobachtungen.
