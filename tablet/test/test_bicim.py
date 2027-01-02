"""ADR-078: biçimi de Meczup seçer; anket gerçek anket, Instagram'a görsel ve hikâye."""
import json
import unittest
from unittest.mock import patch

import bicim
from deneme_duzeni import FREE_KEY, Atolye, Ekran

ANKET = 'Gece mi yazılır, sabah mı?\n\n- Gece\n- Sabah'
KART = 'SELECT platform,format,body,state FROM character_posts ORDER BY rowid'


class Anket(unittest.TestCase):
    def test_metin_anket_mi(self):
        self.assertEqual(bicim.anket('X', ANKET), ('Gece mi yazılır, sabah mı?', ['Gece', 'Sabah']))
        for yer, metin in (('Instagram', ANKET), ('X', 'Üç şey öğrendim:\n- Sabır\n- Su'), ('X', 'Hangisi?\n- Tek'), ('X', 'Hangisi?\n- Gece\n- gece'),
                           ('Threads', 'Hangisi?\n- ' + 'u' * 26 + '\n- Kısa'), ('X', 'Ne dersin?'), ('X', '')):
            self.assertIsNone(bicim.anket(yer, metin), metin)

    def test_gonderi_govdesi(self):
        self.assertEqual(bicim.x_govdesi(ANKET), {'text': 'Gece mi yazılır, sabah mı?', 'poll': {'options': ['Gece', 'Sabah'], 'duration_minutes': 1440}})
        self.assertEqual(bicim.x_govdesi('Düz söz.'), {'text': 'Düz söz.'})
        self.assertEqual(json.loads(bicim.threads_alanlari(ANKET)['poll_attachment']), {'option_a': 'Gece', 'option_b': 'Sabah'})

    def test_yeniden_yazilan_ankette_secenek_dusmez(self):
        self.assertEqual(bicim.koru('X', ANKET, 'Sen ne zaman yazarsın?'), 'Sen ne zaman yazarsın?\n\n- Gece\n- Sabah')
        self.assertEqual(bicim.koru('X', 'Düz söz.', 'Yeni söz.'), 'Yeni söz.')

    def test_bozuk_secim_duz_yazi_olur(self):
        for secenek in (None, 'Gece', ['Tek'], ['x' * 40, 'Kısa']):
            metin, bicimler = bicim.uygula({'X': 'Gece mi?'}, {'X': 'anket'}, {'X': secenek})
            self.assertEqual((metin, bicimler), ({'X': 'Gece mi?'}, {}))


class Kart(unittest.TestCase):
    """Meczup'un kendi kartı: gerçek sunucu, taklit model ve platformlar; FFmpeg'siz cihaz (tablet)."""
    yol = patch.dict('os.environ', {'PATH': '/nonexistent'})

    def kart(self, a):
        self.assertTrue(a.bekle(lambda: a.oku(KART), 90), 'kart açılmadı')
        return a.oku(KART), a.api('/api/karakter-akisi')['cards'][0]

    def onayla(self, a, kart):
        a.api('/api/karakter-akisi', {'action': 'decide', 'id': kart['id'], 'decision': 'approve', 'texts': {p['id']: p['body'] for p in kart['posts']}})
        a.yaz("UPDATE publication SET due=strftime('%Y-%m-%dT%H:%M:%S.000000+00:00','now') WHERE status='Planlandı'")

    def test_meczup_anketi_secer_gercek_anket_cikar(self):
        with Atolye(sosyal=True, key=False) as a:  # model en son bağlanır: kart, iki hesap bağlanırken araya girip yalnız X için açılmasın
            a.gemini.platform = lambda p, istem: {'soz': f'{p} için merak ettim', 'metin': 'Gece mi yazılır, sabah mı?' if p == 'X' else 'Hangi saatte yazıyorsunuz?',
                                                        'bicim': 'anket', 'secenekler': ['Gece', 'Sabah']}
            a.hesap('x', 'threads')
            a.api('/api/gemini-oturum', {'key': FREE_KEY})
            a.yaz('DELETE FROM character_post_waits')  # modelsizken denendiyse on dakika beklemesin
            rows, kart = self.kart(a)
            self.assertEqual([(r[0], r[1], r[3]) for r in rows], [('X', 'anket', 'pending_approval'), ('Threads', 'anket', 'pending_approval')])
            self.assertIn('Anket', kart['posts'][0]['bicim_etiketi'])
            self.assertIn('BİÇİMİ DE SEN SEÇ', a.istemler('"soz"')[-1])
            self.onayla(a, kart)
            self.assertTrue(a.bekle(lambda: len(a.gemini.yayinlar) == 2, 60), a.oku('SELECT platform,status,result FROM publication'))
            x = next(b for p, b in a.gemini.gonderiler if p == 'x/tweets')
            self.assertEqual((x['text'], x['poll']['options']), ('Gece mi yazılır, sabah mı?', ['Gece', 'Sabah']))
            t = next(b for p, b in a.gemini.gonderiler if p.endswith('/threads'))
            self.assertEqual(json.loads(t['poll_attachment']), {'option_a': 'Gece', 'option_b': 'Sabah'})

    def test_tablette_instagrama_gorsel_gider(self):
        with self.yol, Atolye(sosyal=True) as a:
            a.gemini.izinler = ['instagram_basic', 'pages_manage_posts']
            a.gemini.platform = lambda p, istem: {'soz': 'bir taş', 'metin': 'Kıyıda tek başına duran taş kule.', 'bicim': 'gorsel'}
            a.hesap('instagram', sayfa='77')
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM social_accounts WHERE scopes LIKE '%pages_manage_posts%'"), 90), 'Meta izinleri okunmadı')
            with Ekran(a) as ekran:
                rows, kart = self.kart(a)
                self.assertEqual(rows[0][:2], ('Instagram', 'alinti_karti'))
                self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM character_posts WHERE media_kind='jpeg'"), 60), 'görsel çizilmedi')
                kart = a.api('/api/karakter-akisi')['cards'][0]
                kart['posts'][0]['body'] = 'Kıyıda tek başına duran taş kule.\nKim dizdi?'  # sahip onaylarken düzeltir
                self.onayla(a, kart)
                self.assertEqual(a.oku('SELECT mode FROM publication'), [('instagram_gorsel',)])
                self.assertTrue(a.bekle(lambda: len(a.oku("SELECT 1 FROM cizim_istek WHERE state='cizildi'")) == 2, 60), 'düzeltilen söz yeniden çizilmedi')
                a.yaz("UPDATE publication SET due=strftime('%Y-%m-%dT%H:%M:%S.000000+00:00','now') WHERE status='Planlandı'")  # erteleme geçti
                self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM publication WHERE status='Yayımlandı'"), 90), a.oku('SELECT status,result FROM publication'))
            son = ekran.kareler[-1]
            self.assertEqual((son['en'], son['boy'], son['kart']['yalin'], son['kart']['metin']), (1080, 1350, True, 'Kıyıda tek başına duran taş kule. Kim dizdi?'))
            media = next(b for p, b in a.gemini.gonderiler if p.endswith('/media'))
            self.assertEqual(media, {'image_url': 'https://scontent.fbcdn.net/gorsel.jpg', 'caption': 'Kıyıda tek başına duran taş kule.\nKim dizdi?'})

    def test_hikaye_ve_soru_kutusu(self):
        with self.yol, Atolye(sosyal=True) as a:
            a.gemini.izinler = ['pages_manage_posts']
            a.gemini.platform = lambda p, istem: {'soz': 'sorayım', 'metin': 'En son hangi kitaba ağladın?', 'bicim': 'soru'}
            a.hesap('instagram', sayfa='77')
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM social_accounts WHERE scopes!=''"), 90))
            with Ekran(a):
                _, kart = self.kart(a)
                self.assertIn('soru kutusunu', kart['posts'][0]['bicim_etiketi'])
                self.onayla(a, kart)
                self.assertEqual(a.oku('SELECT mode FROM publication'), [('manual',)])  # çıkartma dışarıdan eklenemez

    def test_izin_yoksa_instagram_aday_degil(self):
        with self.yol, Atolye(sosyal=True) as a:
            a.gemini.platform = lambda p, istem: {'soz': f'{p} sözü', 'metin': f'{p} için düz bir söz.', 'bicim': 'yazi'}
            a.hesap('x', 'instagram', sayfa='77')
            rows, _ = self.kart(a)
            self.assertEqual([r[:2] for r in rows], [('X', 'kisa_fikir')])


