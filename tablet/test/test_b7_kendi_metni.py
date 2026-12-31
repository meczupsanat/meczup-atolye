"""B7 (ADR-029 madde 6, ADR-030 madde 8, ADR-039): her platform kendi metnini alır. Threads X'in, Facebook Instagram'ın kopyası
değildir; hiçbir yere işin metni kesilerek gitmez; uymayan platform nedeniyle atlanır. Yeni yazılan metni sahip görmeden
çıkmaz."""
import json
import unittest
from datetime import datetime, timezone

import atolye
import sahte_model
import character_engine
import platform_metni
import social_accounts
import test_workflow_operations as fixtures
import yayin_plani
from deneme_duzeni import PLATFORM_METNI, Atolye

KISA = ('Işık yandı. Bekçi defterine rüzgârın yönünü, geçen gemileri ve her sayfanın altına yazdığı o cümleyi ekledi. '
        'Sonra lambayı kısıp uyudu; kasaba onu hiç tanımadı, ama kimse karanlıkta kalmadı.')
UZUN = ('Fener bekçisi geceyi ışıkla ölçerdi. Fırtına çıkınca uyumaz, sis basınca çanı çalardı. '
        'Kasabada kimse onun adını bilmezdi; ama herkes ışığın söndüğü geceyi hatırlardı. '
        'Bugün fenerler kendi kendine yanıyor. Bekçinin defteri ise hâlâ rafta duruyor: rüzgârın yönü, geçen gemiler, '
        'bir de her sayfanın altında aynı cümle. Işık yandı. Belki de insandan geriye kalan, her gece tutulan bu küçük sözdür.')


