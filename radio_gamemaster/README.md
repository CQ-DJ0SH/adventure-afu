# Radio game master (Funk-Spielleiter)

🇩🇪 [Deutsche Fassung](README.de.md)

Play text games by voice over amateur radio. The program speaks the game's output, recognises
the players' commands and reaches them in one of four ways, switchable under **Radio network**:
DMR (it logs in to BrandMeister like a hotspot, voice in AMBE+2), an SvxReflector, EchoLink
directly, or your own FM radio through tmv71-remote. The sections below describe each way.

## Starting

Double-click `start.command` (or `.venv/bin/python start.py`). The dashboard opens at
http://127.0.0.1:8621/ and can only be reached on this Mac.

The terminal window shows an overview (network, callsign, game, whether the transmitter is
armed) and then a running log: messages, received overs and what the game master says. Quit
with Ctrl-C or by closing the window – either way the recognition and voice services are
stopped as well. Should the program ever be killed the hard way, a small watchdog process
stops them a second later.

The dashboard has two views, switched with the button next to the title; the choice is remembered. **Operation**
is for the radio evening: channel and log large, next to them starting and pausing the game,
suggestions, command and announcement, transmit queue. **Settings** holds radio network and
credentials, game flow, saved games, speech output and the test without radio, each as a
collapsible card.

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
`settings.json`.

## SvxLink / EchoLink instead of DMR

Under **Radio network** the dashboard switches between **BrandMeister (DMR)**,
**SvxReflector (SvxLink/EchoLink)** and **EchoLink (direct)**. The game runs over one network at a time; switching
disconnects and turns the transmitter off, the running game stays as it is.

With SvxReflector the program logs in to a reflector like an SvxLink node of its own and
listens and talks in one talk group. EchoLink users join through any SvxLink node with the
EchoLink module that sits in the same talk group.

1. Ask the reflector's operator for a login name (often your callsign with a suffix) and a key.
2. Enter reflector host, port (usually 5300), talk group and, if it differs from your callsign,
   the login name.
3. Enter the key and press **Store** – it is kept only in the macOS keychain.
4. **Connect**, then arm the transmitter as usual.

Good to know:

- The reflector only tells which *node* is talking. The log and the answers therefore name the
  node's callsign, not the individual EchoLink or radio user behind it.
- Audio is Opus (needs `brew install opus`; the installer takes care of it). The voice goes
  out wider than on DMR: 16 kHz sample rate, speech up to 7 kHz. What a listener gets of it
  depends on their node – an FM repeater behind it cuts off at about 3 kHz.
- **FM-Funknetz** has its own entry in the network selector. It is the same way with settings of
  its own; reflector (`reflector-network.eu`) and port (5308) are preset as an example and can be
  changed. That lets you switch between two reflectors without retyping. Please observe the
  rules of the network and ask the operator before running a game there.
- The program speaks reflector protocol version 2 (login with a key). Current reflectors
  still accept it; a reflector that insists on certificates (version 3 only) will not work.

## EchoLink directly

With **EchoLink (direct)** the program is an EchoLink station itself: it logs in to the EchoLink
directory with your callsign and connects to one remote station – a repeater (`…-R`), a link
(`…-L`), a conference (`*NAME*`) or a single station.

1. Your callsign must be validated at EchoLink (echolink.org → Validation).
2. Enter the remote station as callsign (e.g. `DB0XYZ-R`) or node number.
3. Enter your EchoLink password and press **Store** – it is kept only in the macOS keychain.
4. **Connect**, then arm the transmitter as usual.

Good to know:

- If the remote station is a repeater or link, everything the game master says goes on the air
  there. Ask the repeater's operator first; a talking game on a repeater is not everybody's
  taste.
- The remote station sends its packets to UDP ports 5198 and 5199 of your internet connection.
  Many routers let the answers through by themselves; if "does not answer" appears, forward
  these two ports to the Mac or enter an EchoLink proxy (host name, password – public proxies
  use `PUBLIC`). Behind a shared address (DS-Lite, mobile network) only a proxy works.
- The EchoLink app must not be logged in with the same callsign at the same time.
- EchoLink does not tell who is talking behind a repeater: the log shows the remote station's
  callsign, and answers are not addressed to a callsign.
- A repeater's own announcements arrive like any other voice. In mode "play automatically" the
  game master may answer them with "I did not understand that" – for a repeater the mode
  "only after my confirmation" is the safer choice.
