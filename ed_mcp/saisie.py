"""Saisie des notes et des appréciations, calquée sur le carnet du site."""

from __future__ import annotations

import base64
import re

from ed_mcp.normalize import decoder_base64

NOTES_SPECIALES = {"abs", "disp", "ne", "ea"}


def encoder_base64(texte: str) -> str:
    return base64.b64encode(texte.encode("utf-8")).decode("ascii")


def normaliser_valeur_note(valeur: object) -> str:
    if isinstance(valeur, bool) or valeur is None:
        raise ValueError("Note manquante.")
    if isinstance(valeur, (int, float)):
        texte = str(int(valeur)) if float(valeur).is_integer() else str(valeur)
    else:
        texte = str(valeur).strip().replace(",", ".")
    if texte.casefold() in NOTES_SPECIALES:
        return texte.casefold()
    try:
        nombre = float(texte)
    except ValueError as exc:
        raise ValueError(f"Note illisible : {valeur}.") from exc
    if nombre.is_integer():
        return str(int(nombre))
    return str(nombre)


def norm_classe(valeur: str) -> str:
    texte = valeur.casefold()
    for source, cible in (
        ("deuxième", "2"),
        ("deuxieme", "2"),
        ("seconde", "2"),
        ("2nde", "2"),
        ("2nd", "2"),
        ("2de", "2"),
    ):
        texte = texte.replace(source, cible)
    return re.sub(r"[\s°.\-]", "", texte)


def _etiquettes(valeurs: list[object]) -> set[str]:
    return {str(valeur).casefold().strip() for valeur in valeurs if isinstance(valeur, str) and valeur.strip()}


def _est_releve(periode: dict) -> bool:
    code = str(periode.get("codePeriode") or periode.get("code") or "")
    return len(code) > 4 and code[4] == "R"


def _parcourir_entites(data: object) -> list[tuple[str, dict]]:
    trouvees: list[tuple[str, dict]] = []

    def visiter(noeud: object, cle_parent: str) -> None:
        if isinstance(noeud, list):
            for element in noeud:
                visiter(element, cle_parent)
            return
        if not isinstance(noeud, dict):
            return
        periodes = noeud.get("periodes")
        if isinstance(noeud.get("id"), int) and isinstance(periodes, list):
            if any(isinstance(periode, dict) and isinstance(periode.get("matieres"), list) for periode in periodes):
                genre = noeud.get("typeEntity")
                if genre not in {"C", "G"}:
                    genre = "G" if cle_parent == "groupes" else "C"
                trouvees.append((genre, noeud))
        for cle, valeur in noeud.items():
            if isinstance(valeur, (dict, list)):
                visiter(valeur, cle)

    visiter(data, "")
    return trouvees


def _choisir_entite(catalogue: object, classe: str) -> tuple[str, dict]:
    demande_classe = norm_classe(classe)
    entites = []
    for genre, entite in _parcourir_entites(catalogue):
        etiquettes = _etiquettes([entite.get("code"), entite.get("libelle")])
        if demande_classe and demande_classe in {norm_classe(valeur) for valeur in etiquettes}:
            entites.append((genre, entite))
    if len(entites) != 1:
        raise ValueError(f"Classe introuvable ou ambiguë : {classe}.")
    return entites[0]


def resoudre_entite(catalogue: object, classe: str) -> dict:
    genre, entite = _choisir_entite(catalogue, classe)
    return {
        "type_entite": genre,
        "entite_id": entite["id"],
        "classe": str(entite.get("libelle") or entite.get("code") or ""),
        "code": str(entite.get("code") or ""),
    }


