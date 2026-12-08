# Documentation Automate Montrac — Interface Modbus TCP pour ROS 2

> **Projet Unity Pro** : `automate_droit_staubli.stu` (version `0.0.58`, Unity Pro `V12.0`)  
> **Automate cible** : Schneider Electric Modicon M340 — `BMX P34 2020` (firmware `V2.7`)  
> **Adresse IP Automate** : `10.100.12.122` (Modbus TCP, port `502`)  
> **Atelier** : Cellule flexible Montrac (MFJA) — Zone **Robot 1 (Kuka : P1/P2)** & **Robot 2 (Stäubli : P3/P4)**  
> **Fichier de variables commentées (import Unity Pro)** : [`automate_droit_staubli_variables_commentees.xsy`](./automate_droit_staubli_variables_commentees.xsy)

---

## Table des matières

1. [Vue d'ensemble & Architecture Matérielle](#1-vue-densemble--architecture-matérielle)
2. [Topologie Physique Pilotée par l'Automate](#2-topologie-physique-pilotée-par-lautomate)
3. [Architecture du Programme Automate (Sections Ladder)](#3-architecture-du-programme-automate-sections-ladder)
4. [Cartographie Complète des Registres Modbus TCP (`%MW101` – `%MW173`)](#4-cartographie-complète-des-registres-modbus-tcp-mw101--mw173)
5. [Règles de Sécurité & Points de Vigilance pour ROS 2](#5-règles-de-sécurité--points-de-vigilance-pour-ros-2)
6. [Table Complète des Entrées / Sorties Matérielles (`%I` / `%Q`)](#6-table-complète-des-entrées--sorties-matérielles-i--q)
7. [Guide d'Intégration ROS 2 (Modbus TCP)](#7-guide-dintégration-ros-2-modbus-tcp)
8. [Importer les Commentaires de Variables dans Unity Pro](#8-importer-les-commentaires-de-variables-dans-unity-pro)

---

## 1. Vue d'ensemble & Architecture Matérielle

L'automate `automate_droit_staubli` assure l'interface temps réel bas niveau entre les capteurs/actionneurs de la moitié gauche de la maquette Montrac (vue simulation CoppeliaSim) et un superviseur haut niveau (**ROS 2**) communiquant en **Modbus TCP**.

Son rôle est volontairement modulaire et découplé :
- **Exposer tous les capteurs** (présence amont `PS`, présence aval `CP`, indexage `CPI`, fins de course aiguillages `D*D`/`D*G`) en lecture dans des mots mémoire `%MW`.
- **Exécuter les commandes simples** (stops `ST`, indexage `PI`) pilotées directement par ROS 2 via `%MW`.
- **Automatiser la cinématique pneumatique des 4 aiguillages** (`A1`, `A2`, `A11`, `A12`) : déverrouillage → rotation → détection fin de course → remise à zéro automatique de la commande → verrouillage.

### Configuration matérielle du rack (`BME XBP 0800`)

| Emplacement | Référence Schneider | Rôle | Adressage Unity Pro |
| :--- | :--- | :--- | :--- |
| Alimentation `(P)` | `BMX CPS 2000` | Alimentation du rack | — |
| Slot `0` | `BMX P34 2020` (`V2.7`) | CPU Modicon M340 + Ethernet TCP/IP intégré + port série Modbus | IP `10.100.12.122` |
| Slot `1` | `BMX DDI 1602` | 16 entrées TOR 24 V DC (capteurs) | `%I0.1.0` – `%I0.1.13` (14 utilisées) |
| Slot `2` | `BMX DDI 1602` | 16 entrées TOR 24 V DC (capteurs) | `%I0.2.1` – `%I0.2.12` (12 utilisées) |
| Slot `3` | `BMX DRA 1605` | 16 sorties TOR relais (actionneurs) | `%Q0.3.0` – `%Q0.3.14` (15 utilisées) |
| Slot `4` | `BMX DRA 1605` | 16 sorties TOR relais (actionneurs) | `%Q0.4.0` – `%Q0.4.14` (15 utilisées) |

### Paramètres réseau Modbus TCP

| Paramètre | Valeur |
| :--- | :--- |
| **Protocole** | Modbus TCP/IP (automate en mode serveur / esclave) |
| **Adresse IP** | `10.100.12.122` |
| **Port TCP** | `502` |
| **Unit ID (Slave ID)** | `1` (ou `255` / `0` selon la configuration passerelle M340) |
| **Plage de registres exposée** | `%MW101` à `%MW173` (48 registres actifs sur une fenêtre de 73 mots) |
| **Type Unity Pro des registres** | `BOOL` localisés sur mots `%MW` (valeurs `0` ou `1`) |
| **Fonctions Modbus à utiliser** | `FC03` (Read Holding Registers), `FC06` (Write Single Register), `FC16` (Write Multiple Registers) |

---

## 2. Topologie Physique Pilotée par l'Automate

Les navettes autonomes circulent **toujours dans le sens inverse des aiguilles d'une montre** (sens anti-horaire) dès la mise sous tension, sauf lorsqu'elles sont bloquées par un stop `STi` actif (`0`) ou détectent une autre navette devant elles (capteur anti-collision embarqué).

Cet automate contrôle les **4 aiguillages (`A1`, `A2`, `A11`, `A12`)**, les **10 zones de stop (`PS1..5`, `PS20..24`)**, les **4 capteurs aval (`CP1`, `CP2`, `CP9`, `CP10`)** et les **4 zones d'indexage (`P1`, `P2`, `P3`, `P4`)** desservies par les robots **Kuka (Robot 1)** et **Stäubli (Robot 2)**.

```mermaid
flowchart LR
    subgraph HAUT["Zone Robot 1 : Kuka (Postes P1 & P2 — sens droite vers gauche)"]
        S2["Rail S2<br/>PS20 / ST20"] --> A11{"Aiguillage A11<br/>Droite (D11D) -> SR1<br/>Gauche (D11G) -> S3"}
        A11 -->|Droite : SR1 travail| CP9["CP9"] --> P2["Poste P2<br/>PS21 / ST21<br/>PI7 / CPI7"] --> P1["Poste P1<br/>PS22 / ST22<br/>PI8 / CPI8"] --> PS24["PS24 / ST24"] --> A12{"Aiguillage A12<br/>Droite (D12D) <- SR1<br/>Gauche (D12G) <- S3"}
        A11 -->|Gauche : S3 bypass| CP10["CP10"] --> PS23["PS23 / ST23"] --> A12
    end

    A12 --> S4["Rail S4<br/>PS1 / ST1"]

    subgraph BAS["Zone Robot 2 : Stäubli (Postes P3 & P4 — sens gauche vers droite)"]
        S4 --> A1{"Aiguillage A1<br/>Droite (D1D) -> SR2<br/>Gauche (D1G) -> S5"}
        A1 -->|Droite : SR2 travail| CP1["CP1"] --> P3["Poste P3<br/>PS2 / ST2<br/>PI1 / CPI1"] --> P4["Poste P4<br/>PS3 / ST3<br/>PI2 / CPI2"] --> PS5["PS5 / ST5"] --> A2{"Aiguillage A2<br/>Droite (D2D) <- SR2<br/>Gauche (D2G) <- S5"}
        A1 -->|Gauche : S5 bypass| CP2["CP2"] --> PS4["PS4 / ST4"] --> A2
    end

    A2 --> S6["Rail S6 (vers reste de l'atelier / S13)"]
```

### Correspondance Postes de travail ↔ Robots ↔ Capteurs / Actionneurs

| Poste | Robot | Rail | Capteur présence | Stop | Indexage (actionneur) | Indexage (capteur) | Rôle particulier (atelier) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **P1** | Robot 1 (Kuka) | `SR1` | `PS22` (`%MW127`) | `ST22` (`%MW117`) | `PI8` (`%MW153`) | `CPI8` (`%MW133`) | Usinage / transfert Robot 1 |
| **P2** | Robot 1 (Kuka) | `SR1` | `PS21` (`%MW126`) | `ST21` (`%MW116`) | `PI7` (`%MW152`) | `CPI7` (`%MW132`) | Usinage / transfert Robot 1 |
| **P3** | Robot 2 (Stäubli) | `SR2` | `PS2` (`%MW121`) | `ST2` (`%MW111`) | `PI1` (`%MW150`) | `CPI1` (`%MW130`) | Usinage + évacuation produits |
| **P4** | Robot 2 (Stäubli) | `SR2` | `PS3` (`%MW122`) | `ST3` (`%MW112`) | `PI2` (`%MW151`) | `CPI2` (`%MW131`) | Usinage / transfert Robot 2 |

### Convention d'orientation des 4 aiguillages (`A1`, `A2`, `A11`, `A12`)

Dans le sens de circulation anti-horaire, la convention est **cohérente sur les 4 aiguillages** :
- **Droite (`D*D` / `modbusA*D`)** = **Voie extérieure = Voie de travail robotisée** (`SR1` pour `A11`/`A12`, `SR2` pour `A1`/`A2`).
- **Gauche (`D*G` / `modbusA*G`)** = **Voie intérieure = Voie de circulation / bypass** (`S3` pour `A11`/`A12`, `S5` pour `A1`/`A2`).

---

## 3. Architecture du Programme Automate (Sections Ladder)

Le programme exécuté dans la tâche principale cyclique **`MAST`** est découpé en **11 sections en langage Ladder (`LD`)**.

| # | Nom de la section | Langage | Rôle exact |
| :-: | :--- | :-: | :--- |
| 1 | `aiguillageA1` | LD | Commande pneumatique complète de l'aiguillage `A1` (`D1`, `V1`, `R1D`, `R1G`) + auto-reset `modbusA1D`/`G` |
| 2 | `aiguillageA2` | LD | Commande pneumatique complète de l'aiguillage `A2` (`D2`, `V2`, `R2D`, `R2G`) + auto-reset `modbusA2D`/`G` |
| 3 | `aiguillageA11` | LD | Commande pneumatique complète de l'aiguillage `A11` (`D11`, `V11`, `R11D`, `R11G`) + auto-reset `modbusA11D`/`G` |
| 4 | `aiguillageA12` | LD | Commande pneumatique complète de l'aiguillage `A12` (`D12`, `V12`, `R12D`, `R12G`) + auto-reset `modbusA12D`/`G` |
| 5 | `actionneurArretNavette` | LD | Recopie directe des 10 commandes `modbusST*` vers les sorties `ST*` (`STi := modbusSTi`) |
| 6 | `actionneurZonePosteTravail` | LD | Recopie directe des 4 commandes `modbusPI*` vers les sorties `PI*` (`PIi := modbusPIi`) |
| 7 | `capteurPresenceNavette` | LD | Recopie des 10 capteurs `PS*` vers `modbusPS*` (`1` si actif, `0` sinon) |
| 8 | `capteurPresenceNavetteAval` | LD | Recopie des 4 capteurs `CP*` vers `modbusCP*` (`1` si actif, `0` sinon) |
| 9 | `capteurPositionZoneIndexage` | LD | Recopie des 4 capteurs `CPI*` vers `modbusCPl*` (`1` si actif, `0` sinon) |
| 10 | `capteurAiguillageDroit` | LD | Recopie des 4 capteurs `D*D` vers `modbusD*D` (`1` si actif, `0` sinon) |
| 11 | `capteurAiguillageGauche` | LD | Recopie des 4 capteurs `D*G` vers `modbusD*G` (`1` si actif, `0` sinon) |

### Logique interne des sections `aiguillageAi` (`i ∈ {1, 2, 11, 12}`)

Les 4 sections d'aiguillage implémentent exactement la même logique Ladder à 4 réseaux :

```text
Réseau 1 — Rotation Droite & Auto-acquittement :
  |---[ modbusAiD ]---+---[ DiD ]---[ OPERATE: modbusAiD := 0; ]---|
  |                   |
  |                   +---[/DiD ]--------------------------( RiD )-|

Réseau 2 — Rotation Gauche & Auto-acquittement :
  |---[ modbusAiG ]---+---[ DiG ]---[ OPERATE: modbusAiG := 0; ]---|
  |                   |
  |                   +---[/DiG ]--------------------------( RiG )-|

Réseau 3 — Déverrouillage automatique pendant un mouvement :
  |---[ modbusAiD ]---+------------------------------------( Di  )-|
  |                   |
  |---[ modbusAiG ]---+

Réseau 4 — Verrouillage automatique au repos :
  |---[/modbusAiD ]---[/modbusAiG ]------------------------( Vi  )-|
```

#### Chronogramme d'une commande d'aiguillage vue de ROS 2

```mermaid
sequenceDiagram
    participant ROS2 as Nœud ROS 2 (Modbus Client)
    participant PLC as Automate M340 (Section aiguillageAi)
    participant HW as Aiguillage Pneumatique Ai

    Note over ROS2: Vérifier absence de navette<br/>et commande opposée == 0
    ROS2->>PLC: FC06 : modbusAiD = 1
    PLC->>HW: Vi = 0, Di = 1 (déverrouille), RiD = 1 (tourne à droite)
    loop Polling FC03
        ROS2->>PLC: Lecture modbusAiD & modbusDiD
        PLC-->>ROS2: modbusAiD = 1, modbusDiD = 0
    end
    HW-->>PLC: Fin de course DiD = 1
    PLC->>PLC: Auto-reset : modbusAiD := 0
    PLC->>HW: RiD = 0, Di = 0, Vi = 1 (verrouillage automatique)
    ROS2->>PLC: Lecture modbusAiD & modbusDiD
    PLC-->>ROS2: modbusAiD = 0, modbusDiD = 1
    Note over ROS2: Attendre ~150-300 ms (verrouillage Vi)<br/>puis ouvrir le stop amont ST
```

> **Note sur les variables internes non utilisées** : Deux variables `BOOL` non localisées (`Presence` et `FinSTop`) existent dans le dictionnaire Unity Pro mais ne sont appelées par aucune des 11 sections actives. Elles peuvent être ignorées par ROS 2.

---

## 4. Cartographie Complète des Registres Modbus TCP (`%MW101` – `%MW173`)

> **Convention d'adressage Modbus** :
> - **Adresse `0-based`** (utilisée par `pymodbus`, `libmodbus`, `modbus_tk`, etc.) = numéro exact du `%MW` (ex. `%MW101` → adresse `101`).
> - **Adresse Modicon `4xxxx` (1-based)** = `40001 + numéro_%MW` (ex. `%MW101` → `40102`).
> - **Accès ROS 2** : **`R/W`** = piloté en écriture par ROS 2 (et lisible pour suivi), **`R`** = écrit en permanence par l'automate (lecture seule pour ROS 2).

### 4.1. Commandes Aiguillages (`%MW101` – `%MW108`) — `R/W` (Auto-reset)

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Action si écriture `1` | Fin de mouvement (auto-reset à `0`) |
| :---: | :---: | :--- | :---: | :--- | :--- |
| **101** (`%MW101`) | `40102` | `modbusA1D` | **R/W** | Oriente **A1 à droite** (voie travail `SR2` → P3/P4) | Quand `D1D = 1` (`%MW160`) → `V1` verrouillé |
| **102** (`%MW102`) | `40103` | `modbusA1G` | **R/W** | Oriente **A1 à gauche** (voie circulation `S5` / bypass) | Quand `D1G = 1` (`%MW170`) → `V1` verrouillé |
| **103** (`%MW103`) | `40104` | `modbusA2D` | **R/W** | Oriente **A2 à droite** (convergence depuis `SR2` / `PS5`) | Quand `D2D = 1` (`%MW161`) → `V2` verrouillé |
| **104** (`%MW104`) | `40105` | `modbusA2G` | **R/W** | Oriente **A2 à gauche** (convergence depuis `S5` / `PS4`) | Quand `D2G = 1` (`%MW171`) → `V2` verrouillé |
| **105** (`%MW105`) | `40106` | `modbusA11D` | **R/W** | Oriente **A11 à droite** (voie travail `SR1` → P2/P1) | Quand `D11D = 1` (`%MW162`) → `V11` verrouillé |
| **106** (`%MW106`) | `40107` | `modbusA11G` | **R/W** | Oriente **A11 à gauche** (voie circulation `S3` / bypass) | Quand `D11G = 1` (`%MW172`) → `V11` verrouillé |
| **107** (`%MW107`) | `40108` | `modbusA12D` | **R/W** | Oriente **A12 à droite** (convergence depuis `SR1` / `PS24`) | Quand `D12D = 1` (`%MW163`) → `V12` verrouillé |
| **108** (`%MW108`) | `40109` | `modbusA12G` | **R/W** | Oriente **A12 à gauche** (convergence depuis `S3` / `PS23`) | Quand `D12G = 1` (`%MW173`) → `V12` verrouillé |

*(Note : `%MW109` n'est pas utilisé.)*

### 4.2. Commandes Stops Navettes (`%MW110` – `%MW119`) — `R/W` (**Logique inversée**)

> **ATTENTION (Sécurité positive)** :
> - **`0`** = **STOP ACTIF** (la navette s'arrête sur le capteur `PSi` correspondant — état par défaut au démarrage).
> - **`1`** = **PASSAGE LIBRE / OUVRIR STOP** (la navette redémarre et franchit le point `PSi`).

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Sortie PLC | Localisation physique |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **110** (`%MW110`) | `40111` | `modbusST1` | **R/W** | `ST1` (`%Q0.4.8`) | Rail `S4`, amont aiguillage `A1` (capteur `PS1`) |
| **111** (`%MW111`) | `40112` | `modbusST2` | **R/W** | `ST2` (`%Q0.4.9`) | Rail `SR2`, **Poste P3** — Robot 2 Stäubli (`PS2`, `PI1`) |
| **112** (`%MW112`) | `40113` | `modbusST3` | **R/W** | `ST3` (`%Q0.4.10`) | Rail `SR2`, **Poste P4** — Robot 2 Stäubli (`PS3`, `PI2`) |
| **113** (`%MW113`) | `40114` | `modbusST4` | **R/W** | `ST4` (`%Q0.4.12`) | Rail `S5` (bypass), amont aiguillage `A2` (`PS4`) |
| **114** (`%MW114`) | `40115` | `modbusST5` | **R/W** | `ST5` (`%Q0.4.11`) | Rail `SR2` (sortie P4), amont aiguillage `A2` (`PS5`) |
| **115** (`%MW115`) | `40116` | `modbusST20` | **R/W** | `ST20` (`%Q0.3.8`) | Rail `S2`, amont aiguillage `A11` (`PS20`) |
| **116** (`%MW116`) | `40117` | `modbusST21` | **R/W** | `ST21` (`%Q0.3.9`) | Rail `SR1`, **Poste P2** — Robot 1 Kuka (`PS21`, `PI7`) |
| **117** (`%MW117`) | `40118` | `modbusST22` | **R/W** | `ST22` (`%Q0.3.10`) | Rail `SR1`, **Poste P1** — Robot 1 Kuka (`PS22`, `PI8`) |
| **118** (`%MW118`) | `40119` | `modbusST23` | **R/W** | `ST23` (`%Q0.3.12`) | Rail `S3` (bypass), amont aiguillage `A12` (`PS23`) |
| **119** (`%MW119`) | `40120` | `modbusST24` | **R/W** | `ST24` (`%Q0.3.11`) | Rail `SR1` (sortie P1), amont aiguillage `A12` (`PS24`) |

### 4.3. Capteurs de Présence Navette sur Zones de Stop (`%MW120` – `%MW129`) — `R`

Valeur : **`1`** = navette présente sur le capteur, **`0`** = aucune navette.

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Entrée PLC | Localisation physique |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **120** (`%MW120`) | `40121` | `modbusPS1` | **R** | `PS1` (`%I0.1.13`) | Rail `S4`, amont aiguillage `A1` (stop `ST1`) |
| **121** (`%MW121`) | `40122` | `modbusPS2` | **R** | `PS2` (`%I0.2.1`) | Rail `SR2`, **Poste P3** — Robot 2 Stäubli (stop `ST2`) |
| **122** (`%MW122`) | `40123` | `modbusPS3` | **R** | `PS3` (`%I0.2.2`) | Rail `SR2`, **Poste P4** — Robot 2 Stäubli (stop `ST3`) |
| **123** (`%MW123`) | `40124` | `modbusPS4` | **R** | `PS4` (`%I0.2.4`) | Rail `S5` (bypass), amont aiguillage `A2` (stop `ST4`) |
| **124** (`%MW124`) | `40125` | `modbusPS5` | **R** | `PS5` (`%I0.2.3`) | Rail `SR2` (sortie P4), amont aiguillage `A2` (stop `ST5`) |
| **125** (`%MW125`) | `40126` | `modbusPS20` | **R** | `PS20` (`%I0.1.7`) | Rail `S2`, amont aiguillage `A11` (stop `ST20`) |
| **126** (`%MW126`) | `40127` | `modbusPS21` | **R** | `PS21` (`%I0.1.1`) | Rail `SR1`, **Poste P2** — Robot 1 Kuka (stop `ST21`) |
| **127** (`%MW127`) | `40128` | `modbusPS22` | **R** | `PS22` (`%I0.1.2`) | Rail `SR1`, **Poste P1** — Robot 1 Kuka (stop `ST22`) |
| **128** (`%MW128`) | `40129` | `modbusPS23` | **R** | `PS23` (`%I0.1.4`) | Rail `S3` (bypass), amont aiguillage `A12` (stop `ST23`) |
| **129** (`%MW129`) | `40130` | `modbusPS24` | **R** | `PS24` (`%I0.1.3`) | Rail `SR1` (sortie P1), amont aiguillage `A12` (stop `ST24`) |

### 4.4. Capteurs d'État d'Indexage devant les Postes (`%MW130` – `%MW133`) — `R`

Valeur : **`1`** = navette indexée (ergot engagé), **`0`** = navette non indexée.

> **Attention orthographe Unity Pro** : Les 4 symboles dans le projet Unity Pro s'écrivent avec un **`l` minuscule** (`modbusCPl1`, `modbusCPl2`, `modbusCPl7`, `modbusCPl8`) et non un `I` majuscule.

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Entrée PLC | Localisation physique |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **130** (`%MW130`) | `40131` | `modbusCPl1` | **R** | `CPI1` (`%I0.1.8`) | **Poste P3** — Robot 2 Stäubli (actionneur `PI1`) |
| **131** (`%MW131`) | `40132` | `modbusCPl2` | **R** | `CPI2` (`%I0.1.9`) | **Poste P4** — Robot 2 Stäubli (actionneur `PI2`) |
| **132** (`%MW132`) | `40133` | `modbusCPl7` | **R** | `CPI7` (`%I0.2.8`) | **Poste P2** — Robot 1 Kuka (actionneur `PI7`) |
| **133** (`%MW133`) | `40134` | `modbusCPl8` | **R** | `CPI8` (`%I0.2.9`) | **Poste P1** — Robot 1 Kuka (actionneur `PI8`) |

*(Note : `%MW134` à `%MW139` ne sont pas utilisés.)*

### 4.5. Capteurs de Présence Aval d'Aiguillages (`%MW140` – `%MW143`) — `R`

Valeur : **`1`** = navette détectée en sortie d'aiguillage, **`0`** = aucune navette.

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Entrée PLC | Localisation physique |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **140** (`%MW140`) | `40141` | `modbusCP1` | **R** | `CP1` (`%I0.2.7`) | Aval aiguillage `A1`, entrée voie travail `SR2` (vers P3/P4) |
| **141** (`%MW141`) | `40142` | `modbusCP2` | **R** | `CP2` (`%I0.2.12`) | Aval aiguillage `A1`, entrée voie circulation `S5` (bypass) |
| **142** (`%MW142`) | `40143` | `modbusCP9` | **R** | `CP9` (`%I0.1.0`) | Aval aiguillage `A11`, entrée voie travail `SR1` (vers P2/P1) |
| **143** (`%MW143`) | `40144` | `modbusCP10` | **R** | `CP10` (`%I0.1.12`) | Aval aiguillage `A11`, entrée voie circulation `S3` (bypass) |

*(Note : `%MW144` à `%MW149` ne sont pas utilisés.)*

### 4.6. Commandes d'Indexage devant les Postes (`%MW150` – `%MW153`) — `R/W`

Valeur : **`1`** = indexer / bloquer physiquement la navette par ergot, **`0`** = désindexer (obligatoire avant de libérer le stop `STi`).

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Sortie PLC | Localisation physique |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **150** (`%MW150`) | `40151` | `modbusPI1` | **R/W** | `PI1` (`%Q0.3.13`) | **Poste P3** — Robot 2 Stäubli (vérifier `PS2=1`, retour `CPI1`) |
| **151** (`%MW151`) | `40152` | `modbusPI2` | **R/W** | `PI2` (`%Q0.3.14`) | **Poste P4** — Robot 2 Stäubli (vérifier `PS3=1`, retour `CPI2`) |
| **152** (`%MW152`) | `40153` | `modbusPI7` | **R/W** | `PI7` (`%Q0.4.13`) | **Poste P2** — Robot 1 Kuka (vérifier `PS21=1`, retour `CPI7`) |
| **153** (`%MW153`) | `40154` | `modbusPI8` | **R/W** | `PI8` (`%Q0.4.14`) | **Poste P1** — Robot 1 Kuka (vérifier `PS22=1`, retour `CPI8`) |

*(Note : `%MW154` à `%MW159` ne sont pas utilisés.)*

### 4.7. Capteurs Fin de Course Aiguillages — Position Droite (`%MW160` – `%MW163`) — `R`

Valeur : **`1`** = aiguillage en butée droite (voie travail `SR1`/`SR2`), **`0`** = non.

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Entrée PLC | Aiguillage & Voie |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **160** (`%MW160`) | `40161` | `modbusD1D` | **R** | `D1D` (`%I0.2.5`) | Aiguillage `A1` à droite (vers `SR2` / P3-P4) |
| **161** (`%MW161`) | `40162` | `modbusD2D` | **R** | `D2D` (`%I0.2.10`) | Aiguillage `A2` à droite (depuis `SR2` / `PS5`) |
| **162** (`%MW162`) | `40163` | `modbusD11D` | **R** | `D11D` (`%I0.1.5`) | Aiguillage `A11` à droite (vers `SR1` / P2-P1) |
| **163** (`%MW163`) | `40164` | `modbusD12D` | **R** | `D12D` (`%I0.1.10`) | Aiguillage `A12` à droite (depuis `SR1` / `PS24`) |

*(Note : `%MW164` à `%MW169` ne sont pas utilisés.)*

### 4.8. Capteurs Fin de Course Aiguillages — Position Gauche (`%MW170` – `%MW173`) — `R`

Valeur : **`1`** = aiguillage en butée gauche (voie circulation / bypass `S3`/`S5`), **`0`** = non.

| Adresse Modbus (0-based) | Modicon `4xxxx` | Variable Unity Pro | Accès ROS 2 | Entrée PLC | Aiguillage & Voie |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **170** (`%MW170`) | `40171` | `modbusD1G` | **R** | `D1G` (`%I0.2.6`) | Aiguillage `A1` à gauche (vers `S5` / bypass) |
| **171** (`%MW171`) | `40172` | `modbusD2G` | **R** | `D2G` (`%I0.2.11`) | Aiguillage `A2` à gauche (depuis `S5` / `PS4`) |
| **172** (`%MW172`) | `40173` | `modbusD11G` | **R** | `D11G` (`%I0.1.6`) | Aiguillage `A11` à gauche (vers `S3` / bypass) |
| **173** (`%MW173`) | `40174` | `modbusD12G` | **R** | `D12G` (`%I0.1.11`) | Aiguillage `A12` à gauche (depuis `S3` / `PS23`) |

---

## 5. Règles de Sécurité & Points de Vigilance pour ROS 2

L'automate exécute une logique volontairement minimaliste ; la **sécurité de circulation et l'ordonnancement** reposent donc sur le contrôleur **ROS 2** :

1. **Interdiction de commander Droite et Gauche simultanément** :
   - Les sections `aiguillageA1/A2/A11/A12` ne possèdent **pas d'interverrouillage logiciel mutuel** entre `modbusAiD` et `modbusAiG`.
   - ROS 2 doit **toujours** vérifier que la commande opposée vaut `0` avant d'écrire `1` (et n'envoyer qu'une seule commande à la fois par aiguillage).
2. **Interdiction de pivoter un aiguillage pendant le passage d'une navette** :
   - Aucune sécurité anti-déraillement n'est codée dans le PLC sur `PS*`/`CP*`.
   - ROS 2 doit arrêter la navette en amont (`ST* = 0`), commander la rotation, attendre la confirmation complète (`modbusAiD == 0` ET `modbusAiG == 0` ET `modbusDiD == 1` ou `modbusDiG == 1`), puis attendre un court délai mécanique (**150 à 300 ms**) pour le verrouillage effectif du vérin `Vi` avant de passer le stop amont à `1`.
   - Avant de basculer à nouveau l'aiguillage après passage, attendre la détection et la libération du capteur aval (`CP*` pour `A1`/`A11`, ou le capteur suivant sur la section aval pour `A2`/`A12`).
3. **Logique inversée des stops `STi`** :
   - `modbusSTi = 0` → **Arrêt (STOP)**.
   - `modbusSTi = 1` → **Passage libre (Ouvrir)**.
   - Pour stopper une navette à un poste, remettre `modbusSTi = 0` **avant** son arrivée sur `PSi`.
4. **Séquence obligatoire d'indexage (`PIi`)** :
   - **Indexer** uniquement lorsqu'une navette est arrêtée sur le poste (`modbusPS* == 1` et `modbusST* == 0`), puis attendre `modbusCPl* == 1` avant toute manipulation robot.
   - **Désindexer** (`modbusPI* = 0`) et vérifier `modbusCPl* == 0` **avant** d'ouvrir le stop (`modbusST* = 1`) pour faire repartir la navette.
5. **Représentation des `BOOL` dans les registres `%MW` (16 bits)** :
   - En Modbus TCP, écrire **strictement `0` ou `1`** (jamais une autre valeur non nulle sur l'octet de poids fort) avec `FC06` ou `FC16`.
   - En lecture (`FC03`), interpréter chaque registre avec `bool(reg & 0x01)`.
6. **Optimisation du polling Modbus TCP** :
   - La fenêtre complète `%MW101` → `%MW173` ne fait que **73 registres** (bien en dessous de la limite Modbus de 125 registres par trame `FC03`).
   - Il est fortement recommandé de faire **une seule lecture `FC03(address=101, count=73)`** par cycle (ex. à 20–50 Hz) plutôt que 48 requêtes unitaires, ce qui réduit drastiquement la latence et la charge TCP sur le `BMX P34 2020`.
7. **Suivi des navettes** :
   - Les navettes ne possèdent pas d'identifiant lisible sur les capteurs `PS`/`CP` : le suivi de position/identité de chaque navette doit être maintenu côté ROS 2 (machine à états / réseau de Petri).

---

## 6. Table Complète des Entrées / Sorties Matérielles (`%I` / `%Q`)

### 6.1. Entrées TOR — Slot 1 (`BMX DDI 1602`, `%I0.1.0` – `%I0.1.13`)

| Adresse | Symbole | Type | Registre Modbus lié | Description |
| :---: | :--- | :---: | :---: | :--- |
| `%I0.1.0` | `CP9` | `EBOOL` | `%MW142` (`modbusCP9`) | Présence aval `A11`, entrée `SR1` (vers P2/P1) |
| `%I0.1.1` | `PS21` | `EBOOL` | `%MW126` (`modbusPS21`) | Présence navette au Poste P2 (`SR1`, Kuka) |
| `%I0.1.2` | `PS22` | `EBOOL` | `%MW127` (`modbusPS22`) | Présence navette au Poste P1 (`SR1`, Kuka) |
| `%I0.1.3` | `PS24` | `EBOOL` | `%MW129` (`modbusPS24`) | Présence navette amont `A12` (sortie `SR1`, après P1) |
| `%I0.1.4` | `PS23` | `EBOOL` | `%MW128` (`modbusPS23`) | Présence navette amont `A12` (voie bypass `S3`) |
| `%I0.1.5` | `D11D` | `EBOOL` | `%MW162` (`modbusD11D`) | Fin de course `A11` à droite (voie travail `SR1`) |
| `%I0.1.6` | `D11G` | `EBOOL` | `%MW172` (`modbusD11G`) | Fin de course `A11` à gauche (voie bypass `S3`) |
| `%I0.1.7` | `PS20` | `EBOOL` | `%MW125` (`modbusPS20`) | Présence navette amont `A11` (`S2`) |
| `%I0.1.8` | `CPI1` | `EBOOL` | `%MW130` (`modbusCPl1`) | État d'indexage Poste P3 (`SR2`, Stäubli) |
| `%I0.1.9` | `CPI2` | `EBOOL` | `%MW131` (`modbusCPl2`) | État d'indexage Poste P4 (`SR2`, Stäubli) |
| `%I0.1.10` | `D12D` | `EBOOL` | `%MW163` (`modbusD12D`) | Fin de course `A12` à droite (depuis `SR1`) |
| `%I0.1.11` | `D12G` | `EBOOL` | `%MW173` (`modbusD12G`) | Fin de course `A12` à gauche (depuis `S3`) |
| `%I0.1.12` | `CP10` | `EBOOL` | `%MW143` (`modbusCP10`) | Présence aval `A11`, entrée bypass `S3` |
| `%I0.1.13` | `PS1` | `EBOOL` | `%MW120` (`modbusPS1`) | Présence navette amont `A1` (`S4`) |

### 6.2. Entrées TOR — Slot 2 (`BMX DDI 1602`, `%I0.2.1` – `%I0.2.12`)

| Adresse | Symbole | Type | Registre Modbus lié | Description |
| :---: | :--- | :---: | :---: | :--- |
| `%I0.2.1` | `PS2` | `EBOOL` | `%MW121` (`modbusPS2`) | Présence navette au Poste P3 (`SR2`, Stäubli) |
| `%I0.2.2` | `PS3` | `EBOOL` | `%MW122` (`modbusPS3`) | Présence navette au Poste P4 (`SR2`, Stäubli) |
| `%I0.2.3` | `PS5` | `EBOOL` | `%MW124` (`modbusPS5`) | Présence navette amont `A2` (sortie `SR2`, après P4) |
| `%I0.2.4` | `PS4` | `EBOOL` | `%MW123` (`modbusPS4`) | Présence navette amont `A2` (voie bypass `S5`) |
| `%I0.2.5` | `D1D` | `EBOOL` | `%MW160` (`modbusD1D`) | Fin de course `A1` à droite (voie travail `SR2`) |
| `%I0.2.6` | `D1G` | `EBOOL` | `%MW170` (`modbusD1G`) | Fin de course `A1` à gauche (voie bypass `S5`) |
| `%I0.2.7` | `CP1` | `EBOOL` | `%MW140` (`modbusCP1`) | Présence aval `A1`, entrée `SR2` (vers P3/P4) |
| `%I0.2.8` | `CPI7` | `EBOOL` | `%MW132` (`modbusCPl7`) | État d'indexage Poste P2 (`SR1`, Kuka) |
| `%I0.2.9` | `CPI8` | `EBOOL` | `%MW133` (`modbusCPl8`) | État d'indexage Poste P1 (`SR1`, Kuka) |
| `%I0.2.10` | `D2D` | `EBOOL` | `%MW161` (`modbusD2D`) | Fin de course `A2` à droite (depuis `SR2`) |
| `%I0.2.11` | `D2G` | `EBOOL` | `%MW171` (`modbusD2G`) | Fin de course `A2` à gauche (depuis `S5`) |
| `%I0.2.12` | `CP2` | `EBOOL` | `%MW141` (`modbusCP2`) | Présence aval `A1`, entrée bypass `S5` |

### 6.3. Sorties TOR — Slot 3 (`BMX DRA 1605`, `%Q0.3.0` – `%Q0.3.14`)

| Adresse | Symbole | Type | Piloté par | Description |
| :---: | :--- | :---: | :--- | :--- |
| `%Q0.3.0` | `R11D` | `EBOOL` | `aiguillageA11` (`%MW105`) | Rotation droite aiguillage `A11` |
| `%Q0.3.1` | `R11G` | `EBOOL` | `aiguillageA11` (`%MW106`) | Rotation gauche aiguillage `A11` |
| `%Q0.3.2` | `V11` | `EBOOL` | `aiguillageA11` (auto) | Verrouillage aiguillage `A11` |
| `%Q0.3.3` | `D11` | `EBOOL` | `aiguillageA11` (auto) | Déverrouillage aiguillage `A11` |
| `%Q0.3.4` | `R12D` | `EBOOL` | `aiguillageA12` (`%MW107`) | Rotation droite aiguillage `A12` |
| `%Q0.3.5` | `R12G` | `EBOOL` | `aiguillageA12` (`%MW108`) | Rotation gauche aiguillage `A12` |
| `%Q0.3.6` | `V12` | `EBOOL` | `aiguillageA12` (auto) | Verrouillage aiguillage `A12` |
| `%Q0.3.7` | `D12` | `EBOOL` | `aiguillageA12` (auto) | Déverrouillage aiguillage `A12` |
| `%Q0.3.8` | `ST20` | `EBOOL` | `%MW115` (`modbusST20`) | Stop navette sur `PS20` (`S2`, amont `A11`) |
| `%Q0.3.9` | `ST21` | `EBOOL` | `%MW116` (`modbusST21`) | Stop navette sur `PS21` (Poste P2, Kuka) |
| `%Q0.3.10` | `ST22` | `EBOOL` | `%MW117` (`modbusST22`) | Stop navette sur `PS22` (Poste P1, Kuka) |
| `%Q0.3.11` | `ST24` | `EBOOL` | `%MW119` (`modbusST24`) | Stop navette sur `PS24` (amont `A12`, sortie P1) |
| `%Q0.3.12` | `ST23` | `EBOOL` | `%MW118` (`modbusST23`) | Stop navette sur `PS23` (amont `A12`, bypass `S3`) |
| `%Q0.3.13` | `PI1` | `EBOOL` | `%MW150` (`modbusPI1`) | Actionneur d'indexage Poste P3 (Stäubli) |
| `%Q0.3.14` | `PI2` | `EBOOL` | `%MW151` (`modbusPI2`) | Actionneur d'indexage Poste P4 (Stäubli) |

### 6.4. Sorties TOR — Slot 4 (`BMX DRA 1605`, `%Q0.4.0` – `%Q0.4.14`)

| Adresse | Symbole | Type | Piloté par | Description |
| :---: | :--- | :---: | :--- | :--- |
| `%Q0.4.0` | `R1D` | `EBOOL` | `aiguillageA1` (`%MW101`) | Rotation droite aiguillage `A1` |
| `%Q0.4.1` | `R1G` | `EBOOL` | `aiguillageA1` (`%MW102`) | Rotation gauche aiguillage `A1` |
| `%Q0.4.2` | `V1` | `EBOOL` | `aiguillageA1` (auto) | Verrouillage aiguillage `A1` |
| `%Q0.4.3` | `D1` | `EBOOL` | `aiguillageA1` (auto) | Déverrouillage aiguillage `A1` |
| `%Q0.4.4` | `R2D` | `EBOOL` | `aiguillageA2` (`%MW103`) | Rotation droite aiguillage `A2` |
| `%Q0.4.5` | `R2G` | `EBOOL` | `aiguillageA2` (`%MW104`) | Rotation gauche aiguillage `A2` |
| `%Q0.4.6` | `V2` | `EBOOL` | `aiguillageA2` (auto) | Verrouillage aiguillage `A2` |
| `%Q0.4.7` | `D2` | `EBOOL` | `aiguillageA2` (auto) | Déverrouillage aiguillage `A2` |
| `%Q0.4.8` | `ST1` | `EBOOL` | `%MW110` (`modbusST1`) | Stop navette sur `PS1` (`S4`, amont `A1`) |
| `%Q0.4.9` | `ST2` | `EBOOL` | `%MW111` (`modbusST2`) | Stop navette sur `PS2` (Poste P3, Stäubli) |
| `%Q0.4.10` | `ST3` | `EBOOL` | `%MW112` (`modbusST3`) | Stop navette sur `PS3` (Poste P4, Stäubli) |
| `%Q0.4.11` | `ST5` | `EBOOL` | `%MW114` (`modbusST5`) | Stop navette sur `PS5` (amont `A2`, sortie P4) |
| `%Q0.4.12` | `ST4` | `EBOOL` | `%MW113` (`modbusST4`) | Stop navette sur `PS4` (amont `A2`, bypass `S5`) |
| `%Q0.4.13` | `PI7` | `EBOOL` | `%MW152` (`modbusPI7`) | Actionneur d'indexage Poste P2 (Kuka) |
| `%Q0.4.14` | `PI8` | `EBOOL` | `%MW153` (`modbusPI8`) | Actionneur d'indexage Poste P1 (Kuka) |

---

## 7. Guide d'Intégration ROS 2 (Modbus TCP)

### Architecture ROS 2 recommandée

Un nœud pont dédié (ex. `montrac_plc_bridge` en Python `rclpy` + `pymodbus`, ou C++ `rclcpp` + `libmodbus`) isole le protocole Modbus TCP du reste du graphe ROS 2 :

- **Boucle de polling unique (20–50 Hz)** : effectue un seul appel `FC03(address=101, count=73)` et publie l'état consolidé des capteurs sur un topic `/montrac/plc_state` (ou des topics dédiés `/montrac/sensors/ps`, `/montrac/sensors/cp`, `/montrac/sensors/cpi`, `/montrac/sensors/switches`).
- **Services / Topics de commande** :
  - `/montrac/set_stop` : `(stop_id ∈ {1..5, 20..24}, open: bool)` → écrit `1` (ouvrir) ou `0` (stop) sur `%MW110..%MW119`.
  - `/montrac/set_switch` : `(switch_id ∈ {1, 2, 11, 12}, direction ∈ {DROITE, GAUCHE})` → vérifie que la commande opposée vaut `0`, écrit `1` sur `%MW101..%MW108`, et surveille le retour (`cmd == 0` et `DiD/DiG == 1`).
  - `/montrac/set_index` : `(index_id ∈ {1, 2, 7, 8}, lock: bool)` → écrit `1`/`0` sur `%MW150..%MW153`.
- **Sécurité arrêt d'urgence / arrêt nœud** : à la fermeture du nœud (`destroy_node`), remettre tous les stops `ST*` (`%MW110..%MW119`) à **`0`** afin d'immobiliser les navettes en sécurité.

### Exemple minimal Python (`pymodbus >= 3.x`)

```python
from pymodbus.client import ModbusTcpClient

PLC_IP = "10.100.12.122"
PLC_PORT = 502
BASE_ADDR = 101
REG_COUNT = 73  # %MW101 .. %MW173

# Tables d'adresses exactes (0-based = numero %MW)
SWITCH_CMD = {
    1:  {"D": 101, "G": 102},
    2:  {"D": 103, "G": 104},
    11: {"D": 105, "G": 106},
    12: {"D": 107, "G": 108},
}
ST_ADDR  = {1: 110, 2: 111, 3: 112, 4: 113, 5: 114, 20: 115, 21: 116, 22: 117, 23: 118, 24: 119}
PS_ADDR  = {1: 120, 2: 121, 3: 122, 4: 123, 5: 124, 20: 125, 21: 126, 22: 127, 23: 128, 24: 129}
CPI_ADDR = {1: 130, 2: 131, 7: 132, 8: 133}
CP_ADDR  = {1: 140, 2: 141, 9: 142, 10: 143}
PI_ADDR  = {1: 150, 2: 151, 7: 152, 8: 153}
DD_ADDR  = {1: 160, 2: 161, 11: 162, 12: 163}
DG_ADDR  = {1: 170, 2: 171, 11: 172, 12: 173}


class MontracModbusClient:
    def __init__(self, ip: str = PLC_IP, port: int = PLC_PORT):
        self.client = ModbusTcpClient(ip, port=port)
        self.client.connect()

    def read_all(self) -> dict[int, bool]:
        """Lit %MW101..%MW173 en une seule trame FC03."""
        resp = self.client.read_holding_registers(address=BASE_ADDR, count=REG_COUNT)
        if resp.isError():
            raise RuntimeError(f"Erreur lecture Modbus : {resp}")
        return {BASE_ADDR + i: bool(val & 0x01) for i, val in enumerate(resp.registers)}

    def set_stop(self, st_id: int, allow_pass: bool) -> None:
        """allow_pass=False -> 0 (STOP actif), allow_pass=True -> 1 (passage libre)."""
        self.client.write_register(address=ST_ADDR[st_id], value=1 if allow_pass else 0)

    def set_index(self, pi_id: int, lock: bool) -> None:
        """lock=True -> 1 (indexer), lock=False -> 0 (desindexer)."""
        self.client.write_register(address=PI_ADDR[pi_id], value=1 if lock else 0)

    def command_switch(self, sw_id: int, direction: str) -> None:
        """direction in {'D', 'G'}. Verifie que la commande opposee est a 0 avant ecriture."""
        opp = "G" if direction == "D" else "D"
        state = self.read_all()
        if state[SWITCH_CMD[sw_id][opp]]:
            raise RuntimeError(f"Aiguillage A{sw_id} deja commande dans la direction opposee ({opp})")
        self.client.write_register(address=SWITCH_CMD[sw_id][direction], value=1)
```

---

## 8. Importer les Commentaires de Variables dans Unity Pro

Les fichiers `.stu` de Unity Pro sont des bases de données binaires propriétaires (ObjectStore/eXcelon) dont l'édition binaire directe risquerait de corrompre le projet.  
Pour injecter proprement les **106 commentaires** dans votre projet Unity Pro sans aucun risque, un fichier natif d'échange de variables Unity Pro (`.xsy`, DTD 41) a été généré et vérifié à 100 % par rapport à votre `.stu` :

- Fichier généré : [`automate_droit_staubli_variables_commentees.xsy`](./automate_droit_staubli_variables_commentees.xsy)

### Procédure d'importation dans Unity Pro (`V12.0`)

1. Ouvrir `automate_droit_staubli.stu` dans **Unity Pro**.
2. Dans le **Navigateur de projet** (à gauche), faire un clic droit sur **Variables et instances FB** → **Importer...**.
3. Sélectionner le fichier `automate_droit_staubli_variables_commentees.xsy`.
4. Dans la boîte de dialogue d'importation (conflit sur variables existantes), choisir **Remplacer tout** (*Replace All*) : les noms, types (`BOOL`/`EBOOL`) et adresses (`%MW`/`%I`/`%Q`) étant strictement identiques à l'existant, Unity Pro mettra simplement à jour le champ **Commentaire** de l'ensemble des 106 variables sans modifier aucune section Ladder.
5. Vérifier dans l'éditeur de données (**Variables élémentaires**), puis **Régénérer tout le projet** et **Enregistrer**.
