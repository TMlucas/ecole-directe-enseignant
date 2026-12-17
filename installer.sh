#!/usr/bin/env bash
cd "$(dirname "$0")"

pause() {
  echo
  read -r -p "Appuyez sur Entree pour fermer cette fenetre." _
}

conseil_python() {
  echo
  echo "Python 3.11 ou plus recent est introuvable, ou le module venv manque."
  if [ "$(uname -s)" = "Darwin" ]; then
    echo "1. Allez sur https://www.python.org/downloads/"
    echo "2. Telechargez Python 3.11 ou plus recent pour macOS"
    echo "3. Ouvrez le fichier .pkg et terminez l'installation"
    echo "4. Relancez installer.command"
    return
  fi
  id=""
  like=""
  if [ -f /etc/os-release ]; then
    # shellcheck disable=SC1091
    . /etc/os-release
    id="${ID:-}"
    like="${ID_LIKE:-}"
  fi
  if [ "$id" = "debian" ] || [ "$id" = "ubuntu" ] || [ "$id" = "linuxmint" ] || [ "$id" = "pop" ] || [[ "$like" == *debian* ]]; then
    echo "Dans un terminal, lancez :"
    echo "  sudo apt update"
    echo "  sudo apt install -y python3 python3-venv python3-pip"
    echo "Ubuntu 22.04 fournit seulement Python 3.10. Dans ce cas, installez Python 3.11 ou plus recent depuis https://www.python.org/downloads/"
    echo "Puis relancez : bash installer.sh"
    return
  fi
  if [ "$id" = "arch" ] || [ "$id" = "manjaro" ] || [ "$id" = "endeavouros" ] || [ "$id" = "cachyos" ] || [[ "$like" == *arch* ]]; then
    echo "Dans un terminal, lancez :"
    echo "  sudo pacman -S --needed python"
    echo "Puis relancez : bash installer.sh"
    return
  fi
  echo "Installez Python 3.11 ou plus recent, puis relancez : bash installer.sh"
}

version_ok() {
  "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)'
}

echo
echo "Installation du lien Ecole Directe"
echo

PYTHON=""
for candidat in python3.13 python3.12 python3.11 python3 python; do
  if command -v "$candidat" >/dev/null 2>&1 && version_ok "$candidat"; then
    PYTHON="$candidat"
    break
  fi
done

if [ -z "$PYTHON" ]; then
  conseil_python
  pause
  exit 1
fi

if ! "$PYTHON" -m venv .venv; then
  echo
  echo "La creation de l'environnement a echoue."
  conseil_python
  pause
  exit 1
fi

if [ ! -x .venv/bin/python ]; then
  echo "Python du projet introuvable apres la creation de l'environnement."
  pause
  exit 1
fi

.venv/bin/python -m pip install --upgrade pip
if ! .venv/bin/python -m pip install -r requirements.txt; then
  echo
  echo "L'installation a echoue. Gardez cette fenetre ouverte et envoyez-en une capture."
  pause
  exit 1
fi

.venv/bin/python scripts/preparer.py
echo
echo "Installation terminee."
pause
