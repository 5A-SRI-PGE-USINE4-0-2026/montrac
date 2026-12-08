# Interfaces ROS 2 — contrat et implémentation A1

Contrat métier commun ; première implémentation limitée à A1 fictif. Stops, capteurs et Gazebo restent des extensions non implémentées. Deux processus `driver`, namespaces `/montrac/circuit_1` et `/montrac/circuit_2`, configurations/connexions/journaux indépendants ; tous les noms suivants sont relatifs.


## Interfaces effectivement générées et exposées

Packages `montrac_interfaces` (ament_cmake/rosidl) et `montrac_driver` (ament_python). Namespace initial **/montrac**, nœud `/montrac/driver`. Le namespace est un argument launch ; les namespaces par circuit restent prévus pour la suite.

| Nom relatif | Type effectivement implémenté |
|---|---|
| set_switch | Action montrac_interfaces/action/SetSwitch |
| switch_states | Topic montrac_interfaces/msg/SwitchStateArray |
| connection_state | Topic montrac_interfaces/msg/ConnectionState |
| command_status | Topic montrac_interfaces/msg/CommandStatus |
| diagnostics | Topic diagnostic_msgs/msg/DiagnosticArray |

Aucun service SetStop ni topic stop_states/sensor_states créé dans cette phase. Le tableau général plus bas décrit le contrat cible et ne doit pas être lu comme une liste d'interfaces déjà déployées.

Six messages : `StateHeader`, `CommandKey`, `SwitchState`, `SwitchStateArray`, `ConnectionState`, `CommandStatus`. Aucun champ n'expose une adresse de registre. La clé est opaque au transport ; la simulation pourra fournir sa propre époque et ses identifiants.

`StateHeader` regroupe stamp/source/quality/age_ms : source UNKNOWN=0, REAL=1, FAKE=2, GAZEBO=3 ; qualité UNKNOWN=0, VALID=1, STALE=2, INVALID=3, UNAVAILABLE=4. La source courante est toujours FAKE. Les constantes UNKNOWN de position et de qualité ont des portées distinctes.

`SwitchStateArray` contient `state` (StateHeader) et `switches`. Chaque fiche contient switch_id, position (UNKNOWN=0, LEFT=1, RIGHT=2, MOVING=3, CONTRADICTORY=4, UNAVAILABLE=5), quality et lock_confirmed. A1 seulement commandable ; A2/A11/A12 publiés UNAVAILABLE, jamais une position inventée. En perte de liaison, une dernière position peut rester visible avec qualité STALE et ancien stamp ; elle n'est jamais présentée VALID. lock_confirmed reste false (absence de preuve).

`ConnectionState` contient state, connection (DISCONNECTED=0, SYNCHRONIZING=1, READY=2, DEGRADED=3), tcp_connected, plc_live, command_enabled, unresolved_command et reason. Une liaison saine peut rester READY pendant une manœuvre, avec command_enabled=false. La disponibilité est revérifiée dans le client avant toute écriture.

`CommandStatus` contient state, request_id (UUID), key (CommandKey), key_valid, command_type, equipment_id, target, acceptance, phase, outcome, evidence, plc_error, driver_error, unresolved, observation_fresh et detail. Les constantes réellement générées sont :

- Acceptation : ACCEPTANCE_UNKNOWN=0, PLC_ACCEPTED=1, PLC_REJECTED=2.
- Phase : NO_PHASE=0, WAITING_ACK=1, ACCEPTED=2, EXECUTING=3, RECONCILING=4.
- Issue : OUTCOME_UNKNOWN=0, NOT_SENT=1, REJECTED=2, RUNNING=3, COMPLETED=4, PLC_FAILED=5, INDETERMINATE=6.
- Preuve : NO_EVIDENCE=0, POSITION_DETECTED=1, LOGICAL_APPLIED=2 (réservé au futur stop).
- Erreur driver : NO_ERROR=0, TRANSPORT_ERROR=1, PROTOCOL_ERROR=2, JOURNAL_ERROR=3, NOT_READY=4, SHUTDOWN=5, INTERNAL_ERROR=6. plc_error conserve le code métier du contrat ; aucune confusion avec un code TCP.

