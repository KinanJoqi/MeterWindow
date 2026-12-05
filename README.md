# MeterWindow

Ein Stromzähler liefert unregelmäßige Leistungsmessungen. Wie viel Energie wurde innerhalb einer Stunde bezogen oder eingespeist? MeterWindow berechnet beide Richtungen getrennt. Es weist für jede ausgewiesene UTC-Stunde aus, wie viele Sekunden durch Messintervalle abgedeckt sind.

## Energie und zeitabhängige Preise

Das Tariflabor ordnet Bezugs- und Einspeiseenergie einzelnen Tarifperioden und UTC-Tagen zu. Preiswechsel mitten in einem Messintervall, Nulldurchgänge und negative Preise sind abbildbar. Zeit ohne Messwerte und gemessene Energie ohne Preis werden getrennt ausgewiesen.

```bash
python3 -m tariffs examples/meter.csv examples/prices.csv
python3 -m tariffs examples/meter.csv examples/prices.csv --csv
```

Im Beispiel bleiben **30 Wh Einspeisung ohne Preis**. Weitere **3.000 Sekunden** fallen in eine Messlücke. Die Tagesgruppen lassen sich als CSV weiterverarbeiten. [Rechenmodell, Eingabeformat und Beispielauswertung](docs/tarifmodell.md)

## Beispiel ausführen

Python 3.10+ genügt.

```bash
python3 meter.py examples/meter.csv --max-gap 900
python3 -m unittest discover -s tests
```

| UTC-Stunde im Beispiel | Abgedeckt | Bezug | Einspeisung |
| --- | ---: | ---: | ---: |
| 09:00 | 300 s | 25 Wh | 0 Wh |
| 10:00 | 600 s | 0 Wh | 75 Wh |
| 11:00 | 600 s | 200 Wh | 0 Wh |

Zwischen 10:10 und 11:00 fehlen Messungen. Der Bericht weist diese 3.000 Sekunden als übersprungen aus.

## Rechenmodell

Die Eingabe enthält `at,watts` mit streng aufsteigenden Zeitpunkten, Zeitzone, ganzen Sekunden und vorzeichenbehafteter Dezimalleistung. Zwischen zwei Messwerten interpoliert das Modell die Leistung linear. Positive Werte stehen für Bezug, negative für Einspeisung. Bei einem Vorzeichenwechsel teilt der Algorithmus das Intervall am Nulldurchgang. Stundengrenzen teilen die Fläche ein zweites Mal. Bruchrechnung hält die Zwischenwerte exakt. Erst die JSON-Ausgabe rundet Energiewerte auf sechs Nachkommastellen.

Ein Intervall genau an der Lückenschwelle zählt mit. Längere Intervalle werden vollständig übersprungen. Vor dem ersten und nach dem letzten Messwert wird keine Energie geschätzt. Stunden ohne abgedecktes Intervall fehlen in der Stundenliste. Die Zeitanteile erlauben es, eine teilweise beobachtete Stunde von einer vollständig gemessenen zu unterscheiden.

Die Auswertung benötigt jeweils zwei aufeinanderfolgende Messwerte und einen Ergebnisdatensatz pro ausgewiesener Stunde. Das Modell eignet sich für Telemetrie und Lernprojekte. Ein realer Zähler kann zwischen zwei Stichproben einen anderen Leistungsverlauf aufgezeichnet haben.
