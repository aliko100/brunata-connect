---
version: 1
slug: "brunata-connect-lovelace"
primary_target: "dashboard/card.js"
related_targets: ["dashboard/card.css","brunata_connect/app/static/chart.js","brunata_connect/app/static/chart.css"]
---

# BRUNATA Connect auf dem vorhandenen Dashboard

Mode: Operate. Die vorhandene Verbrauchsansicht wird in eine Lovelace-Karte eingebettet.

**THESIS** Monatsverbrauch, Zeitraum und Datenstand lassen sich direkt im eigenen Dashboard ablesen.
**OWN-WORLD** Die Karte übernimmt die gemeinsamen Diagrammzeichen, Typografie, Abstände und Petrol-Akzente. Home Assistant liefert die Oberfläche und den Rahmen.
**STORY** Den jüngsten Messmonat einordnen, die Jahressumme prüfen und den Monatsverlauf zweier Jahre vergleichen. Ein fehlender Monat bleibt erkennbar.
**FIRST VIEWPORT** Kompakter Titel, Zeitpunkt des Abrufs, hervorgehobener Monatswert und ruhige Jahressumme. Kosten stehen am jeweiligen Zeitraum. Die gezahlte Summe und die geschätzte Differenz stehen vor dem konfigurierbaren Vergleich. Bei Lücken nennt die Karte die Zahl fehlender Monate.
**FORM** Erweiterung des bestehenden Monatsberichts. seed: none (pinned) „das ganze auch in Home Assistant auf einem Dashboard“
**FINISH** unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
