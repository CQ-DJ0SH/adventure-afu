"""Austauschbare Spiellogik.

Ein Spiel ist eine Python-Datei in diesem Ordner mit

    NAME = 'Anzeigename'
    def erzeuge(ordner) -> Spiel      # ordner: Verzeichnis fuer Spielstaende

Der Spielleiter kennt nur die Klasse ``Spiel`` unten. Wer ein anderes Spiel
anschliessen will, kopiert ``zahlenraten.py`` und fuellt die Methoden.
"""
import importlib
import pkgutil


class Spiel:
    """Schnittstelle zwischen Spielleiter und Spiellogik (reiner Text)."""

    #: True, sobald das Spiel zu Ende ist (danach nur noch Neustart)
    beendet = False

    def start(self):
        """Beginnt das Spiel und liefert den Eroeffnungstext."""
        raise NotImplementedError

    def eingabe(self, text, spieler=''):
        """Verarbeitet einen Befehl und liefert die Antwort als Text.

        ``spieler`` ist das Rufzeichen des Absenders (darf ignoriert werden).
        """
        raise NotImplementedError

    def sichere(self):
        """Spielstand als JSON-taugliche Daten (None = gerade nicht moeglich / nicht unterstuetzt)."""
        return None

    def lade_stand(self, stand):
        """Setzt ein frisch erzeugtes Spiel auf einen Stand aus ``sichere()``; liefert den Text dazu."""
        raise NotImplementedError

    def vorschlaege(self):
        """Sinnvolle naechste Befehle in der aktuellen Lage, wichtigste zuerst.

        Der Spielleiter zeigt sie im Dashboard an und kann sie den Mitspielern
        ansagen. Leere Liste = das Spiel bietet keine Vorschlaege.
        """
        return []

    def loesung(self):
        """Der naechste *richtige* Zug laut Loesungsplan ('' = das Spiel kennt keinen).

        Nur fuer den Spielleiter gedacht; angesagt wird er nicht von selbst.
        """
        return ''

    def loesungsetappe(self):
        """Kurze Beschreibung, woran der Loesungsplan gerade arbeitet."""
        return ''

    def vokabular(self):
        """Woerter, die das Spiel versteht (klein geschrieben).

        Damit filtert der Spielleiter den erkannten Funkspruch auf den
        eigentlichen Befehl. Leere Menge = ganzen Satz durchreichen.
        """
        return set()

    def schlusswoerter(self):
        """Woerter, die nur zusammen mit anderen als Befehl zaehlen (an, aus ...)."""
        return set()

    def einzelwoerter(self):
        """Woerter, die nur fuer sich allein als Befehl zaehlen (ja, nein)."""
        return set()

    def fuellwoerter(self):
        """Woerter, die das Spiel ohnehin ueberliest (werden nie als Befehl gedeutet)."""
        return set()

    def wortart(self, wort):
        """Optional: Art eines Vokabelworts (z. B. 'verb'). Von zwei gleichartigen
        Woertern direkt hintereinander zaehlt nur das letzte (Selbstkorrektur)."""
        return None

    def aliase(self):
        """Typische Hoerfehler der Spracherkennung -> richtiges Wort."""
        return {}

    def erkennungshinweis(self):
        """Kurzer Beispieltext, der der Spracherkennung den Wortschatz nahelegt."""
        return ''

    def normalisiere(self, wort):
        return wort.lower()

    def stopp(self):
        """Raeumt auf (z. B. Hintergrund-Thread beenden)."""


def liste():
    """Alle Spiele in diesem Ordner: {modulname: Anzeigename}."""
    spiele = {}
    for info in pkgutil.iter_modules(__path__):
        try:
            modul = importlib.import_module(__name__ + '.' + info.name)
        except Exception as fehler:                       # kaputtes Plugin nicht fatal
            spiele[info.name] = '%s (Fehler: %s)' % (info.name, fehler)
            continue
        if hasattr(modul, 'erzeuge'):
            spiele[info.name] = getattr(modul, 'NAME', info.name)
    return spiele


def lade(name, ordner):
    modul = importlib.import_module(__name__ + '.' + name)
    return modul.erzeuge(ordner)
