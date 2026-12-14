# Adventure as a voice game over amateur radio

🇩🇪 [Deutsche Fassung](README.de.md)

The classic cave adventure by Will Crowther and Don Woods (Colossal Cave, 350 points) as a
group game on the air: the players speak their commands into their radios, a "radio game
master" understands them, plays the move and announces the game's answer on the channel again.
It works over **DMR, SvxLink, EchoLink or an ordinary FM radio**. The game, the announcements,
the speech recognition and the dashboard can be switched between **German and English** – even
in the middle of a game.

![Dashboard of the radio game master](docs/dashboard.png)

## The game

**Adventure** – also *Colossal Cave Adventure* or simply *ADVENT* – is regarded as the first
text adventure in computing history and gave the whole genre its name.

- **Will Crowther** wrote the original version in Fortran from 1975 on, for a PDP-10 mainframe
  at BBN. He was a caver; large parts of the cave in the game follow the real Mammoth Cave in
  Kentucky – names such as "Bedquilt" come from there.
- **Don Woods** found the program in 1976/77 at Stanford via the ARPAnet and, with Crowther's
  consent, extended it considerably: more rooms and puzzles, plus the fantasy elements –
  treasures, dwarves, the pirate, magic words and the scoring.

There are no graphics at all: the game describes in words where you are and what you see, and
you answer with short commands of one or two words – a direction ("north") or an action
("take lamp", "unlock grate"). The goal is to explore the cave, solve its puzzles and bring all
fifteen treasures to the well house. Whoever manages everything reaches 350 points. The magic
word `XYZZY` became famous.

That principle is exactly what makes it suitable for radio: it needs no screen, only listening
and short, clear messages – which is what radio operators do anyway. The whole round plays one
character together; whoever has an idea transmits the next command.