class Soyleyince(unittest.TestCase):
    def hemen(self, a):
        """İki dakikalık erteleme beklenmez."""
        a.yaz("UPDATE publication SET due=strftime('%Y-%m-%dT%H:%M:%S.000000+00:00','now') WHERE status='Planlandı'")
        return a.oku("SELECT 1 FROM publication WHERE status='Yayımlandı'")

    def test_yazi_instagramda_paylas_denince_gorseliyle_cikar(self):
        uzun = 'Bir kitap iki kere satılır: ilkinde alınır, ikincisinde bulunur. ' + 'Çarşının sonundaki dükkânda raflar tavana kadar çıkar. ' * 6 + '#sahaf'
        with patch.dict('os.environ', {'PATH': '/nonexistent'}), Atolye(sosyal=True, kural=True) as a:
            a.gemini.izinler, a.gemini.metin = ['pages_manage_posts'], lambda p: uzun
            a.hesap('instagram', sayfa='77')
            a.yaz("UPDATE social_accounts SET scopes='pages_manage_posts'")
            with Ekran(a) as ekran:
                a.soyle('Sahaf çarşısı için kısa bir tanıtım yazısı yaz')
                self.assertTrue(a.bekle(lambda: a.oku('SELECT 1 FROM chain_results'), 120))
                cevap = a.soyle('Instagram’da paylaş')['reply']
                print(cevap)
                self.assertIn('görselini ben çiziyorum', cevap)
                self.assertEqual(a.oku('SELECT mode FROM publication'), [('instagram_gorsel',)])
                self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM cizim_istek WHERE tur='kart' AND state='cizildi'"), 60))
                self.assertTrue(a.bekle(lambda: self.hemen(a), 60), a.oku('SELECT status,result FROM publication'))
            soz = next((k['kart']['metin'] for k in ekran.kareler if k['kart']['metin'].startswith('Bir kitap iki kere satılır')), '')  # Meczup'un kendi kartı da çizilir
            self.assertTrue(soz.endswith('.') and len(soz) <= 190 and '#' not in soz, soz)
            self.assertEqual(next(b for p, b in a.gemini.gonderiler if p.endswith('/media'))['caption'], uzun)


class Etkinlik(unittest.TestCase):
    def test_guvenle_gitmez(self):
        with Atolye(sosyal=True) as a:
            a.gemini.platform = lambda p, istem: {'soz': 'çağırıyorum', 'metin': 'Bu cümleyi birlikte tamamlayalım.', 'bicim': 'etkinlik'}
            a.yaz('UPDATE autonomy_settings SET auto_publish_routine_posts=1')
            a.hesap('x')
            self.assertTrue(a.bekle(lambda: a.oku(KART), 90))
            self.assertEqual(a.oku('SELECT format,state FROM character_posts'), [('etkinlik', 'pending_approval')])


if __name__ == '__main__':
    unittest.main()
