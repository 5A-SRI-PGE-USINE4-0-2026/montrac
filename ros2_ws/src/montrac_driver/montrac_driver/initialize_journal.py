"""Initialisation séparée, explicite, sans réseau et sans réinitialisation."""
import argparse
from pathlib import Path

from montrac_modbus.endpoint import local_endpoint
from montrac_modbus.journal import CommandJournal
from montrac_modbus.register_map import DEVICE_ID


def main(argv=None):
    parser = argparse.ArgumentParser(description="Créer un nouveau journal ROS, sans connecter le PLC")
    parser.add_argument("--journal", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=15020)
    args = parser.parse_args(argv)
    local_endpoint(args.host, args.port)
    path = Path(args.journal)
    if not path.is_absolute():
        parser.error("Chemin absolu requis")
    if path.exists():
        parser.error("Journal déjà existant : aucune modification effectuée")
    with CommandJournal(path, f"{args.host}:{args.port}/{DEVICE_ID}", initialize=True):
        pass
    print(f"Journal créé explicitement : {path}")


if __name__ == "__main__":
    main()
