# Designprüfung vom 31. Dezember 2026

**BRUNATA Connect 0.2.1 · Lokaler Entwicklungsstand**

[Produkt](../../PRODUCT.md) · [Designsystem](../../DESIGN.md) · [Prüfschritte](../../TESTS.md) · [Akzeptanzkriterien](../superpowers/specs/2026-12-31-verbrauch-design.md)

## Prüfgrundlage

Der Gegenstand ist die echte Ingress-Oberfläche mit den ausgelieferten Skripten und Stylesheets. Das Konto, die Zeit, die Verbrauchswerte und alle Preise sind synthetisch. Beispiele in diesem Bericht und der begleitenden Bildergalerie zeigen keine Wohnung einer realen Person. Die Ansichten wurden mit einem lokalen HTTP-Server, der produktiven Statusberechnung und SQLite im Arbeitsspeicher erzeugt.

Die Bestandsanalyse, die unabhängige gestalterische Kritik und die technische Prüfung folgten dem Impeccable-Modus *Operate*. Die visuelle Aufgabe besteht darin, eine Zahl mit ihrem Messzeitraum und ihrer Verlässlichkeit zu zeigen. Die Hausmarke und das Farbkonzept bleiben erhalten. Gemeinsame Ausrichtung, Platz und Trennlinien strukturieren Kennzahlen und Bedienwege. Eigene Karten, Schatten und Animationen je Zahl würden den Vergleich erschweren.

## Befunde und Entscheidungen

Die Ausgangsansicht erhielt in der heuristischen Einschätzung 20 von 40 Punkten und im technischen Audit 12 von 20 Punkten. Der jüngste belegte Monat war bei fehlendem Vormonat nicht sichtbar. Beim ersten Start lag der Zugang am Telefon weit unterhalb einer leeren Übersicht. Eine echte Null bekam eine positive Balkenhöhe. Lange Zahlen überlappten teilweise. Hintergrundabfragen konnten Benutzeraktionen verdrängen.

Die Überarbeitung trennt **Verbrauch** und **Einstellungen**. Neue Nutzer gelangen zum Zugang. Nach dem Einrichten steht der erste Import im Vordergrund. Für wiederkehrende Abfragen stehen Messmonat, Jahresstand, Änderung und ungefähre Kosten zusammen. Temperaturbereinigung, Abrechnung und Kostenprognosen gehören nicht zu dieser Anzeige.

Das erste vollständige Review der überarbeiteten Oberfläche bewertete die Bedienung mit 30 von 40 Punkten und die technische Ausführung mit 15 von 20. Es folgten fokussierte Korrekturen und erneute Aufnahmen. Beide Bewertungen sind Momentaufnahmen vor den letzten Korrekturen.

| Priorität | Beobachtung | Änderung und Nachweis |
| --- | --- | --- |
| P1 | Monatsnamen überlagerten sich bei 32 px Standardschrift. | Eigenes chronologisches Raster bei knapper Breite. Die Namen bleiben bei 320, 390 und 430 px getrennt anwählbar. |
| P1 | Positive Balken und Legende verschwanden bei erzwungenen Farben. | Vollfläche, Umriss und Schraffur mit Systemfarben. Messungen, Vorjahresprognose, Null und Lücken in beiden Modi geprüft. |
| P1 | Der Tastaturfokus auf „Tarif ändern“ schnitt den Betrag. | Negativen Abstand entfernt. Kontur und Betrag in heller und dunkler Darstellung getrennt gemessen. |
| P2 | Ein anderes Diagrammjahr zeigte weiterhin die Prognose aus der aktuellen Übersicht. | Nur im passenden Diagrammjahr einblenden. Hin- und Rückwechsel geprüft. |
| P2 | Im Kontrastmodus war die aktive Navigation schwer zu erkennen. | Aktive Ansicht zusätzlich unterstrichen. Primäraktionen verwenden die Systemtextfarbe auch für die Textfüllung. |
| P2 | Tab durchlief zwölf Monatsziele. Die Mausvorschau verdrängte die Auswahl. | Ein Tabstopp. Pfeile, Pos1, Ende und Escape bedienen die Details. Nach der Vorschau ist die bisherige Auswahl wieder sichtbar. |
| P2 | Fehlermeldungen für Tarif und Kontrolltag waren zu allgemein. | Feld benennen, fokussieren und die Meldung zuordnen. Die Korrektur erhält den Entwurf und entfernt überholte Meldungen. |
| P2 | Bei Störungen blieb der Bezug des Zeitstempels unklar. | Letzten erfolgreichen Abruf nennen und direkt ins Protokoll führen. Bei MQTT-Ausfall die lokale Verfügbarkeit und den Weg zur Ausgabe zeigen. |
| P3 | Sehr schmale Monatsziele waren schwer zu treffen. | Größere Tasten am Monatsnamen, zusätzlich Vor- und Zurücktasten bei wenig Platz. Mindesthöhe der nativen Auswahllisten auch in WebKit 44 px. |

