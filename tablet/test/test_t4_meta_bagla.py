"""Tur 4 (23, açık not 97): Meta "Bağla". Instagram'ın izin ekranı şifresiz dönüşü yalnız `localhost` adına kabul eder; eskiden
`127.0.0.1` gidiyordu. İşletme portföyündeki Sayfa `business_management` olmadan listelenmez. Threads şifresiz adrese hiç dönmez:
"Bağla" çalışmayan sayfayı açmaz, tek alan ister ve hesabı belirteçten kendisi okur. Meta yerine onun kurallarını uygulayan taklit durur."""
import http.server
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest import mock

import atolye
import baglantilar
import secret_store
import social_accounts

SAYFALAR = [{'id': '111', 'name': 'Boş Sayfa'},
            {'id': '222', 'name': 'Meczup', 'instagram_business_account': {'id': '900'}}]


class Meta:
    """İzin ekranı ve Graph: geliştirme kipinde şifresiz dönüş yalnız localhost; portföy Sayfası yalnız izinle görünür."""

    def __init__(self, sayfalar=SAYFALAR):
        self.sayfalar, self.izin, self.donus = sayfalar, '', ''

    def onayla(self, authorize_url):
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(authorize_url).query))
        self.donus, self.izin = query['redirect_uri'], query['scope']
        if not self.donus.startswith(('https://', 'http://localhost:')):
            raise AssertionError('Meta: URL engellendi · ' + self.donus)
        return self.donus + '?' + urllib.parse.urlencode({'code': 'kod-1', 'state': query['state']})

    def post(self, url, form, headers=None, **_):
        assert form['redirect_uri'] == self.donus, 'Meta: dönüş adresi izin ekranındakiyle aynı değil'
        return {'access_token': 'kisa', 'expires_in': 3600}

    def get(self, url, token='', params=None, **_):
        if 'oauth/access_token' in url:
            return {'access_token': 'uzun', 'expires_in': 5000000}
        if '/me/permissions' in url:
            return {'data': [{'permission': p, 'status': 'declined' if p == 'pages_read_user_content' else 'granted'} for p in self.izin.split(',') if p]}
        if '/me/accounts' in url:
            return {'data': self.sayfalar if 'business_management' in self.izin else []}
        if 'graph.threads.net' in url:
            if token != 'th-belirtec-1':
                raise ValueError('Threads belirteci geçersiz.')
            return {'id': '77', 'username': 'meczupsanat'}
        raise AssertionError(url)

    def hesap(self, url, token, **_):
        page = url.split('/')[-1].split('?')[0]
        found = next((p for p in self.sayfalar if p['id'] == page), {})
        return {'instagram_business_account': {**found['instagram_business_account'], 'username': 'meczupsanat'}}


class MetaBagla(unittest.TestCase):
    def setUp(self):
        import social_posts
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        folder.mkdir()
        self.enterContext(mock.patch.object(atolye, 'DB', folder / 'atolye.sqlite3'))
        atolye.initialize()
        self.meta = Meta()
        for owner, name, value in ((social_accounts, '_http_post_form', self.meta.post), (social_accounts, '_http_get_json', self.meta.get),
                                   (social_posts, 'api_json', self.meta.hesap)):
            self.enterContext(mock.patch.object(owner, name, lambda *a, _v=value, **k: _v(*a, **k)))
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), atolye.Handler)
        self.enterContext(mock.patch.object(atolye, 'SERVER_PORT', self.server.server_port))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ac(self, url, body=None):
        request = urllib.request.Request(url, None if body is None else json.dumps(body).encode(),
                                         {'Authorization': 'Bearer ' + atolye.TOKEN, 'Content-Type': 'application/json'})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=20) as r:
                return r.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.read().decode()

    def bagla(self, **data):
        return json.loads(self.ac(f'http://127.0.0.1:{self.server.server_port}/api/baglantilar', {'action': 'connect', **data}))

    def hesaplar(self, provider):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT * FROM social_accounts WHERE provider=? AND connected=1', (provider,))]

    def test_instagram_doner_ve_baglanir(self):
        started = self.bagla(provider='instagram', client_id='meta-uygulama-1', client_secret='sir')
        page = self.ac(self.meta.onayla(started['authorize_url']))  # tarayıcı izin ekranından Atölye'ye döner
        print('\n  dönüş:', self.meta.donus.replace(str(self.server.server_port), '<kapı>'))
        self.assertIn('Bağlantı Kalıcı Kaydedildi', page)
        self.assertEqual([(a['label'], a['page_id']) for a in self.hesaplar('instagram')], [('@meczupsanat', '222')])  # Instagram'ı olan Sayfa
        with atolye.database() as db:  # ADR-078: Meta izinleri belirteç cevabında yazmaz
            izinler = social_accounts.granted_scopes(db, 'instagram')
        self.assertIn('pages_manage_posts', izinler)
        self.assertNotIn('pages_read_user_content', izinler)  # verilmeyen izin verilmiş sayılmaz
        again = json.loads(self.ac(f'http://127.0.0.1:{self.server.server_port}/api/dis-servisler', {'action': 'extend', 'provider': 'instagram'}))
        self.assertIn('Bağlantı Kalıcı Kaydedildi', self.ac(self.meta.onayla(again['authorize_url'])))  # izin genişletme de aynı yoldan
        self.assertEqual(len(self.hesaplar('instagram')), 1)

    def test_sayfa_secilmediyse_ne_yapilacagini_soyler(self):
        self.meta.sayfalar = []
        started = self.bagla(provider='instagram', client_id='meta-uygulama-1', client_secret='sir')
        page = self.ac(self.meta.onayla(started['authorize_url']))
        self.assertIn('Facebook Sayfasını', page)
        self.assertNotIn('kimliğini gir', page)  # "Bağla"da kimlik yazılacak bir yer yok

    def test_threads_olmayan_sayfaya_gondermez(self):
        first = self.bagla(provider='threads')
        self.assertNotIn('authorize_url', first)
        self.assertIn('belirteç', first['line'])
        self.assertIn('error', self.bagla(provider='threads', token='yanlis-belirtec'))
        self.assertEqual(self.hesaplar('threads'), [])
        with mock.patch.object(social_accounts, '_http_get_json', side_effect=urllib.error.URLError('ağ yok')):
            self.assertIn('ulaşılamadı', self.bagla(provider='threads', token='th-belirtec-1')['error'])
        done = self.bagla(provider='threads', token='th-belirtec-1')
        self.assertEqual(done['account']['label'], '@meczupsanat')
        self.assertNotIn('th-belirtec-1', json.dumps(done))
        found = self.hesaplar('threads')
        self.assertEqual([(a['account_id'], a['handle'], a['is_primary']) for a in found], [('77', '@meczupsanat', 1)])
        secret = secret_store.get_secret(atolye.DB.parent, social_accounts.SECRET_NAMESPACE, key=social_accounts._secret_key('threads', '77'))
        self.assertEqual(secret['access_token'], 'th-belirtec-1')

    def test_oteki_platformlarin_donusu_degismedi(self):
        for provider in ('x', 'tiktok', 'youtube'):
            started = self.bagla(provider=provider, client_id='uygulama-12', client_secret='sir')
            self.assertEqual(started['redirect_uri'], f'http://127.0.0.1:{self.server.server_port}/oauth/callback')


if __name__ == '__main__':
    unittest.main()
