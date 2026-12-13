"""Anmeldung und Sprachverkehr an einem SvxReflector (SvxLink-Netz, darueber auch EchoLink).

Das Programm meldet sich wie ein SvxLink-Knoten an (Reflector-Protokoll Version 2):
TCP: MsgProtoVer -> MsgAuthChallenge -> MsgAuthResponse (HMAC-SHA1 aus Schluessel und
Challenge) -> MsgAuthOk -> MsgServerInfo -> MsgNodeInfo, MsgSelectTG.
Sprache laeuft ueber UDP am selben Port: je Paket ein Opus-Rahmen von 20 ms, das Ende
eines Durchgangs meldet MsgUdpFlushSamples. Wer spricht, sagt der Reflector ueber TCP
(MsgTalkerStart / MsgTalkerStop) – das ist das Rufzeichen des Knotens, nicht das eines
einzelnen EchoLink-Teilnehmers dahinter.

EchoLink-Teilnehmer erreichen das Spiel ueber einen SvxLink-Knoten mit EchoLink-Modul,
der am selben Reflector in derselben Sprechgruppe haengt.
"""
import ctypes
import ctypes.util
import hashlib
import hmac
import json
import select
import socket
import struct
import threading
import time

import numpy as np

PORT = 5300
RATE = 8000
RAHMEN = 160                 # 20 ms
RAHMEN_ZEIT = 0.020
TCP_HERZSCHLAG = 10.0        # so oft melden wir uns ueber TCP
TCP_AUSFALL = 25.0           # der Reflector meldet sich alle 10 s
UDP_HERZSCHLAG = 15.0
RX_AUSFALL = 0.6             # so lange ohne Paket: Durchgang zu Ende

# Nachrichtentypen (ReflectorMsg.h)
T_HERZ, T_PROTO, T_HERAB, T_AUFGABE, T_ANTWORT, T_OK, T_FEHLER = 1, 5, 6, 10, 11, 12, 13
T_SERVER, T_BEGINN, T_ENDE, T_WAHL, T_KNOTEN = 100, 104, 105, 106, 111
U_HERZ, U_TON, U_SCHLUSS, U_FERTIG = 1, 101, 102, 103


# --------------------------------------------------------------------- Opus
def _lade_opus():
    namen = [ctypes.util.find_library('opus'), '/opt/homebrew/lib/libopus.dylib',
             '/usr/local/lib/libopus.dylib', 'libopus.so.0']
    for name in namen:
        if not name:
            continue
        try:
            lib = ctypes.CDLL(name)
        except OSError:
            continue
        lib.opus_encoder_create.restype = ctypes.c_void_p
        lib.opus_encoder_create.argtypes = [ctypes.c_int32, ctypes.c_int, ctypes.c_int,
                                            ctypes.POINTER(ctypes.c_int)]
        lib.opus_encoder_ctl.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.opus_encode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int,
                                    ctypes.c_void_p, ctypes.c_int32]
        lib.opus_encoder_destroy.argtypes = [ctypes.c_void_p]
        lib.opus_decoder_create.restype = ctypes.c_void_p
        lib.opus_decoder_create.argtypes = [ctypes.c_int32, ctypes.c_int, ctypes.POINTER(ctypes.c_int)]
        lib.opus_decode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int32,
                                    ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        lib.opus_decoder_destroy.argtypes = [ctypes.c_void_p]
        return lib
    return None


