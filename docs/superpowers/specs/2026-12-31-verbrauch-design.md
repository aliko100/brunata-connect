# Heizverbrauch in Home Assistant

[Produkt](../../../PRODUCT.md) · [Umsetzungsplan](../plans/2026-12-31-verbrauch.md) · [Gestaltung](../../../DESIGN.md)

## Ziel und Ausgangslage

Die sechs Fragen nach letztem Monat, bisherigem Jahr, Änderung, Kosten, Abrufzeit und Störungen gehören an den Anfang der Verbrauchsansicht. Der Schwerpunkt dieser Änderung ist die deutsche Ingress-Oberfläche. Das Portal, die Speicherstruktur der Messwerte und die Verträge der vorhandenen Sensoren bleiben erhalten.

Die Ausgangsfassung 0.2.0 mit lokalem Geräteentwurf bestand 20 Tests. Das Browser-Audit mit synthetischen Daten zeigte folgende Probleme.

| Prio | Beobachtung | Auswirkung und Entscheidung |
| --- | --- | --- |
| P1 | 320, 390 und 1440 px, November fehlt, Oktober ist vorhanden. Oben steht ein Strich. | Den jüngsten tatsächlichen Monat samt Datum zeigen. Auf den fehlenden Vormonat gesondert hinweisen. |
| P1 | Bei 390 px beginnt der Zugang beim Erststart unter 1.100 px. Die erste Seite enthält leere Kennzahlen und ein leeres Diagramm. | Mit dem Zugang beginnen. Nach dem Speichern zum ersten Import führen. |
| P1 | Null erhält eine positive Höhe. Dem Diagramm fehlen Achse, Vergleich, Prognose und bedienbare Datenpunkte. | Gemeinsame Skala ab null und ergänzende Tabelle. Zustände zusätzlich über Form und Texte unterscheiden. |
| P1 | Beim Hintergrundabruf verwirft der Client weitere Aktionen. Rückmeldungen stehen weit von den Formularen entfernt. | Eingaben und Fokus erhalten, Rückmeldungen beim Auslöser anzeigen und konkurrierende Aktionen koordinieren. |
| P2 | Überschriften, Formulare und drei gleichartige Karten konkurrieren. Bei 320 px drehen sich Zahlen um 90 Grad. | Zusammenhängende Kennzahlen und ein zentrales Diagramm. Normale Leserichtung und einheitliche Bedienelemente. |

## Ansätze und Entscheidung

Eine lange Ansicht mit aufklappbaren Formularen bleibt nah am bisherigen Aufbau, erschwert aber die wiederkehrende Auswertung auf kleinen Displays. Ein separates Frontend-Framework würde eine neue Build- und Auslieferungskette einführen. Empfohlen sind zwei direkt anwählbare Ansichten in der bestehenden statischen App. Der Design-Agent führt die vorhandene Petrol-Hausmarke, vertraute Systemschrift und helle sowie dunkle Flächen fort. Trennlinien und Abstände gruppieren die Inhalte. Einstellungen sind bei Bedarf direkt aus einem Hinweis erreichbar.

```text
BRUNATA Connect                   Verbrauch   Einstellungen
Heizverbrauch            Aktualisiert am …    Jetzt abrufen
Letzter Ist-Monat     Jahr bis …     Änderung     Kosten
Monatsvergleich in kWh                         Jahr wählen
Diagramm mit Monatshinweis und Vorjahreswert
Monatswerte als Tabelle              Synchronisierung
```

Die genaue Platzierung folgt dem Platzbedarf. Auf kleinen Displays bleiben der Zeitpunkt und die vier Aussagen vor dem Diagramm lesbar. Das Logo nimmt die Silhouette aus dem App-Icon auf. Keine zusätzlichen dekorativen Grafiken.

## Nutzergeschichten und Abnahme

**1. Verbrauch verstehen.** Als Bewohner möchte ich auf einen Blick erkennen, welcher Zeitraum hinter den Zahlen steht. Ein vollständiger Januar bis Oktober liefert Summe, Vorjahreszeitraum und Veränderung. 0 kWh ist gültig. Bei Lücken bleibt die Summe offen, bei einer Vorjahresbasis von null entfällt die Prozentangabe. Auch im Januar muss das tatsächliche Bezugsjahr erkennbar sein. Die Erfolgsmeldung eines Abrufs ersetzt keinen Messmonat.

