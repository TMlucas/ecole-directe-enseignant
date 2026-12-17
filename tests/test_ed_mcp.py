import base64
import json
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs

from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5

from ed_mcp.captures import enregistrer_fixture, preparer_fixture
from ed_mcp.client import ClientEd
from ed_mcp.crypto import chiffrer_mot_de_passe
from ed_mcp.ecriture import executer_ecriture, importer_capture
from ed_mcp.http import ReponseHttp
from ed_mcp.normalize import normaliser_appreciations, normaliser_catalogue, normaliser_cours, normaliser_notes
from ed_mcp.pratique import appliquer_appel, appliquer_cahier, bilan_notes, corps_message
from ed_mcp.routes import annee_scolaire, cahier_ecriture_url, code_matiere, devoirs_url, emploi_du_temps_url, messages_url, notes_url
from ed_mcp.saisie import appliquer_appreciations, appliquer_notes, resoudre_cible


def b64(texte: str) -> str:
    return base64.b64encode(texte.encode("utf-8")).decode("ascii")


class FauxTransport:
    def __init__(self, reponses: list[ReponseHttp]) -> None:
        self.reponses = list(reponses)
        self.appels: list[tuple] = []

    def vider(self) -> None:
        pass

    def installer_cookies(self, cookies: dict) -> None:
        pass

    def get(self, url: str, headers: dict) -> ReponseHttp:
        self.appels.append(("GET", url, headers, None))
        return self.reponses.pop(0)

    def post(self, url: str, corps: str, headers: dict) -> ReponseHttp:
        self.appels.append(("POST", url, headers, corps))
        return self.reponses.pop(0)

    def post_octets(self, url: str, corps: str, headers: dict) -> tuple[int, dict, bytes]:
        self.appels.append(("POST", url, headers, corps))
        reponse_http = self.reponses.pop(0)
        return reponse_http.status, reponse_http.headers, (reponse_http.texte or "").encode("utf-8")


def reponse(charge: dict, **headers: str) -> ReponseHttp:
    return ReponseHttp(200, {cle.lower(): valeur for cle, valeur in headers.items()}, {}, json.dumps(charge))


def corps_envoye(appel) -> dict:
    return json.loads(parse_qs(appel[3])["data"][0])


class CryptoTest(unittest.TestCase):
    def test_chiffrement_rsa_est_reversible(self) -> None:
        cle = RSA.generate(2048)
        publique = cle.publickey().export_key().decode("ascii")
        chiffre = chiffrer_mot_de_passe("bonjour", publique)
        clair = PKCS1_v1_5.new(cle).decrypt(base64.b64decode(chiffre), b"echec")
        self.assertEqual(clair, b"bonjour")


class RoutesTest(unittest.TestCase):
    def test_annee_scolaire_decembre_2026(self) -> None:
        self.assertEqual(annee_scolaire(date(2026, 12, 17)), "2026-2027")
        self.assertEqual(annee_scolaire(date(2026, 8, 1)), "2025-2026")

    def test_prefixe_enseignant_et_messagerie_personnel(self) -> None:
        self.assertIn("/v3/P/12/emploidutemps.awp", emploi_du_temps_url(12, "P", "4.101.4"))
        self.assertIn("apip.ecoledirecte.com", emploi_du_temps_url(12, "P"))
        self.assertIn("/personnels/4/messages.awp", messages_url(4, "A", version="4.101.4"))
        self.assertIn("MATHS%C2%A4", notes_url(1, "classe", 8, "A001", "MATHS", version="4.101.4"))
        self.assertEqual(code_matiere("A/B", "C+D"), "A" + "_" * 15 + "B¤C" + "P" * 15 + "D")
        self.assertIn("verbe=post", notes_url(1, "C", 8, "A001", "MATHS", verbe="post"))
        self.assertIn("/devoirs/4.awp?verbe=put", devoirs_url(1, "C", 8, "A001", "MATHS", devoir_id=4, verbe="put"))
        self.assertIn("/cahierdetexte/afaire/", cahier_ecriture_url("afaire", "2°3", "PH-CH", "2026-12-17"))