Im Code-Review fielen weitere Risiken auf. Eine verspätete Antwort konnte einen neueren Entwurf überschreiben. Beim Wechsel des Benutzernamens oder dem Löschen des Zugangs musste ein unverändert mitgeführtes Passwort zuverlässig verschwinden. Hierfür gibt es eigene Browserfälle. Weitere Nachprüfungen betreffen den Weg zur Gerätekopplung, den Status nach abgebrochener Wiederholung und den Vorrang eines Ist-Werts gegenüber einer Prognose.

Im Test mit zwei Fenstern übernahm die Übersicht nach einem Tarifwechsel sofort die neuen Kosten, das bislang unberührte Formular behielt die früheren Preise. Bei der nächsten Statusabfrage zieht das Formular jetzt mit. Ein abweichender Entwurf bleibt mit beiden Eingaben und Fokus erhalten. Eine Meldung am Tarif erklärt die Änderung. Zuerst löschte eine ungültige Eingabe den Hinweis zu früh. Der Test umfasst jetzt auch die Eingabe „13,“, den Speicherversuch, die Korrektur auf „13,5“ und eine weitere Abfrage. Die Fehlermeldung endet mit der Korrektur. Der Hinweis zum inzwischen gespeicherten Tarif bleibt, solange der Entwurf abweicht.

## Was die Bilder belegen

Die [reproduzierbare Prüfung](../../brunata_connect/tests/visual_qa.py) lieferte 76 Chrome- und 62 WebKit-Aufnahmen. Alle 138 Zustände wurden visuell in Gruppen und bei Auffälligkeiten in Originalgröße geprüft. Die Übersicht wurde pro Engine hell und dunkel bei 320, 360, 390, 430, 768, 1024, 1440 und 1920 CSS-Pixeln aufgenommen. Nähere Einzelheiten stehen im [Prüfprotokoll](../../TESTS.md).

