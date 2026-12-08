# Architecture simple et progression proposée

D1 Python/Modbus est conservé ; l'adaptation ROS 2 A1 est maintenant implémentée. Gazebo, stops et navigation restent hors périmètre.



## Adaptation ROS A1 effectivement implémentée

- `ros2_ws/src/montrac_interfaces` : six messages métier et action SetSwitch, génération C/C++/Python avec rosidl.
- `ros2_ws/src/montrac_driver/montrac_driver/montrac_node.py` : serveur d'action, publications et paramètres ; aucun accès direct à PyModbus ou SQLite.
- `worker.py` : propriétaire unique du client existant et de son journal, construit et fermé dans le même thread. File d'une demande, Future de résultat et états immuables échangés avec ROS.
- `settings.py` : validation des paramètres, loopback et mode mock imposés ; `conversions.py` : adaptation métier vers messages/diagnostics ; `initialize_journal.py` : création explicite séparée, sans réseau, refus de modifier un fichier déjà présent.
- `config/mock_a1.yaml`, `launch/mock_a1.launch.py` ; journal absolu obligatoire, namespace initial montrac, aucune initialisation par le launch ou le nœud.

Le worker réutilise **submit, wait_ack, wait_result et reconcile** de MontracClient. Aucun codec, ACK, mécanisme de doublon, allocation d'ID ou journal n'est réécrit. Les 77 tests historiques restent inchangés. Lors de la stabilisation, seule la boucle `_wait` du client a été corrigée : budget d'acquisition limité au délai restant et contrôle de l'échéance après lecture, avant clôture du journal. Deux nouveaux tests sans réseau reproduisent l'anomalie pour ACK et résultat. Aucun champ ni échange du contrat Modbus ne change.

Executor MultiThreadedExecutor de trois threads : action dans ReentrantCallbackGroup, timer dans un groupe MutuallyExclusive distinct. Un seul callback d'exécution attend un Future, sans faire d'I/O réseau ; les autres threads peuvent servir le timer, les requêtes et les refus d'annulation. Verrou court pour réserver l'unique objectif ; tous les appels client/journal sont dans le worker. À l'arrêt, arrêter le worker avant l'executor et les entités ROS, sans consigne physique de repli. Les phases d'erreur produisent un résultat d'action et préservent les commandes en attente du journal.

Les reconnexions du worker ne font que lire/réconcilier. Une action terminée INDETERMINATE ne devient jamais rétroactivement SUCCEEDED ; un résultat tardif corrélé met à jour command_status. Un journal absent/corrompu laisse le driver indisponible, sans création automatique.

### Interpréteurs et installation reproductible

La bibliothèque racine est déclarée dans pyproject.toml et installée **en éditable** dans .venv, sans deuxième copie. Le venv utilise include-system-site-packages=true pour les outils ROS Ubuntu (setuptools, wheel, colcon, empy, etc.). Après source Jazzy, les imports rclpy et PyModbus ont été vérifiés avec .venv/bin/python ; ABI Python 3.12 identique.

scripts/prepare_ros.sh configure ce choix et installe uniquement les métadonnées éditables (`--no-build-isolation --no-deps`). scripts/build_ros.sh lance colcon avec le Python du venv et fixe Python3_EXECUTABLE/PYTHON_EXECUTABLE. Les exécutables installés ont effectivement un shebang vers ce même venv. Import depuis /tmp vérifié ; aucun ajout manuel de sys.path ni PYTHONPATH spécifique à la bibliothèque. Le PYTHONPATH ROS est fourni normalement par les fichiers setup.

ament_python n'est pas un package indexé par ros2 pkg prefix : son support de build a été vérifié dans colcon_ros.task.ament_python.build et par compilation réelle. Les deux packages ont compilé (11,6 s au premier build complet). Les interfaces/actions générées et leurs typesupports s'importent.

