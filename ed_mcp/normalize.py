"""Mise en forme des lectures, sans photo ni jeton."""

from __future__ import annotations

import base64
import re

_BASE64 = re.compile(r"^[A-Za-z0-9+/]+={0,2}$")


def decoder_base64(valeur: object) -> str | None:
    if not isinstance(valeur, str):
        return None
    texte = valeur.strip()
    if len(texte) < 8 or len(texte) % 4 != 0 or not _BASE64.match(texte):
        return None
    try:
        decode = base64.b64decode(texte, validate=True).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return None
    if not decode or "\x00" in decode:
        return None
    return decode


def _texte(valeur: object) -> str:
    if not isinstance(valeur, str):
        return ""
    return valeur.strip()


def normaliser_cours(data: object) -> list[dict]:
    lignes = data if isinstance(data, list) else []
    cours = []
    for ligne in lignes:
        if not isinstance(ligne, dict):
            continue
        cours.append(
            {
                "debut": ligne.get("start_date") or "",
                "fin": ligne.get("end_date") or "",
                "matiere": ligne.get("text") or ligne.get("matiere") or "",
                "code_matiere": ligne.get("codeMatiere") or "",
                "classe": ligne.get("classe") or "",
                "classe_id": ligne.get("classeId") or 0,
                "groupe": ligne.get("groupe") or "",
                "groupe_id": ligne.get("groupeId") or 0,
                "salle": ligne.get("salle") or "",
                "annule": bool(ligne.get("isAnnule") or ligne.get("annule")),
            }
        )
    return cours


def _periode(entree: dict) -> dict | None:
    code = entree.get("codePeriode") or entree.get("code") or entree.get("idPeriode")
    if not isinstance(code, str) or not code.strip():
        return None
    return {
        "code": code.strip(),
        "libelle": _texte(entree.get("periode") or entree.get("libelle")),
        "debut": _texte(entree.get("dateDebut")),
        "fin": _texte(entree.get("dateFin")),
    }


def _matiere(entree: dict) -> dict | None:
    code = entree.get("codeMatiere") or entree.get("code")
    if not isinstance(code, str) or not code.strip():
        return None
    if "periodes" in entree or "matieres" in entree:
        return None
    return {
        "code": code.strip(),
        "libelle": _texte(entree.get("libelle") or entree.get("libelleMatiere")),
    }


def _est_classe(entree: dict) -> bool:
    if not isinstance(entree.get("id"), int):
        return False
    if "prenom" in entree or "nom" in entree:
        return False
    return isinstance(entree.get("periodes"), list) or isinstance(entree.get("matieres"), list)


def normaliser_catalogue(data: object) -> dict:
    classes: list[dict] = []
    groupes: list[dict] = []

    def visiter(noeud: object) -> None:
        if isinstance(noeud, list):
            for element in noeud:
                visiter(element)
            return
        if not isinstance(noeud, dict):
            return
        if _est_classe(noeud):
            periodes = []
            for periode in noeud.get("periodes") or []:
                if isinstance(periode, dict):
                    forme = _periode(periode)
                    if forme:
                        periodes.append(forme)
            matieres = []
            for matiere in noeud.get("matieres") or []:
                if isinstance(matiere, dict):
                    forme = _matiere(matiere)
                    if forme:
                        matieres.append(forme)
            fiche = {
                "id": noeud["id"],
                "code": _texte(noeud.get("code")),
                "libelle": _texte(noeud.get("libelle")),
                "periodes": periodes,
                "matieres": matieres,
            }
            if "idClasse" in noeud or noeud.get("estGroupe") is True:
                fiche["classe_id"] = noeud.get("idClasse")
                groupes.append(fiche)
            else:
                classes.append(fiche)
            for cle, valeur in noeud.items():
                if cle in {"periodes", "matieres"}:
                    continue
                if isinstance(valeur, (dict, list)):
                    visiter(valeur)
            return
        for valeur in noeud.values():
            if isinstance(valeur, (dict, list)):
                visiter(valeur)

    visiter(data)
    return {"classes": classes, "groupes": groupes}


def _eleve(entree: dict) -> dict:
    prenom = _texte(entree.get("prenom"))
    nom = _texte(entree.get("nom"))
    return {
        "id": entree.get("id"),
        "prenom": prenom,
        "nom": nom,
        "classe": _texte(entree.get("classeLibelle") or entree.get("codeClasse")),
    }