L'action SetSwitch conserve le but `uint16 switch_id`, `uint8 target`, constantes LEFT=1/RIGHT=2. **Précision de structure** par rapport au brouillon : feedback = un champ `CommandStatus status` ; résultat = `CommandStatus status`, `uint8 observed_position`, `bool simulated`. La réutilisation du même message supprime les champs identitaires/erreurs dupliqués, tout en conservant leur sémantique. Le succès courant signifie COMPLETED + position détectée **dans le faux automate**, avec simulated=true ; aucune preuve de sécurité ou de verrouillage matériel.

L'UUID est celui du but ROS ; le worker le transmet à submit(request_id=...) du client existant. Un objectif ROS accepté réserve l'emplacement, sans attester l'acceptation PLC. Feedback WAITING_ACK/acceptance inconnue puis ACK corrélé et EXECUTING. Un seul objectif actif ; invalidité, indisponibilité et concurrence refusées. **Toutes les annulations après acceptation sont refusées**, sans ordre physique d'interruption ni préemption. En cas d'incertitude, action ABORTED ; résultat tardif dans command_status uniquement, pas de modification rétroactive du résultat d'action.

observation_fresh exige une observation récente, une liaison fraîche et une clé/charge encore corrélée à l’instantané courant : un statut d’une ancienne époque reste historique, jamais présenté comme fraîchement confirmé.

Les quatre topics sont publiés à la fréquence configurable, initialement 10 Hz, RELIABLE/VOLATILE/KEEP_LAST(1). Cette première version publie aussi les diagnostics à cette fréquence pour simplifier la configuration. Un cache de stamp conserve exactement l'horodatage d'une observation réutilisée ; l'âge monotone continue à augmenter. Les consommateurs doivent aussi détecter l'arrêt complet des publications.

## Contrat cible général (extensions futures comprises)

| Nom | Nature / type proposé | Rôle |
|---|---|---|
| `set_switch` | Action `montrac_interfaces/action/SetSwitch` | Manœuvre gauche/droite, progression et résultat final |
| `set_stop` | Service `montrac_interfaces/srv/SetStop` | Consigne arrêt/passage et réponse d'acceptation automate |
| `switch_states` | Topic `SwitchStateArray` | Position détectée des aiguillages |
| `stop_states` | Topic `StopStateArray` | Consignes logiques appliquées, sans retour mécanique inventé |
| `sensor_states` | Topic `SensorStateArray` | Entrées documentées et qualité |
| `connection_state` | Topic `ConnectionState` | Communication et disponibilité du driver |
| `command_status` | Topic `CommandStatus` | Suivi de la dernière commande, dont résultat tardif |
| `diagnostics` | Topic `diagnostic_msgs/msg/DiagnosticArray` | Défauts PLC, transport et driver |

**Revue :** suppression de l'action SetStop et du service GetCommandStatus ; `command_events` est remplacé par un unique état de commande publié périodiquement. L'action aiguillage convient à une séquence qui dure. Le stop n'a pas de retour mécanique documenté : un service d'acceptation est suffisant, la fin logique étant publiée dans command_status et stop_states. Un topic d'état donne l'observation continue ; aucun service de lecture supplémentaire n'est nécessaire. Une seule commande active par automate, y compris entre action et service ; pas de préemption ni de file de mouvements.

## Identité commune et résultats

`CommandKey` : `uint32 boot_id`, `uint32 command_id`, unique dans le circuit. Avant allocation persistée : `key_valid=false`. Le Transaction ID Modbus n'est pas un identifiant métier.

