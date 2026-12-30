"""Regression tests for Painted-Frame + Cinecode 2.5D engine (beat grid, 2-frame
pre-approval, deterministic WebView HTML preview, atomic .part FFmpeg MP4 with
-14 LUFS, 6-question independent visual jury) and Generic OAuth + Production MCP."""
import array
import base64
import io
import json
import math
import unittest
import wave
from PIL import Image

import araclar
import atolye
import cinecode_studio
import mcp_tools
import project_center
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_gel022 import identity


def synthetic_beat_wav(bpm=120, seconds=6, rate=16000):
    """Create a real 16-bit PCM WAV with crisp rhythmic pulses at a known BPM."""
    total = rate * seconds
    beat_samples = int(rate * 60.0 / bpm)
    samples = array.array('h')
    for i in range(total):
        pos = i % beat_samples
        env = math.exp(-pos / (rate * 0.04))
        tone = math.sin(2 * math.pi * 220 * i / rate) * 0.8 * env
        samples.append(max(-32000, min(32000, int(tone * 30000))))
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())
    return buf.getvalue()


def synthetic_png(color=(18, 26, 48), size=(160, 90)):
    buf = io.BytesIO()
    Image.new('RGB', size, color).save(buf, format='PNG')
    return buf.getvalue()


class CinecodeAndMcpProductionTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        mcp_tools.KEYS.clear()
        mcp_tools.OAUTH_PENDING.clear()
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.work))
        self.wav = self.fx.asset('esik-ritim.wav', synthetic_beat_wav(bpm=120, seconds=4))
        self.frame1 = self.fx.asset('oda-bos.png', synthetic_png((16, 22, 40)))
        self.frame2 = self.fx.asset('oda-meczup.png', synthetic_png((34, 24, 18)))

    def test_beat_grid_detects_bpm_bars_and_aligns_lyrics(self):
        grid = self.fx.api('/api/cinecode-islem', {
            'action': 'beat_grid', 'work': self.work, 'audio_asset': self.wav,
            'lyrics': ['Eşikte kalıyorum', 'Kendime yabancıyım', 'O benden uzaklaşır']
        })
        self.assertGreaterEqual(grid['bpm'], 105)
        self.assertLessEqual(grid['bpm'], 135)
        self.assertGreaterEqual(len(grid['bars']), 1)
        self.assertEqual(len(grid['lyrics']), 3)
        self.assertEqual(grid['lyrics'][0]['text'], 'Eşikte kalıyorum')

    def test_painted_frame_25d_requires_two_frame_approval_builds_html_and_atomic_mp4(self):
        araclar.gerek('ffmpeg')
        board = self.fx.api('/api/cinecode-islem', {
            'action': 'create', 'work': self.work, 'title': 'Eşik 2.5D Deneme',
            'aspect': '16:9', 'fps': 24, 'audio_asset': self.wav, 'snap_to_bars': True,
            'loudness_profile': 'music',
            'scenes': [
                {'asset': self.frame1, 'duration_ms': 2000, 'camera': 'dolly_in', 'atmosphere': 'amber_lamp', 'lyric': 'Eşikte kalıyorum </script>', 'show_caption': True},
                {'asset': self.frame2, 'duration_ms': 2000, 'camera': 'pan_right', 'atmosphere': 'night_dust', 'transition': 'crossfade'},
            ]
        })
        self.assertFalse(board['style_frames_approved'])
        # Blocked before 2-frame pre-approval!
        self.assertIn('2 örnek sahne', self.fx.rejected('/api/cinecode-islem', {
            'action': 'preview_html', 'work': self.work, 'storyboard': board['id']
        }))
        self.assertIn('2 örnek sahne', self.fx.rejected('/api/cinecode-islem', {
            'action': 'render_mp4', 'work': self.work, 'storyboard': board['id']
        }))
        # Approving only 1 frame when 2 scenes exist is rejected.
        self.assertIn('en az 2', self.fx.rejected('/api/cinecode-islem', {
            'action': 'approve_style_frames', 'work': self.work, 'storyboard': board['id'],
            'frame_indices': [0], 'confirmed': True
        }))
        approved = self.fx.api('/api/cinecode-islem', {
            'action': 'approve_style_frames', 'work': self.work, 'storyboard': board['id'],
            'frame_indices': [0, 1], 'confirmed': True, 'note': 'Kömür siyahı ve amber ışık dokusu uygun.'
        })
        self.assertTrue(approved['style_frames_approved'])
        # M17-c2: tarz onayıyla 2.5D önizleme kendiliğinden üretilir (yerel, sıfır kredi).
        self.assertTrue(approved['preview_html_asset'])
        auto_html = (atolye.asset_root() / approved['preview_html_asset']).read_text(encoding='utf-8')
        self.assertIn('<canvas id="stage"', auto_html)

        # Deterministic self-contained HTML preview (zero video API credit, zero external CDN, XSS-safe JSON).
        html_out = self.fx.api('/api/cinecode-islem', {
            'action': 'preview_html', 'work': self.work, 'storyboard': board['id']
        })
        html_bytes = (atolye.asset_root() / html_out['preview']['asset']).read_text(encoding='utf-8')
        self.assertIn('<canvas id="stage"', html_bytes)
        self.assertIn('data:image/png;base64,', html_bytes)
        self.assertIn('Eşikte kalıyorum <\\/script>', html_bytes)
        self.assertEqual(html_bytes.count('</script>'), 1)
        self.assertNotIn('https://cdn', html_bytes)

        # Real FFmpeg atomic .part MP4 render with -14 LUFS loudness normalization and pan drift.
        mp4_out = self.fx.api('/api/cinecode-islem', {
            'action': 'render_mp4', 'work': self.work, 'storyboard': board['id']
        })
        self.assertTrue(mp4_out['atomic_write'])
        self.assertEqual(mp4_out['loudness_target']['target_lufs'], -14.0)
        streams = {s['codec_type'] for s in mp4_out['probe']['streams']}
        self.assertEqual(streams, {'video', 'audio'})

    def test_six_question_independent_visual_jury_and_fix_selection(self):
        board = self.fx.api('/api/cinecode-islem', {
            'action': 'create', 'work': self.work, 'title': 'Jüri Testi',
            'scenes': [{'asset': self.frame1, 'duration_ms': 3000, 'camera': 'still_hold'}]
        })
        answers = {
            'hook': {'timecode': '00:00.5', 'note': 'İlk 2 saniyede lamba yanıp sönerek dikkat çekiyor.'},
            'hero_moment': {'timecode': '00:02.0', 'note': 'Siluetin masaya eğildiği an sahnenin zirvesi.'},
            'generic': {'timecode': '00:01.0', 'note': 'Şablon veya yapay stok kare görünmüyor.'},
            'weakest_five_seconds': {'timecode': '00:02.5', 'note': 'Son 0.5 saniye biraz fazla sabit kalıyor.'},
            'sound_on_picture': {'timecode': '00:01.5', 'note': 'Geçiş gitar vuruşuna denk geliyor.'},
            'words': {'timecode': '00:00.0', 'note': 'Yapay kokan klişe metin yok.'},
        }
        # >3 fixes rejected.
        self.assertIn('en fazla 3', self.fx.rejected('/api/cinecode-islem', {
            'action': 'jury_review', 'work': self.work, 'storyboard': board['id'],
            'reviewer': 'Görsel Jüri', 'answers': answers, 'score': 7,
            'fixes': [{'timecode': '00:01', 'change': 'c' + str(i)} for i in range(4)]
        }))
        rev = self.fx.api('/api/cinecode-islem', {
            'action': 'jury_review', 'work': self.work, 'storyboard': board['id'],
            'reviewer': 'Görsel Jüri', 'answers': answers, 'score': 7,
            'fixes': [
                {'timecode': '00:02.5', 'change': 'Yakınlaşma hızını %4 artır.', 'impact': 'ritim'},
                {'timecode': '00:00.5', 'change': 'Amber lamba parlaklığını hafifçe aç.', 'impact': 'kanca'},
            ]
        })
        self.assertEqual(rev['score'], 7)
        chosen = self.fx.api('/api/cinecode-islem', {
            'action': 'select_jury_fixes', 'work': self.work, 'review': rev['id'], 'fix_ids': [2]
        })
        self.assertEqual(chosen['selected_fixes'], [2])
        self.assertEqual(len(chosen['chosen_items']), 1)

    def test_generic_oauth_production_mcp_suno_preset_and_auto_media_import(self):
        listed = self.fx.api('/api/mcp-araclari')
        self.assertTrue(any(p['id'] == 'suno_official' and p['endpoint'] == 'https://api.suno.com/mcp' for p in listed['presets']))

        # OAuth PKCE start + finish stores token strictly in memory (never in SQLite).
        started = self.fx.api('/api/mcp-araclari', {
            'action': 'oauth_start', 'server': 'suno_srv_1',
            'authorize_url': 'https://suno.com/oauth/authorize',
            'token_url': 'https://api.suno.com/oauth/token',
            'client_id': 'meczup-local', 'redirect_uri': 'http://127.0.0.1:8765/oauth/mcp'
        })
        self.assertIn('code_challenge_method=S256', started['authorize_url'])
        finished = mcp_tools.oauth_finish(
            {'state': started['state'], 'code': 'demo-auth-code'},
            exchanger=lambda url, form: {'access_token': 'suno-ephemeral-token', 'token_type': 'Bearer'}
        )
        self.assertTrue(finished['connected'])
        self.assertEqual(mcp_tools.KEYS.get('suno_srv_1'), 'suno-ephemeral-token')

        # Configure production MCP tool scoped strictly to Müzik room.
        calls = []
        fake_wav = synthetic_beat_wav(bpm=100, seconds=1)
        def fake_requester(url, method, params, secret):
            calls.append((method, secret, params))
            if method == 'tools/list':
                return {'tools': [{
                    'name': 'generate_song',
                    'description': 'Suno şarkı taslağı üret',
                    'annotations': {'readOnlyHint': False},
                    'inputSchema': {
                        'type': 'object',
                        'properties': {'prompt': {'type': 'string', 'maxLength': 500}},
                        'required': ['prompt']
                    }
                }]}
            return {'content': [
                {'type': 'text', 'text': 'Şarkı üretildi.'},
                {'type': 'audio', 'mimeType': 'audio/wav', 'name': 'esik-suno-taslak.wav',
                 'data': base64.b64encode(fake_wav).decode('ascii')}
            ]}

        with atolye.database() as db:
            # Without allow_production, non-readOnly tools are excluded!
            ro = mcp_tools.discover({'endpoint': 'https://api.suno.com/mcp', 'id': 'suno_srv_1', 'confirmed': True}, fake_requester)
            self.assertEqual(ro['tools'], [])
            cfg = mcp_tools.configure(db, {
                'id': 'suno_srv_1', 'name': 'Suno Resmî MCP', 'endpoint': 'https://api.suno.com/mcp',
                'auth_mode': 'oauth', 'allow_production': True, 'room': 'Müzisyen', 'agent': 'Müzisyen',
                'rights_note': 'Suno Pro ticari hak notu.', 'confirmed': True, 'tools': ['generate_song']
            }, fake_requester)
            self.assertTrue(cfg['allow_production'])
            self.assertEqual(cfg['room'], 'Müzisyen')
            # Secret token must never appear in SQLite!
            raw_row = json.dumps(dict(db.execute('SELECT * FROM mcp_tool_servers WHERE id=?', ('suno_srv_1',)).fetchone()))
            self.assertNotIn('suno-ephemeral-token', raw_row)

            # Wrong room rejected!
            with self.assertRaises(ValueError):
                mcp_tools.preview(db, {
                    'request_id': identity(), 'work': self.work, 'server': 'suno_srv_1',
                    'tool': 'generate_song', 'room': 'Kurgu', 'arguments': {'prompt': 'Eşik akustik'}
                }, atolye.TOKEN)

            req_id = identity()
            prev = mcp_tools.preview(db, {
                'request_id': req_id, 'work': self.work, 'server': 'suno_srv_1',
                'tool': 'generate_song', 'estimated_credits': 10, 'arguments': {'prompt': 'Eşik akustik gitar'}
            }, atolye.TOKEN)
            self.assertEqual(prev['mode'], 'production')

        # Execute with explicit confirmation; returned WAV is auto-imported into work files and replay makes no 2nd call!
        res = mcp_tools.call(atolye.database, atolye.asset_root(), {
            'request_id': req_id, 'work': self.work, 'server': 'suno_srv_1',
            'tool': 'generate_song', 'estimated_credits': 10, 'mode': 'production',
            'arguments': {'prompt': 'Eşik akustik gitar'}, 'approval': prev['approval'], 'confirmed': True
        }, atolye.TOKEN, fake_requester)
        self.assertEqual(len(res['imported_media']), 1)
        self.assertEqual(res['imported_media'][0]['mime'], 'audio/wav')
        imported_bytes = (atolye.asset_root() / res['imported_media'][0]['asset']).read_bytes()
        self.assertEqual(imported_bytes, fake_wav)
        call_count = sum(1 for c in calls if c[0] == 'tools/call')
        self.assertEqual(call_count, 1)

        # Replay with same request_id must NOT trigger a second external call!
        replay = mcp_tools.call(atolye.database, atolye.asset_root(), {
            'request_id': req_id, 'work': self.work, 'server': 'suno_srv_1',
            'tool': 'generate_song', 'estimated_credits': 10, 'mode': 'production',
            'arguments': {'prompt': 'Eşik akustik gitar'}, 'approval': prev['approval'], 'confirmed': True
        }, atolye.TOKEN, fake_requester)
        self.assertEqual(sum(1 for c in calls if c[0] == 'tools/call'), 1)
        self.assertEqual(replay['imported_media'][0]['asset'], res['imported_media'][0]['asset'])

        # Backup restore must safely pause MCP production permission.
        import backup_archive
        backup_archive.pause_external(atolye.DB)
        with atolye.database() as db:
            allow_after = db.execute('SELECT allow_production FROM mcp_tool_servers WHERE id=?', ('suno_srv_1',)).fetchone()[0]
        self.assertEqual(allow_after, 0)


if __name__ == '__main__':
    unittest.main()
