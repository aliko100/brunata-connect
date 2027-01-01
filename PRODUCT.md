# BRUNATA Connect

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Menschen mit einer Wohnung im BRUNATA-METRONA-Portal Köln/Hürth prüfen in Home Assistant ihren Heizverbrauch. Im Marketplace starten sie die Einrichtung. Nach der Zustimmung zur App-Installation geben sie ihren Portalzugang in der App ein. Die Sensorauswahl erscheint nach dem Import im ursprünglichen Home-Assistant-Dialog. Zeitplan und Tarif bleiben in den Einstellungen.

## Product Purpose

Die App zeigt, wie viel Heizenergie zuletzt und seit Januar verbraucht wurde, wie sich derselbe Zeitraum zum Vorjahr verhält, welche geschätzten Kosten daraus entstehen und ob der Abruf funktioniert. Der Einstieg soll auf dem Telefon genauso verständlich sein wie im großen Ingress-Fenster.

## Positioning

Eine unabhängige Home-Assistant-App liest Monatswerte aus dem Portal und speichert sie lokal. Die Geräteintegration bezieht Messwerte über eine vom Supervisor vermittelte lokale Verbindung. Die Auswahl der Sensoren erfolgt an einer einzigen Stelle in Home Assistant. Die mitgelieferte Lovelace-Karte lässt sich im eigenen Dashboard hinzufügen und ohne YAML bearbeiten. Mit Leserecht für den Monatsverbrauch sind auch der Verlauf, Prognosen, geschätzte Kosten, die Summe gezahlter Abschläge und die Differenz abrufbar.

## Operating Context

Monatliche Werte in kWh, deutsche Zahlen und Datumsangaben, Zugang über Ingress. Ein aktueller Abruf kann einen älteren Messmonat ergeben. Der Benutzer kann den Verlauf importieren, einen Abruf anstoßen oder die Automatik konfigurieren.

## Capabilities and Constraints

- Die Abfrage betrifft die Heizung einer Wohnung. Der jüngste abgeschlossene Ist-Monat bestimmt den ausgewiesenen Zeitraum.
- Ein echter Nullwert, eine Lücke, eine ausdrücklich gemeldete Prognose und ein noch offener Monat haben verschiedene Bedeutungen.
- Kennzahlen beziehen sich auf den jüngsten Messzeitraum. In der Grafik zählen für zwei beliebige Jahre nur Monate mit beidseitigen Messungen. Zeiträume und Lücken bleiben nachvollziehbar.
- Die App exportiert ausgewählte Monate als CSV. Geschätzte Kosten und einzelne Zahlungen werden nur nach ausdrücklicher Auswahl exportiert. Die Karte erhält ausschließlich zusammengefasste Zahlungswerte.
- Die Hinweise in Home Assistant sind getrennt einschaltbar. Sie enthalten keine Wohnungs-, Verbrauchs- oder Zahlungsdaten. Bei Störungen wird die bestehende Meldung nach erfolgreichem Import aufgehoben.
- Nach freiwilliger Stationswahl lädt die App monatliche Gradtage des DWD und berechnet einen ergänzenden Heizvergleich. Die App sendet dem Wetterdienst weder Station noch Wohnadresse oder Verbrauch. Die Gradtage sehen auch Leser des Monatsverbrauchs, was Rückschlüsse auf die Region zulässt.
- Kosten sind eine Schätzung mit Arbeitspreis in ct/kWh und Grundpreis in €/Monat. Tarifwechsel gelten ab dem angegebenen Monat. Für einen Saldo müssen alle Messwerte, Preise und Zahlungen von Januar bis zum letzten Messmonat vorliegen. Eine eingetragene Null ist ein bekannter Betrag. Eine verbindliche Abrechnung liefert die App nicht.
- Keine externen Schrift-, Diagramm- oder Analyse-Dienste. Relative Pfade, bestehende Ingress-Grenzen, Anmeldeschutz und lokale Daten erhalten.

## Brand Commitments

BRUNATA Connect, deutschsprachige Du-Ansprache, bestehende Hausmarke. Die vertraute Bedienung von Home Assistant und eine eigenständige Identität gehören zusammen.

## Evidence on Hand

Die App, das lokale Datenmodell in `brunata_connect/app/model.py`, der Ingress-Server in `brunata_connect/app/server.py`, das App-Icon und die Integrationsdateien im Projekt. Testdaten sind synthetisch. Einen Tarif gibt der Nutzer selbst an.

## Product Principles

1. Verbrauch, Zeitraum und Datenqualität sind gemeinsam verständlich.
2. Schätzungen müssen als solche erkennbar sein. Fehlende Werte bleiben offen.
3. Der nächste sinnvolle Schritt ist auch nach einem fehlgeschlagenen Abruf erreichbar.
4. Die Übersicht bleibt bei fehlender oder gestörter Geräteverbindung verfügbar.

## Accessibility & Inclusion

Orientierung an WCAG 2.2 AA, Tastatur- und Touchbedienung, Zoom, kontrastreiche helle und dunkle Darstellung, reduzierte Bewegung und eine lesbare Alternative zum Diagramm.
