# État courant — clone vierge validé, démonstration manuelle à réaliser (8 décembre 2026)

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

**Publication antérieure déclarée par l'utilisateur** : premier commit `50ab91c`, message `Initial Montrac ROS 2 and Modbus integration`, 79 fichiers versionnés et push réussi sur main dans `https://github.com/5A-SRI-PGE-USINE4-0-2026/montrac`. Le clone testé porte maintenant sur `67df08b` ; ne pas confondre cette révision avec celle du premier commit.

**Décision et suite autorisée** : validation depuis clone vierge acquise selon les résultats Ubuntu fournis. Prochaine étape : démonstration manuelle ROS 2 avec le serveur fictif direct, dans le clone validé ; protocole exact à quatre terminaux dans README. Observer connection_state, A1 droite/gauche, autorisation ST1 et injections PS/CP/CPI. L'intégration avec les composants des collègues viendra ensuite ; aucun orchestrateur ou Gazebo implémenté par cette mise à jour.

**Travaux de cette mise à jour** : README, présent état, VALIDATION_PLAN et rapports d'implémentation/publication mis à jour. Commandes existantes vérifiées via setup.py, YAML, launch, ros_env.sh, index des exécutables ROS, aide du serveur, arguments launch et aide de topic echo (filter/once/timeout). Aucun lancement du serveur ou du driver par l'agent. Aucun code fonctionnel, test, script, YAML ou interface modifié ; aucune dépendance installée ou modifiée. Aucun commit/push automatique.

**Confirmé localement — contrôle final** : seuls les cinq documents annoncés sont modifiés ; code, tests, scripts, YAML et interfaces inchangés. `git diff --check`, liens locaux, blocs Markdown, syntaxe Bash et injection Python du README vérifiés. Aucune modification indexée ; HEAD reste 67df08b. Aucun test réseau relancé pour cette mise à jour documentaire.

**Limites** : aucune démonstration manuelle encore rapportée. Tous les essais restent fictifs, en boucle locale 127.0.0.1 ; le profil matériel est interdit à l'exécution. Ne jamais effacer ou déplacer un marqueur d'incertitude pour permettre un nouvel ordre, ni renvoyer automatiquement un ordre incertain. L'ancienne architecture action/34 mots/SQLite reste suspendue. La licence collective et les droits des documents dérivés ne sont pas établis par les tests ou le push.

## Historique conservé — états antérieurs remplacés par l'état courant ci-dessus

Les mentions de validation en attente, d'index vide, d'absence de commit/push ou de blocage sandbox ci-dessous sont des constats historiques à leur étape respective. Elles ne décrivent pas l'état courant et leurs anciennes suites autorisées ne sont plus la prochaine étape.

---

# Dernière vérification avant publication — 8 décembre 2026

**Déclaré par l'utilisateur** : vérifier l'externalisation des registres, tester un YAML fictif différent, préciser deux configurations indépendantes et les commandes Git ; aucun commit/push.

**Confirmé localement — revue** : registres de la passerelle directe exclusivement issus des champs YAML *_mw et mw_to_pdu_delta. L'ancienne cartographie fixe dans montrac_modbus/register_map.py appartient au développement suspendu, non utilisé par la passerelle directe. Inventaire de noms et contraintes de paires contiguës restent fixes. Fichiers exacts et procédure deux circuits dans docs/TEAM_INTEGRATION.md.

**Confirmé localement — tests ajoutés** : deux tests dans direct_tests/test_direct_unit.py : deux YAML relus du disque, registres déplacés séparément et espacés, polarités inversées, delta PDU 7, ports/Unit IDs/timeouts distincts ; 28 commandes et 26 observations par profil via doublures explicitement unitaires ; maps du faux PLC construites sans démarrer le réseau. Sélection du namespace YAML et surcharge launch vérifiées sans DDS. Paramétrage du cas TCP existant avec YAML déplacé de 2000, delta 7 et Unit ID 8 ajouté dans direct_tests/test_direct_network.py. Aucun code de fonctionnement, YAML partagé ou test historique modifié.