**2. Kosten einordnen.** Als Bewohner möchte ich meinen eigenen Tarif speichern, ändern oder entfernen. Die bestätigte Grundlage ist der Arbeitspreis plus monatlicher Grundpreis. Bei 150 kWh bis Februar, 12,5 ct/kWh und 4,25 €/Monat muss die App 27,25 € für Januar und Februar anzeigen. Der Grundpreis zählt auch für Monate mit 0 kWh. Beide Preise dürfen ausdrücklich null sein. Ohne Tarif oder bei einer Lücke erscheint kein Gesamtbetrag. Der eingegebene Tarif gilt einheitlich für den ausgewiesenen Zeitraum. Kein Tarifverlauf, keine Fremdpreise, keine Hochrechnung als Ist-Kosten und keine Änderung an MQTT oder Gerät.

**3. Monate prüfen.** Als Nutzer mit Maus, Touch oder Tastatur möchte ich Sommer und Winter mit dem Vorjahr vergleichen. Zwölf Monate pro gewähltem Jahr teilen eine lineare kWh-Achse mit dem Vorjahr. Die Ist-Werte haben Vorrang. Prognosen tragen ein Muster und eine Textkennzeichnung, Null einen Marker an der Grundlinie. Fehlende vergangene Monate unterscheiden sich von offenen Monaten. Fokus, Antippen oder Zeigen liefern denselben Wert. Die Tabelle stellt alle Angaben auch ohne Farberkennung bereit.

**4. Einrichten und wiederherstellen.** Beim Erststart möchte ich meinen Zugang prüfen, speichern und den Verlauf importieren. Ein Test speichert oder veröffentlicht keine Werte. Bei einem Anmeldefehler bleibt der letzte Stand lesbar und die Korrektur ist direkt erreichbar. Laufender Abruf, fehlende Verbindung, ausstehende Monatskorrektur, deaktivierter Plan, MQTT und Geräteausgabe sind unterscheidbar. Bestätigungen schützen nur irreversible oder unterbrechende Aktionen. Keine Zugangsdaten in Diagnoseausgaben.

**5. In Home Assistant bedienen.** Als Nutzer möchte ich Einstellungen für Abruf, Kosten, Ausgabe und Darstellung ohne Verlust ungespeicherter Eingaben anpassen. Automatik folgt einem erkennbaren zugänglichen HA-Farbschema und sonst dem System. Explizit hell und dunkel sind lokal wählbar. Kein Zugriff auf Home-Assistant-Anmeldedaten. Die App funktioniert auch bei gesperrtem Speicher oder fremdem Frame-Ursprung.

## Speicherung und Abgrenzung

Der Tarif gehört zur Wohnung und liegt im lokalen SQLite-Speicher der App. Dadurch verwenden Handy und Desktop dieselbe Grundlage. Das Löschen des Portalzugangs erhält Tarif und Messwerte. Beim vollständigen Zurücksetzen gehen beide verloren. Der Modus für die Darstellung gehört dagegen zum jeweiligen Browser.

## Prüfumfang und Grenzen

Browserprüfung mit synthetischen Daten auf 320, 360, 390, 430, 768, 1024, 1440 und 1920 CSS-Pixeln, hell und dunkel. Zusätzlich vollständiges Jahr, Datenlücken, sehr lange Zahlen, lange deutsche Texte, Erststart, Abruffehler, Anmeldung, Synchronisierung, unterschiedliche Zoomstufen, Tastatur, Touch und reduzierte Bewegung. Auf Beschnitt, Überdeckung, Scrollbreite, Zielgröße, Kontraste, Fokus, Layoutsprünge und verständliche Hinweise prüfen. Ein unabhängiger Reviewer prüft die gerenderte Oberfläche und die Nachbesserungen. Das Ergebnis gilt lokal. Ein produktiver Portalabruf, eine Veröffentlichung und Änderungen an einer bestehenden Home-Assistant-Installation sind nicht Teil der Prüfung.
