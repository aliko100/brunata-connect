# BRUNATA Köln ohne Chromium · Stand 1. Januar 2027

**Die Anmeldung und der direkte Abruf von Heizmonaten ohne Chromium haben am 1. Januar 2027 mit einem echten Kölner Bewohnerkonto funktioniert.** Der Einmaltest lief getrennt von Home Assistant. Die veröffentlichte Version 0.5.0 verwendet weiterhin Chromium.

## Einmaltest am Kölner Portal

Der Nutzer gab den Zugang selbst verdeckt im Mac-Terminal ein. Der [Prüfer](../../brunata_connect/experiments/portal_check.py) aus dem lokalen Stand `33609f3` beendete den Aufruf mit `--live` und Status 0. Das Programm bestätigt in diesem Modus die Bewohnerrolle, den Heizungsverweis in den geschützten Ansichten und den Abruf der angebotenen Jahresansichten. Für den Erfolg ist mindestens ein abgeschlossener Monat mit Ist-Wert erforderlich.

Zur Auswertung wurde nur der Abschlussstatus gelesen. Zugangsdaten, Sitzungsdaten, Monatszahlen und Messwerte sind nicht im Bericht enthalten. Der Test schrieb keine Daten in Home Assistant. Die Werte wurden noch nicht einzeln mit dem bisherigen Import verglichen. Über die Vollständigkeit des angebotenen Verlaufs oder die Zuverlässigkeit wiederholter Abrufe erlaubt dieser Lauf keine Aussage.

## Nachweise

