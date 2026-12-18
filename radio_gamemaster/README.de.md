# Funk-Spielleiter

🇬🇧 [English version](README.md)

Textspiele per Sprache im Amateurfunk spielen. Das Programm spricht die Spielausgabe, erkennt
die Befehle der Mitspieler und erreicht sie auf einem von vier Wegen, umschaltbar unter
**Funknetz**: DMR (es meldet sich selbst wie ein Hotspot bei BrandMeister an, ohne HamTalk,
Sprache in AMBE+2), ein SvxReflector, EchoLink direkt oder das eigene FM-Funkgerät über
tmv71-remote. Die Abschnitte unten beschreiben jeden Weg.

## Starten

Doppelklick auf `start.command` (oder `.venv/bin/python start.py`). Das Dashboard öffnet sich
unter http://127.0.0.1:8621/ und ist nur auf diesem Mac erreichbar.

Das Terminal-Fenster zeigt eine Übersicht (Funknetz, Rufzeichen, Spiel, ob der Sender scharf
ist) und danach eine laufende Mitschrift: Meldungen, empfangene Funksprüche und was der
Spielleiter sagt. Beenden mit Ctrl-C oder durch Schließen des Fensters – beides beendet auch
den Erkennungs- und den Sprachdienst. Wird das Programm einmal hart abgewürgt, räumt ein
kleiner Wächter-Prozess die beiden eine Sekunde später ab.

Das Dashboard hat zwei Ansichten, umschaltbar mit dem Knopf neben dem Titel; die Wahl bleibt gemerkt.
**Betrieb** ist für den Funkabend: Kanal und Verlauf groß, daneben Spiel starten und pausieren,
Vorschläge, Befehl und Ansage, Sendeliste. **Einstellungen** enthält Funknetz und Zugangsdaten,
Spielablauf, Spielstände, Sprachausgabe und den Test ohne Funk, jeweils als einklappbare Karte.

## Sprache

Die Auswahl **Deutsch / English** oben rechts im Dashboard stellt alles gemeinsam um: Spieltexte und
Vorschläge (Adventure nimmt auf Englisch seine Originaltexte), die Ansagen des Spielleiters,
Rufzeichennennung und Schlusswort (solange sie nicht selbst geschrieben sind), das Funkalphabet,
die Sprache der Erkennung, die Liste der macOS-Stimmen und das Dashboard. Ein laufendes Spiel geht
an derselben Stelle in der anderen Sprache weiter; die zuletzt gewählte Stimme wird je Sprache
gemerkt. Gespeichert wird die Wahl als `sprache` (`de` oder `en`) in `settings.json`.

## SvxLink / EchoLink statt DMR

Unter **Funknetz** schaltet das Dashboard zwischen **BrandMeister (DMR)**,
**SvxReflector (SvxLink/EchoLink)** und **EchoLink (direkt)** um. Das Spiel läuft jeweils über ein Netz; beim Umschalten
wird getrennt und der Sender ausgeschaltet, das laufende Spiel bleibt, wie es ist.

Mit SvxReflector meldet sich das Programm wie ein eigener SvxLink-Knoten an einem Reflector an
und hört und spricht in einer Sprechgruppe. EchoLink-Teilnehmer spielen über einen beliebigen
SvxLink-Knoten mit EchoLink-Modul mit, der in derselben Sprechgruppe hängt.

1. Beim Betreiber des Reflectors einen Anmeldenamen (oft das Rufzeichen mit Zusatz) und einen
   Schlüssel besorgen.
2. Reflector, Port (meist 5300), Sprechgruppe und – falls er vom Rufzeichen abweicht – den
   Anmeldenamen eintragen.
3. Den Schlüssel eingeben und **Sichern** drücken – er liegt nur im Schlüsselbund des Macs.
4. **Verbinden**, dann wie gewohnt den Sender scharf schalten.

Gut zu wissen:

- Der Reflector sagt nur, welcher *Knoten* spricht. Im Verlauf und in den Antworten steht darum
  das Rufzeichen des Knotens, nicht das des einzelnen EchoLink- oder Funkteilnehmers dahinter.
