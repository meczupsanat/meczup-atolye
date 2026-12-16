"""L4: model yokken sahte teslim yok (K1), plan okunamayınca doğru cümle (Ö14), kota satırı (Ö15),
okunamayan model cevabıyla şablon "uzman yorumu" kartı açılmaz (Ö22)."""
import json
import unittest

import atelier_hierarchy
import character_engine
import meczup_planner
import stopped_runs

ROUTE = {'agent': 'Gündem Editörü', 'domain': 'sanat', 'room': 'analysis'}


class ModelsizTest(unittest.TestCase):
    def test_no_template_op_is_emitted_in_production(self):
        self.assertFalse(atelier_hierarchy.TEST_STAND_IN)
        self.assertTrue(stopped_runs.model_waiting(atelier_hierarchy.NO_MODEL))
        self.assertTrue(stopped_runs.model_waiting(atelier_hierarchy.NO_BUDGET))
        self.assertFalse(stopped_runs.model_waiting('Gemini HTTP 429'))

    def test_planner_never_offers_local_tier(self):
        prompt = json.dumps(meczup_planner.prompt({'odalar': {}}), ensure_ascii=False) \
            if not isinstance(meczup_planner.prompt({'odalar': {}}), str) else meczup_planner.prompt({'odalar': {}})
        self.assertNotIn("'yerel'", prompt)

    def test_unreadable_plan_is_not_called_unreachable(self):
        with self.assertRaises(meczup_planner.PlanUnavailable) as raised:
            meczup_planner.plan({'odalar': {}}, ['m1', 'm2'], lambda model, text: 'düz metin, JSON değil')
        self.assertTrue(raised.exception.note.startswith(meczup_planner.UNREADABLE))
        line = meczup_planner.waiting_line(raised.exception.note)
        self.assertNotIn('modele ulaşınca', line)

    def test_unreadable_model_pitch_is_not_a_card(self):
        broken = character_engine._compose_research_pitch('Sergi açıldı', '', 'https://ornek.org/a', ROUTE,
                                                          model_call=lambda p: 'anlamsız cevap')
        self.assertFalse(broken['from_model'])
        good = character_engine._compose_research_pitch('Sergi açıldı', '', 'https://ornek.org/a', ROUTE,
                                                        model_call=lambda p: json.dumps({
                                                            'title': 'Sergi notu', 'commentary': 'Müze yeni salonu.',
                                                            'option_a': 'Kısa deneme', 'option_b': 'Beklet'}))
        self.assertTrue(good['from_model'])
        self.assertEqual(good['commentary'], 'Müze yeni salonu.')


if __name__ == '__main__':
    unittest.main()
