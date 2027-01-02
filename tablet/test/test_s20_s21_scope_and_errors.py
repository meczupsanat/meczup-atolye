"""S21 kapsam freni ("Sonraki tur" kutusu) ve S20 çökme/hata kaydı."""
import json
import unittest

import atolye
import build_info
import error_log
import meczup_dialogue
import scope_brake
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class ScopeBrakeTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.api('/api/eser', {'title': 'Eşik', 'kind': 'Video', 'rooms': ['Kurgu', 'Tasarı']})['id']

    def test_only_app_feature_suggestions_are_captured(self):
        ideas = scope_brake.ideas_in(
            "Bu şarkıya piyano eklenebilir. Atölye'ye otomatik altyazı senkronu eklenebilir. "
            "Ekranda altyazı olmalı.\nSonraki tur önerisi: Finans odasına TradingView bağlansın.")
        self.assertEqual(ideas, ["Atölye'ye otomatik altyazı senkronu eklenebilir.",
                                 'Finans odasına TradingView bağlansın.'])

    def test_meczup_answer_room_chat_and_delivery_feed_the_box_without_starting_work(self):
        with atolye.database() as db:
            jobs_before = db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0]
            db.execute("INSERT INTO meczup_conversation_requests(request_id,digest,state,created) VALUES('r1','x','claimed',?)",
                       (studio.stamp(),))
            meczup_dialogue.complete(db, {'request_id': 'r1', 'mode': 'local', 'model': '',
                                          'context': {'message': 'Ne düşünüyorsun?', 'shared': False, 'digest': 'x'}},
                                     'Güzel fikir. Sonraki tur önerisi: Telefon ekranına sesli özet eklensin.')
            scope_brake.capture_answers(db, [{'agent': 'Video Kurgucusu',
                                              'text': 'Uygulamaya otomatik renk eşleme modülü eklenebilir.'}],
                                        source='Oda sohbeti', work=self.work, room='Kurgu')
            # Aynı öneri tekrar gelince yeni satır açılmaz.
            scope_brake.capture(db, 'Sonraki tur önerisi: Telefon ekranına sesli özet eklensin.', source='Meczup')
            jobs_after = db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0]
        listed = self.fx.api('/api/sonraki-tur')
        self.assertEqual(listed['counts']['new'], 2)
        self.assertEqual(jobs_before, jobs_after)
        phone = next(i for i in listed['items'] if 'sesli özet' in i['text'])
        self.assertEqual(phone['seen'], 2)
        kurgu = next(i for i in listed['items'] if i['room'] == 'Kurgu')
        self.assertEqual(kurgu['work_title'], 'Eşik')

    def test_owner_decisions_are_reversible_and_markdown_exports(self):
        with atolye.database() as db:
            scope_brake.capture(db, 'Sonraki tur önerisi: Haftalık rapor paneli eklensin.', source='Meczup')
        item = self.fx.api('/api/sonraki-tur')['items'][0]
        self.assertEqual(self.fx.api('/api/sonraki-tur', {'action': 'promote', 'id': item['id']})['state'], 'promoted')
        self.assertEqual(self.fx.api('/api/sonraki-tur', {'action': 'undo', 'id': item['id']})['state'], 'new')
        self.fx.api('/api/sonraki-tur', {'action': 'keep', 'id': item['id']})
        self.fx.api('/api/sonraki-tur', {'action': 'add', 'text': 'Karanlık mod'})
        md = self.fx.api('/api/sonraki-tur?format=md')['markdown']
        self.assertIn('### Sonraki turda', md)
        self.assertIn('Haftalık rapor paneli eklensin.', md)
        self.assertIn('Karanlık mod', md)

    def test_oneri_isareti_cevabin_icinde_gorunmez(self):
        """ADR-073: öneri kutuya düşer; cevapta satırı kalmaz. Cevabın kendisi öneriyse yalnız işareti düşer."""
        f = scope_brake.sohbete
        uzun = 'Kapak hazır, renkleri senin dediğin gibi koyulttum. Beğenirsen paylaşırım.'
        self.assertEqual(f(uzun + '\n\nSonraki tur önerisi: Panele arama eklensin.'), uzun)
        self.assertEqual(f(uzun + ' Sonraki tur önerisi: Panele arama eklensin.'), uzun)
        self.assertEqual(f(uzun + '\n- **Sonraki tur önerisi:** Panele arama eklensin.'), uzun)
        self.assertEqual(f('Bence şu: Sonraki tur önerisi: Panele arama eklensin.'), 'Bence şu: Panele arama eklensin.')
        self.assertEqual(f(uzun), uzun)

    def test_meczup_prompt_carries_the_scope_brake_rule(self):
        with atolye.database() as db:
            ctx = meczup_dialogue.context(db, {'message': 'Atölye nasıl gelişebilir?'})
        self.assertIn('Sonraki tur önerisi:', ctx['prompt'])
        self.assertIn('son hal listesi yalnız kullanıcı kararıyla değişir', ctx['prompt'])


class ErrorLogTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_private_content_is_scrubbed(self):
        text = error_log.scrub('Eser "Bir Asıldan Arta Kalan" açılamadı; key=AIzaSyA1234567890abcdefgh '
                               'mail ali@example.com https://x.test/p?token=abc 123456789')
        for leaked in ('Asıldan', 'AIzaSy', 'ali@example.com', 'token=abc', '123456789'):
            self.assertNotIn(leaked, text)
        self.assertIn('https://x.test/p?[parametre]', text)

    def test_client_errors_are_recorded_deduplicated_and_drafted(self):
        payload = {'message': "TypeError: Cannot read properties of undefined (reading 'title')",
                   'stack': 'at renderX (calisma.js:120:4)', 'screen': 'Yönetim',
                   'steps': ['button: Yönetim @ Atölye', 'summary: Hata kaydı @ Yönetim'], 'source': 'calisma.js:120'}
        first = self.fx.api('/api/hata-kaydi', payload)['id']
        again = self.fx.api('/api/hata-kaydi', payload)['id']
        self.assertEqual(first, again)
        listed = self.fx.api('/api/hata-kaydi')
        self.assertEqual(listed['open'], 1)
        item = listed['items'][0]
        self.assertEqual((item['count'], item['origin'], item['screen']), (2, 'web', 'Yönetim'))
        self.assertNotIn("'title'", item['message'])  # tırnak içi içerik ayıklanır
        draft = self.fx.api('/api/hata-kaydi-karar', {'action': 'draft', 'id': first})
        self.assertTrue(draft['title'].startswith('[Hata] Ekran'))
        self.assertIn('**Sürüm:** ' + build_info.VERSION, draft['body'])
        self.assertIn('2. summary: Hata kaydı @ Yönetim', draft['body'])
        self.fx.api('/api/hata-kaydi-karar', {'action': 'ignore', 'id': first})
        self.assertEqual(self.fx.api('/api/hata-kaydi')['items'], [])
        self.fx.api('/api/hata-kaydi-karar', {'action': 'reopen', 'id': first})
        self.assertEqual(len(self.fx.api('/api/hata-kaydi')['items']), 1)

    def test_uncaught_server_exception_is_recorded_with_frames_only(self):
        try:
            {}['eksik']
        except KeyError as exc:
            with atolye.database() as db:
                error_log.record_exception(db, exc, origin='server')
        item = self.fx.api('/api/hata-kaydi')['items'][0]
        self.assertEqual(item['origin'], 'server')
        self.assertIn('test_s20_s21_scope_and_errors.py:', item['stack'])
        self.assertNotIn('{}', item['stack'])

    def test_server_handle_error_hook_records(self):
        server = atolye.ThreadingHTTPServer.__new__(atolye.ThreadingHTTPServer)
        try:
            raise AttributeError('beklenmeyen durum')
        except AttributeError:
            import io, contextlib
            with contextlib.redirect_stderr(io.StringIO()):
                atolye.ThreadingHTTPServer.handle_error(server, None, ('127.0.0.1', 0))
        messages = [i['message'] for i in self.fx.api('/api/hata-kaydi')['items']]
        self.assertIn('AttributeError: beklenmeyen durum', messages)

    def test_table_is_capped(self):
        with atolye.database() as db:
            for n in range(error_log.MAX_ROWS + 5):
                error_log.record(db, origin='worker', message=f'hata {chr(65 + n % 26)}{n // 26} x',
                                 stack=f'frame{n}')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM app_errors').fetchone()[0], error_log.MAX_ROWS)


if __name__ == '__main__':
    unittest.main()
