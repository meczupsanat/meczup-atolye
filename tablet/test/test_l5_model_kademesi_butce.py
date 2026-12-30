"""L5 · model kademesi ve bütçe (K14, Ö16, Ö45, Ö46, Ö47; soru 7; kota saati).

Sahip, 16 Aralık 01:51: ücretsiz anahtar + ücretli anahtar. Odalar ücretsiz; kota bitince ücretliye geçer, aylık
bütçenin en çok %80'ini harcar, %20 Meczup'a kalır. Meczup'un iş anları Pro'da; serbest sohbet ücretsiz, kota bitince
Meczup'un payından ücretliye geçer. Bütçe bitince Meczup sormadan harcamaz; aşımı sorar.
"""
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import autonomy_policy
import butce_asimi
import desk_overview
import gece_ogrenme
import kota_saati
import meczup_ihtiyac
import model_usage
import workspace_tools as studio

HYD = model_usage.HYDROGEN
PRO = 'gemini-3.1-pro-preview'
LITE = 'gemini-3.1-flash-lite'
LIVE = {PRO, 'gemini-4-neon', 'gemini-3.8-flash', LITE, HYD}


class Dec2026(model_usage.datetime):
    @classmethod
    def now(cls, tz=None):
        return model_usage.datetime(2026, 12, 16, tzinfo=model_usage.timezone.utc)


def answer(text='Tamam'):
    return {'usageMetadata': {'promptTokenCount': 1000, 'candidatesTokenCount': 200, 'thoughtsTokenCount': 0},
            'candidates': [{'content': {'parts': [{'text': text}]}}]}


QUOTA = atolye.GeminiHTTPError(429, 'Gemini HTTP 429. kota')


