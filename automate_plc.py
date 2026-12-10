import json
import threading
import time
from pymodbus.client import ModbusTcpClient

# ================= Configuration =================
PLC_IP = "10.100.12.122"
PLC_PORT = 502

# Actionneurs aiguillages : envoi d'impulsion (1)
AIGUILLAGES = [
    ("A1 Droite", 101),
    ("A1 Gauche", 102),
    ("A2 Droite", 103),
    ("A2 Gauche", 104),
    ("A11 Droite", 105),
    ("A11 Gauche", 106),
    ("A12 Droite", 107),
    ("A12 Gauche", 108),
]

# Actionneurs taquets ST : bascule 0 (Arrêt) / 1 (Passage)
STOPS = [
    ("ST1", 110), ("ST2", 111), ("ST3", 112), ("ST4", 113), ("ST5", 114),
    ("ST20", 115), ("ST21", 116), ("ST22", 117), ("ST23", 118), ("ST24", 119),
]

# Actionneurs PI : bascule 0 / 1
ACTIONNEURS_PI = [
    ("PI1", 150), ("PI2", 151), ("PI7", 152), ("PI8", 153),
]

# Capteurs : lecture seule
CAPTEURS_PS = [
    ("PS1", 120), ("PS2", 121), ("PS3", 122), ("PS4", 123), ("PS5", 124),
    ("PS20", 125), ("PS21", 126), ("PS22", 127), ("PS23", 128), ("PS24", 129),
]

CAPTEURS_CPI = [
    ("CPI1", 130), ("CPI2", 131), ("CPI7", 132), ("CPI8", 133),
]

CAPTEURS_CP = [
    ("CP1", 140), ("CP2", 141), ("CP9", 142), ("CP10", 143),
]

# Capteurs position aiguillages (Droite : %MW160..163, Gauche : %MW170..173)
CAPTEURS_DID = [
    ("D1D", 160), ("D2D", 161), ("D11D", 162), ("D12D", 163),
]

CAPTEURS_DIG = [
    ("D1G", 170), ("D2G", 171), ("D11G", 172), ("D12G", 173),
]


