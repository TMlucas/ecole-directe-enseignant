"""Construction des URL déjà observées pour un compte enseignant."""

from __future__ import annotations

from datetime import date
from urllib.parse import quote

from ed_mcp.config import HOTE_API, HOTE_PROF, version_api


def annee_scolaire(jour: date | None = None) -> str:
    jour = jour or date.today()
    debut = jour.year if jour.month >= 9 else jour.year - 1
    return f"{debut}-{debut + 1}"


def _version(version: str | None) -> str:
    return version or version_api()


def login_url(*, gtk: bool = False, version: str | None = None) -> str:
    v = _version(version)
    if gtk:
        return f"{HOTE_API}/v3/login.awp?gtk=1&v={v}"
    return f"{HOTE_API}/v3/login.awp?v={v}"


def double_auth_url(verbe: str, version: str | None = None) -> str:
    return f"{HOTE_API}/v3/connexion/doubleauth.awp?verbe={verbe}&v={_version(version)}"


def sonde_url(version: str | None = None) -> str:
    return f"{HOTE_API}/v3/rdt/sondages.awp?verbe=get&v={_version(version)}"


def prefixe_compte(type_compte: str) -> str:
    code = (type_compte or "").strip().upper()
    if code in {"P", "A", "E"}:
        return code
    return "P"


def segment_messagerie(type_compte: str) -> str:
    return "personnels" if prefixe_compte(type_compte) == "A" else "enseignants"


def emploi_du_temps_url(identifiant: int, type_compte: str, version: str | None = None) -> str:
    prefixe = prefixe_compte(type_compte)
    return (
        f"{HOTE_PROF}/v3/{prefixe}/{identifiant}/emploidutemps.awp"
        f"?verbe=get&v={_version(version)}"
    )


def catalogue_url(version: str | None = None) -> str:
    return f"{HOTE_PROF}/v3/niveauxListe.awp?verbe=get&v={_version(version)}"


def code_matiere(code: str, sous_code: str = "") -> str:
    code = code.strip()
    if "¤" in code:
        segment = code
    else:
        segment = f"{code}¤{sous_code.strip()}"
    return segment.replace("/", "_" * 15).replace("+", "P" * 15)


def _type_entite(type_entite: str) -> str:
    valeur = type_entite.strip().upper()
    if valeur in {"C", "CLASSE", "CLASSES"}:
        return "C"
    if valeur in {"G", "GROUPE", "GROUPES"}:
        return "G"
    raise ValueError("type_entite doit être C (classe) ou G (groupe).")


def notes_url(
    identifiant: int,
    type_entite: str,
    entite_id: int,
    periode: str,
    matiere: str,
    sous_matiere: str = "",
    version: str | None = None,
    verbe: str = "get",
) -> str:
    matiere_segment = quote(code_matiere(matiere, sous_matiere), safe="")
    periode_segment = quote(periode.strip(), safe="")
    genre = _type_entite(type_entite)
    return (
        f"{HOTE_PROF}/v3/enseignants/{identifiant}/{genre}/{entite_id}"
        f"/periodes/{periode_segment}/matieres/{matiere_segment}/notes.awp"
        f"?verbe={verbe}&v={_version(version)}"
    )


def appreciations_ecriture_url(
    identifiant: int,
    type_entite: str,
    entite_id: int,
    periode: str,
    matiere: str,
    sous_matiere: str = "",
    version: str | None = None,
) -> str:
    matiere_segment = quote(code_matiere(matiere, sous_matiere), safe="")
    periode_segment = quote(periode.strip(), safe="")
    genre = _type_entite(type_entite)
    return (
        f"{HOTE_PROF}/v3/enseignants/{identifiant}/{genre}/{entite_id}"
        f"/periodes/{periode_segment}/matieres/{matiere_segment}/appreciations.awp"
        f"?verbe=post&v={_version(version)}"
    )


def appreciations_url(
    identifiant: int,
    type_entite: str,
    entite_id: int,
    matiere: str,
    sous_matiere: str = "",
    version: str | None = None,
) -> str:
    matiere_segment = quote(code_matiere(matiere, sous_matiere), safe="")
    genre = _type_entite(type_entite)
    return (
        f"{HOTE_PROF}/v3/enseignants/{identifiant}/{genre}/{entite_id}"
        f"/periodes/ALL/matieres/{matiere_segment}/appreciations.awp"
        f"?verbe=get&v={_version(version)}"
    )


def code_cahier(code: str) -> str:
    return code.strip().replace("/", "_" * 15).replace("+", "P" * 15)


