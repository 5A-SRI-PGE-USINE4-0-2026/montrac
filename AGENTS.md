# Règles permanentes du projet

## Périmètre et sources

- Projet PGE Industrie 4.0, UPSSITECH : driver ROS 2 Jazzy Python pour deux circuits Montrac, chacun avec son automate Schneider M340.
- Lire ce fichier et `docs/AI_STATE.md` avant toute intervention. Mettre à jour `docs/AI_STATE.md` à chaque étape significative : travaux, vérifications, limites, décisions et suite autorisée.
- Rédiger la documentation en français. Séparer explicitement **confirmé localement**, **déclaré par l'utilisateur**, **hypothèse**, **proposition** et **à valider**.
- Ne jamais inventer une donnée matérielle, une adresse, un câblage ou une sémantique de capteur. Une information du contexte n'est pas une vérification du PDF.
- Analyser tout PDF technique fourni, y compris schémas et tableaux ; citer fichier, version et pages. Ne pas modifier l'original. Signaler les pages illisibles ou contradictions.

## Frontière de responsabilité

- ROS 2 transmet des intentions fonctionnelles : position d'aiguillage ou autorisation de passage d'un stop.
- L'automate contrôle exclusivement les sorties physiques, séquences pneumatiques, interverrouillages et conditions de sécurité. Aucune interface ROS publique ne commande une électrovanne ou une sortie physique.
- Une réponse Modbus positive ne prouve ni l'acceptation applicative ni la réussite physique. Maintenir ces trois niveaux distincts.
- Ne jamais rejouer automatiquement une commande de mouvement dont le résultat est incertain, même après reconnexion ou redémarrage. Désactiver également les répétitions implicites des écritures dans la bibliothèque utilisée.
- Ne pas transformer une perte de communication en commande automatique de mouvement ou d'arrêt. Le comportement physique de repli appartient à l'automate et doit être défini avec son responsable.
- Ne jamais publier une valeur périmée comme une mesure valide, ni assimiler une consigne ou une sortie à une position physique.

## Réseau, dépôt et phases

- Aucune connexion, lecture, découverte réseau ni écriture vers les automates réels sans autorisation explicite ultérieure et protocole d'essai convenu. Aucun essai sur le réseau de l'usine dans la phase actuelle.
- Tests hors matériel : boucle locale uniquement, ports non privilégiés ; aucune adresse industrielle comme configuration active par défaut.
- Ne pas modifier d'autres projets, installer de dépendances sans nécessité, effectuer de commit ou de push sans demande explicite.
- Phase actuelle (8 décembre 2026) : passerelle DIRECTE autorisée, quatre aiguillages, dix stops fictifs et 26 topics standard ; profils YAML, serveur direct et essais locaux. Ancienne action/34 mots/SQLite suspendus et conservés intégralement. Navigation, orchestrateur, Gazebo, simulation Ali et matériel physique exclus. Dépendances Python dans `.venv/` uniquement.
- L’autorisation actuelle couvre ROS 2 → registres directs → automate fictif complet → ROS 2. Aucun accès matériel ; profil matériel interdit à l’exécution. Voir docs/DIRECT_REGISTER_CONTRACT.md.
- Préserver les modifications préexistantes. Utiliser des noms ROS relatifs sous des namespaces indépendants et une configuration distincte pour chaque circuit.
- Les adresses proposées dans `docs/MODBUS_PROTOCOL.md` ne sont pas validées sur le M340. Leur adoption exige un accord avec le responsable Ladder et la revue de `docs/PLC_INTERFACE_CONTRACT.md`.
- Préserver les interfaces publiques lors de l'ajout futur de Gazebo ; signaler explicitement toute donnée simulée.

## Références et progression retenues

- PDF de référence : `docs/Automatismes_Convoyeurs à navettes.pdf`, sept pages. Conserver l'empreinte publiée dans HARDWARE_ANALYSIS et AI_STATE ; toute différence impose une nouvelle analyse de révision.
- Gauche/droite : point de vue navette (PDF p.2). A1/A2/A11/A12 dans le périmètre ; A3/A10 exclus. S1 ne devient pas PS1 sans confirmation ; sorties PI hors commande publique. Aucun retour physique de verrouillage ou de stop documenté.
- Contrat courant : docs/DIRECT_REGISTER_CONTRACT.md ; SetBool et Bool selon le PDF Interfaces_ROS2_Convoyeur.docx.pdf (4 pages). L’ancien contrat applicatif version 2 / 34 mots est historique, suspendu. Conserver anciens codes, tests et contrats ; ne pas reprendre leur stabilisation.
- Valider la passerelle directe indépendamment des suites historiques. Aucun framework générique, backend Gazebo ou package supplémentaire. Conservation vérifiable : preservation/direct_transition (archive et SHA-256).
- PyModbus 3.16.2 figé ; `retries=0`, absence de rejeu à démontrer sur TCP local. Ne pas réinstaller les dépendances présentes. Marqueur durable avant écriture directe ; aucune levée automatique d’incertitude.

## Brique Python/Modbus D1

- Utiliser `.venv/bin/python` ; `.venv/` et `wheelhouse/` restent ignorés. Ne jamais remplacer PyModbus par un protocole TCP maison ; les tests d'intégration doivent réellement traverser PyModbus et TCP.
- Client et serveur refusent toute destination autre que `127.0.0.1` ; ports non privilégiés, port éphémère réservé aux tests. Les scénarios de panne ne sont pas des commandes publiques d'équipement.
- Ne pas effacer automatiquement les journaux ou le compteur d'époque pour faire passer un test ou débloquer une commande incertaine. Initialisation d'un nouvel état seulement explicite, sous réserve de ne pas masquer une perte d'état.
- Distinguer les tests exécutés par l'agent, les résultats fournis depuis Ubuntu et les tests bloqués par le sandbox. Un refus de socket n'est pas une validation TCP et ne doit pas être masqué par un skip ou un faux transport.
