# Intégration IHM / ROS 2 — 10 décembre 2026

**Déclaré par l'utilisateur** : intégration autorisée sur `feature/integration-ihm`, sources du collègue `origin/montrac_ihm` / `b896bfa`, 63 tests précédents réussis depuis Ubuntu, y compris depuis un clone vierge. Ces résultats antérieurs ne valident pas les extensions présentes.

**Confirmé localement** : branche et HEAD initiaux `feature/integration-ihm` / `0f81f86` ; les trois Python et six fichiers Unity Pro étaient non suivis, déjà présents. Aucun merge, commit, push ni modification de branche. Aucune dépendance installée. Aucun accès matériel.

## Conservation et examen des sources

Avant modification : `preservation/ihm_integration/originals.tar.gz` et `sha256.json`, neuf originaux. Ce dossier reste local, ignoré comme l'archive historique. Vérification : `.venv/bin/python scripts/verify_ihm_preservation.py`. Les six fichiers Unity restent identiques. Les fichiers non suivis initiaux restent présents.

| Original | SHA-256 avant adaptation |
|---|---|
| automate_plc.py | f153d15541b4b860fd229547b6084dc0bb2a623ee8d2e89bf01beef676640fb5 |
| ihm_montrac.py | 72eb89ebed5dabe5aead4c66b7966b48c50af97a40472871a9f3d37994e2bee8 |
| montrac_logique.py | fb881aca0dd2b78da2f1d7d3ce7edefffe2978d25454124051e6de6654303e02 |

**Confirmé localement — API originale** : constructeur `(ip=PLC_IP, port=PLC_PORT)`, `connect(ip=None, port=None) -> bool`, `disconnect()`, `getCapteur() -> str` JSON (`connected`, `capteurs`, `actionneurs`), `setActionneur(actionneur: str | int, valeur: int) -> bool`, `setAiguillage(aiguillage: str | int) -> bool`. Noms et adresses entières acceptés ; erreurs ConnectionError/ValueError. ST/PI : toute valeur entière non nulle convertie en 1. Aiguillage : écrit seulement 1 sur un registre, FC06 via write_register, sans effacement Python de l'autre registre ni temporisation d'impulsion. Le commentaire « impulsion » ne démontre aucun reset Ladder.

Le polling Modbus historique tourne à 200 ms, thread daemon non joint, erreurs avalées, connected restant vrai sur erreurs de lecture ; valeurs initiales et anciennes réutilisées. Le succès d'écriture ST/PI met aussi à jour le cache avant la relecture. L'IHM appelle uniquement les méthodes de gestion de la supervision ; elle n'appelle pas directement les écritures. La supervision lit le JSON toutes les 80 ms, utilise ST/PI pour éviter les écritures identiques, mais renvoie l'aiguillage tant que la position n'est pas atteinte. Elle ignore les booléens de retour et masque ses exceptions. Démarrage original : connexion puis supervision avec pilotage actif, avant Tk ; arrêt sans jointure.

**Fonctionnalités préservées** : coordonnées et dessin du synoptique, graphe TRANSITIONS, BFS `trouver_chemin_plus_court`, destinations, suivi de trois navettes, détection, retrait, occupation et réservation des tronçons, maintien d'aiguillage 2,5 s, modes ST/PI et test aiguillages. Comparaison AST avec l'archive : dessin, BFS, détection, construction d'itinéraire, disponibilité des sections et méthodes de destination/libération/retrait inchangés. Le calcul métier ne change que le libellé de consigne PI ; la confirmation DiD/DiG devient obligatoire dans le mode intégré.

**Modifications nécessaires** : imports ROS exclusifs, démarrage désactivé, contrôle de disponibilité avant détection/décision, arrêt joint et interruptible, retours de commande vérifiés, exceptions visibles et suspension, déduplication et contrôle des transitions avant toute nouvelle écriture. La remise à zéro des navettes ne vide plus l'historique des ordres. Aucun reset de marqueur livré.

## Examen Unity Pro en lecture seule

Les trois `.sta` sont des ZIP de six entrées : Station.apd/apx, STATION.CTX et métadonnées ; les deux `.auto*.sta` portent Station.apx de 74402 octets, le `.sta` de 74403 octets. `.stu` et `.BAK` contiennent chacun 49 entrées (bases propriétaires eXcelon, assembleur ARM généré, configuration XML, binaires). `.ztx` contient deux fichiers de contexte de fenêtres. Inventaire détaillé et recherches ASCII/UTF-16 conservés localement dans `preservation/ihm_integration/unity_inventory.json`.

