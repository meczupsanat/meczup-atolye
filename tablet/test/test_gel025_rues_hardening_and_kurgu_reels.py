"""GEL-025 Rues Hardening, K4 Privacy/Budget Enforcement, Kurgu 9:16 Reels/Card & Token Efficiency Tests."""
from datetime import datetime, timezone
import json
import unittest
from urllib.parse import urlencode
from unittest.mock import patch

import atelier_hierarchy
import atolye
import sahte_model
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import autonomy_policy
import character_engine
import meczup_dialogue
import model_usage
import orchestra_ops
import personal_runtime
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class Gel025RuesHardeningAndKurguReelsTest(unittest.TestCase):
    def setUp(self):
        sahte_model.denetim_gecer(self)
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_1_rues_free_tier_daily_monthly_hourly_reset(self):
        with atolye.database() as db:
            orchestra_ops.save_free_limit(db, {
                'resource': 'gemini_free',
                'label': 'Gemini Ücretsiz Günlük',
                'period': 'daily',
                'limit_units': 10,
                'used_units': 8,
            })
            # Set updated timestamp to Day 1
            day1 = '2027-03-01T10:00:00+00:00'
            day2 = '2027-03-02T08:05:00+00:00'  # Pasifik gece yarısı geçti (B2: UTC'de gün dönmesi yetmez)
            db.execute("UPDATE orchestra_free_limits SET updated=? WHERE resource='gemini_free'", (day1,))

            # Day 1: 8 -> 9 reaches 99% ceiling (floor(10*0.99)=9)
            r1 = orchestra_ops.consume_free_limit(db, 'gemini_free', 1, now_iso=day1)
            self.assertEqual(r1['used_units'], 9)
            self.assertEqual(r1['remaining'], 0)
            with self.assertRaises(ValueError) as ctx:
                orchestra_ops.consume_free_limit(db, 'gemini_free', 1, now_iso=day1)
            self.assertIn('%99 tavanına', str(ctx.exception))

            # Day 2: auto-resets to 0 then consumes 1 -> used=1
            r2 = orchestra_ops.consume_free_limit(db, 'gemini_free', 1, now_iso=day2)
            self.assertEqual(r2['used_units'], 1)
            self.assertEqual(r2['remaining'], 8)

            # Set back to ceiling on Day 2 and verify model_usage.reserve resets on Day 3
            db.execute("UPDATE orchestra_free_limits SET used_units=9, updated=? WHERE resource='gemini_free'", (day2,))

        # L5: ücretsiz kaynak freni ücretsiz çağrıyı (üst sınır 0) sayar; ücretli çağrı frene sayılmaz.
        with self.assertRaises(RuntimeError) as rctx:
            with model_usage.reserve(atolye.database, self.fx.work, 'test', 'test', 'gemini-3.8-flash', 0, now_iso=day2):
                pass
        self.assertIn('%99 tavanına', str(rctx.exception))
        with model_usage.reserve(atolye.database, self.fx.work, 'test', 'test', 'gemini-3.8-flash', 1000, now_iso=day2):
            pass

        day3 = '2027-03-03T08:00:00+00:00'  # Pasifik gece yarısı (kota yenilenmesi)
        with model_usage.reserve(atolye.database, self.fx.work, 'test', 'test', 'gemini-3.8-flash', 0, now_iso=day3) as usage_id:
            self.assertTrue(usage_id)
        with atolye.database() as db:
            row = db.execute("SELECT used_units FROM orchestra_free_limits WHERE resource='gemini_free'").fetchone()
            self.assertEqual(row['used_units'], 1)

    def test_2_rues_independent_json_reviewer_writes_onay_and_duzelt_on_dna_violation(self):
        # Cihazda Eşik, seri kararı #6'da adıyla geçtiği için Ses ve Yankı'ya bağlı (S24); burada da öyle.
        with atolye.database() as db:
            atolye.project_center.profile(db, {'work': self.fx.work, 'series': 'Ses ve Yankı'})
        # 1. Clean run -> ONAY row in orchestra_reviews
        launched = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'launch',
            'work': self.fx.work,
            'route': 'room',
            'room': 'Müzisyen',
            'goal': 'Sakin akustik gitar ve piyano aranjmanı hazırla.',
        })
        for _ in range(10):
            step = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='test-rev-1')
            if isinstance(step, dict) and step.get('kind') in ('idle', 'awaiting_owner_approval'):
                break
        with atolye.database() as db:
            reviews = orchestra_ops.list_reviews(db, self.fx.work)
            self.assertGreaterEqual(len(reviews), 1)
            self.assertEqual(reviews[0]['karar'], 'ONAY')
            self.assertEqual(reviews[0]['reviewer'], 'Meczup Denetçisi')
            self.assertTrue(reviews[0]['neighbors']['kullananlar'])

            # 2. DNA violation ('fısıltı' is forbidden in music DNA) -> real DUZELT verdict + dna_review_blocker event!
            run_row = db.execute('SELECT * FROM personal_runs WHERE id=?', (launched['id'],)).fetchone()
            job_row = db.execute('SELECT * FROM company_jobs WHERE work=? ORDER BY created DESC LIMIT 1', (self.fx.work,)).fetchone()
            asset_row = db.execute('SELECT id FROM assets WHERE work=? ORDER BY created DESC LIMIT 1', (self.fx.work,)).fetchone()
            atelier_hierarchy.auto_supervise_stage(
                db, atolye.asset_root(), run_row, 0, job_row, 2, asset_row['id'], [],
                stage_text='Bu nakaratta yoğun fısıltı vokal ve gürültülü bağırma tekniği kullanalım.',
            )
            reviews_after = orchestra_ops.list_reviews(db, self.fx.work, job_row['id'])
            duzelt = [r for r in reviews_after if r['karar'] == 'DUZELT']
            self.assertEqual(len(duzelt), 1)
            self.assertTrue(any('fısıltı' in e.lower() for e in duzelt[0]['engeller']))
            ev = db.execute(
                "SELECT * FROM hierarchy_events WHERE run=? AND kind='dna_review_blocker'", (launched['id'],)
            ).fetchone()
            self.assertIsNotNone(ev)

    def test_3_live_catalog_models_on_orkestra_islem_and_atolye_liveTiers(self):
        # S27: eski kuşak listede dursa da en yeni kararlılar seçilir.
        fake_catalog = {'gemini-3.1-pro-preview', 'gemini-3.8-flash', 'gemini-3.5-flash-lite', 'gemini-2.5-flash'}
        with patch.object(atolye, 'GEMINI_CATALOG', fake_catalog):
            r_cheap = self.fx.api('/api/orkestra-islem', {'action': 'recommend', 'text': 'Bu metni kısaca özetle ve listele.'})
            r_std = self.fx.api('/api/orkestra-islem', {'action': 'recommend', 'text': 'Yeni şarkı için sosyal medya planı hazırla.'})
            r_strong = self.fx.api('/api/orkestra-islem', {'action': 'recommend', 'text': 'Görsel yön ve bütçe güvenlik denetimi yap.'})
            self.assertEqual(r_cheap['model'], 'gemini-3.5-flash-lite')
            self.assertEqual(r_std['model'], 'gemini-3.8-flash')
            self.assertEqual(r_strong['model'], 'gemini-3.1-pro-preview')
            for res in (r_cheap, r_std, r_strong):
                self.assertNotIn('2.5', res['model'])

            status = self.fx.api('/api/atolye')
            self.assertEqual(status['liveTiers']['strong'], 'gemini-3.1-pro-preview')
            self.assertEqual(status['liveTiers']['standard'], 'gemini-3.8-flash')
            self.assertEqual(status['liveTiers']['cheap'], 'gemini-3.5-flash-lite')

    def test_4_rues_bounded_advisor_triggers_on_third_revision_round_and_respects_caps(self):
        launched = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'launch',
            'work': self.fx.work,
            'route': 'room',
            'room': 'Redaktör',
            'goal': 'Kısa akşam bülteni metni hazırla.',
        })

        def run_to_approval():
            for _ in range(10):
                step = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='test-adv')
                if isinstance(step, dict) and step.get('kind') in ('idle', 'awaiting_owner_approval'):
                    break

        advisor_calls = []

        def verbose_advisor(prompt):
            advisor_calls.append(prompt)
            return ' '.join(['Öneri'] * 160)  # Exceeds 120 words -> must be clipped!

        # Initial delivery = round 1
        run_to_approval()
        # 1st revision -> round 2: NO advisor consultation yet
        res2 = atelier_hierarchy.decide_owner_package(
            atolye.database, atolye.asset_root(),
            {'run': launched['id'], 'decision': 'revise', 'note': 'İlk düzeltme turu'},
            default_gemini_model='gemini-3.1-pro-preview', advisor_call=verbose_advisor,
        )
        self.assertEqual(res2['revision_round'], 2)
        self.assertNotIn('advisor', res2)
        self.assertEqual(len(advisor_calls), 0)
        run_to_approval()

        # 2nd revision -> round 3 (unresolved after 2 rounds: v1 & v2): triggers bounded advisor (1/2)
        res3 = atelier_hierarchy.decide_owner_package(
            atolye.database, atolye.asset_root(),
            {'run': launched['id'], 'decision': 'revise', 'note': 'İkinci kez sadeleştir.'},
            default_gemini_model='gemini-3.1-pro-preview', advisor_call=verbose_advisor,
        )
        self.assertEqual(res3['revision_round'], 3)
        self.assertTrue(res3['advisor']['consulted'])
        self.assertEqual(res3['advisor']['advisor_model'], 'gemini-3.1-pro-preview')
        self.assertLessEqual(len(res3['advisor']['answer'].split()), orchestra_ops.ADVISOR_MAX_ANSWER_WORDS)
        self.assertEqual(res3['advisor']['job_queries_used'], 1)
        self.assertEqual(len(advisor_calls), 1)
        run_to_approval()

        # 3rd revision -> round 4: 2/2 allowed
        res4 = atelier_hierarchy.decide_owner_package(
            atolye.database, atolye.asset_root(),
            {'run': launched['id'], 'decision': 'revise', 'note': 'Üçüncü düzeltme turu.'},
            default_gemini_model='gemini-3.1-pro-preview', advisor_call=verbose_advisor,
        )
        self.assertEqual(res4['revision_round'], 4)
        self.assertTrue(res4['advisor']['consulted'])
        self.assertEqual(res4['advisor']['job_queries_used'], 2)
        run_to_approval()

        # 4th revision -> round 5: hard cap 2/job -> MUST NOT call advisor again!
        res5 = atelier_hierarchy.decide_owner_package(
            atolye.database, atolye.asset_root(),
            {'run': launched['id'], 'decision': 'revise', 'note': 'Dördüncü düzeltme turu.'},
            default_gemini_model='gemini-3.1-pro-preview', advisor_call=verbose_advisor,
        )
        self.assertEqual(res5['revision_round'], 5)
        self.assertFalse(res5['advisor']['consulted'])
        self.assertEqual(res5['advisor']['reason'], 'job_limit_reached')
        self.assertEqual(len(advisor_calls), 2)

    def test_5_k4_monthly_and_work_budget_caps_enforced_in_model_usage_reserve(self):
        self.fx.api('/api/otonomi-kurallari', {
            'action': 'policy',
            'layer2_monthly_cap_micros': 500_000,  # $0.50/month
            'layer2_work_cap_micros': 200_000,     # $0.20/work
        })
        now_iso = '2027-04-10T12:00:00+00:00'
        # L5 (soru 7): eser başı tavan kalktı; $0.20'yi aşan tek çağrı aylık tavanın içindeyse geçer.
        with model_usage.reserve(atolye.database, self.fx.work, 's1', 'test', 'gemini-3.1-pro-preview', 250_000, now_iso=now_iso):
            pass

        # Spend $0.15 on work A + $0.30 on work B (total $0.45 in 2027-04) -> $0.10 on work C exceeds $0.50 monthly cap!
        work_b = self.fx.api('/api/eser', {'title': 'Eser B', 'kind': 'Şarkı', 'rooms': ['Müzisyen']})['id']
        work_c = self.fx.api('/api/eser', {'title': 'Eser C', 'kind': 'Şarkı', 'rooms': ['Müzisyen']})['id']
        with atolye.database() as db:
            db.execute(
                'INSERT INTO model_usage VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                ('u1', self.fx.work, 's', 'p', 'gemini-3.1-pro-preview', 'Tamamlandı', 150_000, 100, 100, '', '2027-04-02T10:00:00+00:00'),
            )
            db.execute(
                'INSERT INTO model_usage VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                ('u2', work_b, 's', 'p', 'gemini-3.1-pro-preview', 'Tamamlandı', 300_000, 100, 100, '', '2027-04-03T10:00:00+00:00'),
            )
        with self.assertRaises(RuntimeError) as ctx_m:
            with model_usage.reserve(atolye.database, work_c, 's2', 'test', 'gemini-3.1-pro-preview', 100_000, now_iso=now_iso):
                pass
        self.assertIn('aylık ücretli model üst sınırı', str(ctx_m.exception))

    def test_6_k4_allow_full_text_ai_privacy_shield_blocks_prompt_and_room_chat(self):
        book_id = self.fx.api('/api/eser', {
            'title': 'Mühürlü Şiir Kitabı', 'kind': 'Kitap', 'rooms': ['Redaktör', 'Kurgu'],
        })['id']
        secret_line = 'GIZLI_MUHURLU_SIIR_MISRASI_998877'
        asset = self.fx.api(
            '/api/eser-dosya?' + urlencode({'work': book_id, 'name': 'muhurlu_siir.txt'}),
            binary=f'{secret_line}\nİkinci gizli dize.\n'.encode('utf-8'),
        )

        # Sahip bu eserde tam metni elle kapatır (otomatik kural artık açık bırakır).
        self.fx.api('/api/otonomi-kurallari', {
            'action': 'work_permission', 'work': book_id, 'allow_full_text_ai': False,
        })
        with atolye.database() as db:
            stage = {'room': 'Redaktör', 'agent': 'Editör', 'title': 'Kapak ve arka kapak', 'focus': 'Özet değerlendirme'}
            prompt_blocked = atelier_hierarchy._specialist_prompt(
                db, book_id, stage, 'Arka kapak stratejisi kur', 0, 1, root=atolye.asset_root(),
            )
            self.assertNotIn(secret_line, prompt_blocked)
            self.assertIn('tam_metin_gizlilik_kalkani', prompt_blocked)

        # Room Gemini chat attaching this poem file MUST be rejected!
        with patch.object(atolye, 'API_KEY', 'test-key'):
            err = self.fx.rejected('/api/sohbet-onizle', {
                'work': book_id, 'room': 'Redaktör', 'agent': 'Editör',
                'message': 'Dosyayı incele', 'mode': 'gemini', 'assets': [asset['id']],
            })
            self.assertIn('tam metin koruması', err.lower())

        # Explicitly granting allow_full_text_ai=True opens access cleanly
        self.fx.api('/api/otonomi-kurallari', {
            'action': 'work_permission', 'work': book_id, 'allow_full_text_ai': True,
        })
        with atolye.database() as db:
            prompt_allowed = atelier_hierarchy._specialist_prompt(
                db, book_id, stage, 'Arka kapak stratejisi kur', 0, 1, root=atolye.asset_root(),
            )
            self.assertIn(secret_line, prompt_allowed)
        # Kitap metni taşıyan eser: yalnız ücretsiz anahtar varken metin gönderilmez.
        with patch.object(atolye, 'API_KEY', 'test-key'):
            err = self.fx.rejected('/api/sohbet-onizle', {
                'work': book_id, 'room': 'Redaktör', 'agent': 'Editör',
                'message': 'Dosyayı incele', 'mode': 'gemini', 'assets': [asset['id']],
            })
            self.assertIn('ücretsiz katmana gitmez', err)
        # Ücretli anahtar bağlıyken metin gider.
        atolye.autonomy_policy.set_paid_gemini(True)
        self.addCleanup(atolye.autonomy_policy.set_paid_gemini, False)
        with patch.object(atolye, 'API_KEY', 'test-key'), patch.object(atolye, 'API_KEY_PAID', 'paid-key'):
            preview = self.fx.api('/api/sohbet-onizle', {
                'work': book_id, 'room': 'Redaktör', 'agent': 'Editör',
                'message': 'Dosyayı incele', 'mode': 'gemini', 'assets': [asset['id']],
            })
            self.assertIn(secret_line, preview['prompt'])

    def test_7_kurgu_9_16_reels_mp4_and_svg_fallback_and_safe_video_publication_guard(self):
        # Connect Instagram, YouTube, and X accounts
        self.fx.api('/api/sosyal-hesaplar', {
            'action': 'save', 'provider': 'instagram', 'account_id': 'ig_meczup_085',
            'label': 'Meczup IG', 'is_primary': True, 'access_token': 'ig-tok', 'expires_in': 3600,
        })
        self.fx.api('/api/sosyal-hesaplar', {
            'action': 'save', 'provider': 'youtube', 'account_id': 'yt_meczup_085',
            'label': 'Meczup YT', 'is_primary': True, 'access_token': 'yt-tok', 'expires_in': 3600,
        })
        self.fx.api('/api/sosyal-hesaplar', {
            'action': 'save', 'provider': 'x', 'account_id': 'x_meczup_085',
            'label': 'Meczup X', 'is_primary': True, 'access_token': 'x-tok', 'expires_in': 3600,
        })

        # A. With FFmpeg available: Kurgu produces a real 9:16 H.264/AAC .mp4 for Instagram & YouTube!
        with atolye.database() as db:
            res_mp4 = character_engine.generate_post(
                db, {'topic': 'Gece lambası altında sakin müzik notu', 'platforms': ['Instagram', 'YouTube']},
                root=atolye.asset_root(), model_call=lambda _: '{"Instagram": "Lamba sönmeden bir nota daha.", "YouTube": "Bu videoda gece kaydı var.", "X": "Kart testi."}',
            )
            ig_post = next(p for p in res_mp4['posts'] if p['platform'] == 'Instagram')
            yt_post = next(p for p in res_mp4['posts'] if p['platform'] == 'YouTube')
            self.assertEqual(ig_post['media_kind'], 'mp4')
            self.assertEqual(yt_post['media_kind'], 'mp4')
            mp4_path = atolye.asset_root() / ig_post['media_asset_id']
            self.assertTrue(mp4_path.exists())
            mp4_head = mp4_path.read_bytes()[:64]
            self.assertIn(b'ftyp', mp4_head)

            # Approving MP4 posts schedules real automatic modes AND inserts publication_youtube!
            dec_ig = character_engine.decide_post(db, {'id': ig_post['id'], 'decision': 'approve'})
            dec_yt = character_engine.decide_post(db, {'id': yt_post['id'], 'decision': 'approve'})
            pub_ig = db.execute('SELECT * FROM publication WHERE id=?', (dec_ig['publication_id'],)).fetchone()
            pub_yt = db.execute('SELECT * FROM publication WHERE id=?', (dec_yt['publication_id'],)).fetchone()
            pub_yt_meta = db.execute('SELECT * FROM publication_youtube WHERE publication=?', (dec_yt['publication_id'],)).fetchone()
            self.assertEqual(pub_ig['mode'], 'instagram_reel')
            self.assertEqual(pub_ig['asset'], ig_post['media_asset_id'])
            self.assertEqual(pub_yt['mode'], 'youtube_private')
            self.assertIsNotNone(pub_yt_meta)

        # B. Without FFmpeg (MatePad tablet simulation): Kurgu produces a 1080x1920 SVG card,
        # and approving Instagram safely falls back to 'manual' (NEVER crashing start_social_publication!) while X stays 'live'!
        with patch('shutil.which', return_value=None):
            with atolye.database() as db:
                res_svg = character_engine.generate_post(
                    db, {'topic': 'Tablette FFmpeg yokken Meczup kart testi', 'platforms': ['Instagram', 'X']},
                    root=atolye.asset_root(), model_call=lambda _: '{"Instagram": "Lamba sönmeden bir nota daha.", "YouTube": "Bu videoda gece kaydı var.", "X": "Kart testi."}',
                )
                ig_svg = next(p for p in res_svg['posts'] if p['platform'] == 'Instagram')
                x_txt = next(p for p in res_svg['posts'] if p['platform'] == 'X')
                self.assertEqual(ig_svg['media_kind'], 'svg_card')
                svg_text = (atolye.asset_root() / ig_svg['media_asset_id']).read_text(encoding='utf-8')
                self.assertIn('<svg', svg_text)
                self.assertIn('#8fb7c9', svg_text)  # C1: konusu sanat olmayan kart sade renkte; amber yalnız Ses ve Yankı'da
                self.assertNotIn('#e2a452', svg_text)
                self.assertEqual(x_txt['media_asset_id'], '')

                dec_ig_svg = character_engine.decide_post(db, {'id': ig_svg['id'], 'decision': 'approve'})
                dec_x = character_engine.decide_post(db, {'id': x_txt['id'], 'decision': 'approve'})
                pub_ig_svg = db.execute('SELECT * FROM publication WHERE id=?', (dec_ig_svg['publication_id'],)).fetchone()
                pub_x = db.execute('SELECT * FROM publication WHERE id=?', (dec_x['publication_id'],)).fetchone()
                self.assertEqual(pub_ig_svg['mode'], 'manual')
                self.assertEqual(pub_x['mode'], 'live')

    def test_8_single_call_6_subat_batch_and_lean_meczup_chat_tokens(self):
        # A. 6 Şubat across YouTube + X + Instagram uses ONLY 1 single Pro call (not 3!)
        calls = []

        def batch_tier_call(tier, prompt):
            calls.append((tier, prompt))
            return json.dumps({
                'YouTube': '6 Şubat anması: YouTube sakin belgesel notu.',
                'X': '6 Şubat: Unutmadık, sessiz saygıyla.',
                'Instagram': '6 Şubat: Kömür karanlığında yanan sakin bir anı ışığı.',
            }, ensure_ascii=False)

        feb5 = datetime(2028, 2, 5, 9, 0, tzinfo=timezone.utc)
        created = character_engine.proactive_cycle(
            atolye.database, model_call_by_tier=batch_tier_call, now=feb5, root=atolye.asset_root(),
        )
        self.assertEqual(len(created), 3)
        self.assertEqual(len(calls), 1, 'Multi-platform 6 Şubat must use ONE single batch LLM call, not 3!')
        self.assertEqual(calls[0][0], 'strong')
        self.assertTrue(all(p['agent'] == 'Araştırmacı' and p['used_core_triad'] == 1 for p in created))
        by_plat = {p['platform']: p for p in created}
        self.assertIn('YouTube sakin belgesel', by_plat['YouTube']['body'])
        self.assertIn('sessiz saygıyla', by_plat['X']['body'])
        self.assertIn('sakin bir anı ışığı', by_plat['Instagram']['body'])

        # B. Meczup chat lean context: short greeting is drastically smaller than full work query
        for i in range(12):
            wid = self.fx.api('/api/eser', {'title': f'Deneme Eseri {i}', 'kind': 'Şarkı', 'rooms': ['Müzisyen']})['id']
            self.fx.api('/api/hafiza', {
                'work': wid, 'room': 'Müzisyen', 'agent': '', 'kind': 'Karar',
                'note': f'Uzun karar notu {i}: ' + ('akustik gitar piyano düzenleme ayrıntısı ' * 25),
            })
        with atolye.database() as db:
            short_ctx = meczup_dialogue.context(db, {'message': 'Merhaba', 'include_shared': True}, root=atolye.asset_root())
            deep_ctx = meczup_dialogue.context(
                db, {'message': 'Deneme Eseri 1 için aranjman kararlarımızı ayrıntılı karşılaştır.', 'include_shared': True},
                root=atolye.asset_root(),
            )
            self.assertLess(len(short_ctx['prompt']), len(deep_ctx['prompt']) * 0.65)
            self.assertLessEqual(short_ctx['shared_summary']['hafıza'], 5)
            self.assertLessEqual(short_ctx['shared_summary']['eser'], 10)

            # C. Built-in Diyanet religious holiday detection (YYYY-MM-DD)
            mar7 = datetime(2027, 3, 7, 9, 0, tzinfo=timezone.utc)
            upcoming_ramazan = character_engine.upcoming_special_days(db, days_ahead=3, now=mar7)
            self.assertTrue(any('Ramazan Bayramı' in d['title'] for d in upcoming_ramazan))

        # D. /api/atolye live activeRoomsCount and activeAgentsCount reflect active room jobs
        self.fx.job()
        status = self.fx.api('/api/atolye')
        self.assertGreaterEqual(status['activeRoomsCount'], 1)
        self.assertGreaterEqual(status['activeAgentsCount'], 1)


if __name__ == '__main__':
    unittest.main()
