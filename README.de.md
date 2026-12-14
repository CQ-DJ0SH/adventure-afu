# Adventure auf Deutsch – als Funkspiel im Amateurfunk

🇬🇧 [English version](README.md)

Das klassische Höhlen-Abenteuer von Will Crowther und Don Woods (Colossal Cave, 350 Punkte),
auf Deutsch – und als Gemeinschaftsspiel auf dem Funk: Die Mitspieler sprechen ihre Befehle
ins Funkgerät, ein „Funk-Spielleiter“ versteht sie, spielt den Zug und sagt die Antwort des
Spiels wieder auf dem Kanal an. Das geht über **DMR, SvxLink, EchoLink oder ein gewöhnliches
FM-Funkgerät**. Spiel, Ansagen, Spracherkennung und Dashboard lassen sich zwischen **Deutsch
und Englisch** umschalten – auch mitten im Spiel.

![Dashboard des Funk-Spielleiters](docs/dashboard.png)

## Das Spiel

**Adventure** – auch *Colossal Cave Adventure* oder kurz *ADVENT* – gilt als das erste
Textadventure der Computergeschichte und hat dem ganzen Genre seinen Namen gegeben.

- **Will Crowther** schrieb ab 1975 die Urfassung in Fortran für einen PDP-10-Großrechner bei
  BBN. Er war Höhlenforscher; das Höhlensystem im Spiel folgt in weiten Teilen der echten
  Mammoth Cave in Kentucky – Namen wie „Bedquilt“ stammen von dort.
- **Don Woods** stieß 1976/77 in Stanford über das ARPAnet auf das Programm und baute es mit
  Crowthers Einverständnis kräftig aus: mehr Räume und Rätsel, dazu die Fantasy-Elemente –
  Schätze, Zwerge, der Pirat, Zaubersprüche und die Punktewertung.

Gespielt wird ganz ohne Grafik: Das Spiel beschreibt in Worten, wo man steht und was man sieht,
und man antwortet mit kurzen Befehlen aus ein oder zwei Wörtern – einer Richtung („Norden“) oder
einer Handlung („nimm Lampe“, „öffne Gitter“). Ziel ist, die Höhle zu erkunden, ihre Rätsel zu
lösen und alle fünfzehn Schätze ins Brunnenhaus zu bringen. Wer alles schafft, kommt auf
350 Punkte. Berühmt geworden ist vor allem das Zauberwort `XYZZY`.

Über das ARPAnet verbreitete sich das Spiel in kurzer Zeit an den Rechenzentren der USA. Auf ihm
bauen Zork, die Infocom-Spiele und später die Grafik-Adventures wie King’s Quest auf.

Genau dieses Spielprinzip macht es zum Funkspiel tauglich: Es braucht keinen Bildschirm, nur
Zuhören und kurze, klare Ansagen – also das, was man im Funkbetrieb ohnehin tut. In der Runde
spielen alle gemeinsam eine Figur; wer eine Idee hat, funkt den nächsten Befehl.

