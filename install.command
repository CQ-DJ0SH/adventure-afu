#!/bin/zsh
# Installer fuer den Funk-Spielleiter (macOS, Apple Silicon).
# Doppelklick im Finder oder im Terminal:  zsh install.command
# Schalter:  --mit-stimmen / --ohne-stimmen  (sonst wird gefragt)
#            --ohne-modell                   (Erkennungsmodell nicht laden)
#            --de / --en                     (Sprache des Installers; sonst wie der Mac)
# English: run  zsh install.command --en  (--with-voices / --without-voices,
#          --without-model = skip the recognition model)

set -e
cd "$(dirname "$0")"
WURZEL="$PWD"
ZIEL="$WURZEL/radio_gamemaster"
MODELL="$ZIEL/models/ggml-large-v3-turbo.bin"
MODELL_URL="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin"
MODELL_BYTES=1624555275

fett()   { print -P "%B$1%b"; }
ok()     { print -P "  %F{green}✓%f $1"; }
hinweis(){ print -P "  %F{yellow}!%f $1"; }
fehler() { print -P "%F{red}$(t Fehler Error):%f $1"; exit 1; }

# Sprache des Installers: Deutsch, wenn der Mac auf Deutsch steht, sonst Englisch (--de / --en erzwingt)
SPRACHE=en
[[ "$(defaults read -g AppleLanguages 2>/dev/null | sed -n 2p)" == *de* || "$LANG" == de* ]] && SPRACHE=de
t() { if [[ "$SPRACHE" == "en" ]]; then print -r -- "$2"; else print -r -- "$1"; fi }

STIMMEN=frage
MODELL_LADEN=ja
for a in "$@"; do
  case "$a" in
    --mit-stimmen|--with-voices)     STIMMEN=ja ;;
    --ohne-stimmen|--without-voices) STIMMEN=nein ;;
    --ohne-modell|--without-model)   MODELL_LADEN=nein ;;
    --de) SPRACHE=de ;;
    --en) SPRACHE=en ;;
    *) fehler "$(t "Unbekannter Schalter: $a" "Unknown option: $a")" ;;
  esac
done

fett "$(t "Funk-Spielleiter – Installation" "Radio game master – installation")"
echo

# ------------------------------------------------------------------ Voraussetzungen
fett "$(t "1. Voraussetzungen" "1. Requirements")"
[[ "$(uname -s)" == "Darwin" ]] || fehler "$(t "Dieser Installer ist für macOS gedacht." "This installer is meant for macOS.")"
[[ -d "$ZIEL/gamemaster" && -d "$WURZEL/adventure_de" ]] || fehler "$(t "Ordner unvollständig – bitte das ganze Archiv entpacken." "Folder incomplete – please unpack the whole archive.")"
if [[ "$(uname -m)" != "arm64" ]]; then
  hinweis "$(t "Kein Apple-Chip: Die natürlichen Stimmen (Qwen3) laufen hier nicht; es bleibt die macOS-Stimme." "No Apple chip: the natural voices (Qwen3) do not run here; the macOS voice remains.")"
  STIMMEN=nein
fi
if ! command -v brew >/dev/null; then
  echo
  t "  Homebrew fehlt. Bitte zuerst installieren (siehe https://brew.sh) und" "  Homebrew is missing. Please install it first (see https://brew.sh) and"
  t "  diesen Installer danach noch einmal starten." "  then start this installer again."
  exit 1
fi
ok "$(t "Homebrew gefunden" "Homebrew found")"

brauche() {   # brauche <Programm> <Homebrew-Paket>
  if command -v "$1" >/dev/null; then
    ok "$(t "$1 vorhanden" "$1 present")"
  else
    t "  Installiere $2 …" "  Installing $2 …"
    brew install "$2"
    command -v "$1" >/dev/null || fehler "$(t "$2 ließ sich nicht installieren." "$2 could not be installed.")"
    ok "$(t "$2 installiert" "$2 installed")"
  fi
}
brauche python3.13 python@3.13
brauche ffmpeg ffmpeg
brauche whisper-server whisper-cpp
if brew list opus >/dev/null 2>&1 || brew install opus; then   # Sprach-Codec fuer SvxReflector/EchoLink
  ok "$(t "opus vorhanden" "opus present")"
