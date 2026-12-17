"""Crée le fichier d'identifiants s'il manque, puis la configuration Claude et Cursor."""

from __future__ import annotations

import getpass
import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def bloc_serveur() -> dict:
    windows = RACINE / ".venv" / "Scripts" / "python.exe"
    unix = RACINE / ".venv" / "bin" / "python"
    python = windows if windows.is_file() else unix
    if not python.is_file():
        raise SystemExit("L'installation Python du dossier est incomplète. Relancez installer.bat.")
    return {
        "command": str(python),
        "args": ["-m", "ed_mcp"],
        "cwd": str(RACINE),
    }


def ecrire(chemin: Path, contenu: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(contenu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def preparer_identifiants(chemin: Path) -> None:
    if chemin.exists():
        print(f"Identifiants déjà en place : {chemin}")
        print("Ce fichier n'a pas été modifié.")
        return
    print()
    print("Saisissez le même identifiant et le même mot de passe que sur le site École Directe.")
    print("Ils restent dans un fichier de cet ordinateur.")
    identifiant = input("Identifiant : ").strip()
    mot_de_passe = getpass.getpass("Mot de passe (il ne s'affiche pas) : ")
    if not identifiant or not mot_de_passe:
        print("Identifiant ou mot de passe vide. Relancez installer.bat pour réessayer.")
        return
    ecrire(chemin, {"identifiant": identifiant, "motdepasse": mot_de_passe})
    print(f"Identifiants enregistrés : {chemin}")


def main() -> None:
    donnees = Path.home() / ".ecoledirecte-enseignant"
    donnees.mkdir(exist_ok=True)
    preparer_identifiants(donnees / "credentials.json")

    config = {"mcpServers": {"ecole-directe": bloc_serveur()}}
    copie = RACINE / "configuration-mcp.json"
    ecrire(copie, config)

    cursor = RACINE / ".cursor" / "mcp.json"
    if cursor.exists():
        print(f"Cursor est déjà configuré : {cursor}")
    else:
        ecrire(cursor, config)
        print(f"Configuration Cursor créée : {cursor}")

    appdata = os.environ.get("APPDATA", "")
    if appdata:
        claude = Path(appdata) / "Claude" / "claude_desktop_config.json"
        if claude.exists():
            print(f"Claude a déjà une configuration : {claude}")
            print("Ouvrez ce fichier et ajoutez-y ecole-directe, comme expliqué dans le README.")
        else:
            ecrire(claude, config)
            print(f"Configuration Claude créée : {claude}")

    print()
    print("Une copie de la configuration se trouve ici :")
    print(copie)
    print()
    print("Fermez complètement Claude ou Cursor, puis rouvrez-le.")
    print("Première phrase à essayer : Connecte-toi à École Directe et donne-moi l'emploi du temps de la semaine.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(1)
