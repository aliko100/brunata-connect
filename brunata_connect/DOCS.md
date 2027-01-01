# Installation und Betrieb

**Testversion 1.0.0-RC1.** Prüfe zuerst, welche Version der Marketplace anbietet. Für den Test dieses Kandidaten müssen sowohl App als auch Integration den Stand 1.0.0-RC1 haben. Falls der Marketplace ihn noch nicht anbietet, nutze für einen lokalen Test eine separate Home-Assistant-Instanz mit dem [Quellpaket](#lokaler-app-test).

## Eine Einrichtung über den Marketplace

Du brauchst Home Assistant OS mit Supervisor, Administratorzugriff und ein Konto im BRUNATA-METRONA-Portal Köln/Hürth. BRUNATA Connect liest den monatlichen Heizverbrauch einer Wohnung in kWh. Einzelne Heizkörper sind in dieser Ansicht nicht enthalten.

**Beginne im [Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=aliko100&repository=brunata-connect&category=integration).** Ab Home Assistant 2026.11 findest du ihn unter **Einstellungen → Marketplace**. Für ein [eigenes Repository](https://www.home-assistant.io/integrations/marketplace/#custom-repositories) benötigt der Marketplace eine GitHub-Verbindung. Eine Aufnahme in den öffentlichen Katalog ist für die Installation über den Link nicht nötig.

1. Installiere **BRUNATA Connect** als **Integration**. Falls der Link das Projekt nicht direkt öffnet, füge unter **Einstellungen → Marketplace** die GitHub-Adresse `https://github.com/aliko100/brunata-connect` als benutzerdefiniertes Repository hinzu. Starte Home Assistant neu, falls er dich dazu auffordert.
2. Öffne die Einrichtung. Falls du sie geschlossen hast, wähle **Einstellungen → Geräte & Dienste → Integration hinzufügen → BRUNATA Connect**. Bestätige, dass Home Assistant bei Bedarf die App-Quelle hinzufügen und die App installieren und starten darf. Das kann einige Minuten dauern. Lass diesen Tab geöffnet.
3. Im neuen Tab öffnet sich die App. Falls dein Browser den Tab blockiert, wähle **Website öffnen**. Gib den Benutzernamen oder die E-Mail-Adresse und das Passwort für das BRUNATA-Portal ein. Wähle **Anmelden und importieren**. Die App speichert die Zugangsdaten lokal und importiert die verfügbaren Jahre.
4. Wechsle nach dem Import zurück zum ersten Tab. Dort erscheint die **Sensorauswahl** automatisch. Wähle mindestens einen Sensor aus und bestätige mit **OK**. Monats- und Jahresverbrauch sind vorausgewählt. Home Assistant bietet anschließend die Zuordnung zu einem Bereich an.
5. Die geöffnete App wechselt nach dem ersten Sensorabruf zur Verbrauchsübersicht. Prüfe Messmonat, kWh und den nächsten Abruf. In den Einstellungen der App findest du den Heiztarif, den Zeitplan und die Darstellung.

Die Integration legt ein Gerät mit den ausgewählten Sensoren an. Die App übernimmt den Portalzugriff, die lokale Historie und die Verbrauchsübersicht. Der Supervisor vermittelt einen Leseschlüssel. Du musst keinen Code kopieren und kein zweites Repository von Hand im App-Store eintragen. Im laufenden Betrieb bleiben App und Integration getrennt aktualisierbar.

## Vorhandene Installationen

**Von 0.9.0 direkt auf 1.0.0-RC1.** Erstelle eine [Sicherung](#sicherheit-backups-und-rücknahme), die Home Assistant und die App enthält. Sobald die Version veröffentlicht ist, aktualisiere die App unter **Einstellungen → Apps** und die Integration im **Marketplace**. Starte Home Assistant anschließend neu und lade dein Dashboard neu. Du kannst Zugang, Zeitplan, Sensoren und bisherige Karten weiterverwenden. Zwischenversionen musst du nicht einzeln installieren.

Vergleiche danach den letzten Messmonat und die Jahressumme in App und Dashboard. Prüfe deine Tarife und gezahlten Abschläge. Benachrichtigungen und Wetterbereinigung sind beim ersten Update ausgeschaltet.

- **0.3.x bis 0.5.0 ist bereits eingerichtet.** Sichere die vorhandene Installation und aktualisiere ebenfalls beide Teile. Die App muss nicht gelöscht werden.
- **Nur die App ist vorhanden.** Aktualisiere sie auf 1.0.0-RC1 und installiere die Integration über den oben genannten Link. Bei erkannter Verbindung siehst du die Sensorauswahl direkt. Eine vorhandene Installation wird weiterverwendet. Der Assistent aktualisiert oder entfernt eine vorhandene App nicht selbst.
- **Ältere Version mit MQTT.** Beachte vor dem Wechsel den [Hinweis zum Umstieg](#umstieg-von-02x).

Zum Ändern der Sensorauswahl öffne **Einstellungen → Geräte & Dienste → BRUNATA Connect → Konfigurieren**. Abgewählte Sensoren werden aus dem Gerät entfernt. Prüfe vor dem Abwählen, ob eine Automation oder ein Dashboard den Sensor nutzt.

## Wenn die Einrichtung unterbrochen wurde

- **Falsches Passwort oder abgebrochener Import.** Korrigiere im App-Tab die Anmeldung. Wähle nach einer Unterbrechung **Erneut versuchen** oder **Zugang ändern**. Die Sensorauswahl erscheint erst nach einem erfolgreichen Import.
- **Erster Tab geschlossen.** Gehe zu **Einstellungen → Geräte & Dienste**. Richte BRUNATA Connect unter **Entdeckt** ein oder suche über **Integration hinzufügen** nach BRUNATA Connect. Bei einem laufenden Build warte, bis die Installation abgeschlossen ist. Nach 30 Minuten endet das Warten auf die Anmeldung. Du kannst die Einrichtung erneut öffnen.
- **App-Tab geschlossen.** Wähle im ersten Tab **Website öffnen**. Alternativ öffne unter **Einstellungen → Apps → BRUNATA Connect** die Weboberfläche. Über **Zum Verbrauch** kannst du den Verlauf auch schon vor der Auswahl ansehen.
- **Die Verbindung schlägt fehl.** Prüfe, ob die App läuft und der Import abgeschlossen ist. Nutze bei einem Verbindungsfehler **Erneut verbinden**. Bei einer abgelaufenen Verbindung melde dich erneut über die App an.
- **Quelle oder Installation fehlt.** Der Supervisor benötigt Zugang zu GitHub und für den lokalen Build Internetzugriff sowie freien Speicherplatz. Die App unterstützt AMD64 und ARM64. Die erwartete Quelle heißt genau `https://github.com/aliko100/brunata-connect`. Eine abweichende Adresse kann eine andere App-ID ergeben. Prüfe den App-Store und das Supervisor-Protokoll. Bei veralteten Katalogdaten kann der Assistent den App-Store einmal aktualisieren.
- **Abweichende Vorabversion.** Die Integration kann eine passende App mit identischer RC-Kennung oder eine unterstützte stabile Version ab 0.3.1 verwenden. Bei einer anderen Vorabversion bricht der Assistent ab. Prüfe die Versionen im App-Store und im Marketplace.
- **Mehrere Installationen.** Eine lokale App und eine aus dem Git-Repository haben unterschiedliche Datenverzeichnisse. Prüfe vor dem Wechsel die Sicherung und welche Instanz deine Daten enthält. Es erfolgt keine automatische Übernahme zwischen diesen Instanzen.

<a id="installation-ohne-hacs"></a>

### Manuelle Installation der Integration

Falls der Marketplace nicht verfügbar ist, lade das [Repository als ZIP](https://github.com/aliko100/brunata-connect/archive/refs/heads/main.zip) herunter und entpacke es. Kopiere den Ordner `custom_components/brunata_connect` mit seinen Unterordnern in das Konfigurationsverzeichnis von Home Assistant. Die Datei `/config/custom_components/brunata_connect/manifest.json` muss dort direkt neben `__init__.py` liegen. Starte Home Assistant neu und beginne bei **Integration hinzufügen** in Schritt 2.

### Lokaler App-Test

Entpacke das Quellpaket der gewünschten Version. Kopiere daraus die Integration wie unter [Manuelle Installation](#manuelle-installation-der-integration) beschrieben nach `/config/custom_components/brunata_connect` und starte Home Assistant neu. Verwende für beide Komponenten dasselbe Paket. Kopiere dann den App-Ordner `brunata_connect` in die Home-Assistant-Freigabe `addons`. Die Datei `/addons/brunata_connect/config.yaml` muss direkt im App-Ordner liegen. Aktualisiere den App-Store, installiere unter **Lokale Apps** und öffne anschließend die Einrichtung der Integration. Betreibe keine zweite App desselben Projekts parallel.

### Verfügbare Sensoren

| Sensor | Inhalt |
| --- | --- |
| Heizverbrauch im letzten Abrechnungsmonat | Jüngster abgeschlossener Monat mit Messwert, in kWh |
| Heizverbrauch seit Jahresbeginn | Summe seit Januar bis zu diesem Messmonat, in kWh |
| Heizverbrauch im Vorjahreszeitraum | Gleiche Monate im Vorjahr, in kWh |
| Änderung zum Vorjahreszeitraum | Prozentuale Abweichung bei vollständiger Basis und Vorjahreswert über null |
| Jahresprognose | kWh für das laufende Berichtsjahr bei vollständiger Abdeckung durch Messungen und Prognosen |
| Letzter Verbrauchsmonat | Jahr und Monat des jüngsten Messwerts |
| Letzter erfolgreicher Abruf | Zeitpunkt des letzten erfolgreichen Imports |

Die Integration liest die App einmal pro Minute über das interne Netz. Dadurch entstehen keine zusätzlichen Portalabrufe. Bei einer Lücke bleibt die entsprechende Summe unbekannt. Die Sensoren liefern zeitversetzte Periodenwerte mit möglichen Korrekturen. Sie sind keine fortlaufenden Zähler für das Energie-Dashboard. Die Integration schreibt keine rückdatierten Recorder-Statistiken.

## Lovelace-Karte

1. Aktualisiere App und Integration auf **1.0.0-RC1**, starte Home Assistant neu und lade das Dashboard neu. Unter **Geräte & Dienste → BRUNATA Connect → Konfigurieren** muss **Heizverbrauch im letzten Abrechnungsmonat** ausgewählt sein.
2. Öffne dein gewünschtes Dashboard. Wähle **Dashboard bearbeiten → Karte hinzufügen → Nach Karte** und suche nach **BRUNATA Connect**.
3. Wähle als **Startansicht im Vergleich** entweder **Monate**, **Summe** oder **Wetter**. Die Startansicht ist nur bei eingeschaltetem Vergleich wählbar. Schaltest du ihn aus und wieder ein, bleibt deine Wahl erhalten. Im Dashboard kannst du zwischen diesen Ansichten wechseln. Die Wetteransicht benötigt eine [ausgewählte Station](#wetterbereinigung).
4. Passe bei Bedarf den Titel an. Du kannst Vergleich, Kosten und Abschläge, Prognosen und den Einsparhinweis getrennt ein- oder ausblenden. Wähle **Speichern → Fertig**. Die Voreinstellung für bestehende Karten ist der Monatsvergleich mit Prognosen und ohne Einsparhinweis.

Die Integration liefert die Karte mit. Du brauchst weder eine zusätzliche Ressource noch YAML. Die Karte erscheint erst, wenn du sie deinem Dashboard hinzufügst. Wenn sie nach einem Update fehlt, prüfe die Version der Integration und lade die Seite vollständig neu.

**Wer sieht die Daten?** Mit Leserecht für den Monatsverbrauch sind auch der Verlauf, Prognosen, geschätzte Kosten, die Summe gezahlter Abschläge und die Differenz abrufbar. Bei eingeschalteter Wetterbereinigung gilt das auch für die monatlichen Gradtage. Sie können Rückschlüsse auf die Region zulassen. Die Karte erhält weder Stationsname und Kennung noch einzelne Zahlungen oder Tarifpreise. Das Ausblenden in der Karte ändert die Zugriffsrechte nicht. Die Karte wird ohne Leserecht, bei deaktiviertem Monatssensor oder nach dessen Abwahl gesperrt. Die anderen Sensoren kannst du unabhängig von der Karte auswählen.

Die Karte zeigt einen früheren Messstand auch bei fehlgeschlagenem Portalabruf mit einem Hinweis an. Sie liest lokal aus Home Assistant und löst keine Portalabfrage aus. Nach einer Änderung in der App können bis zu zwei Minuten vergehen, bis sich Integration und Karte aktualisiert haben.

## Verbrauch und Jahresvergleich

Oben steht der jüngste abgeschlossene Monat mit Messwert. Fehlt der direkte Vormonat, siehst du einen eigenen Hinweis. Der Zeitstempel des letzten erfolgreichen Abrufs kann neuer sein als der Messmonat. Die Jahressumme reicht von Januar bis zum angezeigten Monat. Als Vergleich dienen dieselben Monate des Vorjahres. Fehlt ein Monat, entfällt die betroffene Summe. Bei einer Vorjahressumme von 0 kWh ist keine prozentuale Änderung definiert.

Im **Monatsvergleich** wählst du **Jahr** und **Vergleichsjahr** unabhängig voneinander. Wählst du das bereits auf der anderen Seite angezeigte Jahr, tauschen beide Plätze. Die Diagrammsummen berücksichtigen nur Monate mit Messwerten in beiden Jahren. Der angegebene Zeitraum zeigt auch Lücken. Bei 0 kWh in der Vergleichssumme entfällt die Prozentangabe. Bei nur einem Messjahr entfallen die beiden Auswahllisten.

Die Jahreswahl gilt für Diagramm, Tabelle, Vergleichssumme und Wettervergleich. Die Kennzahlen oben bleiben beim neuesten Stand. Beide Jahre verwenden dieselbe kWh-Skala ab null.

Der Sensor für die prozentuale Änderung rundet auf zwei Nachkommastellen. Bei einem sehr kleinen Unterschied kann er deshalb 0 % melden. Die App und die Karte zeigen dann „unter 0,01 % mehr“ oder „unter 0,01 % weniger“. Bei exakt gleichen Werten gibt es keine Änderung.

Mit **Tab** erreichst du den gewählten Monat. Die Pfeiltasten links und rechts wechseln den Monat. **Pos1** und **Ende** springen zum Januar und Dezember. Mit **Escape** blendest du die Details aus. Beim Zeigen mit der Maus siehst du eine Vorschau. Klicke oder tippe, um den Monat auszuwählen. Eine Unterstreichung markiert die feste Auswahl auch während der Vorschau. Die gewählte Periode bleibt bei der Aktualisierung erhalten, solange ihr Jahr noch verfügbar ist. Auf kleinen Bildschirmen kannst du auch die beiden Pfeile neben den Werten nutzen.

| Darstellung | Bedeutung |
| --- | --- |
| Breite und schmale Säulen | Ausgewähltes Jahr und Vergleichsjahr |
| Schraffur | Vom Portal gelieferte Prognose. Ein Messwert hat Vorrang. |
| Dreieck an der Grundlinie | Ein positiver Wert unter 1 % des Skalenendes. Die Spitze zeigt für Messwerte nach oben und für Prognosen nach unten. Die Balkenhöhe bleibt maßstabsgetreu. |
| Geschlossener Ring an der Grundlinie | Gemessene 0 kWh |
| Gestrichelter Ring an der Grundlinie | Prognose von 0 kWh |
| Kreuz | Abgeschlossener Monat ohne Wert |
| Kurzer Strich | Noch offener Monat ohne Prognose |

Die aufklappbare Tabelle enthält die Zahlen und Zustände auch als Text. Für eine Jahresprognose müssen bis zum letzten Messmonat und für alle weiteren Monate des noch offenen Messjahrs Messungen oder Prognosen vorliegen. Die App zeigt sie unter der Grafik für das jüngste Messjahr an. Auf der Karte gehört sie zu den aktuellen Kennzahlen über der Grafik.

### Wetterbereinigung

Unter **Einstellungen → Wetterstation** kannst du den Heizverbrauch zweier Jahre bei vergleichbarem Wetter schätzen. Wähle **Stationen laden**, suche nach Name oder Kennung und bestätige mit **Station speichern**. Wähle eine Station, die zu Lage und Höhe deiner Wohnung passt. Ohne diese Auswahl erfolgt kein automatischer Wetterabruf.

Die App lädt [Monatsdateien des Deutschen Wetterdienstes](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/). Bereits beim Laden der Stationsliste sieht der DWD die öffentliche IP-Adresse und die angefragten Monate. Die Auswahl erfolgt lokal. Die App sendet dem Dienst weder deine Wohnadresse oder Station noch Portalzugang oder Verbrauch.

Für den Vergleich müssen für beide Jahre je Monat zwei Messwerte und zwei Wetterwerte vorliegen. Die App lässt Monate mit weniger als 100 Kelvin-Tagen auf einer der beiden Seiten aus, weil kleine Werte das Ergebnis stark verzerren können. Diese Grenze ist eine Entscheidung von BRUNATA Connect. Unter **Monate und Berechnung** siehst du die verwendeten Monate, fehlende Werte und zu milde Monate.

Pro Monat multipliziert die App den gemessenen Verbrauch mit den Gradtagen des Vergleichsjahres und teilt durch die Gradtage des gewählten Jahres. Aus 600 kWh bei 600 Kelvin-Tagen werden bei 400 Kelvin-Tagen rechnerisch 400 kWh. Gegenüber 500 kWh im Vergleichsjahr wären das 20 % weniger, obwohl der gemessene Verbrauch 20 % höher lag. Alle drei Summen beziehen sich auf dieselben Monate. Bei 0 kWh als Vergleichsbasis steht die Differenz in kWh. Die Schätzung ändert weder Sensoren noch Kosten. Ein Hinweis auf einen Monat mit Mehrverbrauch erklärt keine Ursache.

Die App prüft höchstens 60 abgeschlossene Monate mit tatsächlichen Messungen. Bei fehlenden Daten versucht sie es nach einem Tag erneut, bei vorhandenen nach 30 Tagen. Dieser Abruf läuft unabhängig vom Portalzeitplan. Beim Wechsel der Station verwirft die App die bisherigen Wetterdaten. **Wetterbereinigung ausschalten** beendet die Abrufe und löscht den lokalen Wetterbestand.

Quelle der Gradtage ist das [DWD Climate Data Center](https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/BESCHREIBUNG_derivgermany_techn_monthly_heating_degreedays_hdd_3807_recent_de.pdf), VDI 3807, 20/15 °C. Die Daten sind vorläufig und stehen gemäß [DWD-Nutzungsbedingungen](https://opendata.dwd.de/climate_environment/CDC/Nutzungsbedingungen_German.pdf) unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). BRUNATA Connect filtert nach Station und berechnet den Vergleich.

### Monatswerte als CSV exportieren

Öffne unter **Verbrauch** den Abschnitt **Monatswerte als CSV exportieren**. Wähle Start und Ende einschließlich der beiden Randmonate, höchstens 120 Monate von 2000 bis 2099. Wähle **CSV herunterladen**. Die Datei enthält eine Zeile pro Monat, das Jahr und den Monat im Format `JJJJ-MM`, den Status und den Verbrauch in kWh. Ein Export benötigt mindestens eine Messung oder Prognose.

| Status | Wert in der Datei |
| --- | --- |
| Messwert | Gemessene kWh, auch bei einer echten Null |
| Prognose | Hochrechnung des Portals, ohne Kostenschätzung |
| Fehlt | Abgeschlossener Monat ohne Wert, leeres Zahlenfeld |
| Offen | Noch nicht abgeschlossener Monat ohne Prognose, leeres Zahlenfeld |

Die Datei verwendet UTF-8 mit BOM, Semikolon als Spaltentrenner und das deutsche Dezimalkomma. Auf Wunsch kannst du **geschätzte Kosten und einzelne Abschlagszahlungen** einschließen. Ohne passenden Tarif oder Messwert bleibt das Kostenfeld leer. Gespeicherte Zahlungen erscheinen auch dann, wenn noch keine Messung vorliegt. Bewahre die Datei geschützt auf. Der Download ist nur in der App verfügbar.

<a id="geschätzte-kosten"></a>

### Grundtarif und Tarifwechsel

Unter **Einstellungen → Tarif und Tarifwechsel** trägst du den Arbeitspreis in Cent je kWh und den monatlichen Grundpreis in Euro ein. Ein bisheriger Heiztarif wird als Grundtarif übernommen. Er gilt für alle Monate vor dem ersten Tarifwechsel. Auch bei 0 kWh zählt der Grundpreis.

1. Wähle **Tarifwechsel eintragen**. Lege unter **Gültig ab** den ersten Monat mit den neuen Preisen fest.
2. Trage beide Preise ein und wähle **Wechsel speichern**. Der Zeitraum reicht bis zum nächsten Wechsel, auch über einen Jahreswechsel hinweg. Die Liste zeigt an, welche Preise für den letzten Messmonat gelten.
3. Um einen Wechsel zu korrigieren, wähle ihn in der Liste aus. **Wechsel entfernen** löscht nur diesen Eintrag. **Tarif entfernen** löscht nur den Grundtarif. Beides erhält Messwerte und Zahlungen.

Beide Preise können null sein. Verwende höchstens sechs Vorkommastellen und ein Komma oder einen Punkt als Dezimalzeichen. Beim Arbeitspreis sind bis zu vier Nachkommastellen möglich, beim Grundpreis bis zu zwei. Ohne Grundtarif kannst du mit einem Tarifwechsel beginnen. Für frühere Monate bleibt der Preis dann unbekannt.

### Gezahlte Abschläge

Wähle im Verbrauchsbericht **Abschläge erfassen** oder **Abschläge ändern**. Das Formular öffnet sich im Jahr des letzten Messwerts. Unter **Zahlungsjahr** kannst du ein anderes Kalenderjahr wählen. Gib die tatsächlich gezahlten Eurobeträge ein und wähle **Abschläge speichern**. Pro Monat ist ein Gesamtbetrag mit bis zu zwei Nachkommastellen möglich.

- **0 €** bedeutet, dass du in diesem Monat nichts gezahlt hast.
- **Leer** bedeutet, dass der Betrag noch nicht bekannt ist. Um eine Zahlung zu entfernen, leere das Feld, speichere und bestätige.
- **Zeitraum** ist Januar bis einschließlich des letzten Messmonats. Spätere Zahlungen bleiben gespeichert. Die Schätzung berücksichtigt sie erst, wenn der Zeitraum sie einschließt. Die Jahreswahl im Diagramm verändert den Abrechnungszeitraum nicht.

Die App berechnet jeden Monat mit dem damals gültigen Tarif. Sie summiert die ungerundeten Monatskosten und rundet erst die jeweilige Gesamtsumme auf Cent. Bei vollständig erfassten Zahlungen zeigt sie den gezahlten Betrag. Für die Differenz müssen zusätzlich alle Preise und Messungen vorliegen. Bei einer Lücke siehst du die fehlenden Monate in der App. Die Karte nennt ihre Anzahl. Prognosen gehen nicht in die Kosten ein.

**Beispiel mit Tarifwechsel.** Im Januar ergeben 125 kWh bei 12,5 ct/kWh und 4,25 € Grundpreis ungerundet 19,875 €. Im Februar gelten 18,5 ct/kWh ohne Grundpreis. 50 kWh kosten 9,25 €. Zusammen ergibt das 29,13 €. Bei gezahlten 20 € im Januar und 0 € im Februar beträgt die geschätzte Nachzahlung 9,13 €. Bei 35 € und 0 € ergibt sich ein geschätztes Guthaben von 5,87 €.

Das ist eine Orientierung für den ausgewiesenen Zeitraum. Umlagen, Verteilungsschlüssel und weitere Bestandteile einer tatsächlichen Heizkostenabrechnung sind nicht enthalten.

**Mehrere offene Fenster.** Wird derselbe Eintrag zwischenzeitlich verändert, zeigt die App einen Konflikt an und erhält den Entwurf. Prüfe den neuen Stand, bevor du erneut speicherst. Bei mehreren Abschlägen speichert die App die geänderten Monate einzeln und stoppt beim ersten Konflikt. Die Meldung nennt den Monat und die Zahl der bereits gespeicherten Änderungen.

### Darstellung

Unter **Einstellungen → Farbschema** wählst du automatisch, hell oder dunkel. Automatisch übernimmt ein zugängliches Farbschema von Home Assistant und fällt sonst auf die Systemeinstellung zurück. Die Auswahl gilt für diesen Browser. Bei gesperrtem Browserspeicher gilt sie nur für die aktuelle Seite.

## Benachrichtigungen

Unter **Einstellungen → Benachrichtigungen** wählst du zwei unabhängige Hinweise und bestätigst mit **Hinweise speichern**. Sie erscheinen in der [Glocke von Home Assistant](https://www.home-assistant.io/integrations/persistent_notification/). Alle Nutzer können die allgemeinen Meldungen sehen. Sie enthalten keine Zugangsdaten, Messwerte, Beträge oder Fehlerdetails. Die Integration muss verbunden sein.

- **Neue Messmonate** werden erst nach dem Erstimport gemeldet. Auch eine echte Null oder eine Messung anstelle einer Prognose ist ein neuer Messwert. Korrekturen und unveränderte Abrufe erzeugen keinen weiteren Hinweis.
- **Abruffehler** werden nach zwei Fehlschlägen in Folge gemeldet. Eine pausierte Anmeldung erscheint sofort, auch wenn sie beim Einschalten bereits pausiert ist. Nach einem erfolgreichen Import verschwindet die Störungsmeldung.

Beim Speichern übernimmt die App nur die Schalter, die du geändert hast. So kannst du in einem zweiten Tab die Fehlerhinweise aktivieren, ohne die dort noch angezeigte alte Einstellung für neue Messungen zu übernehmen.

Du kannst eine Meldung schließen. Die Integration merkt sich das Ereignis auch über einen Neustart hinweg. Bei einem vorübergehenden Schreibfehler versucht sie die Speicherung beim nächsten Abruf sowie beim Neuladen und beim regulären Herunterfahren erneut. Bei Stromausfall oder dauerhaftem Speicherfehler kann die Meldung noch einmal erscheinen.

## Zeitplan und Störungen

**Jetzt abrufen** berücksichtigt bei einer Jahresauswahl die zwei neuesten angebotenen Jahre und zusätzlich die verfügbaren Jahre mit Lücken. Die App sucht ab dem ersten gespeicherten Messmonat bis einschließlich des Vormonats. Ein echter Nullwert zählt als Messung. Eine Prognose lässt die Lücke offen. Für frühere Jahre vor dem ersten bekannten Wert nutze **Verlauf importieren**.

Unter **Synchronisierung** erkennst du, ob beim letzten erfolgreichen Abruf Werte hinzukamen, korrigiert wurden oder unverändert blieben. Ein später eintreffender Messwert löst beim nächsten erfolgreichen Import die Prognose ab. Das gilt auch bei 0 kWh. Spätere Prognosen verdrängen keine Messung eines abgeschlossenen Monats. Korrekturen der Messwerte sind weiterhin möglich. Welche Monate abgeschlossen sind, bestimmt die eingestellte Zeitzone. Ein Abruffehler bleibt separat sichtbar. Der nächste Termin nennt den Grund.

Die Standardtermine liegen am 16. und 26. um 06:00 Uhr in Europe/Berlin. Die Eingabe ist auf die Tage 1 bis 28 begrenzt, damit jeder Termin in jedem Monat existiert. Die zweite Abfrage entfällt, wenn ein tatsächlicher Vormonatswert vorliegt. Die Zeitzone muss ein gültiger IANA-Name sein. Die interne Prüfung alle 15 Sekunden greift nur lokal auf SQLite zu.

Kennt dein Browser die gewählte Zeitzone nicht, zeigt die App Abrufzeiten und Protokolleinträge in koordinierter Weltzeit an. Du erkennst das am Zusatz **UTC**. Die geplanten Abrufe richten sich weiterhin nach der gespeicherten Zeitzone.

Nach dem Neustart wird der jüngste relevante versäumte Termin aus dem laufenden oder vorigen Monat nachgeholt. Wird inzwischen ein neuerer Termin fällig, hat dieser Vorrang vor einer alten Wiederholung und erhält seine eigenen Wiederholungsversuche. Beim erstmaligen Speichern von Zugang oder Zeitplan werden frühere Termine übersprungen. Ein manueller Abruf ist auch bei ausgeschalteter Automatik möglich. Ein technischer Fehler bei einem geplanten Abruf löst höchstens zwei Wiederholungen nach 15 und weiteren 60 Minuten aus. Die Vorprüfung der Anmeldeseite hat 15 Sekunden Zeit. Für die anschließende Anmeldung und den Datenabruf stehen zusammen höchstens 90 Sekunden zur Verfügung. Fordert das Portal eine zusätzliche Bestätigung an, scheitert die Anmeldung oder wird sie durch einen Neustart unterbrochen, pausiert die Automatik. Prüfe den Zugang direkt im Kölner Portal. Wähle in der App **Zugang prüfen**, gib dein Passwort erneut ein und speichere den Zugang. Bis dahin pausieren auch der manuelle Abruf und der Verlaufimport. Ein Verbindungstest allein hebt die Sperre nicht auf.

Das gilt auch für einen unterbrochenen oder abgelehnten Verbindungstest mit dem gespeicherten Zugang. Ein Test mit einem anderen Passwort lässt den gespeicherten Zugang unverändert. Bei Netzwerkstörungen oder den vorübergehenden HTTP-Fehlern 500, 502, 503 und 504 vor der Anmeldung oder beim Lesen der Monate nach bestätigter Anmeldung gelten die vorgesehenen Wiederholungen. Bei einer unklaren Antwort auf die Passwortübermittlung pausiert die Automatik. Eine Störung der Wetterabfrage verhindert den Heizungsabruf nicht.

Bei einem Schreibausfall während der Anmeldung kann die App die Sperre erst nach einem Neustart speichern. Die Zustandsprüfung meldet in diesem Fall einen Fehler. Prüfe den Speicher und starte die App neu, falls der Watchdog sie nicht neu startet.

Die App übernimmt ausschließlich absolute, unbereinigte Heizwerte in kWh für eine eindeutig zugeordnete Nutzergruppe. Sie wertet die vom Portal gelieferten Monatsdaten direkt aus. Ein erforderlicher Wohnungswechsel, abweichende Abrechnungsperioden oder ein geändertes Seitenformat können den Abruf verhindern. Bei einem Fehler bleiben alle bisherigen Monate erhalten. Selbst wenn nur ein angefordertes Jahr fehlschlägt, übernimmt die App keinen Teil dieses Abrufs. Sende zur Fehlersuche keine vollständigen Seiten, Cookies oder Netzwerkprotokolle.

## Protokoll in Home Assistant

Öffne **Einstellungen → Apps → BRUNATA Connect → Protokoll**. Die App schreibt direkt in den Container-Log. Die Zeitstempel mit Z sind UTC. Der kurze Code in den eckigen Klammern verbindet die Meldungen desselben Abrufs. Hintergrundmeldungen tragen ein Minuszeichen.

Wähle für die Diagnose einmal **Verbindung testen** und aktualisiere das Protokoll. Die Prüfung speichert keine Messwerte. Im Protokoll stehen unter anderem der HTTP-Status der Monatsseiten, die Anzahl der Zeiträume und die Zahl der gelesenen Messmonate und Prognosen. Für einen vollständigen Abgleich wähle anschließend **Verlauf importieren**.

Die App protokolliert weder Login-Daten noch Cookies, Antworttexte, vollständige URLs oder kWh-Werte. Bei einem fehlgeschlagenen Abruf öffnet **Fehlerprotokoll öffnen** die zuletzt gespeicherten Meldungen in den Einstellungen. Der daneben angezeigte Abrufzeitpunkt bezieht sich auf den letzten Erfolg.

## Korrektur der Monatszuordnung ab 0.1.3

Bei vorhandenen Daten aus älteren Versionen lädt die App einmalig alle verfügbaren Jahre neu, wenn die Automatik eingeschaltet und das Konto freigegeben ist. Ein erneuter Import ersetzt die alten Werte erst, wenn für jedes zuvor gespeicherte Jahr mindestens genauso viele Ist-Werte vorliegen. Die alte Tabelle bleibt als readings_before_013 in derselben SQLite-Datei erhalten. Bei einem Fehler bleiben die alten Daten unverändert und die Anzeige wartet auf die Korrektur. In diesem Fall oder bei deaktivierter Automatik **Verlauf importieren** wählen. Ein Verbindungstest ändert keine Verbrauchsdaten.

Die App ordnet die Zeitstempel in der Zeitzone Europe/Berlin dem Abrechnungsmonat zu. Widerspricht ein ausdrücklich angegebener Monatsname dem Datum, stoppt der Import. Die Messdaten liegen lokal in SQLite. Die Reparatur verändert keine früheren Recorder-Einträge.

## Umstieg von 0.2.x

**Mit 0.3.0 endet die MQTT-Unterstützung vollständig.** Bisherige MQTT-Entitäten erhalten keine neuen Werte. Gespeicherte Nachrichten und vorhandene Geräte bleiben auf deinem System bestehen. Der letzte angezeigte Wert einer alten Entität kann deshalb veraltet sein.

Bei einem normalen App-Update bleiben Portalzugang, Zeitplan, Heiztarif und Verlauf bestehen. Eine frische Installation startet mit einer leeren Datenbank. Installiere oder aktualisiere die zugehörige Integration und folge der [Einrichtung](#eine-einrichtung-über-den-marketplace). Kontrolliere zuletzt die verwendeten Entitäts-IDs in deinen Dashboards und Automationen. Die neuen Sensoren können andere IDs haben als die bisherigen.

## Sicherheit, Backups und Rücknahme

Die Weboberfläche akzeptiert nur den Supervisor als direkten Netzwerkpartner. Schreibzugriffe erfordern JSON und einen CSRF-Header. Der Portalzugriff verwendet HTTPS mit Zertifikatsprüfung und eine eigene Sitzung je Abruf. Die App sendet das Anmeldeformular nur einmal an die feste Adresse bei `online.brunata-koeln.de`. Sie folgt ausschließlich bekannten Navigationszielen auf derselben Website. Die Sitzung endet nach dem Abruf. Die App läuft ohne privilegierte Hostrechte.

Die SQLite-Datei unter `/data/brunata/connect.sqlite` enthält Verbrauch, Tarife, Abschläge und das für die Anmeldung benötigte Passwort lokal im Klartext. Das Verzeichnis hat Modus 0700 und die Datenbank 0600. Beschränke den Zugriff auf Ingress, System und Sicherungen auf vertrauenswürdige Personen. Der separate Leseschlüssel der Geräteintegration liegt in der App und in Home Assistant. Er erlaubt lesenden Zugriff auf die Sensorwerte und die in der [Lovelace-Karte](#lovelace-karte) beschriebenen Daten. Portalzugang und Tarifangaben sind dort nicht enthalten.

Sichere die App und Home Assistant gemeinsam. Spiele beide aus demselben Sicherungsstand zurück, damit Gerätekopplung, Sensoren und App-Daten zusammenpassen. Die Sicherung enthält die Zugangsdaten. Verwende verschlüsselte Backups, verwahre den Wiederherstellungsschlüssel getrennt und prüfe eine Wiederherstellung zunächst isoliert. Nach dem Wiederherstellen können automatische Abfragen wieder anlaufen.

**Zugangsdaten löschen** entfernt den gespeicherten Portalzugang. Messwerte, Tarife, Abschläge, Gerätekopplung und vorhandene Sicherungen bleiben erhalten. Zum Kontowechsel wähle danach zusätzlich **Lokale Daten zurücksetzen**. Das entfernt Verlauf, Tarife, Abschläge, Gerätekopplung, Fehlerprotokoll und Einstellungen. Der alte Leseschlüssel verliert seine Gültigkeit. Einträge in Home Assistant und externe Sicherungen gehören nicht zum lokalen Reset.

Für eine Rücknahme stelle die zusammengehörenden gesicherten Versionen der App und der Integration wieder her. Prüfe danach Messmonat, Sensorauswahl und den nächsten Termin.
