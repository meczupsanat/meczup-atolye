"""Açık not 60 (ADR-043): paylaşım kartı sohbetten de yönetilir. Sohbet de Bugün de aynı kaydı kullanır; onaydan önce son metinler
sohbette gösterilir, evet yalnız onların hemen ardından sayılır; hangi kart olduğu belli değilse Meczup sorar."""
import unittest

import atolye
import character_engine
import chain_keeper
import deneme_duzeni
import kart_sohbet
import test_yer_secimi
from deneme_duzeni import Atolye
from test_yer_secimi import BIRKAC, SOZLER, TEK, acik, bagla, tara

KISA = 'Gece açık tek yer çay ocağı mı?'


class Sohbetten(unittest.TestCase):
    def setUp(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)

    def ac(self, a):
        bagla(a, SOZLER)
        tara(a, TEK, BIRKAC)
        self.assertTrue(acik(a, TEK) and acik(a, BIRKAC))

    def de(self, a, message):
        reply = a.soyle(message).get('reply', '')
        print(f'  Sahip: {message}\n  Meczup: ' + reply.replace('\n', '\n          '))
        return reply

    def yayin(self, a):
        return sorted(a.oku('SELECT platform,body FROM publication'))

    def test_yer_cikar_metni_duzelt_onayla_reddet(self):
        with Atolye(ag=True, sosyal=True) as a:
            self.ac(a)
            print()
            reply = self.de(a, 'kütüphane paylaşımından Threads’i çıkar')
            self.assertEqual(a.oku('SELECT COUNT(*) FROM hierarchy_chains')[0][0], 0)  # eskiden yeni iş açıyordu
            self.assertEqual({p['platform'] for p in acik(a, BIRKAC)['posts']}, {'X', 'Instagram'})  # Bugün'deki kart da aynı
            self.assertIn(SOZLER[BIRKAC]['X'][1], reply)
            self.assertIn(SOZLER[BIRKAC]['Instagram'][1], reply)
            self.assertNotIn(SOZLER[BIRKAC]['Threads'][1], reply)
            self.assertEqual([tuple(r) for r in a.oku('SELECT platform,kaldi FROM yer_dersi')], [('Threads', 0)])  # öğrenmeye sayılır

            a.gemini.platform = lambda platform, _: KISA if platform == 'X' else 'olmaması gereken'
            reply = self.de(a, 'X’inki daha kısa olsun')
            self.assertIn(KISA, reply)
            self.assertIn(SOZLER[BIRKAC]['Instagram'][1], reply)  # ötekine dokunulmaz
            self.assertEqual(self.yayin(a), [])

            self.assertIn('birazdan yayına çıkar', self.de(a, 'evet'))
            self.assertEqual(self.yayin(a), [('Instagram', SOZLER[BIRKAC]['Instagram'][1]), ('X', KISA)])
            self.assertIsNone(acik(a, BIRKAC))

            self.de(a, 'kuantum paylaşımını reddet')
            self.assertIsNone(acik(a, TEK))
            self.assertEqual(len(self.yayin(a)), 2)
            self.assertEqual(a.oku('SELECT COUNT(*) FROM hierarchy_chains')[0][0], 0)

    def test_gosterilmeden_ya_da_araya_soz_girince_onaylanmaz(self):
        with Atolye(ag=True, sosyal=True) as a:
            self.ac(a)
            print()
            self.assertIn(SOZLER[BIRKAC]['Threads'][1], self.de(a, 'kütüphane paylaşımını onayla'))  # önce gösterir
            self.assertEqual(self.yayin(a), [])
            self.de(a, 'bugün hava çok güzel')
            self.de(a, 'evet')  # araya söz girdi
            self.assertEqual(self.yayin(a), [])

            reply = self.de(a, 'paylaşımdan X’i çıkar')  # iki kartta da X var
            self.assertTrue(reply.endswith('?') and 'Kütüphaneler' in reply and 'Kuantum' in reply, reply)
            reply = self.de(a, 'kütüphane olan')
            self.assertEqual({p['platform'] for p in acik(a, BIRKAC)['posts']}, {'Threads', 'Instagram'})
            self.assertEqual({p['platform'] for p in acik(a, TEK)['posts']}, {'X'})

            card = acik(a, BIRKAC)  # gösterdikten sonra metin tabletten değişti
            ids = {p['platform']: p['id'] for p in card['posts']}
            a.gemini.platform = lambda platform, _: 'Tabletten düzeltilen metin.'
            a.api('/api/karakter-akisi', {'action': 'decide', 'id': ids['Threads'], 'decision': 'revise', 'note': 'Threads daha sade olsun'})
            reply = self.de(a, 'paylaş')
            self.assertIn('Tabletten düzeltilen metin.', reply)  # görmediği metin gitmez, yeniden gösterir
            self.assertEqual(self.yayin(a), [])
            self.de(a, 'evet')
            self.assertEqual(self.yayin(a), [('Instagram', SOZLER[BIRKAC]['Instagram'][1]), ('Threads', 'Tabletten düzeltilen metin.')])

            self.assertIn('geri geldi', self.de(a, 'geri al'))  # henüz çıkmadı: takvimden düşer, kart yine onay bekler
            self.assertEqual({p['platform'] for p in acik(a, BIRKAC)['posts']}, {'Threads', 'Instagram'})
            self.assertEqual({r[0] for r in a.oku("SELECT status FROM publication")}, {'İptal edildi'})


