"""Devoirs, bilan, cahier, appel et messages, à partir du code du site."""

from __future__ import annotations

import html
from copy import deepcopy

from ed_mcp.normalize import decoder_base64
from ed_mcp.saisie import _devoir_correspond, _eleve_correspond, encoder_base64, norm_classe

NOTES_HORS_MOYENNE = {"", "abs", "disp", "ne", "ea"}
ROLES_MESSAGE = {"E", "1", "2", "P", "A", "T", "W"}


def _nombre(valeur: object, nom: str) -> float:
    if isinstance(valeur, bool) or valeur is None or str(valeur).strip() == "":
        raise ValueError(f"{nom} manquant.")
    try:
        nombre = float(str(valeur).strip().replace(",", "."))
    except ValueError as exc:
        raise ValueError(f"{nom} illisible.") from exc
    if nombre <= 0:
        raise ValueError(f"{nom} doit être supérieur à zéro.")
    return nombre


def _coef_note(cellule: dict, devoir: dict) -> tuple[float, float] | None:
    brut = str(cellule.get("note") or "").strip()
    if brut.casefold() in NOTES_HORS_MOYENNE:
        return None
    try:
        note = float(brut.replace(",", "."))
        sur = float(cellule.get("noteSur") or devoir.get("noteSur") or 20)
        coef = float(cellule.get("coef") or devoir.get("coef") or 1)
    except (TypeError, ValueError):
        return None
    if sur <= 0 or coef <= 0:
        return None
    return note / sur * coef, coef


def bilan_notes(data: dict) -> dict:
    devoirs = [
        devoir
        for devoir in data.get("devoirs") or []
        if isinstance(devoir, dict) and isinstance(devoir.get("id"), int) and devoir.get("readOnly") is not True
    ]
    eleves = []
    colonnes: dict[int, list[float]] = {devoir["id"]: [] for devoir in devoirs}
    for ligne in data.get("eleves") or []:
        if not isinstance(ligne, dict) or not isinstance(ligne.get("eleve"), dict):
            continue
        eleve = ligne["eleve"]
        notes = []
        manquantes = []
        total = 0.0
        poids = 0.0
        for devoir in devoirs:
            cellule = None
            devoirs_eleve = ligne.get("devoirs")
            if isinstance(devoirs_eleve, dict):
                candidat = devoirs_eleve.get(str(devoir["id"]))
                if candidat is None:
                    candidat = devoirs_eleve.get(devoir["id"])
                if isinstance(candidat, dict):
                    cellule = candidat
            libelle = str(devoir.get("libelle") or devoir["id"])
            valeur = str((cellule or {}).get("note") or "").strip()
            if valeur == "":
                manquantes.append(libelle)
            contribution = _coef_note(cellule, devoir) if cellule else None
            if contribution is not None:
                total += contribution[0]
                poids += contribution[1]
                colonnes[devoir["id"]].append(contribution[0] / contribution[1] * float(devoir.get("noteSur") or 20))
            notes.append({"devoir": libelle, "note": valeur})
        eleves.append(
            {
                "eleve": f"{eleve.get('nom') or ''} {eleve.get('prenom') or ''}".strip(),
                "id": eleve.get("id"),
                "moyenne_sur_20": round(total / poids * 20, 2) if poids else None,
                "manquantes": manquantes,
                "notes": notes,
            }
        )
    synthese = []
    for devoir in devoirs:
        valeurs = colonnes[devoir["id"]]
        synthese.append(
            {
                "devoir": devoir.get("libelle") or "",
                "id": devoir["id"],
                "moyenne": round(sum(valeurs) / len(valeurs), 2) if valeurs else None,
                "copies": len(valeurs),
            }
        )
    return {"effectif": len(eleves), "devoirs": synthese, "eleves": eleves}


