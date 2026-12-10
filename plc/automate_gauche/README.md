# Documentation Automate Montrac Gauche — Interface Modbus TCP pour ROS 2

> **Statut — Confirmé localement** : la structure d'accueil `plc/automate_gauche/` est prête ; aucun programme automate, export de variables ni cartographie matérielle n'a encore été fourni pour ce circuit.  
> **Statut — À compléter / À valider** : métadonnées du projet Unity Pro, adresse IP, topologie physique, registres Modbus `%MW`, table des entrées/sorties `%I`/`%Q`, validation avec le responsable Ladder et autorisation préalable avant tout essai sur matériel réel (essais industriels interdits dans la phase actuelle).

---

## Organisation attendue du dossier

```text
plc/automate_gauche/
├── README.md        # Documentation automate et interface Modbus TCP (ce fichier)
└── programme/       # Sources Unity Pro (.stu), archive (.sta) et variables (.xsy)
```

> **Note de propreté Git** : déposer uniquement les fichiers source et exports révisables (`.stu`, `.sta`, `.xsy`). Éviter les fichiers temporaires ou sauvegardes automatiques générés par Unity Pro (`.BAK`, `.auto.sta`, `.ztx`).

---

## Table des matières

1. [Métadonnées du projet & Réseau Modbus TCP](#1-métadonnées-du-projet--réseau-modbus-tcp)
2. [Architecture Matérielle du Rack M340](#2-architecture-matérielle-du-rack-m340)
3. [Topologie Physique Pilotée par l'Automate](#3-topologie-physique-pilotée-par-lautomate)
4. [Architecture du Programme Automate (Sections Ladder)](#4-architecture-du-programme-automate-sections-ladder)
5. [Cartographie des Registres Modbus TCP (`%MW`)](#5-cartographie-des-registres-modbus-tcp-mw)
6. [Règles de Sécurité & Frontière de Responsabilité ROS 2 / PLC](#6-règles-de-sécurité--frontière-de-responsabilité-ros-2--plc)
7. [Table des Entrées / Sorties Matérielles (`%I` / `%Q`)](#7-table-des-entrées--sorties-matérielles-i--q)

---

## 1. Métadonnées du projet & Réseau Modbus TCP

> **À compléter** après dépôt du projet Unity Pro dans [`programme/`](./programme/).

| Paramètre | Valeur (À compléter) |
| :--- | :--- |
| **Projet Unity Pro** | *À compléter* (`.stu`, version projet et version Unity Pro) |
| **Archive / Variables commentées** | *À compléter* (`.sta` / `.xsy` dans `./programme/`) |
| **Automate cible** | Schneider Electric Modicon M340 — *référence CPU et firmware à compléter* |
| **Protocole** | Modbus TCP/IP (automate en mode serveur / esclave) |
| **Adresse IP / Port TCP** | *À compléter* (conserver les configurations de production sensibles hors Git si nécessaire) |
| **Unit ID (Slave ID)** | *À compléter* |
| **Plage de registres exposée** | *À compléter* (`%MW...` — **À valider** : décalage `%MW`/PDU, polarités) |

---

## 2. Architecture Matérielle du Rack M340

> **À compléter** selon la configuration matérielle Unity Pro du rack automate gauche.

| Emplacement | Référence Schneider | Rôle | Adressage Unity Pro |
| :--- | :--- | :--- | :--- |
| Alimentation `(P)` | *À compléter* | Alimentation du rack | — |
| Slot `0` | *À compléter* | CPU Modicon M340 | *À compléter* |
| Slots E/S | *À compléter* | Cartes d'entrées / sorties TOR | *À compléter* |

---

## 3. Topologie Physique Pilotée par l'Automate

> **À compléter** : décrire les aiguillages, stops, capteurs de présence amont/aval, postes de travail/indexage et la convention gauche/droite (du point de vue de la navette) couverts par cet automate.

- **Aiguillages commandables** : *À compléter*
- **Zones de stop (`ST*` / `PS*`)** : *À compléter*
- **Capteurs aval (`CP*`) et zones d'indexage (`PI*` / `CPI*`)** : *À compléter*
- **Postes et robots desservis** : *À compléter*

---

## 4. Architecture du Programme Automate (Sections Ladder)

> **À compléter** : lister les sections de la tâche `MAST`, leur langage et leur rôle exact, puis ajouter un schéma d'action d'exemple (séquence d'aiguillage) sur le modèle de [`plc/automate_droit/README.md`](../automate_droit/README.md).

| # | Nom de la section | Langage | Rôle exact |
| :-: | :--- | :-: | :--- |
| 1 | *À compléter* | *À compléter* | *À compléter* |

---

## 5. Cartographie des Registres Modbus TCP (`%MW`)

> **À compléter / À valider** avec le responsable Ladder (sans inventer de correspondance depuis l'automate droit avant vérification du programme réel).

### 5.1. Commandes Aiguillages (`R/W`)

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Action | Fin de mouvement |
| :---: | :---: | :--- | :---: | :--- | :--- |
| *À compléter* | *À compléter* | *À compléter* | **R/W** | *À compléter* | *À compléter* |

### 5.2. Commandes Stops Navettes (`R/W`)

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Sortie PLC | Localisation physique |
| :---: | :---: | :--- | :---: | :---: | :--- |
| *À compléter* | *À compléter* | *À compléter* | **R/W** | *À compléter* | *À compléter* |

### 5.3. Capteurs (`PS*`, `CP*`, `CPI*`, `D*D`, `D*G`) (`R`)

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Entrée PLC | Localisation physique |
| :---: | :---: | :--- | :---: | :---: | :--- |
| *À compléter* | *À compléter* | *À compléter* | **R** | *À compléter* | *À compléter* |

---

## 6. Règles de Sécurité & Frontière de Responsabilité ROS 2 / PLC

Rappels permanents du projet applicables à cet automate :

1. **Frontière de responsabilité** : ROS 2 transmet uniquement des **intentions fonctionnelles** (direction d'aiguillage, autorisation de passage d'un stop). L'automate conserve exclusivement le contrôle des sorties physiques, séquences pneumatiques, interverrouillages et conditions de sécurité. Aucune interface ROS publique ne commande une électrovanne ou une sortie physique `%Q`.
2. **Trois niveaux distincts** : une réponse Modbus positive ne prouve ni l'acceptation applicative par le Ladder, ni l'exécution physique effective (d'autant plus en l'absence de retour physique documenté de verrouillage ou de stop).
3. **Absence de rejeu automatique** : ne jamais rejouer automatiquement une commande de mouvement dont le résultat est incertain (`retries=0`), même après reconnexion ou redémarrage.
4. **Perte de communication** : une coupure réseau ne doit jamais être transformée par ROS 2 en commande automatique de mouvement ou d'arrêt ; le comportement physique de repli appartient à l'automate et doit être validé avec son responsable.
5. **Données périmées et essais** : ne jamais publier une valeur périmée comme valide ; aucun essai sur automate réel ou réseau industriel n'est autorisé sans protocole d'essai convenu et autorisation explicite.

---

## 7. Table des Entrées / Sorties Matérielles (`%I` / `%Q`)

> **À compléter** après export des variables et vérification du câblage réel.

| Adresse (`%I` / `%Q`) | Symbole | Type | Registre Modbus lié | Description |
| :---: | :--- | :---: | :---: | :--- |
| *À compléter* | *À compléter* | `EBOOL` | *À compléter* | *À compléter* |
