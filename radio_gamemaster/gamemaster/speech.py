"""Sprachausgabe (macOS ``say``) und Spracheingabe (whisper.cpp), beides lokal.

Alles laeuft mit 8 kHz mono int16 – dem Format des DMR-Vocoders.
"""
import hashlib
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import uuid
import wave

import numpy as np

RATE = 8000


# --------------------------------------------------------------------------- Ausgabe
GEBIET = {'de': r'de_DE', 'en': r'en_(?:US|GB)'}       # Stimmen von macOS je Sprache


def stimmen(sprache='de'):
    """Installierte Stimmen der Sprache, die besten zuerst."""
    try:
        aus = subprocess.run(['say', '-v', '?'], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    namen = [m.group(1).strip() for m in re.finditer(r'^(.+?)\s+%s\s' % GEBIET.get(sprache, GEBIET['de']), aus, re.M)]
    namen = list(dict.fromkeys(namen))                  # macOS nennt manche Stimme doppelt
    return sorted(namen, key=lambda n: (0 if 'Premium' in n else 1 if 'Enhanced' in n else 2,
                                        0 if n.split(' (')[0] in NATUERLICH else 1 if n.split(' (')[0] not in SCHERZ else 2, n))


# macOS liefert auf Englisch viele Scherzstimmen mit – die brauchbaren nach vorn, die Scherze ans Ende
NATUERLICH = ('Samantha', 'Daniel', 'Karen', 'Moira', 'Tessa', 'Alex', 'Ava', 'Allison', 'Susan', 'Tom', 'Kate', 'Serena',
              'Anna', 'Petra', 'Markus', 'Yannick', 'Viktor')
SCHERZ = ('Albert', 'Bad News', 'Bahh', 'Bells', 'Boing', 'Bubbles', 'Cellos', 'Wobble', 'Good News', 'Jester', 'Organ',
          'Superstar', 'Trinoids', 'Whisper', 'Zarvox', 'Junior', 'Ralph', 'Fred', 'Kathy')


def freier_port(wunsch):
    """Der gewuenschte Port, wenn dort niemand lauscht – sonst ein freier. Ein uebrig gebliebener
    Hilfsdienst aus einem frueheren Lauf (oder einer anderen Installation) wird so nicht fuer den
    eigenen gehalten."""
    try:
        socket.create_connection(('127.0.0.1', wunsch), timeout=0.5).close()
    except OSError:
        return wunsch
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


FILTER = 'highpass=f=200,lowpass=f=3400,dynaudnorm=p=0.5:m=8'
# Fuer Wege ohne Schmalband-Codec (Opus ueber SvxLink, das eigene Funkgeraet): 16 kHz, Sprache bis 7 kHz
RATE_BREIT = 16000
FILTER_BREIT = 'highpass=f=80,lowpass=f=7000,dynaudnorm=p=0.5:m=8'
NEURAL = 'Qwen3: '                       # Vorsilbe der Stimmen aus dem Qwen3-TTS-Dienst


def _roh(text, stimme, tempo, dienst, sprache='de', rate=RATE):
    """Text -> (int16-Array mit ``rate`` Hz, gefiltert und ausgesteuert; ob die neurale Stimme sprach)."""
    grundfilter = FILTER if rate <= RATE else FILTER_BREIT
    filter_kette = grundfilter
    neural = bool(stimme.startswith(NEURAL) and dienst and dienst.starte(warte=False))
    if neural:
        try:
            ton = dienst.sprich(text, stimme[len(NEURAL):], sprache)
        except OSError as fehler:                        # Dienst antwortet mit Fehler: Systemstimme
            dienst.fehler = 'Sprachdienst: %s' % fehler
            neural = False
    if neural:
        # das Modell kennt kein Tempo: gegenueber 165 Woertern/min strecken oder stauchen
        filter_kette = 'atempo=%.2f,%s' % (min(1.3, max(0.8, float(tempo) / 165)), grundfilter)
    else:
        if stimme.startswith(NEURAL):
            stimme = (stimmen(sprache) or [''])[0]        # Dienst nicht bereit: Systemstimme
        with tempfile.TemporaryDirectory() as ordner:
            roh = os.path.join(ordner, 'a.wav')
            befehl = ['say', '-r', str(int(tempo)), '-o', roh, '--data-format=LEI16@22050']
            if stimme:
                befehl += ['-v', stimme]
            subprocess.run(befehl + ['--', text], check=True, timeout=120)
            with open(roh, 'rb') as f:
                ton = f.read()
    # Der Vocoder kennt nur 300-3400 Hz; gleichmaessige Lautstaerke hilft ihm deutlich.
    ffmpeg = subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-af', filter_kette, '-ar', str(rate),
                             '-ac', '1', '-f', 's16le', '-'], input=ton, capture_output=True,
                            check=True, timeout=120)
    return np.frombuffer(ffmpeg.stdout, dtype=np.int16), neural


