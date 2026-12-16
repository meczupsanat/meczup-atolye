"""L19 (Ö41, Ö42, Ö58): bütün bağlantılar tek pencerede; tek yol "Bağla"; durum Atölye'den, elle form yok."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import atolye
import baglantilar
import secret_store
import social_accounts
import workspace_tools as studio

ROOT = Path(__file__).resolve().parents[1] / 'sunucu'


class L19BaglantilarTest(unittest.TestCase):
    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        self.data.mkdir()
        self.enterContext(patch.object(atolye, 'DB', self.data / 'atolye.sqlite3'))
        atolye.initialize()
        social_accounts.OAUTH_PENDING.clear()

    def status(self, **kw):
        with atolye.database() as db:
            return {r['key']: r for r in baglantilar.status(db, self.data, **kw)['items']}

    def test_every_connection_in_one_list_state_known_by_atelier(self):
        rows = self.status()
        self.assertEqual(list(rows), ['model', 'google', 'x', 'instagram', 'tiktok', 'threads', 'suno', 'mcp',
                                      'elevenlabs', 'github', 'evds'])
        self.assertTrue(all(r['state'] == 'bagli_degil' for r in rows.values()))
        self.assertNotIn('Lyria', repr(rows))
        self.assertEqual(self.status(gemini=True)['model']['state'], 'bagli')
        self.assertIn('ücretli anahtar', self.status(gemini=True, gemini_paid=True)['model']['line'])
        with atolye.database() as db:  # son çağrı model kaydından
            db.execute("INSERT INTO model_usage VALUES ('u1','', 'Sohbet','Meczup','gemini-3.8-flash','İşlenmedi',"
                       "0,0,0,'', '2026-12-16T10:00:00+00:00')")
        self.assertEqual(self.status(gemini=True)['model']['last'],
                         {'at': '2026-12-16T10:00:00+00:00', 'note': 'işlenmedi'})

    def test_platform_row_shows_accounts_error_and_last_publication(self):
        with atolye.database() as db:
            social_accounts.save_account(db, self.data, provider='x', account_id='1', label='@meczup',
                                         access_token='t', remember=True)
            social_accounts.save_account(db, self.data, provider='x', account_id='2', label='@muzik',
                                         room='Müzisyen', is_primary=False, access_token='t', remember=True)
            db.execute("INSERT INTO publication(id,platform,account,title,body,due,status,created,mode) "
                       "VALUES ('p1','X','1','a','b','2026-12-15T09:00:00+00:00','Yayımlandı','2026-12-15','live')")
            db.execute("INSERT INTO publication(id,platform,account,title,body,due,status,created,mode) "
                       "VALUES ('p2','X','1','a','b','2026-12-17T09:00:00+00:00','Onay bekliyor','2026-12-15','live')")
        x = self.status()['x']
        self.assertEqual(x['state'], 'bagli')
        self.assertEqual(x['line'], '@meczup · +1 oda hesabı')
        self.assertEqual([a['room'] for a in x['accounts']], ['', 'Müzisyen'])
        self.assertEqual(x['last'], {'at': '2026-12-15T09:00:00+00:00', 'note': 'Yayımlandı'})  # bekleyen sayılmaz
        with atolye.database() as db:
            db.execute("UPDATE social_accounts SET last_error='Erişim süresi doldu' WHERE account_id='1'")
        self.assertEqual(self.status()['x']['state'], 'hata')

    def test_one_connect_asks_client_once_then_one_tap_room_account_same_path(self):
        with atolye.database() as db:
            first = baglantilar.connect(db, self.data, 'x')
            self.assertTrue(first['need_client'])
            self.assertIn('bir kez', first['line'])
            started = baglantilar.connect(db, self.data, 'x', client_id='x-istemci-1',
                                          redirect_uri='http://127.0.0.1:8765/oauth/callback')
            self.assertIn('x.com/i/oauth2/authorize', started['authorize_url'])
            self.assertEqual(secret_store.get_secret(self.data, baglantilar.CLIENTS)['x']['client_id'], 'x-istemci-1')
            room = baglantilar.connect(db, self.data, 'x', room='Müzisyen')  # hatırlandı: tek dokunuş
            pending = social_accounts.OAUTH_PENDING[room['state']]
            self.assertEqual((pending['room'], pending['is_primary'], pending['client_id']), ('Müzisyen', False, 'x-istemci-1'))
            self.assertTrue(baglantilar.connect(db, self.data, 'tiktok')['need_client'])  # her platform kendi uygulaması
            self.assertTrue(self.status()['x']['client_known'])
            with self.assertRaises(ValueError):
                baglantilar.connect(db, self.data, 'x', client_id='kötü kimlik!')
            with self.assertRaises(ValueError):
                baglantilar.connect(db, self.data, 'lyria')

    def test_google_goes_through_l3_connect(self):
        with atolye.database() as db, patch('dis_servisler.google_connect', return_value={'ok': 1}) as l3:
            self.assertEqual(baglantilar.connect(db, self.data, 'youtube', client_id='c-123456'), {'ok': 1})
        self.assertEqual(l3.call_args.args[2], 'c-123456')
        with atolye.database() as db:  # Google bağlıyken odaya ikinci kanal: aynı istemciyle
            baglantilar.connect(db, self.data, 'youtube', client_id='g-istemci-1')
            started = baglantilar.connect(db, self.data, 'youtube', room='Kurgu')
        self.assertIn('accounts.google.com', started['authorize_url'])
        self.assertEqual(social_accounts.OAUTH_PENDING[started['state']]['room'], 'Kurgu')

    def test_manual_provider_form_and_endpoint_removed(self):
        source = (ROOT / 'atolye.py').read_text(encoding='utf-8')
        self.assertNotIn('/api/saglayici-kontrol', source)
        self.assertIn("STUDIO_GET.add('/api/baglantilar')", source)
        web = (ROOT / 'web' / 'project-center.js').read_text(encoding='utf-8')
        self.assertNotIn('Hesap doğrulama kaydını güncelle', web)
        self.assertNotIn('Lyria', (ROOT / 'media_adapters.py').read_text(encoding='utf-8'))
        # Bağlantılar'ın ekran metninde teknik terimler yok; ham yollar "elle yap"ta.
        ui = (ROOT / 'web' / 'dis-servisler.js').read_text(encoding='utf-8')
        for word in ('OAuth', 'Client ID', 'Keystore', 'AES-256', 'PKCE'):
            self.assertNotIn("'" + word, ui)
        calisma = (ROOT / 'web' / 'calisma.js').read_text(encoding='utf-8')
        self.assertNotIn('Model ve platform bağlantıları', calisma)


if __name__ == '__main__':
    unittest.main()
