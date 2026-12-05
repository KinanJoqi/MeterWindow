# Tariflabor für unregelmäßige Leistungsmessungen

```bash
python3 -m tariffs examples/meter.csv examples/prices.csv
python3 -m tariffs examples/meter.csv examples/prices.csv --csv
```

Die Preise sind erfundene Beispielwerte in Euro pro Kilowattstunde. Positive Leistung zählt als Bezug. Negative Leistung zählt als Einspeisung. Bezugskosten und Einspeisegutschriften werden getrennt addiert. Im Nettoergebnis wird die Gutschrift abgezogen. Negative Preise sind darstellbar.

Eine Tarifperiode schließt ihren Beginn ein und ihr Ende aus. Fehlende Preise lassen eine Lücke, überlappende Perioden sind ungültig. Für jede Messstrecke wird die Leistung anhand der beiden ursprünglichen Messpunkte interpoliert. Tarifwechsel und UTC-Mitternacht teilen die Strecke. Der Vorzeichenwechsel wird innerhalb jedes Teilstücks bei der Integration berücksichtigt. Aufteilung und Bewertung verwenden rationale Zahlen. Die Darstellung rundet auf sechs Dezimalstellen.

Das Beispiel unterscheidet zwei Arten von Unsicherheit. Von 10:07 bis 10:10 ist die Einspeisung messbar, aber ohne Tarif. Von 10:10 bis 11:00 fehlen ausreichend nahe Messungen. Die erste Lücke enthält 30 Wh unbewertete Einspeisung. Die zweite liefert 3.000 Sekunden ohne belastbare Energieschätzung. Eine Gesamtsumme mit fehlenden Preisen bezeichnet im Bericht ausschließlich den bepreisten Anteil. Die CSV-Ausgabe enthält die Tages- und Tarifgruppen. Die übergreifenden Lückenzähler stehen im JSON.
