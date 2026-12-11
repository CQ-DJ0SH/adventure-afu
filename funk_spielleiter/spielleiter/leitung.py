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

from . import dmr_netz, dmr_rahmen, spiele, sprache, vocoder

WURZEL = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATEI = os.path.join(WURZEL, 'einstellungen.json')
SPEICHER = os.path.join(WURZEL, 'zwischenspeicher')      # schon einmal gesprochene Saetze
SCHLUESSELBUND = 'funk-spielleiter'

STANDARD = {
    'dmr_id': 0,                     # eigene DMR-ID, im Dashboard eintragen
    'rufzeichen': '',
    'hotspot_endung': '01',          # '' = DMR-ID selbst; '01'..'99' = eigener Hotspot-Eintrag
    'server': '2622.master.brandmeister.network',
    'tg': 2621,
    'frequenz_mhz': 438.250,
    'spiel': 'adventure',
    'modus': 'bestaetigen',          # 'auto' | 'bestaetigen' | 'hoeren'
    'senden_erlaubt': False,
    'stimme': '',
    'tempo': 165,
    'max_sekunden': 40,              # Laenge eines Durchgangs
    'pause': 3.0,                    # Sekunden Ruhe vor jedem eigenen Durchgang
    'kennung': '',                   # leer: wird aus dem Rufzeichen gebildet
    'kennung_minuten': 10,
    'schlusswort': 'Bitte kommen.',
    'befehl_ansagen': True,          # "DK1FO: nimm Lampe." vor der Antwort
    'namen_nachschlagen': True,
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
        if 'kennung' not in gespeichert:               # noch nie eingestellt: aus dem Rufzeichen bilden
            self.cfg['kennung'] = kennung_aus(self.cfg['rufzeichen'])
        self.sperre = threading.RLock()
        self.zaehler = itertools.count(1)
        self.verlauf = []                         # Eintraege fuers Dashboard, neueste zuletzt
        self.clips = {}                           # id -> WAV-Bytes
        self.version = 0
        self.geaendert = threading.Condition()
        self.vocoder = vocoder.SoftwareVocoder()
        self._stille = self.vocoder.kodiere(np.zeros(1600, dtype=np.int16))[5]   # ein Rahmen Stille
        self.netz = dmr_netz.DmrNetz(self.vocoder, self._vom_netz)
        self.erkennung = sprache.Erkennung(os.path.join(WURZEL, 'modelle', 'ggml-large-v3-turbo.bin'))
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
        self._namen_datei = os.path.join(WURZEL, 'rufzeichen.json')
        try:
            with open(self._namen_datei, encoding='utf-8') as f:
                self.namen = json.load(f)
        except (OSError, ValueError):
            pass
        self.neural = sprache.NeuraleStimme(WURZEL)
        self._stimmen = self.neural.stimmen() + sprache.stimmen()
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

    def zustand(self):
        with self.sperre:
            return {
                'version': self.version,
                'cfg': self.cfg,
                'passwort_gespeichert': self._hat_passwort,
                'verbindung': {'zustand': self.netz.zustand, 'fehler': self.netz.fehler},
                'vocoder': self.vocoder.name,
                'erkennung': {'bereit': bool(self.erkennung.prozess and self.erkennung.prozess.poll() is None),
                              'verfuegbar': self.erkennung.verfuegbar, 'fehler': self.erkennung.fehler},
                'sprachmodell': {'gewaehlt': self.cfg['stimme'].startswith(sprache.NEURAL),
                                 'bereit': self.neural.bereit, 'fehler': self.neural.fehler},
                'spiele': spiele.liste(),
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
                                     rufzeichen=self._rufzeichen(self.netz.diagnose['quelle'])[0]
                                     if getattr(self.netz, 'diagnose', None) and self.netz.diagnose['quelle'] else ''),
                'verlauf': self.verlauf[-150:],
            }

    def setze(self, werte):
        with self.sperre:
            altes_rufzeichen = self.cfg['rufzeichen']
            for k, v in werte.items():
                if k in STANDARD:
                    self.cfg[k] = type(STANDARD[k])(v)
            self.cfg['rufzeichen'] = self.cfg['rufzeichen'].strip().upper()
            # Neues Rufzeichen: die Rufzeichennennung passend dazu neu bilden
            if self.cfg['rufzeichen'] != altes_rufzeichen and 'kennung' not in werte:
                self.cfg['kennung'] = kennung_aus(self.cfg['rufzeichen'])
            with open(DATEI, 'w', encoding='utf-8') as f:
                json.dump(self.cfg, f, indent=1, ensure_ascii=False)
        if str(werte.get('stimme', '')).startswith(sprache.NEURAL):
            threading.Thread(target=self._lade_stimme, daemon=True).start()
        if 'dmr_id' in werte:
            self._hat_passwort = bool(self._passwort())
        self._weckruf.set()
        self._neu()

    def _lade_stimme(self):
        if not self.neural.bereit:
            self.hinweis('Sprachmodell wird geladen …')
            ok = self.neural.starte()
            self.hinweis('Sprachmodell bereit.' if ok else 'Sprachmodell: ' + self.neural.fehler)

    # -------------------------------------------------------------- Anmeldung
    def _passwort(self):
        try:
            r = subprocess.run(['security', 'find-generic-password', '-s', SCHLUESSELBUND,
                                '-a', str(self.cfg['dmr_id']), '-w'],
                               capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            return ''
        return r.stdout.rstrip('\n') if r.returncode == 0 else ''

    def speichere_passwort(self, passwort):
        subprocess.run(['security', 'add-generic-password', '-U', '-s', SCHLUESSELBUND,
                        '-a', str(self.cfg['dmr_id']), '-w', passwort], check=True, timeout=10)
        self._hat_passwort = True
        self._neu()

    def hotspot_id(self):
        endung = str(self.cfg['hotspot_endung']).strip()
        return int(str(self.cfg['dmr_id']) + endung.zfill(2)) if endung else int(self.cfg['dmr_id'])

    def verbinde(self):
        if not int(self.cfg['dmr_id']) or not self.cfg['rufzeichen'].strip():
            self.hinweis('Bitte zuerst DMR-ID und Rufzeichen eintragen.')
            return
        passwort = self._passwort()
        if not passwort:
            self.hinweis('Kein Hotspot-Passwort gespeichert.')
            return
        c = self.cfg
        self.netz.verbinde(c['server'], self.hotspot_id(), c['dmr_id'], c['rufzeichen'], passwort,
                           c['tg'], round(float(c['frequenz_mhz']) * 1e6))

    def trenne(self):
        self.netz.trenne()

    # ------------------------------------------------------------------ Spiel
    def starte_spiel(self, name=None):
        with self.sperre:
            if self.spiel:
                self.spiel.stopp()
            name = name or self.cfg['spiel']
            os.makedirs(os.path.join(WURZEL, 'spielstaende'), exist_ok=True)
            self.spiel = spiele.lade(name, os.path.join(WURZEL, 'spielstaende'))
            self.spiel_name = name
            self.cfg['spiel'] = name
        text = self.spiel.start()
        self.pause = False
        self.letzte_antwort = ''
        self.ohne_befehl = 0
        self._eintrag('spiel', text=text, befehl='(Spielstart)', von='')
        self.sage(text, quelle='spiel')

    # ------------------------------------------------------------ Spielstaende
    AUTOMATISCH = 'automatisch'

    def _stand_datei(self, spiel, name):
        if not re.fullmatch(r'[\w äöüÄÖÜß.-]{1,40}', name):
            raise ValueError('Name nur aus Buchstaben, Ziffern, Leerzeichen, Punkt und Bindestrich')
        return os.path.join(WURZEL, 'spielstaende', '%s--%s.stand.json' % (spiel, name))

    def spielstaende(self):
        """Gesicherte Staende des gewaehlten Spiels, neueste zuerst."""
        ordner = os.path.join(WURZEL, 'spielstaende')
        vorsilbe = (self.spiel_name or self.cfg['spiel']) + '--'
        liste = []
        try:
            for datei in os.listdir(ordner):
                if datei.startswith(vorsilbe) and datei.endswith('.stand.json'):
                    liste.append({'name': datei[len(vorsilbe):-len('.stand.json')],
                                  'zeit': os.path.getmtime(os.path.join(ordner, datei))})
        except OSError:
            pass
        return sorted(liste, key=lambda s: -s['zeit'])

    def speichere_stand(self, name, leise=False):
        spiel = self.spiel
        stand = spiel.sichere() if spiel and not spiel.beendet else None
        if stand is None:
            if not leise:
                self.hinweis('Speichern geht gerade nicht (kein Spiel, Spielende oder offene Rückfrage).')
            return False
        os.makedirs(os.path.join(WURZEL, 'spielstaende'), exist_ok=True)
        datei = self._stand_datei(self.spiel_name, name)
        with open(datei + '.neu', 'w', encoding='utf-8') as f:
            json.dump({'spiel': self.spiel_name, 'zeit': time.time(), 'stand': stand}, f)
        os.replace(datei + '.neu', datei)
        if not leise:
            self.hinweis('Spielstand „%s“ gespeichert.' % name)
        return True

    def lade_stand(self, name, ansagen=True):
        spielname = self.spiel_name or self.cfg['spiel']
        with open(self._stand_datei(spielname, name), encoding='utf-8') as f:
            stand = json.load(f)['stand']
        with self.sperre:
            if self.spiel:
                self.spiel.stopp()
            self.spiel = spiele.lade(spielname, os.path.join(WURZEL, 'spielstaende'))
            self.spiel_name = spielname
            self.cfg['spiel'] = spielname
        text = self.spiel.lade_stand(stand)
        self.letzte_antwort = ''
        self.ohne_befehl = 0
        self._eintrag('spiel', text=text, befehl='(Spielstand „%s“ geladen)' % name, von='')
        if ansagen:
            self.sage(text, quelle='spiel')

    def loesche_stand(self, name):
        os.unlink(self._stand_datei(self.spiel_name or self.cfg['spiel'], name))
        self._neu()

    def _vorschlaege(self):
        spiel = self.spiel
        try:
            return list(spiel.vorschlaege()) if spiel and not spiel.beendet else []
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
            return 'Vorschlag: %s.' % liste[0]
        return 'Vorschläge: %s oder %s.' % (', '.join(liste[:-1]), liste[-1])

    def sage_vorschlaege(self):
        text = self._vorschlagstext()
        if text:
            self.sage(text, quelle='spiel')
        else:
            self.hinweis('Das Spiel bietet gerade keine Vorschläge.')

    def setze_pause(self, an):
        """Spielpause: Gehoertes wird weiter angezeigt, aber nicht als Spielzug gewertet."""
        an = bool(an)
        if an == self.pause or not (self.spiel and not self.spiel.beendet):
            return
        self.pause = an
        self.ohne_befehl = 0
        if an:
            self.hinweis('Spielpause.')
            self.sage('Spielpause. Bis es weitergeht, werden Funksprüche nicht als Spielzüge gewertet.')
        else:
            self.hinweis('Spielpause beendet.')
            self.sage(('Die Spielpause ist vorbei, es geht weiter.\n' + self.letzte_antwort).strip())
        self._neu()

    def beende_spiel(self):
        with self.sperre:
            if self.spiel:
                self.spiel.stopp()
            self.spiel = None
            self.spiel_name = ''
            self.pause = False
        self.hinweis('Spiel beendet.')

    def spiele_befehl(self, befehl, von=''):
        spiel = self.spiel
        if not spiel or spiel.beendet:
            self.hinweis('Kein laufendes Spiel – Befehl „%s“ verworfen.' % befehl)
            return
        antwort = spiel.eingabe(befehl, von)
        self._eintrag('spiel', text=antwort, befehl=befehl, von=von)
        vorweg = ''
        if self.cfg['befehl_ansagen']:
            vorweg = '%s: %s.\n' % (buchstabiere(von), befehl) if von else '%s.\n' % befehl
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
            self.hinweis('Automatische Sicherung fehlgeschlagen: %s' % fehler)
        if spiel.beendet:
            self.hinweis('Das Spiel ist zu Ende.')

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
                self.hinweis('Sendefehler: %s' % fehler)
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
        teile = sprache.stuecke(aussprache(text))
        stimme, tempo = self.cfg['stimme'], self.cfg['tempo']
        eintrag = self._eintrag('tx', text=text, clips=[], dauer=0.0,
                                status='sendet' if funk else 'lokal', quelle=auftrag['quelle'])
        schlange, halt, fehler = queue.Queue(), threading.Event(), []

        def erzeuge():
            try:
                for nr, teil in enumerate(teile):
                    if halt.is_set():
                        return
                    pcm = sprache.sprich_stueck(teil, stimme, tempo, self.neural, SPEICHER)
                    if nr == 0:                          # Vorlauf: Funkgeraete oeffnen verzoegert
                        pcm = np.concatenate([np.zeros(sprache.RATE // 4, dtype=np.int16), pcm])
                    rahmen = self.vocoder.kodiere(pcm)
                    # Mithoer-Clip: genau das, was ein Funkgeraet aus den Rahmen macht
                    clip = 'c%d_%d' % (auftrag['id'], nr)
                    self.clips[clip] = sprache.wav_bytes(vocoder.dekodiere_alle(self.vocoder, rahmen))
                    eintrag['clips'].append(clip)
                    eintrag['dauer'] += len(rahmen) * 0.02
                    schlange.put(rahmen)
                    self._neu()
            except Exception as f:
                fehler.append(f)
            finally:
                schlange.put(None)
            if funk:
                self._waerme_vor(halt, stimme, tempo)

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
                        yield self._stille

        ok = False
        if erste is not None:
            self.sendet = {'id': eintrag['id'], 'text': text, 'dauer': len(text) / 14, 'seit': time.time()}
            self._neu()
            ok = self.netz.sende(strom())
        halt.set()
        eintrag['status'] = 'gesendet' if ok and not fehler else 'abgebrochen'
        if fehler:
            raise fehler[0]

    def _waerme_vor(self, halt, stimme, tempo):
        """Waehrend ein Durchgang laeuft, den naechsten schon in den Zwischenspeicher sprechen."""
        with self.sperre:
            text = self.sendeliste[0]['text'] if self.sendeliste else ''
        try:
            for teil in sprache.stuecke(aussprache(text)):
                if halt.is_set():
                    return
                sprache.sprich_stueck(teil, stimme, tempo, self.neural, SPEICHER)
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
            self.hinweis('Talkgroup %d ist für den Hotspot fest eingetragen – Empfang ist möglich.' % tg)
        else:
            self.hinweis('Achtung: Talkgroup %d ist für den Hotspot %d bei BrandMeister nicht eingetragen. '
                         'Bis dahin kommt aus der Gruppe nichts an. Im BrandMeister-Dashboard unter '
                         '„Meine Hotspots“ → %d → „Static Talkgroups“ die %d hinzufügen.' % (tg, hotspot, hotspot, tg))

    def _vom_netz(self, art, **d):
        if art == 'hinweis':
            self.hinweis(d['text'])
        elif art == 'verbindung':
            if d['fehler']:
                self.hinweis('Verbindung: ' + d['fehler'])
            elif d['zustand'] == 'verbunden':
                self.hinweis('Am Master angemeldet als %s.' % self.hotspot_id())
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

    def lokaler_funkspruch(self, pcm, absender='LOKAL'):
        """Test ohne Funk: Mikrofon-Aufnahme laeuft durch Vocoder und DMR-Rahmen wie ein echter Durchgang."""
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

    def _empfangsarbeit(self):
        while True:
            quelle, pcm = self._rx_schlange.get()
            try:
                self._werte_aus(quelle, pcm)
            except Exception as fehler:
                self.hinweis('Fehler bei der Auswertung: %s' % fehler)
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
        text = self.erkennung.erkenne(pcm, spiel.erkennungshinweis() if spiel else '')
        eintrag['text'] = text
        if not self.erkennung.prozess:
            eintrag['status'] = 'keine_erkennung'
        elif not spiel or spiel.beendet:
            eintrag['status'] = 'kein_spiel'
        elif self.pause:
            eintrag['status'] = 'pause'
        else:
            eintrag['befehl'] = sprache.befehl_aus_funkspruch(text, spiel)
            if not eintrag['befehl']:
                eintrag['status'] = 'kein_befehl'
                # zweimal in Folge nichts Brauchbares gehoert: den Mitspielern auf die Spruenge helfen
                self.ohne_befehl += 1
                if text and self.ohne_befehl >= 2 and self.cfg['vorschlaege'] != 'nie' and self.cfg['modus'] == 'auto':
                    self.ohne_befehl = 0
                    self.sage_vorschlaege()
            elif self.cfg['modus'] == 'auto':
                eintrag['status'] = 'gespielt'
                self._neu()
                self.spiele_befehl(eintrag['befehl'], rufzeichen)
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
            self.spiele_befehl(befehl, eintrag['rufzeichen'])
        else:
            eintrag['status'] = 'verworfen'
            self._neu()

    def sprechprobe(self, text):
        """Text mit einer zweiten Stimme sprechen und wie einen Funkspruch auswerten."""
        andere = [s for s in self._stimmen if s != self.cfg['stimme'] and not s.startswith(sprache.NEURAL)]
        pcm = sprache.sprich(text, andere[0] if andere else '', 180)
        self.lokaler_funkspruch(pcm, 'PROBE')

    def stopp(self):
        self.netz.trenne()
        self.erkennung.stopp()
        self.neural.stopp()
        if self.spiel:
            self.spiel.stopp()


BUCHSTABIERTAFEL = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/', (
    'Alfa Bravo Charlie Delta Echo Foxtrott Golf Hotel India Juliett Kilo Lima Mike November Oscar '
    'Papa Quebec Romeo Sierra Tango Uniform Victor Whiskey X-Ray Yankee Zulu '
    'Null Eins Zwei Drei Vier Fünf Sechs Sieben Acht Neun Strich').split()))


def kennung_aus(rufzeichen):
    """'DJ0SH' -> 'Hier ist Delta Juliett Null Sierra Hotel mit dem Funk-Abenteuer.'"""
    woerter = [BUCHSTABIERTAFEL[z] for z in rufzeichen.upper() if z in BUCHSTABIERTAFEL]
    return 'Hier ist %s mit dem Funk-Abenteuer.' % ' '.join(woerter) if woerter else ''


def buchstabiere(rufzeichen):
    """Bleibt fuer die Anzeige, wie es ist – gesprochen wird es ueber aussprache()."""
    return rufzeichen


RUFZEICHEN = re.compile(r'(?<![A-Za-z0-9ÄÖÜäöüß])([A-Z]{1,2}[0-9][A-Z]{1,4}|[0-9][A-Z][0-9][A-Z]{1,4})(/[A-Z0-9]{1,2})?(?![A-Za-z0-9ÄÖÜäöüß])')


def aussprache(text):
    """Rufzeichen im Text durch das Funkalphabet ersetzen: 'DJ0SH, 50 ist zu klein' ->
    'Delta Juliett Null Sierra Hotel, 50 ist zu klein'. Sonst liest die Stimme sie als Wort."""
    return RUFZEICHEN.sub(lambda m: ' '.join(BUCHSTABIERTAFEL[z] for z in m.group(0)), text)
