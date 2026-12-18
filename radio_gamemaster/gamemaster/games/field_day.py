"""Fieldday – ein eigenes kleines Adventure fuer die Funkrunde (leicht, etwa 20 Zuege).

Die Klubstation auf dem Huegel ist noch nicht aufgebaut: Batterie, Antennenkabel und Mikrofon
fehlen, die Huette ist abgeschlossen. Ziel ist die erste Funkverbindung des Tages.

Sechs Orte, sechs Gegenstaende und genau ein Weg zu scheitern: Wer bei eingeschaltetem Geraet
CQ ruft, bevor das Antennenkabel dran ist, dem brennt die Endstufe durch – ein Ersatzgeraet
gibt es nicht, das Spiel ist verloren. Das Geraet warnt vorher. Das Spiel kennt Deutsch und
Englisch; der Spielstand ist von der Sprache unabhaengig. Vorschlaege und der Loesungsweg
werden aus der aktuellen Lage berechnet.

Im Spassmodus (Schalter im Dashboard) kommen Slapstick und Nebensachen dazu: Jede Panne passiert
einmal, die Geranie im Blumentopf laesst sich giessen, auf dem Mast sitzt eine Kraehe. Auf Punkte
und Loesungsweg hat das keinen Einfluss.
"""
from collections import deque

from . import Spiel

NAME = 'Fieldday – Station auf Sendung (leicht)'
NAMEN = {'en': 'Field Day – get on the air (easy)'}
SPRACHEN = ('de', 'en')

D, E = 0, 1                                  # Spalten der Textpaare (deutsch, englisch)

# ---- Orte: Name, Beschreibung, Ausgaenge {richtung: ort} -----------------------------------
ORTE = {
    'parkplatz': (('Parkplatz', 'Car park'),
                  ('Du stehst auf dem Schotterparkplatz unterhalb des Hügels. Hier parkt das Auto des Ortsverbands.',
                   'You are on the gravel car park below the hill. The radio club\'s car is parked here.'),
                  {'n': 'wiese'}),
    'wiese': (('Wiese', 'Meadow'),
              ('Du stehst auf der Wiese vor der Klubhütte. Neben der Tür steht ein Blumentopf.',
               'You are on the meadow in front of the club hut. A flowerpot stands next to the door.'),
              {'s': 'parkplatz', 'n': 'huette', 'o': 'schuppen', 'w': 'mast'}),
    'schuppen': (('Schuppen', 'Shed'),
                 ('Du bist im Geräteschuppen. Es riecht nach Öl und altem Holz.',
                  'You are in the tool shed. It smells of oil and old wood.'),
                 {'w': 'wiese'}),
    'mast': (('Am Mast', 'At the mast'),
             ('Du stehst am Fuß des Antennenmastes. Oben hängt die Antenne.',
              'You are at the foot of the antenna mast. The antenna sits at the top.'),
             {'o': 'wiese', 'hoch': 'spitze'}),
    'spitze': (('Mastspitze', 'Top of the mast'),
               ('Du stehst oben auf der Leiter an der Mastspitze. Die Aussicht ist herrlich. Direkt vor dir ist die Buchse der Antenne.',
                'You are at the top of the ladder at the mast head. The view is wonderful. Right in front of you is the antenna socket.'),
               {'runter': 'mast'}),
    'huette': (('Klubhütte', 'Club hut'),
               ('Du bist in der Klubhütte. Auf dem Tisch steht das Funkgerät, darunter ist eine Schublade.',
                'You are in the club hut. The radio stands on the table, with a drawer underneath.'),
               {'s': 'wiese'}),
}
RICHTUNG = {'n': ('Norden', 'north'), 's': ('Süden', 'south'), 'o': ('Osten', 'east'), 'w': ('Westen', 'west'),
            'hoch': ('hoch', 'up'), 'runter': ('runter', 'down')}

# ---- Gegenstaende: Name, Satz "liegt hier", Startort, Versteck (Flagge, die ihn sichtbar macht)
DINGE = {
    'batterie': (('Batterie', 'battery'), ('Im Kofferraum liegt eine Batterie.', 'There is a battery in the trunk.'),
                 'parkplatz', 'kofferraum_offen'),
    'schluessel': (('Schlüssel', 'key'), ('Hier liegt ein Schlüssel.', 'There is a key here.'), 'wiese', 'topf_gehoben'),
    'leiter': (('Leiter', 'ladder'), ('An der Wand lehnt eine Leiter.', 'A ladder leans against the wall.'), 'schuppen', None),
    'kabel': (('Kabel', 'cable'), ('Hier liegt eine Rolle Antennenkabel.', 'There is a reel of antenna cable here.'),
              'schuppen', None),
    'mikrofon': (('Mikrofon', 'microphone'), ('In der Schublade liegt ein Mikrofon.', 'There is a microphone in the drawer.'),
                 'huette', 'schublade_offen'),
    'kaffee': (('Kaffee', 'coffee'), ('Auf der Fensterbank steht eine Thermoskanne Kaffee.',
                                      'A thermos flask of coffee stands on the window sill.'), 'huette', None),
}
# feste Dinge (nicht tragbar): Name fuer Vorschlaege
FEST = {'kofferraum': ('Kofferraum', 'trunk'), 'topf': ('Blumentopf', 'flowerpot'), 'tuer': ('Tür', 'door'),
        'mast': ('Mast', 'mast'), 'funkgeraet': ('Funkgerät', 'radio'), 'schublade': ('Schublade', 'drawer'),
        'cq': ('CQ', 'CQ'), 'kraehe': ('Krähe', 'crow')}
VERB = {'nimm': ('nimm', 'take'), 'lege': ('lege', 'drop'), 'schau': ('untersuche', 'examine'), 'oeffne': ('öffne', 'open'),
        'verbinde': ('verbinde', 'connect'), 'klettere': ('klettere', 'climb'), 'schalte': ('schalte', 'switch'),
        'rufe': ('rufe', 'call'), 'trinke': ('trinke', 'drink'), 'inventar': ('Inventar', 'inventory'),
        'hilfe': ('Hilfe', 'help'), 'punkte': ('Punkte', 'score'), 'gehe': ('gehe', 'go'), 'benutze': ('benutze', 'use'),
        'giesse': ('gieße', 'water')}

