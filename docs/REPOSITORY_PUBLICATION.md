# Préparation du dépôt GitHub commun — 8 décembre 2026

## État et portée

**Déclaré par l'utilisateur** : organisation `5A-SRI-PGE-USINE4-0-2026`, dépôt `montrac`, URL cible `https://github.com/5A-SRI-PGE-USINE4-0-2026/montrac`. Préparer uniquement ; arrêt avant commit et push.

**Confirmé localement** : branche `main` sans commit, index vide et aucun remote à l'examen initial. Aucun commit, push, changement de remote ni indexation effectués. Aucune consultation GitHub distante : existence, contenu, visibilité et droits d'accès au dépôt cible **à valider**. Aucun travail de collègue récupéré ou modifié.

## Arborescence candidate

```text
montrac/
├── .gitignore, AGENTS.md, README.md
├── pyproject.toml, requirements.txt
├── config/fastdds_local.xml
├── plc/README.md
├── montrac_modbus/                  # développement historique intégral
├── tests/                          # suites historiques intégrales
├── direct_tests/                   # passerelle actuelle
├── ros2_ws/src/
│   ├── montrac_driver/              # Python, YAML, launch, metadata et tests
│   └── montrac_interfaces/          # action/messages historiques conservés
├── scripts/                        # bootstrap, build, env et validations
└── docs/
    ├── ROS2_INTERFACES.md, DIRECT_REGISTER_CONTRACT.md
    ├── SOFTWARE_ARCHITECTURE.md, VALIDATION_PLAN.md
    ├── HARDWARE_ANALYSIS.md, DIRECT_IMPLEMENTATION_REPORT.md
    ├── MODBUS_PROTOCOL.md, PLC_INTERFACE_CONTRACT.md
    ├── TEAM_INTEGRATION.md, REPOSITORY_PUBLICATION.md
    ├── PUBLICATION_FILES.txt, AI_STATE.md
    └── legacy_34_registers/         # spécifications historiques conservées
```

La liste exhaustive des fichiers candidats est [PUBLICATION_FILES.txt](PUBLICATION_FILES.txt). Elle ne constitue pas un index Git. Tous les modules, tests, ressources ament, `package.xml`, CMakeLists, setup.py/setup.cfg, YAML et launch nécessaires sont présents. Les futurs packages ne sont pas créés ; leur rôle est décrit dans [TEAM_INTEGRATION](TEAM_INTEGRATION.md).

## Exclusions et préservation

| Exclu par .gitignore | Motif |
|---|---|
| `.venv/`, `wheelhouse/`, roues, egg-info, dist | Dépendances ou métadonnées régénérables |
| `.runtime/`, SQLite/DB et annexes, logs, JSONL, verrous, marqueurs uncertainty/uncertain/marker | États locaux, traces et incertitudes de commandes |
| `build/`, `install/`, `log/` à tous niveaux | Artefacts ROS 2 liés au poste |
| Caches Python/pytest/mypy/ruff, couverture, temporaires | Générés |
| `.env*` sauf exemple, clés privées, credentials/secrets, `config/local/`, `*.local.yaml/yml` | Secrets et configuration propre au poste |
| `preservation/` | Archive locale redondante de 60 fichiers, incluant des originaux tiers |
| `docs/*.pdf`, `docs/idee_variable.txt` | Autorisation de diffusion non établie |

Aucun fichier supprimé. L'archive `preservation/direct_transition/before.tar.gz` et son manifeste restent inchangés sur le poste initial. Le vérificateur de préservation est conservé comme outil **local**, non requis par un clone ; il vérifie toujours les 60 contenus archivés. Il accepte désormais les modifications explicitement nécessaires de `.gitignore` et `requirements.txt`, en plus des changements de métadonnées/documentation déjà prévus. Toutes les anciennes sources restent publiables dans leur emplacement normal, sous réserve de droits.

Les noms de marqueurs choisis librement ne peuvent pas tous être reconnus par une extension : conserver impérativement les états dans `.runtime/`, comme les commandes du README. Ignorer un état n'autorise jamais à l'effacer ou à changer de chemin pour lever une incertitude.

