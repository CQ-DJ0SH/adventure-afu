"""Direkte EchoLink-Verbindung zu einer Station (Relais, Link, Konferenz oder Einzelstation).

Ablauf:
1. Anmeldung am EchoLink-Verzeichnis (TCP 5200) mit Rufzeichen und Passwort; aus der
   Stationsliste kommt die Adresse der Gegenstelle.
2. Verbindungsaufbau: RTCP-SDES-Pakete an den Steuerport (UDP 5199) der Gegenstelle, bis sie
   mit ihrem SDES antwortet; danach alle 10 s als Lebenszeichen. RTCP-BYE trennt.
3. Sprache am Tonport (UDP 5198): je Paket vier GSM-06.10-Rahmen (80 ms) hinter einem
   12-Byte-Kopf. Ein Ende des Durchgangs wird nicht gemeldet – die Pakete hoeren einfach auf.

Die Gegenstelle schickt ihre Pakete an die Adresse, mit der wir im Verzeichnis stehen, und
immer an die Ports 5198/5199. Hinter einem Router klappt das, wenn er diese Ports durchlaesst
oder beibehaelt; sonst hilft ein EchoLink-Proxy (ein TCP-Tunnel, der beides uebernimmt).
"""
import ctypes
import ctypes.util
import hashlib
import select
import socket
import struct
import threading
import time

import numpy as np

VERZEICHNISSE = ['nasouth.echolink.org', 'naeast.echolink.org', 'servers.echolink.org',
                 'backup.echolink.org']
VERZEICHNIS_PORT = 5200
PORT = 5198                  # Ton; Steuerung auf PORT + 1
PROXY_PORT = 8100
RATE = 8000
RAHMEN = 160                 # 20 ms
GSM_BYTES = 33
JE_PAKET = 4                 # vier Rahmen = 80 ms
PAKET_ZEIT = 0.080
LEBENSZEICHEN = 10.0
AUSFALL = 50.0               # so lange ohne Lebenszeichen der Gegenstelle: getrennt
AUFBAU_ABSTAND = 2.0
AUFBAU_ZEIT = 20.0
AUFFRISCHEN = 300.0          # Eintrag im Verzeichnis erneuern
RX_AUSFALL = 0.5             # so lange ohne Paket: Durchgang zu Ende


# ---------------------------------------------------------------------- GSM
def _lade_gsm():
    for name in (ctypes.util.find_library('gsm'), '/opt/homebrew/lib/libgsm.dylib',
                 '/usr/local/lib/libgsm.dylib', 'libgsm.so.1'):
        if not name:
            continue
        try:
            lib = ctypes.CDLL(name)
        except OSError:
            continue
        lib.gsm_create.restype = ctypes.c_void_p
        lib.gsm_destroy.argtypes = [ctypes.c_void_p]
        lib.gsm_encode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        lib.gsm_decode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        return lib
    return None


class GsmCodec:
    """8-kHz-PCM <-> GSM-06.10-Rahmen (33 Byte je 20 ms); Schnittstelle wie der DMR-Vocoder."""
    name = 'GSM 06.10 (libgsm)'

    def __init__(self):
        self.lib = _lade_gsm()
        self.verfuegbar = self.lib is not None
        self.stille = self.kodiere(np.zeros(RAHMEN, dtype=np.int16))[0] if self.verfuegbar else b''

    def kodiere(self, pcm, rate=None):
        """int16-Array (8 kHz) -> Liste von 33-Byte-Rahmen."""
        if not self.verfuegbar:
            raise RuntimeError('GSM-Bibliothek fehlt (brew install libgsm)')
        pcm = np.ascontiguousarray(pcm, dtype=np.int16)
        rest = -len(pcm) % RAHMEN
        if rest:
            pcm = np.concatenate([pcm, np.zeros(rest, dtype=np.int16)])
        g = self.lib.gsm_create()
        try:
            puffer = ctypes.create_string_buffer(GSM_BYTES)
            rahmen = []
            for i in range(0, len(pcm), RAHMEN):
                stueck = np.ascontiguousarray(pcm[i:i + RAHMEN])
                self.lib.gsm_encode(g, stueck.ctypes.data, puffer)
                rahmen.append(puffer.raw)
            return rahmen
        finally:
            self.lib.gsm_destroy(g)

    def neuer_dekoder(self):
        if not self.verfuegbar:
            raise RuntimeError('GSM-Bibliothek fehlt (brew install libgsm)')
        return GsmDekoder(self.lib)


