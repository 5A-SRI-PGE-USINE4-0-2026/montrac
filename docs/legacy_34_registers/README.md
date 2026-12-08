# Driver ROS 2 Montrac — spécifications revues

Projet PGE Industrie 4.0, UPSSITECH : driver ROS 2 Jazzy / Python / Modbus TCP pour deux circuits de convoyage à navettes, chacun commandé par un Schneider Electric M340.

**État au 25 novembre 2026 : adaptation ROS 2 A1 implémentée et compilée ; validation réseau en cours.** Le PDF de sept pages est maintenant analysé intégralement, schémas et tableau compris. La validation de l'installation réelle et l'accord sur le contrat Ladder restent à faire.

## Documents

| Document | Contenu |
|---|---|
| [AGENTS.md](AGENTS.md) | Règles permanentes |
| [AI_STATE.md](docs/AI_STATE.md) | Contexte, décisions et reprise |
| [HARDWARE_ANALYSIS.md](docs/HARDWARE_ANALYSIS.md) | Analyse des sept pages, 26 entrées/30 sorties et ambiguïtés |
| [ROS2_INTERFACES.md](docs/ROS2_INTERFACES.md) | Action aiguillage, service stop, topics d'état/diagnostic |
| [MODBUS_PROTOCOL.md](docs/MODBUS_PROTOCOL.md) | Profil v0.2, version applicative 2, cartographie provisoire complète |
| [PLC_INTERFACE_CONTRACT.md](docs/PLC_INTERFACE_CONTRACT.md) | Contrat autonome à discuter avec l'automaticien |
| [SOFTWARE_ARCHITECTURE.md](docs/SOFTWARE_ARCHITECTURE.md) | Deux packages futurs et définition du démonstrateur A1 |
| [VALIDATION_PLAN.md](docs/VALIDATION_PLAN.md) | Critères par brique et essais de panne |

## Décisions proposées

- Deux instances indépendantes : `/montrac/circuit_1` et `/montrac/circuit_2`, clients/configurations/journaux séparés.
- ROS exprime une intention métier ; l'automate conserve sorties, pneumatique, interverrouillages et sécurité.
- Une seule commande en cours par automate. Action `set_switch` et quatre topics implémentés pour A1 ; le service stop reste prévu pour une phase ultérieure.
- Cartographie réduite de **413 registres (37 plages)** à **34 registres contigus (1000–1033)**, toutes adresses provisoires. Clé époque automate + ID commande croissant, sans session supplémentaire.
- Écriture Modbus, acceptation PLC et résultat d'exécution restent distincts. Aucun rejeu automatique d'une commande incertaine.
- Le PDF ne fournit aucun retour physique de verrouillage ni de stop : ne pas les inventer. S1/PS1, association CPI, sorties PI et ST6 nécessitent clarification.

## Démonstrateur ROS 2 A1

Deux packages : `montrac_interfaces` (six messages et action SetSwitch) et `montrac_driver` (nœud Python, worker, conversions, YAML et launch). Stops, capteurs ROS, navigation et Gazebo ne sont pas implémentés. Le nœud réutilise intégralement le client Modbus validé, sans copie de la bibliothèque ni du protocole.

### Préparation et compilation

Depuis la racine du projet, avec le venv et les dépendances D1 déjà présents :

```bash
bash scripts/prepare_ros.sh
bash scripts/build_ros.sh
source scripts/ros_env.sh
ros2 interface show montrac_interfaces/action/SetSwitch
ros2 pkg executables montrac_driver
```

`prepare_ros.sh` active l'accès standard aux paquets Python système dans le venv (`include-system-site-packages=true`) et installe la bibliothèque unique en éditable, avec `--no-build-isolation --no-deps`. Aucun sudo pip, copie du module ou ajout manuel à sys.path. Les outils ROS Ubuntu deviennent accessibles avec les dépendances du venv. Ce choix rend aussi visibles deux incohérences de paquets système étrangers au projet dans pip check (tables/blosc2 et pynacl/cffi) ; aucun de ces paquets n'est utilisé ou modifié.

