> **Version précédente suspendue (34 registres)** : document conservé pour traçabilité. La voie active est décrite dans [DIRECT_REGISTER_CONTRACT.md](DIRECT_REGISTER_CONTRACT.md). Aucun registre de ce document n’est validé sur le M340.

# Protocole Modbus simplifié — proposition v0.2

**Adresses intégralement provisoires, non validées sur M340.** Ce document remplace la cartographie v0.1. Aucun lien acquis avec les `%MW`, les `%I/%Q` physiques ou le registre 101 du test antérieur. Version de protocole proposée : 2, incompatible avec le premier brouillon.

## Bilan de la revue

Les **37 plages** initiales occupaient **413 registres 16 bits** : commande 15, session 10, statut 40, aiguillages 32, stops 60, réserve capteurs 256. Ce n'étaient pas 37 registres.

Le profil retenu occupe **34 registres contigus, 1000–1033** : 8 de commande, 26 d'état. Suppression de la session, des capacités génériques, des fiches d'équipement et de la réserve de 64 capteurs. Les quatre aiguillages, dix stops et 26 voies d'entrée documentées sont décrits par un profil fixe. Aucun journal distribué ou historique PLC n'est demandé : une commande en cours et le dernier résultat suffisent. Le petit journal durable du driver est conservé pour la reprise sans rejeu.

## Cartographie complète retenue

Sens : H→A = driver vers automate ; A→H = automate vers driver. Tous sont des holding registers ; le driver écrit **uniquement 1000–1007**. Offsets PDU décimaux à base zéro ; registres u16, u32 sur deux mots, poids fort en premier. Pas de flottants ni de chaînes.

| Offset(s) PDU proposés | Mots | Sens | Champ / valeurs |
|---|---:|---|---|
| 1000–1001 | 2 | H→A | `expected_boot_id`, époque automate attendue u32 non nulle |
| 1002–1003 | 2 | H→A | `command_id`, identifiant u32 non nul et croissant |
| 1004 | 1 | H→A | `command_type` : 1=aiguillage, 2=stop |
| 1005 | 1 | H→A | `equipment_id` : A1/2/11/12 ou ST1…5/20…24 selon type |
| 1006 | 1 | H→A | `target` : aiguillage 1=gauche, 2=droite ; stop 0=arrêt, 1=passage |
| 1007 | 1 | H→A | `commit` : bascule 0/1, publication après préparation |
| 1008 | 1 | A→H | `snapshot_version` : pair=stable, impair=mise à jour |
| 1009 | 1 | A→H | `protocol_version` : 2 |
| 1010–1011 | 2 | A→H | `boot_id` : époque courante u32 |
| 1012 | 1 | A→H | `heartbeat` : compteur de vie Ladder modulo 65536 |
| 1013 | 1 | A→H | `flags` : bit0=prêt applicatif, bit1=occupé, bit2=défaut, bit3=mode distant ; autres bits 0 |
| 1014 | 1 | A→H | `consumed_commit` : dernière bascule prise en compte |
| 1015–1016 | 2 | A→H | `ack_id` : commande dont le statut est conservé, 0 si aucune |
| 1017 | 1 | A→H | `acceptance` : 0=aucune, 1=acceptée, 2=refusée |
| 1018 | 1 | A→H | `execution` : 0=IDLE, 1=ACCEPTED, 2=RUNNING, 3=DONE, 4=FAILED, 5=REJECTED |
| 1019 | 1 | A→H | `command_error` : erreur de la commande conservée |
| 1020 | 1 | A→H | `plc_fault` : défaut général ou violation du protocole, distinct du résultat actif |
| 1021 | 1 | A→H | `position_A1` |
| 1022 | 1 | A→H | `position_A2` |
| 1023 | 1 | A→H | `position_A11` |
| 1024 | 1 | A→H | `position_A12` |
| 1025 | 1 | A→H | `stop_applied` : bits des consignes logiques effectivement appliquées |
| 1026 | 1 | A→H | `stop_valid` : validité bit à bit des consignes ci-dessus |
| 1027–1028 | 2 | A→H | `input_raw` : 26 entrées brutes en bitmap u32 |
| 1029–1030 | 2 | A→H | `input_valid` : validité des 26 voies, bitmap u32 |
| 1031 | 1 | A→H | `ack_type` : type associé à ack_id |
| 1032 | 1 | A→H | `ack_equipment` : équipement associé à ack_id |
| 1033 | 1 | A→H | `ack_target` : cible associée à ack_id |