Die Fassung hier ist die vollständige 350-Punkte-Version mit
deutschen Texten. Die englischen Originalwörter funktionieren weiterhin. Mehr zur Geschichte:
[Wikipedia – Adventure (Computerspiel, 1976)](https://de.wikipedia.org/wiki/Colossal_Cave_Adventure).

## Die zwei Teile

| Ordner | Inhalt |
|---|---|
| [`adventure_de/`](adventure_de/LIESMICH.md) | Das Spiel selbst: deutsche Python-Fassung von Adventure, auch allein im Terminal spielbar |
| [`radio_gamemaster/`](radio_gamemaster/README.de.md) | Spracheingabe und -ausgabe über das Funknetz deiner Wahl, mit Spielleiter-Dashboard im Browser |

## Vier Wege auf den Funk

Der Spielleiter erreicht die Mitspieler auf einem von vier Wegen, umschaltbar im Dashboard:

| Weg | Was es ist |
|---|---|
| **DMR** (BrandMeister) | das Programm meldet sich wie ein Hotspot an und spielt in einer Talkgroup |
| **SvxLink** (SvxReflector) | es meldet sich an einem Reflector des SvxLink-Netzes an und spielt in einer Sprechgruppe |
| **EchoLink** (direkt) | es ist selbst eine EchoLink-Station und verbindet sich mit einem Relais, Link oder einer Konferenz |
| **FM-Funkgerät** ([tmv71-remote](https://github.com/CQ-DJ0SH/tmv71-remote)) | es hört dein eigenes Kenwood TM-V71 mit und drückt dessen Sendetaste |

Beim Umschalten wird getrennt und der Sender ausgeschaltet; das laufende Spiel bleibt. Die
Einzelheiten und die Schritte für jeden Weg stehen im
[README des Spielleiters](radio_gamemaster/README.de.md).

## So läuft ein Funkspruch durch

Das Beispiel ist DMR; die anderen Wege unterscheiden sich nur in den Schritten 1, 2 und 6.

1. **Empfang** – Das Programm meldet sich selbst als Hotspot am BrandMeister-Master an
   (Homebrew/MMDVM-Protokoll) und empfängt die Sprachpakete der Talkgroup.
2. **Decodieren** – Die AMBE+2-Sprache wird per Software-Vocoder (`blip25-vocoder`) zu Ton.
   SvxLink nutzt Opus, EchoLink GSM 06.10, das FM-Funkgerät gewöhnlichen Ton über WebRTC.
3. **Erkennen** – `whisper.cpp` (Modell large-v3-turbo, lokal) schreibt den Funkspruch mit.
4. **Befehl filtern** – Aus „Hier ist DK1FO, nimm die Lampe, kommen“ wird „nimm Lampe“.
5. **Spielen** – Der Befehl geht ins Spiel (automatisch oder nach Bestätigung des Spielleiters).
6. **Ansagen** – Die Antwort wird gesprochen (Qwen3-TTS oder macOS-Stimme), in AMBE+2 codiert
   und als DMR-Durchgang in die Talkgroup gesendet.

Alles läuft lokal auf dem Mac; nur die Sprachpakete gehen ins gewählte Netz.

Wie Qwen3 (Ausgabe), Whisper (Eingabe), der Vocoder (DMR) und die drei anderen Wege im Einzelnen arbeiten, erklärt
[docs/TECHNOLOGY.de.md](docs/TECHNOLOGY.de.md).

## Was das Dashboard kann

- Umschalter Deutsch/Englisch oben rechts: Spieltexte, Vorschläge, Ansagen, Funkalphabet,
  Erkennungssprache, Stimmenliste und das Dashboard selbst wechseln gemeinsam; ein laufendes Spiel
  geht an derselben Stelle in der anderen Sprache weiter
- BrandMeister-Anmeldung; das Hotspot-Passwort liegt nur im macOS-Schlüsselbund
- Wahlweise ein SvxReflector (SvxLink-Netz, EchoLink-Teilnehmer über einen SvxLink-Knoten) – umschaltbar
- Oder EchoLink direkt: Das Programm verbindet sich als EchoLink-Station mit einem Relais, Link oder einer Konferenz
- Oder das eigene FM-Funkgerät: Über [tmv71-remote](https://github.com/CQ-DJ0SH/tmv71-remote) hört das
  Programm ein Kenwood TM-V71 mit und drückt dessen Sendetaste
- Hauptschalter „Sender aus / scharf“ – ohne ihn geht nichts auf den Funk
- Verlauf aller Funksprüche mit erkanntem Text, Befehl und Nachhören
- Erkannte Befehle automatisch spielen, erst bestätigen oder nur anzeigen
- Vorschläge für den nächsten Zug, der richtige Zug laut Lösungsplan ist mit ★ markiert
- Spielstand speichern und laden, Spielpause
- Rufzeichen werden im Funkalphabet gesprochen; auf Wunsch beginnt jede Antwort mit dem Rufzeichen
  dessen, der den Befehl gefunkt hat
- Schnelle Antwort: Die Stimme wird Satz für Satz erzeugt und sofort ausgegeben; schon Gesprochenes
  kommt aus einem Zwischenspeicher
- Helles und dunkles Farbschema
- Empfangsanzeige: was zuletzt vom Master kam und warum es gegebenenfalls verworfen wurde
- Mithören im Browser, empfangene Funksprüche einzeln stummschaltbar; Seitenpanels einklappbar
- Test ohne Funk: Mikrofon oder getippter Probesatz durch die ganze Kette
- Vier Spiele sind dabei: Adventure, das kleine, leichte **Fieldday** (die Klubstation aufbauen und die
  erste Funkverbindung machen – etwa 20 Züge, ein Weg zu scheitern), die **Fuchsjagd** (drei versteckte
  Sender im Wald mit dem Peilempfänger finden, gegen die Uhr) und ein Zahlenraten
- Die Spiellogik ist austauschbar (Vorlage: `gamemaster/games/number_guessing.py`)

## Installieren (macOS, Apple Silicon)

1. Das Archiv aus dem aktuellen [Release](../../releases/latest) laden und entpacken.
2. Falls noch nicht vorhanden, [Homebrew](https://brew.sh) installieren.
3. Im entpackten Ordner den Installer starten – im Terminal:

```bash
zsh install.command
```

Der Installer holt die nötigen Programme (Python 3.13, ffmpeg, whisper.cpp), richtet die
Python-Umgebung ein, lädt das Erkennungsmodell (1,5 GB) und prüft am Ende, ob Vocoder, DMR-Rahmen
und Spiel laufen. Die natürlichen Stimmen (Qwen3) sind eine Rückfrage; ohne sie spricht die
macOS-Stimme. Er lässt sich gefahrlos mehrfach starten – ein abgebrochener Download wird fortgesetzt.

Ein Doppelklick auf `install.command` geht auch; macOS fragt bei einer aus dem Netz geladenen
Datei aber nach und verlangt dann Rechtsklick → „Öffnen“.

Nach der Installation im Dashboard DMR-ID, Rufzeichen und Hotspot-Passwort eintragen und bei
BrandMeister die Talkgroup als statische Talkgroup des Hotspots hinterlegen.

## Starten

Doppelklick auf `radio_gamemaster/start.command` – das Dashboard öffnet sich im Browser
(http://127.0.0.1:8621/). Voreingestellt ist Englisch – nach dem deutschen Installer Deutsch; die
Auswahl oben rechts schaltet um. Beenden mit Ctrl-C oder durch Schließen des Terminal-Fensters.
Einzelheiten, der Ablauf für den Funkabend und das Anschließen eigener Spiele stehen in
[`radio_gamemaster/README.de.md`](radio_gamemaster/README.de.md).

## Stand

- Geprüft: Anmeldung am echten BrandMeister-Master, die Sprachkette (Ausgabe → Vocoder →
  DMR-Rahmen → Erkennung) im Selbsttest, die DMR-Rahmen gegen Referenzdaten, der Lösungsplan in
  40 automatischen Durchläufen (meist 340–350 von 350 Punkten).
- Im Funkbetrieb geprüft (10.12.2026, Testgruppe 4711, Gegenstelle HamTalk): Ein gesprochener
  Befehl kam über die Talkgroup an, wurde erkannt und gespielt; die Antwort ging auf den Funk und
  war auf der Gegenstelle zu hören.
- Englisch: bisher nur am Rechner geprüft – automatische Durchläufe durch das englische Spiel
  (350 von 350 Punkten), Umschalten im laufenden Spiel und gesprochene englische Befehle durch
  Vocoder und Erkennung. Auf dem Funk noch nicht ausprobiert.
- SvxReflector (SvxLink/EchoLink): nur gegen einen nach dem SvxLink-Quelltext nachgebauten
  Reflector geprüft – Anmeldung, falscher Schlüssel, Senden, Empfangen, gesprochene Befehle und
  Antworten durch Opus. An einem echten Reflector und mit EchoLink-Teilnehmern noch nicht
  ausprobiert.
- EchoLink (direkt): nur gegen ein nach dem SvxLink-Quelltext nachgebautes Verzeichnis samt
  Gegenstelle und Proxy geprüft; die GSM-Rahmen zusätzlich mit dem eigenen Dekoder von ffmpeg.
  Im echten EchoLink-Netz (13.12.2026): Anmeldung, Verbindung zum Testserver `*ECHOTEST*` und eine
  Ansage, die als Echo zurückkam und erkannt wurde. Mit einem Relais und über einen Proxy noch
  nicht ausprobiert.
- Funkgerät (tmv71-remote): gegen eine nach dem Quelltext von tmv71-remote nachgebaute
  Fernsteuerung geprüft – Zustand, Sendetaste, Ton in beide Richtungen über WebRTC, gesprochene
  Befehle und Antworten, Abbruch, Verbindungsabriss. Mit dem echten Kenwood TM-V71
  (13.12.2026): Die Verbindung klappt und wurde vom Autor ausprobiert.
- Noch offen: ein Spielabend mit mehreren Teilnehmern in der Talkgroup 2621.

## Hinweise

- Der AMBE+2-Vocoder ist patentbehaftet (US 8,359,197, bis Mai 2028); `blip25-vocoder` ist für
  Forschung und Interoperabilität gedacht.
- Senden darf nur, wer eine Amateurfunkzulassung hat; die Rufzeichennennung ist eingebaut.
- Die beiden Qwen3-Stimmen sind aus deutschen Hörproben geklont. Englisch sprechen sie, aber mit
  eigener Färbung; für eine englische Stimme eine eigene Aufnahme nach `radio_gamemaster/voices/`
  legen oder eine macOS-Stimme wählen.
- Einstellungen, Spielstände, Modelle und das Passwort sind in diesem Repository nicht enthalten.
