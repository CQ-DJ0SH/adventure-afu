#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ADVENTURE -- die Colossal Cave (Crowther & Woods, 350 Punkte).

Python-Portierung der Apple-II-Fassung (6502-Maschinenprogramm auf ADVENTUR.DSK).
Die Datentabellen (Wegenetz, Objekte, Vokabular) stammen direkt von der Diskette
(siehe daten.py), die Spiellogik folgt dem dortigen Programm bzw. dem
Fortran-Original, die Texte sind ins Deutsche uebersetzt (texte_de.py).

Aufruf:   python3 adventure.py            (deutsch)
          python3 adventure.py --lang en  (englische Originaltexte)
"""
import argparse
import importlib
import json
import os
import random
import shutil
import sys
import textwrap

import daten

# --- Objekte -----------------------------------------------------------------
SCHLUESSEL, LAMPE, GITTER, KAEFIG, STAB, STAB2, STUFEN, VOGEL, TUER, KISSEN = range(1, 11)
SCHLANGE, SPALTE, TAFEL, MUSCHEL, AUSTER, MAGAZIN, ZWERG, MESSER, ESSEN, FLASCHE = range(11, 21)
WASSER, OEL, SPIEGEL, PFLANZE, PFLANZE2 = 21, 22, 23, 24, 25
AXT, DRACHE, ABGRUND, TROLL, TROLL2, BAER, NACHRICHT = 28, 31, 32, 33, 34, 35, 36
AUTOMAT, BATTERIEN = 38, 39
NUGGET, MUENZEN, TRUHE, EIER, DREIZACK, VASE, SMARAGD, PYRAMIDE, PERLE = 50, 54, 55, 56, 57, 58, 59, 60, 61
TEPPICH, GEWUERZE, KETTE = 62, 63, 64
ERSTER_SCHATZ, LETZTER_SCHATZ = 50, 64

# --- Verben ------------------------------------------------------------------
(NIMM, LEGE, SAGE, OEFFNE, NICHTS, SCHLIESSE, AN, AUS, SCHWENKE, BERUHIGE,
 GEHE, TOETE, GIESSE, ISS, TRINKE, REIBE, WIRF, ENDE, FINDE, INVENTAR,
 FUETTERE, FUELLE, SPRENGE, PUNKTE, FOO, KURZ, LIES, ZERBRICH, WECKE, SPEICHERE) = range(1, 31)

# --- Bewegungswoerter mit Sonderbehandlung -----------------------------------
B_ZURUECK, B_NULL, B_SCHAUEN, B_HOEHLE = 8, 21, 57, 67

# Worttypen
T_BEWEGUNG, T_OBJEKT, T_VERB, T_SONDER = 0, 1, 2, 3

PIRAT = 6            # Index des Piraten in den Zwergen-Tabellen
TRUHEN_ORT = 114     # dort versteckt der Pirat seine Truhe
TRUHEN_ORT2 = 140    # Sackgasse mit der Nachricht
MAX_TODE = 3


class SpielEnde(Exception):
    """Wird ausgeloest, wenn das Spiel vorbei ist."""


class Wort:
    """Ein eingegebenes Wort samt Bedeutung (Typ, Nummer) -- oder None, wenn unbekannt."""

    def __init__(self, text, roh, bedeutung):
        self.text = text        # normalisiert (klein, ohne Umlaute)
        self.roh = roh          # so, wie es eingetippt wurde
        self.bed = bedeutung

    def ist(self, *bedeutungen):
        return self.bed in bedeutungen


class Sprache:
    """Texte und Parser-Vokabular einer Sprache."""

    def __init__(self, code):
        t = importlib.import_module('texte_' + code)
        self.code = code
        self.lang, self.kurz, self.objekt = t.LANG, t.KURZ, t.OBJEKT
        self.meldung, self.klassen, self.misc = t.MELDUNG, t.KLASSEN, t.MISC
        self.fuellwoerter = set(getattr(t, 'FUELLWOERTER', ()))
        self.lade_woerter = set(getattr(t, 'LADE_WOERTER', ('resto', 'restore')))
        self.west_woerter = set(getattr(t, 'WEST_WOERTER', ('west',)))
        self.partikel = dict(getattr(t, 'PARTIKEL', {}))
        self.partikel_ausnahmen = dict(getattr(t, 'PARTIKEL_AUSNAHMEN', {}))
        # Englisches Originalvokabular (nur die ersten fuenf Buchstaben zaehlen)
        self.vok_en = {}
        for wort, typ, num in daten.VOKABULAR_EN:
            self.vok_en.setdefault(wort.lower(), []).append((typ, num))
        # Vokabular der Sprache (ganze Woerter); hat Vorrang vor dem englischen
        self.vok = {}
        for woerter, typ, num in getattr(t, 'VOKABULAR', ()):
            for wort in woerter.split():
                self.vok.setdefault(wort, []).append((typ, num))
        for liste in list(self.vok.values()) + list(self.vok_en.values()):
            liste.sort(key=lambda b: b[0])      # wie im Original: Bewegung vor Objekt vor Verb

    @staticmethod
    def normalisiere(text):
        text = text.lower()
        for a, b in (('ä', 'ae'), ('ö', 'oe'), ('ü', 'ue'), ('ß', 'ss')):
            text = text.replace(a, b)
        return text

    def bedeutungen(self, text):
        if text in self.vok:
            return self.vok[text]
        return self.vok_en.get(text[:5], [])

    def wort(self, roh):
        text = self.normalisiere(roh)
        bed = self.bedeutungen(text)
        return Wort(text, roh, bed[0] if bed else None)


class Spiel:
    # Alles, was einen Spielstand ausmacht
    ZUSTANDSFELDER = (
        'ort', 'neuort', 'altort', 'altort2', 'platz', 'fest', 'zustand', 'am_ort', 'besucht',
        'anzahl', 'schatzrest', 'verloren', 'lampenzeit', 'uhr1', 'uhr2', 'schliessend',
        'geschlossen', 'panik', 'zwergstufe', 'zwergort', 'altzwergort', 'zwerg_gesehen',
        'zwerg_tote', 'messerort', 'lampenwarnung', 'wardunkel', 'zuege', 'tode', 'bonus',
        'foobar', 'iwest', 'detail', 'kurzmodus', 'hinweis_gegeben', 'hinweis_zaehler',
        'aufgegeben')

    def __init__(self, sprache, breite=None, echo=False, eingabe=None, speicherordner=None):
        self.s = sprache
        self.breite = breite
        self.echo = echo
        self.eingabe_quelle = eingabe or sys.stdin
        self.speicherordner = speicherordner or os.path.dirname(os.path.abspath(__file__))

        self.ort = 0
        self.neuort = 1
        self.altort = 0
        self.altort2 = 0
        self.platz = list(daten.PLATZ)          # -1 = wird getragen, 0 = nirgends
        self.fest = list(daten.FEST)            # -1 = unbeweglich, >0 = zweiter Ort
        self.zustand = list(daten.ZUSTAND)
        self.am_ort = {o: list(daten.AM_ORT.get(o, [])) for o in range(1, 141)}
        self.besucht = [0] * 141                # Besuche je Ort (fuer Kurz-/Langbeschreibung)
        self.anzahl = 0                         # getragene Gegenstaende
        self.schatzrest = sum(1 for z in self.zustand if z < 0)   # noch nie gesehene Schaetze
        self.verloren = 0                       # unwiederbringlich verlorene Schaetze
        self.lampenzeit = 400
        self.uhr1 = 30
        self.uhr2 = 50
        self.schliessend = False
        self.geschlossen = False
        self.panik = False
        self.zwergstufe = 0
        z = daten.ZWERG_ORTE
        self.zwergort = [0] + z[:0:-1] + [z[0]]         # Index 1..5 Zwerge, 6 Pirat
        self.altzwergort = list(self.zwergort)
        self.zwerg_gesehen = [False] * 7
        self.zwerg_tote = 0
        self.messerort = 0
        self.lampenwarnung = False
        self.wardunkel = False
        self.zuege = 0
        self.tode = 0
        self.bonus = 0
        self.foobar = 0
        self.iwest = 0
        self.detail = 0
        self.kurzmodus = False
        self.hinweis_gegeben = [False] * 8
        self.hinweis_zaehler = [0] * 8
        self.aufgegeben = False
        # nur fuer den laufenden Befehl
        self.wertung_abfrage = False
        self.verb = 0
        self.obj = 0
        self.w1 = None
        self.slot_info_gezeigt = False

    # ------------------------------------------------------------------ Ausgabe
    def ausgabe(self, text, leerzeile=True):
        if not text or text.strip() == '%':
            return
        breite = self.breite or min(shutil.get_terminal_size((80, 24)).columns, 80)
        if leerzeile:
            print()
        for absatz in text.split('\n'):
            absatz = ' '.join(absatz.split()) if self.s.code != 'en' else absatz.rstrip()
            print(textwrap.fill(absatz, breite) if absatz.strip() else '')

    def sag(self, nummer):
        if nummer:
            self.ausgabe(self.s.meldung.get(nummer, ''))

    def sag_misc(self, name, **werte):
        self.ausgabe(self.s.misc[name].format(**werte))

    def objekttext(self, obj, zustand, leerzeile=True):
        self.ausgabe(self.s.objekt.get(obj, {}).get(zustand, ''), leerzeile)

    # ------------------------------------------------------------------ Eingabe
    def lies_zeile(self):
        while True:
            try:
                if self.eingabe_quelle is sys.stdin and sys.stdin.isatty():
                    zeile = input('\n> ')
                else:
                    sys.stdout.write('\n> ')
                    sys.stdout.flush()
                    zeile = self.eingabe_quelle.readline()
                    if zeile == '':
                        raise EOFError
                    zeile = zeile.rstrip('\n')
                    if self.echo:
                        print(zeile)
            except (EOFError, KeyboardInterrupt):
                print()
                raise SpielEnde()
            if zeile.strip():
                return zeile.strip()

    def lies_befehl(self):
        """Liest eine Zeile und liefert die ersten beiden Woerter (Fuellwoerter entfallen)."""
        while True:
            roh = [w.strip('.,;:!?"\'„“”') for w in self.lies_zeile().split()]
            roh = [w for w in roh if w]
            if not roh:
                continue
            norm = [self.s.normalisiere(w) for w in roh]
            # Abgetrennter Verbzusatz am Satzende: "schalte die Lampe ein" -> AN LAMPE
            if len(roh) >= 2 and norm[-1] in self.s.partikel:
                verb = self.s.partikel_ausnahmen.get((norm[0], norm[-1]), self.s.partikel[norm[-1]])
                for w in roh[:-1]:
                    kandidat = self.s.wort(w)
                    if kandidat.bed and kandidat.bed[0] == T_OBJEKT:
                        return self.s.wort(verb), kandidat
            ohne = [w for w in roh if self.s.normalisiere(w) not in self.s.fuellwoerter]
            if ohne:
                roh = ohne
            woerter = [self.s.wort(w) for w in roh[:2]]
            return woerter[0], (woerter[1] if len(woerter) > 1 else None)

    def ja_nein(self, frage, bei_ja=0, bei_nein=0):
        self.sag(frage)
        while True:
            antwort = self.s.normalisiere(self.lies_zeile()).split()[0]
            if antwort in self.s.misc['ja']:
                self.sag(bei_ja)
                return True
            if antwort in self.s.misc['nein']:
                self.sag(bei_nein)
                return False
            self.sag_misc('bitte_antworten')

    # ------------------------------------------------------------ Hilfsfunktionen
    @staticmethod
    def pct(n):
        return random.randrange(100) < n

    def getragen(self, obj):
        return self.platz[obj] == -1

    def hier(self, obj):
        """Gegenstand liegt hier oder wird getragen."""
        return self.platz[obj] == self.ort or self.getragen(obj)

    def bei(self, obj):
        """Gegenstand befindet sich hier (auch zweiter Ort fester Objekte)."""
        return self.platz[obj] == self.ort or self.fest[obj] == self.ort

    @staticmethod
    def _fluessigkeit(code):
        return (WASSER, 0, OEL)[code]

    def flascheninhalt(self):
        z = self.zustand[FLASCHE]
        return self._fluessigkeit(max(z, -1 - z))

    def fluessigkeit_am_ort(self, ort=None):
        f = daten.ORT_FLAGS[self.ort if ort is None else ort]
        if not f & 4:
            return 0
        return OEL if f & 2 else WASSER

    def erzwungen(self, ort):
        return daten.ORT_FLAGS[ort] == 2

    def dunkel(self):
        return not daten.ORT_FLAGS[self.ort] & 1 and (self.zustand[LAMPE] == 0 or not self.hier(LAMPE))

    def zwerg_hier(self):
        """Index eines Zwergs am aktuellen Ort (oder 0)."""
        if self.zwergstufe >= 2:
            for i in range(1, 6):
                if self.zwergort[i] == self.ort:
                    return i
        return 0

    # Objekte bewegen (obj > 100 meint den zweiten Ort eines zweiteiligen Objekts)
    def trage(self, obj, von):
        if obj <= 100:
            if self.platz[obj] == -1:
                return
            self.platz[obj] = -1
            self.anzahl += 1
        if von in self.am_ort and obj in self.am_ort[von]:
            self.am_ort[von].remove(obj)

    def lege(self, obj, wo):
        if obj > 100:
            self.fest[obj - 100] = wo
        else:
            if self.platz[obj] == -1:
                self.anzahl -= 1
            self.platz[obj] = wo
        if wo > 0:
            self.am_ort[wo].insert(0, obj)

    def versetze(self, obj, wo):
        von = self.fest[obj - 100] if obj > 100 else self.platz[obj]
        if 0 < von <= 300:
            self.trage(obj, von)
        self.lege(obj, wo)

    def vernichte(self, obj):
        self.versetze(obj, 0)

    def jongliere(self, obj):
        """Setzt ein Objekt an die Spitze der Liste seines Ortes."""
        self.versetze(obj, self.platz[obj])
        self.versetze(obj + 100, self.fest[obj])

    def setze(self, obj, wo, wert):
        self.versetze(obj, wo)
        return -1 - wert

    # ------------------------------------------------------------------ Ablauf
    def spielen(self):
        try:
            self.vorspann()
            marke = 'bewegt'
            while True:
                if marke == 'bewegt':
                    marke = self.nach_bewegung()
                elif marke == 'beschreiben':
                    marke = self.beschreiben()
                elif marke == 'tod':
                    marke = self.tod()
                elif marke == 'eingabe':
                    marke = self.zug(False)
                elif marke == 'eingabe_behalten':
                    marke = self.zug(True)
                else:
                    raise RuntimeError('unbekannte Marke ' + repr(marke))
        except SpielEnde:
            pass

    def vorspann(self):
        if self.ja_nein(65):
            self.hinweis_gegeben[1] = True
            self.lampenzeit += random.randrange(100) * 6     # Neulinge bekommen mehr Lampenzeit
            self.sag(1)
        self.neuort = 1

    def nach_bewegung(self):
        """Der Spieler will nach self.neuort -- Zwerge und Schliessung koennen das verhindern."""
        if 0 < self.neuort < 9 and self.schliessend:
            self.sag(130)
            self.neuort = self.ort
            if not self.panik:
                self.uhr2 = 15
            self.panik = True
        if not (self.neuort == self.ort or self.erzwungen(self.ort) or daten.ORT_FLAGS[self.ort] & 8):
            for i in range(1, 6):
                if self.altzwergort[i] == self.neuort and self.zwerg_gesehen[i]:
                    self.neuort = self.ort
                    self.sag(2)
                    break
        self.ort = self.neuort
        if self.ort == 0 or self.erzwungen(self.ort) or daten.ORT_FLAGS[self.ort] & 8:
            return 'beschreiben'
        return self.zwerge()

    def zwerge(self):
        if self.zwergstufe == 0:
            if self.ort >= 15:
                self.zwergstufe = 1
            return 'beschreiben'
        if self.zwergstufe == 1:
            # Erste Begegnung: ein Zwerg wirft die Axt und verschwindet.
            if self.ort < 15 or self.pct(95):
                return 'beschreiben'
            self.zwergstufe = 2
            for _ in range(2):
                j = 1 + random.randrange(5)
                if self.pct(50):
                    self.zwergort[j] = 0
            for i in range(1, 6):
                if self.zwergort[i] == self.ort:
                    self.zwergort[i] = 18
                self.altzwergort[i] = self.zwergort[i]
            self.sag(3)
            self.lege(AXT, self.ort)
            return 'beschreiben'

        gesamt = angriffe = treffer = 0
        for i in range(1, 7):
            if self.zwergort[i] == 0:
                continue
            ziele = []
            for fl, _arg, ziel, _verb in daten.WEGE[self.zwergort[i]]:
                if (fl & 0xC0 or fl & 8 or ziel < 15 or ziel == self.altzwergort[i]
                        or (ziele and ziel == ziele[-1]) or len(ziele) >= 19
                        or ziel == self.zwergort[i] or self.erzwungen(ziel)
                        or (i == PIRAT and daten.ORT_FLAGS[ziel] & 8)):
                    continue
                ziele.append(ziel)
            if not ziele:
                ziele.append(self.altzwergort[i])
            self.altzwergort[i] = self.zwergort[i]
            self.zwergort[i] = random.choice(ziele)
            self.zwerg_gesehen[i] = ((self.zwerg_gesehen[i] and self.ort >= 15)
                                     or self.zwergort[i] == self.ort or self.altzwergort[i] == self.ort)
            if not self.zwerg_gesehen[i]:
                continue
            self.zwergort[i] = self.ort
            if i == PIRAT:
                self.pirat()
                continue
            gesamt += 1
            if self.altzwergort[i] == self.zwergort[i]:
                angriffe += 1
                if self.messerort >= 0:
                    self.messerort = self.ort
                if random.randrange(1000) < 95 * (self.zwergstufe - 2):
                    treffer += 1

        if gesamt == 0:
            return 'beschreiben'
        if gesamt == 1:
            self.sag(4)
        else:
            self.sag_misc('zwerge_n', n=gesamt)
        if angriffe == 0:
            return 'beschreiben'
        if self.zwergstufe == 2:
            self.zwergstufe = 3
        if angriffe == 1:
            self.sag(5)
            k = 52
        else:
            self.sag_misc('messer_n', n=angriffe)
            k = 6
        if treffer <= 1:
            self.sag(k + treffer)
            if treffer == 0:
                return 'beschreiben'
        else:
            self.sag_misc('treffer_n', n=treffer)
        self.altort2 = self.ort
        return 'tod'

    def pirat(self):
        if self.ort == TRUHEN_ORT or self.zustand[TRUHE] >= 0:
            return

        def tabu(j):    # Die Pyramide im Plover- oder Dunkelraum klaut er nicht (zu einfach!)
            return j == PYRAMIDE and self.ort in (daten.PLATZ[PYRAMIDE], daten.PLATZ[SMARAGD])

        schatz_liegt = False
        beute = False
        for j in range(ERSTER_SCHATZ, LETZTER_SCHATZ + 1):
            if tabu(j):
                continue
            if self.getragen(j):
                beute = True
                break
            if self.hier(j):
                schatz_liegt = True
        if beute:
            self.sag(128)
            if self.platz[NACHRICHT] == 0:
                self.versetze(TRUHE, TRUHEN_ORT)
            self.versetze(NACHRICHT, TRUHEN_ORT2)
            for j in range(ERSTER_SCHATZ, LETZTER_SCHATZ + 1):
                if tabu(j):
                    continue
                if self.bei(j) and self.fest[j] == 0:
                    self.trage(j, self.ort)
                if self.getragen(j):
                    self.lege(j, TRUHEN_ORT)
        elif (self.schatzrest == self.verloren + 1 and not schatz_liegt and self.platz[TRUHE] == 0
              and self.hier(LAMPE) and self.zustand[LAMPE] == 1):
            self.sag(186)
            self.versetze(TRUHE, TRUHEN_ORT)
            self.versetze(NACHRICHT, TRUHEN_ORT2)
        else:
            if self.altzwergort[PIRAT] != self.zwergort[PIRAT] and self.pct(20):
                self.sag(127)
            return
        self.zwergort[PIRAT] = self.altzwergort[PIRAT] = TRUHEN_ORT
        self.zwerg_gesehen[PIRAT] = False

    def beschreiben(self):
        if self.ort == 0:
            return 'tod'
        text = self.s.kurz.get(self.ort)
        if text is None or self.besucht[self.ort] % (10000 if self.kurzmodus else 5) == 0:
            text = self.s.lang[self.ort]
        if not self.erzwungen(self.ort) and self.dunkel():
            if self.wardunkel and self.pct(35):
                self.sag(23)
                self.altort2 = self.ort
                return 'tod'
            text = self.s.meldung[16]
        if self.getragen(BAER):
            self.sag(141)
        self.ausgabe(text)
        if self.erzwungen(self.ort):
            return self.bewegung(1)
        if self.ort == 33 and self.pct(25) and not self.schliessend:
            self.sag(8)
        if not self.dunkel():
            self.besucht[self.ort] += 1
            for eintrag in list(self.am_ort[self.ort]):
                obj = eintrag - 100 if eintrag > 100 else eintrag
                if obj == STUFEN and self.getragen(NUGGET):
                    continue
                if self.zustand[obj] < 0:
                    if self.geschlossen:
                        continue
                    self.zustand[obj] = 1 if obj in (TEPPICH, KETTE) else 0
                    self.schatzrest -= 1
                    # Sind alle uebrigen Schaetze verloren, geht der Lampe bald der Saft aus.
                    if self.schatzrest == self.verloren and self.schatzrest != 0:
                        self.lampenzeit = min(35, self.lampenzeit)
                kk = self.zustand[obj]
                if obj == STUFEN and self.ort == self.fest[STUFEN]:
                    kk = 1
                self.objekttext(obj, kk)
        return 'eingabe'

    # ---------------------------------------------------------------- Hinweise
    def hinweise_pruefen(self):
        f = daten.ORT_FLAGS[self.ort]
        zonen = {2: f & 16, 3: f & 32, 4: f & 64, 5: f & 128, 6: self.ort == 19, 7: self.ort == 108}
        for h in range(2, 8):
            if self.hinweis_gegeben[h]:
                continue
            if not zonen[h]:
                self.hinweis_zaehler[h] = 0
                continue
            self.hinweis_zaehler[h] += 1
            zuege, kosten, frage, antwort = daten.HINWEISE[h]
            if self.hinweis_zaehler[h] < zuege:
                continue
            if h == 2:      # Hoehleneingang
                anbieten = self.zustand[GITTER] == 0 and not self.hier(SCHLUESSEL)
            elif h == 3:    # Vogel
                anbieten = self.platz[VOGEL] == self.ort and self.getragen(STAB)
            elif h == 4:    # Dunkelraum
                anbieten = self.zustand[SMARAGD] != -1 and self.zustand[PYRAMIDE] == -1
            elif h == 5:    # Labyrinth
                anbieten = (self.anzahl > 1 and not self.am_ort[self.ort]
                            and not self.am_ort.get(self.altort) and not self.am_ort.get(self.altort2))
            elif h == 6:    # Schlange
                anbieten = self.platz[SCHLANGE] == self.ort and not self.hier(VOGEL)
            else:           # Witts Ende
                anbieten = True
            self.hinweis_zaehler[h] = 0
            if not anbieten:
                continue
            if not self.ja_nein(frage, 0, 54):
                continue
            self.sag_misc('hinweis_kostet', n=kosten)
            self.hinweis_gegeben[h] = self.ja_nein(175, antwort, 54)
            if self.hinweis_gegeben[h] and self.lampenzeit > 30:
                self.lampenzeit += 30 * kosten

    # ------------------------------------------------------------------- Zug
    def zug(self, behalten):
        if not behalten:
            self.verb = 0
            self.obj = 0
        self.hinweise_pruefen()
        if self.geschlossen:
            if self.zustand[AUSTER] < 0 and self.getragen(AUSTER):
                self.objekttext(AUSTER, 1)
            for i in range(1, 65):
                if self.getragen(i) and self.zustand[i] < 0:
                    self.zustand[i] = -1 - self.zustand[i]
        self.wardunkel = self.dunkel()
        if self.messerort > 0 and self.messerort != self.ort:
            self.messerort = 0
        w1, w2 = self.lies_befehl()
        return self.befehl(w1, w2)

    def befehl(self, w1, w2):
        self.foobar = -self.foobar if self.foobar > 0 else 0
        if w1.text in self.s.lade_woerter:
            if self.zuege == 0:
                return self.laden(w2)
            self.sag_misc('laden_nur_anfang')
            return 'eingabe'
        self.zuege += 1
        if self.verb == SAGE and w2:
            self.verb = 0
        if self.verb == SAGE:
            self.w1 = w1
            return self.v_sagen(w1, None)

        # Die Hoehle schliesst, sobald alle Schaetze gefunden sind.
        if self.schatzrest == 0 and self.ort >= 15 and self.ort != 33:
            self.uhr1 -= 1
        if self.uhr1 == 0:
            self.hoehle_schliesst()
        else:
            if self.uhr1 < 0:
                self.uhr2 -= 1
            if self.uhr2 == 0:
                return self.hoehle_zu()
            ende = self.lampe_pruefen()
            if ende:
                return ende
        return self.analyse(w1, w2)

    def lampe_pruefen(self):
        if self.zustand[LAMPE] == 1:
            self.lampenzeit -= 1
        if (self.lampenzeit <= 30 and self.hier(BATTERIEN) and self.zustand[BATTERIEN] == 0
                and self.hier(LAMPE)):
            self.sag(188)
            self.zustand[BATTERIEN] = 1
            if self.getragen(BATTERIEN):
                self.lege(BATTERIEN, self.ort)
            self.lampenzeit += 2500
            self.lampenwarnung = True
        elif self.lampenzeit == 0:
            self.lampenzeit = -1
            self.zustand[LAMPE] = 0
            if self.hier(LAMPE):
                self.sag(184)
        elif self.lampenzeit < 0 and self.ort <= 8:
            self.sag(185)
            self.aufgegeben = True
            return self.ende()
        elif self.lampenzeit <= 30:
            if not self.lampenwarnung and self.hier(LAMPE):
                self.lampenwarnung = True
                spk = 187
                if self.platz[BATTERIEN] == 0:
                    spk = 183
                if self.zustand[BATTERIEN] == 1:
                    spk = 189
                self.sag(spk)
        return None

    def hoehle_schliesst(self):
        self.zustand[GITTER] = 0
        self.zustand[SPALTE] = 0
        for i in range(1, 7):
            self.zwerg_gesehen[i] = False
            self.zwergort[i] = 0
        self.troll_weg()
        if self.zustand[BAER] != 3:
            self.vernichte(BAER)
        self.zustand[KETTE] = 0
        self.fest[KETTE] = 0
        self.zustand[AXT] = 0
        self.fest[AXT] = 0
        self.sag(129)
        self.uhr1 = -1
        self.schliessend = True

    def hoehle_zu(self):
        """Die Hoehle ist geschlossen: ab ins Lager zum grossen Finale."""
        self.zustand[FLASCHE] = self.setze(FLASCHE, 115, 1)
        self.zustand[PFLANZE] = self.setze(PFLANZE, 115, 0)
        self.zustand[AUSTER] = self.setze(AUSTER, 115, 0)
        self.zustand[LAMPE] = self.setze(LAMPE, 115, 0)
        self.zustand[STAB] = self.setze(STAB, 115, 0)
        self.zustand[ZWERG] = self.setze(ZWERG, 115, 0)
        self.ort = self.altort = self.neuort = 115
        self.setze(GITTER, 116, 0)
        self.zustand[SCHLANGE] = self.setze(SCHLANGE, 116, 1)
        self.zustand[VOGEL] = self.setze(VOGEL, 116, 1)
        self.zustand[KAEFIG] = self.setze(KAEFIG, 116, 0)
        self.zustand[STAB2] = self.setze(STAB2, 116, 0)
        self.zustand[KISSEN] = self.setze(KISSEN, 116, 0)
        self.zustand[SPIEGEL] = self.setze(SPIEGEL, 115, 0)
        self.fest[SPIEGEL] = 116
        for i in range(1, 65):
            if self.getragen(i):
                self.vernichte(i)
        self.sag(132)
        self.geschlossen = True
        return 'bewegt'

    def troll_weg(self):
        """Der Troll verschwindet, an seiner Stelle steht das Phantom 'kein Troll'."""
        self.versetze(TROLL, 0)
        self.versetze(TROLL + 100, 0)
        self.versetze(TROLL2, daten.PLATZ[TROLL])
        self.versetze(TROLL2 + 100, daten.FEST[TROLL])
        self.jongliere(ABGRUND)

    # --------------------------------------------------------------- Analyse
    def analyse(self, w1, w2):
        k = 70 if self.fluessigkeit_am_ort() == WASSER else 43
        betreten = (T_BEWEGUNG, 3)
        if w1.ist(betreten) and w2 and w2.ist((T_BEWEGUNG, 14), (T_OBJEKT, WASSER)):
            self.sag(k)
            return 'eingabe'
        if w1.ist(betreten) and w2:
            w1, w2 = w2, None
        elif (w1.ist((T_OBJEKT, WASSER), (T_OBJEKT, OEL)) and w2
              and w2.ist((T_OBJEKT, PFLANZE), (T_OBJEKT, TUER)) and self.bei(w2.bed[1])):
            w2 = Wort('giesse', w2.roh, (T_VERB, GIESSE))

        while True:
            self.w1 = w1
            if w1.text in self.s.west_woerter:
                self.iwest += 1
                if self.iwest == 10:
                    self.sag(17)
            if w1.bed is None:
                spk = 61
                if self.pct(20):
                    spk = 13
                    if self.pct(20):
                        spk = 60
                self.sag(spk)
                return 'eingabe_behalten'
            typ, k = w1.bed
            if typ == T_BEWEGUNG:
                return self.bewegung(k)
            if typ == T_SONDER:
                self.sag(k)
                return 'eingabe'
            if typ == T_OBJEKT:
                ergebnis = self.objektwort(k, w1, w2)
            else:
                ergebnis = self.verbwort(k, w1, w2)
            if isinstance(ergebnis, tuple):     # mit dem zweiten Wort weitermachen
                w1, w2 = ergebnis
                continue
            return ergebnis

    def objektwort(self, k, w1, w2):
        self.obj = k
        if not (self.fest[k] == self.ort or self.hier(k)):
            # Objekt ist nicht hier -- ein paar Sonderfaelle
            if k == GITTER:
                if self.ort in (1, 4, 7):
                    return self.bewegung(63)
                if 9 < self.ort < 15:
                    return self.bewegung(64)
            if k == ZWERG and self.zwerg_hier():
                pass
            elif (self.flascheninhalt() == k and self.hier(FLASCHE)) or k == self.fluessigkeit_am_ort():
                pass
            elif k == PFLANZE and self.bei(PFLANZE2) and self.zustand[PFLANZE2] != 0:
                self.obj = PFLANZE2
            elif k == MESSER and self.messerort == self.ort:
                self.messerort = -1
                self.sag(116)
                return 'eingabe'
            elif k == STAB and self.hier(STAB2):
                self.obj = STAB2
            elif self.verb in (FINDE, INVENTAR) and not w2:
                pass
            else:
                return self.sehe_nicht(w1)
        if w2:
            return (w2, None)
        if self.verb:
            return self.transitiv()
        self.sag_misc('was_tun_mit', w=w1.roh.upper())
        return 'eingabe_behalten'

    def sehe_nicht(self, w1):
        self.sag_misc('sehe_kein', w=w1.roh.upper())
        return 'eingabe'

    def verbwort(self, k, w1, w2):
        self.verb = k
        if k == SPEICHERE:
            return self.speichern(w2)
        if w2 and k != SAGE:
            return (w2, None)
        if k == SAGE:
            return self.v_sagen(w1, w2) if w2 else self.was()
        if self.obj:
            return self.transitiv()
        return self.intransitiv()

    def was(self):
        self.sag_misc('was', w=self.w1.roh.upper())
        self.obj = 0
        return 'eingabe_behalten'

    def fertig(self, spk):
        self.sag(spk)
        return 'eingabe'

    # ---------------------------------------------------- Verben ohne Objekt
    def intransitiv(self):
        v = self.verb
        spk = daten.VERB_MELDUNG[v]
        if v == NIMM:
            liste = self.am_ort[self.ort]
            if len(liste) != 1 or self.zwerg_hier():
                return self.was()
            self.obj = liste[0] if liste[0] <= 100 else liste[0] - 100
            return self.v_nimm(spk)
        if v in (OEFFNE, SCHLIESSE):
            spk = 28
            for o, da in ((MUSCHEL, self.hier(MUSCHEL)), (AUSTER, self.hier(AUSTER)),
                          (TUER, self.bei(TUER)), (GITTER, self.bei(GITTER))):
                if da:
                    self.obj = o
            if self.obj and self.hier(KETTE):
                return self.was()
            if self.hier(KETTE):
                self.obj = KETTE
            if not self.obj:
                return self.fertig(spk)
            return self.v_schloss(spk)
        if v == NICHTS:
            return self.fertig(54)
        if v == AN:
            return self.v_an(spk)
        if v == AUS:
            return self.v_aus(spk)
        if v == GEHE:
            return self.fertig(spk)
        if v == TOETE:
            return self.v_toete(spk)
        if v == GIESSE:
            return self.v_giesse(spk)
        if v == ISS:
            if not self.hier(ESSEN):
                return self.was()
            self.vernichte(ESSEN)
            return self.fertig(72)
        if v == TRINKE:
            return self.v_trinke(spk)
        if v == ENDE:
            self.aufgegeben = self.ja_nein(22, 54, 54)
            if self.aufgegeben:
                return self.ende()
            return 'eingabe'
        if v == INVENTAR:
            return self.v_inventar()
        if v == FUELLE:
            return self.v_fuelle(spk)
        if v == SPRENGE:
            return self.v_sprenge(spk)
        if v == PUNKTE:
            self.wertung_abfrage = True
            self.sag_misc('punkte_jetzt', n=self.punkte())
            self.wertung_abfrage = False
            self.aufgegeben = self.ja_nein(143, 54, 54)
            if self.aufgegeben:
                return self.ende()
            return 'eingabe'
        if v == FOO:
            return self.v_foo()
        if v == KURZ:
            self.kurzmodus = True
            self.detail = 3
            return self.fertig(156)
        if v == LIES:
            kandidaten = [o for o in (MAGAZIN, TAFEL, NACHRICHT) if self.hier(o)]
            if self.geschlossen and self.getragen(AUSTER):
                kandidaten = [AUSTER]
            if len(kandidaten) != 1 or self.dunkel():
                return self.was()
            self.obj = kandidaten[0]
            return self.v_lies(spk)
        return self.was()

    # ----------------------------------------------------- Verben mit Objekt
    def transitiv(self):
        v = self.verb
        spk = daten.VERB_MELDUNG[v]
        if v == NIMM:
            return self.v_nimm(spk)
        if v == LEGE:
            return self.v_lege(spk)
        if v == SAGE:
            return self.v_sagen(self.w1, None)
        if v in (OEFFNE, SCHLIESSE):
            return self.v_schloss(spk)
        if v == NICHTS:
            return self.fertig(54)
        if v == AN:
            return self.v_an(spk)
        if v == AUS:
            return self.v_aus(spk)
        if v == SCHWENKE:
            return self.v_schwenke(spk)
        if v == TOETE:
            return self.v_toete(spk)
        if v == GIESSE:
            return self.v_giesse(spk)
        if v == ISS:
            if self.obj == ESSEN:
                self.vernichte(ESSEN)
                return self.fertig(72)
            if self.obj in (VOGEL, SCHLANGE, MUSCHEL, AUSTER, ZWERG, DRACHE, TROLL, BAER):
                spk = 71
            return self.fertig(spk)
        if v == TRINKE:
            return self.v_trinke(spk)
        if v == REIBE:
            return self.fertig(spk if self.obj == LAMPE else 76)
        if v == WIRF:
            return self.v_wirf(spk)
        if v in (FINDE, INVENTAR):
            return self.v_finde(spk)
        if v == FUETTERE:
            return self.v_fuettere(spk)
        if v == FUELLE:
            return self.v_fuelle(spk)
        if v == SPRENGE:
            return self.v_sprenge(spk)
        if v == LIES:
            return self.v_lies(spk)
        if v == ZERBRICH:
            return self.v_zerbrich(spk)
        if v == WECKE:
            if self.obj != ZWERG or not self.geschlossen:
                return self.fertig(spk)
            self.sag(199)
            return self.zwerge_wach()
        return self.fertig(spk)      # BERUHIGE, GEHE, ENDE, PUNKTE, FOO, KURZ

    def zwerge_wach(self):
        self.sag(136)
        return self.ende()

    def v_nimm(self, spk):
        obj = self.obj
        if self.getragen(obj):
            return self.fertig(spk)
        spk = 25
        if obj == PFLANZE and self.zustand[PFLANZE] <= 0:
            spk = 115
        if obj == BAER and self.zustand[BAER] == 1:
            spk = 169
        if obj == KETTE and self.zustand[BAER] != 0:
            spk = 170
        if self.fest[obj] != 0:
            return self.fertig(spk)
        if obj in (WASSER, OEL):
            k = obj
            obj = self.obj = FLASCHE
            if not (self.hier(FLASCHE) and self.flascheninhalt() == k):
                if self.getragen(FLASCHE) and self.zustand[FLASCHE] == 1:
                    return self.v_fuelle(spk)
                if self.zustand[FLASCHE] != 1:
                    spk = 105
                if not self.getragen(FLASCHE):
                    spk = 104
                return self.fertig(spk)
        if self.anzahl >= 7:
            return self.fertig(92)
        if obj == VOGEL and self.zustand[VOGEL] == 0:
            if self.getragen(STAB):
                return self.fertig(26)
            if not self.getragen(KAEFIG):
                return self.fertig(27)
            self.zustand[VOGEL] = 1
        if obj in (VOGEL, KAEFIG) and self.zustand[VOGEL] != 0:
            self.trage(VOGEL + KAEFIG - obj, self.ort)
        self.trage(obj, self.ort)
        k = self.flascheninhalt()
        if obj == FLASCHE and k != 0:
            self.platz[k] = -1
        return self.fertig(54)

    def v_lege(self, spk):
        if self.getragen(STAB2) and self.obj == STAB and not self.getragen(STAB):
            self.obj = STAB2
        obj = self.obj
        if not self.getragen(obj):
            return self.fertig(spk)
        if obj == VOGEL and self.hier(SCHLANGE):
            self.sag(30)
            if self.geschlossen:
                return self.zwerge_wach()
            self.vernichte(SCHLANGE)
            self.zustand[SCHLANGE] = 1
        elif obj == MUENZEN and self.hier(AUTOMAT):
            self.vernichte(MUENZEN)
            self.lege(BATTERIEN, self.ort)
            self.objekttext(BATTERIEN, 0)
            return 'eingabe'
        elif obj == VOGEL and self.bei(DRACHE) and self.zustand[DRACHE] == 0:
            self.sag(154)
            self.vernichte(VOGEL)
            self.zustand[VOGEL] = 0
            if self.platz[SCHLANGE] == daten.PLATZ[SCHLANGE]:
                self.verloren += 1
            return 'eingabe'
        elif obj == BAER and self.bei(TROLL):
            self.sag(163)
            self.troll_weg()
            self.zustand[TROLL] = 2
        elif obj == VASE and self.ort != daten.PLATZ[KISSEN]:
            self.zustand[VASE] = 0 if self.bei(KISSEN) else 2
            self.objekttext(VASE, self.zustand[VASE] + 1)
            if self.zustand[VASE] != 0:
                self.fest[VASE] = -1
        else:
            self.sag(54)
        return self.ablegen()

    def ablegen(self):
        obj = self.obj
        k = self.flascheninhalt()
        if k == obj:
            obj = FLASCHE
        if obj == FLASCHE and k != 0:
            self.platz[k] = 0
        if obj == KAEFIG and self.zustand[VOGEL] != 0:
            self.lege(VOGEL, self.ort)
        if obj == VOGEL:
            self.zustand[VOGEL] = 0
        self.lege(obj, self.ort)
        return 'eingabe'

    def v_sagen(self, w1, w2):
        wort = w2 or w1
        if wort.bed in ((T_BEWEGUNG, 62), (T_BEWEGUNG, 65), (T_BEWEGUNG, 71), (T_VERB, FOO)):
            self.obj = 0
            self.verb = 0
            return self.analyse(wort, None)
        self.sag_misc('okay_wort', w=wort.roh)
        return 'eingabe'

    def v_schloss(self, spk):
        obj = self.obj
        zu = self.verb == SCHLIESSE
        if obj in (MUSCHEL, AUSTER):
            k = 1 if obj == AUSTER else 0
            spk = 124 + k
            if self.getragen(obj):
                spk = 120 + k
            if not self.getragen(DREIZACK):
                spk = 122 + k
            if zu:
                spk = 61
            if spk == 124:
                self.vernichte(MUSCHEL)
                self.lege(AUSTER, self.ort)
                self.lege(PERLE, 105)
            return self.fertig(spk)
        if obj == TUER:
            spk = 54 if self.zustand[TUER] == 1 else 111
        if obj == KAEFIG:
            spk = 32
        if obj == SCHLUESSEL:
            spk = 55
        if obj in (GITTER, KETTE):
            spk = 31
        if spk != 31 or not self.hier(SCHLUESSEL):
            return self.fertig(spk)
        if obj == KETTE:
            if zu:
                spk = 172
                if self.zustand[KETTE] != 0:
                    spk = 34
                if self.ort != daten.PLATZ[KETTE]:
                    spk = 173
                if spk == 172:
                    self.zustand[KETTE] = 2
                    if self.getragen(KETTE):
                        self.lege(KETTE, self.ort)
                    self.fest[KETTE] = -1
            else:
                spk = 171
                if self.zustand[BAER] == 0:
                    spk = 41
                if self.zustand[KETTE] == 0:
                    spk = 37
                if spk == 171:
                    self.zustand[KETTE] = 0
                    self.fest[KETTE] = 0
                    if self.zustand[BAER] != 3:
                        self.zustand[BAER] = 2
                    self.fest[BAER] = 2 - self.zustand[BAER]
            return self.fertig(spk)
        # Gitter
        if self.schliessend:
            if not self.panik:
                self.uhr2 = 15
            self.panik = True
            return self.fertig(130)
        k = 34 + self.zustand[GITTER]
        self.zustand[GITTER] = 0 if zu else 1
        return self.fertig(k + 2 * self.zustand[GITTER])

    def v_an(self, spk):
        if not self.hier(LAMPE):
            return self.fertig(spk)
        if self.lampenzeit < 0:
            return self.fertig(184)
        self.zustand[LAMPE] = 1
        self.sag(39)
        return 'beschreiben' if self.wardunkel else 'eingabe'

    def v_aus(self, spk):
        if not self.hier(LAMPE):
            return self.fertig(spk)
        self.zustand[LAMPE] = 0
        self.sag(40)
        if self.dunkel():
            self.sag(16)
        return 'eingabe'

    def v_schwenke(self, spk):
        obj = self.obj
        if not self.getragen(obj) and (obj != STAB or not self.getragen(STAB2)):
            spk = 29
        if obj != STAB or not self.bei(SPALTE) or not self.getragen(obj) or self.schliessend:
            return self.fertig(spk)
        self.zustand[SPALTE] = 1 - self.zustand[SPALTE]
        self.objekttext(SPALTE, 2 - self.zustand[SPALTE])
        return 'eingabe'

    def v_toete(self, spk):
        zwerg = self.zwerg_hier()
        if not self.obj:
            kandidaten = []
            if zwerg:
                kandidaten.append(ZWERG)
            if self.hier(SCHLANGE):
                kandidaten.append(SCHLANGE)
            if self.bei(DRACHE) and self.zustand[DRACHE] == 0:
                kandidaten.append(DRACHE)
            if self.bei(TROLL):
                kandidaten.append(TROLL)
            if self.hier(BAER) and self.zustand[BAER] == 0:
                kandidaten.append(BAER)
            if len(kandidaten) > 1:
                return self.was()
            if not kandidaten:
                # Der Vogel laesst sich nicht per Axtwurf angreifen.
                if self.hier(VOGEL) and self.verb != WIRF:
                    kandidaten.append(VOGEL)
                if self.hier(MUSCHEL) or self.hier(AUSTER):
                    kandidaten.append(MUSCHEL)
                if len(kandidaten) > 1:
                    return self.was()
            self.obj = kandidaten[0] if kandidaten else 0
        obj = self.obj
        if obj == VOGEL:
            if self.geschlossen:
                return self.fertig(137)
            self.vernichte(VOGEL)
            self.zustand[VOGEL] = 0
            if self.platz[SCHLANGE] == daten.PLATZ[SCHLANGE]:
                self.verloren += 1
            spk = 45
        if obj == 0:
            spk = 44
        if obj in (MUSCHEL, AUSTER):
            spk = 150
        if obj == SCHLANGE:
            spk = 46
        if obj == ZWERG:
            spk = 49
            if self.geschlossen:
                return self.zwerge_wach()
        if obj == DRACHE:
            spk = 167
        if obj == TROLL:
            spk = 157
        if obj == BAER:
            spk = 165 + (self.zustand[BAER] + 1) // 2
        if obj != DRACHE or self.zustand[DRACHE] != 0:
            return self.fertig(spk)
        # Der Drache: "Womit? Mit blossen Haenden?" -- "Ja!"
        self.sag(49)
        self.verb = 0
        self.obj = 0
        w1, w2 = self.lies_befehl()
        if w1.text not in self.s.misc['ja']:
            return self.befehl(w1, w2)
        self.objekttext(DRACHE, 1)
        self.zustand[DRACHE] = 2
        self.zustand[TEPPICH] = 0
        k = (daten.PLATZ[DRACHE] + daten.FEST[DRACHE]) // 2
        self.versetze(DRACHE + 100, -1)
        self.versetze(TEPPICH + 100, 0)
        self.versetze(DRACHE, k)
        self.versetze(TEPPICH, k)
        for o in range(1, 65):
            if self.platz[o] in (daten.PLATZ[DRACHE], daten.FEST[DRACHE]):
                self.versetze(o, k)
        self.ort = k
        return self.bewegung(B_NULL)

    def v_giesse(self, spk):
        if self.obj in (FLASCHE, 0):
            self.obj = self.flascheninhalt()
        obj = self.obj
        if obj == 0:
            return self.was()
        if not self.getragen(obj):
            return self.fertig(spk)
        if obj not in (OEL, WASSER):
            return self.fertig(78)
        self.zustand[FLASCHE] = 1
        self.platz[obj] = 0
        if self.bei(TUER):
            self.zustand[TUER] = 1 if obj == OEL else 0
            return self.fertig(113 + self.zustand[TUER])
        if not self.bei(PFLANZE):
            return self.fertig(77)
        if obj != WASSER:
            return self.fertig(112)
        self.objekttext(PFLANZE, self.zustand[PFLANZE] + 1)
        self.zustand[PFLANZE] = (self.zustand[PFLANZE] + 2) % 6
        self.zustand[PFLANZE2] = self.zustand[PFLANZE] // 2
        return self.bewegung(B_NULL)

    def v_trinke(self, spk):
        flasche_mit_wasser = self.flascheninhalt() == WASSER and self.hier(FLASCHE)
        if self.obj == 0 and self.fluessigkeit_am_ort() != WASSER and not flasche_mit_wasser:
            return self.was()
        if self.obj not in (0, WASSER):
            return self.fertig(110)
        if not flasche_mit_wasser:
            return self.fertig(spk)
        self.zustand[FLASCHE] = 1
        self.platz[WASSER] = 0
        return self.fertig(74)

    def v_wirf(self, spk):
        if self.getragen(STAB2) and self.obj == STAB and not self.getragen(STAB):
            self.obj = STAB2
        obj = self.obj
        if not self.getragen(obj):
            return self.fertig(spk)
        if ERSTER_SCHATZ <= obj <= LETZTER_SCHATZ and self.bei(TROLL):
            # Der Troll schnappt sich den Schatz.
            self.lege(obj, 0)
            self.versetze(TROLL, 0)
            self.versetze(TROLL + 100, 0)
            self.lege(TROLL2, daten.PLATZ[TROLL])
            self.lege(TROLL2 + 100, daten.FEST[TROLL])
            self.jongliere(ABGRUND)
            return self.fertig(159)
        if obj == ESSEN and self.hier(BAER):
            self.obj = BAER
            return self.v_fuettere(spk)
        if obj != AXT:
            return self.v_lege(spk)
        for i in range(1, 6):
            if self.zwergort[i] == self.ort:
                spk = 48
                if random.randrange(3) != 0:
                    self.zwerg_gesehen[i] = False
                    self.zwergort[i] = 0
                    self.zwerg_tote += 1
                    spk = 149 if self.zwerg_tote == 1 else 47
                break
        else:
            if self.bei(DRACHE) and self.zustand[DRACHE] == 0:
                spk = 152
            elif self.bei(TROLL):
                spk = 158
            elif self.hier(BAER) and self.zustand[BAER] == 0:
                # Das hat man davon, wenn man die Axt nach dem Baeren wirft!
                self.lege(AXT, self.ort)
                self.fest[AXT] = -1
                self.zustand[AXT] = 1
                self.jongliere(BAER)
                return self.fertig(164)
            else:
                self.obj = 0
                return self.v_toete(spk)
        self.sag(spk)
        self.lege(AXT, self.ort)
        return self.bewegung(B_NULL)

    def v_finde(self, spk):
        obj = self.obj
        if (self.bei(obj) or (self.flascheninhalt() == obj and self.bei(FLASCHE))
                or obj == self.fluessigkeit_am_ort() or (obj == ZWERG and self.zwerg_hier())):
            spk = 94
        if self.geschlossen:
            spk = 138
        if self.getragen(obj):
            spk = 24
        return self.fertig(spk)

    def v_inventar(self):
        spk = 98
        for i in range(1, 65):
            if i == BAER or not self.getragen(i):
                continue
            if spk == 98:
                self.sag(99)
            self.objekttext(i, -1, leerzeile=False)
            spk = 0
        if self.getragen(BAER):
            spk = 141
        return self.fertig(spk)

    def v_fuettere(self, spk):
        obj = self.obj
        if obj == VOGEL:
            return self.fertig(100)
        if obj in (SCHLANGE, DRACHE, TROLL):
            spk = 102
            if obj == DRACHE and self.zustand[DRACHE] != 0:
                spk = 110
            if obj == TROLL:
                spk = 182
            if obj == SCHLANGE and not self.geschlossen and self.hier(VOGEL):
                spk = 101
                self.vernichte(VOGEL)
                self.zustand[VOGEL] = 0
                self.verloren += 1
            return self.fertig(spk)
        if obj == ZWERG:
            if self.hier(ESSEN):
                spk = 103
                self.zwergstufe += 1
            return self.fertig(spk)
        if obj == BAER:
            if self.zustand[BAER] == 0:
                spk = 102
            if self.zustand[BAER] == 3:
                spk = 110
            if self.hier(ESSEN):
                self.vernichte(ESSEN)
                self.zustand[BAER] = 1
                self.fest[AXT] = 0
                self.zustand[AXT] = 0
                spk = 168
            return self.fertig(spk)
        return self.fertig(14)

    def v_fuelle(self, spk):
        obj = self.obj
        if obj == VASE:
            if self.fluessigkeit_am_ort() == 0:
                return self.fertig(144)
            if not self.getragen(VASE):
                return self.fertig(29)
            self.sag(145)
            self.zustand[VASE] = 2
            self.fest[VASE] = -1
            return self.ablegen()
        if obj not in (0, FLASCHE):
            return self.fertig(spk)
        if obj == 0 and not self.hier(FLASCHE):
            return self.was()
        spk = 107
        if self.fluessigkeit_am_ort() == 0:
            spk = 106
        if self.flascheninhalt() != 0:
            spk = 105
        if spk != 107:
            return self.fertig(spk)
        self.zustand[FLASCHE] = 2 if self.fluessigkeit_am_ort() == OEL else 0
        k = self.flascheninhalt()
        if self.getragen(FLASCHE):
            self.platz[k] = -1
        return self.fertig(108 if k == OEL else 107)

    def v_sprenge(self, spk):
        if self.zustand[STAB2] < 0 or not self.geschlossen:
            return self.fertig(spk)
        self.bonus = 133
        if self.ort == 115:
            self.bonus = 134
        if self.hier(STAB2):
            self.bonus = 135
        self.sag(self.bonus)
        return self.ende()

    def v_foo(self):
        k = self.w1.bed[1] if self.w1.bed and self.w1.bed[0] == T_SONDER else 0
        if not k:       # "FEE" usw. stehen als Verb 25 und als Sonderwort 1..5 im Vokabular
            for typ, num in self.s.bedeutungen(self.w1.text):
                if typ == T_SONDER:
                    k = num
        if self.foobar != 1 - k:
            return self.fertig(151 if self.foobar != 0 else 42)
        self.foobar = k
        if k != 4:
            return self.fertig(54)
        self.foobar = 0
        if (self.platz[EIER] == daten.PLATZ[EIER]
                or (self.getragen(EIER) and self.ort == daten.PLATZ[EIER])):
            return self.fertig(42)
        # Holt man die Eier vom Troll zurueck, kommt auch der Troll wieder.
        if self.platz[EIER] == 0 and self.platz[TROLL] == 0 and self.zustand[TROLL] == 0:
            self.zustand[TROLL] = 1
        k = 2
        if self.hier(EIER):
            k = 1
        if self.ort == daten.PLATZ[EIER]:
            k = 0
        self.versetze(EIER, daten.PLATZ[EIER])
        self.objekttext(EIER, k)
        return 'eingabe'

    def v_lies(self, spk):
        obj = self.obj
        if self.dunkel():
            return self.sehe_nicht(self.w1)
        if obj == MAGAZIN:
            spk = 190
        if obj == TAFEL:
            spk = 196
        if obj == NACHRICHT:
            spk = 191
        if obj == AUSTER and self.hinweis_gegeben[0] and self.getragen(AUSTER):
            spk = 194
        if obj != AUSTER or self.hinweis_gegeben[0] or not self.getragen(AUSTER) or not self.geschlossen:
            return self.fertig(spk)
        self.hinweis_gegeben[0] = self.ja_nein(192, 193, 54)
        return 'eingabe'

    def v_zerbrich(self, spk):
        obj = self.obj
        if obj == SPIEGEL:
            spk = 148
        if obj == VASE and self.zustand[VASE] == 0:
            if self.getragen(VASE):
                self.lege(VASE, self.ort)
            self.zustand[VASE] = 2
            self.fest[VASE] = -1
            return self.fertig(198)
        if obj != SPIEGEL or not self.geschlossen:
            return self.fertig(spk)
        self.sag(197)
        return self.zwerge_wach()

    # --------------------------------------------------------------- Bewegung
    def bewegung(self, k):
        self.neuort = self.ort
        if k == B_NULL:
            return 'bewegt'
        if k == B_ZURUECK:
            ziel = self.altort
            if self.erzwungen(ziel):
                ziel = self.altort2
            self.altort2 = self.altort
            self.altort = self.ort
            if ziel == self.ort:
                self.sag(91)
                return 'bewegt'
            k = ersatz = None
            for fl, _arg, z, verb in daten.WEGE[self.ort]:
                if fl & 0xC0:
                    continue
                if z == ziel:
                    k = verb
                    break
                if z and self.erzwungen(z) and daten.WEGE[z][0][2] == ziel:
                    ersatz = verb
            k = k or ersatz
            if k is None:
                self.sag(140)
                return 'bewegt'
            return self.weg_suchen(k)
        if k == B_SCHAUEN:
            if self.detail < 3:
                self.sag(15)
            self.detail += 1
            self.wardunkel = False
            self.besucht[self.ort] = 0
            return 'bewegt'
        if k == B_HOEHLE:
            self.sag(57 if self.ort < 8 else 58)
            return 'bewegt'
        self.altort2 = self.altort
        self.altort = self.ort
        return self.weg_suchen(k)

    def bedingung_erfuellt(self, fl, arg):
        if fl & 0x10:
            return self.zustand[arg] != (fl & 0x0F)
        if fl & 3:
            return self.getragen(arg) or bool(fl & 2 and self.bei(arg))
        if fl & 8:
            return True
        if fl & 4:
            return self.pct(arg)
        return True

    def weg_suchen(self, k):
        wege = daten.WEGE[self.ort]
        i = 0
        while not (wege[i][3] == 1 or wege[i][3] == k):
            i += 1
            if i >= len(wege):
                return self.kein_weg(k)
        while True:
            fl, arg, ziel, _verb = wege[i]
            weiter = not self.bedingung_erfuellt(fl, arg)
            if not weiter:
                if fl & 0x80:
                    self.sag(ziel)
                    self.neuort = self.ort
                    return 'bewegt'
                if not fl & 0x40:
                    self.neuort = ziel
                    return 'bewegt'
                if ziel == 1:
                    # Enger Tunnel zwischen Alkoven und Plover-Raum: nur der Smaragd passt mit durch.
                    self.neuort = 99 + 100 - self.ort
                    if not (self.anzahl == 0 or (self.anzahl == 1 and self.getragen(SMARAGD))):
                        self.neuort = self.ort
                        self.sag(117)
                    return 'bewegt'
                if ziel == 3:
                    return self.trollbruecke()
                # ziel == 2: Plover-Transport -- der Smaragd bleibt zurueck.
                self.lege(SMARAGD, self.ort)
                weiter = True
            if weiter:
                aktuell = wege[i][:3]
                while wege[i][:3] == aktuell:
                    i += 1

    def trollbruecke(self):
        if self.zustand[TROLL] == 1:
            self.objekttext(TROLL, 1)
            self.zustand[TROLL] = 0
            self.versetze(TROLL2, 0)
            self.versetze(TROLL2 + 100, 0)
            self.versetze(TROLL, daten.PLATZ[TROLL])
            self.versetze(TROLL + 100, daten.FEST[TROLL])
            self.jongliere(ABGRUND)
            self.neuort = self.ort
            return 'bewegt'
        self.neuort = daten.PLATZ[TROLL] + daten.FEST[TROLL] - self.ort
        if self.zustand[TROLL] == 0:
            self.zustand[TROLL] = 1
        if not self.getragen(BAER):
            return 'bewegt'
        self.sag(162)
        self.zustand[ABGRUND] = 1
        self.zustand[TROLL] = 2
        self.lege(BAER, self.neuort)
        self.fest[BAER] = -1
        self.zustand[BAER] = 3
        if self.zustand[GEWUERZE] < 0:
            self.verloren += 1
        self.altort2 = self.neuort
        return 'tod'

    def kein_weg(self, k):
        spk = 12
        if 43 <= k <= 50 or k in (29, 30):
            spk = 9
        if k in (7, 36, 37):
            spk = 10
        if k in (11, 19):
            spk = 11
        if self.verb in (FINDE, INVENTAR):
            spk = 59
        if k in (62, 65):
            spk = 42
        if k == 17:
            spk = 80
        self.sag(spk)
        return 'bewegt'

    # ------------------------------------------------------------ Tod und Ende
    def tod(self):
        if self.schliessend:
            self.sag(131)
            self.tode += 1
            return self.ende()
        ja = self.ja_nein(81 + self.tode * 2, 82 + self.tode * 2, 54)
        self.tode += 1
        if self.tode == MAX_TODE or not ja:
            return self.ende()
        self.platz[WASSER] = 0
        self.platz[OEL] = 0
        if self.getragen(LAMPE):
            self.zustand[LAMPE] = 0
        for i in range(64, 0, -1):
            if self.getragen(i):
                self.lege(i, 1 if i == LAMPE else self.altort2)
        self.ort = self.altort = 3
        return 'beschreiben'

    def punkte(self):
        p = 0
        for i in range(ERSTER_SCHATZ, LETZTER_SCHATZ + 1):
            wert = 12 if i < TRUHE else (14 if i == TRUHE else 16)
            if self.zustand[i] >= 0:
                p += 2
            if self.platz[i] == 3 and self.zustand[i] == 0:
                p += wert - 2
        p += (MAX_TODE - self.tode) * 10
        if not (self.wertung_abfrage or self.aufgegeben):
            p += 4
        if self.zwergstufe != 0:
            p += 25
        if self.schliessend:
            p += 25
        if self.geschlossen:
            p += {135: 25, 134: 30, 133: 45}.get(self.bonus, 10)
        if self.platz[MAGAZIN] == 108:
            p += 1
        p += 2
        for h in range(8):
            if self.hinweis_gegeben[h]:
                p -= daten.HINWEISE[h][1]
        return p

    def ende(self):
        p = self.punkte()
        self.sag_misc('punkte_ende', n=p, z=self.zuege)
        stufe = next(i for i, g in enumerate(daten.KLASSEN_GRENZEN) if g >= p)
        if stufe >= 1:
            self.ausgabe(self.s.klassen[stufe - 1])
        if stufe == len(daten.KLASSEN_GRENZEN) - 1:
            self.sag_misc('hoechste')
        else:
            n = daten.KLASSEN_GRENZEN[stufe] + 1 - p
            self.sag_misc('noch_punkt' if n == 1 else 'noch_punkte', n=n)
        print()
        raise SpielEnde()

    # ------------------------------------------------------ Speichern / Laden
    def frage_slot(self, w2):
        if w2 and w2.text in list('123456789'):
            return int(w2.text)
        if not self.slot_info_gezeigt:
            self.sag_misc('speicher_info')
            self.slot_info_gezeigt = True
        while True:
            self.sag_misc('zahl_1_9')
            antwort = self.lies_zeile().split()[0]
            if antwort in list('123456789'):
                return int(antwort)

    def spielstand_datei(self, n):
        return os.path.join(self.speicherordner, 'spielstand_%d.json' % n)

    def speichern(self, w2):
        n = self.frage_slot(w2)
        stand = {feld: getattr(self, feld) for feld in self.ZUSTANDSFELDER}
        with open(self.spielstand_datei(n), 'w', encoding='utf-8') as f:
            json.dump(stand, f)
        self.sag_misc('gespeichert', n=n)
        return 'eingabe'

    def laden(self, w2):
        n = self.frage_slot(w2)
        try:
            with open(self.spielstand_datei(n), encoding='utf-8') as f:
                stand = json.load(f)
        except (OSError, ValueError):
            self.sag_misc('kein_spielstand', n=n)
            return 'eingabe'
        for feld in self.ZUSTANDSFELDER:
            setattr(self, feld, stand[feld])
        self.am_ort = {int(o): liste for o, liste in self.am_ort.items()}
        self.sag_misc('geladen', n=n)
        return self.bewegung(B_NULL)


def main():
    p = argparse.ArgumentParser(description='ADVENTURE (Colossal Cave) - Python-Fassung des Apple-II-Spiels')
    p.add_argument('--lang', '--sprache', default='de', choices=('de', 'en'),
                   help='Sprache: de (Standard) oder en (Originaltexte)')
    p.add_argument('--seed', type=int, help='Startwert des Zufallsgenerators (fuer Tests)')
    p.add_argument('--breite', type=int, help='Zeilenbreite (Standard: Terminalbreite, hoechstens 80)')
    p.add_argument('--echo', action='store_true', help='Eingaben mit ausgeben (bei umgeleiteter Eingabe)')
    a = p.parse_args()
    if a.seed is not None:
        random.seed(a.seed)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    Spiel(Sprache(a.lang), breite=a.breite, echo=a.echo).spielen()


if __name__ == '__main__':
    main()