**Résultats agent/sandbox** : 58 tests directs sans sockets réussis ; avec 48 Python historiques et 27 ROS unitaires : **133 passed in 2.42s**. **63 cas directs collectés** (58 sans sockets, cinq réseau). Cas TCP yaml-remapped exécuté : un échec au bind 127.0.0.1:0, quatre désélectionnés ; aucune validation TCP/DDS, aucun skip ou faux transport d'intégration. Préservation des 60 contenus archivés vérifiée. Manifeste exact toujours 79 fichiers, index vide et aucun remote. Aucun résultat Ubuntu supplémentaire.

**Limites confirmées** : host seulement 127.0.0.1, ports non privilégiés, matériel interdit ; paramètres par instance au démarrage, pas à chaud. Namespace YAML appliqué par direct.launch.py ; exécutable seul demande un namespace ROS explicite (défaut /conveyor). uncertainty_path est séparé du YAML, absolu et durable par circuit. Documents et décompte courant des tests actualisés sans ajouter de fichier au manifeste.

**Suite autorisée / à valider** : exécuter sur Ubuntu `bash scripts/validate_direct.sh` pour les cinq cas réseau, dont la carte déplacée ; aucune réussite TCP revendiquée avant résultat. Installation neuve et droits/licence toujours à valider comme ci-dessous. Commandes de commit/push fournies pour exécution ultérieure par l'utilisateur, dépôt distant vide uniquement. Arrêt sans indexation, commit, push ni accès matériel.

---

# Préparation du dépôt commun — 8 décembre 2026

**Déclaré par l'utilisateur** : préparer le dépôt GitHub `5A-SRI-PGE-USINE4-0-2026/montrac`, sans commit ni push. Documenter les futurs composants sans les implémenter. Aucun accès matériel autorisé.

**Confirmé localement — examen initial** : branche main sans commit, index vide, aucun remote. Arborescence complète examinée, y compris artefacts locaux ; sources directes et historiques présentes. Installation précédente dépendante d'un venv préexistant ; PyYAML absent de requirements.txt. Licences des packages encore TODO.

**Décisions et travaux** : exclusions des états, caches, secrets et documents originaux sans droit de diffusion établi ; preservation conservé intégralement mais exclu (archive de 60 fichiers faisant doublon et contenant les documents originaux). Sources historiques toujours versionnables. Ajout du bootstrap nouveau clone, PyYAML figé, README commun, plc/README et guide de contribution ; aucun changement de logique du driver. Le vérificateur de préservation reconnaît uniquement deux modifications de métadonnées supplémentaires (.gitignore et requirements.txt) ; archive et empreintes inchangées.

**À valider** : droits de diffusion des analyses et des sources dérivées, licence collective et auteurs ; création/accès au dépôt distant non vérifiés. Les originaux PDF et idee_variable.txt sont conservés localement, pas distribués. Leurs analyses antérieures et empreintes restent ci-dessous ; aucune nouvelle révision PDF introduite.

**Confirmé localement — vérifications finales** : deux packages compilés (2,54 s), 131 tests sans sockets réussis (1,63 s), scripts Bash et XML valides ; 60 fichiers archivés vérifiés. Aucun code direct/historique, YAML, launch ou test modifié. Sources et scripts sans chemin utilisateur actif ; ancien shebang conservé dans cet historique seulement. Recherche ciblée de secrets sans candidat détecté. Installation dans une copie candidate sans venv/wheelhouse initiaux bloquée au téléchargement pip (NewConnectionError), donc installation complète non validée. Essai TCP réel bloqué au bind 127.0.0.1:0, aucun succès TCP/DDS annoncé. Détails et manifeste dans docs/REPOSITORY_PUBLICATION.md et docs/PUBLICATION_FILES.txt.

**Contrôle final de publication** : 79 fichiers dans le manifeste, concordance avec les candidats Git ; 20 exclusions représentatives et liens locaux ajoutés vérifiés ; index vide, aucun fichier préexistant supprimé, seuls cinq fichiers existants modifiés comme annoncé. Aucun commit/push ni accès matériel.

**Suite autorisée** : relire droits/licence et contenu candidat ; confirmer installation depuis clone et quatre essais réseau sur Ubuntu. Commandes de premier commit/push documentées pour une exécution ultérieure par l’utilisateur, sur dépôt distant vide uniquement. Arrêt avant indexation, commit et push. Les essais physiques restent interdits.

---

# Phase directe — état de reprise au 8 décembre 2026

