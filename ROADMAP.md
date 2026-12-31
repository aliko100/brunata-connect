# Roadmap für BRUNATA Connect

**Aktueller Teststand der App ist 0.2.1.** Der nächste Funktionsschritt ist 0.3.0. Die optionale Geräteintegration hat eine eigene Versionsnummer. Die Schwerpunkte geben die Reihenfolge der Entwicklung vor. Was bereits früher nutzbar ist, bleibt erhalten.

| Version | Schwerpunkt | Woran wir die Umsetzung prüfen |
| --- | --- | --- |
| 0.2.0 | Gerät und wählbare Sensoren ohne MQTT | Gerät per Code koppeln, Sensoren auswählen und wieder abwählen. Die lokale Anzeige und bestehende MQTT-Installationen bleiben nutzbar. |
| **0.2.1** | Integration und Praxistest | Update von 0.1.3 mit Sicherung prüfen. Messwerte, Zeitplan und MQTT-Sensoren bleiben erhalten. Die erste Verbrauchsübersicht zeigt den Vorjahresvergleich und geschätzte Kosten. |
| 0.2.2 | Korrekturen bei Bedarf | Befunde aus dem Praxistest reproduzieren, durch Regressionstests absichern und beheben. Diese Version entfällt, wenn es nichts zu korrigieren gibt. |
| **0.3.0** | Einrichtungsassistent und intelligente Synchronisierung | Vom ersten Zugang bis zum geprüften Import führen. Später eintreffende Monatswerte erkennen, Lücken gezielt nachladen und den nächsten Abruf erklären. |
| 0.4.0 | Dashboard und Jahresvergleiche | Vorhandene Monats- und Vorjahresansicht zu frei wählbaren Vergleichsjahren ausbauen. Gleiche Zeiträume vergleichen und fehlende Werte, echte Nullen und Prognosen getrennt zeigen. |
| 0.5.0 | Heizkosten und Abschlagsberechnung | Die Schätzung aus Arbeitspreis und monatlichem Grundpreis um Tarifzeiträume und gezahlte Abschläge ergänzen. Erwartete Differenzen mit Zeitraum und Berechnungsgrundlage ausweisen. |
| 0.6.0 | Benachrichtigungen und Datenexport | Auf Wunsch über neue Messwerte oder anhaltende Abruffehler informieren. Ausgewählte Zeiträume mit Einheiten und Datenstatus exportieren. |
| 0.7.0 | Wetterbereinigung und Verbrauchsanalyse | Gemessene und bereinigte Werte getrennt vergleichen. Datenquelle, Berechnung und Grenzen nachvollziehbar darstellen. |
| 0.8.0 | Eigene Dashboard-Karte für Home Assistant | Die wichtigsten Verbrauchswerte direkt im Home-Assistant-Dashboard anzeigen. Themes, Mobilansicht, Tastatur und fehlende Daten prüfen. |
| **1.0.0** | Stabile, umfassend getestete Veröffentlichung | Neuinstallation, Update, Wiederanlauf, Datenerhalt und Rücknahme auf unterstützten Plattformen nachweisen. Kritische Fehler schließen und bekannte Grenzen dokumentieren. |

## Nächster Schritt nach dem Praxistest

Für 0.3.0 bauen wir auf der vorhandenen Einrichtung, der Zeitplanung mit zwei Terminen und der Wiederholung fehlgeschlagener Abrufe auf. Ein fehlgeschlagener erster Abruf muss sich gezielt wiederholen lassen. Ein erfolgreicher Abruf ohne neuen Messmonat bleibt von einem Verbindungsfehler unterscheidbar. Bestehende Installationen behalten ihre Einstellungen und müssen den Assistenten nicht erneut durchlaufen.

Vor jedem Funktionsschritt werden Nutzerbedarf, Abnahmekriterien und Tests im [Entwicklungsablauf](AGENTS.md) konkretisiert. Sichtbare Änderungen folgen dem [Designsystem](DESIGN.md) und erhalten eine unabhängige Browserprüfung. Die [Änderungsliste](brunata_connect/CHANGELOG.md) dokumentiert den tatsächlichen Lieferumfang.
