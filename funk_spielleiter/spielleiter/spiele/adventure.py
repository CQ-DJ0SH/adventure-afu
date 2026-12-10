"""Adapter fuer das Hoehlen-Abenteuer aus ``../adventure_de`` (unveraendert).

Das Original liest mit ``lies_zeile`` und schreibt mit ``ausgabe``. Hier laeuft
es in einem eigenen Thread; beide Methoden sind auf Warteschlangen umgelenkt.
"""
import json
import os
import queue
import re
import sys
import tempfile
import threading

from . import Spiel

NAME = 'Adventure (Colossal Cave, deutsch)'

QUELLE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'adventure_de'))

# Das Original ist fuer Bildschirm und Tastatur geschrieben. Fuer den Funk werden einzelne
# Stellen umformuliert (der Originaltext in ../adventure_de bleibt unveraendert).
SPRECHFASSUNG = [
    ('Himmelsrichtungen kannst du abkürzen: N, S, O, W, NO, SO, SW, NW, dazu H für hoch und R für runter. '
     'Umlaute darfst du auch als ae, oe, ue schreiben. (Wenn du feststeckst, tippe „Hilfe“ für ein paar '
     'allgemeine Hinweise. Wie du dein Abenteuer beendest oder unterbrichst, erfährst du mit „Info“.)',
     'Zum Beispiel: „nimm Lampe“ oder „öffne Gitter“. Die Richtungen sagst du als ganzes Wort: Norden, Süden, '
     'Osten, Westen, Nordosten, Südosten, Südwesten und Nordwesten, dazu hoch und runter. Wenn du '
     'feststeckst, sage „Hilfe“ für ein paar allgemeine Hinweise. Wie du das Abenteuer beendest oder '
     'unterbrichst, erfährst du mit „Info“.'),
    ('Wenn du magst, tippe einfach W statt Westen.', ''),
    ('Gib eine Zahl von 1 bis 9 ein.', 'Nenne eine Zahl von eins bis neun.'),
    ('tippe ', 'sage '),
]

ZAHLEN = {'eins': '1', 'zwei': '2', 'drei': '3', 'vier': '4', 'fuenf': '5',
          'sechs': '6', 'sieben': '7', 'acht': '8', 'neun': '9'}


def _original():
    if QUELLE not in sys.path:
        sys.path.insert(0, QUELLE)
    import adventure
    return adventure


