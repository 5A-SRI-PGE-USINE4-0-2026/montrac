# Contributions et intégration Montrac

**Déclaré par l'utilisateur** : dépôt commun `5A-SRI-PGE-USINE4-0-2026/montrac`, destiné au driver, au PLC, à l'orchestrateur, à Gazebo et au bringup commun. **Confirmé localement** : seuls `montrac_driver` et `montrac_interfaces` existent comme packages ROS 2. Les Python et archives Unity du collègue sont présents à la racine ; aucun backend de simulation ajouté.

## Organisation proposée

| Emplacement futur | Responsabilité | État |
|---|---|---|
| `plc/` | Sources et exports M340, procédures de reconstruction | README seul, programme à fournir |
| `ros2_ws/src/montrac_orchestrator/` | Coordination fonctionnelle, surveillance de fraîcheur et gestion des résultats incertains | Proposition de nom, absent |
| `ros2_ws/src/montrac_simulation/` | Modèles Gazebo et adaptation aux interfaces communes | Proposition de nom, absent |
| `ros2_ws/src/montrac_bringup/` | Launch et configurations coordonnées par circuit | Proposition de nom, absent |
| `docs/` | Contrats, décisions et procédures d'intégration | Présent |

Ces noms sont **à valider** avec les collègues. Créer les packages seulement avec leur véritable implémentation ; aucun package vide n'est nécessaire aujourd'hui. Les sources de la simulation d'Ali ne sont ni importées ni modifiées.

## Règles d'intégration

Partir d'une branche dédiée, décrire les changements dans une pull request et coordonner les modifications d'un composant avec son responsable. Ne pas réécrire les contributions existantes. Documenter les dépendances, compilation, lancement et tests du composant ; mettre à jour `docs/AI_STATE.md` avec résultats, limites et suite autorisée.

Conserver les [14 services et 26 topics capteurs d’origine](ROS2_INTERFACES.md) ; extensions fictives additives : quatre services PI et 14 topics de consigne relue. La voie directe utilise SetBool/Bool ; le package historique d'actions n'est pas le contrat de la future orchestration. Les noms sont relatifs. Chaque circuit a son profil YAML, namespace, port fictif et chemin durable d'incertitude distincts. Un faux PLC a un seul driver. Le domaine DDS 73 et l'interface 127.0.0.1 restent imposés pour les essais actuels.

L'orchestrateur doit contrôler `connection_state`, sa fraîcheur de réception et `available_topics`. Il ne doit pas interpréter un succès Modbus comme une réussite physique ni répéter automatiquement un appel incertain. Un Bool seul ne prouve pas une observation récente. Les observations Gazebo futures devront porter explicitement leur provenance simulée et préserver ces interfaces ; leur intégration n'est pas implémentée ici.

Avant une intégration, compiler puis exécuter `bash scripts/validate_direct.sh` sur Ubuntu. Conserver les rapports et préciser la révision testée. Les suites historiques sont distinctes et leur stabilité réseau reste en attente ; elles ne sont pas un substitut à la validation directe.

L’intégration IHM/orchestrateur fictive a été autorisée le 9 décembre 2026 ; sa finalisation courante est documentaire. Toute extension supplémentaire demande un périmètre convenu. Aucun accès matériel n'est ouvert par la création du dépôt. Les adresses de production, secrets et fichiers locaux vont dans `config/local/` ou des fichiers `*.local.yaml`, exclus de Git ; aucun contournement du rejet des profils matériels.

## Fichiers YAML à modifier par les contributeurs

- `ros2_ws/src/montrac_driver/config/direct_mock.yaml` : référence exécutable fictive actuelle ; cartographie complète, polarités, connexion et namespace.
- `ros2_ws/src/montrac_driver/config/direct_hardware_provisional.yaml` : propositions pour la revue avec l'automaticien, jamais exécutable dans la phase actuelle. Ne pas le convertir en mock pour joindre du matériel.
- `ros2_ws/src/montrac_driver/config/mock_a1.yaml` : ancienne architecture 34 mots, suspendue ; ne configure pas la passerelle directe.

Pour deux instances fictives indépendantes, créer deux copies locales sans modifier le profil partagé :

