"""A16: veritabanının yazma kilidi tutulurken modele ve ağa çıkılmaz; model cevap vermediyse kalıp metin yazılmaz.

Dört yer: aynı işin 2. ve 3. düzeltmesindeki Danışman · paylaşım hazırlama ve özel gün · yorum yanıtı · gündem taraması.
"""
import json
import sqlite3
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import sahte_model
import character_engine
import community_sync
import social_accounts
import studio_automation
import test_workflow_operations as fixtures
import workspace_tools as studio
from deneme_duzeni import Atolye
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

COMMENTS = ('Bu şarkının sözlerini kim yazdı?', 'Çok güzel olmuş, tebrikler', 'Yeni bölüm ne zaman gelecek?',
            'Sesin kaydı biraz kısık geldi bana', 'Harika olmuş, teşekkürler', 'Devamı olacak mı?')
CANNED = ('özel uzmanı yok', 'Kömür karanlığının', 'kulak ve gönül', 'güzel soru için', 'dikkatle not aldık')


class SohbettenDeneme(unittest.TestCase):
    """5G'deki denemeler: gerçek sunucu, sohbetten iş."""

    def test_uc_duzeltme_yilbasi_ve_yorumlar(self):
        with Atolye() as a:
            self.assertTrue(a.ver('Kuş evleri üzerine kısa bir yazı yaz')[2], 'ilk sonuç gelmedi')
            for note in ('düzelt, daha kısa olsun', 'düzelt, son cümle daha net olsun', 'düzelt, giriş daha sade olsun'):
                reply, took, done = a.ver(note)
                self.assertTrue(done, note)
                self.assertLess(took, 6, f'{note}: {took:.1f} sn dondu')
            asked = a.istemler('Danışmanısın')
            told = a.istemler('[Danışman yönlendirmesi')
            self.assertEqual(len(asked), 2)
            self.assertTrue(told)
            for prompt in told:  # ajana yalnız Danışman'ın gerçekten söylediği gider
                self.assertIn('DANISMAN-CEVABI', prompt)

            # Model açıkken yılbaşı paylaşımı hazırlanırken mesaj yazmak ve iş vermek. Model bilerek yavaş.
            a.gemini.delay = lambda p: 12 if 'içerik hazırlayan uzmansın' in p else 0
            out = {}
            post = threading.Thread(target=lambda: out.update(post=a.api('/api/karakter-akisi', {
                'action': 'generate', 'topic': 'Yeni Yıl', 'platforms': ['X', 'Instagram'], 'use_ai': True})))
            post.start()
            time.sleep(1)
            chat, job = a.soyle('merhaba'), a.soyle('Ihlamur üzerine kısa bir yazı yaz')
            post.join()
            for reply in (chat, job):
                self.assertNotIn('hata', reply)
            for item in out['post']['posts']:
                self.assertFalse([c for c in CANNED if c in item['body']], item['body'])
            a.gemini.delay = None

            # Bir turda altı yorum.
            start = time.monotonic()
            result = a.api('/api/yorum-otomasyon', {
                'action': 'ingest', 'platform': 'YouTube', 'account_id': 'k1', 'use_ai': True,
                'items': [{'remote_comment_id': str(i), 'author': 'Takipçi', 'body': b} for i, b in enumerate(COMMENTS)]})
            self.assertLess(time.monotonic() - start, 10)
            self.assertEqual(len(a.istemler('Bu hesaptan yazıyorsun')), len(COMMENTS))
            for row in result['added']:
                self.assertFalse([c for c in CANNED if c in row['draft_reply']], row['draft_reply'])


