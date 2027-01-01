---
name: BRUNATA Connect
description: Heizverbrauch, Vergleich, Kosten und Abschläge in Ingress und Lovelace.
colors:
  accent: "#007482"
  secondary: "#4e6574"
  surface: "#fff"
  text: "#142f40"
  muted: "#4e6574"
  line: "#d7e2e6"
  control-border: "#77868b"
  soft: "#e1f3f3"
  status-surface: "#e1f3f3"
  danger: "#a82733"
  focus: "#005fc3"
  chart-actual: "#007482"
  chart-prior: "#718595"
  chart-forecast: "#99501a"
  accent-dark: "#60dad5"
  secondary-dark: "#afc4ce"
  surface-dark: "#112126"
  text-dark: "#eef6fa"
  muted-dark: "#afc4ce"
  line-dark: "#34484f"
  control-border-dark: "#93a5ae"
  soft-dark: "#1d4045"
  status-surface-dark: "#1d4045"
  danger-dark: "#ffa2a2"
  focus-dark: "#96caff"
  chart-actual-dark: "#60dad5"
  chart-prior-dark: "#94aabc"
  chart-forecast-dark: "#ffb584"
typography:
  amount:
    fontFamily: "system-ui,sans-serif"
    fontSize: "1.625rem"
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: "-.025em"
  heading:
    fontFamily: "system-ui,sans-serif"
    fontSize: "1.375rem"
    fontWeight: 650
    lineHeight: 1.3
    letterSpacing: "-.02em"
  title:
    fontFamily: "system-ui,sans-serif"
    fontSize: "1.125rem"
    fontWeight: 650
    lineHeight: 1.3
  body:
    fontFamily: "system-ui,sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  hint:
    fontFamily: "system-ui,sans-serif"
    fontSize: ".875rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "system-ui,sans-serif"
    fontSize: ".875rem"
    fontWeight: 500
    lineHeight: 1.5
  action:
    fontFamily: "system-ui,sans-serif"
    fontSize: ".875rem"
    fontWeight: 600
    lineHeight: 1.5
  month:
    fontFamily: "system-ui,sans-serif"
    fontSize: ".875rem"
    fontWeight: 450
    lineHeight: 1.5
  month-selected:
    fontFamily: "system-ui,sans-serif"
    fontSize: ".875rem"
    fontWeight: 700
    lineHeight: 1.5
rounded:
  flat: "0"
  control: "6px"
  panel: "10px"
  column: "2px 2px 0 0"
spacing:
  space-1: ".25rem"
  space-2: ".5rem"
  space-3: ".75rem"
  space-4: "1rem"
  space-5: "1.5rem"
  space-6: "2rem"
  gutter: "2rem"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.surface}"
    typography: "{typography.action}"
    rounded: "{rounded.control}"
    padding: ".5rem 1rem"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.accent}"
    typography: "{typography.action}"
    rounded: "{rounded.control}"
    padding: ".5rem 1rem"
  button-secondary-hover:
    backgroundColor: "{colors.soft}"
  button-link:
    textColor: "{colors.accent}"
    typography: "{typography.action}"
    rounded: "{rounded.flat}"
    padding: "0"
  button-danger:
    textColor: "{colors.danger}"
    typography: "{typography.action}"
    rounded: "{rounded.flat}"
    padding: "0"
  navigation:
    textColor: "{colors.muted}"
    typography: "{typography.action}"
    rounded: "{rounded.flat}"
  navigation-current:
    textColor: "{colors.accent}"
  field:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.control}"
    padding: ".5rem .75rem"
    width: "100%"
  select:
    height: "max(44px, 2.75rem)"
    rounded: "{rounded.control}"
    padding: ".5rem .75rem"
  notice:
    backgroundColor: "{colors.status-surface}"
    textColor: "{colors.text}"
    padding: ".75rem 1rem"
  notice-error:
    textColor: "{colors.danger}"
  latest:
    textColor: "{colors.accent}"
    typography: "{typography.amount}"
  legend:
    textColor: "{colors.muted}"
    typography: "{typography.hint}"
  month-step:
    textColor: "{colors.accent}"
    rounded: "{rounded.control}"
    padding: "0"
---

# Design System: BRUNATA Connect

## Overview

**Creative North Star: "Der Monatsbericht"**

Der jüngste Messmonat eröffnet den Bericht. Die Zahl steht zwischen ihrem Zeitraum und der ergänzenden Angabe. Dieselbe Anordnung trägt die Jahressumme, den Vorjahresvergleich und die Kostenschätzung. Der letzte Abruf steht beim Seitentitel und kann deutlich jünger sein als die Messung.

