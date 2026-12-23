"""M26 · İş → sonuç (sahip, 8 Aralık 2026; cihaz 7 Aralık, 0.86-test.1).

Cihazda "antropoloji üzerine kısa bir yazı yaz" günlerce "Açık" kaldı; Meczup takip edemedi. **Kök neden (kodda
doğrulandı):** Meczup zincirinin hedef sözleşmesi 1 saatlik açılıyordu; bir saatte bitmeyen iş sessizce "expired"
oluyor, zincir "çalışıyor", oda işi "Açık" kalıyor, haber gelmiyor, yeniden deneme ve ertesi günkü onay düşüyordu.
Ağ/zaman aşımıyla duran iş (cihazda "Gemini bağlantısı tamamlanamadı", "Yarım kalan · 8") sahibin elini bekliyordu.

* İş süreye takılmaz; süresi geçmiş eski kayıt dirilir.
* Takılan iş ücretsiz katmanda sessizce yeniden denenir (ara haber yok); olmazsa tek satır neden.
* Sonuç sohbete içeriğiyle gelir (yazının kendisi), "son paketi topladım / kararın kartta" değil.
* Sonuca doğal dille cevap: düzelt / paylaş / teşekkürler / sil (+ geri al).
* Meczup'un istemine devrettiği işlerin canlı durumu girer; "odanın içini göremiyorum" denmez.
"""
import io
import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import atelier_hierarchy
import atolye
import chain_keeper
import meczup_intent
import meczup_self
import owner_actions
import personal_runtime
import stopped_runs
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

GOAL = 'antropoloji üzerine kısa bir yazı yaz'
ESSAY = 'İnsan, anlam arayan bir canlıdır. Antropoloji bu arayışın izini köylerde, şehirlerde ve ritüellerde sürer.'
TIMEOUT = 'Gemini 90 saniye içinde cevap vermedi (zaman aşımı).'
NETWORK = "Gemini'ye ulaşılamadı (ağ bağlantısı yok ya da kesildi)."


class Fixture(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        paid = patch.object(owner_actions, '_paid_key', return_value=False)  # cihazdaki gibi: yalnız ücretsiz anahtar
        paid.start()
        self.addCleanup(paid.stop)
        self.error = TIMEOUT
        self.failing = True
        self.answer = ESSAY

    def model(self, *args):
        if self.failing:
            raise RuntimeError(self.error)
        return self.answer

    def launch(self, work=None, data=None):
        payload = {'goal': GOAL, 'route': 'meczup', 'work': work or self.fx.work, **(data or {})}
        launched = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(), payload,
                                                  api_key='k', default_gemini_model='gemini-3.8-flash')
        self.drive()
        return launched['run']

    def drive(self):
        out = None
        for _ in range(12):
            out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w', model_call=self.model)
            if out.get('kind') in ('blocked', 'idle', 'awaiting_owner_approval'):
                break
        return out

    def sweep(self, now=None):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            return stopped_runs.cycle(db, now)

    def notices(self):
        return [t['answer'] for t in self.fx.api('/api/meczup-sohbet')['turns'] if t['mode'] == 'bildirim']

    def say(self, message):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                  'include_plan_status': False, 'auto_intent': True,
                                                  'request_id': atolye.studio.identifier()})

    def state(self, run):
        with atolye.database() as db:
            return (db.execute('SELECT state FROM hierarchy_chains WHERE run=?', (run,)).fetchone()[0],
                    db.execute('SELECT state FROM personal_runs WHERE id=?', (run,)).fetchone()[0])

    def age(self, run, hours=2):
        """Gerçek saatte bir saati beklemeden: hedefin süresi geçmiş gibi."""
        past = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        with atolye.database() as db:
            db.execute('UPDATE autonomous_goals SET deadline=? WHERE id=(SELECT goal FROM personal_runs WHERE id=?)',
                       (past, run))


