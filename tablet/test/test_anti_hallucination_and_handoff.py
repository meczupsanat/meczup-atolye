"""ES-07 Anti-hallucination / anti-overconfidence regression suite, DEVIR handoff brief,
smart 3-tier prompt routing, YouTube extras auto-listing, and 0.83 register coverage checks.
"""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sunucu'))
sys.path.insert(0, str(ROOT / 'test'))

import atolye
import company_ops
import development_register
import learning_loop
import orchestra_ops
import source_research
import workspace_tools as studio
import youtube_extras
import test_workflow_operations as fixtures


class AntiHallucinationAndHandoffTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.work))

    # --- ES-07: Anti-hallucination & anti-overconfidence ---

    def test_es07_unverified_claim_cannot_be_marked_verified_without_url(self):
        with atolye.database() as db:
            with self.assertRaises(ValueError):
                source_research.record_finding(db, {
                    'work': self.work,
                    'topic': 'Kurgusal iddia',
                    'source_says': 'Sözde istatistik: izlenme 10 kat arttı.',
                    'commentary': 'Bunu denemeliyiz.',
                    'verification': 'dogrulandi',
                    'url': '',
                })
            # Without a URL, only unverified / inference status is allowed.
            saved = source_research.record_finding(db, {
                'work': self.work,
                'topic': 'Doğrulanmamış hipotez',
                'source_says': 'Henüz dış bağlantı olmadan not alınan gözlem.',
                'commentary': 'Gerçek kaynak bağlanınca sınanmalı.',
                'verification': 'dogrulanamadi',
                'url': '',
            })
            self.assertEqual(saved['verification'], 'dogrulanamadi')

    def test_es07_superseded_decision_excluded_from_handoff_and_active_memory(self):
        with atolye.database() as db:
            old_id = studio.identifier()
            new_id = studio.identifier()
            now = studio.stamp()
            db.execute(
                "INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)",
                (old_id, self.work, 'Kurgu', 'Video Kurgucusu', 'Karar',
                 'ESKI_KARAR_SILINMELI: 4K bulut video kirala', None, 'test', '', now),
            )
            db.execute(
                "INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)",
                (new_id, self.work, 'Kurgu', 'Video Kurgucusu', 'Karar',
                 'GUNCEL_KARAR: Boyalı kare + Cinecode 2.5D ile sıfır video kredisi', old_id, 'test', '', now),
            )
            brief = orchestra_ops.handoff_brief(db, self.work)
        notes = [d['note'] for d in brief['decisions']]
        self.assertTrue(any('GUNCEL_KARAR' in n for n in notes))
        self.assertFalse(any('ESKI_KARAR_SILINMELI' in n for n in notes))
        self.assertNotIn('ESKI_KARAR_SILINMELI', brief['markdown'])
        self.assertIn('GUNCEL_KARAR', brief['markdown'])

    def test_es07_reviewer_cannot_rubber_stamp_with_open_blockers_or_self_approve(self):
        with atolye.database() as db:
            job_id = company_ops.make_job(db, {
                'work': self.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
                'title': 'ES-07 teslim testi', 'brief': 'Kısa kurgu taslağı',
            })
            # Producer cannot review own work
            with self.assertRaises(ValueError):
                orchestra_ops.record_structured_review(db, {
                    'work': self.work, 'job': job_id, 'producer': 'Video Kurgucusu',
                    'reviewer': 'Video Kurgucusu', 'karar': 'ONAY',
                })
            # Cannot approve while blockers exist
            with self.assertRaises(ValueError):
                orchestra_ops.record_structured_review(db, {
                    'work': self.work, 'job': job_id, 'producer': 'Video Kurgucusu',
                    'reviewer': 'Görsel Yönetmen', 'karar': 'ONAY',
                    'engeller': ['Ses seviyesi doğrulanmadı'],
                })

    def test_es07_handoff_brief_never_fabricates_completion_and_reports_real_blockers(self):
        with atolye.database() as db:
            job_id = company_ops.make_job(db, {
                'work': self.work, 'room': 'Tasarı', 'agent': 'Araştırmacı',
                'title': 'Kaynak doğrulama işi', 'brief': 'Gerçek kaynakları derle',
            })
            orchestra_ops.record_structured_review(db, {
                'work': self.work, 'job': job_id, 'producer': 'Araştırmacı',
                'reviewer': 'Proje Yürütücüsü', 'karar': 'DUZELT',
                'engeller': ['Birincil kaynak bağlantısı eksik'],
            })
            learning_loop.record(
                db, work=self.work, room='Tasarı', agent='Araştırmacı', subject='es07-ders',
                kind='failure', note='Doğrulanmamış rakamı kesin veri gibi yazma.', evidence='test',
            )
            orchestra_ops.save_free_limit(db, {
                'resource': 'gemini_free', 'label': 'Gemini ücretsiz',
                'period': 'daily', 'limit_units': 1000, 'used_units': 120,
            })

        body = self.fx.api(f'/api/devir-ozeti?work={self.work}')
        self.assertEqual(body['counts']['open_jobs'], 1)
        self.assertEqual(body['counts']['open_blockers'], 1)
        self.assertEqual(body['counts']['active_lessons'], 1)
        self.assertIn('Birincil kaynak bağlantısı eksik', body['markdown'])
        self.assertIn('doğrulanmamış cihaz', body['honesty_notice'])
        self.assertIn('engelini kapatıp', body['next_step'])

    # --- Smart 3-tier prompt recommendation ---

    def test_recommend_for_prompt_selects_cheap_standard_strong_honestly(self):
        cheap = self.fx.api('/api/orkestra-islem', {
            'action': 'recommend', 'text': 'Bu şiir listesini kısaca özetle ve etiketle.',
        })
        self.assertEqual(cheap['tier'], 'cheap')
        self.assertEqual(cheap['model'], 'gemini-3.5-flash-lite')

        std = self.fx.api('/api/orkestra-islem', {
            'action': 'recommend', 'text': 'Eşik bölümü için YouTube açıklaması ve İngilizce çeviri taslağı yaz.',
        })
        self.assertEqual(std['tier'], 'standard')

        strong = self.fx.api('/api/orkestra-islem', {
            'action': 'recommend', 'text': 'Canlı yayın onayı öncesi bütçe ve telif güvenliği denetimi yap.',
        })
        self.assertEqual(strong['tier'], 'strong')
        self.assertEqual(strong['model'], 'gemini-3.1-pro-preview')

    # --- YouTube extras auto-populated listing + live /api/atolye counts ---

    def test_youtube_extras_status_auto_populates_eligible_publications(self):
        with atolye.database() as db:
            pub_id = studio.identifier()
            now = studio.stamp()
            db.execute(
                "INSERT INTO publication(id,platform,account,title,body,work,asset,due,status,created,approved,series,result,mode) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (pub_id, 'YouTube', 'Meczup Test Kanalı', 'Eşik Özel', 'Açıklama',
                 self.work, None, now, 'Özel video yüklendi', now, now, None,
                 'https://www.youtube.com/watch?v=vidAuto1234', 'youtube_private'),
            )
            db.execute(
                "INSERT INTO episode_youtube_tracks VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (pub_id, 'en', json.dumps({'language': 'en'}), 'vidAuto1234', 'blocked', '', 1, now, 'timeout', '', ''),
            )
        yt = self.fx.api(f'/api/youtube-ek?work={self.work}')
        self.assertEqual(len(yt['eligible_publications']), 1)
        pub = yt['eligible_publications'][0]
        self.assertEqual(pub['id'], pub_id)
        self.assertEqual(pub['video'], 'vidAuto1234')
        self.assertTrue(pub['can_schedule'])
        self.assertEqual(pub['repairable_languages'][0]['language'], 'en')

    def test_atolye_status_reports_active_room_jobs(self):
        with atolye.database() as db:
            company_ops.make_job(db, {
                'work': self.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
                'title': 'Açık kurgu işi', 'brief': '2.5D kare akışı',
            })
        state = self.fx.api('/api/atolye')
        self.assertGreaterEqual(state['activeRoomJobs'], 1)
        self.assertIn('activeRuns', state)

    # --- 0.83 Development register & coverage guard ---

    def test_development_register_includes_gel023_and_passes_coverage_script(self):
        with atolye.database() as db:
            reg = development_register.listing(db)
        by_id = {row['id']: row for row in reg['items']}
        self.assertIn('GEL-023', by_id)
        self.assertEqual(by_id['GEL-023']['state'], 'source_candidate_083')
        self.assertEqual(by_id['GEL-001']['state'], 'device_pending')
        self.assertEqual(by_id['TICARI']['state'], 'deferred')
        proc = subprocess.run(
            [sys.executable, str(ROOT.parent / 'scripts/check_personal_coverage.py')],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)

    # --- RADAR_GOREVI structured opportunity fields & 7/3/1-day deadline alerts ---

    def test_radar_opportunity_structured_fields_and_7_3_1_day_deduplicated_alerts(self):
        import opportunities
        import studio_automation
        self.fx.api('/api/firsatlar', {
            'action': 'save',
            'title': 'MESAM 40. Yıl Beste Yarışması',
            'url': 'https://yarisma.mesam.org.tr/sartname.pdf',
            'due': '2026-11-30',
            'checked': '2026-11-23',
            'source_date': '2026-11-10',
            'work': self.work,
            'room': 'Müzisyen',
            'reason': 'Söz ve müzik yarışması',
            'proposed': 'AI yasağını kontrol et',
            'signal_scope': 'Resmi şartname',
            'priority': 'acil',
            'ai_policy': 'Söz, melodi ve seslendirmede AI yasak',
            'fee': '500 TL',
            'publication_requirement': 'Daha önce yayımlanmamış',
            'rights_review_status': 'Şartname incelenecek',
            'eligibility_unknowns': 'Rumuz ve teslim belgeleri teyit edilmeli',
        })
        self.fx.api('/api/firsatlar', {
            'action': 'save',
            'title': 'Kemal Özer Şiir Ödülü',
            'url': 'https://www.edebiyathaber.net/kemal-ozer-siir-odulu/',
            'due': '2027-01-31',
            'checked': '2026-11-23',
            'priority': 'bekle',
        })
        listed = self.fx.api('/api/firsatlar')['items']
        self.assertEqual(listed[0]['priority'], 'acil')
        self.assertIn('AI yasak', listed[0]['ai_policy'])
        self.assertEqual(listed[0]['fee'], '500 TL')

        with atolye.database() as db:
            db.execute("UPDATE studio_settings SET enabled=1 WHERE id=1")
            alerts = opportunities.upcoming_alerts(db, '2026-11-23')
            self.assertEqual(len(alerts), 1)
            self.assertEqual(alerts[0]['days_left'], 7)

        # Two consecutive cycles on day -7 must create exactly ONE deduplicated notice!
        studio_automation.cycle(atolye.database, atolye.asset_root(), now='2026-11-23T09:00:00+03:00')
        studio_automation.cycle(atolye.database, atolye.asset_root(), now='2026-11-23T10:00:00+03:00')
        with atolye.database() as db:
            notices = db.execute("SELECT title,body FROM studio_notices WHERE dedupe LIKE 'opp-due:%:7d'").fetchall()
        self.assertEqual(len(notices), 1)
        self.assertIn('7 gün kaldı', notices[0]['title'])
        self.assertIn('AI yasak', notices[0]['body'])

    # --- Direct room & agent chat without requiring a work first ---

    def test_general_room_and_agent_chat_without_work(self):
        from urllib.parse import urlencode
        # Room chat (multi-agent) works with empty work=''
        room_q = '/api/sohbet?' + urlencode({'work': '', 'room': 'Tasarı', 'agent': ''})
        room_state = self.fx.api(room_q)
        self.assertEqual(room_state['turns'], [])
        self.fx.api('/api/sohbet', {
            'work': '', 'room': 'Tasarı', 'agent': '',
            'message': 'Yeni fikirleri birlikte değerlendirelim.', 'mode': 'local',
        })
        room_after = self.fx.api(room_q)
        self.assertEqual(len(room_after['turns']), 1)
        self.assertIn('Proje Yürütücüsü', room_after['turns'][0]['replies'][0]['text'])
        self.assertIn('Araştırmacı', room_after['turns'][0]['replies'][0]['text'])

        # Direct 1:1 agent chat & memory save also work with empty work=''
        self.fx.api('/api/sohbet', {
            'work': '', 'room': 'Tasarı', 'agent': 'Proje Yürütücüsü',
            'message': 'Sadece seninle plan yapalım.', 'mode': 'local',
        })
        self.fx.api('/api/hafiza', {
            'work': '', 'room': 'Tasarı', 'agent': 'Proje Yürütücüsü',
            'kind': 'Karar', 'note': 'Genel atölye tasarım ilkesi.',
        })
        agent_q = '/api/sohbet?' + urlencode({'work': '', 'room': 'Tasarı', 'agent': 'Proje Yürütücüsü'})
        agent_after = self.fx.api(agent_q)
        self.assertEqual(len(agent_after['turns']), 1)
        self.assertTrue(any('Genel atölye tasarım ilkesi.' in m['note'] for m in agent_after['memory']))

        # Invalid room or agent is still strictly rejected
        with self.assertRaises(Exception):
            self.fx.api('/api/sohbet', {'work': '', 'room': 'OlmayanOda', 'agent': '', 'message': 'x', 'mode': 'local'})

    def test_smart_room_agent_selection_and_all_room_signals(self):
        # Room-specific specialist selection
        self.assertEqual(company_ops.pick_room_agent('finance', 'TCMB faiz kararı ve enflasyon'), 'Makro Analist')
        self.assertEqual(company_ops.pick_room_agent('finance', 'CSV strateji backtest sınaması'), 'Strateji Araştırmacısı')
        self.assertEqual(company_ops.pick_room_agent('analysis', 'Haftalık gündem ve trend akımı'), 'Gündem Editörü')
        self.assertEqual(company_ops.pick_room_agent('analysis', 'YouTube izlenme performans ölçümü'), 'Performans Analisti')
        self.assertEqual(company_ops.pick_room_agent('Tasarı', 'Açık kaynak araştırması yap'), 'Araştırmacı')
        self.assertEqual(company_ops.pick_room_agent('Tasarı', 'Genel iş planı'), 'Proje Yürütücüsü')
        self.assertEqual(company_ops.pick_room_agent('Kurgu', 'Yağlı boya görsel tarzı belirle'), 'Ressam')
        self.assertEqual(company_ops.pick_room_agent('Kurgu', 'Klip akışı'), 'Video Kurgucusu')

        # Meczup auto-routing covers finance, analysis, and ledger domains too
        self.assertIn('Makro Analist', atolye.task_roles('Piyasa özeti', 'TCMB faiz kararı ve enflasyon analizi'))
        self.assertIn('Fırsat Takipçisi', atolye.task_roles('Çağrı takibi', 'Yeni beste yarışma takvimini çıkar'))
        self.assertIn('Bütçe Takipçisi', atolye.task_roles('Harcama', 'Aylık fatura ve gider kaydı kontrolü'))

        # Direct room task without a work routes to the matching specialist inside that room
        with atolye.database() as db:
            assigned_macro, route = atolye.task_target(db, {
                'route': 'room', 'room': 'finance', 'title': 'Makro', 'brief': 'TCMB faiz ve enflasyon özeti',
            }, '')
            assigned_strat, _ = atolye.task_target(db, {
                'route': 'room', 'room': 'finance', 'title': 'Test', 'brief': 'CSV strateji backtest sınaması',
            }, '')
        self.assertEqual(route, 'room')
        self.assertEqual(assigned_macro, 'Makro Analist')
        self.assertEqual(assigned_strat, 'Strateji Araştırmacısı')


if __name__ == '__main__':
    unittest.main()