# ---- Woerter je Sprache: wort -> (art, id) --------------------------------------------------
def _tafel(**gruppen):
    tafel = {}
    for art, eintraege in gruppen.items():
        for kennung, woerter in eintraege.items():
            for wort in woerter.split():
                tafel[wort] = (art, kennung)
    return tafel


WORTE = {
    'de': _tafel(
        richtung={'n': 'norden nord n', 's': 'süden sueden süd sued s', 'o': 'osten ost o', 'w': 'westen west w',
                  'hoch': 'hoch rauf hinauf herauf oben aufwärts aufwaerts empor',
                  'runter': 'runter hinunter hinab herunter unten abwärts abwaerts'},
        verb={'gehe': 'gehe geh laufe', 'nimm': 'nimm nehme nehmen greife', 'lege': 'lege leg ablegen',
              'schau': 'schau schaue untersuche betrachte umsehen lies', 'oeffne': 'öffne oeffne öffnen hebe',
              'verbinde': 'verbinde verbinden anschließen schließe stecke befestige montiere',
              'klettere': 'klettere klettern steige steig', 'schalte': 'schalte einschalten starte',
              'rufe': 'rufe rufen funke', 'trinke': 'trinke trinken', 'inventar': 'inventar',
              'hilfe': 'hilfe', 'punkte': 'punkte punktestand', 'benutze': 'benutze verwende',
              'giesse': 'gieße giesse gießen giessen gieß wässere bewässere'},
        ding={'schluessel': 'schlüssel schluessel', 'batterie': 'batterie akku', 'leiter': 'leiter',
              'kabel': 'kabel koaxkabel antennenkabel', 'mikrofon': 'mikrofon mikro', 'kaffee': 'kaffee thermoskanne kanne',
              'kofferraum': 'kofferraum auto wagen', 'topf': 'blumentopf topf blume blumen geranie',
              'kraehe': 'krähe kraehe vogel', 'tuer': 'tür tuer hütte',
              'mast': 'mast antenne', 'funkgeraet': 'funkgerät funkgeraet gerät station', 'schublade': 'schublade tisch',
              'cq': 'cq', 'alles': 'alles'}),
    'en': _tafel(
        richtung={'n': 'north n', 's': 'south s', 'o': 'east e', 'w': 'west w', 'hoch': 'up upwards', 'runter': 'down downwards'},
        verb={'gehe': 'go walk', 'nimm': 'take grab pick', 'lege': 'drop', 'schau': 'look examine inspect search read',
              'oeffne': 'open lift', 'verbinde': 'connect attach plug mount', 'klettere': 'climb',
              'schalte': 'switch turn power', 'rufe': 'call transmit', 'trinke': 'drink', 'inventory': 'inventory',
              'hilfe': 'help', 'punkte': 'score points', 'benutze': 'use', 'giesse': 'water watering'},
        ding={'schluessel': 'key', 'batterie': 'battery', 'leiter': 'ladder', 'kabel': 'cable coax',
              'mikrofon': 'microphone', 'kaffee': 'coffee thermos flask', 'kofferraum': 'trunk boot car',
              'topf': 'flowerpot pot flower flowers geranium', 'kraehe': 'crow bird', 'tuer': 'door hut cabin', 'mast': 'mast antenna aerial',
              'funkgeraet': 'radio transceiver', 'schublade': 'drawer table', 'cq': 'cq', 'alles': 'everything all'}),
}
WORTE['en']['inventory'] = ('verb', 'inventar')

# typische Hoerfehler der Erkennung
ALIASE = {'de': {'giese': 'gieße', 'gieße': 'gieße', 'seku': 'cq', 'zeku': 'cq', 'cecu': 'cq', 'mikrophon': 'mikrofon', 'schlüsse': 'schlüssel'},
          'en': {'seekyou': 'cq', 'sequ': 'cq', 'mic': 'microphone', 'aerials': 'aerial'}}       # nicht 'mike': Funkalphabet

PUNKTE = {'schluessel': 10, 'tuer_offen': 10, 'antenne': 20, 'strom': 20, 'mikro': 10, 'an': 10, 'qso': 20}