| Teilfrage | Ergebnis | Grenze |
| --- | --- | --- |
| Kommt die Kölner Anmeldung ohne JavaScript aus? | Ein direkter GET der [öffentlichen Anmeldeseite](https://online.brunata-koeln.de/legacy/login) ergab HTTP 200 und HTML mit 3.195 Bytes, einer Anmeldekomponente, einem vorausgefüllten Prüffeld und einer frischen Sitzung. Kein Passwortfeld und kein fertiges HTML-Formular. | Die Sichtbarkeit des Formulars im Browser entscheidet nicht darüber, ob ein HTTP-Client den normalen Ablauf abbilden kann. Keine Zugangsdaten übertragen. |
| Hat jemand den regulären Zugang bereits ohne Browser benutzt? | Der [Prüfbericht der unabhängigen Integration brunata-koeln-ha](https://github.com/baku404/brunata-koeln-ha/blob/2a97e74b4d0d60ca3b5d0671060facacdd5414fd/docs/VERIFICATION.md) dokumentiert einen autorisierten Abruf von Heizdaten mit einem anderen Konto. | Fremdbeleg für die dort gewählte Wohnung. Kein eigener Nachweis für dieses Konto oder die ältere Historie. |
| Funktionieren Anmeldung und Abruf zusammen? | [Der Einmaltest](../../brunata_connect/experiments/portal_check.py) hat auf einem isolierten HTTPS-Server mit zwei synthetischen Jahren die geschützte Übersicht und die Messwerte in derselben Sitzung erreicht. Die Prüfung hielt bei unbekanntem Serverzertifikat vor der Eingabe an. | Die Serverantworten wurden nach dem [publizierten Ablauf](https://github.com/baku404/brunata-koeln-ha/blob/2a97e74b4d0d60ca3b5d0671060facacdd5414fd/docs/TRANSPORT_CONTRACT.md) und den bisherigen Projektbeispielen modelliert. Es handelt sich um eine Community-Integration. Eine offizielle Freigabe als Bewohner-API ist damit nicht belegt. |
| Kann BRUNATA Connect die Monate übernehmen? | [Der Client](../../brunata_connect/app/monthly_client.py) las drei Testjahre, Folgeabrufe und ein ausgewähltes Lückenjahr. [Der Speichertest](../../brunata_connect/tests/test_monthly_client.py) ersetzte eine Prognose durch einen Ist-Wert in einer leeren SQLite-Datenbank im Arbeitsspeicher. Eine erneute Übernahme erzeugte keine Duplikate. | Abweichende echte Portalformate oder erst im Browser erzeugte Hinweise sind möglich. Eine nicht angebotene Periode kann nicht nachgeladen werden. |
| Ist ein Betrieb ohne Browser bereits nachgewiesen? | 45 getrennte HTTP- und Auswertungstests liefen mit Python 3.12.16 und aiohttp 3.14.5, auch im vorbereiteten Mac-Paket ohne Playwright, Selenium und `app.portal`. Die gemeinsame lokale Testsuite mit bisheriger Browseransicht bestand 273 Tests und den Chromium-Starttest. | Der Versuch ändert weder den veröffentlichten Container noch den regulären Zeitplan. Er erprobt einen Einzelabruf. |

## Beobachtung mit Reverse Engineer Anything

Die bereinigte Aufzeichnung des öffentlichen GET vom 1. Januar 2027, 11:25 UTC, enthielt genau einen Vorgang. Die HAR-Auswertung erfasste den vollständigen Eintrag. Header, Cookies, Feldwerte und Antworttext wurden nicht in die Aufzeichnung aufgenommen. Die Angaben zum HTML stammen aus der direkten Prüfung im Arbeitsspeicher. Der HAR-Import prüft aufgezeichnete Transportdaten, authentifiziert selbst kein Konto und stellt keine Anfrage an die aufgezeichnete Adresse.

- REA-Beleg `ev_030da3a060ee40ed5b37d2b53575a08fe0b78c21f8f35a23ea11f3309c0e6cb9`
- SHA-256 des bereinigten HAR `8286c348b0a2fe6057e56fcdb361c79ea33c9e6520dd8331a5ac50c36c803887`
- Die lokale Kopie und der REA-Bericht liegen im Ordner `Portaltest/Nachweis` außerhalb des Git-Zweigs.

## Bedingungen für den Einzeltest

Eine zusätzliche Terminalprüfung mit fiktiven Eingaben und ausschließlich lokalem Ziel bestätigte die verdeckte Eingabe von Benutzername und Passwort. Die Sitzung lieferte dabei zwei Testjahre mit zwei abgeschlossenen Messmonaten und zwei Prognosen. Im Terminal wurden keine Eingaben oder Einzelmessungen wiedergegeben.

Der Prüfer öffnet pro Lauf eine neue Sitzung. Zugangsdaten werden ausschließlich im interaktiven Terminal verdeckt eingegeben. Es gibt keinen Zugriff auf Home Assistant, Browserprofile, Kennwortspeicher oder eine vorhandene App-Datenbank. Nur der feste Kölner HTTPS-Ursprung ist vorgesehen. Der Prüfer übermittelt die Eingabe höchstens einmal. Eine Abfrage zur Bestätigung, ein zusätzlicher Anmeldeschritt, eine offene Wohnungsauswahl oder ein unklarer Rücksprung beenden die Prüfung.

Die erste Erfolgsmeldung setzt die Bewohnerrolle und einen eindeutigen Heizungsverweis in den geschützten Ansichten voraus. Die zweite setzt einen auswertbaren Verlauf mit einem abgeschlossenen Messmonat voraus. Ausgegeben werden ausschließlich feste Statusmeldungen und die Anzahl der Jahre, Messmonate und Prognosen. Der Prüfer meldet bei unerwarteten Antworten keinen Teilerfolg für die Monatsdaten.

Vorläufig wird ein eindeutiger Heizungsverweis beim Aufruf der Wohnung und auf der Verbrauchsübersicht verlangt. Das entspricht dem [Code des Vergleichsprojekts](https://github.com/baku404/brunata-koeln-ha/blob/2a97e74b4d0d60ca3b5d0671060facacdd5414fd/custom_components/brunata_koeln/api.py). Eine Version der Website mit anderer Navigation kann darum trotz korrekter Zugangsdaten abgewiesen werden. Auch die Auswahl der kWh-Gruppe und die Kalenderjahre müssen eindeutig sein.

Die [Prüfung der Diagrammdaten](../../brunata_connect/app/monthly.py) trennt fehlende Messungen, echte Nullen und Prognosen. Bei Widersprüchen zu Medium, Monat, Bezugsfläche, Einheit, Prognose oder aktiviertem Berechnungsmodus verwirft sie die Antwort. Die Werte werden ohne Ausführung eingebetteter Skripte gelesen.

## Nachprüfen

Im Ordner `brunata_connect` mit Python 3.12, Zeitzonendaten und aiohttp 3.14.5. Der HTTPS-Test verwendet für das lokale Testzertifikat das installierte OpenSSL.

```sh
python -B -S -m unittest discover -s tests -p test_monthly.py
python -B -m unittest discover -s tests -p 'test_monthly*.py'
python -B -m unittest discover -s tests -p test_portal_check.py
python -B -m experiments.portal_check
```

Der letzte Befehl ruft nur die öffentliche Anmeldeseite auf. Ein freiwilliger Kontotest startet lokal mit `python -B -m experiments.portal_check --live`. Keine Zugangsdaten als Argumente übergeben.

## Ergebnis nach dem Einmaltest

Der [anschließende Vergleich für 0.5.1](2027-01-01-importvergleich.md) bestätigte den direkten Import. Er enthält die separate Prüfung gegen den bisherigen Auswerter und die Sensoren der laufenden Home-Assistant-Installation. Ab 0.5.1 verwendet die App den direkten Zugang. Die obigen Angaben zur Browserlaufzeit beziehen sich auf den früheren Stand 0.5.0.