class NormalizeTest(unittest.TestCase):
    def test_cours_et_catalogue_et_notes(self) -> None:
        cours = normaliser_cours(
            [{"start_date": "2026-09-07 08:00", "text": "Maths", "classe": "2nde 4", "salle": "12"}]
        )
        self.assertEqual(cours[0]["matiere"], "Maths")
        catalogue = normaliser_catalogue(
            [
                {
                    "libelle": "Lycée",
                    "classes": [
                        {
                            "id": 3,
                            "code": "2ND4",
                            "libelle": "2nde 4",
                            "periodes": [{"codePeriode": "A001", "periode": "Trimestre 1"}],
                            "matieres": [{"code": "MATHS", "libelle": "Mathématiques"}],
                        }
                    ],
                }
            ]
        )
        self.assertEqual(catalogue["classes"][0]["periodes"][0]["code"], "A001")
        notes = normaliser_notes(
            {
                "devoirs": [{"id": 5, "libelle": "Contrôle", "date": "2026-10-01", "coef": 2, "noteSur": 20}],
                "eleves": [
                    {
                        "eleve": {"id": 9, "prenom": "Camille", "nom": "Martin", "photo": "secret"},
                        "devoirs": {"5": {"idDevoir": 5, "note": "14"}},
                    }
                ],
            }
        )
        self.assertEqual(notes["effectif"], 1)
        self.assertNotIn("photo", notes["eleves"][0])
        self.assertEqual(notes["eleves"][0]["notes"][0]["note"], "14")

    def test_appreciation_base64(self) -> None:
        charge = normaliser_appreciations(
            {
                "eleves": [
                    {
                        "eleve": {"id": 1, "prenom": "Sam", "nom": "Lee"},
                        "periodes": [
                            {
                                "code": "A001",
                                "appreciations": [{"code": "APP", "contenu": b64("Travail sérieux.")}],
                            }
                        ],
                    }
                ]
            },
            "A001",
        )
        self.assertEqual(charge["eleves"][0]["appreciations"][0]["texte"], "Travail sérieux.")


class AuthTest(unittest.TestCase):
    def setUp(self) -> None:
        self.repertoire = Path(self.id().replace(".", "_"))
        self.repertoire.mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: self._nettoyer(self.repertoire))
        (self.repertoire / "credentials.json").write_text(
            json.dumps({"identifiant": "prof", "motdepasse": "s3cret-phrase"}),
            encoding="utf-8",
        )

    def _nettoyer(self, chemin: Path) -> None:
        if not chemin.exists():
            return
        for enfant in chemin.iterdir():
            if enfant.is_file():
                enfant.unlink()
        chemin.rmdir()

    def test_login_et_session_sans_mot_de_passe(self) -> None:
        transport = FauxTransport(
            [
                ReponseHttp(200, {}, {"GTK": "gtk-1"}, ""),
                reponse(
                    {
                        "code": 200,
                        "token": "jeton-session",
                        "data": {
                            "accounts": [
                                {
                                    "id": 7,
                                    "typeCompte": "P",
                                    "prenom": "Ada",
                                    "nom": "Lovelace",
                                    "main": True,
                                    "profile": {"classes": [{"id": 3, "code": "2ND4", "libelle": "2nde 4"}]},
                                }
                            ]
                        },
                    }
                ),
            ]
        )
        client = ClientEd(self.repertoire, transport, version="4.101.4")
        etat = client.connexion()
        self.assertTrue(etat["connecte"])
        self.assertNotIn("token", etat)
        self.assertEqual(etat["compte"]["id"], 7)
        envoye = corps_envoye(transport.appels[1])
        self.assertEqual(envoye["motdepasse"], "s3cret-phrase")
        self.assertEqual(transport.appels[1][2]["X-GTK"], "gtk-1")
        session = (self.repertoire / "session.json").read_text(encoding="utf-8")
        self.assertIn("jeton-session", session)
        self.assertNotIn("s3cret-phrase", session)
        self.assertNotIn("motdepasse", session)

    def test_mot_de_passe_chiffre_si_cle_rsa(self) -> None:
        cle = RSA.generate(2048)
        transport = FauxTransport(
            [
                reponse({"data": {"rsa_public_key": cle.publickey().export_key().decode("ascii")}}),
                reponse({"code": 505, "message": "non"}),
            ]
        )
        client = ClientEd(self.repertoire, transport, version="4.101.4")
        etat = client.connexion()
        self.assertFalse(etat["connecte"])
        self.assertNotIn("s3cret-phrase", transport.appels[1][3])

    def test_question_secrete_puis_session(self) -> None:
        transport = FauxTransport(
            [
                ReponseHttp(200, {}, {"GTK": "gtk-1"}, ""),
                reponse({"code": 250, "token": "jeton-intermediaire", "data": {"totp": False}}),
                reponse({"code": 200, "data": {"question": b64("Dans quelle ville ?"), "propositions": [b64("Lyon")]}}),
                reponse({"code": 200, "data": {"cn": "question-1", "cv": "preuve"}}),
                ReponseHttp(200, {}, {"GTK": "gtk-2"}, ""),
                reponse(
                    {
                        "code": 200,
                        "token": "jeton-final",
                        "data": {"accounts": [{"id": 7, "typeCompte": "P", "prenom": "Ada", "nom": "Lovelace"}]},
                    }
                ),
            ]
        )
        client = ClientEd(self.repertoire, transport, version="4.101.4")
        etat = client.connexion()
        self.assertEqual(etat["double_auth"]["choix"], ["Lyon"])
        suite = client.repondre_double_auth("1")
        self.assertTrue(suite["connecte"])
        self.assertFalse((self.repertoire / "pending.json").exists())
        self.assertNotIn("preuve", json.dumps(suite))


