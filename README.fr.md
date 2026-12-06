# Fortune pour Home Assistant

[![Validate](https://github.com/jensstark/ha-fortune/actions/workflows/validate.yml/badge.svg)](https://github.com/jensstark/ha-fortune/actions/workflows/validate.yml)
[![Tests](https://github.com/jensstark/ha-fortune/actions/workflows/tests.yml/badge.svg)](https://github.com/jensstark/ha-fortune/actions/workflows/tests.yml)

*[English](README.md) · [Deutsch](README.de.md) · Français · [Italiano](README.it.md) · [Español](README.es.md)*

Le programme Unix classique **fortune(6)** sous forme d'intégration Home
Assistant, livré avec les bases de données anglaises complètes de
[fortune-mod](https://github.com/shlomif/fortune-mod).

- 45 bases de données avec 16 299 citations (art, computers, startrek,
  pratchett, rules-of-acquisition, zippy …)
- 26 bases choquantes avec 6 392 citations dans `off/`, encodées en ROT13 comme
  dans l'original et utilisées seulement avec `-a` ou `-o`
- toutes les options de la page de manuel : `-a -c -e -f -i -l -m -n -s -w` et
  `[n%] fichier/dossier/all`, plus `-o` de fortune-mod
- vos propres bases de données au format strfile classique
- interface en anglais, français, italien, allemand et espagnol, selon la
  langue de votre Home Assistant

Les citations elles-mêmes sont en anglais, comme dans fortune-mod ; vos
propres bases peuvent être dans n'importe quelle langue.

## Ce que l'intégration crée

| Appareil | Entité | Contenu |
|---|---|---|
| chaque **profil** | `sensor.<profil>_fortune` | la citation actuelle (état : une ligne, 255 caractères au maximum, coupée à la fin d'un mot avec `…`) |
| | attributs | `text` (complet), `truncated` (l'état a été raccourci), `file`, `length`, `offensive`, `wait_seconds`, `formatted` (avec le nom du fichier si `-c` est actif) |
| | `button.<profil>_…` | tire tout de suite une nouvelle citation |
| | `select.<profil>_…` | *Standard*, *Toutes les listes (-a)* ou *Choquantes uniquement (-o)* pour le profil (configuration) |
| | `sensor.<profil>_…` | fichier de la citation actuelle (désactivé par défaut) |
| **Bases de données Fortune** | 3 capteurs | nombre de bases, de citations et de citations choquantes (diagnostic) |

Les ID d'entité dépendent de la langue de Home Assistant au moment de la
configuration ; en anglais, le capteur est par exemple
`sensor.fortune_fortune`.

Un **profil** est une ligne de commande fortune enregistrée, par exemple
« Star Trek, citations courtes uniquement, toutes les heures ». Vous pouvez en
créer autant que vous voulez ; chacun devient un appareil.

## Installation

Nécessite Home Assistant 2026.3 ou plus récent.

### Marketplace (recommandé)

En un clic :

[![Ouvrir Fortune dans le Marketplace de votre Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jensstark&repository=ha-fortune&category=integration)

Le bouton ouvre Fortune dans le Marketplace de votre propre Home Assistant (via
my.home-assistant.io ; votre adresse reste dans votre navigateur). Choisissez
**Télécharger**, puis redémarrez Home Assistant. Sans le bouton :

1. **Paramètres → Marketplace → ⋮ → Ajouter depuis un lien**, saisissez
   `https://github.com/jensstark/ha-fortune`, type *Intégration*.
   (Une fois le dépôt dans le catalogue par défaut, cherchez simplement
   *Fortune*.)
2. Installez *Fortune* et redémarrez Home Assistant.

### Manuellement

1. Copiez `custom_components/fortune` dans `/config/custom_components/fortune`
   (File editor, Samba, SSH …).
2. Redémarrez Home Assistant.

### Configuration

[![Configurer Fortune dans votre Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fortune)

1. Ou : **Paramètres → Appareils et services → Ajouter une intégration →
   Fortune**.
2. Confirmez le dossier de vos propres bases. Fortune crée un premier profil,
   « Fortune », qui tire toutes les heures dans toutes les bases inoffensives.

| Paramètre | Signification |
|---|---|
| Dossier pour vos propres bases de données | relatif à `/config` ou absolu, par défaut `fortune`. Créé s'il manque, avec `off/` à l'intérieur. Modifiable plus tard avec **Reconfigurer**. |

## Profils

**Fortune → Ajouter un profil fortune** ; modifiez-en un avec la roue dentée.

| Champ | fortune | Signification |
|---|---|---|
| Nom | | nom du profil et de son appareil |
| Bases de données | `fichier …` | sélection multiple des bases inoffensives avec leur nombre de citations, y compris les vôtres ; pondérées par leur taille (à parts égales avec `-e`) |
| Bases de données choquantes | `off/fichier …` | sélection multiple des bases choquantes de `off/` ; combinées avec la liste ci-dessus et utilisées quel que soit *Listes* |
| Sélection rapide | | *Tout sélectionner (inoffensives)*, *(choquantes)*, *Tout sélectionner* ou *Ne rien sélectionner* ; une fois validé, le formulaire revient avec les listes remplies, prêtes à être ajustées |
| Définir des pourcentages | `[n%] fichier …` | ouvre une seconde page avec un champ de pourcentage par base sélectionnée ; les champs vides se partagent le reste. La page propose aussi *Autres sources* pour des dossiers ou `all`, comme en ligne de commande. Sans pourcentages, les bases sélectionnées sont pondérées par leur taille ; si les deux listes sont vides, toutes les bases standard sont utilisées. |
| Listes | `-a` / `-o` | liste déroulante : *Standard* (inoffensives uniquement), *Toutes les listes* (`-a` : inoffensives et choquantes ; un nom simple comme `art` utilise `art` et `off/art` ensemble) ou *Choquantes uniquement* (`-o` : seulement `off/`) |
| Fichiers de taille égale | `-e` | chaque fichier a la même probabilité au lieu d'être pondéré par son nombre de citations |
| Longueur | `-s` / `-l` | courtes uniquement, longues uniquement ou toutes |
| Limite court/long | `-n` | 160 caractères par défaut |
| 255 caractères au maximum | `-s -n 255` | seulement des citations qui tiennent entièrement dans l'état du capteur, pour que rien ne soit coupé ; une limite plus petite ci-dessus s'applique toujours ; pas avec *longues uniquement* |
| Pas de répétitions | | les N dernières citations (20 par défaut) ne sont pas tirées à nouveau ; 0 = désactivé. Gardées en mémoire, donc oubliées au redémarrage ; avec très peu de citations correspondantes, une répétition reste possible |
| Afficher le fichier source | `-c` | `formatted` commence par `(fichier)` et `%` |
| Intervalle de tirage | | minutes ; 0 = seulement via le bouton, `homeassistant.update_entity` ou une action |
| Heure de tirage quotidienne | | facultatif : tirer aussi chaque jour à cette heure, p. ex. une citation du jour à 07:00 ; avec un intervalle de 0, seulement à ce moment |

Le choix des listes existe aussi comme liste déroulante sur l'appareil du
profil. Le modifier enregistre le profil et tire aussitôt une nouvelle citation. Une seule des options `-a` et
`-o` peut être active.

Les pourcentages suivent la page de manuel : les sources sans pourcentage se
partagent le reste selon leur taille (à parts égales avec `-e`). Un total
supérieur à 100 %, un total inférieur à 100 % sans source pour le reste, ou
100 % avec des sources sans pourcentage sont refusés.

### Carte de profil

Plus simple que la boîte de dialogue : ajoutez la carte **Fortune profile** à un
tableau de bord (modifier le tableau de bord → ajouter une carte → *Fortune
profile*, ou en YAML) :

```yaml
type: custom:fortune-profile-card
profile: Star Trek   # facultatif : uniquement ce profil (nom ou id)
```

En haut, elle gère les profils : changer avec les puces, *+ Nouveau profil*, renommer dans le champ *Nom*, *Copier* et *Supprimer le profil* (deux clics). En dessous, elle affiche chaque base de données sous forme de case à cocher, en deux groupes
(inoffensives et offensantes) avec les boutons *Toutes* et *Aucune* et le nombre
de citations, et un champ de pourcentage à côté de chacune. En dessous : listes,
longueur, pas de répétition, intervalle, heure quotidienne, sources libres et les
options. Chaque modification est vérifiée par un tirage d'essai et enregistrée
aussitôt (*Enregistré* en haut à droite) ; un réglage invalide s'affiche en rouge
et n'est pas enregistré. La carte est fournie avec l'intégration et se charge
toute seule ; après une mise à jour, rechargez une fois le navigateur. Seuls les
administrateurs peuvent l'utiliser. La boîte de dialogue reste disponible ; les
deux modifient le même profil.

## Actions

Toutes les actions renvoient leur résultat comme réponse
(`response_variable`). `config_entry_id` peut être omis ; il n'existe qu'une
seule configuration Fortune.

| Action | équivalent | Réponse |
|---|---|---|
| `fortune.get` | `fortune [-a] [-o] [-c] [-e] [-s\|-l] [-n] [-w] [sources]` | `text`, `file`, `length`, `offensive`, `wait_seconds`, `formatted`. Avec `wait: true`, l'action attend `wait_seconds` (longueur/20, au moins 6 s) avant de répondre. |
| `fortune.search` | `fortune -m motif [-i]` | `total`, `returned`, `truncated`, `matches` (fichier et texte), `database` (un fichier fortune valide) |
| `fortune.list_files` | `fortune -f` | `files` (nom, pourcentage, citations, profondeur, type) et `text` |
| `fortune.strfile` | `strfile [-x] fichier` | crée l'index `.dat` d'une de vos propres bases |

`fortune.search` accepte les expressions régulières de base comme `grep`. La
recherche porte sur les citations sélectionnées par les autres options, donc
`-s`, `-l`, `-a` et `-o` s'appliquent.

## Vos propres bases de données

Une base est un simple fichier texte avec un index `.dat` à côté, exactement
comme dans `/usr/share/games/fortunes` sous Linux. Vos bases se trouvent dans
le dossier choisi à la configuration (par défaut `fortune`, donc
`/config/fortune/`) ; les choquantes vont dans son sous-dossier `off/`.
L'intégration crée les deux dossiers.

### 1. Écrire ou récupérer le fichier texte

- Texte brut en **UTF-8**, une citation après l'autre, séparées par des lignes
  ne contenant que `%`. Le nom du fichier, sans extension, est le nom de la
  base :

  ```
  La meilleure façon de prédire l'avenir, c'est de l'inventer.
  		-- Alan Kay
  %
  Bonjour !
  ```

- Les sauts de ligne et l'indentation sont conservés tels quels. Les fins de
  ligne Windows (CRLF) ne posent pas de problème.
- Des bases existantes fonctionnent aussi : copiez-les depuis un ordinateur
  Linux (`/usr/share/games/fortunes/`, par exemple du paquet Debian
  `fortunes-fr`) ou depuis les sources de fortune-mod.

### 2. Le copier dans Home Assistant

| Moyen | Cible |
|---|---|
| App Samba share | `\\homeassistant\config\fortune\` (Windows) ou `smb://homeassistant/config/fortune/` |
| App File editor ou Studio Code Server | `/config/fortune/` (téléverser le fichier) |
| SSH / app Terminal | `/config/fortune/` (`scp mes-citations root@homeassistant:/config/fortune/`) |

Les bases choquantes vont dans `off/`.

### 3. Créer l'index

Lancez l'action `fortune.strfile` une fois par fichier, par exemple dans
**Outils de développement → Actions** en mode YAML :

```yaml
action: fortune.strfile
data:
  file: mes-citations
```

Pour un fichier dans `off/`, indiquez `file: off/mes-citations` ; ajoutez
`rotated: true` si le texte est encodé en ROT13. L'action répond avec le
nombre de citations et charge la base aussitôt.

Si vous avez copié une base **avec son fichier `.dat`** depuis Linux sans
modifier le texte, cette étape est inutile : rechargez plutôt l'intégration
(**Paramètres → Appareils et services → Fortune → ⋮ → Recharger**).

### 4. L'utiliser

La base est disponible comme source `mes-citations`, apparaît dans la liste
des bases des profils et fait partie de « toutes les bases ». Vos fichiers ont
priorité sur les fichiers livrés du même nom. `fortune.list_files` liste toutes
les bases avec leur nombre de citations.

Comme le dit la page de manuel : **supprimez le fichier `.dat` et la base est
ignorée**, le texte reste. **Relancez `fortune.strfile` après chaque
modification d'un fichier texte** ; un index périmé coupe les citations aux
mauvais endroits.

## Blueprint : une citation en notification

[![Importer le blueprint dans votre Home Assistant](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fjensstark%2Fha-fortune%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffortune%2Ffortune_notification.yaml)

Le blueprint envoie une citation en notification – par défaut chaque matin à
07:00, ou sur n'importe quel déclencheur, par exemple quand quelqu'un rentre à
la maison. Dans l'action de notification, `{{ fortune }}` est le texte et
`{{ fortune_file }}` sa base. Le blueprint lui-même est en anglais.

## Afficher la citation complète

Les cartes d'entité et les tuiles montrent l'état du capteur : une ligne, 255
caractères au maximum. Pour voir une citation complète et mise en forme comme
la sortie de `fortune`, placez l'attribut `text` dans une carte Markdown sous
forme de bloc de code :

````yaml
title: Fortune
path: fortune
cards:
  - type: markdown
    title: Fortune
    content: |
      ```text
      {{ state_attr('sensor.fortune_fortune', 'text') }}
      ```
  - type: button
    entity: button.fortune_draw_new_fortune
    show_state: false
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.fortune_draw_new_fortune
    hold_action:
      action: none
  - type: tile
    entity: select.fortune_lists
    features:
      - type: select-options
````

Remplacez les ID d'entité par ceux de votre profil (Paramètres → Appareils et
services → Fortune). Les cartes prennent leur nom des entités et suivent donc
la langue de Home Assistant.

## Limites connues

- L'état d'un capteur contient au plus 255 caractères (limite de Home
  Assistant). Les citations plus longues se terminent par `…` dans l'état ; le
  texte complet est dans l'attribut `text`. Affichez-le avec la carte Markdown
  ci-dessus, ou activez *255 caractères au maximum*.
- Seules des bases anglaises sont livrées ; les vôtres peuvent être dans
  n'importe quelle langue.
- Les longueurs sont comptées en octets, retour à la ligne final compris,
  comme dans fortune.c.

## Dépannage

- **Réparation « Le profil fortune … ne fonctionne pas »** : une source du
  profil n'existe plus ou la limite de longueur exclut tout. Reconfigurez le
  profil.
- **Votre fichier n'apparaît pas** : lancez `fortune.strfile` et vérifiez que
  le fichier se trouve dans le dossier configuré.
- **L'intégration ne démarre pas** : téléchargez les diagnostics
  (intégration → ⋮ → Télécharger les diagnostics).

## Désinstallation

1. **Paramètres → Appareils et services → Fortune → ⋮ → Supprimer**.
2. Supprimez l'intégration dans le Marketplace (ou le dossier
   `/config/custom_components/fortune`) et redémarrez Home Assistant.
3. Supprimez éventuellement le dossier de vos propres bases (`/config/fortune`).

## Licences

Code sous [licence MIT](LICENSE) (voir aussi [NOTICE](NOTICE)). Les bases de
données viennent de fortune-mod (licence BSD). Comme dans l'original, les bases
choquantes contiennent des blagues racistes, sexistes et autrement
insultantes.
