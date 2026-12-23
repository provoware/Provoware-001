"""Read-only adapter for VideoBatch media-index SQLite schema version 1."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from contextlib import closing


def cached_media(database: Path, allowed_roots: list[Path], limit: int = 1000) -> list[dict]:
    """Return last-known metadata only. Never open media or write the database."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10000:
        raise ValueError("Limit muss zwischen 1 und 10000 liegen")
    roots = [Path(p).resolve(strict=True) for p in allowed_roots]
    if not roots or any(p in (Path('/'), Path.home().resolve()) or not p.is_dir() for p in roots):
        raise ValueError("Konkrete freigegebene Ordner erforderlich")
    uri = Path(database).resolve(strict=True).as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True, timeout=0.1)) as db:
        db.execute('PRAGMA query_only=ON')
        if db.execute('PRAGMA user_version').fetchone()[0] != 1:
            raise ValueError('Unbekannte Medienindex-Version')
        output = []
        for path, size, mtime_ns, kind in db.execute('SELECT path,size,mtime_ns,kind FROM media ORDER BY path LIMIT ?', (10000,)):
            candidate = Path(path)
            if not candidate.is_absolute() or '..' in candidate.parts or not any(root in candidate.parents for root in roots):
                continue
            if kind not in ('audio','image','video') or type(size) is not int or size < 0 or type(mtime_ns) is not int:
                continue
            output.append(dict(path=path, size=size, mtime_ns=mtime_ns, kind=kind, last_known=True))
            if len(output) == limit:
                break
        return output
