# Heizkosten und gezahlte Abschläge

## Befund am 1. Januar 2027

Im 390-px-Browser mit synthetischen Testdaten führt der Link unter den geschätzten Kosten direkt ins Formular. Die Grundpreiseingabe ist gut erreichbar. Das Formular behauptet noch, ein Tarif gelte für alle Monate. Nach einem Preiswechsel wäre das falsch (P1). Im Bericht fehlt außerdem der Bezug zwischen Kosten und tatsächlichen Zahlungen (P1). Zwölf einzelne Monatsdialoge würden das Nachtragen eines Jahres am Telefon unnötig erschweren (P2).

## Aufgabe und Gestaltung

Als Bewohner möchte ich nach einer Preisänderung und zwölf Zahlungen sehen, ob ich für die gemessenen Monate voraussichtlich nachzahlen muss. Die [bestehende Gestaltung](../../DESIGN.md) mit schlichten Trennern, Petrol für Aktionen und nativen Feldern bleibt bestehen. Im Bericht folgt dem Kostenwert eine Zeile mit Zeitraum, gezahltem Betrag und geschätzter Differenz oder den fehlenden Angaben. Ein Link führt zur Jahresansicht der Zahlungen. Dort stehen die Monate in Kalenderreihenfolge mit einem gemeinsamen Speichern-Knopf. Preiswechsel werden getrennt vom ursprünglichen Tarif mit Gültigkeitsmonat und beiden Preisen erfasst.

## Prüffälle

1. Ohne Grundtarif einen Preis ab Januar eintragen, ab Februar wechseln, korrigieren und entfernen. Der letzte Monat und die Summe folgen jeweils dem gültigen Preis.
2. Zwölf Abschläge einschließlich eines Nullbetrags eingeben und speichern. Korrigieren und einen gespeicherten Wert nach Bestätigung entfernen. Ein leeres Feld bleibt offen.
3. Kosten und Zahlungen für den Zeitraum Januar bis zum letzten Messmonat vergleichen. Prognosen und spätere Zahlungen dürfen die Differenz nicht beeinflussen. Bei Lücken fehlen Nachzahlung und Guthaben.
4. Eine zweite Sitzung ändert denselben Eintrag. Beim nächsten Abruf und bei HTTP 409 bleiben Entwurf und gespeicherter Stand erkennbar. Ein fehlgeschlagener Schreibvorgang wird nicht automatisch wiederholt.

## Ergebnisse der Komponentenprüfung

Die neuen Browsertests in `tests/test_billing_ui.py` nutzen die echte API und eine synthetische SQLite-Datenbank. Sie bestehen ebenso wie die ergänzenden Regressionstests aus `test_dashboard_ui.py`. Der Ausgangsstand überschreibt beim Speichern einen inzwischen geänderten Grundtarif. Mit dem Abgleich über `expected` liefert der Server für diesen Fall HTTP 409. Nach dem erneuten Lesen bleiben der Entwurf und der geänderte Preis sichtbar.

Ein Jahr wird in einzelnen Monatsanfragen gespeichert. Kommt es zum Konflikt, bleiben die zuvor bestätigten Änderungen erhalten. Das Formular nennt die Anzahl und den betroffenen Monat. Der Test mit drei Änderungen belegt den Abbruch nach der ersten erfolgreichen Monatsanfrage und dem Konflikt bei der zweiten. Ein weiterer Test schützt eine zwischenzeitliche Korrektur zurück auf den alten Wert vor verspäteten Antworten.

Die synthetische Browsermatrix zeigte für Januar bis November 2026 bei geschätzten 441,65 € Kosten und 445,50 € Zahlungen ein Guthaben von ca. 3,85 €. Die Dezemberzahlung blieb außen vor. Chromium und WebKit wurden bei 320, 360, 390, 430, 768, 1024, 1440 und 1920 px in Hell und Dunkel auf Überlauf, Überlappungen, Zielgrößen und mit axe-core geprüft. Die Monatsfelder stehen auf den Telefonen in zwei, bei 768 px in drei und auf größeren Bildschirmen in vier Spalten. Mit 200 % Grundschrift bei 320 px wechseln sie auf eine Spalte.

Bei der ersten Aufnahme mit erzwungenen Farben setzte die Ganzseitenaufnahme in Chromium die Emulation zurück. Die Wiederholung mit Dokumenthöhe als Fensterhöhe und erneuter Aktivierung der Systemfarben ergab schwarzen Text auf Weiß bzw. weißen Text auf Schwarz und keine axe-Befunde. Die anschließende [integrierte Abnahme](2027-01-01-integration-050.md) schließt Browserzoom, Jahresgrafik und Lovelace ein.

## Nachprüfung paralleler Eingaben

- Nach einem Speichern mit Dezimalpunkt oder Leerzeichen konnte der nächste Abruf die Eingabe irrtümlich als Entwurf behandeln. Der Test ergab zunächst 23,50 € statt 25,00 €. Der Abgleich normalisiert Dezimalzeichen und Leerraum. Nur aktiv bearbeitete Monate werden erneut gesendet.
- Für Grundtarif und Wechsel konnte der Abruf eine fremde Änderung an einem zweiten Feld bestätigen, obwohl noch der ältere Entwurf sichtbar war. Beide Formulare behalten jetzt ihren Vergleichsstand. Bei einem Konflikt bleibt der neue gespeicherte Wert erhalten. Nach der Prüfung kann der eigene Entwurf erneut ausdrücklich gespeichert werden.
- Ein abgelehnter Löschversuch bleibt auch nach dem automatischen Abruf erklärt. Bei mehreren Monatszahlungen schützt die App auch noch ausstehende Eingaben, während frühere Antworten eintreffen.
- Der Link aus dem Bericht öffnet das Berichtsjahr. Er fragt beim Wechsel nur dann nach, wenn dabei offene Eingaben verloren gingen.
- Im Tablet-Layout zog der längere Berechtigungshinweis das Grundtarifformular auseinander. Der Abstand unter den Feldern sank in Chromium und WebKit von 123,5 auf 16 px. Die unabhängige visuelle Nachprüfung hat den Befund geschlossen.