Dans `.stu`, `backend/gen/asm_arm/code_section_001.asm` et `_007.asm` mentionnent CPI1/2/7/8 et capteurPositionZoneIndexage ; `_002.asm` DiD, `_003.asm` DiG, `_005.asm` PS, `_006.asm` actionneurArretNavette, `_008.asm` CP, `_009.asm` actionneurZonePosteTravail. Noms PI1/2/7/8 et chaînes %MW présents dans les bases binaires. **Limite** : ces indices ne constituent ni un export Ladder lisible ni une association vérifiée PI/%MW. Aucune décompilation ou exécution, aucune preuve locale de reset des commandes d'aiguillage. Demander un export XEF/ST/LD lisible et l'explication du responsable automate. Aucune nouvelle analyse ou révision PDF introduite ; analyses et empreintes antérieures conservées dans le contrat direct.

## Architecture et adaptateur

```text
Tkinter → SupervisionMontrac (thread métier)
             ↕ JSON / méthodes historiques par noms
         automate_ros2.AutomateConvoyeur
             ↕ rclpy : 18 SetBool / 40 Bool + connection_state
         montrac_driver direct → PyModbus TCP 127.0.0.1 → PLC fictif
```

Constructeur ROS : `AutomateConvoyeur(namespace='/conveyor', stale_s=.5, service_timeout=2., uncertainty_path=...)`. `connect() -> bool` démarre contexte/nœud/executor/thread, sans attendre la découverte ; True signifie ressources démarrées. `connected` signifie disponibilité complète et fraîche. `disconnect()` ferme les ressources sans ordre de repli. Pas de paramètres IP/port ; les anciennes commandes par adresses entières sont rejetées. Les signatures des deux commandes restent annotées str|int pour signaler cette rupture explicite ; les appels réels du collègue utilisent des noms. Aucun import PyModbus dans l'adaptateur, la logique ou l'IHM.

Cache sous RLock, 26 capteurs et 14 retours de registre. Traduction : D1D → a1/right, D1G → a1/left, etc. ST1 → st1/set_release, PI1 → pi1/set_index ; Droite=true, Gauche=false. Le JSON garde les trois champs historiques et ajoute uncertain, simulated, error. Les dictionnaires sont vides si indisponibles ; aucune substitution par 0. `actionneurs` désigne exclusivement les registres relus, jamais les commandes simplement demandées ni la mécanique. Tous les noms ROS sont relatifs sous le namespace configurable, par défaut /conveyor.

Disponibilité conservatrice : diagnostic connected/fresh, absence d'incertitude, age_s + âge de réception ≤ stale_s, réception récente de chacun des 40 topics, présence de chacun dans available_topics. Diagnostic absent, invalide ou trop ancien : indisponible. Les Bool ne portent pas de timestamp de mesure ; ce contrôle n'est pas une acquisition atomique de tous les signaux et ne garantit pas la capture d'impulsions CP. Un unique producteur par namespace est requis.

Un seul appel de commande à la fois, aucun ordre en attente. Les méthodes synchrones sont appelées seulement par la supervision, jamais par les callbacks Tk. Futur rclpy asynchrone traité par un executor séparé, attente bornée 2 s côté supervision. Marqueur adaptateur créé exclusivement et fsync AVANT call_async, protégé par flock par instance ; supprimé uniquement sur réponse success=true reçue avant échéance. Refus après soumission, exception ou timeout : marqueur conservé par prudence, aucune levée tardive, reconnexion ou redémarrage ne le supprime. Le driver garde son propre marqueur indépendant. Un service absent avant soumission retourne False sans marqueur ; la supervision se désarme aussi et ne réessaie pas automatiquement.

Les appels identiques déjà transmis sont dédupliqués en mémoire, sans nouvelle transmission. Une divergence ST/PI encore présente après service_timeout provoque une erreur sans renvoi. Côté supervision, une transition d'aiguillage attend les capteurs sans réémission ; cible contradictoire pendant transition ou absence de position après 3 s : suspension. **Proposition fictive** : délai 3 s à valider collectivement ; ce n'est pas un critère mécanique réel. Le pilotage exige une activation explicite de la case après disponibilité ; toute perte constatée désactive cette case. Une reconnexion seule reprend les observations. Les intentions/destinations sont conservées et doivent être revues avant réactivation. Une incertitude persistante ne peut pas être réarmée par cette case.

