"""M2 (devir notu 5 Aralık 2026): sohbetten iş başlatma uçtan uca.

"Eşik Bölüm 2'yi üret" → Meczup işi başlatır → oda(lar) → ajan(lar) çalışır (yerel, 0 token) → son paket
sahibe gelir: aynı sohbette Meczup'un haberi ve satırın canlı durumu ("Son paket hazır") → sahip onaylar →
sonuç aynı sohbete döner ("onaylandı"). Açık sohbet değişiklik damgasıyla kendiliğinden yenilenir.
"""
import re
import unittest

import atolye
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import personal_runtime
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


def _drive(worker='m2', limit=30):
    last = None
    for _ in range(limit):
        last = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker=worker)
        if isinstance(last, dict) and last.get('kind') in ('idle', 'awaiting_owner_approval', 'blocked'):
            break
    return last


class ChatToRoomsAndBackTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def say(self, message):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                  'include_plan_status': False, 'auto_intent': True,
                                                  'request_id': atolye.studio.identifier()})

    def chat(self):
        return self.fx.api('/api/meczup-sohbet')

    def launch_line(self, listed, turn):
        return next(t for t in listed['turns'] if t['id'] == turn)['launch']

    def test_instruction_runs_through_rooms_and_result_returns_to_the_same_chat(self):
        # Cihazda Eşik, seri kararı #6'da adıyla geçtiği için Ses ve Yankı'ya bağlı (S24); burada da öyle.
        with atolye.database() as db:
            atolye.project_center.profile(db, {'work': self.fx.work, 'series': 'Ses ve Yankı'})
        reply = self.say("Eşik Bölüm 2'yi üret")
        self.assertEqual(reply['launch']['state'], 'launched')
        self.assertIn('Eşik', reply['reply'])
        self.assertNotIn('teslimini bekler', reply['reply'])  # sohbette tek satır; bağımlılıklar iş satırında
        self.assertLess(len(reply['reply']), 400)
        turn = reply['id']
        first = self.chat()
        line = self.launch_line(first, turn)
        self.assertEqual(line['progress']['phase'], 'running')
        self.assertTrue(line['progress']['text'].startswith('Çalışıyor · '), line['progress'])
        version = self.fx.api('/api/meczup-sohbet-surum')['version']
        self.assertEqual(version, first['version'])

        # Odalar ve ajanlar çalışır (yerel kip), Meczup son paketi toplar.
        result = _drive()
        self.assertEqual(result['kind'], 'awaiting_owner_approval', result)
        run = line['run']
        with atolye.database() as db:
            steps = db.execute("""SELECT s.room,s.agent,s.status FROM autonomous_goal_steps s
                JOIN personal_runs r ON r.goal=s.goal WHERE r.id=?""", (run,)).fetchall()
        # Bölüm üretmek bütün süreçtir: birden çok oda, her birinde ajan; hepsi teslim etti (onay sahipte).
        rooms = {s['room'] for s in steps}
        self.assertGreaterEqual(len(rooms), 2, [dict(s) for s in steps])
        self.assertTrue(all(s['room'] and s['agent'] for s in steps))
        with atolye.database() as db:
            states = {r['state'] for r in db.execute("""SELECT j.state FROM company_jobs j
                JOIN autonomous_goal_steps s ON s.job=j.id JOIN personal_runs r ON r.goal=s.goal WHERE r.id=?""", (run,))}
        self.assertTrue(states and states <= {'Onay bekliyor', 'Onaylandı'}, states)

        # Damga değişti; açık sohbet yenilenince haber ve satırın durumu aynı sohbette.
        self.assertNotEqual(self.fx.api('/api/meczup-sohbet-surum')['version'], version)
        second = self.chat()
        notices = [t['answer'] for t in second['turns'] if t['mode'] == 'bildirim']
        # Tek haber: odaların ara teslimleri ayrıca gelmez (Meczup'a gider). M26: haber kayıt değil, sonucun
        # kendisi (her odanın teslim metni, oda adıyla); "kararın kartta" yok, ham kimlik yok.
        self.assertEqual(len(notices), 1, notices)
        self.assertTrue(all(f'**{name}**' in notices[0] for name in
                            {atolye.room_files.ROOM_NAMES[r] for r in rooms}), notices[0][:300])
        self.assertNotIn('Kararın kartta', notices[0])
        self.assertFalse(any(re.search(r'[0-9a-f]{32}', t['answer']) for t in second['turns']))
        awaiting = self.launch_line(second, turn)['progress']
        self.assertEqual(awaiting['phase'], 'awaiting')
        self.assertIn('Sonuç sohbette', awaiting['text'])

        # Sahip onaylar → sonuç aynı sohbete bir kez döner, satır "Onayladın".
        self.fx.api('/api/hiyerarsi-islem', {'action': 'decide', 'work': self.fx.work, 'chain': run,
                                              'decision': 'approve', 'confirmed': True})
        third = self.chat()
        done = [t['answer'] for t in third['turns'] if t['mode'] == 'bildirim' and 'onaylandı' in t['answer']]
        self.assertEqual(len(done), 1, done)
        self.assertIn('teslimler esere işlendi', done[0])
        self.assertEqual(self.launch_line(third, turn)['progress']['phase'], 'approved')
        with atolye.database() as db:
            self.assertFalse(db.execute("""SELECT 1 FROM autonomous_goal_steps s JOIN personal_runs r ON r.goal=s.goal
                WHERE r.id=? AND s.status!='completed'""", (run,)).fetchone())
        again = self.chat()
        self.assertEqual(len([t for t in again['turns'] if t['mode'] == 'bildirim' and 'onaylandı' in t['answer']]), 1)

    def test_phone_can_read_the_version_stamp(self):
        self.assertIn('/api/meczup-sohbet-surum', atolye.PHONE_CHAT_READ)


if __name__ == '__main__':
    unittest.main()
