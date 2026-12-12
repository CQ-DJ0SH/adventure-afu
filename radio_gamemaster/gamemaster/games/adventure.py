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

NAME = 'Adventure (Colossal Cave)'
SPRACHEN = ('de', 'en')                 # das Original bringt beide Textfassungen mit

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

# ---- Englische Fassung -------------------------------------------------------------------
# Die englischen Originaltexte liegen in ../adventure_de/texte_en.py. Vorschlaege und
# Loesungsplan entstehen weiter mit den deutschen Woertern und werden erst an der Grenze
# nach aussen uebersetzt – ueber die Bedeutung (Typ, Nummer), die beide Sprachen teilen.
SPRECHFASSUNG_EN = [
    ('I should warn you that I look at only the first five letters of each word, so you\'ll have to enter '
     '"northeast" as "NE" to distinguish it from "north". (Should you get stuck, type "help" for some '
     'general hints. For information on how to end your adventure, etc., type "info".)',
     'For example: "take lamp" or "unlock grate". Say directions as whole words: north, south, east, west, '
     'northeast, southeast, southwest and northwest, also up and down. Should you get stuck, say "help" '
     'for some general hints. For information on how to end your adventure, say "info".'),
    ('If you prefer, simply type W rather than west.', ''),
    ('Enter a number from 1 to 9.', 'Say a number from one to nine.'),
    ('N/S', 'north-south'), ('E/W', 'east-west'),
    ('type ', 'say '),
]
ZAHLEN_EN = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5',
             'six': '6', 'seven': '7', 'eight': '8', 'nine': '9',
             # das Original zaehlt nur fuenf Buchstaben: "northeast" waere sonst "north"
             'northeast': 'ne', 'northwest': 'nw', 'southeast': 'se', 'southwest': 'sw'}
# Woerter ohne eigene Bedeutungsnummer
FEST_EN = {'an': 'on', 'aus': 'off', 'ja': 'yes', 'nein': 'no', 'eins': 'one', 'zwei': 'two', 'drei': 'three'}
# Welches der gleichbedeutenden englischen Woerter angezeigt wird
WORT_EN = {
    (0, 2): 'road', (0, 7): 'forward', (0, 8): 'back', (0, 11): 'out', (0, 12): 'building', (0, 19): 'in',
    (0, 23): 'passage', (0, 29): 'up', (0, 30): 'down', (0, 43): 'east', (0, 44): 'west', (0, 45): 'north',
    (0, 46): 'south', (0, 47): 'northeast', (0, 48): 'southeast', (0, 49): 'southwest', (0, 50): 'northwest',
    (0, 57): 'look', (0, 76): 'office',
    (1, 1): 'keys', (1, 2): 'lamp', (1, 10): 'pillow', (1, 16): 'magazine', (1, 17): 'dwarf', (1, 18): 'knife',
    (1, 19): 'food', (1, 20): 'bottle', (1, 21): 'water', (1, 24): 'plant', (1, 27): 'shadow',
    (1, 37): 'volcano', (1, 38): 'machine', (1, 40): 'moss', (1, 50): 'nugget', (1, 52): 'silver',
    (1, 55): 'chest', (1, 56): 'eggs', (1, 58): 'vase', (1, 60): 'pyramid', (1, 62): 'rug',
    (2, 1): 'take', (2, 2): 'drop', (2, 3): 'say', (2, 4): 'open', (2, 6): 'close', (2, 7): 'on', (2, 8): 'off',
    (2, 9): 'wave', (2, 10): 'calm', (2, 11): 'go', (2, 12): 'kill', (2, 14): 'eat', (2, 17): 'throw',
    (2, 18): 'quit', (2, 19): 'find', (2, 20): 'inventory', (2, 23): 'blast', (2, 27): 'read',
    (2, 28): 'break', (2, 29): 'wake', (2, 30): 'save', (3, 50): 'sesame', (3, 142): 'info',
}
# Das Originalvokabular kennt nur fuenf Buchstaben – fuer die Anzeige ausgeschrieben
GANZ_EN = {
    'upstr': 'upstream', 'downs': 'downstream', 'fores': 'forest', 'valle': 'valley', 'stair': 'stairs',
    'strea': 'stream', 'cobbl': 'cobble', 'surfa': 'surface', 'nowhe': 'nowhere', 'canyo': 'canyon',
    'awkwa': 'awkward', 'outdo': 'outdoors', 'barre': 'barren', 'acros': 'across', 'debri': 'debris',
    'broke': 'broken', 'depre': 'depression', 'entra': 'entrance', 'secre': 'secret', 'bedqu': 'bedquilt',
    'plove': 'plover', 'orien': 'oriental', 'caver': 'cavern', 'reser': 'reservoir', 'fissu': 'fissure',
    'oyste': 'oyster', 'mirro': 'mirror', 'stala': 'stalactite', 'drawi': 'drawings', 'pirat': 'pirate',
    'drago': 'dragon', 'messa': 'message', 'batte': 'batteries', 'diamo': 'diamonds', 'jewel': 'jewelry',
    'tride': 'trident', 'emera': 'emerald', 'spice': 'spices', 'nothi': 'nothing',
}
ETAPPEN_EN = {
    'Frische Batterien für die Lampe': 'Fresh batteries for the lamp',
    'Gitter aufschließen': 'Unlock the grate',
    'Schlange mit dem Vogel vertreiben': 'Drive off the snake with the bird',
    'Käfig ablegen': 'Drop the cage',
    'Kristallbrücke über die Spalte': 'Crystal bridge across the fissure',
    'Stab ablegen': 'Drop the rod',
    'Schätze rund um die Halle des Bergkönigs': 'Treasures around the Hall of the Mountain King',
    'Pflanze zweimal gießen': 'Water the plant twice',
    'Rostige Tür ölen': 'Oil the rusty door',
    'Flasche ablegen': 'Drop the bottle',
    'Muschel mit dem Dreizack öffnen': 'Open the clam with the trident',
    'Eier, Dreizack und Perle': 'Eggs, trident and pearl',
    'Kissen und Vase': 'Pillow and vase',
    'Smaragd aus dem Plover-Raum': 'Emerald from the Plover room',
    'Pyramide aus dem Dunkelraum': 'Pyramid from the dark room',
    'Drachen töten': 'Kill the dragon',
    'Teppich': 'Rug',
    'Troll, Bär, Kette und Gewürze': 'Troll, bear, chain and spices',
    'Kette und Gewürze': 'Chain and spices',
    'Eier vom Troll zurückzaubern': 'Conjure the eggs back from the troll',
    'Eier': 'Eggs',
    'Piratenbeute zurückholen': "Recover the pirate's loot",
    'Übrige Schätze': 'Remaining treasures',
    'Goldnugget als letzten Schatz holen': 'Fetch the gold nugget as the last treasure',
    'Piratentruhe': "Pirate's chest",
    'Zeitschrift nach Witts Ende': "Magazine to Witt's End",
    'Auf das Schließen der Höhle warten': 'Wait for the cave to close',
    'Finale im Lager': 'Finale in the repository',
}


