"""L20 · Ö27 (rutinler listesi) ve Ö57 (tek bütçe: aylık)."""
import unittest

import atolye
import autonomy_policy
import model_usage
import test_workflow_operations as fixtures


class RoutineListTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest("test_concurrent_retries_claim_only_one_execution"); self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def test_lists_what_runs_by_itself(self):
        data = self.fx.api('/api/rutinler')
        names = [row['name'] for row in data['routines']]
        self.assertEqual(names[:4], ['Gündem ve kaynak taraması', 'Piyasa özeti', 'Gece yedeği', 'Öğrenme ve hafıza bakımı'])
        self.assertRegex(data['routines'][0]['when'], r'^\d+ dakikada bir$')
        self.assertNotIn('OS', data['service'])

    def test_daily_summary_is_listed_only_when_on(self):
        self.assertNotIn('Günlük özet', [r['name'] for r in self.fx.api('/api/rutinler')['routines']])
        with atolye.database() as db:
            db.execute('UPDATE studio_settings SET enabled=1, daily=1 WHERE id=1')
        self.assertIn('Günlük özet', [r['name'] for r in self.fx.api('/api/rutinler')['routines']])


class SingleBudgetTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest("test_concurrent_retries_claim_only_one_execution"); self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def spend(self, micros, work=''):
        with atolye.database() as db:
            model_usage.record(db, atolye.studio.identifier(), work, '', 'Deneme', 'gemini-x', 'Tamamlandı', micros)

    def test_without_work_limit_the_month_decides(self):
        with atolye.database() as db:
            cap = autonomy_policy.budget_status(db)['cap_micros']
            self.assertGreater(cap, 0)
            self.assertEqual(model_usage.allowance(db, self.fx.work), cap)
        self.spend(cap - 1000)
        with atolye.database() as db:
            self.assertEqual(model_usage.allowance(db, self.fx.work), 1000)
        self.spend(5000)
        with atolye.database() as db:
            self.assertEqual(model_usage.allowance(db, self.fx.work), 0)

    def test_old_work_limit_still_counts_until_removed(self):
        self.fx.api('/api/model-butce', {'work': self.fx.work, 'micros': 2000})
        self.spend(500, self.fx.work)
        with atolye.database() as db:
            self.assertEqual(model_usage.allowance(db, self.fx.work), 1500)
        self.fx.api('/api/model-butce', {'work': self.fx.work, 'remove': True})
        with atolye.database() as db:
            self.assertGreater(model_usage.allowance(db, self.fx.work), 1500)


if __name__ == '__main__':
    unittest.main()
