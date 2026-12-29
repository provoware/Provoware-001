import errno
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from provoware_common.snapshot import copy_verified
from provoware_common.media import cached_media
from provoware_common.handoff import parse_handoff


class FoundationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def test_backup_restore_and_collision(self):
        original = self.root / 'song.wav'
        original.write_bytes(b'original' * 200000)
        snapshot = self.root / 'copy'
        sha = copy_verified(original, snapshot)
        restored = self.root / 'restored'
        copy_verified(snapshot, restored, sha)
        self.assertEqual(restored.read_bytes(), original.read_bytes())
        with self.assertRaises(FileExistsError):
            copy_verified(snapshot, original, sha)
        self.assertEqual(original.read_bytes(), snapshot.read_bytes())

    def test_wrong_hash_and_symlink(self):
        source = self.root / 'source'
        source.write_bytes(b'data')
        dest = self.root / 'dest'
        with self.assertRaises(ValueError):
            copy_verified(source, dest, '0' * 64)
        self.assertFalse(dest.exists())
        link = self.root / 'link'
        link.symlink_to(source)
        with self.assertRaises(ValueError):
            copy_verified(link, dest)
        self.assertFalse(dest.exists())
        self.assertEqual(set(self.root.iterdir()), {source, link})

    def test_no_hardlink_fallback_uses_atomic_noreplace(self):
        source = self.root / 'source'
        source.write_bytes(b'original')
        target = self.root / 'target'
        with patch("provoware_common.snapshot.os.link", side_effect=OSError(errno.EOPNOTSUPP, "no hardlinks")):
            copy_verified(source, target)
        self.assertEqual(target.read_bytes(), b'original')
        self.assertEqual(source.read_bytes(), b'original')

    def test_fallback_collision_and_unsupported_operation_are_safe(self):
        source = self.root / 'source'
        source.write_bytes(b'original')
        target = self.root / 'target'
        def occupied_during_publish(*args, **kwargs):
            target.write_bytes(b'other data')
            raise OSError(errno.EOPNOTSUPP, "no hardlinks")
        with patch("provoware_common.snapshot.os.link", side_effect=occupied_during_publish):
            with self.assertRaises(FileExistsError):
                copy_verified(source, target)
        self.assertEqual(target.read_bytes(), b'other data')
        self.assertEqual(source.read_bytes(), b'original')
        target.unlink()
        with patch("provoware_common.snapshot.os.link", side_effect=OSError(errno.EOPNOTSUPP, "no hardlinks")), \
                patch("provoware_common.snapshot._rename_noreplace", side_effect=OSError(errno.ENOTSUP, "unsupported")):
            with self.assertRaises(OSError):
                copy_verified(source, target)
        self.assertEqual(set(self.root.iterdir()), {source})

    def test_root_filter_before_candidate_budget_and_exact_prefix(self):
        db = self.root / 'index.db'
        allowed = self.root / 'z%_music'
        allowed.mkdir()
        with sqlite3.connect(db) as conn:
            conn.execute('PRAGMA user_version=1')
            conn.execute('CREATE TABLE media(path TEXT PRIMARY KEY,size,mtime_ns,kind)')
            conn.executemany('INSERT INTO media VALUES(?,?,?,?)',
                             ((str(self.root / f'aaa/{i:05}.wav'),1,2,'audio') for i in range(10001)))
            conn.executemany('INSERT INTO media VALUES(?,?,?,?)', [
                (str(allowed / 'first.wav'),1,2,'audio'),
                (str(allowed / 'second.wav'),2,3,'audio'),
                (str(allowed) + '-sibling/no.wav',1,2,'audio'),
                (str(allowed / '../escaped.wav'),1,2,'audio')])
        before = db.read_bytes()
        result = cached_media(db, [allowed], limit=2)
        self.assertEqual([x['path'] for x in result], [str(allowed/'first.wav'), str(allowed/'second.wav')])
        self.assertEqual(db.read_bytes(), before)
        self.assertEqual(len(cached_media(db,[allowed, allowed],limit=1)), 1)
        with self.assertRaises(ValueError):
            cached_media(db, [allowed] * 65)

    def test_index_read_only_and_scope(self):
        db = self.root / 'index.db'
        allowed = self.root / 'music'
        allowed.mkdir()
        with sqlite3.connect(db) as conn:
            conn.execute('PRAGMA user_version=1')
            conn.execute('CREATE TABLE media(path,size,mtime_ns,kind)')
            conn.executemany('INSERT INTO media VALUES(?,?,?,?)', [(str(allowed/'x.wav'),1,2,'audio'), ('/etc/passwd',1,2,'audio'), (str(allowed/'../outside.wav'),1,2,'audio')])
        before = db.read_bytes()
        result = cached_media(db,[allowed])
        self.assertEqual(len(result),1)
        self.assertTrue(result[0]['last_known'])
        self.assertEqual(db.read_bytes(),before)
        with self.assertRaises(ValueError): cached_media(db,[Path('/')])
        with self.assertRaises(ValueError): cached_media(db,[allowed],10001)

    def test_handoff_validation(self):
        data = dict(version=1,id=str(uuid4()),sender='dateifinder',recipient='videobatch',action='review_media',paths=['/tmp/x.wav'])
        self.assertEqual(parse_handoff(json.dumps(data).encode()),data)
        for key,value in [('version',True),('paths',['/tmp/../x']),('action','execute'),('sender',[]),('paths',[])]:
            with self.assertRaises(ValueError): parse_handoff(json.dumps(dict(data,**{key:value})).encode())
        with self.assertRaises(ValueError): parse_handoff(b'{"version":1,"version":1}')
        with self.assertRaises(ValueError): parse_handoff(b' ' * 65537)