class _Wortschatz(set):
    """Englischer Wortschatz: wie im Original zaehlen nur die ersten fuenf Buchstaben."""

    def __contains__(self, wort):
        return set.__contains__(self, wort) or (len(wort) > 5 and set.__contains__(self, wort[:5]))


def _original():
    if QUELLE not in sys.path:
        sys.path.insert(0, QUELLE)
    import adventure
    return adventure


class Adventure(Spiel):
    def __init__(self, ordner, sprache='de'):
        self.adv = _original()
        self.code = sprache if sprache in SPRACHEN else 'de'
        self.sprache = self.adv.Sprache(self.code)
        self.de = self.sprache if self.code == 'de' else self.adv.Sprache('de')   # Woerter des Loesungsplans
        self._rueck = {}                        # uebersetzter Befehl -> deutscher Befehl des Plans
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
                    for alt, neu in (SPRECHFASSUNG_EN if aussen.code == 'en' else SPRECHFASSUNG):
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
            return 'The game is over.' if self.code == 'en' else 'Das Spiel ist zu Ende.'
        if self.code == 'en':
            # Der Loesungsplan vergleicht mit seinen deutschen Befehlen; das Original zaehlt
            # nur fuenf Buchstaben, also "north east"/"northeast" vorher auf "ne" bringen.
            self._letzter_befehl = self._rueck.get(text.strip().lower(), text)
            text = re.sub(r'\b(north|south)[ -]?(east|west)\b', lambda m: m.group(1)[0] + m.group(2)[0], text.lower())
            text = ' '.join(ZAHLEN_EN.get(w, w) for w in text.split())
        else:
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
        self.eingabe('no' if self.code == 'en' else 'nein')
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(stand, f)
        self._ladepfad = f.name
        try:
            text = self.eingabe('restore 1' if self.code == 'en' else 'laden 1')
        finally:
            self._ladepfad = ''
            os.unlink(f.name)
        return (text.replace('Abenteuer 1 geladen.', 'Spielstand geladen.')
                .replace('Adventure 1 restored.', 'Saved game restored.'))

    # -- Uebersetzung der Befehle nach aussen ------------------------------
    def _aus(self, befehl):
        """Befehl aus deutschen Woertern in der Spielsprache (englisch: ueber die Wortbedeutung)."""
        if self.code != 'en' or not befehl:
            return befehl
        woerter = []
        for wort in befehl.split():
            n = self.de.normalisiere(wort)
            if n in FEST_EN:
                woerter.append(FEST_EN[n])
                continue
            bedeutung = self.de.bedeutungen(n)
            if not bedeutung:
                woerter.append(wort.lower())
                continue
            if self.sprache.vok_en.get(n[:5]) == bedeutung and len(n) <= 5:
                woerter.append(n)                    # dasselbe Wort in beiden Sprachen (fee, plugh, xyzzy)
                continue
            en = WORT_EN.get(tuple(bedeutung[0]))
            if not en:
                en = next((w for w, b in sorted(self.sprache.vok_en.items())
                           if b[0] == bedeutung[0] and len(w) > 1), n)
                en = GANZ_EN.get(en, en)
            woerter.append(en)
        uebersetzt = ' '.join(woerter)
        self._rueck[uebersetzt] = befehl
        return uebersetzt

    # -- Loesungsplan -----------------------------------------------------
    def loesung(self):
        if self._g is None or not self._wartet.is_set():
            return ''
        if self._loeser is None:
            from .adventure_solver import Loeser
            self._loeser = Loeser(self)
        if self._loesung_merker[0] == self._zugnummer:      # das Dashboard fragt oft
            return self._loesung_merker[1]
        try:
            zug = self._loeser.zug() or ''
        except Exception:                        # ein Planfehler darf das Spiel nie stoeren
            zug = ''
        zug = self._aus(zug)
        self._loesung_merker = (self._zugnummer, zug)
        return zug

    def loesungsetappe(self):
        etappe = self._loeser.etappe if self._loeser else ''
        return ETAPPEN_EN.get(etappe, etappe) if self.code == 'en' else etappe

    # -- Vorschlaege fuer den naechsten Zug -------------------------------
    # Bewegungswoerter, die man ansagen kann, ohne ein Raetsel zu verraten (beste zuerst)
    RICHTUNGEN = (45, 46, 43, 44, 47, 48, 49, 50, 29, 30, 19, 11)

    def _name(self, typ, nummer):
        """Erstes deutsches Wort zu einer Vokabelnummer, mit Umlauten und gross geschrieben."""
        for wort, bedeutungen in self.de.vok.items():
            if bedeutungen[0] == (typ, nummer):
                wort = re.sub(r'(?<![aeq])(ae|oe|ue)', lambda m: {'ae': 'ä', 'oe': 'ö', 'ue': 'ü'}[m.group()], wort)
                return wort.capitalize()
        return ''

    def vorschlaege(self):
        return [self._aus(v) for v in self._vorschlaege_de()]

    def _vorschlaege_de(self):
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
        return (ZAHLEN_EN if self.code == 'en' else ZAHLEN).get(wort, wort)

    def vokabular(self):
        s = self.sprache
        if self.code == 'en':
            woerter = {w for w in s.vok_en if len(w) > 1} | set(s.lade_woerter) | set(ZAHLEN_EN.values())
            return _Wortschatz(w for w in woerter - self.einzelwoerter() if not w.isdigit())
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

    def schlussfloskeln(self):
        # "… take lamp, over": am Ende eines Funkspruchs ist das die Betriebsfloskel, nicht die Richtung
        return {'over', 'out', 'and'} if self.code == 'en' else set()

    def aliase(self):
        if self.code == 'en':
            return {'plug': 'plugh', 'pluck': 'plugh', 'plough': 'plugh', 'xyzzi': 'xyzzy', 'lantern': 'lamp'}
        return {'plug': 'plugh', 'pluck': 'plugh', 'pluch': 'plugh', 'blug': 'plugh',
                'xyzzi': 'xyzzy', 'ksyzzy': 'xyzzy', 'exit': 'raus',
                'nord': 'norden', 'sued': 'sueden', 'ost': 'osten',
                'hinauf': 'hoch', 'herauf': 'hoch', 'rauf': 'hoch', 'oben': 'hoch', 'empor': 'hoch',
                'aufwaerts': 'hoch', 'aufwärts': 'hoch',
                'hinunter': 'runter', 'hinab': 'runter', 'herunter': 'runter', 'unten': 'runter',
                'abwaerts': 'runter', 'abwärts': 'runter'}

    def erkennungshinweis(self):
        if self.code == 'en':
            return ('Take the lamp. Lamp on. Go north. East. West. South. Down. Up. Unlock the grate. '
                    'Take the cage. Throw the axe. Inventory. Look. Xyzzy. Plugh. Yes. No.')
        return ('Nimm die Lampe. Lampe an. Gehe nach Norden. Osten. Westen. Süden. Runter. Hoch. '
                'Öffne das Gitter. Nimm den Käfig. Wirf die Axt. Inventar. Schau. Xyzzy. Plugh. Ja. Nein.')


def erzeuge(ordner, sprache='de'):
    return Adventure(ordner, sprache)