class Adventure(Spiel):
    def __init__(self, ordner, sprache='de'):
        self.adv = _original()
        self.sprache = self.adv.Sprache(sprache)
        self.ordner = ordner
        self.beendet = False
        self._eingaben = queue.Queue()
        self._texte = []
        self._wartet = threading.Event()        # Spiel wartet auf Eingabe (oder ist zu Ende)
        self._thread = None
        self._g = None                          # das laufende Original-Spiel
        self._frage = ''                        # 'ja_nein' / 'zahl', solange das Spiel etwas fragt
        self._ladepfad = ''
        self._frage_nr = 0
        self._letzter_befehl = ''
        self._loeser = None
        self._zugnummer = 0
        self._loesung_merker = (None, '')

    # -- Schnittstelle -----------------------------------------------------
    def start(self):
        aussen = self

        class FunkSpiel(self.adv.Spiel):
            def ausgabe(self, text, leerzeile=True):
                if text and text.strip() != '%':
                    text = '\n'.join(' '.join(absatz.split()) for absatz in text.split('\n'))
                    for alt, neu in SPRECHFASSUNG:
                        text = text.replace(alt, neu)
                    for absatz in text.split('\n'):
                        if absatz:
                            aussen._texte.append(absatz)

            def ja_nein(self, *a, **k):
                aussen._frage = 'ja_nein'
                aussen._frage_nr = a[0] if a else k.get('frage', 0)
                try:
                    return super().ja_nein(*a, **k)
                finally:
                    aussen._frage = ''

            def frage_slot(self, w2):
                aussen._frage = 'zahl'
                try:
                    return super().frage_slot(w2)
                finally:
                    aussen._frage = ''

            def spielstand_datei(self, n):
                return aussen._ladepfad or super().spielstand_datei(n)

            def lies_zeile(self):
                while True:
                    aussen._wartet.set()
                    zeile = aussen._eingaben.get()
                    if zeile is None:
                        raise aussen.adv.SpielEnde()
                    if zeile.strip():
                        return zeile.strip()

        def lauf():
            try:
                self._g = FunkSpiel(self.sprache, speicherordner=self.ordner)
                self._g.spielen()
            except Exception as fehler:                  # Fehler im Spiel anzeigen statt haengen
                self._texte.append('Interner Fehler im Spiel: %r' % (fehler,))
            self.beendet = True
            self._wartet.set()

        self._thread = threading.Thread(target=lauf, name='adventure', daemon=True)
        self._thread.start()
        return self._abholen()

    def eingabe(self, text, spieler=''):
        if self.beendet:
            return 'Das Spiel ist zu Ende.'
        self._letzter_befehl = text
        self._zugnummer += 1
        self._wartet.clear()
        self._eingaben.put(text)
        return self._abholen()

    def _abholen(self):
        self._wartet.wait(timeout=10)
        texte, self._texte = self._texte, []
        return '\n'.join(texte)

    def stopp(self):
        self._eingaben.put(None)

    # -- Spielstand -------------------------------------------------------
    def sichere(self):
        g = self._g
        if g is None or self.beendet or self._frage or not g.ort or not self._wartet.is_set():
            return None                          # mitten in einer Rueckfrage laesst sich nicht sichern
        return json.loads(json.dumps({feld: getattr(g, feld) for feld in g.ZUSTANDSFELDER}))

    def lade_stand(self, stand):
        """Nutzt das „laden“ des Originals: neues Spiel, Anleitung ablehnen, Stand einlesen."""
        self.start()
        self.eingabe('nein')
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(stand, f)
        self._ladepfad = f.name
        try:
            text = self.eingabe('laden 1')
        finally:
            self._ladepfad = ''
            os.unlink(f.name)
        return text.replace('Abenteuer 1 geladen.', 'Spielstand geladen.')

    # -- Loesungsplan -----------------------------------------------------
    def loesung(self):
        if self._g is None or not self._wartet.is_set():
            return ''
        if self._loeser is None:
            from .adventure_loesung import Loeser
            self._loeser = Loeser(self)
        if self._loesung_merker[0] == self._zugnummer:      # das Dashboard fragt oft
            return self._loesung_merker[1]
        try:
            zug = self._loeser.zug() or ''
        except Exception:                        # ein Planfehler darf das Spiel nie stoeren
            zug = ''
        self._loesung_merker = (self._zugnummer, zug)
        return zug

    def loesungsetappe(self):
        return self._loeser.etappe if self._loeser else ''

    # -- Vorschlaege fuer den naechsten Zug -------------------------------
    # Bewegungswoerter, die man ansagen kann, ohne ein Raetsel zu verraten (beste zuerst)
    RICHTUNGEN = (45, 46, 43, 44, 47, 48, 49, 50, 29, 30, 19, 11)

    def _name(self, typ, nummer):
        """Erstes deutsches Wort zu einer Vokabelnummer, mit Umlauten und gross geschrieben."""
        for wort, bedeutungen in self.sprache.vok.items():
            if bedeutungen[0] == (typ, nummer):
                wort = re.sub(r'(?<![aeq])(ae|oe|ue)', lambda m: {'ae': 'ä', 'oe': 'ö', 'ue': 'ü'}[m.group()], wort)
                return wort.capitalize()
        return ''

    def vorschlaege(self):
        g, a = self._g, self.adv
        if g is None or self.beendet:
            return []
        if self._frage == 'ja_nein':
            return ['ja', 'nein']
        if self._frage == 'zahl':
            return ['eins', 'zwei', 'drei']
        if not g.ort:
            return []
        liste = []
        if g.hier(a.LAMPE) and g.zustand[a.LAMPE] == 0 and (g.dunkel() or g.ort >= 9):
            liste.append('Lampe an')
        if g.dunkel():
            return liste or ['zurück']
        if g.zwerg_hier() and g.getragen(a.AXT):
            liste.append('wirf Axt')
        if g.bei(a.GITTER) and g.zustand[a.GITTER] == 0 and g.getragen(a.SCHLUESSEL):
            liste.append('öffne Gitter')
        for eintrag in g.am_ort.get(g.ort, []):
            if eintrag < 100 and g.fest[eintrag] == 0 and not g.getragen(eintrag):
                name = self._name(a.T_OBJEKT, eintrag)
                if name:
                    liste.append('nimm ' + name)
        ziele = {}                                   # Ziel -> Bewegungswoerter dorthin
        for fl, arg, ziel, wort in a.daten.WEGE.get(g.ort, []):
            if fl & 0xC4 or not ziel or ziel == g.ort:
                continue                             # Meldungen, Sonderfaelle, Zufallswege
            if fl and not g.bedingung_erfuellt(fl, arg):
                continue
            ziele.setdefault(ziel, []).append(wort)
        wege = []
        for woerter in ziele.values():
            bekannt = [w for w in self.RICHTUNGEN if w in woerter]
            if bekannt:
                wege.append(bekannt[0])
        liste += [self._name(a.T_BEWEGUNG, w) for w in sorted(set(wege), key=self.RICHTUNGEN.index)]
        return liste + ['Inventar']

    # -- Hilfen fuer die Spracherkennung -----------------------------------
    def normalisiere(self, wort):
        wort = self.sprache.normalisiere(wort)
        return ZAHLEN.get(wort, wort)

    def vokabular(self):
        s = self.sprache
        woerter = set(s.vok) | {w for w in s.vok_en if len(w) > 2}
        woerter |= set(s.lade_woerter)
        # einzelne Buchstaben (n, s, o, w ...) hoert die Erkennung staendig falsch
        return {w for w in woerter if len(w) > 1} - self.schlusswoerter() - self.einzelwoerter()

    def fuellwoerter(self):
        return set(self.sprache.fuellwoerter)

    def wortart(self, wort):
        bedeutung = self.sprache.bedeutungen(wort)
        return 'verb' if bedeutung and bedeutung[0][0] == self.adv.T_VERB else None

    def einzelwoerter(self):
        return {w for w in self.sprache.misc['ja'] + self.sprache.misc['nein'] if len(w) > 1}

    def schlusswoerter(self):
        return set(self.sprache.partikel)

    def aliase(self):
        return {'plug': 'plugh', 'pluck': 'plugh', 'pluch': 'plugh', 'blug': 'plugh',
                'xyzzi': 'xyzzy', 'ksyzzy': 'xyzzy', 'exit': 'raus',
                'nord': 'norden', 'sued': 'sueden', 'ost': 'osten',
                'hinauf': 'hoch', 'herauf': 'hoch', 'rauf': 'hoch',
                'hinunter': 'runter', 'hinab': 'runter', 'herunter': 'runter'}

    def erkennungshinweis(self):
        return ('Nimm die Lampe. Lampe an. Gehe nach Norden. Osten. Westen. Süden. Runter. Hoch. '
                'Öffne das Gitter. Nimm den Käfig. Wirf die Axt. Inventar. Schau. Xyzzy. Plugh. Ja. Nein.')


def erzeuge(ordner):
    return Adventure(ordner)
