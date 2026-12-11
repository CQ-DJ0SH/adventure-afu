"""Anmeldung und Sprachverkehr am BrandMeister-Master (Homebrew/MMDVM-Protokoll, UDP).

Das Programm meldet sich wie ein Simplex-Hotspot an: RPTL -> Salt -> RPTK
(SHA-256 aus Salt + Hotspot-Passwort) -> RPTC (Stationsdaten) -> RPTPING.
Sprache laeuft in DMRD-Paketen mit je einem 33-Byte-Burst.
"""
import hashlib
import os
import socket
import threading
import time

from . import dmr_frames as dmr_rahmen

PORT = 62031
PING_ABSTAND = 5.0
PING_AUSFALL = 30.0
BURST_ZEIT = 0.060


SOFTWARE, PAKET = '20210921_PS4', 'MMDVM_MMDVM_HS_Hat'

class Durchgangsempfang:
    def __init__(self, strom, quelle, ziel, dekoder):
        self.strom = strom
        self.quelle = quelle
        self.ziel = ziel
        self.dekoder = dekoder
        self.pcm = []
        self.beginn = time.time()
        self.zuletzt = time.monotonic()


class DmrNetz:
    """Ein Thread fuer Empfang und Verbindungspflege; Senden laeuft im Aufrufer."""

    def __init__(self, vocoder, melde):
        self.diagnose = {'pakete': 0, 'zeit': 0.0, 'quelle': 0, 'ziel': 0, 'grund': ''}
        self.vocoder = vocoder
        self.melde = melde                     # melde(art, **daten) -> Spielleiter
        self.zustand = 'getrennt'
        self.fehler = ''
        self._sock = None
        self._thread = None
        self._stopp = threading.Event()
        self._sendesperre = threading.Lock()
        self._folge = 0
        self._rx = None
        self.sendet = False
        self.abbruch = threading.Event()       # laufenden Durchgang vorzeitig beenden

    # ------------------------------------------------------------ Verbindung
    def verbinde(self, server, hotspot_id, dmr_id, rufzeichen, passwort, tg, frequenz_hz, ort=''):
        self.trenne()
        self.server = server
        self.hotspot_id = int(hotspot_id)
        self.dmr_id = int(dmr_id)
        self.rufzeichen = rufzeichen.upper()
        self._passwort = passwort
        self.tg = int(tg)
        self.diagnose = {'pakete': 0, 'zeit': 0.0, 'quelle': 0, 'ziel': 0, 'grund': ''}
        self.frequenz = int(frequenz_hz)
        self.ort = ort
        self._stopp.clear()
        self._thread = threading.Thread(target=self._lauf, name='dmr-netz', daemon=True)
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
        return self._rx is not None

    def _id(self):
        return self.hotspot_id.to_bytes(4, 'big')

    # BrandMeister nimmt nur Stationsdaten mit einer ihm bekannten Software-Kennung an
    # (am echten Master ausprobiert: eigene Namen -> MSTNAK, MMDVM-Kennung -> RPTACK).
    def _stationsdaten(self):
        f = '%-8.8s%09u%09u%02u%02u%8.8s%9.9s%03d%-20.20s%-19.19s%c%-124.124s%-40.40s%-40.40s' % (
            self.rufzeichen, self.frequenz, self.frequenz, 1, 1, '00.00000', '000.00000', 0,
            self.ort, 'Spielleiter', '4', '', SOFTWARE, PAKET)
        return b'RPTC' + self._id() + f.encode('ascii', 'replace')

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
                    return                             # falsches Passwort: nicht endlos wiederholen
            finally:
                if self._sock:
                    self._sock.close()
                    self._sock = None
                self._rx_ende()
            if self._stopp.wait(warte):
                break
            warte = min(warte * 2, 60)
        self._setze('getrennt')

    def _sitzung(self):
        self._setze('verbinde')
        adresse = (socket.gethostbyname(self.server), PORT)
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock = sock
        sock.connect(adresse)
        sock.settimeout(5)
        sock.send(b'RPTL' + self._id())
        antwort = self._antwort(sock, 'Anmeldung')
        salt = antwort[6:10]
        sock.send(b'RPTK' + self._id() + hashlib.sha256(salt + self._passwort.encode()).digest())
        self._antwort(sock, 'Passwort', endgueltig=True)
        sock.send(self._stationsdaten())
        self._antwort(sock, 'Stationsdaten')
        self._setze('verbunden')
        sock.settimeout(0.1)
        letzter_ping = 0.0
        letztes_pong = time.monotonic()
        while not self._stopp.is_set():
            jetzt = time.monotonic()
            if jetzt - letzter_ping >= PING_ABSTAND:
                sock.send(b'RPTPING' + self._id())
                letzter_ping = jetzt
            if jetzt - letztes_pong > PING_AUSFALL:
                raise Abgelehnt('Master antwortet nicht mehr')
            if self._rx and jetzt - self._rx.zuletzt > 0.5:
                self._rx_ende()                        # Abschluss verloren gegangen
            try:
                paket = sock.recv(512)
            except socket.timeout:
                continue
            if paket.startswith(b'DMRD') and len(paket) >= 53:
                self._dmrd(paket)
            elif paket.startswith(b'MSTPONG'):
                letztes_pong = jetzt
            elif paket.startswith(b'MSTNAK'):
                raise Abgelehnt('Master hat die Verbindung abgewiesen (MSTNAK)')
            elif paket.startswith(b'MSTCL'):
                raise Abgelehnt('Master hat die Verbindung geschlossen')
        try:
            sock.send(b'RPTCL' + self._id())
        except OSError:
            pass

    @staticmethod
    def _antwort(sock, schritt, endgueltig=False):
        try:
            antwort = sock.recv(512)
        except socket.timeout:
            raise Abgelehnt('Keine Antwort vom Master (%s)' % schritt)
        if antwort.startswith(b'MSTNAK'):
            grund = 'DMR-ID oder Hotspot-Passwort prüfen' if endgueltig else 'der Master lehnt die Angaben ab'
            raise Abgelehnt('%s abgelehnt – %s' % (schritt, grund), endgueltig)
        if not antwort.startswith(b'RPTACK'):
            raise Abgelehnt('Unerwartete Antwort bei %s' % schritt)
        return antwort

    # ---------------------------------------------------------------- Empfang
    def _dmrd(self, p):
        quelle = int.from_bytes(p[5:8], 'big')
        ziel = int.from_bytes(p[8:11], 'big')
        bits = p[15]
        strom = p[16:20]
        privat = bool(bits & 0x40)
        rahmentyp = (bits >> 4) & 3              # 0 Sprache, 1 Sprache mit Sync, 2 Daten
        # Die eigene DMR-ID wird nicht ausgefiltert: der Spielleiter darf per Handfunkgeraet oder
        # App mitspielen. Eigene Sendungen schickt der Master ohnehin nicht zurueck.
        grund = ('Einzelruf, kein Gruppenruf' if privat else
                 'andere Talkgroup als die eingestellte %d' % self.tg if ziel != self.tg else
                 'kam während der eigenen Sendung' if self.sendet else '')
        if rahmentyp != 2 or not self.diagnose['zeit']:
            self.diagnose = {'pakete': self.diagnose['pakete'] + 1, 'zeit': time.time(),
                             'quelle': quelle, 'ziel': ziel, 'grund': grund}
        if grund:
            return
        if rahmentyp == 2:
            if bits & 0x0F == 2 and self._rx and self._rx.strom == strom:
                self._rx_ende()
            return
        if self._rx is None or self._rx.strom != strom:
            self._rx_ende()
            self._rx = Durchgangsempfang(strom, quelle, ziel, self.vocoder.neuer_dekoder())
            self.melde('rx_beginn', quelle=quelle, ziel=ziel)
        rx = self._rx
        rx.zuletzt = time.monotonic()
        for rahmen in dmr_rahmen.ambe_aus_burst(p[20:53]):
            rx.pcm.append(rx.dekoder.dekodiere(rahmen))

    def _rx_ende(self):
        rx, self._rx = self._rx, None
        if rx:
            self.melde('rx_ende', quelle=rx.quelle, ziel=rx.ziel, pcm=rx.pcm, beginn=rx.beginn)

    # ----------------------------------------------------------------- Senden
    def sende(self, rahmen7):
        """Sendet einen Durchgang in Echtzeit. Liefert False bei Abbruch oder Fehler."""
        if not self.verbunden:
            return False
        with self._sendesperre:
            self.abbruch.clear()
            self.sendet = True
            strom = os.urandom(4)
            durchgang = dmr_rahmen.Durchgang(self.dmr_id, self.tg)
            fertig = True
            rahmen7 = iter(rahmen7)
            abbrechbar = _Abbrechbar(rahmen7, self.abbruch)
            try:
                naechster = time.monotonic()
                for typ, nummer, daten in durchgang.bursts(abbrechbar):
                    if typ == 'sprache':
                        bits = 0x80 | (0x10 if nummer == 0 else 0x00) | nummer
                    else:
                        bits = 0x80 | 0x20 | nummer
                    paket = (b'DMRD' + bytes([self._folge]) + self.dmr_id.to_bytes(3, 'big')
                             + self.tg.to_bytes(3, 'big') + self._id() + bytes([bits]) + strom
                             + daten + b'\x00\x00')
                    self._folge = (self._folge + 1) & 0xFF
                    sock = self._sock
                    if sock is None:
                        return False
                    sock.send(paket)
                    naechster += BURST_ZEIT
                    pause = naechster - time.monotonic()
                    if pause > 0:
                        time.sleep(pause)
                fertig = not abbrechbar.abgebrochen
            except OSError:
                fertig = False
            finally:
                self.sendet = False
            return fertig


class _Abbrechbar:
    """Reicht Rahmen durch, bis der Abbruch gesetzt wird; der Abschluss wird trotzdem gesendet."""

    def __init__(self, quelle, abbruch):
        self.quelle, self.abbruch, self.abgebrochen = quelle, abbruch, False

    def __iter__(self):
        for rahmen in self.quelle:
            if self.abbruch.is_set():
                self.abgebrochen = True
                return
            yield rahmen


class Abgelehnt(Exception):
    def __init__(self, text, endgueltig=False):
        super().__init__(text)
        self.endgueltig = endgueltig
