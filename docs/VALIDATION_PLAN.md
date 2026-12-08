# Validation de la passerelle directe — 8 décembre 2026

**Périmètre autorisé** : faux PLC complet sur 127.0.0.1, aucun matériel ni réseau industriel. Le [plan précédent](legacy_34_registers/VALIDATION_PLAN.md) reste historique ; ses résultats ne valident pas la voie directe. La stabilisation de l'ancien protocole est suspendue.

## Validation courante depuis Ubuntu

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

## Historique des vérifications de l’agent dans le sandbox

Ces essais antérieurs restent consignés pour leur provenance ; la validation directe complète est désormais réussie depuis Ubuntu comme indiqué ci-dessus.

| Vérification | Résultat et portée |
|---|---|
| PDF Interfaces, quatre pages | Texte et rendu inspectés, tableaux lisibles ; version non indiquée ; limites dans le contrat direct |
| colcon, scripts/build_ros.sh | Deux packages compilés ; aucun téléchargement ni installation |
| direct_tests/test_direct_unit.py | 58 cas sans sockets ; doublures explicitement identifiées |
| Non-régression Python accessible | 48 cas : protocol/model/journal/deadlines |
| Non-régression ROS accessible | 27 cas : test_unit.py historique, sans DDS |
| Premier essai TCP direct | ÉCHEC au démarrage : bind 127.0.0.1:0 refusé dans le sandbox ; aucune validation TCP, aucun skip |
| Nouvelle suite complète | 63 cas (58 unitaires et cinq réseau), tous réussis depuis Ubuntu selon le résultat utilisateur |

Les cas sans réseau couvrent le YAML et le profil matériel interdit, l'inventaire exact des 14 services/26 publishers et les callbacks réelles avec doublures ROS, noms relatifs, huit directions d'aiguillage, vingt valeurs de stops, polarités inversées, décalage %MW/PDU, contiguïté des lectures, adresses null, erreurs Modbus et lectures tronquées, valeurs inattendues, incohérence droite/gauche, péremption (y compris cycle multibloc lent), refus de concurrence, verrou interprocessus, marqueur d'incertitude et persistance après redémarrage, reconnexion en lecture sans rejeu et retries=0. Le modèle fictif est testé avec transition (0,0) puis cible ; cela ne valide aucune mécanique réelle.

**Dernière vérification YAML** : deux profils fictifs indépendants relus depuis le disque, toutes les adresses déplacées, blocs espacés, polarités inversées, décalage PDU 7 ; contrôle des 28 commandes et 26 lectures logiques par profil avec doublures unitaires. Ports, Unit IDs, timeouts, namespaces et chemins d'incertitude distincts vérifiés. Substitutions launch vérifiées sans DDS. L’essai réel `yaml-remapped` avait échoué au bind 127.0.0.1:0 dans le sandbox (un échec, quatre désélectionnés) ; il est désormais inclus dans les 63 tests réussis depuis Ubuntu.

## Procédure de répétition : clone vierge (validation acquise sur 67df08b)

Sur Ubuntu 24.04 / ROS 2 Jazzy avec les prérequis apt du [README](../README.md), dans un nouvel emplacement sans copie d'artefacts locaux :

```bash
git clone https://github.com/5A-SRI-PGE-USINE4-0-2026/montrac.git
cd montrac
git rev-parse HEAD
bash scripts/bootstrap_clone.sh
bash scripts/build_ros.sh
source scripts/ros_env.sh
bash scripts/validate_direct.sh
```

**Résultat acquis selon l'utilisateur** : toutes ces étapes ont réussi dans le clone indépendant au commit 67df08b, avec les résultats détaillés ci-dessus. Pour une répétition future, consigner de nouveau la révision et les résultats effectivement obtenus. La prochaine étape est la démonstration manuelle décrite dans le [README](../README.md), puis l'intégration avec les collègues selon [TEAM_INTEGRATION](TEAM_INTEGRATION.md). Aucun accès matériel autorisé.

## Commandes de répétition sous Ubuntu

Depuis la racine, sans serveur manuel requis :

```bash
bash scripts/build_ros.sh
bash scripts/validate_direct.sh
```

Seulement les quatre essais TCP, puis seulement DDS (tous utilisent TCP réel) :

```bash
bash scripts/validate_direct.sh direct_tests/test_direct_network.py -k 'not real_dds'
bash scripts/validate_direct.sh direct_tests/test_direct_network.py -k real_dds
```

Le script accepte des arguments pytest ; si un chemin est fourni, il remplace la sélection complète. Sans argument, il sélectionne direct_tests. Chaque exécution crée un ROS_HOME/ROS_LOG_DIR temporaire distinct ; tests utilisent tmp_path pour configurations/état, port éphémère local et namespace UUID. Profil Fast DDS local conservé, domaine 73. Aucune découverte industrielle. Aucun skip conditionnel aux erreurs de sockets.

Critères des cinq essais réseau :

1. Deux cas (carte originale et carte déplacée via YAML, décalage PDU 7 et Unit ID 8) : vrais ModbusTcpClient et ModbusTcpServer PyModbus ; 28 écritures FC16 (true/false pour chacun des 14 services), adresses et valeurs vérifiées côté serveur ; lecture des 26 capteurs et injection PS/CP.
3. Réponse FC16 perdue après application : une seule requête côté serveur, résultat incertain, reconnexion en lecture, aucun rejeu, même après redémarrage du worker.
4. Perte du serveur : plus aucune donnée publiable, aucune commande de repli ; retour de la liaison sans écriture.
5. Vrai graphe DDS dans namespace unique : 14 types SetBool et 26 Bool exacts, publication des 26 topics, appels vrais ROS des 14 services dans les deux sens, injection de capteur observée, puis silence métier et diagnostic indisponible après coupure TCP. Nettoyage borné des threads, worker, executor, nœuds, contexte et serveur.

Demonstrateur manuel complet : [README](../README.md), commandes conformes au PDF p.2–4. En cas d'échec, conserver le traceback et le marqueur d'incertitude ; aucun renvoi automatique de requête. Le retour Ubuntu réussi est enregistré ci-dessus ; il ne valide pas les automates physiques.

Non-régression historique accessible sans réseau :

```bash
source scripts/ros_env.sh
python -m pytest -q tests/test_protocol.py tests/test_model.py tests/test_journal.py tests/test_deadlines.py
python -m pytest -q ros2_ws/src/montrac_driver/test/test_unit.py
python scripts/verify_direct_preservation.py
```

Les anciennes suites TCP/action restent en place (`tests/test_integration.py`, `montrac_driver/test/test_ros_integration.py`) ; aucune correction/stabilisation de cette voie n'a été reprise. Les anciens journaux/compteurs n'ont pas été effacés.

## Avant toute utilisation matérielle

**À valider avec les collègues et l'automaticien** : convention %MW/PDU, toutes les polarités, 16 retours encore inconnus, nature des commandes maintenues/impulsionnelles, remise à zéro, arbitrage et interverrouillages Ladder, conditions de télécommande, absence de rejeu sur trames, durée des impulsions CP versus 10 Hz, protocole de fraîcheur orchestrateur, comportement physique de repli défini par l'automate. Le [contrat direct](DIRECT_REGISTER_CONTRACT.md) rassemble ces points. Même une suite locale verte ne débloque pas le profil matériel ; nouvelle autorisation et protections revues nécessaires.
