"""S1 + S2 + S18: güven birimi (tür × platform), her zaman onay listesi, otomatik geri çekme,
SON_HAL 5a yorum sınıflaması ve oda karnesi."""
import unittest
from unittest.mock import patch

import atolye
import community_sync
import trust_system
import workspace_tools as studio
import test_workflow_operations as fixtures


class TrustFixture(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        # A8: güvenle gidecek yazıya bir model bakar (test_a8_dini_hukum); burada "dinî hüküm yok" demiş sayılır.
        look = patch.object(trust_system, 'dini_sor', return_value='yok')
        self.looked = look.start()
        self.addCleanup(look.stop)

    def post(self, body, platform='x', source_kind='ozel_gun', topic='21 Mart Dünya Şiir Günü'):
        return self.fx.api('/api/karakter-akisi', {
            'action': 'generate', 'topic': topic, 'platform': platform,
            'source_kind': source_kind, 'body': body})['post']

    def decide(self, post, decision, **extra):
        return self.fx.api('/api/karakter-akisi', {'action': 'decide', 'id': post['id'], 'decision': decision, **extra})

    def trust(self, data=None):
        return self.fx.api('/api/guven', data)

    def unit(self, key):
        return next((u for u in self.trust()['units'] if u['unit'] == key), None)


class AlwaysApprovalTests(TrustFixture):
    def reasons(self, text, **kw):
        with atolye.database() as db:
            return {r['key'] for r in trust_system.always_reasons(db, text=text, **kw)}

    def test_s2_categories_are_detected_locally(self):
        cases = {
            '6 Şubat depreminde hayatını kaybedenleri anıyoruz.': 'aci_gundem',
            'Seçim sonuçları ve meclis üzerine bir not.': 'siyasi_dini',
            'Laiklik tartışmasında tavrım açık.': 'siyasi_dini',
            'Barış Manço’nun izinde bir akşam.': 'gercek_kisi',
            'Bu şarkıyı @birisi için yazdım.': 'gercek_kisi',
            'Yakında yeni bölüm geliyor!': 'soz_fiyat',
            'Biletler 250 TL, çekiliş de var.': 'soz_fiyat',
            'Sevdiğim bir şarkının cover denemesi.': 'telif',
            'İş birliği için DM atın.': 'yazisma',
            'Hesabımı silmek istiyorum.': 'hesap',
            'Bir Asıldan Arta Kalan’dan bir dize.': 'ana_eser',
        }
        for text, key in cases.items():
            self.assertIn(key, self.reasons(text), text)
        self.assertIn('aci_gundem', self.reasons('Saygıyla.', category='anma'))
        self.assertIn('para', self.reasons('', kinds=('ad_proposal',)))

    def test_ordinary_special_day_texts_stay_trustable(self):
        for text in ('21 Mart Dünya Şiir Günü kutlu olsun; dizeler hep yanımızda.',
                     'Regaip Kandiliniz mübarek olsun, gönlünüz ışıkla dolsun.',
                     '29 Ekim Cumhuriyet Bayramı kutlu olsun. Mustafa Kemal Atatürk’ü saygıyla anıyoruz.',
                     'Bugün Eşik üzerine çalıştık, Ses ve Yankı yolculuğu sürüyor.'):
            self.assertEqual(self.reasons(text), set(), text)


class TrustLifecycleTests(TrustFixture):
    def test_five_clean_approvals_suggest_then_grant_auto_and_one_tap_undo(self):
        # Waiting card carries a one-line reason.
        first = self.post('Dünya Şiir Günü kutlu olsun 1')
        self.assertEqual(first['state'], 'pending_approval')
        self.assertIn('X · Özel gün: güven açık değil · 0/5', first['owner_reason'])
        # An edited approval does not count and resets the streak.
        self.decide(first, 'approve', body='Elle düzeltilmiş metin')
        self.assertEqual(self.unit('ozel_gun|X')['clean_streak'], 0)
        for i in range(5):
            self.decide(self.post(f'Dünya Şiir Günü kutlu olsun {i + 2}'), 'approve')
        unit = self.unit('ozel_gun|X')
        self.assertEqual((unit['state'], unit['clean_streak'], unit['corrected_total']), ('suggested', 5, 1))
        today = self.fx.api('/api/bugun')['items']
        # M4: güven önerisi Bugün'de tek dokunuşlu otomasyon önerisi (telefonda aynı kaynak).
        suggestion = next(i for i in today if i['kind'] == 'owner_action')
        self.assertEqual((suggestion['id'], suggestion['apply_label']), ('guven:ozel_gun|X', 'Güven ver'))
        self.assertIn('güvenmek ister misin', suggestion['title'])
        self.assertEqual(self.fx.api('/api/telefon-ozet')['owner_actions'][0]['key'], 'guven:ozel_gun|X')
        # Owner opens trust with one touch; the next special-day post goes by itself, scheduled.
        self.fx.api('/api/model-bildirim', {'id': 'guven:ozel_gun|X', 'action': 'apply'})
        after = self.fx.api('/api/bugun')
        self.assertFalse([i for i in after['items'] if i['kind'] == 'owner_action'])
        notice = next(n for n in after['brief']['model_notices'] if n['kind'] == 'owner_action')
        self.assertTrue(notice['undo'])
        self.assertIn('Güven verdin: X · Özel gün', notice['text'])
        auto = self.post('Dünya Şiir Günü kutlu olsun 7')
        self.assertEqual((auto['state'], auto['auto_by_trust'], auto['trust_unit']), ('meczup_approved', 1, 'ozel_gun|X'))
        with atolye.database() as db:
            pub = db.execute('SELECT status FROM publication WHERE id=?', (auto['publication_id'],)).fetchone()
            self.assertEqual(pub['status'], 'Planlandı')
        # A8: bakan "yok" demediyse (model yok, cevap yok) güven olsa da sahibe gelir.
        self.looked.return_value = ''
        self.assertEqual(self.post('Dünya Şiir Günü kutlu olsun 8')['state'], 'pending_approval')
        self.looked.return_value = 'yok'
        # Another platform is not covered.
        self.assertEqual(self.post('Şiir Günü', platform='instagram')['state'], 'pending_approval')
        # S2 still reaches the owner under trust.
        grief = self.post('6 Şubat depremini unutmadık.')
        self.assertEqual(grief['state'], 'pending_approval')
        self.assertTrue(grief['owner_reason'].startswith('Her zaman onay: Acı gündem'))
        # One-tap undo: publication cancelled, card back in the inbox, trust revoked.
        undone = self.decide(auto, 'undo')
        self.assertEqual(undone['state'], 'pending_approval')
        self.assertIn('takvimden düştü', undone['undo']['message'])
        self.assertEqual(undone['undo']['trust_revoked'], 'X · Özel gün')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT status FROM publication WHERE id=?',
                                        (auto['publication_id'],)).fetchone()['status'], 'İptal edildi')
            self.assertFalse(trust_system.is_trusted(db, 'ozel_gun', 'X')[0])
        self.assertEqual(self.post('Şiir Günü 8')['state'], 'pending_approval')

    def test_all_platform_trust_and_audience_negative_reaction_revokes_one_platform(self):
        with atolye.database() as db:
            for _ in range(5):
                trust_system.record(db, domain='content', subject_kind='character_post', subject_id=studio.identifier(),
                                    outcome='clean', unit='ozel_gun|X', room='social', agent='Sosyal Medya Koordinatörü')
        self.assertEqual(self.unit('ozel_gun|X')['state'], 'suggested')
        self.trust({'action': 'grant', 'unit': 'ozel_gun|X', 'scope': 'all'})
        x_post = self.post('Dünya Şiir Günü kutlu olsun')
        ig_post = self.post('Dünya Şiir Günü kutlu olsun', platform='instagram')
        self.assertEqual((x_post['state'], ig_post['state']), ('meczup_approved', 'meczup_approved'))
        with atolye.database() as db:
            db.execute("UPDATE publication SET result='https://x.com/i/web/status/99887766' WHERE id=?",
                       (x_post['publication_id'],))
            res = community_sync.ingest_comments(db, atolye.DB.parent, platform='X', account_id='acc', items=[
                {'id': 'neg-1', 'parent_post_id': '99887766', 'author': 'a', 'body': 'Berbat olmuş, hiç yakışmadı.'}])
            self.assertEqual(res['trust_revoked'][0]['label'], 'X · Özel gün')
            self.assertFalse(trust_system.is_trusted(db, 'ozel_gun', 'X')[0])
            self.assertTrue(trust_system.is_trusted(db, 'ozel_gun', 'Instagram')[0])
        # The owner can re-open trust at once; "all" again overrides the platform revocation.
        self.trust({'action': 'grant', 'unit': 'ozel_gun|X', 'scope': 'all'})
        with atolye.database() as db:
            self.assertTrue(trust_system.is_trusted(db, 'ozel_gun', 'X')[0])
        # Revoking "all" closes every platform.
        self.trust({'action': 'revoke', 'unit': 'ozel_gun|*'})
        with atolye.database() as db:
            self.assertFalse(trust_system.is_trusted(db, 'ozel_gun', 'Instagram')[0])

    def test_phone_decides_trust_suggestion_and_status_counts_it(self):
        self.trust({'action': 'threshold', 'value': 3})
        for i in range(3):
            self.decide(self.post(f'Günlük not {i}', source_kind='gunluk_otomatik', topic='Günün notu'), 'approve')
        self.assertEqual(self.fx.api('/api/atolye')['pendingTrustSuggestions'], 1)
        self.fx.api('/api/telefon-karar', {'kind': 'trust_suggestion', 'id': 'gunluk|X', 'decision': 'grant'})
        self.assertEqual(self.unit('gunluk|X')['state'], 'trusted')
        self.assertEqual(self.post('Günlük not 4', source_kind='gunluk_otomatik', topic='Günün notu')['state'],
                         'meczup_approved')

    def test_decline_resets_and_threshold_is_bounded(self):
        self.fx.rejected('/api/guven', {'action': 'threshold', 'value': 1})
        self.trust({'action': 'threshold', 'value': 3})
        for i in range(3):
            self.decide(self.post(f'Gündem notu {i}', source_kind='gundem', topic='Şiir gündemi'), 'approve')
        self.assertEqual(self.unit('gundem|X')['state'], 'suggested')
        self.assertEqual(self.trust({'action': 'decline', 'unit': 'gundem|X'})['suggestions'], [])
        self.assertEqual(self.unit('gundem|X')['clean_streak'], 0)
        # A revision withdraws a pending suggestion.
        for i in range(3):
            self.decide(self.post(f'Gündem notu {i}b', source_kind='gundem', topic='Şiir gündemi'), 'approve')
        self.decide(self.post('Gündem notu c', source_kind='gundem', topic='Şiir gündemi'), 'revise', note='Daha sade')
        self.assertEqual(self.unit('gundem|X')['state'], 'ask')
        # S2-flagged approvals never feed the streak.
        flagged = self.post('Yakında yeni bölüm', source_kind='gundem', topic='Şiir gündemi')
        self.decide(flagged, 'approve')
        self.assertEqual(self.unit('gundem|X')['clean_streak'], 0)