**Déclaré par l’utilisateur** : passerelle directe complète autorisée (4 aiguillages, 10 stops fictifs, 26 topics). Ancienne action/34 mots/SQLite suspendus ; ne pas reprendre leur stabilisation. Aucun matériel, orchestrateur, navigation, Gazebo, simulation Ali, commit/push.

**Confirmé localement — sources** : lecture de AGENTS/README/état initial, PDF `Interfaces_ROS2_Convoyeur.docx.pdf` quatre pages extrait et rendu/inspecté intégralement, aucun schéma, tableaux lisibles, sans version interne. SHA-256 `aa3a3db4fe5de232c9b19c2be9a2091d147e5ccbb47836ec66c369d4a747c7c6`. Analyse page par page, ambiguïtés et provenance dans DIRECT_REGISTER_CONTRACT. `idee_variable.txt` inchangé, SHA-256 `7ab166c333292f8732493818bc0a96d751594651991a0a9b9c441596e58b1502`. Ancien PDF matériel inchangé, SHA-256 `b4c8d7ab60de7c7433207fc9f9fb7120e082d509a73f5abb135e37ae85d69ad5` ; analyse de sept pages déjà conservée dans HARDWARE_ANALYSIS.

**Confirmé localement — conservation** : 60 fichiers sources/documents préexistants archivés AVANT intervention sous preservation/direct_transition/before.tar.gz + sha256.json. `python scripts/verify_direct_preservation.py` vérifie les contenus sans extraction ; 50 originaux inchangés, 10 modifications prévues de documentation/métadonnées. Toutes les sources de montrac_modbus, anciens modules ROS, interfaces, YAML/launch et suites historiques restent identiques. Aucun journal/compteur supprimé ou réinitialisé ; artefacts build/install/log régénérés par compilation. Copies lisibles des quatre spécifications précédentes dans docs/legacy_34_registers.

**Implémenté** : direct_config/bridge/node/server ajoutés dans montrac_driver existant ; direct_montrac_node et direct_mock_server ajoutés sans remplacer montrac_node. Deux profils YAML, direct.launch.py ; 14 services SetBool et 26 publishers Bool dynamiques, noms relatifs, namespace YAML /conveyor configurable au launch. Worker unique, file à une réservation, accès sérialisés, FC16 d'une paire one-hot maintenue, polarités et décalage PDU externes. retries=0. Marqueur durable avant écriture et verrou exclusif : incertitude persistante bloque toutes les commandes y compris après redémarrage, aucune levée automatique. Lecture/reconnexion seule après panne ; aucune commande de repli. Lectures par blocs contigus, valeurs 0/1 seulement, paires incohérentes indisponibles, pas de publication si données absentes ou périmées. Âge conservateur depuis le début du cycle pour ne pas rajeunir une acquisition multibloc lente. Diagnostic connection_state JSON standard avec disponibilité par topic, âge/estampille, simulated et uncertain.

**Conventions fictives / hypothèse** : %MW=offset PDU, directions maintenues FC16, retour (0,0) pendant 0,3 s puis cible simulée ; retours CP/CPI/position 130–145 exclusivement fictifs. Serveur réel PyModbus limité à 127.0.0.1, injection via JSON local. Aucun retour de stop ou verrouillage physique inventé. Profil matériel : adresses connues issues des collègues, 16 retours null, IP/décalage null, exécution rejetée avant tout client.

**Vérifications agent/sandbox** : dernier build colcon = deux packages réussis en 2,52 s. Nouvelle suite = 56 cas unitaires sans sockets réussis ; non-régression accessible = 48 Python + 27 ROS réussis ; total **131 passed in 1.68s**, JUnit .runtime/direct_validation/unit.xml. Compileall et bash -n réussis. Une tentative TCP réelle a échoué au démarrage (Could not start listen / could not bind 127.0.0.1:0) sous les restrictions réseau ; aucun skip, aucun faux transport et aucune validation TCP/DDS affirmée. Trois autres scénarios réseau fournis mais non exécutés dans le sandbox. Collection totale attendue : 60 cas directs.

**Résultats fournis depuis Ubuntu** : aucun pour la nouvelle voie. Ne pas réutiliser les anciens résultats comme preuve de validation directe. Aucune dépendance réinstallée ; environnement .venv, Jazzy, PyModbus 3.16.2 et PyYAML existants conservés, protections Fast DDS inchangées.

