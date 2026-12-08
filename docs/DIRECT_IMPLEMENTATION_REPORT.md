# Compte rendu — passerelle directe (8 décembre 2026)

## État courant : validation et publication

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

Les sections d’implémentation et de conservation ci-dessous décrivent la phase initiale ; les résultats actuels sont ceux de la présente section.

## Différences et composants conservés

| Version précédente, suspendue | Voie directe implémentée |
|---|---|
| Action SetSwitch et messages personnalisés | 14 services standard SetBool, 26 topics Bool |
| Bloc applicatif version 2, 34 mots 1000–1033 | Registres directs décrits exclusivement dans deux YAML |
| Époque/identité/ACK/résultat corrélé, journal SQLite | Réponse Modbus seulement ; marqueur durable d'écriture incertaine |
| A1 fictif uniquement | Quatre aiguillages et dix stops fictifs ; toutes les familles de capteurs |
| Worker dépendant du protocole et du journal | Worker simple sérialisant client TCP, commandes et lectures |

**Confirmé localement** : aucune source de montrac_modbus, aucun ancien nœud/worker, aucun message/action ni test historique n'a changé. Réutilisés : .venv, PyModbus 3.16.2, PyYAML, ROS Jazzy/rclpy, package montrac_driver et son installation, scripts colcon/environnement et profil DDS local. Le support de thread du serveur historique sert aux nouvelles fixtures réseau, sans réutiliser sa cartographie.

Conservation vérifiable avant intervention : 60 fichiers dans `preservation/direct_transition/before.tar.gz`, manifeste `sha256.json` adjacent. Vérification finale : 60 contenus archivés conformes ; 50 fichiers d'origine inchangés, dix modifications prévues. Aucun fichier historique supprimé ; versions de lecture sous `docs/legacy_34_registers/`. Les journaux, compteurs et états historiques n'ont pas été réinitialisés.

## Fichiers

**Créés** :

- `ros2_ws/src/montrac_driver/montrac_driver/direct_config.py`, `direct_bridge.py`, `direct_node.py`, `direct_server.py`.
- `ros2_ws/src/montrac_driver/config/direct_mock.yaml`, `direct_hardware_provisional.yaml` ; `launch/direct.launch.py`.
- `direct_tests/test_direct_unit.py`, `test_direct_network.py`.
- `scripts/validate_direct.sh`, `verify_direct_preservation.py`.
- `docs/DIRECT_REGISTER_CONTRACT.md`, présent compte rendu, quatre copies des spécifications précédentes sous `docs/legacy_34_registers/`.
- Archive et inventaire sous `preservation/direct_transition/`.

**Modifiés** : `AGENTS.md`, `README.md`, `docs/AI_STATE.md`, `ROS2_INTERFACES.md`, `SOFTWARE_ARCHITECTURE.md`, `VALIDATION_PLAN.md`, `MODBUS_PROTOCOL.md`, `PLC_INTERFACE_CONTRACT.md` (bandeau historique pour ces deux derniers), `ros2_ws/src/montrac_driver/setup.py` et `package.xml` (deux exécutables supplémentaires, dépendances standard déclarées). Le fichier `montrac_node.py` ancien reste intact ; son adaptation est livrée séparément comme `direct_node.py` / exécutable `direct_montrac_node`.

## Carte et comportement

[Cartographie complète et provenance](DIRECT_REGISTER_CONTRACT.md), [deux YAML](../ros2_ws/src/montrac_driver/config/direct_mock.yaml), [inventaire des interfaces](ROS2_INTERFACES.md).

**Confirmé par le PDF** : 4 services aiguillage, 10 services stop, 10 PS, 4 CP, 4 CPI, 8 retours DiD/DiG ; types standards et noms relatifs sous `/conveyor` par défaut. **Registres proposés par les collègues** : 101–108 pour directions, 110–119 pour stops, 120–129 pour PS. **Conventions fictives** : 130–145 pour les retours inconnus, %MW=offset PDU, paire maintenue exclusive écrite en FC16 unique, capteurs (0,0) pendant rotation de 0,3 s puis cible vraie. JSON local pour changer les capteurs. **À valider** : aucune de ces conventions n'est attestée sur le M340 ; le profil matériel garde les 16 adresses inconnues null, IP et décalage PDU null, et reste interdit à l'exécution.

`success=true` atteste uniquement la réponse Modbus. Pas d'acceptation métier ni de réalisation physique affirmée. Accès sérialisés ; concurrence refusée ; retries=0 ; marqueur créé et synchronisé avant écriture, conservé sur résultat incertain et bloquant également au redémarrage. Reconnexion par lecture uniquement ; aucune commande de repli ni reset automatique. Les lectures contiguës sont regroupées ; aucun accès aux adresses null. Pas de Bool inventé sur erreur, donnée périmée ou paire incohérente. `connection_state` JSON standard complète les 26 topics sans les changer ; le consommateur doit vérifier disponibilité par topic et fraîcheur du diagnostic.

## Historique des résultats initiaux et commandes de répétition

**Exécuté par l’agent lors de l’implémentation initiale** :

- `bash scripts/build_ros.sh` : deux packages compilés, dernier passage **2,52 s**.
- Nouvelle suite sans sockets : **56 cas réussis**. Non-régression sans réseau : **48 Python + 27 ROS réussis**. Passage combiné : **131 passed in 1.68s**, rapport `.runtime/direct_validation/unit.xml`.
- Compileall des nouveaux modules/tests et bash -n du script réussis ; archive et originaux vérifiés.
- Essai TCP réel `test_tcp_all_commands_sensors` : **échec au bind 127.0.0.1:0**, restriction sandbox. Aucun skip ni faux transport utilisé pour cet essai. Les trois autres essais réseau n'ont pas été exécutés dans le sandbox ; DDS n'y est pas revendiqué valide.

**Résultat courant fourni par l’utilisateur depuis Ubuntu** : `bash scripts/validate_direct.sh` → **63 passed in 13.31s**, dont les cinq essais réseau réels. Les anciens résultats du protocole à 34 mots restent distincts et ne sont pas utilisés pour valider la voie directe.

**Commandes de répétition (clone vierge déjà validé sur 67df08b)** :

```bash
bash scripts/build_ros.sh
bash scripts/validate_direct.sh
```

La suite courante comprend 63 cas (58 unitaires et cinq essais réels TCP/DDS), après les ajouts de vérification YAML documentés dans le [rapport de publication](REPOSITORY_PUBLICATION.md). Les essais vérifient notamment l'unique requête FC16 reçue via trace PDU en cas de réponse perdue, avant/après reconnexion et redémarrage, ainsi que l'absence de publications métier après coupure. Procédure manuelle complète à trois terminaux : [README](../README.md), du lancement du PLC aux appels A1 droite/gauche et ST1 passage/arrêt, puis injection JSON et observation ROS. Isolation par ressources temporaires, port éphémère et namespace UUID pour les tests ; protections DDS locales conservées.

**À obtenir auprès des collègues / automaticien** : adresses CP/CPI/DiD/DiG, %MW/PDU, polarités, déclenchement et reset, cohérence FC16 au cycle Ladder, interverrouillages, arbitrage et repli physique, capture CP à 10 Hz, accord sur fraîcheur et non-rejeu orchestrateur. Le contrat liste les ambiguïtés PS1 et le renvoi de valeur par défaut du PDF. Aucun accès physique, aucune simulation Ali modifiée, aucun orchestrateur implémenté. Le commit et le push initiaux réalisés par l’utilisateur sont enregistrés en tête de ce rapport ; cette mise à jour documentaire n’en effectue aucun nouveau.
