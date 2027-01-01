# Entwicklung von BRUNATA Connect

Der Orchestrator verantwortet die Integration über Versionen hinweg. Maßgeblich sind der aktuelle Auftrag, die [Roadmap](ROADMAP.md), [Produkt](PRODUCT.md), [Designsystem](DESIGN.md) und die [Prüfanleitung](TESTS.md). Vorarbeiten im Arbeitsverzeichnis erhalten. Keine Veröffentlichung oder Änderung an einer produktiven Installation ohne ausdrückliche Autorisierung.

## Arbeitsablauf mit Superpowers

Prüfe am Anfang die benötigten installierten Skills und lies ihre jeweilige `SKILL.md`. Nutze für die Organisation `using-superpowers`. Wähle für Sub-Agenten bevorzugt Astra 6.3 mit Reasoning-Stufe Medium, wenn verfügbar.

1. Mit `brainstorming` und `user-stories` Nutzerbedarf, Abhängigkeiten, Grenzen und beobachtbare Akzeptanzkriterien festhalten. `test-scenarios` verbindet Nutzerrolle, Ausgangslage, Handlung und erwartetes Ergebnis.
2. Mit `writing-plans` komplexe Änderungen unter `docs/superpowers/plans/` in kleine Pakete mit konkreten Dateien, Schnittstellen, Abnahmekriterien und Prüfkommandos teilen.
3. Mit `using-git-worktrees` die Ausgangslage sichern. Mit `subagent-driven-development` und `dispatching-parallel-agents` unabhängige Pakete parallel bearbeiten. Jeder Schreibbereich hat genau einen Verantwortlichen. Geteilte Schnittstellen vorher vereinbaren, Integration und Commits koordinieren.
4. Mit `test-driven-development` zuerst das erwartete Verhalten in einem fehlschlagenden Test festhalten. Mit `systematic-debugging` die Ursache eines Fehlers belegen, klein beheben und den Test wiederholen.
5. Mit `requesting-code-review`, `receiving-code-review` und `verification-before-completion` jedes Paket auf Anforderungserfüllung, Qualität, Fehler, Sicherheit, Regressionen, Testabdeckung und Architektur prüfen. Befunde priorisieren, reproduzieren, an den Verantwortlichen zurückgeben und erneut prüfen.
6. Mit `finishing-a-development-branch` den integrierten Stand, alle Tests, den Changelog und die Release-Reife prüfen. Offene Live-Prüfungen nennen. Abnahme und Veröffentlichung sind getrennte Entscheidungen.

Nach jeder Phase Ursachen, zu große Pakete, offene Lieferungen und hilfreiche Prüfungen auswerten. Die nächsten Aufgaben daran anpassen. Dauerhafte Erkenntnisse gehören in Tests oder die betroffene Dokumentation. Nutze `reverse-engineer-anything` für nötige Artefakt- und Laufzeitanalyse, `visualize` für interaktive Erklärungen im Gespräch und `skill-creator` beim Erstellen oder Pflegen von Skills.

## Sichtbare Änderungen

Für jede UI- oder UX-Aufgabe ist `impeccable` der zentrale Skill. Vollständig lesen und den Projektkontext gemäß Skill einmal laden. Die Rolle [brunata_design](.codex/agents/brunata_design.toml) verantwortet die Gestaltung. Vor größeren Änderungen die echte Oberfläche analysieren, UX-Probleme dokumentieren, die Anforderungen prüfen und ein Konzept mit Komponenten und Tokens festlegen. Dazu `audit`, `critique`, `distill` und `polish` passend einsetzen.

- Die aktuelle Verbrauchsperiode und der letzte Abruf müssen getrennt lesbar sein. Ein echter Nullwert ist kein fehlender Monat. Prognosen niemals als Messwert oder geschätzte Ist-Kosten übernehmen. Bei unvollständigen Zeiträumen keine scheinbar vollständige Summe bilden.
- Mit synthetischen Testdaten im echten Browser rendern. Für 320, 360, 390, 430, 768, 1024, 1440 und 1920 CSS-Pixel Screenshots anfertigen und einzeln beurteilen. Hell, dunkel, System, HA-Fallback, Touch, Tastatur, Zoom und reduzierte Bewegung einbeziehen.
- Die Browser-Grundschrift separat auf 200 % setzen. Erzwungene Systemfarben hell und dunkel für Fokus, Navigation, Schaltflächen, Balken und sämtliche Datenzeichen prüfen. Bei Browserzoom auch die physischen PNG-Maße kontrollieren, damit die Aufnahme das komplette Dokument enthält.
- Ingress unter einem Sitzungspfad prüfen. Zugängliche und isolierte Einbettung sowie verweigerten Browserspeicher abdecken. Am Diagramm Auswahl, Mausvorschau und Tastaturfokus auch nach einer Statusabfrage prüfen. Für mobile Testbilder Touch explizit auslösen, die kurze Druckmarkierung abwarten und nach der Aufnahme den gezeigten Monat abgleichen.
- Erststart, Laden, leere und vollständige Jahre, Lücken, Null, Prognose, lange deutsche Texte und Verbrauchswerte, Anmeldefehler, laufenden Abruf und Verbindungsprobleme prüfen. WCAG 2.2 AA anstreben. Auf Kontrast, Fokus, Zielgrößen, Beschnitt, Überlagerungen, horizontales Scrollen und Layoutsprünge achten.
- Nach größeren Änderungen [brunata_design_review](.codex/agents/brunata_design_review.toml) unabhängig und ohne Kontext der Umsetzung einsetzen. P0 blockiert eine Aufgabe, P1 beeinträchtigt sie wesentlich, P2 und P3 betreffen geringere Mängel und Feinschliff. Priorisierte Befunde mit Folgeaufgaben an den Design-Agenten geben. Neue Screenshots und Review wiederholen, bis alle wesentlichen Mängel behoben sind.
- Sichtbare Änderungen erst nach bestätigter Benutzerführung, funktionierenden Interaktionen, überprüftem Designsystem und visueller Endabnahme abschließen. Umfang, Nachweise und Grenzen dokumentieren. Auch ein erfolgreicher Build braucht diese Prüfung.

## Lokale Prüfung

Im Verzeichnis `brunata_connect/` mit Python 3.12 und `requirements-test.txt` arbeiten. Keine echten Portalzugänge, Kopplungscodes oder privaten Messwerte in Tests, Screenshots oder Berichte übernehmen. Die App, der Containerstart und die regulären CI-Prüfungen laufen ohne Browserinstallation.

```sh
python -m unittest discover -s tests -v
python - < tests/smoke.py
python ../dashboard/build.py --check
node --check app/static/app.js
node --check app/static/chart.js
node --check ../custom_components/brunata_connect/www/brunata-connect-card.js
(cd ../qa && npm ci --ignore-scripts && node --test *.test.cjs)
git diff --check
```

Die DOM-Tests prüfen die Interaktion. Für die visuelle Abnahme im tatsächlichen Browser `PYTHONPATH=. python -B tests/preview.py --case dashboard` mit einem isolierten Profil verwenden. Die [Prüfanleitung](TESTS.md) beschreibt die lokalen Testfälle, die Home-Assistant-Prüfungen und deren Grenzen.