**Dernière revue** : réservation de commande libérée avant la réponse de service, après le cycle courant ; un appel explicite suivant ne rencontre plus un worker encore réservé par sa lecture. Une lecture qui échoue après une écriture confirmée ne change pas cette confirmation en échec d’écriture. Test de fin de réservation ajouté au cas existant ; passage final 131/131 et recompilation réussis. Launch --show-args, CLI --help et collecte de 60 cas vérifiés sans sockets.

**Documents** : AGENTS, README, ROS2_INTERFACES, SOFTWARE_ARCHITECTURE et VALIDATION_PLAN actualisés ; ancien MODBUS_PROTOCOL et PLC_INTERFACE_CONTRACT identifiés comme historiques par un bandeau ; nouveau DIRECT_REGISTER_CONTRACT et DIRECT_IMPLEMENTATION_REPORT. Liste des fichiers et compte rendu dans ce dernier.

**Suite autorisée** : exécuter depuis Ubuntu `bash scripts/build_ros.sh` puis `bash scripts/validate_direct.sh` (56 unitaires + quatre essais réseau réels, ports éphémères, namespaces UUID, ROS_HOME et états temporaires distincts). Lire le résultat avant de revendiquer TCP/DDS valide ; corriger uniquement la voie directe si nécessaire. Démonstrateur manuel complet dans README. Ne pas contourner les restrictions du sandbox ni supprimer un marqueur pour réussir un test. Aucun besoin de lancer le serveur manuel pour la suite automatisée.

**À valider avec collègues/automaticien** : 16 adresses inconnues, %MW/PDU, polarités, mode et remise à zéro, cohérence FC16/Ladder, conditions de télécommande/interverrouillages/repli physique, impulsions CP face à 10 Hz, fraîcheur orchestrateur, PS1. Même après succès local, le matériel reste interdit : nouvelle autorisation et contrat/protections revus nécessaires.

## État précédent conservé ci-dessous (historique, périmètre remplacé)

# État de reprise — ROS 2 A1, validation finale en attente

Date : 25 novembre 2026. **Phase courante : stabilisation, résultat Ubuntu reçu = 6 échecs / 33 réussites en 19,39 s ; chaîne non encore stable.** Périmètre autorisé : chaîne locale **ROS 2 → client Modbus existant → A1 fictif → ROS 2**. Implémentation et compilation réalisées ; relance finale des tests DDS/TCP demandée à l'utilisateur, résultat non encore reçu. Ne pas annoncer la phase complètement validée avant ce retour. Aucun arrêt de travail demandé par l'utilisateur ; « reprends » signifiait poursuivre cette même phase.

## Règles et historique utiles

Lire AGENTS.md et les documents de spécification avant reprise. Aucun automate réel, réseau industriel, stop, navigation, Gazebo, simulation d'Ali ou autre projet à modifier. Aucun commit/push autorisé. L'automate garde séquences et sécurité ; une réponse Modbus positive n'est ni un ACK applicatif ni une fin physique. Jamais de rejeu d'ordre incertain.

Deux passes de spécification : premier brouillon à 413 mots, puis PDF intégralement analysé et profil ramené à **34 mots/version 2**, retenu par l'utilisateur. D1 Python/Modbus ensuite implémenté et validé : 77 tests (46 unitaires, 31 vrais TCP), puis CLI gauche/droite. L'ajout ROS a initialement conservé les sources D1 ; la stabilisation corrige maintenant un contrôle d'échéance du client, sans changement de protocole.

PDF : `docs/Automatismes_Convoyeurs à navettes.pdf`, 7 pages, SHA-256 `b4c8d7ab60de7c7433207fc9f9fb7120e082d509a73f5abb135e37ae85d69ad5`, inchangé. HARDWARE_ANALYSIS conserve pages, 26 entrées/30 sorties et ambiguïtés S1/PS1, CPI, PI, ST6, absence de retour physique de verrouillage/stop. Aucun constat terrain ni cartographie réelle validée.

Tous les fichiers du dépôt étaient non suivis au début de cette phase ; préserver le travail existant. Aucune utilisation de Git pour committer/pousser.

## Implantation courante