def normaliser_notes(data: object) -> dict:
    bloc = data if isinstance(data, dict) else {}
    devoirs = []
    for devoir in bloc.get("devoirs") or []:
        if not isinstance(devoir, dict) or not isinstance(devoir.get("id"), int):
            continue
        devoirs.append(
            {
                "id": devoir["id"],
                "libelle": _texte(devoir.get("libelle")),
                "date": _texte(devoir.get("date")),
                "coefficient": devoir.get("coef"),
                "sur": devoir.get("noteSur"),
                "periode": _texte(devoir.get("idPeriode")),
                "matiere": _texte(devoir.get("codeMatiere")),
            }
        )
    eleves = []
    for ligne in bloc.get("eleves") or []:
        if not isinstance(ligne, dict) or not isinstance(ligne.get("eleve"), dict):
            continue
        eleve = _eleve(ligne["eleve"])
        notes = []
        devoirs_eleve = ligne.get("devoirs") or {}
        if isinstance(devoirs_eleve, dict):
            for cle, cellule in devoirs_eleve.items():
                if not isinstance(cellule, dict):
                    continue
                notes.append(
                    {
                        "devoir_id": cellule.get("idDevoir") or cle,
                        "note": cellule.get("note") or "",
                        "sur": cellule.get("noteSur"),
                        "commentaire": _texte(cellule.get("commentaire")),
                    }
                )
        eleve["notes"] = notes
        eleves.append(eleve)
    return {"devoirs": devoirs, "eleves": eleves, "effectif": len(eleves)}


def normaliser_appreciations(data: object, periode: str = "") -> dict:
    bloc = data if isinstance(data, dict) else {}
    eleves = []
    for ligne in bloc.get("eleves") or []:
        if not isinstance(ligne, dict) or not isinstance(ligne.get("eleve"), dict):
            continue
        eleve = _eleve(ligne["eleve"])
        textes = []
        for periode_eleve in ligne.get("periodes") or []:
            if not isinstance(periode_eleve, dict):
                continue
            code = _texte(periode_eleve.get("code"))
            if periode and code != periode:
                continue
            for appreciation in periode_eleve.get("appreciations") or []:
                if not isinstance(appreciation, dict):
                    continue
                contenu = decoder_base64(appreciation.get("contenu")) or _texte(
                    appreciation.get("contenu")
                )
                textes.append(
                    {
                        "periode": code,
                        "code": _texte(appreciation.get("code")),
                        "libelle": _texte(appreciation.get("libelle")),
                        "texte": contenu,
                    }
                )
        eleve["appreciations"] = textes
        eleves.append(eleve)
    return {"eleves": eleves, "effectif": len(eleves)}


def normaliser_predefinies(data: object) -> list[dict]:
    bloc = data if isinstance(data, dict) else {}
    modeles = []
    for entree in bloc.get("appreciations") or []:
        if not isinstance(entree, dict) or not isinstance(entree.get("id"), int):
            continue
        libelle = decoder_base64(entree.get("libelle")) or _texte(entree.get("libelle"))
        modeles.append({"id": entree["id"], "code": _texte(entree.get("code")), "libelle": libelle})
    return modeles


def _chercher_listes_messages(noeud: object, trouvees: list[list]) -> None:
    if isinstance(noeud, list):
        if noeud and all(isinstance(element, dict) and "id" in element for element in noeud):
            if any(
                any(cle in element for cle in ("objet", "subject", "titre", "expediteur", "from"))
                for element in noeud
            ):
                trouvees.append(noeud)
                return
        for element in noeud:
            _chercher_listes_messages(element, trouvees)
        return
    if isinstance(noeud, dict):
        for valeur in noeud.values():
            _chercher_listes_messages(valeur, trouvees)


def _nom_personne(valeur: object) -> str:
    if isinstance(valeur, str):
        return valeur.strip()
    if isinstance(valeur, dict):
        return _texte(
            valeur.get("name")
            or valeur.get("nom")
            or " ".join(
                part
                for part in (_texte(valeur.get("prenom")), _texte(valeur.get("nom")))
                if part
            )
        )
    return ""


def normaliser_messages(data: object) -> list[dict]:
    listes: list[list] = []
    _chercher_listes_messages(data, listes)
    messages = []
    for liste in listes:
        for entree in liste:
            contenu = decoder_base64(entree.get("content") or entree.get("contenu"))
            messages.append(
                {
                    "id": entree.get("id"),
                    "objet": _texte(entree.get("objet") or entree.get("subject") or entree.get("titre")),
                    "de": _nom_personne(
                        entree.get("from") or entree.get("expediteur") or entree.get("emetteur")
                    ),
                    "date": _texte(entree.get("date") or entree.get("dateEnvoi")),
                    "lu": entree.get("read") if "read" in entree else entree.get("lu"),
                    "extrait": (contenu or "")[:180],
                }
            )
    return messages


def normaliser_message(data: object) -> dict:
    bloc = data if isinstance(data, dict) else {}
    source = bloc.get("message") if isinstance(bloc.get("message"), dict) else bloc
    if not isinstance(source, dict):
        source = {}
    contenu = decoder_base64(source.get("content") or source.get("contenu")) or _texte(
        source.get("content") or source.get("contenu")
    )
    return {
        "id": source.get("id"),
        "objet": _texte(source.get("objet") or source.get("subject") or source.get("titre")),
        "de": _nom_personne(source.get("from") or source.get("expediteur") or source.get("emetteur")),
        "date": _texte(source.get("date") or source.get("dateEnvoi")),
        "contenu": contenu,
    }
