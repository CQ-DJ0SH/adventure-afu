# Funk-Spielleiter

🇬🇧 [English version](README.en.md)

Textspiele per Sprache über eine DMR-Talkgroup spielen – ohne HamTalk. Das Programm meldet
sich selbst wie ein Hotspot bei BrandMeister an, kodiert und dekodiert die Sprache (AMBE+2),
spricht die Spielausgabe und erkennt die Befehle der Mitspieler.

## Starten

Doppelklick auf `start.command` (oder `.venv/bin/python start.py`). Das Dashboard öffnet sich
unter http://127.0.0.1:8621/ und ist nur auf diesem Mac erreichbar.

## Sprache

Die Auswahl **Deutsch / English** oben rechts im Dashboard stellt alles gemeinsam um: Spieltexte und
Vorschläge (Adventure nimmt auf Englisch seine Originaltexte), die Ansagen des Spielleiters,
Rufzeichennennung und Schlusswort (solange sie nicht selbst geschrieben sind), das Funkalphabet,
die Sprache der Erkennung, die Liste der macOS-Stimmen und das Dashboard. Ein laufendes Spiel geht
an derselben Stelle in der anderen Sprache weiter; die zuletzt gewählte Stimme wird je Sprache
gemerkt. Gespeichert wird die Wahl als `sprache` (`de` oder `en`) in `einstellungen.json`.

## Ablauf am Montag

1. Hotspot-Passwort (BrandMeister SelfCare) eintragen und **Sichern** – es liegt danach im Schlüsselbund.
2. HamTalk beenden **oder** eine Hotspot-Endung (z. B. `01`) eintragen, dann **Verbinden**.
3. Spiel **Neu starten**. Solange oben rechts „Sender aus“ steht, hörst du alles nur im Dashboard.
4. **Sender scharf** schalten: Ab jetzt gehen die Ausgaben in die Talkgroup.
5. Erkannte Befehle erscheinen im Verlauf; mit **Spielen** bestätigen (oder korrigieren) –
   oder unter „Erkannte Befehle“ auf automatisch stellen.

Empfang auf der Talkgroup braucht eine statische Buchung in SelfCare oder einen ersten eigenen
Durchgang (dann bucht BrandMeister sie dynamisch).

## Aufbau

| Datei | Aufgabe |
|---|---|
| `spielleiter/spiele/` | austauschbare Spiele; `__init__.py` beschreibt die Schnittstelle, `zahlenraten.py` ist die Vorlage |
| `spielleiter/spiele/adventure.py` | Adapter für `../adventure_de` (Original bleibt unverändert) |
| `spielleiter/dmr_netz.py` | Anmeldung und Sprachpakete (Homebrew/MMDVM-Protokoll) |
| `spielleiter/dmr_rahmen.py` | DMR-Sprachbursts bauen und zerlegen |
| `spielleiter/vocoder.py` | AMBE+2-Codec (austauschbar, z. B. gegen einen DVSI-Stick) |
| `spielleiter/sprache.py` | Sprachausgabe (`say`), Erkennung (whisper.cpp), Befehlsfilter |
| `spielleiter/texte.py` | englische Fassung der Meldungen, Funkalphabete |
| `spielleiter/leitung.py` | Ablaufsteuerung und Einstellungen |
| `spielleiter/web.py`, `web/index.html` | Dashboard |

## Eigenes Spiel anschließen

`spielleiter/spiele/zahlenraten.py` kopieren, `NAME`, `start()` und `eingabe()` füllen – es
erscheint danach in der Spielauswahl. Mit `vokabular()` filtert der Spielleiter aus dem
Funkspruch („Hier ist DK1FO, nimm bitte die Lampe, kommen“) den Befehl („nimm lampe“).

Kann ein Spiel mehrere Sprachen, nennt es sie in `SPRACHEN = ('de', 'en')` und nimmt die Sprache
in `erzeuge(ordner, sprache)` entgegen; Anzeigenamen je Sprache stehen in `NAMEN`. Ein Spiel ohne
`SPRACHEN` bleibt einfach deutsch.

## Hinweise

- **Empfang braucht eine statische Talkgroup:** Der Master stellt dem Hotspot eine Talkgroup nur zu,
  wenn sie für ihn fest eingetragen ist (BrandMeister-Dashboard → „Meine Hotspots“ → Hotspot-ID →
  „Edit“ → „Static Talkgroups“). Die „Terminal Affiliations“ in SelfCare gelten nur für die
  Benutzer-ID, nicht für den Hotspot. Nach dem Verbinden steht im Verlauf, ob der Eintrag da ist.
- **„Empfang hören“** (oben rechts) schaltet das Abspielen empfangener Funksprüche ab; die Ansagen
  des Spiels bleiben hörbar.

- Der Software-Vocoder `blip25-vocoder` ist laut Autor nur für Forschung und Interoperabilität
  gedacht (US-Patent 8359197 läuft bis Mai 2028).
- Gesendet wird unter deinem Rufzeichen; die Rufzeichennennung lässt sich im Dashboard einstellen.

## Natürliche Stimmen (Qwen3-TTS)

In der Stimmenauswahl stehen neben den Systemstimmen `Qwen3: erzaehler` und `Qwen3: erzaehlerin`.
Sie kommen aus einem lokalen Sprachmodell, das in der eigenen Umgebung `.venv-tts` läuft
(`spielleiter/tts_dienst.py`, startet von selbst, sobald eine Qwen3-Stimme gewählt ist).

Eigene Stimme: eine 5–10 s lange Aufnahme als `stimmen/<name>.wav` ablegen und den darin
gesprochenen Text als `stimmen/<name>.txt` – nach dem nächsten Start steht sie in der Auswahl.

## Spielpause

Der Knopf „Spielpause“ im Feld „Spiel“ hält die Runde an: Es wird einmal „Spielpause“ angesagt,
danach werden Funksprüche weiter mitgeschrieben, aber nicht als Spielzüge gewertet (so kann die
Runde frei reden). „Weiterspielen“ sagt das Ende der Pause an und wiederholt die letzte Antwort
des Spiels. Eigene Befehle des Spielleiters gehen auch in der Pause.

## Vorschläge

Spiele können mit `vorschlaege()` sinnvolle nächste Befehle liefern. Das Dashboard zeigt sie als
Knöpfe und sagt sie auf Wunsch an („wenn es hakt“, „nach jeder Antwort“ oder nur auf Knopfdruck).

### Der richtige Zug (★)

Kennt ein Spiel seinen Lösungsweg, liefert es mit `loesung()` den nächsten richtigen Befehl und mit
`loesungsetappe()` das Teilziel dazu. Das Dashboard markiert diesen Zug grün mit ★ – nur für den
Spielleiter, angesagt wird er nicht von selbst (abschaltbar mit „Richtigen Zug markieren“).

Beim Höhlen-Abenteuer steckt der Plan in `spielleiter/spiele/adventure_loesung.py`: 28 Etappen vom
Gitter bis zum Finale, die Wege rechnet eine Wegsuche aus dem aktuellen Spielstand – er stimmt also
auch, wenn die Runde vom üblichen Pfad abgekommen ist. Im Test (40 automatische Durchläufe, immer
der markierte Zug) endeten fast alle mit 340 bis 350 von 350 Punkten. Nicht planbar bleibt der
Zufall: Zwerge können treffen, und der Pirat lässt manchmal lange auf sich warten.
