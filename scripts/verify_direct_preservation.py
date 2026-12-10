"""Vérifie sans extraction l'archive et l'intégrité des sources historiques."""
import hashlib
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'preservation/direct_transition'
manifest=json.loads((BASE/'sha256.json').read_text())
# Préparation du dépôt commun : exclusions Git et dépendance PyYAML explicites.
allowed={'.gitignore','requirements.txt','AGENTS.md','README.md','docs/AI_STATE.md','docs/ROS2_INTERFACES.md',
         'docs/SOFTWARE_ARCHITECTURE.md','docs/VALIDATION_PLAN.md',
         'docs/MODBUS_PROTOCOL.md','docs/PLC_INTERFACE_CONTRACT.md',
         'ros2_ws/src/montrac_driver/setup.py','ros2_ws/src/montrac_driver/package.xml'}
changed=[]
removed=[]
with tarfile.open(BASE/'before.tar.gz','r:gz') as archive:
    for name,digest in manifest.items():
        with archive.extractfile(name) as stream:
            assert hashlib.sha256(stream.read()).hexdigest()==digest, f'Archive altérée : {name}'
        current=ROOT/name
        # Suppression explicitement demandée le 10 décembre 2026 ; archive vérifiée ci-dessus.
        if name == 'AGENTS.md' and not current.exists():
            removed.append(name)
            continue
        assert current.is_file(), f'Fichier supprimé : {name}'
        if hashlib.sha256(current.read_bytes()).hexdigest()!=digest:
            assert name in allowed, f'Source historique modifiée : {name}'
            changed.append(name)
print(f'Archive : {len(manifest)} fichiers vérifiés ; {len(manifest)-len(changed)-len(removed)} originaux inchangés.')
print('Modifications prévues, originaux conservés : '+', '.join(changed))

print('Suppressions autorisées, originaux archivés : '+', '.join(removed))
