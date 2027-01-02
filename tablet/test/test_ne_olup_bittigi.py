"""ADR-079: Meczup, kendiliğinden çalışan işlerin hâlini bilir; yorum okuma dakikada bir değil, okunamıyorsa nedeni söylenir."""
import json
import tempfile
import unittest
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import community_sync
import social_accounts
from deneme_duzeni import Atolye

GUN = datetime(2027, 1, 1, 9, tzinfo=timezone.utc)


class Bilir(unittest.TestCase):
    def test_istemde_hal_var(self):
        with Atolye(sosyal=True) as a:
            a.hesap('x', 'threads')
            a.soyle('Yedek alındı mı, yorum geldi mi?')
            istem = a.istemler('Yedek alındı mı, yorum geldi mi?')[-1]
            hal = json.JSONDecoder().raw_decode(istem[istem.index('{"atölye_ve_ben"'):])[0]['atölye_ve_ben']['atölyenin_hâli']
            print(json.dumps(hal, ensure_ascii=False, indent=1))
            self.assertEqual(set(hal) - {'platform_gündemi'}, {'gece_yedeği', 'sürüm', 'yorumlar', 'tarama', 'güven', 'telefon'})
            self.assertIn('yedek parolası', hal['gece_yedeği'])
            self.assertIn('yorum geldi', hal['yorumlar'])
            self.assertNotIn('X → Threads aynı onayla', istem)  # ADR-039'dan beri kopyalanmıyor
            self.assertIn('gerçek anket', istem)

    def test_model_yokken_kayittan_soyler(self):
        with Atolye(key=False) as a:
            for soz, beklenen in (('Yedek alındı mı?', 'yedek parolası'), ('Güncelleme var mı?', 'Kurulu'), ('Yorum geldi mi?', 'yorum geldi'), ('Telefon bağlı mı?', 'Eşli telefon yok')):
                cevap = a.soyle(soz)['reply']
                print(soz, '→', cevap)
                self.assertIn(beklenen, cevap)


class YorumOkuma(unittest.TestCase):
    def setUp(self):
        import atolye
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(atolye, 'DB', folder / 'atolye.sqlite3'))
        atolye.initialize()
        self.database, self.folder = atolye.database, folder
        with atolye.database() as db:
            social_accounts.save_account(db, folder, provider='x', account_id='42', label='@meczupsanat', access_token='t', expires_in=90 * 86400)
            social_accounts.save_account(db, folder, provider='threads', account_id='43', label='@meczupsanat', access_token='t', expires_in=90 * 86400)

    def tur(self, dakika, call):
        community_sync.sync_cycle(self.database, self.folder, http_call=call, now=GUN + timedelta(minutes=dakika), aralikli=True)

    def test_dakikada_bir_okumaz(self):
        seen = []
        for dakika in range(121):
            self.tur(dakika, lambda url, token, **_: seen.append(url.split('/')[2]) or {})
        self.assertEqual((seen.count('api.x.com'), seen.count('graph.threads.net')), (3, 9))  # saatte bir, 15 dakikada bir

    def test_okunamiyorsa_bir_kez_soyler(self):
        def call(url, token, **_):
            if 'x.com' in url:
                raise ValueError('HTTP 403 Forbidden')
            return {}
        for dakika in range(0, 600, 20):
            self.tur(dakika, call)
        with self.database() as db:
            said = [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE answer LIKE '%yorumlarını okuyamıyorum%'")]
            durum = {r['platform']: (r['ok'], r['note']) for r in community_sync.okuma_durumu(db)}
        print(said, durum)
        self.assertEqual(len(said), 1)
        self.assertEqual(durum, {'X': (0, 'hesabın API izni ya da planı yorum okumaya yetmiyor'), 'Threads': (1, '')})

    def test_ag_yokken_susar_ve_hemen_yeniden_dener(self):
        def call(url, token, **_):
            raise OSError('ağ yok')
        for dakika in range(5):
            self.tur(dakika, call)
        with self.database() as db:
            self.assertEqual(community_sync.okuma_durumu(db), [])


if __name__ == '__main__':
    unittest.main()
