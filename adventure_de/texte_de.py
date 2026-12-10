# -*- coding: utf-8 -*-
"""Deutsche Texte und deutsches Vokabular fuer ADVENTURE (Crowther & Woods).

Uebersetzung der englischen Originaltexte der Apple-II-Fassung (siehe texte_en.py).
Die Nummern entsprechen denen des Originals.
"""

# ----------------------------------------------------------------------------
# Lange Ortsbeschreibungen
# ----------------------------------------------------------------------------
_LABYRINTH_GLEICH = 'Du bist in einem Labyrinth verwinkelter kleiner Gänge, die alle gleich aussehen.'
_SACKGASSE = 'Sackgasse.'
_FENSTER = ('Du stehst an einem niedrigen Fenster über einer riesigen Grube, die sich nach oben außer Sicht '
            'verliert. Gut fünfzehn Meter unter dir ist undeutlich ein Boden zu erkennen. Schwaden weißen Nebels '
            'bedecken den Grund der Grube und werden nach %s hin dichter. Spuren im Staub rund um das Fenster '
            'deuten darauf hin, dass vor kurzem jemand hier war. Direkt gegenüber, acht Meter entfernt auf der '
            'anderen Seite der Grube, ist ein ähnliches Fenster, durch das man in einen erleuchteten Raum blickt. '
            'Dort ist eine schattenhafte Gestalt zu sehen, die zu dir herüberspäht.')
_GEHEIMCANYON = 'Du bist in einem geheimen Canyon mit Ausgängen nach Norden und Osten.'
_KRIECHGANG_NORD = ('Du bist durch einen sehr niedrigen, breiten Gang gekrochen, der parallel zur Nebelhalle '
                    'nördlich von ihr verläuft.')