def nouveau_devoir(
    cible: dict,
    enseignant_id: int,
    nom_prof: str,
    libelle: str,
    jour: str,
    coefficient: object,
    note_sur: object,
    non_significatif: bool,
) -> dict:
    if not libelle.strip():
        raise ValueError("Le libellé du devoir est vide.")
    return {
        "id": 0,
        "idProf": enseignant_id,
        "nomProf": nom_prof,
        "idLong": "",
        "libelle": libelle.strip(),
        "commentaire": "",
        "coef": _nombre(coefficient, "Le coefficient"),
        "date": jour,
        "nonSignificatif": non_significatif,
        "ccf": False,
        "noteSur": _nombre(note_sur, "Le barème"),
        "notationLettre": False,
        "noteNegative": False,
        "statutPeriode": "",
        "idPeriode": cible["periode"],
        "codeMatiere": cible["matiere"],
        "codeSSMatiere": cible["sous_matiere"],
        "avecNote": True,
        "elementsProgramme": [],
        "readOnly": False,
        "dateAffichage": "",
    }


def modifier_devoir(data: dict, recherche: str, changements: dict) -> tuple[dict, list[dict]]:
    devoirs = [devoir for devoir in data.get("devoirs") or [] if isinstance(devoir, dict)]
    trouves = [devoir for devoir in devoirs if _devoir_correspond(devoir, recherche)]
    if len(trouves) != 1:
        raise ValueError(f"Devoir introuvable ou ambigu : {recherche}.")
    if trouves[0].get("readOnly") is True:
        raise ValueError("Ce devoir n'est pas modifiable.")
    copie = {cle: valeur for cle, valeur in trouves[0].items() if cle != "eleves"}
    differences = []
    for cle, valeur in changements.items():
        if copie.get(cle) != valeur:
            differences.append({"champ": cle, "avant": copie.get(cle), "apres": valeur})
            copie[cle] = valeur
    return copie, differences


def _slots(data: object) -> list[dict]:
    if isinstance(data, list):
        return [slot for slot in data if isinstance(slot, dict)]
    if isinstance(data, dict):
        for cle in ("slots", "data"):
            if isinstance(data.get(cle), list):
                return [slot for slot in data[cle] if isinstance(slot, dict)]
    return []


def choisir_creneau(data: object, jour: str, classe: str, matiere: str) -> dict:
    demande_classe = norm_classe(classe)
    demande_matiere = matiere.casefold().strip()
    candidats = []
    for slot in _slots(data):
        if str(slot.get("date") or "")[:10] != jour:
            continue
        etiquettes = {norm_classe(str(slot.get(cle) or "")) for cle in ("entityCode", "entityLibelle")}
        matieres = {
            str(slot.get(cle) or "").casefold()
            for cle in ("matiereCode", "matiere", "matiereLibelle", "libelleMatiere")
        }
        if demande_classe in etiquettes and (
            demande_matiere in matieres or any(demande_matiere and demande_matiere in valeur for valeur in matieres)
        ):
            candidats.append(slot)
    if len(candidats) != 1:
        precisions = ", ".join(str(slot.get("start_date") or slot.get("date") or "") for slot in candidats)
        raise ValueError(f"Créneau introuvable ou ambigu le {jour} pour {classe}, {matiere}. {precisions}".strip())
    return candidats[0]


def appliquer_cahier(slot: dict, cote: str, texte: str) -> tuple[dict, dict]:
    if cote not in {"afaire", "seance"}:
        raise ValueError("Le côté du cahier doit être afaire ou seance.")
    if len(texte.encode("utf-8")) > 1_000_000:
        raise ValueError("Le texte dépasse 1 Mo.")
    copie = deepcopy(slot)
    cle = "aFaire" if cote == "afaire" else "seance"
    bloc = copie.get(cle) if isinstance(copie.get(cle), dict) else {}
    avant = decoder_base64(bloc.get("contenu")) or ""
    bloc["contenu"] = encoder_base64(texte)
    bloc["modeEdit"] = False
    copie[cle] = bloc
    if cote == "afaire":
        copie["travailAFaire"] = bool(texte)
    else:
        copie["contenuDeSeance"] = bool(texte)
    return copie, {"avant": avant, "apres": texte, "cote": cote}


