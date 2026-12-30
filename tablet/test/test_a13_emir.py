"""A13: emir kipindeki her iş fiili tanınır; kural emin değilse zaten yapılan sohbet çağrısında modele sorulur,
model "iş" derse Meczup sahibe sorar, cevabını öğrenir. Günlük söz iş başlatmaz. Hepsi sohbetten."""
import sys
import unittest

from deneme_duzeni import SERVER, Atolye

sys.path.insert(0, str(SERVER))
import anlama

EMIRLER = (
    'sokak kedileri yazısını kısalt', 'kedi yazısını İngilizceye çevir', 'kedi yazısına bir paragraf ekle',
    'deniz feneri klibini yeniden kurgula', 'altın raporunu güncelle', 'otelleri fiyatına göre sırala',
    'bu ayın giderlerini hesapla', 'iki telefonu karşılaştır', 'bana üç kitap öner', 'lokum tarifini anlat',
    'yarın toplantıyı hatırlat', 'kargo firmalarını listele', 'geçen haftaki yazıyı göster',
    'logo için üç seçenek sun', 'videoya altyazı çıkar', 'X’te bugünkü gündeme bir şey yaz', 'müşteriye cevap yaz',
    'kapağı yeniden çiz', 'şarkıyı tekrar üret', 'afişi mavi yap', 'sözleşmeyi incele', 'faturayı kontrol et',
    'gelen postaları özetle', 'dolar kaç lira söyle', 'web sitesi tasarla', 'bir hikâye uydur', 'metni sadeleştir',
    'yazıyı böl', 'videoyu kes', 'gönderiyi yarın akşama planla', 'ürün fotoğrafını düzenle', 'anket hazırla',
    'slogan bul', 'bülteni gönder', 'etkinlikleri takip et', 'rakipleri araştır', 'kitabı mizanpajla',
    'şiiri bestele', 'podcast için sorular çıkar', 'bütçeyi ayarla',
)
SOHBET = (
    'bu yaz çok sıcak', 'en sevdiğim mevsim yaz', 'annem gazeteyi okur', 'canım sıkkın', 'yarın arabayla',
    'toplantıyı erteledik', 'keşke raporu bitirsem', 'filmi izlerken uyumuşum', 'yemeği annem yaptı',
    'bugün doğum günüm', 'raporu hazırlama', 'bence güzel fikir', 'akşam yemeğinde et vardı', 'kardeşim yeni bir ev aldı',
)

AJANA = ('Aşure tarifini Yazar yazsın', 'Çini afişini Ressam hazırlasın', 'Yazar bir masal yazsın', 'Editör metni düzeltsin', 'Araştırmacı kargo fiyatlarını araştırsın',
         'Sosyal Medya Koordinatörü haftalık takvim hazırlasın', 'Şair annem için bir şiir yazsın', 'takvimi Meczup hazırlasın', 'Yazı Atölyesi bülteni hazırlasın')
BASKASINA = ('Yazarlar ne güzel yazıyor', 'Kardeşim ödevini yazsın da gelsin', 'annem yazsın', 'yazar bunu yazmasın', 'ressam arkadaşım resmi çizsin', 'bu romanı hangi yazar yazsın',
             'bir ressam duvarı boyasın', 'Yazar gelsin', 'çocuklar resim yapsın', 'şair ne desin')


class Emir(unittest.TestCase):
    def son(self, a):
        """Son sohbet turunun bağlı olduğu iş satırı: (niyet, durum) ya da None."""
        rows = a.oku('SELECT l.intent,l.state FROM meczup_chat_launches l JOIN (SELECT id FROM meczup_conversation '
                     "WHERE mode!='bildirim' ORDER BY created DESC,rowid DESC LIMIT 1) t ON t.id=l.turn")
        return rows[0] if rows else None

    def test_kirk_gunluk_emir(self):
        with Atolye() as a:
            a.gemini.niyet = lambda message: 'iş' if message in EMIRLER else ''
            kural, model, olmadi = [], [], []
            for message in EMIRLER:
                asked = len(a.istemler('⟦istek|'))
                reply = a.soyle(message)
                self.assertNotIn('hata', reply, message)
                row = self.son(a)
                if len(a.istemler('⟦istek|')) > asked and (row or reply['reply'].rstrip().endswith('?')):
                    model.append(message)
                elif row or reply['reply'].rstrip().endswith('?'):
                    kural.append(message)
                else:
                    olmadi.append(message)
            print(f'kural tanıdı {len(kural)}, modele sordu {len(model)}, tanınmadı {len(olmadi)}')
            print('modele sorulan:', ' · '.join(model))
            self.assertEqual(olmadi, [])
            self.assertGreaterEqual(len(kural), 30, model)

    def test_ajana_soylenen_emir(self):
        """"Aşure tarifini Yazar yazsın": emir Meczup'a, işi yapacak olan adıyla söylenmiş. Başka biri için söylenen söz iş değildir."""
        for message in AJANA:
            self.assertEqual(anlama.is_emri(message), 'kesin', message)
        for message in BASKASINA:
            self.assertNotEqual(anlama.is_emri(message), 'kesin', message)
        with Atolye() as a:
            reply, _, done = a.ver(AJANA[0])
            print(f'> {AJANA[0]}\n  <', reply['reply'])
            self.assertTrue(done)
            self.assertTrue([p for p in a.istemler('Aşure') if 'Yazar ajanısın' in p[:200]])
            self.assertIn('“Aşure tarifini” adını verdim', reply['reply'])
            for message in BASKASINA:
                a.soyle(message)
            self.assertEqual(a.oku('SELECT COUNT(*) FROM works')[0][0], 1)

    def test_gunluk_soz_is_baslatmaz(self):
        with Atolye() as a:
            for message in SOHBET:
                with self.subTest(message):
                    self.assertNotIn('hata', a.soyle(message), message)
                    self.assertIsNone(self.son(a), message)
            self.assertEqual(a.oku('SELECT COUNT(*) FROM works')[0][0], 0)

    def test_sorar_ve_ogrenir(self):
        with Atolye() as a:
            a.gemini.niyet = lambda message: 'iş' if message.endswith('bul') else ''
            reply = a.soyle('lokum için slogan bul')['reply']
            self.assertTrue(reply.rstrip().endswith('?'), reply)
            self.assertEqual(self.son(a), ('ask', 'offered'))
            self.assertTrue(a.ver('evet')[2], 'iş başlamadı')
            asked = len(a.istemler('⟦istek|'))
            reply, _, done = a.ver('çay için isim bul')  # aynı fiil: artık sormaz, modele de danışmaz
            print('> çay için isim bul\n  <', reply['reply'][:160])
            self.assertTrue(done, reply)
            self.assertEqual(len(a.istemler('⟦istek|')), asked)
            # "Onu demedim": başlattığı işi geri alır, aynı sözü bir daha iş saymaz.
            a.soyle('kahve için isim bul')
            reply = a.soyle('onu demedim')['reply']
            print('> onu demedim\n  <', reply[:160])
            self.assertIn('Yanlış anlamışım', reply)
            a.gemini.niyet = None
            a.soyle('kahve için isim bul')
            self.assertIsNone(self.son(a))


if __name__ == '__main__':
    unittest.main()
