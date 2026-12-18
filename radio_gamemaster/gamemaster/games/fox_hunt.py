"""Fuchsjagd – ein kleines Peilspiel fuer die Funkrunde (leicht, etwa 20 Zuege).

Im Wald sind drei kleine Sender versteckt, die "Fuechse". Mit dem Peilempfaenger hoert man,
aus welcher Richtung der naechste sendet und wie stark er ankommt. Die Runde laeuft durch den
Wald, findet alle drei und muss vor Ablauf der Zeit zurueck im Ziel sein.

Der Wald hat vier mal vier Orte. Die Fuechse liegen bei jedem Spiel woanders, werden aber so
ausgelost, dass die Zeit gut reicht. Verloren ist das Spiel nur, wenn die zwei Stunden um sind.
Das Spiel kennt Deutsch und Englisch; der Spielstand ist von der Sprache unabhaengig.

Im Spassmodus (Schalter im Dashboard) passiert an jedem Ort beim ersten Besuch eine kleine Panne,
und es gibt Nebensachen: rasten, trinken, rufen. Zeit kostet das nicht, Punkte und Loesungsweg
bleiben gleich.
"""
import math
import random

from . import Spiel

NAME = 'Fuchsjagd – Sender im Wald peilen (leicht)'
NAMEN = {'en': 'Fox Hunt – find the hidden transmitters (easy)'}
SPRACHEN = ('de', 'en')

D, E = 0, 1                                  # Spalten der Textpaare (deutsch, englisch)
BREITE = HOEHE = 4
START = (1, 0)                               # x nach Osten, y nach Norden
FUECHSE = 3
ZEIT = 120                                   # Minuten bis zum Zielschluss
SCHRITT, PEILEN, SUCHEN = 4, 1, 3            # Minuten je Handlung
RESERVE = 40                                 # so viel Luft laesst die Auslosung mindestens

