"""Regression tests for Rues orchestra rules, honest researcher, multi-source trend radar,
Hermes-style skill growth candidates, and SQLite FTS5 scoped memory retrieval."""
import json
import unittest

import atolye
import company_ops
import inspiration_atlas
import learning_loop
import orchestra_ops
import source_research
import work_context
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_gel022 import identity


class OrchestraAndRadarTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.work))
            self.job = company_ops.make_job(db, {
                'work': self.work, 'room': 'Tasarı', 'agent': 'Araştırmacı',
                'title': 'Eşik araştırma brifi', 'brief': 'Kaynaklı inceleme ve deneme planı.',
                'review_criteria': 'Kaynak ve yorum ayrımı korunmalı.', 'route': 'meczup', 'explicit_room': True
            })

    def test_three_tier_model_routing_and_advisor_hierarchy(self):
        cheap = self.fx.api('/api/orkestra-islem', {'action': 'route', 'task_kind': 'ozet', 'risk': 'R1', 'environment': 'E1'})
        standard = self.fx.api('/api/orkestra-islem', {'action': 'route', 'task_kind': 'arastirma', 'risk': 'R2', 'environment': 'E1'})
        strong = self.fx.api('/api/orkestra-islem', {'action': 'route', 'task_kind': 'guvenlik_denetimi', 'risk': 'R3', 'environment': 'E2'})
        advisor = self.fx.api('/api/orkestra-islem', {'action': 'route', 'task_kind': 'danisman', 'risk': 'R3', 'environment': 'E2', 'executing_tier': 'standard'})
        self.assertEqual(cheap['tier'], 'cheap')
        self.assertEqual(standard['tier'], 'standard')
        self.assertEqual(strong['tier'], 'strong')
        self.assertEqual(advisor['tier'], 'advisor')
        self.assertLess(cheap['rank'], standard['rank'])
        self.assertLess(standard['rank'], strong['rank'])
        self.assertLess(strong['rank'], advisor['rank'])
        # Advisor cannot be weaker than or equal to executing tier.
        err = self.fx.rejected('/api/orkestra-islem', {'action': 'route', 'task_kind': 'danisman', 'executing_tier': 'advisor'})
        self.assertIn('daha güçlü', err)

    def test_verification_matrix_cells(self):
        e1_r1 = self.fx.api('/api/orkestra-islem', {'action': 'matrix', 'environment': 'E1', 'risk': 'R1'})
        e2_r3 = self.fx.api('/api/orkestra-islem', {'action': 'matrix', 'environment': 'E2', 'risk': 'R3'})
        e3_r2 = self.fx.api('/api/orkestra-islem', {'action': 'matrix', 'environment': 'E3', 'risk': 'R2'})
        self.assertFalse(e1_r1['reviewer_required'])
        self.assertTrue(e2_r3['reviewer_required'])
        self.assertEqual(e2_r3['reviewer_tier'], 'strong')
        self.assertEqual(e2_r3['max_review_rounds'], 3)
        self.assertTrue(e2_r3['owner_publish_approval'])
        self.assertFalse(e3_r2['full_suite_required'])

    def test_free_tier_99_percent_hard_brake(self):
        saved = self.fx.api('/api/orkestra-islem', {
            'action': 'free_limit', 'resource': 'gemini_free_daily', 'label': 'Gemini Ücretsiz Günlük',
            'period': 'daily', 'limit_units': 100, 'used_units': 98
        })
        self.assertEqual(saved['hard_ceiling_99'], 99)
        ok = self.fx.api('/api/orkestra-islem', {'action': 'consume_free_limit', 'resource': 'gemini_free_daily', 'increment': 1})
        self.assertEqual(ok['used_units'], 99)
        self.assertEqual(ok['remaining'], 0)
        err = self.fx.rejected('/api/orkestra-islem', {'action': 'consume_free_limit', 'resource': 'gemini_free_daily', 'increment': 1})
        self.assertIn('%99 tavanına', err)

    def test_independent_structured_reviewer_and_owner_escalation(self):
        # Producer cannot review own work.
        self.assertIn('kendi işini onaylayamaz', self.fx.rejected('/api/orkestra-islem', {
            'action': 'review', 'work': self.work, 'job': self.job, 'version': 1,
            'producer': 'Araştırmacı', 'reviewer': 'Araştırmacı', 'karar': 'ONAY'
        }))
        # ONAY with blockers rejected.
        self.assertIn('ONAY verilemez', self.fx.rejected('/api/orkestra-islem', {
            'action': 'review', 'work': self.work, 'job': self.job, 'version': 1,
            'reviewer': 'Denetçi', 'karar': 'ONAY', 'engeller': ['Kaynak tarihi eksik']
        }))
        # Two DUZELT rounds on E2/R2 trigger concise owner escalation.
        r1 = self.fx.api('/api/orkestra-islem', {
            'action': 'review', 'work': self.work, 'job': self.job, 'version': 1,
            'environment': 'E2', 'risk': 'R2', 'reviewer': 'Denetçi', 'karar': 'DUZELT',
            'engeller': ['Kaynak bağlantısı eksik'], 'cilalar': ['Başlık kısalabilir'],
            'neighbors': {'kullananlar': 'Eşik bölümü', 'sessiz_hata': 'yok'}
        })
        self.assertFalse(r1['escalate_to_owner'])
        r2 = self.fx.api('/api/orkestra-islem', {
            'action': 'review', 'work': self.work, 'job': self.job, 'version': 1,
            'environment': 'E2', 'risk': 'R2', 'reviewer': 'Denetçi', 'karar': 'DUZELT',
            'engeller': ['Kaynak bağlantısı hâlâ eksik']
        })
        self.assertTrue(r2['escalate_to_owner'])
        self.assertLessEqual(len(r2['owner_brief']['lines']), 5)
        self.assertIn('A:', r2['owner_brief']['text'])

    def test_advisor_caps_lines_words_and_per_job_limit(self):
        good_q = 'Karar: Video motoru seçimi\nA: Boyalı kare + 2.5D (0 kredi)\nB: Video API (yüksek maliyet)\nBildiklerim: Eşik 6 yağlı boya karesi hazır.'
        res1 = self.fx.api('/api/orkestra-islem', {
            'action': 'advisor', 'work': self.work, 'job': self.job, 'session_id': 'sess-1',
            'trigger': 'ambiguous_architecture', 'executing_tier': 'standard',
            'question': good_q, 'answer': 'Önerim A. Mevcut boyalı karelerle sıfır kredili 2.5D kurgu ilk pilot için en güvenli yol.'
        })
        self.assertEqual(res1['job_queries_used'], 1)
        # Missing required fields rejected.
        self.assertIn('Bildiklerim:', self.fx.rejected('/api/orkestra-islem', {
            'action': 'advisor', 'work': self.work, 'job': self.job, 'session_id': 'sess-1',
            'trigger': 'repeated_error_3', 'executing_tier': 'standard',
            'question': 'Karar: x\nA: 1\nB: 2', 'answer': 'A seç.'
        }))
        # Over 120 words answer rejected.
        self.assertIn('120 kelime', self.fx.rejected('/api/orkestra-islem', {
            'action': 'advisor', 'work': self.work, 'job': self.job, 'session_id': 'sess-1',
            'trigger': 'repeated_error_3', 'executing_tier': 'standard',
            'question': good_q, 'answer': ' '.join(['kelime'] * 125)
        }))
        # Second query allowed, third per job rejected.
        self.fx.api('/api/orkestra-islem', {
            'action': 'advisor', 'work': self.work, 'job': self.job, 'session_id': 'sess-1',
            'trigger': 'contradictory_findings', 'executing_tier': 'standard',
            'question': good_q, 'answer': 'A seçeneğiyle devam et.'
        })
        self.assertIn('en çok 2', self.fx.rejected('/api/orkestra-islem', {
            'action': 'advisor', 'work': self.work, 'job': self.job, 'session_id': 'sess-1',
            'trigger': 'pre_finish_risky', 'executing_tier': 'standard',
            'question': good_q, 'answer': 'Tekrar.'
        }))

    def test_honest_researcher_and_multi_source_trend_radar_pitches(self):
        # Verified finding requires URL; legal topic auto-adds disclaimer.
        self.assertIn('kaynak URL zorunludur', self.fx.rejected('/api/trend-radar-islem', {
            'action': 'finding', 'work': self.work, 'topic': 'Suno telif', 'verification': 'dogrulandi',
            'source_says': 'Pro planda hak kullanıcıdadır.', 'commentary': 'Önemli.'
        }))
        legal = self.fx.api('/api/trend-radar-islem', {
            'action': 'finding', 'work': self.work, 'topic': 'Suno Pro ticari hak',
            'source_url': 'https://suno.com/terms', 'verification': 'dogrulandi',
            'source_says': 'Suno Pro aboneliğinde üretilen şarkıların ticari kullanımı kullanıcıya aittir.',
            'commentary': 'Ücretsiz denemelerle Pro üretimlerini ayrı tutmalıyız.', 'is_legal': True
        })
        self.assertIn('Bu hukuki tavsiye değildir.', legal['commentary'])
        unverified = self.fx.api('/api/trend-radar-islem', {
            'action': 'finding', 'work': self.work, 'topic': 'Kapalı API bilgisi',
            'verification': 'dogrulanamadi', 'commentary': 'Resmî belgeye erişilemedi.'
        })
        self.assertEqual(unverified['verification'], 'dogrulanamadi')

        # Seed two distinct sources sharing a recurring theme ("akustik", "siluet") and synthesize trend pitch.
        with atolye.database() as db:
            inspiration_atlas.source(db, {
                'work': self.work, 'url': 'https://example.org/music-trends-1', 'kind': 'article',
                'title': 'Akustik siluet klipler yükseliyor',
                'access_state': 'user_excerpt', 'evidence': 'Anadolu akustik vokal ve karanlık siluet görsel anlatıları YouTube Shorts üzerinde yüksek elde tutma sağlıyor.'
            })
            inspiration_atlas.source(db, {
                'work': self.work, 'url': 'https://example.org/music-trends-2', 'kind': 'article',
                'title': 'Bağımsız sanatçılar için siluet anlatı',
                'access_state': 'user_excerpt', 'evidence': 'Yüz göstermeyen siluet karakterler ve akustik piyano düzenlemeleri uzun izlenme süreleri yakalıyor.'
            })
            jobs_before = db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0]

        synth = self.fx.api('/api/trend-radar-islem', {'action': 'synthesize', 'work': self.work})
        self.assertGreaterEqual(synth['created'], 1)
        pitch = synth['items'][0]
        self.assertEqual(pitch['state'], 'pending')
        self.assertGreaterEqual(len(pitch['source_urls']), 2)
        with atolye.database() as db:
            # Never auto-creates jobs before owner approval!
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0], jobs_before)

        # Unconfirmed job creation rejected; confirmed approval creates exactly one open job.
        self.assertIn('açıkça onayla', self.fx.rejected('/api/trend-radar-islem', {
            'action': 'decide', 'work': self.work, 'id': pitch['id'], 'decision': 'approved', 'create_job': True
        }))
        decided = self.fx.api('/api/trend-radar-islem', {
            'action': 'decide', 'work': self.work, 'id': pitch['id'],
            'decision': 'approved', 'create_job': True, 'confirmed': True, 'note': 'İlk küçük deney olarak açalım.'
        })
        self.assertEqual(decided['state'], 'approved')
        self.assertTrue(decided['job'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0], jobs_before + 1)

    def test_hermes_skill_growth_candidate_requires_explicit_approval_and_fts5_recall(self):
        with atolye.database() as db:
            lesson = learning_loop.record(
                db, work=self.work, room='Tasarı', agent='Araştırmacı',
                subject='kaynak-dogrulama-01', kind='human_feedback',
                note='Araştırma raporlarında kaynak cümlesiyle yorum ayrı paragraflarda verilmeli ve tarih yazılmalı.',
                evidence='Teslim incelemesi #1'
            )
        cand = self.fx.api('/api/ogrenme-gelisim', {
            'action': 'extract', 'work': self.work, 'room': 'Tasarı', 'agent': 'Araştırmacı',
            'lesson': lesson['id'], 'skill_id': 'durust-arastirma-kurali',
            'skill_name': 'Dürüst Araştırma Kuralı', 'description': 'Kaynak ve yorumu ayır.',
            'improvement': 'Her iddianın yanına URL ve erişim tarihi ekle; doğrulanamayan boşluğu tahminle doldurma, açıkça doğrulanamadı yaz.'
        })
        self.assertEqual(cand['state'], 'pending')
        listed = self.fx.api(f'/api/ogrenme-kanitlari?work={self.work}&room=Tasar%C4%B1&agent=Ara%C5%9Ft%C4%B1rmac%C4%B1')
        self.assertEqual(len(listed['growth_candidates']), 1)
        # Cannot activate without explicit confirmation.
        self.assertIn('açık onay', self.fx.rejected('/api/ogrenme-gelisim', {
            'action': 'decide', 'work': self.work, 'id': cand['id'], 'decision': 'approved'
        }))
        approved = self.fx.api('/api/ogrenme-gelisim', {
            'action': 'decide', 'work': self.work, 'id': cand['id'], 'decision': 'approved', 'confirmed': True
        })
        self.assertEqual(approved['state'], 'approved')
        self.assertTrue(approved['proposal_id'])

        # Verify SQLite FTS5 hybrid memory retrieval finds the lesson note by prefix/term while preserving scope.
        with atolye.database() as db:
            hits = work_context.memories(db, 'raporlarda paragraf', work=self.work, room='Tasarı', agent='Araştırmacı')
            self.assertTrue(any('kaynak cümlesiyle yorum' in h['note'] for h in hits))
            foreign = work_context.memories(db, 'raporlarda paragraf', work=self.work, room='Müzisyen', agent='Müzisyen')
            self.assertFalse(any('kaynak cümlesiyle yorum' in h['note'] for h in foreign))


if __name__ == '__main__':
    unittest.main()