else
  t "  opus ließ sich nicht installieren – SvxReflector geht dann nicht, DMR schon." "  opus could not be installed – SvxReflector will not work then, DMR will."
fi
if brew list libgsm >/dev/null 2>&1 || brew install libgsm; then   # Sprach-Codec fuer EchoLink
  ok "$(t "libgsm vorhanden" "libgsm present")"
else
  t "  libgsm ließ sich nicht installieren – EchoLink geht dann nicht, DMR schon." "  libgsm could not be installed – EchoLink will not work then, DMR will."
fi
echo

# ------------------------------------------------------------------ Python-Umgebung
fett "$(t "2. Python-Umgebung" "2. Python environment")"
if [[ ! -x "$ZIEL/.venv/bin/python" ]]; then
  python3.13 -m venv "$ZIEL/.venv"
fi
"$ZIEL/.venv/bin/python" -m pip install --quiet --upgrade pip
"$ZIEL/.venv/bin/python" -m pip install --quiet -r "$ZIEL/requirements.txt"
"$ZIEL/.venv/bin/python" -c "import numpy, dmr_utils3, blip25_vocoder, bitarray, bitstring" \
  || fehler "$(t "Die Python-Pakete ließen sich nicht laden." "The Python packages could not be loaded.")"
"$ZIEL/.venv/bin/python" -c "import aiortc, websockets" 2>/dev/null \
  || t "  WebRTC ließ sich nicht laden – das Funkgerät über tmv71-remote geht dann nicht, alles andere schon." "  WebRTC could not be loaded – the radio via tmv71-remote will not work then, everything else will."
ok "$(t "Pakete installiert (Vocoder, DMR, numpy)" "Packages installed (vocoder, DMR, numpy)")"
echo

# ------------------------------------------------------------------ Erkennungsmodell
fett "$(t "3. Erkennungsmodell (Whisper large-v3-turbo, 1,5 GB)" "3. Recognition model (Whisper large-v3-turbo, 1.5 GB)")"
groesse() { stat -f %z "$1" 2>/dev/null || echo 0; }
if [[ "$(groesse "$MODELL")" == "$MODELL_BYTES" ]]; then
  ok "$(t "Modell ist schon da" "Model is already there")"
elif [[ "$MODELL_LADEN" == "nein" ]]; then
  hinweis "$(t "Übersprungen. Ohne Modell gibt es keine Spracheingabe." "Skipped. Without the model there is no speech input.")"
else
  mkdir -p "$ZIEL/models"
  t "  Lade herunter – das dauert je nach Leitung einige Minuten …" "  Downloading – depending on your line this takes a few minutes …"
  curl -L --fail --continue-at - --progress-bar -o "$MODELL.teil" "$MODELL_URL" \
    || fehler "$(t "Download abgebrochen. Einfach noch einmal starten – es wird fortgesetzt." "Download interrupted. Just start again – it will be resumed.")"
  [[ "$(groesse "$MODELL.teil")" == "$MODELL_BYTES" ]] || fehler "$(t "Modell unvollständig geladen. Bitte noch einmal starten." "Model downloaded incompletely. Please start again.")"
  mv "$MODELL.teil" "$MODELL"
  ok "$(t "Modell geladen" "Model downloaded")"
fi
echo

# ------------------------------------------------------------------ Stimmen
fett "$(t "4. Natürliche Stimmen (Qwen3-TTS, optional)" "4. Natural voices (Qwen3-TTS, optional)")"
if [[ "$STIMMEN" == "frage" ]]; then
  t "  Die natürlichen Stimmen brauchen etwa 0,7 GB für Programme und laden beim" "  The natural voices need about 0.7 GB for programs and download a speech"
  t "  ersten Gebrauch noch ein Sprachmodell von einigen GB. Ohne sie spricht die" "  model of several GB on first use. Without them the built-in macOS voice"
  t "  eingebaute macOS-Stimme." "  speaks."
  if [[ -t 0 ]]; then
    read "antwort?$(t "  Natürliche Stimmen installieren? [j/N] " "  Install the natural voices? [y/N] ")"
    [[ "$antwort" == [jJyY]* ]] && STIMMEN=ja || STIMMEN=nein
  else
    STIMMEN=nein
  fi
