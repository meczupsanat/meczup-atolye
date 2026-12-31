"""31 Aralık 2026 incelemesi, K6: Meczup "paylaşıma verdim" dediği yerde sonucu da söyler: çıktıysa nerede, çıkmadıysa neden. Bir işin ya da
kartın bütün gönderileri tek satırda; aynı haber iki kez gelmez."""
import time
import unittest

from deneme_duzeni import Atolye


class Haber(unittest.TestCase):
    def ac(self):
        a = Atolye(sosyal=True)
        a.__enter__()
        self.addCleanup(a.__exit__)
        a.hesap('x', 'threads')
        a.ver('Kuş evleri üzerine kısa bir yazı yaz')
        return a

    def haberler(self, a):
        return [r[0] for r in a.oku("SELECT answer FROM meczup_conversation WHERE mode='bildirim' AND model='yayin' ORDER BY created")]

    def test_biri_cikar_biri_cikmaz(self):
        a = self.ac()
        a.gemini.ret = lambda yol: 403 if yol == 'x/tweets' else 0
        a.soyle('paylaş')
        a.soyle('evet')
        self.assertTrue(a.bekle(lambda: self.haberler(a), 40), a.oku('SELECT platform,status,result FROM publication'))
        time.sleep(4)
        [text] = self.haberler(a)
        print(text)
        self.assertIn('Kuş evleri', text)
        self.assertIn('Threads’te yayında', text)
        self.assertIn('X’te çıkmadı', text)
        self.assertNotIn('HTTP', text)

    def test_ikisi_de_cikar(self):
        a = self.ac()
        a.soyle('paylaş')
        a.soyle('evet')
        self.assertTrue(a.bekle(lambda: self.haberler(a), 40), a.oku('SELECT platform,status,result FROM publication'))
        time.sleep(4)
        [text] = self.haberler(a)
        print(text)
        self.assertIn('yayında', text)
        self.assertTrue('X' in text and 'Threads' in text and 'çıkmadı' not in text, text)

    def test_kart_da_soyler(self):
        a = self.ac()
        a.api('/api/karakter-akisi', {'action': 'generate', 'topic': 'Yağmur', 'platforms': ['X'], 'use_ai': True})
        [card] = [c for c in a.api('/api/karakter-akisi')['cards'] if c['topic'] == 'Yağmur']
        a.gemini.ret = lambda yol: 403 if yol == 'x/tweets' else 0
        a.api('/api/karakter-akisi', {'action': 'decide', 'id': card['id'], 'decision': 'approve', 'texts': {p['id']: p['body'] for p in card['posts']}})
        a.api('/api/meczup-sohbet', {'mode': 'local', 'message': 'takvimdeki paylaşımı 1 dakika sonra paylaş', 'request_id': 'a' * 32, 'include_shared': True, 'auto_intent': True})
        self.assertTrue(a.bekle(lambda: self.haberler(a), 100), a.oku('SELECT platform,status,due FROM publication'))
        self.assertIn('X’te çıkmadı', self.haberler(a)[0])


if __name__ == '__main__':
    unittest.main()
