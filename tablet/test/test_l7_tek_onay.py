"""L7 (K3, K9'un onay kısmı): tek iş, tek onay, tek sayı.

Meczup zincirinin aşaması ekip işi açar; zincir son onayı beklerken bu ekip işi Bugün'de, telefonda ve
sayaçta ayrı bir onay olarak görünmez (zincirin onayı onu da kapatır). Üst çubuk, Bugün, telefon özeti ve
telefonun sekme başlığı aynı sunucu sayısını verir.
"""
import json
import unittest
from unittest.mock import patch

import atelier_hierarchy
import atolye
import personal_runtime
import workspace_tools as studio
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · zincir sahte modelle yürür
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

TEXT = 'Göç üzerine deneme: insanın yer değiştirirken taşıdığı eşyalar ve bıraktığı sesler üzerine bir paragraf.'


class SingleApprovalTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def chain(self):
        run = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                             {'goal': 'göç üzerine kısa bir deneme yaz', 'route': 'meczup',
                                              'work': self.fx.work},
                                             api_key='k', default_gemini_model='gemini-3.8-flash')['run']
        for _ in range(10):
            out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w',
                                         model_call=lambda *a: TEXT)
            if out.get('kind') in ('blocked', 'idle', 'awaiting_owner_approval'):
                break
        self.assertEqual(out['kind'], 'awaiting_owner_approval')
        return run

    def counts(self):
        return (self.fx.api('/api/bugun')['approvals'], self.fx.api('/api/atolye')['approvalsTotal'],
                self.fx.api('/api/telefon-ozet')['status']['pending_total'],
                self.fx.api('/api/sahip-bekleyen')['count'])

    def test_chain_package_is_one_approval_everywhere(self):
        run = self.chain()
        approvals = [i for i in self.fx.api('/api/bugun')['items'] if i['lane'] == 'approval']
        self.assertEqual([(i['kind'], i['id']) for i in approvals], [('hierarchy', run)])
        self.assertEqual(self.counts(), (1, 1, 1, 1))
        phone = self.fx.api('/api/telefon-ozet')
        self.assertEqual(phone['team_deliveries'], [])  # ekip işi ayrı "Ekip teslimi" kartı açmaz
        self.assertEqual([c['run'] for c in phone['hierarchy_approvals']], [run])
        # Zincirin onayı ekip işini de kapatır: her yer sıfır.
        self.fx.api('/api/hiyerarsi-islem', {'action': 'decide', 'run': run, 'decision': 'approve'})
        with atolye.database() as db:
            self.assertFalse(db.execute("SELECT 1 FROM company_jobs WHERE state='Onay bekliyor'").fetchone())
        self.assertEqual(self.counts(), (0, 0, 0, 0))


class AgentWorkTests(unittest.TestCase):
    """L7 (K9): ajana sohbetinden verilen iş ajan kartında görünür; sonucu yalnız o sohbete döner."""

    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            db.execute('DELETE FROM works')  # temiz kurulum: eser yok, sohbet "Genel Atölye"

    def room_turns(self):
        return self.fx.api('/api/sohbet?' + atolye.urllib.parse.urlencode(
            {'work': '', 'room': 'Redaktör', 'agent': 'Yazar'}))['turns']

    def test_direct_agent_work_shows_on_card_and_returns_to_its_chat(self):
        self.fx.api('/api/sohbet', {'work': '', 'room': 'Redaktör', 'agent': 'Yazar', 'mode': 'local',
                                    'message': 'sabah üzerine kısa bir paragraf yaz'})
        for _ in range(10):
            out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w',
                                         model_call=lambda *a: TEXT)
            if out.get('kind') in ('blocked', 'idle', 'awaiting_owner_approval'):
                break
        self.assertEqual(out['kind'], 'awaiting_owner_approval')
        status = self.fx.api('/api/atolye')
        jobs = [j for j in status['agentJobs'] if j['agent'] == 'Yazar']
        self.assertEqual([(j['state'], j['active'], j['chat']) for j in jobs],
                         [('Onay bekliyor', True, 'room::Redaktör:Yazar')])
        self.assertEqual(status['approvalsTotal'], 1)
        # Sonuç talimatın verildiği ajan sohbetine döner; Meczup sohbetine ikinci kez düşmez.
        turns = self.room_turns()
        self.assertEqual(len(turns), 2, turns)  # talimat + sonuç
        result = turns[-1]['replies'][0]['text']
        self.assertIn('Yazar', result)
        meczup = [t['answer'] for t in self.fx.api('/api/meczup-sohbet')['turns'] if t['mode'] == 'bildirim']
        self.assertFalse([a for a in meczup if a[:80] == result[:80]], meczup)