TEXTE = {
    'start': ('Fieldday! Die Sonne scheint, aber die Klubstation ist noch nicht aufgebaut. '
              'Bring sie auf Sendung und mach die erste Funkverbindung des Tages. '
              'Sag Hilfe, wenn du nicht weiterweißt.',
              'Field day! The sun is shining, but the club station is not set up yet. '
              'Get it on the air and make the first contact of the day. Say help if you are stuck.'),
    'hilfe': ('Befehle sind ein oder zwei Wörter: eine Richtung wie Norden, oder nimm, lege, untersuche, öffne, '
              'verbinde, klettere, schalte Funkgerät, rufe CQ. Inventar zeigt, was du trägst, Punkte den Stand.',
              'Commands are one or two words: a direction such as north, or take, drop, examine, open, connect, '
              'climb, switch radio, call CQ. Inventory shows what you carry, score shows the points.'),
    'unklar': ('Das habe ich nicht verstanden. Sag Hilfe für die Befehle.', 'I did not understand that. Say help for the commands.'),
    'kein_weg': ('Dort geht es nicht weiter.', 'You cannot go that way.'),
    'tuer_zu': ('Die Tür der Hütte ist abgeschlossen. Der Schlüssel liegt bestimmt irgendwo in der Nähe.',
                'The door of the hut is locked. The key is surely somewhere nearby.'),
    'tuer_auf': ('Du schließt die Tür mit dem Schlüssel auf.', 'You unlock the door with the key.'),
    'tuer_schon': ('Die Tür ist schon offen.', 'The door is already open.'),
    'ohne_leiter': ('Der Mast ist glatt, ohne Leiter kommst du nicht hinauf. Im Schuppen könnte eine stehen.',
                    'The mast is smooth; without a ladder you cannot get up. There might be one in the shed.'),
    'leiter_stellen': ('Du stellst die Leiter an den Mast und steigst hinauf.', 'You set the ladder against the mast and climb up.'),
    'nichts_klettern': ('Hier gibt es nichts zum Klettern.', 'There is nothing to climb here.'),
    'genommen': ('%s genommen.', 'You take the %s.'),
    'nicht_hier': ('Das sehe ich hier nicht.', 'I do not see that here.'),
    'hast_schon': ('Das trägst du schon.', 'You are already carrying that.'),
    'was_nehmen': ('Was soll ich nehmen?', 'What shall I take?'),
    'nichts_da': ('Hier liegt nichts zum Mitnehmen.', 'There is nothing to take here.'),
    'zu_fest': ('Das lässt sich nicht mitnehmen.', 'You cannot take that.'),
    'abgelegt': ('%s abgelegt.', 'You drop the %s.'),
    'hast_nicht': ('Das hast du nicht bei dir.', 'You do not have that.'),
    'inventar': ('Du trägst: %s.', 'You are carrying: %s.'),
    'inventar_leer': ('Du trägst nichts bei dir.', 'You are not carrying anything.'),
    'punkte': ('Du hast %d von 100 Punkten.', 'You have %d of 100 points.'),
    'koffer_auf': ('Du öffnest den Kofferraum. Darin liegt eine Batterie.', 'You open the trunk. There is a battery inside.'),
    'koffer_schon': ('Der Kofferraum ist schon offen.', 'The trunk is already open.'),
    'auto': ('Ein alter Kombi mit Antenne auf dem Dach. Der Kofferraum ist zu.',
             'An old estate car with an antenna on the roof. The trunk is closed.'),
    'topf': ('Du hebst den Blumentopf an. Darunter liegt ein Schlüssel!', 'You lift the flowerpot. There is a key underneath!'),
    'topf_schon': ('Unter dem Blumentopf ist jetzt nichts mehr.', 'There is nothing under the flowerpot any more.'),
    'schublade_auf': ('Du ziehst die Schublade auf. Darin liegt ein Mikrofon.', 'You pull the drawer open. There is a microphone inside.'),
    'schublade_schon': ('Die Schublade ist schon offen.', 'The drawer is already open.'),
    'nicht_oeffnen': ('Das lässt sich nicht öffnen.', 'That cannot be opened.'),
    'mast_schau': ('Ein zehn Meter hoher Rohrmast. Oben sitzt die Antenne.', 'A tubular mast ten metres high. The antenna sits at the top.'),
    'mast_kabel': ('Vom Mast führt das Antennenkabel hinüber zur Hütte.', 'The antenna cable runs from the mast over to the hut.'),
    'nichts_besonderes': ('Du siehst nichts Besonderes.', 'You see nothing special.'),
    'geraet': ('Ein Kurzwellen-Funkgerät. %s', 'A shortwave radio. %s'),
    'fehlt_strom': ('Es hat keinen Strom.', 'It has no power.'),
    'fehlt_mikro': ('Das Mikrofon fehlt.', 'The microphone is missing.'),
    'fehlt_antenne': ('Die Antenne ist nicht angeschlossen.', 'The antenna is not connected.'),
    'bereit': ('Alles ist angeschlossen.', 'Everything is connected.'),
    'laeuft': ('Es ist eingeschaltet und rauscht leise.', 'It is switched on and hisses quietly.'),
    'was_verbinden': ('Was soll ich anschließen?', 'What shall I connect?'),
    'kabel_oben': ('Du schraubst das Kabel an die Antenne und lässt die Rolle hinunter. Es reicht genau bis in die Hütte.',
                   'You screw the cable onto the antenna and let the reel down. It reaches exactly into the hut.'),
    'kabel_falsch': ('Das Kabel gehört oben an die Antenne. Dafür musst du auf den Mast.',
                     'The cable belongs on the antenna at the top. You have to go up the mast for that.'),
    'batterie_an': ('Du klemmst die Batterie an das Funkgerät. Eine kleine Lampe glimmt auf.',
                    'You clamp the battery to the radio. A small lamp starts to glow.'),
    'mikro_an': ('Du steckst das Mikrofon ein.', 'You plug in the microphone.'),
    'nur_huette': ('Das gehört an das Funkgerät in der Hütte.', 'That belongs to the radio in the hut.'),
    'schon_dran': ('Das ist schon angeschlossen.', 'That is already connected.'),
    'nicht_verbinden': ('Das lässt sich nicht anschließen.', 'That cannot be connected.'),
    'kein_geraet': ('Hier ist kein Funkgerät.', 'There is no radio here.'),
    'ohne_strom': ('Du drückst den Knopf, aber nichts passiert. Das Funkgerät braucht Strom, zum Beispiel aus einer Batterie.',
                   'You press the button, but nothing happens. The radio needs power, for example from a battery.'),
    'eingeschaltet': ('Das Funkgerät erwacht, die Anzeige leuchtet.', 'The radio comes to life, the display lights up.'),
    'schon_an': ('Das Funkgerät läuft schon.', 'The radio is already on.'),
    'ruf_aus': ('Das Funkgerät ist aus. Schalte es zuerst ein.', 'The radio is off. Switch it on first.'),
    'ruf_ohne_mikro': ('Du hast kein Mikrofon angeschlossen. Schau doch mal in die Schublade.',
                       'No microphone is connected. Have a look in the drawer.'),
    'ohne_antenne_an': ('Achtung: Das Antennenkabel ist noch nicht angeschlossen.',
                        'Careful: the antenna cable is not connected yet.'),
    'durchgebrannt': ('Du drückst die Sendetaste und rufst CQ Fieldday. Aber das Antennenkabel ist noch nicht angeschlossen: '
                      'Die ganze Sendeleistung läuft zurück ins Gerät. Es knistert, es riecht verbrannt, dann wird die '
                      'Anzeige dunkel. Die Endstufe ist durchgebrannt, und ein Ersatzgerät gibt es leider nicht. '
                      'Der Fieldday ist für heute vorbei, du hast verloren. %s',
                      'You press the transmit key and call CQ field day. But the antenna cable is not connected yet: '
                      'all the transmit power runs back into the radio. It crackles, it smells of burning, then the '
                      'display goes dark. The power amplifier has burnt out, and sadly there is no spare radio. '
                      'The field day is over for today, you have lost. %s'),
    'ruf_draussen': ('Du rufst laut CQ über die Wiese. Nur eine Krähe antwortet. Dafür brauchst du das Funkgerät.',
                     'You shout CQ across the meadow. Only a crow answers. You need the radio for that.'),
    'gewonnen': ('Du rufst CQ Fieldday. Es knackt, dann antwortet klar und deutlich eine Station aus Norwegen: '
                 'Fünf neun, guten Morgen! Die erste Verbindung steht im Logbuch. Die Station ist auf Sendung, '
                 'du hast gewonnen. %s',
                 'You call CQ field day. A crackle, then a station from Norway answers loud and clear: '
                 'five nine, good morning! The first contact is in the logbook. The station is on the air, '
                 'you have won. %s'),
    'kaffee': ('Heiß und stark. Genau richtig für einen langen Fieldday.', 'Hot and strong. Just right for a long field day.'),
    'kein_kaffee': ('Hier gibt es nichts zu trinken.', 'There is nothing to drink here.'),
    'geladen': ('Weiter geht es beim Fieldday.', 'On we go with the field day.'),
    'ende': ('Das Spiel ist zu Ende.', 'The game is over.'),
    'wege': ('Wege: %s.', 'Exits: %s.'),
    'und': (' und ', ' and '),
}

