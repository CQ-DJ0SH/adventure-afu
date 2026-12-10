#!/bin/zsh
# Installer fuer den Funk-Spielleiter (macOS, Apple Silicon).
# Doppelklick im Finder oder im Terminal:  zsh installieren.command
# Schalter:  --mit-stimmen / --ohne-stimmen  (sonst wird gefragt)
#            --ohne-modell                   (Erkennungsmodell nicht laden)

set -e
cd "$(dirname "$0")"
WURZEL="$PWD"
ZIEL="$WURZEL/funk_spielleiter"
MODELL="$ZIEL/modelle/ggml-large-v3-turbo.bin"
MODELL_URL="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin"
MODELL_BYTES=1624555275

fett()   { print -P "%B$1%b"; }
ok()     { print -P "  %F{green}✓%f $1"; }
hinweis(){ print -P "  %F{yellow}!%f $1"; }
fehler() { print -P "%F{red}Fehler:%f $1"; exit 1; }

STIMMEN=frage
MODELL_LADEN=ja
for a in "$@"; do
  case "$a" in
    --mit-stimmen)  STIMMEN=ja ;;
    --ohne-stimmen) STIMMEN=nein ;;
    --ohne-modell)  MODELL_LADEN=nein ;;
    *) fehler "Unbekannter Schalter: $a" ;;
  esac
done

fett "Funk-Spielleiter – Installation"
echo

# ------------------------------------------------------------------ Voraussetzungen
fett "1. Voraussetzungen"
[[ "$(uname -s)" == "Darwin" ]] || fehler "Dieser Installer ist für macOS gedacht."
[[ -d "$ZIEL/spielleiter" && -d "$WURZEL/adventure_de" ]] || fehler "Ordner unvollständig – bitte das ganze Archiv entpacken."
if [[ "$(uname -m)" != "arm64" ]]; then
  hinweis "Kein Apple-Chip: Die natürlichen Stimmen (Qwen3) laufen hier nicht; es bleibt die macOS-Stimme."
  STIMMEN=nein
fi
if ! command -v brew >/dev/null; then
  echo
  echo "  Homebrew fehlt. Bitte zuerst installieren (siehe https://brew.sh) und"
  echo "  diesen Installer danach noch einmal starten."
  exit 1
fi
ok "Homebrew gefunden"

brauche() {   # brauche <Programm> <Homebrew-Paket>
  if command -v "$1" >/dev/null; then
    ok "$1 vorhanden"
  else
    echo "  Installiere $2 …"
    brew install "$2"
    command -v "$1" >/dev/null || fehler "$2 ließ sich nicht installieren."
    ok "$2 installiert"
  fi
}
brauche python3.13 python@3.13
brauche ffmpeg ffmpeg
brauche whisper-server whisper-cpp
echo

# ------------------------------------------------------------------ Python-Umgebung
fett "2. Python-Umgebung"
if [[ ! -x "$ZIEL/.venv/bin/python" ]]; then
  python3.13 -m venv "$ZIEL/.venv"
fi
"$ZIEL/.venv/bin/pip" install --quiet --upgrade pip
"$ZIEL/.venv/bin/pip" install --quiet -r "$ZIEL/requirements.txt"
"$ZIEL/.venv/bin/python" -c "import numpy, dmr_utils3, blip25_vocoder, bitarray, bitstring" \
  || fehler "Die Python-Pakete ließen sich nicht laden."
ok "Pakete installiert (Vocoder, DMR, numpy)"
echo

# ------------------------------------------------------------------ Erkennungsmodell
fett "3. Erkennungsmodell (Whisper large-v3-turbo, 1,5 GB)"
groesse() { stat -f %z "$1" 2>/dev/null || echo 0; }
if [[ "$(groesse "$MODELL")" == "$MODELL_BYTES" ]]; then
  ok "Modell ist schon da"