Bibliothèque unique à la racine : `montrac_modbus/` (client, protocole, cartographie, endpoint, journal, modèle, serveur, CLI). Sources initialement conservées (inventaire /tmp/montrac_d1_hashes.json). Pendant la stabilisation, modification minimale de client.py `_wait` et ajout de tests/test_deadlines.py ; les 77 tests historiques ne sont pas modifiés. Aucun codec, journal, serveur ou registre changé.

Packages créés dans ros2_ws/src :

- `montrac_interfaces` : ament_cmake, CMakeLists/package.xml, six messages StateHeader/CommandKey/SwitchState/SwitchStateArray/ConnectionState/CommandStatus et action SetSwitch. Types/supports C/C++/Python générés.
- `montrac_driver` : ament_python, setup.py/setup.cfg/package.xml/resource, modules montrac_node.py, worker.py, settings.py, conversions.py, initialize_journal.py et __init__.py ; config/mock_a1.yaml ; launch/mock_a1.launch.py ; test/test_unit.py et test/test_ros_integration.py.

Racine : pyproject.toml pour l'installation éditable de montrac-modbus-core 0.1.0 ; scripts/prepare_ros.sh, build_ros.sh, ros_env.sh, validate_ros.sh ; config/fastdds_local.xml. .gitignore complété pour les métadonnées générées *.egg-info. README, AGENTS et quatre documents de spécification demandés actualisés. Les deux contrats Modbus sont inchangés dans cette phase : aucune évolution du protocole.

## Architecture du nœud

`/montrac/driver`, noms relatifs. Action set_switch (A1 seulement), topics switch_states/connection_state/command_status/diagnostics. Aucun service stop, capteur ROS ou backend Gazebo.

Un worker unique **construit, utilise et ferme** MontracClient et SQLite dans son thread. Il réutilise submit/wait_ack/wait_result/reconcile et lit les états du journal existant ; aucune réécriture de codec, doublon, identité, ACK ou persistance. Reconnexions par lectures/réconciliation seulement. Un Future renvoie le résultat à ROS, une file bornée transporte le feedback, des dataclasses immuables exposent les observations. Une erreur de journal après soumission possible reste INDETERMINATE et inhibe les nouveaux ordres tant qu'un résultat corrélé ne prouve pas sa clôture.

Executor à trois threads ; action en ReentrantCallbackGroup, timer en MutuallyExclusiveCallbackGroup distinct. Le callback d'exécution attend le Future sans I/O Modbus ; les autres callbacks et publications restent disponibles. Verrou court de réservation d'objectif, un seul objectif actif, refus de toute annulation après acceptation. Arrêt du worker avant executor/action/node, aucune consigne physique de repli.

Le but accepté signifie réservation ROS, pas acceptation PLC. Feedback WAITING_ACK puis ACK/EXECUTING. COMPLETED exige résultat corrélé + position cible ; résultat simulated=true et source FAKE, aucune preuve mécanique de verrouillage. Perte/timeout après publication possible → action ABORTED/INDETERMINATE ; résultat tardif sur command_status seulement. A2/A11/A12 sont UNAVAILABLE.

StateHeader contient stamp/source/quality/age_ms ; estampille conservée pour une observation réutilisée, âge monotone, anciennes positions STALE sur coupure. observation_fresh exige aussi âge et corrélation à la commande courante : un ancien boot n'est pas fraîchement confirmé.

## Paramètres et journaux

Namespace initial montrac, IP exclusivement 127.0.0.1, port 15020, mode mock et device_id=1 (seule valeur supportée par D1). Publications 10 Hz, timeout TCP 0,5 s, ACK 2 s, exécution 3 s, péremption 1 s, reconnexion 0,5 s ; paramètres immuables après démarrage. Settings rejette toute IP industrielle, port privilégié, mode réel, ID autre que 1, délais invalides et journal relatif/absent du paramétrage.

Le launch exige `journal_path` absolu et ne crée aucun fichier d'état. Outil séparé `ros2 run montrac_driver initialize_journal --journal <chemin absolu>` : sans réseau, création seulement explicite, refus de toucher un fichier existant. Journal ROS proposé `.runtime/ros_montrac.sqlite3`, différent de `.runtime/client.sqlite3` de D1 ; un autre chemin pour chaque future instance. Un fichier verrouillé ne peut pas être partagé.

## Python, ROS et compilation