def resoudre_cible(catalogue: object, classe: str, periode: str, matiere: str) -> dict:
    genre, entite = _choisir_entite(catalogue, classe)
    demande_periode = periode.casefold().strip()
    periodes = [
        candidat
        for candidat in entite.get("periodes") or []
        if isinstance(candidat, dict)
        and demande_periode in _etiquettes(
            [
                candidat.get("codePeriode"),
                candidat.get("code"),
                candidat.get("libelle"),
                candidat.get("libelleCourt"),
                candidat.get("periode"),
            ]
        )
    ]
    if not periodes:
        raise ValueError(f"Période introuvable : {periode}.")
    if len(periodes) > 1:
        principales = [candidat for candidat in periodes if not _est_releve(candidat)]
        if len(principales) == 1:
            periodes = principales
        else:
            raise ValueError(f"Plusieurs périodes correspondent à {periode}.")
    periode_choisie = periodes[0]
    demande_matiere = matiere.casefold().strip()
    matieres = [candidat for candidat in periode_choisie.get("matieres") or [] if isinstance(candidat, dict)]
    exactes = [
        candidat
        for candidat in matieres
        if demande_matiere in _etiquettes([candidat.get("code"), candidat.get("libelle"), candidat.get("libelleCourt")])
    ]
    if len(exactes) != 1:
        partielles = [
            candidat
            for candidat in matieres
            if demande_matiere and demande_matiere in str(candidat.get("libelle") or "").casefold()
        ]
        exactes = partielles if len(partielles) == 1 else exactes
    if len(exactes) != 1:
        raise ValueError(f"Matière introuvable ou ambiguë : {matiere}.")
    matiere_choisie = exactes[0]
    return {
        "type_entite": genre,
        "entite_id": entite["id"],
        "periode": str(periode_choisie.get("codePeriode") or periode_choisie.get("code")),
        "matiere": str(matiere_choisie.get("code") or ""),
        "sous_matiere": str(matiere_choisie.get("codeSSMatiere") or ""),
        "classe": str(entite.get("libelle") or entite.get("code") or ""),
        "periode_libelle": str(periode_choisie.get("libelle") or periode_choisie.get("codePeriode") or ""),
        "matiere_libelle": str(matiere_choisie.get("libelle") or matiere_choisie.get("code") or ""),
    }


def _nom_eleve(eleve: dict) -> str:
    return f"{eleve.get('nom') or ''} {eleve.get('prenom') or ''}".strip()


def _eleve_correspond(eleve: dict, recherche: str) -> bool:
    cible = recherche.strip()
    if str(eleve.get("id")) == cible:
        return True
    nom = str(eleve.get("nom") or "").casefold()
    prenom = str(eleve.get("prenom") or "").casefold()
    forme = cible.casefold()
    return forme in {f"{nom} {prenom}".strip(), f"{prenom} {nom}".strip()}


def _devoir_correspond(devoir: dict, recherche: str) -> bool:
    cible = str(recherche).strip()
    if str(devoir.get("id")) == cible:
        return True
    return str(devoir.get("libelle") or "").casefold().strip() == cible.casefold()


def _cellule(devoirs: object, devoir_id: int) -> dict | None:
    if not isinstance(devoirs, dict):
        return None
    cellule = devoirs.get(str(devoir_id))
    if cellule is None:
        cellule = devoirs.get(devoir_id)
    return cellule if isinstance(cellule, dict) else None


def _nouvelle_cellule(devoir: dict, note: str) -> dict:
    return {
        "idNote": 0,
        "idDevoir": devoir.get("id"),
        "idPeriode": devoir.get("idPeriode") or "",
        "coef": devoir.get("coef", 1),
        "note": note,
        "noteSur": devoir.get("noteSur", 20),
        "lettre": "",
        "notationLettre": bool(devoir.get("notationLettre")),
        "date": devoir.get("date") or "",
        "devoirLibelle": devoir.get("libelle") or "",
        "ccf": bool(devoir.get("ccf")),
        "nonSignificatif": bool(devoir.get("nonSignificatif")),
        "codeMatiere": devoir.get("codeMatiere") or "",
        "codeSSMatiere": devoir.get("codeSSMatiere") or "",
        "commentaire": "",
        "elementsProgramme": [],
    }


