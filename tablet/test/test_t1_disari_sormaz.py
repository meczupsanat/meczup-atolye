"""Tur 1, madde 4 (G21): Atölye'nin kendi durumu, onaylar ve az önceki sohbet dış kaynakta aranmaz.

Sahip "Hala cevap vermiyor mu model" ve "Kaç onay bekliyor?" dediğinde Meczup ansiklopediye bakıyor, cevabın altına "Buna kaynak
bulamadım" yazıyordu."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'sunucu')]
import atolye
import cevap_sirasi
import modelsiz

BIZIM = ('Hala cevap vermiyor mu model', 'Kaç onay bekliyor?', 'Model neden cevap vermiyor?', 'Gemini çalışıyor mu?', 'Onay bekleyen var mı?',
         'Onaylanacak bir şey kaldı mı?', 'Kota doldu mu?', 'Az önce ne oldu?', 'Demin neden durdu?', 'Bağlantı koptu mu?', 'İnternet var mı?',
         'Yedek alındı mı?', 'Bu gece yedek alındı mı?', 'Bildirimler neden gelmiyor?', 'Son cevap neden kesildi?', 'Model hangisi şu an?',
         'Uygulama neden yavaş?', 'Helium bağlı mı?', 'Kaç kart bekliyor?', 'Hangi model kullanılıyor?', 'Neden cevap gelmiyor?')
GENEL = ('Dil modeli nedir?', 'Noter onayı nedir?', 'Kuraklık nedir?', 'Yağmur neden yağar?', 'Kuantum bilgisayarı nasıl çalışır?', 'İnternet nedir?',
         'İnternet nasıl çalışır?', 'Helyum balonu neden uçar?', 'Barış Manço kimdir?', 'Matbaa ne zaman bulundu?', 'Uçak neden düşmez?',
         'Güneş enerjisi modeli nasıl çalışır?', 'Yapay zekâ modeli nedir?', 'Onay mührü ne zaman bulundu?', 'Kart oyunları nasıl ortaya çıktı?',
         'Türkiye hâlâ NATO üyesi mi?', 'Telif onayı nasıl alınır?', 'Yedek parça nedir?', 'Kota sistemi nedir?')


class DisariSormaz(unittest.TestCase):
    def setUp(self):
        data = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.multiple(atolye, DB=data / 'atolye.sqlite3', API_KEY=''))
        atolye.initialize()
        self.aranan = []
        self.enterContext(patch.object(cevap_sirasi.Arama, 'bekle', lambda a, *isler: (self.aranan.append(isler), setattr(a, 'arandi', True))))

    def test_bizim_soru_disari_cikmaz_ve_kaynak_satiri_almaz(self):
        kalan = []
        for said in BIZIM:
            self.aranan.clear()
            found = cevap_sirasi.once(atolye.database, said)
            shown = found['metin'] if found and found['metin'] else cevap_sirasi.kaynakla('Cevap.', found)[0]
            if self.aranan or cevap_sirasi.kaynaksiz_mi(shown):
                kalan.append(said)
        self.assertEqual(kalan, [])

    def test_genel_soru_yine_aranir(self):
        with atolye.database() as db:
            self.assertEqual([s for s in GENEL if not modelsiz._genel(db, s, acik=True)], [])

    def test_onay_ve_model_sorusunun_cevabi_kayittan_gelir(self):
        self.assertIn('onay', cevap_sirasi.once(atolye.database, 'Kaç onay bekliyor?')['metin'].lower())
        said = cevap_sirasi.once(atolye.database, 'Hala cevap vermiyor mu model')['metin']
        self.assertIn('model', said.lower())
        self.assertNotIn('kaynak', said.lower())


if __name__ == '__main__':
    unittest.main()
