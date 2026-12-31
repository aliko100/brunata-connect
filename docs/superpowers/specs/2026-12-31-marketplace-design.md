# BRUNATA Connect 0.3.1 · Einrichtung über den Marketplace

## Ausgangslage und Entscheidung

In 0.3.0 verlangt die Neuinstallation zwei getrennte Suchen. Nach dem Import führt die App nochmals zur Installation der Integration und verlangt einen Verbindungsklick. Auf dem Telefon kann dabei die ursprüngliche Einrichtung aus dem Blick geraten.

Wer Home Assistant OS nutzt, soll einmal die Integration über den Marketplace installieren, das Bereitstellen der zugehörigen App bestätigen, sich in der App anmelden und in Home Assistant die gewünschten Sensoren wählen. Der [Ablauf von Music Assistant](https://www.home-assistant.io/integrations/music_assistant/#setting-up-with-the-music-assistant-app) ist das Vorbild. Die [App-Verwaltung](https://contributors.home-assistant.io/apps/supervisor-api/store/) übernimmt der Supervisor. Der [Marketplace](https://www.home-assistant.io/integrations/marketplace/) liefert die Integration.

Die App hält Chromium und Portalzugang aus Home Assistant Core heraus. Die native Integration verwaltet Gerät und Entitäten. Ohne Supervisor ist dieser Installationsweg nicht verfügbar. Die Installation eines bereits konfigurierten Geräts wird nicht wiederholt.

## Abnahmekriterien

- Bei frischem Start erfordert das Hinzufügen der App-Quelle, Installieren und Starten eine verständliche Bestätigung. Beim bloßen Öffnen oder Abbrechen erfolgt keine Änderung am Supervisor. Die App wird ausschließlich aus dem festgelegten Repository installiert. Die Einrichtung macht Fortschritt und Fehler sichtbar.
- Eine vorhandene, passende App wird verwendet. Ein angehaltener Dienst darf nach Zustimmung starten. Keine automatische Deinstallation oder Aktualisierung. Bei mehrdeutigen Installationen bricht die Einrichtung mit einer Handlungsempfehlung ab.
- Die Anmeldung bleibt im geschützten Ingress-Tab. Nach erfolgreicher Übernahme meldet die App die Sensoren beim Supervisor an. Ein falsches Passwort, ein Test oder ein fehlerhafter Erstimport löst keine neue Anmeldung beim Supervisor aus.
- Nach dem Import zeigt der bereits geöffnete Dialog die sieben Sensoren. Es gibt keine zweite Auswahl, Codeeingabe oder manuelle Verbindungsaktion im Normalfall. Nur der Leseschlüssel gelangt über die Erkennung zur Integration. Bei Abbruch endet das Warten. Nach Wiederaufnahme bleibt die Auswahl eindeutig.
- Nach der ersten autorisierten Sensorabfrage ist der Assistent abgeschlossen. Der Verlauf bleibt auch ohne Abschluss der Sensorwahl erreichbar. Bestehende Geräte, Sensor-IDs und Optionen bleiben erhalten.

## Bedienung

Die vorhandene Oberfläche bleibt im Modus Operate. Die Integration verwendet native Dialoge und Schaltflächen, die App ihre bestehenden Tokens, Formulare, Statusmeldungen und aufklappbare Hilfe. Nach der Anmeldung folgt ein kurzer Hinweis zur Rückkehr in den ursprünglichen Dialog. Erst bei Problemen werden weitere Wege angeboten. Echte Browseraufnahmen und eine unabhängige Sichtprüfung sind Teil der Abnahme.