L'IHM conserve son dessin, indique ROS/namespace/provenance simulée, grise les données indisponibles, distingue position inconnue et transition. Les couleurs ST/PI représentent des consignes relues ; les navettes représentent le suivi estimé. A3/A10, PS6/ST6 restent des repères graphiques historiques sans interface active. La fermeture attend la supervision et ROS dans un thread dédié, via root.after ; aucun appel Tk hors thread graphique. Dépendances : tkinter/ttk (paquet Ubuntu python3-tk si absent), rclpy/std_msgs/std_srvs Jazzy et dépendances existantes ; aucune nouvelle bibliothèque pip.

`automate_plc.py` reste une référence complète, avec un garde dans son constructeur qui interdit toute instance. L'original exécutable reste dans l'archive locale. Aucun basculement automatique Modbus.

## Cartographie et extensions

**Confirmé dans le Python du collègue uniquement**, provisoire sur matériel : A1 101/102, A2 103/104, A11 105/106, A12 107/108 ; ST1/2/3/4/5/20/21/22/23/24 = 110–119 ; PS dans le même ordre = 120–129 ; CPI1/2/7/8 = 130–133 ; CP1/2/9/10 = 140–143 ; PI1/2/7/8 = 150–153 ; D1D/2D/11D/12D = 160–163 ; D1G/2G/11G/12G = 170–173. Aucune divergence avec les adresses déjà renseignées du profil provisoire. Les 16 valeurs null sont complétées d'après le Python, sans prétendre les confirmer dans le programme automate.

Le mock conserve sa propre carte CP=130–133, CPI=134–137 et positions=138–145 : différence intentionnelle documentée, aucune convention matérielle imposée. Les adresses de tous les équipements restent dans YAML ; indexers est un groupe optionnel pour conserver le chargement d'un ancien profil à 14 services. S'il est présent, inventaire exact pi1/pi2/pi7/pi8 et validation commune des types, polarités, limites et unicité.

Extensions additives : quatre SetBool `pi{1,2,7,8}/set_index`, true demande d'indexage / false désactivation, **convention fictive provisoire**. Dix Bool `st*/release_commanded` et quatre Bool `pi*/index_commanded`, lus via FC03 depuis les registres de commande et convertis par polarité. Aucun capteur mécanique ST/PI inventé. 18 services / 40 Bool métier, dont les 14 services / 26 topics d'origine conservés. Disponibilité/fraîcheur commune et diagnostic étendus. Commandes PI : FC16 d'un mot ; protections d'incertitude/retries=0 inchangées. Aucun registre d'équipement dans le code actif.

## Vérifications et limites

**Déclaré par l'utilisateur — Ubuntu, branche `feature/integration-ihm`, avant les corrections d'affichage du 10 décembre** : deux packages compilés en **2,53 s** ; `scripts/validate_ihm.sh` : **123 passed in 19.73s** ; historiques : **75 passed in 0.67s**, soit **198 tests réussis, dont les sept scénarios réseau**. Démonstration graphique réussie : faux automate, passerelle, IHM et diagnostics ; A1 droite/gauche, ST1 et PI1 manuels ; PS1 → NAV_1, destination T3_P3, orientation A1 et passage ST1 ; injections PS2/CPI1 → arrivée détectée et demande PI1. Coupure : observations indisponibles et pilotage désactivé ; reconnexion : observations seules, sans réactivation automatique. Ces injections fictives ne valident aucun déplacement physique de navette.

**Déclaré par l'utilisateur — validation finale sous Ubuntu du 10 décembre 2026, après les quatre corrections d'affichage** : compilation des deux packages ROS 2 en **2,43 secondes** ; `scripts/validate_ihm.sh` : **127 passed in 19.99s** ; tests historiques : **75 passed in 0.67s** ; total **202 tests réussis, dont les sept scénarios réseau**. `git diff --check` : aucune erreur. Suppression de `AGENTS.md` confirmée par l'utilisateur. Ces résultats sont fournis depuis Ubuntu ; l'agent n'a pas relancé les tests lors de cette mise à jour documentaire.

**Confirmé localement — après correction** : **195 passed in 2.95s**, sans sockets (58 directs + 62 intégration/adaptateur + 75 historiques). Quatre cas de non-régression ajoutés, dont le rendu Tk exercé avec doubles de widgets sans fenêtre. Aucun résultat TCP/DDS ni démonstration graphique post-correction exécuté par l'agent. Le total **202** (127 intégrés/directs + 75 historiques) est désormais acquis sous Ubuntu selon le résultat utilisateur ci-dessus.

