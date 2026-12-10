# ADVENTURE – deutsche Python-Fassung

Das klassische Höhlen-Abenteuer von Will Crowther und Don Woods (350 Punkte),
portiert aus der Apple-II-Fassung auf `ADVENTUR.DSK`.

## Starten

    python3 adventure.py              # deutsch
    python3 adventure.py --lang en    # englische Originaltexte

Benötigt nur Python 3 (keine Zusatzpakete).

## Bedienung

Kommandos aus ein oder zwei Wörtern, z. B. `nimm Lampe`, `Lampe an`, `gehe nach Norden`,
`öffne Gitter`, `wirf Axt`, `Inventar`, `schau`, `Punkte`, `Hilfe`, `Info`, `Ende`.

- Richtungen: `N S O W NO SO SW NW`, `H` (hoch), `R` (runter), `rein`, `raus`, `zurück`
- Umlaute gehen auch als `ae oe ue ss`; Artikel und Füllwörter werden überlesen
- Die englischen Originalwörter funktionieren weiterhin (`take lamp`, `xyzzy` …)
- `speichern 1` … `speichern 9` legt einen Spielstand an (`spielstand_N.json`);
  `laden N` geht – wie im Original – nur als allererstes Kommando eines neuen Spiels

## Dateien

| Datei | Inhalt |
|---|---|
| `adventure.py` | Spiel-Engine (Parser, Spiellogik, Speichern/Laden) |
| `texte_de.py` | deutsche Texte und deutsches Vokabular |
| `texte_en.py` | englische Originaltexte, von der Diskette dekodiert |
| `daten.py` | Wegenetz, Objekttabellen, Originalvokabular – direkt aus dem Maschinenprogramm extrahiert |
