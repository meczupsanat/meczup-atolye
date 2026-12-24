"""B1 (ADR-030, 8; İnşirah): yarım iş birikince Atölye yeni iş önermez, bekleyeni hatırlatır. Gündem izleme, paylaşım ve
sahibin verdiği iş sürer; masa boşalınca tutulan öneri gelir. İşler sohbetten verilir, haberleri Araştırmacı getirir."""
import unittest
from datetime import timedelta
from unittest.mock import patch

import atolye
import aykiri_basari
import deneme_duzeni
import owner_waiting
import source_research
import yorum_madenciligi
from deneme_duzeni import Atolye
from test_gel026_d2_kesif import NOW, D2Test, FakeRead

KONULAR = ('sokak kedileri', 'taş köprüler', 'kış çayları', 'eski saatler', 'balık pazarı', 'zeytin hasadı')
ONERI = 'Küçük matbaalar için yeni bir baskı yöntemi tanıtıldı'
SOZ = 'Kütüphaneler gece de açık kalsın tartışması büyüyor'


class YarimIs(unittest.TestCase):
    def tara(self, a, *titles):
        deneme_duzeni.HABERLER[:] = titles
        out = a.api('/api/karakter-akisi', {'action': 'radar_scan_now'})
        self.assertTrue(out.get('ran'), out)
        return out

    def oneriler(self, a):
        return [r[0] for r in a.oku('SELECT title FROM trend_project_pitches ORDER BY created')]

    def paylasimlar(self, a):
        return a.oku("SELECT COUNT(DISTINCT source_evidence) FROM character_posts WHERE source_kind='gundem_otomatik'")[0][0]

    def hatirlatma(self, a):
        return [r[0] for r in a.oku("SELECT answer FROM meczup_conversation WHERE mode='bildirim' AND answer LIKE '%yeni iş önermiyorum%'")]

    def test_masa_doluyken_oneri_durur_gundem_surer(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        with Atolye(ag=True) as a:
            a.gemini.haber = lambda title: ['is'] if title.startswith('Küçük') else ['is', 'paylasim'] if title.startswith('Kütüphane') else ['gelisim']
            for topic in KONULAR:
                self.assertTrue(a.ver(f'{topic} üzerine kısa bir yazı yaz')[2], topic)
            seen = self.tara(a, ONERI, SOZ)
            print('tarama:', {k: seen.get(k) for k in ('signals', 'routed', 'pitches_created', 'posts_created')}, '| öneriler:', self.oneriler(a))
            self.assertEqual(self.oneriler(a), [])
            self.assertEqual(seen['signals'], 2)       # gündem izleme sürüyor
            self.assertEqual(self.paylasimlar(a), 1)   # paylaşım sürüyor
            self.assertEqual(len(self.hatirlatma(a)), 1)
            print('Meczup:', self.hatirlatma(a)[0])
            self.assertIn('Sokak kedileri', self.hatirlatma(a)[0])
            self.tara(a, 'Yeni bir ses aracı çıktı')
            self.assertEqual(len(self.hatirlatma(a)), 1)  # aynı şeyi tekrar etmez
            self.assertEqual(self.paylasimlar(a), 1)      # tutulan öneri paylaşımı ikinci kez açmaz
            self.assertTrue(a.ver('deniz fenerleri üzerine kısa bir yazı yaz')[2], 'sahibin verdiği iş durdu')
            print('> hepsine teşekkürler\n  <', a.soyle('hepsine teşekkürler')['reply'][:200])
            self.tara(a, 'Yeni bir çizim aracı çıktı')
            print('masa boşalınca:', self.oneriler(a))
            self.assertEqual(len(self.oneriler(a)), 2)

    def test_masa_bosken_oneri_gelir(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        with Atolye(ag=True) as a:
            a.gemini.haber = lambda title: ['is']
            self.assertTrue(a.ver('sokak kedileri üzerine kısa bir yazı yaz')[2])
            self.tara(a, ONERI)
            self.assertEqual(len(self.oneriler(a)), 1)
            self.assertEqual(self.hatirlatma(a), [])


class KanalVeYorumOnerileri(D2Test):
    """Kanal ve yorum taramasının önerileri de durur, masa boşalınca kaybolmadan gelir."""
    test_outlier_becomes_one_pitch_and_reaches_room_prompt = test_comment_mining_pitches_once_for_three_people = None
    test_episode_package_derivatives_and_kunye = None

    def oneriler(self):
        with atolye.database() as db:
            source_research.initialize(db)
            return [p['title'] for p in source_research.list_all_pending_pitches(db)]

    def test_tutulur_sonra_gelir(self):
        self.add_source('https://www.youtube.com/@plakkanali')
        read = FakeRead([100, 120, 90, 110, 130, 1200])
        with atolye.database() as db:
            import community_sync
            community_sync.initialize(db)
            for n, body in enumerate(('Plak temizliği için hangi fırçayı kullanıyorsunuz?', 'Plak temizliği nasıl yapılır, fırçası ne?',
                                      'Plağın temizliği için fırça önerir misiniz?')):
                db.execute('INSERT INTO live_comments(id,platform,account_id,remote_comment_id,author,body,created,updated) VALUES(?,?,?,?,?,?,?,?)',
                           (f'c{n}', 'youtube', 'a', f'r{n}', f'kişi{n}', body, NOW.isoformat(), NOW.isoformat()))
        with patch.object(owner_waiting, 'oneri_dursun', return_value=True):
            aykiri_basari.cycle(atolye.database, None, now=NOW, read=read)
            yorum_madenciligi.cycle(atolye.database, now=NOW, force=True)
            self.assertEqual(self.oneriler(), [])
        aykiri_basari.cycle(atolye.database, None, now=NOW + timedelta(hours=1), read=read)
        yorum_madenciligi.cycle(atolye.database, now=NOW + timedelta(hours=1), force=True)
        self.assertEqual(len(self.oneriler()), 2)
        aykiri_basari.cycle(atolye.database, None, now=NOW + timedelta(hours=2), read=read)
        yorum_madenciligi.cycle(atolye.database, now=NOW + timedelta(hours=2), force=True)
        self.assertEqual(len(self.oneriler()), 2)


if __name__ == '__main__':
    unittest.main()