`build_ros.sh` exécute colcon avec `.venv/bin/python` et fixe les interpréteurs CMake. Les exécutables installés ont un shebang vers ce venv : son activation seule ne constitue pas la méthode d'intégration. Imports de rclpy, PyModbus et bibliothèque unique vérifiés depuis /tmp. Refaire l'installation éditable et la compilation si le dépôt/venv est déplacé.

`ros_env.sh` est à **sourcer dans chaque terminal**. Il charge Jazzy, le venv et l'overlay, et exporte MONTRAC_ROOT à partir de l'emplacement du script. Les commandes suivantes sont ensuite indépendantes du répertoire courant. Il isole ROS dans le domaine 73, sur localhost, avec un profil Fast DDS limité à 127.0.0.1 ; les logs restent dans le projet.

### Trois terminaux

Dans chaque terminal, commencer depuis la racine par :

```bash
source scripts/ros_env.sh
```

Terminal 1 — automate fictif existant, compteur d'époque conservé :

```bash
python -m montrac_modbus server --state "$MONTRAC_ROOT/.runtime/plc.sqlite3" --init-state
```

Terminal 2 — **une seule fois si le nouveau journal ROS est absent**, créer explicitement ce journal distinct du démonstrateur CLI :

```bash
ros2 run montrac_driver initialize_journal --journal "$MONTRAC_ROOT/.runtime/ros_montrac.sqlite3"
```

L'outil refuse de modifier un fichier déjà existant ; ne pas supprimer un journal pour lever une incertitude. Le nœud et le launch ne créent/réinitialisent jamais le journal.

Puis lancer le driver :

```bash
ros2 launch montrac_driver mock_a1.launch.py journal_path:="$MONTRAC_ROOT/.runtime/ros_montrac.sqlite3"
```

Terminal 3 — découverte locale et observation :

```bash
ros2 node list --no-daemon
ros2 topic list
ros2 action list -t
ros2 topic echo /montrac/connection_state --once --timeout 5
ros2 topic echo /montrac/switch_states --once --timeout 5
```

Attendre `command_enabled: true`, puis demander gauche et droite (point de vue navette) :

```bash
ros2 action send_goal /montrac/set_switch montrac_interfaces/action/SetSwitch "{switch_id: 1, target: 1}" --feedback --timeout 10
ros2 topic echo /montrac/switch_states --once --timeout 5
ros2 action send_goal /montrac/set_switch montrac_interfaces/action/SetSwitch "{switch_id: 1, target: 2}" --feedback --timeout 10
ros2 topic echo /montrac/command_status --once --timeout 5
ros2 topic echo /montrac/diagnostics --once --timeout 5
```

Résultat attendu : action SUCCEEDED, `status.outcome=4` (COMPLETED), `status.acceptance=1` (PLC_ACCEPTED), `observed_position=1` puis 2, `simulated=true`. Le feedback distingue WAITING_ACK, acceptation PLC et EXECUTING. Une cible déjà satisfaite termine sans nouvelle rotation. A2/A11/A12 restent UNAVAILABLE. Tous les objectifs concurrents/invalides sont refusés, ainsi que toutes les annulations après acceptation ; aucune annulation n'arrête physiquement le mécanisme.

Arrêter le driver puis le serveur avec Ctrl+C. Ne pas lancer simultanément les commandes gauche/droite du client CLI D1 : une seule instance de commande par automate est autorisée.

### Paramètres et disponibilité

Le fichier `ros2_ws/src/montrac_driver/config/mock_a1.yaml` fixe IP 127.0.0.1, port 15020, device_id=1 (seule valeur supportée par D1), mode mock, publications à 10 Hz, timeout TCP 0,5 s, ACK 2 s, exécution 3 s, péremption 1 s et reconnexion 0,5 s. Le namespace est un argument launch (défaut montrac), et journal_path un argument absolu obligatoire. Tous les paramètres du nœud sont immuables après démarrage.

