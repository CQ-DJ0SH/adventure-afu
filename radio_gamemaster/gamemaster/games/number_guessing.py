"""Mini-Spiel als Vorlage fuer eigene Spiele: Zahl zwischen 1 und 100 raten."""
import random

from . import Spiel

NAME = 'Zahlenraten (Beispiel)'
NAMEN = {'en': 'Guess the number (example)'}
SPRACHEN = ('de', 'en')

TEXTE = {
    'de': {'start': 'Ich habe mir eine Zahl zwischen 1 und 100 ausgedacht. Wer rät sie?',
           'zahl': 'Bitte eine Zahl nennen.', 'klein': '%s%d ist zu klein.', 'gross': '%s%d ist zu groß.',
           'richtig': '%sRichtig! Es war die %d. Das waren %d Versuche.',
           'weiter': 'Weiter geht es. Bisher gab es %d Versuche.'},
    'en': {'start': 'I am thinking of a number between 1 and 100. Who can guess it?',
           'zahl': 'Please say a number.', 'klein': '%s%d is too low.', 'gross': '%s%d is too high.',
           'richtig': '%sCorrect! It was %d. That took %d guesses.',
           'weiter': 'On we go. So far there have been %d guesses.'},
}
EINER_EN = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten',
            'eleven', 'twelve']

EINER = ['null', 'eins', 'zwei', 'drei', 'vier', 'fuenf', 'sechs', 'sieben', 'acht', 'neun', 'zehn',
         'elf', 'zwoelf']


class Zahlenraten(Spiel):
    def __init__(self, sprache='de'):
        self.t = TEXTE.get(sprache, TEXTE['de'])
        self.einer = EINER_EN if sprache == 'en' else EINER

    def start(self):
        self.zahl = random.randint(1, 100)
        self.versuche = 0
        self.beendet = False
        return self.t['start']

    def eingabe(self, text, spieler=''):
        zahlen = [int(w) for w in text.split() if w.isdigit()]
        if not zahlen:
            return self.t['zahl']
        self.versuche += 1
        tipp = zahlen[0]
        wer = (spieler + ', ') if spieler else ''
        if tipp < self.zahl:
            return self.t['klein'] % (wer, tipp)
        if tipp > self.zahl:
            return self.t['gross'] % (wer, tipp)
        self.beendet = True
        return self.t['richtig'] % (wer, tipp, self.versuche)

    def sichere(self):
        return None if self.beendet else {'zahl': self.zahl, 'versuche': self.versuche}

    def lade_stand(self, stand):
        self.zahl, self.versuche, self.beendet = stand['zahl'], stand['versuche'], False
        return self.t['weiter'] % self.versuche

    def normalisiere(self, wort):
        wort = wort.lower().replace('ü', 'ue').replace('ö', 'oe')
        return str(self.einer.index(wort)) if wort in self.einer else wort

    def vokabular(self):
        return {str(n) for n in range(1, 101)}


def erzeuge(ordner, sprache='de'):
    return Zahlenraten(sprache)
