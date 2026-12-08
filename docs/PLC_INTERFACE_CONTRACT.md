> **Version précédente suspendue (34 registres)** : document conservé pour traçabilité. La voie active est décrite dans [DIRECT_REGISTER_CONTRACT.md](DIRECT_REGISTER_CONTRACT.md). Aucun registre de ce document n’est validé sur le M340.

# Contrat d'interface proposé — ROS 2 / Schneider M340

Base de discussion avec l'automaticien, version applicative **2**, implémentée uniquement dans le démonstrateur fictif Python A1 ; non validée sur automate réel. **Toutes les adresses ci-dessous sont provisoires**, à réserver ensemble et à traduire en mémoire M340 ; ce ne sont pas des adresses physiques %I/%Q. Un automate par circuit, un seul client de commande et une seule commande en cours, sans file d'attente.

## Responsabilités et périmètre

ROS demande gauche/droite pour A1/A2/A11/A12 ou arrêt/passage pour ST1…5/ST20…24. A3/A10 exclus, PI non expliquées donc exclues. L'automate gère exclusivement déverrouillage, rotation, reverrouillage, interverrouillages, modes local/distant et sécurité. Ne jamais exposer une sortie physique comme commande ROS.

Le PDF de 7 pages confirme deux M340 et des E/S TOR (p.1/7). Gauche/droite au point de vue navette (p.2). DiD/DiG détectent la droite/gauche (p.5), **pas le verrouillage**. ST=0 arrêt, ST=1 passage (p.1/4) ; aucun retour mécanique de stop fourni.

## Registres proposés : 34 mots

Offsets PDU décimaux à base zéro ; holding registers u16 ; u32 = deux mots, poids fort d'abord. H→A : écriture driver, lecture automate ; A→H : écriture automate, lecture driver. Driver limité à 1000–1007. FC16 pour préparer, FC06 pour publier, FC03 pour lire.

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

Positions 1021–1024 : 0=inconnue/aucune détection, 1=gauche, 2=droite, 3=en manœuvre, 4=contradiction, 5=indisponible. Elles ne prouvent pas le verrouillage.

Bits stops 0…9 : ST1, ST2, ST3, ST4, ST5, ST20, ST21, ST22, ST23, ST24 ; validité 1026 bit à 1 pour une consigne connue. Autres bits 0. Ce sont des consignes logiques appliquées, pas des positions physiques.

Bits entrées 0…25 (bit0=poids faible du u32) : CP9, PS21, PS22, PS24, PS23, D11D, D11G, PS20, CPI1, CPI2, D12D, D12G, CP10, **S1**, PS2, PS3, PS5, PS4, D1D, D1G, CP1, CPI7, CPI8, D2D, D2G, CP2. Valeurs brutes électriques et masque de validité séparé ; bits 26…31 à 0. Garder S1 sans le renommer PS1 avant vérification.

Codes command_error/plc_fault : 0 aucun, 1 commande inconnue, 2 équipement inconnu, 3 cible invalide, 4 non prêt, 5 occupé, 6 interverrouillage, 7 contradiction capteurs, 8 délai exécution dépassé, 9 même ID/charge différente, 10 ancien ID, 11 mauvaise époque, 12 distant interdit, 13 défaut interne. command_error concerne le statut conservé ; plc_fault signale un défaut général/une violation sans écraser la commande active.

## Échange attendu

1. Au démarrage PLC, **changer boot_id sans le réutiliser**, avant prêt ; initialiser commit et consumed_commit ensemble à 0, ACK vide et IDLE. Aucune ancienne boîte ne doit déclencher de mouvement. Le driver commence uniquement par lire.
2. Driver : réserver durablement un command_id u32 non nul croissant dans cette époque ; écrire 1000–1006 par FC16 puis, après confirmation, écrire `commit=1-consumed_commit` par FC06. Jamais de répétition automatique d'écriture. Boîte ensuite immuable jusqu'au résultat.
3. PLC : si commit diffère de consumed_commit, capturer une copie complète/stable, consommer la bascule et vérifier époque, ID, charge et permissifs. Mémoriser identité/charge avant mouvement, publier ack_id, charge écho et ACCEPTED/REJECTED. Une requête refusée consomme son ID.
4. PLC : si accepté, publier RUNNING puis DONE/FAILED ; conserver ce statut jusqu'à la prochaine commande autorisée. Un stop rapide peut passer directement à DONE observable tout en conservant acceptance=1.
5. Driver : corréler boot_id, ack_id et charge écho. ACK = acceptation seulement. DONE aiguillage = séquence terminée selon critère convenu + position cible détectée, sans preuve matérielle du verrouillage. DONE stop = application logique seulement.

