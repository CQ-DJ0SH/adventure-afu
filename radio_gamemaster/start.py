"""Funk-Spielleiter starten:  .venv/bin/python start.py   (oder Doppelklick auf start.command)

Die Konsole zeigt, was gerade laeuft: beim Start eine kurze Uebersicht, danach die Meldungen
des Programms, empfangene Funksprueche und Ausgaben. Beendet wird mit Ctrl-C oder indem man
das Fenster schliesst – beides raeumt die Hilfsdienste (Erkennung, Sprachmodell) mit ab.
"""
import os
import signal
import sys
import threading
import time
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gamemaster import controller as leitung, web      # noqa: E402

BUNT = sys.stdout.isatty() and os.environ.get('TERM', 'dumb') != 'dumb' and 'NO_COLOR' not in os.environ
FARBE = {'fett': '1', 'matt': '2', 'rot': '31', 'gruen': '32', 'gelb': '33', 'blau': '34', 'cyan': '36'}
EN = {
    'Funk-Spielleiter': 'Radio Game Master',
    'Textspiele per Sprache über Funk': 'Text games by voice over radio',
    'Dashboard': 'Dashboard', 'Funknetz': 'Network', 'Rufzeichen': 'Callsign', 'Spiel': 'Game',
    'Sprache': 'Language', 'Erkennung': 'Recognition', 'Stimme': 'Voice', 'Sender': 'Transmitter',
    'Deutsch': 'German', 'Englisch': 'English',
    'noch nicht eingetragen': 'not entered yet', 'aus': 'off', 'scharf': 'armed',
    'lädt …': 'loading …', 'bereit': 'ready', 'fehlt': 'missing',
    'Beenden: Ctrl-C oder dieses Fenster schließen.': 'To quit: Ctrl-C or close this window.',
    'Meldungen': 'Messages',
    'Der Funk-Spielleiter läuft schon – ich öffne nur das Dashboard.':
        'The Radio Game Master is already running – just opening the dashboard.',
    'Beende …': 'Shutting down …', 'Erkennung und Sprachdienst beendet, Funknetz getrennt.':
        'Recognition and voice service stopped, network disconnected.',
    'Auf Wiederhören, 73!': 'Goodbye, 73!',
    'Erkennung bereit nach %.0f s.': 'Recognition ready after %.0f s.',
    'Erkennung: %s': 'Recognition: %s',
    'Ausgabe': 'Output', 'nur Dashboard': 'dashboard only', 'auf Sendung': 'on air',
    'nichts verstanden': 'nothing understood', 'Gespräch': 'conversation',
}


def f(text, *stile):
    """Text farbig, wenn das Fenster Farben kann."""
    if not BUNT or not stile:
        return text
    return '\033[%sm%s\033[0m' % (';'.join(FARBE[s] for s in stile), text)


def zeige(text=''):
    """Ausgeben, ohne zu stolpern, wenn das Fenster schon zu ist."""
    try:
        print(text, flush=True)
    except (OSError, ValueError):
        pass


def laeuft_schon():
    import socket
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(('127.0.0.1', web.PORT)) == 0


def kopf(t):
    breite = 46
    zeige()
    zeige(f('  ╭' + '─' * breite + '╮', 'cyan'))
    for zeile, stil in ((t('Funk-Spielleiter'), ('fett',)), (t('Textspiele per Sprache über Funk'), ('matt',))):
        zeige(f('  │', 'cyan') + '  ' + f(zeile, *stil) + ' ' * (breite - 2 - len(zeile)) + f('│', 'cyan'))
    zeige(f('  ╰' + '─' * breite + '╯', 'cyan'))
    zeige()


def zeile(name, wert, punkt='gruen'):
    zeige('  %s %s %s' % (f('●', punkt), f((name + ' ').ljust(14, '·'), 'matt'), wert))


def uebersicht(leiter, t, adresse):
    z = leiter.zustand()
    c = z['cfg']
    zeile(t('Dashboard'), f(adresse, 'fett', 'cyan'))
    ziel = z['ziel'] if z['ziel'] not in ('', 0) else ''
    zeile(t('Funknetz'), leiter._(leitung.NETZNAMEN[c['netz']]) + (' · %s' % ziel if ziel else ''))
    zeile(t('Rufzeichen'), c['rufzeichen'] or f(t('noch nicht eingetragen'), 'gelb'), 'gruen' if c['rufzeichen'] else 'gelb')
    zeile(t('Spiel'), z['spiele'].get(c['spiel'], c['spiel']))
    zeile(t('Sprache'), t('Englisch') if c['sprache'] == 'en' else t('Deutsch'))
    zeile(t('Stimme'), c['stimme'] or '–')
    zeile(t('Sender'), f(t('scharf'), 'rot', 'fett') if c['senden_erlaubt'] else t('aus'), 'rot' if c['senden_erlaubt'] else 'gruen')
    e = z['erkennung']
    fertig = leiter.erkennung.antwortet
    zeile(t('Erkennung'), t('bereit') if fertig else t('lädt …') if e['verfuegbar'] else f(t('fehlt'), 'rot'),
          'gruen' if fertig else 'gelb' if e['verfuegbar'] else 'rot')
    zeige()
    zeige('  ' + f(t('Beenden: Ctrl-C oder dieses Fenster schließen.'), 'matt'))
    zeige()
    zeige('  ' + f('── %s ' % t('Meldungen') + '─' * 34, 'matt'))


