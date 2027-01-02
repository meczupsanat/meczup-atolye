"""Cihazda görüldü (5 Aralık 2026, 0.86-test.1): "antropoloji üzerine kısa bir yazı yaz" işi Tasarı odasında
durdu ama hiçbir yerde görünmedi — üst çubuk "1 iş çalışıyor", Meczup "Açık" dedi, telefona bir şey gelmedi.
Neden: Proje Yürütücüsü otomatik Pro'ya çıkıyordu (M2c-b'de kalktı), cihazda yalnız ücretsiz anahtar var.

* Duran iş sohbete tek satır düşer; Bugün'de "İşlem gerekiyor" altında nedeniyle görünür; üst çubuk "1 iş durdu".
* İsteğin işlenmediği kesin geçici nedende (kota/hız sınırı) 10 dakika sonra kendiliğinden yeniden denenir.
* Zaman aşımı/ağda (istek işlenmiş olabilir) kendiliğinden denenmez; sahip "Yeniden dene" der.
* Pro elle seçildi ama ücretli anahtar yoksa çağrılmaz; ücretsiz modelle yürür ve söylenir.
* Yeni eserin adı talimatın kendisi olmaz.
"""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import atelier_hierarchy
import atolye
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import desk_overview
import meczup_intent
import meczup_routing
import personal_runtime
import stopped_runs
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

GOAL = 'antropoloji üzerine kısa bir yazı yaz'
QUOTA = 'Gemini HTTP 429. Ücretsiz kota ya da hız sınırı doldu.'
TIMEOUT = 'Gemini 90 saniye içinde cevap vermedi.'


class StoppedWorkIsVisible(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.error = QUOTA
        self.failing = True

    def model(self, *args):
        if self.failing:
            raise RuntimeError(self.error)
        return 'Antropoloji üzerine kısa yazı: insanın anlam arayışı…'

    def launch(self):
        launched = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                                  {'goal': GOAL, 'route': 'meczup', 'work': self.fx.work},
                                                  api_key='k', default_gemini_model='gemini-3.8-flash')
        for _ in range(6):
            out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w', model_call=self.model)
            if out.get('kind') in ('blocked', 'idle', 'awaiting_owner_approval'):
                break
        return launched['run']

    def sweep(self, now=None):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            return stopped_runs.cycle(db, now)

    def chat(self):
        return [t['answer'] for t in self.fx.api('/api/meczup-sohbet')['turns'] if t['mode'] == 'bildirim']

    def test_quota_stop_is_told_shown_and_retried_by_itself(self):
        run = self.launch()
        self.assertEqual(self.sweep(), [('waiting', run)])
        self.assertEqual(self.chat(), [])  # M26: kendiliğinden yeniden deneme sessizdir (ara haber yok)
        with atolye.database() as db:
            items = atolye.today_queue(db, '', True)['items']
            status = desk_overview.live_status(db)
            line = meczup_intent.progress(db, run)['text']
        row = next(i for i in items if i['kind'] == 'hierarchy')
        self.assertEqual((row['lane'], row['status']), ('blocked', 'Durdu'))
        self.assertIn('kota', row['detail'])
        self.assertEqual(status['stopped'], 1)
        self.assertNotIn('iş çalışıyor', desk_overview.live_label(status))
        self.assertIn('1 iş durdu', desk_overview.live_label(status))
        # L4 (Ö15): kota satırı teknik kod taşımaz, tek tutum.
        self.assertEqual(line, meczup_intent.QUOTA_LINE)
        # Vakti gelmeden denenmez; vakti gelince iş sürer ve biter.
        self.assertEqual(self.sweep(), [])
        later = datetime.now(timezone.utc) + timedelta(minutes=11)
        self.assertEqual(self.sweep(later), [('retried', run)])
        self.failing = False
        for _ in range(6):
            out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w', model_call=self.model)
            if out.get('kind') in ('awaiting_owner_approval', 'idle'):
                break
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM hierarchy_chains WHERE run=?', (run,)).fetchone()[0],
                             'awaiting_owner_approval')

    def test_kota_ikinci_denemede_de_kapaliysa_oda_elindekini_getirir(self):
        import oda_verisi  # B10
        with atolye.database() as db:
            import work_reporting
            work_reporting.payment_action(db, {'action': 'create', 'work': self.fx.work, 'kind': 'Tahsilat', 'currency': 'TRY',
                                               'amount': '500', 'due': '2099-01-01', 'title': 'Reklam', 'counterparty': 'Kuzey'})
        run = self.launch()
        self.sweep()
        self.assertEqual(oda_verisi.ara_haber(atolye.database, atolye.asset_root()), 0)  # 10 dakikalık bekleyiş haber değil
        later = datetime.now(timezone.utc) + timedelta(minutes=11)
        self.assertEqual(self.sweep(later), [('retried', run)])
        for _ in range(4):
            personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w', model_call=self.model)
        self.sweep(later)
        self.assertEqual(oda_verisi.ara_haber(atolye.database, atolye.asset_root()), 1)
        self.assertEqual(oda_verisi.ara_haber(atolye.database, atolye.asset_root()), 0)  # bir kez
        told = [n for n in self.chat() if GOAL in n]
        self.assertEqual(len(told), 1)
        self.assertIn(meczup_intent.QUOTA_LINE, told[0])
        ikinci = self.launch()  # ADR-077: aynı iş ikinci kez verildi; aynı haber yeniden gelmez
        for _ in range(6):
            personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w', model_call=self.model)
        self.sweep(later)
        with atolye.database() as db:
            db.execute('UPDATE stopped_runs SET tries=2 WHERE run=?', (ikinci,))
            self.assertEqual(db.execute('SELECT state FROM stopped_runs WHERE run=?', (ikinci,)).fetchone()[0], 'waiting')
        self.assertEqual(oda_verisi.ara_haber(atolye.database, atolye.asset_root()), 0)

    def test_timeout_with_paid_key_is_not_retried_by_itself_owner_retries(self):
        # Ücretli anahtar varken zaman aşımında istek işlenmiş olabilir (çift ücret): karar sahibin.
        # Ücretsiz katmanda M26 ile kendiliğinden denenir (test_m26_is_sonuc).
        paid = patch.object(stopped_runs.owner_actions, '_paid_key', return_value=True)
        paid.start()
        self.addCleanup(paid.stop)
        self.error = TIMEOUT
        run = self.launch()
        self.assertEqual(self.sweep(), [('gave_up', run)])
        self.assertTrue(any('işini bitiremedim: Gemini 90 saniye içinde cevap vermedi.' in n for n in self.chat()))
        self.assertEqual(self.sweep(), [])  # bir kez söylenir
        self.failing = False
        out = self.fx.api('/api/hiyerarsi-islem', {'action': 'stopped_retry', 'run': run})
        self.assertTrue(out['ok'])
        for _ in range(6):
            out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w', model_call=self.model)
            if out.get('kind') in ('awaiting_owner_approval', 'idle'):
                break
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM hierarchy_chains WHERE run=?', (run,)).fetchone()[0],
                             'awaiting_owner_approval')