class EcritureTest(unittest.TestCase):
    def test_sans_capture_rien_n_est_envoye(self) -> None:
        repertoire = Path(self.id().replace(".", "_"))
        repertoire.mkdir()
        self.addCleanup(lambda: self._vider(repertoire))
        client = ClientEd(repertoire, FauxTransport([]))
        resultat = executer_ecriture(client, "envoyer_message", "", False, {})
        self.assertFalse(resultat["ok"])
        self.assertFalse(resultat["enregistrement"])
        self.assertEqual(client.transport.appels, [])

    def test_confirmation_exige_le_recapitulatif_puis_envoie(self) -> None:
        repertoire = Path(self.id().replace(".", "_"))
        repertoire.mkdir()
        self.addCleanup(lambda: self._vider(repertoire))
        enregistrer_fixture(
            repertoire,
            "envoyer_message",
            "https://apip.ecoledirecte.com/v3/enseignants/1/messages.awp?verbe=post&v=4&token=secret",
            {"note": "10", "token": "SECRET", "X-Token": "abc"},
        )
        fixture = json.loads((repertoire / "fixtures" / "envoyer_message.json").read_text(encoding="utf-8"))
        self.assertNotIn("token", fixture["corps"])
        self.assertIn("{teacherId}", fixture["url"])
        self.assertNotIn("token=", fixture["url"])
        transport = FauxTransport([reponse({"code": 200, "token": "rotation", "data": {"eleves": []}})])
        client = ClientEd(repertoire, transport)
        client.compte = {"id": 9, "type_compte": "P"}
        client.jeton = "deja"
        apercu = executer_ecriture(
            client,
            "envoyer_message",
            json.dumps({"note": "15"}),
            False,
            {"destinataires": "la classe", "objet": "Devoir"},
        )
        self.assertFalse(apercu["enregistrement"])
        self.assertEqual(transport.appels, [])
        refuse = executer_ecriture(client, "envoyer_message", json.dumps({"note": "15"}), True, {})
        self.assertFalse(refuse["enregistrement"])
        self.assertEqual(transport.appels, [])
        envoi = executer_ecriture(
            client,
            "envoyer_message",
            json.dumps({"note": "15"}),
            True,
            {"destinataires": "la classe", "objet": "Devoir"},
        )
        self.assertTrue(envoi["ok"])
        self.assertEqual(len(transport.appels), 1)
        self.assertIn("/enseignants/9/", transport.appels[0][1])
        self.assertEqual(corps_envoye(transport.appels[0])["note"], "15")
        self.assertNotIn("data", envoi)

    def test_hote_refuse(self) -> None:
        with self.assertRaises(ValueError):
            preparer_fixture("https://exemple.test/notes", {"note": "1"})

    def _vider(self, chemin: Path) -> None:
        for enfant in sorted(chemin.rglob("*"), reverse=True):
            if enfant.is_file():
                enfant.unlink()
            else:
                enfant.rmdir()
        chemin.rmdir()


