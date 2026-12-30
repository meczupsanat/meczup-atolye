"""A1, A2, A3: sonuç beklerken günlük söz ve yeni emir; paylaşma, düzeltme ya da onay sayılmaz. Sonuca gerçekten
söylenen söz yine işler. Kural emin olamayınca model söyler, Meczup sahibe sorar; cevabı ve "onu demedim"i öğrenir.
Hepsi sohbetten: gerçek sunucu, sahibin cümleleri; modelin yerinde taklit durur."""
import sqlite3
import sys
import unittest

from deneme_duzeni import SERVER, Atolye

sys.path.insert(0, str(SERVER))
import anlama
import meczup_intent

STATES = 'SELECT w.title,c.state,c.revision_round FROM hierarchy_chains c JOIN works w ON w.id=c.work ORDER BY c.rowid'
KEDI = 'sokak kedileri üzerine kısa bir yazı yaz'
# Bekleyen işe söylenmemiş sözler: hiçbiri işe dokunmaz.
GUNLUK = (
    'bugün kargoyu gönderdim', 'hikâyeyi kardeşime göndereceğim', 'bugün hava çok güzel',
    'müzik dinlemek harika geldi', 'listeye ekmek ekle', 'adı Deniz olsun', 'bugün daha iyi hissediyorum',
    'biraz bekle, geliyorum',
)
# Yeni emirler: her biri yeni iştir, bekleyen bekler.
YENI = (
    'paylaşım takvimi hazırla', 'yayınların performans raporunu hazırla', 'X için kısa bir gündem paylaşımı hazırla',
    'bu dönemin gelir gider özetini çıkar', 'kış uykusu üzerine bir yazı yaz ve sonuna görsel fikri ekle',
)

# Zor sözler, "sokak kedileri" yazısı beklerken. İstenen: ne yapılacağı · 'sorar' (Meczup adıyla sorar) · 'model'
# (sohbet çağrısında modele sorulur, bir şey yapılmaz) · 'iş' (yeni iş).
ZOR = (
    ('share', ('paylaş', 'hemen paylaş', 'bunu paylaş', "yazıyı X'te paylaş", "harika olmuş, Instagram'da paylaş",
               'yarın akşam paylaş', "bunu yarın sabah 9'da paylaşabilirsin", 'yayınla gitsin')),
    ('sorar', ('paylaşalım', 'paylaşır mısın', 'kardeşimle paylaş', "Ayşe'ye gönder", 'kitabı kardeşime gönder',
               'kapağı paylaş', 'duygularımı paylaş', 'fener yerine deniz yaz', 'toplantının saatini değiştir',
               'saçımı kısalt')),
    ('model', ('dün kargoyu gönderdim, bugün gelir', 'bir fotoğraf paylaş', 'bugün için bir gönderi paylaş',
               'paylaşım güzel olmuş', 'annem bana paylaş dedi', 'sakın paylaşma', 'saçımı kısalttım',
               'onun yerine sinemaya gittim', 'filmi beğenmedim', 'yemek olmamış', 'geçmiş olsun',
               'doğum günün kutlu olsun', 'yarın hava daha iyi olsun', 'bugün hava daha iyi', 'kahve için teşekkürler',
               'arkadaşım teşekkür etti', 'babam sağ olsun çok yardım etti', 'süper bir gün', 'dünkü maç mükemmeldi',
               'manzara harika', 'telefonumdaki resimleri sil', 'tatile gitmekten vazgeçtim', 'içime sindi',
               'çay koyuyorum', 'kediler bugün çok güzel', 'bugun kargoyu gonderdim')),
    ('revise', ('kısalt', 'bunu biraz kısalt', 'yazıyı biraz daha kısalt lütfen', 'kısaltalım', 'daha kısa olsun',
                'daha samimi bir dil olsun', 'girişi değiştir', 'başlığı "Sokağın Sahipleri" olsun', 'kedileri çıkar',
                'Mırmır adında bir kedi ekle', 'araya bir anı ekle', "yazıya İstanbul'u ekle", 'insan yerine kedi yaz',
                'beğenmedim', 'hiç olmamış', 'ikinci paragrafı yeniden yaz', 'baştan yaz', 'bunun özetini çıkar',
                'teşekkürler ama başlığı değiştir', 'üç paragraf olsun', 'girisi degistir')),
    ('approve', ('teşekkür ederim', 'teşekkürler dostum', 'çok teşekkürler Meczup, eline sağlık',
                 'kediler çok güzel anlatılmış, teşekkürler', 'yazı harika olmuş', 'tamam', 'cok guzel olmus tesekkurler')),
    ('delete', ('sil', 'yazıyı sil', 'bunu sil')),
    ('iş', ('yarınki toplantının özetini çıkar', 'altyazı çıkar', 'faturayı güncelle',
            'köprüler üzerine bir yazı yaz, daha kısa olsun', 'bir de çocuklar için bir hikâye yaz, sonuna ders ekle',
            'bülteni hazırla, listeme gönder', 'gelir gider özetini çıkar ve paylaş')),
)


class Taban(unittest.TestCase):
    def ver(self, a, message):
        self.assertTrue(a.ver(message)[2], message + ': sonuç gelmedi')

    def soyle(self, a, message):
        reply = a.soyle(message)
        self.assertNotIn('hata', reply, message)
        print(f'> {message}\n  < {reply["reply"][:200]}')
        return reply['reply']

    def isler(self, a):
        return a.oku(STATES)

    def yayin(self, a):
        return a.oku('SELECT COUNT(*) FROM publication')[0][0]


