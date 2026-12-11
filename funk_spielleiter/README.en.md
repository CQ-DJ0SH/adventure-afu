# Radio game master (Funk-Spielleiter)

🇩🇪 [Deutsche Fassung](LIESMICH.md)

Play text games by voice over a DMR talkgroup. The program logs in to BrandMeister like a
hotspot, encodes and decodes the voice (AMBE+2), speaks the game's output and recognises the
players' commands.

## Starting

Double-click `start.command` (or `.venv/bin/python start.py`). The dashboard opens at
http://127.0.0.1:8621/ and can only be reached on this Mac.

## Language

The selector at the top right of the dashboard switches between **Deutsch** and **English**.
It changes everything together:

- the game texts and the suggestions (Adventure uses its original English texts),
- the game master's own announcements ("Game paused.", "Suggestions: …"),
- station identification and closing word ("This is Delta Juliett … with the radio adventure." /
  "Over.") – as long as you have not written your own,
- the phonetic alphabet for callsigns ("Zero", "One", "Stroke" instead of "Null", "Eins", "Strich"),
- the language Whisper listens for and the list of macOS voices,
- the dashboard itself.

A running game continues at the same place in the other language. The voice chosen last is
remembered per language. The setting is stored as `sprache` (`de` or `en`) in
`einstellungen.json`.

## Procedure for a game evening

1. Enter the hotspot password (BrandMeister SelfCare) and press **Store** – it is then kept in
   the keychain.
2. Quit other hotspot software using the same ID **or** enter a hotspot suffix (e.g. `01`),
   then **Connect**.
3. **Start new game**. As long as the top right says "Transmitter off", you hear everything only
   in the dashboard.
4. Arm the **transmitter**: from now on the output goes to the talkgroup.
5. Recognised commands appear in the log; confirm (or correct) them with **Play** – or set
   "Recognised commands" to automatic.

## Structure

| File | Purpose |
|---|---|
| `spielleiter/spiele/` | exchangeable games; `__init__.py` describes the interface, `zahlenraten.py` (guess the number) is the template |
| `spielleiter/spiele/adventure.py` | adapter for `../adventure_de` (the original stays unchanged) |
| `spielleiter/dmr_netz.py` | login and voice packets (Homebrew/MMDVM protocol) |
| `spielleiter/dmr_rahmen.py` | building and taking apart DMR voice bursts |
| `spielleiter/vocoder.py` | AMBE+2 codec (exchangeable, e.g. for a DVSI stick) |
| `spielleiter/sprache.py` | speech output, recognition (whisper.cpp), command filter |
| `spielleiter/texte.py` | English translations of the messages, phonetic alphabets |
| `spielleiter/leitung.py` | control flow and settings |
| `spielleiter/web.py`, `web/index.html` | dashboard |

## Connecting your own game

Copy `spielleiter/spiele/zahlenraten.py`, fill in `NAME`, `start()` and `eingabe()` (input) – it
then appears in the game list. With `vokabular()` the game master filters the command
("take lamp") out of the transmission ("This is DK1FO, please take the lamp, over").

A game that offers several languages lists them in `SPRACHEN = ('de', 'en')` and accepts the
language in `erzeuge(ordner, sprache)`; display names per language go into `NAMEN`. A game
without `SPRACHEN` simply stays German.

## Notes

- **Reception needs a static talkgroup:** the master only delivers a talkgroup to the hotspot if
  it is registered for it (BrandMeister dashboard → "My hotspots" → hotspot ID → "Edit" →
  "Static Talkgroups"). After connecting, the log tells you whether the entry exists.
- **"Hear reception"** (top right) turns off playback of received transmissions; the game's
  announcements stay audible.
- The software vocoder `blip25-vocoder` is, according to its author, intended only for research
  and interoperability (US patent 8359197 runs until May 2028).
- Transmissions go out under your callsign; station identification can be set in the dashboard.

## Natural voices (Qwen3-TTS)

Besides the system voices the voice list offers `Qwen3: erzaehler` (male narrator) and
`Qwen3: erzaehlerin` (female narrator). They come from a local speech model running in its own
environment `.venv-tts` (`spielleiter/tts_dienst.py`, starts by itself as soon as a Qwen3 voice
is selected). Both are cloned from German reference recordings: they speak English when the
language is switched, but not like a native speaker.

Your own voice: put a 5–10 s recording into `stimmen/<name>.wav` and the text spoken in it into
`stimmen/<name>.txt` – after the next start it is in the list. An English recording gives an
English-sounding voice.

## Pausing the game

The "Pause game" button holds the round: "Game paused." is announced once; after that
transmissions are still logged but not counted as moves (so the round can talk freely).
"Resume game" announces the end of the pause and repeats the game's last answer. The game
master's own commands work during the pause too.

## Suggestions

Games can supply sensible next commands with `vorschlaege()`. The dashboard shows them as buttons
and announces them on request ("when stuck", "after every answer" or only at the push of a button).

### The correct move (★)

If a game knows its solution, `loesung()` returns the next correct command and
`loesungsetappe()` the stage it belongs to. The dashboard marks this move in green with ★ – only
for the game master; it is not announced by itself.

For the cave adventure the plan is in `spielleiter/spiele/adventure_loesung.py`: 28 stages from
the grate to the finale; the routes are computed by a path search from the current game state, so
it stays right even when the round has left the usual path. In English the same plan is used and
each move is translated. What cannot be planned is chance: dwarves may hit, and the pirate
sometimes takes his time.