**À valider** : contrôle visuel des quatre affichages corrigés ; aucun résultat utilisateur fourni pour ces nouveaux contrôles visuels. Contrats, Ladder, mécanique et sécurité physique restent à valider séparément ; profil matériel toujours interdit. Aucun commit/push/merge automatique.

## Analyse des incohérences et correction minimale

**Confirmé localement** :

| Symptôme | Cause dans le code | Correction |
|---|---|---|
| DEROS PRET en coupure | Chaîne littérale erronée dans le rafraîchissement Tk | ROS INDISPONIBLE |
| Attente rouge malgré ROS PRET | `cycle()` mémorisait l'erreur d'observation ; retour anticipé quand le pilotage était décoché. Tk ne vidait pas le label lorsque l'erreur disparaissait | Ne plus mémoriser l'indisponibilité dans l'erreur de commande ; snapshot fondé sur la disponibilité actuelle. Effacer uniquement l'ancien message d'erreur encore affiché, préserver un message utilisateur plus récent |
| CONSIGNE PI ACTIVE devenue fausse | Texte produit par le calcul AUTO avant application des modes manuels, puis conservé sans pilotage | Texte de décision « DEMANDE PI AUTO » ; diagnostic de poste dans la copie d'affichage fondé exclusivement sur le registre relu PI1/2/7/8, ACTIVE/INACTIVE/INCONNUE |
| Robot P3 vert en coupure | Couleur fondée sur `en_attente_livraison` mémorisé | Robot et représentation de navette gris sans observations ; diagnostic « suivi mémorisé » |

Le suivi, les destinations et les réservations restent conservés. Leur conservation est utile à la revue manuelle et ne constitue pas une observation actuelle. Les erreurs de commande restent persistantes et visibles ; aucune reconnexion ne les efface.

**Vérification de la frontière de pilotage** : `_ready()` exige fraîcheur de chacun des 40 topics et du diagnostic, disponibilité déclarée et absence d'incertitude. `getCapteur()` retourne des dictionnaires vides si indisponible. `cycle()` désactive le pilotage et retourne avant détection/calcul/commande. Chaque `_command()` vérifie à nouveau `_ready()` juste avant soumission, y compris si la fraîcheur se perd entre calcul et écriture. Les tests existants de sept formes d'invalidité refusent l'écriture ; les nouveaux cas vérifient absence de commande et absence de réactivation après retour des observations. Ces quatre défauts sont des défauts de présentation et de mémorisation de diagnostic, sans usage de valeurs périmées comme observations valides identifié dans le chemin de pilotage. Ce constat est borné aux contrôles logiciels : les Bool sans horodatage ne prouvent pas l'âge physique d'acquisition côté automate.

**Confirmé localement — conservation** : neuf originaux archivés et six Unity identiques. L'archive directe conserve ses 60 contenus ; son vérificateur accepte uniquement la suppression explicite de AGENTS.md demandée par l'utilisateur et continue de vérifier son contenu archivé. Aucune autre suppression historique autorisée.

**Hypothèse/proposition** : conventions PI, délais de fraîcheur et de position restent provisoires ; aucune nouvelle sémantique matérielle déduite des couleurs ou des injections.

## Démonstration manuelle sous Ubuntu — à exécuter par l'utilisateur

Depuis la racine, préparation (pas de serveur manuel nécessaire pour les tests) :

```bash
bash scripts/build_ros.sh
bash scripts/validate_ihm.sh
source scripts/ros_env.sh
python -c 'import tkinter, rclpy; print("Imports IHM disponibles")'
```

Si tkinter manque : installer `python3-tk` depuis Ubuntu avec le responsable du poste. Aucun changement de dépendance n'a été exécuté par l'agent.

Dans **chacun des quatre terminaux**, depuis la racine du dépôt :

```bash
source scripts/ros_env.sh
export IHM_RUN="$MONTRAC_ROOT/.runtime/ihm_demo"
mkdir -p "$IHM_RUN"
```

Conserver ces chemins à chaque relance ; ne jamais déplacer/effacer un marqueur pour débloquer un essai.

Terminal 1 — PLC fictif :

```bash
ros2 run montrac_driver direct_mock_server \
  --config "$MONTRAC_ROOT/ros2_ws/src/montrac_driver/config/direct_mock.yaml" \
  --sensor-file "$IHM_RUN/sensors.json"
```

