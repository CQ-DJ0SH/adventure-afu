"""Ein echtes Funkgeraet als Weg auf die Frequenz: Fernsteuerung ueber tmv71-remote.

tmv71-remote (https://github.com/CQ-DJ0SH/tmv71-remote) laeuft auf einem Raspberry Pi am
Kenwood TM-V71 und bietet im Heimnetz:
- Ton in beide Richtungen ueber WebRTC (Opus): POST /api/webrtc/offer tauscht Angebot und Antwort
- die Sendetaste: POST /api/ptt {"transmit": true|false, "client": Kennung}
- den Zustand des Geraets: GET /api/status und laufend ueber den WebSocket /ws
  (Frequenzen, Rauschsperre, Sendezustand)

Der WebSocket muss offen bleiben: Ohne einen Teilnehmer dort laesst die Fernsteuerung die
Sendetaste nach vier Sekunden von selbst los (Schutz gegen haengende Sender).

Der Spielleiter verhaelt sich wie ein Browserfenster dieser Fernsteuerung: Er hoert den
Empfangston mit und drueckt zum Senden die Sendetaste. Wer spricht, weiss ein FM-Geraet nicht;
ein Durchgang beginnt, sobald Sprache zu hoeren ist, und endet nach einer kurzen Pause.
"""
import asyncio
import collections
import fractions
import itertools
import json
import os
import ssl
import threading
import time
import urllib.request

import numpy as np

RATE = 8000
RAHMEN = 160                 # 20 ms
RATE_TX = 16000              # gesendet wird breitbandiger als empfangen
RAHMEN_TX = 320
VORLAUF = 10                 # Rahmen vor dem Ansprechen, damit der Wortanfang nicht fehlt
ANSPRECHEN = 3               # so viele laute Rahmen in Folge beginnen einen Durchgang
RX_PAUSE = 0.9               # so lange leise: Durchgang zu Ende
RX_HOECHSTENS = 90.0         # offene Rauschsperre ohne Signal: nach dieser Zeit abschneiden
NACH_SENDEN = 0.6            # so lange nach der eigenen Sendung nichts werten (Relais-Abfall)
VORRAT = 5                   # Rahmen, die beim Senden hoechstens auf Vorrat liegen

try:                                               # WebRTC ist nur fuer diesen Weg noetig
    import aiortc
    import websockets
    from av import AudioFrame
    from av.audio.resampler import AudioResampler
except Exception:                                  # noqa: BLE001 – fehlt oder laesst sich nicht laden
    aiortc = None