class AutomateConvoyeur:
    def __init__(self, ip=PLC_IP, port=PLC_PORT):
        raise RuntimeError("Couche Modbus historique désactivée ; utiliser automate_ros2.py")
        self.ip = ip
        self.port = port
        self.client = None
        self.connected = False
        self.running = False
        self.lock = threading.Lock()
        self._thread = None

        # Tables de correspondance Nom <-> Adresse
        self.aiguillages_map = dict(AIGUILLAGES)
        self.actionneurs_map = dict(STOPS + ACTIONNEURS_PI)

        # Mémoire interne des états
        self.etats_capteurs = {
            nom: 0 for nom, _ in (CAPTEURS_PS + CAPTEURS_CPI + CAPTEURS_CP + CAPTEURS_DID + CAPTEURS_DIG)
        }
        self.etats_actionneurs = {
            nom: 0 for nom, _ in (STOPS + ACTIONNEURS_PI)
        }

    def connect(self, ip=None, port=None) -> bool:
        """Établit la connexion Modbus TCP et démarre la lecture cyclique."""
        if ip:
            self.ip = ip
        if port:
            self.port = int(port)

        self.client = ModbusTcpClient(self.ip, port=self.port)
        if self.client.connect():
            self.connected = True
            if not self.running:
                self.running = True
                self._thread = threading.Thread(target=self._polling_loop, daemon=True)
                self._thread.start()
            return True
        else:
            self.client.close()
            self.connected = False
            return False

    def disconnect(self):
        """Arrête la lecture cyclique et ferme la connexion Modbus."""
        self.running = False
        self.connected = False
        if self.client:
            self.client.close()
            self.client = None

    def getCapteur(self) -> str:
        """Renvoie les valeurs actuelles des capteurs (et état des actionneurs) au format JSON."""
        with self.lock:
            donnees = {
                "connected": self.connected,
                "capteurs": dict(self.etats_capteurs),
                "actionneurs": dict(self.etats_actionneurs),
            }
        return json.dumps(donnees, indent=2)

    def setActionneur(self, actionneur: str | int, valeur: int) -> bool:
        """
        Commande un taquet ST (ST1..ST24) ou un actionneur PI (PI1..PI8) à 0 ou 1.
        Accepte le nom (ex: 'ST1', 'PI2') ou l'adresse Modbus (ex: 110).
        """
        if not self.connected or not self.client:
            raise ConnectionError("Automate non connecté")

        if isinstance(actionneur, int):
            addr = actionneur
            nom = next((k for k, v in self.actionneurs_map.items() if v == addr), None)
        else:
            nom = actionneur.strip()
            addr = self.actionneurs_map.get(nom)

        if addr is None:
            raise ValueError(f"Actionneur inconnu (ST ou PI attendu) : {actionneur}")

        val_ecriture = 1 if int(valeur) != 0 else 0

        with self.lock:
            rep = self.client.write_register(address=addr, value=val_ecriture)
            if not rep.isError():
                if nom in self.etats_actionneurs:
                    self.etats_actionneurs[nom] = val_ecriture
                return True
            return False

    def setAiguillage(self, aiguillage: str | int) -> bool:
        """
        Envoie une impulsion (1) sur un aiguillage.
        Accepte le nom (ex: 'A1 Droite', 'A12 Gauche') ou l'adresse Modbus (ex: 101).
        """
        if not self.connected or not self.client:
            raise ConnectionError("Automate non connecté")

        if isinstance(aiguillage, int):
            addr = aiguillage if aiguillage in self.aiguillages_map.values() else None
        else:
            addr = self.aiguillages_map.get(aiguillage.strip())

        if addr is None:
            raise ValueError(f"Aiguillage inconnu : {aiguillage}")

        with self.lock:
            rep = self.client.write_register(address=addr, value=1)
            return not rep.isError()

    def _polling_loop(self):
        """Boucle de lecture permanente toutes les 200 ms."""
        while self.running:
            if self.connected and self.client:
                with self.lock:
                    try:
                        # Lecture ST1..ST24 (%MW110 à %MW119)
                        res_st = self.client.read_holding_registers(address=110, count=10)
                        if not res_st.isError():
                            for i, (nom, _) in enumerate(STOPS):
                                self.etats_actionneurs[nom] = res_st.registers[i]

                        # Lecture PI1..PI8 (%MW150 à %MW153)
                        res_pi = self.client.read_holding_registers(address=150, count=4)
                        if not res_pi.isError():
                            for i, (nom, _) in enumerate(ACTIONNEURS_PI):
                                self.etats_actionneurs[nom] = res_pi.registers[i]

                        # Lecture PS1..PS24 (%MW120 à %MW129)
                        res_ps = self.client.read_holding_registers(address=120, count=10)
                        if not res_ps.isError():
                            for i, (nom, _) in enumerate(CAPTEURS_PS):
                                self.etats_capteurs[nom] = res_ps.registers[i]

                        # Lecture CPI1..CPI8 (%MW130 à %MW133)
                        res_cpi = self.client.read_holding_registers(address=130, count=4)
                        if not res_cpi.isError():
                            for i, (nom, _) in enumerate(CAPTEURS_CPI):
                                self.etats_capteurs[nom] = res_cpi.registers[i]

                        # Lecture CP1..CP10 (%MW140 à %MW143)
                        res_cp = self.client.read_holding_registers(address=140, count=4)
                        if not res_cp.isError():
                            for i, (nom, _) in enumerate(CAPTEURS_CP):
                                self.etats_capteurs[nom] = res_cp.registers[i]

                        # Lecture DiD (%MW160 à %MW163)
                        res_did = self.client.read_holding_registers(address=160, count=4)
                        if not res_did.isError():
                            for i, (nom, _) in enumerate(CAPTEURS_DID):
                                self.etats_capteurs[nom] = res_did.registers[i]

                        # Lecture DiG (%MW170 à %MW173)
                        res_dig = self.client.read_holding_registers(address=170, count=4)
                        if not res_dig.isError():
                            for i, (nom, _) in enumerate(CAPTEURS_DIG):
                                self.etats_capteurs[nom] = res_dig.registers[i]

                    except Exception:
                        pass
            time.sleep(0.2)