class MemoryHandOffTests(TrustFixture):
    def test_trusted_auto_item_conflicting_with_a_decision_goes_to_owner(self):
        import memory_layers
        with atolye.database() as db:
            memory_layers.add_decision(db, {'confirmed': True, 'scope_kind': 'room', 'scope_key': 'social',
                                            'title': 'Ses dili', 'note': 'Paylaşımlarda fısıltı imgesi yok.',
                                            'forbids': ['fısıltı']})
            trust_system.grant(db, {'unit': trust_system._ensure_unit(db, 'gundem', 'X')})
            ok = trust_system.evaluate(db, content_type='gundem', platform='X', text='Gecenin sesi.', room='social')
            clash = trust_system.evaluate(db, content_type='gundem', platform='X', text='Gecenin fısıltısı.', room='social')
        self.assertEqual((ok['trusted'], ok['reasons']), (True, []))
        self.assertEqual(clash['reasons'][0]['key'], 'hafiza')
        self.assertIn('Onayına geldi: Hafıza uyarısı', trust_system.reason_line(clash['reasons']))


class CommentRuleTests(TrustFixture):
    def test_5a_classification(self):
        cases = {
            'Harika olmuş, emeğinize sağlık!': 'routine',
            '👏👏': 'routine',
            'Harika ama ikinci bölümdeki tarih yanlış.': 'other',
            'Merhaba, markamız için sponsorluk teklifimiz var.': 'business',
            'Berbat bir iş.': 'negative',
            'Bu bölüm ne zaman çıkıyor?': 'question',
            'Sesin bana çocukluğumdaki o kasabayı ve dedemin radyosunu hatırlattı, her gece dinliyorum.': 'other',
            'Kolay gelsin': 'other',
        }
        for body, category in cases.items():
            self.assertEqual(community_sync.classify_comment(body)[0], category, body)
        self.assertEqual(community_sync.classify_comment('Kolay gelsin', ['kolay gelsin'])[0], 'routine')

    def test_routine_reply_audit_and_negative_reaction_revokes_platform(self):
        self.trust({'action': 'pattern_add', 'phrase': 'kolay gelsin'})
        self.fx.rejected('/api/guven', {'action': 'pattern_add', 'phrase': 'yakında görüşürüz'})
        with atolye.database() as db:
            res = community_sync.ingest_comments(db, atolye.DB.parent, platform='YouTube', account_id='yt', items=[
                {'id': 'c1', 'author': 'Ali', 'body': 'Harika olmuş, eline sağlık!'},
                {'id': 'c2', 'author': 'Can', 'body': 'Kolay gelsin'},
                {'id': 'c3', 'author': 'Ece', 'body': 'Sesin bana çocukluğumu hatırlattı ama kayıt kalitesi düşük.'},
                {'id': 'c4', 'author': 'Fer', 'body': 'Konser için iş birliği teklifimiz var.'},
            ], model_call=lambda p: 'YOK' if 'dinî' in p else 'Sağ ol, eksik olma.')
            added = {r['remote_comment_id']: r for r in res['added']}
            self.assertEqual(added['c1']['approved_by'], 'Meczup + Sosyal Medya Koordinatörü (denetim)')
            self.assertEqual(added['c2']['state'], 'meczup_approved')
            self.assertEqual(added['c3']['state'], 'pending_approval')
            self.assertIn('güven açık değil', added['c3']['owner_reason'])
            self.assertTrue(added['c4']['owner_reason'].startswith('Her zaman onay: Mesaj'))
            audit = db.execute("SELECT detail FROM autonomy_audit_log WHERE action_kind='comment_reply' "
                               "AND decision='meczup_approved'").fetchone()['detail']
            self.assertIn('denetim', audit)
            db.execute("UPDATE live_comments SET state='replied', remote_reply_id='yt-reply-1' WHERE id=?",
                       (added['c1']['id'],))
            res = community_sync.ingest_comments(db, atolye.DB.parent, platform='YouTube', account_id='yt', items=[
                {'id': 'c5', 'parent_post_id': 'yt-reply-1', 'body': 'Bu ne saçma bir cevap, ayıp.'},
                {'id': 'c6', 'body': 'Çok güzel, teşekkürler!'},
            ], model_call=lambda p: 'YOK' if 'dinî' in p else 'Sağ ol, eksik olma.')
            self.assertEqual(res['trust_revoked'][0]['label'], 'YouTube · Rutin yorum yanıtı')
            later = {r['remote_comment_id']: r for r in res['added']}
            self.assertEqual(later['c6']['state'], 'pending_approval')
            # Other platforms keep the routine rule.
            res = community_sync.ingest_comments(db, atolye.DB.parent, platform='X', account_id='x', items=[
                {'id': 'c7', 'body': 'Çok güzel, teşekkürler!'}], model_call=lambda p: 'YOK' if 'dinî' in p else 'Sağ ol, eksik olma.')
            self.assertEqual(res['added'][0]['state'], 'meczup_approved')
            # Undo of a queued (not yet sent) auto reply returns it to the owner.
            undone = community_sync.decide_comment(db, atolye.DB.parent, {'id': res['added'][0]['id'], 'decision': 'undo'})
            self.assertEqual(undone['state'], 'pending_approval')
            self.assertEqual(undone['undo']['trust_revoked'], 'X · Rutin yorum yanıtı')