- **Fachliche Plausibilität** Bei 406,7 kWh im November und 2.554,2 kWh seit Januar zeigt die Testwohnung bei 12,7 ct/kWh und 6,90 € je Monat ungefähr 58,55 € bzw. 400,28 €. Der Vergleich mit 2.893,7 kWh im Vorjahreszeitraum ergibt −11,73 %. Die schraffierte Dezemberprognose von 590 kWh erscheint nur im Diagramm und in der Jahresprognose von 3.144,2 kWh.
- **Zwei Fenster** Die beiden Browser zeigen bei 320 px hell und 1440 px dunkel den erhaltenen Entwurf mit 13,5 ct/kWh und 6,90 €/Monat. Nach dem Tarifwechsel auf dem zweiten Gerät rechnet die Übersicht mit den gespeicherten 15 ct/kWh und 3 €/Monat. Für 2.554,2 kWh in elf Monaten ergeben sich 416,13 €.
- **Sonderfälle** Ohne Preis bleibt der Betrag offen. Bei 0 kWh bleibt der Grundpreis. Bei einem fehlenden Monat zwischen Januar und dem jüngsten Messmonat bleiben Summe und Schätzung offen. Die Jahreswahl beeinflusst das Diagramm, die passende Prognose und die Tabelle. Die Kennzahlen oben behalten ihren Messzeitraum.
- **Lesbarkeit** Die hellen und dunklen Haupttexte lagen auf der Grundfläche bei rund 13,9 bzw. 15,1 zu 1, die Nebentexte bei 6,1 bzw. 9,2 zu 1. Die Vergleichsbalken erreichten 3,8 bzw. 6,9 zu 1. Die automatisierten Prüfungen meldeten keine Überbreite, überlappenden Wörter, geteilten Zahlen oder abgeschnittenen Auswahltexte in den aufgenommenen Zuständen.
- **Zoom und Eingabe** Bei 125, 150, 200 und 400 % Seitenzoom nahm die verfügbare Breite von 1.024 auf 320 CSS-Pixel ab. Die vollständigen PNGs blieben 1.280 Bildpunkte breit. Die separate Prüfung mit 32 px Standardschrift belastet die Monatsnamen anders als der Seitenzoom. Der ausgewählte Monat, der Tastaturfokus und die Geometrie der Übersicht blieben nach einer unveränderten Statusabfrage stabil.
- **Werkzeuge** Die ausgewählten axe-core-Regeln bis WCAG 2.2 AA meldeten in den 138 Aufnahmen keine Verstöße. Impeccable `measure align` meldete bei 320 und 1440 px keine Abweichungen. Die Quellprüfung markierte das wiederholte Streifenmuster. Es unterscheidet Prognosen von Messwerten, auch ohne Farberkennung. Die beiden gerenderten URL-Prüfungen waren ohne Befund.
- **Offene Werkzeugmeldung** Impeccable `first-viewport` zeigte bei 390 und 1440 px die vollständige Kennzahlengruppe und den klickbaren Abrufknopf. Es beendete sich mit Fehlercode 1, weil die Zahlen aus der Testdatenbank im echten Frontend keinen Musterhinweis tragen. Die Galerie kennzeichnet alle Testdaten ausdrücklich. Die ausgelieferte App enthält keine vorbelegten Musterpreise oder Verbräuche.

Auch die Prüfungen selbst wurden getestet. Eine absichtlich fehlende Säule eines positiven Messwerts, eine entfernte Vorjahresprognose und ein HTTP-Fehler beim Laden von `chart.css` ließen die jeweiligen Prüfungen wie erwartet scheitern. Die unveränderte App bestand diese Kontrollen.

## Unabhängige Nachprüfung

Die gestalterische Nachprüfung erteilte **ship** für die erneute Kontrolle der acht beanstandeten Punkte F1 bis F8. Grundlage waren die beiden Aufnahmeserien, die Layoutdaten und eigene Chrome-Interaktionen bei 320, 390 und 1440 px. Es blieben in diesem Umfang keine wesentlichen Beanstandungen.

Die unabhängige technische Nachprüfung bestätigte die Behebung aller sechs Punkte B1 bis B6. Bei 16 und 32 px Standardschrift blieben die Monate über neun geprüfte Breiten von 320 bis 1920 px getrennt lesbar. Bei 390 px betrug der Abstand zwischen Kosten und Tarifknopf in Chrome 9 px und in WebKit 8,72 px. Alle 20 simulierten Berührungen der Balken und Monatsnamen wählten den erwarteten Monat aus. Beide Kontrastmodi, feldbezogene Fehler, Tastaturnavigation und die Rückkehr zur vorherigen Auswahl nach der Mausvorschau wurden bestätigt.

Eine ergänzende visuelle Nachprüfung der Tarifänderung erhielt ebenfalls **ship**. Der Prüfer bestätigte anhand der Aufnahmen, der Messprotokolle und des Quellcodes den sichtbaren Fokus und den lesbaren Hinweis. Die abschließende Sichtprüfung der acht Tarifaufnahmen mit einem ungültigen und einem korrigierten Entwurf bestätigte die gleichzeitige Anzeige beider Meldungen und das richtige Ende der Feldfehlermeldung. Die vier Zoomaufnahmen waren vollständig. Den schreibenden Test mit zwei Fenstern deckt die Browser-Testsuite ab.

