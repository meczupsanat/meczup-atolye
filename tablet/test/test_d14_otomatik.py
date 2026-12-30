"""D14: elle kalan adımların otomatiğe dönmesi (SON_HAL 8c)."""
import io
import json
import sys
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import test_esik_acceptance as esik
import atolye
import project_center


def scanned_pdf(pages):
    """Metin katmanı olmayan (taranmış gibi) PDF."""
    from pypdf import PdfWriter
    pdf = PdfWriter()
    for _ in range(pages):
        pdf.add_blank_page(width=300, height=300)
    out = io.BytesIO()
    pdf.write(out)
    return out.getvalue()


class ScannedPdfTests(unittest.TestCase):
    """D14(b): taranmış PDF elle metin istemez; sayfa sınırı yok, 20'şer sayfa Gemini ücretsiz katmanıyla okunur."""

    def setUp(self):
        self.e = esik.EsikAcceptanceTest()
        self.e.setUp()
        self.addCleanup(self.e.doCleanups)
        self.fx = self.e.fx
        self.work = self.e.work
        self.fx.api('/api/eser', {'id': self.work, 'title': 'Öbür kitap', 'kind': 'Kitap', 'rooms': ['Redaktör']})

    def action(self, **values):
        return self.fx.api('/api/proje-islem', {'work': self.work, 'action': 'import_document',
                                                'request_id': uuid.uuid4().hex, 'version': 0, 'title': 'Taslak',
                                                'author': 'Yazar', **values})

    def test_25_scanned_pages_are_read_in_two_free_calls_outside_the_transaction(self):
        identity = self.fx.asset('taslak.pdf', scanned_pdf(25))
        calls = []

        def ask(model, prompt, work='', subject='', purpose='', **kw):
            from pypdf import PdfReader
            import base64
            raw = base64.b64decode(kw['media_parts'][0]['inlineData']['data'])
            calls.append((model, purpose, len(PdfReader(io.BytesIO(raw)).pages), atolye.GEMINI_OUTPUT.limit))
            # İşlem dışında mı? Okuma sırasında başka bir yazma bekletilmemeli.
            with atolye.database() as db:
                db.execute('BEGIN IMMEDIATE')
                db.rollback()
            return 'Bölüm ' + purpose.split('s. ')[1]
        with patch.object(atolye, 'API_KEY', 'free'), patch.object(atolye, 'ask_gemini', ask), \
                patch.object(atolye, 'meczup_chat_model', return_value='gemini-hydrogen'):
            result = self.action(asset=identity, page_start=1, page_end=25)
        self.assertEqual([c[2] for c in calls], [20, 5])
        self.assertTrue(all(c[0] == 'gemini-hydrogen' and 'D14b' in c[1] and c[3] == 16000 for c in calls))
        self.assertEqual(result['source']['ocr'], {'model': 'gemini-hydrogen', 'pages': [1, 25]})
        self.assertEqual(result['source']['read_area'], list(range(1, 26)))
        self.assertFalse(result['source']['partial'])
        hub = self.fx.api('/api/proje-merkez?work=' + self.work)
        self.assertIn('Bölüm 1–20', json.dumps(hub, ensure_ascii=False))
        self.assertIsNone(getattr(atolye.GEMINI_OUTPUT, 'limit', None))
        self.assertEqual(project_center.SCANNED, {})

    def test_without_key_one_line_and_text_layer_pdf_makes_no_call(self):
        identity = self.fx.asset('taslak.pdf', scanned_pdf(2))
        with patch.object(atolye, 'API_KEY', ''):
            with self.assertRaises(HTTPError) as raised:
                self.action(asset=identity, page_start=1, page_end=2)
        self.assertIn('Gemini anahtarını ekleyip', json.load(raised.exception)['error'])
        with patch.object(atolye, 'API_KEY', 'free'), patch.object(project_center, 'pdf_text_layer',
                                                                     return_value=['Metin katmanı']), \
                patch.object(atolye, 'ask_gemini', side_effect=AssertionError('çağrılmamalı')):
            self.assertIsNone(atolye.scanned_pdf_text({'work': self.work, 'asset': identity,
                                                       'page_start': 1, 'page_end': 2}))

    def test_bad_range_is_refused(self):
        identity = self.fx.asset('taslak.pdf', scanned_pdf(3))
        with self.assertRaises(HTTPError) as raised:
            self.action(asset=identity, page_start=2, page_end=9)
        self.assertIn('1–3', json.load(raised.exception)['error'])