LANG = {
 1: 'Du stehst am Ende einer Straße vor einem kleinen Backsteingebäude. Um dich herum ist Wald. Ein kleiner '
    'Bach fließt aus dem Gebäude heraus und eine Rinne hinab.',
 2: 'Du bist einen Hügel hinaufgegangen, noch immer im Wald. Auf der anderen Seite des Hügels fällt die Straße '
    'wieder ab. In der Ferne steht ein Gebäude.',
 3: 'Du bist in einem Gebäude, dem Brunnenhaus einer großen Quelle.',
 4: 'Du bist in einem Tal im Wald, neben einem Bach, der über ein felsiges Bett plätschert.',
 5: 'Du bist im lichten Wald, an einer Seite liegt ein tiefes Tal.',
 6: 'Du bist im lichten Wald, nahe einem Tal und einer Straße.',
 7: 'Zu deinen Füßen verschwindet das ganze Wasser des Bachs plätschernd in einem fünf Zentimeter breiten '
    'Schlitz im Fels. Bachabwärts ist das Bachbett nackter Fels.',
 8: 'Du bist in einer sechs Meter tiefen Senke mit einem Boden aus blanker Erde. In die Erde eingelassen ist '
    'ein starkes Stahlgitter in einer Betonfassung. Ein trockenes Bachbett führt in die Senke.',
 9: 'Du bist in einer kleinen Kammer unter einem Stahlgitter (3x3), das zur Oberfläche führt. Ein niedriger '
    'Kriechgang über Geröll führt nach Westen ins Innere.',
 10: 'Du kriechst in einem niedrigen Gang über Geröll. Am östlichen Ende des Gangs schimmert schwaches Licht.',
 11: 'Du bist in einem Schuttraum voller Zeug, das von der Oberfläche hereingespült wurde. Ein niedriger, '
     'breiter Gang mit Geröll ist hier von Schlamm und Schutt verstopft, aber ein unbequemer Canyon führt '
     'aufwärts nach Westen. Auf einem Zettel an der Wand steht: „Zauberwort XYZZY“.',
 12: 'Du bist in einem unbequemen, abschüssigen Ost-West-Canyon.',
 13: 'Du bist in einer prächtigen, zehn Meter hohen Kammer. Die Wände sind erstarrte Ströme aus '
     'orangefarbenem Stein. Ein unbequemer Canyon und ein guter Gang verlassen die Kammer nach Osten und Westen.',
 14: 'Zu deinen Füßen liegt eine kleine Grube, aus der Schwaden weißen Nebels steigen. Ein von Osten '
     'kommender Gang endet hier; nur ein schmaler Riss führt weiter.',
 15: 'Du bist an einem Ende einer gewaltigen Halle, die sich nach Westen erstreckt, so weit das Auge reicht. '
     'Zu beiden Seiten gibt es Öffnungen. In der Nähe führt eine breite Steintreppe nach unten. Die Halle ist '
     'erfüllt von weißen Nebelschwaden, die hin und her wogen, fast als wären sie lebendig. Ein kalter Wind '
     'weht die Treppe herauf. Hinter dir führt ein Gang oben durch eine Kuppel hinaus.',
 16: 'Der Riss ist viel zu schmal, als dass du ihm folgen könntest.',
 17: 'Du stehst am Ostufer einer Spalte, die quer durch die ganze Halle schneidet. Der Nebel ist hier '
     'ziemlich dicht, und die Spalte ist zu breit zum Springen.',
 18: 'Dies ist ein niedriger Raum mit einer ungelenken Notiz an der Wand. Darauf steht: „Du kriegst es nicht '
     'die Stufen hinauf“.',
 19: 'Du bist in der Halle des Bergkönigs. Gänge führen in alle Richtungen.',
 20: 'Du liegst mit gebrochenem Genick am Boden der Grube.',
 21: 'Du hast es nicht geschafft.',
 22: 'Die Kuppel lässt sich nicht erklimmen.',
 23: 'Du bist am Westende des Zweigrubenraums. In der Wand über der Grube an diesem Ende des Raums ist ein '
     'großes Loch.',
 24: 'Du bist am Boden der östlichen Grube im Zweigrubenraum. In einer Ecke der Grube steht eine kleine Öllache.',
 25: 'Du bist am Boden der westlichen Grube im Zweigrubenraum. Etwa acht Meter über dir ist ein großes Loch '
     'in der Wand.',
 26: 'Du kletterst die Pflanze hinauf und huschst durch das Loch an der Spitze.',
 27: 'Du bist auf der Westseite der Spalte in der Nebelhalle.',
 28: 'Du bist in einem niedrigen Nord-Süd-Gang an einem Loch im Boden. Das Loch führt hinab in einen '
     'Ost-West-Gang.',
 29: 'Du bist in der südlichen Seitenkammer.',
 30: 'Du bist in der westlichen Seitenkammer der Halle des Bergkönigs. Ein Gang führt von hier weiter nach '
     'Westen und aufwärts.',
 31: '%',
 32: 'Du kommst nicht an der Schlange vorbei.',
 33: 'Du bist in einem großen Raum mit einem Gang nach Süden, einem Gang nach Westen und einer Wand aus '
     'Felsbruch im Osten. Auf einem Felsen in der Mitte des Raums steht ein großes „Y2“.',
 34: 'Du bist in einem Gewirr von Felsbrocken, überall sind Risse.',
 35: _FENSTER % 'rechts',
 36: 'Du bist in einem schmutzigen, zerklüfteten Gang. Nach Osten geht ein Kriechgang. Nach Westen führt ein '
     'großer Gang. Über dir ist ein Loch zu einem weiteren Gang.',
 37: 'Du stehst am Rand einer kleinen, sauberen Grube, in die man klettern kann. Ein Kriechgang führt nach '
     'Westen.',
 38: 'Du bist am Boden einer kleinen Grube mit einem Bächlein, das durch winzige Schlitze herein- und '
     'hinausfließt.',
 39: 'Du bist in einem großen Raum voller staubiger Felsen. Im Boden ist ein großes Loch. Überall sind Risse, '
     'und ein Gang führt nach Osten.',
 40: _KRIECHGANG_NORD,
 41: 'Du bist am Westende der Nebelhalle. Ein niedriger, breiter Kriechgang führt weiter nach Westen, ein '
     'anderer nach Norden. Im Süden ist ein kleiner Gang, zwei Meter über dem Boden.',
 57: 'Du stehst am Rand einer zehn Meter tiefen Grube, an deren einer Wand eine massive orangefarbene Säule '
     'hinabführt. Du könntest hier hinunterklettern, kämst aber nicht wieder hinauf. Das Labyrinth geht auf '
     'dieser Ebene weiter.',
 59: _KRIECHGANG_NORD,
 60: 'Du bist am Ostende einer sehr langen Halle, anscheinend ohne Seitenkammern. Nach Osten steigt ein '
     'niedriger, breiter Kriechgang an. Nach Norden führt ein rundes, gut einen halben Meter weites Loch '
     'schräg nach unten.',
 61: 'Du bist am Westende einer sehr langen, gleichförmigen Halle. Die Halle mündet in einen schmalen '
     'Nord-Süd-Gang.',
 62: 'Du stehst an der Kreuzung eines hohen Nord-Süd-Gangs mit einem niedrigen Ost-West-Gang.',
 64: 'Du bist an einer verzweigten Kreuzung. Ein niedriger Gang von Norden, nur auf Händen und Knien '
     'passierbar, trifft auf einen höheren Kriechgang von Osten; zusammen bilden sie einen begehbaren Gang '
     'nach Westen. Darüber liegt außerdem ein großer Raum. Die Luft ist hier feucht.',
 65: 'Du bist in Bedquilt, einem langen Ost-West-Gang mit Löchern überall. Um aufs Geratewohl zu erkunden, '
     'wähle Norden, Süden, hoch oder runter.',
 66: 'Du bist in einem Raum, dessen Wände an Schweizer Käse erinnern. Offensichtliche Gänge führen nach '
     'Westen, Osten, Nordosten und Nordwesten. Ein Teil des Raums wird von einem großen Felsblock eingenommen.',
 67: 'Du bist am Ostende des Zweigrubenraums. Der Boden ist hier mit dünnen Felsplatten übersät, über die man '
     'leicht in die Gruben hinabsteigen kann. Ein Pfad führt an den Gruben vorbei und verbindet die Gänge im '
     'Osten und Westen. Überall sind Löcher, aber das einzige große ist in der Wand direkt über der westlichen '
     'Grube, wo du nicht hinkommst.',
 68: 'Du bist in einer großen, niedrigen, runden Kammer, deren Boden eine gewaltige, von der Decke gestürzte '
     'Platte ist (Plattenraum). Nach Osten und Westen gab es einst große Gänge, doch sie sind jetzt mit '
     'Felsbrocken gefüllt. Niedrige, kleine Gänge führen nach Norden und Süden; der südliche biegt rasch nach '
     'Westen um die Felsbrocken herum.',
 69: 'Du bist in einem geheimen Nord-Süd-Canyon über einem großen Raum.',
 70: 'Du bist in einem geheimen Nord-Süd-Canyon über einem ansehnlichen Gang.',
 71: 'Du bist in einem geheimen Canyon an einer Kreuzung dreier Canyons, die nach Norden, Süden und Südosten '
     'führen. Der nördliche ist so hoch wie die beiden anderen zusammen.',
 72: 'Du bist in einem großen, niedrigen Raum. Kriechgänge führen nach Norden, Südosten und Südwesten.',
 73: 'Sackgasse im Kriechgang.',
 74: 'Du bist in einem geheimen Canyon, der hier in Ost-West-Richtung verläuft. Er kreuzt einen sehr engen '
     'Canyon fünf Meter weiter unten. Wenn du hinuntergehst, kommst du vielleicht nicht wieder hinauf.',
 75: 'Du bist an einer breiten Stelle in einem sehr engen Nord-Süd-Canyon.',
 76: 'Der Canyon wird hier zu eng, um weiter nach Süden zu gehen.',
 77: 'Du bist in einem hohen Ost-West-Canyon. Ein niedriger, enger Kriechgang führt einen Meter nach Norden '
     'und scheint sich dann zu weiten.',
 78: 'Der Canyon endet in einem Haufen Felsbrocken -- Sackgasse.',
 79: 'Der Bach fließt durch zwei Abwasserrohre von dreißig Zentimetern Durchmesser hinaus. Es wäre ratsam, '
     'den Ausgang zu benutzen.',
 88: 'Du bist in einem langen, schmalen Korridor, der sich nach Westen außer Sicht erstreckt. Am östlichen '
     'Ende ist ein Loch, durch das du eine Fülle von Blättern siehst.',
 89: 'Hier gibt es nichts zum Klettern. Benutze „hoch“ oder „raus“, um die Grube zu verlassen.',
 90: 'Du bist die Pflanze hinauf- und aus der Grube herausgeklettert.',
 91: 'Du stehst am oberen Ende eines steilen Hangs über einem großen Raum. Du könntest hier hinunterklettern, '
     'kämst aber nicht wieder hinauf. Ein Gang führt zurück nach Norden.',
 92: 'Du bist im Riesenraum. Die Decke ist hier so hoch, dass das Licht deiner Lampe sie nicht erreicht. '
     'Höhlenartige Gänge führen nach Osten, Norden und Süden. An die Westwand ist die Inschrift gekritzelt: '
     '„Fee Fie Foe Foo“ (sic).',
 93: 'Der Gang ist hier durch einen frischen Einsturz versperrt.',
 94: 'Du bist an einem Ende eines gewaltigen Nord-Süd-Gangs.',
 95: 'Du bist in einer herrlichen Kaverne mit einem reißenden Bach, der über einen funkelnden Wasserfall in '
     'einen tosenden Strudel stürzt und durch ein Loch im Boden verschwindet. Gänge führen nach Süden und '
     'Westen hinaus.',
 96: 'Du bist im Weichen Raum. Die Wände sind mit schweren Vorhängen bedeckt, der Boden mit einem dicken '
     'Florteppich. Moos überzieht die Decke.',
 97: 'Dies ist der Orientalische Raum. Uralte orientalische Höhlenzeichnungen bedecken die Wände. Ein sanft '
     'ansteigender Gang führt aufwärts nach Norden, ein weiterer Gang nach Südosten, und ein Kriechgang (auf '
     'Händen und Knien) nach Westen.',
 98: 'Du folgst einem breiten Pfad am äußeren Rand einer großen Kaverne. Tief unten sind durch dichten weißen '
     'Nebel seltsame platschende Geräusche zu hören. Der Nebel steigt durch eine Spalte in der Decke auf. Der '
     'Pfad führt nach Süden und Westen hinaus.',
 99: 'Du bist in einem Alkoven. Ein schmaler Pfad nach Nordwesten scheint sich nach kurzer Strecke zu weiten. '
     'Ein extrem enger Tunnel führt nach Osten. Es sieht nach einer sehr engen Quetschpartie aus. Am anderen '
     'Ende ist ein unheimliches Licht zu sehen.',
 100: 'Du bist in einer kleinen Kammer, die von unheimlichem grünem Licht erhellt wird. Ein extrem enger '
      'Tunnel führt nach Westen hinaus. Ein dunkler Korridor führt nach Nordosten.',
 101: 'Du bist im Dunkelraum. Ein Korridor nach Süden ist der einzige Ausgang.',
 102: 'Du bist in einer gewölbten Halle. Ein Korallengang führte einst von hier aufwärts nach Osten, ist aber '
      'jetzt durch Schutt versperrt. Die Luft riecht nach Meerwasser.',
 103: 'Du bist in einem großen Raum, der aus Sedimentgestein gehauen ist. Boden und Wände sind übersät mit '
      'Muschelschalenstücken, die im Stein eingebettet sind. Ein flacher Gang führt abwärts, ein etwas '
      'steilerer aufwärts. Ein niedriger Gang (auf Händen und Knien) mündet von Süden ein.',
 104: 'Du bist in einem langen, abschüssigen Korridor mit zerklüfteten, scharfen Wänden.',
 105: 'Du bist in einer Sackgasse von etwa zweieinhalb Metern Durchmesser.',
 106: 'Du bist in einem Vorraum, der zu einem großen Gang im Osten führt. Kleine Gänge führen nach Westen und '
      'nach oben. Die Spuren frischer Grabungen sind unübersehbar. Ein Schild, das hier mitten in der Luft '
      'hängt, verkündet: „Höhle ab hier im Bau. Weitergehen auf eigene Gefahr. (Baufirma Witt)“',
 107: 'Du bist in einem Labyrinth verwinkelter kleiner Gänge, alle verschieden.',
 108: 'Du bist an Witts Ende. Gänge führen in *alle* Richtungen.',
 109: 'Du bist in einem Nord-Süd-Canyon von etwa acht Metern Breite. Der Boden ist von weißem Nebel bedeckt, '
      'der von Norden hereinsickert. Die Wände ragen weit über dreißig Meter in die Höhe. An einem '
      'unsichtbaren Punkt hoch über dir aufgehängt, schwebt ein riesiger zweiseitiger Spiegel parallel zu den '
      'Canyonwänden genau in deren Mitte. (Der Spiegel ist offenbar für die Zwerge gedacht, die bekanntlich '
      'äußerst eitel sind.) In jeder der beiden Wände ist in etwa fünfzehn Metern Höhe ein kleines Fenster zu '
      'sehen.',
 110: _FENSTER % 'links',
 111: 'Ein großer Stalaktit ragt von der Decke herab und reicht fast bis zum Boden darunter. Du könntest an '
      'ihm hinunterklettern und von ihm auf den Boden springen, aber danach kämst du nicht mehr an ihn heran, '
      'um wieder hinaufzuklettern.',
 112: 'Du bist in einem kleinen Labyrinth gewundener Gänge, alle verschieden.',
 113: 'Du stehst am Rand eines großen unterirdischen Stausees. Eine undurchsichtige Wolke weißen Nebels füllt '
      'den Raum und steigt rasch nach oben. Der See wird von einem Bach gespeist, der etwa drei Meter über dir '
      'aus einem Loch in der Wand stürzt und irgendwo im Nebel geräuschvoll ins Wasser platscht. Der einzige '
      'Gang führt zurück nach Süden.',
 115: 'Du bist am Nordostende eines gewaltigen Raums, noch größer als der Riesenraum. Es scheint ein Lager '
      'für das Programm „Adventure“ zu sein. Mächtige Fackeln hoch über dir tauchen den Raum in rauchiges '
      'gelbes Licht. Verstreut um dich herum siehst du einen Haufen Flaschen (alle leer), eine Baumschule '
      'junger Bohnenranken, die leise vor sich hin murmeln, ein Austernbeet, ein Bündel schwarzer Stäbe mit '
      'rostigen Sternen an den Enden und eine Sammlung von Messinglaternen. Abseits schlafen sehr viele Zwerge '
      'auf dem Boden und schnarchen laut. Auf einem Schild in der Nähe steht: „Zwerge nicht stören!“ An einer '
      'Wand hängt ein gewaltiger Spiegel und reicht bis zum anderen Ende des Raums, wo in der Ferne undeutlich '
      'allerlei andere Gegenstände zu erahnen sind.',
 116: 'Du bist am Südwestende des Lagers. Auf der einen Seite ist eine Grube voller wilder grüner Schlangen. '
      'Auf der anderen Seite steht eine Reihe kleiner Weidenkäfige, in jedem sitzt ein kleiner, schmollender '
      'Vogel. In einer Ecke liegt ein Bündel schwarzer Stäbe mit rostigen Flecken an den Enden. Zahlreiche '
      'Samtkissen liegen auf dem Boden verstreut. Ein riesiger Spiegel erstreckt sich nach Nordosten. Zu '
      'deinen Füßen ist ein großes Stahlgitter, daneben ein Schild mit der Aufschrift: „Schatzkammer. '
      'Schlüssel im Hauptbüro.“',
 117: 'Du stehst auf einer Seite eines großen, tiefen Abgrunds. Dichter weißer Nebel, der von unten '
      'aufsteigt, verhüllt jede Sicht auf die andere Seite. Ein Pfad nach Südwesten führt vom Abgrund weg in '
      'einen gewundenen Korridor.',
 118: 'Du bist in einem langen, gewundenen Korridor, der sich in beiden Richtungen abfallend außer Sicht '
      'verliert.',
 119: _GEHEIMCANYON,
 120: _GEHEIMCANYON,
 121: _GEHEIMCANYON,
 122: 'Du bist auf der anderen Seite des Abgrunds. Ein Pfad nach Nordosten führt auf dieser Seite vom Abgrund '
      'weg.',
 123: 'Du bist in einem langen Ost-West-Korridor. In der Ferne ist ein schwaches Grollen zu hören.',
 124: 'Der Weg gabelt sich hier. Die linke Abzweigung führt nach Nordosten. Ein dumpfes Grollen scheint in '
      'dieser Richtung lauter zu werden. Die rechte Abzweigung führt einen sanften Hang hinab nach Südosten. '
      'Der Hauptkorridor mündet von Westen ein.',
 125: 'Die Wände sind hier ziemlich warm. Von Norden ist ein stetiges Tosen zu hören, so laut, dass die ganze '
      'Höhle zu beben scheint. Ein weiterer Gang führt nach Süden, und ein niedriger Kriechgang nach Osten.',
 126: 'Du stehst am Rand einer atemberaubenden Aussicht. Tief unter dir liegt ein aktiver Vulkan, aus dem '
      'gewaltige Schwälle geschmolzener Lava hervorbrechen und in Kaskaden zurück in die Tiefe stürzen. Das '
      'glühende Gestein erfüllt die fernsten Winkel der Kaverne mit blutrotem Schein und verleiht allem ein '
      'unheimliches, makabres Aussehen. Die Luft ist erfüllt von flackernden Aschefunken und schwerem '
      'Schwefelgeruch. Die Wände sind heiß, wenn man sie berührt, und das Donnern des Vulkans übertönt alle '
      'anderen Geräusche. In die zerklüftete Decke hoch über dir eingebettet sind unzählige verschlungene '
      'Gebilde aus reinweißem Alabaster, die das trübe Licht zu unheilvollen Erscheinungen an den Wänden '
      'zerstreuen. Auf der einen Seite liegt eine tiefe Schlucht, gefüllt mit einem bizarren Chaos gequälten '
      'Gesteins, das der Teufel selbst geformt zu haben scheint. Ein gewaltiger Feuerstrom bricht aus den '
      'Tiefen des Vulkans hervor, brennt sich seinen Weg durch die Schlucht und stürzt weit links von dir in '
      'einen bodenlosen Schlund. Zur Rechten schießt unablässig ein gewaltiger Geysir aus siedend heißem Dampf '
      'aus einer kahlen Insel in der Mitte eines Schwefelsees, der unheilvoll brodelt. Die Wand ganz rechts '
      'steht in einer eigenen Weißglut und verleiht der ohnehin höllischen Szenerie zusätzlichen infernalischen '
      'Glanz. Ein dunkler, unheilverkündender Gang führt nach Süden hinaus.',
 127: 'Du bist in einer kleinen Kammer voller großer Felsbrocken. Die Wände sind sehr warm, die Luft im Raum '
      'ist vor Hitze fast zum Ersticken. Der einzige Ausgang ist ein Kriechgang nach Westen, durch den ein '
      'tiefes Grollen dringt.',
 128: 'Du gehst einen sanft geneigten Nord-Süd-Gang entlang, gesäumt von seltsam geformten Kalksteingebilden.',
 129: 'Du stehst am Eingang eines großen, kahlen Raums. Über dem Eingang hängt ein Schild: „Vorsicht! Bär im '
      'Raum!“',
 130: 'Du bist in einem kahlen Raum. Die Mitte des Raums ist völlig leer bis auf etwas Staub. Spuren im Staub '
      'führen zum hinteren Ende des Raums. Der einzige Ausgang ist der Weg, auf dem du gekommen bist.',
 131: 'Du bist in einem Labyrinth gewundener kleiner Gänge, alle verschieden.',
 132: 'Du bist in einem kleinen Labyrinth verwinkelter Gänge, alle verschieden.',
 133: 'Du bist in einem gewundenen Labyrinth kleiner Gänge, alle verschieden.',
 134: 'Du bist in einem gewundenen kleinen Labyrinth von Gängen, alle verschieden.',
 135: 'Du bist in einem verwinkelten kleinen Labyrinth von Gängen, alle verschieden.',
 136: 'Du bist in einem verwinkelten Labyrinth kleiner Gänge, alle verschieden.',
 137: 'Du bist in einem kleinen verwinkelten Labyrinth von Gängen, alle verschieden.',
 138: 'Du bist in einem Labyrinth kleiner gewundener Gänge, alle verschieden.',
 139: 'Du bist in einem Labyrinth kleiner verwinkelter Gänge, alle verschieden.',
}
for _o in (42, 43, 44, 45, 49, 50, 51, 52, 53, 55, 80, 83, 84, 87):
    LANG[_o] = _LABYRINTH_GLEICH
