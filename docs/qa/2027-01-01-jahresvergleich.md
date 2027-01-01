# Freier Jahresvergleich im Monatsbericht

## Befund am bestehenden Dashboard

Chromium, 390 × 850, synthetischer Fall `missing`, 1. Januar 2027. Die aktuellen Kennzahlen und der Abrufstand sind gut getrennt. Das Diagramm markiert fehlende Messwerte und echte Nullen bereits unterschiedlich.

- **P1** Die Auswahl lässt nur ein Jahr ändern. Das automatisch berechnete Vorjahr kann ganz fehlen, obwohl ältere Daten vorliegen.
- **P1** Bei Lücken im April und November stehen oben Striche. Wer vergleichbare Monate auswerten will, muss beide Reihen selbst durchgehen und addieren.
- **P2** Auf dem Telefon füllt die Legende bereits eine Zeile. Jede zusätzliche Anzeige braucht Platz zum Umbrechen.

## Aufgabe und Konzept

Als Bewohner möchte ich zwei Heizjahre auch mit Abstand vergleichen und sehen, für welche Monate der Unterschied gilt. Die [bestehenden Bedienelemente und Farben](../../DESIGN.md) bleiben erhalten. Zwei native Felder mit mindestens 44 px Höhe stehen beim Diagrammtitel. Die Darstellung richtet sich nach der Breite des Diagramms. Petrol und der breitere Balken stehen für das gewählte Jahr, der schmalere graue Balken für die Basis. Summen und Änderung gehören direkt zu den gemeinsamen Messmonaten. Die aktuellen Kennzahlen oben bleiben unabhängig davon.

## Abnahme

1. Mit Messwerten aus 2026, 2025 und 2022 öffnen. 2026 und 2025 erscheinen zuerst. Fehlt 2025, dient 2022 als Basis. Auswahl des anderen Jahres tauscht die Reihen. Bei nur einem Jahr gibt es keine zweite Reihe.
2. 2022 als Basis wählen. Nur beidseitig gemessene Monate zählen, einschließlich 0 kWh. Getrennte Zeiträume werden einzeln genannt. Prognosen erscheinen im Diagramm und in den Details. Bei fehlender Schnittmenge entfallen die Summen, bei 0 kWh als Basis die Prozentangabe.
3. Per Tab, Pfeiltaste, Maus oder Touch einen Monat prüfen und die Tabelle öffnen. Beide Jahreszahlen und Werte müssen übereinstimmen. Eine Statusabfrage erhält Auswahl und Fokus.
4. Die schmale Karte im breiten Fenster sowie die App in Hell und Dunkel bei 320 bis 1920 px, mit Zoom, großer Schrift und Systemfarben prüfen.

## Komponentenprüfung am 1. Januar 2027

Die sechs Fälle in `tests/test_year_comparison.py` prüfen das ausgelieferte Diagramm in einem 288 px breiten Shadow DOM. Der anfänglich rote Test zeigte 2027 aus dem Abrufziel und eine zweite Tabellenspalte ohne Messwerte. Die Auswahl verwendet jetzt ausschließlich Jahre mit Messwerten. Auch der Wechsel aus dem leeren Zustand und der Tausch über beide Felder sind geprüft.

Die Browserfälle `comparison` und `one-year` in `tests/visual_qa.py` nutzen die echte App mit synthetischen Daten. Im Fall 2026 gegenüber 2022 ergeben Januar, Februar und Juli zusammen 1.229,6 kWh gegenüber 1.300 kWh und damit −5,42 %. Die obere Jahressumme bleibt bei 2.554,2 kWh. Bei 390 px brach der Browser „Jan–Feb“ am Gedankenstrich um. Jeder zusammenhängende Zeitraum bleibt jetzt auf einer Zeile. Die Browserprüfung kontrolliert dies mit einem DOM-Range.

Die 320-px-Ansicht nutzt ein Monatsraster und die gestapelte Tabelle. Bei 360, 390 und 430 px stehen die Monatsnamen versetzt. Bei 768, 1024, 1440 und 1920 px nutzen die Monate eine Zeile. In beiden Farbschemata bleiben Reihen und Symbole unterscheidbar. Die Prüfung umfasst außerdem 200 % Grundschrift, erzwungene Systemfarben und die Fokusposition nach einem Statusabruf in Chromium. Die Gesamtprüfung mit Browserzoom, die reale Home-Assistant-Karte und die unabhängige Endabnahme erfolgen separat.