def _eleves_bruts(data: object) -> list[dict]:
    if isinstance(data, list):
        return [eleve for eleve in data if isinstance(eleve, dict)]
    if isinstance(data, dict):
        for cle in ("eleves", "liste"):
            if isinstance(data.get(cle), list):
                return [eleve for eleve in data[cle] if isinstance(eleve, dict)]
    return []


def normaliser_eleves(data: object) -> list[dict]:
    fiches = []
    for eleve in _eleves_bruts(data):
        fiches.append(
            {
                "id": eleve.get("id"),
                "nom": str(eleve.get("nom") or ""),
                "prenom": str(eleve.get("prenom") or ""),
                "classe": str(eleve.get("classeLibelle") or eleve.get("classe") or ""),
            }
        )
    return fiches


def normaliser_appel(data: object) -> list[dict]:
    fiches = []
    for eleve in _eleves_bruts(data):
        if eleve.get("isEnRetard") is True:
            etat = "retard"
        elif eleve.get("isAbsent") is True:
            etat = "absent"
        else:
            etat = "présent"
        fiches.append(
            {
                "id": eleve.get("id"),
                "nom": str(eleve.get("nom") or ""),
                "prenom": str(eleve.get("prenom") or ""),
                "etat": etat,
                "dispense": eleve.get("dispense") is True,
            }
        )
    return fiches


def appliquer_appel(data: object, absents: list[str], retards: list[str]) -> tuple[list[dict], list[dict]]:
    eleves = [dict(eleve) for eleve in _eleves_bruts(data)]
    if not eleves:
        raise ValueError("Aucun élève sur cet appel.")
    demandes = [(nom, "absent") for nom in absents] + [(nom, "retard") for nom in retards]
    if not demandes:
        raise ValueError("Indiquez au moins un absent ou un retard.")
    differences = []
    deja: dict[object, str] = {}
    for recherche, etat in demandes:
        trouves = [eleve for eleve in eleves if _eleve_correspond(eleve, recherche)]
        if len(trouves) != 1:
            raise ValueError(f"Élève introuvable ou ambigu : {recherche}.")
        eleve = trouves[0]
        if eleve.get("dispense") is True:
            raise ValueError(f"{eleve.get('prenom') or ''} {eleve.get('nom') or ''} est dispensé.")
        if eleve.get("id") in deja and deja[eleve.get("id")] != etat:
            raise ValueError(f"{recherche} est indiqué à la fois absent et en retard.")
        deja[eleve.get("id")] = etat
        avant = "retard" if eleve.get("isEnRetard") is True else "absent" if eleve.get("isAbsent") is True else "présent"
        eleve["isAbsent"] = etat == "absent"
        eleve["isEnRetard"] = etat == "retard"
        if avant != etat:
            differences.append(
                {"eleve": f"{eleve.get('nom') or ''} {eleve.get('prenom') or ''}".strip(), "avant": avant, "apres": etat}
            )
    return eleves, differences


def normaliser_vie_scolaire(data: object) -> dict:
    bloc = data if isinstance(data, dict) else {}
    evenements = bloc.get("evenements")
    if not isinstance(evenements, list):
        evenements = []
        for cle in ("absencesRetards", "dispenses"):
            if isinstance(bloc.get(cle), list):
                evenements.extend(bloc[cle])
    groupes = {"Absence": [], "Retard": [], "Dispense": []}
    for evenement in evenements:
        if not isinstance(evenement, dict):
            continue
        genre = str(evenement.get("typeElement") or "")
        if genre not in groupes:
            continue
        groupes[genre].append(
            {
                "id": evenement.get("id"),
                "date": str(evenement.get("displayDate") or evenement.get("date") or ""),
                "libelle": str(evenement.get("libelle") or ""),
                "motif": str(evenement.get("motif") or ""),
                "justifie": evenement.get("justifie") is True,
            }
        )
    return {"absences": groupes["Absence"], "retards": groupes["Retard"], "dispenses": groupes["Dispense"]}