class Sohbette(unittest.TestCase):
    def ac(self, metin=UZUN, hesap=('x', 'threads'), **kw):
        a = Atolye(sosyal=True, **kw)
        a.__enter__()
        self.addCleanup(a.__exit__)
        a.hesap(*hesap)
        a.gemini.metin = lambda _: metin
        return a

    def soyle(self, a, said):
        reply = a.soyle(said).get('reply', '')
        print(f'> {said}\n{reply}\n')
        return reply

    def cikti(self, a, n):
        a.bekle(lambda: len(a.gemini.yayinlar) >= n, 40)
        return dict(a.gemini.yayinlar)

    def test_x_ve_threads_kendi_metnini_alir_sahip_gormeden_cikmaz(self):
        a = self.ac()
        self.assertTrue(a.ver('Fener bekçileri üzerine kısa bir yazı yaz')[2])
        a.gemini.platform = lambda p, _: {'X': 'Fener bekçisi geceyi ışıkla ölçerdi. Sen neyle ölçüyorsun?',
                                          'Threads': 'Rafta bir defter var: rüzgâr, gemiler ve hep aynı cümle. Işık yandı.'}[p]
        shown = self.soyle(a, 'paylaş')
        self.assertIn('Sen neyle ölçüyorsun?', shown)
        self.assertIn('Rafta bir defter var', shown)
        self.assertIn('Instagram', shown)  # neden atlandığı tek satır
        self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)  # gösterildi, henüz çıkmadı
        self.assertIn('paylaşıma verdim', self.soyle(a, 'evet'))
        out = self.cikti(a, 2)
        self.assertEqual(out, {'X': 'Fener bekçisi geceyi ışıkla ölçerdi. Sen neyle ölçüyorsun?',
                               'Threads': 'Rafta bir defter var: rüzgâr, gemiler ve hep aynı cümle. Işık yandı.'})

    def test_kisa_yazi_xe_aynen_threadse_kendi_metniyle(self):
        a = self.ac(KISA)
        self.assertTrue(a.ver('Fener bekçileri üzerine kısa bir yazı yaz')[2])
        shown = self.soyle(a, 'paylaş')
        self.assertIn(KISA, shown)
        self.soyle(a, 'evet, paylaş')
        self.assertEqual(self.cikti(a, 2), {'X': KISA, 'Threads': PLATFORM_METNI['Threads']})

    def test_uymayan_ve_kopya_cikan_platform_atlanir(self):
        a = self.ac()
        a.ver('Fener bekçileri üzerine kısa bir yazı yaz')
        a.gemini.platform = lambda p, _: 'Fener bekçisi geceyi ışıkla ölçerdi, biz neyle ölçüyoruz?' if p == 'X' else {'uymuyor': 'orada kısa sohbet dönüyor'}
        shown = self.soyle(a, 'paylaş')
        self.assertIn('orada kısa sohbet dönüyor', shown)
        self.assertIn('Tamam, dokunmadım', self.soyle(a, 'tamam kalsın'))
        self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)
        b = self.ac()
        b.ver('Fener bekçileri üzerine kısa bir yazı yaz')
        b.gemini.platform = lambda p, _: 'Fener bekçisi geceyi ışıkla ölçerdi, biz neyle ölçüyoruz?'  # model iki yere aynısını yazdı
        self.soyle(b, 'paylaş')
        self.soyle(b, 'evet')
        self.assertEqual(list(self.cikti(b, 1)), ['X'])
        self.assertEqual(b.oku('SELECT platform FROM publication'), [('X',)])

    def test_threadste_paylas_yalniz_threadse_gider(self):
        a = self.ac(KISA)
        self.assertTrue(a.ver('Fener bekçileri üzerine kısa bir yazı yaz')[2])
        self.assertIn('Threads', self.soyle(a, 'Threads’te paylaş'))
        self.assertEqual(self.cikti(a, 1), {'Threads': KISA})  # tek yer, metin sığıyor: aynen
        self.assertEqual(a.oku('SELECT platform FROM publication'), [('Threads',)])

    def test_gosterilen_metne_duzeltme_ve_secim(self):
        a = self.ac()
        a.ver('Fener bekçileri üzerine kısa bir yazı yaz')
        tur = a.sonuc_sayisi()
        self.soyle(a, 'paylaş')
        a.gemini.platform = lambda p, istem: f'{p} için kısaltılmış yeni metin.' if 'daha kısa' in istem else 'YANLIŞ'
        again = self.soyle(a, 'Threads’teki daha kısa olsun')
        self.assertIn('Threads için kısaltılmış yeni metin.', again)
        self.assertIn(PLATFORM_METNI['X'], again)  # X'inki yerinde
        self.assertEqual(a.sonuc_sayisi(), tur)  # iş baştan yazılmadı
        self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)
        self.assertNotIn('kapattım', self.soyle(a, 'güzel olmuş'))  # yayın sorusuna açık evet değil; iş de kapanmaz
        self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)
        self.assertIn('paylaşıma verdim: Threads', self.soyle(a, 'yalnız Threads'))
        self.assertEqual(self.cikti(a, 1), {'Threads': 'Threads için kısaltılmış yeni metin.'})

    def test_modele_ulasilamazsa_kesik_metin_gitmez(self):
        a = self.ac()
        a.ver('Fener bekçileri üzerine kısa bir yazı yaz')
        a.gemini.status = lambda _: 429
        reply = self.soyle(a, 'X’te paylaş')
        self.assertIn('modele ulaşamadım', reply.lower())
        self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)
        a.gemini.status = None
        self.assertIn(PLATFORM_METNI['X'], self.soyle(a, 'X’te paylaş'))


    def test_gosterilen_metne_de_yalniz_acik_evet(self):
        from test_a14_hangi_is import ONAY_DEGIL
        a = self.ac()
        a.ver('Fener bekçileri üzerine kısa bir yazı yaz')
        platform_metni_sayisi = lambda: len(a.istemler('Aşağıdaki iş bitti'))
        self.soyle(a, 'paylaş')
        for cevap in ('güzel', 'teşekkürler', 'Threads’teki neden böyle?', 'X’e gitsin mi emin değilim', 'bugün hava çok güzel', *ONAY_DEGIL):
            self.soyle(a, cevap)
            self.assertEqual(a.oku('SELECT title FROM publication'), [], cevap)
            self.assertEqual(a.oku('SELECT state FROM hierarchy_chains'), [('awaiting_owner_approval',)], cevap)
        self.assertEqual(platform_metni_sayisi(), 1)
        self.assertIn('Böyle paylaşayım mı?', self.soyle(a, 'fener yazısını paylaş'))  # araya söz girdi: metinler yeniden gösterilir
        self.assertEqual((platform_metni_sayisi(), a.oku('SELECT title FROM publication')), (1, []))
        self.assertIn('Tamam, dokunmadım', self.soyle(a, 'hayır'))
        tur = a.sonuc_sayisi()
        self.assertIn('Böyle paylaşayım mı?', self.soyle(a, 'Threads’teki daha sıcak olsun'))  # araya söz girdi; yine o metne
        self.assertEqual(a.sonuc_sayisi(), tur)
        self.assertIn('yalnız X kaldı', self.soyle(a, 'Threads’e gitmesin'))
        self.assertEqual(a.oku('SELECT title FROM publication'), [])
        self.assertIn('paylaşıma verdim: X.', self.soyle(a, 'evet'))

    def test_hepsi_tek_soruda_ve_guven_verilince_sormaz(self):
        a = self.ac()
        for konu in ('Fener bekçileri', 'Taş ocakları'):
            self.assertTrue(a.ver(konu + ' üzerine kısa bir yazı yaz')[2])
        self.soyle(a, 'hepsini paylaş')
        shown = self.soyle(a, 'evet')
        self.assertTrue('Fener bekçileri' in shown and 'Taş ocakları' in shown and shown.endswith('Hepsini böyle paylaşayım mı?'), shown)
        self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)
        self.soyle(a, 'evet')
        self.assertEqual(a.oku('SELECT platform,COUNT(*) FROM publication GROUP BY platform'), [('Threads', 2), ('X', 2)])
        self.assertEqual(a.oku("SELECT platform,clean_streak FROM trust_units WHERE content_type='paylasim' AND platform!='*' ORDER BY platform"),
                         [('Threads', 2), ('X', 2)])
        out = a.api('/api/guven', {'action': 'grant', 'unit': 'paylasim|X', 'scope': 'all'})
        self.assertNotIn('hata', out, out)
        a.ver('Balık pazarı üzerine kısa bir yazı yaz')
        reply = self.soyle(a, 'paylaş')
        self.assertIn('paylaşıma verdim: X, Threads', reply)
        self.assertIn(PLATFORM_METNI['Threads'], reply)  # sormadı ama ne gittiğini gösterdi
        a.ver('Zeytin hasadı üzerine kısa bir yazı yaz')
        a.gemini.din = lambda _: 'VAR'
        self.assertIn('Böyle paylaşayım mı?', self.soyle(a, 'paylaş'))  # A8: güven dinî hükmü geçirmez


