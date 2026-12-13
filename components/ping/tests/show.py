# SPDX-License-Identifier: BSD-3-Clause
"""Lire une pièce brute sans exécution ni normalisation."""
import base64
import hashlib
import json
from pathlib import Path
import sys

_, folder, case, side, stream = sys.argv
assert side in ("reference", "candidate") and stream in ("stdout", "stderr")
path = Path(folder)
row = next(r for r in json.loads((path/"results.json").read_text()) if r["id"]==case)
info = row[side]
digest = info[stream]
data = base64.b64decode(json.loads((path/"raw.json").read_text())[digest],validate=True)
assert hashlib.sha256(data).hexdigest()==digest
sys.stdout.buffer.write(data)
