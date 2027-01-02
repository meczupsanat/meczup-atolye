"""31 Aralık 2026 incelemesi, K4: paylaşım kartı yalnız Atölye'nin kendisinin yayımlayabileceği yere hazırlanır. Bağlı olmayan YouTube, Instagram
ve TikTok için "Elle yayın" kaydı, bildirim ve bağlantı kutusu açılmaz; hiç hesap bağlı değilse eskisi gibi hepsi adaydır."""
import unittest
from unittest.mock import patch

import atolye
import deneme_duzeni
import social_accounts
import test_workflow_operations as fixtures
import yayin_plani
from deneme_duzeni import Atolye
from test_yer_secimi import HEPSI, SOZLER, acik, bagla, tara


class Kart(unittest.TestCase):
    def test_kart_yalniz_yayimlanabilecek_yere(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        with Atolye(ag=True, sosyal=True) as a:
            bagla(a, SOZLER, hesap=('x', 'threads'))
            tara(a, HEPSI)
            card = acik(a, HEPSI)
            self.assertEqual({p['platform'] for p in card['posts']}, {'X', 'Threads'})
            a.api('/api/karakter-akisi', {'action': 'decide', 'id': card['id'], 'decision': 'approve', 'texts': {p['id']: p['body'] for p in card['posts']}})
            self.assertEqual(sorted(a.oku('SELECT platform,mode FROM publication')), [('Threads', 'threads_text'), ('X', 'live')])


class Aday(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest()
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def bagla(self, *platforms):
        with atolye.database() as db:
            db.execute('DELETE FROM social_accounts')
            for p in platforms:
                social_accounts.save_account(db, atolye.DB.parent, provider=yayin_plani.saglayici(p), account_id='42', label='@m', access_token='deneme')

    def adaylar(self):
        with atolye.database() as db:
            return yayin_plani.kartlik(db)

    def test_aday_yerler(self):
        self.bagla()
        self.assertEqual(self.adaylar(), ['YouTube', 'Instagram', 'TikTok', 'X'])  # hiç hesap yok: elle paylaşan sahip
        self.bagla('X', 'Instagram')
        with patch('shutil.which', return_value=None):  # tablet: kartın görseli MP4 olamaz, Instagram'a kendisi yükleyemez
            self.assertEqual(self.adaylar(), ['X'])
        with patch('shutil.which', return_value='/usr/bin/ffmpeg'):
            self.assertEqual(self.adaylar(), ['Instagram', 'X'])
        self.bagla('Instagram')
        with patch('shutil.which', return_value=None):
            self.assertEqual(self.adaylar(), ['Instagram'])  # tek hesabı oysa orası elle de olsa gelir


if __name__ == '__main__':
    unittest.main()
