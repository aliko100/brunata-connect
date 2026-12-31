# BRUNATA Connect 0.3.1 · Prüfung der Marketplace-Einrichtung

## Ausgangslage und Bedienung

In 0.3.0 mussten Nutzer die App und die Integration getrennt suchen. Nach dem Import war ein weiterer Verbindungsklick nötig. Auf einem schmalen Bildschirm war unklar, in welchem Tab es weitergeht.

Der Einstieg erfolgt jetzt über die [Integration im Marketplace](../../brunata_connect/DOCS.md). Home Assistant bittet vor dem Hinzufügen der App-Quelle, der Installation und dem Start um Zustimmung. Die Anmeldung öffnet sich in einem eigenen Tab. Die App behält die vorhandenen Formulare, Statusmeldungen und Abstände bei. Nach dem Import verweist sie auf die Sensorauswahl im ersten Tab. Hilfe zum Wiedereinstieg und zur manuellen Installation bleibt aufklappbar.

## Browserprüfung und unabhängige Sichtung

Die [App-Prüfung](../../TESTS.md) lieferte 116 Aufnahmen in Chromium und 100 in WebKit. Für 320, 360, 390, 430, 768, 1024, 1440 und 1920 CSS-Pixel wurden der erste Start, die Rückkehr zur Sensorauswahl und die Übersicht jeweils hell und dunkel geprüft. In den geprüften Zuständen blieben die automatischen Prüfungen auf Überbreite, Beschnitt, überlappende Texte, geteilte Zahlen und zu kleine Ziele ohne Befund. axe-core meldete in der App keine Verstöße in den geprüften Regeln.

| Bereich | Ergebnis |
| --- | --- |
| Einrichtung | Erfolgreicher Import, falsches Passwort, Wiederholung, laufende Synchronisierung, Verbindungsfehler, verlorener Tab und vorzeitiger Wechsel zur Übersicht geprüft |
| Verbrauch | Leeres Jahr, Lücken, vollständiges Jahr, echte Null, Prognose, lange Zahlen, Vorjahresvergleich und Kostenschätzung mit beiden Preisbestandteilen geprüft |
| Bedienung | Touch, Tastatur, sichtbarer Fokus, 200 Prozent Grundschrift, reduzierte Bewegung und erzwungene Systemfarben geprüft. Chromium zusätzlich bei 125, 150, 200 und 400 Prozent Zoom |
| Einbettung | Relativer Ingress-Pfad, übernommenes Farbschema, isolierter Eltern-Frame und verweigerter Browserspeicher geprüft |

In einem temporären Home Assistant Core 2026.12.3 mit dem offiziellen Frontend 20261125.7 war die Integration beim Start noch nicht vorhanden. Der Marketplace erkannte den Integrationsordner im lokalen Projektbaum und lud die frisch kopierten Dateien ohne Neustart. Die Übertragung von GitHub, Supervisor, Ingress-Vermittlung und Portalantworten wurden lokal nachgebildet. Der Browser öffnete die App im zweiten Tab. Nach dem Import erschienen im ursprünglichen Dialog sieben Sensoren, davon zwei vorausgewählt. Nach der Auswahl eines dritten Sensors legte Home Assistant die drei Entitäten an und die App zeigte den Verlauf.

Die zusätzliche Sichtprüfung umfasste 67 Aufnahmen. Zustimmung, Fortschritt, Portalhinweis und Sensorauswahl wurden in acht Breiten und zwei Farbschemata geprüft. Drei weitere Bilder zeigen die wartende App, den Abschluss und die Gerätezuordnung. Die Rückkehr zum ursprünglichen Tab erfolgt durch den Nutzer.

## Nacharbeit und Grenzen

- Ein verlorener Tab konnte eine unsichtbare Einrichtung blockieren. Eine neue Einrichtung übernimmt den Vorgang, während ein laufender Build gegen Doppelstarts geschützt bleibt. Ein ungültiger Leseschlüssel führt zur erneuten Anmeldung. Der unabhängige technische Review hat diese Wege nachgeprüft.
- Der native Portalhinweis benennt jetzt BRUNATA Connect und „Website öffnen“ für blockierte Pop-ups. Die Quelle bleibt als Text lesbar. Der Fortschrittstext passt bei 320 px ohne einzeln umgebrochene Auslassungspunkte. Die unabhängige Impeccable-Nachprüfung bestätigte die Änderungen in 48 neuen Ansichten und die App-Hilfe mit vergrößerter Schrift.
- Für die BRUNATA-Oberfläche und die Texte im Dialog blieben keine wesentlichen sichtbaren Mängel offen. Im getesteten Standardtheme von Home Assistant erreichen die weißen Beschriftungen „OK“ und „Website öffnen“ auf Blau nur etwa 3,26 zu 1 Kontrast. Bei 320 px kürzt Home Assistant den Titel der anschließenden Gerätezuordnung. Die Integration überschreibt das Theme nicht. Eine vollständige WCAG-AA-Konformität ist damit nicht nachgewiesen.
- Für die [Abnahme auf der Zielhardware](../../TESTS.md#abnahme-vor-dem-dauerbetrieb) bleiben der echte Supervisor, das eigene Portal, physische Touchgeräte, Screenreader und individuelle Themes offen.
