# Roadmap für BRUNATA Connect

**Entwicklungsstand von App und Integration ist 0.5.1.** Die erste Lovelace-Karte ist vorgezogen. Als Nächstes folgen Benachrichtigungen und Datenexport.

| Version | Schwerpunkt | Woran wir die Umsetzung prüfen |
| --- | --- | --- |
| 0.2.0 | Gerät und wählbare Sensoren | Erste Geräteintegration mit Verbindungscode und eigener Sensorauswahl. |
| 0.2.1 | Integration und Praxistest | Verbrauchsübersicht, Vorjahresvergleich und erste Kostenschätzung. Der Praxistest war erfolgreich. |
| 0.3.0 | Einrichtungsassistent und intelligente Synchronisierung | Frisch anmelden, Verlauf automatisch einlesen, Sensoren nur in Home Assistant wählen. Ohne MQTT und ohne Codeeingabe. Verfügbare Lückenjahre nachladen und den nächsten Abruf erklären. |
| 0.3.1 | Geführte Installation über den Marketplace | Einmal die Integration installieren. Die App nach Zustimmung automatisch bereitstellen und nach dem Import im selben Dialog die Sensoren wählen. |
| 0.4.0 | Dashboard und Jahresvergleiche | Eine Lovelace-Karte über den Karteneditor einfügen. Zwei Jahre frei wählen. Gleiche Monate vergleichen und Lücken, Nullen und Prognosen getrennt zeigen. |
| 0.5.0 | Heizkosten und Abschlagsberechnung | Tarifwechsel und gezahlte Abschläge eintragen. In der App und auf der Karte Kosten, Zahlungen und Differenz für denselben Zeitraum ausweisen. |
| **0.5.1** | Direkter Portalabruf | Kölner Anmeldung und Heizmonate per HTTPS abrufen, mit 0.5.0 vergleichen und bei ungeklärtem Anmeldestatus automatische Wiederholungen stoppen. |
| 0.6.0 | Benachrichtigungen und Datenexport | Auf Wunsch über neue Messwerte oder anhaltende Abruffehler informieren. Ausgewählte Zeiträume mit Einheiten und Datenstatus exportieren. |
| 0.7.0 | Wetterbereinigung und Verbrauchsanalyse | Gemessene und bereinigte Werte getrennt vergleichen. Datenquelle, Berechnung und Grenzen nachvollziehbar darstellen. |
| 0.8.0 | Eigene Dashboard-Karte ausbauen | Die Karte um die dann verfügbaren Auswertungen und passende Optionen im visuellen Editor ergänzen. Bedienung und Themes erneut prüfen. |
| **1.0.0** | Stabile, umfassend getestete Veröffentlichung | Neuinstallation, Update, Wiederanlauf, Datenerhalt und Rücknahme auf unterstützten Plattformen nachweisen. Kritische Fehler schließen und bekannte Grenzen dokumentieren. |

## Nächster Schritt nach dem Praxistest

Für 0.6.0 sollen Nutzer Benachrichtigungen bei neuen Daten oder wiederholten Fehlern wählen und den gewünschten Zeitraum exportieren können. Bei Kosten und Zahlungen gelten auch für Benachrichtigungen und Export die vereinbarten Zugriffsgrenzen.

Der [Abgleich für 0.5.1](docs/qa/2027-01-01-importvergleich.md) bestätigte die Messwerte und die Prognose eines Bewohnerkontos. Im Dauerbetrieb stehen noch der nächste reguläre Termin, ein neuer Abrechnungsmonat und die Übernahme einer späteren Prognosekorrektur aus.

Vor jedem Funktionsschritt werden Nutzerbedarf, Abnahmekriterien und Tests im [Entwicklungsablauf](AGENTS.md) konkretisiert. Sichtbare Änderungen folgen dem [Designsystem](DESIGN.md) und erhalten eine unabhängige Browserprüfung. Die [Änderungsliste](brunata_connect/CHANGELOG.md) dokumentiert den tatsächlichen Lieferumfang.
