# Vergleich des Monatsimports am 1. Januar 2027

**Der Kölner Direktabruf stimmt mit dem bisherigen Import überein.** Die echte Vergleichsprüfung und die zusätzlichen synthetischen Testreihen sind getrennt ausgewertet.

## Einmaliger Vergleich am Bewohnerkonto

Am 1. Januar 2027 wurden die Zugangsdaten lokal verdeckt eingegeben. Der neue Sitzungsablauf bestätigte die Bewohnerrolle. Die Auswahlseite und alle drei angebotenen Jahresantworten wurden jeweils einmal geladen. Dieselben unveränderten Antworten gingen im Arbeitsspeicher zusätzlich an die ursprüngliche Funktion `http_months` aus 0.5.0 (`4626bb8`). Der alte Auswerter stimmte auch bei der Reihenfolge und den Parametern der Anfragen überein. Es gab keinen zweiten Anmeldeversuch.

- 24 abgeschlossene Messmonate und eine Prognose, alle 25 Werte als Dezimalzahlen mit demselben Monat und Status. Keine fehlenden, zusätzlichen oder abweichenden Werte.
- Beide Versionen ergaben nach dem Speichern in getrennten temporären SQLite-Datenbanken dieselben Monatsreihen, Änderungslisten und Sensordaten. Eine erneute Übernahme derselben Antworten meldete keine neuen oder korrigierten Messungen.
- Sechs Vergleiche mit den vorhandenen Home-Assistant-Sensoren waren erfolgreich. Geprüft wurden der letzte Abrechnungsmonat samt Stichtag, sein Verbrauch, die Jahressumme, der entsprechende Vorjahreszeitraum, die prozentuale Änderung und die Jahresprognose.

Der Abgleich verwendet den tatsächlich erfolgreichen HTML-Weg von 0.5.0. Der frühere grafische Ersatzweg wurde separat mit synthetischen Daten geprüft. Die produktive SQLite-Datei wurde weder geöffnet noch geändert. Home Assistant stellte die sechs Referenzen bereit, keine vollständige Monatsliste. Zugangsdaten und einzelne Portalantworten oder Messwerte wurden für den Vergleich nicht gespeichert. Die Prüfung umfasst ein Bewohnerkonto und einen Abrufzeitpunkt. Die nachfolgenden Verschärfungen bei mehrdeutigen Angaben und unterbrochenen Anmeldungen wurden lokal mit Testdaten geprüft.

## Offlinevergleich

Alle 96 synthetischen Ist-Zuordnungen und sechs vollständige Speicherausgaben stimmen zwischen 0.5.0 und 0.5.1 überein.

### Vorgehen

Zwei getrennte Python-Prozesse erhielten dieselben erzeugten HTML-Seiten. Als externe Referenz diente der unveränderte Arbeitsbaum von 0.5.0 bei `4626bb8` mit `app.portal.MonthlyPage` und `decode_chart`. Für 0.5.1 kamen die gleichnamigen Funktionen aus `app.monthly` zum Einsatz. Die Referenz lief in ihrer eigenen Testumgebung. Die [dauerhaften Referenztests](../../brunata_connect/tests/test_import_parity.py) benötigen nur Python 3.12 und Zeitzonendaten.

Die drei positiven Tests liefen auch mit dem alten Modul als Parser. Beide Prozesse verwendeten jeweils das eigene `app.model.Store` mit SQLite im Arbeitsspeicher. Ein temporäres Prüfprogramm verglich nach jedem Speichern die Änderungslisten, sämtliche nach Monat und Prognose sortierten Spalten der Tabelle `readings` und das vollständige `Store.payload` zum jeweiligen Stichtag. Die mit sortierten Schlüsseln erzeugten JSON-Ausgaben waren bytegleich. Die Referenztests prüfen zusätzlich unabhängig vorgegebene Monatswerte und Summen.

