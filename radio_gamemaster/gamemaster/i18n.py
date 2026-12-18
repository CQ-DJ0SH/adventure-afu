"""Zweisprachigkeit des Spielleiters: Deutsch ist die Quellsprache, Englisch die Uebersetzung.

Im Code stehen die deutschen Texte; ``uebersetze('en', text)`` liefert die englische Fassung
(unbekannte Texte bleiben, wie sie sind). Dazu das Funkalphabet und die Rufzeichennennung.
"""
import re

SPRACHEN = {'de': 'Deutsch', 'en': 'English'}

EN = {
    'Sprachmodell wird geladen …':
        'Loading the voice model …',
    'Sprachmodell bereit.':
        'Voice model ready.',
    'Sprachmodell: ':
        'Voice model: ',
    'Bitte zuerst DMR-ID und Rufzeichen eintragen.':
        'Please enter DMR ID and callsign first.',
    'Kein Hotspot-Passwort gespeichert.':
        'No hotspot password stored.',
    '(Spielstart)':
        '(game start)',
    'Name nur aus Buchstaben, Ziffern, Leerzeichen, Punkt und Bindestrich':
        'Name may only contain letters, digits, spaces, dots and hyphens',
    'Speichern geht gerade nicht (kein Spiel, Spielende oder offene Rückfrage).':
        'Cannot save right now (no game, game over or a question pending).',
    'Spielstand „%s“ gespeichert.':
        'Saved game “%s” stored.',
    '(Spielstand „%s“ geladen)':
        '(saved game “%s” loaded)',
    'Vorschlag: %s.':
        'Suggestion: %s.',
    'Vorschläge: %s oder %s.':
        'Suggestions: %s or %s.',
    'Das Spiel bietet gerade keine Vorschläge.':
        'The game has no suggestions right now.',
    'Spielpause.':
        'Game paused.',
    'Spielpause. Bis es weitergeht, werden Funksprüche nicht als Spielzüge gewertet.':
        'Game paused. Until we continue, transmissions are not counted as moves.',
    'Spielpause beendet.':
        'Game resumed.',
    'Die Spielpause ist vorbei, es geht weiter.\n':
        'The pause is over, we continue.\n',
    'Das habe ich nicht verstanden.':
        'I did not understand that.',
    'das habe ich nicht verstanden.':
        'I did not understand that.',
    'Spiel beendet.':
        'Game ended.',
    'Kein laufendes Spiel – Befehl „%s“ verworfen.':
        'No game running – command “%s” discarded.',
    'Automatische Sicherung fehlgeschlagen: %s':
        'Automatic save failed: %s',
    'Das Spiel ist zu Ende.':
        'The game is over.',
    'Sagt neues Spiel, um noch einmal zu spielen.':
        'Say new game to play again.',
    'neues Spiel':
        'new game',
    'Neues Spiel.':
        'New game.',
    'Sendefehler: %s':
        'Transmit error: %s',
    'Talkgroup %d ist für den Hotspot fest eingetragen – Empfang ist möglich.':
        'Talkgroup %d is a static talkgroup of the hotspot – reception is possible.',
    'Verbindung: ':
        'Connection: ',
    'Am Master angemeldet als %s.':
        'Logged in to the master as %s.',
    'Fehler bei der Auswertung: %s':
        'Error while evaluating: %s',
    'Achtung: Talkgroup %d ist für den Hotspot %d bei BrandMeister nicht eingetragen. Bis dahin kommt aus der Gruppe nichts an. Im BrandMeister-Dashboard unter „Meine Hotspots“ → %d → „Static Talkgroups“ die %d hinzufügen.':
        'Note: talkgroup %d is not registered for hotspot %d at BrandMeister. Until then nothing from the group will arrive. In the BrandMeister dashboard go to “My hotspots” → %d → “Static Talkgroups” and add %d.',
    'Fehler (%s): %s':
        'Error (%s): %s',
    'Fehler: %s':
        'Error: %s',
    'Die Spielsprache wechselt mit dem nächsten Spielstart.':
        'The game language changes with the next game start.',
    'Sprache: Deutsch.':
        'Language: English.',
    'Dieses Spiel gibt es nur auf Deutsch.':
        'This game is available in German only.',
    'Umgebung .venv-tts fehlt':
        'environment .venv-tts is missing',
    'Sprachdienst ist abgestürzt':
        'voice service has crashed',
    'Sprachmodell lädt noch':
        'voice model still loading',
    'whisper-server oder Modell fehlt':
        'whisper-server or model missing',
    'whisper-server ist abgestürzt':
        'whisper-server has crashed',
    'whisper-server antwortet nicht':
        'whisper-server does not answer',
    'Master antwortet nicht mehr':
        'Master no longer answers',
    'Master hat die Verbindung abgewiesen (MSTNAK)':
        'Master rejected the connection (MSTNAK)',
    'Master hat die Verbindung geschlossen':
        'Master closed the connection',
    'Funknetz: %s. Der Sender ist aus.':
        'Radio network: %s. The transmitter is off.',
    'BrandMeister (DMR)':
        'BrandMeister (DMR)',
    'SvxReflector (SvxLink/EchoLink)':
        'SvxReflector (SvxLink/EchoLink)',
    'FM-Funknetz (SvxReflector)':
        'FM-Funknetz (SvxReflector)',
    'Opus-Bibliothek fehlt (brew install opus)':
        'Opus library missing (brew install opus)',
    'Bitte zuerst Reflector, Rufzeichen und Sprechgruppe eintragen.':
        'Please enter reflector, callsign and talk group first.',
    'Kein Reflector-Schlüssel gespeichert.':
        'No reflector key stored.',
    'Am Reflector angemeldet als %s, Sprechgruppe %d.':
        'Logged in to the reflector as %s, talk group %d.',
    'Reflector antwortet nicht mehr':
        'Reflector no longer answers',
    'Reflector hat die Verbindung geschlossen':
        'Reflector closed the connection',
    'Unerwartete Antwort vom Reflector':
        'Unexpected answer from the reflector',
    'Der Reflector spricht nur ein älteres Protokoll':
        'The reflector only speaks an older protocol',
    'Der Reflector bietet kein Opus an':
        'The reflector does not offer Opus',
    'EchoLink (direkt)':
        'EchoLink (direct)',
    'Funkgerät (tmv71-remote)':
        'Radio (tmv71-remote)',
    'WebRTC-Bibliothek fehlt (zsh install.command)':
        'WebRTC library missing (zsh install.command)',
    'Bitte zuerst Rufzeichen und die Adresse der Fernsteuerung eintragen.':
        'Please enter callsign and the address of the remote control first.',
    'Mit dem Funkgerät verbunden, Sendefrequenz %s.':
        'Connected to the radio, transmit frequency %s.',
    'In der Fernsteuerung ist der Ton ausgeschaltet':
        'Audio is switched off in the remote control',
    'Die Tonverbindung zur Fernsteuerung kommt nicht zustande':
        'The audio connection to the remote control cannot be established',
    'Die Tonverbindung zur Fernsteuerung ist abgerissen':
        'The audio connection to the remote control was lost',
    'Die Fernsteuerung hat das Funkgerät verloren':
        'The remote control has lost the radio',
    'Vom Funkgerät kommt dauernd Ton: Die Rauschsperre ist offen oder die Ansprechschwelle zu niedrig.':
        'There is continuous audio from the radio: the squelch is open or the trigger level is too low.',
    'GSM-Bibliothek fehlt (brew install libgsm)':
        'GSM library missing (brew install libgsm)',
    'Bitte zuerst Rufzeichen und Gegenstelle eintragen.':
        'Please enter callsign and remote station first.',
    'Kein EchoLink-Passwort gespeichert.':
        'No EchoLink password stored.',
    'Über EchoLink mit %s verbunden.':
        'Connected to %s via EchoLink.',
    'Anmeldung am EchoLink-Verzeichnis abgelehnt – Rufzeichen oder Passwort prüfen':
        'Login to the EchoLink directory rejected – check callsign or password',
    'Das EchoLink-Verzeichnis liefert keine Stationsliste – Rufzeichen oder Passwort prüfen':
        'The EchoLink directory returns no station list – check callsign or password',
    'Der EchoLink-Proxy ist besetzt oder hat die Verbindung geschlossen':
        'The EchoLink proxy is busy or closed the connection',
    'Der EchoLink-Proxy hat die Verbindung geschlossen':
        'The EchoLink proxy closed the connection',
    'Der EchoLink-Proxy lehnt das Proxy-Passwort ab':
        'The EchoLink proxy rejects the proxy password',
    'Der EchoLink-Proxy verweigert den Zugang':
        'The EchoLink proxy denies access',
    'Der EchoLink-Proxy meldet einen Fehler':
        'The EchoLink proxy reports an error',
    'anderer Sprach-Codec als GSM':
        'different voice codec than GSM',
    'Sendung abgebrochen: %s.':
        'Transmission aborted: %s.',
    'von Hand gestoppt':
        'stopped by hand',
    'die Verbindung war nicht mehr da':
        'the connection was gone',
    'Einzelruf, kein Gruppenruf':
        'private call, not a group call',
    'kam während der eigenen Sendung':
        'arrived during our own transmission',
}

