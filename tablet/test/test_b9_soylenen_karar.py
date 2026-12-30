"""B9'un eki (ADR-034; sahibin kararı, 24 Aralık 2026: "evet, sorsun"): model yokken doğal söylenen karar ("Kıyı'da dublaj
olmasın") kaybolmaz. Model açılınca Meczup "karar olarak ekleyeyim mi?" diye sorar; onaysız kaydetmez, günlük sözü modele
götürmez. Hepsi sohbetten."""
import unittest
from concurrent.futures import ThreadPoolExecutor

import modelsiz
from deneme_duzeni import FREE_KEY, Atolye
from test_a13_emir import SOHBET

KARARLAR = {
    'Kıyı’da dublaj olmasın': '⟦sor|karar|Kıyı|Dublaj olmasın.⟧',
    'Kıyı’da müzik hep piyano olsun': '⟦sor|karar|Kıyı|Müzik hep piyano olsun.⟧',
}


def karar_modeli(said):
    """Modelin taklidi: karar olan söze gizli satır, günlük söze YOK, ötekine düz cevap."""
    return KARARLAR.get(said) or ('YOK' if modelsiz.karar_gibi(said) else 'Olur.')


class SoylenenKarar(unittest.TestCase):
    def kararlar(self, a):
        return [r[0] for r in a.oku("SELECT note FROM memory_decisions WHERE state='active' AND origin!='seed' ORDER BY created")] \
            if a.oku("SELECT 1 FROM sqlite_master WHERE name='memory_decisions'") else []

    def sorular(self, a):
        return [r[0] for r in a.oku("SELECT answer FROM meczup_conversation WHERE model='donus' ORDER BY created")]

    def soyle(self, a, said):
        reply = a.soyle(said)
        self.assertNotIn('hata', reply, f'{said}: {reply}')
        print(f'> {said}\n  < {reply["reply"][:260]}')
        return reply['reply']

    def test_anahtar_gelince_sorar_onaysiz_kaydetmez(self):
        with Atolye(key=False) as a:
            a.gemini.sohbet = karar_modeli
            a.eser('Kıyı')
            self.soyle(a, 'Kıyı’da dublaj olmasın')
            for said in ('bugün hava çok güzel', 'başın sağ olsun', 'çayı demledim'):
                self.soyle(a, said)
            self.assertEqual(self.kararlar(a), [])
            a.key = True
            a.api('/api/gemini-oturum', {'key': FREE_KEY})
            self.assertTrue(a.bekle(lambda: self.sorular(a), 40), 'model açıldı, karar sorulmadı')
            print('Meczup:', self.sorular(a)[0])
            self.assertIn('Kıyı’da dublaj olmasın', self.sorular(a)[0])
            self.assertTrue(self.sorular(a)[0].rstrip().endswith('ekleyeyim mi?'))
            self.assertNotIn('⟦', self.sorular(a)[0])
            self.assertEqual(self.kararlar(a), [])  # onaysız kayıt yok
            self.assertEqual(len(a.istemler('"yeni_mesaj"')), 1)  # günlük söz modele gitmedi
            self.assertIn('Kıyı', self.soyle(a, 'evet'))
            self.assertEqual(self.kararlar(a), ['Dublaj olmasın.'])

    def test_kota_acilinca_tek_tek_sorar_hayir_denen_kaydolmaz(self):
        with Atolye() as a:
            a.gemini.sohbet = karar_modeli
            a.eser('Kıyı')
            a.gemini.status = lambda prompt: 429
            for said in (*KARARLAR, 'kardeşim yarın bize gelsin', 'martılar neden bağırır?'):
                self.soyle(a, said)
            a.gemini.status = None
            self.assertTrue(a.bekle(lambda: any('ekleyeyim mi?' in s for s in self.sorular(a)), 100), 'karar sorulmadı')
            a.bekle(lambda: len(self.sorular(a)) > 2, 8)
            print('Meczup:', *self.sorular(a), sep='\n  ')
            self.assertEqual(sum('ekleyeyim mi?' in s for s in self.sorular(a)), 1)  # cevabı gelmeden ikinciyi sormaz
            self.assertTrue(any('martılar' in s for s in self.sorular(a)))
            self.assertIn('kaydetmedim', self.soyle(a, 'hayır'))
            self.assertTrue(a.bekle(lambda: sum('ekleyeyim mi?' in s for s in self.sorular(a)) == 2, 60), self.sorular(a))
            print('Meczup:', self.sorular(a)[-1])
            self.soyle(a, 'evet')
            self.assertEqual(self.kararlar(a), ['Müzik hep piyano olsun.'])
            a.bekle(lambda: len(self.sorular(a)) > 3, 6)
            self.assertEqual(len(self.sorular(a)), 3)  # "kardeşim gelsin" karar değil: sessiz

    def test_genel_soz_konusulan_esere_yakistirilmaz_bos_ver_kapatir(self):
        with Atolye(key=False) as a:
            a.gemini.sohbet = lambda said: '⟦sor|karar||Her yazıda kaynak belirtilsin.⟧' if 'kaynak' in said else '⟦sor|karar|Kıyı|Kapak mavi olsun.⟧'
            a.eser('Kıyı')
            a.eser('Bozkır')
            self.soyle(a, 'Karar: Kıyı eserinde altyazı beyaz olsun')
            self.soyle(a, 'bundan sonra her yazıda kaynak belirtilsin')
            a.key = True
            a.api('/api/gemini-oturum', {'key': FREE_KEY})
            self.assertTrue(a.bekle(lambda: self.sorular(a), 40))
            print('Meczup:', self.sorular(a)[0])
            self.assertNotIn('Kıyı', self.sorular(a)[0])
            self.assertIn('her yerde geçerli', self.sorular(a)[0])  # ADR-032'nin 3. kuralı: hangi eser diye sorulmaz (ADR-036)
            self.assertIn('bütün işlerde', self.soyle(a, 'evet'))
            self.assertEqual([r[0] for r in a.oku("SELECT ders FROM defter WHERE kimin='meczup' AND durum='gecerli'")], ['Her yazıda kaynak belirtilsin.'])
            a.key = False
            a.api('/api/gemini-oturum', {'key': ''})
            self.soyle(a, 'Kıyı’da kapak mavi olsun')
            a.key = True
            a.api('/api/gemini-oturum', {'key': FREE_KEY})
            self.assertTrue(a.bekle(lambda: len(self.sorular(a)) == 2, 40))
            self.assertIn('kaydetmedim', self.soyle(a, 'boş ver'))
            self.assertEqual(self.kararlar(a), ['Kıyı eserinde altyazı beyaz olsun'])

    def bekleyen(self, a):
        """Bugün'ün ve telefonun Onay'ındaki satırlar."""
        today = [i for i in a.api('/api/bugun')['items'] if i['kind'] == 'owner_need']
        phone = a.api('/api/telefon-ozet')['owner_needs']
        self.assertEqual([i['id'] for i in today], [i['id'] for i in phone])
        return phone

    def test_soru_bugunde_ve_telefonda_da_durur(self):
        """Açık not 33: sahip başka bir şey yazsa da soru Bugün'de ve Onay'da bekler; nereden cevaplanırsa ötekinden kalkar."""
        with Atolye(key=False) as a:
            a.gemini.sohbet = karar_modeli
            a.eser('Kıyı')
            for said in KARARLAR:
                self.soyle(a, said)
            a.key = True
            a.api('/api/gemini-oturum', {'key': FREE_KEY})
            self.assertTrue(a.bekle(lambda: self.sorular(a), 40))
            rows = self.bekleyen(a)
            print('Bugün:', [(r['question'], r['title'], r['apply_label']) for r in rows])
            self.assertEqual(len(rows), 1)
            self.assertIn('Kıyı’da dublaj olmasın', rows[0]['title'])
            self.soyle(a, 'bugün sahilde yürüdüm')  # soruya cevap değil
            self.assertTrue(a.bekle(lambda: len(self.sorular(a)) == 2, 60), 'öteki karar sorulmadı')
            rows = {('dublaj' if 'dublaj' in r['title'] else 'müzik'): r for r in self.bekleyen(a)}
            self.assertEqual(sorted(rows), ['dublaj', 'müzik'])
            with ThreadPoolExecutor(4) as pool:  # telefon ve tablet aynı anda, çift dokunuş: karar bir kez yazılır
                outs = list(pool.map(lambda _: a.api('/api/hiyerarsi-islem', {'action': 'need_reply', 'id': rows['dublaj']['id'], 'decision': 'add', 'answer': ''}), range(4)))
            print('Ekle ×4 →', outs)
            self.assertEqual(sum('Kıyı' in o.get('message', '') for o in outs), 1)
            self.assertEqual(self.kararlar(a), ['Dublaj olmasın.'])
            self.assertIn('geri aldım', self.soyle(a, 'geri al'))  # ekledikten sonra sohbette geri alınır
            self.assertEqual(self.kararlar(a), [])
            out = a.api('/api/hiyerarsi-islem', {'action': 'need_reply', 'id': rows['müzik']['id'], 'decision': 'decline', 'answer': ''})
            self.assertIn('kaydetmedim', out['message'])
            self.assertEqual((self.bekleyen(a), self.kararlar(a)), ([], []))

    def test_eseri_belli_olmayan_soru_bugunden_adiyla_cevaplanir(self):
        with Atolye(key=False) as a:
            a.gemini.sohbet = lambda said: '⟦sor|karar||Kapak mavi olsun.⟧'
            a.eser('Kıyı')
            a.eser('Bozkır')
            self.soyle(a, 'kapak mavi olsun')
            a.key = True
            a.api('/api/gemini-oturum', {'key': FREE_KEY})
            self.assertTrue(a.bekle(lambda: self.sorular(a), 40))
            row = self.bekleyen(a)[0]
            self.assertTrue(row['needs_answer'])
            wrong = a.api('/api/hiyerarsi-islem', {'action': 'need_reply', 'id': row['id'], 'decision': 'answer', 'answer': 'mavi tonda'})
            self.assertIn('hata', wrong)
            self.assertEqual(len(self.bekleyen(a)), 1)  # anlaşılmadı: soru durur
            out = a.api('/api/hiyerarsi-islem', {'action': 'need_reply', 'id': row['id'], 'decision': 'answer', 'answer': 'Bozkır'})
            self.assertIn('Bozkır', out['message'])
            self.assertEqual((self.kararlar(a), self.bekleyen(a)), (['Kapak mavi olsun.'], []))