PRICING_PAGE = """<html><body><h2>Gemini 4 Xenon</h2><p><code>gemini-4-xenon</code></p>
<table><tr><td>Input price</td><td>Free of charge</td><td>$2.00, prompts &lt;= 200k</td></tr>
<tr><td>Output price (including thinking tokens)</td><td>Free of charge</td><td>$10.00</td></tr></table>
<h2>Gemini 4 Neon</h2><p><code>gemini-4-neon</code></p>
<table><tr><td>Input price</td><td>$3.00</td></tr><tr><td>Output price</td><td>$15.00</td></tr></table>
<h2>Gemini 3.5 Flash-Lite</h2><code>gemini-3.5-flash-lite</code><p>Input price $0.35 Output price $2.50</p>
<script>var x="gemini-9-fake input $1 output $1";</script></body></html>"""


class PriceWatchTests(unittest.TestCase):
    """D14(c): yeni model fiyatı elle yazılmaz; resmî sayfa okunur, fark varsa Bugün'de "Kaydedeyim mi?"."""

    def setUp(self):
        import tempfile
        import model_usage
        import workspace_tools as studio
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.live = {'gemini-4-xenon', 'gemini-4-neon', 'gemini-3.5-flash-lite', 'gemini-4-hydrogen'}
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='free-key',
                                         GEMINI_CATALOG=set(self.live)))
        self.addCleanup(model_usage.OVERRIDES.clear)
        atolye.initialize()

    def test_parse_reads_paid_standard_prices_and_ignores_scripts(self):
        import price_watch
        self.assertEqual(price_watch.parse(PRICING_PAGE), {'gemini-4-xenon': (200.0, 1000.0),
                                                           'gemini-4-neon': (300.0, 1500.0),
                                                           'gemini-3.5-flash-lite': (35.0, 250.0)})

    def test_difference_is_asked_once_saved_on_yes_and_used_by_the_budget(self):
        import desk_overview
        import model_usage
        from datetime import datetime, timedelta, timezone
        now = datetime(2026, 12, 7, 9, tzinfo=timezone.utc)
        fetch = lambda: PRICING_PAGE
        offers = atolye.price_watch_tick(now, fetch)
        self.assertEqual(len(offers), 2)  # Xenon yeni, Flash-Lite girişi farklı; Neon aynı → sorulmaz
        self.assertEqual(atolye.price_watch_tick(now + timedelta(hours=2), fetch), [], 'günde bir')
        with atolye.database() as db:
            import model_catalog
            lines = model_catalog.brief(db, self.live, model_usage.price_verified)
        texts = [l['text'] for l in lines]
        xenon = next(l for l in lines if l.get('kind') == 'price_offer' and l['model'] == 'gemini-4-xenon')
        self.assertIn('giriş 2,00 $ / çıkış 10,00 $', xenon['text'])
        self.assertIn('bende fiyatı yok', xenon['text'])
        self.assertFalse(any('gemini-4-xenon' in t and 'fiyatı doğrulanmadı' in t for t in texts), 'tek satır')
        lite = next(l for l in lines if l.get('kind') == 'price_offer' and l['model'] == 'gemini-3.5-flash-lite')
        self.assertIn('bende 0,30 $ / 2,50 $', lite['text'])
        self.assertIsNone(model_usage._known('gemini-4-xenon'))
        # Kaydet → bütçe hesabına hemen girer; Hayır → aynı fiyat bir daha sorulmaz.
        with atolye.database() as db:
            import price_watch
            db.execute('BEGIN IMMEDIATE')
            price_watch.accept(db, xenon['id'])
            db.commit()
            model_catalog.dismiss(db, lite['id'])
            db.commit()
        self.assertEqual(model_usage.rate_for('gemini-4-xenon'), (200.0, 1000.0))
        self.assertTrue(model_usage.price_verified('gemini-4-xenon'))
        self.assertEqual(atolye.price_watch_tick(now + timedelta(days=8), fetch), [])
        model_usage.OVERRIDES.clear()
        atolye.initialize()  # yeniden açılışta onaylı fiyat yüklenir
        self.assertEqual(model_usage.rate_for('gemini-4-xenon'), (200.0, 1000.0))

    def test_unreadable_page_is_silent(self):
        from datetime import datetime, timezone
        def broken():
            raise OSError('ağ yok')
        self.assertEqual(atolye.price_watch_tick(datetime(2026, 12, 7, tzinfo=timezone.utc), broken), [])
        self.assertEqual(atolye.price_watch_tick(datetime(2026, 12, 7, tzinfo=timezone.utc), lambda: '<html></html>'), [])