for _o in (46, 47, 48, 54, 56, 58, 63, 81, 82, 85, 86, 114, 140):
    LANG[_o] = _SACKGASSE

# ----------------------------------------------------------------------------
# Kurze Ortsbeschreibungen
# ----------------------------------------------------------------------------
KURZ = {
 1: 'Du bist wieder am Ende der Straße.',
 2: 'Du bist auf dem Hügel an der Straße.',
 3: 'Du bist im Gebäude.',
 4: 'Du bist im Tal.',
 5: 'Du bist im Wald.',
 6: 'Du bist im Wald.',
 7: 'Du bist am Schlitz im Bachbett.',
 8: 'Du bist vor dem Gitter.',
 9: 'Du bist unter dem Gitter.',
 10: 'Du bist im Geröll-Kriechgang.',
 11: 'Du bist im Schuttraum.',
 13: 'Du bist in der Vogelkammer.',
 14: 'Du bist oben an der kleinen Grube.',
 15: 'Du bist in der Nebelhalle.',
 17: 'Du bist am Ostufer der Spalte.',
 18: 'Du bist im Goldklumpenraum.',
 19: 'Du bist in der Halle des Bergkönigs.',
 23: 'Du bist am Westende des Zweigrubenraums.',
 24: 'Du bist in der östlichen Grube.',
 25: 'Du bist in der westlichen Grube.',
 33: 'Du bist bei „Y2“.',
 35: 'Du bist am Fenster über der Grube.',
 36: 'Du bist im schmutzigen Gang.',
 39: 'Du bist im Raum der staubigen Felsen.',
 41: 'Du bist am Westende der Nebelhalle.',
 57: 'Du bist am Rand der Grube.',
 60: 'Du bist am Ostende der langen Halle.',
 61: 'Du bist am Westende der langen Halle.',
 64: 'Du bist an der verzweigten Kreuzung.',
 66: 'Du bist im Schweizer-Käse-Raum.',
 67: 'Du bist am Ostende des Zweigrubenraums.',
 68: 'Du bist im Plattenraum.',
 71: 'Du bist an der Kreuzung dreier geheimer Canyons.',
 74: 'Du bist im geheimen Ost-West-Canyon über dem engen Canyon.',
 88: 'Du bist im schmalen Korridor.',
 91: 'Du bist am steilen Hang über dem großen Raum.',
 92: 'Du bist im Riesenraum.',
 95: 'Du bist in der Kaverne mit dem Wasserfall.',
 96: 'Du bist im Weichen Raum.',
 97: 'Du bist im Orientalischen Raum.',
 98: 'Du bist in der Nebelkaverne.',
 99: 'Du bist im Alkoven.',
 100: 'Du bist im Plover-Raum.',
 101: 'Du bist im Dunkelraum.',
 102: 'Du bist in der gewölbten Halle.',
 103: 'Du bist im Muschelraum.',
 106: 'Du bist im Vorraum.',
 108: 'Du bist an Witts Ende.',
 109: 'Du bist im Spiegelcanyon.',
 110: 'Du bist am Fenster über der Grube.',
 111: 'Du bist oben am Stalaktiten.',
 113: 'Du bist am Stausee.',
 115: 'Du bist am Nordostende.',
 116: 'Du bist am Südwestende.',
 117: 'Du bist auf der Südwestseite des Abgrunds.',
 118: 'Du bist im abschüssigen Korridor.',
 122: 'Du bist auf der Nordostseite des Abgrunds.',
 123: 'Du bist im Korridor.',
 124: 'Du bist an der Weggabelung.',
 125: 'Du bist an der Kreuzung mit den warmen Wänden.',
 126: 'Du bist an der atemberaubenden Aussicht.',
 127: 'Du bist in der Kammer der Felsbrocken.',
 128: 'Du bist im Kalksteingang.',
 129: 'Du bist vor dem kahlen Raum.',
 130: 'Du bist im kahlen Raum.',
 140: 'Sackgasse.',
}

