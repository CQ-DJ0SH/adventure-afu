"""Sprachdienst mit Qwen3-TTS (laeuft in der eigenen Umgebung .venv-tts, nicht im Spielleiter).

Start:  .venv-tts/bin/python spielleiter/tts_dienst.py [port]
POST /sprich  {"text": ..., "stimme": "erzaehler", "sprache": "de"}  ->  WAV (24 kHz, mono, int16)

Die Stimmen liegen als Referenzaufnahme in ``stimmen/<name>.wav`` mit dem gesprochenen
Text in ``stimmen/<name>.txt`` (oder gemeinsam in ``referenztext.txt``). Eine eigene
Stimme entsteht, indem man dort eine 5-10 s lange Aufnahme samt Text ablegt.
"""
import io
import json
import os
import re
import sys
import threading
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model

MODELL = 'mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit'
STIMMEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stimmen')

modell = load_model(MODELL)
sperre = threading.Lock()


def referenz(stimme):
    if not re.fullmatch(r'[\w-]+', stimme):
        raise ValueError('ungültiger Stimmenname')
    ton = os.path.join(STIMMEN, stimme + '.wav')
    eigener = os.path.join(STIMMEN, stimme + '.txt')
    with open(eigener if os.path.exists(eigener) else os.path.join(STIMMEN, 'referenztext.txt'), encoding='utf-8') as f:
        return ton, f.read().strip()


SPRACHE = {'de': 'German', 'en': 'English'}


def sprich(text, stimme, sprache='de'):
    ton, ref_text = referenz(stimme)
    # Satzweise erzeugen: lange Eingaben werden sonst unsauber, und Pausen bleiben berechenbar
    saetze = [s.strip() for s in re.split(r'(?<=[.!?…:])\s+|\n+', text) if s.strip()]
    teile, rate = [], 24000
    for satz in saetze:
        with sperre:
            ergebnis = list(modell.generate(text=satz, ref_audio=ton, ref_text=ref_text,
                                           lang_code=SPRACHE.get(sprache, 'German')))
        rate = ergebnis[0].sample_rate
        teile.append(np.array(mx.concatenate([e.audio for e in ergebnis]), dtype=np.float32))
        teile.append(np.zeros(int(rate * 0.25), dtype=np.float32))
    audio = np.concatenate(teile) if teile else np.zeros(1, dtype=np.float32)
    puffer = io.BytesIO()
    with wave.open(puffer, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    return puffer.getvalue()


class Anfrage(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _antwort(self, code, inhalt, typ):
        self.send_response(code)
        self.send_header('Content-Type', typ)
        self.send_header('Content-Length', str(len(inhalt)))
        self.end_headers()
        self.wfile.write(inhalt)

    def do_GET(self):
        self._antwort(200, b'bereit', 'text/plain')

    def do_POST(self):
        try:
            d = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)))
            self._antwort(200, sprich(d['text'], d['stimme'], d.get('sprache', 'de')), 'audio/wav')
        except Exception as fehler:
            self._antwort(500, str(fehler).encode(), 'text/plain; charset=utf-8')


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8179
    HTTPServer(('127.0.0.1', port), Anfrage).serve_forever()
