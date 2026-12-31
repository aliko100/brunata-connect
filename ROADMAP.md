# Roadmap für BRUNATA Connect

**Aktueller Teststand von App und Integration ist 0.3.1.** Als Nächstes folgt 0.4.0 mit erweiterten Jahresvergleichen. Die Einträge bis einschließlich 0.3.0 beschreiben frühere Fassungen.

| Version | Schwerpunkt | Woran wir die Umsetzung prüfen |
| --- | --- | --- |
| 0.2.0 | Gerät und wählbare Sensoren | Erste Geräteintegration mit Verbindungscode und eigener Sensorauswahl. |
| 0.2.1 | Integration und Praxistest | Verbrauchsübersicht, Vorjahresvergleich und erste Kostenschätzung. Der Praxistest war erfolgreich. |
| 0.3.0 | Einrichtungsassistent und intelligente Synchronisierung | Frisch anmelden, Verlauf automatisch einlesen, Sensoren nur in Home Assistant wählen. Ohne MQTT und ohne Codeeingabe. Verfügbare Lückenjahre nachladen und den nächsten Abruf erklären. |
| **0.3.1** | Geführte Installation über den Marketplace | Einmal die Integration installieren. Die App nach Zustimmung automatisch bereitstellen und nach dem Import im selben Dialog die Sensoren wählen. |
| 0.4.0 | Dashboard und Jahresvergleiche | Vorhandene Monats- und Vorjahresansicht zu frei wählbaren Vergleichsjahren ausbauen. Gleiche Zeiträume vergleichen und fehlende Werte, echte Nullen und Prognosen getrennt zeigen. |
| 0.5.0 | Heizkosten und Abschlagsberechnung | Die Schätzung aus Arbeitspreis und monatlichem Grundpreis um Tarifzeiträume und gezahlte Abschläge ergänzen. Erwartete Differenzen mit Zeitraum und Berechnungsgrundlage ausweisen. |
| 0.6.0 | Benachrichtigungen und Datenexport | Auf Wunsch über neue Messwerte oder anhaltende Abruffehler informieren. Ausgewählte Zeiträume mit Einheiten und Datenstatus exportieren. |
| 0.7.0 | Wetterbereinigung und Verbrauchsanalyse | Gemessene und bereinigte Werte getrennt vergleichen. Datenquelle, Berechnung und Grenzen nachvollziehbar darstellen. |
| 0.8.0 | Eigene Dashboard-Karte für Home Assistant | Die wichtigsten Verbrauchswerte direkt im Home-Assistant-Dashboard anzeigen. Themes, Mobilansicht, Tastatur und fehlende Daten prüfen. |
| **1.0.0** | Stabile, umfassend getestete Veröffentlichung | Neuinstallation, Update, Wiederanlauf, Datenerhalt und Rücknahme auf unterstützten Plattformen nachweisen. Kritische Fehler schließen und bekannte Grenzen dokumentieren. |

## Nächster Schritt nach dem Praxistest

Für 0.4.0 steht die Wahl beider Vergleichsjahre im Mittelpunkt. Zeitraum, Datenabdeckung und Einheit müssen direkt am Vergleich erkennbar sein. Bei unterschiedlichen Datenständen sollen nur übereinstimmende Zeiträume einander gegenüberstehen. Die bestehende Monatsansicht und die Sensorauswahl bleiben erhalten.

Vor jedem Funktionsschritt werden Nutzerbedarf, Abnahmekriterien und Tests im [Entwicklungsablauf](AGENTS.md) konkretisiert. Sichtbare Änderungen folgen dem [Designsystem](DESIGN.md) und erhalten eine unabhängige Browserprüfung. Die [Änderungsliste](brunata_connect/CHANGELOG.md) dokumentiert den tatsächlichen Lieferumfang.
