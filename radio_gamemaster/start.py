"""Funk-Spielleiter starten:  .venv/bin/python start.py   (oder Doppelklick auf start.command)"""
import os
import sys
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gamemaster import controller as leitung, web      # noqa: E402


def laeuft_schon():
    import socket
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(('127.0.0.1', web.PORT)) == 0


def main():
    adresse = 'http://127.0.0.1:%d/' % web.PORT
    if laeuft_schon():
        print('Der Funk-Spielleiter läuft schon – ich öffne nur das Dashboard:', adresse)
        if '--kein-browser' not in sys.argv:
            webbrowser.open(adresse)
        return
    leiter = leitung.Spielleiter()
    server = web.starte(leiter)
    adresse = 'http://127.0.0.1:%d/' % web.PORT
    print('Funk-Spielleiter läuft:', adresse, '(Beenden mit Ctrl-C)')
    if '--kein-browser' not in sys.argv:
        webbrowser.open(adresse)
    # Auch beim Schliessen des Terminal-Fensters sauber aufraeumen (Erkennungs- und Sprachdienst beenden)
    import signal

    def schluss(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, schluss)
    signal.signal(signal.SIGHUP, schluss)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        leiter.stopp()


if __name__ == '__main__':
    main()