class GsmDekoder:
    """Ein Dekoder je empfangenem Durchgang."""

    def __init__(self, lib):
        self.lib = lib
        self.g = lib.gsm_create()
        self._puffer = np.zeros(RAHMEN, dtype=np.int16)

    def dekodiere(self, rahmen):
        if len(rahmen) != GSM_BYTES or self.lib.gsm_decode(self.g, bytes(rahmen), self._puffer.ctypes.data) != 0:
            return np.zeros(RAHMEN, dtype=np.int16)
        return self._puffer.copy()

    def luecke(self):
        return np.zeros(RAHMEN, dtype=np.int16)

    def __del__(self):
        if getattr(self, 'g', None):
            self.lib.gsm_destroy(self.g)
            self.g = None


# ------------------------------------------------------------------- Pakete
def _eintrag(art, text):
    b = text.encode('latin-1', 'replace')[:255]
    return bytes([art, len(b)]) + b


def sdes(rufzeichen, name):
    """RTCP: leerer Empfangsbericht + SDES mit Rufzeichen und Name."""
    inhalt = (_eintrag(1, 'CALLSIGN') + _eintrag(2, '%-15s%s' % (rufzeichen, name))
              + _eintrag(3, 'CALLSIGN') + _eintrag(4, '08:30') + b'\x00\x00')
    inhalt += b'\x00' * (-(8 + len(inhalt)) % 4)
    return (b'\xc0\xc9\x00\x01\x00\x00\x00\x00'
            + b'\xc1\xca' + struct.pack('>H', (8 + len(inhalt)) // 4 - 1) + b'\x00\x00\x00\x00' + inhalt)


def bye():
    text = b'\x07jan2002'
    text += b'\x00' * (-(8 + len(text)) % 4)
    return (b'\xc0\xc9\x00\x01\x00\x00\x00\x00'
            + b'\xc1\xcb' + struct.pack('>H', (8 + len(text)) // 4 - 1) + b'\x00\x00\x00\x00' + text)


def _rtcp_teile(p):
    """Zerlegt ein zusammengesetztes RTCP-Paket in (Typ, Inhalt)."""
    i = 0
    while i + 4 <= len(p) and p[i] >> 6 in (1, 3):
        n = (struct.unpack_from('>H', p, i + 2)[0] + 1) * 4
        if i + n > len(p):
            break
        yield p[i + 1], p[i:i + n]
        i += n


def ist_bye(p):
    return any(typ == 203 for typ, _ in _rtcp_teile(p))


def sdes_name(p):
    """Rufzeichen und Name aus einem SDES-Paket; None, wenn es keines ist."""
    for typ, teil in _rtcp_teile(p):
        if typ != 202:
            continue
        i, text = 8, ''
        while i + 2 <= len(teil) and teil[i] != 0:
            art, n = teil[i], teil[i + 1]
            if art == 2:
                text = teil[i + 2:i + 2 + n].decode('latin-1', 'replace')
            i += 2 + n
        stuecke = text.split(None, 1)
        ruf = ''.join(z for z in (stuecke[0] if stuecke else '') if z.isalnum() or z in '-/*_')[:32]
        return ruf, (stuecke[1].strip() if len(stuecke) > 1 else '')
    return None


def stationsliste(roh):
    """Antwort des Verzeichnisses auf 's' -> Liste von (Rufzeichen, Beschreibung, Knotennummer, Adresse)."""
    zeilen = roh.decode('latin-1', 'replace').split('\n')
    if not zeilen or zeilen[0].strip() != '@@@':
        return None
    stationen = []
    for i in range(2, len(zeilen) - 3, 4):
        ruf = zeilen[i].strip()
        if ruf.startswith('+++'):
            break
        if not ruf or ruf == '.':
            continue
        try:
            nummer = int(zeilen[i + 2].strip() or 0)
        except ValueError:
            nummer = 0
        stationen.append((ruf.upper(), zeilen[i + 1].strip(), nummer, zeilen[i + 3].strip()))
    return stationen


# ----------------------------------------------------------------- Transport
class Direkt:
    """Eigene UDP-Ports 5198/5199 und eine TCP-Verbindung je Verzeichnisanfrage."""

    def __init__(self, port=PORT, fern_port=PORT, verzeichnis_port=VERZEICHNIS_PORT, adresse=''):
        self.fern_port, self.verzeichnis_port = fern_port, verzeichnis_port
        self.ton = self.strg = None
        try:
            self.ton = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.ton.bind((adresse, port))
            self.strg = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.strg.bind((adresse, port + 1))
        except OSError:
            self.schliesse()
            raise Abgelehnt('Die UDP-Ports %d/%d sind belegt – läuft EchoLink schon auf diesem Mac?'
                            % (port, port + 1), True)

    def verzeichnis(self, rechner, daten):
        with socket.create_connection((rechner, self.verzeichnis_port), timeout=10) as s:
            s.settimeout(20)
            s.sendall(daten)
            teile = []
            while True:
                teil = s.recv(65536)
                if not teil:
                    break
                teile.append(teil)
                if sum(map(len, teile)) > 8_000_000:
                    break
            return b''.join(teile)

    def sende(self, kanal, ip, daten):
        if kanal == 'ton':
            self.ton.sendto(daten, (ip, self.fern_port))
        else:
            self.strg.sendto(daten, (ip, self.fern_port + 1))

    def lies(self, warte):
        pakete = []
        for sock in select.select([self.ton, self.strg], [], [], warte)[0]:
            try:
                daten, (ip, _) = sock.recvfrom(2048)
            except OSError:
                continue
            pakete.append(('ton' if sock is self.ton else 'strg', ip, daten))
        return pakete

    def schliesse(self):
        for sock in (self.ton, self.strg):
            if sock:
                sock.close()


class Proxy:
    """EchoLink-Proxy: ein TCP-Tunnel fuer Verzeichnis, Steuerung und Ton."""
    TCP_AUF, TCP_DATEN, TCP_ZU, TCP_STAND, UDP_TON, UDP_STRG, SYSTEM = range(1, 8)

    def __init__(self, rechner, port, rufzeichen, passwort):
        self._sperre = threading.Lock()
        self._puffer = bytearray()
        self._wartend = []                     # UDP-Pakete, die waehrend einer Verzeichnisanfrage kamen
        try:
            self.s = socket.create_connection((rechner, port or PROXY_PORT), timeout=10)
        except OSError as fehler:
            raise Abgelehnt('EchoLink-Proxy nicht erreichbar: %s' % fehler)
        self.s.settimeout(10)
        merkmal = b''
        while len(merkmal) < 8:
            teil = self.s.recv(8 - len(merkmal))
            if not teil:
                raise Abgelehnt('Der EchoLink-Proxy ist besetzt oder hat die Verbindung geschlossen')
            merkmal += teil
        self.s.sendall(rufzeichen.encode('latin-1') + b'\n'
                       + hashlib.md5(passwort.upper().encode('latin-1') + merkmal).digest())

    def _block(self, art, ip, daten=b''):
        with self._sperre:
            self.s.sendall(bytes([art]) + (socket.inet_aton(ip) if ip else b'\x00' * 4)
                           + struct.pack('<I', len(daten)) + daten)

    def _bloecke(self, warte):
        """Liefert die inzwischen eingetroffenen Bloecke (Art, Adresse, Inhalt)."""
        if select.select([self.s], [], [], warte)[0]:
            teil = self.s.recv(65536)
            if not teil:
                raise Abgelehnt('Der EchoLink-Proxy hat die Verbindung geschlossen')
            self._puffer += teil
        bloecke = []
        while len(self._puffer) >= 9:
            n, = struct.unpack_from('<I', self._puffer, 5)
            if len(self._puffer) < 9 + n:
                break
            art, ip = self._puffer[0], socket.inet_ntoa(bytes(self._puffer[1:5]))
            inhalt = bytes(self._puffer[9:9 + n])
            del self._puffer[:9 + n]
            if art == self.SYSTEM:
                raise Abgelehnt({1: 'Der EchoLink-Proxy lehnt das Proxy-Passwort ab',
                                 2: 'Der EchoLink-Proxy verweigert den Zugang'}.get(
                                     inhalt[0] if inhalt else 0, 'Der EchoLink-Proxy meldet einen Fehler'), True)
            bloecke.append((art, ip, inhalt))
        return bloecke

    def verzeichnis(self, rechner, daten):
        ip = socket.gethostbyname(rechner)
        self._block(self.TCP_AUF, ip)
        teile, offen, gesendet, ende = [], True, False, time.monotonic() + 30
        while offen and time.monotonic() < ende:
            for art, quelle, inhalt in self._bloecke(0.5):
                if art == self.TCP_STAND:
                    if inhalt[:4] != b'\x00\x00\x00\x00':
                        raise OSError('Verzeichnis über den Proxy nicht erreichbar')
                    if not gesendet:
                        self._block(self.TCP_DATEN, '', daten)
                        gesendet = True
                elif art == self.TCP_DATEN:
                    teile.append(inhalt)
                elif art == self.TCP_ZU:
                    offen = False
                elif art in (self.UDP_TON, self.UDP_STRG):
                    self._wartend.append(('ton' if art == self.UDP_TON else 'strg', quelle, inhalt))
        if offen:
            self._block(self.TCP_ZU, '')
            if not teile:
                raise OSError('Keine Antwort vom Verzeichnis über den Proxy')
        return b''.join(teile)

    def sende(self, kanal, ip, daten):
        self._block(self.UDP_TON if kanal == 'ton' else self.UDP_STRG, ip, daten)

    def lies(self, warte):
        pakete, self._wartend = self._wartend, []
        for art, ip, inhalt in self._bloecke(0 if pakete else warte):
            if art in (self.UDP_TON, self.UDP_STRG):
                pakete.append(('ton' if art == self.UDP_TON else 'strg', ip, inhalt))
        return pakete

    def schliesse(self):
        self.s.close()


class Durchgangsempfang:
    def __init__(self, quelle, ziel, dekoder):
        self.quelle = quelle
        self.ziel = ziel
        self.dekoder = dekoder
        self.pcm = []
        self.beginn = time.time()
        self.zuletzt = time.monotonic()


class EchoLinkNetz:
    """Ein Thread fuer Empfang und Verbindungspflege; Senden laeuft im Aufrufer."""
    port = fern_port = PORT                    # nur fuer Tests anders
    verzeichnis_port = VERZEICHNIS_PORT
    verzeichnisse = VERZEICHNISSE
    adresse = ''

    def __init__(self, codec, melde):
        self.diagnose = {'pakete': 0, 'zeit': 0.0, 'quelle': 0, 'ziel': 0, 'grund': ''}
        self.codec = codec
        self.melde = melde                     # melde(art, **daten) -> Spielleiter
        self.zustand = 'getrennt'
        self.fehler = ''
        self.gegenstelle = ''                  # Rufzeichen laut Verzeichnis
        self._t = None                         # Transport (Direkt oder Proxy)
        self._ip = ''
        self._thread = None
        self._stopp = threading.Event()
        self._sendesperre = threading.Lock()
        self._folge = 0
        self._rx = None
        self.sendet = False
        self.abbruch = threading.Event()       # laufenden Durchgang vorzeitig beenden

    # ------------------------------------------------------------ Verbindung
    def verbinde(self, rufzeichen, passwort, ziel, name='', ort='', proxy='', proxy_passwort='PUBLIC'):
        self.trenne()
        self.rufzeichen = rufzeichen.strip().upper()
        self._passwort = passwort
        self.ziel = str(ziel).strip().upper()
        self.name = name or 'Game Master'
        self.ort = (ort or 'Radio Game Master')[:27]
        self.proxy, self._proxy_passwort = proxy.strip(), proxy_passwort or 'PUBLIC'
        self.diagnose = {'pakete': 0, 'zeit': 0.0, 'quelle': 0, 'ziel': 0, 'grund': ''}
        self._stopp.clear()
        self._thread = threading.Thread(target=self._lauf, name='echolink-netz', daemon=True)
        self._thread.start()

    def trenne(self):
        self._stopp.set()
        self.abbruch.set()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=8)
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
        return self._rx is not None

    def _lauf(self):
        warte = 5.0
        while not self._stopp.is_set():
            endgueltig = False
            try:
                self._sitzung()
            except OSError as fehler:
                self._setze('fehler', 'Netzwerk: %s' % fehler)
            except Abgelehnt as fehler:
                self._setze('fehler', str(fehler))
                endgueltig = fehler.endgueltig
            except Exception as fehler:                # nie still sterben: melden und neu verbinden
                self._setze('fehler', 'Interner Fehler im Empfang: %r' % fehler)
            finally:
                self._rx_ende()
                self._abmelden()
            if endgueltig or self._stopp.wait(warte):
                break
            warte = min(warte * 2, 120)
        if self.zustand != 'fehler' or self._stopp.is_set():
            self._setze('getrennt')

    def _abmelden(self):
        t, self._t = self._t, None
        if not t:
            return
        try:
            if self._ip:
                t.sende('strg', self._ip, bye())
            if self._angemeldet:
                self._verzeichnis(t, 'OFF-V3.40')
        except (OSError, Abgelehnt):
            pass
        finally:
            self._ip = ''
            t.schliesse()

    def _verzeichnis(self, t, stand):
        """Eintrag im Verzeichnis setzen (ONLINE/BUSY/OFF); liefert die Antwort des ersten Servers, der antwortet."""
        if stand.startswith('OFF'):
            kopf = stand
        else:
            kopf = '%s(%s)' % (stand, time.strftime('%H:%M'))
        daten = (b'l' + self.rufzeichen.encode('latin-1') + b'\xac\xac' + self._passwort.encode('latin-1', 'replace')
                 + b'\r' + kopf.encode() + b'\r' + self.ort.encode('latin-1', 'replace') + b'\r')
        return self._frage(t, daten)

    def _frage(self, t, daten):
        letzter = None
        for rechner in self.verzeichnisse:
            try:
                antwort = t.verzeichnis(rechner, daten)
                if antwort:
                    return antwort
            except OSError as fehler:
                letzter = fehler
        raise OSError('EchoLink-Verzeichnis nicht erreichbar (%s)' % (letzter or 'keine Antwort'))

    def _sitzung(self):
        self._setze('verbinde')
        self._angemeldet = False
        self._info_gezeigt = False
        self._ip = ''
        if self.proxy:
            rechner, _, port = self.proxy.partition(':')
            t = Proxy(rechner, int(port or PROXY_PORT), self.rufzeichen, self._proxy_passwort)
        else:
            t = Direkt(self.port, self.fern_port, self.verzeichnis_port, self.adresse)
        self._t = t
        antwort = self._verzeichnis(t, 'ONLINE3.38')
        if not antwort.startswith(b'OK'):
            raise Abgelehnt('Anmeldung am EchoLink-Verzeichnis abgelehnt – Rufzeichen oder Passwort prüfen', True)
        self._angemeldet = True
        stationen = stationsliste(self._frage(t, b's'))
        if stationen is None:
            raise Abgelehnt('Das EchoLink-Verzeichnis liefert keine Stationsliste – Rufzeichen oder Passwort prüfen',
                            True)
        selbst = any(s[0] == self.rufzeichen for s in stationen)
        treffer = [s for s in stationen if s[0] == self.ziel or (self.ziel.isdigit() and s[2] == int(self.ziel))]
        if not treffer:
            raise Abgelehnt('%s ist im EchoLink-Verzeichnis gerade nicht angemeldet' % self.ziel)
        self.gegenstelle, _, _, self._ip = treffer[0]
        mein_sdes = sdes(self.rufzeichen, self.name)
        # Verbindungsaufbau: SDES wiederholen, bis die Gegenstelle antwortet
        letztes = 0.0
        start = time.monotonic()
        verbunden = False
        while not verbunden and not self._stopp.is_set():
            jetzt = time.monotonic()
            if jetzt - start > AUFBAU_ZEIT:
                grund = ('' if selbst else ' Das eigene Rufzeichen steht nicht in der Stationsliste – '
                         'Rufzeichen und Passwort prüfen.')
                if self.proxy:
                    raise Abgelehnt('%s antwortet über den Proxy nicht.%s' % (self.gegenstelle, grund), True)
                raise Abgelehnt('%s antwortet nicht. Der Router muss die UDP-Ports 5198 und 5199 durchlassen – '
                                'sonst einen EchoLink-Proxy eintragen.%s' % (self.gegenstelle, grund), True)
            if jetzt - letztes >= AUFBAU_ABSTAND:
                t.sende('strg', self._ip, mein_sdes)
                letztes = jetzt
            for kanal, ip, daten in t.lies(0.2):
                if ip != self._ip or kanal != 'strg':
                    continue
                if ist_bye(daten):
                    raise Abgelehnt('%s nimmt die Verbindung nicht an (besetzt oder gesperrt)' % self.gegenstelle, True)
                if sdes_name(daten):
                    verbunden = True
        if not verbunden:
            return
        t.sende('ton', self._ip, ('oNDATA\rStation %s\r%s\r' % (self.rufzeichen, self.ort)).encode('latin-1') + b'\x00')
        self._folge = 0
        self._setze('verbunden')
        gehoert = gesendet = aufgefrischt = time.monotonic()
        try:
            self._verzeichnis(t, 'BUSY3.40')
        except OSError:
            pass
        while not self._stopp.is_set():
            jetzt = time.monotonic()
            if jetzt - gesendet >= LEBENSZEICHEN:
                t.sende('strg', self._ip, mein_sdes)
                gesendet = jetzt
            if jetzt - gehoert > AUSFALL:
                raise Abgelehnt('%s antwortet nicht mehr' % self.gegenstelle)
            for kanal, ip, daten in t.lies(0.1):
                if ip != self._ip:
                    if kanal == 'strg' and not ist_bye(daten):
                        t.sende('strg', ip, bye())         # wir nehmen keine Verbindungen an
                    continue
                if kanal == 'strg':
                    if ist_bye(daten):
                        self._ip = ''
                        raise Abgelehnt('%s hat die Verbindung beendet' % self.gegenstelle, True)
                    gehoert = jetzt
                else:
                    self._vom_ton(daten)
            if self._rx and time.monotonic() - self._rx.zuletzt > RX_AUSFALL:
                self._rx_ende()
            if jetzt - aufgefrischt > AUFFRISCHEN and not self._rx and not self.sendet:
                aufgefrischt = jetzt
                try:
                    self._verzeichnis(t, 'BUSY3.40')
                except OSError:
                    pass

    # ---------------------------------------------------------------- Empfang
    def _vom_ton(self, p):
        if not p:
            return
        if p[0] != 0xC0:                                   # Stationsinfo oder Chat
            if p[1:6] == b'NDATA' and not self._info_gezeigt:
                self._info_gezeigt = True
                text = p[6:].split(b'\x00')[0].decode('latin-1', 'replace').replace('\r', ' ').strip()
                if text:
                    self.melde('hinweis', text='%s: %s' % (self.gegenstelle, text[:200]))
            return
        if len(p) < 12 + GSM_BYTES:
            return
        grund = ('kam während der eigenen Sendung' if self.sendet else
                 'anderer Sprach-Codec als GSM' if p[1] != 3 else '')
        self.diagnose = {'pakete': self.diagnose['pakete'] + 1, 'zeit': time.time(),
                         'quelle': self.gegenstelle, 'ziel': self.rufzeichen, 'grund': grund}
        if grund:
            return
        if self._rx is None:
            self._rx = Durchgangsempfang(self.gegenstelle, self.rufzeichen, self.codec.neuer_dekoder())
            self.melde('rx_beginn', quelle=self.gegenstelle, ziel=self.rufzeichen)
        rx = self._rx
        rx.zuletzt = time.monotonic()
        for i in range(12, len(p) - GSM_BYTES + 1, GSM_BYTES):
            rx.pcm.append(rx.dekoder.dekodiere(p[i:i + GSM_BYTES]))

    _info_gezeigt = False
    sendefehler = ''                           # warum die letzte Sendung endete, falls nicht von Hand
    _angemeldet = False

    def _rx_ende(self):
        rx, self._rx = self._rx, None
        if rx:
            self.melde('rx_ende', quelle=rx.quelle, ziel=rx.ziel, pcm=rx.pcm, beginn=rx.beginn)

    # ----------------------------------------------------------------- Senden
    def sende(self, rahmen):
        """Sendet einen Durchgang in Echtzeit. Liefert False bei Abbruch oder Fehler."""
        if not self.verbunden:
            return False
        with self._sendesperre:
            self.abbruch.clear()
            self.sendefehler = ''
            self.sendet = True
            fertig = True
            try:
                naechster = time.monotonic()
                gruppe = []

                def paket():
                    t, ip = self._t, self._ip
                    if t is None or not ip or not self.verbunden:
                        return False
                    while len(gruppe) < JE_PAKET:
                        gruppe.append(self.codec.stille)
                    t.sende('ton', ip, b'\xc0\x03' + struct.pack('>H', self._folge) + b'\x00' * 8 + b''.join(gruppe))
                    self._folge = (self._folge + 1) & 0xFFFF
                    gruppe.clear()
                    return True

                for ton in rahmen:
                    if self.abbruch.is_set():
                        fertig = False
                        break
                    gruppe.append(ton)
                    if len(gruppe) < JE_PAKET:
                        continue
                    if not paket():
                        return False
                    naechster += PAKET_ZEIT
                    pause = naechster - time.monotonic()
                    if pause > 0:
                        time.sleep(pause)
                if gruppe and not paket():
                    return False
            except (OSError, Abgelehnt) as fehler:
                self.sendefehler = 'Netzwerk: %s' % fehler
                fertig = False
            finally:
                self.sendet = False
            return fertig


class Abgelehnt(Exception):
    def __init__(self, text, endgueltig=False):
        super().__init__(text)
        self.endgueltig = endgueltig