# ---- Orte: (x, y) -> (Name, Beschreibung) ---------------------------------------------------
ORTE = {
    (0, 0): (('Waldrand', 'Edge of the forest'),
             ('Du stehst am Waldrand. Hinter dem Zaun beginnen die Felder.',
              'You are at the edge of the forest. Behind the fence the fields begin.')),
    (1, 0): (('Start und Ziel', 'Start and finish'),
             ('Du stehst am Wanderparkplatz. Hier ist das Zelt mit Start und Ziel.',
              'You are at the hikers\' car park. The tent with start and finish is here.')),
    (2, 0): (('Schranke', 'Barrier'),
             ('Du stehst an der Forstschranke. Ein breiter Weg führt in den Wald.',
              'You are at the forest barrier. A wide track leads into the forest.')),
    (3, 0): (('Holzstapel', 'Log pile'),
             ('Du stehst an einem großen Holzstapel. Es riecht nach frischem Harz.',
              'You are at a large pile of logs. It smells of fresh resin.')),
    (0, 1): (('Bach', 'Stream'),
             ('Du stehst an einem kleinen Bach. Ein Brett führt hinüber.',
              'You are at a small stream. A plank leads across.')),
    (1, 1): (('Wegkreuzung', 'Crossroads'),
             ('Du stehst an einer Wegkreuzung mit einem verwitterten Wegweiser.',
              'You are at a crossroads with a weathered signpost.')),
    (2, 1): (('Lichtung', 'Clearing'),
             ('Du stehst auf einer sonnigen Lichtung. Im Gras summen die Bienen.',
              'You are in a sunny clearing. Bees hum in the grass.')),
    (3, 1): (('Schonung', 'Plantation'),
             ('Du stehst in einer dichten Fichtenschonung. Die Zweige kratzen an der Jacke.',
              'You are in a dense spruce plantation. The branches scratch your jacket.')),
    (0, 2): (('Teich', 'Pond'),
             ('Du stehst an einem stillen Teich. Ein Frosch springt ins Wasser.',
              'You are at a quiet pond. A frog jumps into the water.')),
    (1, 2): (('Hochsitz', 'Raised hide'),
             ('Du stehst unter einem Hochsitz. Die Leiter knarrt im Wind.',
              'You are below a raised hide. Its ladder creaks in the wind.')),
    (2, 2): (('Alte Eiche', 'Old oak'),
             ('Du stehst an einer mächtigen alten Eiche. Ihre Wurzeln ragen aus dem Boden.',
              'You are at a mighty old oak. Its roots stick out of the ground.')),
    (3, 2): (('Hohlweg', 'Sunken lane'),
             ('Du stehst in einem Hohlweg. Links und rechts steigt die Böschung an.',
              'You are in a sunken lane. The banks rise on both sides.')),
    (0, 3): (('Moor', 'Bog'),
             ('Du stehst am Rand eines Moores. Der Boden schmatzt unter den Schuhen.',
              'You are at the edge of a bog. The ground squelches under your shoes.')),
    (1, 3): (('Schutzhütte', 'Shelter'),
             ('Du stehst an einer Schutzhütte mit einer Bank davor.',
              'You are at a shelter with a bench in front of it.')),
    (2, 3): (('Felsen', 'Rocks'),
             ('Du stehst zwischen moosbewachsenen Felsen.',
              'You are among moss-covered rocks.')),
    (3, 3): (('Steinbruch', 'Quarry'),
             ('Du stehst an einem alten Steinbruch. Die Wand wirft ein Echo zurück.',
              'You are at an old quarry. Its wall throws back an echo.')),
}
SCHRITTE = {'n': (0, 1), 's': (0, -1), 'o': (1, 0), 'w': (-1, 0)}
RICHTUNG = {'n': ('Norden', 'north'), 's': ('Süden', 'south'), 'o': ('Osten', 'east'), 'w': ('Westen', 'west')}
# Peilrichtungen im Uhrzeigersinn ab Norden
HIMMEL = (('Norden', 'the north'), ('Nordosten', 'the north-east'), ('Osten', 'the east'), ('Südosten', 'the south-east'),
          ('Süden', 'the south'), ('Südwesten', 'the south-west'), ('Westen', 'the west'), ('Nordwesten', 'the north-west'))
SIGNAL = (9, 8, 6, 5, 4, 3, 2)               # S-Stufe nach Entfernung in Schritten
VERB = {'peile': ('peile', 'bearing'), 'suche': ('suche', 'search'), 'karte': ('Karte', 'map'), 'zeit': ('Zeit', 'time'),
        'schau': ('schau', 'look'), 'hilfe': ('Hilfe', 'help'), 'punkte': ('Punkte', 'score'),
        'raste': ('raste', 'rest'), 'trinke': ('trinke', 'drink'), 'rufe': ('rufe', 'shout')}


def _tafel(**gruppen):
    tafel = {}
    for art, eintraege in gruppen.items():
        for kennung, woerter in eintraege.items():
            for wort in woerter.split():
                tafel[wort] = (art, kennung)
    return tafel


WORTE = {
    'de': _tafel(
        richtung={'n': 'norden nord n', 's': 'süden sueden süd sued s', 'o': 'osten ost o', 'w': 'westen west w'},
        verb={'gehe': 'gehe geh laufe lauf renne', 'peile': 'peile peilen peil peilung anpeilen',
              'suche': 'suche suchen such grabe', 'karte': 'karte laufkarte', 'zeit': 'zeit uhr',
              'schau': 'schau schaue umsehen', 'hilfe': 'hilfe', 'punkte': 'punkte punktestand',
              'raste': 'raste rasten rast pause setze sitze', 'trinke': 'trinke trinken trink',
              'rufe': 'rufe rufen ruf schreie'}),
    'en': _tafel(
        richtung={'n': 'north n', 's': 'south s', 'o': 'east e', 'w': 'west w'},
        verb={'gehe': 'go walk run', 'peile': 'bearing direction', 'suche': 'search dig',
              'karte': 'map card', 'zeit': 'time clock', 'schau': 'look', 'hilfe': 'help', 'punkte': 'score points',
              'raste': 'rest sit break', 'trinke': 'drink', 'rufe': 'shout call yell'}),
}
# typische Hoerfehler der Erkennung
ALIASE = {'de': {'pfeile': 'peile', 'beile': 'peile', 'teile': 'peile', 'peiler': 'peile', 'sucher': 'suche'},
          'en': {'baring': 'bearing', 'bearings': 'bearing', 'barring': 'bearing', 'math': 'map', 'maps': 'map'}}

