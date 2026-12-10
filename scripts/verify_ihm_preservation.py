"""Vérification locale sans extraction ; originaux IHM et Unity Pro conservés."""
import hashlib
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'preservation/ihm_integration'
manifest = json.loads((BASE / 'sha256.json').read_text())
allowed = {'automate_plc.py', 'montrac_logique.py', 'ihm_montrac.py'}
with tarfile.open(BASE / 'originals.tar.gz', 'r:gz') as archive:
    for name, digest in manifest.items():
        assert hashlib.sha256(archive.extractfile(name).read()).hexdigest() == digest, name
        assert (ROOT / name).is_file(), name
        if name not in allowed:
            assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
print(f'{len(manifest)} originaux archivés vérifiés ; Unity Pro inchangé ; 3 Python adaptés autorisés.')