class Kart(unittest.TestCase):
    """Meczup'un kendi paylaşımları (gündem, özel gün, günlük not)."""
    def setUp(self):
        sahte_model.denetim_gecer(self)
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            for provider, scopes in (('x', ''), ('threads', ''), ('instagram', 'pages_manage_posts')):
                social_accounts.save_account(db, atolye.DB.parent, provider=provider, account_id='42', label='@meczupsanat', page_id='77',
                                             access_token='deneme', expires_in=90 * 86400, scopes=scopes)

    def model(self, prompt):
        import re
        return json.dumps({p: f'{p} kendi sözü.' for p in re.findall(r'^- (\w+):', prompt, re.M)}, ensure_ascii=False)

    def test_ozel_gun_dort_yere_dort_metin(self):
        with atolye.database() as db:
            db.execute('UPDATE character_special_days SET enabled=0')
            character_engine.add_special_day(db, {'month_day': '12-25', 'title': 'Deniz Feneri Günü', 'platforms': ['X', 'Instagram']})
        made = character_engine.proactive_cycle(atolye.database, model_call=self.model, now=datetime(2026, 12, 24, 9, tzinfo=timezone.utc))
        bodies = {p['platform']: p['body'] for p in made}
        self.assertEqual(set(bodies), {'X', 'Threads', 'Instagram', 'Facebook'})
        self.assertEqual(len(set(bodies.values())), 4, bodies)
        with atolye.database() as db:
            for p in made:  # onaylanınca her biri kendi hesabına, kendi metniyle
                character_engine.decide_post(db, {'id': p['id'], 'decision': 'approve'})
            rows = {r['platform']: (r['mode'], r['body']) for r in db.execute('SELECT platform,mode,body FROM publication')}
        self.assertEqual(rows['Threads'], ('threads_text', 'Threads kendi sözü.'))
        self.assertEqual(rows['Facebook'], ('facebook_page', 'Facebook kendi sözü.'))

    def test_model_ayni_metni_verirse_ikincisi_acilmaz(self):
        with atolye.database() as db:
            res = character_engine.generate_post(db, {'topic': 'Deniz fenerleri', 'platforms': ['X', 'Threads', 'YouTube']},
                                                 model_call=lambda _: 'Fenerler sönmez; onları bekleyen insanlar yorulur, o kadar.')
        self.assertEqual([p['platform'] for p in res['posts']], ['X'])

    def test_gundem_bir_metni_kesip_dagitmaz(self):
        import test_l21_platform_gundem as l21
        now = l21.NOW
        with atolye.database() as db:
            db.execute("INSERT INTO source_events(id,feed,event_key,revision,published,seen,updated,title,url,body,kind,work,room,opportunity,"
                       "source_hash,publisher) VALUES('e1','radar:Tasarı','k',1,'',?,?,'Deniz fenerleri onarılıyor','https://example.org/k',"
                       "'Kıyıda onarım başladı.','','','Redaktör',NULL,'h','')", (now.isoformat(), now.isoformat()))
            db.execute("INSERT INTO research_routes(event,rooms,targets,work,platform,score,note,deep,state,tried,created,updated) VALUES('e1',"
                       "'[\"Redaktör\"]','[\"paylasim\"]','','',8,'Söz alınabilir.','Onarım uzun sürecek.','derinlesti','',?,?)",
                       (now.isoformat(), now.isoformat()))
            for provider in ('youtube', 'tiktok'):  # K4: kart yalnız bağlı yere
                social_accounts.save_account(db, atolye.DB.parent, provider=provider, account_id='42', label='@meczupsanat', access_token='deneme')
            ev = {'event_key': 'ev:e1', 'title': 'Deniz fenerleri onarılıyor', 'body': 'Kıyıda onarım başladı.', 'url': 'https://example.org/k', 'published': ''}
            out = character_engine._deliver_route(
                db, ev, character_engine._route_row(db, 'e1'), posts_left=2, pitches_left=0, platform='X', now=now,
                free_model_call=lambda p: json.dumps({'social_copy': 'Tek metin.', 'metinler': {
                    'X': 'Kıyıda bir ışık yeniden yanacak.', 'Threads': 'Fener onarılıyormuş. Kimin aklına gelirdi?',
                    'YouTube': {'uymuyor': 'video yok'}, 'TikTok': '', 'Instagram': 'Kıyıda bir ışık yeniden yanacak.',
                    'Facebook': 'Onarım bugün başladı; kıyıda yaşayanlar yıllardır bunu bekliyordu.'}}, ensure_ascii=False))
            bodies = {p['platform']: p['body'] for p in out['posts']}
        self.assertEqual(set(bodies) - {'X', 'Instagram'}, {'Threads', 'Facebook'}, bodies)
        self.assertEqual((len(bodies), len(set(bodies.values()))), (3, 3))  # aynı metni alan ikisinden yalnız biri
        note = out['posts'][0]['pipeline_trace'][-1]['note']
        self.assertIn('YouTube (video yok)', note)