Ubuntu 24.04.5, Python 3.12.3, Jazzy, rclpy 7.1.12. ament_cmake/rosidl_default_generators/diagnostic_msgs/launch_ros présents. ament_python n'est pas indexé comme package autonome ; le support a été vérifié par import de colcon_ros.task.ament_python.build et build réel.

Venv .venv préparé par l'utilisateur : PyModbus 3.16.2, pytest 9.2.0, PyYAML 6.0.4. Initialement setuptools absent du venv ; outils Ubuntu disponibles (setuptools 68.1.2, wheel 0.42.0, colcon, empy). Choix standard configuré : **include-system-site-packages=true**, sans modification du Python système. Cette visibilité expose deux incohérences système étrangères au projet dans pip check : tables/blosc2 et pynacl/cffi. Elles sont documentées et laissées intactes.

Installation unique en éditable : `.venv/bin/python -m pip install --no-index --no-build-isolation --no-deps -e .`. Le script prepare_ros.sh réalise la configuration locale et l'installation sans index/version-check. Aucun ajout manuel de sys.path ni PYTHONPATH propre à la bibliothèque. Import depuis /tmp confirmé : montrac_modbus.__file__ pointe vers la source racine, avec rclpy et PyModbus importables dans le même interpréteur.

Compilations réellement exécutées : interfaces seules 12,9 s ; `bash scripts/build_ros.sh` → **2 packages finished [11.6s]** ; après métadonnées de test, driver seul → 1 package finished [1.86s]. Colcon lancé par `.venv/bin/python -m colcon`, Python3_EXECUTABLE/PYTHON_EXECUTABLE fixés au venv. Shebang installé de montrac_node : `/home/marius/montrac_ros2_driver/.venv/bin/python`. Exécutables indexés montrac_node et initialize_journal. Typesupport SetSwitch importé/vérifié. `ros2 launch ... --show-args` valide namespace/config/journal obligatoire.

## Isolation réseau et commandes

Sourcer scripts/ros_env.sh dans chaque terminal : Jazzy, venv, overlay, MONTRAC_ROOT indépendant du cwd ; ROS_DOMAIN_ID=73, ROS_LOCALHOST_ONLY=1, ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST, ROS_STATIC_PEERS vide, rmw_fastrtps_cpp, profil Fast DDS UDP avec interfaceWhiteList 127.0.0.1. ROS_HOME et ROS_LOG_DIR dans le projet. ROS_LOCALHOST_ONLY est déprécié dans Jazzy mais toujours appliqué ; le profil limite aussi l'interface. Ne pas retirer ces restrictions.

Préparation/compilation : `bash scripts/prepare_ros.sh`, `bash scripts/build_ros.sh`. Terminal 1 : `python -m montrac_modbus server --state "$MONTRAC_ROOT/.runtime/plc.sqlite3" --init-state`. Terminal 2 : initialisation manuelle du journal ROS s'il est absent, puis `ros2 launch montrac_driver mock_a1.launch.py journal_path:="$MONTRAC_ROOT/.runtime/ros_montrac.sqlite3"`. Terminal 3 : listes nœuds/topics/actions, echo des quatre topics, `ros2 action send_goal /montrac/set_switch montrac_interfaces/action/SetSwitch "{switch_id: 1, target: 1}" --feedback --timeout 10`, puis target 2. Toutes commandes détaillées dans README.

## Tests : résultats réellement acquis