class PcmCodec:
    """Kein eigener Codec: 20-ms-Stuecke aus PCM; Opus macht WebRTC. Schnittstelle wie der DMR-Vocoder.
    Gesendet wird mit 16 kHz (Sprache bis 7 kHz), empfangen mit 8 kHz – mehr braucht die Erkennung nicht."""
    name = 'PCM → Opus (WebRTC)'
    verfuegbar = aiortc is not None
    rate = RATE_TX                           # Abtastrate, mit der kodiere() den Ton erwartet
    stille = bytes(RAHMEN_TX * 2)

    def kodiere(self, pcm, rate=None):
        stueck = (rate or self.rate) // 50               # 20 ms
        pcm = np.ascontiguousarray(pcm, dtype=np.int16)
        rest = -len(pcm) % stueck
        if rest:
            pcm = np.concatenate([pcm, np.zeros(rest, dtype=np.int16)])
        return [pcm[i:i + stueck].tobytes() for i in range(0, len(pcm), stueck)]

    def neuer_dekoder(self):
        return self

    @staticmethod
    def dekodiere(rahmen):
        """Ein Stueck als 8-kHz-Ton (16-kHz-Stuecke werden halbiert)."""
        pcm = np.frombuffer(rahmen, dtype=np.int16)
        if len(pcm) == RAHMEN_TX:
            pcm = ((pcm[0::2].astype(np.int32) + pcm[1::2]) // 2).astype(np.int16)
        return pcm.copy()


class Durchgangsempfang:
    def __init__(self, quelle, ziel):
        self.quelle = quelle
        self.ziel = ziel
        self.pcm = []
        self.beginn = time.time()
        self.zuletzt = time.monotonic()


class FunkNetz:
    """Ein Thread mit eigener asyncio-Schleife fuer WebRTC und Zustand; Senden laeuft im Aufrufer."""
    QUELLE = 'FUNK'

    def __init__(self, codec, melde):
        self.diagnose = {'pakete': 0, 'zeit': 0.0, 'quelle': 0, 'ziel': 0, 'grund': ''}
        self.codec = codec
        self.melde = melde                     # melde(art, **daten) -> Spielleiter
        self.zustand = 'getrennt'
        self.fehler = ''
        self.sendefehler = ''
        self.frequenz = ''                     # Sendefrequenz als Text, fuer die Anzeige
        self.geraet = {}                       # letzter Zustand des Geraets
        self.pegel = 0.0                       # Lautstaerke des Empfangstons (Effektivwert, geglaettet)
        self.vorlauf = 0.5
        self._thread = None
        self._stopp = threading.Event()
        self._sendesperre = threading.Lock()
        self._kunde = 'gamemaster-' + os.urandom(4).hex()
        self._tx = collections.deque()         # 20-ms-Stuecke, die auf die Sendespur warten
        self._tx_geholt = 0.0                  # wann die Sendespur zuletzt ein Stueck abgeholt hat
        self._rx = None
        self._sperre_bis = 0.0
        self.sendet = False
        self.abbruch = threading.Event()       # laufenden Durchgang vorzeitig beenden

    # ------------------------------------------------------------ Verbindung
    def verbinde(self, adresse, schwelle=300, vorlauf=0.5):
        """adresse: Rechner[:Port] oder ganze Adresse von tmv71-remote; schwelle: ab diesem Pegel gilt der
        Empfangston als Sprache; vorlauf: Sekunden zwischen Sendetaste und erstem Wort."""
        self.trenne()
        adresse = adresse.strip().rstrip('/')
        self.basis = adresse if '://' in adresse else 'https://' + adresse
        self.schwelle = float(schwelle)
        self.vorlauf = max(0.0, min(float(vorlauf), 3.0))
        self.diagnose = {'pakete': 0, 'zeit': 0.0, 'quelle': 0, 'ziel': 0, 'grund': ''}
        self._stopp.clear()
        self._thread = threading.Thread(target=self._lauf, name='funk-netz', daemon=True)
        self._thread.start()

    def trenne(self):
        self._stopp.set()
        self.abbruch.set()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=6)
        self._thread = None
        self._setze('getrennt')

    def _setze(self, zustand, fehler=''):
        if (zustand, fehler) != (self.zustand, self.fehler):
            self.zustand, self.fehler = zustand, fehler
            self.melde('verbindung', zustand=zustand, fehler=fehler)

    @property
    def verbunden(self):
        return self.zustand == 'verbunden'

    @property
    def kanal_belegt(self):
        """Erst hoeren, dann senden: belegt, solange jemand spricht oder die Rauschsperre offen ist."""
        fremd = bool(self.geraet.get('transmitting')) and not self.sendet     # jemand sendet am Geraet selbst
        return self._rx is not None or fremd or self._rauschsperre_offen()

    def _rauschsperre_offen(self):
        g = self.geraet
        try:
            return bool(g['bands'][g.get('ptt_band', 0)]['squelch_open'])
        except (KeyError, IndexError, TypeError):
            return False

    def _tls(self):
        """Das Zertifikat von tmv71-remote ist selbst ausgestellt (Heimnetz) und wird nicht geprueft."""
        if not self.basis.startswith('https'):
            return None
        kontext = ssl.create_default_context()
        kontext.check_hostname = False
        kontext.verify_mode = ssl.CERT_NONE
        return kontext

    def _http(self, pfad, daten=None, warte=6):
        """Anfrage an tmv71-remote."""
        anfrage = urllib.request.Request(
            self.basis + pfad, data=None if daten is None else json.dumps(daten).encode(),
            headers={'Content-Type': 'application/json'}, method='GET' if daten is None else 'POST')
        with urllib.request.urlopen(anfrage, timeout=warte, context=self._tls()) as antwort:
            return json.loads(antwort.read() or b'{}')

    def _lauf(self):
        warte = 3.0
        while not self._stopp.is_set():
            endgueltig = False
            try:
                if aiortc is None:
                    raise Abgelehnt('WebRTC-Bibliothek fehlt (zsh install.command)', True)
                asyncio.run(self._sitzung())
            except OSError as fehler:
                self._setze('fehler', 'Netzwerk: %s' % fehler)
            except Abgelehnt as fehler:
                self._setze('fehler', str(fehler))
                endgueltig = fehler.endgueltig
            except Exception as fehler:                # nie still sterben: melden und neu verbinden
                self._setze('fehler', 'Interner Fehler im Empfang: %r' % fehler)
            finally:
                self._rx_ende()
            if endgueltig or self._stopp.wait(warte):
                break
            warte = min(warte * 2, 60)
        if self.zustand != 'fehler' or self._stopp.is_set():
            self._setze('getrennt')

    def _merke_zustand(self, stand):
        self.geraet = stand
        try:
            band = stand['bands'][stand.get('ptt_band', 0)]
            hz = band.get('tx_freq') or band['rx_freq'] + {1: 1, 2: -1}.get(band.get('shift', 0), 0) * band.get('offset', 0)
            text = '%.4f' % (hz / 1e6)
            self.frequenz = (text[:-1] if text.endswith('0') else text) + ' MHz'
        except (KeyError, IndexError, TypeError):
            self.frequenz = ''

    async def _zustandskanal(self):
        """Der WebSocket /ws: jede Aenderung am Geraet kommt als ganzer Zustand."""
        adresse = 'ws' + self.basis[4:] + '/ws'
        async with websockets.connect(adresse, ssl=self._tls(), open_timeout=8) as kanal:
            async for text in kanal:
                self._merke_zustand(json.loads(text))

    async def _sitzung(self):
        self._setze('verbinde')
        schleife = asyncio.get_running_loop()
        stand = await schleife.run_in_executor(None, self._http, '/api/status')
        if not stand.get('connected'):
            raise Abgelehnt('Die Fernsteuerung erreicht das Funkgerät nicht (%s)' % (stand.get('error') or 'ausgeschaltet?'))
        self._merke_zustand(stand)
        ton = await schleife.run_in_executor(None, self._http, '/api/audio/status')
        if ton.get('enabled') is False:
            raise Abgelehnt('In der Fernsteuerung ist der Ton ausgeschaltet', True)
        pc = aiortc.RTCPeerConnection()
        aufgaben = [asyncio.ensure_future(self._zustandskanal())]
        try:
            pc.addTrack(_Sendespur(self))

            @pc.on('track')
            def _spur(spur):
                if spur.kind == 'audio':
                    aufgaben.append(asyncio.ensure_future(self._empfang(spur)))

            await pc.setLocalDescription(await pc.createOffer())
            while pc.iceGatheringState != 'complete':
                await asyncio.sleep(0.05)
            antwort = await schleife.run_in_executor(
                None, self._http, '/api/webrtc/offer',
                {'sdp': pc.localDescription.sdp, 'type': pc.localDescription.type, 'client': self._kunde}, 15)
            await pc.setRemoteDescription(aiortc.RTCSessionDescription(sdp=antwort['sdp'], type=antwort['type']))
            ende = time.monotonic() + 12
            while pc.connectionState != 'connected':
                if pc.connectionState in ('failed', 'closed') or time.monotonic() > ende:
                    raise Abgelehnt('Die Tonverbindung zur Fernsteuerung kommt nicht zustande')
                if self._stopp.is_set():
                    return
                await asyncio.sleep(0.1)
            self._setze('verbunden')
            while not self._stopp.is_set():
                await asyncio.sleep(0.2)
                if pc.connectionState in ('failed', 'closed'):
                    raise Abgelehnt('Die Tonverbindung zur Fernsteuerung ist abgerissen')
                if aufgaben[0].done():
                    fehler = aufgaben[0].exception()
                    raise Abgelehnt('Der Zustandskanal der Fernsteuerung ist abgerissen%s'
                                    % (': %s' % fehler if fehler else ''))
                if not self.geraet.get('connected'):
                    raise Abgelehnt('Die Fernsteuerung hat das Funkgerät verloren')
        finally:
            if self.sendet:                            # nie mit gedrueckter Sendetaste gehen
                try:
                    await schleife.run_in_executor(None, self._taste, False)
                except OSError:
                    pass
            for aufgabe in aufgaben:
                aufgabe.cancel()
            await asyncio.gather(*aufgaben, return_exceptions=True)
            await pc.close()

    # ---------------------------------------------------------------- Empfang
    async def _empfang(self, spur):
        """Empfangston: nach 8 kHz umrechnen und an der Lautstaerke in Durchgaenge teilen."""
        umsetzer = AudioResampler(format='s16', layout='mono', rate=RATE)
        rest = np.zeros(0, dtype=np.int16)
        vorlauf = collections.deque(maxlen=VORLAUF)
        laut = 0
        while True:
            try:
                bild = await spur.recv()
            except Exception:                          # Spur beendet
                return
            for stueck in umsetzer.resample(bild):
                rest = np.concatenate([rest, stueck.to_ndarray().reshape(-1).astype(np.int16)])
            while len(rest) >= RAHMEN:
                rahmen, rest = rest[:RAHMEN], rest[RAHMEN:]
                jetzt = time.monotonic()
                if self.sendet or jetzt < self._sperre_bis:
                    vorlauf.clear()
                    laut = 0
                    self._rx_ende()
                    continue
                pegel = float(np.sqrt(np.mean(rahmen.astype(np.float32) ** 2)))
                self.pegel += (pegel - self.pegel) * 0.1
                ist_laut = pegel >= self.schwelle
                rx = self._rx
                if rx is None:
                    vorlauf.append(rahmen)
                    laut = laut + 1 if ist_laut else 0
                    if laut >= ANSPRECHEN:
                        rx = self._rx = Durchgangsempfang(self.QUELLE, self.frequenz)
                        rx.pcm.extend(vorlauf)
                        vorlauf.clear()
                        laut = 0
                        self.melde('rx_beginn', quelle=rx.quelle, ziel=rx.ziel)
                    continue
                rx.pcm.append(rahmen)
                if ist_laut:
                    rx.zuletzt = jetzt
                self.diagnose = {'pakete': self.diagnose['pakete'] + 1, 'zeit': time.time(),
                                 'quelle': self.QUELLE, 'ziel': self.frequenz, 'grund': ''}
                zu_lang = len(rx.pcm) * 0.02 > RX_HOECHSTENS
                if zu_lang:
                    self.melde('hinweis', text='Vom Funkgerät kommt dauernd Ton: Die Rauschsperre ist offen oder die '
                                               'Ansprechschwelle zu niedrig.')
                if jetzt - rx.zuletzt > RX_PAUSE or zu_lang:
                    del rx.pcm[max(1, len(rx.pcm) - int((RX_PAUSE - 0.2) / 0.02)):]      # die Stille am Ende weg
                    self._rx_ende()

    def _rx_ende(self):
        rx, self._rx = self._rx, None
        if rx:
            self.melde('rx_ende', quelle=rx.quelle, ziel=rx.ziel, pcm=rx.pcm, beginn=rx.beginn)

    # ----------------------------------------------------------------- Senden
    def _taste(self, an):
        """Sendetaste druecken oder loslassen. Loslassen wird hartnaeckiger versucht: Ein haengender
        Sender ist schlimmer als eine ausgefallene Sendung."""
        versuche = 2 if an else 4
        for nr in range(versuche):
            try:
                return self._http('/api/ptt', {'transmit': bool(an), 'client': self._kunde}, 4)
            except OSError:
                if nr == versuche - 1:
                    raise
                time.sleep(0.3)

    def sende(self, rahmen):
        """Drueckt die Sendetaste, spricht einen Durchgang in Echtzeit und laesst wieder los.
        Liefert False bei Abbruch oder Fehler."""
        if not self.verbunden:
            return False
        with self._sendesperre:
            self.abbruch.clear()
            self.sendefehler = ''
            self._tx.clear()
            fertig = True
            try:
                self._taste(True)
                self.sendet = True
                self._tx_geholt = time.monotonic()
                vorlauf = [PcmCodec.stille] * round(self.vorlauf / 0.02)       # Sender und Relais brauchen einen Moment
                for ton in itertools.chain(vorlauf, rahmen):
                    if self.abbruch.is_set():
                        fertig = False
                        break
                    while len(self._tx) >= VORRAT:         # die Sendespur gibt den Takt vor
                        if not self.verbunden or time.monotonic() - self._tx_geholt > 2:
                            raise OSError('die Tonverbindung nimmt nichts mehr an')
                        time.sleep(0.004)
                    self._tx.append(ton)
                if fertig:
                    ende = time.monotonic() + 1
                    while self._tx and time.monotonic() < ende:
                        time.sleep(0.01)
                    time.sleep(0.4)                        # was noch unterwegs ist, soll mit hinaus
            except OSError as fehler:
                self.sendefehler = 'Netzwerk: %s' % fehler
                fertig = False
            finally:
                self._tx.clear()
                try:
                    self._taste(False)
                except OSError as fehler:
                    self.sendefehler = 'Sendetaste ließ sich nicht lösen: %s' % fehler
                    self.melde('hinweis', text='Achtung: ' + self.sendefehler)
                    fertig = False
                self._sperre_bis = time.monotonic() + NACH_SENDEN
                self.sendet = False
            return fertig


