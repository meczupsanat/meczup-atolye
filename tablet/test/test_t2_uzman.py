"""Tur 2, 10. madde: haber doğru uzmana gider (savaş haberini Makro Analist hazırlamış görünüyordu); kart, yayınlanmadan "paylaştım" demez."""
import json
import unittest

import atolye
import character_engine
import yer_secimi
from test_yer_secimi import NOW, KartDuzeni

SAVAS = ('Ateş altında kalan sınır köylerine yardım ulaştı', 'Yüz binlerce kişi yollarda. 5 milyon dolarlık yardım yapıldı; Anadolu Ajansı görüntüledi.')
UZMAN = {  # başlık, özet → kartı hazırlayan
    SAVAS: 'Araştırmacı',
    ('Merkez Bankası faizi sabit tuttu', 'Enflasyon görünümü değişmedi.'): 'Makro Analist',
    ('Altın fiyatları yeni rekor kırdı', 'Gram altın 7 bin lirayı aştı.'): 'Makro Analist',
    ('Bursa’da sahaf festivali', 'Eski kitaplar meydana çıktı.'): 'Şair',
    ('Bakan, eleştirileri yorumladı', 'Haber ajanslarına konuştu.'): 'Araştırmacı',
    ('Dizel araçlara yasak geliyor', 'Belediyenin kararı yılbaşında başlıyor.'): 'Araştırmacı',
    ('Depremde yıkılan okul yeniden açıldı', 'Yapım 3 milyon dolara mal oldu.'): 'Araştırmacı',
    ('Kısa film yarışmasına başvurular başladı', 'Ödül 50 bin lira.'): 'Fırsat Takipçisi',
    ('Yeni albümünü yayımladı', 'Şarkıların bestesi kendisine ait.'): 'Müzisyen',
}


class DogruUzman(KartDuzeni):
    def test_basliktan_uzman(self):
        wrong = {}
        for (title, body), agent in UZMAN.items():
            got = character_engine.route_topic_to_specialist(f'{title} ({body})')['agent']
            if got != agent:
                wrong[title] = (got, agent)
        self.assertEqual(wrong, {})

    def test_kisa_konu_eskisi_gibi(self):
        for topic, agent in (('Yeni beste ipucu', 'Müzisyen'), ('dolar', 'Makro Analist'), ('YouTube topluluk notu', 'Sosyal Medya Koordinatörü'), ('Sponsorluk teklifi', 'İş Birliği Sorumlusu'),
                             ('Reels kampanyası', 'Kampanya Stratejisti'), ('Şiirde sessizlik', 'Şair')):
            self.assertEqual(character_engine.route_topic_to_specialist(topic)['agent'], agent, topic)

    def test_model_finansi_secse_de_kart_ve_iz_ayni_uzman(self):
        """Süzgecin isteminde örnek diye "finance" yazıyordu; model onu kopyalayınca haber finans odasına gidiyordu."""
        with atolye.database() as db:
            stamp = NOW.isoformat()
            db.execute("INSERT INTO source_events(id,feed,event_key,revision,published,seen,updated,title,url,body,kind,work,room,opportunity,source_hash,publisher) "
                       "VALUES('s1','radar:Tasarı','s1',1,'',?,?,?,'https://example.org/s1',?,'','','finance',NULL,'h','')", (stamp, stamp, *SAVAS))
            db.execute("INSERT INTO research_routes(event,rooms,targets,work,platform,score,note,deep,state,tried,created,updated) VALUES('s1','[\"finance\"]','[\"paylasim\"]',"
                       "'','',8,'Söz alınabilir.','Not.','derinlesti','',?,?)", (stamp, stamp))
            ev = {'event_key': 'ev:s1', 'title': SAVAS[0], 'body': SAVAS[1], 'url': 'https://example.org/s1', 'published': ''}
            post = character_engine._deliver_route(db, ev, character_engine._route_row(db, 's1'), posts_left=2, pitches_left=0, platform='X',
                                                   free_model_call=self.model(self.iki(1)), now=NOW)['posts'][0]
        self.assertEqual((post['room'], post['agent'], post['pipeline_trace'][0]['agent']), ('Tasarı', 'Araştırmacı', 'Araştırmacı'))

    def test_suzgec_odayi_haberle_denetler(self):
        asked = []

        def model(prompt):
            asked.append(prompt)
            return json.dumps({'items': [{'no': n, 'alaka': 8, 'keep': True, 'rooms': ['finance'], 'hedef': ['paylasim'], 'eser': '', 'note': 'Söz alınabilir.'} for n in (1, 2)]})
        with atolye.database() as db:
            found = character_engine._meczup_filter_radar_batch(db, [{'title': SAVAS[0], 'body': SAVAS[1]}, {'title': 'Merkez Bankası faizi sabit tuttu', 'body': ''}], free_model_call=model)
        self.assertEqual([v['rooms'] for v in found], [['Tasarı'], ['finance']])
        self.assertNotIn('"rooms":["finance"]', asked[0])


class Zaman(KartDuzeni):
    def test_yayinlanmadan_paylastim_demez(self):
        for neden, olmasi in (('X’te paylaştım çünkü soru oradakilere.', 'X’te paylaşmak istiyorum çünkü soru oradakilere.'),
                              ('Threads’te konuştum, anıyı orada anlattım.', 'Threads’te konuşmak istiyorum, anıyı orada anlatmak istiyorum.'),
                              ('Yalnız X’e yazdım; sözüm kısa.', 'Yalnız X’e yazmak istiyorum; sözüm kısa.'), ('X’i seçtim, sözüm kısa.', 'X’i seçtim, sözüm kısa.')):
            with atolye.database() as db:
                out = yer_secimi.sec(db, {'metinler': {'X': {'soz': 'bir', 'metin': 'Kuşlar döndü.'}}, 'yer_nedeni': neden}, ['X'])
            self.assertEqual(out['neden'], olmasi)
        posts, _ = self.haber('e1', 'Göç yolları', self.model(self.iki(1), neden='İkisinde de paylaştım.'))
        self.assertIn('paylaşmak istiyorum', posts[0]['why'])
        self.assertIn('henüz yayınlanmadı', self.asked[0].lower())


if __name__ == '__main__':
    unittest.main()