Le journal associe la clé à un `request_id` UUID : UUID du but ROS pour l'action ; UUID non nul fourni dans la requête de service pour le stop. Une répétition du même UUID avec la même charge ne produit aucun nouvel envoi : retourner/publier le statut connu ; autre charge = refus. La répétition d'une intention avec un **nouvel** UUID constitue un nouvel ordre et reste de la responsabilité du client. En v1, conserver toutes les entrées du petit journal ; aucune purge automatique ni suppression des incertitudes.

Résultats communs : `NOT_SENT`, `PLC_REJECTED`, `RUNNING`, `COMPLETED`, `PLC_FAILED`, `INDETERMINATE`. Preuves : `NONE`, `POSITION_DETECTED`, `LOGICAL_APPLIED`. L'acceptation automate est séparée (`acceptance=UNKNOWN/ACCEPTED/REJECTED`). Un résultat FAILED peut suivre un mouvement partiel ; INDETERMINATE ne signifie ni échec physique ni mécanisme arrêté.

## Action SetSwitch

- But : `uint16 switch_id`, `uint8 target` (`LEFT=1`, `RIGHT=2`). IDs autorisés : 1, 2, 11, 12 selon configuration ; démonstrateur : 1 uniquement.
- Feedback implémenté : `CommandStatus status`, qui regroupe identité, acceptation, phase, issue, preuve et erreurs.
- Résultat implémenté : `CommandStatus status`, `uint8 observed_position`, `bool simulated`.

Le but accepté par ROS signifie seulement validation locale et réservation de l'emplacement. L'ACK automate arrive ensuite. Une écriture Modbus positive n'est pas un ACK. SUCCEEDED exige DONE corrélé **et position cible détectée**, selon le critère de fin convenu avec l'automaticien ; evidence=POSITION_DETECTED. Cela ne certifie pas physiquement le verrouillage, absent des retours documentés. Le PLC reste responsable du reverrouillage et de tous les permissifs. Le mode réel est inhibé avant accord sur ce critère.

REJECTED/FAILED ou erreur avant envoi : action ABORTED avec le motif correspondant. Perte de communication ou dépassement du délai après commit possible : ABORTED, INDETERMINATE ; le suivi interne continue en lecture. Un résultat tardif modifie command_status, pas le résultat déjà terminal de l'action. Aucun pourcentage de mouvement inventé.

Annulation et préemption refusées après acceptation du but ROS : arrêter une action ne constitue pas une procédure sûre d'arrêt pneumatique. La disparition du client ROS n'arrête pas le suivi. A3/A10 sont exclus ; gauche/droite au point de vue de la navette (PDF p.2).

## Service SetStop

- Requête : `unique_identifier_msgs/UUID request_id`, `uint16 stop_id`, `uint8 target` (`STOP=0`, `ALLOW_PASSAGE=1`). IDs : 1…5, 20…24, selon configuration.
- Réponse : request_id, clé/validité, `uint8 status` (`NOT_SENT`, `PLC_ACCEPTED`, `PLC_REJECTED`, `INDETERMINATE`), `uint16 plc_error`, `uint16 driver_error`, `string detail`.

La réponse attend au plus l'acquittement métier, **pas une fin physique**. Délai d'ACK proposé 2 s pour les tests locaux. Occupé, entrée invalide ou module non disponible avant envoi : NOT_SENT. ACK positif corrélé : PLC_ACCEPTED, même si DONE est déjà visible ; un éventuel échec d'exécution reste publié dans command_status. ACK refusé : PLC_REJECTED. Échéance avec commit possiblement envoyé : INDETERMINATE, emplacement bloqué jusqu'à réconciliation.

Un timeout du client ROS peut survenir après émission de la consigne : il ne justifie aucune nouvelle commande automatique. Une répétition éventuelle doit conserver le même request_id, et le driver ne réémet jamais l'ordre. DONE du stop signifie seulement LOGICAL_APPLIED ; stop_states présente la consigne appliquée avec sa validité, pas l'arrêt d'une navette.