Die Hausmarke und zwei Ansichten teilen sich eine Kopfzeile. Darunter gliedern freie Flächen und feine Linien den Bericht. Im Diagramm steht die Erklärung zum ausgewählten Monat unter den Säulen, damit beide Jahre sichtbar bleiben.

**Key Characteristics:**

- Petrol oder Mint für den jüngsten Monatswert und das gewählte Jahr.
- Tabellarische Ziffern mit Einheiten und deutschem Zahlenformat.
- Form und Text unterscheiden Messung, Prognose, Null und Datenlücke.

### Lovelace-Karte

Das mitgelieferte [Modul](../dashboard/card.js) nutzt die Farb-, Typografie- und Abstandswerte aus der App. Die Karte übernimmt Hintergrund, Schrift, Rahmen und Farbschema von Home Assistant, soweit verfügbar. Die Grafik nutzt die gemeinsamen Komponenten im eigenen Shadow DOM. Das kompakte Layout zeigt Messmonat, Jahressumme und Abrufzeit auch ohne Diagramm. Einstellungen und Anmeldung bleiben in der App.

Die Breite der Karte bestimmt die Aufteilung. Bis 19rem stehen die Messwerte untereinander. Bei höchstens 13rem nutzt die Überschrift auch den Platz des Heizsymbols. Bei höchstens 6,25rem verfügbarer Breite für die Monatsauswahl passen je zwei Tasten in eine Reihe. Die Schrift folgt den Browsereinstellungen.

### Abrechnung bis zum letzten Messmonat

Die Zeile für Abschläge verbindet Zeitraum, Gesamtsumme und eine in Worten benannte Schätzung. „Nachzahlung“, „Guthaben“ und „Ausgeglichen“ sind ohne Farbe unterscheidbar. Bei unvollständigen Angaben nennt die App die betroffenen Monate. Auf der Lovelace-Karte genügt ihre Anzahl. Die Kartenoption für Kosten umfasst alle Geldbeträge.

Arbeitspreis und monatlicher Grundpreis stehen immer zusammen. Die Liste der Tarifwechsel kennzeichnet den für den Messmonat geltenden Eintrag. Gezahlte Beträge stehen in Kalenderreihenfolge mit dem zugehörigen Jahr und Geldbetrag. Die App nutzt die vorhandenen Formularelemente und Abstände. Bei 43rem und weniger sind die Zahlungen zweispaltig, bis 18rem einspaltig. Die Aktionen folgen direkt auf die Eingaben, auch bei längerem Erklärungstext. Eine Änderung in einem anderen Fenster bleibt bis zur Klärung sichtbar.

## Colors

Die Flächen wechseln zwischen Weiß und dunklem Blaugrün. Die App verwendet in beiden Modi dieselben semantischen CSS-Variablen.

### Primary

**Petrol und Mint** verbinden die Hauptaktion, die aktive Navigation und den jüngsten Monatswert. `--chart-actual` übernimmt `--accent`. Die Hausgrafik im [Kopfbereich](../brunata_connect/app/static/index.html) behält ihre eigenen SVG-Farben.

### Secondary

**Blaugrau** (`--secondary` aus `--muted`) trägt Zeiträume und Erläuterungen. Sekundäre Schaltflächen verwenden Akzenttext auf der Grundfläche. Das Vorjahr hat mit `--chart-prior` einen eigenen Grauton. Kupfer bzw. Apricot kennzeichnet die Prognose im gewählten Jahr.

### Neutral

**Grundfläche und Text** bilden das Lesepaar. `--page` übernimmt `--surface`. Für Trennlinien gilt `--line`, für Feldränder und die Nulllinie das kräftigere `--control-border`.

**Status und Fokus.** Reguläre Meldungen stehen auf `--status-surface` aus `--soft`. Bei Fehlern mischt `--error-surface` in sRGB 8 % `--danger` in die Grundfläche. Der Fehlertext verwendet die volle Warnfarbe. Blau bleibt dem Fokusring vorbehalten.

**The Nullwert Rule.** Ein Ring auf der Grundlinie bezeichnet 0 kWh, ein gestrichelter Ring eine Nullprognose, ein Kreuz einen fehlenden und ein Strich einen offenen Monat.

### Farbschema im Ingress

