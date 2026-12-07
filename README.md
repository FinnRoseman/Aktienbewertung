# Aktienbewertung – Fair Value je Aktie

Web-App (Streamlit), die für einen eingegebenen Ticker den fairen Wert einer Aktie **aus Sicht eines Aktionärs** berechnet –
ohne Kontrollprämie und ohne Synergien. Die Logik entspricht dem Excel-Modell „Unternehmensbewertung_Fair_Value.xlsx“.

## Was das Tool macht

1. **Daten laden** – Kurs, GuV, Bilanz, Kapitalflussrechnung, Beta und Analystenkonsens über Yahoo Finance (`yfinance`).
   Wenn verfügbar, werden die letzten zwölf Monate (LTM) verwendet, sonst das letzte Geschäftsjahr.
   Die Bilanz stammt vom letzten Quartalsstichtag. Geladene Daten werden 15 Minuten zwischengespeichert.
2. **Unternehmenstyp erkennen** und die passenden Methoden gewichten:

   | Typ | FCFF | FCFE | DDM | Multiples | Residual Income |
   |---|---|---|---|---|---|
   | Reifes operatives Unternehmen | 35 | 20 | 10 | 35 | 0 |
   | Dividendenwert (Versorger, Telekom, Basiskonsum) | 15 | 25 | 35 | 25 | 0 |
   | Wachstum / Technologie | 45 | 20 | 0 | 35 | 0 |
   | Pharma / Biotech | 40 | 25 | 5 | 30 | 0 |
   | Bank / Versicherung | 0 | 0 | 30 | 30 | 40 |
   | Immobilien / REIT | 20 | 20 | 30 | 30 | 0 |
   | Mischkonzern | 40 | 20 | 0 | 40 | 0 |

   Typ und Gewichte lassen sich in der App ändern. Methoden ohne sinnvolles Ergebnis (z. B. keine Dividende) werden automatisch nicht gewichtet.
3. **Annahmen ableiten** – Umsatzwachstum aus Analystenkonsens bzw. Historie (danach linear abflachend), Margen, Abschreibungen,
   Capex und Steuersatz als Durchschnitt der letzten drei Jahre, Kapitalkosten per CAPM (risikoloser Zins für USD live über `^TNX`).
   Alles ist in der App editierbar.
4. **Bewerten** – DCF (FCFF/WACC und FCFE), Dividendenmodell (bei hohen Rückkäufen als Total Payout), Residual Income,
   Multiples gegen Peers (Median, 25 %/75 %-Quantil), jeweils mit Sensitivitäten.
5. **Ergebnis** – gewichteter fairer Wert mit Spanne, Football-Field-Diagramm, Kaufgrenze mit Sicherheitsmarge,
   Reverse DCF (implizites Wachstum und implizite Rendite) und ein Bewertungsurteil mit Begründung.

## Lokal starten

```bash
pip install -r requirements.txt
streamlit run app.py
```

Die App öffnet sich im Browser unter `http://localhost:8501`.

## Als Website veröffentlichen (Streamlit Community Cloud, kostenlos)

1. Auf [share.streamlit.io](https://share.streamlit.io) mit dem GitHub-Konto anmelden.
2. **Create app** → App aus einem GitHub-Repository bereitstellen.
3. Repository `FinnRoseman/Aktienbewertung`, Branch `main`, Datei `app.py` auswählen und **Deploy** klicken.

Nach ein bis zwei Minuten ist die App unter einer eigenen `*.streamlit.app`-Adresse erreichbar. Jeder neue Commit auf `main`
wird automatisch übernommen. Hinweis: Yahoo Finance begrenzt gelegentlich Anfragen von Cloud-Servern – bei
„Too Many Requests“ einfach kurz warten.

## Ticker-Beispiele

`AAPL` (Apple) · `MSFT` · `SIE.DE` (Siemens) · `NOVO-B.CO` (Novo Nordisk) · `AZN.L` (AstraZeneca) · `KO` (Coca-Cola) ·
`DTE.DE` (Telekom) · `NFLX` · `ALV.DE` (Allianz) · `8001.T` (Itochu). Für die beste Datenqualität die Heimatbörse statt
eines ADR verwenden.

## Grenzen

- Yahoo-Finance-Daten sind inoffiziell und gelegentlich lückenhaft, vor allem bei europäischen und asiatischen Werten.
  Fehlende Werte zeigt die App im Tab „Daten“ an.
- Sum-of-the-Parts ist nicht automatisiert (Segmentdaten fehlen in den Gratisquellen) – dafür das Excel-Modell nutzen.
- Peers werden nach Branche vorgeschlagen und sollten geprüft werden.
- Automatische Prognosen sind ein Startpunkt. Das Ergebnis ist nur so gut wie die Annahmen.

## Tests

```bash
pip install pytest
pytest
```

Die Tests laufen ohne Internet mit nachgebildeten Daten und prüfen u. a., dass die Methoden exakt die Werte des
Excel-Modells liefern (Beispiel „Muster AG“) und die App für verschiedene Unternehmenstypen durchläuft.

## Projektstruktur

```
app.py                  Streamlit-Oberfläche
bewertung/daten.py      Datenabruf und Aufbereitung (yfinance)
bewertung/auswahl.py    Unternehmenstyp, Gewichte, Standardannahmen, Kapitalkosten
bewertung/modelle.py    Bewertungsmethoden (DCF, DDM, Residual Income, Multiples, Reverse DCF)
bewertung/peers.py      Peer-Vorschläge und Peer-Multiples
bewertung/analyse.py    Gesamtbewertung und Urteil
bewertung/design.py     Farben, Schrift, CSS und HTML-Bausteine der Oberfläche
tests/                  Tests mit Offline-Daten
```

## Haftungsausschluss

Modell zur eigenen Analyse. Keine Anlageberatung und keine Kauf- oder Verkaufsempfehlung.
