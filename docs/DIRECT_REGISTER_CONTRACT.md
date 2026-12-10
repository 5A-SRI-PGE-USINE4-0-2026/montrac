# Contrat proposé : passerelle directe (9 décembre 2026)

## Sources et portée

**Confirmé localement — PDF** : `Interfaces_ROS2_Convoyeur.docx.pdf`, quatre pages, aucune version ni date interne indiquée, SHA-256 `aa3a3db4fe5de232c9b19c2be9a2091d147e5ccbb47836ec66c369d4a747c7c6`. Les quatre pages ont été extraites ET rendues/inspectées ; tableaux lisibles, pas de schéma dans ce document. P.1 : 18 capteurs Bool, polarité à vérifier, CPI ne prouve pas l'indexage mécanique. P.2 : quatre SetBool, true droite / false gauche du point de vue navette ; huit retours DiD/DiG ; (0,0) non confirmé, (1,1) incohérent, aucun verrouillage prouvé. P.3 : dix SetBool stop, true passage / false arrêt. P.4 : exemples exacts de commandes et types.

Ambiguïtés : PS1 porte un astérisque sans explication ; p.3 renvoie à une valeur par défaut p.1 qui n'y figure pas explicitement. Cela n'autorise aucune écriture de démarrage. Aucun offset Modbus, cycle Ladder, interverrouillage ou acquittement applicatif n'est défini par ce PDF. L'ancien PDF matériel de sept pages reste analysé dans HARDWARE_ANALYSIS ; empreinte inchangée `b4c8d7ab60de7c7433207fc9f9fb7120e082d509a73f5abb135e37ae85d69ad5`. La présence du nom PS1 dans les nouveaux documents ne vérifie pas l'équivalence matérielle S1/PS1 de l'ancien PDF.

**Confirmé localement — fichier collègues** : `idee_variable.txt`, sans version interne, SHA-256 `7ab166c333292f8732493818bc0a96d751594651991a0a9b9c441596e58b1502`. Il contient des séparateurs `\t`/`\r\n` littéraux, des symboles BOOL %MW et des EBOOL %I/%Q. Les %I/%Q ne sont PAS des adresses de registres Modbus. Aucun original n'a été modifié.

**Déclaré par l'utilisateur** : ces nouvelles interfaces sont communes au driver, à l'orchestrateur et à la simulation ; leur intégration fictive est autorisée. Aucune vérification d'un automate Schneider réel n'a été faite.

## Cartographie externe

Les fichiers exécutables sont dans `ros2_ws/src/montrac_driver/config/` : `direct_mock.yaml` et `direct_hardware_provisional.yaml`. Chaque clé d'équipement est son nom, avec registres `*_mw` et polarité `active_high`. Le YAML contient également host, port, unit_id, namespace, poll_hz, timeout, stale_s, command_mode et mw_to_pdu_delta.

| Intention / retour | %MW proposé par les collègues | Offset PDU fictif |
|---|---|---|
| A1 droite / gauche | 101 / 102 | 101 / 102 |
| A2 droite / gauche | 103 / 104 | 103 / 104 |
| A11 droite / gauche | 105 / 106 | 105 / 106 |
| A12 droite / gauche | 107 / 108 | 107 / 108 |
| ST1,2,3,4,5,20,21,22,23,24 | 110 à 119 dans cet ordre | 110 à 119 |
| PS1,2,3,4,5,20,21,22,23,24 | 120 à 129 dans cet ordre | 120 à 129 |
| CP1,2,9,10 | 140 à 143 (Python collègue, provisoire) | 130 à 133 |
| CPI1,2,7,8 | 130 à 133 (Python collègue, provisoire) | 134 à 137 |
| A1,A2,A11,A12 : droite | 160 à 163 (Python collègue, provisoire) | 138,140,142,144 |
| A1,A2,A11,A12 : gauche | 170 à 173 (Python collègue, provisoire) | 139,141,143,145 |
| PI1,2,7,8 | 150 à 153 (Python collègue, provisoire) | 150 à 153 |