```bash
mkdir -p config/local
cp ros2_ws/src/montrac_driver/config/direct_mock.yaml config/local/circuit1.yaml
cp ros2_ws/src/montrac_driver/config/direct_mock.yaml config/local/circuit2.yaml
```

**Proposition fictive** : circuit1 : `namespace: /circuit1`, `port: 15031` ; circuit2 : `namespace: /circuit2`, `port: 15032`. Garder `profile: mock`, `host: 127.0.0.1`. Les copies sont ignorées ; pour partager un exemple anonymisé et autorisé, le placer dans le dossier config du package sous un nom distinct.

Dans chaque copie, les groupes `switches`, `stops`, `indexers`, `sensors` portent `right_mw`/`left_mw`, `command_mw`, `feedback_mw` et `active_high`. `mw_to_pdu_delta` définit la translation %MW/PDU. Aucune adresse d'équipement n'est dans le code direct ; conserver une paire droite/gauche contiguë, des adresses uniques et un inventaire de quatre aiguillages/dix stops/26 capteurs, avec quatre indexeurs dans les profils courants. Changer les adresses ne nécessite pas de changer le Python. Changer l'inventaire d'équipements n'est pas couvert par cette affirmation.

`host`, `port`, `unit_id`, `timeout`, `poll_hz`, `stale_s` et `namespace` sont chargés par instance. `host` reste obligatoirement 127.0.0.1 et le port non privilégié : la possibilité de profils distincts n'autorise pas deux IP matérielles. Redémarrer les processus pour charger un YAML modifié ; aucune reconfiguration dynamique n'est prévue.

Lancer un faux PLC avec son YAML dans un terminal et le driver avec le même YAML dans un autre, puis répéter pour circuit2 avec ses propres chemins :

```bash
# Après source scripts/ros_env.sh dans chacun des deux terminaux :
mkdir -p "$MONTRAC_ROOT/.runtime/circuit1"
# Terminal serveur circuit1 :
ros2 run montrac_driver direct_mock_server \
  --config "$MONTRAC_ROOT/config/local/circuit1.yaml" \
  --sensor-file "$MONTRAC_ROOT/.runtime/circuit1/sensors.json"
# Terminal driver circuit1 :
ros2 launch montrac_driver direct.launch.py \
  config:="$MONTRAC_ROOT/config/local/circuit1.yaml" \
  uncertainty_path:="$MONTRAC_ROOT/.runtime/circuit1/uncertainty.json"
```

Pour circuit2, remplacer chaque `circuit1` par `circuit2`. Le launch prend le namespace YAML ou la surcharge explicite `namespace:=circuit2`. Cette lecture du namespace YAML dépend du launch : une exécution directe de `direct_montrac_node` doit recevoir son namespace ROS explicitement (défaut /conveyor). Le paramètre `uncertainty_path` est un argument launch séparé, absolu, durable et propre au circuit ; il ne se trouve pas dans le YAML. Ne jamais le changer pour contourner une incertitude.

## Intégration du collègue — état du 9 décembre 2026

**Confirmé localement** : branche feature/integration-ihm, HEAD 0f81f86 conservé. Trois Python adaptés, originaux archivés avec SHA-256 ; six archives Unity inchangées. Le lancement `python ihm_montrac.py --namespace /conveyor --uncertainty-path <chemin durable>` utilise seulement rclpy. automate_plc est une référence bloquée à l'instanciation. Graphe, BFS, suivi/destinations et réservations préservés.

**Déclaré par l'utilisateur** : 63 tests précédents réussis depuis Ubuntu. **Agent/sandbox pour cette révision** : 191 tests sans sockets réussis ; sept scénarios réseau à valider, dont deux chaînes réelles adaptateur/supervision. Aucun succès réseau nouveau revendiqué. Voir le [rapport IHM](IHM_INTEGRATION_REPORT.md) pour commandes exactes, signatures, dépendances Tk et scénario manuel.

**À valider ensemble** : quatre services PI et 14 topics de consigne relue ; FC06 d'une direction dans le collègue contre FC16 d'une paire maintenue dans le mock ; reset Ladder inconnu ; cartographie matérielle proposée, polarités, impulsions CP, activation/reprise et temporisations. Cette intégration fictive n'autorise ni matériel ni Gazebo. Tous les registres actifs restent YAML ; aucune IP industrielle active. L’IHM complète requiert les 40 observations et un producteur unique par namespace.