def sprich(text, stimme='', tempo=165, dienst=None, sprache='de', rate=RATE):
    """Text -> int16-Array (8 kHz, wenn nicht anders verlangt) in einem Stueck, mit Vorlauf."""
    ruhe = np.zeros(rate // 4, dtype=np.int16)          # Vorlauf: Funkgeraete oeffnen verzoegert
    return np.concatenate([ruhe, _roh(text, stimme, tempo, dienst, sprache, rate)[0], ruhe[:rate // 8]])


# ---- Stueckweise Ausgabe: Die neurale Stimme rechnet etwa 0,3 s je Sekunde Ton. Statt auf den
# ganzen Durchgang zu warten, wird Satz fuer Satz erzeugt und der erste sofort ausgegeben.
SATZGRENZE = re.compile(r'(?<=[.!?…:])\s+|\n+')
_erzeugen = threading.Lock()                             # ein Stueck nie doppelt berechnen


def stuecke(text):
    """Zerlegt Text in Sprechstuecke (Saetze). Ein langer erster Satz wird an einem Komma geteilt,
    damit die Ausgabe frueh beginnen kann."""
    teile = [s.strip() for s in SATZGRENZE.split(text) if s.strip()]
    if teile and len(teile[0]) > 110:
        for m in re.finditer(r'(?<=[,;])\s+', teile[0]):
            if m.start() >= 35 and len(teile[0]) - m.end() >= 20:
                teile[:1] = [teile[0][:m.start()], teile[0][m.end():]]
                break
    return teile


def sprich_stueck(text, stimme='', tempo=165, dienst=None, ordner=None, sprache='de', rate=RATE):
    """Ein Sprechstueck als int16-Array. Schon einmal Gesprochenes kommt aus dem Zwischenspeicher
    (nur neurale Stimmen – die Systemstimme ist ohnehin sofort fertig)."""
    datei = None
    if ordner and stimme.startswith(NEURAL):
        marke = '' if sprache == 'de' else sprache + '|'       # deutsche Eintraege bleiben gueltig
        if rate != RATE:
            marke = '%d|%s' % (rate, marke)                     # 8-kHz-Eintraege bleiben gueltig
        name = hashlib.sha1(('%s%s|%s|%s' % (marke, stimme, tempo, text)).encode()).hexdigest()
        datei = os.path.join(ordner, name + '.pcm')
    with _erzeugen:
        if datei and os.path.exists(datei):
            try:
                os.utime(datei)                          # zuletzt Gebrauchtes bleibt am laengsten
                with open(datei, 'rb') as f:
                    return np.frombuffer(f.read(), dtype=np.int16)
            except OSError:
                pass
        pcm, neural = _roh(text, stimme, tempo, dienst, sprache, rate)
        if not neural:                                   # ``say`` endet ohne Pause
            pcm = np.concatenate([pcm, np.zeros(rate // 5, dtype=np.int16)])
        elif datei:
            try:
                os.makedirs(ordner, exist_ok=True)
                with open(datei + '.teil', 'wb') as f:
                    f.write(pcm.tobytes())
                os.replace(datei + '.teil', datei)
                _raeume_auf(ordner)
            except OSError:
                pass
        return pcm


def _raeume_auf(ordner, hoechstens=4000):
    namen = [n for n in os.listdir(ordner) if n.endswith('.pcm')]
    if len(namen) > hoechstens:
        namen.sort(key=lambda n: os.path.getmtime(os.path.join(ordner, n)))
        for n in namen[:len(namen) - hoechstens + 500]:
            os.remove(os.path.join(ordner, n))


# ---- Hilfsdienste (Erkennung, Sprachmodell) duerfen das Programm nie ueberleben. Wird es hart
# beendet (Fenster zu, Absturz, kill -9), raeumt ein kleiner Waechter-Prozess hinter ihm auf:
# Er sieht nach, ob das Hauptprogramm noch lebt, und beendet sonst den Dienst.
_WAECHTER = '''
import os, signal, sys, time
eltern, kind = int(sys.argv[1]), int(sys.argv[2])
def lebt(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
while lebt(eltern) and os.getppid() == eltern:
    if not lebt(kind):
        sys.exit(0)
    time.sleep(1)
for sig, warte in ((signal.SIGTERM, 30), (signal.SIGKILL, 1)):
    try:
        os.kill(kind, sig)
    except OSError:
        break
    for _ in range(warte):
        if not lebt(kind):
            sys.exit(0)
        time.sleep(0.1)
'''


def starte_dienst(befehl):
    """Startet einen Hilfsdienst still im Hintergrund, zusammen mit seinem Waechter."""
    prozess = subprocess.Popen(befehl, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
    try:
        subprocess.Popen([sys.executable, '-c', _WAECHTER, str(os.getpid()), str(prozess.pid)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)          # das Schliessen des Fensters trifft ihn nicht
    except OSError:
        pass                                             # ohne Waechter bleibt das geordnete Beenden
    return prozess


def beende_dienst(prozess, warte=3.0):
    """Beendet einen Hilfsdienst: erst freundlich, nach ``warte`` Sekunden hart."""
    if prozess is None or prozess.poll() is not None:
        return
    prozess.terminate()
    try:
        prozess.wait(timeout=warte)
    except subprocess.TimeoutExpired:
        prozess.kill()
        try:
            prozess.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass


class NeuraleStimme:
    """Startet bei Bedarf den Qwen3-TTS-Dienst (eigene Umgebung .venv-tts) und fragt ihn ab."""

    def __init__(self, wurzel, port=8179):
        self.wurzel, self.port = wurzel, port
        self.python = os.path.join(wurzel, '.venv-tts', 'bin', 'python')
        self.prozess = None
        self.bereit = False
        self.fehler = ''
        self._sperre = threading.Lock()

    def stimmen(self):
        if not os.path.exists(self.python):
            return []
        ordner = os.path.join(self.wurzel, 'voices')
        try:
            return sorted(NEURAL + n[:-4] for n in os.listdir(ordner) if n.endswith('.wav'))
        except OSError:
            return []

    def _antwortet(self):
        try:
            urllib.request.urlopen('http://127.0.0.1:%d/' % self.port, timeout=1).read()
            return True
        except OSError:
            return False

    def starte(self, warte=True):
        """Liefert True, wenn der Dienst antwortet. Das Laden des Modells dauert 10-20 s."""
        if self.bereit and self.prozess and self.prozess.poll() is None:
            return True
        with self._sperre:                               # nie zwei Dienste gleichzeitig starten
            if not (self.prozess and self.prozess.poll() is None):
                self.bereit = False
                if not os.path.exists(self.python):
                    self.fehler = 'Umgebung .venv-tts fehlt'
                    return False
                self.port = freier_port(self.port)
                self.prozess = starte_dienst(
                    [self.python, os.path.join(self.wurzel, 'gamemaster', 'tts_service.py'), str(self.port)])
        for _ in range(360 if warte else 1):
            if self.prozess.poll() is not None:
                self.fehler = 'Sprachdienst ist abgestürzt'
                return False
            if self._antwortet():
                self.bereit, self.fehler = True, ''
                return True
            if warte:
                time.sleep(0.5)
        self.fehler = 'Sprachmodell lädt noch'
        return False

    def sprich(self, text, stimme, sprache='de'):
        anfrage = urllib.request.Request(
            'http://127.0.0.1:%d/sprich' % self.port,
            data=json.dumps({'text': text, 'stimme': stimme, 'sprache': sprache}).encode())
        with urllib.request.urlopen(anfrage, timeout=300) as antwort:
            return antwort.read()

    def stopp(self):
        beende_dienst(self.prozess)


def teile_text(text, max_zeichen):
    """Zerlegt langen Text an Satzgrenzen in Durchgaenge."""
    saetze = [s.strip() for s in re.split(r'(?<=[.!?…])\s+|\n+', text) if s.strip()]
    teile, aktuell = [], ''
    for satz in saetze:
        if aktuell and len(aktuell) + len(satz) + 1 > max_zeichen:
            teile.append(aktuell)
            aktuell = satz
        else:
            aktuell = (aktuell + ' ' + satz).strip()
    if aktuell:
        teile.append(aktuell)
    return teile


def wav_bytes(pcm, rate=RATE):
    puffer = io.BytesIO()
    with wave.open(puffer, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(np.asarray(pcm, dtype=np.int16).tobytes())
    return puffer.getvalue()


# --------------------------------------------------------------------------- Eingabe
# Was Whisper bei Rauschen oder Stille gern erfindet
ERFUNDEN = ('untertitel', 'amara.org', 'vielen dank fürs zuschauen', 'copyright', 'swr', 'zdf',
            'bis zum nächsten mal', '[musik]', '(musik)', '♪',
            'thank you for watching', 'thanks for watching', 'subtitles by', 'please subscribe', '[music]')


def fuer_erkennung(pcm8k):
    """8-kHz-Aufnahme fuer Whisper aufbereiten: Stille stutzen, aussteuern, sauber auf 16 kHz umrechnen.

    Lange Stille vor dem ersten Wort und die Spiegelfrequenzen einer bloss linearen Verdopplung
    liessen kurze Funksprueche entgleisen ('Nimm Kabel' -> 'Nimk habi', 'Gehe nach Osten' -> 'Ég gehir nach often').
    """
    pcm = np.asarray(pcm8k, dtype=np.float32)
    betrag = np.abs(pcm)
    laut = np.where(betrag > 0.03 * betrag.max())[0]
    rand = RATE // 5                                    # 0,2 s Luft davor und danach
    pcm = pcm[max(0, laut[0] - rand): laut[-1] + rand]
    pcm = pcm * (20000.0 / np.abs(pcm).max())
    # bandbegrenzt verdoppeln: Spektrum oberhalb von 4 kHz bleibt leer
    spektrum = np.fft.rfft(pcm)
    breit = np.zeros(len(pcm) + 1, dtype=complex)
    breit[:len(spektrum)] = spektrum
    pcm16 = np.fft.irfft(breit, 2 * len(pcm)) * 2
    return np.clip(pcm16, -32767, 32767).astype(np.int16)


class Erkennung:
    """Haelt einen whisper-server mit geladenem Modell bereit (spart 2 s je Durchgang)."""

    def __init__(self, modell, port=8178):
        self.modell = modell
        self.port = port
        self.prozess = None
        self.fehler = ''
        self.antwortet = False                   # Modell geladen, der Dienst nimmt Anfragen an

    @property
    def verfuegbar(self):
        return bool(shutil.which('whisper-server')) and os.path.exists(self.modell)

    def starte(self):
        if self.prozess and self.prozess.poll() is None:
            return True
        if not self.verfuegbar:
            self.fehler = 'whisper-server oder Modell fehlt'
            return False
        self.port = freier_port(self.port)
        self.antwortet = False
        self.prozess = starte_dienst(
            ['whisper-server', '-m', self.modell, '-l', 'de', '--host', '127.0.0.1',
             '--port', str(self.port), '-nt', '-sns'])
        for _ in range(120):                              # Modell laden dauert ein paar Sekunden
            if self.prozess.poll() is not None:
                self.fehler = 'whisper-server ist abgestürzt'
                return False
            try:
                urllib.request.urlopen('http://127.0.0.1:%d/' % self.port, timeout=1).read()
                self.fehler = ''
                self.antwortet = True
                return True
            except OSError:
                time.sleep(0.5)
        self.fehler = 'whisper-server antwortet nicht'
        return False

    def stopp(self):
        beende_dienst(self.prozess)

    def erkenne(self, pcm8k, hinweis='', sprache='de'):
        """int16-Array (8 kHz) -> erkannter Text ('' bei Stille oder Fehler)."""
        if not self.starte():
            return ''
        pcm = np.asarray(pcm8k, dtype=np.float32)
        spitze = float(np.abs(pcm).max()) if len(pcm) else 0.0
        if spitze < 200:
            return ''
        pcm16 = fuer_erkennung(pcm)
        felder = {'temperature': '0.0', 'response_format': 'json', 'language': sprache, 'prompt': hinweis}
        grenze = uuid.uuid4().hex
        teile = []
        for name, wert in felder.items():
            teile.append(('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n'
                          % (grenze, name, wert)).encode())
        teile.append(('--%s\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\n'
                      'Content-Type: audio/wav\r\n\r\n' % grenze).encode())
        teile.append(wav_bytes(pcm16, 16000))
        teile.append(('\r\n--%s--\r\n' % grenze).encode())
        anfrage = urllib.request.Request(
            'http://127.0.0.1:%d/inference' % self.port, data=b''.join(teile),
            headers={'Content-Type': 'multipart/form-data; boundary=' + grenze})
        try:
            with urllib.request.urlopen(anfrage, timeout=60) as antwort:
                text = json.loads(antwort.read()).get('text', '')
        except (OSError, ValueError) as fehler:
            self.fehler = 'Erkennung fehlgeschlagen: %s' % fehler
            return ''
        text = ' '.join(text.split())
        if any(e in text.lower() for e in ERFUNDEN):
            return ''
        return text


# --------------------------------------------------------------------------- Befehl
FUNKFLOSKELN = set('hier bitte kommen danke hallo guten abend also jetzt nochmal einmal dann aber oder '
                   'eine einen einer diese dieser dieses mein dein euch alle zusammen gerne '
                   'this please thanks thank hello good evening well again then that these your everybody '
                   'station calling copy roger there here'.split())


# ---- Gespraech oder Spielbefehl? -------------------------------------------------------------
# Auf dem Kanal wird nicht nur gespielt: Die Runde beraet sich, gruesst, gibt Rapporte. Solche
# Durchgaenge sollen weder als Zug gewertet noch mit "nicht verstanden" beantwortet werden.
BUCHSTABIERT = set('alfa alpha bravo charlie delta echo foxtrot foxtrott golf hotel india juliett juliet kilo lima mike '
                   'november oscar papa quebec romeo sierra tango uniform victor whiskey whisky xray yankee zulu '
                   'null eins zwei drei vier fünf sechs sieben acht neun zero one two three four five six seven eight '
                   'nine niner portabel portable mobil mobile'.split())
ANREDE_SPIEL = re.compile(r'\b(spielleiter|spielleitung|game ?master|befehl|kommando|command)\b')
GESPRAECH = re.compile(
    r'\b(was meinst du|was meint ihr|meinst du|meint ihr|was denkst du|was denkt ihr|sollen wir|wollen wir|sollten wir|'
    r'wie wäre es|ich glaube|ich denke|ich meine|weiß jemand|hat jemand|wer hat|wie geht es|wie gehts|hörst du mich|'
    r'hört ihr mich|wie ist mein|rapport|mein standort|mein name|dein name|das wetter|bis später|bis morgen|bis zum nächsten|'
    r'gute nacht|guten appetit|schönen abend|vielen dank für|danke für|gern geschehen|tschüss|'
    r'what do you think|do you think|should we|shall we|how about|i think|i guess|i believe|does anyone|has anyone|'
    r'who has|how are you|do you copy|can you hear|how is my|signal report|my location|my name|your name|the weather|'
    r'see you|good night|have a nice|thanks for|thank you for|you are welcome|goodbye)\b')
KENNER = re.compile(r'\b[a-z]{1,2}[0-9][a-z]{1,4}\b')


def gespraech(text, spiel, befehl, eigene=()):
    """Ob ein Funkspruch eher ein Gespraech unter den Teilnehmern ist als eine Anweisung ans Spiel.

    Liefert den Grund als kurzes Wort ('' = Spielbefehl): 'rufzeichen' (an eine andere Station
    gerichtet), 'wendung' (Frage oder Plauderei), 'viel_text' (langer Durchgang mit kaum
    Spielwoertern). Vorsichtig ausgelegt: Im Zweifel bleibt es ein Befehl. ``eigene`` sind die
    Rufzeichen, die keine Anrede eines Dritten sind (Absender, Spielleiter).
    """
    klein = ' '.join(re.findall(r'[0-9a-zäöüß]+', (text or '').lower()))
    if not klein or ANREDE_SPIEL.search(klein):
        return ''                                        # ausdruecklich ans Spiel gerichtet
    eigene = {e.lower() for e in eigene if e}
    fremde = {k for k in KENNER.findall(klein) if k not in eigene}
    vokabular, aliase = spiel.vokabular(), spiel.aliase()
    floskeln = FUNKFLOSKELN | spiel.fuellwoerter() | BUCHSTABIERT
    inhalt = [w for w in klein.split() if len(w) >= 3 and not w.isdigit() and w not in floskeln and not KENNER.fullmatch(w)]
    treffer = [w for w in inhalt if aliase.get(spiel.normalisiere(w), spiel.normalisiere(w)) in vokabular]
    zuege = len((befehl or '').split())
    if fremde and len(inhalt) > max(3, 2 * zuege):
        return 'rufzeichen'                              # "DL1ABC von DJ0SH, ..." und dann kein blosser Befehl
    if GESPRAECH.search(klein):
        return 'wendung'
    if not befehl:
        return 'viel_text' if len(inhalt) >= 5 else ''   # kurzer Rest ohne Befehl: wohl ein verhoerter Zug
    if len(inhalt) >= 9 and len(treffer) * 4 < len(inhalt):
        return 'viel_text'
    return ''


def befehl_aus_funkspruch(text, spiel):
    """Filtert aus einem Funkspruch die Woerter, die das Spiel versteht.

    'Hier ist DK1FO, ich nehme, äh, nimm bitte die Lampe, kommen' -> 'nimm lampe'
    """
    import difflib
    vokabular = spiel.vokabular()
    if not vokabular:
        return text.strip()
    schluss, einzeln, aliase = spiel.schlusswoerter(), spiel.einzelwoerter(), spiel.aliase()
    lange = [w for w in vokabular if len(w) >= 4]
    floskeln = FUNKFLOSKELN | spiel.fuellwoerter()
    roh = re.findall(r'[0-9A-Za-zÄÖÜäöüß]+', text)
    # Betriebsfloskel am Ende ("… take lamp, over") zaehlt nicht als Befehl – ausser sie steht allein
    ende = spiel.schlussfloskeln() if hasattr(spiel, 'schlussfloskeln') else set()
    while len(roh) > 1 and roh[-1].lower() in ende:
        roh.pop()
    behalten = []                                   # (wort, art)
    for wort in roh:
        w = spiel.normalisiere(wort)
        w = aliase.get(w, w)
        if w.isdigit() and w in vokabular:
            behalten.append((w, 'wort'))            # die Zahl ist selbst der Befehl (Zahlenraten)
            continue
        if w.isdigit():
            # Ziffern stecken auch in Rufzeichen: nur direkt nach einem Befehlswort oder allein
            if (behalten and behalten[-1][1] == 'wort') or len(roh) <= 3:
                behalten.append((w, 'zahl'))
            continue
        if w in einzeln:
            behalten.append((w, 'einzeln'))
            continue
        if w in schluss:
            behalten.append((w, 'schluss'))
            continue
        if w not in vokabular:
            # leicht verhoerte Woerter ('nehm', 'Zerg') dem aehnlichsten bekannten zuordnen
            nah = difflib.get_close_matches(w, lange, n=1, cutoff=0.85) if len(w) >= 4 and w not in floskeln else []
            if not nah:
                continue
            w = nah[0]
        # Selbstkorrektur ("ich nehme, aeh, nimm ..."): von gleichartigen Nachbarn zaehlt der letzte
        art = spiel.wortart(w)
        if art and behalten and behalten[-1][1] == 'wort' and spiel.wortart(behalten[-1][0]) == art:
            behalten.pop()
        behalten.append((w, 'wort'))
    hat_wort = any(art == 'wort' for _, art in behalten)
    if hat_wort:
        letzter = max(i for i, (_, art) in enumerate(behalten) if art in ('wort', 'zahl'))
        behalten = [(w, art) for i, (w, art) in enumerate(behalten)
                    if art in ('wort', 'zahl') or (art == 'schluss' and i > letzter)]
    else:
        behalten = [(w, art) for w, art in behalten if art in ('einzeln', 'zahl')][:1]
    return ' '.join(w for w, _ in behalten)
