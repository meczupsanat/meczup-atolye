"""B8'in kuralı (ADR-030, 1 ve 4): önce odanın kendi aracı ve kaydı, yetmezse model. Kaydı istemekten ibaret iş modelsiz
yapılır; yorum isteyen iş modele gider. Görsel kısmı (açık arşiv, çizim) 6. adımdadır."""
import unittest
from unittest.mock import patch

import atolye
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye
from test_b10_oda_verisi import kayitlar


class OnceKendiAraci(unittest.TestCase):
    def soyle(self, a, said):
        n = len(a.gemini.calls)
        reply = a.soyle(said).get('reply', '')
        calls = len([c for c in a.gemini.calls[n:] if any(m in c['prompt'] for m in ('"yeni_mesaj"', 'açılmayanlar', 'ajanısın'))])
        print(f'> {said} · model çağrısı {calls}\n{reply[:600]}\n')
        return reply, calls

    def test_kaydi_istemek_modele_gitmez_yorum_gider(self):
        with Atolye() as a:
            kayitlar(a)
            for said, marks in (('Bekleyen tahsilatları listele', ('Pelikan Otel', '7.777 TL', 'Muhasebe kaydı')),
                                ('Bu ayın giderlerini listele', ('Matbaa kapağı', 'Toplam: 1.847,50 TL')),
                                ('Foto Yakamoz ödemesini göster', ('2.500 TL',)),
                                ('Video izlenmelerini listele', ('48.213',)),
                                ('Geçen ayın giderlerini listele', ('Kayıt yok.',))):
                reply, calls = self.soyle(a, said)
                self.assertEqual(calls, 0, said)
                for mark in marks:
                    self.assertIn(mark, reply, said)
            self.assertEqual(len(a.oku('SELECT id FROM works')), 1)  # liste istemek eser açmaz
            n = len(a.istemler('ajanısın'))
            self.assertTrue(a.ver('Bu ayın giderlerini yorumlayan kısa bir yazı yaz')[2])  # kendi konusu var: sormadan yeni iş (ADR-038)
            self.assertEqual(len(a.oku('SELECT id FROM works')), 2)
            asked = a.istemler('ajanısın')[n:]
            self.assertIn('Matbaa kapağı', asked[0])  # yorum modelin, veri odanın

    def is_ver(self, a, goal):
        """Sohbet dışından verilen iş (telefon talimatı, "Meczup'a ver")."""
        n = a.sonuc_sayisi()
        out = a.api('/api/hiyerarsi-islem', {'action': 'launch', 'route': 'meczup', 'brief': goal, 'title': goal, 'work_choice': 'new'})
        self.assertNotIn('hata', out, out)
        self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() > n, 60), goal)
        a.bekle(lambda: not a.oku("SELECT 1 FROM meczup_package_reads WHERE state='pending'"), 20)
        return a.oku("SELECT answer FROM meczup_conversation WHERE model='sonuc' ORDER BY created DESC LIMIT 1")[0][0]

    def test_is_olarak_verilince_de_oda_kendisi_yapar(self):
        with Atolye() as a:
            kayitlar(a)
            shown = self.is_ver(a, 'Bekleyen tahsilatların dökümünü çıkar')
            print(shown)
            self.assertIn('Pelikan Otel', shown)
            self.assertEqual([p for p in a.istemler('tahsilatların dökümünü')], [])  # plan, ajan, denetim, son okuma: hiçbiri
            self.assertEqual(a.oku('SELECT room FROM autonomous_goal_steps'), [('ledger',)])
            self.assertTrue(a.ver('düzelt, her satıra kısa bir hatırlatma cümlesi ekle')[2])  # yazı istenince model, elindeki kayıtla
            self.assertIn('Pelikan Otel', [p for p in a.istemler('hatırlatma cümlesi') if 'ajanısın' in p[:200]][-1])

    def test_model_yokken_de_yapilir(self):
        with Atolye(key=False) as a:
            kayitlar(a)
            self.assertIn('Pelikan Otel', self.soyle(a, 'Bekleyen tahsilatları listele')[0])
            self.assertIn('Matbaa kapağı', self.is_ver(a, 'Giderlerin dökümünü çıkar'))


class Sozler(unittest.TestCase):
    def test_hangi_is_kaydin_kendisidir(self):
        import oda_verisi
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        with atolye.database() as db, patch.object(oda_verisi, '_vadeler', return_value=['Pelikan Otel · 7.777 TL']):
            for said in ('bekleyen tahsilatları listele', 'giderlerin dökümünü çıkar', 'ödemelerin ve tahsilatların listesini hazırla',
                         'geçen ayın giderlerini göster', 'Pelikan tahsilatını göster', 'paylaşım takvimini göster', 'borçlarımızı sırala'):
                self.assertIsNotNone(oda_verisi.kendi_isi(db, said), said)
            for said in ('bu ayın giderlerini yorumla', 'gider raporu hazırla', 'tahsilat için hatırlatma mektubu yaz', 'giderleri azaltacak bir plan hazırla',
                         'gelecek ayın giderlerini listele', 'geçen ayın tahsilatlarını listele', 'altın fiyatlarını yorumla', 'paylaşım takvimi hazırla',
                         'Martı Oteli’nin tahsilatını göster', 'gelir gider özetini çıkar', 'giderleri göster ve otele mektup yaz',
                         'bu yılın en iyi kitaplarını listele', 'kargo firmalarını listele', 'yurt dışı kargo fiyatlarını listele',
                         'giderleri önem sırasına göre sırala', 'kitap ödemelerini nasıl göstersem'):
                self.assertIsNone(oda_verisi.kendi_isi(db, said), said)


if __name__ == '__main__':
    unittest.main()
