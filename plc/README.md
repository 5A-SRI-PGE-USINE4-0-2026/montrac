# Programme automate Schneider M340

**Déclaré par l'utilisateur** : ce dossier accueillera le programme automate de l'équipe Montrac, pour deux circuits avec un M340 chacun. **Confirmé localement** : aucun programme automate n'a été fourni dans ce dépôt. Ce dossier n'est pas un package ROS 2.

**Proposition** : déposer ici les sources et exports révisables du programme, avec la version de l'outil Schneider, la cible, la procédure de reconstruction, le numéro de révision et les différences par circuit. Faire valider leur diffusion par leurs auteurs ; garder identifiants, adresses de production et sauvegardes confidentielles hors Git. Ne pas écraser le travail d'un collègue.

Le PLC garde exclusivement les sorties physiques, séquences pneumatiques, interverrouillages et conditions de sécurité. ROS envoie seulement des intentions : direction et autorisation de passage. La réponse Modbus ne prouve ni acceptation applicative ni résultat physique.

Le [contrat direct](../docs/DIRECT_REGISTER_CONTRACT.md) décrit les registres fictifs actuels. **À valider** avec le responsable Ladder : adresses, décalage %MW/PDU, polarités, déclenchement/remise à zéro, cohérence FC16, impulsions CP, arbitrage et repli physique. Le profil matériel reste interdit à l'exécution ; aucun essai sur automate ou réseau industriel n'est autorisé par cette préparation GitHub.