if aiortc is not None:
    class _Sendespur(aiortc.MediaStreamTrack):
        """Ausgehende Tonspur: alle 20 ms ein Stueck aus der Warteschlange, sonst Stille."""
        kind = 'audio'

        def __init__(self, netz):
            super().__init__()
            self._netz = netz
            self._pts = 0
            self._start = None

        async def recv(self):
            schleife = asyncio.get_running_loop()
            if self._start is None:
                self._start = schleife.time()
            else:
                await asyncio.sleep(max(0.0, self._start + self._pts / RATE_TX - schleife.time()))
            netz = self._netz
            try:
                daten = netz._tx.popleft()
                netz._tx_geholt = time.monotonic()
            except IndexError:
                daten = PcmCodec.stille
                if netz.sendet:
                    netz._tx_geholt = time.monotonic()
            werte = np.frombuffer(daten, dtype=np.int16)
            if len(werte) == RAHMEN:                       # 8-kHz-Stueck: auf die Rate der Spur bringen
                werte = np.repeat(werte, 2)
            bild = AudioFrame.from_ndarray(werte.reshape(1, -1), format='s16', layout='mono')
            bild.sample_rate = RATE_TX
            bild.pts = self._pts
            bild.time_base = fractions.Fraction(1, RATE_TX)
            self._pts += RAHMEN_TX
            return bild


class Abgelehnt(Exception):
    def __init__(self, text, endgueltig=False):
        super().__init__(text)
        self.endgueltig = endgueltig
