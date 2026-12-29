"""Read-only adapter for VideoBatch media-index SQLite schema version 1."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from contextlib import closing


def cached_media(database: Path, allowed_roots: list[Path], limit: int = 1000) -> list[dict]:
    """Return last-known metadata only. Never open media or write the database."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10000:
        raise ValueError("Limit muss zwischen 1 und 10000 liegen")
    if not 1 <= len(allowed_roots) <= 64:
        raise ValueError("Zwischen 1 und 64 konkrete Ordner erforderlich")
    roots = list(dict.fromkeys(Path(p).resolve(strict=True) for p in allowed_roots))
    if not roots or any(p in (Path('/'), Path.home().resolve()) or not p.is_dir() for p in roots):
        raise ValueError("Konkrete freigegebene Ordner erforderlich")
    uri = Path(database).resolve(strict=True).as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True, timeout=0.1)) as db:
        db.execute('PRAGMA query_only=ON')
        if db.execute('PRAGMA user_version').fetchone()[0] != 1:
            raise ValueError('Unbekannte Medienindex-Version')
        # Bound only candidates in the approved roots, not all entries in
        # the database. BINARY prefix ranges do not interpret wildcard names.
        ranges = " OR ".join("(path COLLATE BINARY >= ? AND path COLLATE BINARY < ?)" for _ in roots)
        parameters = [bound for root in roots for bound in (str(root) + '/', str(root) + '0')]
        sql = "SELECT path,size,mtime_ns,kind FROM media WHERE (" + ranges + ") ORDER BY path COLLATE BINARY LIMIT ?"
        output = []
        for path, size, mtime_ns, kind in db.execute(sql, (*parameters, 10000)):
            if not isinstance(path, str) or '\x00' in path:
                continue
            candidate = Path(path)
            if not candidate.is_absolute() or '..' in candidate.parts or not any(root in candidate.parents for root in roots):
                continue
            if kind not in ('audio','image','video') or type(size) is not int or size < 0 or type(mtime_ns) is not int:
                continue
            output.append(dict(path=path, size=size, mtime_ns=mtime_ns, kind=kind, last_known=True))
            if len(output) == limit:
                break
        return output
