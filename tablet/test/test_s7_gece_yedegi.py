"""S7 gece yedeği: şifreli, artımlı, saklama kuralı, hedefler, koşullar ve geri getirme."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import archive_crypto
import atolye
import backup_archive
import desk_overview
import nightly_backup as nb
import project_center
import secret_store
import workspace_tools as studio

PASSWORD = 'gece-parolasi-uzun'
T0 = datetime(2026, 12, 4, 2, 0, tzinfo=timezone.utc)


class FakeDrive:
    """Drive v3 dosya uç noktalarının küçük taklidi (resumable yükleme dahil)."""
    def __init__(self):
        self.files, self.sessions, self.calls, self.next = {}, {}, [], 0
        self.deny = False

    def _id(self):
        self.next += 1
        return f'id{self.next}'

    def __call__(self, method, url, body, headers, stream_to=None):
        self.calls.append((method, url.split('?')[0]))
        assert headers['Authorization'] == 'Bearer drv-token'
        if self.deny:
            return 403, {}, b'{}'
        if url.startswith('https://upload/session/'):
            sid = url.rsplit('/', 1)[1]
            sess = self.sessions[sid]
            start = int(headers['Content-Range'].split()[1].split('-')[0]) if body else len(sess['data'])
            assert start == len(sess['data'])
            sess['data'] += body or b''
            if len(sess['data']) < sess['size']:
                return 308, {'range': f"bytes=0-{len(sess['data']) - 1}"}, b''
            fid = self._id()
            self.files[fid] = {'name': sess['name'], 'parents': sess['parents'], 'data': sess['data'], 'trashed': False}
            return 200, {}, json.dumps({'id': fid}).encode()
        if method == 'POST' and 'uploadType=resumable' in url:
            meta = json.loads(body)
            sid = self._id()
            self.sessions[sid] = {'name': meta['name'], 'parents': meta['parents'],
                                  'size': int(headers['X-Upload-Content-Length']), 'data': b''}
            return 200, {'location': f'https://upload/session/{sid}'}, b''
        if method == 'POST':
            fid = self._id()
            self.files[fid] = {'name': json.loads(body)['name'], 'parents': [], 'data': b'', 'trashed': False, 'folder': True}
            return 200, {}, json.dumps({'id': fid}).encode()
        path = url.split('?')[0].rsplit('/', 1)[1]
        if method == 'GET' and path == 'files':
            from urllib.parse import unquote
            if "q=name='" in unquote(url):  # L2: var olan yedek klasörünü ara
                wanted = unquote(url).split("'")[1]
                found = [{'id': k} for k, v in self.files.items() if v.get('folder') and v['name'] == wanted]
                return 200, {}, json.dumps({'files': found}).encode()
            folder = unquote(url).split("'")[1]
            items = [{'id': k, 'name': v['name'], 'size': str(len(v['data']))}
                     for k, v in self.files.items() if folder in v['parents'] and not v['trashed']]
            return 200, {}, json.dumps({'files': items}).encode()
        if path not in self.files:
            return 404, {}, b''
        if method == 'DELETE':
            del self.files[path]
            return 204, {}, b''
        if 'alt=media' in url:
            Path(stream_to).write_bytes(self.files[path]['data'])
            return 200, {}, b''
        return 200, {}, json.dumps({'id': path, 'trashed': self.files[path]['trashed']}).encode()

    def names(self):
        return sorted(v['name'] for v in self.files.values() if not v.get('folder'))


class NightlyBackupTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        data = self.base / 'Meczup'
        data.mkdir()
        self.enterContext(patch.multiple(atolye, DB=data / 'atolye.sqlite3', API_KEY=''))
        atolye.initialize()
        self.data = data
        with atolye.database() as db:
            self.work = studio.project(db, {'title': 'Eşik', 'kind': 'Şarkı', 'rooms': ['Kurgu']})
            self.a1 = project_center.save_file(db, atolye.asset_root(), self.work, 'klip.webm', b'A' * 300_000)
            self.a2 = project_center.save_file(db, atolye.asset_root(), self.work, 'notlar.txt', 'Söz ve ses'.encode())
        self.store_dir = self.base / 'hedef'
        self.store = nb.LocalStore(self.store_dir)

    def backup(self, when, store=None, set_id='abcd1234'):
        return nb.run_backup(atolye.database, self.data, store or self.store, PASSWORD, set_id, now=when)

    def test_encrypted_incremental_and_restorable(self):
        first = self.backup(T0)
        self.assertEqual((first['files'], first['uploaded']), (2, 3))  # veritabanı + iki dosya
        self.assertGreaterEqual(first['seconds'], first['encrypt_seconds'])  # D6: süre cihazda ölçülür
        self.assertIn('encrypt_mb_per_s', first)
        names = sorted(p.name for p in self.store_dir.iterdir())
        self.assertIn('abcd1234.h', names)
        # Hedefte açık içerik yok: ne dosya baytları ne veritabanı metni.
        raw = b''.join(p.read_bytes() for p in self.store_dir.iterdir())
        self.assertNotIn(b'A' * 1000, raw)
        self.assertNotIn('Söz ve ses'.encode(), raw)
        self.assertNotIn(b'SQLite format', raw)
        header = json.loads((self.store_dir / 'abcd1234.h').read_text())
        self.assertNotIn(PASSWORD, json.dumps(header))
        # Değişmeyen medya ikinci gece yüklenmez; yalnız (değişmişse) veritabanı + liste.
        with atolye.database() as db:
            db.execute("UPDATE works SET title='Eşik (2)' WHERE id=?", (self.work,))
        second = self.backup(T0 + timedelta(days=1))
        self.assertEqual(second['uploaded'], 1)
        # Geri getirme: elle yedekle aynı biçimde ZIP, mevcut içe aktarma doğrular.
        out = self.base / 'geri.zip'
        nb.restore_archive(self.store, 'abcd1234', PASSWORD, second['snapshot'], out)
        target = self.base / 'geri'
        backup_archive.import_archive(out, target)
        self.assertEqual((target / 'eser-dosyalari' / self.a1['asset']).read_bytes(), b'A' * 300_000)
        import sqlite3
        with sqlite3.connect(target / 'atolye.sqlite3') as db:
            self.assertEqual(db.execute('SELECT title FROM works').fetchone()[0], 'Eşik (2)')
        # Yanlış parola açmaz.
        with self.assertRaisesRegex(ValueError, 'parola'):
            nb.restore_archive(self.store, 'abcd1234', 'yanlis-parola-xx', second['snapshot'], self.base / 'x.zip')

    def test_tamper_and_swap_rejected(self):
        self.backup(T0)
        keys = nb.keys_for_header(json.loads((self.store_dir / 'abcd1234.h').read_text()), PASSWORD)
        blob = next(p for p in self.store_dir.iterdir() if '.b.' in p.name)
        other = next(p for p in self.store_dir.iterdir() if '.b.' in p.name and p != blob)
        with self.assertRaises(ValueError):  # başka bloğun adıyla açılmaz (takas)
            nb.decrypt_file(other, self.base / 'c1', keys, blob.name)
        data = bytearray(blob.read_bytes())
        data[-5] ^= 1
        (self.base / 'bozuk').write_bytes(bytes(data))
        with self.assertRaises(ValueError):
            nb.decrypt_file(self.base / 'bozuk', self.base / 'c2', keys, blob.name)
        self.assertFalse((self.base / 'c2').exists())

    def test_retention_14_days_and_first_of_month(self):
        days = [datetime(2026, 9, 3, 2, tzinfo=timezone.utc) + timedelta(days=i) for i in range(0, 92, 1)]
        names = [f"abcd1234.s.{d.strftime('%Y%m%dT%H%M%SZ')}" for d in days]
        now = days[-1]
        keep = nb.retained(names, now)
        firsts = {n for n in names if n.split('.s.')[1][6:8] in ('01',) or n == names[0]}
        recent = {n for n, d in zip(names, days) if d >= now - timedelta(days=14)}
        # Eylül'ün ilki 3 Eylül (ilk yedek), Ekim 1, Kasım 1, Aralık 1.
        self.assertEqual(keep, recent | {names[0], 'abcd1234.s.20261001T020000Z', 'abcd1234.s.20261101T020000Z',
                                         'abcd1234.s.20261201T020000Z'})
        self.assertTrue(firsts <= keep)

    def test_prune_removes_old_snapshots_and_orphan_blobs_only_in_own_set(self):
        (self.store_dir).mkdir()
        (self.store_dir / 'Meczup-yedek.zip').write_bytes(b'elle alinan')  # elle yedek: dokunulmaz
        (self.store_dir / 'eeee0000.s.20260101T020000Z').write_bytes(b'eski takim')  # eski parola takımı
        self.backup(T0 - timedelta(days=40))  # Ekim: ayın ilki → kalır
        with atolye.database() as db:
            project_center.save_file(db, atolye.asset_root(), self.work, 'gecici.txt', b'gecici dosya')
        self.backup(T0 - timedelta(days=30))  # 4 Kasım: ayın ilki → kalır
        self.backup(T0 - timedelta(days=20))  # 14 Kasım: silinir
        with atolye.database() as db:
            gone = db.execute("SELECT id FROM assets WHERE name='gecici.txt'").fetchone()['id']
            db.execute('DELETE FROM assets WHERE id=?', (gone,))
        before = {p.name for p in self.store_dir.iterdir()}
        result = self.backup(T0)
        after = {p.name for p in self.store_dir.iterdir()}
        self.assertEqual(result['pruned'], 1)
        self.assertNotIn('abcd1234.s.20261114T020000Z', after)
        self.assertIn('Meczup-yedek.zip', after)
        self.assertIn('eeee0000.s.20260101T020000Z', after)
        # Silinen gecenin yalnız kendine ait veritabanı bloğu gider; geçici dosya 4 Kasım listesinde hâlâ
        # var, bloğu kalır ve o geceden geri gelir.
        self.assertEqual(result['removed_blobs'], 1)
        self.assertEqual(len(before - after), 2)
        out = self.base / 'kasim.zip'
        nb.restore_archive(self.store, 'abcd1234', PASSWORD, 'abcd1234.s.20261104T020000Z', out)
        with ZipFile(out) as z:
            self.assertIn('eser-dosyalari/' + gone, z.namelist())

    def test_drive_target_resumable_upload_and_restore(self):
        drive = FakeDrive()
        folders = []
        store = nb.DriveStore(lambda: 'drv-token', '', on_folder=folders.append, http=drive)
        store.PART = 256 * 1024
        result = self.backup(T0, store)
        self.assertEqual(len(folders), 1)
        self.assertEqual(len(drive.names()), 5)  # başlık + 3 blok + liste
        self.assertTrue(any(c[0] == 'PUT' for c in drive.calls))
        # Klasör hatırlanır; ikinci gece aynı klasör, değişmeyen dosya yeniden yüklenmez.
        store2 = nb.DriveStore(lambda: 'drv-token', folders[0], http=drive)
        second = nb.run_backup(atolye.database, self.data, store2, PASSWORD, 'abcd1234', now=T0 + timedelta(days=1))
        self.assertLessEqual(second['uploaded'], 1)
        out = self.base / 'drive.zip'
        nb.restore_archive(store2, 'abcd1234', PASSWORD, result['snapshot'], out)
        with ZipFile(out) as z:
            self.assertIn('eser-dosyalari/' + self.a1['asset'], z.namelist())
        drive.deny = True
        with self.assertRaisesRegex(nb.TargetNotReady, 'yeniden bağla'):
            nb.run_backup(atolye.database, self.data, store2, PASSWORD, 'abcd1234', now=T0 + timedelta(days=2))

    def test_cycle_schedule_conditions_password_and_status(self):
        ok = {'wifi': True, 'charging': True}
        cycle = lambda **kw: nb.cycle(atolye.database, self.data, conditions=kw.pop('cond', ok), **kw)
        self.assertEqual(cycle(now=T0, local_hour=2)['kind'], 'no_password')
        with atolye.database() as db:
            self.assertIn('parolası', nb.status(db, self.data)['line'])
            self.assertIn('Gece yedeği henüz alınmadı', ' '.join(desk_overview.daily_brief(db)['lines']))
        nb.set_password(atolye.database, self.data, PASSWORD)
        self.assertEqual(secret_store.get_secret(self.data, nb.SECRET_NAMESPACE, key='password'), PASSWORD)
        # L2: Google yokken Drive hedefi tablet içine geçici yedek alır (ayrı test: test_l2_*).
        nb.set_target(atolye.database, 'tablet')
        # Hücresel veride ya da şarjda değilken yüklemez.
        res = cycle(now=T0, local_hour=2, cond={'wifi': False, 'charging': True})
        self.assertEqual(res, {'kind': 'waiting', 'reason': 'Wi-Fi bekleniyor'})
        with patch.object(nb, 'tablet_folder', return_value=self.store_dir):
            done = cycle(now=T0, local_hour=2)
            self.assertEqual(done['kind'], 'done')
            self.assertEqual(cycle(now=T0 + timedelta(hours=5), local_hour=7)['kind'], 'not_due')
            # Ertesi gün gündüz değil, gece; 36 saat geçtiyse gündüz de.
            self.assertEqual(cycle(now=T0 + timedelta(hours=22), local_hour=0)['kind'], 'not_due')
            self.assertEqual(cycle(now=T0 + timedelta(hours=23), local_hour=1)['kind'], 'done')
            # S29: gece geçmişi tutulur; Atölye son geceyi boş hedefe geri açmayı bir kez kendisi dener.
            ok_cond = lambda: ok
            self.assertIsNone(nb.restore_test(atolye.database, self.data, conditions=lambda: {'wifi': False, 'charging': True}))
            test = nb.restore_test(atolye.database, self.data, conditions=ok_cond)
            self.assertTrue(test['ok'], test)
            self.assertIn('boş bir hedefe açıldı: veritabanı + 2 eser dosyası', test['line'])
            self.assertIsNone(nb.restore_test(atolye.database, self.data, conditions=ok_cond))  # bir kez
        with atolye.database() as db:
            runs = db.execute('SELECT * FROM nightly_backup_runs ORDER BY at').fetchall()
            self.assertEqual(len(runs), 2)
            self.assertLess(runs[1]['uploaded_bytes'], runs[0]['uploaded_bytes'])
            import kabul_kendisi
            self.assertEqual(kabul_kendisi.check(db, 's7-ilk')[0], 'ok')
            self.assertEqual(kabul_kendisi.check(db, 's7-ikinci')[0], 'ok')
            self.assertEqual(kabul_kendisi.check(db, 's7-zip')[0], 'ok')
            # Saat sabit: test günü T0'dan 3 günden uzaksa yedek "eski" sayılıyordu (8 Aralık'ta düştü).
            with patch.object(nb, '_now', lambda: T0 + timedelta(days=1)):
                st = nb.status(db, self.data)
        self.assertEqual((st['target'], st['level']), ('tablet', 'ok'))
        self.assertIn('cihaz kaybına', st['warning'])
        self.assertIn('ayrıca', st['password_line'])
        # Parola değişince yeni takım; eski takım silinmez.
        with atolye.database() as db:
            old_set = nb.settings(db)['set_id']
        self.assertTrue(nb.set_password(atolye.database, self.data, 'yeni-parola-12345')['new_set'])
        with atolye.database() as db:
            self.assertNotEqual(nb.settings(db)['set_id'], old_set)
        self.assertTrue(any(p.name.startswith(old_set + '.s.') for p in self.store_dir.iterdir()))

    def test_due_rules(self):
        self.assertTrue(nb.due({}, T0, 14))  # ilk yedek: gündüz de
        last = {'last_ok': T0.isoformat()}
        self.assertFalse(nb.due(last, T0 + timedelta(hours=19), 2))
        self.assertTrue(nb.due(last, T0 + timedelta(hours=21), 3))
        self.assertFalse(nb.due(last, T0 + timedelta(hours=21), 12))
        self.assertTrue(nb.due(last, T0 + timedelta(hours=37), 12))
        failed = {**last, 'last_error': 'x', 'last_try': (T0 + timedelta(hours=40)).isoformat()}
        self.assertFalse(nb.due(failed, T0 + timedelta(hours=40, minutes=30), 2))
        # Yol haritası 10: geçici hata gündüz de saatte bir yeniden denenir; sahip gerektiren hata gece bekler.
        transient = {**last, 'last_error': 'Ağ zaman aşımı', 'last_try': (T0 + timedelta(hours=21)).isoformat()}
        self.assertFalse(nb.due(transient, T0 + timedelta(hours=21, minutes=30), 12))
        self.assertTrue(nb.due(transient, T0 + timedelta(hours=22, minutes=5), 12))
        owner = {**transient, 'last_error': 'Drive izni yok ya da süresi doldu: Google hesabını Bağlantılar’dan bağla.'}
        self.assertFalse(nb.due(owner, T0 + timedelta(hours=22, minutes=5), 12))
        self.assertTrue(nb.needs_owner(nb.NO_PASSWORD))
        self.assertFalse(nb.needs_owner('[Errno 28] No space left on device'))

    def test_brief_sends_owner_to_settings_only_when_needed(self):
        def brief_line():
            with atolye.database() as db:
                return ' '.join(l for l in desk_overview.daily_brief(db)['lines'] if 'yedeği' in l)
        nb.set_password(atolye.database, self.data, PASSWORD)
        nb.set_target(atolye.database, 'tablet')
        with patch.object(nb, 'tablet_folder', side_effect=OSError('Klasör geçici olarak açılamadı')):
            self.assertEqual(nb.cycle(atolye.database, self.data, conditions={'wifi': True, 'charging': True},
                                      now=T0, local_hour=14)['kind'], 'error')
        line = brief_line()
        self.assertIn('kendisi yeniden deniyor', line)
        self.assertNotIn('Ayarlar', line)
        with atolye.database() as db:
            self.assertEqual(nb.status(db, self.data)['level'], 'waiting')
        nb.set_target(atolye.database, 'drive')
        # L2: Google bağlı değilken yedeksiz kalınmaz; tablet içine geçici alınır, Bugün tek satır söyler.
        with patch.object(nb, 'tablet_folder', return_value=self.store_dir):
            done = nb.cycle(atolye.database, self.data, conditions={'wifi': True, 'charging': True},
                            now=T0 + timedelta(hours=2), local_hour=14)
        self.assertEqual(done['kind'], 'done')
        self.assertTrue(done['fallback'])
        with atolye.database() as db:
            fresh = ' '.join(desk_overview.daily_brief(db, now=T0 + timedelta(hours=3))['lines'])
        self.assertIn('şimdilik tablet içinde', fresh)
        self.assertNotIn('Ayarlar', fresh)
        with atolye.database() as db:
            st = nb.status(db, self.data)
        self.assertTrue(st['fallback'])
        self.assertIn('Tablet içi (geçici)', st['line'])

    def test_api_and_manual_snapshot_parity(self):
        with patch.object(nb, 'tablet_folder', return_value=self.store_dir):
            atolye.gece_yedegi_islem({'action': 'target', 'target': 'tablet'})
            res = atolye.gece_yedegi_islem({'action': 'password', 'password': PASSWORD})
            self.assertTrue(res['status']['password_set'])
            with patch.object(nb, 'android_conditions', return_value=None):
                self.assertEqual(atolye.backup_cycle(force=True)['kind'], 'done')
            snaps = atolye.gece_yedegi_islem({'action': 'snapshots'})['snapshots']
            self.assertEqual(len(snaps), 1)
            file = atolye.gece_yedegi_islem({'action': 'restore', 'snapshot': snaps[0]['id']})
            # L2 (Ö51/Ö52): indirilen gece şifreli (.meczup), yedek parolasıyla açılır.
            self.assertEqual(file['name'], 'Meczup-gece-yedegi.meczup')
        with self.assertRaises(ValueError):
            atolye.gece_yedegi_islem({'action': 'target', 'target': 'pc'})
        with self.assertRaises(ValueError):
            atolye.gece_yedegi_islem({'action': 'password', 'password': 'kisa'})


if __name__ == '__main__':
    unittest.main()
