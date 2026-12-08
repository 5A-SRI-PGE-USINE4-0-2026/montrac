# Interfaces courantes : passerelle directe

**Confirmé par le PDF** `Interfaces_ROS2_Convoyeur.docx.pdf`, sans version interne, p.1–4 (analyse et empreinte dans DIRECT_REGISTER_CONTRACT). Noms ci-dessous relatifs ; namespace par défaut `/conveyor`, surcharge launch `namespace:=...`.

| Famille | Noms relatifs | Type / convention |
|---|---|---|
| Aiguillages (4 services) | a1/set_direction, a2/set_direction, a11/set_direction, a12/set_direction | std_srvs/srv/SetBool ; true droite, false gauche |
| Stops (10 services) | st1/set_release, st2/set_release, st3/set_release, st4/set_release, st5/set_release, st20/set_release, st21/set_release, st22/set_release, st23/set_release, st24/set_release | std_srvs/srv/SetBool ; true passage, false arrêt |
| Présence (10 topics) | ps1, ps2, ps3, ps4, ps5, ps20, ps21, ps22, ps23, ps24 | std_msgs/msg/Bool |
| Passage (4 topics) | cp1, cp2, cp9, cp10 | std_msgs/msg/Bool |
| Indexage (4 topics) | cpi1, cpi2, cpi7, cpi8 | std_msgs/msg/Bool ; présence seulement |
| Position (8 topics) | a1/right, a1/left, a2/right, a2/left, a11/right, a11/left, a12/right, a12/left | std_msgs/msg/Bool ; retours DiD/DiG physiques, simulés dans le mock |

Total : **14 services, 26 topics métier**. Service success = transmission Modbus uniquement, jamais preuve physique. true/false des capteurs = actif/inactif après polarité YAML. (right,left)=(0,0) non confirmé ; (1,1) incohérent, données de la paire non publiées et erreur signalée. Aucune interface publique pour les sorties physiques.

**Proposition complémentaire implémentée** : `connection_state`, std_msgs/msg/String JSON, avec horodatage, âge, disponibilité par topic, état de liaison, incertitude et `simulated=true`. Les Bool n'ont pas de validité embarquée : l'orchestrateur doit vérifier ce diagnostic ET sa fraîcheur de réception. Aucun Bool publié sur erreur ou adresse inconnue ; pas de message false de remplacement ni d'ancien état perpétuellement republié. Les adresses de CP/CPI/DiD/DiG restent inconnues sur matériel.

**Version précédente conservée** : [interfaces action et messages personnalisés](legacy_34_registers/ROS2_INTERFACES.md), package montrac_interfaces inchangé. Aucun de ces types personnalisés n'est nécessaire à la voie directe. Voir [contrat direct](DIRECT_REGISTER_CONTRACT.md) pour sources, cartographie et limites.
