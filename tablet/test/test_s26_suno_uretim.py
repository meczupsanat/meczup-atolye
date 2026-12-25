"""6v Suno-b: Atölye müziği Suno'da kendisi üretir (onay beklemez).

- Yetenek haritası tools/list'ten (üret, kayıttan, uzat, cover, stem, bölüm, kredi, durum); söz yazan araç çağrılmaz.
- Kredi: %80'de durur ve sorar ("Bu ay devam et"); kalanı aşan ya da ek ücretli iş onaya gelir; kredi aracı yoksa
  yerel sayım. Sonuç URL'sinden indirme: yalnız HTTPS, genel IP, yönlendirmede yeniden denetim, ses imzası.
- Onaysız yol yalnız resmî Suno + Müzisyen odası; aynı istek kimliği ikinci kez gitmez. Geri al dosyaları kaldırır.
"""
import json
import unittest
from unittest.mock import patch

import atolye
import mcp_tools
import suno_music
import workspace_tools as studio
import test_workflow_operations as fixtures

MP3 = b'ID3\x04\x00\x00\x00\x00\x00\x00' + b'\x00' * 2048

TOOLS = [
    {'name': 'create_song', 'description': 'Create a song in Suno from custom lyrics and a style description.',
     'inputSchema': {'type': 'object', 'properties': {
         'lyrics': {'type': 'string', 'maxLength': 5000}, 'style': {'type': 'string'}, 'title': {'type': 'string'},
         'instrumental': {'type': 'boolean'}}, 'required': ['style']}},
    {'name': 'extend_song', 'description': 'Extend an existing song from a timestamp.',
     'inputSchema': {'type': 'object', 'properties': {'clip_id': {'type': 'string'}, 'continue_at': {'type': 'number'},
                                                      'lyrics': {'type': 'string'}}, 'required': ['clip_id']}},
    {'name': 'generate_lyrics', 'description': 'Write lyrics for a topic.',
     'inputSchema': {'type': 'object', 'properties': {'topic': {'type': 'string'}}}},
    {'name': 'get_credits', 'description': 'Get your remaining Suno credits.', 'annotations': {'readOnlyHint': True},
     'inputSchema': {'type': 'object', 'properties': {}}},
    {'name': 'get_songs', 'description': 'Get status of songs by id.', 'annotations': {'readOnlyHint': True},
     'inputSchema': {'type': 'object', 'properties': {'ids': {'type': 'array', 'items': {'type': 'string'}}}, 'required': ['ids']}},
    {'name': 'upload_audio', 'description': 'Start a song from an audio recording URL.',
     'inputSchema': {'type': 'object', 'properties': {'audio_url': {'type': 'string', 'description': 'public https url'}},
                     'required': ['audio_url']}},
]


def text_result(value):
    return {'resultType': 'complete', 'content': [{'type': 'text', 'text': json.dumps(value)}]}