PLAN = ('Müzik planı hazır.\n'
        'SUNO → işlem: üret · başlık: Gece Şarkısı · tarz: slow acoustic guitar, soft piano · vokal: suno\n')


class ProductBeforeApprovalTests(unittest.TestCase):
    """L7 (Ö32): şarkı daha yokken iç plan (SUNO satırı) son onaya gelmez; Suno üretimi onay beklemez."""

    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        kick = patch.object(atolye, 'kick_suno', lambda: None)
        plan = patch.object(atelier_hierarchy, 'local_specialist_synthesis', lambda *a, **k: PLAN)
        for patcher in (kick, plan):
            patcher.start()
            self.addCleanup(patcher.stop)
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.fx.work))

    def test_suno_plan_opens_product_job_not_owner_approval(self):
        run = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                             {'goal': 'Gece Şarkısı eserinin şarkısını Suno’da üret',
                                              'route': 'agent', 'target': 'Müzisyen', 'work': self.fx.work},
                                             api_key='k', default_gemini_model='gemini-3.8-flash')['run']
        for _ in range(10):
            out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w',
                                         model_call=lambda *a: PLAN)
            if out.get('kind') in ('blocked', 'idle', 'awaiting_owner_approval', 'product_pending'):
                break
        self.assertEqual(out['kind'], 'product_pending', out)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM hierarchy_chains WHERE run=?', (run,)).fetchone()[0], 'product')
            self.assertTrue(db.execute('SELECT 1 FROM suno_jobs WHERE work=?', (self.fx.work,)).fetchone())
            self.assertFalse(db.execute("SELECT 1 FROM company_jobs WHERE state='Onay bekliyor'").fetchone())
        today = self.fx.api('/api/bugun')
        self.assertFalse([i for i in today['items'] if i['kind'] in ('hierarchy', 'team')], today['items'])
        self.assertEqual(len(today['brief']['suno']), 1)  # sahibin tek kartı: Suno işi
        self.assertEqual(today['approvals'], 1)
        meczup = ' '.join(t['answer'] for t in self.fx.api('/api/meczup-sohbet')['turns'])
        self.assertNotIn('onaylandı', meczup)



class LiveLabelTests(unittest.TestCase):
    """L7 (Ö1): "Sakin" ile "durdu" birlikte yazılmaz."""

    def test_stopped_is_not_calm(self):
        import desk_overview
        idle = {'jobs': 0, 'active_rooms': [], 'agents': 0, 'room_count': 10, 'stopped': 1}
        self.assertEqual(desk_overview.live_label(idle), '1 iş durdu')
        self.assertEqual(desk_overview.live_label(idle, approvals=2), '1 iş durdu · 2 onay')
        busy = {'jobs': 1, 'active_rooms': ['Redaktör'], 'agents': 1, 'room_count': 10, 'stopped': 1}
        self.assertEqual(desk_overview.live_label(busy), '1 oda · 1 ajan · 1 iş çalışıyor · 1 iş durdu')
        self.assertEqual(desk_overview.live_label({**idle, 'stopped': 0}), 'Sakin · 10 oda hazır')


if __name__ == '__main__':
    unittest.main()
