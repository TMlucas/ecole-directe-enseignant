"""Crée le fichier d'identifiants s'il manque, puis les configurations des assistants."""

from __future__ import annotations

import getpass
import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def nom_installateur() -> str:
    if sys.platform == "win32":
        return "installer.bat"
    if sys.platform == "darwin":
        return "installer.command"
    return "installer.sh"


def python_du_projet() -> Path:
    windows = RACINE / ".venv" / "Scripts" / "python.exe"
    unix = RACINE / ".venv" / "bin" / "python"
    python = windows if windows.is_file() else unix
    if not python.is_file():
        raise SystemExit(
            "L'installation Python du dossier est incomplète. Relancez " + nom_installateur() + "."
        )
    return python


def chemin_claude() -> Path | None:
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA", "")
        if not appdata:
            return None
        return Path(appdata) / "Claude" / "claude_desktop_config.json"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    return Path.home() / ".config" / "Claude" / "claude_desktop_config.json"


def bloc_serveur() -> dict:
    return {
        "command": str(python_du_projet()),
        "args": ["-m", "ed_mcp"],
        "cwd": str(RACINE),
    }


def texte_toml(valeur: str) -> str:
    return "'" + valeur.replace("'", "''") + "'"


def ecrire_texte(chemin: Path, contenu: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(contenu, encoding="utf-8")


def poser_si_absent(destination: Path, contenu: str, copie: Path) -> None:
    if destination.exists():
        print(f"Déjà présent, non modifié : {destination}")
        print(f"Ajoutez le bloc copié dans {copie}")
        return
    ecrire_texte(destination, contenu)
    print(f"Configuration créée : {destination}")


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
        print("Identifiant ou mot de passe vide. Relancez " + nom_installateur() + " pour réessayer.")
        return
    ecrire(chemin, {"identifiant": identifiant, "motdepasse": mot_de_passe})
    print(f"Identifiants enregistrés : {chemin}")


def main() -> None:
    donnees = Path.home() / ".ecoledirecte-enseignant"
    donnees.mkdir(exist_ok=True)
    preparer_identifiants(donnees / "credentials.json")

    serveur = bloc_serveur()
    config = {"mcpServers": {"ecole-directe": serveur}}
    copie = RACINE / "configuration-mcp.json"
    ecrire(copie, config)

    cursor = RACINE / ".cursor" / "mcp.json"
    if cursor.exists():
        print(f"Cursor ou Grok Build est déjà configuré : {cursor}")
    else:
        ecrire(cursor, config)
        print(f"Configuration Cursor et Grok Build créée : {cursor}")

    claude = chemin_claude()
    if claude is not None:
        if claude.exists():
            print(f"Claude a déjà une configuration : {claude}")
            print("Ouvrez ce fichier et ajoutez-y ecole-directe, comme expliqué dans le README.")
        else:
            ecrire(claude, config)
            print(f"Configuration Claude créée : {claude}")

    python = texte_toml(str(python_du_projet()))
    dossier = texte_toml(str(RACINE))
    chatgpt = (
        '[mcp_servers."ecole-directe"]\n'
        f"command = {python}\n"
        'args = ["-m", "ed_mcp"]\n'
        f"cwd = {dossier}\n"
        "\n"
        '[mcp_servers."ecole-directe".env]\n'
        f"PYTHONPATH = {dossier}\n"
    )
    mistral = (
        "[[mcp_servers]]\n"
        'name = "ecole-directe"\n'
        'transport = "stdio"\n'
        f"command = {python}\n"
        'args = ["-m", "ed_mcp"]\n'
        "startup_timeout_sec = 30\n"
        "tool_timeout_sec = 120\n"
        f"env = {{ PYTHONPATH = {dossier} }}\n"
    )
    grok = (
        '[mcp_servers."ecole-directe"]\n'
        f"command = {python}\n"
        'args = ["-m", "ed_mcp"]\n'
        "startup_timeout_sec = 30\n"
        "\n"
        '[mcp_servers."ecole-directe".env]\n'
        f"PYTHONPATH = {dossier}\n"
    )
    gemini = {
        "mcpServers": {
            "ecole-directe": {
                **serveur,
                "env": {"PYTHONPATH": str(RACINE)},
                "timeout": 120000,
            }
        }
    }

    copie_chatgpt = RACINE / "configuration-chatgpt.toml"
    copie_mistral = RACINE / "configuration-mistral.toml"
    copie_grok = RACINE / "configuration-grok.toml"
    copie_gemini = RACINE / "configuration-gemini.json"
    ecrire_texte(copie_chatgpt, chatgpt)
    ecrire_texte(copie_mistral, mistral)
    ecrire_texte(copie_grok, grok)
    ecrire(copie_gemini, gemini)

    print()
    poser_si_absent(Path.home() / ".codex" / "config.toml", chatgpt, copie_chatgpt)
    poser_si_absent(Path.home() / ".vibe" / "config.toml", mistral, copie_mistral)
    poser_si_absent(Path.home() / ".grok" / "config.toml", grok, copie_grok)
    poser_si_absent(Path.home() / ".gemini" / "settings.json", json.dumps(gemini, ensure_ascii=False, indent=2) + "\n", copie_gemini)

    print()
    print("Les modèles à copier sont dans le dossier du programme :")
    print(copie)
    print(copie_chatgpt)
    print(copie_mistral)
    print(copie_grok)
    print(copie_gemini)
    print()
    print("Fermez complètement l'assistant, puis rouvrez-le.")
    print("Première phrase à essayer : Connecte-toi à École Directe et donne-moi l'emploi du temps de la semaine.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(1)