class CapabilityTests(unittest.TestCase):
    def test_map_from_tools_list(self):
        cmap = suno_music.capability_map(TOOLS)
        caps = cmap['caps']
        self.assertEqual(caps['uret']['tool'], 'create_song')
        self.assertEqual(caps['uret']['fields'], {'lyrics': 'lyrics', 'style': 'style', 'title': 'title', 'instrumental': 'instrumental'})
        self.assertEqual(caps['uzat']['fields']['song'], 'clip_id')
        self.assertEqual(caps['uzat']['fields']['start'], 'continue_at')
        self.assertEqual(caps['sozyazar']['tool'], 'generate_lyrics')
        self.assertEqual(caps['kredi']['tool'], 'get_credits')
        self.assertEqual(caps['durum']['tool'], 'get_songs')
        self.assertFalse(suno_music.usable(cmap, 'kayittan'))  # yalnız genel URL alıyor: Atölye yerelde
        self.assertFalse(suno_music.usable(cmap, 'stem'))
        line = suno_music.summary(cmap)
        self.assertIn('üret ✓', line)
        self.assertIn('ses kaydından başla (eşleşmedi)', line)
        self.assertIn('stem ✗', line)

    def test_lyrics_go_only_to_lyrics_field_verbatim(self):
        lyrics = 'Zamanın sonsuzluğunu ararken\n  bir eşikte durdum.\n'
        job = {'kind': 'uret', 'vocal': 'suno', 'lyrics': lyrics, 'style': 'akustik gitar', 'title': 'Eşik', 'params': {}}
        cmap = suno_music.capability_map(TOOLS)
        args = suno_music.build_arguments(job, cmap['caps']['uret'])
        self.assertEqual(args['lyrics'], lyrics)
        no_lyrics = {'tool': 'make', 'fields': {'style': 'prompt'}, 'missing': [], 'unmapped_required': []}
        with self.assertRaisesRegex(ValueError, 'söz alanı yok'):
            suno_music.build_arguments(job, no_lyrics)
        instrumental = suno_music.build_arguments({**job, 'vocal': 'enstrumantal'}, no_lyrics)
        self.assertEqual(instrumental, {'prompt': 'akustik gitar'})
        with self.assertRaisesRegex(ValueError, 'kısaltmadan'):
            suno_music._coerce(TOOLS[0], {'lyrics': 'x' * 5001})

    def test_parse_credits_and_results(self):
        self.assertEqual(suno_music.parse_credits(text_result({'credits_left': 400, 'monthly_limit': 2500}))['remaining'], 400)
        found = suno_music.parse_credits({'content': [{'type': 'text', 'text': 'You have 1.840 credits remaining of 2,500.'}]})
        self.assertEqual((found['remaining'], found['total']), (1840, 2500))
        pending = suno_music.parse_result(text_result({'clips': [{'id': 'a1', 'status': 'queued'}, {'id': 'a2', 'status': 'queued'}]}))
        self.assertEqual((pending['status'], pending['ids']), ('pending', ['a1', 'a2']))
        done = suno_music.parse_result(text_result([{'id': 'a1', 'status': 'complete', 'audio_url': 'https://cdn1.suno.ai/a1.mp3'},
                                                    {'id': 'a2', 'status': 'complete', 'audio_url': 'https://cdn1.suno.ai/a2.mp3'}]))
        self.assertEqual(done['status'], 'done')
        self.assertEqual(len(done['clips']), 2)
        self.assertEqual(suno_music.parse_result(text_result({'id': 'x', 'status': 'error', 'error': 'moderation'}))['status'], 'failed')


class DownloadTests(unittest.TestCase):
    def test_https_only_redirect_rechecked_and_audio_signature(self):
        calls = []

        def http(method, url, body=b'', headers=None, *, max_bytes=0, timeout=0):
            calls.append(url)
            if url == 'https://api.suno.com/r/a1':
                return 302, {'location': 'https://cdn1.suno.ai/a1.mp3'}, b''
            if url == 'https://api.suno.com/r/evil':
                return 302, {'location': 'http://10.0.0.5/a.mp3'}, b''
            if url.endswith('page.html'):
                return 200, {'content-type': 'text/html'}, b'<html>'
            return 200, {'content-type': 'audio/mpeg'}, MP3
        raw, ext = suno_music.fetch_audio('https://api.suno.com/r/a1', http=http)
        self.assertEqual((raw, ext), (MP3, '.mp3'))
        self.assertEqual(calls, ['https://api.suno.com/r/a1', 'https://cdn1.suno.ai/a1.mp3'])
        with self.assertRaisesRegex(ValueError, 'HTTPS'):
            suno_music.fetch_audio('https://api.suno.com/r/evil', http=http)
        with self.assertRaisesRegex(ValueError, 'ses dosyası değil'):
            suno_music.fetch_audio('https://cdn1.suno.ai/page.html', http=http)
        with patch.object(mcp_tools.socket, 'getaddrinfo', return_value=[(2, 1, 6, '', ('192.168.1.4', 443))]):
            with self.assertRaisesRegex(ValueError, 'özel'):
                suno_music.fetch_audio('https://cdn1.suno.ai/a.mp3')