This is the complete 350-point version. In German it uses a German translation (the English
original words still work); switched to English it uses the original texts. More on its history:
[Wikipedia – Colossal Cave Adventure](https://en.wikipedia.org/wiki/Colossal_Cave_Adventure).

## The two parts

| Folder | Contents |
|---|---|
| [`adventure_de/`](adventure_de/LIESMICH.md) (German readme) | The game itself: a Python version of Adventure with German and English texts, also playable on its own in the terminal |
| [`radio_gamemaster/`](radio_gamemaster/README.md) | Speech input and output over the radio network of your choice, with a game master dashboard in the browser |

Folder and file names are English; identifiers inside the code are German.

## Four ways on the air

The game master reaches the players in one of four ways, switchable in the dashboard:

| Way | What it is |
|---|---|
| **DMR** (BrandMeister) | the program logs in like a hotspot and plays in a talkgroup |
| **SvxLink** (SvxReflector) | it logs in to a reflector of the SvxLink network and plays in a talk group |
| **EchoLink** (direct) | it is an EchoLink station itself and connects to a repeater, link or conference |
| **FM radio** ([tmv71-remote](https://github.com/CQ-DJ0SH/tmv71-remote)) | it listens to your own Kenwood TM-V71 and keys it |

Switching disconnects and turns the transmitter off; the running game stays as it is. Details
and the steps for each way are in the [game master's README](radio_gamemaster/README.md).

## How a transmission passes through

The example is DMR; the other ways differ only in steps 1, 2 and 6.

1. **Reception** – The program logs in to the BrandMeister master as a hotspot of its own
   (Homebrew/MMDVM protocol) and receives the voice packets of the talkgroup.
2. **Decoding** – The AMBE+2 voice is turned into audio by a software vocoder (`blip25-vocoder`).
   SvxLink uses Opus, EchoLink GSM 06.10, the FM radio plain audio over WebRTC.
3. **Recognition** – `whisper.cpp` (model large-v3-turbo, local) transcribes the transmission.
4. **Filtering the command** – "This is DK1FO, take the lamp, over" becomes "take lamp".
5. **Playing** – The command goes to the game (automatically or after the game master confirms).
6. **Announcing** – The answer is spoken (Qwen3-TTS or a macOS voice), encoded in AMBE+2 and
   transmitted to the talkgroup as a DMR over.

Everything runs locally on the Mac; only the voice packets go to the chosen network.

How Qwen3 (output), Whisper (input), the vocoder (DMR) and the other three ways work in detail is explained in
[docs/TECHNOLOGY.md](docs/TECHNOLOGY.md).

## What the dashboard can do

- German/English switch in the header: game texts, suggestions, announcements, phonetic alphabet,
  recognition language, voice list and the dashboard itself change together; a running game
  continues at the same place in the other language
- BrandMeister login; the hotspot password is kept only in the macOS keychain
- Alternatively an SvxReflector (SvxLink network, EchoLink users via an SvxLink node) – switchable
- Or EchoLink directly: the program connects as an EchoLink station to a repeater, link or conference
- Or your own FM radio: through [tmv71-remote](https://github.com/CQ-DJ0SH/tmv71-remote) the program
  listens to a Kenwood TM-V71 and keys it
- Master switch "Transmitter off / armed" – without it nothing goes on the air
- Log of all transmissions with recognised text, command and playback
- Play recognised commands automatically, confirm them first, or only show them
- Suggestions for the next move; the correct move according to the walkthrough is marked with ★
- Save and load games, pause the game
- Callsigns are spoken in the phonetic alphabet; optionally every answer starts with the callsign
  of whoever sent the command
- Fast answers: the voice is generated sentence by sentence and played at once; anything spoken
  before comes from a cache
- Light and dark colour scheme
- Reception indicator: what last arrived from the master and, if so, why it was discarded
- Monitoring in the browser, received transmissions can be muted separately; side panels fold away
- Test without radio: microphone or a typed test sentence through the whole chain
- Four games are included: Adventure, the small and easy **Field Day** (set up the club station and
  make the first contact – about 20 moves, one way to fail), the **Fox Hunt** (find three hidden
  transmitters in the forest with a direction finder, against the clock) and a number guessing game
- The game logic is exchangeable (template: `gamemaster/games/number_guessing.py`)

## Installing (macOS, Apple Silicon)

1. Download the archive from the current [release](../../releases/latest) and unpack it.
2. Install [Homebrew](https://brew.sh) if you do not have it yet.
3. Start the installer in the unpacked folder – in the terminal:

```bash
zsh install.command
```

The installer fetches the required programs (Python 3.13, ffmpeg, whisper.cpp), sets up the
Python environment, downloads the recognition model (1.5 GB) and finally checks that vocoder,
DMR frames and game work. The natural voices (Qwen3) are optional; without them a macOS voice
speaks. It can safely be run several times – an interrupted download is resumed. On a Mac that
is not set to German the installer speaks English.

Double-clicking `install.command` works too; macOS asks about a file downloaded from the
net and then requires right-click → "Open".

After installing, enter DMR ID, callsign and hotspot password in the dashboard, and register the
talkgroup as a static talkgroup of the hotspot at BrandMeister.

## Starting

Double-click `radio_gamemaster/start.command` – the dashboard opens in the browser
(http://127.0.0.1:8621/). English is the default; the selector at the top right switches to
German. Quit with Ctrl-C or by closing the terminal window. Details, the procedure for a radio evening and how to connect your own
games are in [`radio_gamemaster/README.md`](radio_gamemaster/README.md).

## Status

- Tested: login at the real BrandMeister master, the voice chain (output → vocoder → DMR frames →
  recognition) in a self-test, the DMR frames against reference data, the walkthrough in
  40 automatic runs (mostly 340–350 of 350 points).
- Tested on the air (10 Dec 2026, test group 4711, remote station HamTalk), in German: a spoken
  command arrived via the talkgroup, was recognised and played; the answer went on the air and
  was heard at the remote station.
- English: tested locally only – automatic runs through the English game (350 of 350 points),
  switching languages in a running game, and spoken English commands through vocoder and
  recognition. Not yet tried on the air.
- SvxReflector (SvxLink/EchoLink): tested only against a stand-in reflector written from the
  SvxLink source – login, wrong key, sending, receiving, spoken commands and answers through
  Opus. Not yet tried at a real reflector or with EchoLink users.
- EchoLink (direct): tested only against a stand-in directory, remote station and proxy written
  from the SvxLink source; the GSM frames were cross-checked with ffmpeg's own decoder. In the
  real EchoLink network (13 Dec 2026): login, connection to the test server `*ECHOTEST*`, and an
  announcement that came back as echo and was recognised. Not yet tried with a repeater or through
  a proxy.
- Radio (tmv71-remote): tested against a stand-in remote control written from the tmv71-remote
  source – status, PTT, audio both ways over WebRTC, spoken commands and answers, abort, lost
  connection. With the real Kenwood TM-V71 (13 Dec 2026): the connection works and was tried
  out by the author.
- Still open: a game evening with several participants.

## Notes

- The two Qwen3 voices are cloned from German reference recordings. They do speak English, but
  with their own colouring; for a native English voice put your own short recording into
  `radio_gamemaster/voices/` (see the game master's README) or choose a macOS voice.
- The AMBE+2 vocoder is covered by patents (US 8,359,197, until May 2028); `blip25-vocoder` is
  intended for research and interoperability.
- Only licensed radio amateurs may transmit; station identification is built in.
- Settings, saved games, models and the password are not part of this repository.
