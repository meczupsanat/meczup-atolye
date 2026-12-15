"""S26-Suno (6v): MCP bağlantı katmanı ve tek dokunuşla OAuth.

- 2026-07-28 durumsuz istek (her istekte _meta + MCP-Protocol-Version/Mcp-Method/Mcp-Name), oturum yok.
- Eski sunucu (2025-11-25 ve öncesi): modern istek 400/404 + tanınmayan gövde → initialize + notifications/initialized
  + Mcp-Session-Id; oturum düşerse (404) bir kez yenilenir. -32022 → desteklenen sürüme geçiş. Modern hata → düşme yok.
- OAuth keşfi: 401 + WWW-Authenticate resource_metadata → korunan kaynak üst verisi → yetki sunucusu üst verisi
  (yol ekli) → dinamik istemci kaydı → PKCE + resource + scope. iss (RFC 9207) ve resource (RFC 8707) denetimi.
"""
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import atolye
import mcp_tools
import workspace_tools as studio
import test_workflow_operations as fixtures

SUNO = 'https://api.suno.com/mcp'
ISSUER = 'https://auth.suno.example/api/v2/external/oauth'
PRM_URL = 'https://api.suno.com/.well-known/oauth-protected-resource/mcp'
ASM_URL = 'https://auth.suno.example/.well-known/oauth-authorization-server/api/v2/external/oauth'

TOOLS = [
    {'name': 'create_song', 'description': 'Create a song from lyrics and a style.',
     'inputSchema': {'type': 'object', 'properties': {
         'lyrics': {'type': 'string'}, 'style': {'type': 'string'}, 'title': {'type': 'string'},
         'tags': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 10},
         'instrumental': {'type': ['boolean', 'null']}}, 'required': ['style']}},
    {'name': 'get_credits', 'description': 'Read remaining credits.', 'annotations': {'readOnlyHint': True},
     'inputSchema': {'type': 'object', 'properties': {}}},
    {'name': 'weird_tool', 'description': 'Uses anyOf.',
     'inputSchema': {'type': 'object', 'properties': {'x': {'anyOf': [{'type': 'string'}, {'type': 'integer'}]}}}},
]


class FakeHttp:
    """Sahte HTTPS: (yöntem, adres) → işleyici. İstekleri kaydeder."""

    def __init__(self):
        self.calls = []
        self.routes = {}

    def route(self, method, url, fn):
        self.routes[(method, url)] = fn

    def __call__(self, method, url, body=b'', headers=None, *, max_bytes=0, timeout=0):
        headers = dict(headers or {})
        parsed = json.loads(body) if body and headers.get('Content-Type') == 'application/json' else (
            parse_qs(body.decode()) if body else None)
        self.calls.append({'method': method, 'url': url, 'headers': headers, 'body': parsed})
        fn = self.routes.get((method, url))
        if fn is None:
            return 404, {}, b''
        return fn(headers, parsed)