## Topics d'état : champs minimaux

En-tête des états : `builtin_interfaces/Time stamp` de dernière observation cohérente, boot_id, source (`REAL`, `FAKE`, `GAZEBO`), qualité (`VALID`, `STALE`, `UNKNOWN`, `INVALID`, `UNAVAILABLE`) et `uint32 age_ms`. Âge calculé par horloge monotone ; une republication d'une ancienne donnée ne change pas son stamp. Si une fiche peut être indisponible indépendamment des autres, elle possède sa propre qualité. Les mesures ne deviennent jamais 0/false sur panne de communication.

| Élément | Champs métier |
|---|---|
| `SwitchState` | switch_id, position UNKNOWN/LEFT/RIGHT/MOVING/CONTRADICTORY/UNAVAILABLE ; `bool lock_confirmed` toujours false dans ce profil documentaire |
| `StopState` | stop_id, applied_target STOP/ALLOW_PASSAGE/UNKNOWN ; `bool physical_confirmation` toujours false dans ce profil |
| `SensorState` | `string label`, `bool raw_value`, `bool valid` ; voies et adresses issues du tableau p.7 ; S1 reste S1, aucune normalisation fonctionnelle inventée |
| `ConnectionState` | état DISCONNECTED/SYNCHRONIZING/READY/DEGRADED ; tcp_connected, plc_live, command_enabled, unresolved_command, âge dernière lecture, motif |
| `CommandStatus` | stamp, request_id, clé/validité, type, equipment_id, target, acceptance, phase/outcome, evidence, plc_error, driver_error, `bool unresolved`, `bool observation_fresh`, détail |

`lock_confirmed=false` et `physical_confirmation=false` signifient absence de preuve disponible, jamais preuve de déverrouillage ou de mauvais fonctionnement.

`command_status` publie le dernier statut connu sur changement et à 10 Hz ; au démarrage sans historique : clé invalide et statut inconnu. Lors d'un résultat tardif, la même clé et le même UUID sont conservés. Son observation ne constitue ni une nouvelle commande ni une autorisation de rejouer. Le journal interne conserve les résultats plus anciens ; aucun service d'historique n'est demandé en v1.

Le profil Modbus fournit les positions et 26 entrées brutes, dont huit entrées d'orientation. SensorState peut exposer ces voies sans doublonner une commande. Les ambiguïtés CPI et S1 restent visibles dans la configuration ; source FAKE/GAZEBO obligatoire hors matériel.

## Publication, diagnostics et disponibilité

Propositions locales : états et command_status à 10 Hz ; connexion/diagnostics à 1 Hz et sur changement ; seuil de péremption 1 s. RELIABLE, VOLATILE, KEEP_LAST(1) ; QoS usuelles fiables et volatiles pour l'action et le service. Aucun mécanisme DDS ne rejoue les commandes. Les consommateurs surveillent l'âge et l'absence de messages, car un processus arrêté ne peut pas annoncer STALE.

READY exige instantané cohérent récent, heartbeat évolutif, version compatible, PLC disponible et absence d'incertitude. `command_enabled` décrit une disponibilité logicielle, jamais une fonction de sécurité. WARN pendant synchronisation/données vieillissantes, ERROR pour rupture, incohérence, défaut ou incertitude ; les codes du driver sont distincts des codes PLC. Transport, délai d'ACK et délai d'exécution restent séparés et configurables.

Les interfaces sont identiques pour réel et Gazebo ; seule la source et l'implémentation interne changent. Aucun topic, service ou action publique ne commande rotation, verrouillage ou déverrouillage séparément.

Référence QoS : [source officielle ROS 2 Jazzy](https://raw.githubusercontent.com/ros2/ros2_documentation/jazzy/source/Concepts/Intermediate/About-Quality-of-Service-Settings.rst). Les contrats métier ci-dessus sont des propositions du projet.