class ProWithoutPaidKey(unittest.TestCase):
    def test_manual_pro_without_paid_key_runs_free_and_says_so(self):
        with patch.object(atolye, 'API_KEY', 'free'), patch.object(atolye, 'API_KEY_PAID', ''):
            pick = atolye.choose_zero_token_stage_model('Tasarı', 'Proje Yürütücüsü', GOAL, explicit_model='pro')
            self.assertEqual(pick['tier'], 'standard')
            self.assertFalse(atolye.model_catalog.paid_only(pick['model']))
            self.assertIn('ücretli anahtar yok', pick['reason'])
            auto = atolye.choose_zero_token_stage_model('Tasarı', 'Proje Yürütücüsü', GOAL, route='meczup',
                                                        budget_level='ok')
            self.assertFalse(atolye.model_catalog.paid_only(auto['model']))
        with patch.object(atolye, 'API_KEY_PAID', 'paid'):
            self.assertEqual(atolye.choose_zero_token_stage_model('Tasarı', 'x', GOAL, explicit_model='pro')['tier'],
                             'strong')


class NewWorkTitle(unittest.TestCase):
    def test_title_is_not_the_instruction(self):
        self.assertEqual(meczup_routing.new_work_title(GOAL), 'Antropoloji üzerine kısa bir yazı')
        self.assertEqual(meczup_routing.new_work_title('ilkbahar için bir şarkı bestele lütfen'), 'İlkbahar için bir şarkı')
        self.assertEqual(meczup_routing.new_work_title('yaz tatili üzerine deneme'), 'Yaz tatili üzerine deneme')


if __name__ == '__main__':
    unittest.main()
