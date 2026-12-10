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

Socle conservé : **14 services, 26 topics capteurs**. Service success = transmission Modbus uniquement, jamais preuve physique. true/false des capteurs = actif/inactif après polarité YAML. (right,left)=(0,0) non confirmé ; (1,1) incohérent, données de la paire non publiées et erreur signalée. Aucune interface publique pour les sorties physiques.

**Proposition complémentaire implémentée** : `connection_state`, std_msgs/msg/String JSON, avec horodatage, âge, disponibilité par topic, état de liaison, incertitude et `simulated=true`. Les Bool n'ont pas de validité embarquée : l'orchestrateur doit vérifier ce diagnostic ET sa fraîcheur de réception. Aucun Bool publié sur erreur ou adresse inconnue ; pas de message false de remplacement ni d'ancien état perpétuellement republié. Les adresses de CP/CPI/DiD/DiG sont renseignées à titre provisoire d’après le Python du collègue ; aucune validation matérielle.

**Version précédente conservée** : [interfaces action et messages personnalisés](legacy_34_registers/ROS2_INTERFACES.md), package montrac_interfaces inchangé. Aucun de ces types personnalisés n'est nécessaire à la voie directe. Voir [contrat direct](DIRECT_REGISTER_CONTRACT.md) pour sources, cartographie et limites.

## Extensions d'intégration fictive — 9 décembre 2026

**Confirmé localement** : interfaces additives implémentées ; **proposition à valider** avec les collègues et l'automaticien.

| Famille | Noms relatifs exacts | Type / portée |
|---|---|---|
| Indexeurs (4 services) | pi1/set_index, pi2/set_index, pi7/set_index, pi8/set_index | SetBool ; true demande indexage, false désactivation ; convention provisoire fictive |
| Consignes ST relues (10 topics) | st1/release_commanded, st2/release_commanded, st3/release_commanded, st4/release_commanded, st5/release_commanded, st20/release_commanded, st21/release_commanded, st22/release_commanded, st23/release_commanded, st24/release_commanded | Bool ; FC03 des registres de commande, polarité YAML |
| Consignes PI relues (4 topics) | pi1/index_commanded, pi2/index_commanded, pi7/index_commanded, pi8/index_commanded | Bool ; FC03 des registres de commande, polarité YAML |

Profil direct_mock courant : **18 services SetBool, 40 topics Bool métier et un String connection_state**, soit **41 topics applicatifs**, hors infrastructure ROS. Les 26 observations de capteurs restent distinctes des 14 observations de consigne. Les publishers de consigne suivent les mêmes règles de disponibilité/fraîcheur. Le groupe YAML indexers reste optionnel pour les anciens profils ; l'IHM intégrée exige les quatre PI et les 40 observations.

Une commande demandée ne modifie pas le cache de consigne relue. Une consigne relue ne prouve aucune position physique ST/PI. Un succès SetBool confirme uniquement la transmission Modbus ; acceptation applicative et résultat physique restent inconnus. Le contrat ne contient aucun retour mécanique inventé, ni sortie physique publique.

L'adaptateur contrôle diagnostic, âge et réception des 40 topics ; indisponibilité = JSON capteurs/actionneurs vides et suspension. Plus de détails et limites Bool sans timestamp dans le [rapport IHM](IHM_INTEGRATION_REPORT.md). Namespace /conveyor par défaut, noms relatifs inchangés.