# ----------------------------------------------------------------------------
# Objekte: {Zustand: Text}; Zustand -1 = Name im Inventar; '%' = keine Ausgabe
# ----------------------------------------------------------------------------
OBJEKT = {
 1: {-1: 'Schlüsselbund', 0: 'Hier liegen ein paar Schlüssel auf dem Boden.'},
 2: {-1: 'Messinglaterne', 0: 'In der Nähe liegt eine glänzende Messinglampe.',
     1: 'In der Nähe leuchtet eine Lampe.'},
 3: {0: 'Das Gitter ist verschlossen.', 1: 'Das Gitter ist offen.'},
 4: {-1: 'Weidenkäfig', 0: 'In der Nähe liegt ein kleiner, achtlos weggeworfener Weidenkäfig.'},
 5: {-1: 'Schwarzer Stab',
     0: 'In der Nähe liegt ein meterlanger schwarzer Stab mit einem rostigen Stern am Ende.'},
 6: {-1: 'Schwarzer Stab',
     0: 'In der Nähe liegt ein meterlanger schwarzer Stab mit einem rostigen Fleck am Ende.'},
 7: {0: 'Grobe Steinstufen führen in die Grube hinab.', 1: 'Grobe Steinstufen führen die Kuppel hinauf.'},
 8: {-1: 'Vögelchen im Käfig', 0: 'Ein fröhliches Vögelchen sitzt hier und singt.',
     1: 'Im Käfig sitzt ein Vögelchen.'},
 9: {0: 'Der Weg nach Norden ist durch eine massive, rostige Eisentür versperrt.',
     1: 'Der Weg nach Norden führt durch eine massive, rostige Eisentür.'},
 10: {-1: 'Samtkissen', 0: 'Auf dem Boden liegt ein Samtkissen.'},
 11: {0: 'Eine riesige, grimmige grüne Schlange versperrt den Weg.', 1: '%'},
 12: {0: '%', 1: 'Eine Kristallbrücke überspannt jetzt die Spalte.',
      2: 'Die Kristallbrücke ist verschwunden.'},
 13: {0: 'Auf einer massiven Steintafel, die in die Wand eingelassen ist, steht: „Glückwunsch! Du hast Licht '
         'in den Dunkelraum gebracht!“'},
 14: {-1: 'Riesenmuschel >Ächz!<',
      0: 'Hier liegt eine gewaltige Muschel, deren Schale fest geschlossen ist.'},
 15: {-1: 'Riesenauster >Stöhn!<',
      0: 'Hier liegt eine gewaltige Auster, deren Schale fest geschlossen ist.',
      1: 'Interessant. Auf der Unterseite der Auster scheint etwas geschrieben zu stehen.'},
 16: {-1: '„Höhlenforscher heute“',
      0: 'Hier liegen ein paar neuere Ausgaben der Zeitschrift „Höhlenforscher heute“.'},
 19: {-1: 'Leckeres Essen', 0: 'Hier liegt etwas zu essen.'},
 20: {-1: 'Kleine Flasche', 0: 'Hier steht eine Flasche Wasser.', 1: 'Hier steht eine leere Flasche.',
      2: 'Hier steht eine Flasche Öl.'},
 21: {-1: 'Wasser in der Flasche'},
 22: {-1: 'Öl in der Flasche'},
 23: {0: '%'},
 24: {0: 'In der Grube steht ein winziges Pflänzchen und murmelt: „Wasser, Wasser, ...“',
      1: 'Die Pflanze schießt ein paar Sekunden lang wie wild in die Höhe.',
      2: 'Aus der Grube ragt eine vier Meter hohe Bohnenranke und brüllt: „Wasser!! Wasser!!“',
      3: 'Die Pflanze wächst explosionsartig und füllt fast den ganzen Grund der Grube aus.',
      4: 'Eine gigantische Bohnenranke reicht bis ganz hinauf zum Loch.',
      5: 'Du hast die Pflanze übergossen. Sie schrumpelt zusammen. Sie, sie ...'},
 25: {0: '%', 1: 'Die Spitze einer vier Meter hohen Bohnenranke ragt aus der westlichen Grube.',
      2: 'Eine riesige Bohnenranke wächst aus der westlichen Grube bis hinauf zum Loch.'},
 26: {0: '%'},
 27: {0: 'Die schattenhafte Gestalt scheint deine Aufmerksamkeit erregen zu wollen.'},
 28: {-1: 'Zwergenaxt', 0: 'Hier liegt eine kleine Axt.', 1: 'Neben dem Bären liegt eine kleine Axt.'},
 29: {0: '%'},
 30: {0: '%'},
 31: {0: 'Ein riesiger grüner Drache versperrt den Weg!',
      1: 'Glückwunsch! Du hast soeben einen Drachen mit bloßen Händen bezwungen! (Unglaublich, nicht wahr?)',
      2: 'Der Kadaver eines riesigen grünen Drachen liegt abseits an der Seite.'},
 32: {0: 'Eine wacklige Holzbrücke führt über den Abgrund und verschwindet im Nebel auf der anderen Seite. '
         'Auf einem Schild an der Brücke steht: „Halt! Zoll an den Troll!“',
      1: 'Die Trümmer einer Brücke (und ein toter Bär) sind am Grund des Abgrunds zu sehen.'},
 33: {0: 'Ein stämmiger Troll steht an der Brücke und besteht darauf, dass du ihm einen Schatz zuwirfst, '
         'bevor du hinüberdarfst.',
      1: 'Der Troll tritt unter der Brücke hervor und versperrt dir den Weg.', 2: '%'},
 34: {0: 'Der Troll ist nirgends zu sehen.'},
 35: {0: 'Vom anderen Ende des Raums beäugt dich ein grimmiger Höhlenbär!',
      1: 'In einer Ecke sitzt friedlich ein sanftmütiger Höhlenbär.',
      2: 'In der Nähe trottet ein zufrieden wirkender Bär umher.', 3: '%'},
 36: {0: 'In den Staub ist in verschnörkelter Schrift eine Nachricht gekritzelt: „Dies ist nicht das '
         'Labyrinth, in dem der Pirat seine Schatztruhe lässt.“'},
 37: {0: '%'},
 38: {0: 'Hier steht ein massiver Verkaufsautomat. Die Anleitung darauf lautet: „Münzen hier ablegen, um '
         'frische Batterien zu erhalten.“'},
 39: {-1: 'Batterien', 0: 'Hier liegen frische Batterien.',
      1: 'In der Nähe liegen ein paar verbrauchte, weggeworfene Batterien.'},
 40: {0: '%'},
 50: {-1: 'Großer Goldklumpen', 0: 'Hier liegt ein großer, funkelnder Goldklumpen!'},
 51: {-1: 'Etliche Diamanten', 0: 'Hier liegen Diamanten!'},
 52: {-1: 'Silberbarren', 0: 'Hier liegen Silberbarren!'},
 53: {-1: 'Kostbarer Schmuck', 0: 'Hier liegt kostbarer Schmuck!'},
 54: {-1: 'Seltene Münzen', 0: 'Hier liegen viele Münzen!'},
 55: {-1: 'Schatztruhe', 0: 'Hier steht die Schatztruhe des Piraten!'},
 56: {-1: 'Goldene Eier', 0: 'Hier ist ein großes Nest voller goldener Eier!',
      1: 'Das Nest mit den goldenen Eiern ist verschwunden!', 2: 'Erledigt!'},
 57: {-1: 'Juwelenbesetzter Dreizack', 0: 'Hier liegt ein juwelenbesetzter Dreizack!'},
 58: {-1: 'Ming-Vase', 0: 'Hier steht eine zarte, kostbare Ming-Vase!',
      1: 'Die Vase ruht jetzt behutsam auf einem Samtkissen.',
      2: 'Der Boden ist mit wertlosen Tonscherben übersät.',
      3: 'Die Ming-Vase fällt mit zartem Klirren zu Boden.'},
 59: {-1: 'Eigroßer Smaragd',
      0: 'Hier liegt ein Smaragd, so groß wie ein Plover-Ei (das Ei eines Regenpfeifers)!'},
 60: {-1: 'Platinpyramide', 0: 'Hier steht eine Platinpyramide mit zwanzig Zentimetern Kantenlänge!'},
 61: {-1: 'Schimmernde Perle', 0: 'Abseits an der Seite liegt eine schimmernde Perle!'},
 62: {-1: 'Perserteppich', 0: 'Auf dem Boden ist ein Perserteppich ausgebreitet!',
      1: 'Der Drache liegt ausgestreckt auf einem Perserteppich!!'},
 63: {-1: 'Seltene Gewürze', 0: 'Hier liegen seltene Gewürze!'},
 64: {-1: 'Goldene Kette', 0: 'Auf dem Boden liegt ein Häufchen goldene Kette!',
      1: 'Der Bär ist mit einer goldenen Kette an die Wand gekettet!',
      2: 'An der Wand hängt eine angeschlossene goldene Kette!'},
}