class FakeSuno:
    def __init__(self, credits=(2500, 2000), status_rounds=1):
        self.total, self.remaining = credits
        self.calls = []
        self.rounds = status_rounds

    def __call__(self, srv, tool, args, request_id='', work=''):
        self.calls.append((tool, args, request_id))
        if tool == 'get_credits':
            return text_result({'credits_left': self.remaining, 'monthly_limit': self.total})
        if tool == 'create_song':
            self.remaining -= 10
            return text_result({'clips': [{'id': 'c1', 'status': 'queued'}, {'id': 'c2', 'status': 'queued'}]})
        if tool == 'get_songs':
            self.rounds -= 1
            if self.rounds > 0:
                return text_result([{'id': i, 'status': 'streaming'} for i in args['ids']])
            return text_result([{'id': i, 'status': 'complete', 'audio_url': f'https://cdn1.suno.ai/{i}.mp3'} for i in args['ids']])
        raise AssertionError(tool)


def http_ok(method, url, body=b'', headers=None, *, max_bytes=0, timeout=0):
    return 200, {'content-type': 'audio/mpeg'}, MP3


class SunoBase(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        mcp_tools.KEYS.clear()
        self.addCleanup(mcp_tools.KEYS.clear)
        kicker = patch.object(atolye, 'kick_suno', lambda: None)  # testte arka plan iş parçacığı ağa çıkmasın
        kicker.start()
        self.addCleanup(kicker.stop)
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.work))

    def connect(self, tools=TOOLS):
        tools, skipped = mcp_tools.sort_tools(tools, True)
        with atolye.database() as db:
            mcp_tools.save_tools(db, 'suno_official', 'https://api.suno.com/mcp', tools, skipped, 'suno_official')
            suno_music.refresh_map(db)
        mcp_tools.KEYS['suno_official'] = 'tok'

    def job(self, **kw):
        with atolye.database() as db:
            return suno_music.create(db, work=self.work, title='Eşik', style='akustik gitar, piyano',
                                     lyrics='Zamanın sonsuzluğunu ararken\nbir eşikte durdum.', lyrics_source='talimat', **kw)

    def run_jobs(self, fake, http=http_ok):
        return suno_music.run_pending(atolye.database, atolye.asset_root(), caller=fake, http=http, sleep=lambda s: None)

    def state(self, identity):
        with atolye.database() as db:
            return suno_music._row(db, identity)


