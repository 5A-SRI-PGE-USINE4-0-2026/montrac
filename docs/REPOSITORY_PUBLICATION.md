# Publication du dépôt GitHub commun — 8 décembre 2026

## État courant et provenance

**Résultat fourni par l'utilisateur depuis Ubuntu** : `bash scripts/validate_direct.sh` → **63 passed in 13.31s**. La suite directe complète est réussie : 58 tests sans sockets et cinq essais réels PyModbus/TCP, dont l'intégration ROS/DDS et la cartographie déplacée par YAML. Ce résultat valide les scénarios locaux fictifs de cette suite, sans validation matérielle.

**Publication déclarée par l'utilisateur** : premier commit `50ab91c`, message `Initial Montrac ROS 2 and Modbus integration`, 79 fichiers versionnés ; push réussi sur `main` dans [le dépôt commun Montrac](https://github.com/5A-SRI-PGE-USINE4-0-2026/montrac). **Confirmé localement** : le commit, son message et les 79 fichiers suivis correspondent. Le push et le résultat Ubuntu sont enregistrés tels que fournis ; aucune vérification distante ni relance des tests par l'agent lors de cette mise à jour.

**Validation depuis un clone vierge — résultat fourni par l'utilisateur** : Ubuntu 24.04 / ROS 2 Jazzy, dossier indépendant `~/montrac_validation/montrac`, commit testé **67df08b**.

| Étape | Résultat fourni |
|---|---|
| `git clone` | Réussi |
| `bash scripts/bootstrap_clone.sh` | Réussi : téléchargement des dépendances et création d'un nouveau venv |
| `bash scripts/build_ros.sh` | Deux packages compilés en 13 secondes |
| `bash scripts/validate_direct.sh` | **63 passed in 13.31s**, TCP/DDS inclus |
| Indépendance | Aucun venv ni artefact de compilation repris du dépôt initial |

**Avertissement déclaré par l'utilisateur** : pip a signalé une dépendance système PyTables/blosc2 ; aucune conséquence constatée sur la compilation ou les tests. Cet avertissement est consigné sans modifier les paquets système ; sa cause précise et ses versions ne sont pas établies par ce compte rendu.

**Confirmé localement** : HEAD correspond à `67df08b` (`Document successful direct bridge integration tests`) ; scripts, points d'entrée et arguments de démonstration vérifiés. Les résultats du clone sont fournis par l'utilisateur ; l'agent n'a ni effectué ce clone ni relancé les essais réseau pendant cette mise à jour.

**Prochaine étape** : démonstration manuelle des interfaces ROS 2 avec le faux automate, selon les commandes du [README](../README.md). L'intégration avec les composants des collègues viendra ensuite. Aucun accès matériel ; aucun commit ni push automatique.

Les vérifications de préparation ci-dessous sont conservées comme historique. L'index vide et l'absence de commit/remote décrivaient uniquement l'examen initial ; la publication initiale est désormais réalisée. Aucun travail de collègue récupéré ou modifié par cette mise à jour.

## Arborescence publiée initialement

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

La liste des 79 fichiers sélectionnés pour la publication initiale est [PUBLICATION_FILES.txt](PUBLICATION_FILES.txt). Elle ne constitue pas un index Git. Tous les modules, tests, ressources ament, `package.xml`, CMakeLists, setup.py/setup.cfg, YAML et launch nécessaires sont présents. Les futurs packages ne sont pas créés ; leur rôle est décrit dans [TEAM_INTEGRATION](TEAM_INTEGRATION.md).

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

**Points documentaires à valider avec l’équipe** : propriété et diffusion des sources, analyses et documents dérivés ; licence commune et auteurs (les métadonnées des deux packages portent encore `TODO: License declaration`). Aucune licence n'a été inventée. L'exclusion des PDF ne vaut pas autorisation de publier leurs analyses. L'absence de secret détecté par une recherche ciblée ne garantit pas l'absence de toute information confidentielle ; relire le contenu indexé avant publication.

## Historique des vérifications de préparation effectuées par l’agent

Les refus de socket ci-dessous sont des résultats antérieurs du sandbox ; la validation TCP/DDS directe a depuis réussi sous Ubuntu. La validation depuis clone vierge a également réussi sur 67df08b selon les résultats Ubuntu consignés en tête de ce rapport.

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

**Résultat fourni depuis Ubuntu, reçu après la préparation** : **63 passed in 13.31s** avec `bash scripts/validate_direct.sh`, TCP/DDS inclus. La validation complète depuis un clone vierge a depuis réussi sur 67df08b ; prochaine étape : démonstration manuelle avant l’intégration avec les collègues.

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

**Dernier résultat agent : 133 tests sans sockets réussis en 2,42 s** (58 directs, 48 Python historiques, 27 ROS historiques) ; 63 cas directs collectés. Les deux nouveaux tests sans sockets vérifient deux cartes YAML différentes sur les 14 services/26 capteurs, la connexion par instance et la sélection du namespace par launch. La suite directe compte désormais **58 cas unitaires et cinq cas réseau**, soit **63 cas**. L'essai TCP supplémentaire utilise le vrai PyModbus et un YAML déplaçant tous les registres de 2000, un décalage PDU de 7 et Unit ID 8 ; lors de sa tentative dans le sandbox, il avait échoué au bind local avant tout échange. Il fait désormais partie de la suite complète réussie depuis Ubuntu. Les chemins YAML et les commandes pour deux instances sont dans [TEAM_INTEGRATION](TEAM_INTEGRATION.md).

**Limites** : `host` reste exclusivement 127.0.0.1 et le profil matériel interdit. Le namespace YAML est appliqué par `direct.launch.py` ; avec l'exécutable seul, il faut passer le namespace ROS. Les réglages sont indépendants au démarrage, sans reconfiguration dynamique. Le chemin durable d'incertitude est un argument launch distinct du YAML.

Seuls des tests et documents sélectionnés existants sont complétés dans cette dernière revue ; aucun fichier ajouté au manifeste de **79 fichiers**, aucun code de fonctionnement du driver modifié. Les résultats antérieurs ci-dessus restent datés de la première préparation.

## Publication initiale réalisée ; aucune commande de premier push à rejouer

**Déclaré par l'utilisateur** : commit `50ab91c`, message `Initial Montrac ROS 2 and Modbus integration`, 79 fichiers versionnés et push réussi sur `main`. Les anciennes instructions de création du dépôt et de premier push sont remplacées par cet enregistrement : ne pas recréer le remote ou le commit initial.

**Suite autorisée** : démonstration manuelle ROS 2 avec le faux automate selon le [README](../README.md), puis intégration avec les composants des collègues. La validation depuis clone vierge est acquise selon les résultats utilisateur sur 67df08b. Cette mise à jour reste locale et non commitée ; aucun commit ni push automatique. Ne pas forcer de push et préserver les contributions des collègues. Aucun accès aux automates physiques.