class Sozler(test_yer_secimi.KartDuzeni):
    """Zor sözler, sunucusuz. İlk ad: onay bekleyen iki kart (Kütüphaneler: X, Threads, Instagram · Kuantum: X)."""

    def setUp(self):
        super().setUp()
        metin = ('Kuşlar bugün erken döndü.', 'Balkonda çayım soğudu, güldüm kendime.', 'Sokakta tek pencere yanıyor.')
        for no, title, yerler in (('k1', BIRKAC, ('X', 'Threads', 'Instagram')), ('k2', TEK, ('X',))):
            self.haber(no, title, self.model({p: {'soz': f'{p} sözü {no}', 'metin': f'{metin[i]} {no}'} if p in yerler else {'uymuyor': 'yok'}
                                              for i, p in enumerate(('X', 'Threads', 'Instagram'))}, 'haber'))

    def oku(self, soz, gosterilen=True):
        with atolye.database() as db:
            if chain_keeper._has(db, 'anlama_kaydi'):
                db.execute('DELETE FROM anlama_kaydi')
            if gosterilen:
                kart_sohbet._goster(db, {'conversation': 'meczup', 'message': ''}, next(c['id'] for c in kart_sohbet._kartlar(db) if c['title'] == BIRKAC))
            act = kart_sohbet.oku(db, soz) or kart_sohbet.yalin(db, soz)
            return (act['op'], act.get('istek', ''), act.get('kart', {}).get('title', ''), sorted(act['yerler'])) if act and 'yerler' in act else act and (act['op'],)

    def test_adiyla(self):
        for soz, op, yer in (('kütüphane paylaşımından Threads’i ve X’i çıkar', 'çıkar', ['Threads', 'X']), ('kütüphane paylaşımını sil', 'reddet', []),
                             ('kutuphane paylasimindan Threads\'i cikar', 'çıkar', ['Threads']), ('kütüphane paylaşımını paylaşma', 'reddet', []),
                             ('kütüphane haberini X’te paylaş', 'yalnız', ['X']), ('kütüphane paylaşımını hemen paylaş', 'paylaş', []),
                             ('kütüphane paylaşımından Threads’i çıkarır mısın?', 'çıkar', ['Threads']), ('kütüphane paylaşımında ne yazıyor?', 'göster', []),
                             ('kütüphane paylaşımındaki ikinci cümleyi çıkar', 'düzelt', []), ('kütüphane paylaşımından Threads’i çıkarma', 'göster', []),
                             ('kütüphane paylaşımını yarın sabah paylaş', 'zaman', []), ('kütüphane paylaşımından hepsini çıkar', 'reddet', []),
                             ('Threads’i çıkar', 'çıkar', ['Threads'])):
            self.assertEqual(self.oku(soz, False), (op, '', BIRKAC, yer), soz)
        for soz, op in (('paylaşımdan X’i çıkar', 'çıkar'), ('bekleyen paylaşımları göster', 'göster'), ('paylaşımı onayla', 'paylaş'), ('paylaş', 'paylaş'),
                        ('tüm paylaşımları reddet', 'reddet')):
            self.assertEqual(self.oku(soz, False)[:2], ('hangisi', op), soz)
        self.assertEqual(self.oku('balina paylaşımını reddet', False), ('yok',))  # başka karta dokunmaz

    def test_karta_soylenmeyen(self):
        for soz in ('kütüphaneye gittim bugün', 'X için kütüphane paylaşımı hazırla', 'kütüphane üzerine bir yazı yaz', 'kütüphane kartımı iptal et',
                    'kredi kartını iptal et', 'paylaşım takvimini göster', 'Threads hesabımı sil', 'kütüphane paylaşımından Threads’i çıkardım',
                    'annemin paylaşımını gördün mü', 'her gönderide kaynak olsun', 'gece kütüphaneye gitmesin', 'açık iş var mı'):
            self.assertIsNone(self.oku(soz, False), soz)
        for soz in ('bugün hava çok güzel', 'listeye ekmek ekle', 'altın fiyatını göster', 'fotoğraf paylaş', 'bugün kargoyu gönderdim', 'gündem ne',
                    'balık pazarı yazısını düzelt', 'cuma', 'sence X metni nasıl?', 'evet mi hayır mı bilemedim', 'başlıklar hep kısa olsun'):
            self.assertIsNone(self.oku(soz), soz)

    def test_gosterdikten_sonra(self):
        for soz, op, yer in (('evet', 'onay', []), ('tamam paylaş', 'onay', []), ('tamam kalsın', 'bırak', []), ('evet değil', 'bırak', []), ('vazgeç', 'bırak', []),
                             ('evet ama Threads olmasın', 'çıkar', ['Threads']), ('Threads’i çıkar, gerisini paylaş', 'çıkar', ['Threads']),
                             ('yayınla ama Instagram kalsın', 'çıkar', ['Instagram']), ('yalnız X’e gitsin', 'yalnız', ['X']), ('Instagram', 'yalnız mı', ['Instagram']),
                             ('bunu paylaşma', 'reddet', []), ('daha kısa olsun', 'düzelt', []), ('X’teki güzel, Threads’teki olmamış', 'düzelt', ['Threads']),
                             ('Threads’teki son cümleyi çıkar', 'düzelt', ['Threads']), ('Facebook’a da yaz', 'düzelt', ['Facebook']), ('eline sağlık', 'sor', [])):
            self.assertEqual(self.oku(soz), (op, '', BIRKAC, yer), soz)

    def yap(self, soz, model=None):
        with atolye.database() as db:
            act = kart_sohbet.oku(db, soz)
        return kart_sohbet.uygula(atolye.database, act, decide_post=character_engine.decide_post, model_call=model)

    def yerler(self):
        with atolye.database() as db:
            return sorted(next((c['platforms'] for c in kart_sohbet._kartlar(db) if c['title'] == BIRKAC), []))

    def test_yapilan(self):
        self.yap('kütüphane paylaşımından Threads’i çıkar')
        self.assertEqual(self.yerler(), ['Instagram', 'X'])
        self.assertIn('Threads geri geldi', self.yap('geri al'))
        self.assertEqual(self.yerler(), ['Instagram', 'Threads', 'X'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM yer_dersi').fetchone()[0], 0)  # vazgeçilen çıkarma öğrenilmez
        self.assertIn('yeniden yazamadım', self.yap('X’inki daha kısa olsun'))  # model yok: yapmış gibi söylemez
        self.assertIn('**X**\nGece de okuyalım mı?', self.yap('X’inki şöyle olsun: Gece de okuyalım mı?'))  # sahibin kendi sözü, modelsiz
        self.assertIn('Facebook yok', self.yap('Facebook’a da yaz'))
        self.assertIn('Yalnız Instagram mı gitsin?', self.yap('Instagram'))
        self.assertEqual(self.yerler(), ['Instagram', 'Threads', 'X'])  # yalın ad hiçbir şeyi çıkarmaz
        self.yap('evet')
        with atolye.database() as db:
            self.assertEqual([r[0] for r in db.execute('SELECT platform FROM publication')], ['Instagram'])
            db.execute("UPDATE publication SET status='Yayımlandı'")
        self.assertIn('Instagram gönderisi çıkmıştı', self.yap('geri al'))
        self.assertEqual(self.yerler(), ['Threads', 'X'])
        self.yap('kütüphane paylaşımından X’i ve Threads’i çıkar')  # yer kalmadı: reddetmektir
        self.assertEqual(self.yerler(), [])


if __name__ == '__main__':
    unittest.main()