- D1 précédent : 77/77, 3,50 s, fourni par l'utilisateur depuis Ubuntu ; CLI RIGHT → LEFT (boot1/id1) puis RIGHT (id2), ACK/progression/DONE, compteur de vie évolutif.
- Non-régression avant stabilisation : **77 passed in 3.51s**, sortie fournie par l'utilisateur lors de `bash scripts/validate_ros.sh`. À relancer après correction du contrôle d'échéance du client.
- Agent/sandbox : 46 tests unitaires D1, 46 réussis en 0,12 s ; 27 tests unitaires ROS, 27 réussis en 0,58 s au dernier passage.
- Hook colcon : premier essai exécutait 0 test avec unittest (code 5). Ajout justifié de tests_require=['pytest'] et test_depend python3-yaml, puis rebuild. `colcon test --packages-select montrac_driver --pytest-args -q <chemin test_unit.py>` → 27 passés ; `colcon test-result --verbose` → **27 tests, 0 errors, 0 failures, 0 skipped**.
- Première exécution Ubuntu de la suite ROS : **38 réussites, 1 échec en 13,36 s** (39 tests). Les échanges nominal, défaut métier, concurrence, annulation, coupure/reconnexion sans rejeu, réponse perdue, timeout/résultat tardif et arrêt fonctionnent ; l'échec est l'assertion du niveau de diagnostic dans test_ros_plc_fault.
- Cause vérifiée localement : DiagnosticStatus.ERROR et le champ byte level sont **bytes b'\x02'**, pas l'entier 2. L'assertion erronée `level == 2` était donc toujours fausse. Correction minimale : comparer à DiagnosticStatus.ERROR, en conservant l'exigence d'un diagnostic ERROR. Aucun comportement retiré pour faire passer le test.
- Relance Ubuntu reçue après cette correction : **6 échecs / 33 réussites en 19,39 s**, nominal, déjà satisfait, concurrence/annulation, défaut, réponse perdue et délai/résultat tardif. Les résultats antérieurs ne prouvent donc pas la stabilité. Nouvelle relance instrumentée en attente, voir ci-dessous.

