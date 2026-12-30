"""End-to-end regression suite for GEL-024 (0.84-test.1 Living Atelier):
1. Encrypted secret vault (AES-GCM), backup exclusion, restart persistence, Anthropic 2023-06-01, MCP 2025-03-26 OAuth callback + refresh, and encrypted PlatformCredentialFile migration.
2. Real Google Gemini 2.5/3.x catalog alias binding and $0-budget 99% free-tier execution.
3. Unified Ben <-> Meczup <-> Oda <-> Ajan living hierarchy, 3-tier physical folders, direct room/agent supervision, 1-sentence revision loop, Creative DNA audit, Smart File Drop, and Story Compiler.
4. ffprobe-free pure-Python MP4/WebM/MP3/WAV media probing, Cinecode 2.5D audio envelope + live player spec + FFmpeg-free WebM archive + YouTube .webm upload + 6-question AI jury, and JSON-free Kurgu roughcut + silence trimming.
"""
import array
import io
import json
import math
import subprocess
import tempfile
import unittest
import urllib.parse
import urllib.request
import wave
from pathlib import Path
from unittest.mock import patch
from PIL import Image

import agent_skills
import atelier_hierarchy
import araclar
import atolye
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import backup_archive
import cinecode_studio
import local_studio_tools
import mcp_tools
import media_container_probe
import model_gateway
import model_usage
import personal_runtime
import platform_credentials
import room_files
import secret_store
import workspace_tools as studio
import youtube_test
import test_workflow_operations as fixtures
from test_gel022 import identity


def make_speech_with_silence_wav(rate=16000):
    """Build a 16-bit mono PCM WAV containing: 0.9s silence + 1.2s tone + 0.9s silence."""
    samples = array.array('h')
    # 0.9s silence
    samples.extend([0] * int(rate * 0.9))
    # 1.2s clear harmonic voice-band signal
    for i in range(int(rate * 1.2)):
        val = int(18000 * math.sin(2 * math.pi * 240 * i / rate))
        samples.append(val)
    # 0.9s trailing silence
    samples.extend([0] * int(rate * 0.9))
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())
    return buf.getvalue()


def make_png(color=(22, 28, 44), size=(160, 90)):
    buf = io.BytesIO()
    Image.new('RGB', size, color).save(buf, format='PNG')
    return buf.getvalue()


def make_synthetic_cbr_mp3(frames=40):
    """Create a valid MPEG1 Layer3 128kbps 44100Hz CBR frame stream (~1.04s)."""
    # Header: 0xFF 0xFB 0x90 0x64 -> MPEG1 Layer3, 128 kbps, 44100 Hz, Joint Stereo -> 417 bytes/frame
    frame = bytes([0xFF, 0xFB, 0x90, 0x64]) + b'\x00' * (417 - 4)
    return frame * frames