# ----------------------------------------------------------------------------
# Meldungen
# ----------------------------------------------------------------------------
MELDUNG = {
 1: 'Irgendwo in der Nähe liegt die Colossal Cave, die Kolossale Höhle, in der andere schon Reichtümer an '
    'Schätzen und Gold gefunden haben -- allerdings geht das Gerücht, dass manche, die hineingehen, nie wieder '
    'gesehen werden. Es heißt, in der Höhle wirke Magie. Ich werde deine Augen und Hände sein. Lenke mich mit '
    'Kommandos aus einem oder zwei Wörtern. Himmelsrichtungen kannst du abkürzen: N, S, O, W, NO, SO, SW, NW, '
    'dazu H für hoch und R für runter. Umlaute darfst du auch als ae, oe, ue schreiben. (Wenn du '
    'feststeckst, tippe „Hilfe“ für ein paar allgemeine Hinweise. Wie du dein Abenteuer beendest oder '
    'unterbrichst, erfährst du mit „Info“.)\n\n'
    'Dies ist eine vollständige Fassung des originalen Adventure von Will Crowther und Don Woods.',
 2: 'Ein kleiner Zwerg mit einem großen Messer versperrt dir den Weg.',
 3: 'Ein kleiner Zwerg kam gerade um die Ecke, sah dich, warf eine kleine Axt nach dir, die dich verfehlte, '
    'fluchte und rannte davon.',
 4: 'Mit dir im Raum ist ein bedrohlicher kleiner Zwerg!',
 5: 'Ein scharfes, fieses Messer wird nach dir geworfen!',
 6: 'Keines davon trifft dich!',
 7: 'Eines davon erwischt dich!',
 8: 'Eine hohle Stimme sagt: „Plugh“.',
 9: 'In diese Richtung geht es nicht weiter.',
 10: 'Ich weiß nicht genau, wohin du gerade schaust. Benutze Himmelsrichtungen oder Dinge in der Nähe.',
 11: 'Ich kann hier drinnen und draußen nicht unterscheiden. Benutze Himmelsrichtungen oder nenne etwas, das '
     'ungefähr in der Richtung liegt, in die du willst.',
 12: 'Ich weiß nicht, wie ich dieses Wort hier anwenden soll.',
 13: 'Das verstehe ich nicht!',
 14: 'Ich bin dabei. Magst du mir erklären, wie?',
 15: 'Tut mir leid, mehr Einzelheiten darf ich nicht verraten. Ich wiederhole die lange Beschreibung deines '
     'Standorts.',
 16: 'Es ist jetzt stockdunkel. Wenn du weitergehst, fällst du wahrscheinlich in eine Grube.',
 17: 'Wenn du magst, tippe einfach W statt Westen.',
 18: 'Versuchst du, den Vogel zu fangen?',
 19: 'Der Vogel ist jetzt verschreckt, und du kannst ihn nicht fangen, was auch immer du versuchst. '
     'Vielleicht probierst du es später noch einmal.',
 20: 'Versuchst du, irgendwie mit der Schlange fertigzuwerden?',
 21: 'Du kannst die Schlange nicht töten, nicht vertreiben, nicht umgehen oder dergleichen. Es gibt einen '
     'Weg vorbei, aber dir fehlen im Augenblick die nötigen Mittel.',
 22: 'Willst du jetzt wirklich aufhören?',
 23: 'Du bist in eine Grube gefallen und hast dir sämtliche Knochen gebrochen!',
 24: 'Das trägst du doch schon!',
 25: 'Das kann nicht dein Ernst sein!',
 26: 'Der Vogel war furchtlos, als du hereinkamst, aber als du näher kommst, wird er unruhig, und du kannst '
     'ihn nicht fangen.',
 27: 'Du kannst den Vogel fangen, aber du kannst ihn nicht tragen.',
 28: 'Hier ist nichts mit einem Schloss!',
 29: 'Das trägst du nicht bei dir!',
 30: 'Das Vögelchen greift die grüne Schlange an und vertreibt sie in einem erstaunlichen Wirbel.',
 31: 'Du hast keine Schlüssel!',
 32: 'Es hat kein Schloss.',
 33: 'Ich weiß nicht, wie man so etwas auf- oder zuschließt.',
 34: 'Es war schon verschlossen.',
 35: 'Das Gitter ist jetzt verschlossen.',
 36: 'Das Gitter ist jetzt aufgeschlossen.',
 37: 'Es war schon aufgeschlossen.',
 38: 'Du hast keine Lichtquelle.',
 39: 'Deine Lampe ist jetzt an.',
 40: 'Deine Lampe ist jetzt aus.',
 41: 'Es gibt keinen Weg am Bären vorbei, um die Kette aufzuschließen -- was wahrscheinlich auch ganz gut so ist.',
 42: 'Nichts passiert.',
 43: 'Wo?',
 44: 'Hier gibt es nichts anzugreifen.',
 45: 'Das Vögelchen ist jetzt tot. Sein Körper verschwindet.',
 46: 'Die Schlange anzugreifen bringt nichts und ist obendrein sehr gefährlich.',
 47: 'Du hast einen kleinen Zwerg getötet.',
 48: 'Du greifst einen kleinen Zwerg an, aber er weicht aus.',
 49: 'Womit? Mit bloßen Händen?',
 50: 'Netter Versuch, aber das ist ein altes, abgenutztes Zauberwort.',
 51: 'Ich kenne Orte, Handlungen und Dinge. Der Großteil meines Wortschatzes beschreibt Orte und dient '
     'dazu, dich dorthin zu bewegen. Um dich zu bewegen, versuch es mit Wörtern wie Wald, Gebäude, bachab, '
     'betreten, Osten, Westen, Norden, Süden, hoch oder runter. Ich kenne ein paar besondere Gegenstände, etwa '
     'einen schwarzen Stab, der in der Höhle versteckt ist. Diese Gegenstände lassen sich mit einigen der '
     'Tätigkeitswörter handhaben, die ich kenne. Normalerweise musst du sowohl den Gegenstand als auch das '
     'Tätigkeitswort angeben (in beliebiger Reihenfolge), aber manchmal kann ich den Gegenstand schon aus dem '
     'Verb erschließen. Manche Gegenstände schließen auch Verben ein; insbesondere bedeutet „Inventar“ so viel '
     'wie „Inventar aufnehmen“, woraufhin ich dir aufzähle, was du bei dir trägst. Die Gegenstände haben '
     'Nebenwirkungen; der Stab zum Beispiel verscheucht den Vogel. Wer Schwierigkeiten mit dem Fortkommen hat, '
     'muss meist nur ein paar weitere Wörter ausprobieren. Wer erfolglos versucht, einen Gegenstand zu '
     'handhaben, versucht meist etwas, das seine (oder meine!) Fähigkeiten übersteigt, und sollte einen völlig '
     'anderen Ansatz wählen. Um das Spiel zu beschleunigen, kannst du manchmal mit einem einzigen Wort weite '
     'Strecken zurücklegen. Zum Beispiel bringt dich „Gebäude“ meist von überall oberhalb der Erde zum '
     'Gebäude, außer wenn du dich im Wald verirrt hast. Beachte auch, dass Höhlengänge viele Biegungen machen: '
     'Wer einen Raum nach Norden verlässt, betritt den nächsten nicht unbedingt von Süden. Viel Glück!',
 52: 'Es verfehlt dich!',
 53: 'Es erwischt dich!',
 54: 'Ok',
 55: 'Die Schlüssel kannst du nicht aufschließen.',
 56: 'Du bist in ein paar kleinen Löchern herumgekrochen und wieder im Hauptgang gelandet.',
 57: 'Ich weiß nicht, wo die Höhle ist, aber hier in der Gegend kann kein Bach lange an der Oberfläche '
     'fließen. Ich würde es mit dem Bach versuchen.',
 58: 'Dafür brauche ich genauere Anweisungen.',
 59: 'Ich kann dir nur sagen, was du siehst, während du umhergehst und Dinge handhabst. Wo entfernte Dinge '
     'sind, kann ich dir nicht sagen.',
 60: 'Dieses Wort kenne ich nicht.',
 61: 'Was?',
 62: 'Versuchst du, in die Höhle zu kommen?',
 63: 'Das Gitter ist sehr solide und hat ein Schloss aus gehärtetem Stahl. Ohne Schlüssel kommst du nicht '
     'hinein, und in der Nähe gibt es keine Schlüssel. Ich würde empfehlen, die Schlüssel woanders zu suchen.',
 64: 'Die Bäume des Waldes sind große Harthölzer, Eichen und Ahorn, dazwischen gelegentlich ein Kiefern- oder '
     'Fichtenhain. Es gibt reichlich Unterholz, vor allem junge Birken und Eschen sowie unscheinbare Büsche '
     'aller Art. Zu dieser Jahreszeit ist die Sicht durch das viele Laub ziemlich eingeschränkt, aber man '
     'kommt gut voran, wenn man die Fichten und Beerensträucher umgeht.',
 65: 'Willkommen bei Adventure!! Möchtest du eine Anleitung?',
 66: 'Graben ohne Schaufel ist ziemlich aussichtslos. Selbst mit Schaufel käme man kaum voran.',
 67: 'Zum Sprengen braucht man Dynamit.',
 68: 'Ich bin genauso verwirrt wie du.',
 69: 'Nebel ist ein weißer Dunst, meist Wasser, der von Zeit zu Zeit in Höhlen zu sehen ist. Er kann überall '
     'auftreten, ist aber oft ein Zeichen für eine tiefe Grube, die zu Wasser hinabführt.',
 70: 'Jetzt hast du nasse Füße.',
 71: 'Ich glaube, mir ist gerade der Appetit vergangen.',
 72: 'Danke, es war köstlich!',
 73: 'Du hast einen Schluck aus dem Bach genommen. Das Wasser schmeckt stark nach Mineralien, aber nicht '
     'unangenehm. Es ist eiskalt.',
 74: 'Die Wasserflasche ist jetzt leer.',
 75: 'Die elektrische Lampe zu reiben ist nicht sonderlich lohnend. Jedenfalls passiert nichts Aufregendes.',
 76: 'Seltsam. Nichts Unerwartetes passiert.',
 77: 'Deine Flasche ist leer und der Boden ist nass.',
 78: 'Das kannst du nicht ausgießen.',
 79: 'Pass auf, was du sagst!',
 80: 'In welche Richtung?',
 81: 'Ach herrje, du scheinst dich umgebracht zu haben. Vielleicht kann ich dir da heraushelfen, aber so '
     'richtig gemacht habe ich das noch nie. Soll ich versuchen, dich wiederzubeleben?',
 82: 'Na gut. Aber gib nicht mir die Schuld, wenn etwas schiefg......  o     o     ---Puff!!--- Du bist '
     'in eine Wolke aus orangefarbenem Rauch gehüllt. Hustend und keuchend tauchst du aus der Wolke auf und '
     'findest dich....',
 83: 'Du Tollpatsch, du hast es schon wieder geschafft! Ich weiß nicht, wie lange ich das noch durchhalte. '
     'Soll ich noch einmal versuchen, dich wiederzubeleben?',
 84: 'Okay, wo habe ich jetzt bloß meinen orangefarbenen Rauch hingetan?.... >Puff!< Alles verschwindet in '
     'einer dichten Wolke aus orangefarbenem Rauch.',
 85: 'Jetzt hast du es wirklich geschafft! Mir ist der orangefarbene Rauch ausgegangen! Du erwartest doch '
     'nicht, dass ich ohne orangefarbenen Rauch eine ordentliche Wiederbelebung hinbekomme, oder?',
 86: 'Okay, wenn du so schlau bist, dann mach es doch selbst! Ich gehe!',
 91: 'Tut mir leid, aber ich weiß anscheinend nicht mehr, wie du hierher gekommen bist.',
 92: 'Mehr kannst du nicht tragen. Du musst erst etwas ablegen.',
 93: 'Durch ein verschlossenes Stahlgitter kannst du nicht gehen!',
 94: 'Ich glaube, was du suchst, ist gleich hier bei dir.',
 95: 'Du passt nicht durch einen fünf Zentimeter breiten Schlitz!',
 96: 'Ich schlage höflich vor, dass du über die Brücke gehst, statt zu springen.',
 97: 'Es gibt keinen Weg über die Spalte.',
 98: 'Du trägst nichts bei dir.',
 99: 'Du trägst zurzeit Folgendes bei dir:',
 100: 'Er hat keinen Hunger (er sehnt sich bloß nach den Fjorden). Außerdem hast du kein Vogelfutter.',
 101: 'Die Schlange hat jetzt deinen Vogel verschlungen.',
 102: 'Hier gibt es nichts, was es fressen möchte (außer vielleicht dich).',
 103: 'Du Narr, Zwerge essen nur Kohle! Jetzt hast du ihn *richtig* wütend gemacht!!',
 104: 'Du hast nichts, worin du es tragen könntest.',
 105: 'Deine Flasche ist schon voll.',
 106: 'Hier gibt es nichts, womit du die Flasche füllen könntest.',
 107: 'Deine Flasche ist jetzt voll Wasser.',
 108: 'Deine Flasche ist jetzt voll Öl.',
 109: 'Das kannst du nicht füllen.',
 110: 'Sei nicht albern!',
 111: 'Die Tür ist völlig verrostet und lässt sich nicht öffnen.',
 112: 'Die Pflanze schüttelt entrüstet das Öl von ihren Blättern und fragt: „Wasser?“',
 113: 'Die Scharniere sind jetzt gründlich eingerostet und rühren sich nicht mehr.',
 114: 'Das Öl hat die Scharniere gelöst, sodass sich die Tür jetzt bewegen lässt, wenn auch mit einiger Mühe.',
 115: 'Die Pflanze hat außerordentlich tiefe Wurzeln und lässt sich nicht herausziehen.',
 116: 'Die Messer der Zwerge lösen sich in nichts auf, sobald sie auf die Höhlenwände treffen.',
 117: 'Etwas, das du trägst, passt nicht mit dir durch den Tunnel. Am besten machst du Inventur und legst '
      'etwas ab.',
 118: 'Diese anderthalb Meter große Muschel bekommst du nicht durch den kleinen Gang.',
 119: 'Diese anderthalb Meter große Auster bekommst du nicht durch den kleinen Gang.',
 120: 'Ich rate dir, die Muschel abzulegen, bevor du sie öffnest. >Ächz!<',
 121: 'Ich rate dir, die Auster abzulegen, bevor du sie öffnest. >Würg!<',
 122: 'Du hast nichts, was stark genug wäre, um die Muschel zu öffnen.',
 123: 'Du hast nichts, was stark genug wäre, um die Auster zu öffnen.',
 124: 'Eine schimmernde Perle fällt aus der Muschel und rollt davon. Du meine Güte, das muss in Wahrheit eine '
      'Auster sein. (Im Bestimmen von Muscheln war ich noch nie gut.) Was es auch ist, es ist jetzt wieder '
      'zugeschnappt.',
 125: 'Die Auster öffnet sich knarrend und enthüllt nichts als Auster. Prompt schnappt sie wieder zu.',
 126: 'Du bist in ein paar kleinen Löchern herumgekrochen und fandest deinen Weg durch einen frischen '
      'Einsturz versperrt. Du bist jetzt wieder im Hauptgang.',
 127: 'Aus der Dunkelheit hinter dir kommen leise raschelnde Geräusche.',
 128: 'Aus den Schatten hinter dir stürzt ein bärtiger Pirat hervor! „Har, har“, gluckst er, „die ganze '
      'Beute nehm ich mal mit und versteck sie bei meiner Truhe tief im Labyrinth!“ Er schnappt sich deinen '
      'Schatz und verschwindet in der Finsternis.',
 129: 'Eine Grabesstimme hallt durch die Höhle: „Die Höhle schließt in Kürze. Alle Abenteurer verlassen sie '
      'bitte umgehend durch das Hauptbüro.“',
 130: 'Eine geheimnisvolle Tonbandstimme erwacht ächzend zum Leben und verkündet: „Dieser Ausgang ist '
      'geschlossen. Bitte verlassen Sie die Höhle durch das Hauptbüro.“',
 131: 'Es sieht ganz so aus, als wärst du tot. Tja, da ohnehin gleich Feierabend ist, mache ich für heute '
      'einfach Schluss.',
 132: 'Die Grabesstimme verkündet: „Die Höhle ist jetzt geschlossen.“ Während das Echo verhallt, gibt es '
      'einen blendenden Lichtblitz (und ein kleines Wölkchen orangefarbenen Rauchs). . . . Als deine Augen '
      'sich wieder scharf stellen, siehst du dich um und stellst fest...',
 133: 'Es gibt eine laute Explosion, und in der gegenüberliegenden Wand klafft ein sechs Meter großes Loch, '
      'dessen Trümmer die Zwerge unter sich begraben. Du marschierst durch das Loch und findest dich im '
      'Hauptbüro wieder, wo eine jubelnde Schar freundlicher Elfen den siegreichen Abenteurer in den '
      'Sonnenuntergang davonträgt.',
 134: 'Es gibt eine laute Explosion, und in der gegenüberliegenden Wand klafft ein sechs Meter großes Loch, '
      'dessen Trümmer die Schlangen unter sich begraben. Ein Strom geschmolzener Lava ergießt sich durch das '
      'Loch und vernichtet alles, was ihm im Weg ist, dich eingeschlossen.',
 135: 'Es gibt eine laute Explosion, und du wirst schlagartig über die Wände des Raums verteilt.',
 136: 'Der Krach hat die Zwerge geweckt. Mit dir im Raum sind jetzt etliche bedrohliche kleine Zwerge! Die '
      'meisten werfen Messer nach dir! Alle treffen!',
 137: 'Ach, lass den armen, unglücklichen Vogel in Ruhe.',
 138: 'Ich möchte meinen, was du suchst, ist hier irgendwo in der Nähe.',
 139: 'Das Wort „Stopp“ kenne ich nicht. Sag „Ende“, wenn du aufgeben willst.',
 140: 'Von hier aus kommst du dort nicht hin.',
 141: 'Ein sehr großer, zahmer Bär folgt dir.',
 142: 'Wenn du dein Abenteuer vorzeitig beenden willst, sag „Ende“. Um dein Abenteuer zu unterbrechen und '
      'später fortzusetzen, sag „speichern“ (oder „Pause“ oder „sichern“). Um später weiterzuspielen, starte '
      'ein neues Abenteuer und sag „laden“, gleich nachdem ich „Du stehst am Ende einer Straße ...“ gesagt '
      'habe. Zu keinem anderen Zeitpunkt kannst du „laden“ sagen. Um zu sehen, wie gut du dich schlägst, sag '
      '„Punkte“. Die volle Punktzahl für einen Schatz gibt es erst, wenn du ihn sicher im Gebäude abgelegt '
      'hast; einen Teil der Punkte bekommst du aber schon dafür, ihn zu entdecken. Du verlierst Punkte, wenn '
      'du umkommst oder wenn du aufgibst, wobei Ersteres teurer ist. Außerdem gibt es Punkte dafür, wie viel '
      '(wenn überhaupt etwas) du von der Höhle erkundet hast; insbesondere gibt es einen großen Bonus allein '
      'dafür, hineinzukommen (um die Anfänger vom Rest des Feldes zu unterscheiden), und es gibt weitere Wege '
      'festzustellen, ob du einige der haarigeren Abschnitte hinter dich gebracht hast. Wenn du glaubst, alle '
      'Schätze gefunden zu haben, erkunde einfach noch eine Weile weiter. Wenn nichts Interessantes passiert, '
      'hast du noch nicht alle gefunden. Wenn *doch* etwas Interessantes passiert, bekommst du einen Bonus und '
      'die Gelegenheit, in der Meisterklasse noch viele weitere Punkte zu sammeln. Gelegentlich biete ich '
      'Hinweise an, wenn du Schwierigkeiten zu haben scheinst. Dann sage ich dir vorher, wie viele Punkte dich '
      'der Hinweis kostet. Und schließlich kannst du „kurz“ sagen; dann beschreibe ich einen Ort nie wieder '
      'ausführlich, es sei denn, du verlangst es ausdrücklich.',
 143: 'Möchtest du jetzt tatsächlich aufhören?',
 144: 'Hier gibt es nichts, womit du die Vase füllen könntest.',
 145: 'Der plötzliche Temperaturwechsel hat die Vase zart zerspringen lassen.',
 146: 'Das übersteigt deine Kräfte.',
 147: 'Ich weiß nicht, wie.',
 148: 'Es ist zu weit oben, du kommst nicht heran.',
 149: 'Du hast einen kleinen Zwerg getötet. Die Leiche verschwindet in einer Wolke schmierigen schwarzen '
      'Rauchs.',
 150: 'Die Schale ist sehr hart und hält jedem Angriff stand.',
 151: 'Was ist los, kannst du nicht lesen? Jetzt fängst du am besten von vorn an.',
 152: 'Die Axt prallt harmlos an den dicken Schuppen des Drachen ab.',
 153: 'Der Drache sieht ziemlich fies aus. Du versuchst besser nicht, an ihm vorbeizukommen.',
 154: 'Das Vögelchen greift den grünen Drachen an und wird in einem erstaunlichen Wirbel zu Asche verbrannt. '
      'Die Asche weht davon.',
 155: 'Worauf?',
 156: 'Okay, von jetzt an beschreibe ich einen Ort nur noch beim ersten Besuch ausführlich. Für die '
      'ausführliche Beschreibung sag „schau“.',
 157: 'Trolle sind nahe Verwandte der Felsen und haben eine Haut so zäh wie die eines Nashorns. Der Troll '
      'wehrt deine Schläge mühelos ab.',
 158: 'Der Troll fängt die Axt geschickt auf, mustert sie sorgfältig und wirft sie zurück mit den Worten: '
      '„Gute Arbeit, aber nicht wertvoll genug.“',
 159: 'Der Troll fängt deinen Schatz auf und huscht davon, außer Sicht.',
 160: 'Der Troll weigert sich, dich hinüberzulassen.',
 161: 'Es gibt keinen Weg mehr über den Abgrund.',
 162: 'Gerade als du die andere Seite erreichst, gibt die Brücke unter dem Gewicht des Bären nach, der dir '
      'noch immer folgte. Verzweifelt suchst du nach Halt, doch als die Brücke zusammenbricht, taumelst du '
      'zurück und stürzt in den Abgrund.',
 163: 'Der Bär trottet auf den Troll zu, der einen erschrockenen Schrei ausstößt und davonhuscht. Der Bär '
      'gibt die Verfolgung bald auf und trottet zurück.',
 164: 'Die Axt geht daneben und landet neben dem Bären, wo du nicht an sie herankommst.',
 165: 'Womit? Mit bloßen Händen? Gegen *seine* Bärenpranken??',
 166: 'Der Bär ist verwirrt; er will doch nur dein Freund sein.',
 167: 'Du meine Güte, das arme Ding ist doch schon tot.',
 168: 'Der Bär schlingt dein Essen gierig hinunter, woraufhin er sich sichtlich beruhigt und sogar recht '
      'freundlich wird.',
 169: 'Der Bär ist noch an die Wand gekettet.',
 170: 'Die Kette ist noch verschlossen.',
 171: 'Die Kette ist jetzt aufgeschlossen.',
 172: 'Die Kette ist jetzt verschlossen.',
 173: 'Hier ist nichts, woran man die Kette anschließen könnte.',
 174: 'Hier gibt es nichts zu essen.',
 175: 'Möchtest du den Hinweis?',
 176: 'Brauchst du Hilfe, um aus dem Labyrinth herauszufinden?',
 177: 'Du kannst die Gänge unterscheidbar machen, indem du Dinge ablegst.',
 178: 'Versuchst du, hinter dem Plover-Raum weiterzukommen?',
 179: 'Es gibt einen Weg, diese Gegend zu erkunden, ohne befürchten zu müssen, in eine Grube zu fallen. '
      'Keiner der verfügbaren Gegenstände hilft unmittelbar dabei, das Geheimnis zu entdecken.',
 180: 'Brauchst du Hilfe, um hier herauszukommen?',
 181: 'Geh nicht nach Westen.',
 182: 'Völlerei gehört nicht zu den Lastern des Trolls. Habgier allerdings schon.',
 183: 'Deine Lampe wird schwächer. Du solltest allmählich zum Ende kommen, es sei denn, du findest frische '
      'Batterien. Ich meine mich zu erinnern, dass im Labyrinth ein Verkaufsautomat steht. Bring ein paar '
      'Münzen mit.',
 184: 'Deiner Lampe ist der Strom ausgegangen.',
 185: 'Es hat wenig Sinn, hier draußen herumzulaufen, und ohne Lampe kannst du die Höhle nicht erkunden. '
      'Machen wir also einfach Schluss für heute.',
 186: 'Aus der Dunkelheit hinter dir kommen leise raschelnde Geräusche. Als du dich danach umdrehst, fällt '
      'der Strahl deiner Lampe auf einen bärtigen Piraten. Er trägt eine große Truhe. „Beim Klabautermann!“, '
      'ruft er, „man hat mich entdeckt! Ich verzieh mich besser ins Labyrinth und versteck meine Truhe.“ '
      'Damit verschwindet er in der Finsternis.',
 187: 'Deine Lampe wird schwächer. Du solltest besser die Batterien holen gehen.',
 188: 'Deine Lampe wird schwächer. Ich bin so frei und wechsle die Batterien.',
 189: 'Deine Lampe wird schwächer, und Ersatzbatterien hast du keine mehr. Du solltest allmählich zum Ende '
      'kommen.',
 190: 'Leider ist die Zeitschrift auf Zwergisch geschrieben.',
 191: '„Dies ist nicht das Labyrinth, in dem der Pirat seine Truhe lässt.“',
 192: 'Hmmm, das sieht nach einem Hinweis aus, was bedeutet, dass es dich 10 Punkte kostet, ihn zu lesen. '
      'Soll ich trotzdem vorlesen?',
 193: 'Da steht: „An diesem Ort ist etwas seltsam: Eines der Wörter, die ich schon immer kannte, hat hier '
      'eine neue Wirkung.“',
 194: 'Da steht dasselbe wie vorhin.',
 195: 'Das verstehe ich leider nicht.',
 196: '„Glückwunsch! Du hast Licht in den Dunkelraum gebracht!“',
 197: 'Du versetzt dem Spiegel einen schallenden Schlag, woraufhin er in unzählige winzige Splitter zerspringt.',
 198: 'Du hast die Vase genommen und sie zart auf den Boden geschleudert.',
 199: 'Du stupst den nächstbesten Zwerg an, der mürrisch aufwacht, einen Blick auf dich wirft, flucht und '
      'nach seiner Axt greift.',
}