SCHRITTE_EN = {'Anmeldung': 'Login', 'Passwort': 'Password', 'Stationsdaten': 'Station data',
               'Schlüssel': 'Key', 'Serverdaten': 'Server data'}

# Meldungen mit eingesetzten Werten
MUSTER_EN = [
    (re.compile('Die Fernsteuerung erreicht das Funkgerät nicht \\((.*)\\)'),
     lambda m: 'The remote control cannot reach the radio (%s)' % m.group(1).replace('ausgeschaltet?', 'switched off?')),
    (re.compile('Der Zustandskanal der Fernsteuerung ist abgerissen(.*)'), 'The status channel of the remote control was lost\\1'),
    (re.compile('Achtung: Sendetaste ließ sich nicht lösen: (.*)'), 'Warning: could not release the PTT: \\1'),
    (re.compile('Sendetaste ließ sich nicht lösen: (.*)'), 'Could not release the PTT: \\1'),
    (re.compile('Sprachdienst: (.*)'), 'Voice service: \\1'),
    (re.compile('Erkennung fehlgeschlagen: (.*)'), 'Recognition failed: \\1'),
    (re.compile('Interner Fehler im Empfang: (.*)'), 'Internal error in reception: \\1'),
    (re.compile('Keine Antwort vom Master \\((.*)\\)'), 'No answer from the master (\\1)'),
    (re.compile('(.*) abgelehnt – DMR-ID oder Hotspot-Passwort prüfen'), '\\1 rejected – check DMR ID or hotspot password'),
    (re.compile('(.*) abgelehnt – der Master lehnt die Angaben ab'), '\\1 rejected – the master refuses the data'),
    (re.compile('Keine Antwort vom Reflector \\((.*)\\)'), 'No answer from the reflector (\\1)'),
    (re.compile('Reflector hat die Verbindung geschlossen \\((.*)\\)'), 'Reflector closed the connection (\\1)'),
    (re.compile('(.*) abgelehnt – Rufzeichen oder Schlüssel prüfen \\(oder das Rufzeichen ist dort schon angemeldet\\)'),
     '\\1 rejected – check callsign or key (or the callsign is already logged in there)'),
    (re.compile('(.*) abgelehnt – der Reflector meldet: (.*)'), '\\1 rejected – the reflector says: \\2'),
    (re.compile('Der Reflector meldet: (.*)'), 'The reflector says: \\1'),
    (re.compile('Netzwerk: (.*)'), 'Network: \\1'),
    (re.compile('Die UDP-Ports (\\d+)/(\\d+) sind belegt – läuft EchoLink schon auf diesem Mac\\?'),
     'UDP ports \\1/\\2 are in use – is EchoLink already running on this Mac?'),
    (re.compile('EchoLink-Proxy nicht erreichbar: (.*)'), 'EchoLink proxy not reachable: \\1'),
    (re.compile('(.*) ist im EchoLink-Verzeichnis gerade nicht angemeldet'), '\\1 is not logged in to the EchoLink directory right now'),
    (re.compile('(.*) antwortet nicht\\. Der Router muss die UDP-Ports 5198 und 5199 durchlassen – sonst einen EchoLink-Proxy eintragen\\.( Das eigene Rufzeichen steht nicht in der Stationsliste – Rufzeichen und Passwort prüfen\\.)?'),
     lambda m: '%s does not answer. The router must let UDP ports 5198 and 5199 through – otherwise enter an EchoLink proxy.%s'
     % (m.group(1), ' Our own callsign is not in the station list – check callsign and password.' if m.group(2) else '')),
    (re.compile('(.*) nimmt die Verbindung nicht an \\(besetzt oder gesperrt\\)'), '\\1 does not accept the connection (busy or blocked)'),
    (re.compile('(.*) antwortet über den Proxy nicht\\.( Das eigene Rufzeichen steht nicht in der Stationsliste – Rufzeichen und Passwort prüfen\\.)?'),
     lambda m: '%s does not answer through the proxy.%s'
     % (m.group(1), ' Our own callsign is not in the station list – check callsign and password.' if m.group(2) else '')),
    (re.compile('(.*) antwortet nicht mehr'), '\\1 no longer answers'),
    (re.compile('(.*) hat die Verbindung beendet'), '\\1 ended the connection'),
    (re.compile('Unerwartete Antwort bei (.*)'), 'Unexpected answer at \\1'),
    (re.compile('andere Talkgroup als die eingestellte (\\d+)'), 'different talkgroup than the configured \\1'),
]


