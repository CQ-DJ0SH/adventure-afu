# Die Technik: Sprache rein, Sprache raus, dazwischen DMR

🇬🇧 [English version](TECHNOLOGY.md)

Der Funk-Spielleiter verbindet drei Bausteine, die alle lokal auf dem Mac laufen:

| Richtung | Baustein | Aufgabe |
|---|---|---|
| Eingabe | **Whisper** (whisper.cpp) | Funkspruch → Text |
| Ausgabe | **Qwen3-TTS** (über MLX) | Text → Sprache |
| Funk | **AMBE+2-Vocoder** (blip25-vocoder) | Sprache ↔ DMR-Sprachrahmen |

Nur die fertigen DMR-Pakete verlassen den Rechner – sie gehen per UDP zum BrandMeister-Master.

```mermaid
flowchart LR
    subgraph Funk
        M[BrandMeister-Master]
    end
    subgraph Mac
        N[DMR-Netz<br>dmr_network.py] -->|AMBE+2-Rahmen| VD[Vocoder<br>dekodieren]
        VD -->|Ton 8 kHz| W[Whisper]
        W -->|Text| F[Befehlsfilter]
        F -->|„nimm Lampe“| S[Spiel]
        S -->|Antworttext| Q[Qwen3-TTS]
        Q -->|Ton 24 kHz| A[Aufbereitung<br>ffmpeg → 8 kHz]
        A --> VE[Vocoder<br>kodieren]
        VE -->|AMBE+2-Rahmen| R[DMR-Rahmen<br>dmr_frames.py]
        R --> N
    end
    M <-->|UDP 62031| N
```

## 1. Der Vocoder: Sprache für DMR

DMR überträgt Sprache nicht als Tonsignal, sondern als stark komprimierten Datenstrom. Der Codec
heißt **AMBE+2** und kommt mit **2450 bit/s** für die Sprache aus (zum Vergleich: Telefon-ISDN
braucht 64 000 bit/s). Dazu kommen 1150 bit/s Fehlerschutz, zusammen 3600 bit/s.

- **Rahmen:** Der Codec zerlegt die Sprache in Stücke von 20 ms (160 Abtastwerte bei 8 kHz). Jedes
  Stück wird zu 49 Bit: Grundton, Lautstärke und die Form des Spektrums – kein Abbild der
  Wellenform, sondern eine Beschreibung, wie die Stimme gerade klingt.
- **Fehlerschutz:** Für die Funkstrecke werden aus den 49 Bit 72 Bit (Golay-Codes und
  Verwürfelung), damit einzelne Bitfehler den Rahmen nicht zerstören.