Terminal 2 — passerelle :

```bash
ros2 launch montrac_driver direct.launch.py \
  config:="$MONTRAC_ROOT/ros2_ws/src/montrac_driver/config/direct_mock.yaml" \
  uncertainty_path:="$IHM_RUN/driver_uncertainty.json"
```

Terminal 3 — IHM et supervision ROS exclusivement :

```bash
python "$MONTRAC_ROOT/ihm_montrac.py" --namespace /conveyor \
  --uncertainty-path "$IHM_RUN/adapter_uncertainty.json"
```

Terminal 4 — diagnostic :

```bash
ros2 topic echo /conveyor/connection_state std_msgs/msg/String
# Ctrl+C pour passer aux observations ponctuelles :
ros2 topic echo /conveyor/a1/right std_msgs/msg/Bool --once --timeout 10
ros2 topic echo /conveyor/st1/release_commanded std_msgs/msg/Bool --once --timeout 10
ros2 topic echo /conveyor/pi1/index_commanded std_msgs/msg/Bool --once --timeout 10
```

1. Attendre ROS PRET ; le pilotage doit rester décoché. Activer TEST AIGUILLAGES, choisir A1=D puis cocher Pilotage actif. Observer transition puis D=1. Choisir G, observer G=1. Aucun succès de service ne constitue ce retour de position.
2. Dans ce mode de test, mettre ST1=ACTIF, puis DESACTIF ; observer le retour de registre et sa couleur. Faire de même avec PI1. Cela ne prouve aucune position mécanique.
3. Décocher Pilotage actif, remettre ST/PI=AUTO, désactiver TEST AIGUILLAGES. Injecter une présence depuis le terminal 4 :

```bash
python - <<'PY_INJECT'
import json, os
from pathlib import Path
p = Path(os.environ['IHM_RUN']) / 'sensors.json'
tmp = p.with_suffix('.json.tmp')
tmp.write_text(json.dumps({'ps1': True, 'ps2': False, 'cpi1': False}))
tmp.replace(p)
PY_INJECT
```

4. Observer PS1 et NAV_1 sur T0_GAUCHE, sélectionner T3_P3 et VALIDER DESTINATION. Activer explicitement le pilotage. Observer la demande A1=D, sa confirmation simulée, puis la consigne de passage. Aucune navette ne se déplace automatiquement dans ce faux PLC.
5. Rejouer le bloc d'injection en remplaçant le dictionnaire par `{'ps1': False, 'ps2': True, 'cpi1': True}`. Le suivi doit situer NAV_1 sur T3_P3 ; la décision de poste demande PI1. Les autres capteurs présents dans un fichier de test antérieur doivent être contrôlés avant la démonstration ; le fichier persiste.
6. Couper le serveur (Ctrl+C terminal 1). Attendre indisponibilité, données grisées et case pilotage décochée ; aucune commande de repli. Relancer le même serveur, mêmes chemins. Observations seules reprennent ; revoir destinations et positions avant toute activation explicite. Si un ordre était en vol et qu'un marqueur existe, rester suspendu ; aucune procédure de suppression n'est autorisée.
7. Fermer l'IHM, puis arrêter driver et serveur. Conserver répertoire, diagnostics et éventuels marqueurs. Ne pas lancer deux drivers ou deux IHM sur le même circuit.

L'injection est un changement explicite de capteurs fictifs, pas une simulation physique complète de navette.

## Questions à la revue collective

- Automaticien : export lisible/version de l'application réellement chargée, adresses, %MW/PDU, polarités, commande aiguillage sur front ou niveau, remise à zéro et propriétaire, cohérence FC16 des paires et arbitrage local/distant.
- PI : confirmer une intention fonctionnelle et sa convention ; vérifier que l'automate conserve les séquences physiques, les conditions d'indexage et la sécurité. L'extension fictive n'autorise aucune commande %Q publique.
- Équipe : confirmer les 14 topics de consigne relue et les quatre services PI ; conserver les interfaces d'origine pour Gazebo futur. Aucun backend Gazebo ajouté ici.
- Supervision : revoir règle ST1 toujours autorisé en AUTO lorsqu'une navette existe, libellés historiques de verrouillage et temporisations 2,5/3 s ; aucune règle métier de ce type ne prouve une sécurité physique.
- Définir mémorisation des impulsions CP, fraîcheur admissible, comportement sur perte réseau côté automate, réconciliation des ordres incertains et reprise manuelle. Le profil matériel reste interdit après cette revue tant qu'une autorisation et des protections adaptées n'ont pas été convenues.

