"""Einzeldatei-Pilot: geprüfte Kopien, ausschließlich neue Zieldateien.

Nur für ruhende, reguläre Dateien in ausdrücklich gewählten Testordnern.
Keine Live-Datenbanken; kein Verzeichnis-Backup und keine Löschfunktion.
"""
from __future__ import annotations

import ctypes
import errno
import hashlib
import os
import stat
import tempfile
from pathlib import Path


CHUNK = 1024 * 1024


def _identity(st: os.stat_result) -> tuple:
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def _rename_noreplace(source: Path, target: Path) -> None:
    """Linux atomic publication for filesystems without hardlinks.

    Never emulate RENAME_NOREPLACE with an existence check + plain rename.
    """
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, "renameat2", None)
    if rename is None:
        raise OSError(errno.ENOTSUP, "Datenträger unterstützt keine sichere Veröffentlichung ohne Überschreiben", target)
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(source), -100, os.fsencode(target), 1) != 0:
        code = ctypes.get_errno()
        if code in (errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP):
            raise OSError(code, "Datenträger unterstützt keine sichere Veröffentlichung ohne Überschreiben", target)
        raise OSError(code, os.strerror(code), target)


def _publish(source: Path, target: Path) -> None:
    try:
        os.link(source, target, follow_symlinks=False)
    except OSError as exc:
        # Some Linux mounts (e.g. FAT) do not implement hardlinks; only
        # a kernel-enforced non-replacing rename is an acceptable fallback.
        if exc.errno not in (errno.EOPNOTSUPP, errno.EPERM, errno.ENOSYS, errno.EMLINK):
            raise
        _rename_noreplace(source, target)
    else:
        source.unlink()

def copy_verified(source: Path, target: Path, expected_sha256: str | None = None) -> str:
    """Publish a verified, durable copy without replacing an existing target.

    Callers must own and exclusively control both parent folders. A failure
    after publication can leave a complete file: inspect it, never auto-retry.
    """
    source, target = Path(source), Path(target)
    if source.resolve(strict=True) != source.absolute() or target.parent.resolve(strict=True) != target.parent.absolute():
        raise ValueError("Verknüpfungen und nicht-kanonische Pfade nicht zulässig")
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    temp = None
    try:
        initial = os.fstat(fd)
        if not stat.S_ISREG(initial.st_mode):
            raise ValueError("Nur reguläre Dateien")
        digest = hashlib.sha256()
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".snapshot-", delete=False) as out:
            temp = Path(out.name)
            with os.fdopen(os.dup(fd), "rb") as inp:
                for block in iter(lambda: inp.read(CHUNK), b""):
                    digest.update(block)
                    out.write(block)
            out.flush()
            os.fsync(out.fileno())
        if _identity(os.fstat(fd)) != _identity(initial) or _identity(source.stat(follow_symlinks=False)) != _identity(initial):
            raise ValueError("Quelle hat sich geändert")
        checksum = digest.hexdigest()
        with temp.open("rb") as check:
            actual = hashlib.file_digest(check, "sha256").hexdigest()
        if actual != checksum or (expected_sha256 is not None and checksum != expected_sha256):
            raise ValueError("Prüfsumme stimmt nicht")
        _publish(temp, target)
        temp = None
        directory = os.open(target.parent, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        return checksum
    finally:
        os.close(fd)
        if temp is not None:
            temp.unlink(missing_ok=True)
