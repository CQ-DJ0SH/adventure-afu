# The technology: voice in, voice out, DMR in between

🇩🇪 [Deutsche Fassung](TECHNOLOGY.de.md)

The radio game master combines three building blocks, all running locally on the Mac:

| Direction | Building block | Purpose |
|---|---|---|
| Input | **Whisper** (whisper.cpp) | transmission → text |
| Output | **Qwen3-TTS** (via MLX) | text → speech |
| Radio | **AMBE+2 vocoder** (blip25-vocoder) | speech ↔ DMR voice frames |

Only the finished DMR packets leave the computer – they go by UDP to the BrandMeister master.

```mermaid
flowchart LR
    subgraph Radio
        M[BrandMeister master]
    end
    subgraph Mac
        N[DMR network<br>dmr_network.py] -->|AMBE+2 frames| VD[Vocoder<br>decode]
        VD -->|audio 8 kHz| W[Whisper]
        W -->|text| F[Command filter]
        F -->|"take lamp"| S[Game]
        S -->|answer text| Q[Qwen3-TTS]
        Q -->|audio 24 kHz| A[Conditioning<br>ffmpeg → 8 kHz]
        A --> VE[Vocoder<br>encode]
        VE -->|AMBE+2 frames| R[DMR frames<br>dmr_frames.py]
        R --> N
    end
    M <-->|UDP 62031| N
```

## 1. The vocoder: voice for DMR

DMR does not carry voice as an audio signal but as a heavily compressed data stream. The codec is
called **AMBE+2** and needs only **2450 bit/s** for the voice (for comparison: ISDN telephony
uses 64,000 bit/s). Another 1150 bit/s of error protection make 3600 bit/s in total.

- **Frames:** the codec cuts speech into pieces of 20 ms (160 samples at 8 kHz). Each piece
  becomes 49 bits: pitch, loudness and the shape of the spectrum – not an image of the waveform
  but a description of how the voice sounds at that moment.
- **Error protection:** for the radio path the 49 bits become 72 bits (Golay codes and
  scrambling), so that single bit errors do not destroy the frame.
