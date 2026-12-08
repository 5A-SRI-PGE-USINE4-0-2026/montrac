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

**Prochaine étape** : valider installation, compilation et les 63 tests depuis un clone vierge, sans réutiliser le venv, le wheelhouse, les artefacts ROS ou les états du poste initial ; puis préparer l'intégration avec les composants des collègues. Aucun accès aux automates physiques. Aucun commit ni push automatique.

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

## Démonstrateur manuel — trois terminaux Ubuntu

Arrêter les instances précédentes du démonstrateur direct avant de réutiliser le port 15030. Dans CHAQUE terminal, depuis la racine :

```bash
source scripts/ros_env.sh
export DIRECT_RUN="$MONTRAC_ROOT/.runtime/direct_demo"
mkdir -p "$DIRECT_RUN"
export ROS_HOME="$DIRECT_RUN/ros"
export ROS_LOG_DIR="$DIRECT_RUN/log"
export DIRECT_CONFIG="$MONTRAC_ROOT/ros2_ws/src/montrac_driver/config/direct_mock.yaml"
```

Le chemin DIRECT_RUN est stable entre les redémarrages de ce démonstrateur afin de préserver une éventuelle incertitude. Ne pas supprimer son fichier uncertainty.json ni changer de chemin pour débloquer une commande. Les tests automatisés utilisent des ressources distinctes. Les autres démonstrateurs peuvent conserver leur domaine mais doivent avoir un namespace distinct.

Terminal 1 — serveur fictif PyModbus, lecture des injections JSON locales :

```bash
ros2 run montrac_driver direct_mock_server \
  --config "$DIRECT_CONFIG" --sensor-file "$DIRECT_RUN/sensors.json"
```

Terminal 2 — driver (aucune initialisation SQLite) :

```bash
ros2 launch montrac_driver direct.launch.py \
  config:="$DIRECT_CONFIG" uncertainty_path:="$DIRECT_RUN/uncertainty.json"
```

Namespace du YAML par défaut : `/conveyor` ; surcharge possible avec `namespace:=conveyor_demo`. Tous les noms du code sont relatifs. Pour un autre circuit fictif, employer un port serveur, un profil, un namespace ET un chemin d'état distincts ; un même faux automate ne doit pas recevoir deux drivers.

Terminal 3 — découverte et état de liaison (attendre fresh=true et uncertain=false ; vérifier available_topics) :

```bash
ros2 service list -t
ros2 topic list -t
ros2 service type /conveyor/a1/set_direction
ros2 topic info /conveyor/ps1
ros2 topic echo /conveyor/connection_state --once
```

A1 droite, puis gauche : lancer chaque commande distinctement et observer le retour avant la suivante.

```bash
ros2 service call /conveyor/a1/set_direction std_srvs/srv/SetBool "{data: true}"
ros2 topic echo /conveyor/a1/right --once
ros2 service call /conveyor/a1/set_direction std_srvs/srv/SetBool "{data: false}"
ros2 topic echo /conveyor/a1/left --once
```

`success: true` prouve seulement la réponse Modbus. Pendant 0,3 s environ, les deux capteurs simulés sont false ; ensuite la cible devient true. Un echo --once trop tôt peut donc montrer false : pour observer toute la transition, lancer echo sans --once dans un terminal supplémentaire avant la commande. Aucun retour ne prouve un verrouillage mécanique.

Libérer puis refermer ST1 (requêtes explicites ; aucun retour physique de stop inventé) :

```bash
ros2 service call /conveyor/st1/set_release std_srvs/srv/SetBool "{data: true}"
ros2 service call /conveyor/st1/set_release std_srvs/srv/SetBool "{data: false}"
```

Observer les familles de capteurs (Ctrl+C entre les abonnements) :

```bash
ros2 topic echo /conveyor/ps1
ros2 topic echo /conveyor/cp1
ros2 topic echo /conveyor/cpi1
ros2 topic echo /conveyor/a1/right
ros2 topic echo /conveyor/a1/left
```

Injection fictive puis vérification ROS (le JSON est remplacé atomiquement ; aucune écriture Modbus de capteur par le driver) :

```bash
python - <<'PY'
import json, os
from pathlib import Path
path = Path(os.environ['DIRECT_RUN']) / 'sensors.json'
temporary = path.with_suffix('.json.tmp')
temporary.write_text(json.dumps({'ps1': True, 'cp1': True, 'cpi1': True}))
temporary.replace(path)
PY
ros2 topic echo /conveyor/ps1 --once
```

Modifier les booléens de ce JSON pour les essais suivants. Les capteurs de position peuvent également être injectés (`"a1/right"`, `"a1/left"`) ; cela peut volontairement produire une incohérence. Le faux PLC simule des états, pas les mécanismes réels ni leur sécurité. Arrêt des processus avec Ctrl+C ; aucune commande de mouvement ou d'arrêt physique n'est envoyée à la fermeture ou sur perte de liaison.

Les Bool ne contiennent ni validité ni timestamp : l'orchestrateur doit surveiller connection_state, sa fraîcheur de réception et available_topics. En cas d'erreur, les topics concernés deviennent silencieux ; une ancienne valeur retenue par un consommateur n'est pas une nouvelle observation. Une réponse perdue bloque les commandes durablement, mais les lectures peuvent reprendre. Aucun rejeu automatique.

## Préservation locale de l'ancien développement

`preservation/direct_transition/` contient une archive préalable de 60 fichiers et leurs empreintes. Elle reste intégralement sur le poste initial mais est exclue de Git : duplication des anciennes sources et présence de documents à diffusion non établie. La préparation courante n'a supprimé aucun fichier ancien.

Sur le poste initial seulement :

```bash
.venv/bin/python scripts/verify_direct_preservation.py
```

Un clone contient les anciennes sources et tests, mais pas cette archive ni les PDF originaux ; ce contrôle local n'est donc pas un prérequis d'installation ou de validation du clone.