**Conventions fictives uniquement** : la dernière colonne, en particulier 130–145, n'est pas une cartographie M340. Dans le mock, offset PDU = %MW + `mw_to_pdu_delta` (=0). Sur matériel, décalage `null` ; il faut confirmer explicitement le mappage %MW/PDU avec l'automaticien, sans soustraire implicitement 1. IP matérielle `null` ; toutes les exécutions non mock sont refusées avant création du client, indépendamment des autres champs. Aucun commutateur de contournement n'est prévu. Port local 15030, Unit ID 1, lecture initiale 10 Hz, timeout 0,5 s ; fréquence et polarités matérielles à valider.

## Écriture et absence de rejeu

**Convention fictive** `one_hot_latched` : FC16 unique sur les deux registres contigus d'un aiguillage, mots logiques droite/gauche `[1,0]` ou `[0,1]`, traduits suivant active_high. `false` active donc GAUCHE. Aucune paire logique `[1,1]`, aucune impulsion temporisée, aucun reset différé. Le PLC fictif maintient les valeurs jusqu'au prochain ordre explicite. Une nouvelle requête explicite identique peut relancer une rotation fictive ; ce n'est pas un retry automatique. Pour un stop, FC16 d'un mot maintenu : autorisation logique 1/0. Le mode est déclaré dans le YAML ; tout autre mode exécutable est rejeté plutôt que deviné.

**À valider** : FC16 accepté sur M340, cohérence d'écriture de la paire au cycle Ladder, commandes maintenues ou sur front, durée éventuelle des impulsions, propriétaire et conditions de remise à zéro, valeurs initiales et arbitrage avec les commandes locales. L'exclusion mutuelle du driver ne prouve pas les interverrouillages réels. Aucun pilotage public des sorties %Q ou électrovannes ; les services PI ajoutés expriment uniquement une intention fictive provisoire d’indexage.

Un seul worker possède le client PyModbus 3.16.2 (`retries=0`) ; une commande réservée à la fois, autres demandes refusées, lectures et écritures sérialisées. Avant chaque écriture, un marqueur JSON est créé exclusivement et synchronisé sur disque (fichier et répertoire). Il est retiré uniquement après réponse FC16 valide (adresse et compte concordants). Timeout/erreur/réponse perdue laisse le marqueur et inhibe TOUTES les commandes, également après redémarrage. Le verrou fichier interdit deux instances partageant le même état. Les lectures continuent/reconnectent, sans rejouer la commande ni envoyer un arrêt.

Ne jamais effacer automatiquement ce marqueur ni choisir un autre chemin pour contourner l'incertitude. Une réconciliation manuelle avec le responsable de l'automate serait nécessaire avant toute levée ; aucun outil de remise à zéro n'est livré. Un arrêt brutal après transmission et avant suppression peut laisser une incertitude conservatrice. Pas de journal métier, de déduplication d'appels orchestrateur ou de preuve d'acceptation applicative dans ce protocole direct.

`SetBool.success=true` signifie seulement réponse Modbus d'écriture reçue ; le message précise que l'acceptation automate et l'exécution physique restent inconnues. `false` signifie rejet local ou erreur ; une erreur après appel d'écriture peut laisser l'effet incertain. L'orchestrateur ne doit pas renvoyer automatiquement l'appel.

## Lecture et disponibilité

FC03 par blocs contigus de 125 mots maximum, sans lire les trous ni les adresses null. Un cycle réussi fournit uniquement les mesures 0/1 de ce cycle ; les autres valeurs sont invalides. Une erreur de bloc invalide tout le cycle (pas de fausse mesure false). Deux retours de position vrais rendent la paire indisponible et signalent une incohérence. Deux retours faux restent deux mesures valides indiquant une position non confirmée. Aucune position n'est dérivée d'une commande.