class OpusCodec:
    """PCM <-> Opus-Rahmen von 20 ms; dieselbe Schnittstelle wie der DMR-Vocoder.

    Gesendet wird mit 16 kHz (Sprache bis 7 kHz) – so rechnet auch SvxLink. Empfangenes wird
    direkt nach 8 kHz dekodiert, mehr braucht die Erkennung nicht: Opus-Pakete sind von der
    Abtastrate unabhaengig.
    """
    name = 'Opus (libopus)'
    rate = 16000                             # Abtastrate, mit der kodiere() den Ton erwartet
    VOIP, BITRATE_SETZEN = 2048, 4002

    def __init__(self):
        self.lib = _lade_opus()
        self.verfuegbar = self.lib is not None
        self.stille = self.kodiere(np.zeros(self.rate // 50, dtype=np.int16))[0] if self.verfuegbar else b''

    def kodiere(self, pcm, rate=None):
        """int16-Array (16 kHz, oder ``rate``) -> Liste von Opus-Rahmen (bytes)."""
        if not self.verfuegbar:
            raise RuntimeError('Opus-Bibliothek fehlt (brew install opus)')
        rate = rate or self.rate
        RAHMEN = rate // 50                              # 20 ms
        fehler = ctypes.c_int(0)
        enc = self.lib.opus_encoder_create(rate, 1, self.VOIP, ctypes.byref(fehler))
        if not enc:
            raise RuntimeError('Opus-Kodierer: Fehler %d' % fehler.value)
        try:
            self.lib.opus_encoder_ctl(enc, self.BITRATE_SETZEN, ctypes.c_int32(20000 if rate <= RATE else 28000))
            pcm = np.ascontiguousarray(pcm, dtype=np.int16)
            rest = -len(pcm) % RAHMEN
            if rest:
                pcm = np.concatenate([pcm, np.zeros(rest, dtype=np.int16)])
            puffer = ctypes.create_string_buffer(1500)
            rahmen = []
            for i in range(0, len(pcm), RAHMEN):
                stueck = pcm[i:i + RAHMEN]
                n = self.lib.opus_encode(enc, stueck.ctypes.data, RAHMEN, puffer, len(puffer))
                if n < 0:
                    raise RuntimeError('Opus-Kodierer: Fehler %d' % n)
                rahmen.append(puffer.raw[:n])
            return rahmen
        finally:
            self.lib.opus_encoder_destroy(enc)

    def neuer_dekoder(self):
        if not self.verfuegbar:
            raise RuntimeError('Opus-Bibliothek fehlt (brew install opus)')
        return OpusDekoder(self.lib)


class OpusDekoder:
    """Ein Dekoder je empfangenem Durchgang."""

    def __init__(self, lib):
        self.lib = lib
        fehler = ctypes.c_int(0)
        self.dec = lib.opus_decoder_create(RATE, 1, ctypes.byref(fehler))
        if not self.dec:
            raise RuntimeError('Opus-Dekodierer: Fehler %d' % fehler.value)
        self._puffer = np.zeros(RATE * 120 // 1000, dtype=np.int16)      # laengster Rahmen: 120 ms

    def dekodiere(self, rahmen):
        n = self.lib.opus_decode(self.dec, bytes(rahmen), len(rahmen), self._puffer.ctypes.data,
                                 len(self._puffer), 0)
        return self._puffer[:max(n, 0)].copy()

    def luecke(self):
        """Verlorener Rahmen: der Dekoder ueberbrueckt 20 ms."""
        n = self.lib.opus_decode(self.dec, None, 0, self._puffer.ctypes.data, RAHMEN, 0)
        return self._puffer[:max(n, 0)].copy()

    def __del__(self):
        if getattr(self, 'dec', None):
            self.lib.opus_decoder_destroy(self.dec)
            self.dec = None


# ---------------------------------------------------------------- Nachrichten
def _text(s):
    b = s.encode('utf-8')
    return struct.pack('>H', len(b)) + b


def _tcp(typ, inhalt=b''):
    return struct.pack('>IH', len(inhalt) + 2, typ) + inhalt


class _Leser:
    def __init__(self, daten):
        self.d, self.p = daten, 0

    def zahl(self, format):
        wert, = struct.unpack_from(format, self.d, self.p)
        self.p += struct.calcsize(format)
        return wert

    def bytes(self):
        n = self.zahl('>H')
        if self.p + n > len(self.d):
            raise ValueError('Nachricht zu kurz')
        self.p += n
        return self.d[self.p - n:self.p]

    def text(self):
        return self.bytes().decode('utf-8', 'replace')

    def texte(self):
        return [self.text() for _ in range(self.zahl('>H'))]


class Durchgangsempfang:
    def __init__(self, quelle, ziel, dekoder):
        self.quelle = quelle
        self.ziel = ziel
        self.dekoder = dekoder
        self.pcm = []
        self.beginn = time.time()
        self.zuletzt = time.monotonic()


class SvxNetz:
    """Ein Thread fuer Empfang und Verbindungspflege; Senden laeuft im Aufrufer."""

    def __init__(self, codec, melde):
        self.diagnose = {'pakete': 0, 'zeit': 0.0, 'quelle': 0, 'ziel': 0, 'grund': ''}
        self.codec = codec
        self.melde = melde                     # melde(art, **daten) -> Spielleiter
        self.zustand = 'getrennt'
        self.fehler = ''
        self.knoten = []                       # Rufzeichen der Knoten am Reflector
        self._tcp = None
        self._udp = None
        self._thread = None
        self._stopp = threading.Event()
        self._sendesperre = threading.Lock()
        self._udpsperre = threading.Lock()
        self._folge = 0
        self._kennung = 0
        self._udp_zuletzt = 0.0
        self._rx = None
        self._sprecher = ''
        self.sendet = False
        self.abbruch = threading.Event()       # laufenden Durchgang vorzeitig beenden

    # ------------------------------------------------------------ Verbindung
    def verbinde(self, server, port, rufzeichen, schluessel, tg):
        self.trenne()
        self.server = server.strip()
        self.port = int(port) or PORT
        self.rufzeichen = rufzeichen.strip().upper()
        self._schluessel = schluessel
        self.tg = int(tg)
        self.diagnose = {'pakete': 0, 'zeit': 0.0, 'quelle': 0, 'ziel': 0, 'grund': ''}
        self._stopp.clear()
        self._thread = threading.Thread(target=self._lauf, name='svx-netz', daemon=True)
        self._thread.start()

    def trenne(self):
        self._stopp.set()
        self.abbruch.set()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=3)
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
        return self._rx is not None or bool(self._sprecher)

    def _lauf(self):
        warte = 2.0
        while not self._stopp.is_set():
            try:
                self._sitzung()
            except OSError as fehler:
                self._setze('fehler', 'Netzwerk: %s' % fehler)
            except Exception as fehler:                # nie still sterben: melden und neu verbinden
                if not isinstance(fehler, Abgelehnt):
                    self._setze('fehler', 'Interner Fehler im Empfang: %r' % fehler)
                else:
                    self._setze('fehler', str(fehler))
                if getattr(fehler, 'endgueltig', False):
                    break                              # falscher Schluessel: nicht endlos wiederholen
            finally:
                for sock in (self._tcp, self._udp):
                    if sock:
                        sock.close()
                self._tcp = self._udp = None
                self._sprecher = ''
                self._rx_ende()
            if self._stopp.wait(warte):
                break
            warte = min(warte * 2, 60)
        if self.zustand != 'fehler' or self._stopp.is_set():
            self._setze('getrennt')

    def _lies(self, tcp, puffer):
        """Naechste vollstaendige TCP-Nachricht aus dem Puffer: (Typ, Inhalt) oder None."""
        if len(puffer) < 4:
            return None
        n, = struct.unpack_from('>I', puffer)
        if n < 2 or n > 32768:
            raise Abgelehnt('Unerwartete Antwort vom Reflector')
        if len(puffer) < 4 + n:
            return None
        typ, = struct.unpack_from('>H', puffer, 4)
        inhalt = bytes(puffer[6:4 + n])
        del puffer[:4 + n]
        return typ, inhalt

    def _warte_auf(self, tcp, puffer, schritt):
        ende = time.monotonic() + 8
        while time.monotonic() < ende and not self._stopp.is_set():
            nachricht = self._lies(tcp, puffer)
            if nachricht:
                if nachricht[0] == T_HERZ:
                    continue
                return nachricht
            try:
                daten = tcp.recv(4096)
            except socket.timeout:
                continue
            if not daten:
                raise Abgelehnt('Reflector hat die Verbindung geschlossen (%s)' % schritt)
            puffer += daten
        raise Abgelehnt('Keine Antwort vom Reflector (%s)' % schritt)

    def _sitzung(self):
        self._setze('verbinde')
        adresse = (socket.gethostbyname(self.server), self.port)
        tcp = socket.create_connection(adresse, timeout=8)
        self._tcp = tcp
        tcp.settimeout(1)
        puffer = bytearray()
        tcp.sendall(_tcp(T_PROTO, struct.pack('>HH', 2, 0)))
        typ, inhalt = self._warte_auf(tcp, puffer, 'Anmeldung')
        if typ == T_HERAB:
            raise Abgelehnt('Der Reflector spricht nur ein älteres Protokoll', True)
        self._pruefe(typ, inhalt, T_AUFGABE, 'Anmeldung')
        aufgabe = _Leser(inhalt).bytes()
        siegel = hmac.new(self._schluessel.encode('utf-8'), aufgabe, hashlib.sha1).digest()
        tcp.sendall(_tcp(T_ANTWORT, _text(self.rufzeichen) + struct.pack('>H', len(siegel)) + siegel))
        typ, inhalt = self._warte_auf(tcp, puffer, 'Schlüssel')
        self._pruefe(typ, inhalt, T_OK, 'Schlüssel', endgueltig=True)
        typ, inhalt = self._warte_auf(tcp, puffer, 'Serverdaten')
        self._pruefe(typ, inhalt, T_SERVER, 'Serverdaten')
        leser = _Leser(inhalt)
        leser.zahl('>H')
        self._kennung = leser.zahl('>H')
        self.knoten = leser.texte()
        codecs = leser.texte()
        if 'OPUS' not in codecs:
            raise Abgelehnt('Der Reflector bietet kein Opus an', True)
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp.connect(adresse)
        self._udp = udp
        self._folge = 0
        tcp.sendall(_tcp(T_KNOTEN, _text(json.dumps({'sw': 'Radio Game Master', 'nodeClass': 'gateway'}))))
        tcp.sendall(_tcp(T_WAHL, struct.pack('>I', self.tg)))
        self._sende_udp(U_HERZ)
        self._setze('verbunden')
        tcp_gesendet = tcp_gehoert = time.monotonic()
        while not self._stopp.is_set():
            jetzt = time.monotonic()
            if jetzt - tcp_gesendet >= TCP_HERZSCHLAG:
                tcp.sendall(_tcp(T_HERZ))
                tcp_gesendet = jetzt
            if jetzt - self._udp_zuletzt >= UDP_HERZSCHLAG:
                self._sende_udp(U_HERZ)
            if jetzt - tcp_gehoert > TCP_AUSFALL:
                raise Abgelehnt('Reflector antwortet nicht mehr')
            if self._rx and jetzt - self._rx.zuletzt > RX_AUSFALL:
                self._rx_ende()                        # Abschluss verloren gegangen
            lesbar = select.select([tcp, udp], [], [], 0.1)[0]
            if udp in lesbar:
                try:
                    self._vom_udp(udp.recv(2048))
                except ConnectionRefusedError:
                    pass
            if tcp in lesbar:
                daten = tcp.recv(4096)
                if not daten:
                    raise Abgelehnt('Reflector hat die Verbindung geschlossen')
                tcp_gehoert = jetzt
                puffer += daten
                while True:
                    nachricht = self._lies(tcp, puffer)
                    if not nachricht:
                        break
                    self._vom_tcp(*nachricht)

    @staticmethod
    def _pruefe(typ, inhalt, erwartet, schritt, endgueltig=False):
        if typ == T_FEHLER:
            try:
                grund = _Leser(inhalt).text()
            except (ValueError, struct.error):
                grund = ''
            if grund == 'Access denied':
                raise Abgelehnt('%s abgelehnt – Rufzeichen oder Schlüssel prüfen (oder das Rufzeichen '
                                'ist dort schon angemeldet)' % schritt, True)
            raise Abgelehnt('%s abgelehnt – der Reflector meldet: %s' % (schritt, grund), endgueltig)
        if typ != erwartet:
            raise Abgelehnt('Unerwartete Antwort bei %s' % schritt)

    # ---------------------------------------------------------------- Empfang
    def _vom_tcp(self, typ, inhalt):
        if typ in (T_BEGINN, T_ENDE):
            leser = _Leser(inhalt)
            tg, rufzeichen = leser.zahl('>I'), leser.text()
            if tg != self.tg or rufzeichen == self.rufzeichen:
                return
            if typ == T_BEGINN:
                self._sprecher = rufzeichen
                if self._rx:
                    self._rx.quelle = rufzeichen
                    self.melde('rx_beginn', quelle=rufzeichen, ziel=tg)
            else:
                self._sprecher = ''
                self._rx_ende()
        elif typ == T_FEHLER:
            raise Abgelehnt('Der Reflector meldet: %s' % _Leser(inhalt).text())

    def _vom_udp(self, p):
        if len(p) < 6:
            return
        typ, kennung, _ = struct.unpack_from('>HHH', p)
        if kennung != self._kennung:
            return
        if typ == U_TON:
            n, = struct.unpack_from('>H', p, 6)
            ton = p[8:8 + n]
            if not ton:
                return
            grund = 'kam während der eigenen Sendung' if self.sendet else ''
            self.diagnose = {'pakete': self.diagnose['pakete'] + 1, 'zeit': time.time(),
                             'quelle': self._sprecher or '?', 'ziel': self.tg, 'grund': grund}
            if grund:
                return
            if self._rx is None:
                self._rx = Durchgangsempfang(self._sprecher or '?', self.tg, self.codec.neuer_dekoder())
                self.melde('rx_beginn', quelle=self._rx.quelle, ziel=self.tg)
            rx = self._rx
            rx.zuletzt = time.monotonic()
            rx.pcm.append(rx.dekoder.dekodiere(ton))
        elif typ == U_SCHLUSS:
            self._rx_ende()
            self._sende_udp(U_FERTIG)

    def _rx_ende(self):
        rx, self._rx = self._rx, None
        if rx:
            self.melde('rx_ende', quelle=rx.quelle, ziel=rx.ziel, pcm=rx.pcm, beginn=rx.beginn)

    # ----------------------------------------------------------------- Senden
    def _sende_udp(self, typ, inhalt=b''):
        with self._udpsperre:
            udp = self._udp
            if udp is None:
                return False
            udp.send(struct.pack('>HHH', typ, self._kennung, self._folge) + inhalt)
            self._folge = (self._folge + 1) & 0xFFFF
            self._udp_zuletzt = time.monotonic()
            return True

    def sende(self, rahmen):
        """Sendet einen Durchgang in Echtzeit. Liefert False bei Abbruch oder Fehler."""
        if not self.verbunden:
            return False
        with self._sendesperre:
            self.abbruch.clear()
            self.sendet = True
            fertig = True
            try:
                naechster = time.monotonic()
                for ton in rahmen:
                    if self.abbruch.is_set():
                        fertig = False
                        break
                    if not self._sende_udp(U_TON, struct.pack('>H', len(ton)) + ton):
                        return False
                    naechster += RAHMEN_ZEIT
                    pause = naechster - time.monotonic()
                    if pause > 0:
                        time.sleep(pause)
                self._sende_udp(U_SCHLUSS)             # gibt die Sprechgruppe wieder frei
            except OSError:
                fertig = False
            finally:
                self.sendet = False
            return fertig


class Abgelehnt(Exception):
    def __init__(self, text, endgueltig=False):
        super().__init__(text)
        self.endgueltig = endgueltig
