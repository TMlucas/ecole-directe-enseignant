"""Session enseignant : login GTK, double authentification, lectures."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlencode

from ed_mcp.captures import url_autorisee
from ed_mcp.client_erreur import EdErreur
from ed_mcp.config import repertoire_donnees, version_api
from ed_mcp.crypto import chiffrer_mot_de_passe
from ed_mcp.normalize import (
    decoder_base64,
    normaliser_appreciations,
    normaliser_catalogue,
    normaliser_cours,
    normaliser_message,
    normaliser_messages,
    normaliser_notes,
    normaliser_predefinies,
)
from ed_mcp.pratique import (
    appliquer_appel,
    appliquer_cahier,
    bilan_notes,
    choisir_creneau,
    corps_message,
    fichiers_message,
    modifier_devoir,
    normaliser_appel,
    normaliser_cahier,
    normaliser_eleves,
    normaliser_vie_scolaire,
    nouveau_devoir,
)
from ed_mcp.routes import (
    annee_scolaire,
    appel_url,
    appreciations_ecriture_url,
    appreciations_predefinies_url,
    appreciations_url,
    cahier_ecriture_url,
    cahier_slots_url,
    catalogue_url,
    devoirs_url,
    double_auth_url,
    eleves_url,
    emploi_du_temps_url,
    login_url,
    message_url,
    messages_ecriture_url,
    messages_url,
    notes_url,
    sonde_url,
    telechargement_url,
    televersement_url,
    vie_scolaire_url,
)
from ed_mcp.saisie import appliquer_appreciations, appliquer_notes, resoudre_cible, resoudre_entite

_MESSAGES = {
    505: "Identifiant ou mot de passe refusé.",
    516: "Compte bloqué.",
    535: "Compte bloqué.",
    517: "Service momentanément indisponible.",
    520: "La charte doit être acceptée une fois sur le site avant de réessayer ici.",
    521: "Session expirée.",
}
_CHAINES_MAX = 2


class ClientEd:
    def __init__(self, repertoire: Path | None = None, transport=None, version: str | None = None) -> None:
        self.repertoire = Path(repertoire) if repertoire is not None else repertoire_donnees()
        self.transport = transport
        self.version = version or version_api()
        self.jeton: str | None = None
        self.deux_fa: str | None = None
        self.gtk: str | None = None
        self.cookies: dict[str, str] = {}
        self.compte: dict | None = None
        self._en_attente: dict | None = None
        self._pending: dict | None = None

    def _transport(self):
        if self.transport is None:
            from ed_mcp.http import CurlTransport

            self.transport = CurlTransport()
        return self.transport

    def chemin_identifiants(self) -> Path:
        return self.repertoire / "credentials.json"

    def chemin_session(self) -> Path:
        return self.repertoire / "session.json"

    def chemin_pending(self) -> Path:
        return self.repertoire / "pending.json"

    def connexion(self) -> dict:
        identifiants = self._charger_identifiants()
        self._effacer_auth()
        self._en_attente = {
            "identifiant": identifiants["identifiant"],
            "motdepasse": identifiants["motdepasse"],
            "fa": list(identifiants.get("fa") or []),
        }
        return self._login_avec(list(self._en_attente["fa"]), None, reessai_sans_fa=True)

    def repondre_double_auth(self, reponse: str) -> dict:
        self._recharger_pending()
        if not self._pending:
            return {"ok": False, "connecte": False, "erreur": "Aucune vérification en cours. Appelez connexion."}
        if not self._en_attente:
            identifiants = self._charger_identifiants()
            self._en_attente = {
                "identifiant": identifiants["identifiant"],
                "motdepasse": identifiants["motdepasse"],
                "fa": list(identifiants.get("fa") or []),
            }
        texte = reponse.strip()
        if self._pending.get("type") == "totp":
            return self._login_avec([{"cn": "", "cv": texte}], None, reessai_sans_fa=False)
        choix = self._trouver_choix(texte)
        if choix is None:
            return {"ok": False, "connecte": False, "erreur": "Réponse inconnue. Indiquez le numéro ou le libellé proposé."}
        brut = self._poster(double_auth_url("post", self.version), {"choix": choix["valeur"]}, gtk=False)
        data = brut.get("data") if isinstance(brut.get("data"), dict) else {}
        cn = data.get("cn")
        cv = data.get("cv")
        if brut.get("code") != 200 or not isinstance(cn, str) or not isinstance(cv, str):
            return {"ok": False, "connecte": False, "erreur": self._message(brut)}
        fa = self._memoriser_facteur({"cn": cn, "cv": cv, "uniq": False})
        resultat = self._login_avec(fa, {"cn": cn, "cv": cv}, reessai_sans_fa=False)
        if resultat.get("double_auth", {}).get("type") == "question":
            chaines = int(self._pending.get("chaines") or 0) + 1
            if chaines > _CHAINES_MAX:
                self._pending = None
                self._effacer_pending()
                return {
                    "ok": False,
                    "connecte": False,
                    "erreur": "Trop de questions enchaînées. Connectez-vous une fois sur le site, puis réessayez.",
                }
            self._pending["chaines"] = chaines
            self._sauver_pending()
        return resultat

    def etat_session(self) -> dict:
        if self.compte and self.jeton:
            return {"ok": True, "connecte": True, "compte": self._compte_public()}
        if self.restaurer():
            return {"ok": True, "connecte": True, "compte": self._compte_public()}
        pending = self._lire_json(self.chemin_pending())
        if isinstance(pending, dict) and pending.get("type"):
            return {
                "ok": True,
                "connecte": False,
                "double_auth": self._double_auth_public(pending),
            }
        return {"ok": True, "connecte": False}

    def restaurer(self) -> bool:
        session = self._lire_json(self.chemin_session())
        if not isinstance(session, dict) or not session.get("completee") or not session.get("jeton"):
            return False
        self.jeton = session.get("jeton")
        self.deux_fa = session.get("deux_fa")
        self.gtk = session.get("gtk")
        self.cookies = dict(session.get("cookies") or {})
        self.compte = session.get("compte") if isinstance(session.get("compte"), dict) else None
        transport = self._transport()
        if hasattr(transport, "installer_cookies"):
            transport.installer_cookies(self.cookies)
        try:
            brut = self._poster(sonde_url(self.version), {})
        except EdErreur:
            self._effacer_auth()
            return False
        if brut.get("code") == 200 and self.compte:
            self._sauver_session(completee=True)
            return True
        self._effacer_auth()
        self._supprimer(self.chemin_session())
        return False

    def assurer(self) -> dict:
        if self.compte and self.jeton:
            return {"ok": True, "connecte": True, "compte": self._compte_public()}
        if self.restaurer():
            return {"ok": True, "connecte": True, "compte": self._compte_public()}
        return self.connexion()

    def emploi_du_temps(self, date_debut: str, date_fin: str) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        brut = self._poster(
            emploi_du_temps_url(self.compte["id"], self.compte["type_compte"], self.version),
            {"dateDebut": date_debut, "dateFin": date_fin, "avecTpiTemp": False},
        )
        return self._lecture(brut, {"cours": normaliser_cours(brut.get("data"))})

    def catalogue_notes(self) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        brut = self._poster(catalogue_url(self.version), {})
        if brut.get("code") != 200:
            return self._echec(brut)
        catalogue = normaliser_catalogue(brut.get("data"))
        self._sauver_session(completee=True)
        return {"ok": True, **catalogue, "classes_compte": self.compte.get("classes") or []}

    def lire_notes(self, type_entite: str, entite_id: int, periode: str, matiere: str, sous_matiere: str = "") -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        brut = self._poster(
            notes_url(
                self.compte["id"],
                type_entite,
                entite_id,
                periode,
                matiere,
                sous_matiere,
                self.version,
            ),
            {},
        )
        return self._lecture(brut, normaliser_notes(brut.get("data")))

    def lire_appreciations(self, type_entite: str, entite_id: int, matiere: str, periode: str = "", sous_matiere: str = "") -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        notes = self._poster(
            appreciations_url(
                self.compte["id"],
                type_entite,
                entite_id,
                matiere,
                sous_matiere,
                self.version,
            ),
            {},
        )
        if notes.get("code") != 200:
            return self._echec(notes)
        modeles = self._poster(
            appreciations_predefinies_url(self.compte["id"], type_entite, entite_id, self.version),
            {},
        )
        self._sauver_session(completee=True)
        return {
            "ok": True,
            **normaliser_appreciations(notes.get("data"), periode),
            "modeles": normaliser_predefinies(modeles.get("data")) if modeles.get("code") == 200 else [],
        }

    def saisir_notes(self, classe: str, periode: str, matiere: str, notes: list, confirmer: bool = False) -> dict:
        return self._saisir(
            classe,
            periode,
            matiere,
            notes,
            confirmer,
            lecture="notes",
        )

    def saisir_appreciations(
        self,
        classe: str,
        periode: str,
        matiere: str,
        appreciations: list,
        confirmer: bool = False,
        appreciation_classe: str | None = None,
    ) -> dict:
        return self._saisir(
            classe,
            periode,
            matiere,
            appreciations,
            confirmer,
            lecture="appreciations",
            appreciation_classe=appreciation_classe,
        )

    def _saisir(
        self,
        classe: str,
        periode: str,
        matiere: str,
        changements: list,
        confirmer: bool,
        *,
        lecture: str,
        appreciation_classe: str | None = None,
    ) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        try:
            cible = resoudre_cible(self._catalogue_brut(), classe, periode, matiere)
        except (ValueError, EdErreur) as exc:
            return {"ok": False, "enregistrement": False, "erreur": str(exc)}
        if lecture == "notes":
            lecture_url = notes_url(
                self.compte["id"],
                cible["type_entite"],
                cible["entite_id"],
                cible["periode"],
                cible["matiere"],
                cible["sous_matiere"],
                self.version,
            )
        else:
            lecture_url = appreciations_url(
                self.compte["id"],
                cible["type_entite"],
                cible["entite_id"],
                cible["matiere"],
                cible["sous_matiere"],
                self.version,
            )
        brut = self._poster(lecture_url, {})
        if brut.get("code") != 200:
            return self._echec(brut)
        try:
            if lecture == "notes":
                corps, differences = appliquer_notes(brut.get("data") or {}, changements)
                ecriture_url = notes_url(
                    self.compte["id"],
                    cible["type_entite"],
                    cible["entite_id"],
                    cible["periode"],
                    cible["matiere"],
                    cible["sous_matiere"],
                    self.version,
                    verbe="post",
                )
            else:
                corps, differences = appliquer_appreciations(
                    brut.get("data") or {},
                    cible["periode"],
                    changements,
                    appreciation_classe,
                )
                ecriture_url = appreciations_ecriture_url(
                    self.compte["id"],
                    cible["type_entite"],
                    cible["entite_id"],
                    cible["periode"],
                    cible["matiere"],
                    cible["sous_matiere"],
                    self.version,
                )
        except ValueError as exc:
            return {"ok": False, "enregistrement": False, "erreur": str(exc)}
        recapitulatif = {
            "classe": cible["classe"],
            "periode": cible["periode_libelle"],
            "matiere": cible["matiere_libelle"],
            "modifications": differences,
        }
        if not confirmer:
            return {
                "ok": True,
                "enregistrement": False,
                "message": "Aucune écriture envoyée. Relancez avec confirmer=true pour enregistrer.",
                "recapitulatif": recapitulatif,
            }
        if not differences:
            return {"ok": False, "enregistrement": False, "erreur": "Aucune modification à enregistrer.", "recapitulatif": recapitulatif}
        resultat = self.poster_ecriture(ecriture_url, corps)
        resultat["recapitulatif"] = recapitulatif
        return resultat

    def _catalogue_brut(self) -> object:
        brut = self._poster(catalogue_url(self.version), {})
        if brut.get("code") != 200:
            raise EdErreur(self._message(brut))
        self._sauver_session(completee=True)
        return brut.get("data")

    def bilan_notes(self, classe: str, periode: str, matiere: str) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        try:
            cible = resoudre_cible(self._catalogue_brut(), classe, periode, matiere)
        except (ValueError, EdErreur) as exc:
            return {"ok": False, "erreur": str(exc)}
        brut = self._poster(self._url_notes(cible), {})
        if brut.get("code") != 200:
            return self._echec(brut)
        return {"ok": True, "classe": cible["classe"], "matiere": cible["matiere_libelle"], **bilan_notes(brut.get("data") or {})}

    def creer_devoir(
        self,
        classe: str,
        periode: str,
        matiere: str,
        libelle: str,
        jour: str,
        coefficient: object = 1,
        note_sur: object = 20,
        non_significatif: bool = False,
        confirmer: bool = False,
    ) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        try:
            cible = resoudre_cible(self._catalogue_brut(), classe, periode, matiere)
            devoir = nouveau_devoir(
                cible,
                self.compte["id"],
                f"{self.compte.get('nom') or ''} {self.compte.get('prenom') or ''}".strip(),
                libelle,
                jour,
                coefficient,
                note_sur,
                non_significatif,
            )
        except (ValueError, EdErreur) as exc:
            return {"ok": False, "enregistrement": False, "erreur": str(exc)}
        recapitulatif = {"classe": cible["classe"], "periode": cible["periode_libelle"], "matiere": cible["matiere_libelle"], "devoir": devoir}
        if not confirmer:
            return self._apercu(recapitulatif)
        resultat = self.poster_ecriture(self._url_devoirs(cible), {"devoir": devoir})
        resultat["recapitulatif"] = recapitulatif
        return resultat

    def modifier_devoir(
        self,
        classe: str,
        periode: str,
        matiere: str,
        devoir: str,
        changements: dict,
        confirmer: bool = False,
    ) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        try:
            cible = resoudre_cible(self._catalogue_brut(), classe, periode, matiere)
        except (ValueError, EdErreur) as exc:
            return {"ok": False, "enregistrement": False, "erreur": str(exc)}
        brut = self._poster(self._url_notes(cible), {})
        if brut.get("code") != 200:
            return self._echec(brut)
        try:
            corps, differences = modifier_devoir(brut.get("data") or {}, devoir, changements)
        except ValueError as exc:
            return {"ok": False, "enregistrement": False, "erreur": str(exc)}
        recapitulatif = {
            "classe": cible["classe"],
            "periode": cible["periode_libelle"],
            "matiere": cible["matiere_libelle"],
            "devoir": corps.get("libelle"),
            "modifications": differences,
        }
        if not confirmer:
            return self._apercu(recapitulatif)
        if not differences:
            return {"ok": False, "enregistrement": False, "erreur": "Aucune modification à enregistrer.", "recapitulatif": recapitulatif}
        resultat = self.poster_ecriture(self._url_devoirs(cible, int(corps["id"]), "put"), {"devoir": corps})
        resultat["recapitulatif"] = recapitulatif
        return resultat

    def lire_cahier(self, date_debut: str, date_fin: str) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        brut = self._poster(cahier_slots_url(date_debut, date_fin, self.version), {})
        if brut.get("code") != 200:
            return self._echec(brut)
        return {"ok": True, "seances": normaliser_cahier(brut.get("data"))}

    def saisir_cahier(self, jour: str, classe: str, matiere: str, texte: str, cote: str = "afaire", confirmer: bool = False) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        brut = self._poster(cahier_slots_url(jour, jour, self.version), {})
        if brut.get("code") != 200:
            return self._echec(brut)
        try:
            slot = choisir_creneau(brut.get("data"), jour, classe, matiere)
            corps, difference = appliquer_cahier(slot, cote, texte)
        except ValueError as exc:
            return {"ok": False, "enregistrement": False, "erreur": str(exc)}
        recapitulatif = {
            "classe": str(slot.get("entityLibelle") or slot.get("entityCode") or classe),
            "matiere": str(slot.get("matiereCode") or matiere),
            "date": jour,
            "modifications": [difference],
        }
        if not confirmer:
            return self._apercu(recapitulatif)
        if difference["avant"] == difference["apres"]:
            return {"ok": False, "enregistrement": False, "erreur": "Aucune modification à enregistrer.", "recapitulatif": recapitulatif}
        url = cahier_ecriture_url(cote, str(slot.get("entityCode") or ""), str(slot.get("matiereCode") or ""), jour, self.version)
        resultat = self.poster_ecriture(url, corps)
        resultat["recapitulatif"] = recapitulatif
        return resultat

    def liste_eleves(self, classe: str) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        try:
            entite = resoudre_entite(self._catalogue_brut(), classe)
        except (ValueError, EdErreur) as exc:
            return {"ok": False, "erreur": str(exc)}
        brut = self._poster(eleves_url(entite["type_entite"], entite["entite_id"], self.version), {})
        if brut.get("code") != 200:
            return self._echec(brut)
        return {"ok": True, "classe": entite["classe"], "eleves": normaliser_eleves(brut.get("data"))}

    def lire_absences(self, eleve_id: int) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        brut = self._poster(vie_scolaire_url(eleve_id, self.version), {})
        if brut.get("code") != 200:
            return self._echec(brut)
        return {"ok": True, "eleve_id": eleve_id, **normaliser_vie_scolaire(brut.get("data"))}

    def lire_appel(self, classe: str, jour: str, heure_debut: str, heure_fin: str) -> dict:
        return self._appel(classe, jour, heure_debut, heure_fin, [], [], False, lecture_seule=True)

    def saisir_appel(
        self,
        classe: str,
        jour: str,
        heure_debut: str,
        heure_fin: str,
        absents: list[str],
        retards: list[str],
        confirmer: bool = False,
    ) -> dict:
        return self._appel(classe, jour, heure_debut, heure_fin, absents, retards, confirmer, lecture_seule=False)

    def _appel(
        self,
        classe: str,
        jour: str,
        heure_debut: str,
        heure_fin: str,
        absents: list[str],
        retards: list[str],
        confirmer: bool,
        *,
        lecture_seule: bool,
    ) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        try:
            entite = resoudre_entite(self._catalogue_brut(), classe)
        except (ValueError, EdErreur) as exc:
            return {"ok": False, "enregistrement": False, "erreur": str(exc)}
        brut = self._poster(
            eleves_url(entite["type_entite"], entite["entite_id"], self.version),
            {"heureDebut": heure_debut, "heureFin": heure_fin},
        )
        if brut.get("code") != 200:
            return self._echec(brut)
        if lecture_seule:
            return {"ok": True, "classe": entite["classe"], "date": jour, "eleves": normaliser_appel(brut.get("data"))}
        try:
            eleves, differences = appliquer_appel(brut.get("data"), absents, retards)
        except ValueError as exc:
            return {"ok": False, "enregistrement": False, "erreur": str(exc)}
        recapitulatif = {"classe": entite["classe"], "date": jour, "horaire": f"{heure_debut}-{heure_fin}", "modifications": differences}
        if not confirmer:
            return self._apercu(recapitulatif)
        if not differences:
            return {"ok": False, "enregistrement": False, "erreur": "Aucune modification à enregistrer.", "recapitulatif": recapitulatif}
        ecriture = appel_url(entite["type_entite"], entite["entite_id"], heure_debut, heure_fin, "post", self.version)
        resultat = self.poster_ecriture(ecriture, {"eleves": eleves})
        resultat["recapitulatif"] = recapitulatif
        return resultat

    def envoyer_message(
        self,
        destinataires: list,
        objet: str,
        contenu: str,
        confirmer: bool = False,
        fichiers: list | None = None,
        reponse_id: int = 0,
    ) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        try:
            corps = corps_message(
                self.compte["id"],
                self.compte["type_compte"],
                annee_scolaire(),
                objet,
                contenu,
                destinataires,
                fichiers or [],
                reponse_id,
            )
        except ValueError as exc:
            return {"ok": False, "enregistrement": False, "erreur": str(exc)}
        recapitulatif = {
            "objet": objet,
            "destinataires": [
                f"{item.get('prenom') or ''} {item.get('nom') or ''} ({item.get('role') or item.get('type')})".strip()
                for item in destinataires
                if isinstance(item, dict)
            ],
            "contenu": contenu,
            "pieces": len(fichiers or []),
        }
        if not confirmer:
            return self._apercu(recapitulatif)
        resultat = self.poster_ecriture(
            messages_ecriture_url(self.compte["id"], self.compte["type_compte"], "post", self.version),
            corps,
        )
        resultat["recapitulatif"] = recapitulatif
        return resultat

    def joindre_fichier(self, chemin: str, confirmer: bool = False) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        fichier = Path(chemin)
        if not fichier.is_file():
            return {"ok": False, "enregistrement": False, "erreur": "Fichier introuvable."}
        if fichier.stat().st_size > 20_000_000:
            return {"ok": False, "enregistrement": False, "erreur": "Le fichier dépasse 20 Mo."}
        recapitulatif = {"fichier": fichier.name, "octets": fichier.stat().st_size}
        if not confirmer:
            return self._apercu(recapitulatif)
        entetes = self._entetes()
        entetes.pop("Content-Type", None)
        reponse = self._transport().post_fichier(
            televersement_url(self.version),
            fichier.name,
            fichier.read_bytes(),
            entetes,
        )
        self._capturer(reponse)
        brut = self._lire_corps(reponse, vide_ok=False)
        if isinstance(brut.get("token"), str) and brut["token"]:
            self.jeton = brut["token"]
        self._sauver_session(completee=True)
        if brut.get("code") not in (None, 200):
            return {"ok": False, "enregistrement": True, "erreur": self._message(brut), "recapitulatif": recapitulatif}
        donnees = brut.get("data") if isinstance(brut.get("data"), (dict, list)) else brut
        if isinstance(donnees, list):
            donnees = donnees[0] if donnees and isinstance(donnees[0], dict) else {}
        if isinstance(donnees, dict) and isinstance(donnees.get("data"), dict):
            donnees = donnees["data"]
        if not isinstance(donnees, dict) or donnees.get("id") in (None, ""):
            return {"ok": False, "enregistrement": True, "erreur": "Le téléversement n'a pas renvoyé de fichier.", "recapitulatif": recapitulatif}
        return {
            "ok": True,
            "enregistrement": True,
            "fichier": {"id": donnees.get("id"), "libelle": str(donnees.get("libelle") or fichier.name), "type": str(donnees.get("type") or "")},
            "recapitulatif": recapitulatif,
        }

    def telecharger_piece(self, fichier_id: str, type_fichier: str, destination: str) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        if not type_fichier.strip():
            return {"ok": False, "erreur": "Le type de fichier est requis."}
        chemin = self._chemin_piece(destination)
        status, _entetes, contenu = self._transport().post_octets(
            telechargement_url(fichier_id, type_fichier, self.version),
            urlencode({"data": "{}"}),
            self._entetes(),
        )
        if status != 200 or not contenu:
            return {"ok": False, "erreur": "Téléchargement refusé."}
        if contenu[:1] in (b"{", b"["):
            try:
                brut = json.loads(contenu.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                brut = None
            if isinstance(brut, dict) and brut.get("code") not in (None, 200):
                return {"ok": False, "erreur": self._message(brut)}
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(contenu)
        return {"ok": True, "fichier": str(chemin), "octets": len(contenu)}

    def _chemin_piece(self, destination: str) -> Path:
        if not destination.strip():
            raise ValueError("Indiquez un nom de fichier.")
        chemin = Path(destination)
        if not chemin.is_absolute():
            chemin = self.repertoire / "pieces" / chemin.name
        resolu = chemin.resolve()
        maison = Path.home().resolve()
        if resolu != maison and maison not in resolu.parents:
            raise ValueError("Le fichier doit être enregistré dans votre dossier personnel.")
        return resolu

    def _url_notes(self, cible: dict) -> str:
        return notes_url(
            self.compte["id"],
            cible["type_entite"],
            cible["entite_id"],
            cible["periode"],
            cible["matiere"],
            cible["sous_matiere"],
            self.version,
        )

    def _url_devoirs(self, cible: dict, devoir_id: int | None = None, verbe: str = "post") -> str:
        return devoirs_url(
            self.compte["id"],
            cible["type_entite"],
            cible["entite_id"],
            cible["periode"],
            cible["matiere"],
            cible["sous_matiere"],
            devoir_id,
            verbe,
            self.version,
        )

    def _apercu(self, recapitulatif: dict) -> dict:
        return {
            "ok": True,
            "enregistrement": False,
            "message": "Aucune écriture envoyée. Relancez avec confirmer=true pour enregistrer.",
            "recapitulatif": recapitulatif,
        }

    def lire_messages(self, boite: str = "received", page: int = 0, annee: str | None = None) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        brut = self._poster(
            messages_url(self.compte["id"], self.compte["type_compte"], boite=boite, page=page, version=self.version),
            {"anneeMessages": annee or annee_scolaire()},
        )
        return self._lecture(brut, {"messages": normaliser_messages(brut.get("data"))})

    def lire_message(
        self,
        message_id: int,
        mode: str = "destinataire",
        annee: str | None = None,
        conserver_non_lu: bool = False,
    ) -> dict:
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        brut = self._poster(
            message_url(
                self.compte["id"],
                self.compte["type_compte"],
                message_id,
                mode=mode,
                version=self.version,
            ),
            {"anneeMessages": annee or annee_scolaire()},
        )
        if brut.get("code") != 200:
            return self._echec(brut)
        message = normaliser_message(brut.get("data"))
        message["fichiers"] = fichiers_message(brut.get("data"))
        if conserver_non_lu and mode == "destinataire":
            suivi = self.poster_ecriture(
                messages_ecriture_url(self.compte["id"], self.compte["type_compte"], "put", self.version),
                {"action": "marquerCommeNonLu", "ids": [message_id], "anneeMessages": annee or annee_scolaire()},
            )
            message["non_lu_conserve"] = suivi.get("ok") is True
        self._sauver_session(completee=True)
        return {"ok": True, "message": message}

    def poster_ecriture(self, url: str, corps: dict) -> dict:
        if not url_autorisee(url):
            raise EdErreur("URL d'écriture refusée.")
        etat = self.assurer()
        if not etat.get("connecte"):
            return etat
        brut = self._poster(url, corps)
        self._sauver_session(completee=True)
        if brut.get("code") == 200:
            return {"ok": True, "enregistrement": True, "code": 200, "message": "Enregistrement accepté."}
        return {"ok": False, "enregistrement": True, "code": brut.get("code"), "erreur": self._message(brut)}

    def _login_avec(self, fa: list, extra: dict | None, *, reessai_sans_fa: bool) -> dict:
        assert self._en_attente is not None
        cle = self._bootstrap()
        mot = self._en_attente["motdepasse"]
        if cle:
            mot = chiffrer_mot_de_passe(mot, cle)
        payload = {
            "identifiant": self._en_attente["identifiant"],
            "motdepasse": mot,
            "isReLogin": False,
            "uuid": "",
            "fa": fa,
        }
        if extra:
            payload.update(extra)
        brut = self._poster(login_url(version=self.version), payload)
        return self._traiter_login(brut, fa, reessai_sans_fa)

    def _traiter_login(self, brut: dict, fa: list, reessai_sans_fa: bool) -> dict:
        code = brut.get("code")
        if code == 200:
            self._finaliser(brut, fa)
            return {"ok": True, "connecte": True, "compte": self._compte_public()}
        if code == 250:
            data = brut.get("data") if isinstance(brut.get("data"), dict) else {}
            if data.get("totp") is True:
                self._pending = {"type": "totp", "chaines": 0}
                self._sauver_pending()
                self._sauver_session(completee=False)
                return {"ok": True, "connecte": False, "double_auth": {"type": "totp", "message": "Code TOTP requis."}}
            return self._charger_question()
        if code == 505 and fa and reessai_sans_fa:
            return self._login_avec([], None, reessai_sans_fa=False)
        return {"ok": False, "connecte": False, "erreur": self._message(brut), "code": code}

    def _charger_question(self) -> dict:
        brut = self._poster(double_auth_url("get", self.version), {}, gtk=False)
        data = brut.get("data") if isinstance(brut.get("data"), dict) else {}
        question = decoder_base64(data.get("question")) or ""
        choix = []
        for proposition in data.get("propositions") or []:
            if not isinstance(proposition, str):
                continue
            choix.append({"libelle": decoder_base64(proposition) or proposition, "valeur": proposition})
        if brut.get("code") != 200 or not question or not choix:
            return {"ok": False, "connecte": False, "erreur": self._message(brut)}
        chaines = int((self._pending or {}).get("chaines") or 0)
        self._pending = {"type": "question", "question": question, "choix": choix, "chaines": chaines}
        self._sauver_pending()
        self._sauver_session(completee=False)
        return {"ok": True, "connecte": False, "double_auth": self._double_auth_public(self._pending)}

    def _finaliser(self, brut: dict, fa: list) -> None:
        data = brut.get("data") if isinstance(brut.get("data"), dict) else {}
        comptes = data.get("accounts") if isinstance(data.get("accounts"), list) else []
        self.compte = self._reduire_compte(self._choisir_compte(comptes))
        self._pending = None
        self._effacer_pending()
        self._sauver_session(completee=True)
        self._sauver_facteurs(fa)

    def _bootstrap(self) -> str | None:
        self.gtk = None
        reponse = self._transport().get(login_url(gtk=True, version=self.version), self._entetes())
        self._capturer(reponse)
        corps = self._lire_corps(reponse, vide_ok=True)
        if isinstance(corps.get("token"), str) and corps["token"]:
            self.gtk = corps["token"]
        data = corps.get("data") if isinstance(corps.get("data"), dict) else {}
        cle = data.get("rsa_public_key") or corps.get("rsa_public_key")
        return cle if isinstance(cle, str) and cle.strip() else None

    def _poster(self, url: str, data: dict, *, gtk: bool = True) -> dict:
        corps = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
        reponse = self._transport().post(
            url,
            urlencode({"data": corps}),
            self._entetes(gtk=gtk),
        )
        self._capturer(reponse)
        resultat = self._lire_corps(reponse, vide_ok=False)
        if isinstance(resultat.get("token"), str) and resultat["token"]:
            self.jeton = resultat["token"]
        return resultat

    def _entetes(self, *, gtk: bool = True) -> dict[str, str]:
        entetes = {
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "fr-FR,fr;q=0.9",
            "Origin": "https://www.ecoledirecte.com",
            "Referer": "https://www.ecoledirecte.com/",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        if self.cookies:
            entetes["Cookie"] = "; ".join(f"{nom}={valeur}" for nom, valeur in self.cookies.items())
        if gtk:
            valeur = self.gtk or self.cookies.get("GTK")
            if valeur:
                entetes["X-GTK"] = valeur
        if self.jeton:
            entetes["X-Token"] = self.jeton
        if self.deux_fa:
            entetes["2FA-Token"] = self.deux_fa
        return entetes

    def _capturer(self, reponse) -> None:
        self.cookies.update(reponse.cookies)
        gtk = reponse.headers.get("x-gtk")
        if gtk:
            self.gtk = gtk
        elif self.cookies.get("GTK"):
            self.gtk = self.cookies["GTK"]
        if reponse.headers.get("x-token"):
            self.jeton = reponse.headers["x-token"]
        if reponse.headers.get("2fa-token"):
            self.deux_fa = reponse.headers["2fa-token"]

    def _lire_corps(self, reponse, *, vide_ok: bool) -> dict:
        texte = (reponse.texte or "").strip()
        if not texte:
            if vide_ok:
                return {}
            raise EdErreur("Réponse vide du serveur.")
        if texte[0] not in "{[":
            raise EdErreur("Réponse inattendue du serveur.")
        try:
            corps = json.loads(texte)
        except json.JSONDecodeError as exc:
            raise EdErreur("Réponse JSON illisible.") from exc
        if isinstance(corps, dict):
            return corps
        return {"data": corps}

    def _lecture(self, brut: dict, charge: dict) -> dict:
        if brut.get("code") != 200:
            return self._echec(brut)
        self._sauver_session(completee=True)
        return {"ok": True, **charge}

    def _echec(self, brut: dict) -> dict:
        return {"ok": False, "erreur": self._message(brut), "code": brut.get("code")}

    def _message(self, brut: dict) -> str:
        code = brut.get("code")
        if isinstance(code, int) and code in _MESSAGES:
            return _MESSAGES[code]
        message = brut.get("message")
        if isinstance(message, str) and message.strip():
            texte = message.strip()[:200]
            mot = (self._en_attente or {}).get("motdepasse")
            if isinstance(mot, str) and mot and mot in texte:
                texte = texte.replace(mot, "***")
            return texte
        return f"Échec (code {code})."

    def _charger_identifiants(self) -> dict:
        chemin = self.chemin_identifiants()
        contenu = self._lire_json(chemin)
        if not isinstance(contenu, dict) or not contenu.get("identifiant") or not contenu.get("motdepasse"):
            raise EdErreur(
                "Identifiants absents. Créez "
                f"{chemin} avec les clés identifiant et motdepasse."
            )
        facteurs = contenu.get("fa") if isinstance(contenu.get("fa"), list) else []
        return {
            "identifiant": str(contenu["identifiant"]),
            "motdepasse": str(contenu["motdepasse"]),
            "fa": [facteur for facteur in facteurs if isinstance(facteur, dict)],
        }

    def _sauver_facteurs(self, fa: list) -> None:
        if not fa or not self._en_attente:
            return
        self._ecrire_json(
            self.chemin_identifiants(),
            {
                "identifiant": self._en_attente["identifiant"],
                "motdepasse": self._en_attente["motdepasse"],
                "fa": fa,
            },
        )

    def _choisir_compte(self, comptes: list) -> dict:
        valides = [compte for compte in comptes if isinstance(compte, dict) and isinstance(compte.get("id"), int)]
        profs = [compte for compte in valides if compte.get("typeCompte") in {"P", "A"}]
        pool = profs or valides
        if not pool:
            raise EdErreur("Aucun compte enseignant dans la réponse de connexion.")
        for compte in pool:
            if compte.get("main") is True:
                return compte
        return pool[0]

    def _reduire_compte(self, compte: dict) -> dict:
        profil = compte.get("profile") if isinstance(compte.get("profile"), dict) else {}
        return {
            "id": compte["id"],
            "type_compte": str(compte.get("typeCompte") or "P"),
            "prenom": str(compte.get("prenom") or "").strip(),
            "nom": str(compte.get("nom") or "").strip(),
            "etablissement": str(compte.get("nomEtablissement") or "").strip(),
            "classes": self._liste_courte(profil.get("classes")),
            "groupes": self._liste_courte(profil.get("groupesNiveau"), avec_classe=True),
            "matieres": self._matieres(profil.get("matieres")),
        }

    def _liste_courte(self, valeur: object, *, avec_classe: bool = False) -> list[dict]:
        if not isinstance(valeur, list):
            return []
        fiches = []
        for entree in valeur:
            if not isinstance(entree, dict) or not isinstance(entree.get("id"), int):
                continue
            fiche = {
                "id": entree["id"],
                "code": str(entree.get("code") or ""),
                "libelle": str(entree.get("libelle") or ""),
            }
            if avec_classe and isinstance(entree.get("idClasse"), int):
                fiche["classe_id"] = entree["idClasse"]
            if isinstance(entree.get("codeMatiere"), str):
                fiche["matiere"] = entree["codeMatiere"]
            fiches.append(fiche)
        return fiches

    def _matieres(self, valeur: object) -> list[dict]:
        if not isinstance(valeur, list):
            return []
        matieres = []
        for entree in valeur:
            if isinstance(entree, dict) and isinstance(entree.get("code"), str) and entree["code"].strip():
                matieres.append({"code": entree["code"].strip(), "libelle": str(entree.get("libelle") or "")})
        return matieres

    def _compte_public(self) -> dict:
        compte = self.compte or {}
        return {
            "id": compte.get("id"),
            "type_compte": compte.get("type_compte"),
            "prenom": compte.get("prenom") or "",
            "nom": compte.get("nom") or "",
            "etablissement": compte.get("etablissement") or "",
        }

    def _memoriser_facteur(self, facteur: dict) -> list:
        assert self._en_attente is not None
        connus = [
            element
            for element in self._en_attente.get("fa") or []
            if isinstance(element, dict) and element.get("cn") != facteur["cn"]
        ]
        connus.append(facteur)
        self._en_attente["fa"] = connus[-10:]
        return list(self._en_attente["fa"])

    def _trouver_choix(self, reponse: str) -> dict | None:
        choix = (self._pending or {}).get("choix") or []
        if reponse.isdigit():
            index = int(reponse) - 1
            if 0 <= index < len(choix):
                return choix[index]
        for element in choix:
            if str(element.get("libelle") or "").casefold() == reponse.casefold():
                return element
        return None

    def _double_auth_public(self, pending: dict) -> dict:
        if pending.get("type") == "totp":
            return {"type": "totp", "message": "Code TOTP requis."}
        return {
            "type": "question",
            "question": pending.get("question") or "",
            "choix": [element.get("libelle") for element in pending.get("choix") or [] if isinstance(element, dict)],
        }

    def _recharger_pending(self) -> None:
        if self._pending:
            return
        pending = self._lire_json(self.chemin_pending())
        if isinstance(pending, dict) and pending.get("type"):
            self._pending = pending
        session = self._lire_json(self.chemin_session())
        if isinstance(session, dict) and session.get("jeton"):
            self.jeton = session.get("jeton")
            self.deux_fa = session.get("deux_fa")
            self.gtk = session.get("gtk")
            self.cookies = dict(session.get("cookies") or {})

    def _sauver_pending(self) -> None:
        if not self._pending:
            self._effacer_pending()
            return
        public = {
            "type": self._pending.get("type"),
            "chaines": self._pending.get("chaines") or 0,
        }
        if self._pending.get("type") == "question":
            public["question"] = self._pending.get("question")
            public["choix"] = self._pending.get("choix")
        self._ecrire_json(self.chemin_pending(), public)

    def _effacer_pending(self) -> None:
        self._supprimer(self.chemin_pending())

    def _sauver_session(self, *, completee: bool) -> None:
        if not self.jeton:
            return
        self._ecrire_json(
            self.chemin_session(),
            {
                "jeton": self.jeton,
                "deux_fa": self.deux_fa,
                "gtk": self.gtk,
                "cookies": self.cookies,
                "compte": self.compte,
                "version": self.version,
                "completee": completee,
            },
        )

    def _effacer_auth(self) -> None:
        self.jeton = None
        self.deux_fa = None
        self.gtk = None
        self.cookies = {}
        self.compte = None
        self._pending = None
        transport = self.transport
        if transport is not None and hasattr(transport, "vider"):
            transport.vider()
        self._effacer_pending()

    def _ecrire_json(self, chemin: Path, contenu: dict) -> None:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        temporaire = chemin.with_suffix(chemin.suffix + ".tmp")
        temporaire.write_text(json.dumps(contenu, ensure_ascii=False, indent=2), encoding="utf-8")
        temporaire.replace(chemin)

    def _lire_json(self, chemin: Path) -> dict | None:
        if not chemin.exists():
            return None
        try:
            contenu = json.loads(chemin.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        return contenu if isinstance(contenu, dict) else None

    def _supprimer(self, chemin: Path) -> None:
        if chemin.exists():
            chemin.unlink()