class L5Base(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='free-key',
                                         API_KEY_PAID='paid-key', GEMINI_CATALOG=set(LIVE), FREE_KEY_BILLED=False))
        self.enterContext(patch.object(model_usage, 'datetime', Dec2026))
        atolye.initialize()
        self.flash = atolye.hydrogen_fallback_model()

    def spend(self, micros):
        with atolye.database() as db:
            model_usage.record(db, studio.identifier(), '', 's', 'önceki', PRO, 'Tamamlandı', micros)

    def rows(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT model,state,micros,note,purpose FROM model_usage ORDER BY rowid')]


class RoutingTest(L5Base):
    def test_room_goes_paid_until_eighty_percent_then_waits_on_free_quota(self):
        with patch.object(atolye, 'gemini_request', side_effect=[QUOTA, QUOTA, answer('Ücretli')]) as req, \
                atolye.paid_scope('room'):
            self.assertEqual(atolye.ask_gemini(HYD, 'oda istemi'), 'Ücretli')
        self.assertEqual(req.call_args_list[-1].args[3], 'paid-key')
        self.spend(7_999_000)  # bütçenin ~%80'i harcandı: oda artık ücretliye geçmez, kalan pay Meczup'un
        with patch.object(atolye, 'gemini_request', side_effect=[QUOTA, QUOTA]) as req, atolye.paid_scope('room'):
            with self.assertRaises(atolye.GeminiHTTPError):
                atolye.ask_gemini(HYD, 'oda istemi')
        self.assertEqual({c.args[3] for c in req.call_args_list}, {'free-key'})
        # Meczup'un sohbeti aynı durumda kendi payından ücretliye geçer.
        with patch.object(atolye, 'gemini_request', side_effect=[QUOTA, QUOTA, answer('Meczup')]) as req, \
                atolye.paid_scope('meczup'):
            self.assertEqual(atolye.ask_gemini(HYD, 'sohbet'), 'Meczup')
        self.assertEqual(req.call_args_list[-1].args[3], 'paid-key')

    def test_lite_work_falls_back_to_paid_lite_only_in_scope(self):
        with patch.object(atolye, 'gemini_request', side_effect=[QUOTA]) as req:
            with self.assertRaises(atolye.GeminiHTTPError):  # tarama ücretsiz kotada kalır
                atolye.ask_gemini(LITE, 'tarama')
        self.assertEqual(len(req.call_args_list), 1)
        self.assertEqual(atolye.paid_fallback_model(LITE), LITE)
        with patch.object(atolye, 'gemini_request', side_effect=[QUOTA, answer()]) as req, atolye.paid_scope('room'):
            atolye.ask_gemini(LITE, 'öğrenilmiş mekanik iş')
        self.assertEqual([(c.args[0], c.args[3]) for c in req.call_args_list],
                         [(LITE, 'free-key'), (LITE, 'paid-key')])

    def test_free_key_call_is_zero_and_paid_call_has_no_token_count(self):
        with patch.object(atolye, 'gemini_request', side_effect=[answer()]) as req:
            atolye.ask_gemini(self.flash, 'ücretsiz anahtarla Flash')  # Ö46: ücretli tarifeyle yazılmaz
        self.assertEqual(req.call_args_list[0].args[3], 'free-key')
        self.assertEqual(self.rows()[-1]['micros'], 0)
        with patch.object(atolye, 'gemini_request', side_effect=[answer()]) as req:
            atolye.ask_gemini(PRO, 'Meczup iş anı')  # Ö16: ayrı countTokens çağrısı yok
        self.assertEqual([c.args[1] for c in req.call_args_list], ['generateContent'])
        self.assertEqual(req.call_args_list[0].args[3], 'paid-key')
        self.assertEqual(self.rows()[-1]['micros'], model_usage.estimate(PRO, 1000, 200))

    def test_billed_free_key_is_charged(self):
        with patch.object(atolye, 'FREE_KEY_BILLED', True), \
                patch.object(atolye, 'gemini_request', side_effect=[answer()]):
            atolye.ask_gemini(self.flash, 'faturalı projede')
        self.assertEqual(self.rows()[-1]['micros'], model_usage.estimate(self.flash, 1000, 200))

    def test_quota_rejection_is_not_completed(self):
        with patch.object(atolye, 'gemini_request', side_effect=[QUOTA]):
            with self.assertRaises(atolye.GeminiHTTPError):
                atolye.ask_gemini(PRO, 'Pro')
        row = self.rows()[-1]
        self.assertEqual((row['state'], row['micros']), ('İşlenmedi', 0))
        with atolye.database() as db:
            self.assertEqual(autonomy_policy.budget_status(db)['spent_micros'], 0)

    def test_planner_chain_does_not_try_flash_twice(self):
        chain = atolye.meczup_work_models()
        self.assertEqual(chain[-1], HYD)
        self.assertNotIn(self.flash, chain)

    def test_free_calls_are_not_stopped_by_paid_budget(self):
        self.spend(10_000_000)
        with patch.object(atolye, 'gemini_request', side_effect=[answer('Ücretsiz')]):
            self.assertEqual(atolye.ask_gemini(HYD, 'oda'), 'Ücretsiz')


class OverageTest(L5Base):
    def test_budget_full_meczup_asks_and_owner_answers_naturally(self):
        self.spend(10_000_000)
        with patch.object(atolye, 'gemini_request', side_effect=[]) as req:
            with self.assertRaises(model_usage.BudgetExceeded):
                atolye.ask_gemini(PRO, 'Meczup planı')
        self.assertEqual(req.call_args_list, [])  # sormadan harcamaz
        with atolye.database() as db:
            items = [i for i in meczup_ihtiyac.items(db) if i['need_kind'] == 'budget_overage']
        self.assertEqual(len(items), 1)
        self.assertIn('5 $ daha açayım mı', items[0]['title'])
        self.assertEqual(items[0]['apply_label'], '5 $ aç')
        # İkinci takılma aynı soruyu yeniden açmaz.
        with patch.object(atolye, 'gemini_request', side_effect=[]):
            with self.assertRaises(model_usage.BudgetExceeded):
                atolye.ask_gemini(PRO, 'son okuma')
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM run_needs WHERE kind='budget_overage'").fetchone()[0], 1)
        reply = atolye.need_reply('olur, 3 dolar aç', 'meczup')
        self.assertIn('3 $ açtım', reply)
        with atolye.database() as db:
            self.assertEqual(autonomy_policy.budget_status(db)['cap_usd'], 13.0)
        with patch.object(atolye, 'gemini_request', side_effect=[answer('Plan')]):
            self.assertEqual(atolye.ask_gemini(PRO, 'Meczup planı'), 'Plan')

    def test_today_button_grants_suggestion_and_no_means_no_this_month(self):
        self.spend(10_000_000)
        with atolye.database() as db:
            butce_asimi.ask(db)
            need = db.execute("SELECT id FROM run_needs WHERE kind='budget_overage'").fetchone()[0]
        self.assertIn('5 $', atolye.need_decide(need, 'add'))
        with atolye.database() as db:
            self.assertEqual(autonomy_policy.budget_status(db)['cap_usd'], 15.0)
        self.spend(5_000_000)
        with atolye.database() as db:
            butce_asimi.ask(db)  # yeniden dolunca yeniden sorar; "hayır" denirse bu ay sormaz
            need = db.execute("SELECT id FROM run_needs WHERE kind='budget_overage' AND state='waiting'").fetchone()[0]
        self.assertIn('ücretli adım yok', atolye.need_decide(need, 'decline'))
        with atolye.database() as db:
            self.assertIsNone(butce_asimi.ask(db))

    def test_work_cap_removed_and_warn_message_true(self):
        with atolye.database() as db:
            db.execute('UPDATE autonomy_settings SET layer2_work_cap_micros=200000 WHERE id=1')
            work = studio.project(db, {'title': 'Deneme', 'kind': 'Video', 'rooms': ['Kurgu']})
        with patch.object(atolye, 'gemini_request', side_effect=[answer()]):
            atolye.ask_gemini(PRO, 'x' * 300_000, work=work)  # 2 $ / 0,20 $ eser başı tavan yok
        self.spend(8_000_000)
        with atolye.database() as db:
            status = autonomy_policy.budget_status(db)
        self.assertEqual(status['level'], 'warn')
        self.assertNotIn('Pro izni', status['message'])


class BillingProbeTest(L5Base):
    def test_probe_marks_billed_project_and_today_says_it(self):
        with patch.object(atolye, 'gemini_request', side_effect=[QUOTA]):
            self.assertEqual(atolye.free_key_billing_probe('free-key'), 'free')
        self.assertFalse(atolye.FREE_KEY_BILLED)
        with patch.object(atolye, 'gemini_request', side_effect=[answer('.')]):
            self.assertEqual(atolye.free_key_billing_probe('free-key'), 'billed')
        self.assertTrue(atolye.FREE_KEY_BILLED)
        with atolye.database() as db:
            lines = ' '.join(desk_overview.daily_brief(db).get('lines') or [])
            atolye.FREE_KEY_BILLED = False
            atolye._restore_free_key_billing(db)
        self.assertIn('faturalama açık', lines)
        self.assertTrue(atolye.FREE_KEY_BILLED)


class QuotaHourTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')

    def at(self, text):
        return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)

    def test_reset_is_pacific_midnight_with_dst(self):
        self.assertEqual(kota_saati.next_reset(self.at('2026-12-16T05:00')), self.at('2026-12-16T08:00'))  # TR 11:00
        self.assertEqual(kota_saati.next_reset(self.at('2026-07-01T05:00')), self.at('2026-07-01T07:00'))  # TR 10:00
        self.assertEqual(kota_saati.quota_day(self.at('2026-12-16T07:59')), '2026-12-15')
        self.assertEqual(kota_saati.quota_day(self.at('2026-12-16T08:00')), '2026-12-16')
        self.assertEqual(kota_saati.next_reset(self.at('2026-03-08T09:30')), self.at('2026-03-09T07:00'))
        self.assertEqual(kota_saati.next_reset(self.at('2026-11-01T08:30')), self.at('2026-11-02T08:00'))

    def test_window_starts_at_night_and_moves_away_from_owner_use(self):
        now = self.at('2026-12-16T09:00')
        self.assertEqual(kota_saati.window(self.db, now)['local'], '04:00–06:00')
        self.assertFalse(kota_saati.window(self.db, now)['measured'])
        for day in range(1, 8):  # sahip bir hafta boyunca 04–06 arası konuşuyor
            for hour in (1, 2):  # UTC 01–02 = TR 04–05
                kota_saati.note(self.db, self.at(f'2026-12-{day:02d}T{hour:02d}:30'))
        w = kota_saati.window(self.db, now)
        self.assertTrue(w['measured'])
        self.assertNotEqual(w['local'], '04:00–06:00')
        self.assertEqual(w['local'], '02:00–04:00')  # sahibin saatlerinden önceki gece saatleri
        self.assertTrue(kota_saati.in_window(self.db, self.at('2026-12-16T23:30')))
        self.assertFalse(kota_saati.in_window(self.db, self.at('2026-12-17T01:30')))

    def test_night_learning_follows_window_hours(self):
        db = sqlite3.connect(':memory:')
        db.execute('CREATE TABLE night_learning_runs(night TEXT PRIMARY KEY, started TEXT, summary TEXT)')
        now = self.at('2026-12-16T09:00')
        self.assertTrue(gece_ogrenme.due(db, now, 9, hours=(8, 10)))
        self.assertFalse(gece_ogrenme.due(db, now, 3, hours=(8, 10)))
        self.assertTrue(gece_ogrenme.due(db, now, 0, hours=(23, 1)))
        self.assertTrue(gece_ogrenme.due(db, now, 3))  # pencere verilmezse 01–06


if __name__ == '__main__':
    unittest.main()
