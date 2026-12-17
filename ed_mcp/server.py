"""Outils MCP de l'espace enseignant."""

from __future__ import annotations

import json
import re

from mcp.server.mcpserver import MCPServer

from ed_mcp.client import ClientEd
from ed_mcp.client_erreur import EdErreur
from ed_mcp.config import ACTIONS_ECRITURE
from ed_mcp.ecriture import importer_capture as importer_capture_fichier

mcp = MCPServer(
    "ecole-directe",
    instructions=(
        "Espace enseignant École Directe du compte dont les identifiants sont "
        "dans le fichier local credentials.json. Les lectures préparent le travail. "
        "Les écritures (notes, appréciations, devoirs, cahier, appel, messages, "
        "pièces jointes) n'enregistrent rien sans confirmer=true, après un récapitulatif. "
        "lire_message ouvre le message : passer conserver_non_lu=true pour le laisser non lu."
    ),
)

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HEURE = re.compile(r"^\d{2}:\d{2}(:\d{2})?$")
_client: ClientEd | None = None


def client() -> ClientEd:
    global _client
    if _client is None:
        _client = ClientEd()
    return _client


def _json(charge: dict) -> str:
    return json.dumps(charge, ensure_ascii=False)


def _proteger(fonction):
    try:
        return _json(fonction())
    except (EdErreur, ValueError) as exc:
        return _json({"ok": False, "erreur": str(exc)})


def _date(valeur: str, nom: str) -> None:
    if not _DATE.match(valeur):
        raise ValueError(f"{nom} doit être au format AAAA-MM-JJ.")


def _heure(valeur: str, nom: str) -> None:
    if not _HEURE.match(valeur):
        raise ValueError(f"{nom} doit être au format HH:MM.")


def _liste_texte(valeur: list) -> list[str]:
    textes = []
    for element in valeur:
        if not isinstance(element, str) or not element.strip():
            raise ValueError("Chaque entrée doit être un texte.")
        textes.append(element.strip())
    return textes


@mcp.tool(description="Ouvre la session avec les identifiants locaux. Si un code 250 est renvoyé, s'arrête et décrit la vérification demandée.")
def connexion() -> str:
    return _proteger(lambda: client().connexion())


@mcp.tool(description="Indique si une session enseignant est ouverte, sans relancer un login complet si la sonde échoue déjà.")
def etat_session() -> str:
    return _proteger(lambda: client().etat_session())


@mcp.tool(description="Envoie le code TOTP ou le numéro / libellé de la question secrète demandée par connexion.")
def repondre_double_auth(reponse: str) -> str:
    return _proteger(lambda: client().repondre_double_auth(reponse))


@mcp.tool(description="Emploi du temps enseignant entre deux dates AAAA-MM-JJ.")
def emploi_du_temps(date_debut: str, date_fin: str) -> str:
    def appel():
        _date(date_debut, "date_debut")
        _date(date_fin, "date_fin")
        return client().emploi_du_temps(date_debut, date_fin)

    return _proteger(appel)


@mcp.tool(description="Classes, groupes, périodes et matières du carnet de notes.")
def catalogue_notes() -> str:
    return _proteger(lambda: client().catalogue_notes())


@mcp.tool(description="Grille de notes d'une classe (C) ou d'un groupe (G), pour une période et une matière.")
def lire_notes(type_entite: str, entite_id: int, periode: str, matiere: str, sous_matiere: str = "") -> str:
    return _proteger(
        lambda: client().lire_notes(type_entite, entite_id, periode, matiere, sous_matiere)
    )


@mcp.tool(description="Appréciations déjà saisies et modèles prédéfinis. periode filtre l'affichage, la lecture couvre toutes les périodes.")
def lire_appreciations(
    type_entite: str,
    entite_id: int,
    matiere: str,
    periode: str = "",
    sous_matiere: str = "",
) -> str:
    return _proteger(
        lambda: client().lire_appreciations(type_entite, entite_id, matiere, periode, sous_matiere)
    )


@mcp.tool(description="Liste des messages. boite : received, sent, archived ou draft.")
def lire_messages(boite: str = "received", page: int = 0, annee: str = "") -> str:
    return _proteger(lambda: client().lire_messages(boite, page, annee or None))


