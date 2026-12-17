"""Captures d'écriture assainies. Aucun corps de saisie n'est inventé."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from ed_mcp.config import ACTIONS_ECRITURE, HOTES_AUTORISES

_CLES_SECRETES = {
    "token",
    "x-token",
    "2fa-token",
    "cookie",
    "cookies",
    "gtk",
    "x-gtk",
    "motdepasse",
    "password",
    "authorization",
    "fa",
    "cn",
    "cv",
    "set-cookie",
}
_ID_ENSEIGNANT = re.compile(
    r"/(enseignants|personnels|Enseignant)/(\d+)/",
    re.IGNORECASE,
)


def assainir(valeur: object) -> object:
    if isinstance(valeur, dict):
        propre = {}
        for cle, item in valeur.items():
            cle_basse = str(cle).lower()
            if (
                cle_basse in _CLES_SECRETES
                or "token" in cle_basse
                or "cookie" in cle_basse
                or "motdepasse" in cle_basse
                or "password" in cle_basse
            ):
                continue
            propre[str(cle)] = assainir(item)
        return propre
    if isinstance(valeur, list):
        return [assainir(element) for element in valeur]
    return valeur


def url_autorisee(url: str) -> bool:
    try:
        analyse = urlparse(url)
    except ValueError:
        return False
    return analyse.scheme == "https" and (analyse.hostname or "") in HOTES_AUTORISES


def _retirer_secrets_url(url: str) -> str:
    analyse = urlparse(url)
    query = [
        (cle, valeur)
        for cle, valeur in parse_qsl(analyse.query, keep_blank_values=True)
        if cle.lower() not in _CLES_SECRETES and "token" not in cle.lower()
    ]
    chemin = _ID_ENSEIGNANT.sub(r"/\1/{teacherId}/", analyse.path)
    return urlunparse(analyse._replace(path=chemin, query=urlencode(query)))


def fusionner(base: object, modifications: object) -> object:
    if not isinstance(base, dict) or not isinstance(modifications, dict):
        return modifications
    resultat = dict(base)
    for cle, valeur in modifications.items():
        if isinstance(resultat.get(cle), dict) and isinstance(valeur, dict):
            resultat[cle] = fusionner(resultat[cle], valeur)
        else:
            resultat[cle] = valeur
    return resultat


def preparer_fixture(url: str, corps: object) -> dict:
    if not url_autorisee(url):
        raise ValueError("L'URL doit rester sur api.ecoledirecte.com ou apip.ecoledirecte.com.")
    corps_propre = assainir(corps)
    if not isinstance(corps_propre, dict):
        raise ValueError("Le corps capturé doit être un objet JSON.")
    return {"url": _retirer_secrets_url(url), "corps": corps_propre}


def chemin_fixture(repertoire: Path, action: str) -> Path:
    if action not in ACTIONS_ECRITURE:
        raise ValueError(f"Action inconnue : {action}.")
    return repertoire / "fixtures" / f"{action}.json"


def enregistrer_fixture(repertoire: Path, action: str, url: str, corps: object) -> Path:
    fixture = preparer_fixture(url, corps)
    destination = chemin_fixture(repertoire, action)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporaire = destination.with_suffix(".json.tmp")
    temporaire.write_text(json.dumps(fixture, ensure_ascii=False, indent=2), encoding="utf-8")
    temporaire.replace(destination)
    return destination


def charger_fixture(repertoire: Path, action: str) -> dict | None:
    chemin = chemin_fixture(repertoire, action)
    if not chemin.exists():
        return None
    contenu = json.loads(chemin.read_text(encoding="utf-8"))
    if not isinstance(contenu, dict) or not isinstance(contenu.get("corps"), dict):
        raise ValueError(f"Fixture illisible : {chemin}.")
    if not isinstance(contenu.get("url"), str) or not url_autorisee(contenu["url"]):
        raise ValueError(f"Fixture refusée : {chemin}.")
    return contenu


def appliquer_teacher_id(url: str, teacher_id: int) -> str:
    return url.replace("{teacherId}", str(teacher_id))


def _apercu(valeur: object, profondeur: int = 0) -> object:
    if isinstance(valeur, dict):
        if profondeur >= 2:
            return {"cles": sorted(str(cle) for cle in valeur)}
        return {str(cle): _apercu(item, profondeur + 1) for cle, item in list(valeur.items())[:12]}
    if isinstance(valeur, list):
        return {"liste": len(valeur)}
    if isinstance(valeur, str):
        return valeur if len(valeur) <= 80 else valeur[:77] + "..."
    return valeur


def resumer_corps(corps: dict) -> dict:
    return {
        "cles": sorted(str(cle) for cle in corps),
        "apercu": _apercu(corps),
    }