Même époque/ID/charge : conserver le statut sans mouvement. Même ID/autre charge ou ID plus ancien : refuser, sans écraser la commande active. Un ordre reçu occupé ne doit jamais être mis en attente. Garder en interne le dernier ID consommé et sa charge ; pas de remise à zéro dans une même époque ni de bouclage des compteurs u32.

## Cohérence et pannes

Le serveur M340 et le Ladder doivent garantir la visibilité complète de la préparation avant consommation du commit ; FC16 n'est pas à lui seul une garantie d'atomicité Ladder. Valider ce point sur la plateforme choisie.

Pour chaque publication, rendre snapshot_version impair avant toute mise à jour de 1009–1033, puis pair après la mise à jour complète. Le driver lit version, bloc complet, version et n'accepte que les trois versions identiques paires. Proposition : publication/heartbeat 100 ms, acquisition bornée à 1 s, sans tour de compteur pendant cette lecture ; à convenir selon le cycle automate.

Sur coupure après commit possible : résultat **incertain**, aucune répétition, nouvelles commandes inhibées. À la reconnexion ou au redémarrage driver : lectures et réconciliation seulement. Un redémarrage PLC change l'époque et ne prouve pas le résultat de l'ancien ordre. Une position conforme sans résultat corrélé ne clôture pas l'incertitude. Définir une procédure explicite de résolution ; aucun reset de défaut ni mouvement de repli n'est envoyé automatiquement par ROS.

## Accords à obtenir avant connexion réelle

- Réservation mémoire, PDU ↔ %MW, Unit ID, support FC03/06/16 et ordre des mots.
- Compteur boot_id non réutilisable malgré coupure/réinitialisation ; exclusivité du client de commande et arbitrage IHM/local/distant.
- Cohérence préparation/commit et instantanés ; séquence et délais PLC ; critères DONE, notamment absence de retour de verrouillage.
- Repli sur perte de liaison, d'air ou d'énergie et procédure de clôture d'une commande incertaine.
- PS1 sur schéma / S1 en %I0.1.13 ; CPI1/2 et CPI7/8 à vérifier géographiquement ; fonctions PI1/2/7/8 inconnues ; ST6=1 au dessin sans sortie au tableau.

Le premier démonstrateur sera uniquement local : automate fictif, A1, ACK, mouvement simulé, position, défaut et coupure. Il ne valide pas les séquences ni la sécurité du matériel réel.

## Précisions issues de l'implémentation D1 (sans changement des 34 mots)

Le premier contrat ne précisait pas entièrement la consommation des identifiants en cas d'ordre concurrent ou d'ancienne époque. Conséquence possible : un ordre écarté pendant un mouvement pourrait redevenir admissible ensuite, ou un ancien ID élevé pourrait polluer l'époque courante. Correction minimale retenue :

- Une publication reçue pendant une manœuvre est consommée et définitivement écartée, même si la manœuvre termine au cycle de consommation. Conserver en interne un seuil monotone du dernier ID consommé et sa charge, distincts de `ack_id` et de la charge de la commande suivie. Signaler BUSY dans plc_fault, sans remplacer ACK, exécution ou résultat actifs. Aucune mise en file.
- Le doublon de la commande suivie conserve son résultat. Le doublon du dernier ordre écarté ne devient pas un nouvel ordre après la fin du mouvement ; une charge différente avec ce même ID signale ID_CONFLICT.
- Une commande dont l'époque ne correspond pas consomme la bascule et signale BOOT_MISMATCH dans plc_fault, mais ne modifie ni le seuil d'ID de l'époque courante ni le résultat suivi. ID nul : STALE_COMMAND général, aucun nouvel ordre.
- D1 ne simule que A1 : autres aiguillages refusés UNKNOWN_EQUIPMENT ; types non implémentés (dont stop) refusés UNKNOWN_COMMAND. Les équipements non simulés restent indisponibles/invalides dans les états.

Ces précisions ne créent pas une réservation mémoire réelle ni une validation M340. Les tests du modèle et d'intégration vérifient notamment le cas où la fin et la réception concurrente se produisent au même cycle. Le client normal conserve une seule commande en cours et ne produit pas ces violations.