# ---- Spassmodus: Pannen (jede einmal) und Nebensachen ---------------------------------------
SPASS = {
    'kofferraum': ('Die Heckklappe klemmt, gibt dann plötzlich nach, und du sitzt im Schotter. Immerhin ist sie jetzt auf.',
                   'The tailgate sticks, then gives way all at once, and you sit down in the gravel. At least it is open now.'),
    'topf': ('Eine empörte Kellerassel räumt das Feld.', 'An indignant woodlouse leaves the scene.'),
    'leiter': ('Beim Umdrehen räumst du mit der Leiter ein Regal leerer Farbdosen ab. Es scheppert lange.',
               'Turning round, you sweep a shelf of empty paint tins away with the ladder. The clatter goes on for a while.'),
    'kabel': ('Die Rolle wickelt sich ab und einmal um dein Bein. Du tust, als wäre das Absicht.',
              'The reel unwinds and wraps itself once round your leg. You act as if that was the plan.'),
    'klettern': ('Auf halber Höhe merkst du, dass ein Schnürsenkel offen ist. Jetzt ist es auch egal.',
                 'Halfway up you notice that a shoelace is undone. Too late to care now.'),
    'kabel_oben': ('Unten trifft die Rolle zielsicher den einzigen Blecheimer weit und breit. Die Krähe fliegt beleidigt eine Runde.',
                   'Down below the reel hits the only tin bucket far and wide. The crow flies an offended lap.'),
    'tuer': ('Beim Hineingehen stößt du dir den Kopf am Türrahmen. Der Rahmen hat schon viele Köpfe gesehen.',
             'Going in, you bang your head on the door frame. That frame has met many heads before.'),
    'schublade': ('Sie kommt allerdings gleich ganz heraus: Auf deinem Fuß landen drei Kugelschreiber und ein Stapel alter QSL-Karten.',
                  'It comes out all the way, though: three ballpoint pens and a pile of old QSL cards land on your foot.'),
    'batterie': ('Die Batterie ist schwerer als gedacht. Du trägst sie mit sehr geradem Rücken und sehr rotem Kopf.',
                 'The battery is heavier than expected. You carry it with a very straight back and a very red face.'),
    'mikrofon': ('Das Spiralkabel hat sich mit sich selbst verknotet. Du entwirrst es fast ganz.',
                 'The coiled cord has tied itself in knots. You untangle nearly all of it.'),
    'einschalten': ('Aus dem Lautsprecher kommt erst ein Rundfunksender mit Blasmusik, dann endlich Rauschen.',
                    'The loudspeaker first plays a broadcast station with brass band music, then at last just hiss.'),
    'kaffee': ('Du verbrennst dir die Zunge und sagst etwas, das nicht ins Logbuch gehört.',
               'You burn your tongue and say something that does not belong in the logbook.'),
    'kraehe_ruf': ('Sie gibt dir fünf und neun.', 'It gives you five and nine.'),
    'gewonnen': ('Vor Freude wirfst du den Kaffeebecher um. Er verfehlt das Logbuch um einen Fingerbreit.',
                 'In your joy you knock the coffee mug over. It misses the logbook by a finger\'s width.'),
    'durchgebrannt': ('Aus dem Lüfter steigt ein Rauchring. Ein sehr schöner sogar.',
                      'A smoke ring rises from the fan. A very nice one, in fact.'),
    # Nebensachen
    'geranie_durstig': ('Die Geranie darin lässt die Blätter hängen. Die könnte mal jemand gießen.',
                        'The geranium in it is drooping. Somebody should water it some time.'),
    'geranie_wach': ('Die Geranie darin steht stramm wie ein Antennenmast.', 'The geranium in it stands as straight as an antenna mast.'),
    'giessen_ohne': ('Womit denn? Die Gießkanne hat seit dem letzten Fieldday niemand mehr gesehen. '
                     'Flüssig ist hier oben höchstens der Kaffee in der Hütte.',
                     'What with? Nobody has seen the watering can since the last field day. '
                     'The only liquid up here is the coffee in the hut.'),
    'giessen': ('Du gießt einen guten Schluck Kaffee in den Blumentopf. Die Geranie richtet sich auf und wirkt plötzlich sehr wach.',
                'You pour a good swig of coffee into the flowerpot. The geranium straightens up and suddenly looks wide awake.'),
    'giessen_schon': ('Die Geranie hat genug Koffein für heute. Sie zittert schon ein wenig.',
                      'The geranium has had enough caffeine for today. It is trembling a little already.'),
    'giessen_fern': ('Die Blume steht im Topf neben der Hüttentür, auf der Wiese.', 'The flower is in the pot next to the hut door, on the meadow.'),
    'kraehe': ('Die Krähe sitzt oben auf dem Mast und beobachtet dich wie ein Prüfer von der Behörde.',
               'The crow sits on top of the mast and watches you like an examiner from the authority.'),
    'kraehe_oben': ('Die Krähe rückt einen halben Meter zur Seite und schaut dir auf die Finger.',
                    'The crow moves half a metre aside and watches your every move.'),
    'kraehe_mast': ('Oben sitzt eine Krähe.', 'A crow sits at the top.'),
    'ding': {'batterie': ('Eine Autobatterie. Auf dem Aufkleber steht: Eigentum des Ortsverbands, bitte NICHT für die Kaffeemaschine.',
                          'A car battery. The label says: property of the radio club, NOT for the coffee machine please.'),
             'schluessel': ('Ein Schlüssel mit einem Anhänger in Form eines Morsetasters.', 'A key with a fob shaped like a Morse key.'),
             'leiter': ('Eine Aluleiter. Auf jeder Sprosse klebt ein anderer Contest-Aufkleber.',
                        'An aluminium ladder. Every rung carries a different contest sticker.'),
             'kabel': ('Zwanzig Meter Koaxkabel. Jemand hat mit Filzstift draufgeschrieben: diesmal bitte das gute.',
                       'Twenty metres of coax. Someone has written on it with a felt pen: the good one this time, please.'),
             'mikrofon': ('Ein Handmikrofon. Die Sprechtaste ist von vielen Fielddays blank poliert.',
                          'A hand microphone. Many field days have polished its talk key to a shine.'),
             'kaffee': ('Eine Thermoskanne mit dem Aufdruck: Ohne Kaffee kein QSO.', 'A thermos flask with the words: no coffee, no QSO.')},
}