class SunoShrinkTests(unittest.TestCase):
    """D14(d): Suno'ya 20 MB üstü kayıt "elle yükle" değil; istasyon küçültür, Suno işi kendiliğinden sürer."""

    def setUp(self):
        import test_workflow_operations as fixtures
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work

    def test_big_recording_opens_station_shrink_and_resumes_with_small_file(self):
        import music_room
        import suno_music
        import mp4_station
        with atolye.database() as db:
            job = suno_music.create(db, work=self.work, title='Eşik', style='akustik', lyrics='Söz',
                                    lyrics_source='talimat', kind='kayittan', vocal='kendi')
        rec = self.fx.asset('kayıt.wav', b'RIFF' + bytes(2048))
        path = atolye.asset_root() / rec
        with open(path, 'r+b') as handle:  # 20 MB'ı aşan seyrek dosya
            handle.truncate(suno_music.SUNO_UPLOAD_LIMIT + 1)
        with atolye.database() as db:
            db.execute('UPDATE suno_jobs SET voice_asset=? WHERE id=?', (rec, job['id']))
            db.execute('UPDATE assets SET size=? WHERE id=?', (suno_music.SUNO_UPLOAD_LIMIT + 1, rec))
            row = suno_music._row(db, job['id'])
        cmap = {'caps': {'kayittan': {'tool': 'up', 'fields': {'audio': 'audio'}, 'missing': [], 'unmapped_required': []}}}
        with patch.object(suno_music, 'usable', return_value=True), \
                patch.object(suno_music, '_asset_b64', side_effect=AssertionError('büyük dosya gönderilmemeli')):
            suno_music._start(atolye.database, atolye.asset_root(), {'tools': [{'name': 'up'}]}, cmap, row,
                              caller=None, http=None, sleep=lambda s: None)
            suno_music._start(atolye.database, atolye.asset_root(), {'tools': [{'name': 'up'}]}, cmap, row,
                              caller=None, http=None, sleep=lambda s: None)  # ikinci kez: yeni iş açılmaz
        with atolye.database() as db:
            row = suno_music._row(db, job['id'])
            ops = [music_room.item(r) for r in db.execute('SELECT * FROM music_ops')]
            self.assertEqual(row['state'], 'kucultuluyor')
            self.assertIn('istasyon küçültecek', row['note'])
            self.assertEqual(len(ops), 1)
            self.assertEqual(ops[0]['ops'], [{'op': 'kucult', 'kbps': 96, 'suno': job['id']}])
            self.assertEqual(ops[0]['source_asset'], rec)
            self.assertNotIn(job['id'], suno_music.pending_ids(atolye.database))
            # Tablette FFmpeg yok → istasyona; çıktı adı MP3
            with patch.object(music_room, 'ffmpeg_here', return_value=False):
                music_room.dispatch(db, atolye.asset_root())
            station = db.execute('SELECT spec FROM mp4_station_jobs').fetchone()
            self.assertIsNotNone(station, [dict(r) for r in db.execute('SELECT state,note FROM music_ops')])
            self.assertTrue(json.loads(station[0])['args']['name'].endswith('· Suno için.mp3'))
        small = self.fx.asset('kayıt · Suno için.mp3', b'ID3' + bytes(4096))
        with atolye.database() as db:
            music_room.finish(db, ops[0]['id'], [{'asset': small, 'name': 'kayıt · Suno için.mp3', 'bytes': 4099}])
            row = suno_music._row(db, job['id'])
        self.assertEqual((row['state'], row['voice_asset']), ('bekliyor', small))
        self.assertIn('küçültüldü', row['note'])

    def test_shrink_command_is_mono_mp3_and_really_encodes(self):
        import shutil
        import subprocess
        import tempfile
        import music_room
        args = music_room.command('in.wav', 'out.mp3', [{'op': 'kucult', 'kbps': 96, 'suno': 'x'}])
        self.assertEqual(args[-9:], ['-ac', '1', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '96k', 'out.mp3'])
        with self.assertRaises(ValueError):
            music_room.validate_ops([{'op': 'kucult', 'kbps': 999}])
        if not shutil.which('ffmpeg'):
            self.skipTest('ffmpeg yok')
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'in.wav'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=f=440:d=3', '-ac', '2', '-ar', '48000',
                            str(src)], check=True)
            out = Path(tmp) / 'out.mp3'
            subprocess.run(music_room.command(src, out, [{'op': 'kucult', 'kbps': 96, 'suno': 'x'}]), check=True)
            self.assertLess(out.stat().st_size, src.stat().st_size / 5)