def _catalogue() -> dict:
    return {
        "etablissements": [
            {
                "niveaux": [
                    {
                        "classes": [
                            {
                                "id": 72,
                                "code": "2°3",
                                "libelle": "2.3",
                                "typeEntity": "C",
                                "periodes": [
                                    {
                                        "codePeriode": "A001",
                                        "libelle": "Semestre 1",
                                        "matieres": [{"code": "PH-CH", "libelle": "Physique-Chimie"}],
                                    },
                                    {
                                        "codePeriode": "A001R001",
                                        "libelle": "Relevé 1",
                                        "matieres": [{"code": "PH-CH", "libelle": "Physique-Chimie"}],
                                    },
                                ],
                            }
                        ]
                    }
                ]
            }
        ]
    }


def _grille() -> dict:
    return {
        "devoirs": [
            {
                "id": 11,
                "libelle": "DS-S1",
                "coef": 2,
                "date": "2026-10-01",
                "noteSur": 20,
                "idPeriode": "A001",
                "codeMatiere": "PH-CH",
                "readOnly": False,
            },
            {"id": 12, "libelle": "Verrou", "readOnly": True},
        ],
        "eleves": [
            {
                "eleve": {"id": 1, "nom": "Alario", "prenom": "Léon", "particule": ""},
                "devoirs": {"11": {"idNote": 9, "idDevoir": 11, "note": "10", "noteSur": 20}},
            },
            {"eleve": {"id": 2, "nom": "Colas", "prenom": "Solal"}, "devoirs": {}},
        ],
    }


class SaisieTest(unittest.TestCase):
    def test_resoudre_et_appliquer_les_notes(self) -> None:
        cible = resoudre_cible(_catalogue(), "seconde 3", "semestre 1", "physique")
        self.assertEqual(cible["entite_id"], 72)
        self.assertEqual(cible["periode"], "A001")
        self.assertEqual(cible["matiere"], "PH-CH")
        corps, differences = appliquer_notes(
            _grille(),
            [{"eleve": "Léon Alario", "devoir": "DS-S1", "note": "16,5"}, {"eleve": "2", "devoir": "11", "note": "abs"}],
        )
        self.assertEqual([devoir["id"] for devoir in corps["devoirs"]], [11])
        alario = corps["devoirs"][0]["eleves"][0]
        colas = corps["devoirs"][0]["eleves"][1]
        self.assertEqual(alario["devoirs"][0]["note"], "16.5")
        self.assertEqual(colas["devoirs"][0]["note"], "abs")
        self.assertEqual(differences[1]["avant"], "")
        with self.assertRaises(ValueError):
            appliquer_notes(_grille(), [{"eleve": "Alario Léon", "devoir": "Verrou", "note": "1"}])

    def test_appreciations_encodees_et_limite(self) -> None:
        data = {
            "parametrage": {
                "saisieAppreciationClasse": True,
                "appreciations": [{"code": "APP1", "libelle": "Appréciations", "nbMaxCaracteres": 10}],
            },
            "eleves": [
                {
                    "eleve": {"id": 1, "nom": "Alario", "prenom": "Léon"},
                    "periodes": [
                        {
                            "code": "A001",
                            "position": 3,
                            "positionSSMat": 1,
                            "appreciations": [{"code": "APP1", "libelle": "Appréciations", "contenu": b64("Bien")}],
                        }
                    ],
                }
            ],
            "classe": {"periodes": [{"code": "A001", "appreciationGenerale": b64("Groupe sérieux")}]},
        }
        corps, differences = appliquer_appreciations(data, "A001", [{"eleve": "Alario Léon", "texte": "Très bien"}])
        self.assertEqual(corps["eleves"][0]["position"], 3)
        self.assertEqual(
            base64.b64decode(corps["eleves"][0]["appreciations"][0]["contenu"]).decode("utf-8"),
            "Très bien",
        )
        self.assertEqual(corps["appreciationClasse"]["contenu"], b64("Groupe sérieux"))
        self.assertEqual(differences[0]["avant"], "Bien")
        with self.assertRaises(ValueError):
            appliquer_appreciations(data, "A001", [{"eleve": "Alario Léon", "texte": "beaucoup trop long"}])

    def test_apercu_puis_confirmation(self) -> None:
        repertoire = Path(self.id().replace(".", "_"))
        repertoire.mkdir()
        self.addCleanup(lambda: EcritureTest._vider(EcritureTest(), repertoire))
        catalogue = reponse({"code": 200, "data": _catalogue()})
        grille = reponse({"code": 200, "data": _grille()})
        transport = FauxTransport([catalogue, grille])
        client = ClientEd(repertoire, transport, version="4.101.4")
        client.compte = {"id": 9, "type_compte": "P"}
        client.jeton = "deja"
        apercu = client.saisir_notes(
            "2de 3",
            "A001",
            "PH-CH",
            [{"eleve": "Alario Léon", "devoir": "DS-S1", "note": 16}],
            False,
        )
        self.assertFalse(apercu["enregistrement"])
        self.assertEqual(apercu["recapitulatif"]["modifications"][0]["apres"], "16")
        self.assertEqual(len(transport.appels), 2)
        self.assertNotIn("verbe=post", transport.appels[1][1])
        transport.reponses = [catalogue, grille, reponse({"code": 200, "data": {}})]
        envoi = client.saisir_notes(
            "2de 3",
            "A001",
            "PH-CH",
            [{"eleve": "Alario Léon", "devoir": "DS-S1", "note": 16}],
            True,
        )
        self.assertTrue(envoi["enregistrement"])
        self.assertIn("/enseignants/9/C/72/periodes/A001/", transport.appels[4][1])
        self.assertIn("verbe=post", transport.appels[4][1])
        self.assertEqual(corps_envoye(transport.appels[4])["devoirs"][0]["eleves"][0]["devoirs"][0]["note"], "16")
        self.assertNotIn("data", envoi)

    def test_capture_refusee_pour_la_saisie(self) -> None:
        client = ClientEd(Path("."), FauxTransport([]))
        resultat = importer_capture(client, "saisir_notes", "https://apip.ecoledirecte.com/v3/x", "{}")
        self.assertFalse(resultat["ok"])
        self.assertIn("native", resultat["erreur"])