Pour une future instance indépendante, choisir un namespace, une destination autorisée et **un autre fichier journal**. Exemple d'argument : `namespace:=montrac/circuit_1`. Le journal verrouillé ne peut pas être partagé par deux processus.

Le worker possède le client et SQLite, avec une seule demande active. Les callbacks ROS ne réalisent aucune I/O Modbus ; executor à trois threads et groupes de callbacks séparés. Une panne ne bloque pas les publications. Les états distinguent VALID, UNKNOWN, STALE, INVALID et UNAVAILABLE ; l'ancien stamp d'une observation réutilisée reste inchangé. Une action incertaine termine ABORTED, tandis que le worker continue uniquement les lectures/réconciliations. Un éventuel résultat tardif apparaît dans command_status. Aucune commande n'est rejouée au retour de la liaison.

### Tests ROS et non-régression

Tests sans réseau exécutables dans le sandbox :

```bash
source scripts/ros_env.sh
python -m pytest -q tests/test_protocol.py tests/test_model.py tests/test_journal.py
python -m pytest -q ros2_ws/src/montrac_driver/test/test_unit.py
```

Suite complète depuis Ubuntu, où TCP et DDS sont disponibles :

```bash
bash scripts/validate_ros.sh
```

Elle lance les **79 tests Python** (77 D1 conservés et deux régressions de délai ajoutées), puis les **39 tests de la couche ROS** (27 unitaires sans DDS et 12 essais réels DDS/TCP). Les tests d'adaptation unitaires utilisent des stubs explicitement identifiés ; les tests d'intégration utilisent le vrai client, PyModbus et un faux PLC sur socket locale. Les résultats courants sont détaillés dans AI_STATE et VALIDATION_PLAN ; ne pas présenter la création d'un participant DDS sans transport comme une validation réseau.

### Reproduire les échecs et mesurer la stabilité

**Dernier résultat Ubuntu communiqué : 6 échecs / 33 réussites ROS. La stabilisation reste à vérifier sur Ubuntu.** Les fixtures ont maintenant un namespace unique par instance ; elles attendent deux états de connexion récents et VALID ainsi que la disponibilité effective du worker avant les buts nominaux. Les refus intentionnels (concurrence, direction, équipement, journal absent) restent testés sans cette attente. Aucun but n'est renvoyé automatiquement.

Depuis la racine, exécuter chaque scénario problématique indépendamment :

```bash
bash scripts/check_ros_stability.sh 1 -k test_ros_left_right_feedback_and_final_position
bash scripts/check_ros_stability.sh 1 -k test_ros_already_satisfied_no_rotation
bash scripts/check_ros_stability.sh 1 -k test_ros_concurrent_and_cancel_refused_while_topics_continue
bash scripts/check_ros_stability.sh 1 -k test_ros_plc_fault
bash scripts/check_ros_stability.sh 1 -k test_ros_lost_commit_response_never_replayed
bash scripts/check_ros_stability.sh 1 -k test_ros_command_timeout_and_late_result
```

Suite des 39 tests, puis cinq suites successives dans des processus indépendants :

```bash
bash scripts/check_ros_stability.sh 1
bash scripts/check_ros_stability.sh 5
```

Chaque exécution conserve log, JUnit et chronologies JSON par fixture dans le chemin « Rapports complets » sous `.runtime/ros_stability/`. Le script échoue si **au moins une** suite échoue, même si les suivantes réussissent. Les traces contiennent les délais configurés, requêtes et trames/TID, durées TCP et acquisitions, intervalles des ticks PLC, transitions du worker, âge des données, buts/résultats et ressources avant/après nettoyage. Les échecs de nettoyage restent des erreurs de test ; toutes les étapes de fermeture sont tentées. Les délais TCP/heartbeat des fixtures n'ont pas été augmentés : ces mesures doivent justifier tout changement ultérieur.

Les messages d'erreur PyModbus sont attendus lors des injections de coupure/réponse perdue ; leur présence seule ne détermine pas l'échec du scénario. Aucun retry d'écriture ni rejeu après reconnexion n'est autorisé. Une observation reçue après le délai d'acquittement ou de résultat laisse l'action incertaine ; seule une réconciliation ultérieure peut constater le résultat tardif.