class Olcu(unittest.TestCase):
    def test_gosterilen_metne_soylenen_soz(self):
        yer = ['X', 'Threads', 'Instagram']
        for soz, want in (
                ('yalnız X', ('seç', ['X'])), ('X’e gitsin, Threads’e gitmesin', ('seç', ['X'])), ('X’te değil Threads’te paylaş', ('seç', ['Threads'])),
                ('yalnız X kalsın', ('seç', ['X'])), ('evet, X hariç', ('çıkar', ['Threads', 'Instagram'])), ('X olsun', ('çıkar', ['X'])),
                ('yalnız Threads değil', ('sor', [])), ('teşekkürler', ('sor', [])), ('X’teki güzel, Threads’teki olmamış', ('düzelt', ['Threads'])),
                ('daha kısa olsun', ('düzelt', yer)), ('yazıyı kısalt', None), ('sadece merak ettim X ne diyor', None), ('tek X hesabım var', None),
                ('X için kısa bir gündem paylaşımı hazırla, daha kısa olsun', None), ('müzik hep piyano olsun', None), ('X’teki neden böyle?', None)):
            self.assertEqual(platform_metni.cevap(soz, yer), want, soz)
        for soz in ('paylaş', 'harika, hemen paylaş', 'süper, çıksın', 'paylaşabilirsin'):
            self.assertTrue(platform_metni.paylas_mi(soz), soz)
        for soz in ('paylaşma', 'sakın paylaşma', 'yarın paylaş', 'kardeşimle paylaş', 'paylaşalım mı?', 'paylaştım', 'paylaşma, sil'):
            self.assertFalse(platform_metni.paylas_mi(soz), soz)
        import chain_keeper
        self.assertEqual(chain_keeper.read('X’te paylaş'), ('share', ['X']))  # kıvrık kesme işareti: eskiden her yere gidiyordu
        self.assertEqual(chain_keeper.read("X'te değil Threads'te paylaş"), ('share', ['Threads']))
        self.assertNotIn('X', chain_keeper.read('X hariç paylaş')[1])

    def test_kopya_nedir(self):
        a = 'Fener bekçisi geceyi ışıkla ölçerdi. Fırtına çıkınca uyumazdı.'
        for b in (a, a + ' Sis basınca çanı çalardı.', 'Fener bekçisi geceyi ışıkla ölçerdi.', a.upper(), a.replace('.', '!') + ' #fener #deniz'):
            self.assertTrue(yayin_plani.kopya_mi(a, b), b)
        for b in ('Rafta bir defter var: rüzgâr, gemiler ve hep aynı cümle.', 'Geceyi neyle ölçersin? Fener bekçisi ışıkla ölçerdi, ben çayla ölçüyorum.'):
            self.assertFalse(yayin_plani.kopya_mi(a, b), b)


if __name__ == '__main__':
    unittest.main()