- Der Ton läuft über Opus (braucht `brew install opus`; das Installationsprogramm erledigt das).
  Gesendet wird breitbandiger als bei DMR: 16 kHz Abtastrate, Sprache bis 7 kHz. Was ein Hörer
  davon hat, hängt von seinem Knoten ab – ein FM-Relais dahinter schneidet bei etwa 3 kHz ab.
- **FM-Funknetz** steht als eigener Eintrag in der Netzauswahl. Es ist derselbe Weg mit eigenen
  Einstellungen; Reflector (`reflector-network.eu`) und Port (5308) sind als Beispiel voreingestellt
  und lassen sich ändern. So kann man zwischen zwei Reflectoren wechseln, ohne umzutragen. Bitte
  die Regeln des Netzes beachten und vor einem Spiel den Betreiber fragen.
- Das Programm spricht das Reflector-Protokoll Version 2 (Anmeldung mit Schlüssel). Aktuelle
  Reflectoren nehmen das weiterhin an; ein Reflector, der auf Zertifikaten besteht (nur
  Version 3), geht nicht.

## EchoLink direkt

Mit **EchoLink (direkt)** ist das Programm selbst eine EchoLink-Station: Es meldet sich mit deinem
Rufzeichen am EchoLink-Verzeichnis an und verbindet sich mit einer Gegenstelle – einem Relais
(`…-R`), einem Link (`…-L`), einer Konferenz (`*NAME*`) oder einer Einzelstation.

1. Dein Rufzeichen muss bei EchoLink freigeschaltet sein (echolink.org → Validation).
2. Die Gegenstelle als Rufzeichen (z. B. `DB0XYZ-R`) oder Knotennummer eintragen.
3. Das EchoLink-Passwort eingeben und **Sichern** drücken – es liegt nur im Schlüsselbund des Macs.
4. **Verbinden**, dann wie gewohnt den Sender scharf schalten.

Gut zu wissen:

- Ist die Gegenstelle ein Relais oder Link, geht alles, was der Spielleiter sagt, dort auf die
  Frequenz. Vorher den Relaisbetreiber fragen; ein sprechendes Spiel auf einem Relais ist nicht
  jedermanns Sache.
- Die Gegenstelle schickt ihre Pakete an die UDP-Ports 5198 und 5199 deines Internetanschlusses.
  Viele Router lassen die Antworten von selbst durch; erscheint „antwortet nicht“, diese beiden
  Ports auf den Mac weiterleiten oder einen EchoLink-Proxy eintragen (Rechnername, Passwort –
  öffentliche Proxys nehmen `PUBLIC`). Hinter einer geteilten Adresse (DS-Lite, Mobilfunk) geht
  nur ein Proxy.
- Die EchoLink-App darf nicht gleichzeitig mit demselben Rufzeichen angemeldet sein.
- EchoLink sagt nicht, wer hinter einem Relais spricht: Im Verlauf steht das Rufzeichen der
  Gegenstelle, und Antworten werden nicht an ein Rufzeichen gerichtet.
- Die eigenen Ansagen eines Relais kommen an wie jede andere Stimme. Im Modus „automatisch
  spielen“ antwortet der Spielleiter darauf womöglich mit „Das habe ich nicht verstanden“ – an
  einem Relais ist „erst nach meiner Bestätigung spielen“ die sicherere Wahl.
- Beendet die Gegenstelle die Verbindung, verbindet sich das Programm nicht von selbst neu.
- Der Ton läuft über GSM 06.10 (braucht `brew install libgsm`; das Installationsprogramm
  erledigt das).

## Ablauf am Montag

1. Hotspot-Passwort (BrandMeister SelfCare) eintragen und **Sichern** – es liegt danach im Schlüsselbund.
2. HamTalk beenden **oder** eine Hotspot-Endung (z. B. `01`) eintragen, dann **Verbinden**.
3. Spiel **Neu starten**. Solange oben rechts „Sender aus“ steht, hörst du alles nur im Dashboard.
4. **Sender scharf** schalten: Ab jetzt gehen die Ausgaben in die Talkgroup.
5. Erkannte Befehle erscheinen im Verlauf; mit **Spielen** bestätigen (oder korrigieren) –
   oder unter „Erkannte Befehle“ auf automatisch stellen.

