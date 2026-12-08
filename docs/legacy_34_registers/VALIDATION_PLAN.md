# Plan de validation — progression par briques

Statut : D1 Python/Modbus validé ; adaptation ROS A1 implémentée, stabilisation DDS/TCP en cours. Gazebo et matériel réel exclus. Les jalons futurs ci-dessous sont conservés pour traçabilité.



## Phase ROS 2 A1 en cours

Deux packages compilés avec colcon, messages/action générés et importables, shebang du nœud vers le Python du venv. Import de la bibliothèque existante depuis /tmp confirmé. Les 77 tests historiques D1 sont conservés ; contrôle d'échéance du client corrigé pendant la stabilisation et deux régressions sans réseau ajoutées.

Tests exécutés dans le sandbox : 27 tests unitaires de la couche ROS réussis (dernier passage 0,59 s), et 46 tests unitaires D1 réussis (0,12 s). Les tests ROS couvrent paramètres/YAML, restriction réseau, conversions, qualités, identité, objectifs/concurrence, refus d'annulation, worker propriétaire unique, résultats nominal/défaut/incertain, initialisation explicite et journal devenu illisible après début de soumission.

La suite ROS comporte également 12 tests réels DDS/TCP : paramètres/topics, gauche/droite, feedback, cible déjà satisfaite, objectifs invalides/indisponibles, concurrence/annulation avec maintien des publications, défaut, coupure/états périmés/réconciliation, réponse de commit perdue, délai dépassé/résultat tardif, journal absent et arrêt en commande. Le test isolé DDS dans le sandbox crée un objet Node mais ses transports échouent sur EPERM ; aucun succès réseau ne peut en être déduit.