TEXTE = {
    'start': ('Fuchsjagd! Im Wald sind drei kleine Sender versteckt, die Füchse. Dein Peilempfänger zeigt dir, '
              'aus welcher Richtung der nächste sendet und wie stark. Finde alle drei und sei in zwei Stunden '
              'zurück im Ziel. Sag peile, um zu peilen, und suche, wenn du am Sender stehst.',
              'Fox hunt! Three small transmitters, the foxes, are hidden in the forest. Your direction finder shows '
              'from which direction the next one transmits and how strong it is. Find all three and be back at the '
              'finish within two hours. Say bearing to take a bearing, and search when you stand at the transmitter.'),
    'hilfe': ('Befehle: eine Richtung wie Norden, Süden, Osten oder Westen. Peile zeigt Richtung und Signalstärke des '
              'nächsten Fuchses, suche sucht hier nach dem Sender. Karte sagt, wo du bist und was fehlt, Zeit die Restzeit.',
              'Commands: a direction such as north, south, east or west. Bearing gives direction and signal strength of '
              'the next fox, search looks for the transmitter here. Map tells where you are and what is missing, time '
              'the time left.'),
    'neben_schon': ('Das hast du hier schon gemacht. Weiter gehts.', 'You have already done that here. On you go.'),
    'unklar': ('Das habe ich nicht verstanden. Sag Hilfe für die Befehle.', 'I did not understand that. Say help for the commands.'),
    'rand': ('Dort endet das Wettkampfgebiet. Ein Flatterband versperrt den Weg.',
             'The competition area ends there. A barrier tape blocks the way.'),
    'wege': ('Wege: %s.', 'Exits: %s.'),
    'und': (' und ', ' and '),
    'hier_gefunden': ('Hier hast du Fuchs %d gefunden.', 'This is where you found fox %d.'),
    'peilung': ('Fuchs %d sendet aus %s. Signal S %d.', 'Fox %d transmits from %s. Signal S %d.'),
    'peilung_nah': ('Fuchs %d ist ganz nah, das Signal ist S 9 und drückt den Zeiger an den Anschlag. Such hier!',
                    'Fox %d is very close; the signal is S 9 and pins the needle. Search here!'),
    'peilung_ziel': ('Alle Füchse sind gefunden. Die Zielbake sendet aus %s. Signal S %d.',
                     'All foxes are found. The finish beacon transmits from %s. Signal S %d.'),
    'gefunden': ('Du suchst zwischen Laub und Wurzeln, und da ist er: ein kleiner Sender mit Drahtantenne. '
                 'Fuchs %d gefunden! Du stempelst deine Laufkarte.',
                 'You search among leaves and roots, and there it is: a small transmitter with a wire antenna. '
                 'Fox %d found! You punch your control card.'),
    'weiter': ('Jetzt sendet Fuchs %d.', 'Fox %d is transmitting now.'),
    'alle': ('Das war der letzte. Lauf zurück ins Ziel am Wanderparkplatz!',
             'That was the last one. Run back to the finish at the car park!'),
    'nichts': ('Du suchst alles ab, aber hier ist kein Sender. Das hat drei Minuten gekostet.',
               'You search everywhere, but there is no transmitter here. That cost three minutes.'),
    'nichts_mehr': ('Hier gibt es nichts mehr zu suchen. Alle Füchse sind gefunden, lauf ins Ziel.',
                    'There is nothing left to search for. All foxes are found; run to the finish.'),
    'karte': ('Du bist hier: %s. %s Noch %d Minuten.', 'You are here: %s. %s %d minutes left.'),
    'karte_keiner': ('Noch kein Fuchs gefunden.', 'No fox found yet.'),
    'karte_einige': ('Gefunden: %d von 3 Füchsen.', 'Found: %d of 3 foxes.'),
    'karte_alle': ('Alle 3 Füchse gefunden, es fehlt nur noch das Ziel.', 'All 3 foxes found; only the finish is missing.'),
    'zeit': ('Noch %d Minuten bis zum Zielschluss.', '%d minutes left until the finish closes.'),
    'knapp': ('Achtung, nur noch %d Minuten!', 'Careful, only %d minutes left!'),
    'punkte': ('Du hast %d von 100 Punkten.', 'You have %d of 100 points.'),
    'ziel_frueh': ('Im Ziel winkt man dir zu: Es fehlen noch Füchse!', 'At the finish they wave at you: foxes are still missing!'),
    'gewonnen': ('Du läufst durchs Ziel und gibst deine Laufkarte ab: alle drei Füchse gestempelt, nach %d Minuten. '
                 'Es gibt Applaus und eine Bratwurst. Du hast gewonnen. %s',
                 'You run through the finish and hand in your control card: all three foxes punched, after %d minutes. '
                 'There is applause and a grilled sausage. You have won. %s'),
    'verloren': ('Die zwei Stunden sind um. Im Ziel wird die Bake abgeschaltet und das Zelt abgebaut – '
                 'die Siegerehrung findet ohne dich statt. Du hast verloren. %s',
                 'The two hours are up. At the finish the beacon is switched off and the tent taken down – '
                 'the prize-giving happens without you. You have lost. %s'),
    'geladen': ('Weiter geht es bei der Fuchsjagd.', 'On we go with the fox hunt.'),
    'ende': ('Das Spiel ist zu Ende.', 'The game is over.'),
}