def normaliser_cahier(data: object) -> list[dict]:
    seances = []
    for slot in _slots(data):
        def texte(bloc: object) -> str:
            if not isinstance(bloc, dict):
                return ""
            return decoder_base64(bloc.get("contenu")) or ""

        seances.append(
            {
                "date": str(slot.get("date") or "")[:10],
                "debut": str(slot.get("start_date") or ""),
                "fin": str(slot.get("end_date") or ""),
                "classe": str(slot.get("entityLibelle") or slot.get("entityCode") or ""),
                "code": str(slot.get("entityCode") or ""),
                "matiere": str(slot.get("matiereLibelle") or slot.get("matiere") or slot.get("matiereCode") or ""),
                "code_matiere": str(slot.get("matiereCode") or ""),
                "travail": texte(slot.get("aFaire")),
                "seance": texte(slot.get("seance")),
            }
        )
    return seances


def encoder_contenu_message(texte: str) -> str:
    propre = html.escape(texte).replace("\n", "<br>")
    return encoder_base64(propre)


def corps_message(
    enseignant_id: int,
    type_compte: str,
    annee: str,
    objet: str,
    contenu: str,
    destinataires: list[dict],
    fichiers: list[dict] | None = None,
    reponse_id: int = 0,
) -> dict:
    if not objet.strip():
        raise ValueError("L'objet du message est vide.")
    if not contenu.strip():
        raise ValueError("Le message est vide.")
    if not destinataires:
        raise ValueError("Indiquez au moins un destinataire.")
    groupes: dict[str, list[dict]] = {}
    for destinataire in destinataires:
        if not isinstance(destinataire, dict):
            raise ValueError("Chaque destinataire doit être un objet.")
        role = str(destinataire.get("role") or destinataire.get("type") or "").strip()
        if role not in ROLES_MESSAGE:
            raise ValueError("Rôle de destinataire inconnu. Utilisez E, 1, 2, P ou A.")
        if not isinstance(destinataire.get("id"), int):
            raise ValueError("Chaque destinataire doit avoir un id numérique.")
        groupes.setdefault(role, []).append(
            {
                "id": destinataire["id"],
                "type": role,
                "nom": str(destinataire.get("nom") or ""),
                "prenom": str(destinataire.get("prenom") or ""),
                "particule": str(destinataire.get("particule") or ""),
                "civilite": "",
                "to_cc_cci": "to",
            }
        )
    message = {
        "subject": objet.strip(),
        "content": encoder_contenu_message(contenu),
        "read": True,
        "brouillon": False,
        "from": {"role": type_compte, "id": enseignant_id, "read": True},
        "files": fichiers or [],
        "transfertFiles": [],
        "groupesDestinataires": [
            {"selection": {"type": role}, "destinataires": liste} for role, liste in groupes.items()
        ],
    }
    if reponse_id:
        message["responseId"] = reponse_id
    return {"message": message, "anneeMessages": annee}


def fichiers_message(data: object) -> list[dict]:
    source = data.get("message") if isinstance(data, dict) and isinstance(data.get("message"), dict) else data
    if not isinstance(source, dict):
        return []
    fichiers = []
    for fichier in source.get("files") or []:
        if not isinstance(fichier, dict) or fichier.get("id") in (None, ""):
            continue
        fichiers.append(
            {
                "id": fichier.get("id"),
                "libelle": str(fichier.get("libelle") or fichier.get("nom") or ""),
                "type": str(fichier.get("type") or ""),
            }
        )
    return fichiers