Les 26 publishers capteurs existent même si une adresse est inconnue ; ils restent silencieux pour une donnée indisponible. Publications Bool volatiles ; une dernière valeur peut rester en mémoire chez un abonné : elle ne prouve pas la fraîcheur. `connection_state` (std_msgs/String JSON) ajoute stamp_ns, age_s, connected, fresh, simulated, uncertain, error, available_topics et unavailable_topics. `connected` signifie dernière communication réussie, pas disponibilité métier ; `fresh` signifie cycle reçu récemment, pas validité de chaque capteur. Vérifier la liste de topics disponibles ET l'âge de réception du diagnostic, même si le driver disparaît totalement. La péremption utilise une horloge monotone ; aucun état ancien n'est publié après erreur ou dépassement de stale_s.

**À valider** : contrat de fraîcheur orchestrateur, QoS et délai acceptable ; capture des impulsions CP à 10 Hz (risque d'impulsions manquées : mémorisation/compteur PLC à convenir), cycle automate, traitement des valeurs non binaires, absence de capteur, délais de rotation, arbitrage, conditions de télécommande, repli physique en cas de perte réseau. Aucun repli physique n'est décidé par ROS.

## PLC fictif

Serveur PyModbus réel, 127.0.0.1 uniquement, port non privilégié (0 réservé à la fixture de test). Quatre aiguillages : après un FC16 valide, DiD/DiG deviennent tous deux faux, puis la cible devient vraie après 0,3 s. Dix stops : mots de consigne maintenus, sans retour mécanique inventé. PS/CP/CPI et huit retours modifiables par JSON local (`{"ps1": true}`), sans API ROS supplémentaire. Seuls les changements du contenu du fichier sont appliqués ; un contenu inchangé n'écrase pas continuellement une transition. Les injections sont des états de test, pas une logique de sécurité ou de déplacement.

**Limite** : ce serveur ne valide ni le Ladder, ni la pneumatique, ni les verrouillages ni les mécanismes réels. Le profil matériel reste interdit, même si tous les tests locaux réussissent.

## Intégration IHM et extensions additives (9 décembre 2026)

**Confirmé localement** : automate_plc.py du collègue correspond aux adresses A/ST/PS déjà renseignées ; 16 retours complétés dans direct_hardware_provisional.yaml et quatre commandes PI ajoutées aux deux YAML. Source et empreintes des originaux dans le [rapport IHM](IHM_INTEGRATION_REPORT.md). **À valider** : aucune de ces propositions n'est une cartographie confirmée sur le M340 ; les archives Unity ne prouvent pas le mapping ni le reset Ladder. Le rejet matériel avant création de client reste inchangé.

**Divergence confirmée dans le Python** : write_register(1) d'une seule direction, sans remise à zéro Python, contre paire FC16 one_hot_latched maintenue du mock. La convention fictive est conservée. L'étiquette « impulsion » du collègue ne prouve aucun comportement de l'automate. Export Ladder lisible et validation collective requis.

Quatre services pi1/pi2/pi7/pi8/set_index : FC16 d'un mot issu de indexers.command_mw et active_high. true demande d'indexage / false désactivation : **proposition fictive**, non validée matériellement. Groupe indexers optionnel pour lire les anciens profils, inventaire de quatre lorsqu'il est présent. Validation et adresses uniques partagées avec les autres familles. Aucun registre d'équipement dans le Python actif.

Dix topics st*/release_commanded et quatre pi*/index_commanded exposent la lecture FC03 des registres de commande, avec disponibilité et polarité ; ce ne sont pas des positions mécaniques. La demande envoyée, la valeur relue et la mécanique inconnue restent distinctes. Le faux PLC maintient ces mots sans inventer de mécanique PI/ST. Les 14 services/26 capteurs initiaux sont conservés : total profil courant **18 services / 40 Bool + connection_state String**.

L'adaptateur rclpy ajoute un marqueur durable avant soumission ROS, distinct du marqueur Modbus du driver ; refus après soumission/timeout/exception le conservent de façon prudente. Aucune résolution tardive ou reconnexion ne le supprime. Le pilotage est initialement désactivé ; les pertes de disponibilité désarment la supervision. Réactivation explicite seulement après revue des données fraîches, jamais pour contourner une incertitude. Les observations et le diagnostic restent nécessaires même après succès de service. Voir le rapport pour les temporisations fictives et les limites de l'acquisition non atomique.
