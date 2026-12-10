"""Loesungsplan fuer das Hoehlen-Abenteuer: liefert zu jedem Spielstand den naechsten richtigen Zug.

Der Plan ist eine geordnete Liste von Etappen. Jede Etappe prueft am Spielstand, ob sie
erledigt ist, und nennt sonst den naechsten Befehl. Wege rechnet eine Breitensuche ueber
das Wegenetz des Originals aus – so stimmt der Zug auch abseits des ueblichen Pfads.
"""
import heapq

JENSEITS = frozenset(range(122, 131))           # alles hinter der Trollbruecke
DIAMANTEN, SILBER, SCHMUCK = 51, 52, 53        # im Original ohne eigenen Namen


class Unerreichbar(Exception):
    """Die Etappe ist im Moment nicht machbar – die naechste versuchen."""


class Etappe:
    def __init__(self, name, fertig, zug, braucht=()):
        self.name, self.fertig, self.zug, self.braucht = name, fertig, zug, braucht


class Loeser:
    FOO = ('fee', 'fie', 'foe', 'foo')

    def __init__(self, adapter):
        self.ad = adapter
        self.a = adapter.adv
        self.wege = self.a.daten.WEGE
        self.flags = self.a.daten.ORT_FLAGS
        self.plan = self._plan()
        self.etappe = ''

    @property
    def g(self):
        return self.ad._g

    # ------------------------------------------------------------- Wegenetz
    def _bedingung(self, fl, arg):
        """Wie Spiel.bedingung_erfuellt, aber None bei Zufall."""
        g = self.g
        if fl & 0x10:
            return g.zustand[arg] != (fl & 0x0F)
        if fl & 3:
            return g.getragen(arg) or bool(fl & 2 and g.bei(arg))
        if fl & 8:
            return True
        if fl & 4:
            return None
        return True

    def _schritt(self, ort, k):
        """Wohin fuehrt Bewegungswort k von ort aus? None = gar nicht, unsicher oder toedlich."""
        g, a = self.g, self.a
        self._glueck = False
        if k == 71 and not g.getragen(a.LAMPE):     # 'Plover' fuehrt ins Stockdunkle
            return None
        wege = self.wege.get(ort, [])
        i = next((n for n, w in enumerate(wege) if w[3] in (1, k)), None)
        while i is not None and i < len(wege):
            fl, arg, ziel, _ = wege[i]
            ok = self._bedingung(fl, arg)
            if ok is None and not fl & 0x80:
                return None
            if ok is None:                          # Zufall mit blosser Meldung (Witts Ende): Glueckssache,
                ok = False                          # also einfach noch einmal versuchen
                self._glueck = True
            if ok:
                if fl & 0x80:
                    return None
                if not fl & 0x40:
                    return ziel
                if ziel == 1:                       # enger Tunnel Alkoven <-> Plover-Raum
                    frei = g.anzahl == 0 or (g.anzahl == 1 and g.getragen(a.SMARAGD))
                    return 199 - ort if frei else None
                if ziel == 3:                       # Trollbruecke: frei erst, wenn der Troll verjagt ist
                    if g.zustand[a.TROLL] == 2 and not g.getragen(a.BAER):
                        return a.daten.PLATZ[a.TROLL] + a.daten.FEST[a.TROLL] - ort
                    return None
                if ziel == 2:                       # 'Plover' mit Smaragd: der Smaragd bliebe zurueck
                    return None
            dreier = wege[i][:3]
            while i < len(wege) and wege[i][:3] == dreier:
                i += 1
        return None

    def ziel(self, ort, k):
        """(Zielort, Kosten) fuer Bewegungswort k; Glueckssache kostet viel."""
        d = self._schritt(ort, k)
        kosten = 12 if self._glueck else 1
        if d and d < 9 and self.g.schliessend:              # die Ausgaenge sind dann versperrt
            return None, 0
        gesehen = 0
        while d and self.flags[d] == 2 and gesehen < 5:    # erzwungene Durchgangsorte
            d = self._schritt(d, 1)
            gesehen += 1
        return (d or None), kosten

    def nachbarn(self, ort):
        """Zielort -> (Kosten, Bewegungswoerter) fuer die billigste Verbindung."""
        ergebnis = {}
        for k in dict.fromkeys(w[3] for w in self.wege.get(ort, [])):
            if k == 1:
                continue
            d, kosten = self.ziel(ort, k)
            if not d or d == ort:
                continue
            if d not in ergebnis or kosten < ergebnis[d][0]:
                ergebnis[d] = (kosten, [k])
            elif kosten == ergebnis[d][0]:
                ergebnis[d][1].append(k)
        return ergebnis

    def entfernungen(self, start):
        """Kuerzeste Wege: Ort -> (Entfernung, erstes Bewegungswort)."""
        erreicht = {start: (0, None)}
        fertig = set()
        halde = [(0, start)]
        while halde:
            n, ort = heapq.heappop(halde)
            if ort in fertig:
                continue
            fertig.add(ort)
            erstes = erreicht[ort][1]
            for d, (kosten, woerter) in self.nachbarn(ort).items():
                if d not in erreicht or n + kosten < erreicht[d][0]:
                    erreicht[d] = (n + kosten, erstes or self._bestes(woerter))
                    heapq.heappush(halde, (n + kosten, d))
        return erreicht

    def _bestes(self, woerter):
        bevorzugt = [w for w in self.ad.RICHTUNGEN if w in woerter]
        return (bevorzugt or woerter)[0]

    def bewegung(self, k):
        name = self.ad._name(self.a.T_BEWEGUNG, k)
        if not name:                                 # nur im englischen Originalvokabular
            name = next(w for w, typ, num in self.a.daten.VOKABULAR_EN if (typ, num) == (0, k)).lower()
        return name

    def geh(self, *ziele):
        """Naechster Schritt zum naechstgelegenen der Ziele; None, wenn schon dort."""
        if self.g.ort in ziele:
            return None
        erreicht = self.entfernungen(self.g.ort)
        kandidaten = [erreicht[z] for z in ziele if z in erreicht]
        if not kandidaten:
            raise Unerreichbar(ziele)
        return self.bewegung(min(kandidaten)[1])

    # ------------------------------------------------------------- Bausteine
    def name(self, obj):
        return self.ad._name(self.a.T_OBJEKT, obj)

    def hole(self, obj):
        g = self.g
        if g.getragen(obj):
            return None
        ort = g.platz[obj]
        if ort <= 0:
            raise Unerreichbar(obj)
        if g.ort == ort:
            if g.anzahl >= 7:
                raise Unerreichbar('voll')
            return 'nimm ' + self.name(obj)
        return self.geh(ort)

    def ist_schatz(self, obj):
        return self.a.ERSTER_SCHATZ <= obj <= self.a.LETZTER_SCHATZ

    def erledigt(self, obj):
        """Schatz liegt im Brunnenhaus oder ist endgueltig verloren (zerbrochene Vase)."""
        g, a = self.g, self.a
        if obj == a.VASE and g.zustand[a.VASE] == 2:
            return True
        return g.platz[obj] == 3

    def sammle(self, objekte):
        """Alles Genannte einsammeln und ins Brunnenhaus (Ort 3) bringen."""
        g = self.g
        offen = [o for o in objekte if not self.erledigt(o)]
        getragen = [o for o in offen if g.getragen(o)]
        liegt = [o for o in offen if g.platz[o] > 0]
        if liegt and g.anzahl < 7:
            erreicht = self.entfernungen(g.ort)
            nah = sorted((erreicht[g.platz[o]][0], o) for o in liegt if g.platz[o] in erreicht)
            if nah:
                obj = nah[0][1]
                if g.ort == g.platz[obj]:
                    return 'nimm ' + self.name(obj)
                return self.bewegung(erreicht[g.platz[obj]][1])
        if getragen:
            return self.geh(3)             # dort legt der Reflex alles ab
        raise Unerreichbar(objekte)

    def alle_erledigt(self, objekte):
        return all(self.erledigt(o) for o in objekte)

    def wasserstellen(self, sorte):
        g = self.g
        return [o for o in range(1, 141) if g.fluessigkeit_am_ort(o) == sorte and self.flags[o] != 2]

    # ------------------------------------------------------------------ Plan
    def _plan(self):
        a = self.a
        E = Etappe
        uebrige = [s for s in range(a.ERSTER_SCHATZ, a.LETZTER_SCHATZ + 1) if s not in (a.NUGGET, a.TRUHE)]
        return [
            E('Frische Batterien für die Lampe', lambda: not self._batterien_noetig(), self._batterien,
              (a.MUENZEN, a.BATTERIEN)),
            E('Gitter aufschließen', lambda: self.g.zustand[a.GITTER] == 1 or self.g.ort >= 9,
              lambda: self.hole(a.SCHLUESSEL) or self.geh(8) or 'öffne Gitter', (a.SCHLUESSEL,)),
            E('Schlange mit dem Vogel vertreiben', lambda: self.g.platz[a.SCHLANGE] == 0, self._schlange,
              (a.KAEFIG, a.VOGEL)),
            E('Käfig ablegen', lambda: not self.g.getragen(a.KAEFIG), lambda: 'lege Käfig'),
            E('Kristallbrücke über die Spalte', lambda: self.g.zustand[a.SPALTE] == 1 or self.g.schliessend,
              lambda: self.hole(a.STAB) or self.geh(17, 27) or 'schwenke Stab', (a.STAB,)),
            E('Stab ablegen', lambda: not self.g.getragen(a.STAB), lambda: 'lege Stab'),
            E('Schätze rund um die Halle des Bergkönigs',
              lambda: self.alle_erledigt((SILBER, SCHMUCK, a.MUENZEN, DIAMANTEN)),
              lambda: self.sammle((SILBER, SCHMUCK, a.MUENZEN, DIAMANTEN))),
            E('Pflanze zweimal gießen', lambda: self.g.zustand[a.PFLANZE] == 4, self._pflanze, (a.FLASCHE,)),
            E('Rostige Tür ölen', lambda: self.g.zustand[a.TUER] == 1, self._tuer, (a.FLASCHE,)),
            E('Flasche ablegen', lambda: not self.g.getragen(a.FLASCHE), lambda: 'lege Flasche'),
            E('Muschel mit dem Dreizack öffnen', lambda: self.g.platz[a.MUSCHEL] == 0,
              lambda: self.hole(a.DREIZACK) or self.geh(103) or 'öffne Muschel', (a.DREIZACK,)),
            E('Eier, Dreizack und Perle', lambda: self.alle_erledigt((a.DREIZACK, a.PERLE)) and self._eier_sicher(),
              lambda: self.sammle((a.EIER, a.DREIZACK, a.PERLE))),
            E('Kissen und Vase', lambda: self.g.platz[a.KISSEN] == 3 and self.erledigt(a.VASE),
              lambda: self.sammle((a.KISSEN, a.VASE))),
            E('Smaragd aus dem Plover-Raum', lambda: self.erledigt(a.SMARAGD), self._smaragd),
            E('Pyramide aus dem Dunkelraum', lambda: self.erledigt(a.PYRAMIDE), lambda: self.sammle((a.PYRAMIDE,))),
            E('Drachen töten', lambda: self.g.zustand[a.DRACHE] != 0,
              lambda: self.geh(119, 121) or 'töte Drachen'),
            E('Teppich', lambda: self.erledigt(a.TEPPICH), lambda: self.sammle((a.TEPPICH,))),
            E('Troll, Bär, Kette und Gewürze', lambda: self._kette_fertig(), self._troll,
              (a.ESSEN, a.SCHLUESSEL, a.EIER, a.BAER)),
            E('Kette und Gewürze', lambda: self.alle_erledigt((a.KETTE, a.GEWUERZE)),
              lambda: self.sammle((a.KETTE, a.GEWUERZE))),
            E('Eier vom Troll zurückzaubern', lambda: self.g.platz[a.EIER] != 0, self._foo),
            E('Eier', lambda: self.erledigt(a.EIER), lambda: self.sammle((a.EIER,))),
            E('Piratenbeute zurückholen', lambda: self.g.platz[a.TRUHE] == 0 or self.erledigt(a.TRUHE),
              self._truhe),
            E('Übrige Schätze', lambda: self.alle_erledigt(uebrige), lambda: self.sammle(uebrige)),
            # Sobald der letzte Schatz gesehen ist, schliesst die Hoehle nach 30 Zuegen.
            # Darum bleibt das Nugget (zwei Schritte vom Ausgang) bis zum Schluss liegen.
            E('Goldnugget als letzten Schatz holen', lambda: self.erledigt(a.NUGGET) or self.g.schliessend,
              lambda: self.sammle((a.NUGGET,))),
            E('Piratentruhe', lambda: self.erledigt(a.TRUHE) or self.g.schliessend, self._truhe),
            E('Zeitschrift nach Witts Ende', lambda: self.g.platz[a.MAGAZIN] == 108 or self.g.schliessend,
              lambda: self.hole(a.MAGAZIN) or self.geh(108) or 'lege Zeitschrift', (a.MAGAZIN,)),
            E('Auf das Schließen der Höhle warten', lambda: self.g.geschlossen, self._warten),
            E('Finale im Lager', lambda: False, self._finale),
        ]

    def _batterien_noetig(self):
        g, a = self.g, self.a
        if g.zustand[a.BATTERIEN] != 0 or g.schliessend or g.lampenzeit > 60:
            return False
        if g.platz[a.BATTERIEN] != 0:
            return True                      # liegen schon bereit: mitnehmen
        return g.platz[a.MUENZEN] != 0 and g.platz[a.AUTOMAT] != 0

    def _batterien(self):
        g, a = self.g, self.a
        if g.platz[a.BATTERIEN] != 0:
            return self.hole(a.BATTERIEN) or 'Inventar'     # die Lampe wechselt sie von selbst
        return self.hole(a.MUENZEN) or self.geh(140) or 'lege Münze'

    def _eier_sicher(self):
        g, a = self.g, self.a
        if g.platz[a.EIER] in (3, 0) or self._kette_fertig():
            return True
        # unterwegs zum Troll: die Eier sind der Brueckenzoll
        return g.getragen(a.EIER) and g.platz[a.TROLL] != 0 and g.zustand[a.TROLL] == 0

    def _schlange(self):
        g, a = self.g, self.a
        if not g.getragen(a.VOGEL):
            if g.getragen(a.STAB):
                return 'lege Stab'                 # der Vogel fuerchtet den Stab
            return self.hole(a.KAEFIG) or self.hole(a.VOGEL)
        return self.geh(19) or 'lege Vogel'

    def _pflanze(self):
        g, a = self.g, self.a
        befehl = self.hole(a.FLASCHE)
        if befehl:
            return befehl
        inhalt = g.flascheninhalt()
        if inhalt == a.OEL:
            return 'gieße Öl'
        if inhalt == 0:
            return self.geh(*self.wasserstellen(a.WASSER)) or 'fülle Flasche'
        return self.geh(25) or 'gieße Wasser'

    def _tuer(self):
        g, a = self.g, self.a
        befehl = self.hole(a.FLASCHE)
        if befehl:
            return befehl
        inhalt = g.flascheninhalt()
        if inhalt == a.WASSER:
            return self.geh(23) if g.ort == 25 else 'gieße Wasser'
        if inhalt == 0:
            return self.geh(*self.wasserstellen(a.OEL)) or 'fülle Flasche'
        return self.geh(94) or 'gieße Öl'

    def _smaragd(self):
        g, a = self.g, self.a
        if g.getragen(a.SMARAGD):
            if g.ort == 99:
                for obj in [a.LAMPE] + list(range(1, 65)):
                    if g.platz[obj] == 99 and g.fest[obj] == 0 and obj not in (a.WASSER, a.OEL):
                        return 'nimm ' + self.name(obj)
            return self.geh(3)
        if g.platz[a.SMARAGD] != 100:
            return self.hole(a.SMARAGD)
        if g.ort == 100:
            return 'nimm Smaragd'
        if g.ort == 99:                            # durch den Tunnel passt man nur mit leeren Haenden
            for obj in range(64, 0, -1):
                if g.getragen(obj) and obj not in (a.WASSER, a.OEL):
                    return 'lege ' + self.name(obj)
            return 'Osten'
        return self.geh(99)

    def _im_tunnel(self):
        g, a = self.g, self.a
        return g.ort in (99, 100) and not self.erledigt(a.SMARAGD) and not g.schliessend

    def _kette_fertig(self):
        """Kette und Gewuerze sind ueber die Bruecke zurueckgebracht (oder gar nicht mehr zu holen)."""
        g, a = self.g, self.a
        if g.schliessend:
            return True
        if self._drueben():
            return False
        for obj in (a.KETTE, a.GEWUERZE):
            if g.platz[obj] in JENSEITS or (obj == a.KETTE and g.zustand[a.KETTE] != 0):
                return False
        return True

    def _drueben(self):
        """Steht der Spieler jenseits der Trollbruecke?"""
        return self.g.ort in JENSEITS

    def _troll(self):
        g, a = self.g, self.a
        troll_da = g.bei(a.TROLL)
        if not self._drueben():
            troll_da = g.platz[a.TROLL] != 0           # er kassiert, auch wenn man ihn von hier nicht sieht
            befehl = None
            if g.zustand[a.BAER] == 0:
                befehl = self.hole(a.ESSEN)
            if not befehl and g.zustand[a.KETTE] != 0:
                befehl = self.hole(a.SCHLUESSEL)
            if not befehl and troll_da:
                befehl = self.hole(a.EIER)
            if befehl:
                return befehl
            return self.geh(117) or ('wirf Eier' if troll_da else 'über')
        if g.zustand[a.BAER] == 0:
            return self.geh(130) or 'füttere Bär'
        if g.zustand[a.KETTE] != 0:
            return self.geh(130) or 'öffne Kette'
        for obj in (a.KETTE, a.GEWUERZE):
            if g.platz[obj] in JENSEITS:
                return self.hole(obj)
        if g.zustand[a.TROLL] == 2:                # Troll verjagt: ohne Baer hinueber
            if g.getragen(a.BAER):
                return 'lege Bär'
            return self.geh(122) or 'über'
        if not g.getragen(a.BAER):
            if g.platz[a.BAER] == g.ort:
                return 'nimm Bär'
            return self.geh(g.platz[a.BAER])
        return self.geh(122) or ('lege Bär' if troll_da else 'über')

    def _foo(self):
        return self.geh(92) or self.FOO[self.g.foobar]

    def _truhe(self):
        g, a = self.g, self.a
        if g.platz[a.TRUHE] > 0 or g.getragen(a.TRUHE):
            return self.sammle([a.TRUHE] + [s for s in range(a.ERSTER_SCHATZ, a.LETZTER_SCHATZ + 1)
                                            if g.platz[s] == self.a.TRUHEN_ORT])
        # Der Pirat zeigt sich tief in der Hoehle, sobald nur noch seine Truhe fehlt.
        return self.geh(19) if g.ort != 19 else self.geh(28)

    def _warten(self):
        """Tief in der Hoehle stehen bleiben und Strom sparen, bis die Stimme das Ende ausruft."""
        g, a = self.g, self.a
        if g.ort < 15 or g.ort == 33 or g.ort == 3:
            return self.geh(28)
        if g.zustand[a.LAMPE] == 1:
            return 'Lampe aus'
        return 'Inventar'

    def _wartet(self):
        return self.etappe == 'Auf das Schließen der Höhle warten' and self.g.ort >= 15 and self.g.ort != 33

    def _finale(self):
        g, a = self.g, self.a
        if g.getragen(a.STAB2):
            return self.geh(115) or 'lege Stab'
        if g.platz[a.STAB2] == 116:
            return self.geh(116) or 'nimm Stab'
        return self.geh(116) or 'sprenge'

    # ----------------------------------------------------------------- Zug
    def zug(self):
        """Der naechste richtige Befehl (oder '' wenn der Plan nichts weiss)."""
        g, a, ad = self.g, self.a, self.ad
        self.etappe = ''
        if g is None or ad.beendet:
            return ''
        if ad._frage == 'ja_nein':
            return 'ja' if ad._frage_nr in (81, 83, 85) else 'nein'     # nur das Wiederbeleben bejahen
        if ad._frage == 'zahl':
            return 'eins'
        if ad._letzter_befehl == 'töte Drachen' and g.zustand[a.DRACHE] == 0:
            return 'ja'                                  # "Mit blossen Haenden?"
        if not g.ort:
            return ''
        if g.geschlossen:
            self.etappe = 'Finale im Lager'
            return self._finale()

        etappe = befehl = None
        for e in self.plan:
            try:
                if e.fertig():
                    continue
                befehl = e.zug()
            except Unerreichbar:
                continue
            if befehl:
                etappe = e
                break
        braucht = etappe.braucht if etappe else ()
        self.etappe = etappe.name if etappe else ''

        # Reflexe: gehen dem Plan vor
        tunnel = self._im_tunnel()
        if not tunnel:
            if not g.getragen(a.LAMPE):
                try:
                    return self.hole(a.LAMPE)
                except Unerreichbar:
                    pass
            if g.zustand[a.LAMPE] == 0 and g.ort >= 9 and g.lampenzeit > 0 and not self._wartet():
                return 'Lampe an'
        if g.zwerg_hier() and g.getragen(a.AXT):
            return 'wirf Axt'
        if g.platz[a.AXT] == g.ort and g.fest[a.AXT] == 0 and g.anzahl < 7 and not tunnel:
            return 'nimm Axt'
        if g.ort == 3:
            if g.getragen(a.KISSEN):
                return 'lege Kissen'
            for obj in range(1, 65):
                if not g.getragen(obj) or obj in braucht or obj in (a.LAMPE, a.AXT, a.WASSER, a.OEL):
                    continue
                if obj == a.VASE and not g.bei(a.KISSEN):
                    continue
                return 'lege ' + self.name(obj)
        elif not tunnel or g.getragen(a.SMARAGD):
            for obj in range(a.ERSTER_SCHATZ, a.LETZTER_SCHATZ + 1):
                if (g.platz[obj] == g.ort and g.fest[obj] == 0 and g.anzahl < 7
                        and not (obj == a.SMARAGD and g.ort == 100)
                        and not (obj == a.VASE and g.zustand[a.VASE] == 2)):
                    return 'nimm ' + self.name(obj)
        return befehl or ''