# Ranglisten-Klassen (aufsteigend)
KLASSEN = [
 'Du bist offensichtlich ein blutiger Anfänger. Mehr Glück beim nächsten Mal.',
 'Deine Punktzahl weist dich als Abenteurer der Novizenklasse aus.',
 'Du hast den Rang „Erfahrener Abenteurer“ erreicht.',
 'Du darfst dich jetzt als „Altgedienter Abenteurer“ betrachten.',
 'Du hast den Status „Jungmeister“ erreicht.',
 'Deine Punktzahl bringt dich in die Meisterabenteurer-Klasse C.',
 'Deine Punktzahl bringt dich in die Meisterabenteurer-Klasse B.',
 'Deine Punktzahl bringt dich in die Meisterabenteurer-Klasse A.',
 'Die gesamte Abenteurerwelt zollt dir Tribut, Großmeister der Abenteurer!',
]

MISC = {
 'bitte_antworten': 'Bitte beantworte die Frage (ja oder nein).',
 'zwerge_n': 'Mit dir im Raum sind {n} bedrohliche kleine Zwerge.',
 'messer_n': '{n} von ihnen werfen Messer nach dir!',
 'treffer_n': '{n} davon erwischen dich!',
 'was_tun_mit': 'Was willst du damit machen ({w})?',
 'sehe_kein': 'Ich sehe hier nichts dergleichen ({w}).',
 'was': '{w} -- was denn?',
 'okay_wort': 'Okay, „{w}“.',
 'punkte_jetzt': 'Wenn du jetzt aufhören würdest, hättest du {n} von 350 möglichen Punkten.',
 'hinweis_kostet': 'Ich bin bereit, dir einen Hinweis zu geben, aber er kostet dich {n} Punkte.',
 'punkte_ende': 'Du hast {n} von 350 möglichen Punkten erreicht, in {z} Zügen.',
 'speicher_info': 'Ich kann neun unterbrochene Abenteuer aufbewahren. Sag mir künftig einfach zusammen mit '
                  '„speichern“ oder „laden“, welches du meinst.',
 'zahl_1_9': 'Gib eine Zahl von 1 bis 9 ein.',
 'noch_punkt': 'Für den nächsthöheren Rang fehlt dir noch {n} Punkt.',
 'noch_punkte': 'Für den nächsthöheren Rang fehlen dir noch {n} Punkte.',
 'hoechste': 'Einen noch höheren Rang zu erreichen, wäre ein hübsches Kunststück!\n\nHerzlichen Glückwunsch!!',
 'gespeichert': 'Abenteuer auf Platz {n} gespeichert.',
 'geladen': 'Abenteuer {n} geladen.',
 'kein_spielstand': 'Auf Platz {n} ist kein Abenteuer gespeichert.',
 'laden_nur_anfang': '„Laden“ geht nur als allererstes Kommando eines neuen Abenteuers.',
 'ja': ('j', 'ja', 'jawohl', 'klar', 'y', 'yes'),
 'nein': ('n', 'nein', 'nee', 'noe', 'no'),
}

