# École Directe pour les enseignants

Ce programme permet à [Claude](https://claude.ai/download) ou à [Cursor](https://cursor.com) de consulter votre espace enseignant École Directe, et d'y écrire lorsque vous le demandez.

Vous posez vos questions en français, comme à un collègue. Par exemple : « Donne-moi l'emploi du temps de la semaine » ou « Quelles sont les notes de la seconde 3 en physique-chimie ? »

Le programme parle à **votre vrai compte**, le même que sur [ecoledirecte.com](https://www.ecoledirecte.com). Une note enregistrée, un message envoyé, un appel validé ou un devoir ajouté au cahier de textes apparaît sur le site.

Ce n'est pas un outil officiel d'École Directe. Si le site change, une mise à jour du programme peut être nécessaire.

## Ce que vous pouvez lui demander

- l'emploi du temps d'une période ;
- les classes, les périodes et les matières du carnet de notes ;
- les notes, les moyennes et les notes manquantes ;
- les appréciations ;
- le cahier de textes : le travail à faire et le contenu de la séance ;
- la liste des élèves ;
- l'appel, les absences, les retards et les dispenses ;
- les messages reçus ou envoyés, avec leurs pièces jointes.

Il peut aussi **modifier** ces éléments, uniquement après vous avoir montré ce qu'il va écrire :

- saisir ou corriger des notes et des appréciations ;
- créer ou modifier une colonne de devoir ;
- remplir le cahier de textes ;
- faire l'appel ;
- envoyer un message, répondre, joindre un fichier.

Lisez toujours le résumé avant de dire oui. Un oui enregistre les données sur École Directe.

## Ce qu'il vous faut

- un ordinateur Windows 10 ou Windows 11 ;
- le compte **enseignant** que vous utilisez déjà sur École Directe ;
- Claude (application pour ordinateur) ou Cursor.

Un compte famille ou élève ne convient pas.

## 1. Installer Python

Python est le langage qui fait tourner le programme. Vous ne l'écrirez pas.

1. Ouvrez [python.org/downloads](https://www.python.org/downloads/).
2. Téléchargez **Python 3.11** ou une version plus récente.
3. Lancez l'installeur.
4. Sur le premier écran, cochez **Add python.exe to PATH**.
5. Cliquez ensuite sur **Install Now**.

Fermez l'installeur quand il affiche que l'installation est terminée.

## 2. Télécharger ce programme

1. Sur la page GitHub du projet, cliquez sur le bouton vert **Code**.
2. Cliquez sur **Download ZIP**.
3. Ouvrez le fichier téléchargé.
4. Copiez le dossier qu'il contient vers un endroit stable, par exemple `Documents\ecole-directe`.

Gardez ce dossier. Si vous le déplacez plus tard, il faudra refaire l'étape 5.

## 3. Lancer l'installation

1. Ouvrez le dossier copié.
2. Double-cliquez sur **installer.bat**.
3. Si Windows affiche un avertissement, choisissez **Informations complémentaires**, puis **Exécuter quand même**. Ce fichier installe le programme sur votre ordinateur. Il n'envoie pas vos identifiants sur Internet.
4. Laissez la fenêtre ouverte jusqu'à la fin. La première fois, cela peut prendre quelques minutes.

Si la fenêtre dit que Python est introuvable, recommencez l'étape 1 en vérifiant la case **Add python.exe to PATH**, puis relancez `installer.bat`.

## 4. Indiquer vos identifiants

Pendant l'installation, la fenêtre demande l'identifiant et le mot de passe du site École Directe.

- Tapez l'identifiant, puis appuyez sur Entrée.
- Tapez le mot de passe, puis appuyez sur Entrée. Le mot de passe ne s'affiche pas : c'est normal.
- Ces informations sont enregistrées seulement sur cet ordinateur, dans un fichier séparé du programme.

Si le fichier existe déjà, l'installation n'y touche pas.

Pour le retrouver plus tard :

1. Ouvrez l'Explorateur de fichiers.
2. Cliquez dans la barre d'adresse en haut.
3. Collez ceci, puis appuyez sur Entrée :

```text
%USERPROFILE%\.ecoledirecte-enseignant
```

Le fichier s'appelle `credentials.json`. Pour changer le mot de passe, ouvrez-le avec le Bloc-notes. Gardez les guillemets. Le fichier ressemble à ceci, avec vos vraies valeurs à la place :

```json
{
  "identifiant": "votre.identifiant",
  "motdepasse": "votre mot de passe"
}
```

Après une première connexion réussie, une ligne supplémentaire peut apparaître. Laissez-la : elle évite de redemander le code de vérification à chaque fois.

N'envoyez jamais ce fichier par mail, par clé USB partagée, ni dans une conversation avec Claude ou Cursor. Ne le placez pas dans le dossier du programme.

Si votre mot de passe contient un guillemet `"` ou une barre `\`, dites-le à la personne qui vous a transmis le programme avant de modifier le fichier à la main.

## 5. Brancher Claude ou Cursor

L'installation écrit la configuration toute seule quand Claude ou Cursor n'en a pas encore. Vous pouvez alors passer à l'étape 6.

Une copie lisible est aussi créée dans le dossier du programme : `configuration-mcp.json`.

### Claude

1. Installez Claude pour Windows depuis [claude.ai/download](https://claude.ai/download), puis ouvrez-le une fois et fermez-le.
2. Si l'installation a indiqué que Claude avait déjà une configuration, ouvrez l'Explorateur et collez ceci dans la barre d'adresse :

```text
%APPDATA%\Claude
```

3. Ouvrez `claude_desktop_config.json` avec le Bloc-notes.
4. Vous devez y voir un groupe nommé `mcpServers`. Ajoutez `ecole-directe` à l'intérieur, en copiant le bloc du même nom depuis `configuration-mcp.json`.
5. Enregistrez le fichier.
6. Fermez Claude complètement, y compris son icône près de l'horloge, en bas à droite de l'écran. Rouvrez-le.

Si le fichier de Claude n'existait pas, l'installation l'a créé. Fermez simplement Claude et rouvrez-le.

### Cursor

1. Installez Cursor, puis ouvrez le dossier du programme avec **File**, puis **Open Folder**.
2. Si l'installation a créé la configuration, elle est déjà dans ce dossier.
3. Fermez Cursor et rouvrez-le.

Utilisez **soit Claude, soit Cursor** avec ce compte. Les deux en même temps se déconnectent l'un l'autre.

## 6. Première question

Dans une nouvelle conversation, écrivez :

```text
Connecte-toi à École Directe et donne-moi l'emploi du temps de la semaine.
```

L'assistant peut mettre un peu de temps à répondre la première fois. S'il affiche vos cours, l'installation est réussie.

## Exemples à copier

Remplacez la classe, la matière et les dates par les vôtres.

```text
Quelles sont les notes de la seconde 3 en physique-chimie ?
```

```text
Quels élèves n'ont pas encore de note en seconde 3, physique-chimie, ce semestre ?
```

```text
Qu'est-ce que j'ai donné comme devoir à la seconde 3 cette semaine et la semaine dernière ?
```

```text
Résume mes derniers messages reçus.
```

```text
Qui sont les élèves de la seconde 3 ?
```

Pour une action qui modifie École Directe, demandez d'abord un aperçu :

```text
Prépare, sans encore l'enregistrer, le devoir de la seconde 3 pour le lundi 4 janvier 2027 : finir de rédiger la conclusion de la séquence 6. Montre-moi le texte et les heures concernées.
```

Quand le résumé est correct, vous pouvez répondre : « Oui, enregistre. »

Même réflexe pour les notes, les appréciations, l'appel et les messages.

## Code de vérification

École Directe demande parfois un code, comme lorsque vous vous connectez sur le site depuis un nouvel appareil.

- Si c'est le code à 6 chiffres de votre téléphone, envoyez seulement ces 6 chiffres dans la conversation.
- Si c'est une question secrète, répondez comme sur le site.
- N'écrivez pas votre mot de passe dans la conversation. Il est déjà dans le fichier de l'étape 4.

## Problèmes fréquents

**Python est introuvable.**  
Réinstallez Python en cochant **Add python.exe to PATH**. Fermez la fenêtre d'installation, puis relancez `installer.bat`.

**L'assistant dit que les identifiants sont absents.**  
Refaites l'étape 4. Le fichier doit s'appeler exactement `credentials.json` et contenir `identifiant` et `motdepasse`.

**L'assistant dit que la connexion a échoué.**  
Vérifiez l'identifiant et le mot de passe en vous connectant sur le site. Puis corrigez le fichier et reposez la question.

**Claude ou Cursor ne voit pas École Directe.**  
Fermez complètement l'application, y compris l'icône près de l'horloge, puis rouvrez-la. Vérifiez que `configuration-mcp.json` contient trois informations : l'emplacement de `python.exe`, l'argument `-m`, `ed_mcp`, et le dossier du programme.

**Deux heures de la même matière le même jour.**  
Précisez l'heure dans votre demande, par exemple « le lundi 4 janvier, de 8 h 55 à 10 h 40 ». Sans l'heure, le programme peut refuser d'écrire pour éviter de modifier le mauvais cours.

**Le mot de passe a changé sur le site.**  
Modifiez `motdepasse` dans `credentials.json`, enregistrez, puis reposez votre question.

**Vous avez déplacé le dossier du programme.**  
Relancez `installer.bat`. Il met à jour la configuration avec le nouvel emplacement.

## Limites

- Le programme ne supprime pas une colonne de notes.
- Il ne crée pas un cours qui n'est pas déjà dans l'emploi du temps. Le cahier de textes se remplit sur un cours existant.
- Les notes spéciales reconnues sont `abs`, `disp`, `ne` et `ea`.
- Ouvrir un message reçu peut le marquer comme lu. Vous pouvez demander de le laisser non lu.
- Une pièce jointe envoyée ne doit pas dépasser 20 Mo.

## Mettre à jour

1. Téléchargez à nouveau le ZIP depuis GitHub.
2. Copiez les fichiers dans **le même dossier** qu'avant, en remplaçant les anciens.
3. Double-cliquez sur `installer.bat`.

Le fichier de vos identifiants est en dehors de ce dossier. La mise à jour ne l'efface pas.

## Sur un Mac

Le double-clic de `installer.bat` concerne Windows. Sur un Mac, ouvrez le Terminal dans le dossier du programme et lancez :

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python scripts/preparer.py
```

La configuration de Claude se trouve dans :

```text
~/Library/Application Support/Claude/claude_desktop_config.json
```

Le fichier des identifiants est dans votre dossier personnel : `.ecoledirecte-enseignant/credentials.json`.

## Pour vérifier l'installation dans une fenêtre de commandes

Ces commandes sont facultatives. Dans le dossier du programme :

```text
.\.venv\Scripts\python.exe edt.py
```

Cette commande affiche l'emploi du temps de la semaine. Elle sert à vérifier la connexion sans ouvrir Claude ni Cursor.

```text
.\.venv\Scripts\python.exe -m unittest tests.test_ed_mcp
```

Cette commande lance les tests automatiques. Elle ne se connecte pas à votre compte.