class RootCause(Fixture):
    def test_goal_deadline_no_longer_silently_expires_the_chain(self):
        run = self.launch()
        self.assertEqual(self.state(run), ('running', 'blocked'))
        self.age(run)
        # Eski kodda bu tur hedefi "expired" yapıyordu: koşu bir daha seçilmez, zincir "çalışıyor", iş "Açık".
        personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w', model_call=self.model)
        self.assertEqual(self.state(run)[1], 'blocked')
        with atolye.database() as db:
            goal = db.execute('SELECT g.state,g.deadline FROM autonomous_goals g JOIN personal_runs r ON r.goal=g.id '
                              'WHERE r.id=?', (run,)).fetchone()
        self.assertEqual(goal['state'], 'running')
        self.sweep()  # Meczup sahiplenir: süre 24 saat ileri
        with atolye.database() as db:
            deadline = db.execute('SELECT g.deadline FROM autonomous_goals g JOIN personal_runs r ON r.goal=g.id '
                                  'WHERE r.id=?', (run,)).fetchone()[0]
        self.assertGreater(deadline, (datetime.now(timezone.utc) + timedelta(hours=20)).isoformat())

    def test_expired_device_record_revives_and_next_day_thanks_closes_it(self):
        self.failing = False
        run = self.launch()
        self.assertEqual(self.state(run), ('awaiting_owner_approval', 'awaiting_review'))
        # Cihazdaki eski kayıt: hedef ve koşu "expired" (eski 1 saatlik süre), zincir sahibi bekliyor.
        self.age(run, hours=30)
        with atolye.database() as db:
            db.execute("UPDATE autonomous_goals SET state='expired' WHERE id=(SELECT goal FROM personal_runs WHERE id=?)",
                       (run,))
            db.execute("UPDATE personal_runs SET state='expired' WHERE id=?", (run,))
        self.sweep()
        self.assertEqual(self.state(run), ('awaiting_owner_approval', 'awaiting_review'))
        reply = self.say('Teşekkürler')
        self.assertEqual(reply['reply'], 'Rica ederim. “Eşik” işini kapattım.')
        self.assertEqual(self.state(run), ('approved', 'completed'))
        self.assertFalse([n for n in self.notices() if 'onaylandı' in n])  # cevap o turda; ayrıca haber yok

    def test_stuck_free_tier_work_retries_silently_and_result_comes_with_content(self):
        run = self.launch()
        self.assertEqual(self.sweep(), [('waiting', run)])
        self.assertEqual(self.notices(), [])  # ara durum raporu yok
        with atolye.database() as db:
            line = meczup_intent.progress(db, run)['text']
        self.assertTrue(line.startswith('Takıldı · Gemini 90 saniye') and line.endswith('kendim yeniden deniyorum'), line)
        later = datetime.now(timezone.utc) + timedelta(minutes=11)
        self.assertEqual(self.sweep(later), [('retried', run)])
        self.failing = False
        self.assertEqual(self.drive()['kind'], 'awaiting_owner_approval')
        notes = self.notices()
        self.assertEqual(len(notes), 1, notes)
        self.assertIn(ESSAY, notes[0])  # yazının kendisi
        self.assertNotIn('son paketini topladım', notes[0])
        self.assertNotIn('Kararın kartta', notes[0])

    def test_network_failures_back_off_then_one_line_reason(self):
        self.error = NETWORK
        run = self.launch()
        now = datetime.now(timezone.utc)
        waits = []
        for _ in range(stopped_runs.MAX_TRIES):
            self.assertEqual(self.sweep(now), [('waiting', run)])
            with atolye.database() as db:
                nxt = db.execute('SELECT next_try FROM stopped_runs WHERE run=?', (run,)).fetchone()[0]
            waits.append(round((datetime.fromisoformat(nxt) - now).total_seconds() / 60))
            now = datetime.fromisoformat(nxt) + timedelta(seconds=1)
            self.assertEqual(self.sweep(now), [('retried', run)])
            self.drive()
        self.assertEqual(waits, [10, 20, 40, 80, 160])
        self.assertEqual(self.notices(), [])
        self.assertEqual(self.sweep(now), [('gave_up', run)])
        notes = self.notices()
        self.assertEqual(len(notes), 1)
        self.assertIn("işini bitiremedim: Gemini'ye ulaşılamadı (ağ bağlantısı yok ya da kesildi) (5 kez yeniden denedim).",
                      notes[0])

    def test_key_error_is_not_retried(self):
        self.error = 'Gemini HTTP 403. Anahtarın bu modele izni yok.'
        run = self.launch()
        self.assertEqual(self.sweep(), [('gave_up', run)])
        self.assertIn('işini bitiremedim: Gemini HTTP 403. Anahtarın bu modele izni yok.', self.notices()[0])

    def test_paid_key_timeout_still_waits_for_owner(self):
        with patch.object(owner_actions, '_paid_key', return_value=True):
            run = self.launch()
            self.assertEqual(self.sweep(), [('gave_up', run)])