- **Bibliothek:** [`blip25-vocoder`](https://pypi.org/project/blip25-vocoder/) rechnet beide
  Richtungen in Software (`Rate.HALF_RATE_2450X2450`). Früher brauchte man dafür einen
  Hardware-Chip von DVSI (z. B. im ThumbDV-Stick). Die Klasse in `gamemaster/vocoder.py` ist
  bewusst klein gehalten, damit sich ein solcher Stick stattdessen anschließen ließe.
- **Patent:** AMBE+2 ist patentbehaftet (US 8,359,197, läuft bis Mai 2028); die Bibliothek ist
  laut Autor für Forschung und Interoperabilität gedacht.

**Grenzen:** Der Codec ist auf menschliche Sprache zwischen etwa 200 und 3400 Hz zugeschnitten.
Alles außerhalb kostet nur Qualität. Deshalb wird die Sprachausgabe vor dem Kodieren aufbereitet
(siehe Abschnitt 3).

### Vom Sprachrahmen zum DMR-Paket

Die Sprachrahmen allein sind noch kein DMR. `gamemaster/dmr_frames.py` baut daraus Durchgänge:

1. **Kopf** (Voice LC Header): wer sendet an welche Talkgroup, geschützt mit BPTC(196,96) und
   Reed-Solomon.
2. **Sprachbursts A bis F**, immer wieder im Kreis: je drei Sprachrahmen (60 ms Sprache) in einem
   Burst von 33 Byte. Burst A trägt das Synchronwort, B bis E tragen die Absenderangabe noch einmal
   in kleinen Häppchen („Embedded LC“), damit ein Empfänger auch mitten im Durchgang einsteigen kann.
3. **Abschluss** (Terminator), damit die Gegenseite das Ende sauber erkennt.

Gesendet wird im Takt der Sprache: alle 60 ms ein Paket, so wie es ein echtes Funkgerät täte. Die Bursts wurden Bit für Bit gegen Referenzdaten aus HBlink geprüft.

### Anmeldung am Master

`gamemaster/dmr_network.py` spricht das Homebrew-/MMDVM-Protokoll, mit dem sich auch ein Pi-Star-Hotspot
anmeldet (UDP-Port 62031):

| Schritt | Paket | Inhalt |
|---|---|---|
| 1 | `RPTL` | Hotspot-ID; der Master antwortet mit einer Zufallszahl |
| 2 | `RPTK` | SHA-256 aus Zufallszahl + Hotspot-Passwort (das Passwort selbst geht nie über die Leitung) |
| 3 | `RPTC` | Stationsdaten: Rufzeichen, Frequenz, Farbcode, Software-Kennung |
| laufend | `RPTPING` | alle 5 Sekunden, der Master antwortet mit `MSTPONG` |
| Sprache | `DMRD` | je ein Burst mit Absender, Ziel und Stream-Nummer |

Zwei Dinge, die nirgends groß stehen und Zeit gekostet haben:

- BrandMeister nimmt die Stationsdaten nur an, wenn die Software-Kennung eine ihm bekannte ist –
  mit eigenem Programmnamen kommt eine Ablehnung.
- Eine Talkgroup wird einem Hotspot nur zugestellt, wenn sie für ihn als statische Talkgroup
  eingetragen ist (oder nachdem er selbst darin gesendet hat).

### Der andere Weg hinaus: SvxReflector statt DMR

Auf **SvxReflector** umgeschaltet, braucht das Programm weder Vocoder noch DMR-Rahmen.
`gamemaster/svx_network.py` meldet sich an einem Reflector des SvxLink-Netzes wie ein eigener
Knoten an (Reflector-Protokoll Version 2):

1. TCP: `MsgProtoVer` → der Reflector antwortet mit einer zufälligen Aufgabe (Challenge)
2. `MsgAuthResponse` – Rufzeichen und HMAC-SHA1 der Aufgabe mit dem Schlüssel
3. `MsgAuthOk`, `MsgServerInfo` (Client-Kennung, Knoten, Codecs) → `MsgNodeInfo`, `MsgSelectTG`
4. UDP am selben Port: je Paket ein **Opus**-Rahmen von 20 ms; `MsgUdpFlushSamples` beendet
   einen Durchgang

Wer spricht, kommt über TCP (`MsgTalkerStart`/`MsgTalkerStop`) und nennt den *Knoten*.
Opus-Pakete hängen nicht von der Abtastrate ab: Das Programm sendet wie SvxLink selbst mit
16 kHz (Sprache bis 7 kHz) und dekodiert den Empfang direkt nach 8 kHz, mehr braucht die
Erkennung nicht – umgerechnet werden muss nichts. EchoLink-Teilnehmer spielen über
einen SvxLink-Knoten mit EchoLink-Modul in derselben Sprechgruppe mit.

### Und ein dritter: EchoLink direkt

`gamemaster/echolink_network.py` macht das Programm zur EchoLink-Station:

1. **Verzeichnis** (TCP 5200): je Anfrage eine kurze Verbindung. `l` + Rufzeichen + Passwort +
   Status (`ONLINE`, `BUSY`, `OFF`) trägt die Station ein; `s` liefert die Stationsliste mit
   Rufzeichen, Knotennummer und IP-Adresse aller Angemeldeten.
2. **Verbindungsaufbau** (UDP 5199): RTCP-Pakete mit einem SDES-Block (Rufzeichen und Name) gehen
   an die Gegenstelle, bis sie mit ihrem eigenen antwortet; danach alle 10 s als Lebenszeichen.
   Ein RTCP-BYE trennt.
3. **Sprache** (UDP 5198): ein 12-Byte-Kopf (`C0 03`, Folgenummer) und vier **GSM-06.10**-Rahmen
   zu 33 Byte – 80 ms je Paket. Ein Ende des Durchgangs wird nicht gemeldet; die Pakete hören
   einfach auf, und eine halbe Sekunde Stille beendet den Durchgang.

Die Gegenstelle antwortet immer an die Ports 5198/5199 der Adresse, die im Verzeichnis steht.
Wo ein Router das nicht durchlässt, übernimmt ein **EchoLink-Proxy**: eine TCP-Verbindung, die
Verzeichnisanfragen, Steuer- und Sprachpakete in kleinen gerahmten Blöcken trägt.

### Und ein vierter: das eigene Funkgerät

`gamemaster/radio_network.py` benutzt [tmv71-remote](https://github.com/CQ-DJ0SH/tmv71-remote),
eine Browser-Fernsteuerung für das Kenwood TM-V71 an einem Raspberry Pi, so wie ein
Browserfenster es tut:

1. **Ton** über WebRTC: `POST /api/webrtc/offer` tauscht Angebot und Antwort (ohne Trickle-ICE);
   Opus läuft in beide Richtungen. Die Bibliothek ist `aiortc`; das Programm gibt ihr 16-kHz-PCM
   in 20-ms-Stücken (Sprache bis 7 kHz) und rechnet den Empfang auf 8 kHz um.
2. **Sendetaste**: `POST /api/ptt` mit `transmit` und einer Kennung des Fensters. tmv71-remote
   lässt nur den Ton des Fensters durch, das die Taste gedrückt hat, und nur solange sie
   gedrückt ist.
3. **Zustand**: Der WebSocket `/ws` schickt bei jeder Änderung den ganzen Gerätezustand –
   Frequenzen, Rauschsperre, Sendezustand. Er muss offen bleiben: Ohne Teilnehmer dort lässt
   tmv71-remote eine gedrückte Sendetaste nach vier Sekunden los.

FM kennt keine Sprecherkennung und kein Zeichen für das Ende eines Durchgangs. Ein Durchgang
beginnt nach drei 20-ms-Rahmen über der Ansprechschwelle und endet nach 0,9 s darunter; 0,2 s
vor dem Ansprechen bleiben erhalten, damit die erste Silbe nicht fehlt. Während das Programm
sendet und 0,6 s danach gilt nichts als Empfang. Das Loslassen der Sendetaste wird viermal
versucht.

## 2. Whisper: die Spracheingabe

Aus dem dekodierten Funkspruch macht [whisper.cpp](https://github.com/ggerganov/whisper.cpp)
Text – die lokale C++-Fassung von OpenAIs Whisper.

- **Modell:** `large-v3-turbo`. Es ist deutlich schneller als das volle large-Modell und kommt mit
  dem schmalbandigen, vom Vocoder gefärbten Ton gut zurecht. Im Selbsttest brauchte es 0,2 bis
  0,7 Sekunden je Funkspruch.
- **Dauerläufer:** Das Programm startet `whisper-server` einmal und lässt das Modell geladen. Jeder
  Funkspruch geht als WAV per HTTP an den lokalen Server; das spart rund zwei Sekunden Ladezeit je
  Durchgang.
- **Feste Sprache:** Die im Dashboard gewählte Sprache (Deutsch oder Englisch) geht mit jeder
  Anfrage mit, die Temperatur steht auf 0 – Whisper soll
  mitschreiben, nicht raten oder übersetzen.
- **Spielvokabular als Hinweis:** Mit jedem Funkspruch bekommt Whisper die Wörter des laufenden
  Spiels als Starthilfe. So wird aus einem undeutlichen „Gitta“ eher „Gitter“ und „Xyzzy“ bleibt
  erkennbar.

### Vom Text zum Befehl

Funksprüche sind keine Spielbefehle: „Hier ist DK1FO, ich würde sagen, nimm mal die Lampe, kommen.“
Der Filter in `gamemaster/speech.py` macht daraus „nimm Lampe“:

- Es bleiben nur Wörter, die das Spiel kennt; Rufzeichen, Funkfloskeln und Füllwörter fallen weg.
- Leicht verhörte Wörter ab vier Buchstaben werden dem ähnlichsten Spielwort zugeordnet
  (Ähnlichkeit mindestens 85 %).
- Korrigiert sich jemand („nehme … nimm Lampe“), zählt das letzte Verb.
- Einzelne Ziffern aus Rufzeichen oder ein beiläufiges „ja“ im Gespräch lösen keinen Zug aus.

Welche Wörter zählen, liefert das jeweilige Spiel – der Filter selbst weiß nichts vom Abenteuer.

### Zwei Sprachen, ein Spielstand

Das Spiel `adventure_de` bringt die deutsche Übersetzung und die englischen Originaltexte mit. Der
Adapter `gamemaster/games/adventure.py` startet es in der gewählten Sprache. Weil der Spielstand
nicht an der Sprache hängt, lädt das Umschalten das laufende Spiel in der anderen Sprache neu.
Lösungsweg und Vorschläge werden auf Deutsch berechnet und über die Bedeutung der Wörter im
Vokabular des Spiels nach außen übersetzt. Die Qwen3-Stimmen bekommen die Sprache als Vorgabe mit;
ihre Hörproben sind deutsch, Englisch sprechen sie deshalb mit eigener Färbung.

## 3. Qwen3-TTS: die Sprachausgabe

Die Antworten des Spiels spricht [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS), ein
Sprachmodell von Alibaba, das auf Apple-Chips über
[MLX](https://github.com/ml-explore/mlx) und `mlx-audio` läuft.

- **Modell:** `Qwen3-TTS-12Hz-1.7B-Base` in 8-Bit-Fassung (1,7 Milliarden Parameter). Auf dem
  Testrechner erzeugt es Sprache etwa dreimal schneller, als sie abgespielt wird.
- **Feste Stimme durch Klonen:** Das Modell bekommt zu jedem Satz eine kurze Hörprobe samt Text
  mit und spricht in dieser Stimme weiter. Die beiden Proben in `radio_gamemaster/voices/`
  („narrator“, „narrator_female“) wurden einmalig mit der VoiceDesign-Variante des Modells aus einer
  Beschreibung erzeugt. Eine eigene Stimme lässt sich als WAV mit passender Textdatei dazulegen.
- **Satz für Satz:** Lange Raumbeschreibungen werden satzweise erzeugt und in Durchgänge von
  höchstens 40 Sekunden geteilt – so bleibt der Kanal zwischendurch frei.
- **Eigener Dienst:** Das Modell läuft als kleiner HTTP-Dienst in einer eigenen Python-Umgebung
  (`gamemaster/tts_service.py`, Port 8179), damit seine vielen Abhängigkeiten das Hauptprogramm
  nicht belasten. Solange es noch lädt oder falls es fehlt, springt die macOS-Stimme (`say`) ein.

### Aufbereitung für den Vocoder

Qwen3 liefert Studioklang mit 24 kHz – viel mehr, als durch DMR passt. Vor dem Kodieren läuft der
Ton deshalb durch `ffmpeg`:

| Schritt | Zweck |
|---|---|
| Hochpass 200 Hz | Brummen und Tiefbass entfernen, die der Codec nicht abbilden kann |
| Tiefpass 3400 Hz | Telefonbandbreite – darüber überträgt DMR nichts |
| Dynamik angleichen | leise und laute Stellen annähern, damit nichts im Codec untergeht |
| Abtastrate 8 kHz | das Format, das der Vocoder erwartet (DMR, und GSM bei EchoLink); SvxLink und das FM-Funkgerät bekommen 16 kHz |

Die Probe aufs Exempel: Testsätze wurden gesprochen, durch den Vocoder und zurück geschickt und
dann von Whisper mitgeschrieben – sie kamen wortgenau wieder heraus.

## Stand der Prüfung

| Was | Stand |
|---|---|
| Vocoder gegen echte DMR-Rahmen (Stille-Rahmen, Hin- und Rückweg) | geprüft |
| DMR-Bursts gegen HBlink-Referenz | bitgenau |
| Anmeldung am echten BrandMeister-Master | geprüft |
| SvxReflector: Anmeldung, Opus-Sprache in beide Richtungen | nur gegen einen nachgebauten Reflector geprüft, nicht an einem echten |
| EchoLink direkt: Verzeichnis, Verbindung, GSM-Sprache in beide Richtungen, Proxy | gegen Nachbauten geprüft; GSM-Rahmen mit ffmpeg gegengeprüft; Echo über `*ECHOTEST*` im echten Netz am 13.12.2026; Relais und Proxy noch offen |
| Funkgerät über tmv71-remote: Zustand, Sendetaste, WebRTC-Ton in beide Richtungen | gegen eine nachgebaute Fernsteuerung geprüft; Verbindung zum echten TM-V71 am 13.12.2026 ausprobiert |
| Kette Ausgabe → Vocoder → Rahmen → Whisper | im Selbsttest geprüft |
| Empfang und Senden im Funkbetrieb (Testgruppe 4711, Gegenstelle HamTalk) | geprüft am 10.12.2026 |
| Spielabend mit mehreren Teilnehmern | noch offen |
