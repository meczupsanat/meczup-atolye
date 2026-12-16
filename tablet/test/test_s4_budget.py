"""S4: $10 default cap, 80% warning, one-time overage limited to the current month."""
import sqlite3
import unittest

import autonomy_policy
import model_usage
import workspace_tools as studio


class S4BudgetTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        model_usage.initialize(self.db)
        autonomy_policy.initialize(self.db)
        self.month = studio.stamp()[:7]

    def spend(self, micros, month=None):
        model_usage.record(self.db, studio.identifier(), 'w', 's', 'p', 'gemini-3.8-flash', 'Tamamlandı', micros)
        if month:
            self.db.execute('UPDATE model_usage SET created=? WHERE micros=?', (month + '-15T10:00:00+00:00', micros))

    def test_default_cap_is_ten_dollars_and_levels(self):
        self.assertEqual(autonomy_policy.get_policy(self.db)['monthly_cap_usd'], 10.0)
        self.assertEqual(autonomy_policy.budget_status(self.db)['level'], 'ok')
        self.spend(8_000_000)
        status = autonomy_policy.budget_status(self.db)
        self.assertEqual(status['level'], 'warn')
        self.assertIn('odalar bu ay yalnız ücretsiz kotayla', status['message'])  # L5: %80 mesajı doğruyu söyler
        self.spend(2_000_000)
        self.assertEqual(autonomy_policy.budget_status(self.db)['level'], 'over')

    def test_overage_applies_to_current_month_only(self):
        self.spend(10_000_000)
        status = autonomy_policy.grant_overage(self.db, 2)
        self.assertEqual(status['cap_usd'], 12.0)
        self.assertEqual(status['level'], 'warn')
        next_month = '2099-01'
        self.assertEqual(autonomy_policy.effective_monthly_cap(self.db, month=next_month), 10_000_000)
        log = self.db.execute("SELECT decision FROM autonomy_audit_log WHERE action_kind='budget_overage'").fetchone()
        self.assertEqual(log['decision'], 'owner_approved')

    def test_overage_rejects_bad_amounts(self):
        for bad in (0, -1, 'abc', 500):
            with self.assertRaises(ValueError):
                autonomy_policy.grant_overage(self.db, bad)

    def test_existing_lower_cap_is_not_raised_silently(self):
        self.db.execute('UPDATE autonomy_settings SET layer2_monthly_cap_micros=5000000 WHERE id=1')
        autonomy_policy.initialize(self.db)
        self.assertEqual(autonomy_policy.get_policy(self.db)['monthly_cap_usd'], 5.0)


if __name__ == '__main__':
    unittest.main()