def devoirs_url(
    identifiant: int,
    type_entite: str,
    entite_id: int,
    periode: str,
    matiere: str,
    sous_matiere: str = "",
    devoir_id: int | None = None,
    verbe: str = "post",
    version: str | None = None,
) -> str:
    matiere_segment = quote(code_matiere(matiere, sous_matiere), safe="")
    periode_segment = quote(periode.strip(), safe="")
    genre = _type_entite(type_entite)
    suffixe = f"/{devoir_id}" if devoir_id else ""
    return (
        f"{HOTE_PROF}/v3/enseignants/{identifiant}/{genre}/{entite_id}"
        f"/periodes/{periode_segment}/matieres/{matiere_segment}/devoirs{suffixe}.awp"
        f"?verbe={verbe}&v={_version(version)}"
    )


def eleves_url(type_entite: str, entite_id: int, version: str | None = None) -> str:
    genre = "groupes" if _type_entite(type_entite) == "G" else "classes"
    return f"{HOTE_PROF}/v3/{genre}/{entite_id}/eleves.awp?verbe=get&v={_version(version)}"


def appel_url(
    type_entite: str,
    entite_id: int,
    heure_debut: str,
    heure_fin: str,
    verbe: str,
    version: str | None = None,
) -> str:
    genre = "groupes" if _type_entite(type_entite) == "G" else "classes"
    plage = quote(f"{heure_debut}-{heure_fin}", safe="")
    return (
        f"{HOTE_PROF}/v3/{genre}/{entite_id}/appel/horaires/{plage}.awp"
        f"?verbe={verbe}&v={_version(version)}"
    )


def vie_scolaire_url(eleve_id: int, version: str | None = None) -> str:
    return f"{HOTE_PROF}/v3/eleves/{eleve_id}/viescolaire.awp?verbe=get&v={_version(version)}"


def cahier_slots_url(date_debut: str, date_fin: str, version: str | None = None) -> str:
    return (
        f"{HOTE_PROF}/v3/cahierdetexte/loadslots/{date_debut}/{date_fin}.awp"
        f"?verbe=get&v={_version(version)}"
    )


def cahier_ecriture_url(
    cote: str,
    code_entite: str,
    matiere: str,
    jour: str,
    version: str | None = None,
) -> str:
    if cote not in {"afaire", "seance"}:
        raise ValueError("Le côté du cahier doit être afaire ou seance.")
    return (
        f"{HOTE_PROF}/v3/cahierdetexte/{cote}/{quote(code_entite, safe='')}"
        f"/{quote(code_cahier(matiere), safe='')}/{jour}.awp?verbe=put&v={_version(version)}"
    )


def messages_ecriture_url(identifiant: int, type_compte: str, verbe: str = "post", version: str | None = None) -> str:
    segment = segment_messagerie(type_compte)
    return f"{HOTE_PROF}/v3/{segment}/{identifiant}/messages.awp?verbe={verbe}&v={_version(version)}"


def telechargement_url(fichier_id: str, type_fichier: str, version: str | None = None) -> str:
    return (
        f"{HOTE_PROF}/v3/telechargement.awp?verbe=get"
        f"&fichierId={quote(str(fichier_id), safe='')}"
        f"&leTypeDeFichier={quote(type_fichier, safe='')}"
        f"&v={_version(version)}"
    )


def televersement_url(version: str | None = None) -> str:
    return f"{HOTE_PROF}/v3/televersement.awp?verbe=post&v={_version(version)}"


def appreciations_predefinies_url(
    identifiant: int,
    type_entite: str,
    entite_id: int,
    version: str | None = None,
) -> str:
    genre = _type_entite(type_entite)
    return (
        f"{HOTE_PROF}/v3/Enseignant/{identifiant}/{genre}/{entite_id}"
        f"/appreciationsPredefinies.awp?verbe=get&v={_version(version)}"
    )


def messages_url(
    identifiant: int,
    type_compte: str,
    *,
    boite: str = "received",
    page: int = 0,
    version: str | None = None,
) -> str:
    boites = {"received", "sent", "archived", "draft"}
    if boite not in boites:
        raise ValueError("boite doit être received, sent, archived ou draft.")
    segment = segment_messagerie(type_compte)
    return (
        f"{HOTE_PROF}/v3/{segment}/{identifiant}/messages.awp"
        f"?force=false&typeRecuperation={boite}&idClasseur=0&orderBy=date"
        f"&order=desc&query=&onlyRead=&page={page}&itemsPerPage=100&getAll=0"
        f"&verbe=get&v={_version(version)}"
    )


def message_url(
    identifiant: int,
    type_compte: str,
    message_id: int,
    *,
    mode: str = "destinataire",
    version: str | None = None,
) -> str:
    if mode not in {"destinataire", "expediteur"}:
        raise ValueError("mode doit être destinataire ou expediteur.")
    segment = segment_messagerie(type_compte)
    return (
        f"{HOTE_PROF}/v3/{segment}/{identifiant}/messages/{message_id}.awp"
        f"?verbe=get&mode={mode}&v={_version(version)}"
    )