**Positions** : 0=inconnue/aucune position détectée, 1=gauche détectée, 2=droite détectée, 3=manœuvre en cours, 4=retours contradictoires, 5=indisponible. Gauche/droite au point de vue navette (PDF p.2). Ce champ ne prouve pas le verrouillage. L'interprétation normalisée des entrées relève du Ladder et du câblage validé.

**Bits stops** : bits 0…9 = ST1, ST2, ST3, ST4, ST5, ST20, ST21, ST22, ST23, ST24. Valeur 0=arrêt demandé/appliqué, 1=passage ; validité à 0 = état inconnu, jamais « arrêt confirmé ». Bits 10…15 à 0. Aucun état mécanique de stop n'est inventé.

**Bits entrées** 0…25, dans l'ordre exact du tableau p.7 : CP9, PS21, PS22, PS24, PS23, D11D, D11G, PS20, CPI1, CPI2, D12D, D12G, CP10, **S1**, PS2, PS3, PS5, PS4, D1D, D1G, CP1, CPI7, CPI8, D2D, D2G, CP2. Bits 26…31 à 0 dans valeur et validité. Bit 0 = poids faible du u32, donc contenu dans le second mot de chaque paire. Les valeurs sont brutes électriques ; la validité n'atteste ni la polarité ni la localisation fonctionnelle. S1 reste S1 jusqu'à clarification PS1/S1. Voir les adresses physiques dans [HARDWARE_ANALYSIS.md](HARDWARE_ANALYSIS.md).

## Identification minimale et reprise

Clé : `(circuit, boot_id:u32, command_id:u32)`. Le namespace identifie le circuit côté ROS ; il n'est pas transmis comme choix de destination. **Pas de session driver** : un seul client de commande autorisé, un compteur de commandes durable et aucune remise à zéro tant que boot_id reste identique.

Le PLC change boot_id avant d'être prêt après tout redémarrage ou réinitialisation pouvant perdre le suivi. Il garantit sa non-réutilisation, y compris après coupure d'énergie. À défaut de garantie : commandes réelles inhibées et procédure de mise en service à convenir. Arrêt avant débordement u32 ; pas de bouclage silencieux. Au démarrage, commit et consumed_commit sont initialisés ensemble à 0, le statut est IDLE et l'ancienne boîte ne déclenche aucune séquence. Les anciennes commandes portant un autre boot_id sont refusées.

Le driver journalise durablement UUID appelant, clé, charge, étape d'envoi et résultat, avant toute écriture. Le prochain command_id dépasse le maximum du journal et de ack_id observé pour cette époque ; les trous sont permis. Les requêtes refusées consomment aussi leur identifiant. Un journal perdu/corrompu ou un changement inattendu de destination inhibe les commandes, même si ack_id paraît exploitable. Après redémarrage : lire et réconcilier, ne jamais émettre les intentions du journal. Un nouvel epoch PLC ne résout pas une ancienne commande incertaine.

## Séquence d'échange