class NaturalReplies(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False

    def test_revise_runs_a_new_round_and_the_new_result_comes_back(self):
        run = self.launch()
        with patch.object(atolye, 'API_KEY', 'k'):  # cihazdaki gibi Gemini bağlı: düzeltme turu da modelle
            reply = self.say('Biraz daha kısa olsun, girişi değiştir')
        self.assertEqual(reply['reply'], 'Tamam, “Eşik” işini düzeltiyorum.')
        with atolye.database() as db:
            chain = db.execute('SELECT state,revision_round,last_feedback FROM hierarchy_chains WHERE run=?', (run,)).fetchone()
        self.assertEqual((chain['state'], chain['revision_round']), ('running', 2))
        self.assertIn('daha kısa olsun', chain['last_feedback'])
        self.answer = 'İnsan anlam arar; antropoloji bunun izini sürer.'
        self.assertEqual(self.drive()['kind'], 'awaiting_owner_approval')
        notes = self.notices()
        self.assertEqual(len(notes), 2, notes)
        self.assertIn(self.answer, notes[1])

    def test_share_is_approval_and_starts_publication(self):
        run = self.launch()
        reply = self.say("X'te paylaş")
        self.assertEqual(reply['reply'], '“Eşik” işini paylaşıma verdim: X.')
        self.assertEqual(self.state(run)[0], 'approved')
        with atolye.database() as db:
            pubs = db.execute('SELECT platform,status FROM publication WHERE work=?', (self.fx.work,)).fetchall()
        self.assertEqual([tuple(p) for p in pubs], [('X', 'Planlandı')])

    def test_delete_removes_new_work_and_undo_brings_it_back(self):
        work = self.launch_new_work()
        run = self.run_of(work)
        self.assertEqual(self.say('sil')['reply'], '“Antropoloji” işini sildim. İstersen “geri al” de.')
        self.assertEqual(self.state(run), ('removed', 'cancelled'))
        with atolye.database() as db:
            self.assertIsNone(db.execute('SELECT 1 FROM works WHERE id=?', (work,)).fetchone())
            self.assertEqual(meczup_intent.progress(db, run)['phase'], 'stopped')
        self.assertEqual(self.say('geri al')['reply'], '“Antropoloji” işini geri getirdim.')
        self.assertEqual(self.state(run), ('awaiting_owner_approval', 'awaiting_review'))
        with atolye.database() as db:
            self.assertTrue(db.execute('SELECT 1 FROM works WHERE id=?', (work,)).fetchone())

    def launch_new_work(self):
        launched = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                                  {'goal': GOAL, 'route': 'meczup', 'work_choice': 'new'},
                                                  api_key='k', default_gemini_model='gemini-3.8-flash')
        self.drive()
        return launched['work']

    def run_of(self, work):
        with atolye.database() as db:
            return db.execute('SELECT run FROM hierarchy_chains WHERE work=?', (work,)).fetchone()[0]

    def test_plain_chat_and_questions_are_not_decisions(self):
        run = self.launch()
        self.assertIsNone(chain_keeper.read('Antropoloji neden önemli sence?'))
        self.assertIsNone(chain_keeper.read('bugün hava nasıl'))
        self.assertEqual(chain_keeper.read('teşekkürler ama başlığı değiştir')[0], 'revise')
        self.assertEqual(chain_keeper.read('eline sağlık')[0], 'approve')
        self.assertEqual(chain_keeper.read('harika olmuş, instagramda paylaş'), ('share', ['Instagram']))
        self.assertIsNone(chain_keeper.read('şiiri silme sakın'))
        self.assertEqual(self.state(run)[0], 'awaiting_owner_approval')


