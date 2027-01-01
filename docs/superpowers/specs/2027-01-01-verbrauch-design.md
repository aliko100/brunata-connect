# BRUNATA Connect · Verbrauch im Home-Assistant-Dashboard

## Nutzeraufgaben

- Als Bewohner möchte ich auf dem vorhandenen Dashboard den letzten Messmonat und die Summe seit Januar erkennen. Der letzte Abruf und ein fehlender Vormonat müssen getrennt sichtbar sein.
- Als Bewohner möchte ich zwei vorhandene Jahre auswählen. Bei einer Lücke sollen nur Monate mit zwei Messungen in die Vergleichssummen eingehen. Bei einer echten Null im Vergleichsjahr darf kein unendlicher Prozentwert erscheinen.
- Als Person mit Leserecht für den BRUNATA-Monatsverbrauch möchte ich die geschätzten Kosten und ab 0.5.0 die gezahlten Abschläge für genau denselben Zeitraum sehen. Wer keinen Zugriff auf den aktivierten Monatssensor hat, erhält keine Kartendaten. Die Freigabe wurde ausdrücklich für alle Leseberechtigten dieses Sensors erteilt.
- Als Betreiber möchte ich ohne zusätzliche Ressource und ohne YAML die Karte hinzufügen. Es gibt ein Gerät. Der Dialog des Karteneditors erlaubt eine kompakte Ansicht. Das Dashboard wird nur nach eigener Auswahl verändert.

## Befund und Entscheidung

Im 390-px-Referenzbild von 0.3.1 bleibt bei einer Lücke die Jahressumme richtigerweise offen. Die Grafik bietet nur ein Jahr zur Auswahl und setzt das Vergleichsjahr fest. Heute sind im Dashboard lediglich die ausgewählten Sensoren nutzbar. Die native Karte übernimmt die gemeinsame Monatsgrafik und die Kennzahlen, während Einstellungen und Anmeldung im Ingress bleiben. Die Kennzahlen über der Grafik beziehen sich immer auf den jüngsten Messstand. Die wählbaren Jahre ändern ausschließlich den Vergleich.

Die Karte liest eine eng begrenzte Projektion aus dem lokalen Koordinator über einen autorisierten Home-Assistant-WebSocket. Der Server ermittelt die Monatsentität über die Registry und ihre stabile ID. Ein Umbenennen oder eine geänderte Auswahl muss berücksichtigt werden. Es werden keine Login-Daten, Tarifdatensätze, Adressen oder Portalantworten in den Browser durchgereicht. Die Karte erzeugt keine Portalabrufe und keine neuen Langzeitstatistiken.

## Aufteilung

0.4.0 erweitert das bestehende Diagramm und ergänzt die Lovelace-Karte einschließlich des vorhandenen Kostenmodells. 0.5.0 baut darauf auf und ergänzt Änderungen des Tarifs ab einem bestimmten Monat und tatsächlich geleistete Zahlungen. Eine eigene Untersuchung prüft anhand lokaler Testfälle, was vom Chromium-Abruf entkoppelt werden kann. Die Anmeldung und der bestehende Rückfallweg bleiben erhalten, bis ein gleichwertiger Ablauf nachgewiesen ist.
