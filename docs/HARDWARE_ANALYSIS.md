# Analyse technique et matérielle — revue du PDF

Statuts : **documenté** = présent dans le PDF ; **constaté localement** = dépôt/système ; **déclaré** = information utilisateur ; **proposé** = conception ; **à valider** = terrain ou accord automate. Un fait documenté ne prouve pas l'état actuel de l'installation.

## Source et couverture intégrale

[Automatismes_Convoyeurs à navettes.pdf](<Automatismes_Convoyeurs à navettes.pdf>) : 7 pages, 553 025 octets, métadonnées de création/modification du 8 octobre 2023, aucune révision explicite. SHA-256 : `b4c8d7ab60de7c7433207fc9f9fb7120e082d509a73f5abb135e37ae85d69ad5`. Pages comptées depuis le début du PDF. Texte extrait et **sept pages inspectées visuellement**, y compris schémas et tableau ; aucun passage illisible constaté. L'original n'a pas été modifié.

| Page | Contenu examiné | Conclusions |
|---|---|---|
| 1 | Présentation et exercice pédagogique | Deux systèmes identiques, chacun commandé par un M340 à E/S TOR ; postes STAÜBLI/KUKA avec SCARA SMIT et YASKAWA. Navettes autonomes après mise sous tension et bouton marche ; A3/A10 inutilisés. Définition PS/CP/CPI, ST et séquence d'aiguillage. L'exercice mentionne des détections à compléter aux postes 3 et 2, ainsi qu'un télémètre sans adressage fourni. |
| 2 | Synoptique de circulation et zones d'indexage | P1/P2 en haut, P3/P4 en bas ; A1/A2/A3 et A10/A11/A12 représentés. **Gauche/droite définies du point de vue de la navette**, pas de celui de l'observateur. |
| 3 | Capteurs sur sections de transport | PS en amont des aiguillages, CP en aval, CPI aux zones d'indexage. Repères représentés : PS1…PS6, PS20…PS24 ; CP1/CP2/CP9/CP10 ; CPI1/CPI2/CPI7/CPI8. |
| 4 | Stops pneumatiques | ST1…ST5, ST20…ST24 ; **ST6=1** sur le schéma, sans sortie ST6 au tableau. Arrêt lorsque STi=0 ; passage à 1. |
| 5 | Capteurs de position des aiguillages | DiD actif à droite, DiG actif à gauche. A3/A10 restent dessinés malgré la note de désaffectation p.1. Aucun retour de verrouillage représenté. |
| 6 | Actionneurs des aiguillages | RiD/RiG : rotation droite/gauche ; Di/Vi : déverrouillage/verrouillage. Dessin ne donnant ni câblage de distributeur ni durée d'impulsion. |
| 7 | Tableau E/S, type EBOOL | 26 entrées et 30 sorties nommées ; adresses physiques transcrites ci-dessous, sans équivalence Modbus. |

## Équipements documentés et limites terrain

- **Documenté, p.1 :** deux circuits identiques, un Schneider Electric M340 par circuit, cartes TOR. La référence CPU, le module Ethernet et le firmware ne sont pas fournis. L'identité du câblage actuel des deux postes reste à vérifier.
- **Déduction documentaire, p.1–2 et 7 :** A1, A2, A11 et A12 sont le périmètre commandable retenu : présents au tableau ; A3/A10 explicitement inutilisés. Ne pas déduire l'existence de tous les A1…A12 des indices génériques de p.1.
- **Documenté, p.1/5/6/7 :** chaque aiguillage retenu possède quatre fonctions pneumatiques et deux retours de position. Le tableau affecte 16 sorties et 8 entrées à ces quatre aiguillages. Cela ne décrit pas le nombre de vérins ou le type de distributeurs.
- **Documenté, p.4/7 :** dix sorties de stop ST1…ST5 et ST20…ST24. Ni retour mécanique propre aux stops, ni preuve d'arrêt d'une navette ne sont identifiés. Un PS est une présence, pas un capteur de position du vérin de stop.
- **Documenté, p.1/3 :** PS = présence/position en amont, CP en aval, CPI aux zones d'indexage. Les indices génériques (PS jusqu'à 24, CP jusqu'à 20, CPI jusqu'à 8) ne constituent pas un inventaire de voies câblées.
- **À valider :** présence effective, câblage et fonctionnement de chaque équipement sur chacun des deux circuits. Le document pédagogique ne vaut pas relevé de mise en service.