def uebersetze(sprache, text):
    if sprache != 'en' or not text:
        return text
    if text in EN:
        return EN[text]
    for muster, ersatz in MUSTER_EN:
        if muster.fullmatch(text):
            text = muster.sub(ersatz, text)
            for de, en in SCHRITTE_EN.items():       # Schritte der Anmeldung am Master
                text = text.replace(de, en)
            return text
    return text


# ---- Funkalphabet und Rufzeichennennung ----------------------------------------------------
_ZEICHEN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/'
BUCHSTABIERTAFEL = {
    'de': dict(zip(_ZEICHEN, (
        'Alfa Bravo Charlie Delta Echo Foxtrott Golf Hotel India Juliett Kilo Lima Mike November Oscar '
        'Papa Quebec Romeo Sierra Tango Uniform Victor Whiskey X-Ray Yankee Zulu '
        'Null Eins Zwei Drei Vier Fünf Sechs Sieben Acht Neun Strich').split())),
    'en': dict(zip(_ZEICHEN, (
        'Alfa Bravo Charlie Delta Echo Foxtrot Golf Hotel India Juliett Kilo Lima Mike November Oscar '
        'Papa Quebec Romeo Sierra Tango Uniform Victor Whiskey X-ray Yankee Zulu '
        'Zero One Two Three Four Five Six Seven Eight Nine Stroke').split())),
}
KENNUNG = {'de': 'Hier ist %s mit dem Funk-Abenteuer.', 'en': 'This is %s with the radio adventure.'}
SCHLUSSWORT = {'de': 'Bitte kommen.', 'en': 'Over.'}


