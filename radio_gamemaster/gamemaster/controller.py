"""Der Spielleiter: verbindet Funk, Sprache und Spiel und haelt den Zustand fuers Dashboard."""
import itertools
import json
import os
import queue
import re
import subprocess
import threading
import time
import urllib.request

import numpy as np

from . import (dmr_frames as dmr_rahmen, dmr_network as dmr_netz, echolink_network as echolink_netz,
               radio_network as funk_netz,
               games as spiele, i18n as texte,
               speech as sprache, svx_network as svx_netz, vocoder)
from .i18n import RUFZEICHEN, aussprache, kennung_aus

WURZEL = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATEI = os.path.join(WURZEL, 'settings.json')
SPEICHER = os.path.join(WURZEL, 'cache')      # schon einmal gesprochene Saetze
SCHLUESSELBUND = 'funk-spielleiter'          # bleibt: unter diesem Namen liegt das Passwort im Schluesselbund
ALTE_NAMEN = {'Qwen3: erzaehler': 'Qwen3: narrator', 'Qwen3: erzaehlerin': 'Qwen3: narrator_female',
              'zahlenraten': 'number_guessing'}

NETZE = ('dmr', 'svx', 'fmfunk', 'echolink', 'funk')
REFLECTOR = ('svx', 'fmfunk')            # beide sprechen das SvxReflector-Protokoll, mit je eigenen Einstellungen
NETZNAMEN = {'dmr': 'BrandMeister (DMR)', 'svx': 'SvxReflector (SvxLink/EchoLink)', 'echolink': 'EchoLink (direkt)',
             'funk': 'Funkgerät (tmv71-remote)', 'fmfunk': 'FM-Funknetz (SvxReflector)'}

STANDARD = {
    'netz': 'dmr',                   # 'dmr' (BrandMeister) | 'svx' (SvxReflector) | 'echolink' (direkt) | 'funk' (Funkgeraet)
    'funk_adresse': '',              # tmv71-remote im Heimnetz: Rechner:Port, z. B. 192.168.1.50:8443
    'funk_schwelle': 300,            # ab diesem Pegel (0..32767) gilt der Empfangston als Sprache
    'funk_vorlauf': 0.5,             # Sekunden zwischen Sendetaste und erstem Wort
    'echolink_ziel': '',             # Gegenstelle: Rufzeichen (z. B. DB0XYZ-R) oder Knotennummer
    'echolink_proxy': '',            # leer = direkt; sonst Rechnername[:Port] eines EchoLink-Proxys
    'echolink_proxy_passwort': 'PUBLIC',
    'svx_server': '',                # Rechnername des SvxReflectors
    'svx_port': 5300,
    'svx_tg': 0,                     # Sprechgruppe am Reflector
    'svx_rufzeichen': '',            # Anmeldename am Reflector; leer = das Rufzeichen
    'fmfunk_server': 'reflector-network.eu',   # FM-Funknetz: Reflector und Port als Beispiel voreingestellt
    'fmfunk_port': 5308,
    'fmfunk_tg': 0,
    'fmfunk_rufzeichen': '',
    'dmr_id': 0,                     # eigene DMR-ID, im Dashboard eintragen
    'rufzeichen': '',
    'hotspot_endung': '01',          # '' = DMR-ID selbst; '01'..'99' = eigener Hotspot-Eintrag
    'server': '2622.master.brandmeister.network',
    'tg': 2621,
    'frequenz_mhz': 438.250,
    'spiel': 'adventure',
    'sprache': 'en',                 # 'en' | 'de': Spiel, Ansagen, Erkennung, Stimme und Dashboard
    'modus': 'bestaetigen',          # 'auto' | 'bestaetigen' | 'hoeren'
    'senden_erlaubt': False,
    'stimme': '',
    'stimme_de': '', 'stimme_en': '',    # zuletzt gewaehlte Stimme je Sprache
    'tempo': 165,
    'max_sekunden': 40,              # Laenge eines Durchgangs
    'pause': 3.0,                    # Sekunden Ruhe vor jedem eigenen Durchgang
    'kennung': '',                   # leer: wird aus dem Rufzeichen gebildet
    'kennung_minuten': 10,
    'schlusswort': 'Bitte kommen.',
    'befehl_ansagen': True,          # "DK1FO: nimm Lampe." vor der Antwort
    'namen_nachschlagen': True,
    'spass': False,                  # Spassmodus: Slapstick und Nebensachen in Spielen, die das koennen
    'gespraech_erkennen': True,      # Gespraeche unter den Teilnehmern nicht als Spielzug werten
    'nicht_verstanden': True,        # auf einen Funkspruch ohne erkennbaren Befehl antworten statt zu schweigen
    'empfaenger_nennen': False,      # "DK1FO, du bist im Brunnenhaus …" – Rufzeichen vor die Antwort
    'vorschlaege': 'haengt',         # ansagen: 'nie' | 'haengt' (wenn es hakt) | 'immer'
    'vorschlaege_anzahl': 4,
    'loesung_zeigen': True,          # richtigen Zug im Dashboard markieren (wird nie angesagt)
}