## Préparation de publication

**Confirmé localement** : branche `feature/integration-ihm`, HEAD `0f81f86` ; modifications préexistantes conservées. Liste explicite des fichiers ajoutés/modifiés à publier : [IHM_PUBLICATION_FILES.txt](IHM_PUBLICATION_FILES.txt). Suppression distincte : `AGENTS.md`, demandée par l'utilisateur. L'ancienne liste `PUBLICATION_FILES.txt` décrit la publication initiale et reste historique.

La sélection inclut les sources IHM, adaptateur ROS et couche Modbus historique bloquée ; les extensions directes/YAML et leurs tests déjà présentes ; les tests intégrés et scripts ; les documents ; les six fichiers Unity Pro du collègue inchangés. Le `.BAK` Unity est un des six originaux vérifiés, conservé intentionnellement. Aucun export Ladder lisible n'est déduit de ces fichiers.

**Exclus** : `.venv/`, `wheelhouse/`, `.runtime/`, build/install/log, caches, journaux, marqueurs, archives `preservation/`, PDF et autres fichiers ignorés. Aucun état d'incertitude supprimé ni déplacé. Les vérifications d'archives ci-dessous sont réservées au poste qui les possède ; elles ne sont pas un prérequis d'un clone.

**Proposition — commandes à exécuter manuellement après revue**, à la racine, sans anciens serveurs de démonstration :

```bash
git branch --show-current
git status --short --branch
bash scripts/build_ros.sh
bash scripts/validate_ihm.sh
source scripts/ros_env.sh
python -m pytest -q tests/test_protocol.py tests/test_model.py tests/test_journal.py tests/test_deadlines.py ros2_ws/src/montrac_driver/test/test_unit.py
# Poste possédant les archives locales :
python scripts/verify_ihm_preservation.py
python scripts/verify_direct_preservation.py
git diff --check
git diff --stat
git diff
cat docs/IHM_PUBLICATION_FILES.txt
```

**Déclaré par l’utilisateur** : 127 + 75 = 202 tests réussis après correction. **À valider** : les nouveaux contrôles visuels décrits dans le plan ; aucun résultat utilisateur ne les valide à ce stade. Conserver les résultats réels et leur révision. Si ces vérifications et la revue sont satisfaisantes, commandes de commit proposées uniquement :

```bash
git add --pathspec-from-file=docs/IHM_PUBLICATION_FILES.txt
git add -u -- AGENTS.md
git diff --cached --check
git diff --cached --name-status
git diff --cached --stat
git diff --cached
git status --short --branch
git commit -m "Integrate ROS 2 IHM and correct observation status displays"
```

Ne pas utiliser `git add .` ni forcer les fichiers ignorés. Aucun de ces ordres d'indexation/commit n'a été exécuté par l'agent. Pas de commande push/merge automatique. La suppression de AGENTS.md reste présente comme suppression Git jusqu'au commit manuel ; les mentions historiques de ce nom ne désignent plus un fichier courant.

**Confirmé localement — revue finale** : manifeste de 32 fichiers ajoutés/modifiés, correspondant exactement à `git diff --name-only` et aux fichiers non suivis non ignorés, hors suppression AGENTS.md explicitée. Chemins existants et non ignorés vérifiés ; index vide, HEAD 0f81f86 inchangé. Syntaxe Python/Bash et `git diff --check` réussis ; archives revérifiées. Aucun artefact local sélectionné.

**Confirmé localement — mise à jour documentaire après retour Ubuntu du 10 décembre** : manifeste inchangé, exactement 32 fichiers ajoutés/modifiés destinés à la publication, tous présents et non ignorés ; suppression de AGENTS.md distincte et fichier absent. Seuls README.md, docs/AI_STATE.md, docs/VALIDATION_PLAN.md et ce rapport ont été modifiés pendant cette mise à jour. `git diff --check` sans erreur, index vide, branche feature/integration-ihm et HEAD 0f81f86 inchangés. Aucun test relancé ni nouveau contrôle visuel déclaré validé.

Commande exacte depuis la racine pour indexer exclusivement le manifeste puis la suppression demandée (à exécuter par l'utilisateur) :

```bash
git add --pathspec-from-file=docs/IHM_PUBLICATION_FILES.txt && git add -u -- AGENTS.md
```