# ---- Spassmodus: eine Panne je Ort (beim ersten Besuch) und Nebensachen ---------------------
PANNEN = {
    (0, 0): ('Hinter dem Zaun kaut eine Kuh und mustert deinen Peilempfänger mit großer Skepsis.',
             'Behind the fence a cow chews and eyes your direction finder with deep suspicion.'),
    (2, 0): ('Du duckst dich elegant unter der Schranke durch und bleibst mit dem Rucksack hängen.',
             'You duck elegantly under the barrier and get stuck with your rucksack.'),
    (3, 0): ('Du lehnst dich kurz an. Ein Scheit rollt herunter, genau auf deinen Fuß.',
             'You lean against it for a moment. A log rolls down, right onto your foot.'),
    (0, 1): ('Das Brett wippt, du ruderst mit den Armen und kommst mit einem nassen Schuh drüben an.',
             'The plank wobbles, you flail your arms and arrive on the other side with one wet shoe.'),
    (1, 1): ('Auf dem Wegweiser steht in alle vier Richtungen: Rundweg.', 'The signpost says in all four directions: circular walk.'),
    (2, 1): ('Eine Biene interessiert sich sehr für deinen Kopfhörer.', 'A bee takes a keen interest in your headphones.'),
    (3, 1): ('Ein Zweig schnappt zurück und nimmt dir die Mütze ab. Du holst sie dir wieder.',
             'A branch snaps back and takes your cap off. You go and get it back.'),
    (0, 2): ('Der Frosch quakt genau im Takt der Fuchskennung. Zufall, bestimmt.',
             'The frog croaks exactly in time with the fox\'s call sign. Coincidence, surely.'),
    (1, 2): ('Oben räuspert sich ein Jäger. Du grüßt und tust, als würdest du Pilze suchen.',
             'Up there a hunter clears his throat. You say hello and pretend to look for mushrooms.'),
    (2, 2): ('Du stolperst über eine Wurzel und peilst kurz den Waldboden an.',
             'You trip over a root and briefly take a bearing on the forest floor.'),
    (3, 2): ('Ein Mountainbiker rauscht vorbei und ruft: Achtung! Danach.',
             'A mountain biker whizzes past and shouts: watch out! Afterwards.'),
    (0, 3): ('Dein linker Schuh bleibt stecken. Du ziehst ihn mit einem satten Schmatzen wieder heraus.',
             'Your left shoe gets stuck. You pull it out again with a rich squelch.'),
    (1, 3): ('Auf der Bank schläft ein Wanderer. Er schnarcht mit S 7.', 'A hiker is asleep on the bench. He snores at S 7.'),
    (2, 3): ('Du rutschst auf dem Moos aus und landest weich. Auf dem Moos.', 'You slip on the moss and land softly. On the moss.'),
    (3, 3): ('Jemand hat mit Kreide CQ an die Wand geschrieben. Niemand hat geantwortet.',
             'Someone has chalked CQ on the wall. Nobody has answered.'),
}
SPASS = {
    'nichts': ('Du findest einen alten Handschuh, zwei Kronkorken und eine sehr überraschte Maus.',
               'You find an old glove, two bottle caps and a very surprised mouse.'),
    'gefunden': ('Er steckte ausgerechnet im einzigen Brennnesselbusch weit und breit.',
                 'Of all places, it was in the only patch of stinging nettles far and wide.'),
    'gewonnen': ('Die Bratwurst rutscht dir vom Pappteller. Ein Dackel ist schneller als du.',
                 'The sausage slides off your paper plate. A dachshund is quicker than you.'),
    'verloren': ('Deine Bratwurst hat der Dackel vom Zeltwart bekommen.', 'Your sausage went to the tent warden\'s dachshund.'),
    'ziel_frueh': ('Jemand hält schon mal eine Bratwurst hoch. Als Ansporn.', 'Someone is already holding up a sausage. As an incentive.'),
    'raste': ('Du setzt dich auf einen Baumstumpf. Er ist feuchter, als er aussah.',
              'You sit down on a tree stump. It is damper than it looked.'),
    'raste_bank': ('Du setzt dich neben den schlafenden Wanderer auf die Bank. Sie ist frisch gestrichen. Grün.',
                   'You sit down on the bench next to the sleeping hiker. It has just been painted. Green.'),
    'raste_ziel': ('Am Zelt gibt es einen Klappstuhl. Er klappt, sobald du sitzt.',
                   'There is a folding chair at the tent. It folds as soon as you sit down.'),
    'trinke': ('Deine Trinkflasche liegt im Auto. Natürlich.', 'Your water bottle is in the car. Of course.'),
    'trinke_bach': ('Du trinkst aus dem Bach. Kalt, klar, und leicht moorig im Abgang.',
                    'You drink from the stream. Cold, clear, with a slightly boggy finish.'),
    'trinke_teich': ('Der Frosch schaut dich so lange an, bis du es lässt.', 'The frog stares at you until you think better of it.'),
    'rufe': ('Du rufst CQ in den Wald. Ein Specht antwortet in sauberem Telegrafietempo.',
             'You shout CQ into the forest. A woodpecker answers at a clean Morse speed.'),
    'rufe_bruch': ('Du rufst CQ in den Steinbruch. Das Echo gibt dir fünf neun, nennt aber kein Rufzeichen.',
                   'You shout CQ into the quarry. The echo gives you five nine but no call sign.'),
    'rufe_hide': ('Du rufst CQ. Vom Hochsitz kommt ein sehr deutliches: Psst!', 'You shout CQ. From the hide comes a very clear: shh!'),
}