## Tableau complet des entrées physiques (p.7)

Toutes les entrées sont de type EBOOL dans le PDF. Respect des libellés d'origine ; **S1 n'est pas renommé PS1**.

| Bit du profil proposé | Repère PDF | Adresse physique documentée |
|---:|---|---|
| 0 | CP9 | %I0.1.0 |
| 1 | PS21 | %I0.1.1 |
| 2 | PS22 | %I0.1.2 |
| 3 | PS24 | %I0.1.3 |
| 4 | PS23 | %I0.1.4 |
| 5 | D11D | %I0.1.5 |
| 6 | D11G | %I0.1.6 |
| 7 | PS20 | %I0.1.7 |
| 8 | CPI1 | %I0.1.8 |
| 9 | CPI2 | %I0.1.9 |
| 10 | D12D | %I0.1.10 |
| 11 | D12G | %I0.1.11 |
| 12 | CP10 | %I0.1.12 |
| 13 | S1 | %I0.1.13 |
| 14 | PS2 | %I0.2.1 |
| 15 | PS3 | %I0.2.2 |
| 16 | PS5 | %I0.2.3 |
| 17 | PS4 | %I0.2.4 |
| 18 | D1D | %I0.2.5 |
| 19 | D1G | %I0.2.6 |
| 20 | CP1 | %I0.2.7 |
| 21 | CPI7 | %I0.2.8 |
| 22 | CPI8 | %I0.2.9 |
| 23 | D2D | %I0.2.10 |
| 24 | D2G | %I0.2.11 |
| 25 | CP2 | %I0.2.12 |

L'absence de `%I0.2.0` dans le tableau ne signifie pas que cette voie est libre. Le profil de bits est **proposé**, l'adresse `%I` est **documentée** ; aucun de ces numéros n'est une adresse Modbus.

## Tableau complet des sorties physiques (p.7)

Toutes les sorties sont EBOOL. Ce tableau informe l'automaticien ; le driver n'y écrit jamais directement.

| Repère | Adresse physique | Fonction documentée |
|---|---|---|
| R11D | %Q0.3.0 | Rotation droite A11 |
| R11G | %Q0.3.1 | Rotation gauche A11 |
| V11 | %Q0.3.2 | Verrouillage A11 |
| D11 | %Q0.3.3 | Déverrouillage A11 |
| R12D | %Q0.3.4 | Rotation droite A12 |
| R12G | %Q0.3.5 | Rotation gauche A12 |
| V12 | %Q0.3.6 | Verrouillage A12 |
| D12 | %Q0.3.7 | Déverrouillage A12 |
| ST20 | %Q0.3.8 | Stop 20 |
| ST21 | %Q0.3.9 | Stop 21 |
| ST22 | %Q0.3.10 | Stop 22 |
| ST24 | %Q0.3.11 | Stop 24 |
| ST23 | %Q0.3.12 | Stop 23 |
| PI1 | %Q0.3.13 | Non expliquée |
| PI2 | %Q0.3.14 | Non expliquée |
| R1D | %Q0.4.0 | Rotation droite A1 |
| R1G | %Q0.4.1 | Rotation gauche A1 |
| V1 | %Q0.4.2 | Verrouillage A1 |
| D1 | %Q0.4.3 | Déverrouillage A1 |
| R2D | %Q0.4.4 | Rotation droite A2 |
| R2G | %Q0.4.5 | Rotation gauche A2 |
| V2 | %Q0.4.6 | Verrouillage A2 |
| D2 | %Q0.4.7 | Déverrouillage A2 |
| ST1 | %Q0.4.8 | Stop 1 |
| ST2 | %Q0.4.9 | Stop 2 |
| ST3 | %Q0.4.10 | Stop 3 |
| ST5 | %Q0.4.11 | Stop 5 |
| ST4 | %Q0.4.12 | Stop 4 |
| PI7 | %Q0.4.13 | Non expliquée |
| PI8 | %Q0.4.14 | Non expliquée |