@mcp.tool(description="Contenu d'un message, avec ses pièces jointes. mode : destinataire ou expediteur. conserver_non_lu=true rouvre le message puis le remet non lu.")
def lire_message(
    message_id: int,
    mode: str = "destinataire",
    annee: str = "",
    conserver_non_lu: bool = False,
) -> str:
    return _proteger(lambda: client().lire_message(message_id, mode, annee or None, conserver_non_lu))


@mcp.tool(
    name="importer_capture",
    description="Importe une capture réelle pour envoyer_message. Les jetons sont retirés. La saisie des notes et des appréciations ne passe pas par une capture.",
)
def importer_capture_outil(action: str, url: str, corps_json: str) -> str:
    if action in {"saisir_notes", "saisir_appreciations"}:
        return _json(
            {
                "ok": False,
                "erreur": "La saisie des notes et des appréciations est native. importer_capture sert à envoyer_message.",
            }
        )
    if action not in ACTIONS_ECRITURE:
        return _json({"ok": False, "erreur": "action inconnue."})
    return _proteger(lambda: importer_capture_fichier(client(), action, url, corps_json))


def _liste_json(texte: str, etiquette: str) -> list:
    if not texte.strip():
        raise ValueError(f"{etiquette} est vide.")
    try:
        valeur = json.loads(texte)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{etiquette} n'est pas du JSON.") from exc
    if not isinstance(valeur, list):
        raise ValueError(f"{etiquette} doit être une liste JSON.")
    return valeur


@mcp.tool(description="Prépare ou enregistre des notes d'une classe. notes est une liste JSON [{\"eleve\":\"Nom Prénom\",\"devoir\":\"libellé ou id\",\"note\":\"15\"}]. Rien n'est envoyé sans confirmer=true. Les notes abs, disp, ne et ea sont acceptées.")
def saisir_notes(
    classe: str,
    periode: str,
    matiere: str,
    notes: str,
    confirmer: bool = False,
) -> str:
    def appel():
        return client().saisir_notes(classe, periode, matiere, _liste_json(notes, "notes"), confirmer)

    return _proteger(appel)


@mcp.tool(description="Prépare ou enregistre des appréciations matière. appreciations est une liste JSON [{\"eleve\":\"Nom Prénom\",\"texte\":\"...\"}]. Rien n'est envoyé sans confirmer=true.")
def saisir_appreciations(
    classe: str,
    periode: str,
    matiere: str,
    appreciations: str,
    confirmer: bool = False,
    appreciation_classe: str = "",
) -> str:
    def appel():
        return client().saisir_appreciations(
            classe,
            periode,
            matiere,
            _liste_json(appreciations, "appreciations"),
            confirmer,
            appreciation_classe or None,
        )

    return _proteger(appel)


@mcp.tool(description="Moyennes et notes manquantes d'une classe, calculées depuis la grille. Lecture seule.")
def bilan_notes(classe: str, periode: str, matiere: str) -> str:
    return _proteger(lambda: client().bilan_notes(classe, periode, matiere))


@mcp.tool(description="Prépare ou crée un devoir. coefficient et note_sur sont des nombres. Rien n'est créé sans confirmer=true.")
def creer_devoir(
    classe: str,
    periode: str,
    matiere: str,
    libelle: str,
    date: str,
    coefficient: str = "1",
    note_sur: str = "20",
    non_significatif: bool = False,
    confirmer: bool = False,
) -> str:
    def appel():
        _date(date, "date")
        return client().creer_devoir(
            classe, periode, matiere, libelle, date, coefficient, note_sur, non_significatif, confirmer
        )

    return _proteger(appel)


@mcp.tool(description="Prépare ou modifie le libellé, la date, le coefficient, le barème ou le caractère non significatif d'un devoir existant. Rien n'est enregistré sans confirmer=true.")
def modifier_devoir(
    classe: str,
    periode: str,
    matiere: str,
    devoir: str,
    libelle: str = "",
    date: str = "",
    coefficient: str = "",
    note_sur: str = "",
    non_significatif: str = "",
    confirmer: bool = False,
) -> str:
    def appel():
        changements: dict = {}
        if libelle.strip():
            changements["libelle"] = libelle.strip()
        if date.strip():
            _date(date, "date")
            changements["date"] = date
        if coefficient.strip():
            changements["coef"] = float(coefficient.replace(",", "."))
        if note_sur.strip():
            changements["noteSur"] = float(note_sur.replace(",", "."))
        if non_significatif.strip():
            if non_significatif not in {"true", "false"}:
                raise ValueError("non_significatif doit être true ou false.")
            changements["nonSignificatif"] = non_significatif == "true"
        if not changements:
            raise ValueError("Aucune modification demandée.")
        return client().modifier_devoir(classe, periode, matiere, devoir, changements, confirmer)

    return _proteger(appel)