# ----------------------------------------------------------------------------
# Parser: deutsches Vokabular
# ----------------------------------------------------------------------------
# Woerter stehen normalisiert da: klein, ae/oe/ue/ss statt Umlauten.
# Die englischen Originalwoerter (erste fuenf Buchstaben) gelten zusaetzlich weiter.

# Woerter, die ueberlesen werden (sofern danach noch etwas uebrig bleibt)
FUELLWOERTER = (
    'der die das den dem des ein eine einen einem einer nach zum zur ins im in mit von vom am bei '
    'auf zu ab hin weg her um bitte und dann mal jetzt doch nun ich du dich mich mir dir will moechte '
    'mach mache schalte schalt dreh drehe stelle stell es ihn sie etwas'
).split()

# Abgetrennte Verbzusaetze am Satzende: "schalte die Lampe ein", "mach die Tuer zu"
PARTIKEL = {'an': 'an', 'ein': 'an', 'aus': 'aus', 'auf': 'oeffne', 'zu': 'schliesse'}
PARTIKEL_AUSNAHMEN = {
    ('hebe', 'auf'): 'nimm', ('heb', 'auf'): 'nimm', ('nimm', 'auf'): 'nimm', ('sammle', 'auf'): 'nimm',
    ('sammel', 'auf'): 'nimm', ('lies', 'auf'): 'nimm', ('iss', 'auf'): 'iss', ('trink', 'aus'): 'trinke',
    ('trinke', 'aus'): 'trinke', ('giesse', 'aus'): 'giesse', ('schuette', 'aus'): 'giesse',
    ('kippe', 'aus'): 'giesse', ('wecke', 'auf'): 'wecke', ('weck', 'auf'): 'wecke',
    ('fuelle', 'auf'): 'fuelle', ('greife', 'an'): 'toete', ('greif', 'an'): 'toete',
    ('zuende', 'an'): 'an', ('schliesse', 'zu'): 'schliesse', ('sperre', 'zu'): 'schliesse',
    ('schliesse', 'ein'): 'schliesse', ('sieh', 'an'): 'schau', ('schau', 'an'): 'schau',
}