- **Library:** [`blip25-vocoder`](https://pypi.org/project/blip25-vocoder/) computes both
  directions in software (`Rate.HALF_RATE_2450X2450`). This used to require a hardware chip from
  DVSI (e.g. in the ThumbDV stick). The class in `gamemaster/vocoder.py` is deliberately small
  so that such a stick could be connected instead.
- **Patent:** AMBE+2 is covered by patents (US 8,359,197, runs until May 2028); according to its
  author the library is intended for research and interoperability.

**Limits:** the codec is tailored to human speech between about 200 and 3400 Hz. Anything outside
only costs quality. That is why the speech output is conditioned before encoding (see section 3).

### From voice frame to DMR packet

Voice frames alone are not DMR yet. `gamemaster/dmr_frames.py` builds overs from them:

1. **Header** (Voice LC Header): who transmits to which talkgroup, protected with BPTC(196,96)
   and Reed-Solomon.
2. **Voice bursts A to F**, over and over: three voice frames (60 ms of speech) in a burst of
   33 bytes. Burst A carries the sync word, B to E carry the sender information once more in
   small portions ("Embedded LC") so that a receiver can join in the middle of an over.
3. **Terminator**, so that the other side detects the end cleanly.

Packets are sent at the pace of speech: one every 60 ms, just as a real radio would. The bursts
were checked bit by bit against reference data from HBlink.

### Logging in to the master

`gamemaster/dmr_network.py` speaks the Homebrew/MMDVM protocol that a Pi-Star hotspot uses as well
(UDP port 62031):

| Step | Packet | Contents |
|---|---|---|
| 1 | `RPTL` | hotspot ID; the master answers with a random number |
| 2 | `RPTK` | SHA-256 of random number + hotspot password (the password itself never goes over the line) |
| 3 | `RPTC` | station data: callsign, frequency, colour code, software ID |
| ongoing | `RPTPING` | every 5 seconds, the master answers with `MSTPONG` |
| voice | `DMRD` | one burst each with source, destination and stream number |

Two things that are not written anywhere prominently and cost time:

- BrandMeister only accepts the station data if the software ID is one it knows – with a program
  name of your own you get a rejection.
- A talkgroup is only delivered to a hotspot if it is registered as a static talkgroup for it
  (or after the hotspot has transmitted in it itself).

### The other way out: SvxReflector instead of DMR

Switched to **SvxReflector**, the program does not use the vocoder or DMR frames at all.
`gamemaster/svx_network.py` logs in to a reflector of the SvxLink network like a node of its own
(reflector protocol version 2):

1. TCP: `MsgProtoVer` → the reflector answers with a random challenge
2. `MsgAuthResponse` – callsign and HMAC-SHA1 of the challenge with the key
3. `MsgAuthOk`, `MsgServerInfo` (client ID, nodes, codecs) → `MsgNodeInfo`, `MsgSelectTG`
4. UDP on the same port: one **Opus** frame of 20 ms per packet; `MsgUdpFlushSamples` ends an over

Who is talking comes over TCP (`MsgTalkerStart`/`MsgTalkerStop`) and names the *node*. Opus
packets do not depend on the sample rate, so the program sends at 16 kHz like SvxLink itself
(speech up to 7 kHz) and decodes what it receives straight to 8 kHz, which is all the
recognition needs – no resampling. EchoLink users take part through an SvxLink
node with the EchoLink module in the same talk group.

### And a third one: EchoLink directly

`gamemaster/echolink_network.py` makes the program an EchoLink station:

1. **Directory** (TCP 5200): one short connection per request. `l` + callsign + password + status
   (`ONLINE`, `BUSY`, `OFF`) registers the station; `s` returns the station list with callsign,
   node number and IP address of everyone who is logged in.
2. **Connecting** (UDP 5199): RTCP packets with an SDES block (callsign and name) go to the remote
   station until it answers with its own; afterwards every 10 s as a sign of life. An RTCP BYE
   disconnects.
3. **Voice** (UDP 5198): a 12-byte header (`C0 03`, sequence number) and four **GSM 06.10** frames
   of 33 bytes – 80 ms per packet. There is no end-of-over signal; the packets simply stop, and
   half a second of silence ends the over.

The remote station always answers to ports 5198/5199 of the address listed in the directory.
Where a router does not let that through, an **EchoLink proxy** takes over: one TCP connection
that carries directory requests, control and voice packets in small framed blocks.

### And a fourth one: your own radio

`gamemaster/radio_network.py` uses [tmv71-remote](https://github.com/CQ-DJ0SH/tmv71-remote), a
browser remote control for the Kenwood TM-V71 on a Raspberry Pi, the way a browser tab does:

1. **Audio** over WebRTC: `POST /api/webrtc/offer` exchanges offer and answer (no trickle ICE);
   Opus runs in both directions. The library is `aiortc`; the program feeds it 16-kHz PCM in
   20-ms pieces (speech up to 7 kHz) and resamples what it receives to 8 kHz.
2. **PTT**: `POST /api/ptt` with `transmit` and a client id. tmv71-remote lets only the audio of
   the client that keyed through, and only while keyed.
3. **Status**: the WebSocket `/ws` pushes the whole device state on every change – frequencies,
   squelch, transmit state. It has to stay open: without a participant there, tmv71-remote
   releases a keyed PTT after four seconds.

FM has no talker id and no end-of-over signal. An over begins after three 20-ms frames above the
trigger level and ends after 0.9 s below it; 0.2 s before the trigger are kept so the first
syllable is not lost. While the program transmits, and for 0.6 s afterwards, nothing counts as
reception. Releasing the PTT is retried four times.

## 2. Whisper: speech input

[whisper.cpp](https://github.com/ggerganov/whisper.cpp) – the local C++ version of OpenAI's
Whisper – turns the decoded transmission into text.

- **Model:** `large-v3-turbo`. It is considerably faster than the full large model and copes well
  with the narrow-band audio coloured by the vocoder. In the self-test it needed 0.2 to
  0.7 seconds per transmission.
- **Kept running:** the program starts `whisper-server` once and keeps the model loaded. Every
  transmission goes to the local server as a WAV over HTTP; that saves about two seconds of
  loading time per over.
- **Fixed language:** the language set in the dashboard (German or English) is passed with every
  request, and the temperature is 0 – Whisper is meant to transcribe, not to guess or translate.
- **Game vocabulary as a hint:** with every transmission Whisper gets the words of the running
  game as a prompt. That way an unclear "grape" is more likely to become "grate", and "Xyzzy"
  stays recognisable.

### From text to command

Transmissions are not game commands: "This is DK1FO, I'd say, take the lamp, over."
The filter in `gamemaster/speech.py` turns that into "take lamp":

- Only words the game knows remain; callsigns, radio phrases and filler words are dropped.
- Slightly misheard words of four letters or more are matched to the most similar game word
  (similarity at least 85 %).
- If someone corrects themselves, the last verb counts.
- Single digits from callsigns or a casual "yes" in conversation do not trigger a move.
- Closing words that happen to be game words ("over", "out") are removed from the end.

Which words count is supplied by the game – the filter itself knows nothing about the adventure.

### Two languages, one game state

The game `adventure_de` already contains both the German translation and the English original
texts. The adapter `gamemaster/games/adventure.py` starts it in the chosen language. Because
the game's saved state is independent of the language, switching reloads the running game in the
other language. The walkthrough and the suggestions are computed in German and translated
outward via the meaning of each word in the game's own vocabulary.

## 3. Qwen3-TTS: speech output

The game's answers are spoken by [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS), a speech
model by Alibaba that runs on Apple chips via [MLX](https://github.com/ml-explore/mlx) and
`mlx-audio`.

- **Model:** `Qwen3-TTS-12Hz-1.7B-Base` in an 8-bit version (1.7 billion parameters). On the test
  machine it generates speech about three times faster than it is played.
- **Fixed voice by cloning:** with every sentence the model gets a short audio sample with its
  text and continues in that voice. The two samples in `radio_gamemaster/voices/`
  ("narrator", "narrator_female") were generated once from a description with the model's
  VoiceDesign variant – in German. For English the model is told to speak English with the same
  voice; your own voice can be added as a WAV with a matching text file.
- **Sentence by sentence:** each sentence is generated on its own and transmitted while the next
  one is being computed; the first sound comes after about a second. Sentences spoken before come
  from a cache on disk. Long room descriptions are split into overs of at most 40 seconds so that
  the channel is free in between.
- **A service of its own:** the model runs as a small HTTP service in its own Python environment
  (`gamemaster/tts_service.py`, port 8179) so that its many dependencies do not burden the main
  program. While it is still loading, or if it is missing, a macOS voice (`say`) steps in.

### Conditioning for the vocoder

Qwen3 delivers studio sound at 24 kHz – far more than fits through DMR. Before encoding, the
audio therefore passes through `ffmpeg`:

| Step | Purpose |
|---|---|
| High-pass 200 Hz | remove hum and deep bass the codec cannot represent |
| Low-pass 3400 Hz | telephone bandwidth – DMR carries nothing above it |
| Level dynamics | bring quiet and loud passages closer so nothing is lost in the codec |
| Sample rate 8 kHz | the format the vocoder expects (DMR, and GSM on EchoLink); SvxLink and the FM radio get 16 kHz |

The proof: test sentences were spoken, sent through the vocoder and back and then transcribed by
Whisper – they came out word for word.

## Test status

| What | Status |
|---|---|
| Vocoder against real DMR frames (silence frames, there and back) | tested |
| DMR bursts against HBlink reference | bit-exact |
| Login at the real BrandMeister master | tested |
| SvxReflector: login, Opus voice both ways | tested against a stand-in reflector only, not at a real one |
| EchoLink direct: directory, connection, GSM voice both ways, proxy | tested against stand-ins; GSM frames cross-checked with ffmpeg; echo via `*ECHOTEST*` in the real network on 13 Dec 2026; repeater and proxy still open |
| Radio via tmv71-remote: status, PTT, WebRTC audio both ways | tested against a stand-in remote control; connection to the real TM-V71 tried on 13 Dec 2026 |
| Chain output → vocoder → frames → Whisper | tested in self-test (German and English) |
| Reception and transmission on the air (test group 4711, remote station HamTalk), German | tested on 10 Dec 2026 |
| English on the air | still open |
| Game evening with several participants | still open |