| Prüfung | Beobachtung |
| --- | --- |
| 2023 bis 2026 mit je zwölf Monaten | Je 48 Punkte für Mitternacht am Monatsersten in Berlin und in UTC. Auch im Sommer, am Jahreswechsel und bei umgekehrter Punktreihenfolge stimmen Kalenderjahr, Monat und kWh. Die Vergleichsreihe blieb außen vor. |
| Monatsabschluss | Am 1. März 2024 reicht der Verlauf bis zum 29. Februar. Am 1. Januar 2027 endet er am 31. Dezember 2026. Die Jahressummen betragen 2.092,359 kWh und im Vorjahr 2.091,359 kWh. |
| Prognose | Zehn Messmonate ergeben 2.069,234 kWh. November und Dezember erhöhen nur die Jahresprognose auf 2.092,359 kWh. |
| Lücken und Null | Januar mit 0 kWh bleibt erhalten. Februar bis April fehlen bei leerem Wert, leerem Punkt und ausgelassenem Monat. Ist-Summe und Jahresprognose bleiben offen. |
| Korrektur und Wiederholung | Mai wechselt von 10,01 auf 10,011 kWh. Der Dezember-Ist-Wert von 1.234,568 kWh ersetzt die Prognose von 1.234,567 kWh. Ein identischer Folgeimport meldet keine Änderung. |

Die sechs Zustände umfassen 48, 48, 12, 3, 3 und 3 gespeicherte Zeilen. Die geprüften kWh mit bis zu drei Nachkommastellen stimmen als Dezimalwerte ohne Toleranz überein. Die Ausgabe verwendet wie bisher Fließkommazahlen. Beliebige JSON-Zahlenpräzision wurde nicht geprüft.

## Frühere Diagrammauswertung

Ein zusätzlicher Durchlauf verwendete für jedes der vier Jahre und beide Zeitstempelvarianten Januar bis Oktober als Ist-Werte und November und Dezember als Prognosen. Alle **80 Ist-Werte und 16 Prognosen** stimmten pro Auswertungsweg mit dem HTML-Import beider Versionen überein.

1. Node.js führte die unveränderte Funktion `CHARTS` aus 0.5.0 auf synthetischen Highcharts-Objekten aus. Das alte `parse` wertete die erzeugten Monatsnamen und Prognosemerkmale aus.
2. `parse_svg` erhielt unabhängig vorgegebene Achsenbeschriftungen von Jan bis Dez einschließlich Mrz sowie deutsche Dezimalwerte mit Stern bei Prognosen.
3. Ohne Stern in der SVG-Beschriftung übernahm `parse_svg` das Prognosemerkmal aus dem passenden Highcharts-Snapshot.

Dieser Vergleich prüft die Zuordnung in den alten Auswertungsfunktionen. Er umfasst weder die Darstellung im Browser noch das Auslesen realer SVG-Elemente. Seiten, deren Werte erst nach Ausführung von JavaScript sichtbar werden, sind durch den direkten HTML-Import nicht abgedeckt.

## Bewusst strengere Grenzen

Der alte HTML-Parser akzeptierte sechs zusätzliche Testfälle. Der neue Parser wies alle sechs vor dem Speichern zurück. Geprüft wurden ein Zeitstempel im falschen Jahr, der zweite statt des ersten Monatstags, ein widersprechender Monatsname, widersprüchliche Prognosemerkmale, ein gleichzeitiger Ist- und Prognosewert für denselben Monat und die flächenbezogene Einheit kWh/m². Eine spätere Korrektur in einem eigenen Import bleibt zulässig.

## Referenztests wiederholen

Im Verzeichnis `brunata_connect` mit Python 3.12.16 geprüft. Der folgende Aufruf wiederholt die vier eigenständigen Tests ohne installierte Zusatzpakete. Der historische Vergleich mit 0.5.0 und den Diagrammfunktionen war eine separate Einmalprüfung.

```sh
python -B -S -m unittest discover -s tests -p test_import_parity.py -v
```
