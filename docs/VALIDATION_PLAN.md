# Validation de la passerelle directe — 8 décembre 2026

**Périmètre autorisé** : faux PLC complet sur 127.0.0.1, aucun matériel ni réseau industriel. Le [plan précédent](legacy_34_registers/VALIDATION_PLAN.md) reste historique ; ses résultats ne valident pas la voie directe. La stabilisation de l'ancien protocole est suspendue.

## Résultats acquis par l'agent dans le sandbox

| Vérification | Résultat et portée |
|---|---|
| PDF Interfaces, quatre pages | Texte et rendu inspectés, tableaux lisibles ; version non indiquée ; limites dans le contrat direct |
| colcon, scripts/build_ros.sh | Deux packages compilés ; aucun téléchargement ni installation |
| direct_tests/test_direct_unit.py | 58 cas sans sockets ; doublures explicitement identifiées |
| Non-régression Python accessible | 48 cas : protocol/model/journal/deadlines |
| Non-régression ROS accessible | 27 cas : test_unit.py historique, sans DDS |
| Premier essai TCP direct | ÉCHEC au démarrage : bind 127.0.0.1:0 refusé dans le sandbox ; aucune validation TCP, aucun skip |
| Nouvelle suite complète | 63 cas collectés (58 unitaires et cinq réseau) ; réseau Ubuntu en attente |

Les cas sans réseau couvrent le YAML et le profil matériel interdit, l'inventaire exact des 14 services/26 publishers et les callbacks réelles avec doublures ROS, noms relatifs, huit directions d'aiguillage, vingt valeurs de stops, polarités inversées, décalage %MW/PDU, contiguïté des lectures, adresses null, erreurs Modbus et lectures tronquées, valeurs inattendues, incohérence droite/gauche, péremption (y compris cycle multibloc lent), refus de concurrence, verrou interprocessus, marqueur d'incertitude et persistance après redémarrage, reconnexion en lecture sans rejeu et retries=0. Le modèle fictif est testé avec transition (0,0) puis cible ; cela ne valide aucune mécanique réelle.

**Dernière vérification YAML** : deux profils fictifs indépendants relus depuis le disque, toutes les adresses déplacées, blocs espacés, polarités inversées, décalage PDU 7 ; contrôle des 28 commandes et 26 lectures logiques par profil avec doublures unitaires. Ports, Unit IDs, timeouts, namespaces et chemins d'incertitude distincts vérifiés. Substitutions launch vérifiées sans DDS. Essai réel `yaml-remapped` exécuté mais bloqué au bind 127.0.0.1:0 (un échec, quatre désélectionnés), aucun succès TCP annoncé.

## Commandes exactes Ubuntu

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

Demonstrateur manuel complet : [README](../README.md), commandes conformes au PDF p.2–4. En cas d'échec, conserver le traceback et le marqueur d'incertitude ; aucun renvoi automatique de requête. Ne pas annoncer une validation TCP/DDS avant retour Ubuntu réussi.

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