- If the remote station ends the connection, the program does not reconnect by itself.
- Audio is GSM 06.10 (needs `brew install libgsm`; the installer takes care of it).

## Your own radio (tmv71-remote)

With **Radio (tmv71-remote)** the game runs on an ordinary FM frequency through your own
transceiver. [tmv71-remote](https://github.com/CQ-DJ0SH/tmv71-remote) is a browser remote control
for the Kenwood TM-V71 on a Raspberry Pi; the game master behaves like one more browser window
of it: it hears the receiver over WebRTC and keys the transmitter to speak.

1. Set frequency, shift, tone and power in tmv71-remote, and choose the PTT band there.
2. In the dashboard enter the address of the remote control, e.g. `192.168.1.50:8443`
   (as in the browser, without `https://`).
3. **Connect**, then arm the transmitter as usual. There is no password: tmv71-remote has no
   login and belongs in the home network only.

Good to know:

- An FM radio does not know who is talking. The log shows `FUNK` as sender, and answers are not
  addressed to a callsign. Players say their callsign themselves.
- An over begins when the received audio gets louder than the **trigger level** and ends after
  0.9 s of silence. The status line shows the current level: with the squelch closed it should
  be near 0. If the audio tap of your radio is unsquelched, switch on the software squelch in
  tmv71-remote – otherwise noise counts as one endless over.
- **Lead-in** is the pause between keying and the first word (default 0.5 s); raise it if a
  repeater cuts off the beginning.
- Listen first, then talk: the game master waits while the squelch is open or somebody
  transmits at the radio itself.
- The transmitter is keyed only for the length of an over. If the program or the network fails
  while keyed, tmv71-remote releases the PTT by itself after four seconds.
- On a repeater, its roger beep and announcements arrive like any other audio; the mode "only
  after my confirmation" is the safer choice there. Ask the operator before running a talking
  game on a repeater.
- On macOS the terminal that starts the program needs the permission "Local Network"
  (System Settings → Privacy & Security), otherwise the Pi is "not reachable".
- You are the licensee: an unattended automatic station is not what this is meant for. Stay at
  the dashboard while the transmitter is armed.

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
| `gamemaster/games/` | exchangeable games; `__init__.py` describes the interface, `number_guessing.py` is the template |
| `gamemaster/games/adventure.py` | adapter for `../adventure_de` (the original stays unchanged) |
| `gamemaster/games/field_day.py` | Field Day – a small adventure of our own, easy, German and English |
| `gamemaster/games/fox_hunt.py` | Fox Hunt – direction finding for hidden transmitters, easy, German and English |
| `gamemaster/dmr_network.py` | login and voice packets (Homebrew/MMDVM protocol) |
| `gamemaster/svx_network.py` | SvxReflector login and Opus voice packets (SvxLink/EchoLink) |
| `gamemaster/echolink_network.py` | EchoLink station: directory login, connection, GSM voice packets, proxy |
| `gamemaster/radio_network.py` | your own radio through tmv71-remote: WebRTC audio, PTT, status |
| `gamemaster/dmr_frames.py` | building and taking apart DMR voice bursts |
| `gamemaster/vocoder.py` | AMBE+2 codec (exchangeable, e.g. for a DVSI stick) |
| `gamemaster/speech.py` | speech output, recognition (whisper.cpp), command filter |
| `gamemaster/i18n.py` | English translations of the messages, phonetic alphabets |
| `gamemaster/controller.py` | control flow and settings |
| `gamemaster/web.py`, `web/index.html` | dashboard |

## Connecting your own game

Copy `gamemaster/games/number_guessing.py`, fill in `NAME`, `start()` and `eingabe()` (input) – it
then appears in the game list. With `vokabular()` the game master filters the command
("take lamp") out of the transmission ("This is DK1FO, please take the lamp, over").

A game that offers several languages lists them in `SPRACHEN = ('de', 'en')` and accepts the
language in `erzeuge(ordner, sprache)`; display names per language go into `NAMEN`. A game
without `SPRACHEN` simply stays German.

## Notes

- **Reception needs a static talkgroup:** the master only delivers a talkgroup to the hotspot if
  it is registered for it (BrandMeister dashboard → "My hotspots" → hotspot ID → "Edit" →
  "Static Talkgroups"). After connecting, the log tells you whether the entry exists.
- **"Live reception"** (top right, only effective with "Sound in browser") turns off playback of received transmissions; the game's
  announcements stay audible.
- The software vocoder `blip25-vocoder` is, according to its author, intended only for research
  and interoperability (US patent 8359197 runs until May 2028).
- Transmissions go out under your callsign; station identification can be set in the dashboard.

## Natural voices (Qwen3-TTS)

Besides the system voices the voice list offers `Qwen3: narrator` (male narrator) and
`Qwen3: narrator_female` (female narrator). They come from a local speech model running in its own
environment `.venv-tts` (`gamemaster/tts_service.py`, starts by itself as soon as a Qwen3 voice
is selected). Both are cloned from German reference recordings: they speak English when the
language is switched, but not like a native speaker.

Where the voices come from: the two reference recordings `voices/narrator.wav` and
`voices/narrator_female.wav` are synthetic, made with the Qwen3-TTS VoiceDesign model from a text
description of the voice – they are not recordings of real speakers. The sentence spoken in them
is in `voices/reference_text.txt`. At run time the Qwen3 base model clones the voice from
recording and text for every announcement.

Your own voice: put a 5–10 s recording into `voices/<name>.wav` and the text spoken in it into
`voices/<name>.txt` – after the next start it is in the list. An English recording gives an
English-sounding voice.

## Field Day – the small adventure

Field day morning on the hill, and the club station is not set up: the hut is locked, and battery,
antenna cable and microphone are missing. The round finds the parts, connects the antenna at the
top of the mast and makes the first contact of the day. Six places, six objects, about 20 moves,
100 points, and the game gives a hint whenever something is missing. There is exactly one way to
lose: whoever calls CQ with the radio switched on before the antenna cable is connected burns
out the power amplifier – there is no spare radio, and the field day is over. The radio warns
about it when it is switched on, and the suggestions never offer that call. Suggestions and the
★ move are computed from the current situation. A good warm-up before the big cave.

## Fox Hunt – the direction-finding game

Three small transmitters, the "foxes", are hidden in a forest of four by four places. The round
has a direction finder: **bearing** tells from which direction the next fox transmits and how
strong it is (S 2 far away, S 9 right here), **search** looks for the transmitter on the spot. The
foxes are found one after another; then the finish beacon leads back to the start. Everything
costs time – four minutes per step, one per bearing, three per search – and after two hours the
finish closes: that is the only way to lose. The hiding places are drawn anew for every game, but
always so that the time is plenty (the direct way needs at most 80 minutes). About 15 moves,
100 points. Commands: north, south, east, west, bearing, search, map, time.

## Fun mode and a new game

The **Fun mode** switch (Settings, "Game flow" card) applies to Field Day and Fox Hunt and takes effect at
once, even in a running game. Small mishaps then happen – each only once: the tailgate sticks,
the cable reel hits the only tin bucket, the stream leaves you with a wet shoe. There is also
side business of no use at all: in Field Day the geranium in the flowerpot can be watered
(**water flower** – though there is only coffee) and the crow on the mast looked at; in Fox Hunt
you can say **rest**, **drink** and **shout**. Points, time and solution stay the same.

When a game is over, the game master offers a new one in every game: "Say new game to play
again." Whoever radios **new game** or **play again** restarts the same game; the dashboard shows
a button for it among the suggestions.

## Conversation or game command

The channel is not only used for playing. The switch **Recognise conversation between
participants** (Settings, "Game flow" card, on by default) makes sure such overs are neither counted as a move
nor answered with "I did not understand that". An over counts as conversation if it

- is addressed to another station ("G4ABC from DK1FO, …") and more than a bare command follows,
- contains a question to the round or small talk ("what do you think", "should we", "I think",
  "thanks for the report", "see you"),
- is long and contains hardly any words the game knows.

When in doubt it stays a command. The log then shows "conversation – not counted"; the command
the program would have found in it can be played there by hand. To be on the safe side, start
with "game master, …" or "command …" – that always counts as a move. The detection uses fixed
rules on the recognised text, not a language model.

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

For the cave adventure the plan is in `gamemaster/games/adventure_solver.py`: 28 stages from
the grate to the finale; the routes are computed by a path search from the current game state, so
it stays right even when the round has left the usual path. In English the same plan is used and
each move is translated. What cannot be planned is chance: dwarves may hit, and the pirate
sometimes takes his time.