class Sozler(unittest.TestCase):
    def test_karar_gibi_duran_soz(self):
        for said in (*KARARLAR, 'Kıyı serisinde altyazı kullanılmasın', 'videolar sekiz dakikayı geçmesin', 'kapaklarda yüz gösterilmesin',
                     'bundan sonra her yazı iki paragraf olacak', 'artık cuma günleri paylaşım yapmıyoruz', 'Kıyı on iki bölüm olacak, karar verdim',
                     'hiçbir videoda hazır müzik kullanmayalım', 'her bölümün sonunda şiir okunsun', 'Instagram’da hep kare görsel kullanalım'):
            self.assertTrue(modelsiz.karar_gibi(said), said)

    def test_gunluk_soz_karar_sanilmaz(self):
        for said in (*SOHBET, 'başın sağ olsun', 'geçmiş olsun', 'kolay gelsin', 'Allah razı olsun', 'doğum günün kutlu olsun', 'afiyet olsun',
                     'çok iyisin', 'sen bilirsin', 'bugün yorgunsun galiba', 'dublaj olmasın mı?', 'yarın sahile gidelim', 'akşam yemek yiyelim',
                     'annem yarın gelecek', 'dublaj olmasını istemiyordu', 'her sabah yürüyorum', 'gazetenin basın kartı', 'neyse öyle olsun',
                     'artık çok yorgunum', 'canın sağ olsun', 'yağmur yağacak', 'hep aynı şeyler oluyor', 'yeni yılın mutlu olsun'):
            self.assertFalse(modelsiz.karar_gibi(said), said)


if __name__ == '__main__':
    unittest.main()