L'accès aux paquets système rend aussi visibles deux incohérences Python système préexistantes signalées par pip check (tables/blosc2 et pynacl/cffi). Elles ne concernent pas les imports utilisés ; aucun paquet système ni dépendance étrangère au projet n'a été modifié pour les résoudre.

scripts/ros_env.sh est à sourcer dans chaque terminal : source Jazzy + venv + overlay, domaine ROS 73, découverte localhost, profil Fast DDS UDP limité à l'interface 127.0.0.1, chemins ROS_HOME/ROS_LOG_DIR dans le projet. L'isolation s'applique également aux CLI et tests ; elle ne contourne pas l'interdiction de sockets du sandbox.

## Implantation conservée de D1

Code placé à la racine dans `montrac_modbus/`, hors `ros2_ws/`, conformément à la nouvelle phase autorisée sans packages ROS. `register_map.py` centralise les offsets ; `protocol.py` les types/constantes métier et codecs ; `endpoint.py` la restriction loopback ; `model.py` la logique A1 ; `server.py` l'adaptation PyModbus, cycle et pannes ; `journal.py` la persistance SQLite ; `client.py` le transport client, le suivi et la réconciliation ; `__main__.py` la CLI.

Pas de `controller.py` séparé pour D1 : le suivi d'une commande reste dans le client réutilisable, sans dépendance à rclpy. Il pourra être extrait seulement si l'adaptation ROS en démontre le besoin. Aucun YAML, launch, interface ROS ou backend Gazebo créé. La configuration CLI couvre les paramètres nécessaires sans dépendance à PyYAML.

Le faux serveur utilise effectivement `SimDevice`/`SimData` et `ModbusTcpServer` de **PyModbus 3.16.2**, API inspectée dans `.venv/`, plutôt que les datastores dépréciés. Le client utilise `ModbusTcpClient(..., retries=0)` et `device_id=1`. Les offsets réseau ont été vérifiés par les tests TCP ; aucune traduction implicite à base 1.

Les commandes et le compteur d'époque sont persistés en SQLite, avec verrou de processus et transactions synchrones, fichiers distincts et initialisation explicite. Les résultats incertains ne sont jamais purgés/réémis ; les champs non simulés restent invalides. L'instrumentation de manœuvres et les traces restent hors des 34 registres.

Les dépendances ont été préparées par l'utilisateur dans `.venv/` et `wheelhouse/`. L'agent ne modifie pas le Python système. Validation fournie depuis Ubuntu : **77 tests réussis en 3,50 s**, dont 31 TCP. Le sandbox de l'agent refuse les sockets ; ses 46 tests unitaires passent. Commandes exactes dans le README.

## Deux packages, modules effectivement créés

```text
montrac_modbus/                         # bibliothèque D1 unique, installée en éditable
ros2_ws/src/
  montrac_interfaces/                   # ament_cmake + rosidl
    action/SetSwitch.action
    msg/                               # StateHeader, CommandKey, SwitchState,
                                       # SwitchStateArray, ConnectionState, CommandStatus
  montrac_driver/                       # ament_python
    montrac_driver/
      montrac_node.py                   # adaptation ROS et serveur d'action
      worker.py                        # propriétaire du client existant
      settings.py                      # paramètres et restrictions
      conversions.py                   # conversions vers messages publics
      initialize_journal.py            # outil d'initialisation explicite
    config/mock_a1.yaml
    launch/mock_a1.launch.py
    test/                              # unitaires et vrais DDS/TCP
```

Aucun client, codec, register_map ou journal Modbus recopié dans le package ROS. Les composants Modbus restent à la racine et sont importés via leur installation éditable.

Pas de framework de plugins, pas de troisième package, pas de session d'ouverture, pas de commande groupée, pas d'historique PLC ni de système de réarmement distant. Le petit journal peut utiliser SQLite de la bibliothèque standard Python : transaction persistée avant émission, fichier séparé par circuit, aucune purge v1. Les tables concrètes sont celles de journal.py D1, réutilisées sans modification.