Die Werte ohne Suffix im Kopf gelten für Hell. `-dark` dokumentiert die unter `:root[data-scheme=dark]` aufgelösten Werte. Die Komponenten behalten ihre Variablennamen. [app.js](../brunata_connect/app/static/app.js) wählt das Schema in dieser Reihenfolge.

1. „Hell“ oder „Dunkel“ gilt direkt. Wenn möglich speichert der Browser die Auswahl unter `brunata-theme`. Bei gesperrtem Speicher bleibt der Wechsel in der geöffneten Seite möglich.
2. „Automatisch“ prüft im zugänglichen Elternfenster das Element `home-assistant`, ersatzweise dessen Dokumentwurzel. Ein eindeutiges `color-scheme` gewinnt. Sonst liefert `--primary-background-color` im Format `#RRGGBB` anhand seiner Helligkeit die Zuordnung.
3. Ohne eindeutige Vorgabe, bei gesperrtem Frame oder außerhalb von Home Assistant entscheidet `prefers-color-scheme: dark`. Der Ausgangswert ist Hell.

## Typography

**Schriftfamilie.** Die App übernimmt die Systemschrift mit generischem Sans-Serif-Fallback. Tabellarische Ziffern halten Vergleiche beim Wechsel des Monats ruhig.

### Hierarchy

- **Kennzahl** (`amount`) hat die engste Laufweite und die kürzeste Zeilenhöhe. Der Zeitraum bleibt darüber lesbar.
- **Seitentitel und Abschnitt** (`heading`, `title`) unterscheiden sich durch die Größe bei gleichem Gewicht.
- **Grundschrift** (`body`) bestimmt auch die Eingabegröße. Hinweise (`hint`) sind kleiner und auf 68ch begrenzt, wenn sie als Absatz erscheinen.
- **Feldbezeichnung und Aktion** (`label`, `action`) unterscheiden sich im Gewicht. Die Monatskürzel wechseln bei Auswahl von `month` zu `month-selected`.

## Layout

[style.css](../brunata_connect/app/static/style.css) begrenzt den zentrierten Rahmen einschließlich Seitenabstand auf 72rem, die Einstellungen darin auf 58rem. Die sechs Abstände entsprechen bei 16px Grundgröße 4, 8, 12, 16, 24 und 32px. Kleine Schritte verbinden Beschriftung und Wert. Größere Schritte trennen Formulare und Abschnitte.

| Fensterbreite | Seitenabstand | Kennzahl | Anordnung |
| --- | --- | --- | --- |
| über 57rem | 2rem | 1.625rem | Vier Spalten mit senkrechten Trennern. Einstellungen im Verhältnis 1 zu 1,65. |
| bis 57rem | 1.25rem | 1.375rem | Zwei Spalten ohne Trenner. |
| bis 43rem | 1rem | 1.25rem | Navigation unter der Marke. Einstellungen einspaltig. Abruf ohne Symbol. |
| bis 22rem | .75rem | 1.125rem | Kompakter Rand und kleinere Kennzahlen. |
| bis 18rem | .5rem | 1.125rem | Marke zweizeilig. Navigation und Kennzahlen einspaltig. Seitentitel 1.125rem, Abschnittstitel 1rem. |
| bis 11rem | .5rem | 1.125rem | Abschnittstitel in .875rem bei stark vergrößerter Grundschrift. |

Sobald einer der vier Werttexte mehr als zwölf Zeichen enthält, begrenzt `.summary.wide` die Übersicht auf zwei Spalten und bis 43rem auf eine. Feldgruppen verteilen sich automatisch auf Spalten ab 10rem, bei weniger Platz auf die verfügbare Breite.

[chart.css](../brunata_connect/app/static/chart.css) richtet sich nach zwei **Containerbreiten**. Bis 42rem Diagrammbreite sinkt die Zeichenhöhe von 14rem auf 11rem. Die Detailzeilen stehen zwischen zwei Monatstasten von mindestens 44 × 44px. Die folgenden Regeln halten die Monate auch bei Textzoom bedienbar.

| Gemessene Breite | Monatswahl |
| --- | --- |
| Säulenbereich bis 27rem oder unter 528px | Die Monatskürzel wechseln zwischen zwei Reihen. Die Ziele sind `clamp(24px, 16.66cqi, max(44px, 2rem))` breit und `max(44px, 1.75rem)` hoch. |
| Diagramm bis 16rem oder unter 318px | Vier Tasten pro Zeile in Kalenderreihenfolge. Die zwölf Säulenpositionen bleiben erhalten. |
| Diagramm bis 13rem | Drei Tasten pro Zeile. |
| Tabelle bis 21rem Diagrammbreite | Monatsname über zwei gleich breiten Jahresspalten. |

