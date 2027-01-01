# Anmeldung und Heizdaten ohne Chromium

Als Bewohner möchte ich prüfen, ob BRUNATA Connect die verfügbaren Heizmonate ohne Browser genauso zuverlässig übernehmen kann. Der Versuch läuft lokal und ändert weder den veröffentlichten Zugang noch eine Installation.

| Arbeit | Abnahmekriterium | Nachweis |
| --- | --- | --- |
| Öffentliche Anmeldeseite | Ein direkter GET ohne Cookies aus anderen Sitzungen erkennt die erforderlichen Formularmerkmale. Weder Antworttext noch geheime Werte landen in den Ergebnissen. | Vorprüfung ohne Konto, bereinigte Transportmetadaten und REA |
| Reguläre Anmeldung | Nur ein Passwortversand an das feste Kölner HTTPS-Ziel nach erfolgreicher Vorprüfung. Bei Sicherheitsabfrage, Nutzungsbedingungen, unklarem Wohnungsbezug oder zurückgewiesener Anmeldung abbrechen. Nur die geschützte Verbrauchsübersicht belegt den Heizungszugang. | `brunata_connect/experiments/portal_check.py`, `tests/test_portal_check.py` mit isoliertem Portal |
| Monatsdaten | Innerhalb derselben Sitzung alle angebotenen Jahre lesen. Fehler ergeben keinen Teilimport. Ist-Werte, Null und Prognose für die richtige Periode speichern. Keine Ausführung von JavaScript. | `app/monthly_client.py`, `app/monthly.py`, `tests/test_monthly*.py`, Abgleich über SQLite im Arbeitsspeicher |
| Abnahme | Prüfungen in einer Python-Umgebung ohne Playwright, Eingabe- und Abbruchtests, unabhängige Durchsicht und Regressionstests. Betriebsgrenzen und offene Kontoprüfung gesondert kennzeichnen. | `docs/qa/2027-01-01-direktabruf.md` |

Die Version 0.5.0 bleibt auf dem bisherigen Portalweg. Ein echter Kontotest erfordert die lokale Eingabe des eigenen Zugangs im Terminal. Im Chat und in Dateien sind keine Zugangsdaten erforderlich.