Die Bewertung gilt für den lokalen Browseraufbau. Sie ersetzt weder eine vollständige WCAG-Konformitätsprüfung noch den Test im produktiven Home-Assistant-Ingress, mit eigenem Portalzugang, echtem Broker, physischem Touchgerät oder Screenreader.

## Korrekturen aus der Gesamtprüfung

| Befund | Wirkung und Kontrolle |
| --- | --- |
| Kalenderkennung beim Zurücksetzen gelöscht | Ein neuer Import konnte nach dem Neustart als Altbestand gelten. Die App legt beim Reset die aktuelle Kennung fest. Der Kontowechsel mit neuem Import und deaktivierter Automatik behält nach dem Neustart 150 kWh und 27,25 €. |
| Bereits gespeicherte Teile der Einrichtung nicht löschbar | Ohne Zugang lässt sich der lokale Stand auch bei einer Geräteauswahl, einem Zeitplan oder einem Fehler ohne Messwerte löschen. Beim ganz leeren Erststart bleibt die Aktion ausgeblendet. |
| Browser kennt die gespeicherte Zeitzone nicht | Die App zeigte trotz erfolgreicher HTTP-Antwort einen Verbindungsfehler. Mit der Testzone `Factory` zeigt WebKit jetzt UTC an und Chrome die unterstützte Zone. Beide behalten die Messwerte und den unveränderten Zeitplan. |
| Alte MQTT-Ausgabe nach Moduswechsel | Eine verzögerte Bestätigung konnte nach dem Umschalten weitere Nachrichten auslösen. Tests für Reset, Abschalten, Wiedereinschalten und verspäteten Fehler prüfen, dass der frühere Auftrag keine weiteren Daten an den Client übergibt. Bereits übergebene Nachrichten können noch eintreffen. |

Die abschließende visuelle Nachprüfung ergab **ship** für acht neue Aufnahmen im Vergleich mit den bisherigen Referenzfällen. Bei 320 und 1024 px blieb „Lokale Daten zurücksetzen“ im teilweise eingerichteten Zustand klar erkennbar. Die Zeitzonenansichten bei 320 und 1440 px zeigten beide Abrufzeiten im erwarteten Format. Die Testsuite und der zusätzliche Kontowechsel prüften das tatsächliche Zurücksetzen. Die Layoutmessungen der übrigen 130 Fälle blieben unverändert.

## Erkenntnisse für den nächsten Durchlauf

| Phase | Folgerung |
| --- | --- |
| Anforderungsanalyse | Null, Lücke, Prognose und letzter erfolgreicher Abruf brauchen eigene Fälle. Beide Tarifbestandteile vorab festlegen. |
| Planung | Die Datenübergabe und die Zuständigkeit für Diagrammjahr und Jahresprognose gemeinsam spezifizieren. |
| Delegation | Diagramm und API ließen sich parallel bearbeiten. Navigation, Status und Formulare waren als ein Paket umfangreich. Den Erhalt von Entwürfen und den Kontowechsel künftig als eigenes Prüfpaket behandeln. |
| Umsetzung | Die einfachen Klickabläufe reichten für verzögerte Antworten nicht aus. Tests mit gezielt verzögerten Anfragen fanden die Fehler früh. |
| Prüfung | Zwei Browser und die unabhängigen Prüfer ergänzten die Layoutmessung. Die erste Zoomserie war beschnitten. Chrome zeigte noch Touch-Rückmeldung und WebKit meldete trotz Touch-Emulation keine Berührungspunkte. Die aktuelle Prüfung kontrolliert PNG-Maße und den Monat nach der Aufnahme. Sie wartet bei Zoom den Farbwechsel der Navigation ab. |
| Integration | Der lokale Ingress-Pfad und zwei getrennte Ursprünge decken Speicher- und Framegrenzen ab. Gemeinsame Einstellungen in zwei Fenstern parallel prüfen. Die Freigabe am Zielgerät und die Veröffentlichung bleiben eigene Schritte. |