elif [[ "$MODELL_LADEN" == "nein" ]]; then
  hinweis "Übersprungen. Ohne Modell gibt es keine Spracheingabe."
else
  mkdir -p "$ZIEL/modelle"
  echo "  Lade herunter – das dauert je nach Leitung einige Minuten …"
  curl -L --fail --continue-at - --progress-bar -o "$MODELL.teil" "$MODELL_URL" \
    || fehler "Download abgebrochen. Einfach noch einmal starten – es wird fortgesetzt."
  [[ "$(groesse "$MODELL.teil")" == "$MODELL_BYTES" ]] || fehler "Modell unvollständig geladen. Bitte noch einmal starten."
  mv "$MODELL.teil" "$MODELL"
  ok "Modell geladen"
fi
echo

# ------------------------------------------------------------------ Stimmen
fett "4. Natürliche Stimmen (Qwen3-TTS, optional)"
if [[ "$STIMMEN" == "frage" ]]; then
  echo "  Die natürlichen Stimmen brauchen etwa 0,7 GB für Programme und laden beim"
  echo "  ersten Gebrauch noch ein Sprachmodell von einigen GB. Ohne sie spricht die"
  echo "  eingebaute macOS-Stimme."
  if [[ -t 0 ]]; then
    read "antwort?  Natürliche Stimmen installieren? [j/N] "
    [[ "$antwort" == [jJyY]* ]] && STIMMEN=ja || STIMMEN=nein
  else
    STIMMEN=nein
  fi
fi
if [[ "$STIMMEN" == "ja" ]]; then
  if [[ ! -x "$ZIEL/.venv-tts/bin/python" ]]; then
    python3.13 -m venv "$ZIEL/.venv-tts"
  fi
  "$ZIEL/.venv-tts/bin/pip" install --quiet --upgrade pip
  "$ZIEL/.venv-tts/bin/pip" install --quiet -r "$ZIEL/requirements-tts.txt"
  "$ZIEL/.venv-tts/bin/python" -c "import mlx_audio" || fehler "mlx-audio ließ sich nicht laden."
  ok "Stimmen installiert (das Sprachmodell lädt beim ersten Gebrauch)"
else
  hinweis "Übersprungen – es spricht die macOS-Stimme. Später nachholen: zsh installieren.command --mit-stimmen"
fi
echo

# ------------------------------------------------------------------ Schlusspruefung
fett "5. Prüfung"
chmod +x "$ZIEL/start.command"
( cd "$ZIEL" && .venv/bin/python - <<'PRUEFUNG'
import numpy as np
from spielleiter import vocoder, dmr_rahmen, spiele
v = vocoder.SoftwareVocoder()
ton = (np.sin(np.arange(8000) * 2 * np.pi * 440 / 8000) * 8000).astype(np.int16)
rahmen = v.kodiere(ton)
assert len(rahmen) >= 45 and all(len(r) == 7 for r in rahmen), 'Vocoder'
assert len(vocoder.dekodiere_alle(v, rahmen)) >= 7000, 'Vocoder zurück'
bursts = list(dmr_rahmen.Durchgang(2620001, 4711).bursts(iter(rahmen)))
assert bursts and all(len(daten) == 33 for _typ, _nr, daten in bursts), 'DMR-Rahmen'
spiel = spiele.lade('adventure', '/tmp')
assert 'Adventure' in spiel.start(), 'Spiel'
spiel.stopp()
PRUEFUNG
) || fehler "Die Schlussprüfung ist fehlgeschlagen."
ok "Vocoder, DMR-Rahmen und Spiel laufen"
echo

fett "Fertig."
echo "  Starten:  Doppelklick auf funk_spielleiter/start.command"
echo "  Danach im Dashboard DMR-ID, Rufzeichen und Hotspot-Passwort eintragen."
echo "  Für den Empfang muss die Talkgroup bei BrandMeister als statische Talkgroup"
echo "  des Hotspots eingetragen sein (siehe funk_spielleiter/LIESMICH.md)."
