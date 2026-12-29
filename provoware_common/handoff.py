"""Versioned local data envelope. Validation does not authorize or execute jobs."""
from __future__ import annotations

import json
from pathlib import PurePosixPath
from uuid import UUID

MAX_BYTES = 64 * 1024
TOOLS = {'dateifinder', 'videobatch', 'videozoom', 'multi', 'naqya'}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Doppelter JSON-Schlüssel')
        result[key] = value
    return result


def parse_handoff(raw: bytes) -> dict:
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError('Ungültige Auftragsgröße')
    obj = json.loads(raw, object_pairs_hook=_unique)
    if not isinstance(obj, dict) or set(obj) != {'version','id','sender','recipient','action','paths'}:
        raise ValueError('Unbekannter Auftragsvertrag')
    if type(obj['version']) is not int or obj['version'] != 1 or obj['action'] != 'review_media':
        raise ValueError('Unbekannte Version oder Aktion')
    if not all(isinstance(obj[k], str) and obj[k] in TOOLS for k in ('sender','recipient')):
        raise ValueError('Unbekanntes Tool')
    if not isinstance(obj['id'], str) or str(UUID(obj['id'])) != obj['id']:
        raise ValueError('Ungültige ID')
    paths = obj['paths']
    if not isinstance(paths, list) or not 1 <= len(paths) <= 256:
        raise ValueError('Ungültige Dateiliste')
    for p in paths:
        if not isinstance(p, str) or len(p) > 4096 or any(ord(c) < 32 for c in p) or not PurePosixPath(p).is_absolute() or '..' in PurePosixPath(p).parts or p == '/':
            raise ValueError('Ungültiger Pfad')
    return obj
