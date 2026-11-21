"""Check migration with an actual Atölye database and media file."""

import sqlite3
import sys
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
from backup_archive import export_archive, import_archive, inspect_archive, stage_archive


class TransferTest(unittest.TestCase):
    def test_round_trip_and_overwrite_protection(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'termux'
            target = root / 'android'
            archive = root / 'transfer.zip'
            atolye.DB = source / 'atolye.sqlite3'
            atolye.initialize()
            identity = 'a' * 32
            media = source / 'eser-dosyalari'
            media.mkdir()
            (media / identity).write_bytes(b'private')
            (source / 'oauth-secret.json').write_text('secret')
            with atolye.database() as db:
                db.execute('INSERT INTO works VALUES (?,?,?,?,?)', ('work', 'Eşik', 'Video', '[]', 'now'))
                db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',
                           (identity, 'work', 'ornek.mp4', 7, None, 'now'))
                db.execute('INSERT INTO phone_session VALUES (?)', ('digest',))
            export_archive(source, archive)
            with ZipFile(archive) as zipped:
                self.assertEqual(set(zipped.namelist()), {'manifest.json','atolye.sqlite3', 'eser-dosyalari/' + identity})
            import_archive(archive, target)
            with closing(sqlite3.connect(target / 'atolye.sqlite3')) as db:
                self.assertEqual(db.execute('SELECT title FROM works').fetchone(), ('Eşik',))
                self.assertEqual(db.execute('SELECT COUNT(*) FROM phone_session').fetchone(), (0,))
            self.assertEqual((target / 'eser-dosyalari' / identity).read_bytes(), b'private')
            with self.assertRaises(ValueError):
                import_archive(archive, target)
            with self.assertRaises(ValueError):
                export_archive(source, archive)
            android_archive = root / 'tablet.zip'
            android_archive.touch()
            with closing(sqlite3.connect(target / 'atolye.sqlite3')) as live:
                live.execute('PRAGMA journal_mode=WAL')
                with live:
                    live.execute('UPDATE works SET title=? WHERE id=?', ('Tecrit', 'work'))
                stage_archive(target, android_archive)
            restored = root / 'restored'
            import_archive(android_archive, restored)
            with closing(sqlite3.connect(restored / 'atolye.sqlite3')) as db:
                self.assertEqual(db.execute('SELECT title FROM works').fetchone(), ('Tecrit',))
            self.assertEqual((restored / 'eser-dosyalari' / identity).read_bytes(), b'private')
            with self.assertRaises(ValueError):
                stage_archive(target, android_archive)

    def test_inspection_rejects_oversize_legacy_envelope_before_decryption(self):
        from archive_crypto import MAGIC
        from unittest.mock import patch
        with TemporaryDirectory() as temp:
            path = Path(temp) / 'oversized.backup'
            with path.open('wb') as stream:
                stream.write(MAGIC)
                stream.truncate(129 * 1024 * 1024)
            with patch('archive_crypto.decrypt', side_effect=AssertionError('unexpected decryption')):
                with self.assertRaisesRegex(ValueError, 'boyut sınırı'):
                    inspect_archive(path, password='example-password')

    def test_invalid_snapshot_is_never_installed(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / 'bad.zip'
            for extra in ('../escape', 'eser-dosyalari/' + 'a' * 32):
                with ZipFile(archive, 'w') as zipped:
                    zipped.writestr('atolye.sqlite3', b'bad database')
                    zipped.writestr(extra, b'bad file')
                with self.assertRaises((ValueError, sqlite3.DatabaseError)):
                    import_archive(archive, root / 'android')
                self.assertFalse((root / 'android').exists())
                self.assertFalse((root / 'escape').exists())


if __name__ == '__main__':
    unittest.main()