Commande complète Ubuntu : `bash scripts/validate_ros.sh` (79 tests Python : 77 D1 et deux régressions d'échéance, puis 39 tests ROS). Dernier retour utilisateur : 6 échecs / 33 réussites ROS en 19,39 s après un passage précédent à 38/39. Ne pas déclarer la chaîne stable. Aucun skip ne masque l'interdiction du sandbox, aucune socket non locale et aucune modification du protocole pour ces tests.

### Critères de stabilisation

- Exécuter séparément les six scénarios en échec, puis les 39 tests, puis **cinq suites successives sans aucun échec**, avec `scripts/check_ros_stability.sh` (commandes exactes dans README). Aucun retry pytest masquant un premier échec.
- Conserver logs, JUnit et traces JSON : chronologie TCP réelle, durée des requêtes/acquisitions, versions d'instantané, gaps des ticks, âge et disponibilité, buts/résultats et ressources avant/après. Différencier panne injectée et absence de réponse nominale avant tout réglage de délai.
- Namespace unique par fixture ; deux observations récentes VALID et worker disponible avant but nominal. Les buts destinés à vérifier un refus sont envoyés sans attente de disponibilité. Nettoyer tous les composants même après échec et conserver toute erreur de fermeture.
- Contrôle d'échéance : lecture tardive ne peut ni retourner un succès ni clôturer le journal avant une réconciliation ultérieure. Deux tests ACK/résultat reproduits rouges puis verts ; 48 tests Python sans réseau réussis en 0,14 s et 27 unitaires ROS en 0,58 s. Les 31 tests TCP historiques et 12 DDS/TCP restent à relancer après ces modifications.
- Confirmer zéro violation de propriétaire du client, une seule publication FC06 pour les scénarios incertains et un seul mouvement. Conserver les assertions de refus, défaut, péremption et absence de rejeu.

Les délais des fixtures restent TCP80ms, poll20ms, heartbeat10ms, publication50ms, péremption200ms, ACK400ms ; l'effet de la charge ROS sur ces budgets est une hypothèse à mesurer. Aucun allongement arbitraire ni retry d'écriture introduit.

## Résultats conservés de D1 Python

- Exécution agent : 46 tests unitaires, 46 réussis, 0 échoué (dernier passage 0,13 s).
- Exécution fournie par l'utilisateur depuis Ubuntu : `.venv/bin/python -m pytest -v`, **77 réussis, 0 échoué, en 3,50 s** ; 31 tests d'intégration TCP et 46 unitaires, Python 3.12.3/PyModbus 3.16.2/pytest 9.2.0.
- L'intégration utilise de vrais clients et serveurs PyModbus sur 127.0.0.1 et des ports éphémères. Pas de skip, de transport maison ou de mock remplaçant les requêtes TCP.
- Pannes validées : coupure en mouvement, résultat terminé hors ligne puis réconcilié sans écriture ; réponse de commit perdue avec une seule émission observée ; doublons avant/après fin et compteur de rotations inchangé ; redémarrage client avec journal ; nouvelle époque PLC et ancien ordre inopérant ; ancienne incertitude toujours bloquante.
- Autres vérifications : ordre des mots, données incohérentes/périmées, vie figée malgré TCP actif, refus, concurrence, écritures hors boîte, défaut, position déjà satisfaite, persistance et débordements. Les serveurs et threads sont arrêtés par les fixtures, réutilisation du port vérifiée.
- Limite de l'exécution agent : EPERM à l'ouverture des sockets dans le sandbox. La tentative échoue au setup ; elle n'est pas comptée comme une réussite TCP. Le nettoyage a été corrigé pour rester borné même si le réveil socketpair du sandbox est refusé.
- Les lignes du plan initial concernant actions/callbacks ROS sont différées : la nouvelle instruction limite D1 au Python/Modbus, sans packages ROS.

## Validation documentaire de la passe précédente

- Sept pages lues, schémas inspectés, 26 entrées et 30 sorties transcrites avec pages et ambiguïtés.
- Source et empreinte conservées, aucune modification du PDF.
- Revue des 37 anciennes plages : 413 mots, remplacés par 34 mots continus ; nouveau tableau identique dans le contrat PLC autonome.
- Interfaces réduites à une action aiguillage, un service stop et des topics ; aucune commande directe d'actionneur.
- Démonstrateur D1 A1 précisément borné ; PyModbus 3.16.2 identifié, sans installation.
- Cohérence des documents, liens locaux, compte de registres et workspace vide à contrôler à la remise.

La spécification est prête pour discuter avec l'automaticien et lancer, **sur nouvelle instruction**, l'implémentation locale. Les inconnues matérielles ne bloquent pas le modèle fictif explicitement identifié ; elles interdisent une mise en service réelle.

## D1 : critères d'acceptation de la prochaine phase

Serveur exclusivement sur **127.0.0.1:15020**, device_id=1 ; un seul A1, position initiale droite, deux retours simulés. Ne lancer aucun accès réseau vers l'installation. Les timings et détails du modèle sont fixés dans [SOFTWARE_ARCHITECTURE.md](SOFTWARE_ARCHITECTURE.md).

| Brique | Scénario | Preuve / résultat exigé |
|---|---|---|
| Profil/codec | u16/u32, ordre des mots, bit0 et bit25, longueurs et codes invalides | Valeurs attendues ; pas de confusion adresse %I/%Q/PDU |
| Validation | Mauvaise cible, A3/A10, A2 non activé en démo, stop non configuré | Refus sans écriture du driver |
| Serveur local | Contrôle de l'adresse d'écoute et de la configuration | Bind uniquement 127.0.0.1 ; configuration 0.0.0.0/:: refusée |
| Préparation | FC16 sans commit | Aucun ACK nouveau ni séquence |
| Nominal | A1 droite → gauche puis gauche → droite | Clé corrélée, ACCEPTED puis RUNNING puis DONE ; retours cohérents ; une séquence par ordre |
| Déjà à la cible | Demande de position actuelle | Résultat corrélé, aucune rotation simulée supplémentaire |
| ACK distinct | Écriture positive mais ACK suspendu | Pas de succès, attente puis incertitude après commit possible |
| Défaut | Cible non atteinte, deadline modèle 1 s | FAILED, erreur 8, aucune position/confirmation inventée |
| Coupure | Rupture en RUNNING, serveur indisponible 2 s | Connexion perdue, données périmées, INDETERMINATE, emplacement bloqué |
| Retour de liaison | Mouvement terminé hors ligne, résultat conservé | Uniquement lectures de réconciliation ; résultat tardif même clé ; pas de nouvelle séquence |
| Réponse perdue | Commit consommé, réponse FC06 supprimée | Une seule écriture de commit dans les traces ; zéro retry automatique |
| Doublon | Même boot/ID/charge, pendant et après exécution | Aucun mouvement supplémentaire, statut conservé |
| Conflit/ancien ID | Même ID autre cible / ID inférieur | Erreur générale, aucun mouvement, statut actif non écrasé |
| Cohérence | snapshot impair ou changeant, réponse partielle | Lecture rejetée, pas d'état composite présenté valide |
| Vie Ladder | TCP répond mais heartbeat bloqué | DEGRADED, commandes inhibées malgré socket connectée |
| Redémarrage driver | Arrêt à chaque étape, dont après journalisation du commit possible | Journal repris sans écriture de mouvement ; issue inconnue reste bloquante |
| Redémarrage faux PLC | Ancienne boîte persistée, nouvelle époque | Aucun ancien ordre exécuté, époque changée, ancienne incertitude conservée |
| Faux succès | Position conforme mais résultat corrélé perdu | Incertitude maintenue, pas de résolution par position seule |
| Journal | Disque indisponible/corruption | Aucun nouvel envoi, diagnostic explicite |
| Action ROS | Acceptation locale puis ACK puis résultat ; client disparaît | Distinction maintenue ; suivi continu sans mouvement additionnel |
| Disponibilité ROS | Requête concurrente, annulation, timer diagnostic pendant timeout TCP | Refus occupé/annulation ; callbacks restent disponibles |

Les pannes sont injectées par les scénarios de test, pas par des services ROS métiers supplémentaires. Les répétitions de lecture sont permises, celles d'écriture ne le sont pas. Utiliser les traces de requêtes et un compteur de séquences du faux PLC ; un résultat d'API ne suffit pas à prouver l'absence de rejeu.

La conformité du jalon Python exige les scénarios Modbus ci-dessus ; les deux lignes ROS attendent une phase ultérieure explicitement autorisée. Les tests d'identité et de redémarrage valident la robustesse de la petite boîte de commande, sans exiger un système d'historique distribué.

## Validation des briques suivantes (hors D1)

- Stop : service avec ACK acceptée/refusée/incertaine ; DONE logique dans command_status, stop_states distinct d'une confirmation physique ; répétition du même UUID sans nouvel envoi.
- Capteurs : publier les 26 voies documentaires avec validité, S1 sans renommage, réserves à zéro ; vérifier CPI après accord terrain.
- Autres aiguillages : réutiliser le contrôleur pour 2/11/12 sans copier la logique, mêmes scénarios.
- Deux circuits : deux serveurs 127.0.0.1:15020/15021, processus et journaux distincts ; commande ou panne de l'un sans effet sur l'autre.
- QoS et consommateurs : publication initiale inconnue, abonné tardif et absence complète du driver ; péremption détectée sans fausses valeurs 0.
- Gazebo ultérieur : mêmes action/service/topics, source GAZEBO, pause/reset/temps simulé ; aucune modification de la simulation existante avant demande explicite.

## Accord matériel nécessaire, séparé de D1

Faire revoir le [contrat PLC](PLC_INTERFACE_CONTRACT.md) : adresses mémoire et Unit ID, FC03/06/16, ordre des mots et visibilité des écritures, cohérence des instantanés, exclusivité du client, compteur boot_id non réutilisable, séquences et critères DONE, absence de retour de verrouillage, modes et interverrouillages. Clarifier S1/PS1, CPI, PI, ST6 et la présence réelle sur chaque circuit.

Aucun essai matériel sans nouvelle autorisation explicite et procédure convenue avec l'automaticien. Le repli à la perte d'air/énergie/communication reste à définir dans le PLC. Aucun résultat du serveur fictif ne certifie ce comportement.

## Outils et traces à produire lors de l'implémentation

Proposition : pytest pour codec/contrôleur, serveur local en processus séparé pour le protocole, launch_testing pour l'action et les topics. Installer seulement ce qui devient nécessaire, après autorisation de la phase. Figer PyModbus 3.16.2 et consigner Python/ROS/configuration utilisés.

Pour chaque scénario : version du profil, état initial, requête/clé, traces Modbus et ROS, résultat attendu/observé, nombre d'écritures et de séquences, verdict. Aucun commit/push ni connexion réelle ne fait partie des critères de D1.