1. **Synchroniser en lecture** : version 2, instantané cohérent, heartbeat évolutif, automate prêt et distant, aucun ordre occupé ni incertitude non résolue, journal intègre. Un seul client autorisé ; aucune file de mouvements différés.
2. **Préparer** : allouer et persister la clé ; écrire 1000–1006 par FC16. Ne pas changer commit. Réponse ambiguë : ne pas continuer, fermer la connexion et synchroniser avant toute nouvelle demande explicite.
3. **Publier** : persister l'étape « commit peut être envoyé », puis écrire 1007 par FC06 avec `1 - consumed_commit` lu à l'état synchronisé. Aucun retry d'écriture, pas même après reconnexion. La bascule n'est pas l'identifiant métier ; elle peut être réutilisée avec des command_id différents.
4. **Prendre en compte** : le PLC ne traite que `commit != consumed_commit` ; il capture une copie stable, consomme la bascule et vérifie époque, identifiant, charge, mode et permissifs. Il mémorise l'identité/charge avant tout mouvement. Publier ack_id, charge écho et ACCEPTED ou REJECTED ; en cas d'acceptation, exécuter la séquence puis DONE/FAILED.
5. **Suivre** : le driver vérifie boot_id, ack_id et les trois champs écho. ACK prouve l'acceptation, RUNNING l'exécution en cours ; seule la fin corrélée donne un résultat. Le dernier statut reste disponible jusqu'au prochain ordre autorisé. ACK et DONE peuvent être observés dans le même instantané pour un stop rapide : acceptance reste 1.

Le PLC garde en interne la charge et le dernier identifiant consommé dans l'époque. Un doublon même clé/même charge ne fait rien et conserve le statut ; même clé/charge différente = ID_CONFLICT. Identifiant inférieur = STALE_COMMAND. Un ordre pendant une séquence active, un doublon conflictuel ou un ancien ID n'écrase jamais son statut ; la violation est signalée dans plc_fault. Le PLC ne mémorise pas une file de commandes à exécuter plus tard. Après redémarrage, la nouvelle époque remplace la rétention de tous les anciens identifiants.

Une réussite Modbus n'est **ni un ACK métier ni une fin physique**. Pour un aiguillage, DONE signifie : séquence Ladder terminée selon le critère convenu et position cible détectée ; **verrouillage physiquement non confirmé par le PDF**. Pour un stop, DONE signifie uniquement consigne logique appliquée. Aucune commande publique ne porte sur RiD/RiG/Di/Vi ou une sortie %Q.

## Cohérence : contrat requis du PLC

Préparation/commit : requêtes sérialisées sur une connexion, boîte immuable du commit jusqu'à la fin. Le serveur M340 et le cycle Ladder doivent assurer que les sept mots préparés sont visibles avant consommation du commit, et que le Ladder capture une copie complète. FC16 seul ne garantit pas cette atomicité applicative. Sans garantie démontrée, revoir ce mécanisme avant intégration réelle ; le serveur fictif doit respecter la même règle.

Lecture : le PLC passe snapshot_version impair avant de modifier **n'importe quel champ 1009–1033**, publie tout l'instantané, puis le rend pair. Driver : lire 1008, lire 1008–1033, relire 1008 ; n'accepter que trois versions identiques paires, même époque, longueur correcte et codes valides. Durée d'acquisition bornée à 1 s ; publication proposée à 10 Hz, empêchant un tour de compteur pendant la lecture. Si ces bornes changent, revérifier la garantie. Réessais de lecture bornés ; échec = données périmées/invalides, pas assemblage partiel.

Heartbeat proposé : incrément à chaque publication 100 ms. Seuil de péremption proposé 1 s et mesure monotone côté driver. Une socket TCP vivante ou des réponses identiques sans heartbeat ne suffisent pas à autoriser les commandes.

## Incertitudes, coupures et redémarrages

| Cas | Règle |
|---|---|
| Aucun commit possible | Pas de mouvement publié ; NOT_SENT. Pas de continuation automatique de la préparation après panne |
| Commit possiblement envoyé / ACK perdu | INDETERMINATE, nouvelles commandes inhibées, aucune répétition |
| Délai d'exécution local dépassé | INDETERMINATE si absence de résultat PLC certain ; ne signifie pas arrêt du mécanisme |
| Reconnexion, même époque | Lire le statut corrélé ; si RUNNING, suivre sans renvoi ; si terminal, journaliser la résolution |
| Résultat absent mais position conforme | Ne prouve pas l'exécution de cette commande ; incertitude maintenue |
| Driver redémarré | Charger journal et réconcilier, jamais rejouer les écritures |
| PLC redémarré | Nouvelle époque, états invalidés, ancienne commande non prouvée reste incertaine |
| Perte de journal/époque réutilisable | Commandes inhibées ; intervention explicite requise |

