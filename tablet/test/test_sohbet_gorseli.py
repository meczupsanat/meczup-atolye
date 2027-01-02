"""31 Aralık 2026 incelemesi, K8 ve K9: sohbete eklenen görseli cevabı veren model görür, okuma isteği iş açmaz; model o an cevap vermezse
sahibin sözü de (yalnız sorusu değil) sırada bekler, model gelince cevaplanır."""
import json
import secrets
import time
import unittest
import urllib.parse
import urllib.request

from deneme_duzeni import Atolye, jpeg


class Gorsel(unittest.TestCase):
    def ac(self, **kw):
        a = Atolye(**kw)
        a.__enter__()
        self.addCleanup(a.__exit__)
        return a

    def ekle(self, a, name='Screenshot_1.jpg', work='', raw=None):
        """Sahibin "Dosya ekle"si (ekrandaki aynı işlem)."""
        request = urllib.request.Request(
            f'http://127.0.0.1:{a.port}/api/eser-dosya?' + urllib.parse.urlencode({'work': work, 'name': name, 'chat_attach': '1', 'request_id': secrets.token_hex(16)}),
            data=raw or jpeg(1200, 800), headers={'Authorization': 'Bearer deneme-kodu', 'Content-Type': 'application/octet-stream'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=30) as reply:
            return json.loads(reply.read())

    def soyle(self, a, said):
        reply = a.soyle(said).get('reply', '')
        print(f'> {said}\n  < {reply}\n')
        return reply

    def test_okuma_istegi_gorseli_gorur_is_acmaz(self):
        a = self.ac()
        work = a.eser('Merhaba Dünya')
        self.ekle(a, work=work)
        a.gemini.sohbet = lambda said: 'Üzerinde “Merhaba Dünya” yazıyor.'
        self.assertIn('Merhaba Dünya', self.soyle(a, 'görseli görüntüleyebiliyorsan üzerindeki yazıyı yaz bana'))
        self.assertEqual([c['gorsel'] for c in a.gemini.calls if "Sen Meczup'sun" in c['prompt']], [1])
        self.assertEqual((a.oku('SELECT title FROM works'), a.oku('SELECT COUNT(*) FROM hierarchy_chains')), ([('Merhaba Dünya',)], [(0,)]))
        self.assertEqual(a.oku("SELECT COUNT(*) FROM meczup_plan_waits")[0][0] if a.oku("SELECT 1 FROM sqlite_master WHERE name='meczup_plan_waits'") else 0, 0)
        self.soyle(a, 'görselde başka ne var, görebiliyor musun?')  # sonraki söz de aynı görsele
        self.assertEqual([c['gorsel'] for c in a.gemini.calls if "Sen Meczup'sun" in c['prompt']], [1, 1])
        self.soyle(a, 'bugün canım biraz sıkkın')  # görselden söz etmeyen söze görsel gitmez
        self.assertEqual([c['gorsel'] for c in a.gemini.calls if "Sen Meczup'sun" in c['prompt']], [1, 1, 0])

    def test_hangi_eser_diye_sorarken_de_okur(self):
        a = self.ac()
        a.eser('Kuş evleri')
        a.eser('Balık pazarı')
        self.assertTrue(self.ekle(a).get('held'))
        self.soyle(a, 'üzerinde ne yazıyor?')
        self.assertEqual([c['gorsel'] for c in a.gemini.calls if "Sen Meczup'sun" in c['prompt']], [1])
        self.assertIn('eklendi', self.soyle(a, 'Kuş evleri'))  # soru yerinde; dosya eserine gider
        self.assertEqual(a.oku('SELECT COUNT(*) FROM assets')[0][0], 1)

    def test_gorselle_verilen_is_gorseli_bilir(self):
        a = self.ac()
        work = a.eser('Balık pazarı')
        self.ekle(a, 'tezgah.jpg', work=work)
        a.gemini.gorsel = lambda istem: 'Tezgâhta iri bir kalkan ve “Taze kalkan 300 TL” tabelası.'
        self.assertTrue(a.ver('bu görsele bakarak balık pazarı üzerine kısa bir yazı yaz')[2])
        yazan = [c['prompt'] for c in a.gemini.calls if 'ajanısın' in c['prompt'][:200]]
        self.assertTrue(yazan and all('Taze kalkan 300 TL' in p and 'tezgah.jpg' in p for p in yazan), yazan[:1])
        self.assertNotIn('kalkan', a.oku('SELECT title FROM works ORDER BY rowid DESC LIMIT 1')[0][0])

    def test_model_yokken_gorsel_bekler(self):
        a = self.ac()
        self.ekle(a, work=a.eser('Merhaba Dünya'))
        a.gemini.status = lambda _: 503
        reply = self.soyle(a, 'üzerindeki yazıyı yaz')
        self.assertIn('cevabını buraya yazarım', reply)
        a.gemini.status, a.gemini.sohbet = None, lambda said: 'Üzerinde “Merhaba Dünya” yazıyor.'
        self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM meczup_conversation WHERE mode='bildirim' AND answer LIKE '%Merhaba Dünya” yazıyor%'"), 100))
        self.assertEqual(a.gemini.calls[-1]['gorsel'], 1)


class Soz(Gorsel):
    test_okuma_istegi_gorseli_gorur_is_acmaz = test_hangi_eser_diye_sorarken_de_okur = None
    test_gorselle_verilen_is_gorseli_bilir = test_model_yokken_gorsel_bekler = None

    def donus(self, a):
        return [r[0] for r in a.oku("SELECT answer FROM meczup_conversation WHERE mode='bildirim' AND answer LIKE '%demiştin%'")]

    def test_cevapsiz_kalan_soze_donulur(self):
        a = self.ac()
        a.gemini.status = lambda _: 503
        reply = self.soyle(a, 'Ben şöyle bir şey düşünmüştüm X için: Merhaba demek görüyorum demektir.')
        self.assertIn('cevabını buraya yazarım', reply)
        self.soyle(a, 'İkinci cümle de şu: Görmek yetmez, durmak gerekir.')
        a.gemini.status = None
        self.assertTrue(a.bekle(lambda: self.donus(a), 100), 'dönülmedi')
        time.sleep(3)
        [tek] = self.donus(a)  # ardı ardına söylenen iki söze tek cevap
        print(tek)
        istem = [c['prompt'] for c in a.gemini.calls if 'demiştin' in c['prompt'] or 'söylemişti' in c['prompt']][-1]
        self.assertIn('Merhaba demek görüyorum demektir', istem)
        self.assertIn('durmak gerekir', istem)

    def test_araya_giren_soz_cevabi_getirir(self):
        a = self.ac()
        a.gemini.status = lambda _: 503
        self.soyle(a, 'Ben şöyle bir şey düşünmüştüm X için: Merhaba demek görüyorum demektir.')
        a.gemini.status = None
        n = len(a.gemini.calls)
        self.soyle(a, '?')
        self.assertTrue(any('CEVABINI BEKLEYEN SÖZÜ' in c['prompt'] and 'görüyorum demektir' in c['prompt'] for c in a.gemini.calls[n:]))
        time.sleep(3)
        self.assertEqual(self.donus(a), [])  # aynı söze ikinci kez dönülmez

    def test_kisa_soze_donulmez(self):
        a = self.ac()
        a.gemini.status = lambda _: 503
        for soz in ('tamam', 'hadi bakalım', 'teşekkürler', 'iyi geceler'):
            self.soyle(a, soz)
        self.assertEqual(a.oku('SELECT COUNT(*) FROM bekleyen_soru')[0][0] if a.oku("SELECT 1 FROM sqlite_master WHERE name='bekleyen_soru'") else 0, 0)


if __name__ == '__main__':
    unittest.main()
