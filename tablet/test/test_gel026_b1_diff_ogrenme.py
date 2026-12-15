"""GEL-026-B1 · Düzenleme farkından öğrenme: sahibin düzeltmesi (not + önce → sonra) ya da onay öncesi düzenlemesi
kaydedilir; aynı ajanda birbirine benzeyen 3 düzeltme somut kural + altın örnek olur, Bugün'de tek dokunuşla onaylanır,
onaylanınca ajan becerisi olur ve özetteki "Geri al" kapatır. Kendiliğinden hiçbir şey etkinleşmez (§6.2)."""
import unittest

import test_workflow_operations as fixtures
import agent_skills
import atolye
import company_ops
import learning_loop
import owner_actions


class B1DiffLearningTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.fx.api('/api/eser', {'id': self.work, 'title': 'Eşik', 'kind': 'Video',
                                  'rooms': ['Redaktör', 'social', 'Kurgu']})

    def round(self, before, note, after):
        """Bir oda işi: teslim → sahip düzeltir → yeni teslim (sonra)."""
        with atolye.database() as db:
            job = company_ops.make_job(db, {'work': self.work, 'room': 'Redaktör', 'agent': 'Redaktör',
                                            'title': 'Tanıtım metni', 'brief': 'Kısa tanıtım yaz.'})
            company_ops.delivery_action(db, {'job': job, 'version': 0, 'action': 'deliver', 'note': before},
                                        atolye.asset_root(), auto=True)
            company_ops.delivery_action(db, {'job': job, 'version': 1, 'action': 'revise', 'note': note},
                                        atolye.asset_root())
            company_ops.delivery_action(db, {'job': job, 'version': 1, 'action': 'deliver', 'note': after},
                                        atolye.asset_root(), auto=True)
        return job

    def candidates(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute("SELECT * FROM skill_growth_candidates WHERE lesson_id LIKE 'diff:%'")]

    def three_similar(self):
        self.round('Bu eşsiz ve muhteşem eser, ruhunuza dokunacak büyüleyici bir yolculuk sunuyor, kaçırmayın!',
                   'Abartılı sıfat kullanma, sade yaz.', 'Bu eser bir yolculuk anlatıyor.')
        self.assertEqual(self.candidates(), [])  # tek düzeltme kural olmaz
        self.round('Muhteşem bir şiir, büyüleyici imgelerle dolu eşsiz bir deneyim sizi bekliyor.',
                   'Sıfatları azalt, abartılı övgü kullanma.', 'Şiir, imgelerle ilerliyor.')
        self.assertEqual(self.candidates(), [])
        self.round('Eşsiz ve muhteşem bir ses, büyüleyici bir gece için hazır olun!',
                   'Abartılı sıfat kullanma; sade ve düz yaz.', 'Bir ses, bir gece.')

    def test_three_similar_corrections_make_a_concrete_rule_with_golden_example(self):
        self.three_similar()
        got = self.candidates()
        self.assertEqual(len(got), 1)
        cand = got[0]
        self.assertEqual((cand['room'], cand['agent'], cand['state']), ('Redaktör', 'Redaktör', 'pending'))
        text = cand['proposed_instructions']
        self.assertIn('Kural: ', text)
        self.assertIn('Metni kısa tut', text)               # önce → sonra farkından
        self.assertIn('Şunları kullanma: ', text)            # üç farkta da çıkarılan sözcükler
        self.assertIn('muhteşem', text.lower())
        self.assertIn('Altın örnek', text)
        self.assertIn('Sonra: Bir ses, bir gece.', text)     # en yeni onaylı hâl
        self.assertIn('3 benzer düzeltme', text)
        # Kendiliğinden etkin değil (§6.2): yalnız öneri.
        with atolye.database() as db:
            self.assertFalse(agent_skills.active_room_skills(db, 'Redaktör', 'Redaktör', prefer_work=self.work)
                             and any(s.get('custom') for s in agent_skills.active_room_skills(db, 'Redaktör', 'Redaktör')))

    def test_dissimilar_corrections_do_not_make_a_rule(self):
        self.round('Uzun bir giriş paragrafı.', 'Başlığa eserin adını koy.', 'Eşik: uzun bir giriş paragrafı.')
        self.round('Sakin bir metin.', 'Tarih yanlış, 12 Aralık olacak.', 'Sakin bir metin, 12 Aralık.')
        self.round('Kısa bir not.', 'Etiketlere şiir ve müzik ekle.', 'Kısa bir not. #şiir #müzik')
        self.assertEqual(self.candidates(), [])

    def test_fourth_similar_correction_joins_the_pending_rule(self):
        self.three_similar()
        self.round('Büyüleyici ve muhteşem bir final!', 'Abartılı sıfat kullanma.', 'Bir final.')
        got = self.candidates()
        self.assertEqual(len(got), 1)
        self.assertIn('4 benzer', got[0]['rationale'])
        self.assertIn('Sonra: Bir final.', got[0]['proposed_instructions'])

    def test_one_touch_approval_activates_and_undo_withdraws(self):
        self.three_similar()
        cand = self.candidates()[0]
        today = self.fx.api('/api/bugun')
        self.assertTrue(any(i['kind'] == 'skill_growth' and i['id'] == cand['id'] for i in today['items']))
        result = self.fx.api('/api/telefon-karar', {'kind': 'skill_growth', 'id': cand['id'], 'decision': 'approved'})
        self.assertTrue(result['activated'])
        with atolye.database() as db:
            active = [s for s in agent_skills.active_room_skills(db, 'Redaktör', 'Redaktör') if s.get('custom')]
            self.assertEqual([s['id'] for s in active], [cand['skill_id']])
            self.assertIn('Altın örnek', active[0]['instructions'])
            notice = next(n for n in owner_actions.notices(db) if 'Yeni kural etkin' in n['text'])
        undone = self.fx.api('/api/model-bildirim', {'id': notice['id'], 'action': 'undo'})
        self.assertIn('artık uygulanmıyor', undone['text'])
        with atolye.database() as db:
            self.assertFalse([s for s in agent_skills.active_room_skills(db, 'Redaktör', 'Redaktör') if s.get('custom')])
            self.assertEqual(db.execute('SELECT state FROM skill_growth_candidates WHERE id=?', (cand['id'],)).fetchone()[0],
                             'withdrawn')

    def test_owner_edit_before_approval_is_a_diff_too(self):
        # Sahibin onay öncesi kendi düzenlemesi (not yok): yalnız önce → sonra farkından benzerlik kurulur.
        with atolye.database() as db:
            for before, after in (('Harika ve muhteşem bir akşam, kaçırmayın!', 'Bir akşam.'),
                                  ('Muhteşem bir şarkı, harika bir an, kaçırmayın!', 'Bir şarkı, bir an.'),
                                  ('Harika bir gün, muhteşem bir dize, kaçırmayın!', 'Bir gün, bir dize.')):
                learning_loop.capture(db, work=self.work, room='social', agent='Sosyal Medya Koordinatörü',
                                      source='Paylaşım düzenlemesi', before=before, after=after)
            rule = db.execute("SELECT * FROM edit_rules").fetchone()
        self.assertIsNotNone(rule)
        self.assertIn('Şunları kullanma: ', rule['rule'])
        self.assertIn('kaçırmayın', rule['rule'].lower())

    def test_same_text_or_empty_is_not_recorded(self):
        with atolye.database() as db:
            self.assertIsNone(learning_loop.capture(db, work=self.work, room='social', agent='Sosyal Medya Koordinatörü',
                                                    source='Paylaşım düzenlemesi', before='Aynı.', after='Aynı.'))
            self.assertEqual(db.execute('SELECT COUNT(*) FROM edit_diffs').fetchone()[0], 0)


if __name__ == '__main__':
    unittest.main()