class KilitTest(unittest.TestCase):
    """Her model ve ağ çağrısı anında başka bir bağlantı hemen yazabilmeli."""

    def setUp(self):
        sahte_model.denetim_gecer(self)
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.locked, self.calls = [], 0

    def probe(self, what):
        self.calls += 1
        db = sqlite3.connect(atolye.DB, timeout=0)
        try:
            db.execute('BEGIN IMMEDIATE')
            db.rollback()
        except sqlite3.OperationalError:
            self.locked.append(what)
        finally:
            db.close()

    def model(self, prompt):
        self.probe('model: ' + prompt[:60])
        if 'DİNÎ HÜKÜM DENETİMİ' in prompt:  # A8: onaysız gidecek yanıta bakılır (o da kilitsiz)
            return 'YOK'
        if '"soz"' in prompt:  # ADR-041: yeri ve metni birlikte ister
            return json.dumps({'metinler': {'X': {'soz': 'tek söz', 'metin': f'Model metni {self.calls}.'}}})
        return f'Model metni {self.calls}.'

    def rows(self, sql, *args):
        with atolye.database() as db:
            return [dict(r) for r in db.execute(sql, args)]

    def account(self, provider='x', account='h1'):
        with atolye.database() as db:
            social_accounts.save_account(db, atolye.DB.parent, provider=provider, account_id=account,
                                         label='Meczup', access_token='jeton', remember=True)

    def test_hafizaya_bakmak_ardindan_gelen_yazmayi_kilitlemez(self):
        # B6'dan sonra her kurulumda 17 karar var: arama dizini `db`ye yazınca araya giren kayıt yanıtı düşürüyordu.
        import memory_layers
        with atolye.database() as db:
            self.assertTrue(memory_layers.recall(db, work=self.fx.work, query='yayın ve Eşik')['decisions'])
            self.assertFalse(db.in_transaction)
            other = sqlite3.connect(atolye.DB, timeout=0)
            with other:
                other.execute("UPDATE works SET title='Başka' WHERE id=?", (self.fx.work,))
            other.close()
            db.execute("UPDATE works SET title='Yine' WHERE id=?", (self.fx.work,))

    def test_ozel_gunler_ve_gunluk_not(self):
        self.account()
        days = [datetime(2027, 1, 1, 9, tzinfo=timezone.utc), datetime(2027, 3, 21, 9, tzinfo=timezone.utc),
                datetime(2027, 2, 6, 9, tzinfo=timezone.utc), datetime(2027, 7, 15, 9, tzinfo=timezone.utc)]
        for day in days:
            character_engine.proactive_cycle(atolye.database, model_call_by_tier=lambda _t, p: self.model(p), now=day)
        posts = self.rows('SELECT body, source_kind FROM character_posts')
        self.assertGreaterEqual(len(posts), 4)
        self.assertIn('gunluk_otomatik', {p['source_kind'] for p in posts})
        self.assertEqual([p['body'] for p in posts if not p['body'].startswith('Model metni')], [])
        self.assertEqual(self.locked, [])

    def test_model_cevap_vermezse_paylasim_bekler(self):
        day = datetime(2027, 1, 1, 9, tzinfo=timezone.utc)
        asked = []

        def down(_tier, prompt):
            asked.append(prompt)
            raise RuntimeError('Gemini HTTP 429')

        self.assertEqual(character_engine.proactive_cycle(atolye.database, model_call_by_tier=down, now=day), [])
        self.assertEqual(self.rows('SELECT * FROM character_posts'), [])
        first = len(asked)
        self.assertGreater(first, 0)
        character_engine.proactive_cycle(atolye.database, model_call_by_tier=down, now=day + timedelta(minutes=1))
        self.assertEqual(len(asked), first)  # her dakika yeniden sorulmaz
        later = character_engine.proactive_cycle(atolye.database, model_call_by_tier=lambda _t, p: self.model(p),
                                                 now=day + timedelta(minutes=11))
        self.assertTrue(later)
        with self.assertRaisesRegex(RuntimeError, 'yazmadım'):  # elle istenince nedeni söylenir
            with atolye.database() as db:
                character_engine.generate_post(db, {'topic': 'Bahar', 'platform': 'X'}, model_call=lambda p: '')

    def comments(self, start=0):
        return [{'remote_comment_id': f'{start + i}', 'author': 'Takipçi', 'body': b} for i, b in enumerate(COMMENTS)]

    def http(self, comments):
        def call(url, token, method='GET', body=None, form=False):
            self.probe('ağ: ' + method + ' ' + url[:40])
            if method == 'POST':
                return {'data': {'id': f'yanit-{self.calls}'}}
            return {'data': [{'id': c['remote_comment_id'], 'text': c['body'], 'author_id': 'a'} for c in comments]}
        return call

    def test_yorumlarin_hepsini_model_yazar(self):
        self.account()
        community_sync.sync_cycle(atolye.database, atolye.DB.parent, model_call=self.model,
                                  http_call=self.http(self.comments()), send_live=True)
        rows = self.rows('SELECT * FROM live_comments')
        self.assertEqual(len(rows), len(COMMENTS))
        self.assertEqual([r['draft_reply'] for r in rows if not r['draft_reply'].startswith('Model metni')], [])
        self.assertEqual({r['state'] for r in rows}, {'replied', 'pending_approval'})
        # Sahibin onayladığı yanıt da kilitsiz gider.
        waiting = next(r for r in rows if r['state'] == 'pending_approval')
        with atolye.database() as db:
            done = community_sync.decide_comment(db, atolye.DB.parent, {'id': waiting['id'], 'decision': 'approve'},
                                                 send_live=True, http_call=self.http([]))
        self.assertEqual(done['state'], 'replied')
        self.assertEqual(self.locked, [])

    def test_model_cevap_vermezse_yorum_bekler_sonra_yanitlanir(self):
        self.account()
        asked = []

        def down(prompt):
            asked.append(prompt)
            raise RuntimeError('Gemini HTTP 429')

        items = self.comments()
        community_sync.sync_cycle(atolye.database, atolye.DB.parent, model_call=down, http_call=self.http(items))
        rows = self.rows('SELECT * FROM live_comments')
        self.assertEqual(({r['state'] for r in rows}, {r['draft_reply'] for r in rows}), ({'waiting_model'}, {''}))
        self.assertEqual(len(asked), 1)  # model kapalıysa kalan yorumlar için ayrıca sorulmaz
        self.assertEqual(len(rows), len(COMMENTS))  # yorumun kendisi kaybolmaz
        community_sync.sync_cycle(atolye.database, atolye.DB.parent, model_call=down, http_call=self.http(items))
        self.assertEqual(len(asked), 1)
        later = datetime.now(timezone.utc) + timedelta(minutes=11)
        community_sync.sync_cycle(atolye.database, atolye.DB.parent, model_call=self.model, http_call=self.http(items),
                                  now=later)
        rows = self.rows('SELECT * FROM live_comments')
        self.assertEqual({r['state'] for r in rows}, {'replied', 'pending_approval'})
        self.assertTrue(all(r['draft_reply'].startswith('Model metni') for r in rows))
        self.assertEqual(self.locked, [])

    def test_gundemde_ikinci_bulgu_takilmaz(self):
        now = studio.stamp()
        with atolye.database() as db:
            studio_automation.ingest(db, {'id': 'agenda:x', 'kind': 'news'}, [
                {'key': f'k{i}', 'title': title, 'url': f'https://ornek.org/{i}', 'body': 'Ayrıntı metni.', 'published': now}
                for i, title in enumerate(('Şiir festivali başvuruları açıldı', 'Müzik fonu için çağrı yayımlandı'))])

        def model(prompt):
            self.probe('gündem: ' + prompt[:60])
            if '"alaka"' in prompt:
                return ('{"alaka":9,"keep":true,"meczup_note":"işe yarar","tasari_frame":"x","kurgu_angle":"y",'
                        '"social_copy":"Model metni"}')
            if '"option_a"' in prompt:
                return '{"title":"Öneri","commentary":"neden","option_a":"ilk iş","option_b":"bekle"}'
            return 'Uzman özü.'

        result = character_engine.agenda_research_cycle(atolye.database, free_model_call=model,
                                                        model_call_by_tier=lambda _t, p: model(p))
        self.assertEqual((result['posts_created'], result['pitches_created']), (2, 2))
        self.assertEqual(self.locked, [])


if __name__ == '__main__':
    unittest.main()