def rpc(result, request):
    return 200, {'content-type': 'application/json'}, json.dumps(
        {'jsonrpc': '2.0', 'id': request['id'], 'result': result}).encode()


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.http = FakeHttp()
        self.old = mcp_tools.HTTP
        mcp_tools.HTTP = self.http
        mcp_tools.ERA.clear()
        self.addCleanup(lambda: setattr(mcp_tools, 'HTTP', self.old))
        self.addCleanup(mcp_tools.ERA.clear)

    def test_modern_stateless_request_carries_meta_and_headers(self):
        def server(h, body):
            self.assertEqual(h['MCP-Protocol-Version'], '2026-07-28')
            self.assertEqual(h['Mcp-Method'], body['method'])
            meta = body['params']['_meta']
            self.assertEqual(meta['io.modelcontextprotocol/protocolVersion'], '2026-07-28')
            self.assertIn('io.modelcontextprotocol/clientCapabilities', meta)
            self.assertNotIn('Mcp-Session-Id', h)
            if body['method'] == 'tools/call':
                self.assertEqual(h['Mcp-Name'], 'create_song')
                self.assertEqual(h['Mcp-Param-Title'], '=?base64?' + __import__('base64').b64encode('Eşik'.encode()).decode() + '?=')
                return rpc({'resultType': 'complete', 'content': []}, body)
            return rpc({'resultType': 'complete', 'tools': TOOLS[:1]}, body)
        self.http.route('POST', SUNO, server)
        tools = mcp_tools.list_tools(SUNO)
        self.assertEqual([t['name'] for t in tools], ['create_song'])
        self.assertEqual(mcp_tools.era(SUNO)['era'], 'modern')
        mcp_tools.transport(SUNO, 'tools/call', {'name': 'create_song', 'arguments': {},
                                                 '_headers': {'Mcp-Param-Title': mcp_tools._header_value('Eşik')}})
        self.assertFalse(any(c['body'].get('method') == 'initialize' for c in self.http.calls))

    def test_sse_reply_and_pagination(self):
        pages = {None: (['a'], 'c1'), 'c1': (['b'], None)}

        def server(h, body):
            names, nxt = pages[body['params'].get('cursor')]
            result = {'tools': [{'name': n, 'inputSchema': {'type': 'object'}} for n in names]}
            if nxt:
                result['nextCursor'] = nxt
            events = (': keep-alive\n\nevent: message\ndata: ' + json.dumps({'jsonrpc': '2.0', 'method': 'notifications/progress', 'params': {}})
                      + '\n\ndata: ' + json.dumps({'jsonrpc': '2.0', 'id': body['id'], 'result': result}) + '\n\n')
            return 200, {'content-type': 'text/event-stream'}, events.encode()
        self.http.route('POST', SUNO, server)
        self.assertEqual([t['name'] for t in mcp_tools.list_tools(SUNO)], ['a', 'b'])

    def legacy_server(self, expire_after=None):
        state = {'sessions': 0, 'served': 0}

        def server(h, body):
            if 'MCP-Protocol-Version' in h and h['MCP-Protocol-Version'] == '2026-07-28':
                return 400, {'content-type': 'application/json'}, json.dumps(
                    {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32000, 'message': 'Bad Request: No valid session ID provided'}}).encode()
            if body.get('method') == 'initialize':
                self.assertEqual(body['params']['protocolVersion'], '2025-11-25')
                state['sessions'] += 1
                return 200, {'content-type': 'application/json', 'mcp-session-id': f"sess-{state['sessions']}"}, json.dumps(
                    {'jsonrpc': '2.0', 'id': body['id'], 'result': {'protocolVersion': '2025-11-25', 'capabilities': {'tools': {}},
                                                                   'serverInfo': {'name': 'eski'}}}).encode()
            if body.get('method') == 'notifications/initialized':
                self.assertEqual(h['Mcp-Session-Id'], f"sess-{state['sessions']}")
                return 202, {}, b''
            self.assertEqual(h['MCP-Protocol-Version'], '2025-11-25')
            if expire_after is not None and state['served'] >= expire_after and h.get('Mcp-Session-Id') == 'sess-1':
                return 404, {}, b''
            self.assertEqual(h['Mcp-Session-Id'], f"sess-{state['sessions']}")
            self.assertNotIn('_meta', body['params'])
            state['served'] += 1
            return 200, {'content-type': 'application/json'}, json.dumps(
                {'jsonrpc': '2.0', 'id': body['id'], 'result': {'tools': TOOLS[:2]}}).encode()
        return server, state

    def test_legacy_handshake_session_and_reinitialize(self):
        server, state = self.legacy_server(expire_after=1)
        self.http.route('POST', SUNO, server)
        self.assertEqual(len(mcp_tools.list_tools(SUNO)), 2)
        self.assertEqual(mcp_tools.era(SUNO), {'era': 'legacy', 'version': '2025-11-25', 'session': True})
        self.assertEqual(state['sessions'], 1)
        # oturum düştü (404) → bir kez yeniden el sıkışma, istek sürer
        self.assertEqual(len(mcp_tools.list_tools(SUNO)), 2)
        self.assertEqual(state['sessions'], 2)
        # dönem önbellekte: modern deneme tekrarlanmaz
        modern_tries = [c for c in self.http.calls if c['headers'].get('MCP-Protocol-Version') == '2026-07-28']
        self.assertEqual(len(modern_tries), 1)

    def test_unsupported_version_negotiates_and_modern_error_does_not_fall_back(self):
        server, _ = self.legacy_server()

        def negotiating(h, body):
            if h.get('MCP-Protocol-Version') == '2026-07-28':
                return 400, {'content-type': 'application/json'}, json.dumps({'jsonrpc': '2.0', 'id': body['id'], 'error': {
                    'code': -32022, 'message': 'Unsupported protocol version',
                    'data': {'supported': ['2025-11-25'], 'requested': '2026-07-28'}}}).encode()
            return server(h, body)
        self.http.route('POST', SUNO, negotiating)
        mcp_tools.list_tools(SUNO)
        self.assertEqual(mcp_tools.era(SUNO)['era'], 'legacy')

        mcp_tools.ERA.clear()
        self.http.calls.clear()
        self.http.route('POST', SUNO, lambda h, b: (400, {'content-type': 'application/json'}, json.dumps(
            {'jsonrpc': '2.0', 'id': b['id'], 'error': {'code': -32020, 'message': 'Header mismatch'}}).encode()))
        with self.assertRaisesRegex(ValueError, 'reddetti'):
            mcp_tools.list_tools(SUNO)
        self.assertFalse(any(c['body'].get('method') == 'initialize' for c in self.http.calls))

    def test_401_raises_auth_required_with_challenge(self):
        self.http.route('POST', SUNO, lambda h, b: (401, {'www-authenticate':
            f'Bearer resource_metadata="{PRM_URL}", scope="create:generate credits:spend"'}, b''))
        with self.assertRaises(mcp_tools.AuthRequired) as caught:
            mcp_tools.list_tools(SUNO)
        self.assertEqual(caught.exception.challenge['resource_metadata'], PRM_URL)
        self.assertEqual(caught.exception.challenge['scope'], 'create:generate credits:spend')

    def test_schema_subset_accepts_primitive_arrays_and_nullable_rejects_composition(self):
        tools, skipped = mcp_tools.sort_tools(TOOLS, True)
        self.assertEqual([t['name'] for t in tools], ['create_song', 'get_credits'])
        self.assertEqual(skipped[0]['name'], 'weird_tool')
        mcp_tools.validate(TOOLS[0]['inputSchema'], {'style': 'akustik', 'tags': ['folk'], 'instrumental': None})
        with self.assertRaises(ValueError):
            mcp_tools.validate(TOOLS[0]['inputSchema'], {'style': 'akustik', 'tags': [1]})
        self.assertFalse(mcp_tools.schema_supported({'type': 'object', 'properties': {
            'a': {'type': 'array', 'items': {'type': 'object'}}}}))


class OAuthDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.dir.chmod(0o700)
        self.http = FakeHttp()
        self.old = mcp_tools.HTTP
        mcp_tools.HTTP = self.http
        self.addCleanup(lambda: setattr(mcp_tools, 'HTTP', self.old))
        for store in (mcp_tools.ERA, mcp_tools.KEYS, mcp_tools.REFRESH_GRANTS, mcp_tools.OAUTH_PENDING):
            store.clear()
            self.addCleanup(store.clear)
        self.registrations = 0
        self.tokens = []
        self.http.route('POST', SUNO, self.mcp)
        self.http.route('GET', PRM_URL, lambda h, b: (200, {}, json.dumps({
            'resource': SUNO, 'authorization_servers': [ISSUER],
            'scopes_supported': ['create:generate', 'credits:spend', 'library:read']}).encode()))
        self.http.route('GET', ASM_URL, lambda h, b: (200, {}, json.dumps(self.asm).encode()))
        self.asm = {'issuer': ISSUER, 'authorization_endpoint': ISSUER + '/authorize/', 'token_endpoint': ISSUER + '/token/',
                    'registration_endpoint': ISSUER + '/register/', 'code_challenge_methods_supported': ['S256'],
                    'scopes_supported': ['create:generate', 'offline_access'], 'authorization_response_iss_parameter_supported': True}
        self.http.route('POST', ISSUER + '/register/', self.register)
        self.http.route('POST', ISSUER + '/token/', self.token)

    def mcp(self, h, body):
        if h.get('Authorization') != 'Bearer acc-2' and h.get('Authorization') != 'Bearer acc-1':
            return 401, {'www-authenticate': f'Bearer resource_metadata="{PRM_URL}"'}, b''
        if h['Authorization'] == 'Bearer acc-1' and self.tokens and self.tokens[-1] == 'acc-2':
            return 401, {'www-authenticate': 'Bearer error="invalid_token"'}, b''
        return rpc({'resultType': 'complete', 'tools': TOOLS}, body)

    def register(self, h, body):
        self.registrations += 1
        self.assertEqual(body['token_endpoint_auth_method'], 'none')
        self.assertEqual(body['application_type'], 'native')
        self.assertEqual(body['redirect_uris'], ['http://127.0.0.1:8765/oauth/mcp'])
        self.assertIn('refresh_token', body['grant_types'])
        return 201, {}, json.dumps({'client_id': 'dyn-client-1'}).encode()

    def token(self, h, form):
        self.assertEqual(form['resource'], [SUNO])
        self.assertEqual(form['client_id'], ['dyn-client-1'])
        if form['grant_type'] == ['authorization_code']:
            self.assertIn('code_verifier', form)
            self.tokens.append('acc-1')
            return 200, {}, json.dumps({'access_token': 'acc-1', 'refresh_token': 'ref-1', 'expires_in': 3600}).encode()
        self.assertEqual(form['refresh_token'], ['ref-1'])
        self.tokens.append('acc-2')
        return 200, {}, json.dumps({'access_token': 'acc-2'}).encode()

    def start(self):
        return mcp_tools.connect_start({'preset': 'suno_official'}, redirect_uri='http://127.0.0.1:8765/oauth/mcp',
                                       data_dir=self.dir)

    def test_one_tap_connect_discovers_registers_and_builds_authorize_url(self):
        started = self.start()
        url = urlsplit(started['authorize_url'])
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        self.assertEqual(f'{url.scheme}://{url.netloc}{url.path}', ISSUER + '/authorize/')
        self.assertEqual(query['client_id'], 'dyn-client-1')
        self.assertEqual(query['resource'], SUNO)
        self.assertEqual(query['code_challenge_method'], 'S256')
        self.assertEqual(query['scope'], 'create:generate credits:spend library:read offline_access')
        self.assertEqual(started['server'], 'suno_official')
        # ikinci bağlantı kasadaki kaydı kullanır (yeniden kayıt yok)
        self.start()
        self.assertEqual(self.registrations, 1)
        # kayıt kasada, veritabanında değil
        self.assertTrue(mcp_tools.secret_store.get_secret(self.dir, 'mcp_clients'))

    def test_prm_well_known_fallback_and_rejections(self):
        self.http.route('POST', SUNO, lambda h, b: (401, {}, b''))  # başlıkta adres yok → yol ekli well-known
        self.start()
        self.assertIn(PRM_URL, [c['url'] for c in self.http.calls if c['method'] == 'GET'])
        self.asm = {**self.asm, 'issuer': 'https://attacker.example'}
        with self.assertRaisesRegex(ValueError, 'issuer'):
            self.start()
        self.asm = {**self.asm, 'issuer': ISSUER, 'code_challenge_methods_supported': ['plain']}
        with self.assertRaisesRegex(ValueError, 'S256'):
            self.start()

    def test_finish_checks_iss_sends_resource_and_renews_on_401(self):
        started = self.start()
        with self.assertRaisesRegex(ValueError, 'beklenen'):
            mcp_tools.oauth_finish({'state': started['state'], 'code': 'c', 'iss': 'https://evil.example'}, data_dir=self.dir)
        started = self.start()
        with self.assertRaisesRegex(ValueError, 'iss'):
            mcp_tools.oauth_finish({'state': started['state'], 'code': 'c'}, data_dir=self.dir)
        started = self.start()
        done = mcp_tools.oauth_finish({'state': started['state'], 'code': 'c', 'iss': ISSUER}, data_dir=self.dir)
        self.assertEqual((done['server'], done['endpoint'], done['preset']), ('suno_official', SUNO, 'suno_official'))
        self.assertEqual(mcp_tools.KEYS['suno_official'], 'acc-1')
        tools, skipped = mcp_tools.read_tools('suno_official', SUNO, 'suno_official')
        self.assertEqual(len(tools), 2)
        # belirteç süresi doldu → yenileme (resource ile) → aynı istek tekrar
        self.tokens.append('acc-2')  # sunucu artık acc-1'i reddeder
        mcp_tools.REFRESH_GRANTS['suno_official']['refresh_token'] = 'ref-1'
        mcp_tools.DATA_DIR = self.dir
        self.addCleanup(setattr, mcp_tools, 'DATA_DIR', None)
        tools, _ = mcp_tools.read_tools('suno_official', SUNO, 'suno_official')
        self.assertEqual(mcp_tools.KEYS['suno_official'], 'acc-2')
        self.assertEqual(mcp_tools.secret_store.get_secret(self.dir, 'mcp_tokens', 'suno_official')['access_token'], 'acc-2')

    def test_pending_state_expires(self):
        started = self.start()
        mcp_tools.OAUTH_PENDING[started['state']]['t'] -= mcp_tools.OAUTH_PENDING_SECONDS + 1
        with self.assertRaisesRegex(ValueError, 'süresi'):
            mcp_tools.oauth_finish({'state': started['state'], 'code': 'c', 'iss': ISSUER}, data_dir=self.dir)


class ConnectApiTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.http = FakeHttp()
        self.old = mcp_tools.HTTP
        mcp_tools.HTTP = self.http
        self.addCleanup(lambda: setattr(mcp_tools, 'HTTP', self.old))
        for store in (mcp_tools.ERA, mcp_tools.KEYS, mcp_tools.REFRESH_GRANTS, mcp_tools.OAUTH_PENDING):
            store.clear()
            self.addCleanup(store.clear)
        helper = OAuthDiscoveryTests('test_pending_state_expires')
        helper.http = self.http
        helper.registrations = 0
        helper.tokens = []
        helper.assertEqual = self.assertEqual
        helper.assertIn = self.assertIn
        helper.asm = {'issuer': ISSUER, 'authorization_endpoint': ISSUER + '/authorize/', 'token_endpoint': ISSUER + '/token/',
                      'registration_endpoint': ISSUER + '/register/', 'code_challenge_methods_supported': ['S256']}
        self.http.route('POST', SUNO, helper.mcp)
        self.http.route('GET', PRM_URL, lambda h, b: (200, {}, json.dumps({'resource': SUNO, 'authorization_servers': [ISSUER]}).encode()))
        self.http.route('GET', ASM_URL, lambda h, b: (200, {}, json.dumps(helper.asm).encode()))
        self.http.route('POST', ISSUER + '/register/', helper.register)
        self.http.route('POST', ISSUER + '/token/', helper.token)

    def test_connect_then_callback_saves_tools_without_manual_selection(self):
        started = self.fx.api('/api/mcp-araclari', {'action': 'connect', 'preset': 'suno_official'})
        self.assertIn('resource=https%3A%2F%2Fapi.suno.com%2Fmcp', started['authorize_url'])
        code, page = mcp_tools.oauth_callback_html({'state': started['state'], 'code': 'abc'},
                                                   data_dir=atolye.DB.parent, on_connected=atolye.mcp_connected)
        self.assertEqual(code, 200, page)
        self.assertIn('2 araç kaydedildi, 1 araç atlandı', page.decode())
        listed = self.fx.api('/api/mcp-araclari')
        row = next(s for s in listed['items'] if s['id'] == 'suno_official')
        self.assertEqual(row['room'], 'Müzisyen')
        self.assertTrue(row['allow_production'])
        self.assertEqual(row['preset'], 'suno_official')
        self.assertEqual([t['name'] for t in row['tools']], ['create_song', 'get_credits'])
        self.assertEqual(row['skipped'][0]['reason'], 'şema desteklenmiyor')
        with atolye.database() as db:
            raw = json.dumps([dict(r) for r in db.execute('SELECT * FROM mcp_tool_servers')])
        self.assertNotIn('acc-1', raw)
        # tek dokunuşla geri al: bağlantıyı kaldır
        self.fx.api('/api/mcp-araclari', {'action': 'forget', 'server': 'suno_official'})
        self.assertNotIn('suno_official', mcp_tools.KEYS)
        self.assertFalse(any(s['id'] == 'suno_official' for s in self.fx.api('/api/mcp-araclari')['items']))


if __name__ == '__main__':
    unittest.main()