class RoomChatResult(Fixture):
    def test_work_given_in_a_room_chat_returns_there_and_thanks_closes_it(self):
        self.failing = False
        with patch.object(atolye.chain_voice, 'sync', lambda db: 0):  # sonuç oda bağlantısı kurulmadan yazılmasın
            run = self.launch()
        conv = f'room:{self.fx.work}:Redaktör:Yazar'
        with atolye.database() as db:
            meczup_intent.link(db, 'oda-turu-1', intent='convert', state='launched', work=self.fx.work, run=run,
                               goal=GOAL, conversation=conv)
            atolye.chain_voice.sync(db)
        room = self.fx.api('/api/sohbet?' + atolye.urllib.parse.urlencode(
            {'work': self.fx.work, 'room': 'Redaktör', 'agent': 'Yazar'}))
        texts = [r['text'] for t in room['turns'] for r in t['replies']]
        self.assertTrue(any(ESSAY in t for t in texts), texts)
        self.fx.api('/api/sohbet', {'work': self.fx.work, 'room': 'Redaktör', 'agent': 'Yazar', 'mode': 'local',
                                    'message': 'Teşekkürler'})
        self.assertEqual(self.state(run)[0], 'approved')
        # Meczup sohbetindeki "teşekkürler" bu işi kapatmaz (iş oda sohbetinden verildi).
        with atolye.database() as db:
            self.assertIsNone(chain_keeper.pending(db, 'meczup'))


class MeczupKnowsDelegatedWork(Fixture):
    def test_prompt_has_live_status_and_no_cant_see_excuses(self):
        run = self.launch()
        with atolye.database() as db:
            block = meczup_self.prompt_block(db)
        jobs = block['kendi_kaydım']['devrettiğim_işler']
        self.assertTrue(any(GOAL in j and 'Durdu' in j for j in jobs), jobs)
        rules = ' '.join(block['kurallar'])
        self.assertIn('Odanın içini göremiyorum', rules)
        self.assertIn('takip görevi başlatayım mı', rules)
        self.assertTrue(run)


class GeminiReasons(unittest.TestCase):
    def call(self, error):
        with patch.object(atolye.urllib.request, 'urlopen', side_effect=error):
            with self.assertRaises(RuntimeError) as raised:
                atolye.gemini_request('gemini-4-hydrogen', 'generateContent', {}, 'k')
        return str(raised.exception)

    def test_connection_drop_says_network(self):
        self.assertIn('bağlantı koptu (ağ)', self.call(ConnectionResetError()))

    def test_tls_failure_is_named(self):
        import ssl
        import urllib.error
        self.assertIn('güvenli bağlantı', self.call(urllib.error.URLError(ssl.SSLError('cert'))))

    def test_unreadable_answer(self):
        class Bad(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        with patch.object(atolye.urllib.request, 'urlopen', return_value=Bad(b'{bozuk')):
            with self.assertRaises(RuntimeError) as raised:
                atolye.gemini_request('gemini-4-hydrogen', 'generateContent', {}, 'k')
        self.assertIn('cevap okunamadı', str(raised.exception))


if __name__ == '__main__':
    unittest.main()