Empfang auf der Talkgroup braucht eine statische Buchung in SelfCare oder einen ersten eigenen
Durchgang (dann bucht BrandMeister sie dynamisch).

## Das eigene Funkgerät (tmv71-remote)

Mit **Funkgerät (tmv71-remote)** läuft das Spiel auf einer gewöhnlichen FM-Frequenz über dein
eigenes Funkgerät. [tmv71-remote](https://github.com/CQ-DJ0SH/tmv71-remote) ist eine
Browser-Fernsteuerung für das Kenwood TM-V71 an einem Raspberry Pi; der Spielleiter verhält sich
wie ein weiteres Browserfenster davon: Er hört den Empfänger über WebRTC mit und drückt zum
Sprechen die Sendetaste.

1. Frequenz, Ablage, Subton und Leistung in tmv71-remote einstellen und dort das Sendeband wählen.
2. Im Dashboard die Adresse der Fernsteuerung eintragen, z. B. `192.168.1.50:8443`
   (wie im Browser, ohne `https://`).
3. **Verbinden**, dann wie gewohnt den Sender scharf schalten. Ein Passwort gibt es nicht:
   tmv71-remote hat keine Anmeldung und gehört nur ins Heimnetz.

Gut zu wissen:

- Ein FM-Gerät weiß nicht, wer spricht. Im Verlauf steht `FUNK` als Absender, und Antworten
  werden nicht an ein Rufzeichen gerichtet. Die Mitspieler nennen ihr Rufzeichen selbst.
- Ein Durchgang beginnt, sobald der Empfangston lauter ist als die **Ansprechschwelle**, und
  endet nach 0,9 s Stille. Die Statuszeile zeigt den Pegel gerade: Bei geschlossener
  Rauschsperre sollte er nahe 0 liegen. Kommt der Ton deines Geräts ohne Rauschsperre, in
  tmv71-remote die Software-Rauschsperre einschalten – sonst gilt Rauschen als ein endloser
  Durchgang.
- **Vorlauf** ist die Pause zwischen Sendetaste und erstem Wort (Vorgabe 0,5 s); höher stellen,
  wenn ein Relais den Anfang abschneidet.
- Erst hören, dann senden: Der Spielleiter wartet, solange die Rauschsperre offen ist oder
  jemand am Gerät selbst sendet.
- Die Sendetaste ist nur für die Dauer eines Durchgangs gedrückt. Fällt das Programm oder das
  Netz währenddessen aus, lässt tmv71-remote sie nach vier Sekunden von selbst los.
- Auf einem Relais kommen Roger-Piep und Ansagen an wie jeder andere Ton; dort ist „erst nach
  meiner Bestätigung spielen“ die sicherere Wahl. Vor einem sprechenden Spiel auf einem Relais
  den Betreiber fragen.
- Unter macOS braucht das Terminal, das das Programm startet, die Erlaubnis „Lokales Netzwerk“
  (Systemeinstellungen → Datenschutz & Sicherheit), sonst ist der Pi „nicht erreichbar“.
- Du bist der Lizenzinhaber: Als unbeaufsichtigte automatische Station ist das nicht gedacht.
  Bleib am Dashboard, solange der Sender scharf ist.

## Aufbau

| Datei | Aufgabe |
|---|---|
| `gamemaster/games/` | austauschbare Spiele; `__init__.py` beschreibt die Schnittstelle, `number_guessing.py` ist die Vorlage |
| `gamemaster/games/adventure.py` | Adapter für `../adventure_de` (Original bleibt unverändert) |
| `gamemaster/games/field_day.py` | Fieldday – ein eigenes kleines Adventure, leicht, deutsch und englisch |
| `gamemaster/games/fox_hunt.py` | Fuchsjagd – versteckte Sender anpeilen, leicht, deutsch und englisch |
| `gamemaster/dmr_network.py` | Anmeldung und Sprachpakete (Homebrew/MMDVM-Protokoll) |
| `gamemaster/svx_network.py` | Anmeldung am SvxReflector und Opus-Sprachpakete (SvxLink/EchoLink) |
| `gamemaster/echolink_network.py` | EchoLink-Station: Anmeldung am Verzeichnis, Verbindung, GSM-Sprachpakete, Proxy |
| `gamemaster/radio_network.py` | das eigene Funkgerät über tmv71-remote: Ton über WebRTC, Sendetaste, Zustand |
| `gamemaster/dmr_frames.py` | DMR-Sprachbursts bauen und zerlegen |
| `gamemaster/vocoder.py` | AMBE+2-Codec (austauschbar, z. B. gegen einen DVSI-Stick) |
| `gamemaster/speech.py` | Sprachausgabe (`say`), Erkennung (whisper.cpp), Befehlsfilter |
| `gamemaster/i18n.py` | englische Fassung der Meldungen, Funkalphabete |
| `gamemaster/controller.py` | Ablaufsteuerung und Einstellungen |
| `gamemaster/web.py`, `web/index.html` | Dashboard |

## Eigenes Spiel anschließen

`gamemaster/games/number_guessing.py` kopieren, `NAME`, `start()` und `eingabe()` füllen – es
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
- **„Live-Empfang“** (oben rechts, wirkt nur mit „Ton im Browser“) schaltet das Abspielen empfangener Funksprüche ab; die Ansagen
  des Spiels bleiben hörbar.

- Der Software-Vocoder `blip25-vocoder` ist laut Autor nur für Forschung und Interoperabilität
  gedacht (US-Patent 8359197 läuft bis Mai 2028).
- Gesendet wird unter deinem Rufzeichen; die Rufzeichennennung lässt sich im Dashboard einstellen.

## Natürliche Stimmen (Qwen3-TTS)

In der Stimmenauswahl stehen neben den Systemstimmen `Qwen3: narrator` und `Qwen3: narrator_female`.
Sie kommen aus einem lokalen Sprachmodell, das in der eigenen Umgebung `.venv-tts` läuft
(`gamemaster/tts_service.py`, startet von selbst, sobald eine Qwen3-Stimme gewählt ist).

Woher die Stimmen kommen: Die beiden Referenzaufnahmen `voices/narrator.wav` und
`voices/narrator_female.wav` sind künstlich erzeugt, mit dem Modell Qwen3-TTS VoiceDesign aus einer
Textbeschreibung der Stimme – es sind keine Aufnahmen echter Sprecher. Der darin gesprochene Satz
steht in `voices/reference_text.txt`. Im Betrieb klont das Qwen3-Basismodell aus Aufnahme und Text
die Stimme für jede Ansage. Weil die Vorlagen deutsch sind, sprechen die Stimmen Englisch mit Akzent.

Eigene Stimme: eine 5–10 s lange Aufnahme als `voices/<name>.wav` ablegen und den darin
gesprochenen Text als `voices/<name>.txt` – nach dem nächsten Start steht sie in der Auswahl.

## Fieldday – das kleine Adventure

Fieldday-Morgen auf dem Hügel, und die Klubstation ist nicht aufgebaut: Die Hütte ist abgeschlossen,
Batterie, Antennenkabel und Mikrofon fehlen. Die Runde sucht die Teile zusammen, schließt oben am
Mast die Antenne an und macht die erste Funkverbindung des Tages. Sechs Orte, sechs Gegenstände,
etwa 20 Züge, 100 Punkte, und das Spiel gibt einen Hinweis, sobald etwas fehlt. Es gibt genau einen
Weg zu verlieren: Wer bei eingeschaltetem Funkgerät CQ ruft, bevor das Antennenkabel angeschlossen
ist, dem brennt die Endstufe durch – ein Ersatzgerät gibt es nicht, der Fieldday ist vorbei. Das
Gerät warnt davor, sobald es eingeschaltet ist, und die Vorschläge bieten diesen Ruf nie an.
Vorschläge und der ★-Zug werden aus der aktuellen Lage berechnet. Gut zum Aufwärmen vor der
großen Höhle.

## Fuchsjagd – das Peilspiel

In einem Wald aus vier mal vier Orten sind drei kleine Sender versteckt, die „Füchse“. Die Runde
hat einen Peilempfänger: **peile** sagt, aus welcher Richtung der nächste Fuchs sendet und wie
stark (S 2 weit weg, S 9 genau hier), **suche** sucht an Ort und Stelle nach dem Sender. Die Füchse
werden nacheinander gefunden; danach führt die Zielbake zurück zum Start. Alles kostet Zeit – vier
Minuten je Schritt, eine je Peilung, drei je Suche –, und nach zwei Stunden ist Zielschluss: Das
ist der einzige Weg zu verlieren. Die Verstecke werden bei jedem Spiel neu ausgelost, aber immer
so, dass die Zeit gut reicht (der direkte Weg braucht höchstens 80 Minuten). Etwa 15 Züge,
100 Punkte. Befehle: Norden, Süden, Osten, Westen, peile, suche, Karte, Zeit.

## Spaßmodus und neues Spiel

Der Schalter **Spaßmodus** (Einstellungen, Karte „Spielablauf“) gilt für Fieldday und Fuchsjagd und wirkt sofort,
auch im laufenden Spiel. Dann passieren kleine Pannen – jede nur einmal: Die Heckklappe klemmt,
die Kabelrolle trifft den einzigen Blecheimer, am Bach gibt es einen nassen Schuh. Dazu kommen
Nebensachen ohne Nutzen: Im Fieldday lässt sich die Geranie im Blumentopf gießen (**gieße Blume**,
es gibt allerdings nur Kaffee) und die Krähe auf dem Mast ansehen; in der Fuchsjagd kann man
**raste**, **trinke** und **rufe** sagen. Punkte, Zeit und Lösungsweg bleiben dabei gleich.

Ist ein Spiel zu Ende, bietet der Spielleiter in jedem Spiel ein neues an: „Sagt neues Spiel, um
noch einmal zu spielen.“ Wer **neues Spiel** oder **noch einmal** funkt, startet dasselbe Spiel
von vorn; im Dashboard steht dafür ein Knopf bei den Vorschlägen.

## Gespräch oder Spielbefehl

Auf dem Kanal wird nicht nur gespielt. Der Schalter **Gespräche unter Teilnehmern erkennen**
(Einstellungen, Karte „Spielablauf“, eingeschaltet) sorgt dafür, dass solche Durchgänge weder als Zug gewertet noch
mit „Das habe ich nicht verstanden“ beantwortet werden. Als Gespräch gilt ein Funkspruch, wenn er

- an eine andere Station gerichtet ist („DL1ABC von DK1FO, …“) und mehr als ein bloßer Befehl folgt,
- eine Frage in die Runde oder Plauderei enthält („was meinst du“, „sollen wir“, „ich glaube“,
  „danke für den Rapport“, „bis später“),
- lang ist und kaum Wörter enthält, die das Spiel kennt.

Im Zweifel bleibt es ein Befehl. Im Verlauf steht dann „Gespräch – nicht gewertet“; der Befehl,
den das Programm darin gefunden hätte, lässt sich dort von Hand spielen. Wer sicher gehen will,
beginnt mit „Spielleiter, …“ oder „Befehl …“ – das zählt immer als Spielzug. Die Erkennung
arbeitet mit festen Regeln auf dem erkannten Text, nicht mit einem Sprachmodell.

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

Beim Höhlen-Abenteuer steckt der Plan in `gamemaster/games/adventure_solver.py`: 28 Etappen vom
Gitter bis zum Finale, die Wege rechnet eine Wegsuche aus dem aktuellen Spielstand – er stimmt also
auch, wenn die Runde vom üblichen Pfad abgekommen ist. Im Test (40 automatische Durchläufe, immer
der markierte Zug) endeten fast alle mit 340 bis 350 von 350 Punkten. Nicht planbar bleibt der
Zufall: Zwerge können treffen, und der Pirat lässt manchmal lange auf sich warten.
