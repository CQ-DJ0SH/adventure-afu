"""Kleiner Webserver fuers Dashboard – nur auf diesem Mac erreichbar (127.0.0.1)."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

PORT = 8621
SEITE = os.path.join(os.path.dirname(__file__), 'web', 'index.html')


def starte(leiter, port=PORT):
    erlaubt = {'127.0.0.1:%d' % port, 'localhost:%d' % port}
    fenster = []                 # offene Dashboards; nur das zuletzt geoeffnete spielt den Mithoerton

    class Anfrage(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *a):
            pass

        def _antwort(self, code, inhalt=b'', typ='application/json'):
            self.send_response(code)
            self.send_header('Content-Type', typ)
            self.send_header('Content-Length', str(len(inhalt)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(inhalt)

        def _eigene_seite(self):
            # Fremde Webseiten duerfen den Spielleiter nicht fernsteuern
            if self.headers.get('Host') not in erlaubt:
                return False
            herkunft = self.headers.get('Origin')
            return herkunft is None or herkunft.split('://')[-1] in erlaubt

        def do_GET(self):
            if not self._eigene_seite():
                return self._antwort(403)
            pfad = self.path.split('?')[0]
            if pfad == '/':
                with open(SEITE, 'rb') as f:
                    return self._antwort(200, f.read(), 'text/html; charset=utf-8')
            if pfad == '/api/zustand':
                return self._antwort(200, json.dumps(leiter.zustand()).encode())
            if pfad == '/api/ereignisse':
                return self._ereignisse()
            if pfad == '/api/live':
                return self._live()
            if pfad.startswith('/api/clip/'):
                clip = leiter.clips.get(pfad.rsplit('/', 1)[1])
                return self._antwort(200, clip, 'audio/wav') if clip else self._antwort(404)
            self._antwort(404)

        def _live(self):
            """Der gerade laufende Empfang als roher Tonstrom (int16, 8 kHz), bis der Durchgang endet."""
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Connection', 'close')
            self.end_headers()
            self.close_connection = True
            try:
                for stueck in leiter.live_empfang():
                    self.wfile.write(stueck)
                    self.wfile.flush()
            except OSError:
                pass

        def _ereignisse(self):
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Connection', 'close')
            self.end_headers()
            gesehen = -1
            ich = object()
            fenster.append(ich)
            leiter._neu()
            try:
                while True:
                    with leiter.geaendert:
                        if leiter.version == gesehen:
                            leiter.geaendert.wait(timeout=10)
                    if leiter.version == gesehen:
                        self.wfile.write(b': ping\n\n')
                    else:
                        gesehen = leiter.version
                        zustand = dict(leiter.zustand(), ton=fenster[-1] is ich, fenster=len(fenster))
                        self.wfile.write(b'data: ' + json.dumps(zustand).encode() + b'\n\n')
                    self.wfile.flush()
            except OSError:
                pass
            finally:
                fenster.remove(ich)
                leiter._neu()

        def do_POST(self):
            if not self._eigene_seite():
                return self._antwort(403)
            roh = self.rfile.read(int(self.headers.get('Content-Length') or 0))
            aktion = self.path.rsplit('/', 1)[1]
            try:
                if aktion == 'mikro':                      # rohes int16, 8 kHz
                    leiter.lokaler_funkspruch(np.frombuffer(roh, dtype=np.int16))
                else:
                    d = json.loads(roh or b'{}')
                    self._aktion(aktion, d)
            except Exception as fehler:
                leiter.hinweis(leiter._('Fehler (%s): %s') % (aktion, fehler))
                return self._antwort(500, json.dumps({'fehler': str(fehler)}).encode())
            self._antwort(200, b'{}')

        def _aktion(self, aktion, d):
            if aktion == 'einstellungen':
                leiter.setze(d)
            elif aktion == 'passwort':
                leiter.speichere_passwort(d['passwort'])
            elif aktion == 'verbinden':
                leiter.verbinde()
            elif aktion == 'trennen':
                leiter.trenne()
            elif aktion == 'spielstart':
                im_hintergrund(leiter.starte_spiel, d.get('spiel'))
            elif aktion == 'pause':
                leiter.setze_pause(d['an'])
            elif aktion == 'spielende':
                leiter.beende_spiel()
            elif aktion == 'befehl':
                im_hintergrund(leiter.spiele_befehl, d['text'], d.get('von', ''))
            elif aktion == 'entscheiden':
                im_hintergrund(leiter.entscheide, d['id'], d.get('befehl'))
            elif aktion == 'stand_speichern':
                leiter.speichere_stand(d['name'].strip())
            elif aktion == 'stand_laden':
                im_hintergrund(leiter.lade_stand, d['name'])
            elif aktion == 'stand_loeschen':
                leiter.loesche_stand(d['name'])
            elif aktion == 'vorschlaege':
                leiter.sage_vorschlaege()
            elif aktion == 'ansage':
                leiter.sage(d['text'])
            elif aktion == 'verwerfen':
                leiter.verwirf_sendung(d.get('id'))
            elif aktion == 'anhalten':
                leiter.halte_an(d['an'])
            elif aktion == 'sprechprobe':
                im_hintergrund(leiter.sprechprobe, d['text'])
            else:
                raise ValueError('unbekannte Aktion')

    def im_hintergrund(funktion, *argumente):
        def lauf():
            try:
                funktion(*argumente)
            except Exception as fehler:
                leiter.hinweis(leiter._('Fehler: %s') % fehler)
        threading.Thread(target=lauf, daemon=True).start()

    server = ThreadingHTTPServer(('127.0.0.1', port), Anfrage)
    server.daemon_threads = True
    return server