def appliquer_notes(data: dict, changements: list[dict]) -> tuple[dict, list[dict]]:
    if not changements:
        raise ValueError("Aucune note à modifier.")
    devoirs = [devoir for devoir in data.get("devoirs") or [] if isinstance(devoir, dict) and isinstance(devoir.get("id"), int)]
    eleves = [
        ligne
        for ligne in data.get("eleves") or []
        if isinstance(ligne, dict) and isinstance(ligne.get("eleve"), dict)
    ]
    demandes = []
    for changement in changements:
        if not isinstance(changement, dict):
            raise ValueError("Chaque note doit être un objet.")
        recherche_eleve = str(changement.get("eleve") or changement.get("eleve_id") or "").strip()
        recherche_devoir = str(changement.get("devoir") or changement.get("devoir_id") or "").strip()
        if not recherche_eleve or not recherche_devoir:
            raise ValueError("Chaque note doit indiquer l'élève et le devoir.")
        trouves_eleves = [ligne["eleve"] for ligne in eleves if _eleve_correspond(ligne["eleve"], recherche_eleve)]
        trouves_devoirs = [devoir for devoir in devoirs if _devoir_correspond(devoir, recherche_devoir)]
        if len(trouves_eleves) != 1:
            raise ValueError(f"Élève introuvable ou ambigu : {recherche_eleve}.")
        if len(trouves_devoirs) != 1:
            raise ValueError(f"Devoir introuvable ou ambigu : {recherche_devoir}.")
        if trouves_devoirs[0].get("readOnly") is not False:
            raise ValueError(f"Le devoir {trouves_devoirs[0].get('libelle')} n'est pas modifiable.")
        demandes.append((trouves_devoirs[0]["id"], trouves_eleves[0]["id"], normaliser_valeur_note(changement.get("note"))))

    differences = []
    corps = []
    for devoir in devoirs:
        if devoir.get("readOnly") is not False:
            continue
        lignes = []
        for ligne in eleves:
            eleve = ligne["eleve"]
            cellule = _cellule(ligne.get("devoirs"), devoir["id"])
            demande = next((note for devoir_id, eleve_id, note in demandes if devoir_id == devoir["id"] and eleve_id == eleve["id"]), None)
            if cellule is None and demande is None:
                notes = []
            elif cellule is None:
                notes = [_nouvelle_cellule(devoir, demande)]
                differences.append(
                    {"eleve": _nom_eleve(eleve), "devoir": devoir.get("libelle") or "", "avant": "", "apres": demande}
                )
            else:
                copie = dict(cellule)
                copie["idDevoir"] = devoir["id"]
                if demande is not None and str(copie.get("note") or "") != demande:
                    differences.append(
                        {
                            "eleve": _nom_eleve(eleve),
                            "devoir": devoir.get("libelle") or "",
                            "avant": str(copie.get("note") or ""),
                            "apres": demande,
                        }
                    )
                    copie["note"] = demande
                notes = [copie]
            lignes.append(
                {
                    "nom": eleve.get("nom") or "",
                    "prenom": eleve.get("prenom") or "",
                    "particule": eleve.get("particule") or "",
                    "id": eleve.get("id"),
                    "devoirs": notes,
                }
            )
        payload = {cle: valeur for cle, valeur in devoir.items() if cle != "eleves"}
        payload["eleves"] = lignes
        corps.append(payload)
    return {"devoirs": corps}, differences


def _code_appreciation(modeles: list[dict], appreciations: list[dict], demande: str) -> str:
    if demande:
        return demande
    codes = [str(modele.get("code")) for modele in modeles if modele.get("code")]
    if len(codes) == 1:
        return codes[0]
    existants = {str(appreciation.get("code")) for appreciation in appreciations if appreciation.get("code")}
    if len(existants) == 1:
        return next(iter(existants))
    if not codes and not existants:
        raise ValueError("Précisez le code d'appréciation.")
    raise ValueError("Plusieurs appréciations possibles : précisez le code.")


