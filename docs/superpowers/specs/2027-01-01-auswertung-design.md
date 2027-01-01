# BRUNATA Connect 0.6.0 bis 0.9.0

Der Praxistest von 0.5.1 ist bestanden. Bewohner erhalten ein gemeinsames Update mit vier getrennt prüfbaren Schritten. Die bestehende Verbindung, Auswahl der Sensoren, Tarife und historischen Daten bleiben erhalten. Grundlage sind [Produkt](../../../PRODUCT.md), [Gestaltung](../../../DESIGN.md) und die vereinbarte Roadmap.

## Architektur und Entscheidungen

Die App speichert die fachlichen Einstellungen im vorhandenen lokalen SQLite-Speicher. Die Integration liest Daten mit ihrem bisherigen Schlüssel. Für Hinweise nutzt sie die [lokale Benachrichtigung von Home Assistant](https://www.home-assistant.io/integrations/persistent_notification/). Direkte Aufrufe der App an die Core-API würden weitergehende Rechte erfordern. Handy-Dienste, MQTT, neue Zugangsdaten und externe Analysedienste entfallen. Eine CSV-Datei entsteht nur als Antwort an die laufende Ingress-Sitzung. Eine explizite Spaltenliste erlaubt eine genaue Prüfung des Datenschutzes.

Alle zusätzlichen Abrufe sind freiwillig. Die App kann monatliche, deutschlandweite Dateien des DWD laden und die gewählte Station lokal auswerten. Das spart eine Standortfreigabe. Die Alternative einer frei anzugebenden Wetter-URL erhöht Eingabeaufwand und Risiken. Eine gemeinsame Berechnung in der App und im lokal gebündelten Kartenmodul hält die wechselnden Vergleichsjahre ohne weitere Serveranfrage synchron. Die Integration liefert nur die zugelassenen Vergleichsdaten. Die vorhandene Hauptansicht bleibt ein Monatsbericht.

## 0.6.0 · Hinweise und CSV

**Als Bewohner möchte ich auf eine neue Messung oder ein Problem aufmerksam werden.** In den App-Einstellungen wähle ich beide Hinweise unabhängig. Anfangs ist beides aus. Sichtbar sind die Meldungen in der Home-Assistant-Glocke, potenziell für alle dort angemeldeten Personen. Sie enthalten keine Monatswerte, Kontodaten oder Geldbeträge.

- Nach dem Erstimport aktivieren, dann Prognose, Korrektur oder unveränderten Stand importieren. Es erscheint kein Hinweis. Neue abgeschlossene Messmonate, auch eine gemessene Null nach einer Prognose, erzeugen gemeinsam einen Hinweis.
- Bei zwei aufeinanderfolgenden erfolglosen Datenabrufen erscheint ein Hinweis, bei pausierter Anmeldung sofort. Eine bereits pausierte Anmeldung wird beim Einschalten gemeldet, solange sie noch offen ist. Ein reiner Verbindungstest zählt nie. Erfolg beendet den Fehlerfall. Deaktivieren beendet die jeweilige Meldung.
- Dasselbe Ereignis erzeugt nach dem Wegklicken, erneutem Poll oder Core-Neustart keinen neuen Hinweis. Eine bewusst spätere Messung oder eine neue Störung meldet sich wieder. Gleiche Ereignisart hat genau einen Platz. Der Zustand ist ein kurzer Ereignisschlüssel ohne fachliche Daten. Abwärtskompatibilität mit 0.5.1 und Sensorabruf ohne Monatskarte bleibt erhalten.

**Als Bewohner möchte ich die Monate eines frei bestimmten Zeitraums in meiner Tabellenkalkulation verwenden.** Der Download umfasst Anfang und Ende, maximal 120 Monate von 2000 bis 2099. Das Format ist UTF-8 mit BOM, Semikolon und Dezimalkomma. Messung, Prognose, Lücke und offener Monat haben eigene Kennzeichnungen. Kein geratenes Null-Ergebnis. Gemessene Null hat Vorrang. Bei ungeklärter Kalenderreparatur ist ein Export gesperrt. Ein Zeitraum ohne Messung und Prognose wird erklärt. Nur nach Auswahl kommen geschätzte Monatskosten und eingetragene Abschläge hinzu. Die Kosten folgen dem im jeweiligen Monat geltenden Tarif, ausschließlich für Ist-Messungen. Grundpreis, Arbeitspreis und Anmeldedaten bleiben intern. Das bestehende Leserecht der Karte bleibt unverändert.

## 0.7.0 · Verbrauch einordnen

**Als Bewohner möchte ich zwei Zeiträume bei vergleichbarem Wetter beurteilen.** [Wetterdaten und Abnahmeszenarien](2027-01-01-wetter-070-design.md). Die Auswahl vor Ort löst eine begrenzte Aktualisierung aus. Fehlt das Wetter, funktionieren Portal, Sensoren und CSV weiter. Die Datenquelle erhält die IP-Adresse und die abgefragten Kalendermonate, keine Verbrauchswerte oder gewählte Station.

Der normale Vergleich nutzt ausschließlich abgeschlossene Messpaare. Für die zusätzliche Schätzung gelten mindestens 100 Kelvin-Tage in beiden Monaten. Diese Vorsichtsgrenze ist eine Produktentscheidung für milde Monate. Je Paar wird der gemessene Verbrauch des gewählten Jahres mit Gradtagen des Vergleichsjahres multipliziert und durch die Gradtage des gewählten Jahres dividiert. Erst danach wird summiert. Ein Vorjahreswert von null unterbindet Prozentangaben. Beim Vergleich von 600 und 500 kWh sowie 600 und 400 K·d sind das gemessen +20 %, geschätzt 400 kWh und −20 %. Ein konkreter Monat mit Mehrverbrauch kann als Prüfhinweis dienen. Weder Ursache noch künftige Ersparnis werden behauptet. Kosten bleiben an Messungen gebunden.

## 0.8.0 · Karte für das eigene Dashboard

**Als Bewohner möchte ich unterschiedliche Aspekte auf meinem Dashboard sehen können.** [Kartenkonzept und Editor](2027-01-01-karte-080-design.md). Die Karte erhält nur aggregierte Kosten und eine auf Status, Quelle, Methode, Zeitpunkt und Gradtage begrenzte Wetterprojektion, niemals Station, einzelne Zahlungen oder Zustellinformationen. Die genauen Gradtage lassen bei Abgleich mit öffentlichen Daten Rückschlüsse auf die Region zu. Vor der Stationswahl wird auf die Sichtbarkeit für Personen mit Leserecht für den Monatsverbrauch hingewiesen. Nach Rechteentzug wird der Bericht ausgeblendet. Alte Konfigurationen bleiben nutzbar.

## 0.9.0 · Einrichtung und Alltag

**Als neuer Nutzer möchte ich vom Zugang bis zu meinen Sensoren ohne doppelte Auswahl gelangen. Als Bestandsnutzer möchte ich einen ausstehenden Messwert vom letzten Portalabruf unterscheiden und Einstellungen gezielt erreichen.** [App-Entwurf](2027-01-01-app-090-design.md). Anmeldung, Wiederholung, leere Daten, Tarif, Export und erweiterte Funktionen bleiben am Telefon und mit Tastatur zugänglich. Die Produktivinstallation bleibt unverändert. Ziel ist eine lokale, prüfbare Zusammenführung. Eine Veröffentlichung bedarf eines eigenen Auftrags.