def anladigi(db, message):
    """Meczup bu sözü nasıl anlıyor? Yalnız okunur, hiçbir şey uygulanmaz."""
    act = (anlama.cevap(db, message) or anlama.karar(db, message, kesin=True) or anlama.karar(db, message))
    if act and act['kind'] != anlama.BELIRSIZ:
        return 'sorar' if act['kind'] == 'sor' else act['kind']
    kind = meczup_intent.classify(message, meczup_intent.works_for(db), defter=anlama.defter(db, message))['kind']
    if kind == 'instruction':
        return 'sorar' if act else 'iş'
    return 'sorar' if kind == 'ask' else 'model' if anlama.niyet_kurali(db, message) else 'sohbet'


class NeIsteniyor(Taban):
    def test_zor_sozler(self):
        with Atolye() as a:
            self.ver(a, KEDI)
            db = sqlite3.connect((a.data / 'atolye.sqlite3').as_uri() + '?mode=ro', uri=True)
            self.addCleanup(db.close)
            db.row_factory = sqlite3.Row
            for want, messages in ZOR:
                for message in messages:
                    with self.subTest(message):
                        self.assertEqual(anladigi(db, message), want, message)

    def test_araya_giren_sohbetten_sonra_tesekkur_ise_degildir(self):
        with Atolye() as a:
            self.ver(a, KEDI)
            self.soyle(a, 'altın bugün ne kadar?')
            before = self.isler(a)
            for message in ('teşekkürler', 'tamam'):  # son cevaba söylendi; yazı beklemeye devam eder
                self.soyle(a, message)
                self.assertEqual(self.isler(a), before, message)
            self.assertIn('kapattım', self.soyle(a, 'teşekkür ederim, yazı çok güzel'))

    def test_model_soyler_meczup_sorar_ve_ogrenir(self):
        with Atolye() as a:
            self.ver(a, KEDI)
            # Model dört eylemi de "yap" dese bile hiçbiri kendiliğinden yapılmaz: sahibe sorulur.
            before = self.isler(a)
            for wish in ('paylaş', 'sil', 'teşekkür', 'düzelt'):
                a.gemini.niyet = lambda message, wish=wish: wish
                self.assertTrue(self.soyle(a, 'çay koyuyorum').rstrip().endswith('?'), wish)
                self.assertEqual((self.isler(a), self.yayin(a)), (before, 0), wish)
                a.gemini.niyet = None
                self.soyle(a, 'kapıya bakıyorum')  # sorulan soru cevapsız kalır, bir şey olmaz
            self.assertEqual((self.isler(a), self.yayin(a)), (before, 0))
            # "Evet" uygular ve öğretir: aynı söz ikinci kez sorulmaz, modele de gitmez.
            a.gemini.niyet = lambda message: 'düzelt'
            self.assertIn('düzelteyim', self.soyle(a, 'girişi fazla uzun buldum'))
            self.assertTrue(a.ver('evet')[2], 'düzeltme gelmedi')
            asked = len(a.istemler('⟦istek|'))
            self.assertIn('düzeltiyorum', self.soyle(a, 'girişi fazla uzun buldum'))
            self.assertEqual(len(a.istemler('⟦istek|')), asked)
            self.assertTrue(a.bekle(lambda: self.isler(a)[0][1:] == ('awaiting_owner_approval', 3)))
            # "Hayır" da öğretir: o söz bir daha sorulmaz.
            a.gemini.niyet = lambda message: 'teşekkür'
            self.assertIn('kapatayım', self.soyle(a, 'bugün içim rahat'))
            self.assertIn('dokunmadım', self.soyle(a, 'hayır'))
            self.assertNotIn('kapatayım', self.soyle(a, 'bugün içim rahat'))
            self.assertEqual(self.isler(a)[0][1], 'awaiting_owner_approval')

    def test_gunluk_soz_bekleyen_ise_dokunmaz(self):
        with Atolye() as a:
            self.ver(a, KEDI)
            before = self.isler(a)
            for message in GUNLUK:
                with self.subTest(message):
                    self.soyle(a, message)
                    self.assertEqual(self.isler(a), before, message)
                    self.assertEqual(self.yayin(a), 0, message)

    def test_yeni_emir_yeni_istir(self):
        for message in YENI:
            with self.subTest(message), Atolye() as a:
                self.ver(a, KEDI)
                before = self.isler(a)
                self.ver(a, message)
                self.assertEqual(self.isler(a)[:1], before, message)
                self.assertEqual(len(self.isler(a)), 2, self.isler(a))
                self.assertEqual(self.yayin(a), 0, message)

    def test_sonuca_soylenen_soz_isler(self):
        with Atolye() as a:
            self.ver(a, KEDI)
            for note in ('biraz daha kısa olsun', 'ikinci paragrafı çıkar', 'sonuna bir soru ekle'):
                self.assertIn('düzeltiyorum', a.soyle(note)['reply'], note)
                rounds = self.isler(a)[0][2]
                self.assertTrue(a.bekle(lambda r=rounds: a.oku('SELECT 1 FROM chain_results WHERE round=?', r)), note)
            self.assertIn('kapattım', self.soyle(a, 'çok güzel olmuş, teşekkürler'))
            self.assertEqual(self.isler(a)[0][1], 'approved')
            self.assertIn('Böyle paylaşayım mı?', self.soyle(a, 'sokak kedileri yazısını paylaş'))  # B7: X'in metni önce gösterilir
            self.assertIn('paylaşıma verdim', self.soyle(a, 'paylaş'))


if __name__ == '__main__':
    unittest.main()