Flux : clients ROS → node → controller + journal → modbus_client + register_map → automate. Les états parcourent le chemin inverse. Le contrôleur ne connaît aucune sortie physique ni séquence pneumatique. Il ne comporte aucune règle de sécurité destinée à remplacer le Ladder.

Un processus par circuit et un travailleur propriétaire du client synchrone. Les appels Modbus sont sérialisés ; les callbacks ROS restent disponibles grâce à un échange borné d'intentions/résultats avec ce travailleur. Une commande réserve l'unique emplacement, aucune file différée de mouvements. Le journal et l'état actif sont modifiés de façon atomique par leur propriétaire. À l'arrêt, journaliser/fermer ; ne pas envoyer une consigne de repli.

## Version de PyModbus à figer

**Recommandation pour la prochaine phase : `pymodbus==3.16.2`.** Version publiée stable identifiée lors de cette revue ; Python 3.12 figure dans les plateformes déclarées, avec exigence Python >=3.10 dans le [pyproject officiel du tag v3.16.2](https://raw.githubusercontent.com/pymodbus-dev/pymodbus/v3.16.2/pyproject.toml) et les [métadonnées de cette version sur PyPI](https://pypi.org/pypi/pymodbus/3.16.2/json). Compatibilité effective client/serveur confirmée par les 31 tests TCP locaux fournis depuis Ubuntu ; le script antérieur absent n’est pas validé par ces tests.

Les signatures de cette version emploient `device_id` et `count` nommé pour les lectures : [source du client v3.16.2](https://raw.githubusercontent.com/pymodbus-dev/pymodbus/v3.16.2/pymodbus/client/mixin.py). Le [constructeur TCP](https://raw.githubusercontent.com/pymodbus-dev/pymodbus/v3.16.2/pymodbus/client/tcp.py) expose `retries` ; retenir **retries=0**, y compris pour éviter les répétitions internes d'écritures. La [boucle de transactions de ce tag](https://raw.githubusercontent.com/pymodbus-dev/pymodbus/v3.16.2/pymodbus/transaction/transaction.py) justifie ce réglage ; une capture au serveur local devra encore en prouver l'effet. La reconnexion ne déclenche jamais le renvoi d'une commande. Figer la version de référence, sans utiliser `latest`/une version dev ni reprendre sans contrôle l'API du script ancien.

Le serveur local utilisera le serveur TCP de la même distribution, sans simulateur Web ni extra inutile. Un modèle A1 et des injections de panne suffisent ; aucun extra Web ou série utilisé dans D1.

## Configuration future

Configuration courante : `montrac_driver/config/mock_a1.yaml` pour les paramètres ROS/TCP, avec namespace et journal explicites dans le launch. La cartographie reste la source unique register_map.py de D1, sans YAML d’adresses dupliqué. Les éventuels profils circuit_1/circuit_2 et une cartographie configurable pourront être introduits après accord PLC, hors de cette phase.

Profil du démonstrateur, valeurs proposées exclusivement pour test :

| Paramètre | Valeur |
|---|---|
| Adresse serveur | **127.0.0.1:15020**, bind local explicite, jamais 0.0.0.0/:: |
| device_id | 1, choix de test sans valeur pour le M340 |
| Namespace | /montrac/circuit_1 |
| Source | FAKE |
| Équipements commandables | A1 uniquement ; stops et autres aiguillages non activés |
| Registres | Profil v2 complet 1000–1033, champs non simulés indisponibles |
| Cycle fictif / lecture | 100 ms / 100 ms |
| Timeout transport / ACK / action | 0,5 s / 2 s / 3 s, horloge monotone |
| Seuil de péremption | 1 s |
| retries PyModbus | 0 |
| Journal | Chemin explicitement dédié à la démo ; conservé au redémarrage driver |

La configuration doit être rejetée si l'adresse du serveur de test n'est pas la boucle locale, si les champs obligatoires manquent, si les registres se chevauchent, si le journal est partagé ou si la version est incompatible. Les configurations réelles n'auront aucune IP usine implicite ; commandes réelles interdites tant que le contrat PLC et les critères de fin ne sont pas approuvés. Pas de changement à chaud de destination/cartographie pendant une commande.

Launch futurs : `demo_a1.launch.py` pour serveur local + driver ; `driver.launch.py` pour une instance configurée ; `two_circuits.launch.py` seulement au jalon d'isolation. L'arrêt du launch ne doit pas provoquer de mouvement.

## Premier démonstrateur : périmètre exact

**D1 : automate fictif A1 uniquement**, sans Gazebo, stop, robot, indexeur, routage ni matériel réel. Installer/implémenter uniquement après nouvelle instruction utilisateur.

État initial simulé : A1 à droite, D1D=1/D1G=0 ; input_valid contient seulement les bits 18/19, autres voies invalides. A2/A11/A12 indisponibles (code 5), stop_valid=0. Protocole 2, boot_id initial non nul ; le faux PLC incrémente durablement son boot_id à chaque nouveau démarrage. Le profil ROS expose A1 ; aucun service stop n’est créé dans cette phase.

Nominal : demander LEFT, publier ACCEPTED au premier cycle suivant consommation, RUNNING au suivant, puis DONE après 0,5 s de mouvement simulé avec D1G=1/D1D=0. Répéter vers RIGHT. Si déjà à la cible : pas de rotation, DONE corrélé seulement après vérification de la position et des conditions de fin du modèle. Aucune preuve physique de verrouillage n'est annoncée.

Défaut : mode de scénario lancé hors des interfaces publiques ROS, bloquant l'arrivée à la cible ; à 1 s de mouvement, le modèle termine FAILED/EXECUTION_TIMEOUT, aucune position cible inventée. Ces temps sont des choix de simulation, pas des temporisations M340.

Perte de communication : après consommation du commit et début de RUNNING, fermer la connexion et suspendre le listener pendant 2 s tout en laissant vivre le modèle. Il peut finir le mouvement hors ligne. Le driver publie liaison perdue/états périmés/INDETERMINATE sans nouvel envoi. Au retour, il ne fait que lire et corréler le résultat conservé ; le compteur de séquences doit rester à un. Une variante perd uniquement la réponse au commit, pour vérifier les retries internes.

Le serveur valide les écritures : uniquement préparation FC16 de sept mots à 1000 et commit FC06 à 1007 ; aucune écriture du driver dans les états. Un journal de trames et un compteur de séquences indépendants des résultats d'API servent aux assertions.

## Progression par briques

1. Codec/profil et automate fictif A1 : vérifier bascule, ACK et état sans ROS.
2. Client local et contrôleur : nominal, défaut, coupure, doublons et reprise du journal.
3. Action A1 et topics ROS : même résultat, réactivité, données périmées et absence de rejeu.
4. Service stop logique puis capteurs et autres aiguillages, après validation de D1.
5. Deux instances et isolation ; contrat matériel seulement après accord automate et autorisation de tests.

Chaque brique réutilise le contrat commun au lieu d'ajouter des couches anticipées. Les jalons 4/5 ne font pas partie du premier démonstrateur.

## Extension Gazebo, sans modifier les interfaces publiques

Conserver controller et les types ROS ; remplacer ultérieurement les opérations internes « soumettre une intention / lire un instantané / lire le statut » par un adaptateur Gazebo, sans créer ce backend maintenant. Les identités et résultats gardent leur sens ; source GAZEBO obligatoire. Un reset de simulation invalide les commandes/mesures affectées. Temps ROS simulé possible pour les stamps, horloge monotone pour transport et péremption. Aucune modification ni lecture d'un autre projet de simulation dans cette phase.

Le serveur fictif valide le contrat logiciel, jamais le câblage, la pneumatique ou la sécurité réelle. Les critères d'essai sont dans [VALIDATION_PLAN.md](VALIDATION_PLAN.md).