**Bilan du tableau :** 8 entrées d'orientation + 18 autres entrées = 26 entrées ; 16 sorties d'aiguillage + 10 stops + 4 PI = 30 sorties. Ce bilan remplace les estimations précédentes, sans certifier le câblage réel ou l'exhaustivité des modules.

## Incohérences et informations manquantes

| Sujet | Constat référencé | Traitement retenu |
|---|---|---|
| PS1 / S1 | PS1 sur le schéma p.3, S1 au tableau p.7 | Faute possible, **non corrigée par hypothèse** ; lire S1 comme voie brute, aucune association fonctionnelle avant accord |
| CPI | P.3 : CPI7/8 en haut, CPI1/2 en bas ; p.7 : CPI1/2 sur %I0.1 avec A11/12 et CPI7/8 sur %I0.2 avec A1/2 | Association géographique des cartes non garantie ; possible inversion à vérifier par détection individuelle, sans renommer automatiquement |
| PI1/2/7/8 | Sorties présentes p.7, fonction absente p.1–6 | Ne pas les assimiler à un indexeur et ne pas les commander via ROS |
| Verrouillage | Vi/Di imposés p.1/6, mais aucun capteur de verrouillage listé p.5/7 | Fin de séquence Ladder et position détectée ne prouvent pas physiquement le verrouillage ; critère à convenir |
| ST6 / PS6 | Dessinés p.3/4, ST6=1, absents p.7 | Non inclus dans le périmètre commandable/lisible v1 ; réalité à confirmer |
| A3/A10 | Restent représentés p.2/5/6, inutilisés p.1, absents p.7 | Exclure des commandes, vérifier configuration mécanique actuelle |
| Postes | P.1 évoque poste 5 et détections à ajouter aux postes 2/3 ; p.2 ne montre que P1…P4 | Ne pas spécifier de routage vers poste 5 ni garantir la détection aux postes 2/3 |
| Télémètre | Mention d'une hauteur mesurée p.1, aucune entrée analogique/adresse | Hors périmètre v1, aucune valeur inventée |

P.1 exige : pas de rotation sans déverrouillage, pas de rotation déjà à la cible, reverrouillage après rotation, interdiction de rotation au passage d'une navette. Ces règles relèvent du Ladder. L'absence de retour de verrouillage ne permet pas de les remplacer par une décision ROS ou une temporisation inventée.

La table d'interprétation proposée des retours (G,D) est (1,0)=gauche, (0,1)=droite, (0,0)=aucune position détectée, (1,1)=contradiction. En mouvement, aucune position peut être transitoire ; au repos sa qualification exige un délai convenu. Polarités électriques, filtrage et comportement défaillant restent à vérifier. Ne jamais appeler ces deux entrées une preuve de verrouillage.

## Environnement et communication

Inventaire local de la première passe : Ubuntu 24.04.5, Python 3.12.3, ROS 2 Jazzy, rclpy 7.1.12 après chargement de `/opt/ros/jazzy/setup.bash`, colcon/pytest/PyYAML/pdftotext/pdfinfo disponibles. Gazebo Sim 8.15.0 et ros_gz présents ; simulation non ouverte et non modifiée. PyModbus non détecté dans Python système ; rien installé. Recommandation de version dans [SOFTWARE_ARCHITECTURE.md](SOFTWARE_ARCHITECTURE.md).

**Déclaré uniquement :** test préalable ModbusTcpClient sur 10.100.12.122:502, registre 101, read_holding_registers/write_register. Script, Unit ID, base d'adresse, version de bibliothèque et rôle du registre non fournis. Aucun accès à cet automate dans cette phase. Le PDF ne définit aucun registre mémoire Modbus, acquittement métier ni programme Ladder.

## À obtenir avant usage réel

Référence CPU/Ethernet/firmware ; confirmation de chaque circuit ; clarification S1/CPI/PI/ST6 ; schémas électriques et pneumatiques ; polarités ; preuves et délais de fin ; modes local/distant et interverrouillages ; comportement sur perte d'air/énergie/liaison ; réservation mémoire Modbus et cohérence avec le cycle Ladder ; compteur de redémarrage non réutilisable et exclusivité du client. Voir le [contrat autonome pour l'automaticien](PLC_INTERFACE_CONTRACT.md).
