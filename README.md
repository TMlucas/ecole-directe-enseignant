# École Directe pour les enseignants

Ce programme permet à Claude, Cursor, ChatGPT, Mistral, Grok ou Gemini de consulter votre espace enseignant École Directe, et d'y écrire lorsque vous le demandez.

Vous posez vos questions en français, comme à un collègue. Par exemple : « Donne-moi l'emploi du temps de la semaine » ou « Quelles sont les notes de la seconde 3 en physique-chimie ? »

Le programme parle à **votre vrai compte**, le même que sur [ecoledirecte.com](https://www.ecoledirecte.com). Une note enregistrée, un message envoyé, un appel validé ou un devoir ajouté au cahier de textes apparaît sur le site.

Ce n'est pas un outil officiel d'École Directe. Si le site change, une mise à jour du programme peut être nécessaire.

Avant de l'utiliser avec des élèves, lisez l'[avertissement sur les données personnelles](#avertissement--données-des-élèves-et-rgpd).

## Le principe : un MCP

Ce programme est un **MCP**. Ces trois lettres viennent de l'anglais *Model Context Protocol*. C'est une prise commune : le même outil peut se brancher sur plusieurs assistants, comme un même câble sur plusieurs appareils.

Voici ce qui se passe quand vous posez une question :

1. Vous écrivez à l'assistant, par exemple « Donne-moi l'emploi du temps de la semaine ».
2. L'assistant ne connaît pas École Directe. Il démarre ce programme sur **votre** ordinateur.
3. Le programme lit vos identifiants dans un fichier qui reste chez vous, demande l'information à École Directe, puis la rend à l'assistant.
4. L'assistant vous répond en français.

Le mot de passe ne passe pas dans la conversation. Les réponses, elles, sont lues par l'assistant : un emploi du temps, des notes ou un message renvoyé par le programme est traité comme un texte que vous auriez collé dans le chat.

Ouvrez **une seule** de ces applications à la fois avec ce compte. Deux applications ouvertes ensemble se déconnectent l'une l'autre.

Les sites [chatgpt.com](https://chatgpt.com), [gemini.google.com](https://gemini.google.com), [grok.com](https://grok.com) et [chat.mistral.ai](https://chat.mistral.ai) ne peuvent pas démarrer un programme sur votre ordinateur. Ils demandent une adresse internet. Ce programme n'est pas mis en ligne, pour que le compte enseignant reste sur la machine. Les démarches ci-dessous utilisent l'application installée sur l'ordinateur.

## Avertissement : données des élèves et RGPD

Ce texte n'est pas un conseil juridique. Il résume les règles à connaître avant d'utiliser le programme avec de vraies informations d'élèves. Les textes de référence sont la [FAQ de la CNIL pour les enseignants](https://cnil.fr/fr/enseignant-usage-systeme-ia), la [FAQ de la CNIL pour les responsables de traitement](https://cnil.fr/fr/education-mise-en-place-systeme-ia) et le [cadre d'usage de l'IA en éducation](https://www.education.gouv.fr/cadre-d-usage-de-l-ia-en-education-450647) du ministère.

### Quelles données partent vers l'assistant

Le mot de passe École Directe reste dans un fichier de votre ordinateur. Il n'est pas écrit dans la conversation.

En revanche, tout ce que le programme renvoie est lu par l'assistant, puis enregistré dans l'historique de discussion chez l'éditeur de cet assistant : Anthropic pour Claude, OpenAI pour ChatGPT, Mistral, xAI pour Grok, Google pour Gemini. Selon le service et vos réglages, ces données peuvent être stockées hors de l'Union européenne et réutilisées pour améliorer le modèle.

Cela concerne des données personnelles, souvent celles de mineurs :

- noms et prénoms des élèves ;
- notes, moyennes, appréciations ;
- absences, retards et dispenses ;
- contenu du cahier de textes ;
- messages des familles, d'autres enseignants ou de l'administration, et leurs pièces jointes.

Une absence, une dispense ou un message de parent peut révéler une information de santé. Ce type d'information est particulièrement protégé. Évitez de faire résumer ce genre de message par l'assistant.

### Ce que je recommande

Je recommande d'utiliser un modèle de langage qui tourne **en local** : sur votre ordinateur personnel, ou sur un serveur situé dans l'établissement. Les noms, les notes, les absences et les messages renvoyés par ce programme restent alors sur cette machine. Ils ne sont pas envoyés à Claude, ChatGPT, Mistral, Grok ou Gemini.

C'est le choix que j'ai fait pour tester ce programme. Le branchement reste le même : seul l'assistant change. Un logiciel qui fait tourner un modèle sur l'ordinateur, ou un modèle mis à disposition par l'établissement, convient dès lors qu'il sait utiliser un MCP.

Le programme contacte toujours École Directe, puisque c'est là que se trouvent les données. Ce qui change, c'est qu'aucune copie n'est transmise à un éditeur extérieur. Un modèle local ne dispense pas d'informer l'établissement : les données des élèves sont toujours lues par un outil.

### Qui décide de cet usage

Dans le cadre de vos missions, vous n'êtes pas le responsable du traitement. La CNIL indique que cette responsabilité revient au directeur académique dans le premier degré, et au chef d'établissement dans le second degré.

Avant d'interroger des données d'élèves avec cet outil, informez le directeur d'école ou le chef d'établissement. Le délégué à la protection des données de l'académie doit être associé. C'est à eux de vérifier la conformité, pas à ce programme. Une analyse d'impact est en principe nécessaire, parce que le traitement concerne des mineurs et un outil d'intelligence artificielle.

Le ministère demande de renoncer aux IA grand public lorsque des données personnelles, confidentielles ou protégées par le droit d'auteur sont en jeu. Les noms, les notes et les messages des élèves entrent dans ce cas. L'usage décrit ici n'est donc pas anodin : il ne devrait pas être lancé seul, sur un compte personnel, sans accord de l'établissement.

Si l'usage est retenu, les élèves et leurs parents doivent être informés que des données les concernant passent par un système d'IA. Leur consentement n'est en principe pas la base prévue pour une mission d'enseignement, mais ils peuvent s'opposer pour une raison liée à leur situation particulière. C'est le responsable de traitement qui répond à cette demande, avec le délégué à la protection des données.

### Comment limiter les risques si l'établissement autorise l'usage

- Préférez un modèle local, sur votre ordinateur ou sur un serveur de l'établissement, comme indiqué plus haut.
- Si vous utilisez malgré tout un assistant en ligne, désactivez l'historique des conversations lorsqu'il existe, et désactivez la réutilisation de vos discussions pour entraîner ou améliorer le modèle.
- Demandez le minimum utile. Une classe et une tâche précise valent mieux que l'ensemble des notes, des messages ou des absences.
- Ne laissez pas l'assistant décider d'une note, d'une appréciation, d'une sanction ou d'une absence. La CNIL rappelle que l'évaluation reste la vôtre. Lisez le résumé, puis n'acceptez l'enregistrement que s'il correspond exactement à votre décision.
- Utilisez l'outil sur un ordinateur qui vous est réservé, avec un écran que d'autres personnes ne peuvent pas lire.
- Effacez les conversations qui contiennent des données d'élèves une fois le travail terminé, et ne les transférez pas.
- Ne demandez pas aux élèves de créer un compte chez ces services, ni de coller leurs propres informations dans un assistant grand public.

Ce programme ne signe aucun contrat avec l'éditeur de l'assistant et ne remplace ni le registre des traitements de l'établissement, ni l'information due aux familles.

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

- un ordinateur Windows 10 ou 11, un Mac, ou un Linux dérivé de Debian (Debian, Ubuntu, Linux Mint) ou d'Arch (Arch, Manjaro) ;
- le compte **enseignant** que vous utilisez déjà sur École Directe ;
- une application installée sur l'ordinateur : Claude, Cursor, ChatGPT, Mistral Vibe, Grok Build ou Gemini CLI.

Un compte famille ou élève ne convient pas.

## 1. Installer Python

Python est le langage qui fait tourner le programme. Vous ne l'écrirez pas. Il faut la version **3.11** ou une version plus récente.

### Windows

1. Ouvrez [python.org/downloads](https://www.python.org/downloads/).
2. Téléchargez Python 3.11 ou une version plus récente.
3. Lancez l'installeur.
4. Sur le premier écran, cochez **Add python.exe to PATH**.
5. Cliquez ensuite sur **Install Now**.

### Mac

1. Ouvrez [python.org/downloads](https://www.python.org/downloads/).
2. Téléchargez Python 3.11 ou une version plus récente pour macOS.
3. Ouvrez le fichier `.pkg` et suivez les étapes jusqu'au bout.

Le Python déjà présent sur certains Mac est trop ancien. Le fichier téléchargé depuis le site le remplace pour ce programme.

### Linux dérivé de Debian

Debian, Ubuntu, Linux Mint et les systèmes proches utilisent les mêmes commandes. Ouvrez un terminal et lancez :

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
```

Ubuntu 22.04 ne fournit que Python 3.10, qui est trop ancien. Installez alors Python 3.11 ou plus récent depuis [python.org/downloads](https://www.python.org/downloads/), ou utilisez une version plus récente d'Ubuntu.

### Linux dérivé d'Arch

Arch, Manjaro et les systèmes proches utilisent cette commande :

```bash
sudo pacman -S --needed python
```

Le mot de passe demandé par `sudo` est celui de votre session sur l'ordinateur. Il ne s'affiche pas pendant la frappe.

## 2. Télécharger ce programme

1. Sur la page GitHub du projet, cliquez sur le bouton vert **Code**.
2. Cliquez sur **Download ZIP**.
3. Ouvrez le fichier téléchargé.
4. Copiez le dossier qu'il contient vers un endroit stable, par exemple `Documents\ecole-directe`.

Gardez ce dossier. Si vous le déplacez plus tard, relancez le fichier d'installation : il réécrit les chemins.

## 3. Lancer l'installation

Le fichier d'installation prépare le programme et demande vos identifiants École Directe. Il ne les envoie pas sur Internet. Laissez la fenêtre ouverte jusqu'à la fin. La première fois, cela peut prendre quelques minutes.

### Windows

1. Ouvrez le dossier copié.
2. Double-cliquez sur **installer.bat**.
3. Si Windows affiche un avertissement, choisissez **Informations complémentaires**, puis **Exécuter quand même**.

### Mac

1. Ouvrez le dossier copié.
2. Double-cliquez sur **installer.command**.
3. Si le Mac refuse d'ouvrir le fichier, faites un clic droit dessus, choisissez **Ouvrir**, puis **Ouvrir** à nouveau.

### Linux

1. Ouvrez le dossier copié.
2. Clic droit dans le dossier, puis **Ouvrir dans un terminal**. Le libellé peut être **Open in Terminal**.
3. Tapez la commande suivante, puis appuyez sur Entrée :

```bash
bash installer.sh
```

Si la fenêtre dit que Python est introuvable, recommencez l'étape 1, puis relancez ce fichier.

## 4. Indiquer vos identifiants

Pendant l'installation, la fenêtre demande l'identifiant et le mot de passe du site École Directe.

- Tapez l'identifiant, puis appuyez sur Entrée.
- Tapez le mot de passe, puis appuyez sur Entrée. Le mot de passe ne s'affiche pas : c'est normal.
- Ces informations sont enregistrées seulement sur cet ordinateur, dans un fichier séparé du programme.

Si le fichier existe déjà, l'installation n'y touche pas.

Pour le retrouver plus tard :

- Windows : ouvrez l'Explorateur, cliquez dans la barre d'adresse, collez `%USERPROFILE%\.ecoledirecte-enseignant`, puis appuyez sur Entrée.
- Mac : dans le Finder, menu **Aller**, puis **Aller au dossier**, collez `~/.ecoledirecte-enseignant`.
- Linux : dans le gestionnaire de fichiers, collez `~/.ecoledirecte-enseignant` dans la barre d'adresse. Si le dossier n'apparaît pas, les dossiers dont le nom commence par un point sont masqués : appuyez sur `Ctrl`+`H`.

Le fichier s'appelle `credentials.json`. Pour changer le mot de passe, ouvrez-le avec un éditeur de texte. Gardez les guillemets. Le fichier ressemble à ceci, avec vos vraies valeurs à la place :

```json
{
  "identifiant": "votre.identifiant",
  "motdepasse": "votre mot de passe"
}
```

Après une première connexion réussie, une ligne supplémentaire peut apparaître. Laissez-la : elle évite de redemander le code de vérification à chaque fois.

N'envoyez jamais ce fichier par mail, par clé USB partagée, ni dans une conversation avec un assistant. Ne le placez pas dans le dossier du programme.

Si votre mot de passe contient un guillemet `"` ou une barre `\`, dites-le à la personne qui vous a transmis le programme avant de modifier le fichier à la main.

## 5. Brancher l'assistant

L'installation prépare les fichiers de branchement avec les bons chemins de votre ordinateur. Choisissez **un** assistant ci-dessous. Les copies à coller se trouvent dans le dossier du programme :

| Fichier | Assistant |
| --- | --- |
| `configuration-mcp.json` | Claude, Cursor, Grok Build |
| `configuration-chatgpt.toml` | ChatGPT |
| `configuration-mistral.toml` | Mistral Vibe |
| `configuration-grok.toml` | Grok en ligne de commande |
| `configuration-gemini.json` | Gemini CLI |

Si l'installation dit qu'un fichier existe déjà, elle ne le remplace pas. Ouvrez-le avec un éditeur de texte et ajoutez le bloc du fichier correspondant, à la fin, sans effacer le reste.

Sur Mac et Linux, un chemin qui commence par `~` désigne votre dossier personnel. Sur Windows, le même dossier s'écrit `%USERPROFILE%`.

### Claude

1. Installez Claude pour ordinateur depuis [claude.ai/download](https://claude.ai/download), puis ouvrez-le une fois et fermez-le. L'application existe pour Windows et Mac. Sur Linux, utilisez la version proposée pour votre système si elle est disponible.
2. Si l'installation a indiqué que Claude avait déjà une configuration, ouvrez le dossier qui correspond à votre ordinateur :

- Windows : collez `%APPDATA%\Claude` dans la barre d'adresse de l'Explorateur.
- Mac : dans le Finder, **Aller**, **Aller au dossier**, puis collez `~/Library/Application Support/Claude`.
- Linux : collez `~/.config/Claude` dans la barre d'adresse.

3. Ouvrez `claude_desktop_config.json` avec un éditeur de texte.
4. Vous devez y voir un groupe nommé `mcpServers`. Ajoutez `ecole-directe` à l'intérieur, en copiant le bloc du même nom depuis `configuration-mcp.json`.
5. Enregistrez le fichier.
6. Fermez Claude complètement, y compris son icône près de l'horloge, puis rouvrez-le.

Si le fichier de Claude n'existait pas, l'installation l'a créé. Fermez simplement Claude et rouvrez-le.

### Cursor

1. Installez [Cursor](https://cursor.com), puis ouvrez le dossier du programme avec **File**, puis **Open Folder**.
2. Si l'installation a créé la configuration, elle est déjà dans ce dossier, dans `.cursor\mcp.json`.
3. Fermez Cursor et rouvrez-le.

### ChatGPT

Utilisez l'application ChatGPT pour Windows ou Mac, pas le site chatgpt.com. Selon l'abonnement, le menu peut être absent. Sur Linux, cette application n'est en général pas proposée : ChatGPT sur le site ne peut pas démarrer le programme.

1. Installez l'application ChatGPT et ouvrez-la.
2. Ouvrez **Settings**, puis **MCP servers**.
3. Choisissez **Add server**.
4. Nom : `ecole-directe`. Type : **STDIO**.
5. Dans **Command**, collez le chemin de `python.exe` indiqué dans `configuration-chatgpt.toml`, après `command =`.
6. Dans les arguments, mettez deux lignes : `-m` puis `ed_mcp`.
7. Dans le dossier de travail, collez le chemin indiqué après `cwd =`.
8. Enregistrez, puis choisissez **Restart**.

Dans la zone de message, tapez `/mcp`. Le nom `ecole-directe` doit apparaître.

La même configuration est le fichier suivant. L'installation le crée s'il n'existe pas encore :

```text
%USERPROFILE%\.codex\config.toml
```

S'il existait déjà, collez-y tout le contenu de `configuration-chatgpt.toml`, enregistrez, puis fermez et rouvrez ChatGPT.

### Mistral

Le site chat.mistral.ai demande une adresse internet. Sur l'ordinateur, l'application qui sait démarrer ce programme s'appelle **Vibe**.

1. Installez Vibe en suivant [la page d'installation Mistral](https://docs.mistral.ai/getting-started/quickstarts/vibe-code/install-cli). Sur Windows, cela passe par PowerShell. Sur Mac et Linux, la même page donne une commande de terminal.
2. Ouvrez l'Explorateur et collez ceci dans la barre d'adresse :

```text
%USERPROFILE%\.vibe
```

3. Ouvrez `config.toml` avec un éditeur de texte. Si l'installation vient de le créer, il est déjà rempli.
4. S'il contenait déjà autre chose, collez à la fin tout le contenu de `configuration-mistral.toml`.
5. Enregistrez, fermez Vibe s'il était ouvert, puis relancez `vibe`.
6. Dans Vibe, tapez `/mcp`. Le nom `ecole-directe` doit apparaître.

### Grok

Deux produits portent le nom Grok.

**Grok Build**, l'application sur l'ordinateur, se branche comme Cursor.

1. Installez Grok Build depuis [sa page de téléchargement](https://docs.grok.com/build/agents-window/help/getting-started/install).
2. Ouvrez le dossier du programme avec **File**, puis **Open Folder**.
3. La configuration est le fichier `.cursor\mcp.json`, le même que pour Cursor. S'il manque, copiez `configuration-mcp.json` à cet emplacement.
4. Fermez Grok Build et rouvrez-le.

**La commande `grok`**, dans une fenêtre de commandes, lit un autre fichier. L'installation le crée s'il n'existe pas :

```text
%USERPROFILE%\.grok\config.toml
```

S'il existait déjà, collez-y le contenu de `configuration-grok.toml`. Fermez la commande `grok`, puis relancez-la dans le dossier du programme.

Le site grok.com ne peut pas démarrer ce programme. Il demande une adresse publique. Ne la créez pas : elle rendrait le compte École Directe accessible depuis internet.

### Gemini

Le site gemini.google.com et l'application mobile demandent aussi une adresse internet. Pour garder le compte sur l'ordinateur, utilisez **Gemini CLI**, le Gemini de la fenêtre de commandes.

1. Installez [Gemini CLI](https://google-gemini.github.io/gemini-cli/docs/get-started/).
2. Ouvrez l'Explorateur et collez ceci dans la barre d'adresse :

```text
%USERPROFILE%\.gemini
```

3. Ouvrez `settings.json`. S'il vient d'être créé par l'installation, il est déjà rempli.
4. S'il contenait déjà d'autres réglages, ajoutez le groupe `ecole-directe` qui se trouve dans `configuration-gemini.json`, à l'intérieur de `mcpServers`, sans effacer le reste.
5. Enregistrez, puis lancez `gemini` dans le dossier du programme.
6. À la première question, Gemini peut demander confirmation avant d'utiliser l'outil. Lisez le résumé, puis acceptez seulement si la demande est la bonne.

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
Recommencez l'étape 1, puis relancez `installer.bat` sous Windows, `installer.command` sur Mac, ou `bash installer.sh` sous Linux.

**L'assistant dit que les identifiants sont absents.**  
Refaites l'étape 4. Le fichier doit s'appeler exactement `credentials.json` et contenir `identifiant` et `motdepasse`.

**L'assistant dit que la connexion a échoué.**  
Vérifiez l'identifiant et le mot de passe en vous connectant sur le site. Puis corrigez le fichier et reposez la question.

**L'assistant ne voit pas École Directe.**  
Fermez complètement l'application, y compris son icône près de l'horloge, puis rouvrez-la. Vérifiez le fichier de configuration de l'étape 5 : il doit contenir le chemin de Python, les arguments `-m` et `ed_mcp`, et le dossier du programme. Dans ChatGPT, Mistral Vibe ou Gemini CLI, tapez `/mcp` pour voir si `ecole-directe` est listé.

**Deux heures de la même matière le même jour.**  
Précisez l'heure dans votre demande, par exemple « le lundi 4 janvier, de 8 h 55 à 10 h 40 ». Sans l'heure, le programme peut refuser d'écrire pour éviter de modifier le mauvais cours.

**Le mot de passe a changé sur le site.**  
Modifiez `motdepasse` dans `credentials.json`, enregistrez, puis reposez votre question.

**Vous avez déplacé le dossier du programme.**  
Relancez le fichier d'installation. Il met à jour la configuration avec le nouvel emplacement.

## Limites

- Le programme ne supprime pas une colonne de notes.
- Il ne crée pas un cours qui n'est pas déjà dans l'emploi du temps. Le cahier de textes se remplit sur un cours existant.
- Les notes spéciales reconnues sont `abs`, `disp`, `ne` et `ea`.
- Ouvrir un message reçu peut le marquer comme lu. Vous pouvez demander de le laisser non lu.
- Une pièce jointe envoyée ne doit pas dépasser 20 Mo.

## Mettre à jour

1. Téléchargez à nouveau le ZIP depuis GitHub.
2. Copiez les fichiers dans **le même dossier** qu'avant, en remplaçant les anciens.
3. Relancez `installer.bat` sous Windows, `installer.command` sur Mac, ou `bash installer.sh` sous Linux.

Le fichier de vos identifiants est en dehors de ce dossier. La mise à jour ne l'efface pas.

## Pour vérifier l'installation dans une fenêtre de commandes

Ces commandes sont facultatives. Dans le dossier du programme :

Sous Windows :

```text
.\.venv\Scripts\python.exe edt.py
```

Sur Mac et Linux :

```text
.venv/bin/python edt.py
```

Cette commande affiche l'emploi du temps de la semaine. Elle sert à vérifier la connexion sans ouvrir d'assistant.

Les tests automatiques, qui ne se connectent pas à votre compte, se lancent de la même façon en remplaçant `edt.py` par `-m unittest tests.test_ed_mcp`.