## Elevation & Depth

Die Oberfläche ist flach. Bedienelemente verwenden `--shadow: none`. Die Prognose zeichnet mit `inset 0 0 0 1px var(--ink-series)` eine Innenkontur. Der gewählte Monat liegt auf einer Tönung aus 9 % Akzent und Transparenz.

## Shapes

Felder und gefüllte oder umrandete Tasten teilen den Kontrollradius. Navigation, Textaktionen und Monatsziele bleiben eckig. `--radius-panel` ist definiert, derzeit ohne Einsatz. Säulen runden nur die beiden oberen Ecken ab. Trenner und reguläre Feldrahmen sind 1px stark. Ungültige Eingaben mit `aria-invalid="true"` tragen einen 2px starken Rahmen in der Warnfarbe.

## Components

**Ersteinrichtung.** Die native Einrichtung erklärt die App-Quelle, bittet um Zustimmung und zeigt während der Installation den Fortschritt. Die Anmeldung öffnet sich in einem neuen Tab. Bei blockierten Pop-ups bleibt „Website öffnen“ erreichbar. Die App verwendet eine Spalte mit maximal 36rem Breite. Die Hausmarke und „Schritt 1 von 2“ stehen über dem Portalzugang. Beim Import bleibt die Fortschrittsmeldung im selben Schritt. Bei einem Fehler sind erneuter Versuch und Zugangskorrektur erreichbar. „Schritt 2 von 2“ nennt den letzten Messmonat und führt zurück zum ersten Tab. Dort erscheinen die Sensoren automatisch als einziges Auswahlfeld. Bei einem verlorenen Tab hilft die aufklappbare Anleitung. „Zum Verbrauch“ bleibt sichtbar. Nach dem ersten Sensorabruf wechselt die App zur Übersicht.

**Navigation.** „Verbrauch“ und „Einstellungen“ wechseln die Ansicht. Eine 3px starke Unterkante markiert `aria-current="page"`. Die Mindesthöhe wechselt bei 43rem von 64 auf 46px. Nur ohne Wunsch nach reduzierter Bewegung wechseln Rahmen- und Textfarbe über 160ms mit `ease-out`. Bei `prefers-reduced-motion: reduce` erfolgt der Wechsel sofort.

**Aktionen.** „Jetzt abrufen“ ist gefüllt, „Verlauf importieren“ umrandet. Der Tarifzugang ist unterstrichen, das Löschen als roter Text benannt. Beim Zeigen mit der Maus erhalten aktive Tasten eine Unterstreichung, die sekundäre zusätzlich einen weichen Hintergrund. Drücken senkt die Helligkeit auf 85 %, Deaktivieren die Deckkraft auf 55 %. Im kompakten Monatsraster entfällt der Helligkeitsfilter.

**Fokus und Felder.** Der sichtbare Fokus erhält eine 3px starke Kontur mit 3px Abstand. Monatsziele verwenden innen 2px bei −2px Versatz. Reguläre Schaltflächen, Eingaben und Auswahllisten sind mindestens 44px hoch. Die Checkbox misst 20px in einer mindestens 44px hohen Beschriftungszeile. Reguläre Feldränder wechseln beim Zeigen zur Akzentfarbe. Native Auswahlmenüs behalten ihren Pfeil und eine feste Höhe von `max(44px, 2.75rem)`. Bis 18rem Fensterbreite erhalten die Menüs der Einstellungen seitlich je .25rem Innenabstand und .875rem Schriftgröße.

**Erzwungene Farben.** Bei `forced-colors: active` verwenden aktivierte Primäraktionen im Hauptbereich `ButtonText`. Die Navigation unterstreicht die aktuelle Ansicht mit 3px und verwendet `Highlight` für den Fokus. Nur Diagrammzeichen und Legendenmuster setzen `forced-color-adjust: none` und zeichnen mit `CanvasText` auf `Canvas`. Die Vorjahresmessung erscheint als Umriss, die Vorjahresprognose bleibt mit `CanvasText` schraffiert. Das ausgewählte Monatskürzel ist unterstrichen.

**Rückmeldung.** Ohne Zugang und Daten öffnet sich die Einrichtung. Bei leerem Verlauf erklärt ein Text den nächsten Schritt. Ohne hinterlegten Zugang erscheint „Lokale Daten zurücksetzen“, sobald etwa ein Zeitplan, eine Geräteverbindung oder ein Fehler gespeichert ist. Beim leeren Erststart bleibt die Aktion ausgeblendet.

