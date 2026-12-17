"""Chemins locaux et hôtes de l'API privée utilisée par le site."""

from __future__ import annotations

import os
from pathlib import Path

HOTE_API = "https://api.ecoledirecte.com"
HOTE_PROF = "https://apip.ecoledirecte.com"
VERSION_DEFAUT = "4.101.4"
HOTES_AUTORISES = frozenset({"api.ecoledirecte.com", "apip.ecoledirecte.com"})
ACTIONS_ECRITURE = frozenset({"saisir_notes", "saisir_appreciations", "envoyer_message"})


def version_api() -> str:
    valeur = os.environ.get("ED_APP_VERSION", VERSION_DEFAUT).strip()
    return valeur or VERSION_DEFAUT


def repertoire_donnees() -> Path:
    brut = os.environ.get("ED_REPERTOIRE")
    if brut:
        return Path(brut)
    return Path.home() / ".ecoledirecte-enseignant"