Non-régression des **77 tests historiques**, puis les deux nouveaux tests sans réseau :

```bash
source scripts/ros_env.sh
python -m pytest -q tests/test_protocol.py tests/test_model.py tests/test_journal.py tests/test_integration.py
python -m pytest -q tests/test_deadlines.py
```

## Démonstrateur Python/Modbus D1 conservé

A1 seul, **PyModbus 3.16.2**, Python 3.12, sans rclpy, ROS 2 ou Gazebo. Client et serveur acceptent exclusivement `127.0.0.1` et des ports non privilégiés. Les 34 registres sont exposés, les autres équipements restent indisponibles/invalides. La manœuvre représente abstraitement déverrouillage, rotation et reverrouillage, sans preuve de verrouillage mécanique.

### Environnement et dépendances

L'environnement `.venv/` et les archives `wheelhouse/` ont été préparés par l'utilisateur. Depuis la racine du projet :

```bash
source .venv/bin/activate
.venv/bin/python -m pip install --no-index --find-links=wheelhouse -r requirements.txt
.venv/bin/python -m pip check
```

Pour une nouvelle machine disposant du support venv/ensurepip, créer d'abord l'environnement avec `python3 -m venv .venv`. Si ce support manque, préparer un environnement virtuel et pip séparément avant ces commandes ; ne pas utiliser sudo pip ni installer dans le Python système. L'agent a constaté l'absence de pip/ensurepip initialement ; l'utilisateur a ensuite préparé les dépendances depuis Ubuntu.

`requirements.txt` fige PyModbus, pytest et les dépendances de pytest. PyYAML 6.0.4 est également présent dans l'environnement utilisateur mais n'est pas nécessaire à D1 : les paramètres de cette brique passent par la CLI, pas par YAML. `.venv/`, `wheelhouse/`, caches, états SQLite et futurs build/install/log ROS sont ignorés par Git.

### Deux terminaux : essai nominal

Terminal 1 :

```bash
.venv/bin/python -m montrac_modbus server --init-state
```

Terminal 2 :

```bash
.venv/bin/python -m montrac_modbus state
.venv/bin/python -m montrac_modbus left --init-journal
.venv/bin/python -m montrac_modbus right
```

`--init-state` et `--init-journal` autorisent la création initiale de fichiers absents ; ils n'effacent jamais un état existant. Les lancements suivants peuvent omettre ces options. Arrêter le serveur avec Ctrl+C. Le compteur d'époque est conservé dans `.runtime/plc.sqlite3`, le journal client dans `.runtime/client.sqlite3`. **Ne pas les supprimer pour contourner une commande incertaine.**

Les sorties présentent connexion, version, époque, position, identité de commande, acceptation, exécution et résultat final. Les sorties de tests et l'exemple effectivement observé sont consignés dans [AI_STATE.md](docs/AI_STATE.md). `--initial left` permet une position initiale différente ; `--movement 0.5` règle la durée fictive.

### Défaut et perte de communication

Après arrêt du précédent serveur, terminal 1, pour simuler une cible non atteinte :

```bash
.venv/bin/python -m montrac_modbus server --fault --fault-timeout 1
```

Terminal 2 : demander une position différente de la position initiale ; par défaut droite, donc :

```bash
.venv/bin/python -m montrac_modbus left
```

Le résultat doit être FAILED/EXECUTION_TIMEOUT et la position inconnue. Ce défaut n'est pas réarmé automatiquement ; arrêter/reprendre le serveur fait changer son époque, sans réinitialiser son compteur persistant.

Pour une coupure pendant le mouvement, terminal 1 après arrêt du serveur précédent :

```bash
.venv/bin/python -m montrac_modbus server --disconnect 2
```

Terminal 2 :

```bash
.venv/bin/python -m montrac_modbus left --reconnect
```

