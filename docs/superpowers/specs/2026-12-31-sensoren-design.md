# BRUNATA Connect 0.3.0 · Einrichtung und Datenabgleich

**Ziel** ist eine frische Einrichtung ohne Wahl eines Übertragungswegs. Die einzige Auswahl für die Datenübertragung betrifft die Sensoren. Die bisherige Ausgabe über MQTT entfällt vollständig, auch für vorhandene Nutzer. Die App verändert keine fremden Geräte, Nachrichten oder Automationen. Die bisherige Verbrauchsansicht mit Tarif und Darstellungsoptionen bleibt erhalten.

## Ausgangslage und Entscheidung

Auf einem Telefon mit 320 px Breite zeigt der Erststart in 0.2.1 auf über 2000 px Länge schon Tarif, Zeitplan, Ausgabe und Darstellung. Nach dem Speichern ist ein eigener Erstimport nötig. Anschließend werden Ausgabe und Übertragungscode in der App, die gewünschten Sensoren in Home Assistant bearbeitet. Das kostet Aufmerksamkeit und erschwert die Behebung von Anmeldefehlern.

Die Entscheidung gegen eine ausgeblendete Rückwärtskompatibilität folgt dem Wunsch, den zweiten Übertragungsweg ganz zu streichen. Eine doppelte Sensorliste in App und Integration müsste an zwei Stellen synchronisiert werden. Stattdessen bleibt Home Assistant die einzige Stelle für die Auswahl. Die App bietet eine geführte Anmeldung und die Verbindung über den Supervisor. Der separate Installationsschritt für die benutzerdefinierte Integration bleibt sichtbar. Einmaliger Verbindungsaufbau erst nach bewusster Aktion verhindert unnötige Erkennungsversuche vor der Installation.

## Nutzerbedarf und Abnahme

1. **Erststart.** Als Bewohner möchte ich nach der Eingabe des Portalzugangs sofort meinen Verlauf sehen. Eine leere Installation startet bei der Anmeldung, der erste Import automatisch. Der Fortschritt überlebt das Neuladen. Bei falschem Passwort kann ich es korrigieren, bei Verbindungsproblemen den Abruf wiederholen. Keine parallelen Abrufe. Mit vorhandenen Werten lande ich weiterhin im Verbrauch.
2. **Sensoren.** Als Administrator installiere ich einmalig die Integration, verbinde die App und wähle nur die gewünschten Sensoren in Home Assistant. Sieben unterstützte Werte, zwei sinnvolle Voreinstellungen, keine Codeeingabe und keine doppelten Geräte. Spätere Änderungen erfolgen über „Konfigurieren“. Der Verbrauch ist auch vor der Verbindung erreichbar.
3. **Vertrauen.** Nur die lokale Integration erhält über die Supervisor-Erkennung einen zufälligen Leseschlüssel. Kein Schlüssel in URLs, Ingress-Status, Screenshots oder Protokollen. Der Messendpunkt gibt nur die erlaubten Felder zurück. Zurücksetzen macht alte Schlüssel unbrauchbar. Eine Störung der Erkennung blockiert keine Importe.
4. **Datenqualität.** Als Bewohner erkenne ich, wann zuletzt erfolgreich abgerufen wurde, ob Werte neu, unverändert oder korrigiert sind und warum der nächste Abruf geplant ist. Die zweite Monatsabfrage entfällt bei vorhandenem Vormonat. Verfügbare ältere Lückenjahre werden gezielt berücksichtigt. Null ist ein Messwert, eine Prognose füllt keine Messlücke. Bei Abruffehlern bleibt der bisherige Stand lesbar.

## Darstellung und Grenzen

Die Oberfläche folgt dem [Designsystem](../../../DESIGN.md) im Modus Operate. Wiederverwendete Formulare, klare deutsche Texte, ein Hauptschritt je Ansicht, sichtbarer Tastaturfokus, mindestens 44 px hohe Ziele und vorhandene Farb- und Abstandsvariablen. Zeitplan und Tarif bleiben in den Einstellungen. Für die Abnahme sind reale Browserbilder in beiden Farbschemata, kleine und große Bildschirmgrößen sowie eine unabhängige Prüfung vorgesehen.

Die App installiert selbst keine Komponenten in Home Assistant. Der Test erfolgt mit synthetischen Konten, Zeitpunkten, Messwerten und einer isolierten Supervisor-Gegenstelle. Veröffentlichungen und Änderungen einer laufenden Installation sind getrennte Entscheidungen.