**À valider avant publication** : propriété et diffusion des sources, analyses et documents dérivés ; licence commune et auteurs (les métadonnées des deux packages portent encore `TODO: License declaration`). Aucune licence n'a été inventée. L'exclusion des PDF ne vaut pas autorisation de publier leurs analyses. L'absence de secret détecté par une recherche ciblée ne garantit pas l'absence de toute information confidentielle ; relire le contenu indexé avant publication.

## Vérifications réellement effectuées par l'agent

- Compilation `bash scripts/build_ros.sh` : **deux packages réussis, 2,54 s**.
- Direct sans sockets + non-régression unitaire : **131 réussites, 1,63 s** (56 directs, 48 Python historiques, 27 ROS historiques).
- Tentative TCP via véritable serveur PyModbus : **un échec au bind 127.0.0.1:0**, arrêt au premier échec ; aucun skip, transport substitué ou succès réseau annoncé. Trois autres cas réseau non exécutés après cet arrêt.
- Contrôle final : manifeste exact de **79 fichiers**, index toujours vide, **aucun fichier préexistant supprimé**, cinq fichiers existants modifiés seulement ; 20 exclusions représentatives et liens locaux ajoutés vérifiés.
- Syntaxe de tous les scripts Bash et lecture XML des deux packages et du profil Fast DDS : réussies.
- Vérificateur de préservation : **60 fichiers archivés vérifiés, 48 originaux courants inchangés, 12 modifications prévues**. Les modifications courantes de cette préparation sont listées ci-dessous.
- Recherche de chemins utilisateur dans les scripts et sources : aucun ; seul AI_STATE conserve un ancien chemin de shebang comme preuve historique, sans effet à l'exécution.
- Recherche ciblée de clés privées, tokens GitHub/AWS et mots de passe littéraux : aucun candidat détecté. Aucun scan distant ou réseau industriel.
- Inventaire des YAML et interfaces : quatre aiguillages + dix stops = **14 services**, 26 capteurs = **26 topics métier**, plus `connection_state`. La suite unitaire directe vérifie l'implantation ; la table ROS recense les noms.

**Installation neuve testée partiellement** : copie des seuls fichiers candidats vers `.runtime/repository_preparation/clone`, création d'un nouveau `.venv` via `/usr/bin/python3`, sans ancien venv ni wheelhouse. Le bootstrap atteint pip puis échoue : `Could not fetch URL`, `NewConnectionError`, puis `No matching distribution found for pymodbus==3.16.2`. L'échec d'accès à l'index ne prouve pas l'absence publique de cette version. Aucun recours au wheelhouse pour masquer le blocage, aucune installation système ni modification du venv initial. Le test ne valide donc pas encore l'installation complète depuis un clone.

**Résultats fournis depuis Ubuntu** : aucun nouveau résultat utilisateur dans cette préparation. Installation complète et cinq cas réseau directs restent **à valider** sur Ubuntu disposant des prérequis et d'un accès à l'index pip.

## Portabilité et installation depuis un clone

La procédure complète est dans le [README](../README.md). Après installation Ubuntu 24.04 / ROS 2 Jazzy et prérequis apt :

```bash
git clone https://github.com/5A-SRI-PGE-USINE4-0-2026/montrac.git
cd montrac
bash scripts/bootstrap_clone.sh
bash scripts/build_ros.sh
source scripts/ros_env.sh
bash scripts/validate_direct.sh
```

L'index pip doit fournir toutes les versions figées de requirements.txt. Le bootstrap est réservé à un nouveau clone sans `.venv` ; il ne remplace jamais l'environnement existant. Les modules système ROS/colcon et les outils de build sont obtenus par apt, les dépendances Python du projet dans `.venv/` seulement. La nouvelle ligne PyYAML rend explicite la dépendance de lecture YAML. L'installation éditable locale réutilise prepare_ros.sh, sans changer l'ancienne procédure hors ligne.

