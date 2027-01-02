"""31 Aralık 2026 incelemesi, K7: takvime düşen paylaşım Meczup'un gözünün önündedir. Onayı geri alınır, metni ve saati sözle değişir;
"İptal et" metni yok etmez, kartı sahibin onayına geri getirir. Bu sözlerin hiçbiri yeni iş açmaz."""
import unittest
from datetime import datetime, timedelta

import yayin_vakti
from deneme_duzeni import PLATFORM_METNI, Atolye


class Takvim(unittest.TestCase):
    def ac(self, *konular):
        a = Atolye(sosyal=True)
        a.__enter__()
        self.addCleanup(a.__exit__)
        a.hesap('x', 'threads')
        for konu in konular:
            a.api('/api/karakter-akisi', {'action': 'generate', 'topic': konu, 'platforms': ['X', 'Threads'], 'use_ai': True})
        for card in self.kartlar(a):
            self.onayla(a, card)
        self.assertEqual({s for _, s, _ in self.yayin(a)}, {'Planlandı'} if konular else set())
        return a

    def onayla(self, a, card):
        out = a.api('/api/karakter-akisi', {'action': 'decide', 'id': card['id'], 'decision': 'approve', 'texts': {p['id']: p['body'] for p in card['posts']}})
        self.assertNotIn('hata', out, out)

    def kartlar(self, a):
        return [c for c in a.api('/api/karakter-akisi')['cards'] if c['topic'] in ('Yağmur', 'Çay')]  # Meczup'un o gün kendi yazdığı kart karışmasın

    def yayin(self, a):
        return a.oku("SELECT platform,status,body FROM publication WHERE status!='İptal edildi' ORDER BY title,platform")

    def isler(self, a):
        return a.oku('SELECT COUNT(*) FROM hierarchy_chains')[0][0]

    def soyle(self, a, said):
        reply = a.soyle(said).get('reply', '')
        print(f'> {said}\n  < {reply}\n')
        return reply

    def test_iptal_dugmesi_karti_metniyle_onaya_getirir(self):
        a = self.ac('Yağmur')
        [(pub,)] = a.oku("SELECT id FROM publication WHERE platform='X'")
        out = a.api('/api/yayin-karar', {'id': pub, 'action': 'cancel'})
        self.assertIn('onayına döndü', out.get('mesaj', ''), out)
        [card] = self.kartlar(a)
        self.assertEqual([(p['platform'], p['body']) for p in card['posts']], [('X', PLATFORM_METNI['X'])])
        self.assertEqual([r[0] for r in self.yayin(a)], ['Threads'])  # ötekine dokunulmadı
        card['posts'][0]['body'] = 'Yağmur camda söz arar.'
        self.onayla(a, card)
        self.assertEqual({r[0]: r[2] for r in self.yayin(a)}['X'], 'Yağmur camda söz arar.')

    def test_meczup_takvimdekini_metniyle_bilir(self):
        a = self.ac('Yağmur')
        self.soyle(a, 'bu paylaşımı sence nasıl karşılarlar, ne düşünüyorsun?')
        self.assertTrue([p for p in a.istemler('takvimdekiler') if PLATFORM_METNI['X'] in p])
        for soz in ('takvimde ne var?', 'takvimde planlanan paylaşımın içeriğini görebiliyor musun?', 'planlanan paylaşımı göster'):
            reply = self.soyle(a, soz)
            self.assertIn(PLATFORM_METNI['X'], reply, soz)
            self.assertIn(PLATFORM_METNI['Threads'], reply, soz)
        self.assertEqual(self.isler(a), 0)

    def test_sozle_iptal(self):
        for soz in ('planlanan paylaşımı iptal et', 'takvimdeki yağmur paylaşımını iptal et', 'yağmur paylaşımını takvimden çıkar', 'onayladığım paylaşımı geri al',
                    'yağmur paylaşımının onayını geri al'):
            with self.subTest(soz):
                a = self.ac('Yağmur')
                a.soyle('bugün hava çok güzel')
                reply = self.soyle(a, soz)
                self.assertEqual((self.isler(a), self.yayin(a)), (0, []), soz)
                self.assertIn('takvimden çektim', reply)
                self.assertEqual({p['platform'] for p in self.kartlar(a)[0]['posts']}, {'X', 'Threads'})
                self.soyle(a, 'tamam')  # çekildikten sonraki "tamam" yayın onayı değildir
                self.assertEqual(self.yayin(a), [])

    def test_bir_platform_ve_hangisi(self):
        a = self.ac('Yağmur', 'Çay')
        a.soyle('bugün hava çok güzel')
        self.assertIn('?', self.soyle(a, 'planlanan paylaşımı iptal et'))
        self.assertEqual(len(self.yayin(a)), 4)
        self.assertIn('takvimden çektim', self.soyle(a, 'çay olan'))
        self.assertEqual({r[0] for r in a.oku("SELECT title FROM publication WHERE status='Planlandı'")}, {r[0] for r in a.oku(
            "SELECT title FROM character_posts WHERE topic='Yağmur'")})
        self.soyle(a, 'takvimdeki yağmur paylaşımından Threads’i çıkar')
        self.assertEqual([r[:2] for r in self.yayin(a)], [('X', 'Planlandı')])

    def test_metni_ve_saati_degisir(self):
        a = self.ac('Yağmur')
        a.soyle('bugün hava çok güzel')
        a.gemini.metin = lambda istem: 'X için kısa söz.' if 'kısalt' in istem else 'YANLIŞ'
        reply = self.soyle(a, 'takvimdeki yağmur paylaşımının X metnini kısalt')
        self.assertIn('X için kısa söz.', reply)
        self.assertIn('Böyle paylaşayım mı?', reply)
        self.assertEqual([r[0] for r in self.yayin(a)], ['Threads'])  # onaylanmamış yeni metin takvimde durmaz
        self.soyle(a, 'evet')
        self.assertEqual({r[0]: r[2] for r in self.yayin(a)}, {'X': 'X için kısa söz.', 'Threads': PLATFORM_METNI['Threads']})
        yarin = datetime.now(yayin_vakti.TR) + timedelta(days=1)
        self.assertIn('21:00', self.soyle(a, 'takvimdeki paylaşımı yarın akşam 9’a al'))
        self.assertEqual({(datetime.fromisoformat(d).astimezone(yayin_vakti.TR).day, datetime.fromisoformat(d).astimezone(yayin_vakti.TR).hour)
                          for d, in a.oku("SELECT due FROM publication WHERE status='Planlandı'")}, {(yarin.day, 21)})
        self.soyle(a, 'takvimdeki paylaşımı geri al')
        self.soyle(a, 'yağmur paylaşımını göster')
        self.assertIn(f'{yarin.day} ', self.soyle(a, 'yarın sabah 10’da paylaş'))  # onay bekleyen kartın saati de sözle (K2)
        self.soyle(a, 'evet')
        self.assertEqual({datetime.fromisoformat(d).astimezone(yayin_vakti.TR).hour for d, in a.oku("SELECT due FROM publication WHERE status='Planlandı'")}, {10})
        self.assertEqual(self.isler(a), 0)

    def test_isten_giden_paylasim_da_ayni(self):
        a = self.ac()
        a.ver('Kuş evleri üzerine kısa bir yazı yaz')
        self.soyle(a, 'kuş evleri yazısını yarın akşam 8’de paylaş')
        self.soyle(a, 'evet')
        self.assertEqual({r[1] for r in self.yayin(a)}, {'Planlandı'})
        a.soyle('bugün hava çok güzel')
        n = self.isler(a)
        a.gemini.platform = lambda p, istem: f'{p} için kısa söz.' if 'daha kısa' in istem else 'YANLIŞ'
        self.assertIn('Threads için kısa söz.', self.soyle(a, 'takvimdeki Threads paylaşımı daha kısa olsun'))
        self.assertEqual({r[0]: r[1] for r in self.yayin(a)}, {'X': 'Planlandı', 'Threads': 'Onay bekliyor'})
        self.assertIn('20:00', self.soyle(a, 'evet'))
        self.assertEqual({r[0]: r[1:] for r in self.yayin(a)}['Threads'], ('Planlandı', 'Threads için kısa söz.'))
        a.soyle('bugün hava çok güzel')
        self.assertIn('takvimden çektim', self.soyle(a, 'planlanan paylaşımı iptal et'))
        self.assertNotIn('Planlandı', {r[1] for r in self.yayin(a)})
        self.assertEqual(self.isler(a), n)
        [(pub,)] = a.oku("SELECT id FROM publication WHERE platform='X'")  # ikinci iptal gerçekten kaldırır
        a.api('/api/yayin-karar', {'id': pub, 'action': 'cancel'})
        self.assertEqual([r[0] for r in self.yayin(a)], ['Threads'])

    def test_takvim_bosken_ve_baska_soz(self):
        a = self.ac()
        self.assertIn('bekleyen bir paylaşım yok', self.soyle(a, 'planlanan paylaşımı iptal et'))
        self.assertEqual(self.isler(a), 0)
        b = self.ac('Yağmur')
        b.soyle('bugün hava çok güzel')
        for soz in ('yarın toplantıyı iptal et', 'yağmur üzerine kısa bir yazı yaz', 'içerik takvimi hazırla'):
            self.soyle(b, soz)
            self.assertEqual({r[1] for r in self.yayin(b)}, {'Planlandı'}, soz)


if __name__ == '__main__':
    unittest.main()
