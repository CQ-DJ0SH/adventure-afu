#!/bin/zsh
# Funk-Spielleiter starten (Doppelklick im Finder). Beenden: Ctrl-C oder das Fenster schliessen.
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  if [[ "$(defaults read -g AppleLocale 2>/dev/null)" == de* ]]; then
    print "\n  Der Funk-Spielleiter ist noch nicht eingerichtet.\n  Bitte zuerst im Ordner darüber ausführen:  zsh install.command\n"
  else
    print "\n  The Radio Game Master is not set up yet.\n  Please run this first in the folder above:  zsh install.command\n"
  fi
  exit 1
fi
exec .venv/bin/python start.py "$@"
