"""GEL-025 Living Agenda, Independent Specialist Research, Automation Gap Fixes & Zero External Brand Tests."""
from datetime import datetime, timezone
from pathlib import Path
import re
import unittest
from unittest.mock import patch

import test_workflow_operations as fixtures
import atolye
import atelier_hierarchy
import character_engine
import community_sync
import learning_loop
import personal_runtime
import social_accounts
import source_research


SAMPLE_AGENDA_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <title>Meczup Gundem Test</title>
  <item>
    <guid>music-2026-1</guid>
    <title>Bagimsiz akustik muzik ve beste sahnesinde yeni dalga</title>
    <link>https://example.org/muzik-yeni-dalga</link>
    <description>Akustik gitar ve sade vokal besteleri dinleyicilerde buyuk ilgi goruyor.</description>
    <pubDate>Wed, 02 Dec 2026 09:00:00 GMT</pubDate>
  </item>
  <item>
    <guid>contest-2026-2</guid>
    <title>2027 Ulusal Siir ve Beste Yarisma Cagrisi Acildi</title>
    <link>https://example.org/siir-beste-yarisma-2027</link>
    <description>Bagimsiz sanatcilar icin odul ve festival basvuru cagrisi yayimlandi.</description>
    <pubDate>Wed, 02 Dec 2026 10:00:00 GMT</pubDate>
  </item>
