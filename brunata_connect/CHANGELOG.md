# Änderungen

## 0.1.3

- Korrektur der um einen Monat verschobenen Werte. Die beschriftete Monatsachse hat Vorrang. Zeitstempel werden in Europe/Berlin ausgewertet.
- Bei gespeicherten Werten aus früheren Versionen einmaliger Neuimport aller Jahre nach dem Start, wenn Automatik und Zugang aktiv sind. Alte Daten werden separat gesichert.
- Bei deaktivierter Automatik oder fehlgeschlagener Reparatur bitte „Verlauf importieren“ wählen. Bis zur Reparatur werden keine alten Daten an MQTT gesendet.

## 0.1.2

- Protokoll im App-Bereich mit Abrufkennung, HTTP-Status, Jahreswechsel, Diagrammprüfung, Datenbank- und MQTT-Status.
- Getrennte Fehlermeldungen für fehlende Monatsansicht und unlesbare Reihen. Erneuter Aufruf über die Verbrauchsübersicht bei fehlender Ansicht.
- Zusätzliche Auswertung der SVG-Beschriftungen für den ausgewählten Zeitraum, einschließlich doppelter Texte und Prognosesterne.

## 0.1.1

- Kölner Monatsvergleich mit vollständigen Kalenderzeiträumen, Zeitstempelachse und getrennter Vorjahresreihe.
- Abruf der HTML-Diagrammdaten per HTTP nach regulärem Browser-Login. Bei nicht lesbaren Daten wird die gerenderte Ansicht verwendet.
- Erkennung von Hochrechnungen je Datenpunkt. Der Verbindungstest zeigt den erfolgreichen Abrufweg.
- Nach dem Update einmal den Verlauf importieren.

## 0.1.0 – 21.12.2026

Erste Testversion mit deutscher Ingress-Oberfläche, Zugriff über Chromium, SQLite-Verlauf, Zeitplan und MQTT Discovery. Live-Abnahme im Portal und unter Supervisor steht aus.