def appliquer_appreciations(
    data: dict,
    periode: str,
    changements: list[dict],
    appreciation_classe: str | None = None,
) -> tuple[dict, list[dict]]:
    if not changements and appreciation_classe is None:
        raise ValueError("Aucune appréciation à modifier.")
    parametrage = data.get("parametrage") if isinstance(data.get("parametrage"), dict) else {}
    if appreciation_classe is not None and parametrage.get("saisieAppreciationClasse") is not True:
        raise ValueError("L'appréciation de classe n'est pas saisissable pour cette matière.")
    modeles = [modele for modele in parametrage.get("appreciations") or [] if isinstance(modele, dict)]
    limites = {
        str(modele.get("code")): modele["nbMaxCaracteres"]
        for modele in modeles
        if modele.get("code") and isinstance(modele.get("nbMaxCaracteres"), int)
    }
    eleves = [
        ligne
        for ligne in data.get("eleves") or []
        if isinstance(ligne, dict) and isinstance(ligne.get("eleve"), dict)
    ]
    demandes = []
    for changement in changements:
        if not isinstance(changement, dict):
            raise ValueError("Chaque appréciation doit être un objet.")
        recherche = str(changement.get("eleve") or changement.get("eleve_id") or "").strip()
        if not recherche or "texte" not in changement:
            raise ValueError("Chaque appréciation doit indiquer l'élève et le texte.")
        trouves = [ligne["eleve"] for ligne in eleves if _eleve_correspond(ligne["eleve"], recherche)]
        if len(trouves) != 1:
            raise ValueError(f"Élève introuvable ou ambigu : {recherche}.")
        demandes.append((trouves[0]["id"], str(changement.get("code") or ""), str(changement.get("texte") or "")))

    differences = []
    sorties = []
    for ligne in eleves:
        eleve = ligne["eleve"]
        periode_eleve = next(
            (
                candidat
                for candidat in ligne.get("periodes") or []
                if isinstance(candidat, dict) and str(candidat.get("code") or "") == periode
            ),
            None,
        )
        if periode_eleve is None:
            if any(eleve_id == eleve.get("id") for eleve_id, _, _ in demandes):
                raise ValueError(f"Pas de période {periode} pour {_nom_eleve(eleve)}.")
            continue
        appreciations = [dict(appreciation) for appreciation in periode_eleve.get("appreciations") or [] if isinstance(appreciation, dict)]
        for eleve_id, code_demande, texte in demandes:
            if eleve_id != eleve.get("id"):
                continue
            code = _code_appreciation(modeles, appreciations, code_demande)
            limite = limites.get(code)
            if limite is not None and len(texte) > limite:
                raise ValueError(f"Appréciation trop longue pour {code} ({len(texte)}/{limite}).")
            contenu = encoder_base64(texte)
            trouvee = next((appreciation for appreciation in appreciations if appreciation.get("code") == code), None)
            if trouvee is None:
                libelle = next((str(modele.get("libelle") or "") for modele in modeles if modele.get("code") == code), "")
                appreciations.append({"code": code, "libelle": libelle, "contenu": contenu})
                avant = ""
            else:
                avant = decoder_base64(trouvee.get("contenu")) or ""
                trouvee["contenu"] = contenu
            if avant != texte:
                differences.append({"eleve": _nom_eleve(eleve), "code": code, "avant": avant, "apres": texte})
        sorties.append(
            {
                "idEleve": eleve.get("id"),
                "appreciations": appreciations,
                "position": periode_eleve.get("position"),
                "positionSSMat": periode_eleve.get("positionSSMat"),
            }
        )
    corps: dict = {"eleves": sorties}
    if parametrage.get("saisieAppreciationClasse") is True:
        if appreciation_classe is not None:
            contenu_classe = encoder_base64(appreciation_classe)
            avant_classe = ""
            periode_existante = next(
                (
                    candidat
                    for candidat in (data.get("classe") or {}).get("periodes") or []
                    if isinstance(candidat, dict) and str(candidat.get("code") or "") == periode
                ),
                None,
            )
            if periode_existante is not None:
                avant_classe = decoder_base64(periode_existante.get("appreciationGenerale")) or ""
            if avant_classe != appreciation_classe:
                differences.append(
                    {"eleve": "classe", "code": "classe", "avant": avant_classe, "apres": appreciation_classe}
                )
        else:
            periode_classe = next(
                (
                    candidat
                    for candidat in (data.get("classe") or {}).get("periodes") or []
                    if isinstance(candidat, dict) and str(candidat.get("code") or "") == periode
                ),
                None,
            )
            contenu_classe = str((periode_classe or {}).get("appreciationGenerale") or "")
        if contenu_classe:
            corps["appreciationClasse"] = {"contenu": contenu_classe}
    return corps, differences