def mitschrift(leiter, t, ende):
    """Laufend ausgeben, was passiert: Meldungen, empfangene Funksprueche, Ausgaben."""
    gezeigt, beginn, erkennung_gemeldet = set(), time.time(), False
    uhr = lambda zeit: f(time.strftime('%H:%M:%S', time.localtime(zeit)), 'matt')
    kurz = lambda text, n=96: ' '.join(text.split())[:n] + ('…' if len(' '.join(text.split())) > n else '')
    while not ende.wait(0.4):
        try:
            if not erkennung_gemeldet:
                dienst = leiter.erkennung
                if dienst.antwortet or dienst.fehler or not dienst.verfuegbar:
                    erkennung_gemeldet = True
                    zeige('  %s  %s' % (uhr(time.time()), f(t('Erkennung bereit nach %.0f s.') % (time.time() - beginn), 'gruen')
                                        if dienst.antwortet else f(t('Erkennung: %s') % leiter._(dienst.fehler or 'fehlt'), 'rot')))
            with leiter.sperre:
                eintraege = [dict(e) for e in leiter.verlauf if e['id'] not in gezeigt]
            for e in eintraege:
                if e['art'] == 'rx' and e.get('status') == 'erkenne':
                    continue                                 # erst zeigen, wenn der Text da ist
                gezeigt.add(e['id'])
                if e['art'] == 'system':
                    zeige('  %s  %s' % (uhr(e['zeit']), e['text']))
                elif e['art'] == 'rx':
                    text = '„%s“' % kurz(e['text'], 70) if e.get('text') else f('(%s)' % t('nichts verstanden'), 'matt')
                    befehl = '  →  ' + f(e['befehl'], 'fett') if e.get('befehl') else ''
                    if e.get('status') == 'gespraech':
                        befehl = '  ' + f('(%s)' % t('Gespräch'), 'matt')
                    zeige('  %s  %s %s  %s%s' % (uhr(e['zeit']), f('◀', 'gruen'), f(str(e.get('rufzeichen', '')), 'gruen', 'fett'), text, befehl))
                elif e['art'] == 'tx':
                    wo = t('auf Sendung') if e.get('status') in ('sendet', 'gesendet') else t('nur Dashboard')
                    zeige('  %s  %s %s  %s' % (uhr(e['zeit']), f('▶', 'gelb'), f('%s (%s)' % (t('Ausgabe'), wo), 'gelb'), kurz(e['text'])))
        except Exception:                                    # die Mitschrift darf das Programm nie stoeren
            pass


def main():
    adresse = 'http://127.0.0.1:%d/' % web.PORT
    kein_browser = '--kein-browser' in sys.argv
    if BUNT:
        sys.stdout.write('\033]0;Funk-Spielleiter\007')       # Titel des Fensters
    if laeuft_schon():
        sprache = 'de'
        try:
            import json
            with open(leitung.DATEI, encoding='utf-8') as datei:
                sprache = json.load(datei).get('sprache', 'de')
        except (OSError, ValueError):
            pass
        t = (lambda s: EN.get(s, s)) if sprache == 'en' else (lambda s: s)
        kopf(t)
        zeile(t('Dashboard'), f(adresse, 'fett', 'cyan'), 'gelb')
        zeige()
        zeige('  ' + t('Der Funk-Spielleiter läuft schon – ich öffne nur das Dashboard.'))
        zeige()
        if not kein_browser:
            webbrowser.open(adresse)
        return

    leiter = leitung.Spielleiter()
    server = web.starte(leiter)
    t = (lambda s: EN.get(s, s)) if leiter.cfg['sprache'] == 'en' else (lambda s: s)
    kopf(t)
    uebersicht(leiter, t, adresse)
    ende = threading.Event()
    threading.Thread(target=mitschrift, args=(leiter, t, ende), name='mitschrift', daemon=True).start()
    if not kein_browser:
        webbrowser.open(adresse)

    # Ctrl-C, "kill" und das Schliessen des Fensters enden alle gleich: einmal aufraeumen.
    # Das Fenster schickt sein Signal oft mehrfach – ab dem ersten zaehlt keines mehr,
    # sonst wuerde das zweite das Aufraeumen mittendrin abbrechen.
    def schluss(*_):
        if not ende.is_set():
            ende.set()
            raise KeyboardInterrupt

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, schluss)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        ende.set()
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, signal.SIG_IGN)
        zeige()
        zeige('  ' + f(t('Beende …'), 'gelb'))
        leiter.stopp()
        zeige('  %s %s' % (f('✓', 'gruen'), t('Erkennung und Sprachdienst beendet, Funknetz getrennt.')))
        zeige('  ' + f(t('Auf Wiederhören, 73!'), 'fett'))
        zeige()


if __name__ == '__main__':
    main()
