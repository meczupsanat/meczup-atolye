"""GEL-025 tests (K6, K10, K17):
- Persistent connect-once default remember=True for Gemini, social accounts, model gateways, MCP
- Gemini catalog disk cache & K6 live Gemini Pro default (never fictional 3.8-flash)
- Multi-account social registry + room binding + 1-click OAuth2 PKCE + /oauth/callback + auto-refresh + Meta 60-day renewal
- Google Reports reusing connected YouTube OAuth token automatically
- Local open-source LLM (Ollama / local_openai) zero-cost gateway
"""
import io
import json
import unittest
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import atolye
import model_catalog
import google_reports
import model_gateway
import secret_store
import social_accounts
import test_workflow_operations as fixtures


def _reset_atolye_globals():
    with atolye.GEMINI_CATALOG_LOCK:
        atolye.API_KEY = ''
        atolye.GEMINI_CATALOG = None
        atolye.GEMINI_REMEMBERED = False
        atolye.API_KEY_PAID = ''
        atolye.GEMINI_PAID_REMEMBERED = False
    atolye.autonomy_policy.set_paid_gemini(False)
    with atolye.X_LOCK:
        atolye.X_TOKEN = ''
        atolye.X_ACCOUNT = None
        atolye.X_GRANT = None
        atolye.X_REMEMBERED = False
    with atolye.YOUTUBE._lock:
        atolye.YOUTUBE._token = ''
        atolye.YOUTUBE._account = None
        atolye.YOUTUBE._grant = None
    with atolye.SOCIAL._lock:
        atolye.SOCIAL._sessions.clear()
        atolye.SOCIAL._remembered.clear()
    atolye.PHONE_REMOTE_URL = ''
    model_gateway.KEYS.clear()
    social_accounts.OAUTH_PENDING.clear()


class Gel025PersistentAndMultiAccountTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(model_catalog.set_catalog, None)
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_gemini_remember_default_catalog_disk_cache_and_pro_default(self):
        pages = [
            {'models': [
                {'name': 'models/gemini-2.5-pro', 'supportedGenerationMethods': ['generateContent']},
                {'name': 'models/gemini-2.5-flash', 'supportedGenerationMethods': ['generateContent']},
                {'name': 'models/gemini-2.5-flash-lite', 'supportedGenerationMethods': ['generateContent']},
            ]}
        ]
        # K17: omitting remember defaults to True!
        with patch.object(atolye.urllib.request, 'urlopen',
                          side_effect=[io.BytesIO(json.dumps(p).encode()) for p in pages]):
            res = self.fx.api('/api/gemini-oturum', {'key': 'AIza-gel025-persistent'})
        self.assertTrue(res['enabled'])
        self.assertTrue(res['remembered'])
        self.assertEqual(atolye.live_default_gemini_model(prefer_pro=True), 'gemini-2.5-pro')
        self.assertTrue((atolye.DB.parent / 'gemini-katalog.json').is_file())

        # Simulate full restart: clear memory globals and re-initialize
        atolye.API_KEY = ''
        atolye.GEMINI_CATALOG = None
        atolye.GEMINI_REMEMBERED = False
        atolye.initialize()
        self.assertEqual(atolye.API_KEY, 'AIza-gel025-persistent')
        self.assertTrue(atolye.GEMINI_REMEMBERED)
        self.assertIn('gemini-2.5-pro', atolye.GEMINI_CATALOG)
        self.assertEqual(atolye.live_default_gemini_model(prefer_pro=True), 'gemini-2.5-pro')

    def test_multi_account_room_binding_oauth_pkce_callback_and_auto_refresh(self):
        # 1. Start 1-click YouTube OAuth2 PKCE
        started = self.fx.api('/api/sosyal-hesaplar', {
            'action': 'oauth_start',
            'provider': 'youtube',
            'client_id': 'yt-client-025',
            'client_secret': 'yt-secret-025',
            'room': '',
            'is_primary': True,
        })
        self.assertIn('accounts.google.com', started['authorize_url'])
        self.assertTrue(social_accounts.has_pending_state(started['state']))

        # 2. Complete via /oauth/callback on loopback
        def fake_exchange(url, fields, headers=None):
            return {
                'access_token': 'ya29-initial-025',
                'refresh_token': '1//refresh-yt-025',
                'expires_in': 3600,
            }

        def fake_profile(url, token, params=None):
            return {'items': [{'id': 'UC_MECZUP_MAIN', 'snippet': {'title': 'Meczup Sanat', 'customUrl': '@meczupsanat'}}]}

        with patch.object(social_accounts, '_http_post_form', side_effect=fake_exchange), \
             patch.object(social_accounts, '_http_get_json', side_effect=fake_profile):
            import http.client
            parsed_addr = urllib.parse.urlsplit(self.fx.address)
            conn = http.client.HTTPConnection(parsed_addr.hostname, parsed_addr.port, timeout=5)
            try:
                conn.request('GET', '/oauth/callback?' + urllib.parse.urlencode({
                    'state': started['state'], 'code': 'auth-code-yt-025'
                }))
                resp = conn.getresponse()
                self.assertEqual(resp.status, 200)
                body = resp.read().decode('utf-8')
            finally:
                conn.close()
            self.assertIn('Meczup Sanat', body)

        # Primary YouTube account automatically synced into legacy YOUTUBE session!
        self.assertIsNotNone(atolye.YOUTUBE.account())
        self.assertEqual(atolye.YOUTUBE.account()['id'], 'UC_MECZUP_MAIN')

        # 3. Add multiple X accounts: primary Meczup + room-specific Müzik account (K10)
        main_x = self.fx.api('/api/sosyal-hesaplar', {
            'action': 'save', 'provider': 'x', 'account_id': 'x_main_1',
            'label': 'Meczup Ana X', 'handle': '@meczupsanat', 'room': '',
            'is_primary': True, 'access_token': 'x-tok-main',
            'refresh_token': 'x-ref-main', 'client_id': 'x-cid', 'expires_in': 60,
        })['account']
        music_x = self.fx.api('/api/sosyal-hesaplar', {
            'action': 'save', 'provider': 'x', 'account_id': 'x_music_2',
            'label': 'Meczup Müzik X', 'handle': '@meczupmuzik', 'room': 'Müzisyen',
            'is_primary': False, 'access_token': 'x-tok-music', 'expires_in': 3600,
        })['account']
        self.assertEqual(main_x['is_primary'], 1)
        self.assertEqual(music_x['room'], 'Müzisyen')

        with atolye.database() as db:
            resolved_music = social_accounts.resolve_account_for_room(db, 'x', 'Müzisyen')
            resolved_writing = social_accounts.resolve_account_for_room(db, 'x', 'Redaktör')
        self.assertEqual(resolved_music['account_id'], 'x_music_2')
        self.assertEqual(resolved_writing['account_id'], 'x_main_1')  # fallback to primary

        # 4. Auto-refresh due tokens + Meta 60-day fb_exchange_token renewal (K17)
        ig_acc = self.fx.api('/api/sosyal-hesaplar', {
            'action': 'save', 'provider': 'instagram', 'account_id': 'ig_main_1',
            'label': 'Meczup IG', 'handle': '@meczupsanat', 'page_id': '998877',
            'is_primary': True, 'access_token': 'ig-old-token',
            'client_id': 'meta-app-id', 'client_secret': 'meta-app-sec', 'expires_in': 60,
        })['account']
        soon = (datetime.now(timezone.utc) + timedelta(minutes=2)).isoformat()
        with atolye.database() as db:
            db.execute("UPDATE social_accounts SET token_expires_at=? WHERE id IN (?,?)",
                       (soon, main_x['id'], ig_acc['id']))

        def fake_renew(url, fields, headers=None):
            if 'x.com' in url:
                return {'access_token': 'x-tok-renewed', 'refresh_token': 'x-ref-2', 'expires_in': 7200}
            return {'access_token': 'ig-long-60d-token', 'expires_in': 5184000}

        with patch.object(social_accounts, '_http_post_form', side_effect=fake_renew):
            ref = self.fx.api('/api/sosyal-hesaplar', {'action': 'refresh_now'})
        self.assertGreaterEqual(ref['refreshed'], 2)

        with atolye.database() as db:
            x_tok, _ = social_accounts.get_valid_token(db, atolye.DB.parent, 'x', 'x_main_1')
            ig_tok, _ = social_accounts.get_valid_token(db, atolye.DB.parent, 'instagram', 'ig_main_1')
            self.assertEqual(x_tok, 'x-tok-renewed')
            self.assertEqual(ig_tok, 'ig-long-60d-token')

        # 5. Restart persistence restores primary social sessions automatically!
        with atolye.X_LOCK:
            atolye.X_TOKEN = ''
            atolye.X_ACCOUNT = None
        atolye.initialize()
        self.assertIsNotNone(atolye.x_account())
        self.assertEqual(atolye.x_account()['id'], 'x_main_1')

    def test_google_reports_reuses_connected_token_without_repasting(self):
        self.fx.api('/api/sosyal-hesaplar', {
            'action': 'save', 'provider': 'youtube', 'account_id': 'UC_RPT_1',
            'label': 'Meczup Kanal', 'is_primary': True,
            'access_token': 'ya29-saved-google-token', 'expires_in': 3600,
        })
        seen_tokens = []

        def fake_google_run(data, *, fallback_token=''):
            seen_tokens.append(fallback_token)
            return {'source': 'ga4', 'rows': [{'metric': 'views', 'value': 123}]}

        with patch.object(google_reports, 'run', side_effect=fake_google_run):
            out = self.fx.api('/api/google-rapor', {'source': 'ga4', 'property': '123456', 'token': ''})
        self.assertEqual(out['source'], 'ga4')
        self.assertEqual(seen_tokens, ['ya29-saved-google-token'])

    def test_local_openai_ollama_gateway_zero_cost_and_remember_default(self):
        created = self.fx.api('/api/model-baglantilari', {
            'provider': 'local_openai',
            'model': 'llama3.2',
            'endpoint_url': 'http://127.0.0.1:11434/v1',
            'input_rate': 0,
            'output_rate': 0,
            'max_tokens': 512,
            'price_source': 'https://ollama.com',
            'checked': datetime.now(timezone.utc).isoformat(timespec='seconds'),  # 30 günden eskisi bayat sayılır
            'confirmed': True,
        })
        with atolye.database() as db:
            cfg = model_gateway.configuration(db, created['id'])
        self.assertEqual(cfg['provider'], 'local_openai')
        self.assertEqual(cfg['endpoint_url'], 'http://127.0.0.1:11434/v1')

        fake_resp = io.BytesIO(json.dumps({
            'choices': [{'message': {'content': 'Yerel Ollama yanıtı hazır.'}}],
            'usage': {'prompt_tokens': 12, 'completion_tokens': 8},
        }).encode('utf-8'))
        with patch.object(urllib.request.OpenerDirector, 'open', return_value=fake_resp):
            reply = model_gateway.call(atolye.database, cfg['id'], 'Merhaba yerel model', subject='ollama-test-1')
        self.assertIn('Yerel Ollama yanıtı', reply)

    def test_k6_zero_token_rues_model_routing_meczup_pro_rooms_auto_and_direct_override(self):
        # S27: eski kuşak (2.5) listede dursa da en yeni kararlılar seçilir.
        live_catalog = {
            'gemini-3.1-pro-preview', 'gemini-2.5-pro',
            'gemini-3.8-flash', 'gemini-2.5-flash', 'gemini-3.5-flash-lite', 'gemini-3.5-flash-lite',
        }
        with patch.object(atolye, 'API_KEY', 'AIza-rues-live-test'), \
             patch.object(atolye, 'GEMINI_CATALOG', live_catalog):
            # 1. Strongest live Pro for Meczup
            self.assertEqual(atolye.live_default_gemini_model(prefer_pro=True), 'gemini-3.1-pro-preview')
            self.assertEqual(atolye.resolve_live_gemini_tier('standard'), 'gemini-3.8-flash')
            self.assertEqual(atolye.resolve_live_gemini_tier('cheap'), 'gemini-3.5-flash-lite')

            # 2. Deterministic 0-token stage routing (NEVER spends extra LLM tokens!)
            meczup_pick = atolye.choose_zero_token_stage_model('Meczup', 'Meczup', 'Yeni eser stratejisi kur')
            self.assertEqual(meczup_pick['tokens_for_routing'], 0)
            self.assertEqual(meczup_pick['model'], 'gemini-3.1-pro-preview')

            # Sahip kararı (5 Aralık): odalar/ajanlar Pro'ya kendiliğinden çıkmaz; Meczup üzerinden gelse de.
            for route, level in (('meczup', 'ok'), ('room', 'ok'), ('meczup', 'warn')):
                pick = atolye.choose_zero_token_stage_model('Müzisyen', 'Müzisyen', 'Güfte ve akustik gitar aranjmanı',
                                                            route=route, budget_level=level)
                self.assertEqual((pick['tokens_for_routing'], pick['tier'], pick['model']), (0, 'standard', 'gemini-3.8-flash'))
                self.assertNotIn('Meczup izni', pick['reason'])
            with patch.object(atolye, 'API_KEY_PAID', 'AIza-paid-test'):  # elle Pro yalnız ücretli anahtarla
                owner_pick = atolye.choose_zero_token_stage_model('Müzisyen', 'Müzisyen', 'Güfte', explicit_model='pro', budget_level='warn')
            self.assertEqual(owner_pick['model'], 'gemini-3.1-pro-preview')
            free_pick = atolye.choose_zero_token_stage_model('Müzisyen', 'Müzisyen', 'Güfte', explicit_model='pro')
            self.assertNotEqual(free_pick['model'], 'gemini-3.1-pro-preview')
            self.assertIn('ücretli anahtar yok', free_pick['reason'])
            meczup_tight = atolye.choose_zero_token_stage_model('Meczup', 'Meczup', 'Plan', budget_level='warn')
            self.assertEqual(meczup_tight['model'], 'gemini-3.1-pro-preview')

            social_pick = atolye.choose_zero_token_stage_model('social', 'Sosyal Medya Koordinatörü', 'Haftalık paylaşım metni')
            self.assertEqual(social_pick['tokens_for_routing'], 0)
            self.assertEqual(social_pick['model'], 'gemini-3.8-flash')

            cheap_pick = atolye.choose_zero_token_stage_model('analysis', 'Performans Analisti', 'Bu listeyi kısaca özetle ve etiketle.')
            self.assertEqual(cheap_pick['tokens_for_routing'], 0)
            self.assertEqual(cheap_pick['model'], 'gemini-3.5-flash-lite')

            # 3. Direct owner override honored with 0 tokens
            override_pick = atolye.choose_zero_token_stage_model('Redaktör', 'Editör', 'Şiir düzenle', explicit_model='lite')
            self.assertEqual(override_pick['tokens_for_routing'], 0)
            self.assertEqual(override_pick['model'], 'gemini-3.5-flash-lite')

            # 4. Classic task_context_models with live catalog uses the live roles.
            ctx_models = atolye.task_context_models(
                {'mode': 'gemini', 'route': 'meczup', 'title': 'Özet', 'brief': 'Bu notu kısaca özetle ve etiketle.', 'room_review': True},
                ['Tasarı'],
            )
            self.assertEqual(ctx_models['Meczup'], 'gemini-3.1-pro-preview')
            self.assertEqual(ctx_models['Tasarı'], 'gemini-3.5-flash-lite')
            self.assertEqual(ctx_models['Oda:Tasarı'], 'gemini-3.5-flash-lite')
            for m_val in ctx_models.values():
                self.assertNotIn('2.5', m_val)

            # 5. Multi-room chain launched via /api/hiyerarsi-islem assigns per-stage models with ZERO network calls!
            # Haber araması gerçek ağa çıkmasın: CI'da news.google.com yavaşlayınca 5 sn'lik istek süresi aşılıyordu.
            with patch.object(atolye, 'ask_gemini', side_effect=AssertionError('Model seçimi için LLM çağrısı yapılmamalı!')), \
                 patch('studio_automation.fetch_feed', side_effect=OSError('testte ağ yok')):
                chain = self.fx.api('/api/hiyerarsi-islem', {
                    'action': 'launch',
                    'work': self.fx.work,
                    'route': 'meczup',
                    'template': 'gufte_uctan_uca',
                    'title': 'Eşik Uçtan Uca',
                    'brief': 'Bu güfteyi bestele, görsel kurgula, sosyal medya ve performans takibi hazırla.',
                    'request_id': 'req-rues-0-token-multi',
                })
                by_room = {s['room']: s for s in chain['stages']}
                # Sahip kararı (5 Aralık): Pro yalnız Meczup'ta; ağır yaratıcı odalar da ücretsiz/uygun modelle.
                self.assertEqual(by_room['Müzisyen']['model'], 'gemini-3.8-flash')
                self.assertEqual(by_room['Kurgu']['model'], 'gemini-3.8-flash')
                self.assertEqual(by_room['social']['model'], 'gemini-3.8-flash')
                self.assertEqual(by_room['analysis']['model'], 'gemini-3.8-flash')
                self.assertTrue(all(s.get('routing_tokens') == 0 for s in chain['stages']))

                # 6. Direct room dispatch with explicit owner model override ('lite')
                direct = self.fx.api('/api/hiyerarsi-islem', {
                    'action': 'launch',
                    'work': self.fx.work,
                    'route': 'room',
                    'room': 'Redaktör',
                    'model_choice': 'lite',
                    'title': 'Hızlı Yazım Notu',
                    'brief': 'Kısa akşam notunu yazım açısından düzelt.',
                    'request_id': 'req-rues-direct-override',
                })
                self.assertEqual(direct['stages'][0]['model'], 'gemini-3.5-flash-lite')
                with atolye.database() as db:
                    op = db.execute(
                        'SELECT tool, args FROM personal_tool_operations WHERE run=? AND position=0',
                        (direct['id'],),
                    ).fetchone()
                self.assertEqual(op['tool'], 'model_draft')
                self.assertEqual(json.loads(op['args'])['model'], 'gemini-3.5-flash-lite')


if __name__ == '__main__':
    unittest.main()
