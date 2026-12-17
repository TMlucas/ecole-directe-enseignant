"""Emploi du temps de la semaine, avec les identifiants lus hors du code."""

from __future__ import annotations

import datetime
import sys

from ed_mcp.client import ClientEd
from ed_mcp.client_erreur import EdErreur


def semaine(aujourd_hui: datetime.date | None = None) -> tuple[str, str]:
    jour = aujourd_hui or datetime.date.today()
    lundi = jour - datetime.timedelta(days=jour.weekday())
    dimanche = lundi + datetime.timedelta(days=6)
    return lundi.isoformat(), dimanche.isoformat()


def main() -> int:
    client = ClientEd()
    try:
        etat = client.connexion()
    except EdErreur as exc:
        print(exc, file=sys.stderr)
        return 1
    if not etat.get("connecte"):
        print(etat.get("erreur") or etat.get("double_auth") or "Connexion incomplète.", file=sys.stderr)
        return 1
    debut, fin = semaine()
    try:
        agenda = client.emploi_du_temps(debut, fin)
    except EdErreur as exc:
        print(exc, file=sys.stderr)
        return 1
    if not agenda.get("ok"):
        print(agenda.get("erreur") or "Emploi du temps indisponible.", file=sys.stderr)
        return 1
    cours = agenda.get("cours") or []
    print(f"{len(cours)} cours du {debut} au {fin} :")
    for seance in cours:
        print(
            f" - [{seance.get('debut')}] {seance.get('matiere')} "
            f"({seance.get('classe')}) - Salle : {seance.get('salle')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
