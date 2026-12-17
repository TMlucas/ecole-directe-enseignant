"""Écritures : récapitulatif, puis envoi seulement si confirmer est vrai."""

from __future__ import annotations

import json
from urllib.parse import urlparse

from ed_mcp.captures import (
    appliquer_teacher_id,
    assainir,
    charger_fixture,
    chemin_fixture,
    enregistrer_fixture,
    fusionner,
    resumer_corps,
)
from ed_mcp.client_erreur import EdErreur

CHAMPS = {
    "saisir_notes": ("classe", "periode", "matiere"),
    "saisir_appreciations": ("classe", "periode", "matiere"),
    "envoyer_message": ("destinataires", "objet"),
}


def importer_capture(client, action: str, url: str, corps_json: str) -> dict:
    if action in {"saisir_notes", "saisir_appreciations"}:
        return {
            "ok": False,
            "erreur": "La saisie des notes et des appréciations est native. importer_capture sert à envoyer_message.",
        }
    try:
        corps = json.loads(corps_json)
    except json.JSONDecodeError:
        return {"ok": False, "erreur": "Le corps capturé n'est pas du JSON."}
    try:
        chemin = enregistrer_fixture(client.repertoire, action, url, corps)
    except ValueError as exc:
        return {"ok": False, "erreur": str(exc)}
    fixture = charger_fixture(client.repertoire, action)
    return {
        "ok": True,
        "fichier": str(chemin),
        "cles": sorted(fixture["corps"]) if fixture else [],
    }


def executer_ecriture(client, action: str, modifications_json: str, confirmer: bool, contexte: dict) -> dict:
    try:
        fixture = charger_fixture(client.repertoire, action)
    except ValueError as exc:
        return {"ok": False, "enregistrement": False, "erreur": str(exc)}
    if fixture is None:
        return {
            "ok": False,
            "enregistrement": False,
            "erreur": (
                "Capture absente. Dans le navigateur, enregistrez la requête du bouton "
                "Enregistrer, retirez les jetons, puis appelez importer_capture. "
                f"Fichier attendu : {chemin_fixture(client.repertoire, action)}"
            ),
        }
    if modifications_json.strip():
        try:
            modifications = json.loads(modifications_json)
        except json.JSONDecodeError:
            return {"ok": False, "enregistrement": False, "erreur": "modifications n'est pas du JSON."}
    else:
        modifications = {}
    if not isinstance(modifications, dict):
        return {"ok": False, "enregistrement": False, "erreur": "modifications doit être un objet JSON."}
    modifications = assainir(modifications)
    if not isinstance(modifications, dict):
        modifications = {}
    if confirmer and not modifications:
        return {
            "ok": False,
            "enregistrement": False,
            "erreur": "Précisez les modifications à fusionner dans la capture avant d'enregistrer.",
        }
    champs = CHAMPS[action]
    manquants = [champ for champ in champs if not str(contexte.get(champ) or "").strip()]
    if confirmer and manquants:
        return {
            "ok": False,
            "enregistrement": False,
            "erreur": "Récapitulatif incomplet : " + ", ".join(manquants) + ".",
        }
    teacher_id = (client.compte or {}).get("id")
    if confirmer and not teacher_id:
        etat = client.assurer()
        if not etat.get("connecte"):
            etat["enregistrement"] = False
            return etat
        teacher_id = client.compte["id"]
    url = appliquer_teacher_id(fixture["url"], int(teacher_id)) if teacher_id else fixture["url"]
    corps = fusionner(fixture["corps"], modifications)
    analyse = urlparse(url)
    recapitulatif = {
        "action": action,
        **{champ: contexte.get(champ, "") for champ in champs},
        "hote": analyse.netloc,
        "chemin": analyse.path,
        **resumer_corps(corps if isinstance(corps, dict) else {}),
    }
    if not confirmer:
        return {
            "ok": True,
            "enregistrement": False,
            "message": "Aucune écriture envoyée. Relancez avec confirmer=true pour enregistrer.",
            "recapitulatif": recapitulatif,
        }
    try:
        resultat = client.poster_ecriture(url, corps)
    except EdErreur as exc:
        return {"ok": False, "enregistrement": False, "erreur": str(exc), "recapitulatif": recapitulatif}
    resultat["recapitulatif"] = recapitulatif
    return resultat