class Spielleiter:
    def __init__(self):
        self.cfg = dict(STANDARD)
        gespeichert = {}
        try:
            with open(DATEI, encoding='utf-8') as f:
                gespeichert = json.load(f)
                self.cfg.update({k: v for k, v in gespeichert.items() if k in STANDARD})
        except (OSError, ValueError):
            pass
        for feld in ('stimme', 'stimme_de', 'stimme_en', 'spiel'):     # Namen aus frueheren Fassungen
            self.cfg[feld] = ALTE_NAMEN.get(self.cfg.get(feld), self.cfg.get(feld, ''))
        if gespeichert and 'sprache' not in gespeichert:
            self.cfg['sprache'] = 'de'             # Einstellungen aus der Zeit vor der Sprachwahl
        if self.cfg['sprache'] not in texte.SPRACHEN:
            self.cfg['sprache'] = STANDARD['sprache']
        if 'kennung' not in gespeichert:               # noch nie eingestellt: aus dem Rufzeichen bilden
            self.cfg['kennung'] = kennung_aus(self.cfg['rufzeichen'], self.cfg['sprache'])
        if 'schlusswort' not in gespeichert:
            self.cfg['schlusswort'] = texte.SCHLUSSWORT[self.cfg['sprache']]
        self.sperre = threading.RLock()
        self.zaehler = itertools.count(1)
        self.verlauf = []                         # Eintraege fuers Dashboard, neueste zuletzt
        self.clips = {}                           # id -> WAV-Bytes
        self.version = 0
        self.geaendert = threading.Condition()
        self.vocoder = vocoder.SoftwareVocoder()
        self.vocoder.stille = self.vocoder.kodiere(np.zeros(1600, dtype=np.int16))[5]   # ein Rahmen Stille
        self.opus = svx_netz.OpusCodec()
        self.gsm = echolink_netz.GsmCodec()
        self.pcm = funk_netz.PcmCodec()
        self.netze = {'dmr': dmr_netz.DmrNetz(self.vocoder, self._vom_netz),
                      'svx': svx_netz.SvxNetz(self.opus, self._vom_netz),
                      'fmfunk': svx_netz.SvxNetz(self.opus, self._vom_netz),
                      'echolink': echolink_netz.EchoLinkNetz(self.gsm, self._vom_netz),
                      'funk': funk_netz.FunkNetz(self.pcm, self._vom_netz)}
        if self.cfg['netz'] not in NETZE:
            self.cfg['netz'] = 'dmr'
        self.erkennung = sprache.Erkennung(os.path.join(WURZEL, 'models', 'ggml-large-v3-turbo.bin'))
        self.spiel = None
        self.spiel_name = ''
        self.letzte_antwort = ''
        self.ohne_befehl = 0                      # Funksprueche in Folge ohne erkennbaren Befehl
        self.rx_aktiv = None
        self.letzte_aktivitaet = 0.0              # Ende des letzten Durchgangs (fremd oder eigen)
        self.letzte_kennung = 0.0
        self.sendeliste = []                      # wartende Durchgaenge
        self.sendet = None
        self.angehalten = False
        self.pause = False                      # Spielpause: Funksprueche zaehlen nicht als Zuege
        self.namen = {}
        self._namen_datei = os.path.join(WURZEL, 'callsigns.json')
        try:
            with open(self._namen_datei, encoding='utf-8') as f:
                self.namen = json.load(f)
        except (OSError, ValueError):
            pass
        self.neural = sprache.NeuraleStimme(WURZEL)
        self._stimmen = self.neural.stimmen() + sprache.stimmen(self.cfg['sprache'])
        if self.cfg['stimme'].startswith(sprache.NEURAL):
            threading.Thread(target=self.neural.starte, daemon=True).start()
        if not self.cfg['stimme'] and self._stimmen:
            self.cfg['stimme'] = self._stimmen[0]
        self._hat_passwort = bool(self._passwort())
        self._rx_schlange = queue.Queue()
        self._weckruf = threading.Event()
        threading.Thread(target=self._empfangsarbeit, name='erkennung', daemon=True).start()
        threading.Thread(target=self._sendearbeit, name='sender', daemon=True).start()
        if self.erkennung.verfuegbar:
            threading.Thread(target=self.erkennung.starte, daemon=True).start()

    @property
    def netz(self):
        """Das gewaehlte Funknetz: BrandMeister-DMR, SvxReflector, EchoLink oder das eigene Funkgeraet."""
        return self.netze[self.cfg['netz']]

    @property
    def codec(self):
        """Der Sprach-Codec des gewaehlten Netzes (AMBE+2 oder Opus)."""
        return {'svx': self.opus, 'fmfunk': self.opus, 'echolink': self.gsm, 'funk': self.pcm}.get(self.cfg['netz'], self.vocoder)

    def _ziel(self):
        """Wohin gesendet wird: Talkgroup, Sprechgruppe oder EchoLink-Gegenstelle."""
        if self.cfg['netz'] == 'echolink':
            return self.netz.gegenstelle if self.netz.verbunden else self.cfg['echolink_ziel']
        if self.cfg['netz'] == 'funk':
            return self.netz.frequenz if self.netz.verbunden and self.netz.frequenz else self.cfg['funk_adresse']
        return int(self._r('tg') if self.cfg['netz'] in REFLECTOR else self.cfg['tg'])

    # ---------------------------------------------------------------- Zustand
    def _neu(self):
        with self.geaendert:
            self.version += 1
            self.geaendert.notify_all()

    def _eintrag(self, art, **felder):
        e = {'id': next(self.zaehler), 'art': art, 'zeit': time.time()}
        e.update(felder)
        with self.sperre:
            self.verlauf.append(e)
            for alt in self.verlauf[:-300]:
                for clip in [alt.get('clip')] + alt.get('clips', []):
                    self.clips.pop(clip, None)
            del self.verlauf[:-300]
        self._neu()
        return e

    def hinweis(self, text):
        self._eintrag('system', text=text)

    def _(self, text):
        """Deutscher Quelltext in der eingestellten Sprache."""
        return texte.uebersetze(self.cfg['sprache'], text)

    def _spielsprache(self, name):
        """Sprache, in der ein Spiel laeuft: die eingestellte, sofern das Spiel sie kann."""
        return self.cfg['sprache'] if self.cfg['sprache'] in spiele.sprachen(name) else 'de'

    def zustand(self):
        with self.sperre:
            return {
                'version': self.version,
                'cfg': self.cfg,
                'passwort_gespeichert': self._hat_passwort,
                'verbindung': {'zustand': self.netz.zustand, 'fehler': self._(self.netz.fehler)},
                'vocoder': self.codec.name,
                'netze': NETZE,
                'ziel': self._ziel(),
                'opus': self.opus.verfuegbar,
                'gsm': self.gsm.verfuegbar,
                'webrtc': self.pcm.verfuegbar,
                'funkpegel': round(self.netze['funk'].pegel),
                'erkennung': {'bereit': bool(self.erkennung.prozess and self.erkennung.prozess.poll() is None),
                              'verfuegbar': self.erkennung.verfuegbar, 'fehler': self._(self.erkennung.fehler)},
                'sprachmodell': {'gewaehlt': self.cfg['stimme'].startswith(sprache.NEURAL),
                                 'bereit': self.neural.bereit, 'fehler': self._(self.neural.fehler)},
                'spiele': spiele.liste(self.cfg['sprache']),
                'sprachen': texte.SPRACHEN,
                'spiel': {'name': self.spiel_name, 'laeuft': bool(self.spiel and not self.spiel.beendet)},
                'vorschlaege': self._vorschlaege(),
                'loesung': self._loesung(),
                'spielstaende': self.spielstaende(),
                'stimmen': self._stimmen,
                'rx_aktiv': self.rx_aktiv,
                'sendet': self.sendet,
                'sendeliste': [{'id': s['id'], 'text': s['text']} for s in self.sendeliste],
                'angehalten': self.angehalten,
                'pause': self.pause,
                'netzdiagnose': dict(getattr(self.netz, 'diagnose', {}) or {},
                                     grund=self._((getattr(self.netz, 'diagnose', None) or {}).get('grund', '')),
                                     rufzeichen=self._rufzeichen(self.netz.diagnose['quelle'])[0]
                                     if getattr(self.netz, 'diagnose', None) and self.netz.diagnose['quelle'] else ''),
                'verlauf': self.verlauf[-150:],
            }

    def setze(self, werte):
        with self.sperre:
            altes_rufzeichen, alte_sprache = self.cfg['rufzeichen'], self.cfg['sprache']
            altes_netz = self.cfg['netz']
            for k, v in werte.items():
                if k in STANDARD:
                    self.cfg[k] = type(STANDARD[k])(v)
            self.cfg['rufzeichen'] = self.cfg['rufzeichen'].strip().upper()
            self.cfg['svx_rufzeichen'] = self.cfg['svx_rufzeichen'].strip().upper()
            self.cfg['svx_server'] = self.cfg['svx_server'].strip()
            self.cfg['fmfunk_rufzeichen'] = self.cfg['fmfunk_rufzeichen'].strip().upper()
            self.cfg['fmfunk_server'] = self.cfg['fmfunk_server'].strip()
            self.cfg['echolink_ziel'] = self.cfg['echolink_ziel'].strip().upper()
            self.cfg['echolink_proxy'] = self.cfg['echolink_proxy'].strip()
            self.cfg['funk_adresse'] = self.cfg['funk_adresse'].strip()
            if self.cfg['netz'] not in NETZE:
                self.cfg['netz'] = altes_netz
            netzwechsel = self.cfg['netz'] != altes_netz
            if self.spiel:
                self.spiel.spass = bool(self.cfg['spass'])     # gilt sofort, auch im laufenden Spiel
            if netzwechsel:
                self.cfg['senden_erlaubt'] = False     # nie ungefragt im anderen Netz senden
            # Neues Rufzeichen: die Rufzeichennennung passend dazu neu bilden
            if self.cfg['sprache'] not in texte.SPRACHEN:
                self.cfg['sprache'] = alte_sprache
            if self.cfg['rufzeichen'] != altes_rufzeichen and 'kennung' not in werte:
                self.cfg['kennung'] = kennung_aus(self.cfg['rufzeichen'], alte_sprache)
            sprachwechsel = self.cfg['sprache'] != alte_sprache
            if sprachwechsel:
                self._stelle_sprache_um(alte_sprache, werte)
            with open(DATEI, 'w', encoding='utf-8') as f:
                json.dump(self.cfg, f, indent=1, ensure_ascii=False)
        if str(werte.get('stimme', '')).startswith(sprache.NEURAL):
            threading.Thread(target=self._lade_stimme, daemon=True).start()
        if netzwechsel:
            self.netze[altes_netz].trenne()
            self.hinweis(self._('Funknetz: %s. Der Sender ist aus.')
                         % self._(NETZNAMEN[self.cfg['netz']]))
        if {'dmr_id', 'netz', 'rufzeichen', 'svx_rufzeichen', 'svx_server', 'fmfunk_rufzeichen', 'fmfunk_server'} & set(werte):
            self._hat_passwort = bool(self._passwort())
        self._weckruf.set()
        self._neu()
        if sprachwechsel:
            self._spiel_in_neuer_sprache()

    def _stelle_sprache_um(self, alt, werte):
        """Einstellungen, die an der Sprache haengen, mitziehen (unter der Sperre, vor dem Speichern)."""
        neu, c = self.cfg['sprache'], self.cfg
        # Rufzeichennennung und Schlusswort nur, wenn sie noch die Vorgabe der alten Sprache sind
        if 'kennung' not in werte and c['kennung'] == kennung_aus(c['rufzeichen'], alt):
            c['kennung'] = kennung_aus(c['rufzeichen'], neu)
        if 'schlusswort' not in werte and c['schlusswort'] == texte.SCHLUSSWORT[alt]:
            c['schlusswort'] = texte.SCHLUSSWORT[neu]
        # Stimme: je Sprache die zuletzt gewaehlte; die Qwen3-Stimmen sprechen beide Sprachen
        c['stimme_' + alt] = c['stimme']
        self._stimmen = self.neural.stimmen() + sprache.stimmen(neu)
        if 'stimme' not in werte:
            gemerkt = c.get('stimme_' + neu, '')
            if gemerkt in self._stimmen:
                c['stimme'] = gemerkt
            elif c['stimme'] not in self._stimmen:
                c['stimme'] = self._stimmen[0] if self._stimmen else ''

    def _spiel_in_neuer_sprache(self):
        """Ein laufendes Spiel an derselben Stelle in der neuen Sprache fortsetzen."""
        self.hinweis(self._('Sprache: Deutsch.'))
        spiel, name = self.spiel, self.spiel_name
        if not spiel or spiel.beendet:
            return
        if self.cfg['sprache'] not in spiele.sprachen(name):
            if self.cfg['sprache'] != 'de':
                self.hinweis(self._('Dieses Spiel gibt es nur auf Deutsch.'))
            return
        stand = spiel.sichere()
        if stand is None:                            # mitten in einer Rueckfrage
            self.hinweis(self._('Die Spielsprache wechselt mit dem nächsten Spielstart.'))
            return
        with self.sperre:
            spiel.stopp()
            self.spiel = self._lade_spiel(name)
        text = self.spiel.lade_stand(stand)
        self.letzte_antwort = ''
        self._eintrag('spiel', text=text, befehl=self._('Sprache: Deutsch.'), von='')
        self.sage(text, quelle='spiel')

    def _lade_stimme(self):
        if not self.neural.bereit:
            self.hinweis(self._('Sprachmodell wird geladen …'))
            ok = self.neural.starte()
            self.hinweis(self._('Sprachmodell bereit.') if ok else self._('Sprachmodell: ') + self._(self.neural.fehler))

    # -------------------------------------------------------------- Anmeldung
    def _r(self, feld):
        """Einstellung des gewaehlten Reflector-Netzes: 'server' -> svx_server oder fmfunk_server."""
        netz = self.cfg['netz'] if self.cfg['netz'] in REFLECTOR else 'svx'
        wert = self.cfg['%s_%s' % (netz, feld)]
        if netz == 'fmfunk' and feld in ('server', 'port') and not wert:     # geleertes Feld: das Beispiel gilt
            return STANDARD['fmfunk_' + feld]
        return wert

    def svx_rufzeichen(self):
        return self._r('rufzeichen') or self.cfg['rufzeichen']

    def _konto(self):
        """Name, unter dem das Passwort des gewaehlten Netzes im Schluesselbund liegt."""
        if self.cfg['netz'] in REFLECTOR:
            return 'svx:%s@%s' % (self.svx_rufzeichen(), self._r('server').lower())
        if self.cfg['netz'] == 'echolink':
            return 'echolink:%s' % self.cfg['rufzeichen']
        if self.cfg['netz'] == 'funk':
            return ''                                  # tmv71-remote kennt keine Anmeldung
        return str(self.cfg['dmr_id'])

    def _passwort(self):
        if not self._konto():
            return ''
        try:
            r = subprocess.run(['security', 'find-generic-password', '-s', SCHLUESSELBUND,
                                '-a', self._konto(), '-w'],
                               capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            return ''
        return r.stdout.rstrip('\n') if r.returncode == 0 else ''

    def speichere_passwort(self, passwort):
        subprocess.run(['security', 'add-generic-password', '-U', '-s', SCHLUESSELBUND,
                        '-a', self._konto(), '-w', passwort], check=True, timeout=10)
        self._hat_passwort = True
        self._neu()

    def hotspot_id(self):
        endung = str(self.cfg['hotspot_endung']).strip()
        return int(str(self.cfg['dmr_id']) + endung.zfill(2)) if endung else int(self.cfg['dmr_id'])

    def verbinde(self):
        if self.cfg['netz'] in REFLECTOR:
            return self._verbinde_svx()
        if self.cfg['netz'] == 'echolink':
            return self._verbinde_echolink()
        if self.cfg['netz'] == 'funk':
            return self._verbinde_funk()
        if not int(self.cfg['dmr_id']) or not self.cfg['rufzeichen'].strip():
            self.hinweis(self._('Bitte zuerst DMR-ID und Rufzeichen eintragen.'))
            return
        passwort = self._passwort()
        if not passwort:
            self.hinweis(self._('Kein Hotspot-Passwort gespeichert.'))
            return
        c = self.cfg
        self.netz.verbinde(c['server'], self.hotspot_id(), c['dmr_id'], c['rufzeichen'], passwort,
                           c['tg'], round(float(c['frequenz_mhz']) * 1e6))

    def _verbinde_svx(self):
        c = self.cfg
        if not self.opus.verfuegbar:
            self.hinweis(self._('Opus-Bibliothek fehlt (brew install opus)'))
            return
        if not self._r('server') or not self.svx_rufzeichen() or not int(self._r('tg')):
            self.hinweis(self._('Bitte zuerst Reflector, Rufzeichen und Sprechgruppe eintragen.'))
            return
        schluessel = self._passwort()
        if not schluessel:
            self.hinweis(self._('Kein Reflector-Schlüssel gespeichert.'))
            return
        self.netz.verbinde(self._r('server'), self._r('port'), self.svx_rufzeichen(), schluessel, self._r('tg'))

    def _verbinde_echolink(self):
        c = self.cfg
        if not self.gsm.verfuegbar:
            self.hinweis(self._('GSM-Bibliothek fehlt (brew install libgsm)'))
            return
        if not c['rufzeichen'] or not c['echolink_ziel']:
            self.hinweis(self._('Bitte zuerst Rufzeichen und Gegenstelle eintragen.'))
            return
        passwort = self._passwort()
        if not passwort:
            self.hinweis(self._('Kein EchoLink-Passwort gespeichert.'))
            return
        self.netz.verbinde(c['rufzeichen'], passwort, c['echolink_ziel'], proxy=c['echolink_proxy'],
                           proxy_passwort=c['echolink_proxy_passwort'])

    def _verbinde_funk(self):
        c = self.cfg
        if not self.pcm.verfuegbar:
            self.hinweis(self._('WebRTC-Bibliothek fehlt (zsh install.command)'))
            return
        if not c['rufzeichen'] or not c['funk_adresse']:
            self.hinweis(self._('Bitte zuerst Rufzeichen und die Adresse der Fernsteuerung eintragen.'))
            return
        self.netz.verbinde(c['funk_adresse'], c['funk_schwelle'], c['funk_vorlauf'])

    def trenne(self):
        threading.Thread(target=self.netz.trenne, daemon=True).start()     # Abmelden kann dauern

    # ------------------------------------------------------------------ Spiel
    NEUSTART = re.compile(r'\b(neues spiel|noch ?mal|noch einmal|new game|play again|once more)\b')

    def _lade_spiel(self, name):
        spiel = spiele.lade(name, os.path.join(WURZEL, 'saves'), self._spielsprache(name))
        spiel.spass = bool(self.cfg['spass'])
        return spiel

    def _will_neustart(self, text):
        """Ob jemand nach dem Spielende ein neues Spiel verlangt ("neues Spiel", "noch einmal")."""
        return bool(self.NEUSTART.search(' '.join(re.findall(r'[a-zäöüß]+', (text or '').lower()))))

    def starte_spiel(self, name=None):
        with self.sperre:
            if self.spiel:
                self.spiel.stopp()
            name = name or self.cfg['spiel']
            os.makedirs(os.path.join(WURZEL, 'saves'), exist_ok=True)
            self.spiel = self._lade_spiel(name)
            self.spiel_name = name
            self.cfg['spiel'] = name
        text = self.spiel.start()
        self.pause = False
        self.letzte_antwort = ''
        self.ohne_befehl = 0
        self._eintrag('spiel', text=text, befehl=self._('(Spielstart)'), von='')
        self.sage(text, quelle='spiel')

    # ------------------------------------------------------------ Spielstaende
    AUTOMATISCH = 'automatisch'

    def _stand_datei(self, spiel, name):
        if not re.fullmatch(r'[\w äöüÄÖÜß.-]{1,40}', name):
            raise ValueError(self._('Name nur aus Buchstaben, Ziffern, Leerzeichen, Punkt und Bindestrich'))
        return os.path.join(WURZEL, 'saves', '%s--%s.save.json' % (spiel, name))

    def spielstaende(self):
        """Gesicherte Staende des gewaehlten Spiels, neueste zuerst."""
        ordner = os.path.join(WURZEL, 'saves')
        vorsilbe = (self.spiel_name or self.cfg['spiel']) + '--'
        liste = []
        try:
            for datei in os.listdir(ordner):
                if datei.startswith(vorsilbe) and datei.endswith('.save.json'):
                    liste.append({'name': datei[len(vorsilbe):-len('.save.json')],
                                  'zeit': os.path.getmtime(os.path.join(ordner, datei))})
        except OSError:
            pass
        return sorted(liste, key=lambda s: -s['zeit'])

    def speichere_stand(self, name, leise=False):
        spiel = self.spiel
        stand = spiel.sichere() if spiel and not spiel.beendet else None
        if stand is None:
            if not leise:
                self.hinweis(self._('Speichern geht gerade nicht (kein Spiel, Spielende oder offene Rückfrage).'))
            return False
        os.makedirs(os.path.join(WURZEL, 'saves'), exist_ok=True)
        datei = self._stand_datei(self.spiel_name, name)
        with open(datei + '.neu', 'w', encoding='utf-8') as f:
            json.dump({'spiel': self.spiel_name, 'zeit': time.time(), 'stand': stand}, f)
        os.replace(datei + '.neu', datei)
        if not leise:
            self.hinweis(self._('Spielstand „%s“ gespeichert.') % name)
        return True

    def lade_stand(self, name, ansagen=True):
        spielname = self.spiel_name or self.cfg['spiel']
        with open(self._stand_datei(spielname, name), encoding='utf-8') as f:
            stand = json.load(f)['stand']
        with self.sperre:
            if self.spiel:
                self.spiel.stopp()
            self.spiel = self._lade_spiel(spielname)
            self.spiel_name = spielname
            self.cfg['spiel'] = spielname
        text = self.spiel.lade_stand(stand)
        self.letzte_antwort = ''
        self.ohne_befehl = 0
        self._eintrag('spiel', text=text, befehl=self._('(Spielstand „%s“ geladen)') % name, von='')
        if ansagen:
            self.sage(text, quelle='spiel')

    def loesche_stand(self, name):
        os.unlink(self._stand_datei(self.spiel_name or self.cfg['spiel'], name))
        self._neu()

    def _vorschlaege(self):
        spiel = self.spiel
        try:
            if spiel and spiel.beendet:
                return [self._('neues Spiel')]
            return list(spiel.vorschlaege()) if spiel else []
        except Exception:                        # ein Fehler im Plugin darf das Dashboard nicht stoppen
            return []

    def _loesung(self):
        """Der richtige naechste Zug laut Loesungsplan des Spiels – nur fuers Dashboard."""
        spiel = self.spiel
        if not (spiel and not spiel.beendet and self.cfg.get('loesung_zeigen')):
            return {'zug': '', 'etappe': ''}
        try:
            return {'zug': spiel.loesung() or '', 'etappe': spiel.loesungsetappe() or ''}
        except Exception:
            return {'zug': '', 'etappe': ''}

    def _vorschlagstext(self):
        liste = self._vorschlaege()[:max(1, int(self.cfg['vorschlaege_anzahl']))]
        if not liste:
            return ''
        if len(liste) == 1:
            return self._('Vorschlag: %s.') % liste[0]
        return self._('Vorschläge: %s oder %s.') % (', '.join(liste[:-1]), liste[-1])

    def sage_vorschlaege(self):
        text = self._vorschlagstext()
        if text:
            self.sage(text, quelle='spiel')
        else:
            self.hinweis(self._('Das Spiel bietet gerade keine Vorschläge.'))

    def setze_pause(self, an):
        """Spielpause: Gehoertes wird weiter angezeigt, aber nicht als Spielzug gewertet."""
        an = bool(an)
        if an == self.pause or not (self.spiel and not self.spiel.beendet):
            return
        self.pause = an
        self.ohne_befehl = 0
        if an:
            self.hinweis(self._('Spielpause.'))
            self.sage(self._('Spielpause. Bis es weitergeht, werden Funksprüche nicht als Spielzüge gewertet.'))
        else:
            self.hinweis(self._('Spielpause beendet.'))
            self.sage((self._('Die Spielpause ist vorbei, es geht weiter.\n') + self.letzte_antwort).strip())
        self._neu()

    def beende_spiel(self):
        with self.sperre:
            if self.spiel:
                self.spiel.stopp()
            self.spiel = None
            self.spiel_name = ''
            self.pause = False
        self.hinweis(self._('Spiel beendet.'))

    def spiele_befehl(self, befehl, von=''):
        spiel = self.spiel
        if spiel and spiel.beendet and self._will_neustart(befehl):
            self.starte_spiel(self.spiel_name)           # nach dem Ende: dasselbe Spiel noch einmal
            return
        if not spiel or spiel.beendet:
            self.hinweis(self._('Kein laufendes Spiel – Befehl „%s“ verworfen.') % befehl)
            return
        antwort = spiel.eingabe(befehl, von)
        if spiel.beendet:                                # zum Schluss ein neues Spiel anbieten
            antwort = antwort.rstrip() + '\n' + self._('Sagt neues Spiel, um noch einmal zu spielen.')
        self._eintrag('spiel', text=antwort, befehl=befehl, von=von)
        vorweg = ''
        if self.cfg['befehl_ansagen']:
            vorweg = '%s: %s.\n' % (von, befehl) if von else '%s.\n' % befehl
        # Vorschlaege anhaengen: immer, oder wenn dieselbe Antwort zum zweiten Mal kommt
        hakt = antwort.strip() == self.letzte_antwort
        self.letzte_antwort = antwort.strip()
        self.ohne_befehl = 0
        modus = self.cfg['vorschlaege']
        if not spiel.beendet and (modus == 'immer' or (modus == 'haengt' and hakt)):
            antwort = (antwort + '\n' + self._vorschlagstext()).strip()
        # Antwort an den Absender richten (sofern das Spiel oder die Befehlsansage das nicht schon tut)
        if (self.cfg['empfaenger_nennen'] and RUFZEICHEN.fullmatch(von or '') and not vorweg
                and not antwort.lstrip().upper().startswith(von.upper())):
            antwort = '%s, %s' % (von, antwort.lstrip())
        self.sage(vorweg + antwort, quelle='spiel')
        try:
            self.speichere_stand(self.AUTOMATISCH, leise=True)     # nach jedem Zug
        except (OSError, ValueError) as fehler:
            self.hinweis(self._('Automatische Sicherung fehlgeschlagen: %s') % fehler)
        if spiel.beendet:
            self.hinweis(self._('Das Spiel ist zu Ende.'))

    # ----------------------------------------------------------------- Senden
    def sage(self, text, quelle='ansage'):
        teile = sprache.teile_text(text, int(self.cfg['max_sekunden']) * 14)
        if not teile:
            return
        if quelle == 'spiel' and self.cfg['schlusswort']:
            teile[-1] += ' ' + self.cfg['schlusswort']
        with self.sperre:
            for teil in teile:
                self.sendeliste.append({'id': next(self.zaehler), 'text': teil, 'quelle': quelle})
        self._weckruf.set()
        self._neu()

    def verwirf_sendung(self, nummer=None):
        """Einen wartenden Durchgang streichen; ohne Nummer alles samt dem laufenden."""
        with self.sperre:
            if nummer is None:
                self.sendeliste.clear()
                self.netz.abbruch.set()
            else:
                self.sendeliste[:] = [s for s in self.sendeliste if s['id'] != nummer]
        self._neu()

    def halte_an(self, an):
        self.angehalten = bool(an)
        self._weckruf.set()
        self._neu()

    def _funkbetrieb(self):
        return self.netz.verbunden and self.cfg['senden_erlaubt']

    def _sendearbeit(self):
        while True:
            self._weckruf.wait(timeout=0.25)
            self._weckruf.clear()
            if self.angehalten or not self.sendeliste:
                continue
            if self._funkbetrieb():
                # Erst hoeren, dann senden: Kanal frei und die Pause seit dem letzten Durchgang um?
                if self.netz.kanal_belegt or self._rx_schlange.unfinished_tasks:
                    continue
                if time.monotonic() - self.letzte_aktivitaet < float(self.cfg['pause']):
                    continue
            with self.sperre:
                if not self.sendeliste:
                    continue
                auftrag = self.sendeliste.pop(0)
            try:
                self._sende(auftrag)
            except Exception as fehler:
                self.hinweis(self._('Sendefehler: %s') % fehler)
            self.sendet = None
            self.letzte_aktivitaet = time.monotonic()
            self._weckruf.set()
            self._neu()

    def _sende(self, auftrag):
        text = auftrag['text']
        funk = self._funkbetrieb()
        minuten = float(self.cfg['kennung_minuten'])
        if funk and self.cfg['kennung'] and time.monotonic() - self.letzte_kennung > minuten * 60:
            text = self.cfg['kennung'] + ' ' + text
            self.letzte_kennung = time.monotonic()
        # Satzweise erzeugen und sofort ausgeben: Die Stimme rechnet schneller, als sie spricht,
        # also laeuft der erste Satz schon, waehrend die naechsten entstehen.
        code = self.cfg['sprache']
        teile = sprache.stuecke(aussprache(text, code))
        stimme, tempo = self.cfg['stimme'], self.cfg['tempo']
        netz, codec = self.netz, self.codec            # ein Netzwechsel trifft erst den naechsten Durchgang
        rate = getattr(codec, 'rate', sprache.RATE)    # Opus und das Funkgeraet tragen mehr als 8 kHz
        eintrag = self._eintrag('tx', text=text, clips=[], dauer=0.0,
                                status='sendet' if funk else 'lokal', quelle=auftrag['quelle'])
        schlange, halt, fehler = queue.Queue(), threading.Event(), []

        def erzeuge():
            try:
                for nr, teil in enumerate(teile):
                    if halt.is_set():
                        return
                    pcm = sprache.sprich_stueck(teil, stimme, tempo, self.neural, SPEICHER, code, rate)
                    if nr == 0:                          # Vorlauf: Funkgeraete oeffnen verzoegert
                        pcm = np.concatenate([np.zeros(rate // 4, dtype=np.int16), pcm])
                    rahmen = codec.kodiere(pcm)
                    # Mithoer-Clip: genau das, was ein Funkgeraet aus den Rahmen macht. Bei den
                    # breitbandigen Wegen ist das praktisch der Ton selbst.
                    clip = 'c%d_%d' % (auftrag['id'], nr)
                    self.clips[clip] = (sprache.wav_bytes(pcm, rate) if rate != sprache.RATE
                                        else sprache.wav_bytes(vocoder.dekodiere_alle(codec, rahmen)))
                    eintrag['clips'].append(clip)
                    eintrag['dauer'] += len(rahmen) * 0.02
                    schlange.put(rahmen)
                    self._neu()
            except Exception as f:
                fehler.append(f)
            finally:
                schlange.put(None)
            if funk:
                self._waerme_vor(halt, stimme, tempo, code, rate)

        if not funk:
            erzeuge()
            if fehler:
                eintrag['status'] = 'abgebrochen'
                raise fehler[0]
            return
        threading.Thread(target=erzeuge, daemon=True).start()
        erste = schlange.get()                           # gesendet wird erst, wenn Ton da ist

        def strom():
            rahmen, luecke = erste, 0
            while rahmen is not None:
                yield from rahmen
                while True:
                    try:
                        rahmen = schlange.get(timeout=0.02)
                        luecke = 0
                        break
                    except queue.Empty:                  # Stimme kommt nicht nach: kurz Stille
                        luecke += 1
                        if luecke > 250:
                            fehler.append(RuntimeError('Sprachausgabe kam nicht nach'))
                            return
                        yield codec.stille

        ok = False
        if erste is not None:
            self.sendet = {'id': eintrag['id'], 'text': text, 'dauer': len(text) / 14, 'seit': time.time()}
            self._neu()
            ok = netz.sende(strom())
        halt.set()
        eintrag['status'] = 'gesendet' if ok and not fehler else 'abgebrochen'
        if not ok and not fehler:                        # festhalten, warum: von Hand oder vom Netz
            grund = ('von Hand gestoppt' if netz.abbruch.is_set() else
                     getattr(netz, 'sendefehler', '') or 'die Verbindung war nicht mehr da')
            self.hinweis(self._('Sendung abgebrochen: %s.') % self._(grund))
        if fehler:
            raise fehler[0]

    def _waerme_vor(self, halt, stimme, tempo, code, rate=sprache.RATE):
        """Waehrend ein Durchgang laeuft, den naechsten schon in den Zwischenspeicher sprechen."""
        with self.sperre:
            text = self.sendeliste[0]['text'] if self.sendeliste else ''
        try:
            for teil in sprache.stuecke(aussprache(text, code)):
                if halt.is_set():
                    return
                sprache.sprich_stueck(teil, stimme, tempo, self.neural, SPEICHER, code, rate)
        except Exception:
            pass                                         # nur Vorarbeit – Fehler zeigen sich beim Senden

    # ---------------------------------------------------------------- Empfang
    def _pruefe_abo(self):
        """Der Master stellt eine Talkgroup nur zu, wenn sie fuer den Hotspot fest eingetragen ist
        (oder nachdem man selbst darin gesendet hat). Das laesst sich oeffentlich nachsehen."""
        hotspot, tg = self.hotspot_id(), int(self.cfg['tg'])
        try:
            with urllib.request.urlopen('https://api.brandmeister.network/v2/device/%d/talkgroup' % hotspot,
                                        timeout=8) as antwort:
                gruppen = {int(g.get('talkgroup', 0)) for g in json.load(antwort)}
        except Exception:
            return
        if tg in gruppen:
            self.hinweis(self._('Talkgroup %d ist für den Hotspot fest eingetragen – Empfang ist möglich.') % tg)
        else:
            self.hinweis(self._('Achtung: Talkgroup %d ist für den Hotspot %d bei BrandMeister nicht eingetragen. '
                                 'Bis dahin kommt aus der Gruppe nichts an. Im BrandMeister-Dashboard unter '
                                 '„Meine Hotspots“ → %d → „Static Talkgroups“ die %d hinzufügen.')
                         % (tg, hotspot, hotspot, tg))

    def _vom_netz(self, art, **d):
        if art == 'hinweis':
            self.hinweis(self._(d['text']))
        elif art == 'verbindung':
            if d['fehler']:
                self.hinweis(self._('Verbindung: ') + self._(d['fehler']))
            elif d['zustand'] == 'verbunden' and self.cfg['netz'] == 'echolink':
                self.hinweis(self._('Über EchoLink mit %s verbunden.') % self.netz.gegenstelle)
            elif d['zustand'] == 'verbunden' and self.cfg['netz'] == 'funk':
                self.hinweis(self._('Mit dem Funkgerät verbunden, Sendefrequenz %s.') % (self.netz.frequenz or '?'))
            elif d['zustand'] == 'verbunden' and self.cfg['netz'] in REFLECTOR:
                self.hinweis(self._('Am Reflector angemeldet als %s, Sprechgruppe %d.')
                             % (self.svx_rufzeichen(), int(self._r('tg'))))
            elif d['zustand'] == 'verbunden':
                self.hinweis(self._('Am Master angemeldet als %s.') % self.hotspot_id())
                threading.Thread(target=self._pruefe_abo, daemon=True).start()
        elif art == 'rx_beginn':
            self.rx_aktiv = {'dmr_id': d['quelle'], 'rufzeichen': self._rufzeichen(d['quelle'])[0],
                             'seit': time.time()}
        elif art == 'rx_ende':
            self.rx_aktiv = None
            self.letzte_aktivitaet = time.monotonic()
            pcm = np.concatenate(d['pcm']) if d['pcm'] else np.zeros(0, dtype=np.int16)
            self._rx_schlange.put((d['quelle'], pcm))
        self._neu()

    def live_empfang(self):
        """Der laufende Durchgang als Folge von PCM-Stuecken (int16, 8 kHz), waehrend er hereinkommt."""
        netz, gesendet = self.netz, 0
        ende = time.monotonic() + 2
        while netz._rx is None and time.monotonic() < ende:      # die Anzeige kann dem Ton vorauseilen
            time.sleep(0.03)
        rx = netz._rx
        if rx is not None:
            gesendet = max(0, len(rx.pcm) - 25)                  # spaet dazugekommen: nur die letzte halbe Sekunde nachholen
        while rx is not None:
            teile = rx.pcm[gesendet:]
            if teile:
                gesendet += len(teile)
                yield np.concatenate(teile).astype('<i2').tobytes()
            elif netz._rx is not rx:
                return
            else:
                time.sleep(0.04)

    def lokaler_funkspruch(self, pcm, absender='LOKAL'):
        """Test ohne Funk: Mikrofon-Aufnahme laeuft durch Vocoder und DMR-Rahmen wie ein echter Durchgang."""
        if self.cfg['netz'] != 'dmr' and self.codec.verfuegbar:     # hier: durch Opus oder GSM statt durch DMR
            self._rx_schlange.put((absender, vocoder.dekodiere_alle(self.codec, self.codec.kodiere(pcm, sprache.RATE))))
            return
        rahmen = self.vocoder.kodiere(pcm)
        dekoder = self.vocoder.neuer_dekoder()
        teile = []
        for typ, _, daten in dmr_rahmen.Durchgang(1, 1).bursts(rahmen):
            if typ == 'sprache':
                teile += [dekoder.dekodiere(r) for r in dmr_rahmen.ambe_aus_burst(daten)]
        self._rx_schlange.put((absender, np.concatenate(teile) if teile else np.zeros(0, dtype=np.int16)))

    def _rufzeichen(self, dmr_id, nachschlagen=False):
        if not isinstance(dmr_id, int):
            return str(dmr_id), ''
        bekannt = self.namen.get(str(dmr_id))
        if bekannt:
            return bekannt[0], bekannt[1]
        if nachschlagen and self.cfg['namen_nachschlagen']:
            try:
                with urllib.request.urlopen('https://radioid.net/api/dmr/user/?id=%d' % dmr_id, timeout=4) as r:
                    treffer = json.loads(r.read()).get('results') or []
                if treffer:
                    self.namen[str(dmr_id)] = [treffer[0].get('callsign', ''), treffer[0].get('fname', '')]
                    with open(self._namen_datei, 'w', encoding='utf-8') as f:
                        json.dump(self.namen, f, ensure_ascii=False)
                    return tuple(self.namen[str(dmr_id)])
            except (OSError, ValueError):
                pass
        return str(dmr_id), ''

    def _absender(self, rufzeichen):
        """Wer als Absender eines Befehls genannt wird. Ueber EchoLink kommt alles von der einen
        Gegenstelle – ihr Rufzeichen vor jeder Antwort zu nennen, sagt den Mitspielern nichts."""
        if self.cfg['netz'] == 'echolink' and rufzeichen == self.netz.gegenstelle:
            return ''
        if rufzeichen == funk_netz.FunkNetz.QUELLE:        # ein FM-Geraet weiss nicht, wer spricht
            return ''
        return rufzeichen

    def _empfangsarbeit(self):
        while True:
            quelle, pcm = self._rx_schlange.get()
            try:
                self._werte_aus(quelle, pcm)
            except Exception as fehler:
                self.hinweis(self._('Fehler bei der Auswertung: %s') % fehler)
            finally:
                self._rx_schlange.task_done()

    def _werte_aus(self, quelle, pcm):
        dauer = len(pcm) / vocoder.RATE
        rufzeichen, name = self._rufzeichen(quelle, nachschlagen=True)
        eintrag = self._eintrag('rx', dmr_id=quelle, rufzeichen=rufzeichen, name=name, dauer=dauer,
                                text='', befehl='', status='erkenne')
        if dauer < 0.6:
            eintrag['status'] = 'zu_kurz'
            self._neu()
            return
        clip = 'c%d' % eintrag['id']
        self.clips[clip] = sprache.wav_bytes(pcm)
        eintrag['clip'] = clip
        self._neu()
        spiel = self.spiel
        zu_ende = bool(spiel and spiel.beendet)
        hinweis = self._('Neues Spiel.') if zu_ende else spiel.erkennungshinweis() if spiel else ''
        text = self.erkennung.erkenne(pcm, hinweis, self.cfg['sprache'])
        eintrag['text'] = text
        if not self.erkennung.prozess:
            eintrag['status'] = 'keine_erkennung'
        elif zu_ende and self._will_neustart(text):      # das Angebot vom Spielende angenommen
            eintrag['befehl'] = self._('neues Spiel')
            if self.cfg['modus'] == 'auto':
                eintrag['status'] = 'gespielt'
                self._neu()
                self.spiele_befehl(eintrag['befehl'], self._absender(rufzeichen))
            else:
                eintrag['status'] = 'offen'
        elif not spiel or spiel.beendet:
            eintrag['status'] = 'kein_spiel'
        elif self.pause:
            eintrag['status'] = 'pause'
        else:
            eintrag['befehl'] = sprache.befehl_aus_funkspruch(text, spiel)
            grund = (sprache.gespraech(text, spiel, eintrag['befehl'], (rufzeichen, self.cfg['rufzeichen']))
                     if self.cfg.get('gespraech_erkennen', True) else '')
            if grund:                                    # die Runde unterhaelt sich: weder spielen noch antworten
                eintrag['status'], eintrag['grund'] = 'gespraech', grund
            elif not eintrag['befehl']:
                eintrag['status'] = 'kein_befehl'
                # zweimal in Folge nichts Brauchbares gehoert: den Mitspielern auf die Spruenge helfen
                self.ohne_befehl += 1
                helfen = text and self.ohne_befehl >= 2 and self.cfg['vorschlaege'] != 'nie' and self.cfg['modus'] == 'auto'
                if text and self.cfg['modus'] == 'auto' and self.cfg.get('nicht_verstanden', True):
                    antwort = self._('Das habe ich nicht verstanden.')
                    if self.cfg['empfaenger_nennen'] and RUFZEICHEN.fullmatch(rufzeichen or ''):
                        antwort = '%s, %s' % (rufzeichen, self._('das habe ich nicht verstanden.'))
                    if helfen:
                        antwort += '\n' + self._vorschlagstext()
                    self.sage(antwort, quelle='spiel')
                    helfen = False
                if helfen:
                    self.sage_vorschlaege()
                if text and self.ohne_befehl >= 2:
                    self.ohne_befehl = 0
            elif self.cfg['modus'] == 'auto':
                eintrag['status'] = 'gespielt'
                self._neu()
                self.spiele_befehl(eintrag['befehl'], self._absender(rufzeichen))
            else:
                eintrag['status'] = 'offen'
        self._neu()

    def entscheide(self, nummer, befehl=None):
        """Spielleiter bestaetigt (ggf. korrigiert) oder verwirft einen erkannten Befehl."""
        with self.sperre:
            eintrag = next((e for e in self.verlauf if e['id'] == nummer and e['art'] == 'rx'), None)
        if not eintrag:
            return
        if befehl:
            eintrag['befehl'] = befehl
            eintrag['status'] = 'gespielt'
            self._neu()
            self.spiele_befehl(befehl, self._absender(eintrag['rufzeichen']))
        else:
            eintrag['status'] = 'verworfen'
            self._neu()

    def sprechprobe(self, text):
        """Text mit einer zweiten Stimme sprechen und wie einen Funkspruch auswerten."""
        andere = [s for s in self._stimmen if s != self.cfg['stimme'] and not s.startswith(sprache.NEURAL)]
        pcm = sprache.sprich(text, andere[0] if andere else '', 180, sprache=self.cfg['sprache'])
        self.lokaler_funkspruch(pcm, 'PROBE')

    def stopp(self):
        """Alles beenden. Die Hilfsdienste zuerst: Sie duerfen auch dann nicht uebrig bleiben,
        wenn das Abmelden vom Funknetz haengt oder das Programm dabei abgewuergt wird."""
        self.erkennung.stopp()
        self.neural.stopp()
        for netz in self.netze.values():
            try:
                netz.trenne()
            except Exception:                            # ein Netz darf die anderen nicht aufhalten
                pass
        if self.spiel:
            self.spiel.stopp()
