"""B8'in görsel kısmı ve C8 (ADR-046): "kapak tasarla" deyince Ressam'dan JPEG gelir; sıra kendi kütüphanesi, açık arşiv (yalnız
CC0 / kamu malı, sanat dışı), çizim, en son model. Çizim açık ekranda yapılır; burada ekranın yerinde onu taklit eden bir parça
durur, gerçek çizim ``s17_cizim_browser.cjs``'dedir."""
import contextlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import acik_veri
import atolye
import cizim
import test_workflow_operations as fixtures
from deneme_duzeni import ANSIKLOPEDI, ARSIV, CEVIRI, Atolye, Ekran, jpeg


def a_db(a):
    db = sqlite3.connect((a.data / 'atolye.sqlite3').as_uri() + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    return contextlib.closing(db)


class Sohbetten(unittest.TestCase):
    def soyle(self, a, said):
        reply = a.soyle(said).get('reply', '')
        print(f'> {said}\n  < {reply[:300]!r}')
        return reply

    def sonuc(self, a):
        return a.oku("SELECT answer FROM meczup_conversation WHERE model='sonuc' ORDER BY created DESC LIMIT 1")[0][0]

    def test_kapak_ressamdan_jpeg_gelir(self):
        with Atolye(ag=True) as a, Ekran(a):
            self.assertTrue(a.ver('Zeytinyağı markası için kapak tasarla')[2])
            print(self.sonuc(a))
            self.assertEqual(a.oku('SELECT room,agent FROM autonomous_goal_steps'), [('Kurgu', 'Ressam')])
            self.assertEqual(len(a.oku("SELECT 1 FROM assets WHERE name LIKE '%.jpg'")), 1)
            self.assertIn('.jpg', self.sonuc(a))
            self.assertEqual([p for p in a.istemler('kapak tasarla') if '"yeni_mesaj"' not in p], [])  # plan, ajan, denetim, son okuma, tarif: hiçbiri

    def test_sira_arsiv_sonra_cizim_en_son_model(self):
        """Bilinen konu: arşiv görselli ve çizilen iki hâl, seçimi sahip yapar. Bilinmeyen konu: model bir kez tarif eder, tarif kalır."""
        ANSIKLOPEDI.update({'zeytin': 'Zeytin, Akdeniz ikliminde yetişen bir ağacın meyvesidir ve yağı çıkarılır.', 'pusula': 'Pusula, yön bulmaya yarayan mıknatıslı bir araçtır, denizciler kullanır.'})
        CEVIRI['zeytin'] = 'Olive'
        ARSIV['olive'] = [('Olive oil advert', 'cc-by-sa-4.0'), ('Olive grove at dawn', 'cc0'), ('Old boat', 'pd')]
        tarif = {'parcalar': [{'s': 'silindir', 'r1': 1, 'r2': 1, 'h': .2, 'renk': '#b98a2f', 'k': [0, 1, 0], 'd': [90, 0, 0]}, {'s': 'kutu', 'b': [.1, 1.4, .05], 'renk': '#b23a34', 'k': [0, 1, .2]},
                              {'s': 'kure', 'r': .1, 'renk': '#202020', 'k': [0, 1, .3]}, {'s': 'script', 'r': 1}, {'s': 'kutu', 'b': [1e9, 1, 1], 'renk': 'url(x)'}]}
        try:
            with Atolye(ag=True) as a, Ekran(a) as ekran:
                self.assertTrue(a.ver('Zeytin hasadı için kapak tasarla')[2])
                print(self.sonuc(a))
                self.assertEqual([bool(k.get('gorsel')) for k in ekran.kareler], [True, False])
                self.assertEqual(a.oku('SELECT origin,license FROM asset_rights WHERE source LIKE \'%commons%\' GROUP BY 1,2'), [('dis', 'CC0')])
                self.assertIn('Olive grove at dawn', self.sonuc(a))
                self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM run_needs WHERE kind='cover_choice' AND state='waiting'"), 20), 'hangisi diye sorulmadı')
                print('  ', a.oku("SELECT text FROM run_needs WHERE kind='cover_choice'")[0][0])
                self.assertIn('Kapak 2 oldu', self.soyle(a, 'ikincisi olsun'))
                self.assertIn('kapattım', self.soyle(a, 'zeytin hasadı kapağı güzel olmuş, teşekkürler'))
                self.assertEqual(a.istemler('ÇİZİM TARİFİ'), [])
                a.gemini.cizim = json.dumps(tarif)
                self.assertTrue(a.ver('Pusula kullanımı için afiş tasarla')[2])
                self.assertEqual(len(a.istemler('ÇİZİM TARİFİ')), 1)
                self.assertEqual([p['s'] for p in ekran.kareler[-1]['parcalar']], ['silindir', 'kutu', 'kure', 'kutu'])
                self.assertLessEqual(max(ekran.kareler[-1]['parcalar'][3]['b']), 6)
                self.soyle(a, 'teşekkürler')
                self.assertTrue(a.ver('Pusula kullanımı için kapak çiz')[2])
                self.assertEqual(len(a.istemler('ÇİZİM TARİFİ')), 1)  # ikinci kez sorulmaz
        finally:
            for d, keys in ((ANSIKLOPEDI, ('zeytin', 'pusula')), (CEVIRI, ('zeytin',)), (ARSIV, ('olive',))):
                for k in keys:
                    d.pop(k, None)

    def test_uzun_sohbet_duzeltme_ve_ters_cevaplar(self):
        with Atolye(ag=True) as a, Ekran(a) as ekran:
            self.assertTrue(a.ver('Kış çayları için kapak tasarla')[2])
            ilk = ekran.kareler[-1]
            self.assertTrue(a.ver('düzelt, yeşil olsun')[2])
            self.assertNotEqual(ekran.kareler[-1]['palet'], ilk['palet'])
            self.assertEqual(ekran.kareler[-1]['parcalar'], ilk['parcalar'])
            self.assertTrue(a.ver('başlığı “Demli Kış” olsun')[2])
            self.assertEqual((ekran.kareler[-1]['baslik'], ekran.kareler[-1]['palet']['vurgu']), ('Demli Kış', cizim._RENK['yeşil']))
            self.assertTrue(a.ver('düzelt, kare olsun')[2])
            self.assertEqual((ekran.kareler[-1]['en'], ekran.kareler[-1]['boy'], ekran.kareler[-1]['baslik']), (1080, 1080, 'Demli Kış'))
            print(self.sonuc(a))
            self.assertEqual(len({r[0] for r in a.oku("SELECT name FROM assets WHERE name LIKE '%.jpg'")}), 4)  # eskisi silinmez, adı karışmaz
            self.assertTrue(a.ver('düzelt, yeşil olmasın, bundan sonra görsellerde yeşil kullanma')[2])
            self.assertNotEqual(ekran.kareler[-1]['palet']['vurgu'], cizim._RENK['yeşil'])
            n = a.sonuc_sayisi()
            for soz in ('kargo bugün geldi', 'renkler güzel mi sence?', 'hangi fırçayı kullandın?'):
                self.soyle(a, soz)
            self.assertEqual(a.sonuc_sayisi(), n)
            self.soyle(a, 'kapak güzel olmuş, teşekkürler')
            self.assertEqual(a.oku('SELECT state FROM hierarchy_chains')[0][0], 'approved')
            self.assertEqual([p for p in a.istemler('ajanısın')], [])
            with a_db(a) as db:  # ders deftere düştü: sonraki çizimler de yeşil almaz
                self.assertIn('yeşil', cizim._ogrenilen_renk(db, db.execute('SELECT id FROM works').fetchone()[0])[1])

    def test_yazi_beklerken_kapaga_soylenen_soz(self):
        with Atolye(ag=True, kural=True) as a, Ekran(a) as ekran:
            self.assertTrue(a.ver('Kütüphane haftası üzerine kısa bir yazı yaz')[2])
            self.assertTrue(a.ver('bu yazı için bir kapak tasarla')[2])
            self.assertEqual(ekran.kareler[-1]['baslik'], 'Kütüphane haftası')
            ilk = ekran.kareler[-1]['palet']
            self.assertTrue(a.ver('kapağı beğenmedim, başka bir şey olsun')[2])
            self.assertNotEqual(ekran.kareler[-1]['palet'], ilk)
            self.assertTrue(a.ver('kapakta fincan olsun')[2])
            self.assertEqual(ekran.kareler[-1]['parcalar'], json.loads(json.dumps(cizim._fincan())))
            self.assertTrue(a.ver('kapağın rengi daha sıcak olsun')[2])
            self.assertEqual(ekran.kareler[-1]['palet']['vurgu'], cizim._RENK['turuncu'])
            a.gemini.cizim = 'Ne demek istediğini anlamadım.'
            self.assertTrue(a.ver('kapağı biraz daha şairane yap, düzelt')[2])
            print(self.sonuc(a))
            self.assertIn('çeviremedim', self.sonuc(a))
            reply = self.soyle(a, 'kapağı paylaş')  # yayın kapısı gevşemez: iki iş beklerken sorulur
            self.assertTrue(reply.rstrip().endswith('?'), reply)
            for soz in ('evet değil', 'tamam kalsın'):
                self.soyle(a, soz)
            self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)

    def test_ekran_kapaliyken_bekler_acilinca_surer(self):
        with Atolye(key=False, ag=True) as a:
            a.soyle('Kütüphane haftası için afiş tasarla')
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM personal_runs WHERE state='blocked' AND error=?", cizim.EKRAN), 60), 'beklemedi')
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM meczup_conversation WHERE answer LIKE '%Ekran açılınca çizer%'"), 20))
            print('  ', self.soyle(a, 'bekleyen işim var mı?'))
            self.assertEqual(a.sonuc_sayisi(), 0)
            istek = a.api('/api/cizim')['istek']
            self.assertEqual((istek['kare']['en'], istek['kare']['boy']), (1080, 1350))
            ekran = Ekran(a)
            for raw in (b'\xff\xd8\xff' + b'x' * 100, b'<svg></svg>' * 20, jpeg(10, 10)):  # JPEG değil, ölçüsü başka
                self.assertEqual(ekran.yolla(istek, raw).get('hata'), 400)
            with ekran:
                self.assertTrue(a.bekle(lambda: a.sonuc_sayisi(), 40), 'ekran açıldı, iş sürmedi')
            self.assertEqual(a.oku("SELECT COUNT(*) FROM meczup_conversation WHERE answer LIKE '%Ekran açılınca çizer, %'")[0][0], 1)
            self.assertEqual(ekran.yolla(istek, jpeg(1080, 1350)), {'ok': True, 'eski': True})  # ikinci ekran geç kaldı

    def test_ekran_cizemezse_is_sessiz_kalmaz(self):
        with Atolye(ag=True) as a:
            a.api('/api/cizim')
            a.soyle('Kütüphane haftası için afiş tasarla')
            istek = a.bekle(lambda: a.api('/api/cizim')['istek'], 30)
            for _ in range(3):
                a.api('/api/cizim', {'id': istek['id'], 'neden': 'WebGL yok'})
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM personal_runs WHERE state='blocked' AND error LIKE '%WebGL yok%'"), 60))


