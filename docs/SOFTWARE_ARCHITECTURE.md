# Architecture courante : passerelle directe

**Déclaré par l'utilisateur** : remplacement de la voie active action/34 registres par services standard/registres directs, sans orchestrateur. L'ancienne stabilisation est suspendue.

**Implémenté localement** : modules ajoutés dans le package montrac_driver existant :

- `direct_config.py` : lecture YAML, inventaires exacts, types, polarités, adresses, contiguïté des paires et protections réseau. Profils matériel refusés avant tout client.
- `direct_bridge.py` : worker propriétaire du client PyModbus, un Future de commande réservé, mutex court pour les snapshots ; tous les accès TCP sérialisés. Lectures par blocs contigus, reconnexion par lecture, aucune répétition d'écriture. Marqueur durable et verrou exclusif entre processus ; aucune base SQLite nécessaire au contrat direct.
- `direct_node.py` : adaptation distincte de montrac_node, conservé intégralement. Exécutable `direct_montrac_node`, 14 services et 26 publishers créés depuis le YAML ; callbacks de service attendent le Future, timer indépendant, executor à quatre threads. Paramètres immuables après démarrage. Les commandes concurrentes sont refusées, sans file de mouvements différés.
- `direct_server.py` : exécutable `direct_mock_server`, serveur PyModbus direct et modèle fictif simple ; fichier JSON local pour injection de capteurs.
- `direct.launch.py` : namespace du YAML, surcharge explicite possible, config et chemin absolu de marqueur. Chaque circuit/essai doit avoir sa propre configuration, son port, son namespace et son marqueur. Ne pas partager le même faux PLC entre deux drivers : le verrou protège un chemin d'état, pas une destination accessible par plusieurs chemins.

Choix réutilisés : environnement venv/ROS, package et installation ament, scripts de compilation/environnement, profil Fast DDS local, dépendances PyModbus/PyYAML. Support de thread de serveur historique réutilisé uniquement dans les tests réseau. Le worker ancien dépend fortement du journal et du handshake : il reste intact ; aucun codec, époque, ACK ou registre de l'ancien protocole n'est utilisé par la voie directe.

La fréquence de lecture 10 Hz est une cible maximale : commandes et timeouts peuvent allonger le cycle, sans rattrapage agressif. Une ancienne observation cesse d'être publiable à stale_s, même si une I/O bloque le worker. Le timer ROS lit uniquement un snapshot mémoire. La péremption et le diagnostic restent nécessaires côté consommateur. Les erreurs de registre et de paire apparaissent dans le diagnostic avec liste des topics disponibles.

**Hypothèse fictive** : écriture FC16 d'une paire maintenue ; sa validité réelle reste à établir. **À valider** : contrat et mécanismes M340 détaillés dans [DIRECT_REGISTER_CONTRACT](DIRECT_REGISTER_CONTRACT.md). Aucun comportement physique de repli, sécurité, planification ou Gazebo.

**Conservation** : archive complète avant intervention et manifeste SHA-256 sous preservation/direct_transition ; copie lisible des anciennes spécifications sous docs/legacy_34_registers. Bibliothèque montrac_modbus, tests historiques et ancien nœud restent inchangés. [Architecture précédente](legacy_34_registers/SOFTWARE_ARCHITECTURE.md).
