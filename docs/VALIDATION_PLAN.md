# Validation de l’intégration IHM — 10 décembre 2026

**Déclaré par l'utilisateur — Ubuntu, branche `feature/integration-ihm`, avant les corrections d'affichage du 10 décembre** : deux packages compilés en **2,53 s** ; `scripts/validate_ihm.sh` : **123 passed in 19.73s** ; historiques : **75 passed in 0.67s**, soit **198 tests réussis, dont les sept scénarios réseau**. Démonstration graphique réussie : faux automate, passerelle, IHM et diagnostics ; A1 droite/gauche, ST1 et PI1 manuels ; PS1 → NAV_1, destination T3_P3, orientation A1 et passage ST1 ; injections PS2/CPI1 → arrivée détectée et demande PI1. Coupure : observations indisponibles et pilotage désactivé ; reconnexion : observations seules, sans réactivation automatique. Ces injections fictives ne valident aucun déplacement physique de navette.

**Déclaré par l'utilisateur — validation finale sous Ubuntu du 10 décembre 2026, après les quatre corrections d'affichage** : compilation des deux packages ROS 2 en **2,43 secondes** ; `scripts/validate_ihm.sh` : **127 passed in 19.99s** ; tests historiques : **75 passed in 0.67s** ; total **202 tests réussis, dont les sept scénarios réseau**. `git diff --check` : aucune erreur. Suppression de `AGENTS.md` confirmée par l'utilisateur. Ces résultats sont fournis depuis Ubuntu ; l'agent n'a pas relancé les tests lors de cette mise à jour documentaire.

**Confirmé localement — après correction** : **195 passed in 2.95s**, sans sockets (58 directs + 62 intégration/adaptateur + 75 historiques). Quatre cas de non-régression ajoutés, dont le rendu Tk exercé avec doubles de widgets sans fenêtre. Aucun résultat TCP/DDS ni démonstration graphique post-correction exécuté par l'agent. Le total **202** (127 intégrés/directs + 75 historiques) est désormais acquis sous Ubuntu selon le résultat utilisateur ci-dessus.

**À valider** : contrôle visuel des quatre affichages corrigés ; aucun résultat utilisateur fourni pour ces nouveaux contrôles visuels. Contrats, Ladder, mécanique et sécurité physique restent à valider séparément ; profil matériel toujours interdit. Aucun commit/push/merge automatique.

Depuis la racine du dépôt sous Ubuntu, sans serveur manuel :

```bash
bash scripts/build_ros.sh
bash scripts/validate_ihm.sh
source scripts/ros_env.sh
python -m pytest -q tests/test_protocol.py tests/test_model.py tests/test_journal.py tests/test_deadlines.py ros2_ws/src/montrac_driver/test/test_unit.py
```

**Résultat acquis selon l’utilisateur après correction** : 127 cas directs/intégration, puis 75 historiques accessibles, soit **202 réussites** pour ce périmètre. Rapports détaillés optionnels : ajouter `--junitxml=.runtime/ihm_validation.xml` au script de validation et un chemin distinct à la commande des tests historiques. Les suites historiques TCP/action sont conservées et suspendues ; elles ne sont pas relancées par cette procédure.

Contrôles des sept cas réseau : deux cartes YAML (originale/déplacée), réponse perdue sans rejeu y compris redémarrage, coupure sans commande de repli, interfaces ROS DDS, chaîne adaptateur/supervision sans Tk et chaîne avec réponse perdue. PyModbus et TCP réels, DDS réel, uniquement boucle locale. Les assertions d'inventaire des cas existants incluent désormais 18 services et 40 observations ; les vérifications originales ne sont pas supprimées.

Les nouveaux tests sans sockets couvrent correspondances des méthodes, 26 capteurs et 14 retours de consigne, JSON compatible, fraîcheur/diagnostic/perte de disponibilité, refus/timeout/réponse tardive, marqueur persistant, déduplication, contradictions et délai de transition, concurrence sans file, namespace, démarrage/arrêt avec doubles ROS, couche historique interdite, adresses PI déplacées et polarités. La supervision est exercée sans Tk.

**Conservation locale** : `.venv/bin/python scripts/verify_ihm_preservation.py` et `.venv/bin/python scripts/verify_direct_preservation.py`. Le premier vérifie neuf originaux archivés et les six fichiers Unity inchangés ; les archives locales sont ignorées et ne sont pas des prérequis d'un clone.

**À revalider manuellement après correction** : « ROS INDISPONIBLE » en coupure, effacement du message d’attente au retour de ROS PRET, diagnostic PI1 relue ACTIVE puis INACTIVE même pilotage décoché, robot P3 et navettes gris pendant la coupure. Vérifier de nouveau l’absence de reprise automatique. La démonstration initiale est acquise selon le résultat utilisateur ci-dessus. Commandes en terminaux distincts dans le [rapport IHM](IHM_INTEGRATION_REPORT.md#démonstration-manuelle-sous-ubuntu--à-exécuter-par-lutilisateur). Conserver tous les marqueurs ; aucune suppression pour faire passer un essai. Aucun matériel, merge, commit ou push.

---

## Historique de la validation directe antérieure — état au 8 décembre 2026

Les résultats et prochaines étapes ci-dessous décrivent les révisions antérieures ; l'état courant et les commandes d'intégration figurent ci-dessus.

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
