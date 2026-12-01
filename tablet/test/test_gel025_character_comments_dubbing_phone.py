"""GEL-025 tests (K9, K11, K12, K14):
- K9 living Meczup character: holidays/6 Şubat, specialist router vs core triad + 3x specialist suggestion, post approval
- K9 live comment sync: routine fan praise auto-replied by Meczup vs question/sensitive queued for owner + live send
- K11 global strategy: poetry/song -> subtitle_only; İz ve Gölge -> dub_and_subtitle + real WAV dubbing via Gemini TTS
- K12 flexible 1..N speakers: 1-speaker solo Meczup auto-roughcut & kurgu_webm_archive verification
- K14 remote phone companion: persistent phone_remote_url, /api/telefon-ozet, /api/telefon-karar, /api/telefon-talimat
"""
import base64
import hashlib
import json
import struct
import unittest
import urllib.request
import wave
from io import BytesIO
from unittest.mock import patch

import atolye
import character_engine
import community_sync
import dubbing_studio
import kurgu_webm_archive
import personal_runtime
import test_workflow_operations as fixtures
from test_gel022 import identity
from test_gel024_living_atelier import make_speech_with_silence_wav


from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class Gel025CharacterCommentsDubbingPhoneTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_k9_living_character_routing_triad_and_3x_specialist_proposal(self):
        # 1. Built-in special days include 6 Şubat & national/cultural days
        overview = self.fx.api('/api/karakter-akisi')
        titles = [d['title'] for d in overview['special_days']]
        self.assertTrue(any('6 Şubat' in t for t in titles))

        # 2. Dedicated specialist routing (music -> Müzisyen; macro -> Makro Analist)
        music_post = self.fx.api('/api/karakter-akisi', {
            'action': 'generate',
            'topic': 'Yeni şarkı beste ve gitar armonisi üzerine kısa not',
            'platform': 'x',
        })['post']
        self.assertEqual(music_post['room'], 'Müzisyen')
        self.assertEqual(music_post['used_core_triad'], 0)

        econ_post = self.fx.api('/api/karakter-akisi', {
            'action': 'generate',
            'topic': 'Faiz ve enflasyon verileri sonrası piyasa gözlemi',
            'platform': 'x',
        })['post']
        self.assertEqual(econ_post['room'], 'finance')
        self.assertEqual(econ_post['used_core_triad'], 0)

        # 3. Uncovered domain (astronomi / uzay) -> Core Triad (Gündem Editörü + Araştırmacı + Yazar)
        #    and on 3rd recurrence Meczup proposes adding a dedicated specialist!
        for i in range(3):
            res = self.fx.api('/api/karakter-akisi', {
                'action': 'generate',
                'topic': f'Uzay teleskobu ve galaksi gözlemi #{i+1}',
                'platform': 'x',
            })
            self.assertEqual(res['post']['used_core_triad'], 1)
            self.assertIn('Gündem Editörü', res['post']['agent'])

        after = self.fx.api('/api/karakter-akisi')
        proposed = [s for s in after['specialist_suggestions'] if s['state'] == 'proposed']
        self.assertGreaterEqual(len(proposed), 1)
        sug = proposed[0]
        self.assertGreaterEqual(sug['count'], 3)

        # Owner approves the new specialist suggestion
        dec = self.fx.api('/api/karakter-akisi', {
            'action': 'specialist_decision',
            'id': sug['id'],
            'decision': 'accepted',
        })
        self.assertEqual(dec['state'], 'accepted')

        # 4. Sensitive / political post ALWAYS goes to owner approval (never banned)
        self.fx.api('/api/otonomi-kurallari', {'action': 'policy', 'auto_publish_routine_posts': True})
        sens = self.fx.api('/api/karakter-akisi', {
            'action': 'generate',
            'topic': '6 Şubat depremi anması ve dayanışma çağrısı',
            'platform': 'instagram',
        })['post']
        self.assertEqual(sens['state'], 'pending_approval')
        self.assertEqual(sens['approval_tier'], 'owner')

    def test_k9_live_comments_routine_auto_reply_vs_sensitive_owner_queue(self):
        # Enable K4 Ek B routine comment Meczup auto-reply
        self.fx.api('/api/otonomi-kurallari', {
            'action': 'policy',
            'auto_reply_routine_comments': True,
            'require_owner_political_sensitive': True,
        })
        self.fx.api('/api/sosyal-hesaplar', {
            'action': 'save', 'provider': 'youtube', 'account_id': 'UC_COMM_1',
            'label': 'Meczup YT', 'is_primary': True,
            'access_token': 'yt-tok-comm', 'expires_in': 3600,
        })

        sent_live = []

        def fake_send(provider, account_id, token, remote_comment_id, reply_text, **kwargs):
            sent_live.append((provider, remote_comment_id, reply_text))
            return 'reply_remote_99'

        with patch.object(community_sync, 'send_remote_reply', side_effect=fake_send):
            ing = self.fx.api('/api/yorum-otomasyon', {
                'action': 'ingest',
                'platform': 'youtube',
                'account_id': 'UC_COMM_1',
                'send_live': True,
                'items': [
                    {'id': 'c_routine_1', 'author': 'Ali', 'body': 'Harika olmuş, emeğinize sağlık!'},
                    {'id': 'c_question_2', 'author': 'Ayşe', 'body': 'Yeni kitap ne zaman çıkıyor ve hangi yayınevi?'},
                    {'id': 'c_sensitive_3', 'author': 'Mehmet', 'body': 'Bu seçim ve siyaset gündeminde ne düşünüyorsun?'},
                ],
            })
        self.assertEqual(len(ing['auto_replied']), 1)
        self.assertEqual(len(ing['pending_approval']), 2)
        self.assertEqual(len(sent_live), 1)
        self.assertEqual(sent_live[0][1], 'c_routine_1')

        # Owner approves one of the pending comments with custom reply
        pending = self.fx.api('/api/yorum-otomasyon?state=pending_approval')['comments']
        self.assertEqual(len(pending), 2)
        with patch.object(community_sync, 'send_remote_reply', side_effect=fake_send):
            approved = self.fx.api('/api/yorum-otomasyon', {
                'action': 'decide',
                'id': pending[0]['id'],
                'decision': 'approve',
                'reply_text': 'Çok yakında Meczup Atölye duyurusuyla paylaşacağız, teşekkürler!',
                'send_live': True,
            })
        self.assertEqual(approved['state'], 'replied')
        self.assertEqual(len(sent_live), 2)

    def test_k11_global_strategy_and_gemini_tts_dubbing_wav(self):
        # Poetry/song work -> subtitle_only (pure Turkish voice + multilingual subtitles)
        esik = self.fx.api('/api/eser', {
            'title': 'Eşik (Şiir ve Şarkı)',
            'kind': 'Şarkı',
            'rooms': ['Redaktör', 'Müzisyen', 'Kurgu'],
        })['id']
        esik_dub = self.fx.api('/api/dublaj?work=' + esik)
        self.assertEqual(esik_dub['recommended']['strategy'], 'subtitle_only')

        # İz ve Gölge conversational series -> dub_and_subtitle!
        iz = self.fx.api('/api/eser', {
            'title': 'İz ve Gölge · Bölüm 1',
            'kind': 'Video',
            'rooms': ['Redaktör', 'Müzisyen', 'Kurgu'],
        })['id']
        iz_dub = self.fx.api('/api/dublaj?work=' + iz)
        self.assertEqual(iz_dub['recommended']['strategy'], 'dub_and_subtitle')

        # Generate real 16-bit PCM WAV dubbing track via mocked Gemini TTS
        fake_pcm = struct.pack('<' + 'h' * 2400, *([1200] * 2400))  # 0.1s @ 24kHz
        fake_wav_tuple = dubbing_studio._pcm_to_wav_bytes(fake_pcm, sample_rate=24000)
        with patch.object(atolye, 'API_KEY', 'AIza-tts-test'), \
             patch.object(dubbing_studio, '_gemini_tts_request', return_value=fake_wav_tuple):
            created = self.fx.api('/api/dublaj', {
                'work': iz,
                'language': 'en',
                'voice_name': 'Orus',
                'text': 'Welcome to Trace and Shadow, episode one.',
            })
        self.assertEqual(created['state'], 'ready')
        self.assertTrue(created['asset_id'])
        wav_path = atolye.asset_root() / created['asset_id']
        self.assertTrue(wav_path.is_file())
        with wave.open(str(wav_path), 'rb') as w:
            self.assertEqual(w.getnchannels(), 1)
            self.assertEqual(w.getsampwidth(), 2)
            self.assertEqual(w.getframerate(), 24000)

    def test_k12_single_speaker_solo_meczup_roughcut(self):
        work = self.fx.work
        wav_bytes = make_speech_with_silence_wav()
        asset = self.fx.asset('meczup-solo.wav', wav_bytes)

        res = self.fx.api('/api/ajan-kurgu03', {
            'work': work,
            'sources': [{'speaker': 'Meczup', 'asset': asset}],
            'auto_plan': True,
            'trim_silences': True,
            'request_id': identity(),
        })
        self.assertEqual(res['report']['status'], 'Hazır')
        self.assertGreaterEqual(len(res['report']['segments']), 1)
        # Verify kurgu_webm_archive accepts the 1-speaker solo roughcut cleanly!
        with atolye.database() as db:
            src = kurgu_webm_archive.source(db, atolye.asset_root(), work, res['id'])
        self.assertEqual(src['run'], res['id'])
        self.assertIn('Meczup', src['speakers'])

    def test_k14_persistent_remote_phone_url_and_unified_phone_companion(self):
        # 1. Save persistent remote phone URL (Tailscale/HTTPS) and verify restart survival
        saved_url = self.fx.api('/api/telefon-uzak', {'remote_url': 'https://matepad.tailnet.ts.net'})
        self.assertEqual(saved_url['remote'], 'https://matepad.tailnet.ts.net/telefon')
        atolye.PHONE_REMOTE_URL = ''
        atolye.initialize()
        self.assertEqual(atolye.PHONE_REMOTE_URL, 'https://matepad.tailnet.ts.net/telefon')

        # 2. Pair a phone session directly and start a PhoneHandler server on loopback
        phone_code = 'AbCdEfGhIjKlMnOpQrStUvWxYz0123456789_-abcde'  # 43 chars
        with atolye.database() as db:
            db.execute('DELETE FROM phone_session')
            db.execute('INSERT INTO phone_session VALUES(?)', (hashlib.sha256(phone_code.encode()).hexdigest(),))

        phone_server = atolye.ThreadingHTTPServer(('127.0.0.1', 0), atolye.PhoneHandler)
        phone_port = phone_server.server_address[1]
        import http.client
        import threading
        t = threading.Thread(target=phone_server.serve_forever, daemon=True)
        t.start()

        def phone_api(path, body=None):
            conn = http.client.HTTPConnection('127.0.0.1', phone_port, timeout=5)
            headers = {'Authorization': 'Bearer ' + phone_code, 'X-Meczup-Device': 'phone'}
            payload = None
            method = 'GET'
            if body is not None:
                method = 'POST'
                headers['Content-Type'] = 'application/json'
                payload = json.dumps(body).encode('utf-8')
            try:
                conn.request(method, path, body=payload, headers=headers)
                resp = conn.getresponse()
                raw = resp.read().decode('utf-8')
                self.assertEqual(resp.status, 200, f'Phone {method} {path} -> {resp.status}: {raw}')
                return json.loads(raw)
            finally:
                conn.close()

        try:
            # Create a character post pending owner approval
            post = self.fx.api('/api/karakter-akisi', {
                'action': 'generate',
                'topic': 'Yeni edebiyat akşamı duyurusu',
                'platform': 'x',
            })['post']

            # Phone launches an instruction remotely via /api/telefon-talimat!
            launched = phone_api('/api/telefon-talimat', {
                'work': self.fx.work,
                'route': 'room',
                'target_room': 'Redaktör',
                'goal': 'Kısa akşam şiir notu hazırla.',
            })
            self.assertEqual(launched['supervisor'], 'Yazı Atölyesi')
            for _ in range(8):
                step = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='test-phone-k14')
                if isinstance(step, dict) and step.get('kind') in ('idle', 'awaiting_owner_approval'):
                    break

            # Phone fetches unified inbox /api/telefon-ozet
            summary = phone_api('/api/telefon-ozet')
            self.assertGreaterEqual(len(summary['hierarchy_approvals']), 1)
            self.assertGreaterEqual(len(summary['character_posts']), 1)

            # Phone approves BOTH the character post AND the hierarchy package via /api/telefon-karar!
            dec_post = phone_api('/api/telefon-karar', {
                'kind': 'character_post', 'id': post['id'], 'decision': 'approve',
            })
            self.assertEqual(dec_post['state'], 'approved')

            dec_chain = phone_api('/api/telefon-karar', {
                'kind': 'hierarchy', 'work': launched['work'], 'chain': launched['id'],
                'decision': 'approve', 'confirmed': True,
            })
            self.assertEqual(dec_chain['state'], 'approved')
        finally:
            phone_server.shutdown()
            phone_server.server_close()


if __name__ == '__main__':
    unittest.main()