class SunoFlowTests(SunoBase):
    def test_generates_without_approval_then_owner_listens_and_downloads_only_chosen(self):
        self.connect()
        job = self.job()
        fake = FakeSuno(status_rounds=2)
        fetched = []

        def http(method, url, body=b'', headers=None, *, max_bytes=0, timeout=0):
            fetched.append(url)
            return http_ok(method, url)
        self.run_jobs(fake, http)
        row = self.state(job['id'])
        self.assertEqual(row['state'], 'secim', row['note'])
        self.assertEqual(fetched, [])  # Suno indirme hakkı: denemeler indirilmez
        self.assertEqual(row['spent'], 10)
        self.assertIn('bu ay 0/20 indirme', row['note'])
        sent = next(c for c in fake.calls if c[0] == 'create_song')
        self.assertEqual(sent[1]['lyrics'], 'Zamanın sonsuzluğunu ararken\nbir eşikte durdum.')
        self.assertEqual(sent[1]['instrumental'], False)
        self.assertRegex(sent[2], '^[0-9a-f]{32}$')
        self.assertNotIn('generate_lyrics', [c[0] for c in fake.calls])
        with atolye.database() as db:
            self.assertEqual(suno_music._get(db, 'cost:uret'), 10)
            card = suno_music.brief(db)[0]
        self.assertEqual(card['state'], 'secim')
        self.assertEqual([c['listen'] for c in card['clips']], ['https://suno.com/song/c1', 'https://suno.com/song/c2'])
        # sahip ikinci sürümü seçer → yalnız o indirilir
        suno_music.choose(atolye.database, atolye.asset_root(), job['id'], 'c2', caller=fake, http=http)
        self.assertEqual(fetched, ['https://cdn1.suno.ai/c2.mp3'])
        row = self.state(job['id'])
        self.assertEqual((row['state'], row['assets'][0]['name'], row['assets'][0]['clip']), ('tamam', 'Eşik · Suno üret 2.mp3', 'c2'))
        with atolye.database() as db:
            self.assertEqual(suno_music.download_view(db)['used'], 1)
            self.assertEqual(suno_music._song_id_for(db, row['assets'][0]['asset']), 'c2')
        with self.assertRaisesRegex(ValueError, 'zaten'):
            suno_music.choose(atolye.database, atolye.asset_root(), job['id'], 'c2', caller=fake, http=http)
        # Geri al: dosya eserden kalkar, sürümler Suno'da durur, yeniden seçilebilir
        path = atolye.asset_root() / row['assets'][0]['asset']
        self.fx.api('/api/suno', {'action': 'undo', 'id': job['id']})
        self.assertFalse(path.exists())
        self.assertEqual(self.state(job['id'])['state'], 'secim')
        suno_music.choose(atolye.database, atolye.asset_root(), job['id'], 'c2', caller=fake, http=http)
        with atolye.database() as db:
            self.assertEqual(suno_music.download_view(db)['used'], 1)  # aynı şarkı yeniden sayılmaz

    def test_download_tool_is_used_when_listed(self):
        download = {'name': 'download_song', 'description': 'Download a song file by clip id.',
                    'inputSchema': {'type': 'object', 'properties': {'clip_id': {'type': 'string'}}, 'required': ['clip_id']}}
        self.connect(TOOLS + [download])
        job = self.job()
        fake = FakeSuno()
        self.run_jobs(fake)
        calls = []

        def caller(srv, tool, args, request_id='', work=''):
            calls.append((tool, args))
            return {'content': [{'type': 'audio', 'mimeType': 'audio/mpeg', 'data': __import__('base64').b64encode(MP3).decode()}]}
        suno_music.choose(atolye.database, atolye.asset_root(), job['id'], 'c1', caller=caller,
                          http=lambda *a, **k: self.fail('adres indirilmemeliydi'))
        self.assertEqual(calls, [('download_song', {'clip_id': 'c1'})])
        self.assertEqual(self.state(job['id'])['state'], 'tamam')

    def test_brake_at_80_percent_and_continue_this_month(self):
        self.connect()
        job = self.job()
        fake = FakeSuno(credits=(2500, 450))  # %82 kullanıldı
        self.run_jobs(fake)
        row = self.state(job['id'])
        self.assertEqual((row['state'], row['reason']), ('onay', 'fren'))
        self.assertIn('%82', row['note'])
        self.assertNotIn('create_song', [c[0] for c in fake.calls])
        with atolye.database() as db:  # K4 denetim kaydı: Katman 3, sahip onayı
            log = db.execute("SELECT tier,decision FROM autonomy_audit_log WHERE action_kind='suno_generation'").fetchall()
        self.assertEqual([tuple(r) for r in log], [(3, 'owner_required')])
        self.fx.api('/api/suno', {'action': 'approve', 'id': job['id']})
        self.run_jobs(fake)
        self.assertEqual(self.state(job['id'])['state'], 'secim')

    def test_over_remaining_and_paid_tool_need_approval(self):
        self.connect()
        job = self.job()
        fake = FakeSuno(credits=(2500, 5))
        with atolye.database() as db:
            suno_music._set(db, 'month_continue', suno_music._month())
        self.run_jobs(fake)
        row = self.state(job['id'])
        self.assertEqual((row['state'], row['reason']), ('onay', 'kredi'))
        self.fx.api('/api/suno', {'action': 'approve', 'id': job['id']})
        self.run_jobs(fake)
        self.assertEqual(self.state(job['id'])['state'], 'secim')
        paid = [dict(TOOLS[0], description='Create a song. Extra charge applies (purchase add-on credits).')] + TOOLS[1:]
        self.connect(paid)
        job2 = self.job()
        self.run_jobs(FakeSuno())
        self.assertEqual(self.state(job2['id'])['reason'], 'ucret')

    def test_no_lyrics_field_goes_to_manual_task_with_verbatim_lyrics(self):
        tools = [{'name': 'make_song', 'description': 'Make a song from a description prompt.',
                  'inputSchema': {'type': 'object', 'properties': {'prompt': {'type': 'string'}}, 'required': ['prompt']}}]
        self.connect(tools)
        job = self.job()
        fake = FakeSuno()
        self.run_jobs(fake)
        row = self.state(job['id'])
        self.assertEqual(row['state'], 'elle')
        self.assertIn('söz', row['note'])
        self.assertEqual(fake.calls, [])
        with atolye.database() as db:
            card = suno_music.brief(db)[0]
        self.assertEqual(card['lyrics'], 'Zamanın sonsuzluğunu ararken\nbir eşikte durdum.')

    def test_waits_for_connection_without_credit_tool_counts_locally(self):
        job = self.job()
        self.run_jobs(FakeSuno())
        self.assertEqual(self.state(job['id'])['state'], 'baglanti')
        self.connect([t for t in TOOLS if t['name'] != 'get_credits'])
        fake = FakeSuno()
        self.run_jobs(fake)
        self.assertEqual(self.state(job['id'])['state'], 'secim')
        status = self.fx.api('/api/suno?work=' + self.work)
        self.assertEqual(status['credits']['source'], 'yerel')
        self.assertEqual(status['credits']['used'], 10)
        self.assertTrue(status['connected'])
        self.assertIn('üret ✓', status['capabilities'])
        self.fx.rejected('/api/suno', {'action': 'monthly', 'value': 500})  # L17: elle kredi sayısı yok
        with atolye.database() as db:
            suno_music._set(db, 'monthly', 500)  # eski kurulumdan kalan elle sayı da sayılmaz
        self.assertEqual(self.fx.api('/api/suno')['credits']['total'], suno_music.DEFAULT_MONTHLY)

    def test_plan_block_on_stems_goes_manual_and_suggests_studio_with_reason(self):
        stems = {'name': 'get_stems', 'description': 'Separate a song into stems (vocals, instruments).',
                 'inputSchema': {'type': 'object', 'properties': {'clip_id': {'type': 'string'}}, 'required': ['clip_id']}}
        self.connect(TOOLS + [stems])
        song = self.fx.asset('Eşik · Suno üret 1.mp3', MP3)
        with atolye.database() as db:
            done = suno_music.create(db, work=self.work, title='Eşik', style='folk', vocal='enstrumantal')
            db.execute("UPDATE suno_jobs SET state='tamam',assets=?,remote=? WHERE id=?",
                       (json.dumps([{'asset': song, 'name': 'x'}]), json.dumps({'ids': ['c1']}), done['id']))
            job = suno_music.create(db, work=self.work, kind='stem', title='Eşik', vocal='enstrumantal', source_asset=song)
            self.assertIsNone(suno_music.studio_advice(db))

        def caller(srv, tool, args, request_id='', work=''):
            if tool == 'get_credits':
                return text_result({'credits_left': 2000, 'monthly_limit': 2500})
            self.assertEqual((tool, args), ('get_stems', {'clip_id': 'c1'}))
            raise ValueError('Suno aracı hata bildirdi: Stems are available on the Pro plan; upgrade to use Suno Studio.')
        self.run_jobs(caller)
        row = self.state(job['id'])
        self.assertEqual(row['state'], 'elle')
        self.assertIn('Get Stems', row['note'])
        with atolye.database() as db:
            advice = suno_music.studio_advice(db)
        self.assertIn('“stem”', advice['text'])
        self.assertIn('almak senin kararın', advice['text'])
        self.fx.api('/api/suno', {'action': 'dismiss_studio'})
        self.assertIsNone(self.fx.api('/api/suno')['studio'])

    def test_auto_call_is_scoped_to_official_suno_and_replay_safe(self):
        self.connect()
        hits = []

        def requester(url, method, params, secret):
            hits.append(params['name'])
            return text_result({'clips': [{'id': 'c1', 'status': 'queued'}]})
        request_id = studio.identifier()
        args = {'style': 'folk', 'lyrics': 'a', 'title': 't', 'instrumental': False}
        mcp_tools.call_auto(atolye.database, atolye.asset_root(), 'suno_official', 'create_song', args,
                            work=self.work, request_id=request_id, requester=requester)
        mcp_tools.call_auto(atolye.database, atolye.asset_root(), 'suno_official', 'create_song', args,
                            work=self.work, request_id=request_id, requester=requester)
        self.assertEqual(hits, ['create_song'])
        with atolye.database() as db:
            db.execute("UPDATE mcp_tool_servers SET room='Kurgu' WHERE id='suno_official'")
        with self.assertRaisesRegex(ValueError, 'yalnız Müzisyen'):
            mcp_tools.call_auto(atolye.database, atolye.asset_root(), 'suno_official', 'create_song', args,
                                work=self.work, request_id=studio.identifier(), requester=requester)