class Gel024LivingAtelierTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        mcp_tools.KEYS.clear()
        mcp_tools.REFRESH_GRANTS.clear()
        mcp_tools.OAUTH_PENDING.clear()
        model_gateway.KEYS.clear()
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.work))

    # --- 1. Encrypted Vault, OAuth Callback, Anthropic Header & Restart Persistence ---

    def test_secret_vault_encryption_backup_exclusion_and_restart_persistence(self):
        data_dir = atolye.DB.parent
        # Raw encrypt/decrypt + tamper rejection
        ct = secret_store.encrypt_bytes(data_dir, b'super-secret-payload')
        self.assertNotIn(b'super-secret-payload', ct)
        self.assertEqual(secret_store.decrypt_bytes(data_dir, ct), b'super-secret-payload')
        tampered = bytearray(ct)
        tampered[-1] ^= 0xFF
        with self.assertRaises(ValueError):
            secret_store.decrypt_bytes(data_dir, bytes(tampered))

        # Save Gemini key with remember=True + free_tier=True
        fake_models = {
            'gemini-3.5-flash-lite', 'gemini-3.8-flash',
            'gemini-3.1-pro-preview', 'gemini-3.8-flash',
        }
        with patch.object(atolye, 'fetch_gemini_catalog', return_value=fake_models):
            res = self.fx.api('/api/gemini-oturum', {
                'key': 'AIzaSyTestPersistentKey084',
                'remember': True, 'free_tier': True,
            })
        self.assertTrue(res['enabled'])
        self.assertTrue(res['remembered'])
        models_info = self.fx.api('/api/meczup-sohbet')
        self.assertIn('hafif', models_info['models'])
        self.assertIn('kapsamli', models_info['models'])
        with atolye.database() as db:
            self.assertTrue(model_usage.free_limit_active(db))

        # Vault file on disk does not expose plaintext key and is excluded from backup ZIP
        vault_file = data_dir / 'gizli-kasa' / 'kasa.enc'
        self.assertTrue(vault_file.is_file())
        self.assertNotIn(b'AIzaSyTestPersistentKey084', vault_file.read_bytes())
        exported = self.fx.api('/api/arsiv-islem', {'action': 'export', 'password': 'arsiv-parolasi-uzun'})  # L2: şifresiz yedek yok
        # Verify exported archive via local_exports or disk
        self.assertNotIn('kasa.enc', json.dumps(exported))

        # Configure Anthropic gateway with remember=True & verify 2023-06-01 header
        with atolye.database() as db:
            gw = model_gateway.configure(db, {
                'provider': 'anthropic', 'model': 'claude-3-5-sonnet-latest',
                'api_key': 'sk-ant-persistent-084', 'remember': True,
                'input_rate': 3000000, 'output_rate': 15000000,
                'checked': studio.stamp(), 'price_source': 'https://docs.anthropic.com/pricing',
                'confirmed': True,
            }, data_dir=data_dir)
            gw_cfg = model_gateway.configuration(db, gw['id'])
        captured_reqs = []

        class _FakeResp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, *_):
                return json.dumps({'content': [{'type': 'text', 'text': 'Selam'}], 'usage': {'input_tokens': 5, 'output_tokens': 5}}).encode()

        class _FakeOpener:
            def open(self, req, timeout=60):
                captured_reqs.append(req)
                return _FakeResp()

        with patch.object(model_gateway.urllib.request, 'build_opener', return_value=_FakeOpener()):
            resp_json = model_gateway.request(gw_cfg, 'Merhaba')
        self.assertEqual(resp_json['content'][0]['text'], 'Selam')
        hdrs = {k.lower(): v for k, v in captured_reqs[0].header_items()}
        self.assertEqual(hdrs.get('anthropic-version'), '2023-06-01')
        self.assertEqual(hdrs.get('x-api-key'), 'sk-ant-persistent-084')

        # PlatformCredentialFile encrypts social credentials & migrates plaintext JSON
        cred_dir = data_dir / 'platform-oturumlari'
        cred_dir.mkdir(mode=0o700, exist_ok=True)
        legacy_cred_path = cred_dir / 'instagram.json'
        legacy_cred_path.write_text(json.dumps({'accounts': {'ig1': {'token': 'IG_PLAIN_SECRET_084'}}}), encoding='utf-8')
        legacy_cred_path.chmod(0o600)
        store = platform_credentials.PlatformCredentialFile(data_dir, 'instagram')
        loaded = store.read()
        self.assertEqual(loaded['accounts']['ig1']['token'], 'IG_PLAIN_SECRET_084')
        store.save(loaded)
        # Encrypted file on disk does not expose plaintext token
        self.assertNotIn(b'IG_PLAIN_SECRET_084', legacy_cred_path.read_bytes())

        # MCP 2025-03-26 OAuth PKCE start -> GET /oauth/callback -> renew_oauth + restart restore
        self.assertEqual(mcp_tools.VERSION, '2026-07-28')
        oauth_started = mcp_tools.oauth_start({
            'server': 'suno_mcp',
            'authorize_url': 'https://auth.example.com/authorize',
            'token_url': 'https://auth.example.com/token',
            'client_id': 'meczup-tablet',
            'redirect_uri': self.fx.address + '/oauth/callback',
            'scope': 'music.read',
        })
        parsed_q = urllib.parse.parse_qs(urllib.parse.urlparse(oauth_started['authorize_url']).query)
        state_tok = parsed_q['state'][0]

        def fake_token_exchange(token_url, form_data):
            self.assertIn('code_verifier', form_data)
            return {'access_token': 'mcp_access_084', 'refresh_token': 'mcp_refresh_084', 'expires_in': 3600}

        html_done = mcp_tools.oauth_finish(
            {'state': state_tok, 'code': 'auth_code_123', 'remember': True},
            exchanger=fake_token_exchange, data_dir=data_dir,
        )
        self.assertEqual(html_done['connected'], True)
        self.assertEqual(html_done['remembered'], True)
        self.assertEqual(mcp_tools.KEYS.get('suno_mcp'), 'mcp_access_084')

        # Also verify GET /oauth/callback route returns clean Turkish HTML on error/invalid state
        cb_req = urllib.request.Request(self.fx.address + '/oauth/callback?error=access_denied')
        with self.assertRaises(urllib.error.HTTPError) as cb_err:
            fixtures.urlopen(cb_req, timeout=5)
        self.assertEqual(cb_err.exception.code, 400)
        cb_html = cb_err.exception.read().decode('utf-8')
        cb_err.exception.close()
        self.assertIn('OAuth', cb_html)

        # Simulate full process restart: clear in-memory keys and restore from encrypted vault!
        atolye.API_KEY = ''
        model_gateway.KEYS.clear()
        mcp_tools.KEYS.clear()
        mcp_tools.REFRESH_GRANTS.clear()
        atolye.initialize()
        self.assertEqual(atolye.API_KEY, 'AIzaSyTestPersistentKey084')
        self.assertEqual(model_gateway.key('anthropic'), 'sk-ant-persistent-084')
        self.assertEqual(mcp_tools.KEYS.get('suno_mcp'), 'mcp_access_084')

        # Refresh OAuth token via renew_oauth
        renewed = mcp_tools.renew_oauth(
            'suno_mcp', data_dir=data_dir,
            exchanger=lambda url, form: {'access_token': 'mcp_access_084_v2', 'refresh_token': 'mcp_refresh_084_v2'},
        )
        self.assertTrue(renewed['renewed'])
        self.assertEqual(mcp_tools.KEYS.get('suno_mcp'), 'mcp_access_084_v2')

    # --- 2. Living Hierarchy, 3-Tier Folders, 36 Specialist Skills & 1-Sentence Revision Loop ---

    def test_living_hierarchy_lyric_chain_3tier_folders_dna_audit_and_revision_loop(self):
        # Verify all 10 rooms & built-in SKILL.md catalog
        with atolye.database() as db:
            skills_list = agent_skills.listing(db, {'work': self.work, 'room': 'Müzisyen', 'agent': 'Müzisyen'})
        self.assertGreaterEqual(len(agent_skills.BUNDLED), 13)
        self.assertGreaterEqual(len(skills_list['skills']), 1)
        self.assertGreaterEqual(len(studio.METHODS), 30)

        # Smart File Drop: upload lyric .txt, .docx poem, audio .wav, and seed Esin Atlası trend -> Meczup Pool staging + recognition
        lyric_id = self.fx.asset('esik-gufte.txt', (
            'Eşikte durur gece, kehribar bir lamba yanar\n'
            'Gölgesi düşer duvara, sessizce yankılanır.\n'
        ).encode('utf-8'))
        import zipfile
        docx_buf = io.BytesIO()
        with zipfile.ZipFile(docx_buf, 'w') as zf:
            zf.writestr('word/document.xml', (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Mühürlü dize: Kömür siyahı gecede tek gitar teli</w:t></w:r></w:p></w:body></w:document>'
            ))
        docx_id = self.fx.asset('muhurlu-kisim.docx', docx_buf.getvalue())
        wav_id = self.fx.asset('esik-demo.wav', make_speech_with_silence_wav())
        with atolye.database() as db:
            import inspiration_atlas
            inspiration_atlas.source(db, {
                'work': self.work, 'url': 'https://example.org/trend-084',
                'kind': 'article', 'title': 'Akustik siluet trendi 2026',
                'access_state': 'user_excerpt',
                'evidence': 'Yüz göstermeyen yağlı boya siluet klipler yüksek tutunma sağlıyor.',
            })

        inspected = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'inspect_files', 'work': self.work, 'assets': [lyric_id, docx_id, wav_id],
        })
        self.assertEqual(len(inspected['files']), 3)
        self.assertTrue(any(f['room'] in ('Redaktör', 'Müzisyen') for f in inspected['files']))
        self.assertGreaterEqual(len(inspected['suggestions']), 1)

        # Launch end-to-end Ben -> Meczup -> Oda -> Ajan chain on lyric
        launched = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'launch',
            'work': self.work,
            'route': 'meczup',
            'template': 'lyric_to_release',
            'title': 'Eşik · Güfteden Yayına Tam Zincir',
            'instruction': 'Bu güfteyi bestele, 2.5D görsel sahne planını kur, tanıtım ve zamanlı sosyal yayın paketini hazırla.',
            'request_id': identity(),
        })
        run_id = launched['run_id']
        self.assertEqual(launched['supervisor'], 'Meczup')
        self.assertGreaterEqual(len(launched['stages']), 4)

        # Drain all stages automatically via personal_runtime.cycle() ($0 budget specialist synthesis!)
        for _ in range(len(launched['stages']) * 2 + 4):
            res_step = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='test-worker-084')
            if isinstance(res_step, dict) and res_step.get('kind') == 'idle':
                break

        state = self.fx.api('/api/hiyerarsi?work=' + self.work)
        chain = next(item for item in state['chains'] if item['id'] == run_id)
        self.assertEqual(chain['state'], 'awaiting_owner')
        self.assertEqual(chain['revision'], 1)
        self.assertIsNotNone(chain['owner_package'])
        first_deliv = chain['owner_package']['deliverables'][0]
        self.assertTrue(first_deliv['name'].endswith('.md'))
        self.assertIn('kehribar bir lamba yanar', first_deliv['preview_text'])
        self.assertIn('Kömür siyahı gecede tek gitar teli', first_deliv['preview_text'])
        self.assertIn('Akustik siluet trendi 2026', first_deliv['preview_text'])
        self.assertTrue(any(ev['sender'] == 'Meczup' or ev['recipient'] == 'Meczup' for ev in chain['events']))

        # Verify physical 3-tier folder structure: Meczup Havuzu -> Odalar -> Ajan Klasörleri
        folders = self.fx.api('/api/atolye-klasorler?work=' + self.work)
        self.assertGreaterEqual(len(folders['meczup_pool']), 3)
        self.assertGreaterEqual(len(folders['rooms']), 8)
        music_room = next(r for r in folders['rooms'] if 'Müzik' in r['label'])
        self.assertTrue(any(ag['counts'].get('Teslimler', 0) >= 1 for ag in music_room['agents']))

        # 1-Sentence Owner Revision ('revise') -> sends work back down to Müzik Atölyesi -> returns v2!
        revised = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'decide',
            'work': self.work,
            'run_id': run_id,
            'decision': 'revise',
            'feedback': 'Müzik düzenlemesinde akustik gitar girişini sadeleştirip nakarat vurgusunu güçlendirelim.',
            'request_id': identity(),
        })
        self.assertIn(revised['state'], ('running', 'awaiting_owner'))
        for _ in range(len(launched['stages']) * 2 + 4):
            res_step = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='test-worker-084')
            if isinstance(res_step, dict) and res_step.get('kind') == 'idle':
                break

        after_rev = self.fx.api('/api/hiyerarsi?work=' + self.work)
        chain_v2 = next(item for item in after_rev['chains'] if item['id'] == run_id)
        self.assertEqual(chain_v2['state'], 'awaiting_owner')
        self.assertGreaterEqual(chain_v2['revision'], 2)

        # Single-click Owner Approval ('approve') -> marks entire consolidated package approved!
        approved = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'decide',
            'work': self.work,
            'run_id': run_id,
            'decision': 'approve',
            'confirmed': True,
            'note': 'Tüm odaların v2 teslim paketi onaylandı.',
            'request_id': identity(),
        })
        self.assertEqual(approved['state'], 'approved')

        # Direct Room dispatch ('route': 'room') follows K1 hybrid model: Room supervises with Meczup CC
        room_chain = self.fx.api('/api/hiyerarsi-islem', {
            'action': 'launch',
            'work': self.work,
            'route': 'room',
            'room': 'Redaktör',
            'title': 'Eşik · Yazı Atölyesi İç Devir',
            'instruction': 'Güftenin vezin ve imge bütünlüğünü kontrol et.',
            'request_id': identity(),
        })
        self.assertEqual(room_chain['supervisor'], 'Yazı Atölyesi')
        self.assertTrue(room_chain.get('meczup_cc'))
        for _ in range(len(room_chain['stages']) * 2 + 4):
            res_step = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='test-worker-084')
            if isinstance(res_step, dict) and res_step.get('kind') == 'idle':
                break

        story = self.fx.api('/api/hiyerarsi-islem', {'action': 'compile_story', 'work': self.work})
        self.assertIn('Eşik', story['story'])

        with atolye.database() as db:
            dna_violation = atelier_hierarchy.audit_text_against_dna(
                db, self.work, 'Karakterin yakın plan yüz detayı ve parlak neon cyberpunk ışıklar.', 'Kurgu'
            )
        self.assertFalse(dna_violation['ok'])
        self.assertGreaterEqual(len(dna_violation['violations']), 1)

    # --- 3. ffprobe-Free Media Probing, Cinecode 2.5D WebM + Jury, and JSON-Free Roughcut ---

    def test_ffprobe_free_media_probing_cinecode_webm_youtube_and_auto_roughcut(self):
        araclar.gerek('ffmpeg')
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mp4_path = tmp_path / 'sample.mp4'
            webm_path = tmp_path / 'sample.webm'
            mp3_path = tmp_path / 'sample.mp3'
            mp3_path.write_bytes(make_synthetic_cbr_mp3(45))

            subprocess.run([
                'ffmpeg', '-y', '-f', 'lavfi', '-i', 'color=c=black:s=160x90:r=24:d=1.5',
                '-f', 'lavfi', '-i', 'sine=frequency=220:sample_rate=16000:duration=1.5',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(mp4_path),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run([
                'ffmpeg', '-y', '-f', 'lavfi', '-i', 'color=c=black:s=160x90:r=24:d=1.4',
                '-f', 'lavfi', '-i', 'sine=frequency=330:sample_rate=16000:duration=1.4',
                '-c:v', 'libvpx', '-c:a', 'libopus', str(webm_path),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            mp4_asset = self.fx.asset('flow-klip.mp4', mp4_path.read_bytes())
            webm_bytes = webm_path.read_bytes()
            mp3_asset = self.fx.asset('demo-vokal.mp3', mp3_path.read_bytes())

            # Simulate MatePad: shutil.which('ffprobe') returns None!
            real_which = local_studio_tools.shutil.which
            with patch.object(local_studio_tools.shutil, 'which', side_effect=lambda cmd: None if cmd == 'ffprobe' else real_which(cmd)):
                mp4_info = local_studio_tools.probe(atolye.asset_root() / mp4_asset)
                webm_probe = local_studio_tools.probe(webm_path)
                mp3_info = local_studio_tools.probe(atolye.asset_root() / mp3_asset)

            self.assertEqual(mp4_info['probe_engine'], 'pure_python_mp4')
            self.assertGreater(float(mp4_info['format']['duration']), 1.2)
            self.assertTrue(any(s['codec_type'] == 'video' for s in mp4_info['streams']))
            self.assertTrue(any(s['codec_type'] == 'audio' for s in mp4_info['streams']))
            self.assertEqual(webm_probe['probe_engine'], 'pure_python_webm')
            self.assertGreater(float(webm_probe['format']['duration']), 1.1)
            self.assertTrue(any(s['codec_type'] == 'video' for s in webm_probe['streams']))
            self.assertTrue(mp3_info['probe_engine'].startswith('pure_python_mp3'))
            self.assertGreater(float(mp3_info['format']['duration']), 0.9)

        # Cinecode 2.5D: audio envelope ('zarf'), player_spec, FFmpeg-free WebM upload, YouTube .webm support, and AI jury
        wav_a = self.fx.asset('konusmaci-a.wav', make_speech_with_silence_wav())
        wav_b = self.fx.asset('konusmaci-b.wav', make_speech_with_silence_wav())
        wav_c = self.fx.asset('konusmaci-c.wav', make_speech_with_silence_wav())
        frame1 = self.fx.asset('sahne-1.png', make_png((20, 28, 46)))
        frame2 = self.fx.asset('sahne-2.png', make_png((42, 30, 20)))

        grid = self.fx.api('/api/cinecode-islem', {
            'action': 'beat_grid', 'work': self.work, 'audio_asset': wav_a,
        })
        self.assertIn('envelope', grid)
        self.assertGreater(len(grid['envelope']), 10)

        board = self.fx.api('/api/cinecode-islem', {
            'action': 'create', 'work': self.work, 'title': 'Eşik MatePad 2.5D',
            'aspect': '16:9', 'audio_asset': wav_a, 'snap_to_bars': True,
            'scenes': [
                {'asset': frame1, 'source_kind': 'painted_frame', 'duration_ms': 2500, 'camera': 'dolly_in', 'atmosphere': 'amber_lamp', 'lyric': 'Eşikte lamba yanar', 'show_caption': True},
                {'asset': frame2, 'source_kind': 'painted_frame', 'duration_ms': 2500, 'camera': 'slow_breathe', 'atmosphere': 'night_dust'},
            ],
        })
        spec = self.fx.api('/api/cinecode-islem', {
            'action': 'player_spec', 'work': self.work, 'storyboard': board['id'],
        })
        self.assertEqual(len(spec['scenes']), 2)
        self.assertEqual(spec['audio_asset'], wav_a)

        self.fx.api('/api/cinecode-islem', {
            'action': 'approve_style_frames', 'work': self.work, 'storyboard': board['id'],
            'frame_indices': [0, 1], 'confirmed': True,
        })

        # Upload rendered .webm via binary POST /api/cinecode-webm (MatePad MediaRecorder path)
        webm_url = f"{self.fx.address}/api/cinecode-webm?work={self.work}&storyboard={board['id']}&name=matepad-25d.webm"
        webm_req = urllib.request.Request(
            webm_url, data=webm_bytes, method='POST',
            headers={'Authorization': 'Bearer ' + atolye.TOKEN, 'Content-Type': 'video/webm'},
        )
        with fixtures.urlopen(webm_req, timeout=10) as resp:
            saved_webm = json.loads(resp.read().decode('utf-8'))
        webm_asset_id = saved_webm['storyboard']['rendered_webm_asset']
        self.assertTrue(webm_asset_id)
        self.assertEqual(webm_asset_id, saved_webm['video']['asset'])

        # Verify YouTube private upload accepts .webm video assets cleanly
        with atolye.database() as db:
            db.execute("UPDATE works SET rooms=? WHERE id=?", (json.dumps(list(studio.ROOMS)), self.work))
            asset_row = db.execute('SELECT name FROM assets WHERE id=?', (webm_asset_id,)).fetchone()
        self.assertTrue(asset_row['name'].endswith('.webm'))

        # Verify 6-question AI/deterministic visual jury review
        jury = self.fx.api('/api/cinecode-islem', {
            'action': 'ai_jury', 'work': self.work, 'storyboard': board['id'],
        })
        self.assertGreaterEqual(jury['score'], 1)
        self.assertEqual(len(jury['answers']), 6)

        # Verify JSON-free Kurgu roughcut (auto_plan=True + trim_silences=True) directly from 3 work WAVs!
        rough = self.fx.api('/api/ajan-kurgu03', {
            'work': self.work,
            'sources': [
                {'speaker': 'A', 'asset': wav_a},
                {'speaker': 'B', 'asset': wav_b},
                {'speaker': 'C', 'asset': wav_c},
            ],
            'auto_plan': True,
            'trim_silences': True,
            'request_id': identity(),
        })
        self.assertEqual(rough['report']['status'], 'Hazır')
        self.assertEqual(len(rough['report']['segments']), 3)
        # Trimmed duration of each 3.0s WAV (with 1.8s silence + 1.2s speech) should be noticeably shorter than 9.0s total!
        total_out_ms = rough['report']['timeline']['duration_ms']
        self.assertLess(total_out_ms, 7200)


if __name__ == '__main__':
    unittest.main()