fi
if [[ "$STIMMEN" == "ja" ]]; then
  if [[ ! -x "$ZIEL/.venv-tts/bin/python" ]]; then
    python3.13 -m venv "$ZIEL/.venv-tts"
  fi
  "$ZIEL/.venv-tts/bin/python" -m pip install --quiet --upgrade pip
  "$ZIEL/.venv-tts/bin/python" -m pip install --quiet -r "$ZIEL/requirements-tts.txt"
  "$ZIEL/.venv-tts/bin/python" -c "import mlx_audio" || fehler "$(t "mlx-audio ließ sich nicht laden." "mlx-audio could not be loaded.")"
  ok "$(t "Stimmen installiert (das Sprachmodell lädt beim ersten Gebrauch)" "Voices installed (the speech model downloads on first use)")"
else
  hinweis "$(t "Übersprungen – es spricht die macOS-Stimme. Später nachholen: zsh install.command --mit-stimmen" "Skipped – the macOS voice speaks. To add them later: zsh install.command --with-voices")"
fi
echo

# ------------------------------------------------------------------ Schlusspruefung
fett "$(t "5. Prüfung" "5. Check")"
chmod +x "$ZIEL/start.command"
( cd "$ZIEL" && .venv/bin/python - <<'PRUEFUNG'
import numpy as np
from gamemaster import vocoder, dmr_frames as dmr_rahmen, games as spiele
v = vocoder.SoftwareVocoder()
ton = (np.sin(np.arange(8000) * 2 * np.pi * 440 / 8000) * 8000).astype(np.int16)
rahmen = v.kodiere(ton)
assert len(rahmen) >= 45 and all(len(r) == 7 for r in rahmen), 'Vocoder'
assert len(vocoder.dekodiere_alle(v, rahmen)) >= 7000, 'Vocoder zurück'
bursts = list(dmr_rahmen.Durchgang(2620001, 4711).bursts(iter(rahmen)))
assert bursts and all(len(daten) == 33 for _typ, _nr, daten in bursts), 'DMR-Rahmen'
for code in ('de', 'en'):
    spiel = spiele.lade('adventure', '/tmp', code)
    assert 'Adventure' in spiel.start(), 'Spiel ' + code
    spiel.stopp()
PRUEFUNG
) || fehler "$(t "Die Schlussprüfung ist fehlgeschlagen." "The final check failed.")"
ok "$(t "Vocoder, DMR-Rahmen und Spiel laufen" "Vocoder, DMR frames and game work")"
echo

# Das Programm startet in der Sprache des Installers (nur wenn noch nichts eingestellt ist; Vorgabe ist Englisch)
if [[ ! -e "$ZIEL/settings.json" ]]; then
  print "{\"sprache\": \"$SPRACHE\"}" > "$ZIEL/settings.json"
fi

fett "$(t "Fertig." "Done.")"
t "  Starten:  Doppelklick auf radio_gamemaster/start.command" "  Start:  double-click radio_gamemaster/start.command"
t "  Danach im Dashboard DMR-ID, Rufzeichen und Hotspot-Passwort eintragen." "  Then enter DMR ID, callsign and hotspot password in the dashboard."
t "  Für den Empfang muss die Talkgroup bei BrandMeister als statische Talkgroup" "  For reception the talkgroup must be registered at BrandMeister as a static"
t "  des Hotspots eingetragen sein (siehe radio_gamemaster/README.de.md)." "  talkgroup of the hotspot (see radio_gamemaster/README.md)."
t "  Sprache umschalten: Auswahl „Deutsch / English“ oben rechts im Dashboard." "  The language (Deutsch / English) can be switched at the top right of the dashboard."