@mcp.tool(description="Cahier de textes entre deux dates AAAA-MM-JJ : travail à faire et contenu de séance.")
def lire_cahier(date_debut: str, date_fin: str) -> str:
    def appel():
        _date(date_debut, "date_debut")
        _date(date_fin, "date_fin")
        return client().lire_cahier(date_debut, date_fin)

    return _proteger(appel)


@mcp.tool(description="Prépare ou enregistre le travail à faire (cote=travail) ou le contenu de séance (cote=seance) d'un cours déjà présent au cahier. Rien n'est enregistré sans confirmer=true.")
def saisir_cahier(
    date: str,
    classe: str,
    matiere: str,
    texte: str,
    cote: str = "travail",
    confirmer: bool = False,
) -> str:
    def appel():
        _date(date, "date")
        cotes = {"travail": "afaire", "afaire": "afaire", "seance": "seance", "séance": "seance"}
        if cote not in cotes:
            raise ValueError("cote doit être travail ou seance.")
        return client().saisir_cahier(date, classe, matiere, texte, cotes[cote], confirmer)

    return _proteger(appel)


@mcp.tool(description="Liste des élèves d'une classe ou d'un groupe, avec leur identifiant.")
def liste_eleves(classe: str) -> str:
    return _proteger(lambda: client().liste_eleves(classe))


@mcp.tool(description="Absences, retards et dispenses d'un élève, à partir de son identifiant.")
def lire_absences(eleve_id: int) -> str:
    return _proteger(lambda: client().lire_absences(eleve_id))


@mcp.tool(description="Feuille d'appel d'un créneau. Les heures sont HH:MM.")
def lire_appel(classe: str, date: str, heure_debut: str, heure_fin: str) -> str:
    def appel():
        _date(date, "date")
        _heure(heure_debut, "heure_debut")
        _heure(heure_fin, "heure_fin")
        return client().lire_appel(classe, date, heure_debut, heure_fin)

    return _proteger(appel)


@mcp.tool(description="Prépare ou enregistre l'appel. absents et retards sont des listes JSON de noms ou d'identifiants. Rien n'est enregistré sans confirmer=true.")
def saisir_appel(
    classe: str,
    date: str,
    heure_debut: str,
    heure_fin: str,
    absents: str = "[]",
    retards: str = "[]",
    confirmer: bool = False,
) -> str:
    def appel():
        _date(date, "date")
        _heure(heure_debut, "heure_debut")
        _heure(heure_fin, "heure_fin")
        return client().saisir_appel(
            classe,
            date,
            heure_debut,
            heure_fin,
            _liste_texte(_liste_json(absents, "absents")),
            _liste_texte(_liste_json(retards, "retards")),
            confirmer,
        )

    return _proteger(appel)


@mcp.tool(description="Prépare ou envoie un message. destinataires est une liste JSON [{\"id\":1,\"role\":\"E\",\"nom\":\"Martin\",\"prenom\":\"Camille\"}]. role : E élève, 1 responsable, 2 conjoint, P enseignant, A personnel. reponse_a est l'id du message auquel on répond. Rien n'est envoyé sans confirmer=true.")
def envoyer_message(
    destinataires: str,
    objet: str,
    contenu: str,
    confirmer: bool = False,
    fichiers: str = "[]",
    reponse_a: int = 0,
) -> str:
    def appel():
        return client().envoyer_message(
            _liste_json(destinataires, "destinataires"),
            objet,
            contenu,
            confirmer,
            _liste_json(fichiers, "fichiers") if fichiers.strip() else [],
            reponse_a,
        )

    return _proteger(appel)


@mcp.tool(description="Téléverse une pièce jointe et renvoie son identifiant, à passer ensuite dans envoyer_message. Rien n'est envoyé sans confirmer=true.")
def joindre_fichier(chemin: str, confirmer: bool = False) -> str:
    return _proteger(lambda: client().joindre_fichier(chemin, confirmer))


@mcp.tool(description="Enregistre une pièce jointe déjà listée dans un message. type_fichier est le type renvoyé avec le fichier.")
def telecharger_piece(fichier_id: str, type_fichier: str, destination: str) -> str:
    return _proteger(lambda: client().telecharger_piece(fichier_id, type_fichier, destination))