class McpOperationTests(unittest.TestCase):
    """D14(e): "dış araç · elle çalıştır, sonucu kaydet" yerine bağlı MCP aracı onaydan sonra kendisi çalışır."""

    def setUp(self):
        import test_workflow_operations as fixtures
        import mcp_tools
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        tool = {'name': 'generate_video', 'description': 'Make a clip',
                'inputSchema': {'type': 'object', 'properties': {'prompt': {'type': 'string'}}, 'required': ['prompt']}}
        with atolye.database() as db:
            mcp_tools._store_server(db, 'higgs', 'Higgsfield', 'https://mcp.higgsfield.example/mcp', [tool], [], 'none',
                                    True, 'Kurgu', 'Video Kurgucusu', 'Kendi hesabım', '')

    def test_owner_approves_once_then_atolye_runs_and_records_the_file(self):
        import base64
        import mcp_tools
        job = self.fx.job()
        op = self.fx.api('/api/ekip-islem', {'job': job, 'name': 'Klip', 'mode': 'mcp', 'tool': '', 'paid': True,
                                             'estimate': '', 'currency': 'kredi', 'server': 'higgs',
                                             'mcp_tool': 'generate_video', 'arguments': {'prompt': 'eşik, gece'}})['id']
        calls = []

        def authorized(server, url, method, params, requester=None):
            calls.append((server, method, params['name'], params['arguments']))
            return {'content': [{'type': 'text', 'text': 'hazır'},
                                {'type': 'video', 'mimeType': 'video/mp4', 'name': 'klip',
                                 'data': base64.b64encode(b'\x00\x00\x00\x18ftypmp42' + bytes(64)).decode()}]}
        with patch.object(mcp_tools, 'authorized', authorized):
            with self.assertRaises(HTTPError):  # ücretli: önizleyip onaylamadan çalışmaz
                self.fx.start(op)
            result = self.fx.start(op, approve=True)
        self.assertEqual(result['state'], 'Tamamlandı')
        self.assertEqual(calls, [('higgs', 'tools/call', 'generate_video', {'prompt': 'eşik, gece'})])
        with atolye.database() as db:
            row = db.execute('SELECT * FROM workflow_operations WHERE id=?', (op,)).fetchone()
            name = db.execute('SELECT name FROM assets WHERE id=?', (row['asset'],)).fetchone()[0]
        self.assertEqual((row['state'], row['tool']), ('Tamamlandı', 'MCP · Higgsfield / generate_video'))
        self.assertTrue(name.endswith('.mp4'))

    def test_bad_arguments_or_unknown_tool_are_refused_and_tool_error_is_one_attempt(self):
        import mcp_tools
        job = self.fx.job()
        base = {'job': job, 'name': 'Klip', 'mode': 'mcp', 'tool': '', 'paid': False, 'estimate': '', 'currency': ''}
        for bad in ({'server': 'higgs', 'mcp_tool': 'yok', 'arguments': {}},
                    {'server': 'higgs', 'mcp_tool': 'generate_video', 'arguments': {}},
                    {'server': 'yok', 'mcp_tool': 'generate_video', 'arguments': {'prompt': 'x'}}):
            self.fx.rejected('/api/ekip-islem', {**base, **bad})
        op = self.fx.api('/api/ekip-islem', {**base, 'server': 'higgs', 'mcp_tool': 'generate_video',
                                             'arguments': {'prompt': 'x'}})['id']
        with patch.object(mcp_tools, 'authorized', return_value={'isError': True, 'content': []}):
            result = self.fx.start(op)
        self.assertEqual(result['state'], 'Hata')
        with atolye.database() as db:
            import workflow_operations
            self.assertEqual(workflow_operations.mcp_candidates(db, 'Higgsfield klip')[0]['tool'], 'generate_video')
            self.assertEqual(workflow_operations.mcp_candidates(db, 'Runway'), [])


