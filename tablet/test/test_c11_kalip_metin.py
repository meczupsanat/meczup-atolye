"""C11: hiç model bağlı değilken Meczup adına kalıp metin yazılmaz. Günlük not ve yorum yanıtı modeli bekler; elle istenen paylaşım nedenini
söyler; özel gün, vakti geldiyse yalnız kaynaklı bilgi notu olur ve hep sahibin onayına düşer."""
import json
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import character_engine
import community_sync
import deneme_duzeni
import growth_studio
import test_yer_secimi
from deneme_duzeni import Atolye

GUN = 'Dünya su günü'
TR = timezone(timedelta(hours=3))  # gün Türkiye'de döner; UTC günüyle 00.00–03.00 arası düşüyordu
BILGI = 'Dünya su günü, tatlı suyun önemini hatırlatmak için her yıl kutlanan uluslararası bir gündür.'
KALIP = ('Kömür karanlığ', 'uzmanı yok', 'odası', 'Unutmadık', 'kulak ve gönül', 'dikkatle not aldık', 'güzel soru için', 'Gürültünün içinde')


class Sohbetten(unittest.TestCase):
    def setUp(self):
        deneme_duzeni.ANSIKLOPEDI[GUN.lower()] = BILGI
        self.addCleanup(deneme_duzeni.ANSIKLOPEDI.pop, GUN.lower())

    def test_model_yokken_kalip_yazilmaz(self):
        with Atolye(key=False, ag=True, sosyal=True) as a:
            a.hesap('x', 'threads')
            flow = lambda **data: a.api('/api/karakter-akisi', data)
            flow(action='run_cycle')
            a.api('/api/yorum-otomasyon', {'action': 'ingest', 'platform': 'YouTube', 'account_id': 'k1', 'items': [
                {'remote_comment_id': '1', 'author': 'Takipçi', 'body': 'Çok güzel olmuş, tebrikler'},
                {'remote_comment_id': '2', 'author': 'Takipçi', 'body': 'Yeni bölüm ne zaman gelecek?'},
                {'remote_comment_id': '3', 'author': 'Kafe', 'body': 'Konser için iş birliği teklifimiz var.'}]})
            istek = flow(action='generate', topic='Merkez Bankası faizi sabit tuttu', platforms=['X', 'Instagram'], use_ai=True)
            today = datetime.now(TR).strftime('%m-%d')
            flow(action='special_day', title=GUN, month_day=today, platforms=['X', 'Threads'])
            flow(action='run_cycle')
            # Aynı günü raporlama işçisi de o an ele almış olabilir; öyleyse kartı o açar, ansiklopediye bakması biter bitmez.
            a.bekle(lambda: a.oku('SELECT 1 FROM character_posts'), 15)
            posts = [dict(zip(('title', 'platform', 'body', 'state', 'owner_reason'), r)) for r in a.oku('SELECT title,platform,body,state,owner_reason FROM character_posts')]
            comments = [dict(zip(('body', 'draft_reply', 'state'), r)) for r in a.oku('SELECT body,draft_reply,state FROM live_comments')]
            print('\n  Elle istenen:', istek.get('neden', istek))
            for p in posts:
                print(f"  {p['platform']} · {p['state']} · {p['owner_reason']}\n    " + p['body'].replace('\n', '\n    '))
            print('  Yorumlar:', [(c['state'], c['draft_reply']) for c in comments])
            written = json.dumps([posts, comments], ensure_ascii=False)
            for kalip in KALIP:
                self.assertNotIn(kalip, written)
            self.assertIn('Model bağlı değil', json.dumps(istek, ensure_ascii=False))
            self.assertEqual([p['title'] for p in posts], [GUN])  # günlük not bekler; özel gün bir yere, yalnız bilgi
            self.assertIn(BILGI, posts[0]['body'])
            self.assertIn('Kaynak: Vikipedi', posts[0]['body'])
            self.assertEqual(posts[0]['state'], 'pending_approval')
            self.assertEqual([c['state'] for c in comments], ['waiting_model', 'waiting_model', 'pending_approval'])  # iş teklifi beklemez
            self.assertTrue(all(c['draft_reply'] == '' for c in comments))
            self.assertIn('yanıtı sen yaz', str(a.oku('SELECT owner_reason FROM live_comments ORDER BY created DESC,rowid DESC LIMIT 1')[0][0]))