Bei ungültigem Tarif oder einem Kontrolltag vor oder am Abruftag erhält das erste beanstandete Feld beim Absenden den Fokus. Die zugehörige Meldung mit `role="alert"` ist über `aria-describedby` verknüpft. Beim Korrigieren prüft die App erneut, ohne den Fokus zu verschieben. Andere Formularmeldungen stehen als Status beim Formular.

Der Heiztarif gilt für die gesamte Wohnung. Ändert oder entfernt jemand den Tarif in einem zweiten Fenster, übernimmt ein unverändertes Formular beim nächsten Statusabruf die neuen Preise oder leert beide Felder. Ein lokaler Entwurf bleibt erhalten. Weicht er vom neuen Stand ab, nennt die Meldung am Formular die Änderung oder Entfernung und ergänzt „Dein Entwurf bleibt erhalten.“

**Abruf und Sensoren.** Der globale Status nennt laufende Abrufe und Störungen, bei Verbindungsabbruch mit „Erneut versuchen“, bei gesperrter Anmeldung mit „Zugang prüfen“. Bei Abruffehler oder gesperrter Anmeldung trägt ein vorhandener Zeitstempel die Bezeichnung „Letzter erfolgreicher Abruf“. Unterstützt der Browser die eingestellte Zeitzone nicht, zeigt die App Zeitstempel im Bericht und im Fehlerprotokoll in UTC mit dem Zusatz „ · UTC“ an. Der gespeicherte Zeitplan bleibt unverändert. „Fehlerprotokoll öffnen“ führt aus dem Bericht zur aufgeklappten Fehlerliste und setzt den Fokus auf deren Überschrift. Der Synchronisierungsabschnitt nennt neue oder korrigierte Monate, offene Lücken und den Grund des nächsten Termins. „Sensoren einrichten“ führt zur Geräteverbindung. Erst nach einem bestätigten Lesezugriff erscheint „Sensoren verwalten“.

**Monatsvergleich.** [chart.js](../brunata_connect/app/static/chart.js) zeichnet zwölf Monate auf einer linearen kWh-Skala ab null mit vier gleichen Intervallen. Die zweite, schmalere Säule zeigt das wählbare Vergleichsjahr. Für die Vergleichssummen zählen nur in beiden Jahren gemessene Monate. Bei wenig Platz kennzeichnet „Monat wählen“ das separate Tastenraster. Die zugehörige Säulengruppe erhält einen Rahmen. Prognosen tragen eine Schraffur von −45° mit 2px Strich und 3px Zwischenraum. Auch eine Vorjahresprognose behält die Farbe ihrer Reihe.

Die Jahresprognose unter dem Diagramm erscheint nur für das Berichtsjahr vor Abschluss des Dezembers. Beim Wechsel in ein anderes Jahr verschwindet auch ein eventueller Hinweis auf eine fehlende Jahresprognose. Monatliche Prognosen folgen weiterhin den Daten des jeweiligen Monats. Eine Messung hat Vorrang.

**Monatswahl.** Tab erreicht innerhalb der zwölf Monate genau eine Taste. Beim Jahreswechsel ist das der letzte gemessene Monat im gewählten Jahr, ersatzweise Januar. Pfeil links und rechts wechseln zyklisch, Home springt zum Januar und End zum Dezember. Fokus, Klick und Antippen wählen den Monat aus. Beim Zeigen mit der Maus erscheint vorübergehend der Vergleich für den berührten Monat. Der Tabstopp bleibt erhalten. Escape blendet die Details und die Auswahlmarkierung aus. Die aufklappbare Tabelle wiederholt die Angaben in Textform und richtet Zahlen rechts aus.

## Do's and Don'ts

### Do:

- **Do** Zeige Zeitraum und Einheit am Wert und kennzeichne geschätzte Kosten mit „ca.“.
- **Do** Prüfe die Monatsauswahl mit Tastatur, Touch und Maus sowie die Tabelle ohne Farbinformation.
- **Do** Gleiche bei Änderungen die CSS-Variablen für beide Farbschemata mit diesem Dokument und der [Komponentenvorschau](design.json) ab.

### Don't:

- **Don't** Ersetze einen fehlenden Monat durch 0 kWh oder eine Prognose in der Ist-Summe.
- **Don't** Drehe Monatskürzel bei wenig Platz. Nutze versetzte Zeilen oder das kompakte Monatsraster.
- **Don't** Verwende den letzten Abruf als Datum des Messwerts.