if __name__ == '__main__':
    unittest.main()


GOAL = ('Eşik’in şarkısını Suno’da üret.\n'
        'Söz:\n'
        'Zamanın sonsuzluğunu ararken\n'
        '  bir eşikte durdum,   \n'
        '\n'
        'kapı aralıktı.\n'
        'Tarz: akustik')
LYRICS = 'Zamanın sonsuzluğunu ararken\n  bir eşikte durdum,   \n\nkapı aralıktı.'
STAGE = ('Aranjman planı hazır.\n'
         'SUNO → işlem: üret · başlık: Eşik · tarz: slow acoustic guitar, soft piano, warm male baritone · vokal: belirtilmedi\n'
         'Önerilen söz: (bunu kullanma) gece ve yol')


class LyricsVocalTests(SunoBase):
    def upload(self, name, content):
        return self.fx.asset(name, content)

    def open_stage(self, goal=GOAL, stage=STAGE, since=''):
        with atolye.database() as db:
            return suno_music.from_stage(db, atolye.asset_root(), self.work, 'b' * 32, stage, goal=goal, since=since)

    def test_lyrics_are_owner_text_verbatim_never_model_text(self):
        self.assertEqual(suno_music.lyrics_from_text(GOAL), LYRICS)
        self.assertEqual(suno_music.lyrics_from_text('yap\n```\nbir\n  iki\n```'), 'bir\n  iki')
        self.assertEqual(suno_music.lyrics_from_text('Söz yok, yalnız tarz: folk'), '')
        self.connect()
        opened = self.open_stage()
        self.assertEqual(len(opened), 1)
        self.assertEqual((opened[0]['state'], opened[0]['vocal'], opened[0]['lyrics_source']), ('bekliyor', 'suno', 'talimat'))
        self.assertEqual(self.open_stage(), [])  # aynı teslim için bir kez
        fake = FakeSuno()
        self.run_jobs(fake)
        sent = next(c for c in fake.calls if c[0] == 'create_song')[1]
        self.assertEqual(sent['lyrics'], LYRICS)
        self.assertNotIn('gece ve yol', json.dumps(sent, ensure_ascii=False))
        self.assertEqual(sent['style'], 'slow acoustic guitar, soft piano, warm male baritone')
        with atolye.database() as db:
            db.execute("UPDATE suno_jobs SET lyrics=lyrics||'x',state='bekliyor' WHERE id=?", (opened[0]['id'],))
        self.run_jobs(FakeSuno())
        self.assertIn('birebir', self.state(opened[0]['id'])['note'])

    def test_missing_lyrics_asks_then_lyrics_file_resumes(self):
        self.connect()
        opened = self.open_stage(goal='Eşik’in şarkısını üret.')
        self.assertEqual((opened[0]['state'], opened[0]['reason']), ('soru', 'soz'))
        self.assertIn('Sözü ben yazmam', opened[0]['note'])
        self.upload('Eşik söz.txt', ('\ufeff' + LYRICS + '\n').encode())
        row = self.state(opened[0]['id'])
        self.assertEqual((row['state'], row['lyrics'], row['lyrics_source']), ('bekliyor', LYRICS, 'dosya: Eşik söz.txt'))

    def test_vocal_rule_recording_given_ask_if_ready_else_suno(self):
        self.connect()
        with atolye.database() as db:
            self.assertEqual(suno_music.decide_vocal(db, self.work, GOAL, '')[0], 'suno')
            self.assertEqual(suno_music.decide_vocal(db, self.work, 'enstrümantal olsun', '')[0], 'enstrumantal')
        rec = self.upload('ses örneği.m4a', b'\x00\x00\x00\x18ftypM4A ' + b'\x00' * 400)
        with atolye.database() as db:
            vocal, voice, options = suno_music.decide_vocal(db, self.work, GOAL, '')
            self.assertEqual((vocal, [o['id'] for o in options]), ('sor', [rec, 'suno']))
            self.assertEqual(suno_music.decide_vocal(db, self.work, GOAL + '\nvokali Suno söylesin', '')[0], 'suno')
            self.assertEqual(suno_music.decide_vocal(db, self.work, 'ses örneği.m4a ile söyle', '')[:2], ('kendi', rec))
            self.assertEqual(suno_music.decide_vocal(db, self.work, GOAL, '', since='2000-01-01')[:2], ('kendi', rec))
        opened = self.open_stage()
        self.assertEqual((opened[0]['state'], opened[0]['reason']), ('soru', 'vokal'))
        self.assertEqual(opened[0]['lyrics'], LYRICS)
        # cevap: kaydım → kayıttan başla; araç yalnız genel URL alıyor → Suno'da elle (gerekçesiyle)
        self.fx.api('/api/suno', {'action': 'answer', 'id': opened[0]['id'], 'choice': rec})
        row = self.state(opened[0]['id'])
        self.assertEqual((row['state'], row['kind'], row['vocal'], row['voice_asset']), ('bekliyor', 'kayittan', 'kendi', rec))
        self.run_jobs(FakeSuno())
        row = self.state(opened[0]['id'])
        self.assertEqual(row['state'], 'elle')
        self.assertIn('eşlenemedi', row['note'])
        # elle görevin sonucu esere gelince işe bağlanır; Geri al yalnız bağı çözer, dosya kalır
        song = self.upload('Eşik (Suno).mp3', MP3)
        row = self.state(opened[0]['id'])
        self.assertEqual((row['state'], row['assets'][0]['asset'], row['assets'][0]['owner']), ('tamam', song, True))
        self.fx.api('/api/suno', {'action': 'undo', 'id': opened[0]['id']})
        self.assertEqual(self.state(opened[0]['id'])['state'], 'elle')
        self.assertTrue((atolye.asset_root() / song).exists())

    def test_stage_rule_reaches_musician_prompt_and_forbids_writing_lyrics(self):
        import atelier_hierarchy
        with atolye.database() as db:
            prompt = atelier_hierarchy._specialist_prompt(db, self.work, {'room': 'Müzisyen', 'agent': 'Müzisyen', 'title': 'Müzik',
                                                                          'focus': 'aranje'}, 'şarkıyı üret', 0, 1, root=atolye.asset_root())
        self.assertIn('SUNO →', prompt)
        self.assertIn('Söz YAZMA', prompt)
        parsed = suno_music.parse_stage('SUNO → işlem: bölüm değiştir · kaynak: Eşik.mp3 · aralık: 0:45-1:10\n'
                                        'SUNO → işlem: yeniden aranje · tarz: string quartet')
        self.assertEqual([(p['kind'], p['params']) for p in parsed], [('bolum', {'start': 45.0, 'end': 70.0}), ('cover', {})])