class GithubDraftTests(unittest.TestCase):
    """D14(f): hata ve kabul taslakları sınırlı belirteçle tek dokunuşta GitHub Issues'a."""

    def setUp(self):
        import test_workflow_operations as fixtures
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def test_connect_send_error_draft_and_token_stays_out_of_database(self):
        import error_log
        import github_issues
        self.assertFalse(self.fx.api('/api/github-taslak')['connected'])
        self.fx.rejected('/api/github-taslak', {'action': 'connect', 'repo': 'meczupsanat/meczup-atolye', 'token': 'parola'})
        token = 'github_pat_' + 'A1' * 20
        state = self.fx.api('/api/github-taslak', {'action': 'connect', 'repo': 'meczupsanat/meczup-atolye', 'token': token})
        self.assertEqual((state['connected'], state['repo']), (True, 'meczupsanat/meczup-atolye'))
        self.assertNotIn('token', state)
        with atolye.database() as db:
            identity = error_log.record_client(db, {'message': 'Kurgu sekmesi açılmadı', 'screen': 'Kurgu'}, phone=False)
        posts = []

        def requester(url, tok, payload):
            posts.append((url, tok, payload))
            return {'html_url': 'https://github.com/meczupsanat/meczup-atolye/issues/77', 'number': 77}
        result = atolye.github_send({'action': 'send', 'kind': 'hata', 'id': identity}, requester=requester)
        self.assertEqual(result['number'], 77)
        self.assertEqual(posts[0][0], 'https://api.github.com/repos/meczupsanat/meczup-atolye/issues')
        self.assertEqual(posts[0][1], token)
        self.assertTrue(posts[0][2]['title'].startswith('[Hata]'))
        self.assertEqual(posts[0][2]['labels'], ['atolye-taslak'])
        raw = (Path(atolye.DB)).read_bytes()
        self.assertNotIn(token.encode(), raw, 'belirteç veritabanına girmez')
        self.fx.api('/api/github-taslak', {'action': 'forget'})
        with atolye.database() as db:  # aynı hata ikinci kez gitmez (Tur 5b); bağlı değilken yeni hata denenir
            other = atolye.error_log.record(db, origin='web', message='Başka hata', stack='b.js:2')
        with self.assertRaisesRegex(ValueError, 'GitHub bağlı değil'):
            atolye.github_send({'action': 'send', 'kind': 'hata', 'id': other}, requester=requester)

    def test_bad_answer_is_reported(self):
        import github_issues
        token = 'github_pat_' + 'B2' * 20
        github_issues.configure(atolye.DB.parent, {'repo': 'a/b', 'token': token})
        with self.assertRaisesRegex(ValueError, 'gönderilmemiş olabilir'):
            github_issues.send(atolye.DB.parent, 'x', 'y', requester=lambda *a: {})


if __name__ == '__main__':
    unittest.main()