Le client signale l'incertitude puis attend le retour et **réconcilie uniquement par lectures**. Le modèle continue pendant la coupure ; le listener redémarre ensuite avec la même époque. Variante de réponse FC06 perdue : lancer le serveur avec `--drop-commit-response`, puis la même commande client avec `--reconnect`.

Sans `--reconnect`, le journal conserve l'incertitude. Consultation ultérieure, sans aucun renvoi :

```bash
.venv/bin/python -m montrac_modbus reconcile
```

Une nouvelle époque ou l'absence de résultat corrélé ne clôture pas une ancienne incertitude ; aucune commande supplémentaire n'est alors autorisée. Si un ordre est déjà à la cible, il est acquitté et terminé sans nouvelle rotation. `--request-id UUID` permet une même identité applicative sans nouvel envoi ; ne pas générer automatiquement un nouvel UUID pour relancer un ordre incertain.

Codes de sortie CLI : 0=terminé avec succès (ou lecture d'état), 1=résultat terminal refusé/en défaut, 2=erreur ou résultat incertain. `python -m montrac_modbus --help` et l'aide de chaque sous-commande présentent les options.

### Instrumentation

`.runtime/trace.jsonl` contient les requêtes/réponses PyModbus décodées (fonction, adresse, données, temps monotone) ; `.runtime/stats.json` expose compteur de manœuvres, phase abstraite et époque. Ce sont des fichiers locaux d'essai, **pas des registres ajoutés au protocole**. Ils permettent de vérifier qu'un doublon ou une reconnexion ne produit pas une seconde rotation.

### Tests

```bash
.venv/bin/python -m pytest -v
```

Tous les serveurs de test sont locaux, sur ports éphémères, avec états temporaires et arrêt systématique. Sans accès réseau dans le sandbox, seule la partie indépendante de TCP peut être exécutée :

```bash
.venv/bin/python -m pytest -q tests/test_protocol.py tests/test_model.py tests/test_journal.py
```

**Résultat fourni par l'utilisateur depuis Ubuntu : 77 tests réussis, 0 échec, en 3,50 s**, dont 31 intégrations avec véritables connexions TCP PyModbus et 46 tests unitaires. L'agent a exécuté les 46 tests unitaires avec succès ; ses tentatives TCP sont bloquées par EPERM à l'ouverture de socket, sans skip ni faux transport. Les tests couvrent nominal, défauts, doublons, concurrence, incohérence, péremption, coupures et redémarrages.

## Structure effectivement implémentée

```text
montrac_modbus/
  __init__.py
  __main__.py       # CLI
  register_map.py   # offsets et profil communs
  protocol.py       # constantes métier, types et codec
  endpoint.py       # restriction loopback commune
  model.py          # logique A1 sans transport
  server.py         # serveur PyModbus et injections de panne
  journal.py        # époque et journal durable SQLite
  client.py         # communication, suivi et réconciliation
tests/             # conftest + protocole, modèle, journal, intégration
requirements.txt
.gitignore
```

Le module D1 reste à sa place d’origine et est maintenant installable en éditable via pyproject.toml ; le worker ROS importe cette même source. Les tests D1 restent dans tests/.

## Limites et suite

Le modèle valide le contrat applicatif, pas une logique Ladder, une sécurité industrielle ou un câblage réel. Deux fichiers d'état distincts ne constituent pas un verrou multiclient du PLC ; l'exclusivité du client est un prérequis de déploiement. La perte totale des fichiers d'état exige une procédure explicite, jamais une nouvelle initialisation automatique. Les critères matériels, adresses réelles et ambiguïtés du PDF restent à traiter avec l'automaticien.

L'inventaire initial signalait ROS Jazzy/rclpy et Gazebo Sim 8.15.0, mais ils ne sont ni utilisés ni modifiés par D1. Le test industriel ancien sur 10.100.12.122:502 reste une déclaration utilisateur, non reproduite.

**Périmètre d’arrêt : chaîne ROS 2 A1 fictif.** Toute extension aux stops, à Gazebo ou au matériel exige une nouvelle instruction. Aucun automate physique contacté, aucun PDF modifié, aucun commit/push.