</channel></rss>"""


class Gel025LivingAgendaAndAutomationGapsTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def test_1_agenda_feeds_autonomous_posts_research_pitches_and_opportunity_capture(self):
        # Built-in toggleable agenda feeds exist on init and custom feeds can be saved/toggled/deleted
        ov = self.fx.api('/api/karakter-akisi')
        self.assertGreaterEqual(len(ov.get('agenda_feeds') or []), 5)

        saved = self.fx.api('/api/karakter-akisi', {
            'action': 'agenda_feed_save',
            'name': 'Test Kültür Akışı',
            'url': 'https://example.org/test-kultur.xml',
            'domain': 'muzik',
            'enabled': True,
        })['feed']
        self.assertTrue(saved['enabled'])
        toggled = self.fx.api('/api/karakter-akisi', {
            'action': 'agenda_feed_save', 'id': saved['id'], 'enabled': False,
        })['feed']
        self.assertFalse(toggled['enabled'])
        self.fx.api('/api/karakter-akisi', {'action': 'agenda_feed_delete', 'id': saved['id']})

        # Disable all default feeds except one so mocked scan is deterministic and fast
        with atolye.database() as db:
            db.execute("UPDATE character_agenda_feeds SET enabled=0")
            db.execute("UPDATE character_agenda_feeds SET enabled=1 WHERE id='agenda-muzik'")

        scan_res = character_engine.scan_agenda_feeds(
            atolye.database,
            force=True,
            fetcher=lambda _url: SAMPLE_AGENDA_RSS,
            now=datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(scan_res['scanned'], 1)
        self.assertEqual(scan_res['events'], 2)

        ai_calls = []
        synth = character_engine.agenda_research_cycle(
            atolye.database,
            model_call_by_tier=lambda tier, prompt: (ai_calls.append(tier) or '{"alaka":8,"title":"Akustik Gece Etüdü","commentary":"Sade akustik dalgadan esinle 1 dakikalık etüt önerisi.","option_a":"Müzisyen odasında akustik eskiz başlat","option_b":"Arşivle"}'),
            now=datetime(2026, 12, 2, 10, 5, tzinfo=timezone.utc),
            root=atolye.asset_root(),
        )
        self.assertEqual(synth['posts_created'], 2)
        self.assertEqual(synth['pitches_created'], 2)
        self.assertGreaterEqual(len(ai_calls), 2)

        # Verify 2nd run is a strict 0-token idempotent no-op!
        before_calls = len(ai_calls)
        synth2 = character_engine.agenda_research_cycle(
            atolye.database,
            model_call_by_tier=lambda tier, prompt: (ai_calls.append(tier) or 'should not run'),
            now=datetime(2026, 12, 2, 11, 0, tzinfo=timezone.utc),
            root=atolye.asset_root(),
        )
        self.assertEqual(synth2['posts_created'], 0)
        self.assertEqual(synth2['pitches_created'], 0)
        self.assertEqual(len(ai_calls), before_calls)

        # Verify research pitches surface in Bugün, Phone Summary, and /api/atolye live counts!
        bugun = self.fx.api('/api/bugun')
        pitch_items = [i for i in bugun['items'] if i['kind'] == 'research_pitch']
        self.assertEqual(len(pitch_items), 2)
        self.assertTrue(all(i['lane'] == 'approval' for i in pitch_items))

        phone = self.fx.api('/api/telefon-ozet')
        self.assertEqual(len(phone['research_pitches']), 2)
        self.assertGreaterEqual(phone['status']['pending_total'], 4)

        status = self.fx.api('/api/atolye')
        self.assertEqual(status['pendingResearchPitches'], 2)

        # Verify competition headline auto-captured into opportunities when domain is firsat_yarisma
        with atolye.database() as db:
            db.execute("DELETE FROM source_events")
            db.execute("DELETE FROM character_posts")
            db.execute("DELETE FROM trend_project_pitches")
        contest_rss = b"""<rss><channel><item>
          <guid>grant-99</guid>
          <title>2027 Bagimsiz Sanat Festivali ve Odul Cagrisi</title>
          <link>https://example.org/festival-odul-cagrisi-2027</link>
          <description>Yeni basvuru fonu ve yarisma cagrisi duyuruldu.</description>
        </item></channel></rss>"""
        character_engine.scan_agenda_feeds(
            atolye.database, force=True, fetcher=lambda _u: contest_rss,
            now=datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc),
        )
        opp_res = character_engine.agenda_research_cycle(
            atolye.database, now=datetime(2026, 12, 3, 10, 5, tzinfo=timezone.utc),
        )
        # L11 (Ö23): Meczup okumadan anahtar kelimeyle fırsat açılmaz.
        self.assertEqual(opp_res['opportunities_created'], 0)
        # M5: model yokken Meczup süzgeci çalışmadı → kalıp paylaşım taslağı ve bağımsız öneri açılmaz.
        self.assertEqual((opp_res['posts_created'], opp_res['pitches_created']), (0, 0))
        opp_res = character_engine.agenda_research_cycle(
            atolye.database,
            # L4 (Ö22): öneri kartı modelin kendi yorumuyla açılır (commentary + option_a).
            model_call_by_tier=lambda tier, prompt: '{"alaka":8,"keep":true,"meczup_note":"Çağrı Meczup çizgisine uygun.","commentary":"Ödül çağrısı başvuruya uygun.","option_a":"Başvuru taslağı hazırla"}',
            now=datetime(2026, 12, 3, 10, 6, tzinfo=timezone.utc),
        )
        self.assertEqual(opp_res['pitches_created'], 1)
        # Meczup "işine yarar" dedi → fırsat, okunur kaynak tarihiyle ve eksiksiz kaydedilir.
        self.assertEqual(opp_res['opportunities_created'], 1)
        opps = self.fx.api('/api/firsatlar')['items']
        opp = next(o for o in opps if o['url'] == 'https://example.org/festival-odul-cagrisi-2027')
        self.assertEqual((opp['priority'], opp['reason']), ('incelemeye_deger', 'Çağrı Meczup çizgisine uygun.'))
        self.assertNotIn('[Otomatik', opp['note'])

        # Approving the research pitch from Phone auto-launches a real room chain!
        pitch_id = opp_res['pitches'][0]['id']
        dec = self.fx.api('/api/telefon-karar', {
            'kind': 'research_pitch', 'id': pitch_id, 'decision': 'approved', 'launch_chain': True,
        })
        self.assertEqual(dec['state'], 'approved')
        self.assertTrue(dec.get('launched_chain', {}).get('id'))
        self.assertTrue(dec.get('job'))

    def test_2_accepted_custom_specialist_activates_and_ai_post_revision_rewrites(self):
        # 3 topics in uncovered AI/tech domain trigger proposal
        for idx in range(3):
            res = self.fx.api('/api/karakter-akisi', {
                'action': 'generate',
                'topic': f'Yeni yapay zekâ yazılım modeli deneyi {idx}',
                'platform': 'x',
            })
        sug = res['specialist_suggestion']
        self.assertIsNotNone(sug)
        self.assertEqual(sug['domain'], 'yapay_zeka_teknoloji')

        # Approve the new specialist
        self.fx.api('/api/karakter-akisi', {
            'action': 'specialist_decision', 'id': sug['id'], 'decision': 'approved',
        })
        # Next topic in that domain MUST route directly to the approved specialist (NOT core triad!)
        post_after = self.fx.api('/api/karakter-akisi', {
            'action': 'generate',
            'topic': 'Yerel yapay zekâ yazılım otomasyonu güncellemesi',
            'platform': 'instagram',
        })['post']
        self.assertEqual(post_after['agent'], 'Teknoloji ve Yapay Zekâ Uzmanı')
        self.assertEqual(post_after['used_core_triad'], 0)

        # AI-backed revision rewrites body cleanly AND regenerates the 9:16 Kurgu card
        old_media = post_after['media_asset_id']
        with atolye.database() as db:
            revised = character_engine.decide_post(
                db,
                {'id': post_after['id'], 'decision': 'revise', 'note': 'Daha sade ve şiirsel bir dille kısalt'},
                model_call=lambda _p: 'Teknoloji hızlanırken insan sesi sade kalmalı.',
                root=atolye.asset_root(),
            )
        self.assertEqual(revised['body'], 'Teknoloji hızlanırken insan sesi sade kalmalı.')
        self.assertNotEqual(revised['media_asset_id'], old_media)

    def test_3_auto_skill_growth_after_three_similar_revisions_surfaces_in_bugun_and_phone(self):
        launched = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'launch', 'work': self.fx.work, 'route': 'room', 'room': 'Redaktör',
            'title': 'Dize Sadelestirme', 'instruction': 'Kısa şiirsel not hazırla.',
            'request_id': 'req-skill-growth-auto',
        })
        for _ in range(8):
            st = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='sg-1')
            if isinstance(st, dict) and st.get('kind') in ('idle', 'awaiting_owner_approval'):
                break
        # GEL-026-B1: three similar revisions -> a concrete rule proposal (awaits explicit owner approval!)
        for i, feedback in enumerate(('Slogan kullanma, yalın Türkçe yaz.', 'Slogan yok; yalın ve sakin Türkçe yaz.',
                                      'Yine slogan var, kullanma; yalın Türkçe yaz.'), 1):
            self.fx.api('/api/hiyerarsi-islem', {
                'action': 'decide', 'work': self.fx.work, 'chain': launched['id'],
                'decision': 'revise', 'feedback': feedback, 'request_id': f'req-sg-r{i}',
            })
            for _ in range(8):
                st = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker=f'sg-{i + 1}')
                if isinstance(st, dict) and st.get('kind') in ('idle', 'awaiting_owner_approval'):
                    break
        bugun = self.fx.api('/api/bugun')
        sg_items = [i for i in bugun['items'] if i['kind'] == 'skill_growth']
        self.assertGreaterEqual(len(sg_items), 1)
        phone = self.fx.api('/api/telefon-ozet')
        self.assertGreaterEqual(len(phone['skill_growth_candidates']), 1)

        # Owner approves skill growth from Phone -> becomes versioned skill proposal
        approved = self.fx.api('/api/telefon-karar', {
            'kind': 'skill_growth', 'id': sg_items[0]['id'], 'decision': 'approved',
        })
        self.assertEqual(approved['state'], 'approved')
        self.assertTrue(approved['proposal_id'])

    def test_4_community_sync_flushes_queued_approved_replies_and_youtube_multiaccount_webm(self):
        # 4A. Queued approved comment reply gets flushed automatically by sync_cycle()
        with atolye.database() as db:
            social_accounts.save_account(
                db, atolye.DB.parent, provider='x', account_id='x-flush-1',
                label='Meczup X', access_token='tok-flush-x', remember=True,
            )
            res = community_sync.ingest_comments(
                db, atolye.DB.parent, platform='X', account_id='x-flush-1',
                items=[{'remote_comment_id': 'tw-900', 'author': 'dinleyici', 'body': 'Eline sağlık harika olmuş!'}],
                send_live=False,
            )
            self.assertEqual(res['added'][0]['state'], 'meczup_approved')
            self.assertEqual(res['added'][0]['remote_reply_id'], '')

        sent_calls = []
        def fake_http(url, token, method='GET', body=None, form=False):
            if method == 'POST' and '/tweets' in url:
                sent_calls.append((url, token, body))
                return {'data': {'id': 'reply-901'}}
            return {'data': []}

        cyc = community_sync.sync_cycle(atolye.database, atolye.DB.parent, http_call=fake_http, send_live=True)
        self.assertEqual(cyc['flushed_approved'], 1)
        self.assertEqual(len(sent_calls), 1)
        with atolye.database() as db:
            row = db.execute("SELECT state, remote_reply_id FROM live_comments WHERE remote_comment_id='tw-900'").fetchone()
            self.assertEqual(row['state'], 'replied')
            self.assertEqual(row['remote_reply_id'], 'reply-901')

        # 4B. send_youtube_publication supports multi-account social_accounts token AND .webm assets
        with atolye.database() as db:
            social_accounts.save_account(
                db, atolye.DB.parent, provider='youtube', account_id='UC1234567890123456789012',
                label='Meczup Müzik Kanalı', room='Müzisyen', access_token='yt-multi-tok', remember=True,
            )
        webm_id = self.fx.asset('25d-sahne.webm', b'\x1a\x45\xdf\xa3' + b'\x00' * 128)
        entry = {
            'id': 'p' * 32, 'account': 'UC1234567890123456789012', 'asset': webm_id,
            'work': self.fx.work, 'title': 'Meczup 2.5D Sahne', 'body': 'Açıklama',
            'for_children': 0, 'synthetic': 1, 'mode': 'youtube_private',
        }
        captured = {}
        def fake_upload(acc_id, path, size, title, fc, syn, **kwargs):
            captured.update({'acc_id': acc_id, 'name': path.name, 'token_override': kwargs.get('token_override')})
            return {'url': 'https://studio.youtube.com/video/AbCdEfGhIjK/edit'}

        with patch.object(atolye.YOUTUBE, 'account', return_value=None), \
             patch.object(atolye.YOUTUBE, 'upload', side_effect=fake_upload):
            st, url = atolye.send_youtube_publication(entry)
        self.assertEqual(st, 'Özel video yüklendi')
        self.assertEqual(captured['token_override'], 'yt-multi-tok')

    def test_5_zero_external_inspiration_names_in_user_visible_ui_and_model_reasons(self):
        banned = re.compile(r'\b(rues|hermes|yumurta|gstack|paperclip|openclaw|otopilot)\b', re.IGNORECASE)
        web_dir = Path(atolye.__file__).resolve().parent / 'web'
        for p in list(web_dir.glob('*.js')) + list(web_dir.glob('*.html')) + list(web_dir.glob('*.css')):
            text = p.read_text(encoding='utf-8')
            self.assertIsNone(banned.search(text), f'External name found in {p.name}')
            # Also verify no user-facing "Cinecode" brand text remains in web UI (excluding internal camelCase JS identifiers)
            self.assertIsNone(re.search(r'(?<![A-Za-z_])Cinecode\b', text), f'User-visible Cinecode brand found in {p.name}')

        for room, agent, txt in (
            ('Meczup', 'Meczup', 'Eşik planla'),
            ('social', 'Sosyal Medya Koordinatörü', 'Haftalık not'),
            ('ledger', 'Muhasebeci', 'Özet çıkar'),
        ):
            picked = atolye.choose_zero_token_stage_model(room, agent, txt)
            self.assertIsNone(banned.search(picked['reason']), f'External name in reason: {picked["reason"]}')
        self.assertGreaterEqual(atolye.ThreadingHTTPServer.request_queue_size, 64)

    def test_6_ten_room_open_research_free_model_specialization_and_meczup_pipeline(self):
        import json as _json
        import model_gateway

        # 1) All 10 rooms have seeded, customizable open-web research profiles (zero RSS cage!)
        ov = self.fx.api('/api/karakter-akisi')
        rooms = ov.get('room_research') or []
        self.assertEqual(len(rooms), 10)
        self.assertIn('free_research_model', ov)
        url = character_engine.open_web_search_url('bağımsız müzik akustik beste')
        self.assertTrue(url.startswith('https://news.google.com/rss/search?q='))

        saved = self.fx.api('/api/karakter-akisi', {
            'action': 'room_research_save',
            'room': 'Müzisyen',
            'queries': 'bağımsız akustik albüm vokal prodüksiyon',
            'enabled': True,
        })['room_research']
        self.assertEqual(saved['queries'], 'bağımsız akustik albüm vokal prodüksiyon')

        # 2) Free-first model resolver prioritizes $0 local/Ollama gateway over Gemini and NEVER burns Pro!
        with atolye.database() as db:
            model_gateway.configure(db, {
                'provider': 'local_openai',
                'model': 'qwen2.5:7b-local',
                'endpoint_url': 'http://127.0.0.1:11434/v1/chat/completions',
                'confirmed': True,
            })
        info = atolye.free_research_model_info()
        self.assertEqual(info['mode'], 'free_gateway')
        self.assertEqual(info['model'], 'qwen2.5:7b-local')

        local_calls = []
        with patch.object(model_gateway, 'call', side_effect=lambda _db, cid, prompt, **kw: (local_calls.append(prompt), 'Yerel ücretsiz model özeti.')[1]):
            ans = atolye.call_free_research_model('Müzik akımlarını özetle')
        self.assertEqual(ans, 'Yerel ücretsiz model özeti.')
        self.assertEqual(len(local_calls), 1)

        # 3) Works generically on ANY new work (never tied to Eşik / İz ve Gölge!)
        new_work = self.fx.api('/api/eser', {
            'title': 'Yeni Albüm Deneyi',
            'kind': 'Şarkı',
            'rooms': ['Müzisyen', 'Tasarı', 'Kurgu', 'social'],
        })['id']

        room_rss = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>
          <item>
            <guid>open-muzik-1</guid>
            <title>Bağımsız akustik vokal kayıtlarında oda akustiği tekniği</title>
            <link>https://example.org/oda-akustigi-vokal</link>
            <description>Doğal oda yankısı ve tek mikrofon kaydı akustik şarkı hissini güçlendiriyor (Yeni Albüm Deneyi kayıtlarına uygun).</description>
          </item>
          <item>
            <guid>open-muzik-2</guid>
            <title>Minimal gitar aranjmanlarında dinamik boşluk kullanımı</title>
            <link>https://example.org/dinamik-bosluk-aranjman</link>
            <description>Sade vokal öncesi sessiz aralıklar dinleyici bağını artırıyor; &lt;a href="https://news.example/x"&gt;Yeni Albüm Deneyi&lt;/a&gt;&amp;nbsp;</description>
          </item>
        </channel></rss>""".encode('utf-8')

        scanned = character_engine.scan_room_open_research(
            atolye.database,
            force=True,
            room='Müzisyen',
            fetcher=lambda _u: room_rss,
            now=datetime(2026, 12, 2, 11, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(scanned['rooms_scanned'], 1)
        self.assertEqual(scanned['events'], 2)

        free_prompts, tier_calls = [], []
        def fake_free(prompt):
            free_prompts.append(prompt)
            if '"option_a"' in prompt:  # L4 (Ö22): öneri kartı yalnız modelin kendi okumasıyla
                return _json.dumps({'title': 'Akustik etüt', 'commentary': 'Doğal oda akustiği özgün tınıyı güçlendirir.',
                                    'option_a': 'Müzisyen odasında akustik eskiz başlat', 'option_b': 'Arşivle'},
                                   ensure_ascii=False)
            return 'Doğal oda akustiği ve sade vokal boşlukları özgün tınıyı güçlendirir.'

        def fake_tier(tier, prompt):
            tier_calls.append(tier)
            return _json.dumps({
                'alaka': 8,
                'keep': True,
                'meczup_note': 'Meczup süzgeci: Müzik Atölyesi bulgusu Meczup Sanat çizgisiyle uyumlu.',
                'tasari_frame': 'Tasarı Odası: Sade stüdyo güncesi çerçevesi kuruldu.',
                'kurgu_angle': 'Kurgu Atölyesi: 9:16 dikey akustik sahne fikri eklendi.',
                'social_copy': 'Doğal oda akustiği ve tek mikrofon kaydı üzerine Müzik Atölyesi notu.',
            }, ensure_ascii=False)

        synth = character_engine.agenda_research_cycle(
            atolye.database,
            free_model_call=fake_free,
            model_call_by_tier=fake_tier,
            now=datetime(2026, 12, 2, 11, 5, tzinfo=timezone.utc),
            root=atolye.asset_root(),
        )
        # Agent specialization: 2 research insights recorded -> automatic Meczup-filtered skill growth candidate!
        self.assertGreaterEqual(synth['lessons_created'], 2)
        self.assertGreaterEqual(synth['skills_proposed'], 1)
        self.assertGreaterEqual(len(free_prompts), 2)
        self.assertNotIn('strong', tier_calls, 'Routine open-web research must NEVER burn expensive Pro tier')

        with atolye.database() as db:
            lessons = db.execute("SELECT * FROM work_lessons WHERE work=? AND kind='research_insight'", (new_work,)).fetchall()
            self.assertGreaterEqual(len(lessons), 2)
            mem_rows = db.execute("SELECT * FROM memory WHERE work=? AND note LIKE 'Alan araştırması uzmanlık notu:%'", (new_work,)).fetchall()
            self.assertGreaterEqual(len(mem_rows), 2)
            pending_skills = learning_loop.list_all_pending_candidates(db)
            mine = [c for c in pending_skills if c['work'] == new_work]
            self.assertTrue(mine)
            # M5: ad Türkçe (iç anahtar yok), "Meczup süzgeci" iddiası yok (süzgeç çalışmadı), HTML yok.
            self.assertTrue(all('muzik' not in c['skill_name'] and 'müzik ve beste' in c['skill_name'] for c in mine))
            self.assertTrue(all('Meczup süzgeci' not in c['rationale'] + c['description'] for c in mine))
            self.assertTrue(all('<a' not in c['proposed_instructions'] and '&nbsp;' not in c['proposed_instructions'] for c in mine))
            # İlgisiz esere (fikstürdeki "Eşik") hiçbir ders bağlanmaz.
            self.assertFalse(db.execute("SELECT 1 FROM work_lessons WHERE work=? AND kind='research_insight'",
                                        (self.fx.work,)).fetchone())

        # Multi-room publishing pipeline (`Uzman Oda -> Meczup -> Tasarı ve Kurgu -> Sosyal Medya`) stored on post
        self.assertGreaterEqual(synth['posts_created'], 1)
        trace = synth['posts'][0].get('pipeline_trace') or []
        self.assertEqual(len(trace), 4)
        self.assertEqual([s['room'] for s in trace], ['Müzik Atölyesi', 'Meczup', 'Tasarı ve Kurgu', 'Sosyal Medya'])

        # Pitch includes both Meczup filter and Tasarı & Kurgu framing
        self.assertGreaterEqual(synth['pitches_created'], 1)
        self.assertIn('Meczup süzgeci:', synth['pitches'][0]['commentary'])
        self.assertIn('Tasarı & Kurgu fikri:', synth['pitches'][0]['commentary'])

        # Surfaces in Bugün AND Phone approvals!
        bugun = self.fx.api('/api/bugun')
        self.assertTrue(any(i.get('kind') == 'skill_growth' for i in bugun['items']))
        phone = self.fx.api('/api/telefon-ozet')
        self.assertGreaterEqual(len(phone.get('skill_growth_candidates') or []), 1)
        self.assertTrue(any(len(p.get('pipeline_trace') or []) == 4 for p in phone.get('character_posts') or []))

    def test_7_tasari_radar_multi_room_deep_dive_chat_control_1click_skill_and_cross_work_expertise(self):
        """Verify all 6 living research upgrades:
        1) Tasarı Active Radar (20m) -> Meczup noise filter + multi-room routing -> immediate deep dive (no 12h wait)
        2) Per-room 1/3/5h periods + toggle + multi-room instant scan (`rooms=[...]`)
        3) Natural-language chat control via Meczup chat AND Room/Agent chat (while ordinary chat stays untouched)
        4) Single-click skill growth activation (no double approval!)
        5) Cross-work carryover of approved skills + research_insight expertise into a brand-new work
        6) On-demand live task research grounding in atelier_hierarchy._specialist_prompt + Radar İz Defteri
        """
        from unittest.mock import patch
        import agent_skills
        import atelier_hierarchy
        import studio_automation

        # 1) Tasarı Active Radar -> Meczup filters noise & routes real multi-domain signal to 2+ rooms for instant deep dive!
        radar_xml = """<rss><channel><item>
          <guid>radar-noise-1</guid>
          <title>Süper Lig maç skoru ve transfer haberi gündemi</title>
          <link>https://example.org/spor-gurultu</link>
          <description>Maç skoru ve transfer dedikodusu.</description>
        </item><item>
          <guid>radar-art-1</guid>
          <title>2027 Uluslararası Müzikli Şiir ve Kısa Film Festivali Açık Çağrısı</title>
          <link>https://example.org/muzikli-siir-kisa-film-2027</link>
          <description>Bağımsız akustik beste, şiir anlatımı ve kısa film kurgu projeleri için ödüllü çağrı.</description>
        </item></channel></rss>""".encode('utf-8')

        deep_xml = """<rss><channel><item>
          <guid>deep-1</guid>
          <title>Festival şartnamesi: bağımsız müzikli kısa filmlerde ses ve kurgu kriterleri</title>
          <link>https://example.org/festival-detay-2027</link>
          <description>Jüri özgün akustik vokal, sade kurgu ritmi ve çok dilli altyazı arıyor.</description>
        </item></channel></rss>""".encode('utf-8')

        fetched_urls = []

        def fake_radar_fetch(url):
            fetched_urls.append(url)
            if len(fetched_urls) == 1:
                return radar_xml
            return deep_xml

        radar_res = character_engine.tasari_radar_cycle(
            atolye.database,
            force=True,
            fetcher=fake_radar_fetch,
            now=datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc),
            root=atolye.asset_root(),
        )
        self.assertTrue(radar_res['ran'])
        self.assertEqual(radar_res['signals'], 2)
        self.assertEqual(radar_res['filtered'], 1, 'Meczup must filter irrelevant sports noise')
        self.assertEqual(radar_res['routed'], 1, 'Meczup must route genuine multi-domain cultural signal')
        deep_rooms = [d['room'] for d in radar_res['deep_dives']]
        self.assertGreaterEqual(len(deep_rooms), 2, f'Multi-room routing expected >=2 rooms, got {deep_rooms}')
        self.assertGreaterEqual(len(fetched_urls), 3, 'Tasarı radar + each routed room must run its own deep search')

        # Radar İz Defteri recorded both the filtered noise and the multi-room routed signal!
        ov = self.fx.api('/api/karakter-akisi')
        log_verdicts = {lg['meczup_verdict'] for lg in ov.get('radar_log') or []}
        self.assertIn('filtered', log_verdicts)
        self.assertIn('routed', log_verdicts)
        self.assertEqual(ov['radar_settings']['routed_count'], 1)

        # 2) Per-room 1 / 3 / 5h periods + toggle + multi-room instant scan
        self.fx.api('/api/karakter-akisi', {'action': 'room_research_save', 'room': 'Müzisyen', 'interval_hours': 1, 'enabled': True})
        self.fx.api('/api/karakter-akisi', {'action': 'room_research_save', 'room': 'Kurgu', 'interval_hours': 5, 'enabled': True})
        scan_two = character_engine.scan_room_open_research(
            atolye.database,
            rooms=['Müzisyen', 'Kurgu'],
            force=True,
            fetcher=lambda _u: deep_xml,
            now=datetime(2026, 12, 2, 13, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(set(scan_two['rooms']), {'Müzisyen', 'Kurgu'})
        with atolye.database() as db:
            m_row = dict(db.execute("SELECT interval_hours, next_due FROM character_room_research WHERE room='Müzisyen'").fetchone())
            k_row = dict(db.execute("SELECT interval_hours, next_due FROM character_room_research WHERE room='Kurgu'").fetchone())
        self.assertEqual(m_row['interval_hours'], 1)
        self.assertEqual(k_row['interval_hours'], 5)
        self.assertTrue(m_row['next_due'].startswith('2026-12-02T14:00:00'), m_row['next_due'])
        self.assertTrue(k_row['next_due'].startswith('2026-12-02T18:00:00'), k_row['next_due'])

        # 3) Natural-language chat control via Meczup AND Room/Agent chat (normal chat stays untouched!)
        # 3a) Meczup multi-clause period command
        m1 = self.fx.api('/api/meczup-sohbet', {
            'mode': 'local', 'include_shared': False,
            'message': 'Sosyal Medya 1 saatte bir, Yazı Atölyesi 5 saatte bir tarasın',
            'request_id': f'{1001:032x}',
        })
        self.assertIn('Tamam (Meczup)', m1['reply'])
        # 3b) Meczup toggle off command + Tasarı radar interval command
        m2 = self.fx.api('/api/meczup-sohbet', {
            'mode': 'local', 'include_shared': False,
            'message': 'Finans odasının taramasını kapat',
            'request_id': f'{1002:032x}',
        })
        self.assertIn('kapatıldı', m2['reply'])
        m3 = self.fx.api('/api/meczup-sohbet', {
            'mode': 'local', 'include_shared': False,
            'message': 'Tasarı radarını 30 dk yap',
            'request_id': f'{1003:032x}',
        })
        self.assertIn('30 dk', m3['reply'])
        # 3c) Direct Room / Agent chat command (no room name needed — targets active room!)
        self.fx.api('/api/sohbet', {
            'work': self.fx.work, 'room': 'Müzisyen', 'agent': 'Müzisyen',
            'mode': 'local', 'message': '3 saatte bir taramaya çık',
            'include_memory': False, 'include_history': False,
        })
        # 3d) Ordinary chat ("Merhaba") is NEVER intercepted!
        m_normal = self.fx.api('/api/meczup-sohbet', {
            'mode': 'local', 'include_shared': False,
            'message': 'Merhaba Meczup, bugün nasılsın?', 'request_id': f'{1004:032x}',
        })
        self.assertNotIn('Tamam (Meczup):', m_normal['reply'])

        with atolye.database() as db:
            by_rm = {r['room']: r for r in character_engine.list_room_research(db)}
            self.assertEqual(by_rm['social']['interval_hours'], 1)
            self.assertEqual(by_rm['Redaktör']['interval_hours'], 5)
            self.assertFalse(by_rm['finance']['enabled'])
            self.assertEqual(by_rm['Müzisyen']['interval_hours'], 3)
            self.assertEqual(character_engine.get_radar_settings(db)['interval_minutes'], 30)

        # 4) Single-click skill growth activation (no double approval!) + 5) Cross-work carryover to a BRAND-NEW work!
        with atolye.database() as db:
            l1 = learning_loop.record(
                db, work=self.fx.work, room='Müzisyen', agent='Müzisyen',
                subject='cross-work-akustik-1', kind='research_insight',
                note='Oda akustiği mikrofonda düşük gürültü ve sade vokal dengesiyle öne çıkar.',
                evidence='https://example.org/festival-detay-2027',
            )
            cand = learning_loop.extract_skill_candidate(db, {
                'work': self.fx.work, 'room': 'Müzisyen', 'agent': 'Müzisyen',
                'lesson': l1['id'], 'skill_id': 'ozel-akustik-vokal-dengesi',
                'skill_name': 'Akustik Vokal Dengesi',
                'description': 'Canlı oda akustiğinde vokal ve enstrüman dengesini koru.',
                'improvement': 'Her beste taslağında oda akustiğini ve nefes boşluklarını koru; gereksiz kompresyon önerme; kaynaklı referansla ilerle.',
                'rationale': 'Açık müzik araştırmasından elde edilen uzmanlık becerisi.',
            })
            approved_sg = learning_loop.decide_skill_growth(db, {
                'work': self.fx.work, 'id': cand['id'], 'decision': 'approved', 'confirmed': True,
            })
            self.assertEqual(approved_sg['state'], 'approved')
            self.assertTrue(approved_sg.get('activated'), 'Single-click approval must activate the skill immediately!')
            # Verify no unapproved proposal left dangling
            prop_state = db.execute('SELECT state FROM agent_skill_proposals WHERE id=?', (approved_sg['proposal_id'],)).fetchone()[0]
            self.assertEqual(prop_state, 'Onaylandı')

        # Create a BRAND-NEW work (completely separate from self.fx.work — proves zero lock-in to old works!)
        brand_new_work = self.fx.api('/api/eser', {
            'title': 'Gelecek Yeni Proje', 'kind': 'Şarkı', 'rooms': ['Müzisyen', 'Tasarı', 'Kurgu']
        })['id']

        # 5 & 6) Brand-new work's specialist prompt inherits BOTH cross-work approved skill + research_insight lessons
        #        AND runs on-demand $0 live web research when goal asks for current/festival trends!
        with patch.object(studio_automation, 'fetch_feed', side_effect=lambda _u: deep_xml):
            with atolye.database() as db:
                prompt_text = atelier_hierarchy._specialist_prompt(
                    db, brand_new_work,
                    {'room': 'Müzisyen', 'agent': 'Müzisyen', 'title': 'Müzik Hazırlık', 'focus': 'Güncel akustik düzenleme', 'intra_agents': ('Müzisyen',)},
                    '2027 kısa film festivali için güncel akustik beste taslağı hazırla',
                    0, 1, root=atolye.asset_root(),
                )
                # Approved skill from old work carried automatically to brand-new work!
                self.assertIn('Akustik Vokal Dengesi', prompt_text)
                # Cross-work research_insight expertise carried automatically to brand-new work!
                self.assertIn('Oda akustiği mikrofonda düşük gürültü', prompt_text)
                # On-demand live task web research grounded the prompt!
                self.assertIn('anlik_guncel_web_arastirmasi', prompt_text)
                self.assertIn('Festival şartnamesi', prompt_text)
                # And logged into Radar İz Defteri!
                live_logs = [lg for lg in character_engine.list_radar_log(db, limit=10) if lg['source_kind'] == 'task_live_research']
                self.assertGreaterEqual(len(live_logs), 1)

        # 7) Cooperative shutdown guard: set stop event aborts radar/room/agenda scanners with 0 network calls!
        import threading
        stopped = threading.Event()
        stopped.set()
        def _must_not_fetch(_url):
            raise AssertionError('stop set iken ağ isteği yapılmamalı')
        self.assertFalse(character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=_must_not_fetch, stop=stopped)['ran'])
        self.assertEqual(character_engine.scan_room_open_research(atolye.database, force=True, fetcher=_must_not_fetch, stop=stopped)['rooms_scanned'], 0)
        self.assertEqual(character_engine.deep_research_for_room(atolye.database, 'Müzisyen', 'Deneme', fetcher=_must_not_fetch, stop=stopped)['findings'], 0)
        self.assertEqual(character_engine.scan_agenda_feeds(atolye.database, force=True, fetcher=_must_not_fetch, stop=stopped)['scanned'], 0)


if __name__ == '__main__':
    unittest.main()