ETAPPEN = {'batterie': ('Batterie aus dem Auto holen', 'Get the battery from the car'),
           'schluessel': ('Schlüssel finden', 'Find the key'),
           'schuppen': ('Leiter und Kabel holen', 'Fetch ladder and cable'),
           'antenne': ('Antenne anschließen', 'Connect the antenna'),
           'station': ('Station aufbauen', 'Set up the station'),
           'qso': ('CQ rufen', 'Call CQ')}


class Fieldday(Spiel):
    def __init__(self, sprache='de'):
        self.code = sprache if sprache in SPRACHEN else 'de'
        self.s = E if self.code == 'en' else D
        self.worte = WORTE[self.code]
        self.start()

    # ---- Grundgeruest ----
    def t(self, kennung):
        return TEXTE[kennung][self.s]

    def start(self):
        self.ort = 'parkplatz'
        self.wo = {ding: daten[2] for ding, daten in DINGE.items()}      # ort | 'hand' | 'verbaut'
        self.flaggen = set()
        self.punkte = 0
        self.beendet = False
        return self.t('start') + '\n' + self._ort_text()

    def sichere(self):
        if self.beendet:
            return None
        return {'ort': self.ort, 'wo': dict(self.wo), 'flaggen': sorted(self.flaggen), 'punkte': self.punkte}

    def lade_stand(self, stand):
        self.ort, self.wo = stand['ort'], dict(stand['wo'])
        self.flaggen, self.punkte, self.beendet = set(stand['flaggen']), stand['punkte'], False
        return self.t('geladen') + '\n' + self._ort_text()

    def _setze(self, flagge):
        if flagge not in self.flaggen:
            self.flaggen.add(flagge)
            self.punkte += PUNKTE.get(flagge, 0)

    def _panne(self, kennung):
        """Im Spassmodus: die Panne zu dieser Stelle, jede nur einmal im Spiel ('' sonst)."""
        if not self.spass or 'spass_' + kennung in self.flaggen:
            return ''
        self.flaggen.add('spass_' + kennung)
        return ' ' + SPASS[kennung][self.s]

    def _einmal(self, kennung):
        """Wahr nur beim ersten Mal: Kein Slapstick wiederholt sich, wenn man wieder an dieselbe Stelle kommt."""
        if not self.spass or 'spass_' + kennung in self.flaggen:
            return False
        self.flaggen.add('spass_' + kennung)
        return True

    def _sichtbar(self, ding):
        versteck = DINGE[ding][3]
        return self.wo[ding] == self.ort and (versteck is None or versteck in self.flaggen)

    def _hat(self, ding):
        return self.wo[ding] == 'hand'

    def _offen(self, von, richtung):
        """Ob der Weg gerade begehbar ist (Tuer, Leiter)."""
        ziel = ORTE[von][2].get(richtung)
        if ziel == 'huette':
            return 'tuer_offen' in self.flaggen or self._hat('schluessel')
        if ziel == 'spitze':
            return 'leiter_steht' in self.flaggen or self._hat('leiter')
        return ziel is not None

    def _ort_text(self):
        zeilen = [ORTE[self.ort][1][self.s]]
        if self.ort == 'wiese':
            geranie = 'geranie_wach' if 'spass_gegossen' in self.flaggen else 'geranie_durstig'
            if self._einmal(geranie):
                zeilen.append(SPASS[geranie][self.s])
        if self.ort == 'mast' and self._einmal('kraehe_mast'):
            zeilen.append(SPASS['kraehe_mast'][self.s])
        if self.ort == 'parkplatz' and 'kofferraum_offen' not in self.flaggen:
            zeilen.append(('Der Kofferraum ist noch zu.', 'Its trunk is still closed.')[self.s])
        if self.ort in ('mast', 'huette') and 'antenne' in self.flaggen:
            zeilen.append(self.t('mast_kabel'))
        elif self.ort == 'mast':
            zeilen.append(('Kein Kabel führt hinauf.', 'No cable leads up to it.')[self.s])
        if self.ort == 'mast' and 'leiter_steht' in self.flaggen:
            zeilen.append(('Die Leiter lehnt am Mast.', 'The ladder leans against the mast.')[self.s])
        if self.ort == 'huette':
            zeilen.append(self._geraet_stand())
        zeilen += [DINGE[d][1][self.s] if self.wo[d] == DINGE[d][2] else
                   ('Hier liegt: %s.', 'Lying here: %s.')[self.s] % DINGE[d][0][self.s]
                   for d in DINGE if self._sichtbar(d)]
        wege = [RICHTUNG[r][self.s] for r in ORTE[self.ort][2]]
        zeilen.append(self.t('wege') % (', '.join(wege[:-1]) + self.t('und') + wege[-1] if len(wege) > 1 else wege[0]))
        return '\n'.join(zeilen)

    def _geraet_stand(self):
        if 'an' in self.flaggen:
            return self.t('laeuft') + ('' if 'antenne' in self.flaggen else ' ' + self.t('ohne_antenne_an'))
        fehlt = [self.t(k) for k, f in (('fehlt_strom', 'strom'), ('fehlt_mikro', 'mikro'), ('fehlt_antenne', 'antenne'))
                 if f not in self.flaggen]
        return ' '.join(fehlt) if fehlt else self.t('bereit')

    # ---- Eingabe ----
    def _lies(self, text):
        verb = ding = richtung = None
        for wort in text.lower().replace(',', ' ').replace('.', ' ').split():
            wort = ALIASE[self.code].get(wort, wort)
            art, kennung = self.worte.get(wort, (None, None))
            if art == 'verb' and verb is None:
                verb = kennung
            elif art == 'ding' and ding is None:
                ding = kennung
            elif art == 'richtung' and richtung is None:
                richtung = kennung
        return verb, ding, richtung

    def eingabe(self, text, spieler=''):
        if self.beendet:
            return self.t('ende')
        verb, ding, richtung = self._lies(text)
        if verb == 'benutze':                       # "benutze X" auf die passende Handlung abbilden
            verb = {'schluessel': 'oeffne', 'tuer': 'oeffne', 'leiter': 'klettere', 'mast': 'klettere',
                    'batterie': 'verbinde', 'kabel': 'verbinde', 'mikrofon': 'verbinde', 'kaffee': 'trinke',
                    'funkgeraet': ('rufe' if 'antenne' in self.flaggen else 'schau') if 'an' in self.flaggen else 'schalte', 'kofferraum': 'oeffne',
                    'topf': 'schau', 'schublade': 'oeffne', 'cq': 'rufe'}.get(ding)
            if ding == 'schluessel':
                ding = 'tuer'
        if richtung and verb in (None, 'gehe', 'klettere'):
            return self._gehe(richtung)
        if verb is None and ding == 'cq':
            verb = 'rufe'
        handlung = getattr(self, '_tu_' + verb, None) if verb else None
        if handlung is None:
            return self.t('unklar')
        return handlung(ding)

    def _gehe(self, richtung):
        ziel = ORTE[self.ort][2].get(richtung)
        if ziel is None:
            return self.t('kein_weg')
        vorweg = ''
        if ziel == 'huette' and 'tuer_offen' not in self.flaggen:
            if not self._hat('schluessel'):
                return self.t('tuer_zu')
            self._setze('tuer_offen')
            vorweg = self.t('tuer_auf') + '\n'
        if ziel == 'huette':
            vorweg = (vorweg.rstrip('\n') + self._panne('tuer')).strip()
            vorweg += '\n' if vorweg else ''
        if ziel == 'spitze' and 'leiter_steht' not in self.flaggen:
            if not self._hat('leiter'):
                return self.t('ohne_leiter')
            self._setze('leiter_steht')
            self.wo['leiter'] = 'verbaut'
            vorweg = self.t('leiter_stellen') + self._panne('klettern') + '\n'
        self.ort = ziel
        return vorweg + self._ort_text()

    def _tu_gehe(self, ding):
        if ding == 'tuer' and self.ort == 'wiese':
            return self._gehe('n')
        if ding == 'mast' and self.ort == 'mast':
            return self._gehe('hoch')
        return self.t('unklar')

    def _tu_klettere(self, ding):
        if self.ort == 'mast':
            return self._gehe('hoch')
        if self.ort == 'spitze':
            return self._gehe('runter')
        return self.t('nichts_klettern')

    def _tu_nimm(self, ding):
        hier = [d for d in DINGE if self._sichtbar(d)]
        if ding == 'alles' or (ding is None and len(hier) == 1):
            if not hier:
                return self.t('nichts_da')
            return '\n'.join(self._tu_nimm(d) for d in hier)
        if ding is None:
            return self.t('was_nehmen') if hier else self.t('nichts_da')
        if ding not in DINGE:
            return self.t('zu_fest')
        if self._hat(ding):
            return self.t('hast_schon')
        if self.wo[ding] == 'verbaut':
            return self.t('schon_dran')
        if not self._sichtbar(ding):
            return self.t('nicht_hier')
        self.wo[ding] = 'hand'
        if ding == 'schluessel':
            self._setze('schluessel')
        return self.t('genommen') % DINGE[ding][0][self.s] + (self._panne(ding) if ding in SPASS else '')

    def _tu_lege(self, ding):
        if ding not in DINGE or not self._hat(ding):
            return self.t('hast_nicht')
        self.wo[ding] = self.ort if self.ort != 'spitze' else 'mast'      # von oben faellt es hinunter
        return self.t('abgelegt') % DINGE[ding][0][self.s]

    def _tu_inventar(self, ding):
        dabei = [DINGE[d][0][self.s] for d in DINGE if self._hat(d)]
        return self.t('inventar') % ', '.join(dabei) if dabei else self.t('inventar_leer')

    def _tu_punkte(self, ding):
        return self.t('punkte') % self.punkte

    def _tu_hilfe(self, ding):
        return self.t('hilfe')

    def _tu_schau(self, ding):
        if ding is None or ding == 'alles':
            return self._ort_text()
        if ding == 'topf' and self.ort == 'wiese':
            return self._tu_oeffne('topf')
        if ding == 'kofferraum' and self.ort == 'parkplatz':
            return self.t('koffer_schon') if 'kofferraum_offen' in self.flaggen else self.t('auto')
        if ding == 'schublade' and self.ort == 'huette':
            return self._tu_oeffne('schublade')
        if ding == 'funkgeraet' and self.ort == 'huette':
            return self.t('geraet') % self._geraet_stand()
        if ding == 'mast' and self.ort in ('mast', 'spitze', 'wiese'):
            return self.t('mast_kabel') if 'antenne' in self.flaggen else self.t('mast_schau')
        if ding == 'tuer' and self.ort == 'wiese':
            return self.t('tuer_schon') if 'tuer_offen' in self.flaggen else self.t('tuer_zu')
        if ding == 'kraehe' and self.spass and self.ort in ('wiese', 'mast', 'spitze'):
            kraehe = 'kraehe_oben' if self.ort == 'spitze' else 'kraehe'
            return SPASS[kraehe][self.s] if self._einmal('schau_' + kraehe) else self.t('nichts_besonderes')
        if ding in DINGE and (self._hat(ding) or self._sichtbar(ding)):
            return SPASS['ding'][ding][self.s] if self._einmal('schau_' + ding) else self.t('nichts_besonderes')
        return self.t('nicht_hier')

    def _tu_oeffne(self, ding):
        if ding == 'kofferraum' and self.ort == 'parkplatz':
            if 'kofferraum_offen' in self.flaggen:
                return self.t('koffer_schon')
            self._setze('kofferraum_offen')
            return self.t('koffer_auf') + self._panne('kofferraum')
        if ding == 'topf' and self.ort == 'wiese':
            if 'topf_gehoben' in self.flaggen:
                return self.t('topf_schon')
            self._setze('topf_gehoben')
            return self.t('topf') + self._panne('topf')
        if ding == 'schublade' and self.ort == 'huette':
            if 'schublade_offen' in self.flaggen:
                return self.t('schublade_schon')
            self._setze('schublade_offen')
            return self.t('schublade_auf') + self._panne('schublade')
        if ding == 'tuer' and self.ort == 'wiese':
            if 'tuer_offen' in self.flaggen:
                return self.t('tuer_schon')
            if not self._hat('schluessel'):
                return self.t('tuer_zu')
            self._setze('tuer_offen')
            return self.t('tuer_auf')
        return self.t('nicht_oeffnen') if ding else self.t('unklar')

    def _tu_verbinde(self, ding):
        if ding is None:                              # ohne Angabe: das, was hier passt
            passend = [d for d, ort in (('kabel', 'spitze'), ('batterie', 'huette'), ('mikrofon', 'huette'))
                       if self._hat(d) and self.ort == ort]
            if len(passend) != 1:
                return self.t('was_verbinden')
            ding = passend[0]
        if ding in ('mast', 'funkgeraet'):
            return self.t('was_verbinden')
        if ding not in ('kabel', 'batterie', 'mikrofon'):
            return self.t('nicht_verbinden')
        if self.wo[ding] == 'verbaut':
            return self.t('schon_dran')
        if not self._hat(ding):
            return self.t('hast_nicht')
        if ding == 'kabel':
            if self.ort != 'spitze':
                return self.t('kabel_falsch')
            self.wo['kabel'] = 'verbaut'
            self._setze('antenne')
            return self.t('kabel_oben') + self._panne('kabel_oben')
        if self.ort != 'huette':
            return self.t('nur_huette')
        self.wo[ding] = 'verbaut'
        if ding == 'batterie':
            self._setze('strom')
            return self.t('batterie_an')
        self._setze('mikro')
        return self.t('mikro_an')

    def _tu_schalte(self, ding):
        if self.ort != 'huette':
            return self.t('kein_geraet')
        if 'an' in self.flaggen:
            return self.t('schon_an')
        if 'strom' not in self.flaggen:
            return self.t('ohne_strom')
        self._setze('an')
        return self.t('eingeschaltet') + self._panne('einschalten') + ('' if 'antenne' in self.flaggen else ' ' + self.t('ohne_antenne_an'))

    def _tu_rufe(self, ding):
        if self.ort != 'huette':
            return self.t('ruf_draussen') + self._panne('kraehe_ruf')
        if 'an' not in self.flaggen:
            return self.t('ruf_aus') if 'strom' in self.flaggen else self.t('ohne_strom')
        if 'mikro' not in self.flaggen:
            return self.t('ruf_ohne_mikro')
        if 'antenne' not in self.flaggen:               # Senden ohne Antenne: die Endstufe brennt durch
            self.flaggen.add('durchgebrannt')
            self.beendet = True
            return self.t('durchgebrannt') % (self._panne('durchgebrannt').strip() + ' ' + self.t('punkte') % self.punkte).strip()
        self._setze('qso')
        self.beendet = True
        return self.t('gewonnen') % (self._panne('gewonnen').strip() + ' ' + self.t('punkte') % self.punkte).strip()

    def _tu_trinke(self, ding):
        if self._hat('kaffee') or self._sichtbar('kaffee'):
            return self.t('kaffee') + self._panne('kaffee')
        return self.t('kein_kaffee')

    def _tu_giesse(self, ding):
        """Nebensache im Spassmodus: die Geranie im Blumentopf giessen (mit dem, was da ist)."""
        if not self.spass or ding not in (None, 'topf'):
            return self.t('unklar')
        if self.ort != 'wiese':
            return SPASS['giessen_fern'][self.s]
        if 'spass_gegossen' in self.flaggen:
            return SPASS['giessen_schon'][self.s]
        if not self._hat('kaffee'):
            return SPASS['giessen_ohne'][self.s]
        self.flaggen.add('spass_gegossen')
        return SPASS['giessen'][self.s]

    # ---- Vorschlaege und Loesungsweg ----
    def _satz(self, verb, ding=None):
        """Befehl in der Spielsprache: ('nimm', 'leiter') -> 'nimm Leiter' / 'take ladder'."""
        if verb in RICHTUNG:
            return RICHTUNG[verb][self.s]
        wort = VERB[verb][self.s]
        if ding is None:
            return wort
        return '%s %s' % (wort, (DINGE[ding][0] if ding in DINGE else FEST[ding])[self.s])

    def _weg(self, ziel):
        """Erster Schritt (Richtung) auf dem kuerzesten begehbaren Weg zum Ziel, None wenn keiner."""
        schlange, gesehen = deque([(self.ort, None)]), {self.ort}
        while schlange:
            ort, erster = schlange.popleft()
            if ort == ziel:
                return erster
            for richtung, nachbar in ORTE[ort][2].items():
                if nachbar not in gesehen and self._offen(ort, richtung):
                    gesehen.add(nachbar)
                    schlange.append((nachbar, erster or richtung))
        return None

    def _hole(self, ding):
        """Naechster Zug, um ein Ding in die Hand zu bekommen."""
        ort = self.wo[ding]
        if self.ort != ort:
            return (self._weg(ort),)
        versteck = DINGE[ding][3]
        if versteck and versteck not in self.flaggen:
            return {'kofferraum_offen': ('oeffne', 'kofferraum'), 'topf_gehoben': ('schau', 'topf'),
                    'schublade_offen': ('oeffne', 'schublade')}[versteck]
        return ('nimm', ding)

    def _plan(self):
        """(Etappe, Zug) – der naechste richtige Schritt aus der aktuellen Lage."""
        f = self.flaggen
        if 'strom' not in f and not self._hat('batterie'):
            return 'batterie', self._hole('batterie')
        if 'tuer_offen' not in f and not self._hat('schluessel'):
            return 'schluessel', self._hole('schluessel')
        if 'antenne' not in f:
            if 'leiter_steht' not in f and not self._hat('leiter'):
                return 'schuppen', self._hole('leiter')
            if not self._hat('kabel'):
                return 'schuppen', self._hole('kabel')
            if self.ort != 'spitze':
                return 'antenne', (self._weg('spitze'),)
            return 'antenne', ('verbinde', 'kabel')
        if self.ort != 'huette':
            return 'station', (self._weg('huette'),)
        if 'strom' not in f:
            return 'station', ('verbinde', 'batterie')
        if 'mikro' not in f:
            return 'station', self._hole('mikrofon') if not self._hat('mikrofon') else ('verbinde', 'mikrofon')
        if 'an' not in f:
            return 'station', ('schalte', 'funkgeraet')
        return 'qso', ('rufe', 'cq')

    def loesung(self):
        if self.beendet:
            return ''
        zug = self._plan()[1]
        return self._satz(*zug) if zug and zug[0] else ''

    def loesungsetappe(self):
        return '' if self.beendet else ETAPPEN[self._plan()[0]][self.s]

    def vorschlaege(self):
        if self.beendet:
            return []
        f, liste = self.flaggen, []
        if self.ort == 'parkplatz' and 'kofferraum_offen' not in f:
            liste.append(('oeffne', 'kofferraum'))
        if self.ort == 'wiese' and 'topf_gehoben' not in f:
            liste.append(('schau', 'topf'))
        if self.ort == 'huette':
            if 'schublade_offen' not in f:
                liste.append(('oeffne', 'schublade'))
            liste += [('verbinde', d) for d in ('batterie', 'mikrofon') if self._hat(d)]
            if 'strom' in f and 'an' not in f:
                liste.append(('schalte', 'funkgeraet'))
            if 'an' in f and 'antenne' in f:           # ohne Antenne waere der Vorschlag eine Falle
                liste.append(('rufe', 'cq'))
        if self.ort == 'spitze' and self._hat('kabel'):
            liste.append(('verbinde', 'kabel'))
        liste += [('nimm', d) for d in DINGE if self._sichtbar(d)]
        if self.spass and self.ort == 'wiese' and self._hat('kaffee') and 'spass_gegossen' not in f:
            liste.append(('giesse', 'topf'))
        liste += [(r,) for r in ORTE[self.ort][2]]
        if not any(self._hat(d) for d in DINGE):
            liste.append(('schau', 'funkgeraet') if self.ort == 'huette' else ('hilfe',))
        else:
            liste.append(('inventar',))
        return [self._satz(*zug) for zug in liste][:6]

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
        if self.spass:
            return self._hinweis() + (' Water flower, examine crow, drink coffee.' if self.code == 'en'
                                      else ' Gieße Blume, untersuche Krähe, trinke Kaffee.')
        return self._hinweis()

    def _hinweis(self):
        if self.code == 'en':
            return ('Field day game: go north, south, east, west, up, down. Take key, take battery, take ladder, take cable, '
                    'open trunk, examine flowerpot, open drawer, take microphone, connect cable, connect battery, '
                    'climb mast, switch radio, call CQ, inventory, help.')
        return ('Fieldday-Spiel: Norden, Süden, Osten, Westen, hoch, runter. Nimm Schlüssel, nimm Batterie, nimm Leiter, '
                'nimm Kabel, öffne Kofferraum, untersuche Blumentopf, öffne Schublade, nimm Mikrofon, verbinde Kabel, '
                'verbinde Batterie, klettere, schalte Funkgerät, rufe CQ, Inventar, Hilfe.')


def erzeuge(ordner, sprache='de'):
    return Fieldday(sprache)