ETAPPEN = {'laufen': ('Zu Fuchs %d laufen', 'Run to fox %d'), 'suchen': ('Fuchs %d suchen', 'Search for fox %d'),
           'ziel': ('Zurück ins Ziel', 'Back to the finish')}


def _abstand(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _lose(zufall):
    """Drei Verstecke, nicht am Start und so, dass der kuerzeste Lauf genug Zeit laesst."""
    felder = [ort for ort in ORTE if ort != START]
    while True:
        fuechse = zufall.sample(felder, FUECHSE)
        weg = [START] + fuechse + [START]
        schritte = sum(_abstand(a, b) for a, b in zip(weg, weg[1:]))
        if schritte * SCHRITT + FUECHSE * (PEILEN + SUCHEN) <= ZEIT - RESERVE:
            return fuechse


class Fuchsjagd(Spiel):
    def __init__(self, sprache='de', zufall=None):
        self.code = sprache if sprache in SPRACHEN else 'de'
        self.s = E if self.code == 'en' else D
        self.worte = WORTE[self.code]
        self.zufall = zufall or random.Random()
        self.start()

    # ---- Grundgeruest ----
    def t(self, kennung):
        return TEXTE[kennung][self.s]

    def start(self):
        self.ort = START
        self.fuechse = _lose(self.zufall)
        self.gefunden = 0
        self.minuten = 0
        self.gewarnt = False
        self.pannen = set()                      # Orte, deren Panne schon passiert ist (Spassmodus)
        self.beendet = False
        return self.t('start') + '\n' + self._ort_text()

    @property
    def punkte(self):
        return 25 * self.gefunden + (25 if self.beendet and self.gefunden == FUECHSE and self.minuten <= ZEIT else 0)

    def sichere(self):
        if self.beendet:
            return None
        return {'ort': list(self.ort), 'fuechse': [list(f) for f in self.fuechse], 'gefunden': self.gefunden,
                'minuten': self.minuten, 'gewarnt': self.gewarnt, 'pannen': sorted((list(p) for p in self.pannen), key=repr)}

    def lade_stand(self, stand):
        self.ort, self.fuechse = tuple(stand['ort']), [tuple(f) for f in stand['fuechse']]
        self.gefunden, self.minuten, self.gewarnt = stand['gefunden'], stand['minuten'], stand.get('gewarnt', False)
        self.pannen = {tuple(p) for p in stand.get('pannen', [])}
        self.beendet = False
        return self.t('geladen') + '\n' + self._ort_text()

    def _ziel(self):
        """Wohin es gerade geht: der naechste Fuchs oder das Ziel."""
        return self.fuechse[self.gefunden] if self.gefunden < FUECHSE else START

    def _wege(self):
        return [r for r, (dx, dy) in SCHRITTE.items() if (self.ort[0] + dx, self.ort[1] + dy) in ORTE]

    def _spass(self, kennung):
        """Im Spassmodus der Zusatz zu dieser Stelle (mit Leerzeichen davor), sonst ''."""
        return ' ' + SPASS[kennung][self.s] if self._einmal(kennung) else ''

    def _einmal(self, kennung):
        """Wahr nur beim ersten Mal: Kein Slapstick wiederholt sich in derselben Lage."""
        if not self.spass or ('s', kennung) in self.pannen:
            return False
        self.pannen.add(('s', kennung))
        return True

    def _ort_text(self, ankunft=False):
        zeilen = [ORTE[self.ort][1][self.s]]
        if ankunft and self.spass and self.ort in PANNEN and self.ort not in self.pannen:
            self.pannen.add(self.ort)                # jede Panne nur beim ersten Besuch
            zeilen.append(PANNEN[self.ort][self.s])
        zeilen += [self.t('hier_gefunden') % (nr + 1) for nr, f in enumerate(self.fuechse[:self.gefunden]) if f == self.ort]
        wege = [RICHTUNG[r][self.s] for r in self._wege()]
        zeilen.append(self.t('wege') % (', '.join(wege[:-1]) + self.t('und') + wege[-1]))
        return '\n'.join(zeilen)

    def _vergeht(self, minuten, text):
        """Zeit verbrauchen; liefert den Text, ergaenzt um Warnung oder das verlorene Ende."""
        self.minuten += minuten
        rest = ZEIT - self.minuten
        if rest < 0 or (rest == 0 and not (self.ort == START and self.gefunden == FUECHSE)):
            self.beendet = True
            return text + '\n' + self.t('verloren') % (self._spass('verloren').strip() + ' ' + self.t('punkte') % self.punkte).strip()
        if rest <= 20 and not self.gewarnt:
            self.gewarnt = True
            return text + '\n' + self.t('knapp') % rest
        return text

    # ---- Eingabe ----
    def _lies(self, text):
        verb = richtung = None
        for wort in text.lower().replace(',', ' ').replace('.', ' ').split():
            wort = ALIASE[self.code].get(wort, wort)
            art, kennung = self.worte.get(wort, (None, None))
            if art == 'verb' and verb is None:
                verb = kennung
            elif art == 'richtung' and richtung is None:
                richtung = kennung
        return verb, richtung

    def eingabe(self, text, spieler=''):
        if self.beendet:
            return self.t('ende')
        verb, richtung = self._lies(text)
        if richtung and verb in (None, 'gehe'):
            return self._gehe(richtung)
        handlung = getattr(self, '_tu_' + verb, None) if verb else None
        if handlung is None:
            return self.t('unklar')
        return handlung()

    def _gehe(self, richtung):
        dx, dy = SCHRITTE[richtung]
        ziel = (self.ort[0] + dx, self.ort[1] + dy)
        if ziel not in ORTE:
            return self.t('rand')
        self.ort = ziel
        if ziel == START and self.gefunden == FUECHSE:
            self.minuten += SCHRITT
            if self.minuten > ZEIT:
                return self._vergeht(0, ORTE[ziel][1][self.s])
            self.beendet = True
            return self.t('gewonnen') % (self.minuten, (self._spass('gewonnen').strip() + ' ' + self.t('punkte') % self.punkte).strip())
        text = self._ort_text(ankunft=True)
        if ziel == START:
            text += '\n' + self.t('ziel_frueh')
            if self.spass and START not in self.pannen:
                self.pannen.add(START)
                text += self._spass('ziel_frueh')
        return self._vergeht(SCHRITT, text)

    def _peilung(self):
        ziel = self._ziel()
        dx, dy = ziel[0] - self.ort[0], ziel[1] - self.ort[1]
        nr = self.gefunden + 1
        if (dx, dy) == (0, 0):
            return self.t('peilung_nah') % nr
        himmel = HIMMEL[round(math.degrees(math.atan2(dx, dy)) / 45) % 8][self.s]
        staerke = SIGNAL[min(abs(dx) + abs(dy), len(SIGNAL) - 1)]
        if self.gefunden == FUECHSE:
            return self.t('peilung_ziel') % (himmel, staerke)
        return self.t('peilung') % (nr, himmel, staerke)

    def _tu_peile(self):
        return self._vergeht(PEILEN, self._peilung())

    def _tu_suche(self):
        if self.gefunden == FUECHSE:
            return self.t('nichts_mehr')
        if self.ort != self._ziel():
            return self._vergeht(SUCHEN, self.t('nichts') + self._spass('nichts'))
        self.gefunden += 1
        text = self.t('gefunden') % self.gefunden + (self._spass('gefunden') if self.gefunden == 1 else '')
        text += ' ' + (self.t('alle') if self.gefunden == FUECHSE else self.t('weiter') % (self.gefunden + 1))
        return self._vergeht(SUCHEN, text)

    def _tu_karte(self):
        stand = (self.t('karte_keiner') if not self.gefunden else self.t('karte_alle') if self.gefunden == FUECHSE
                 else self.t('karte_einige') % self.gefunden)
        return self.t('karte') % (ORTE[self.ort][0][self.s], stand, ZEIT - self.minuten)

    def _tu_zeit(self):
        return self.t('zeit') % (ZEIT - self.minuten)

    def _tu_schau(self):
        return self._ort_text()

    def _tu_hilfe(self):
        return self.t('hilfe')

    def _tu_punkte(self):
        return self.t('punkte') % self.punkte

    def _tu_gehe(self):
        return self.t('unklar')

    # ---- Nebensachen im Spassmodus: kosten keine Zeit ----
    def _neben(self, art, besonders):
        if not self.spass:
            return self.t('unklar')
        kennung = besonders.get(self.ort, art)
        return SPASS[kennung][self.s] if self._einmal(kennung) else self.t('neben_schon')

    def _tu_raste(self):
        return self._neben('raste', {(1, 3): 'raste_bank', START: 'raste_ziel'})

    def _tu_trinke(self):
        return self._neben('trinke', {(0, 1): 'trinke_bach', (0, 2): 'trinke_teich'})

    def _tu_rufe(self):
        return self._neben('rufe', {(3, 3): 'rufe_bruch', (1, 2): 'rufe_hide'})

    # ---- Vorschlaege und Loesungsweg ----
    def _satz(self, zug):
        return RICHTUNG[zug][self.s] if zug in RICHTUNG else VERB[zug][self.s]

    def _plan(self):
        """(Etappe, Zug) – der naechste richtige Schritt aus der aktuellen Lage."""
        ziel = self._ziel()
        dx, dy = ziel[0] - self.ort[0], ziel[1] - self.ort[1]
        if (dx, dy) == (0, 0):
            return 'suchen', 'suche'
        if abs(dx) >= abs(dy):
            zug = 'o' if dx > 0 else 'w'
        else:
            zug = 'n' if dy > 0 else 's'
        return ('ziel' if self.gefunden == FUECHSE else 'laufen'), zug

    def loesung(self):
        return '' if self.beendet else self._satz(self._plan()[1])

    def loesungsetappe(self):
        if self.beendet:
            return ''
        etappe = ETAPPEN[self._plan()[0]][self.s]
        return etappe % (self.gefunden + 1) if '%d' in etappe else etappe

    def vorschlaege(self):
        if self.beendet:
            return []
        liste = ['peile'] + ([] if self.gefunden == FUECHSE else ['suche']) + self._wege()
        if self.spass:
            liste.append({(0, 1): 'trinke', (3, 3): 'rufe', (1, 2): 'rufe'}.get(self.ort, 'raste'))
        return [self._satz(zug) for zug in liste][:6]

    # ---- fuer den Befehlsfilter des Spielleiters ----
    def vokabular(self):
        # einzelne Buchstaben (n, s, o, w) nur getippt: am Funk stecken sie in buchstabierten Rufzeichen
        return {w for w in set(self.worte) | set(ALIASE[self.code]) if len(w) > 1}

    def wortart(self, wort):
        wort = ALIASE[self.code].get(wort, wort)
        return self.worte.get(wort, (None,))[0]

    def aliase(self):
        return {}

    def erkennungshinweis(self):
        mehr = ((' Rest, drink, shout.' if self.code == 'en' else ' Raste, trinke, rufe.') if self.spass else '')
        if self.code == 'en':
            return 'Fox hunt game: go north, south, east, west. Bearing, search, map, time, look, help, score.' + mehr
        return 'Fuchsjagd-Spiel: Norden, Süden, Osten, Westen. Peile, suche, Karte, Zeit, schau, Hilfe, Punkte.' + mehr


def erzeuge(ordner, sprache='de'):
    return Fuchsjagd(sprache)