class PratiqueTest(unittest.TestCase):
    def test_bilan_et_appel_et_message(self) -> None:
        bilan = bilan_notes(_grille())
        self.assertEqual(bilan["eleves"][0]["moyenne_sur_20"], 10)
        self.assertIn("DS-S1", bilan["eleves"][1]["manquantes"])
        self.assertEqual(len(bilan["devoirs"]), 1)
        eleves, differences = appliquer_appel(
            {"eleves": [{"id": 1, "nom": "Alario", "prenom": "Léon", "isAbsent": False}, {"id": 2, "nom": "Colas", "prenom": "Solal", "dispense": True}]},
            ["Alario Léon"],
            [],
        )
        self.assertTrue(eleves[0]["isAbsent"])
        self.assertEqual(differences[0]["apres"], "absent")
        with self.assertRaises(ValueError):
            appliquer_appel({"eleves": [{"id": 2, "nom": "Colas", "prenom": "Solal", "dispense": True}]}, ["Colas Solal"], [])
        corps = corps_message(9, "P", "2026-2027", "Contrôle", "Bonjour\nà demain", [{"id": 3, "role": "E", "nom": "Martin", "prenom": "Camille"}])
        self.assertEqual(base64.b64decode(corps["message"]["content"]).decode("utf-8"), "Bonjour<br>à demain")
        self.assertEqual(corps["message"]["groupesDestinataires"][0]["destinataires"][0]["type"], "E")

    def test_cahier_et_devoir_et_message_sans_ecriture_reelle(self) -> None:
        slot = {
            "date": "2026-12-17",
            "entityCode": "2°3",
            "entityLibelle": "2.3",
            "matiereCode": "PH-CH",
            "start_date": "2026-12-17 08:00",
            "aFaire": {"contenu": b64("Ancien")},
        }
        corps, difference = appliquer_cahier(slot, "afaire", "Nouveau")
        self.assertEqual(difference["avant"], "Ancien")
        self.assertEqual(base64.b64decode(corps["aFaire"]["contenu"]).decode("utf-8"), "Nouveau")
        self.assertTrue(corps["travailAFaire"])
        repertoire = Path(self.id().replace(".", "_"))
        repertoire.mkdir()
        self.addCleanup(lambda: EcritureTest._vider(EcritureTest(), repertoire))
        catalogue = reponse({"code": 200, "data": _catalogue()})
        transport = FauxTransport([catalogue])
        client = ClientEd(repertoire, transport, version="4.101.4")
        client.compte = {"id": 9, "type_compte": "P", "nom": "Martin", "prenom": "Ada"}
        client.jeton = "deja"
        apercu = client.creer_devoir("seconde 3", "semestre 1", "physique", "DS", "2026-12-18", 2, 20, False, False)
        self.assertFalse(apercu["enregistrement"])
        self.assertEqual(len(transport.appels), 1)
        transport.reponses = [catalogue, reponse({"code": 200, "data": {"id": 8}})]
        envoi = client.creer_devoir("seconde 3", "semestre 1", "physique", "DS", "2026-12-18", 2, 20, False, True)
        self.assertTrue(envoi["enregistrement"])
        self.assertIn("/devoirs.awp?verbe=post", transport.appels[-1][1])
        self.assertEqual(corps_envoye(transport.appels[-1])["devoir"]["libelle"], "DS")
        self.assertNotIn("eleves", corps_envoye(transport.appels[-1])["devoir"])
        transport.appels.clear()
        transport.reponses = [reponse({"code": 200, "data": {"id": 1}})]
        message = client.envoyer_message(
            [{"id": 3, "role": "E", "nom": "Martin", "prenom": "Camille"}],
            "Contrôle",
            "Bonjour",
            True,
        )
        self.assertTrue(message["enregistrement"])
        self.assertEqual(len(transport.appels), 1)
        self.assertIn("/messages.awp?verbe=post", transport.appels[0][1])

    def test_lecture_conserve_le_message_non_lu(self) -> None:
        repertoire = Path(self.id().replace(".", "_"))
        repertoire.mkdir()
        self.addCleanup(lambda: EcritureTest._vider(EcritureTest(), repertoire))
        transport = FauxTransport(
            [
                reponse({"code": 200, "data": {"id": 5, "subject": "Info", "content": b64("Salut"), "files": [{"id": 9, "libelle": "enonce.pdf", "type": "FICHIER"}]}}),
                reponse({"code": 200, "data": {}}),
            ]
        )
        client = ClientEd(repertoire, transport, version="4.101.4")
        client.compte = {"id": 9, "type_compte": "P"}
        client.jeton = "deja"
        resultat = client.lire_message(5, conserver_non_lu=True)
        self.assertEqual(resultat["message"]["fichiers"][0]["libelle"], "enonce.pdf")
        self.assertTrue(resultat["message"]["non_lu_conserve"])
        self.assertEqual(corps_envoye(transport.appels[1])["action"], "marquerCommeNonLu")
        self.assertEqual(corps_envoye(transport.appels[1])["ids"], [5])


    def test_appel_envoie_la_liste_du_creneau(self) -> None:
        repertoire = Path(self.id().replace(".", "_"))
        repertoire.mkdir()
        self.addCleanup(lambda: EcritureTest._vider(EcritureTest(), repertoire))
        eleves = {
            "code": 200,
            "data": {"eleves": [{"id": 1, "nom": "Alario", "prenom": "Léon", "isAbsent": False, "isEnRetard": False}]},
        }
        transport = FauxTransport(
            [
                reponse({"code": 200, "data": _catalogue()}),
                reponse(eleves),
                reponse({"code": 200, "data": {"dateHeure": "2026-12-17 08:05"}}),
            ]
        )
        client = ClientEd(repertoire, transport, version="4.101.4")
        client.compte = {"id": 9, "type_compte": "P"}
        client.jeton = "deja"
        envoi = client.saisir_appel("2de 3", "2026-12-17", "08:00", "09:00", ["Alario Léon"], [], True)
        self.assertTrue(envoi["enregistrement"])
        self.assertIn("/classes/72/eleves.awp", transport.appels[1][1])
        self.assertEqual(corps_envoye(transport.appels[1])["heureDebut"], "08:00")
        self.assertIn("/appel/horaires/", transport.appels[2][1])
        self.assertTrue(corps_envoye(transport.appels[2])["eleves"][0]["isAbsent"])


class ScriptTest(unittest.TestCase):
    def test_edt_ne_contient_plus_d_identifiants(self) -> None:
        source = Path("edt.py").read_text(encoding="utf-8")
        self.assertNotIn("ltachen", source)
        self.assertNotIn("PASSWORD", source)
        self.assertNotIn("USERNAME", source)


if __name__ == "__main__":
    unittest.main()
