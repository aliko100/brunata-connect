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

## Aufgaben im Monatsbericht

Der Kopf behält zwei Ziele. **Verbrauch** stellt Messmonat und letzten erfolgreichen Abruf getrennt dar. Fehlt der erwartete Monat, steht der Hinweis vor den Abschlägen. **Einstellungen** ordnet die Aufgaben unter Abruf, Verbrauch sowie Home Assistant und Darstellung. Beim ersten Start ist nur der aktuelle Einrichtungsschritt sichtbar.

- Ein nativer Klappbereich zeigt seinen Titel in der Grundgröße, geöffnet in der Akzentfarbe. Der Pfeil zeigt den Zustand auch ohne Farbe. Eine Zeile ist mindestens 44 CSS-Pixel hoch. Trenner und die vorhandenen Abstände gliedern die Liste.
- Ein direkter Sprung öffnet den Bereich vor dem Fokuswechsel. Formulare bleiben beim Schließen erhalten. Der nächste Statusabruf verändert weder die gewählte Aufgabe noch den Monat im Diagramm.
- Der CSV-Export steht beim Verlauf. Die Einbeziehung von Geldbeträgen und die beiden Benachrichtigungsarten erfordern jeweils eine bewusste Auswahl.
- Gemessener Trend und Wetterbereinigung folgen dem Jahrespaar im Diagramm. Die drei Werte der Bereinigung stehen in eigenen Zeilen mit Jahr und Einheit. Sie verwenden dieselben geeigneten Monate. Zeitraum, Quelle und Datenstand stehen direkt dabei. Methode und Monatswerte lassen sich öffnen. Für Kosten gelten die Messungen.
- Die Lovelace-Karte nutzt dieselben Datenfarben und dieselbe Berechnung. Monatsansicht, Summe und Wetter teilen die Jahreswahl. Der bereinigte Balken hat eine Kontur und eine eigene Beschriftung. Die Anzahl und Namen der verwendeten Monate stehen vor den Balken. Bei einer Nullbasis erscheint eine Differenz in kWh ohne Prozentwert.
- Bei der Stationssuche steht die Kennung zur Unterscheidung langer Namen vorn. Die vollständige Auswahl bleibt unterhalb des nativen Felds lesbar. Eine verspätete Antwort darf den Fokus aus einem anderen Formular nicht verschieben.
- Unter einem Prozent des Skalenendes ergänzt ein Dreieck den maßstabgetreuen Monatsbalken an der Grundlinie. Die Spitze zeigt für Messwerte nach oben und für Prognosen nach unten. Die Legende zeigt nur benötigte Zeichen. Auch in Systemfarben bleiben sie von Nullringen, Kreuzen und Strichen unterscheidbar.
- Die Legende führt gemessene Nullwerte als geschlossenen Ring mit „0 kWh“ und Nullprognosen als gestrichelten Ring mit „0 kWh (Prognose)“. Jedes Zeichen erscheint nur für Werte der angezeigten Jahre. Die Schraffur erklärt reguläre positive Prognosebalken.
- Die feste Monatswahl bleibt unterstrichen, auch während einer Mausvorschau. Die Hervorhebung folgt der Detailanzeige. Der Tastaturfokus behält eine eigene Kontur.
- Wenn der Zugang korrigiert werden muss, steht die zugehörige Aktion vor dem Fehlerprotokoll. Die gespeicherten Werte bleiben lesbar. Bei gesperrtem Zugang ersetzen die erneute Passworteingabe und ein Hinweis am Feld die Option zum Beibehalten. Manueller Abruf und Import sind erst nach Aufhebung der Sperre wieder verfügbar.

[Bedienung und Prüffälle für 0.9.3](docs/superpowers/specs/2027-01-01-bedienung-093.md)

[Bedienwege und Abnahmekriterien](docs/superpowers/specs/2027-01-01-app-090-design.md)

<!-- impeccable:design-map -->
Name: BRUNATA Connect
Colors: primary: accent #007482; secondary: secondary #4e6574; neutral: surface #fff; primary: accent-dark #60dad5; secondary: secondary-dark #afc4ce; neutral: text #142f40; neutral: muted #4e6574 (+21 more in the sidecar)
Fonts: system-ui (amount, heading, title, body, hint, label, action, month, month-selected)
Type sizes: amount 1.625rem, heading 1.375rem, title 1.125rem, body 1rem, hint .875rem, label .875rem, action .875rem, month .875rem, month-selected .875rem
Spacing: space-1 .25rem, space-2 .5rem, space-3 .75rem, space-4 1rem, space-5 1.5rem, space-6 2rem, gutter 2rem
Radius: flat 0, control 6px, panel 10px, column 2px 2px 0 0
North Star: "Der Monatsbericht"
Rules:
- The Nullwert Rule. Ein Ring auf der Grundlinie bezeichnet 0 kWh, ein gestrichelter Ring eine Nullprognose, ein Kreuz einen fehlenden und ein Strich einen offenen Monat.
Don't:
- Don't Ersetze einen fehlenden Monat durch 0 kWh oder eine Prognose in der Ist-Summe.
- Don't Drehe Monatskürzel bei wenig Platz.
- Don't Verwende den letzten Abruf als Datum des Messwerts.
Do:
- Do Zeige Zeitraum und Einheit am Wert und kennzeichne geschätzte Kosten mit „ca.“.
- Do Zeige gezahlte Abschläge und geschätzte Differenz für denselben Messzeitraum. Fehlende Beträge bleiben offen.
- Do Prüfe die Monatsauswahl mit Tastatur, Touch und Maus sowie die Tabelle ohne Farbinformation.
- Do Gleiche bei Änderungen die CSS-Variablen für beide Farbschemata mit diesem Dokument und der [Komponentenvorschau](.impeccable/design.json) ab.
Components (10): Hauptaktion, Nebenaktion, Textaktion, Löschaktion, Navigation, Eingabe und Auswahl, Status, Messmonat, Diagrammlegende, Monatswechsel
Map: brunata_connect/app/static/index.html
Map: brunata_connect/app/static/app.js
Map: brunata_connect/app/static/style.css
Map: brunata_connect/app/static/chart.css
Map: brunata_connect/app/static/chart.js
Map: dashboard/card.js
Map: dashboard/card.css
Map: .impeccable/design.json
Full: .impeccable/design-full.md (read a section when you need its detail)
