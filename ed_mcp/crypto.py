"""Chiffrement RSA du mot de passe, uniquement si le serveur envoie une clé."""

from __future__ import annotations

import base64

from Crypto.Cipher import PKCS1_v1_5
from Crypto.PublicKey import RSA

from ed_mcp.client_erreur import EdErreur


def chiffrer_mot_de_passe(mot_de_passe: str, cle_rsa: str) -> str:
    pem = cle_rsa.strip()
    if "BEGIN PUBLIC KEY" not in pem:
        pem = f"-----BEGIN PUBLIC KEY-----\n{pem}\n-----END PUBLIC KEY-----"
    try:
        cle = RSA.import_key(pem)
        chiffre = PKCS1_v1_5.new(cle).encrypt(mot_de_passe.encode("utf-8"))
    except Exception as exc:
        raise EdErreur("Impossible de chiffrer le mot de passe avec la clé RSA reçue.") from exc
    return base64.b64encode(chiffre).decode("ascii")