La suite complète est scripts/validate_ros.sh (désormais 79 Python : 77 D1 + deux régressions d'échéance, puis 39 ROS : 27 sans DDS et 12 vrais DDS/TCP). Pas de skip ni faux transport d'intégration. Les stubs unitaires sont explicitement identifiés. Les fixtures ferment serveurs, worker, executor et contexte avec bornes.

Le sandbox interdit sockets TCP/UDP et getifaddrs : un essai Node DDS y crée un objet malgré les erreurs de transport EPERM ; cela **ne valide pas les communications**. Ne pas contourner. Les résultats réseau sont ceux fournis depuis Ubuntu.

## État de fin et suite autorisée

Liens Markdown/blocs vérifiés, XML packages/profil DDS valides, scripts bash syntaxiquement valides, PDF inchangé. Code construit dans ros2_ws ; pas d'autre projet ni simulation modifiée. Modification D1 de stabilisation décrite ci-dessous. Aucun commit/push.

Reste dans cette phase : recevoir et analyser la relance des 39 tests, corriger toute défaillance réelle, consigner le résultat final. Si nécessaire, demander une vérification manuelle du launch à trois terminaux avec les commandes déjà prêtes. Ensuite seulement déclarer la chaîne A1 validée et **s'arrêter**, sans stops/navigation/Gazebo ou matériel réel. Les réservations mémoire, critères physiques et ambiguïtés du PDF restent à valider avec l'automaticien avant toute future intégration réelle.

## Stabilisation demandée après la relance instable

Six échecs ROS signalés (nominal, déjà satisfait, concurrence/annulation, défaut, réponse perdue, timeout). Symptômes : timeouts TCP sans retry, INDETERMINATE et refus de disponibilité. L'utilisateur ne sait pas si un driver manuel était encore lancé. Analyse statique : aucun accès ROS au client/SQLite, propriétaire worker unique ; fixtures utilisent même namespace /montrac que le manuel et readiness basée sur booléen topic sans fraîcheur. TCP 80 ms / heartbeat 10 ms / pub 50 ms / péremption 200 ms / ACK-sync 400 ms ; configuration normale TCP500ms / heartbeat100ms / pub100ms / péremption1s / ACK2s. Les messages de réponse annulée sont attendus dans le scénario drop-commit-response ; ils ne prouvent pas à eux seuls une panne nominale. Instrumentation chronologique en préparation, sans retry ni changement de contrat.

Instrumentation prête : test/trace_support.py enregistre requêtes réelles, trames client/serveur et TID, durées TCP et acquisitions, gap des ticks, propriétaire de thread, transitions worker, objectifs, résultats et ressources avant/après. Stockage JSON dans .runtime/ros_stability ; scripts/check_ros_stability.sh répète dans des processus pytest indépendants avec logs et JUnit, échoue si une suite échoue. Aucun processus Python montrac/pytest résiduel vu dans le sandbox au moment de l'inspection ; cela ne renseigne pas sur la présence d'un autre driver lors de la relance précédente. Aucun rapport réseau instrumenté reçu à ce stade.

**Défaut confirmé et corrigé sans réseau** : MontracClient.wait_result(timeout=.01) retournait DONE après read_snapshot simulée de .06 s (mesuré 60,42 ms). _wait vérifiait le délai uniquement avant read_snapshot, pas après. Deux tests de tests/test_deadlines.py (ACK et résultat) échouaient avant correction, réussissent après : budget de lecture limité au reste, échéance revérifiée avant _observe. Le journal reste INDETERMINATE, aucune écriture supplémentaire, aucune réussite tardive de l'action. Ce défaut n'explique pas à lui seul les timeouts TCP nominaux.

**Corrections des fixtures fondées sur le code** : namespace unique /montrac_test_<pid>_<uuid> par Stack, driver et observateur associés ; assertions des topics adaptées au namespace effectif, exigences identiques. Un driver manuel /montrac ne peut plus accepter les buts ni alimenter les subscriptions du test. ready exige deux publications command_enabled/VALID récentes (âge de réception + âge publié), ainsi que disponibilité/fraîcheur actuelles du worker. Cette attente est refaite avant chaque but nominal ; pas d'attente pour les refus intentionnels de concurrence, données invalides ou journal absent. Aucun renvoi automatique de but. close idempotent tente toutes les fermetures même après erreur, conserve les erreurs via ExceptionGroup et vérifie l'arrêt des threads. Le nœud journalise désormais les motifs détaillés de refus, dont âge et raison du worker.

**Délais inchangés à ce stade** : TCP80ms, poll20ms, PLC10ms, pub50ms, péremption200ms, ACK/sync400ms, commande1s (100ms pour le scénario de délai intentionnel), reconnexion50ms. L'écart avec la configuration normale et les trois lectures par instantané rendent plausible une sensibilité à l'ordonnancement/GIL, mais cette cause n'est pas mesurée. Ne pas l'annoncer prouvée, ni augmenter tous les délais sans traces.

**Commandes exécutées localement** : `.venv/bin/python -m pytest -q tests/test_deadlines.py tests/test_protocol.py tests/test_model.py tests/test_journal.py` → **48 passed in 0.14s** ; après `source scripts/ros_env.sh`, `.venv/bin/python -m pytest -q ros2_ws/src/montrac_driver/test/test_unit.py` → **27 passed in 0.58s** ; collecte ROS → **39 tests** ; `bash -n scripts/check_ros_stability.sh` réussi. Les essais TCP/DDS ne sont pas exécutés dans le sandbox interdit. Aucun changement de retries=0, de contrat, de registre, d'interface ROS ou de mécanisme de réconciliation.

**Fichiers de cette stabilisation** : client.py ; tests/test_deadlines.py (nouveau) ; montrac_node.py (motifs de refus) ; test_ros_integration.py (instrumentation, isolation, readiness et nettoyage) ; test/trace_support.py (nouveau) ; scripts/check_ros_stability.sh (nouveau) ; README.md, SOFTWARE_ARCHITECTURE.md, VALIDATION_PLAN.md et présent état. test_unit.py conserve 27 tests ; les 77 tests historiques restent intacts. La correction antérieure de DiagnosticStatus.ERROR reste conservée.

**Suite immédiate** : retour Ubuntu demandé par outil asynchrone pour `bash scripts/check_ros_stability.sh 1`, avec résumé et chemin des rapports ; analyser directement les JSON du projet lorsqu'ils existent. Ensuite corrections minimales justifiées par les mesures, relance de chaque scénario problématique et de cinq suites successives, puis des 77 historiques + deux nouveaux. Commandes exactes dans README. Ne pas annoncer la chaîne stabilisée avant ces résultats. Aucun besoin de lancer le serveur manuel pour les tests automatisés.

Dernières vérifications locales après ajout de l'assertion de réconciliation tardive sans écriture : **48 tests Python réussis en 0,19 s**, **27 unitaires ROS réussis en 0,59 s** ; 79 tests Python collectés (77 historiques + deux nouveaux), 39 ROS collectés. py_compile des quatre modules modifiés/créés et bash -n des scripts réussis. Comparaison SHA-256 avec /tmp/montrac_stability_start.json : seul client.py diffère parmi les sources D1 et tests historiques inventoriés. Aucun rapport .runtime/ros_stability encore présent à la dernière inspection ; aucun résultat réseau post-correction à annoncer.