Les chemins des scripts sont dérivés de BASH_SOURCE, pas du nom utilisateur. `/opt/ros/jazzy` est le préfixe Ubuntu attendu ; les scripts ne ciblent pas Windows ou une distribution ROS différente. Les venv, overlays, symlinks et shebang générés sont propres au poste : ils ne sont pas copiés dans Git. Le dépôt dépend des paquets ROS système ; un clone seul ne les fournit pas. Le faux PLC et le driver se lancent dans deux terminaux selon le README, avec un chemin d'incertitude stable.

## Modifications de cette préparation

Fichiers existants modifiés : `.gitignore`, `requirements.txt`, `README.md`, `scripts/verify_direct_preservation.py`, `docs/AI_STATE.md`. Ajouts : `scripts/bootstrap_clone.sh`, `plc/README.md`, `docs/TEAM_INTEGRATION.md`, le présent rapport et `docs/PUBLICATION_FILES.txt`. Aucun code de fonctionnement direct ou historique, YAML, launch ou test existant modifié.

## Dernière revue demandée : cartographie et deux instances

**Confirmé localement** : aucun registre d'équipement codé en dur dans `direct_config.py`, `direct_bridge.py`, `direct_node.py`, `direct_server.py` ou le launch direct. Les constantes d'inventaire sont des noms d'équipements ; FC03/FC16 et bornes de protocole ne sont pas des adresses d'équipement. Le module historique `montrac_modbus/register_map.py` conserve volontairement ses offsets fixes de l'ancienne architecture suspendue ; il n'est pas utilisé par la passerelle directe.

**Dernier résultat agent : 133 tests sans sockets réussis en 2,42 s** (58 directs, 48 Python historiques, 27 ROS historiques) ; 63 cas directs collectés. Les deux nouveaux tests sans sockets vérifient deux cartes YAML différentes sur les 14 services/26 capteurs, la connexion par instance et la sélection du namespace par launch. La suite directe compte désormais **58 cas unitaires et cinq cas réseau**, soit **63 cas**. L'essai TCP supplémentaire utilise le vrai PyModbus et un YAML déplaçant tous les registres de 2000, un décalage PDU de 7 et Unit ID 8 ; exécuté ici, il échoue au bind local avant tout échange. Aucun succès TCP/DDS revendiqué. Les chemins YAML et les commandes pour deux instances sont dans [TEAM_INTEGRATION](TEAM_INTEGRATION.md).

**Limites** : `host` reste exclusivement 127.0.0.1 et le profil matériel interdit. Le namespace YAML est appliqué par `direct.launch.py` ; avec l'exécutable seul, il faut passer le namespace ROS. Les réglages sont indépendants au démarrage, sans reconfiguration dynamique. Le chemin durable d'incertitude est un argument launch distinct du YAML.

Seuls des tests et documents sélectionnés existants sont complétés dans cette dernière revue ; aucun fichier ajouté au manifeste de **79 fichiers**, aucun code de fonctionnement du driver modifié. Les résultats antérieurs ci-dessus restent datés de la première préparation.

## Commandes Git à exécuter ultérieurement par l'utilisateur

**Proposition** : créer dans l'organisation un dépôt vide, sans README/licence/.gitignore générés par GitHub ; établir les droits de diffusion et la licence avec l'équipe avant publication. Si le dépôt distant contient déjà des contributions, ne pas appliquer cette procédure de premier push et ne jamais forcer : récupérer et intégrer ce travail dans une démarche convenue.

Depuis la racine actuelle, lorsque la revue est terminée :

```bash
# Indexer uniquement les fichiers du manifeste relu (Git ne fait aucun commit ici).
git add --pathspec-from-file=docs/PUBLICATION_FILES.txt
git diff --cached --check
git diff --cached --stat
git diff --cached
# Après revue effective du contenu indexé et accord sur les droits :
git commit -m "Préparer le dépôt commun Montrac et la passerelle directe locale"
git remote add origin https://github.com/5A-SRI-PGE-USINE4-0-2026/montrac.git
git push -u origin main
```

Ne pas utiliser `git add -f`, ne pas pousser les fichiers exclus et ne pas forcer le push. Le remote doit être adapté si un collègue l'a configuré entre-temps. L'authentification GitHub se fait avec les outils du poste, jamais par un token inscrit dans une URL ou un fichier du dépôt. **Ces commandes ne sont pas exécutées par l'agent.**