class Sunucusuz(test_yer_secimi.KartDuzeni):
    def gun(self, days, title=GUN):
        now = datetime.now(timezone.utc)
        with atolye.database() as db:
            db.execute('UPDATE character_special_days SET enabled=0')  # takvimin kendi günü (1 Ocak) araya girmesin
            character_engine.add_special_day(db, {'title': title, 'month_day': (now.astimezone(TR) + timedelta(days=days)).strftime('%m-%d'), 'platforms': ['X', 'Threads']})
        return now

    def bilgi(self, metin):
        from unittest.mock import patch
        return patch.object(character_engine, 'bilgi_notu', lambda *_: metin, create=True)

    def test_vakti_gelmeden_bekler_model_gelince_kendi_sozunu_yazar(self):
        now = self.gun(2)
        with self.bilgi('Yalnız bilgi.'):
            self.assertEqual(character_engine.proactive_cycle(atolye.database, now=now), [])
        posts = character_engine.proactive_cycle(atolye.database, model_call=self.model(self.iki(1), 'su'), now=now + timedelta(minutes=11))
        self.assertEqual({p['platform'] for p in posts}, {'X', 'Threads'})

    def test_kota_doluyken_de_gun_gelince_bilgi_notu(self):
        now = self.gun(0)
        def dolu(_):
            raise RuntimeError('429')
        with self.bilgi('Yalnız bilgi.'):
            posts = character_engine.proactive_cycle(atolye.database, model_call=dolu, now=now)
        self.assertEqual([(p['body'], p['state']) for p in posts], [('Yalnız bilgi.', 'pending_approval')])

    def test_bilgi_yoksa_kart_acilmaz(self):
        now = self.gun(0)
        with self.bilgi(''):
            self.assertEqual(character_engine.proactive_cycle(atolye.database, now=now), [])

    def test_yalniz_kendi_maddesi_alinir(self):
        import bilgi_kasasi
        with atolye.database() as db:
            for ad, metin in (('Dünya Günü', 'Dünya Günü, çevre için düzenlenen bir gündür.'), ('Dünya', 'Dünya bir gezegendir.')):
                bilgi_kasasi.yaz(db, 'acik:wikipedia:' + ad, 'wikipedia', [('', metin)], ad=ad, url='https://tr.wikipedia.org/wiki/x', konu='dünya günü', imza='1')
        self.assertEqual(character_engine.bilgi_notu(atolye.database, GUN), '')  # "Dünya Günü" başka gündür
        self.assertIn('çevre için', character_engine.bilgi_notu(atolye.database, 'Dünya Günü'))

    def test_yorum_taslagi_modelsiz_uydurulmaz_eski_yoruma_donulmez(self):
        with atolye.database() as db:
            work = db.execute('SELECT id FROM works LIMIT 1').fetchone()[0]
            row = growth_studio.record_comment(db, {'work': work, 'platform': 'YouTube', 'post_ref': 'v', 'author': 'A', 'body': 'Çok beğendim'})
            for call in (None, lambda _: ''):
                with self.assertRaisesRegex(ValueError, 'yanıt taslağı yazamadım'):
                    growth_studio.draft_comment_reply(db, {'work': work, 'id': row['id']}, model_call=call)
            self.assertEqual(growth_studio.draft_comment_reply(db, {'work': work, 'id': row['id'], 'draft_reply': 'Sağ ol.'})['draft_reply'], 'Sağ ol.')
            community_sync.ingest_comments(db, atolye.DB.parent, platform='X', account_id='42', items=[
                {'remote_comment_id': n, 'author': 'T', 'body': 'Selam, güzel iş'} for n in ('yeni', 'eski')])
            now = datetime.now(timezone.utc)
            db.execute("UPDATE live_comments SET created=? WHERE remote_comment_id='eski'", ((now - timedelta(days=40)).isoformat(),))
        community_sync.sync_cycle(atolye.database, atolye.DB.parent, model_call=lambda _: 'Selam.', http_call=lambda *a, **k: {}, send_live=False,
                                  now=now + timedelta(minutes=30))
        with atolye.database() as db:
            self.assertEqual({r[0]: r[1] for r in db.execute('SELECT remote_comment_id,state!=? FROM live_comments', (community_sync.WAITING,))},
                             {'yeni': 1, 'eski': 0})


if __name__ == '__main__':
    unittest.main()
