"""Paramètres immuables du démonstrateur, sans ouverture réseau."""
from dataclasses import dataclass
import math
from pathlib import Path

from montrac_modbus.endpoint import local_endpoint
from montrac_modbus.register_map import DEVICE_ID


@dataclass(frozen=True)
class Settings:
    ip_address: str = "127.0.0.1"
    port: int = 15020
    device_id: int = 1
    mode: str = "mock"
    publication_hz: float = 10.0
    communication_timeout: float = 0.5
    command_timeout: float = 3.0
    ack_timeout: float = 2.0
    stale_timeout: float = 1.0
    reconnect_delay: float = 0.5
    journal_path: str = ""

    def __post_init__(self):
        local_endpoint(self.ip_address, self.port)
        if self.mode != "mock" or self.device_id != DEVICE_ID:
            raise ValueError("Démonstrateur fictif uniquement, device_id=1 requis")
        for name in ("publication_hz", "communication_timeout", "command_timeout", "ack_timeout",
                     "stale_timeout", "reconnect_delay"):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} doit être fini et strictement positif")
        if self.publication_hz > 50 or self.communication_timeout > 2 or self.command_timeout > 60:
            raise ValueError("Bornes D1 : fréquence <= 50 Hz, TCP <= 2 s, commande <= 60 s")
        if self.ack_timeout > 10 or self.stale_timeout > 10 or self.reconnect_delay > 5:
            raise ValueError("Bornes D1 : ACK/péremption <= 10 s, reconnexion <= 5 s")
        if not self.journal_path or not Path(self.journal_path).is_absolute():
            raise ValueError("journal_path doit être un chemin absolu explicitement fourni")
