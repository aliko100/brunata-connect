# Roadmap für BRUNATA Connect

**Entwicklungsstand von App und Integration ist 0.9.0.** Die vier Ausbaustufen ab 0.5.1 sind zusammengeführt. Der Veröffentlichungsstand im Marketplace kann davon abweichen.

| Version | Schwerpunkt | Woran wir die Umsetzung prüfen |
| --- | --- | --- |
| 0.2.0 | Gerät und wählbare Sensoren | Erste Geräteintegration mit Verbindungscode und eigener Sensorauswahl. |
| 0.2.1 | Integration und Praxistest | Verbrauchsübersicht, Vorjahresvergleich und erste Kostenschätzung. Der Praxistest war erfolgreich. |
| 0.3.0 | Einrichtungsassistent und intelligente Synchronisierung | Frisch anmelden, Verlauf automatisch einlesen, Sensoren nur in Home Assistant wählen. Ohne MQTT und ohne Codeeingabe. Verfügbare Lückenjahre nachladen und den nächsten Abruf erklären. |
| 0.3.1 | Geführte Installation über den Marketplace | Einmal die Integration installieren. Die App nach Zustimmung automatisch bereitstellen und nach dem Import im selben Dialog die Sensoren wählen. |
| 0.4.0 | Dashboard und Jahresvergleiche | Eine Lovelace-Karte über den Karteneditor einfügen. Zwei Jahre frei wählen. Gleiche Monate vergleichen und Lücken, Nullen und Prognosen getrennt zeigen. |
| 0.5.0 | Heizkosten und Abschlagsberechnung | Tarifwechsel und gezahlte Abschläge eintragen. In der App und auf der Karte Kosten, Zahlungen und Differenz für denselben Zeitraum ausweisen. |
| 0.5.1 | Direkter Portalabruf | Kölner Anmeldung und Heizmonate per HTTPS ohne Browser abrufen. Der Praxistest war erfolgreich. |
| 0.6.0 | Benachrichtigungen und Datenexport | Neue Messungen und wiederholte Fehler getrennt melden. CSV mit Datenstatus und nur auf Wunsch mit Kosten und Zahlungen exportieren. |
| 0.7.0 | Wetterbereinigung und Verbrauchsanalyse | Gemeinsame Monate vergleichen. Nach Stationswahl Gradtage des DWD einbeziehen und die Schätzung nachvollziehbar ausweisen. |
| 0.8.0 | Lovelace-Karte | Im visuellen Editor Monate, Summe oder Wetter als Startansicht festlegen. Prognosen und Einsparhinweis einzeln schalten. |
| **0.9.0** | Einrichtung und Bedienung | Im richtigen Tab zur Sensorauswahl zurückfinden. Messmonat und letzten Abruf unterscheiden. Einstellungen direkt aus dem Bericht öffnen. |
| **1.0.0** | Stabile, umfassend getestete Veröffentlichung | Neuinstallation, Update, Wiederanlauf, Datenerhalt und Rücknahme auf unterstützten Plattformen nachweisen. Kritische Fehler schließen und bekannte Grenzen dokumentieren. |

## Auf dem Weg zu 1.0

Für den nächsten Praxistest stehen ein direktes Update von 0.5.1 über Supervisor und Marketplace sowie die Übersicht auf dem eigenen Dashboard im Vordergrund. Vor 1.0 bleiben eine Wiederherstellung aus Sicherung, ein nativer Lauf auf AMD64 und das Verhalten bei einem echten Monatswechsel zu prüfen.

Der [Abgleich für 0.5.1](docs/qa/2027-01-01-importvergleich.md) bestätigte die Messwerte und die Prognose eines Bewohnerkontos. Im Dauerbetrieb stehen noch der nächste reguläre Termin, ein neuer Abrechnungsmonat und die Übernahme einer späteren Prognosekorrektur aus.

Vor jedem Funktionsschritt werden Nutzerbedarf, Abnahmekriterien und Tests im [Entwicklungsablauf](AGENTS.md) konkretisiert. Sichtbare Änderungen folgen dem [Designsystem](DESIGN.md) und erhalten eine unabhängige Browserprüfung. Die [Änderungsliste](brunata_connect/CHANGELOG.md) dokumentiert den tatsächlichen Lieferumfang.