Une simple observation d'absence d'ACK juste après coupure ne prouve pas que l'ancien commit ne sera pas encore consommé. Ne pas libérer l'emplacement sur cette seule observation. Une incertitude sans résultat conservé exige une procédure explicite avec l'automaticien, éventuellement une inspection, et une trace de clôture ; elle ne se résout jamais par remise à zéro automatique des registres.

Reconnexions et lectures seules peuvent être répétées (temporisation proposée 0,5 à 5 s). La bibliothèque utilise `retries=0` et aucun wrapper ne rejoue les écritures. Une panne ne déclenche aucune consigne automatique de stop. Le repli matériel, les séquences pneumatiques et la sécurité restent exclusivement dans l'automate. L'exclusivité du client est un prérequis de déploiement à valider ; le protocole ne fournit ni verrou multiclient ni authentification.

## Codes d'erreur proposés

Même table pour command_error et plc_fault ; leur portée diffère. 0=NONE, 1=UNKNOWN_COMMAND, 2=UNKNOWN_EQUIPMENT, 3=INVALID_TARGET, 4=NOT_READY, 5=BUSY, 6=INTERLOCK_REFUSED, 7=SENSOR_CONTRADICTION, 8=EXECUTION_TIMEOUT, 9=ID_CONFLICT, 10=STALE_COMMAND, 11=BOOT_MISMATCH, 12=REMOTE_DISABLED, 13=INTERNAL_FAULT. Les erreurs TCP/Modbus et les incertitudes du driver restent séparées dans ROS. Effacement d'un défaut général : selon procédure Ladder convenue, aucun registre de reset ajouté en v1.

## Accords nécessaires

Adresses mémoire réelles et correspondance PDU/%MW, Unit ID, support FC03/FC06/FC16, ordre des mots, cohérence serveur/Ladder, non-réutilisation boot_id, exclusivité du client, critères DONE, permissifs, délais et repli. Référence standard : [Modbus Application Protocol V1.1b3](https://www.modbus.org/file/secure/modbusprotocolspecification.pdf). Ce protocole applicatif n'est pas défini dans le PDF matériel.

## Précisions issues de l'implémentation D1 (sans changement des 34 mots)

Le premier contrat ne précisait pas entièrement la consommation des identifiants en cas d'ordre concurrent ou d'ancienne époque. Conséquence possible : un ordre écarté pendant un mouvement pourrait redevenir admissible ensuite, ou un ancien ID élevé pourrait polluer l'époque courante. Correction minimale retenue :

- Une publication reçue pendant une manœuvre est consommée et définitivement écartée, même si la manœuvre termine au cycle de consommation. Conserver en interne un seuil monotone du dernier ID consommé et sa charge, distincts de `ack_id` et de la charge de la commande suivie. Signaler BUSY dans plc_fault, sans remplacer ACK, exécution ou résultat actifs. Aucune mise en file.
- Le doublon de la commande suivie conserve son résultat. Le doublon du dernier ordre écarté ne devient pas un nouvel ordre après la fin du mouvement ; une charge différente avec ce même ID signale ID_CONFLICT.
- Une commande dont l'époque ne correspond pas consomme la bascule et signale BOOT_MISMATCH dans plc_fault, mais ne modifie ni le seuil d'ID de l'époque courante ni le résultat suivi. ID nul : STALE_COMMAND général, aucun nouvel ordre.
- D1 ne simule que A1 : autres aiguillages refusés UNKNOWN_EQUIPMENT ; types non implémentés (dont stop) refusés UNKNOWN_COMMAND. Les équipements non simulés restent indisponibles/invalides dans les états.

Ces précisions ne créent pas une réservation mémoire réelle ni une validation M340. Les tests du modèle et d'intégration vérifient notamment le cas où la fin et la réception concurrente se produisent au même cycle. Le client normal conserve une seule commande en cours et ne produit pas ces violations.
