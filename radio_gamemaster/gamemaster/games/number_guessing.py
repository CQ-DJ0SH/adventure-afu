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
EINER = ('null eins zwei drei vier fuenf sechs sieben acht neun zehn elf zwoelf dreizehn vierzehn '
         'fuenfzehn sechzehn siebzehn achtzehn neunzehn').split()
ZEHNER = 'zwanzig dreissig vierzig fuenfzig sechzig siebzig achtzig neunzig'.split()
VOR_UND = {'ein': 1, 'eins': 1, 'zwei': 2, 'drei': 3, 'vier': 4, 'fuenf': 5, 'sechs': 6, 'sieben': 7,
           'acht': 8, 'neun': 9}
EINER_EN = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen '
            'sixteen seventeen eighteen nineteen').split()
ZEHNER_EN = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()


def zahl_aus_wort(wort, englisch=False):
    """'fuenfzig' -> 50, 'siebenundneunzig' -> 97, 'hundert' -> 100; None = kein Zahlwort."""
    if englisch:
        if wort in EINER_EN:
            return EINER_EN.index(wort)
        if wort in ZEHNER_EN:
            return 20 + 10 * ZEHNER_EN.index(wort)
        return 100 if wort in ('hundred', 'onehundred') else None
    if wort in EINER:
        return EINER.index(wort)
    if wort in ('ein', 'eine'):
        return None                                 # Artikel, keine Zahl
    if wort in ZEHNER:
        return 20 + 10 * ZEHNER.index(wort)
    if wort in ('hundert', 'einhundert'):
        return 100
    vorn, und, hinten = wort.partition('und')
    if und and vorn in VOR_UND and hinten in ZEHNER:
        return VOR_UND[vorn] + 20 + 10 * ZEHNER.index(hinten)
    return None


class Zahlenraten(Spiel):
    def __init__(self, sprache='de'):
        self.t = TEXTE.get(sprache, TEXTE['de'])
        self.englisch = sprache == 'en'

    def start(self):
        self.zahl = random.randint(1, 100)
        self.versuche = 0
        self.beendet = False
        return self.t['start']

    def eingabe(self, text, spieler=''):
        zahlen = [int(w) for w in text.split() if w.isdigit()]
        if not zahlen:
            return self.t['zahl']
        # getrennt erkannte Zahlwoerter zusammenziehen: 'ninety seven'
        i = 0
        while i < len(zahlen) - 1:
            a, b = zahlen[i], zahlen[i + 1]
            if 20 <= a <= 90 and a % 10 == 0 and 0 < b < 10 and self.englisch:
                zahlen[i:i + 2] = [a + b]
            i += 1
        # die letzte Zahl zaehlt: davor steht oft das buchstabierte Rufzeichen ('Delta Kilo eins ...')
        tipp = zahlen[-1]
        if not 1 <= tipp <= 100:
            return self.t['zahl']
        self.versuche += 1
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
        wort = wort.lower().replace('ü', 'ue').replace('ö', 'oe').replace('ß', 'ss')
        zahl = zahl_aus_wort(wort, self.englisch)
        return wort if zahl is None else str(zahl)

    def vokabular(self):
        return {str(n) for n in range(1, 101)}


def erzeuge(ordner, sprache='de'):
    return Zahlenraten(sprache)