class ScorecardTests(TrustFixture):
    def test_scorecard_rates_corrections_duration_and_cost(self):
        with atolye.database() as db:
            job = {'id': 'job-1', 'room': 'Kurgu', 'agent': 'Video Kurgucusu', 'created': studio.stamp()}
            db.execute("INSERT INTO model_usage VALUES('u1','w','job-1','p','gemini-3.8-flash','Tamamlandı',250000,1,1,'',?)",
                       (studio.stamp(),))
            trust_system.record_job(db, job, 'revise', 1)
            trust_system.record_job(db, job, 'approve', 2)
            trust_system.record_job(db, {**job, 'id': 'job-2'}, 'approve', 1)
        post = self.post('Dünya Şiir Günü')
        self.decide(post, 'reject')
        card = self.fx.api('/api/oda-karnesi?days=30')
        kurgu = next(a for a in card['agents'] if a['agent'] == 'Video Kurgucusu')
        self.assertEqual((kurgu['decided'], kurgu['approved'], kurgu['clean'], kurgu['corrections']), (2, 2, 1, 1))
        self.assertEqual(kurgu['approval_rate'], 1.0)
        self.assertEqual(kurgu['clean_rate'], 0.5)
        self.assertEqual(kurgu['cost_usd'], 0.25)
        self.assertIsNotNone(kurgu['avg_minutes'])
        social = next(a for a in card['agents'] if a['room'] == post['room'] and a['agent'] == post['agent'])
        self.assertEqual((social['decided'], social['rejected'], social['approval_rate']), (1, 1, 0.0))

    def test_backfill_writes_history_once_without_touching_trust(self):
        with atolye.database() as db:
            db.execute("INSERT INTO company_jobs VALUES('old-job',?,'Müzisyen','Aranjör','t','b',NULL,'Onaylandı',NULL,NULL,?)",
                       (self.fx.work, '2026-11-20T10:00:00+00:00'))
            for action in ('Düzeltme istendi', 'Onaylandı'):
                db.execute('INSERT INTO company_events(work,subject,action,note,created) VALUES(?,?,?,?,?)',
                           (self.fx.work, 'old-job', action, '', '2026-11-21T10:00:00+00:00'))
            db.execute("DELETE FROM trust_meta WHERE key='backfill'")
            trust_system.backfill(db, history=True)
            trust_system.backfill(db, history=True)
            rows = db.execute("SELECT outcome FROM outcome_ledger WHERE subject_id='old-job' ORDER BY outcome").fetchall()
            self.assertEqual([r[0] for r in rows], ['fixed', 'revised'])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM trust_units WHERE clean_streak>0").fetchone()[0], 0)
        card = self.fx.api('/api/oda-karnesi?days=0')
        self.assertTrue(any(a['agent'] == 'Aranjör' for a in card['agents']))

    def test_s31_opening_backfill_skips_trial_history(self):
        with atolye.database() as db:
            db.execute("INSERT INTO company_jobs VALUES('old-job',?,'Müzisyen','Aranjör','t','b',NULL,'Onaylandı',NULL,NULL,?)",
                       (self.fx.work, '2026-11-20T10:00:00+00:00'))
            db.execute('INSERT INTO company_events(work,subject,action,note,created) VALUES(?,?,?,?,?)',
                       (self.fx.work, 'old-job', 'Onaylandı', '', '2026-11-21T10:00:00+00:00'))
            db.execute("DELETE FROM trust_meta WHERE key='backfill'")
            trust_system.backfill(db)  # açılıştaki çağrı
            self.assertEqual(db.execute("SELECT COUNT(*) FROM outcome_ledger WHERE subject_id='old-job'").fetchone()[0], 0)
            self.assertIn('S31', db.execute("SELECT value FROM trust_meta WHERE key='backfill'").fetchone()[0])


if __name__ == '__main__':
    unittest.main()