class ChainVoiceTests(SunoBase):
    """Silsileyle haber: dikkat isteyen an Meczup sohbetine Meczup'un ağzından, odasıyla, bir kez düşer."""

    def test_attention_reaches_meczup_chat_once_with_room(self):
        import chain_voice
        self.connect()
        job = self.job()
        self.run_jobs(FakeSuno(status_rounds=1))
        chat = self.fx.api('/api/meczup-sohbet')
        notices = [t for t in chat['turns'] if t['mode'] == 'bildirim']
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]['message'], '')
        self.assertTrue(notices[0]['answer'].startswith('Müzik Atölyesi bildirdi · '))
        self.assertIn('2 sürüm üretti; dinleyip beğendiğini seçmeni bekliyorum. Kararın kartta', notices[0]['answer'])
        with atolye.database() as db:
            self.assertEqual(chain_voice.sync(db), 0)  # aynı haber ikinci kez yazılmaz
        # sahibin kendi seçimi haber üretmez
        suno_music.choose(atolye.database, atolye.asset_root(), job['id'], 'c1', caller=FakeSuno(), http=http_ok)
        with atolye.database() as db:
            self.assertEqual(chain_voice.sync(db), 0)
        # S9: bildirim ekranda kalır ama modele giden sohbet geçmişine girmez (gerçek sohbetin yerini kaplamaz)
        import meczup_dialogue
        with atolye.database() as db:
            turns = meczup_dialogue._turns(db)
        self.assertFalse(any('bildirdi ·' in t['answer'] for t in turns))
