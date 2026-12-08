# Montrac — PGE Industrie 4.0, UPSSITECH

Dépôt commun de l’équipe : [5A-SRI-PGE-USINE4-0-2026/montrac](https://github.com/5A-SRI-PGE-USINE4-0-2026/montrac).

**Déclaré par l'utilisateur** : deux circuits Montrac, chacun piloté par un Schneider M340. Le dépôt accueillera le driver, le programme automate, l'orchestrateur, Gazebo et les configurations communes.

**Confirmé localement au 8 décembre 2026** : passerelle directe implémentée, quatre aiguillages et dix stops (`std_srvs/srv/SetBool`), 26 topics capteurs (`std_msgs/msg/Bool`). Compilation vérifiée localement ; validation complète de la passerelle directe, TCP/DDS inclus, réussie depuis Ubuntu selon le résultat fourni par l’utilisateur : **63 passed in 13.31s** (`bash scripts/validate_direct.sh`). Client et faux serveur acceptent seulement `127.0.0.1`, avec ports non privilégiés. Le profil matériel est interdit à l'exécution.

## Architecture et composants

```text
Orchestrateur (futur) → services ROS 2 → montrac_driver → Modbus TCP → PLC
                         ↑                  │                      │
                         └─ topics Bool ────┴──── lectures ─────────┘
Gazebo (futur) : interfaces communes, provenance simulée explicite
Bringup commun (futur) : configurations et launch par circuit
```

Aujourd'hui, le PLC est exclusivement le serveur fictif PyModbus. ROS transmet des intentions ; l'automate garde les sorties physiques, la pneumatique, les interverrouillages et la sécurité. Réponse Modbus, acceptation applicative et résultat physique sont trois niveaux distincts. Aucune commande incertaine n'est rejouée automatiquement, même après redémarrage. Aucune perte de communication ne déclenche de commande physique de repli.

| Emplacement | Rôle |
|---|---|
| `ros2_ws/src/montrac_driver/` | Driver direct, serveur fictif, YAML, launch et ancienne adaptation ROS conservée |
| `ros2_ws/src/montrac_interfaces/` | Messages et action historiques, conservés pour l'ancien développement |
| `montrac_modbus/`, `tests/` | Bibliothèque et tests historiques 34 registres/SQLite |
| `direct_tests/` | Validation indépendante de la voie directe |
| `plc/` | Accueil du programme M340, non fourni |
| `scripts/`, `config/` | Installation, compilation, validation et isolation DDS locale |
| `docs/` | Contrats et procédures ; organisation future dans [TEAM_INTEGRATION](docs/TEAM_INTEGRATION.md) |

L'ancienne architecture action/34 mots/SQLite est suspendue ; ses sources, tests et contrats sont conservés. Elle n'est pas le protocole de la passerelle directe. Voir le [README historique](docs/legacy_34_registers/README.md).

## Installation depuis un nouveau clone

Ubuntu 24.04, Python 3.12 et ROS 2 Jazzy sont requis. Installer Jazzy depuis les paquets officiels Ubuntu selon la procédure ROS 2 (dépôt apt ROS configuré). Les commandes suivantes sont à exécuter sur le poste Ubuntu de chaque contributeur ; elles n'ont pas été exécutées sur le système par cette préparation.

```bash
sudo apt update
sudo apt install python3-venv python3-pip python3-setuptools python3-wheel \
  python3-colcon-common-extensions python3-empy python3-yaml \
  ros-jazzy-ros-base ros-jazzy-rmw-fastrtps-cpp \
  ros-jazzy-ament-cmake ros-jazzy-rosidl-default-generators \
  ros-jazzy-rosidl-default-runtime ros-jazzy-diagnostic-msgs \
  ros-jazzy-std-srvs ros-jazzy-launch-ros ros-jazzy-ament-index-python \
  ros-jazzy-unique-identifier-msgs

git clone https://github.com/5A-SRI-PGE-USINE4-0-2026/montrac.git
cd montrac
bash scripts/bootstrap_clone.sh
bash scripts/build_ros.sh
source scripts/ros_env.sh
```

`bootstrap_clone.sh` crée `.venv/` avec accès aux modules ROS/colcon installés par apt, installe `requirements.txt` depuis l'index pip puis la bibliothèque locale en éditable sans isolation de build. Aucun wheelhouse ni ancien venv n'est nécessaire. L'accès à l'index de paquets est nécessaire à cette étape. PyModbus est figé à 3.16.2, PyYAML à 6.0.4. Le script refuse de remplacer un `.venv` existant ; après un échec, corriger la cause et reprendre explicitement l'installation dans cet environnement, sans toucher aux états d'exécution.

Pour le poste existant déjà équipé, `bash scripts/prepare_ros.sh` réutilise les dépendances présentes sans téléchargement, puis `bash scripts/build_ros.sh`. Sourcer `scripts/ros_env.sh` dans chaque terminal ; il configure Jazzy, le venv et l'overlay, domaine DDS 73 et communications limitées à localhost. Ne pas déplacer un venv ou un workspace déjà construit : reconstruire dans le nouveau chemin. Les scripts déduisent la racine depuis leur emplacement, sans nom d'utilisateur codé en dur.

## Tests et état de validation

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

**Prochaine étape** : démonstration manuelle des interfaces ROS 2 avec le faux automate, selon les commandes du [README](README.md). L'intégration avec les composants des collègues viendra ensuite. Aucun accès matériel ; aucun commit ni push automatique.

```bash
source scripts/ros_env.sh
python -m pytest -q direct_tests/test_direct_unit.py
bash scripts/validate_direct.sh
```

La suite directe contient 63 cas : 58 sans sockets et cinq essais réels PyModbus/TCP, dont l'intégration ROS/DDS. Aucun serveur manuel n'est requis. Les fixtures emploient des ports éphémères, namespaces UUID et états temporaires distincts. Ne pas considérer un refus de socket comme une validation ; aucun skip ou faux transport ne remplace le réseau réel. Le [rapport de préparation](docs/REPOSITORY_PUBLICATION.md) distingue les vérifications courantes et leurs limites.

Les suites historiques (`scripts/validate_ros.sh`, `scripts/check_ros_stability.sh`) restent disponibles et séparées : leur stabilisation réseau est suspendue. La validation matérielle est interdite, même après succès de tous les tests locaux.

## Contrats et contributions

Les [interfaces ROS 2](docs/ROS2_INTERFACES.md) recensent exactement **14 services et 26 topics métier**, plus le diagnostic complémentaire `connection_state`. Le [contrat Modbus direct](docs/DIRECT_REGISTER_CONTRACT.md) sépare les propositions des collègues, les conventions fictives et les inconnues matérielles. Les registres 130–145 sont fictifs ; aucune cartographie M340 n'est validée. Les analyses PDF antérieures restent référencées par nom, pages et empreinte ; les originaux ne sont pas distribués tant que leurs droits ne sont pas établis.

Pour ajouter un composant, suivre [TEAM_INTEGRATION](docs/TEAM_INTEGRATION.md). Les packages orchestrateur, simulation et bringup sont proposés, absents et non implémentés. Employer des namespaces et configurations distincts par circuit. Le dossier [plc](plc/README.md) explique les livrables attendus du responsable automate.

**Points documentaires à valider avec l’équipe** : droits des auteurs sur les sources et analyses, choix de licence (métadonnées actuelles TODO), diffusion des documents dérivés. Aucun droit sur les documents tiers n'est supposé. Les secrets, adresses de production et configurations locales ne doivent pas entrer dans Git. La publication initiale est enregistrée dans le [rapport du dépôt commun](docs/REPOSITORY_PUBLICATION.md). Cette mise à jour documentaire ne réalise aucun nouveau commit ou push.

## Démonstration manuelle — quatre terminaux Ubuntu

**Proposition de procédure, à exécuter par l'utilisateur** dans le clone validé ; aucune démonstration manuelle encore rapportée. Arrêter normalement avec Ctrl+C les anciennes instances de ce démonstrateur avant de réutiliser 127.0.0.1:15030. Un seul serveur fictif et un seul driver utilisent ce profil. Aucun automate réel.

Dans **chacun des quatre terminaux**, commencer par ce bloc (adapter seulement le chemin du clone si nécessaire) :

```bash
cd "$HOME/montrac_validation/montrac"
source scripts/ros_env.sh
export DIRECT_RUN="$MONTRAC_ROOT/.runtime/direct_demo"
export DIRECT_CONFIG="$MONTRAC_ROOT/ros2_ws/src/montrac_driver/config/direct_mock.yaml"
export ROS_HOME="$DIRECT_RUN/ros"
export ROS_LOG_DIR="$DIRECT_RUN/log"
mkdir -p "$ROS_HOME" "$ROS_LOG_DIR"
```

Le script source Jazzy, le nouveau venv et l'overlay compilé ; il configure le domaine DDS 73 et limite les communications à localhost. Garder le même DIRECT_RUN lors des redémarrages : ne pas effacer uncertainty.json, changer son chemin ou renvoyer automatiquement une commande pour contourner une incertitude.

Terminal 1 — démarrer le faux automate PyModbus, puis le laisser tourner :

```bash
ros2 run montrac_driver direct_mock_server \
  --config "$DIRECT_CONFIG" \
  --sensor-file "$DIRECT_RUN/sensors.json"
```

Attendu : `PLC DIRECT FICTIF 127.0.0.1:15030`.

Terminal 2 — démarrer le driver direct, puis le laisser tourner (aucune initialisation SQLite) :

```bash
ros2 launch montrac_driver direct.launch.py \
  config:="$DIRECT_CONFIG" \
  uncertainty_path:="$DIRECT_RUN/uncertainty.json"
```

Le namespace `/conveyor` vient du YAML. Pour une autre instance fictive : profil, port, namespace et chemin d'état distincts selon [TEAM_INTEGRATION](docs/TEAM_INTEGRATION.md). Le profil matériel reste interdit.

Terminal 4 — surveiller le diagnostic pendant toute la démonstration :

```bash
ros2 topic echo /conveyor/connection_state std_msgs/msg/String --full-length
```

Attendre `connected: true`, `fresh: true`, `simulated: true`, `uncertain: false` dans le JSON du champ data ; available_topics doit contenir les 26 capteurs et unavailable_topics être vide. Les clés et booléens sont encodés en JSON (`"fresh": true`, etc.). Le diagnostic doit continuer d'arriver ; son ancienne valeur n'est pas une preuve de fraîcheur. Si uncertain est true ou si une commande échoue, arrêter la séquence de commandes et examiner le diagnostic ; aucun renvoi automatique.

Terminal 3 — découvrir les interfaces :

```bash
ros2 node list
ros2 node info /conveyor/montrac_direct
ros2 service list -t
ros2 topic list -t
ros2 service type /conveyor/a1/set_direction
ros2 topic info /conveyor/ps1
```

Attendu : 14 services métier SetBool, 26 topics métier Bool et le diagnostic complémentaire connection_state (String). Les interfaces ROS internes, dont les services de paramètres, ne font pas partie de ces 14 services. La liste exhaustive est dans [ROS2_INTERFACES](docs/ROS2_INTERFACES.md).

Toujours dans le terminal 3, exécuter les commandes suivantes **une par une**, en contrôlant la réponse et le résultat avant de poursuivre. A1 à droite :

```bash
ros2 service call /conveyor/a1/set_direction std_srvs/srv/SetBool '{data: true}'
ros2 topic echo /conveyor/a1/right std_msgs/msg/Bool --once --filter 'm.data' --timeout 10
```

Attendu : réponse success=true, puis data=true du capteur droit simulé. Le filtre attend une valeur vraie, au lieu de prendre le premier false de la transition. Ensuite A1 à gauche :

```bash
ros2 service call /conveyor/a1/set_direction std_srvs/srv/SetBool '{data: false}'
ros2 topic echo /conveyor/a1/left std_msgs/msg/Bool --once --filter 'm.data' --timeout 10
```

Le délai simulé est d'environ 0,3 s avec les deux retours faux pendant la transition. Un timeout de l'observation n'est pas une autorisation de renvoyer l'ordre. success=true atteste seulement la réponse Modbus ; le capteur observé est simulé, sans preuve de verrouillage mécanique.

ST1 — autoriser le passage puis retirer l'autorisation, avec deux requêtes explicites séparées :

```bash
ros2 service call /conveyor/st1/set_release std_srvs/srv/SetBool '{data: true}'
ros2 service call /conveyor/st1/set_release std_srvs/srv/SetBool '{data: false}'
```

Attendu : success=true pour chaque transmission. Aucun retour physique de stop n'est documenté ; aucun topic de position de stop n'est inventé.

Injection fictive de PS1, CP1 et CPI1 depuis le terminal 3 (remplacement atomique du JSON local, aucune écriture de capteur par le driver) :

```bash
python - <<'PY_INJECT'
import json, os
from pathlib import Path
path = Path(os.environ['DIRECT_RUN']) / 'sensors.json'
temporary = path.with_suffix('.json.tmp')
temporary.write_text(json.dumps({'ps1': True, 'cp1': True, 'cpi1': True}))
temporary.replace(path)
PY_INJECT
ros2 topic echo /conveyor/ps1 std_msgs/msg/Bool --once --filter 'm.data' --timeout 10
ros2 topic echo /conveyor/cp1 std_msgs/msg/Bool --once --filter 'm.data' --timeout 10
ros2 topic echo /conveyor/cpi1 std_msgs/msg/Bool --once --filter 'm.data' --timeout 10
```

Attendu : data=true sur chacun des trois topics. Pour vérifier le retour à false, remplacer les trois True par False dans le bloc Python, puis observer chaque topic avec `--filter 'not m.data'`. Le JSON persiste entre redémarrages ; son contenu n'est pas réinitialisé par cette procédure. Le faux automate simule des états, pas le déplacement réel ni la sécurité.

Arrêt : Ctrl+C dans le terminal 2 (driver), puis 1 (serveur), puis 4 (diagnostic). Conserver le répertoire DIRECT_RUN et ses éventuels marqueurs. Aucune commande physique de repli n'est envoyée sur fermeture ou perte de liaison.

Les Bool n'ont ni timestamp ni validité : les consommateurs doivent surveiller connection_state, sa fraîcheur de réception et available_topics. En cas d'erreur, les topics concernés deviennent silencieux ; une ancienne valeur retenue par un consommateur n'est pas une mesure actuelle. Les lectures peuvent reprendre après reconnexion, sans rejeu d'une écriture incertaine.

## Préservation locale de l'ancien développement

`preservation/direct_transition/` contient une archive préalable de 60 fichiers et leurs empreintes. Elle reste intégralement sur le poste initial mais est exclue de Git : duplication des anciennes sources et présence de documents à diffusion non établie. La préparation courante n'a supprimé aucun fichier ancien.

Sur le poste initial seulement :

```bash
.venv/bin/python scripts/verify_direct_preservation.py
```

Un clone contient les anciennes sources et tests, mais pas cette archive ni les PDF originaux ; ce contrôle local n'est donc pas un prérequis d'installation ou de validation du clone.