LADE_WOERTER = ('laden', 'lade', 'wiederherstellen', 'restore', 'resto')
WEST_WOERTER = ('west', 'westen')

# (Woerter, Typ, Nummer) -- Typ 0 Bewegung, 1 Objekt, 2 Verb, 3 Sondermeldung
VOKABULAR = [
    # --- Bewegung ---
    ('strasse huegel', 0, 2),
    ('betreten betrete eintreten', 0, 3),
    ('stromauf stromaufwaerts bachauf bachaufwaerts flussauf flussaufwaerts', 0, 4),
    ('stromab stromabwaerts bachab bachabwaerts flussab flussabwaerts', 0, 5),
    ('wald', 0, 6),
    ('vorwaerts weiter geradeaus', 0, 7),
    ('zurueck rueckwaerts umkehren kehrt', 0, 8),
    ('tal', 0, 9),
    ('treppe', 0, 10),
    ('raus hinaus heraus ausgang verlassen verlasse draussen', 0, 11),
    ('gebaeude haus brunnenhaus', 0, 12),
    ('rinne', 0, 13),
    ('bach strom fluss', 0, 14),
    ('fels felsen', 0, 15),
    ('bett bachbett', 0, 16),
    ('kriechen krieche kriech', 0, 17),
    ('geroell kiesel', 0, 18),
    ('rein hinein herein drinnen innen', 0, 19),
    ('oberflaeche', 0, 20),
    ('nirgends nirgendwo', 0, 21),
    ('dunkel dunkelraum', 0, 22),
    ('gang tunnel durchgang', 0, 23),
    ('niedrig', 0, 24),
    ('canyon schlucht', 0, 25),
    ('unbequem', 0, 26),
    ('riese riesen riesenraum', 0, 27),
    ('aussicht', 0, 28),
    ('hoch rauf hinauf herauf aufwaerts oben h', 0, 29),
    ('runter hinunter herunter hinab herab abwaerts unten r', 0, 30),
    ('grube schacht', 0, 31),
    ('freie freien', 0, 32),
    ('riss', 0, 33),
    ('stufen', 0, 34),
    ('kuppel', 0, 35),
    ('links', 0, 36),
    ('rechts', 0, 37),
    ('halle', 0, 38),
    ('springen springe spring sprung', 0, 39),
    ('kahl kahler', 0, 40),
    ('ueber', 0, 41),
    ('hinueber rueber herueber', 0, 42),
    ('osten ost o', 0, 43),
    ('westen west w', 0, 44),
    ('norden nord n', 0, 45),
    ('sueden sued s', 0, 46),
    ('nordosten nordost no', 0, 47),
    ('suedosten suedost so', 0, 48),
    ('suedwesten suedwest sw', 0, 49),
    ('nordwesten nordwest nw', 0, 50),
    ('schutt truemmer schuttraum', 0, 51),
    ('loch', 0, 52),
    ('wand', 0, 53),
    ('zerbrochen', 0, 54),
    ('y2', 0, 55),
    ('klettern klettere kletter steigen steige', 0, 56),
    ('schau schaue schauen umsehen umschauen sieh siehe ansehen untersuche untersuchen betrachte '
     'betrachten guck gucke l', 0, 57),
    ('boden', 0, 58),
    ('raum zimmer', 0, 59),
    ('schlitz', 0, 60),
    ('platte plattenraum', 0, 61),
    ('xyzzy', 0, 62),
    ('senke mulde', 0, 63),
    ('eingang', 0, 64),
    ('plugh', 0, 65),
    ('geheim geheimgang', 0, 66),
    ('hoehle', 0, 67),
    ('ueberqueren ueberquere kreuzen', 0, 69),
    ('bedquilt', 0, 70),
    ('plover', 0, 71),
    ('orient orientalisch', 0, 72),
    ('kaverne grotte', 0, 73),
    ('muschelraum', 0, 74),
    ('stausee reservoir becken see', 0, 75),
    ('buero hauptbuero', 0, 76),
    ('gabelung weggabelung abzweigung', 0, 77),
    # --- Objekte ---
    ('schluessel schluesselbund', 1, 1),
    ('lampe laterne licht messinglampe messinglaterne', 1, 2),
    ('gitter stahlgitter', 1, 3),
    ('kaefig weidenkaefig', 1, 4),
    ('stab stock rute', 1, 5),
    ('stufen', 1, 7),
    ('vogel voegelchen', 1, 8),
    ('tuer tor eisentuer', 1, 9),
    ('kissen samtkissen', 1, 10),
    ('schlange', 1, 11),
    ('spalte kluft', 1, 12),
    ('tafel steintafel', 1, 13),
    ('muschel riesenmuschel', 1, 14),
    ('auster riesenauster', 1, 15),
    ('zeitschrift magazin heft ausgabe hoehlenforscher', 1, 16),
    ('zwerg zwerge', 1, 17),
    ('messer', 1, 18),
    ('essen nahrung proviant futter verpflegung', 1, 19),
    ('flasche', 1, 20),
    ('wasser', 1, 21),
    ('oel', 1, 22),
    ('spiegel', 1, 23),
    ('pflanze pflaenzchen bohne bohnen bohnenranke ranke', 1, 24),
    ('stalaktit tropfstein', 1, 26),
    ('gestalt schatten', 1, 27),
    ('axt beil', 1, 28),
    ('zeichnung zeichnungen', 1, 29),
    ('pirat', 1, 30),
    ('drache drachen', 1, 31),
    ('abgrund bruecke', 1, 32),
    ('troll', 1, 33),
    ('baer', 1, 35),
    ('nachricht botschaft', 1, 36),
    ('vulkan geysir', 1, 37),
    ('automat verkaufsautomat maschine', 1, 38),
    ('batterie batterien', 1, 39),
    ('moos', 1, 40),
    ('gold nugget goldklumpen klumpen', 1, 50),
    ('diamant diamanten', 1, 51),
    ('silber barren silberbarren', 1, 52),
    ('schmuck juwelen geschmeide', 1, 53),
    ('muenze muenzen', 1, 54),
    ('truhe kiste schatztruhe schatz', 1, 55),
    ('ei eier nest', 1, 56),
    ('dreizack', 1, 57),
    ('vase mingvase ming scherben', 1, 58),
    ('smaragd', 1, 59),
    ('pyramide platin platinpyramide', 1, 60),
    ('perle', 1, 61),
    ('teppich perserteppich perser', 1, 62),
    ('gewuerz gewuerze', 1, 63),
    ('kette goldkette', 1, 64),
    # --- Verben ---
    ('nimm nehme nehmen nimmt hol hole holen trage tragen fang fange fangen greife greif pack packe '
     'stiehl stehle behalte hebe heb sammle sammel', 2, 1),
    ('lege leg legen ablegen hinlegen lasse lass fallenlassen loslassen befreie befreien freilassen '
     'absetzen entlasse', 2, 2),
    ('sage sag sagen sprich spreche sprechen rufe ruf rufen singe sing murmle murmel', 2, 3),
    ('oeffne oeffnen aufschliessen aufsperren entriegle entriegeln auf', 2, 4),
    ('nichts', 2, 5),
    ('schliesse schliess schliessen verschliesse verschliessen abschliessen zuschliessen zusperren '
     'sperre verriegle verriegeln zu', 2, 6),
    ('an einschalten anschalten anmachen anzuenden zuende entzuende leuchte', 2, 7),
    ('aus ausschalten ausmachen loesche loeschen', 2, 8),
    ('schwenke schwenk schwenken schwinge schwing schwingen wedle wedel wedeln winke wink winken '
     'schuettle schuettel schuetteln', 2, 9),
    ('beruhige beruhigen zaehme zaehmen besaenftige besaenftigen', 2, 10),
    ('gehe geh gehen laufe lauf laufen renne renn rennen wandere wandern folge folgen erkunde '
     'erkunden', 2, 11),
    ('toete toeten angreifen attackiere kaempfe kaempfen bekaempfe schlage schlag schlagen erschlage '
     'erschlagen haue hau erlege vernichte', 2, 12),
    ('giesse giess giessen begiesse begiessen schuette schuetten ausgiessen ausschuetten kippe '
     'kippen', 2, 13),
    ('iss esse friss verspeise verzehre verschlinge', 2, 14),
    ('trinke trink trinken', 2, 15),
    ('reibe reib reiben poliere polieren putze putzen', 2, 16),
    ('wirf werfe werfen schleudere schleudern schmeiss schmeisse', 2, 17),
    ('ende beenden beende aufhoeren aufgeben schluss', 2, 18),
    ('finde finden suche suchen wo', 2, 19),
    ('inventar inv i besitz gepaeck inventur', 2, 20),
    ('fuettere fuetter fuettern', 2, 21),
    ('fuelle fuell fuellen auffuellen befuellen', 2, 22),
    ('sprenge spreng sprengen detoniere explodiere explosion', 2, 23),
    ('punkte punktestand punktzahl wertung', 2, 24),
    ('kurz knapp', 2, 26),
    ('lies lese lesen', 2, 27),
    ('zerbrich zerbreche zerbrechen zerschlage zerschlagen zertruemmere zertruemmern zerschmettere '
     'zerschmettern', 2, 28),
    ('wecke weck wecken aufwecken stoere stoeren', 2, 29),
    ('speichern speichere speicher sichern sichere pause unterbrechen', 2, 30),
    # --- Sonderwoerter (loesen direkt eine Meldung aus) ---
    ('abrakadabra hokuspokus hokus simsalabim sesam', 3, 50),
    ('hilfe hilf', 3, 51),
    ('baum baeume', 3, 64),
    ('grabe grab graben buddle buddel buddeln', 3, 66),
    ('verirrt verlaufen', 3, 68),
    ('nebel dunst', 3, 69),
    ('mist scheisse verdammt verflucht', 3, 79),
    ('stopp halt', 3, 139),
    ('information informationen anleitung', 3, 142),
    ('schwimme schwimm schwimmen', 3, 147),
]
