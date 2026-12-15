"""M13 · Performans (sahip; SON_HAL 8f).

* Yoklama yerine olay: yazan her bağlantı kapanınca sayaç artar; /api/olaylar bir şey değişene kadar bekler.
* Cevap akışı: Meczup sohbetinde streamGenerateContent; ilk parça model yazarken istemciye gider, kayıt ve muhasebe
  normal yoldakiyle aynı.
* Arka plan sohbette geri çekilir: sohbet sürerken işçiler yeni tur başlatmaz.
* Sohbetten iş başlatma model planını beklemez: plan arka planda hemen kurulur (ayrı haber yok).
* 9 elle yenileme düğmesi olayla yenilemeye döndü (envanter 707 → 698; test_m3).
"""
import io
import json
import threading
import time
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen

import atolye
import meczup_intent
import personal_runtime
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

REAL_ASK = atolye.ask_gemini  # modül yüklenirken gerçek işlev (fikstür sonra yasaklar)


class Fixture(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)


class EventsInsteadOfPolling(Fixture):
    def test_long_poll_returns_on_change_and_waits_when_idle(self):
        first = self.fx.api('/api/olaylar?since=-1')['version']
        started = time.monotonic()
        idle = self.fx.api(f'/api/olaylar?since={first}&wait=0.4')['version']
        self.assertEqual(idle, first)  # boşta: değişiklik yok, süre dolunca aynı sayaç
        self.assertGreaterEqual(time.monotonic() - started, 0.35)
        out = {}
        waiter = threading.Thread(target=lambda: out.update(self.fx.api(f'/api/olaylar?since={first}&wait=5')))
        waiter.start()
        time.sleep(0.2)
        self.fx.api('/api/eser', {'title': 'M13 deneme', 'kind': 'Video', 'rooms': ['Kurgu']})  # bir yazma
        waiter.join(5)
        self.assertGreater(out['version'], first)

    def test_read_only_requests_do_not_count_as_changes(self):
        before = atolye.CHANGES
        with atolye.database() as db:
            db.execute('SELECT COUNT(*) FROM works').fetchone()
        self.assertEqual(atolye.CHANGES, before)

    def test_phone_may_listen(self):
        self.assertIn('/api/olaylar', atolye.PHONE_CHAT_READ)


class BackgroundYieldsToChat(unittest.TestCase):
    def test_workers_wait_while_chat_runs(self):
        released = []
        with atolye.chat_priority():
            t = threading.Thread(target=lambda: (atolye.yield_to_chat(limit=5), released.append(time.monotonic())))
            t.start()
            time.sleep(0.4)
            self.assertEqual(released, [])
            leave = time.monotonic()
        t.join(3)
        self.assertTrue(released and released[0] >= leave)

    def test_never_forever(self):
        with atolye.chat_priority():
            started = time.monotonic()
            atolye.yield_to_chat(limit=0.3)
            self.assertLess(time.monotonic() - started, 1.5)


class InstantLaunchFromChat(Fixture):
    def setUp(self):
        super().setUp()
        self.calls = []
        plan = {'odalar': [{'oda': 'Redaktör', 'ajan': 'Yazar', 'neden': 'yazı', 'bekler': []}], 'özet': 'Yazı işi'}

        def ask(model, prompt):
            self.calls.append(model)
            return json.dumps(plan, ensure_ascii=False)
        config = patch.object(atolye, 'meczup_planner_config', lambda chosen='': {
            'models': ['gemini-3.1-pro-preview'], 'ask': ask, 'env': {'folder': None, 'gemini': True}})
        config.start()
        self.addCleanup(config.stop)

    def say(self, message):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                  'include_plan_status': False, 'auto_intent': True,
                                                  'request_id': atolye.studio.identifier()})

    def test_reply_does_not_wait_for_the_model_and_the_job_starts_by_itself(self):
        reply = self.say('Eşik için kısa bir açıklama yaz')
        self.assertEqual(self.calls, [])  # cevap model planını beklemedi
        self.assertEqual(reply['reply'], 'Tamam, başlıyorum. Eser: Eşik (talimatta adı geçiyor). Sonucu buraya getireceğim.')
        self.assertEqual(reply['launch']['state'], 'waiting')
        self.assertEqual(reply['launch']['label'], 'Meczup planlıyor · birazdan başlar')
        atolye.plan_wait_cycle()  # arka plan işçisi (her saniye)
        self.assertEqual(self.calls, ['gemini-3.1-pro-preview'])
        turn = next(t for t in self.fx.api('/api/meczup-sohbet')['turns'] if t['id'] == reply['id'])
        self.assertEqual(turn['launch']['state'], 'launched')
        self.assertTrue(turn['launch']['progress']['text'].startswith('Çalışıyor · Yazı Atölyesi'))
        notes = [t['answer'] for t in self.fx.api('/api/meczup-sohbet')['turns'] if t['mode'] == 'bildirim']
        self.assertEqual(notes, [])  # "Modele ulaştım" gibi ara haber yok (M26)


class StreamedAnswer(Fixture):
    def test_first_words_arrive_before_the_answer_ends_and_the_turn_is_saved(self):
        chunks = [{'candidates': [{'content': {'parts': [{'text': 'Düşünüyorum', 'thought': True}]}}]},
                  {'candidates': [{'content': {'parts': [{'text': 'Merhaba, '}]}}]},
                  {'candidates': [{'content': {'parts': [{'text': 'buradayım [kural].'}]}, 'finishReason': 'STOP'}],
                   'usageMetadata': {'promptTokenCount': 12, 'candidatesTokenCount': 5, 'thoughtsTokenCount': 3}}]
        body = b''.join(b'data: ' + json.dumps(c).encode() + b'\r\n\r\n' for c in chunks)
        seen_urls = []

        class Response(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_urlopen(req, timeout=None):
            seen_urls.append(req.full_url)
            return Response(body)
        # Fikstür ask_gemini'yi yasaklar; bu test gerçek çağrı yolunu (ağ taklitli) sınar.
        with patch.object(atolye, 'API_KEY', 'k'), patch.object(atolye, 'ask_gemini', REAL_ASK), \
                patch.object(atolye.urllib.request, 'urlopen', fake_urlopen):
            payload = {'mode': 'gemini', 'model': 'gemini-4-hydrogen', 'message': 'merhaba', 'include_shared': False,
                       'include_plan_status': False, 'request_id': atolye.studio.identifier(), 'k4_direct': True,
                       'stream': True}
            req = Request(self.fx.address + '/api/meczup-sohbet', json.dumps(payload).encode(),
                          {'Authorization': f'Bearer {atolye.TOKEN}', 'Content-Type': 'application/json'})
            with urlopen(req, timeout=10) as response:
                kind = response.headers.get('Content-Type')
                lines = [json.loads(x) for x in response.read().decode().splitlines() if x.strip()]
        self.assertIn('ndjson', kind)
        self.assertTrue(seen_urls and ':streamGenerateContent?alt=sse' in seen_urls[0], seen_urls)
        deltas = [x['delta'] for x in lines if 'delta' in x]
        self.assertEqual(deltas, ['Merhaba, ', 'buradayım [kural].'])  # düşünce parçası gitmez
        done = lines[-1]['done']
        self.assertEqual(done['reply'], 'Merhaba, buradayım.')  # kayıt süzgeçten geçer
        with atolye.database() as db:
            used = db.execute("SELECT state,micros FROM model_usage WHERE purpose LIKE 'Meczup serbest sohbet%'").fetchone()
        self.assertIsNotNone(used)


if __name__ == '__main__':
    unittest.main()
