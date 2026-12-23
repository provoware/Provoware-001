import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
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
