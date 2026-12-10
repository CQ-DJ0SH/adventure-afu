"""Mini-Spiel als Vorlage fuer eigene Spiele: Zahl zwischen 1 und 100 raten."""
import random

from . import Spiel

NAME = 'Zahlenraten (Beispiel)'

EINER = ['null', 'eins', 'zwei', 'drei', 'vier', 'fuenf', 'sechs', 'sieben', 'acht', 'neun', 'zehn',
         'elf', 'zwoelf']


class Zahlenraten(Spiel):
    def start(self):
        self.zahl = random.randint(1, 100)
        self.versuche = 0
        self.beendet = False
        return 'Ich habe mir eine Zahl zwischen 1 und 100 ausgedacht. Wer rät sie?'

    def eingabe(self, text, spieler=''):
        zahlen = [int(w) for w in text.split() if w.isdigit()]
        if not zahlen:
            return 'Bitte eine Zahl nennen.'
        self.versuche += 1
        tipp = zahlen[0]
        wer = (spieler + ', ') if spieler else ''
        if tipp < self.zahl:
            return '%s%d ist zu klein.' % (wer, tipp)
        if tipp > self.zahl:
            return '%s%d ist zu groß.' % (wer, tipp)
        self.beendet = True
        return '%sRichtig! Es war die %d. Das waren %d Versuche.' % (wer, tipp, self.versuche)

    def sichere(self):
        return None if self.beendet else {'zahl': self.zahl, 'versuche': self.versuche}

    def lade_stand(self, stand):
        self.zahl, self.versuche, self.beendet = stand['zahl'], stand['versuche'], False
        return 'Weiter geht es. Bisher gab es %d Versuche.' % self.versuche

    def normalisiere(self, wort):
        wort = wort.lower().replace('ü', 'ue').replace('ö', 'oe')
        return str(EINER.index(wort)) if wort in EINER else wort

    def vokabular(self):
        return {str(n) for n in range(1, 101)}


def erzeuge(ordner):
    return Zahlenraten()
