"""Yol haritası 25: radar bulguları tek çağrıda toplu okunur, bir radar turu model çağrısında tavanı aşmaz,
defter Gemini önbelleğinden okunan payı gösterir."""
import json
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import character_engine
import model_usage
import test_workflow_operations as fixtures


def feed(n):
    items = ''.join(
        f'<item><guid>h{i}</guid><title>Müzikli şiir çağrısı {i}</title><link>https://example.org/h{i}</link>'
        f'<description>Akustik beste ve kısa film çağrısı {i}.</description></item>' for i in range(n))
    return f'<rss><channel>{items}</channel></rss>'.encode()


class ModelSpendTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)

    def events(self, n):
        return [{'title': f'Müzikli şiir çağrısı {i}', 'body': f'Akustik beste {i}.'} for i in range(n)]

    def test_batch_reads_all_findings_in_one_call(self):
        prompts = []

        def model(prompt):
            prompts.append(prompt)
            return json.dumps({'items': [
                {'no': 1, 'alaka': 9, 'keep': True, 'rooms': ['Müzisyen'], 'note': 'Çağrı.'},
                {'no': 2, 'alaka': 2, 'keep': True, 'rooms': ['Kurgu'], 'note': 'Uzak.'},
                {'no': 4, 'alaka': 7, 'keep': True, 'rooms': ['yok-oda'], 'note': 'İlgili.'}]})
        with atolye.database() as db:
            verdicts = character_engine._meczup_filter_radar_batch(db, self.events(4), free_model_call=model)
        self.assertEqual(len(prompts), 1)
        self.assertIn('4. Başlık', prompts[0])
        self.assertTrue(prompts[0].startswith("Sen Meczup Atölye'nin baş koordinatörüsün"))
        self.assertEqual([v['keep'] for v in verdicts], [True, False, True, True])
        self.assertEqual(verdicts[0]['rooms'], ['Müzisyen'])
        self.assertEqual(verdicts[0]['score'], 9)
        self.assertIsNone(verdicts[2]['score'])  # model atladı: yerel kural
        self.assertTrue(verdicts[3]['rooms'])  # geçersiz oda adı yerine yerel yönlendirme kalır

    def test_noise_never_reaches_the_model_and_broken_answer_falls_back(self):
        prompts = []
        events = [{'title': 'Süper lig maç skoru', 'body': ''}, *self.events(1)]
        with atolye.database() as db:
            verdicts = character_engine._meczup_filter_radar_batch(
                db, events, free_model_call=lambda p: prompts.append(p) or 'cevap yok')
        self.assertFalse(verdicts[0]['keep'])
        self.assertTrue(verdicts[1]['keep'])
        self.assertNotIn('maç skoru', prompts[0])

    def test_radar_routes_highest_scores_and_counts_calls(self):
        calls = []

        def model(prompt):
            calls.append(prompt)
            if 'Bulgular:' in prompt:  # puan başlıktaki sayıya göre: çağrı 0 → 3 … çağrı 5 → 8
                found = re.findall(r'^(\d+)\. Başlık: Müzikli şiir çağrısı (\d+)', prompt, re.M)
                return json.dumps({'items': [{'no': int(n), 'alaka': int(k) + 3, 'keep': True, 'rooms': ['Müzisyen']}
                                             for n, k in found]})
            return '{}'
        res = character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=lambda _u: feed(6),
                                                  free_model_call=model, now=self.now, root=atolye.asset_root())
        self.assertEqual(sum('Bulgular:' in c for c in calls), 1)
        self.assertEqual(res['routed'], 2)
        self.assertEqual(res['filtered'], 3)  # puan 3, 4, 5
        with atolye.database() as db:
            routed = [r['headline'] for r in db.execute(
                "SELECT headline FROM character_radar_log WHERE meczup_verdict='routed'")]
        self.assertTrue(routed)
        self.assertEqual(sorted(h[-1] for h in routed), ['4', '5'])
        self.assertEqual(res['model_calls'], len(calls))

    def test_cycle_stops_calling_the_model_at_the_cap(self):
        calls = []
        with patch.object(character_engine, 'RADAR_CYCLE_MODEL_CAP', 1), \
                patch.object(character_engine, 'AGENDA_CYCLE_MODEL_CAP', 1):
            res = character_engine.tasari_radar_cycle(
                atolye.database, force=True, fetcher=lambda _u: feed(3), now=self.now, root=atolye.asset_root(),
                free_model_call=lambda p: calls.append(p) or json.dumps(
                    {'items': [{'no': n, 'alaka': 9, 'keep': True, 'rooms': ['Müzisyen']} for n in range(1, 4)]}),
                model_call_by_tier=lambda tier, p: calls.append(p) or '{}')
        # L21: radarın 1 çağrısı; tavan dolunca odanın derinleştirmesi gitmez, bulgu sırasını bekler ve gündem
        # döngüsü onu yeniden süzmez (eskiden ikinci çağrı oradan geliyordu).
        self.assertEqual(len(calls), 1)
        self.assertEqual(res['model_calls'], 1)
        self.assertTrue(res['model_capped'])
        self.assertEqual(res['routed'], 2)

    def test_agenda_cycle_has_its_own_cap_and_unread_sources_wait_for_next_turn(self):
        import studio_automation
        calls = []
        model = lambda p: calls.append(p) or '{}'
        with atolye.database() as db:
            studio_automation.ingest(db, {'id': 'radar:Tasarı', 'kind': 'Tasarı Aktif Radarı'},
                                     studio_automation.parse_feed(feed(10)), work='', room='Tasarı',
                                     now=self.now.isoformat())
        with patch.object(character_engine, 'AGENDA_CYCLE_MODEL_CAP', 4):
            res = character_engine.agenda_research_cycle(atolye.database, free_model_call=model, now=self.now,
                                                         root=atolye.asset_root())
        self.assertEqual(len(calls), 4)
        self.assertEqual(res['model_calls'], 4)
        self.assertTrue(res['model_capped'])
        with atolye.database() as db:
            reviewed = db.execute('SELECT COUNT(*) FROM source_event_reads WHERE reviewed=1').fetchone()[0]
        self.assertLess(reviewed, 10)  # tavana takılan kaynak okunmuş sayılmaz, sonraki turda okunur

    def test_ledger_note_shows_cached_input(self):
        self.assertEqual(model_usage.usage_note(False, 1200), 'Girişin 1200 tokenı önbellekten okundu.')
        self.assertEqual(model_usage.usage_note(True, 0), 'Ücretsiz katman (0 $).')
        self.assertEqual(model_usage.usage_note(False, None), '')


if __name__ == '__main__':
    unittest.main()