class Kart(unittest.TestCase):
    def test_paylasim_karti_tablette_jpeg_olur(self):
        import os
        from unittest.mock import patch
        yol = os.pathsep.join(p for p in os.environ['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(p, 'ffmpeg')))
        with patch.dict(os.environ, {'PATH': yol}), Atolye(ag=True) as a:  # tablette FFmpeg yoktur
            out = a.api('/api/karakter-akisi', {'action': 'generate', 'topic': 'Altın fiyatları', 'platforms': ['Instagram'], 'body': 'Altın bir ayda çok yol aldı; biz hâlâ aynı yerdeyiz.'})
            post = out['posts'][0]
            self.assertEqual(post['media_kind'], 'svg_card')
            with Ekran(a) as ekran:
                self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM character_posts WHERE media_kind='jpeg'"), 40), 'kart JPEG olmadı')
            kare = ekran.kareler[0]
            self.assertEqual((kare['en'], kare['boy'], bool(kare['parcalar'])), (1080, 1350, True))  # ADR-078: akış gönderisi 4:5
            self.assertIn('aynı yerdeyiz', kare['kart']['metin'])
            ad, boyut = a.oku('SELECT name,size FROM assets WHERE id=?', post['media_asset_id'])[0]
            ham = (a.data / 'eser-dosyalari' / post['media_asset_id']).read_bytes()
            print(ad, boyut, ham[:3])
            self.assertTrue(ad.endswith('-kart.jpg') and ham[:3] == b'\xff\xd8\xff' and boyut == len(ham))
            self.assertEqual(a.istemler('ÇİZİM TARİFİ'), [])  # kart için sahne tarifi istenmez
            karar = a.api('/api/karakter-akisi', {'action': 'decide', 'id': post['id'], 'decision': 'approve'})
            self.assertNotIn('hata', karar)
            self.assertEqual(a.oku('SELECT asset FROM publication'), [(post['media_asset_id'],)])

    def test_kartin_arsiv_gorseli_ve_bos_kurulum(self):
        """Sahnesi bilinmeyen konuda kart arşiv görseli alır. A15: Atölye'nin kendi kartı ve o görsel, boş tablete yedek yüklemeyi engellemez."""
        import os
        from unittest.mock import patch

        import backup_archive
        ANSIKLOPEDI['pusula'] = 'Pusula, yön bulmaya yarayan mıknatıslı bir araçtır, denizciler kullanır.'
        CEVIRI['pusula'], ARSIV['compass'] = 'Compass', [('Compass rose', 'pd')]
        yol = os.pathsep.join(p for p in os.environ['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(p, 'ffmpeg')))
        try:
            with patch.dict(os.environ, {'PATH': yol}), Atolye(ag=True) as a:
                a.bekle(lambda: False, 3)
                post = a.api('/api/karakter-akisi', {'action': 'generate', 'topic': 'Pusula', 'platforms': ['Instagram'], 'body': 'Yönünü bilen acele etmez.'})['posts'][0]
                self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM cizim_istek WHERE state='bekliyor'"), 40))
                self.assertEqual(a.oku("SELECT COUNT(*) FROM assets")[0][0], 2)
                self.assertTrue(backup_archive.untouched_install(a.data))
                with Ekran(a) as ekran:
                    self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM character_posts WHERE media_kind='jpeg'"), 40))
                self.assertTrue(ekran.kareler[0]['gorsel'])
                self.assertEqual(a.oku('SELECT id FROM assets'), [(post['media_asset_id'],)])
                self.assertEqual(a.oku('SELECT asset,license FROM asset_rights'), [(post['media_asset_id'], 'Kamu malı')])
                self.assertEqual(len(list((a.data / 'eser-dosyalari').iterdir())), 1)
                self.assertTrue(backup_archive.untouched_install(a.data))
        finally:
            for d, k in ((ANSIKLOPEDI, 'pusula'), (CEVIRI, 'pusula'), (ARSIV, 'compass')):
                d.pop(k, None)


class AyniAnda(unittest.TestCase):
    def test_uc_isci_ayni_kartin_gorselini_bir_kez_arar(self):
        """GitHub koşusu 53033653941: iki işçi aynı kartı hazırlayınca ikinci arşiv görseli sahipsiz kalıyordu."""
        import sqlite3
        import threading
        import time
        from contextlib import contextmanager
        from unittest.mock import patch
        yol = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'a.sqlite3'

        @contextmanager
        def database():
            db = sqlite3.connect(yol, timeout=20)
            db.row_factory = sqlite3.Row
            try:
                with db:
                    yield db
            finally:
                db.close()
        tarif = json.dumps({'arsiv': True, 'kart': {'baslik': 'Pusula', 'vurgu': '#cc8800', 'zemin': ['#111111', '#222222', '#333333']}})
        with database() as db:
            cizim.initialize(db)
            columns = [r[1] for r in db.execute('PRAGMA table_info(cizim_istek)')]
            row = {'id': 'a' * 32, 'tur': 'kart', 'state': 'hazirlanacak', 'tarif': tarif, 'created': '1', 'updated': '1'}
            row = {c: row.get(c, '[]' if c == 'asset' else 0 if c == 'hata' else '') for c in columns}
            db.execute(f"INSERT INTO cizim_istek({','.join(row)}) VALUES({','.join('?' * len(row))})", tuple(row.values()))
        arandi = []

        def arsiv(*_):
            arandi.append(1)
            time.sleep(.3)
        with patch.object(cizim, '_arsivden', arsiv), patch.object(cizim, 'sahne', return_value=(None, None)), patch.object(cizim, 'konu', return_value=['pusula']):
            isciler = [threading.Thread(target=cizim.hazirla, args=(database, None)) for _ in range(3)]
            for t in isciler:
                t.start()
            for t in isciler:
                t.join()
        self.assertEqual(len(arandi), 1)
        with database() as db:
            self.assertEqual(db.execute('SELECT state FROM cizim_istek').fetchone()[0], 'bekliyor')


class Sozler(unittest.TestCase):
    def test_hangi_is_cizimdir(self):
        for soz, tur in (('Zeytinyağı markası için kapak tasarla', 'kapak'), ('kahve dükkânı için afiş tasarla', 'afiş'), ('kış çayları kapağını çiz', 'kapak'), ('kapak tasarla', 'kapak'),
                         ('Instagram için bir görsel hazırla', 'görsel'), ('Düğün için davetiye tasarla, üstüne “Ela ile Can” yaz', 'davetiye'), ('kermes için afiş hazırla, zemini mavi olsun', 'afiş'),
                         ('bana deniz kenarında bir ev resmi çiz', 'görsel'), ('YouTube videosu için kapak tasarla', 'kapak')):
            found = cizim.istek(soz)
            self.assertEqual(found and found['tur'], tur, soz)
        for soz in ('kapak metni yaz', 'kapak için fikir bul', 'kahve dükkânı için afiş tasarla ve tanıtım yazısı yaz', 'kitabın arka kapağını yaz', 'yağlı boya kapak tasarla', 'logo tasarla', 'annemin portresini çiz',
                    'afiş için metin hazırla', 'web sitesi tasarla', 'spor salonu için klip hazırla', 'video kapağı için sahne tarifi yaz', 'görsel yönetmene brief hazırla', 'paylaşım takvimi hazırla', 'kapağı kapat',
                    'ders planı hazırla', 'resim kursu için tanıtım yazısı yaz', 'fotoğraf gibi bir kapak yap'):
            self.assertIsNone(cizim.istek(soz), soz)

    def test_baslik_ve_konu(self):
        for soz, title, want in (('Zeytinyağı markası için kapak tasarla', '', 'Zeytinyağı markası'), ('kış çayları kapağını çiz', '', 'Kış çayları'), ('iklim değişikliği için afiş yap', '', 'İklim değişikliği'),
                                 ('Kermes için afiş tasarla, üstüne “Büyük Kermes” yaz', '', 'Büyük Kermes'), ('kapak tasarla', 'Arı kovanı bakımı üzerine kısa bir yazı', 'Arı kovanı bakımı'),
                                 ('bu yazı için bir kapak tasarla', 'Sokak kedileri üzerine kısa bir yazı', 'Sokak kedileri')):
            self.assertEqual(cizim.baslik(soz, title), want, soz)

    def test_istenen_ve_istenmeyen_renk(self):
        for soz, want, no in (('kırmızı yerine mavi olsun', 'mavi', {'kırmızı'}), ('kırmızı olmasın', '', {'kırmızı'}), ('zemini yeşil olsun', 'yeşil', set()), ('“Mavi Kıyı” yazsın', '', set()),
                              ('görsellerde mor kullanma', '', {'mor'}), ('mavi olsun, sarı olmasın', 'mavi', {'sarı'})):
            self.assertEqual(cizim._renkler(soz), (cizim._RENK.get(want, ''), no), soz)

    def test_seri_ve_korunan_eser_kendi_sureciyle(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        import workspace_tools as studio
        with atolye.database() as db:
            esik = studio.project(db, {'title': 'Eşik', 'kind': 'Şarkı', 'rooms': ['Kurgu']})
            bulten = studio.project(db, {'title': 'Kıyı bülteni', 'kind': 'Diğer', 'rooms': ['Kurgu']})
            self.assertIsNone(cizim.benim(db, 'Eşik için kapak görseli tasarla', esik))
            self.assertIsNone(cizim.plan(db, 'Eşik için kapak görseli tasarla'))
            self.assertIsNotNone(cizim.benim(db, 'Kıyı bülteni için kapak tasarla', bulten))
        for soz in ('şarkım için kapak çiz', 'şiir gecesi için afiş tasarla', 'Meczup için kapak tasarla'):
            self.assertTrue(cizim._SANAT.search(cizim.work_context.folded(soz)), soz)  # sanat işine arşiv görseli girmez

    def test_yalniz_serbest_lisans(self):
        for lisans, copyrighted, restrictions, want in (('cc0', 'False', '', 'CC0'), ('pd', 'False', '', 'Kamu malı'), ('pd-old-100', '', '', 'Kamu malı'), ('cc-by-4.0', 'True', '', ''), ('cc-by-sa-3.0', 'True', '', ''),
                                                        ('', '', '', ''), ('pd', 'True', '', ''), ('cc0', 'False', 'personality', ''), ('cc0', 'False', 'trademarked', ''), ('gfdl', 'True', '', '')):
            meta = {'License': {'value': lisans}, 'Copyrighted': {'value': copyrighted}, 'Restrictions': {'value': restrictions}}
            self.assertEqual(acik_veri._serbest(meta), want, (lisans, copyrighted, restrictions))
        self.assertEqual(acik_veri.met(b'{"isPublicDomain": false, "primaryImageSmall": "https://images.metmuseum.org/a.jpg"}'), [])
        self.assertEqual(acik_veri.met(b'{"isPublicDomain": true, "primaryImageSmall": "https://example.org/a.jpg"}'), [])

    def test_baslangic_sahneleri_kendi_sinirinda(self):
        for ad, _, yap in (*cizim.SAHNELER, ('soyut', '', cizim._soyut)):
            parcalar = yap()
            self.assertEqual(len(cizim.dogrula(parcalar)), len(parcalar), ad)


if __name__ == '__main__':
    unittest.main()