def tafel(sprache):
    return BUCHSTABIERTAFEL.get(sprache, BUCHSTABIERTAFEL['de'])


def kennung_aus(rufzeichen, sprache='de'):
    """'DK1FO' -> 'Hier ist Delta Kilo Eins Foxtrott Oscar mit dem Funk-Abenteuer.'"""
    t = tafel(sprache)
    woerter = [t[z] for z in rufzeichen.upper() if z in t]
    return KENNUNG.get(sprache, KENNUNG['de']) % ' '.join(woerter) if woerter else ''


RUFZEICHEN = re.compile(r'(?<![A-Za-z0-9ÄÖÜäöüß])([A-Z]{1,2}[0-9][A-Z]{1,4}|[0-9][A-Z][0-9][A-Z]{1,4})'
                        r'(/[A-Z0-9]{1,2})?(?![A-Za-z0-9ÄÖÜäöüß])')


def aussprache(text, sprache='de'):
    """Rufzeichen im Text durch das Funkalphabet ersetzen: 'DK1FO, 50 ist zu klein' ->
    'Delta Kilo Eins Foxtrott Oscar, 50 ist zu klein'. Sonst liest die Stimme sie als Wort."""
    t = tafel(sprache)
    text = RUFZEICHEN.sub(lambda m: ' '.join(t[z] for z in m.group(0)), text)
    if sprache == 'en':
        # Die geklonten Stimmen lesen Ziffern sonst deutsch ("null of 100"): Zahlen als englische Woerter
        text = re.sub(r'(?<![\w.,])\d{1,6}(?![\w]|[.,]\d)', lambda m: zahlwort_en(int(m.group(0))), text)
    return text


_EINER_EN = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen '
             'sixteen seventeen eighteen nineteen').split()
_ZEHNER_EN = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()


def zahlwort_en(n):
    """350 -> 'three hundred and fifty' (0 bis 999 999)."""
    if n < 20:
        return _EINER_EN[n]
    if n < 100:
        return _ZEHNER_EN[n // 10 - 2] + ('-' + _EINER_EN[n % 10] if n % 10 else '')
    if n < 1000:
        return _EINER_EN[n // 100] + ' hundred' + (' and ' + zahlwort_en(n % 100) if n % 100 else '')
    return zahlwort_en(n // 1000) + ' thousand' + ((' and ' if n % 1000 < 100 else ' ') + zahlwort_en(n % 1000) if n % 1000 else '')
