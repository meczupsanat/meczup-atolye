"""M3-soru (2): ücretsiz katmanda (0 $) tek model çağrısı onayı yok; ücretli çağrıda ve kitap metninde kalır.

Sahip (5 Aralık 2026, 21:35): "Tıkladığım her yerden yeni tıklanacak şeyler çıkması otomasyona ters."
Ücretsiz katman = ücretsiz anahtar + Gemini 4 Hydrogen ve eser kitap metni taşımıyor (atolye.free_tier_call).
"""
import json
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sunucu'))
import atolye
import autonomy_policy
import model_catalog
import model_usage
import workspace_tools as studio

HYD = model_usage.HYDROGEN
WEB = ROOT / 'sunucu' / 'web'


class UcretsizOnayTest(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.flash = model_catalog.FALLBACK['flash'][0]
        self.pro = model_catalog.FALLBACK['pro'][0] if 'pro' in model_catalog.FALLBACK else None
        catalog = {HYD, self.flash, model_catalog.FALLBACK['lite'][0], *([self.pro] if self.pro else [])}
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='free-key',
                                         API_KEY_PAID='', GEMINI_CATALOG=catalog))
        atolye.initialize()
        with atolye.database() as db:
            self.work = studio.project(db, {'title': 'Eşik', 'kind': 'Video', 'rooms': ['Kurgu']})
        server = atolye.ThreadingHTTPServer(('127.0.0.1', 0), atolye.Handler)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.address = f'http://127.0.0.1:{server.server_port}'

    def api(self, path, data):
        request = Request(self.address + path, json.dumps(data).encode(),
                          {'Authorization': f'Bearer {atolye.TOKEN}', 'Content-Type': 'application/json'})
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    def refused(self, path, data):
        with self.assertRaises(HTTPError) as caught:
            self.api(path, data)
        body = json.loads(caught.exception.read())
        caught.exception.close()
        return body

    # --- karar kuralı ---------------------------------------------------------------------------
    def test_ucretsiz_katman_tanimi(self):
        self.assertTrue(atolye.free_tier_call(HYD))
        self.assertTrue(atolye.free_tier_call(HYD, self.work))
        self.assertFalse(atolye.free_tier_call(self.flash))          # tarifeli model: ücretli
        self.assertFalse(atolye.free_tier_call(''))
        with patch.object(atolye, 'API_KEY', ''):                    # ücretsiz anahtar yok
            self.assertFalse(atolye.free_tier_call(HYD))
        with patch.object(atolye, 'GEMINI_CATALOG', {self.flash}):   # canlı katalogda Hydrogen yok
            self.assertFalse(atolye.free_tier_call(HYD))
        # Kitap metni taşıyan eser ücretsiz katmana gitmez: ücretli anahtar yoksa hiç, varsa ücretli (onaylı).
        with patch.object(autonomy_policy, 'text_protected', return_value=True):
            self.assertFalse(atolye.free_tier_call(HYD, self.work))
            with patch.object(atolye, 'API_KEY_PAID', 'paid-key'):
                self.assertFalse(atolye.free_tier_call(HYD, self.work))
        self.assertTrue(atolye.free_tier_calls([HYD, HYD]))
        self.assertFalse(atolye.free_tier_calls([HYD, self.flash]))
        self.assertFalse(atolye.free_tier_calls([]))

    # --- üretim önerisi ---------------------------------------------------------------------------
    def test_uretim_onerisi_ucretsizde_onay_istemez(self):
        scope = {'work': self.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu', 'kind': 'Görsel', 'brief': 'Kapak'}
        option = {'provider': 'Google Flow', 'model': 'Nano Banana 2 Lite', 'resolution': '1K', 'settings': '1:1',
                  'rationale': 'Kapak', 'count': 1, 'seconds': 0, 'certainty': 'Flow görsel kotası'}
        with patch.object(atolye, 'ask_gemini', return_value=json.dumps([option])) as ask:
            result = self.api('/api/uretim-oneri', {**scope, 'model': HYD, 'request_id': uuid.uuid4().hex})
            self.assertTrue(result['options'])
            self.assertEqual(ask.call_args.args[0], HYD)
            # Ücretli model: onaysız gitmez, arayüze onay kutusunu açtıran işaret döner.
            ask.reset_mock()
            body = self.refused('/api/uretim-oneri', {**scope, 'model': self.flash, 'request_id': uuid.uuid4().hex})
            self.assertTrue(body.get('consent_required'))
            ask.assert_not_called()
            self.api('/api/uretim-oneri', {**scope, 'model': self.flash, 'consent': True,
                                            'request_id': uuid.uuid4().hex})
            self.assertEqual(ask.call_args.args[0], self.flash)
            # Kitap metni: ücretsiz model seçilse de onay kalır.
            ask.reset_mock()
            with patch.object(autonomy_policy, 'text_protected', return_value=True):
                body = self.refused('/api/uretim-oneri', {**scope, 'model': HYD, 'request_id': uuid.uuid4().hex})
            self.assertTrue(body.get('consent_required'))
            ask.assert_not_called()

    # --- ajan görevi ve yeniden deneme ---------------------------------------------------------------
    def task(self, **extra):
        return {'title': 'Altyazı', 'brief': 'Eşik altyazısını çıkar', 'mode': 'gemini', 'route': 'agent',
                'assigned_role': 'Kurgu', 'work': self.work, 'include_context': False,
                'request_id': uuid.uuid4().hex, **extra}

    def test_gorev_ucretsizde_onaysiz_ucretlide_onayli(self):
        created = self.api('/api/gorev', self.task())
        with atolye.database() as db:
            row = db.execute('SELECT models, state FROM tasks WHERE id=?', (created['id'],)).fetchone()
        self.assertEqual(set(json.loads(row['models']).values()), {HYD})
        # Önizleme ücretsizi söyler (arayüz ara adımı atlar).
        shown = self.api('/api/gorev-onizle', self.task(room_review=True))
        self.assertTrue(shown['free'])
        self.assertEqual(shown['cost'], 'Ücretsiz katman (0 $).')
        # Yalnız ücretsiz oda denetimi: bağlam önizlemesi/onayı istenmez.
        self.api('/api/gorev', self.task(room_review=True))
        # Ücretli modele giden görev (açık Flash seçimi): onay kalır.
        paid = self.task(model_choice='flash')
        body = self.refused('/api/gorev', paid)
        self.assertTrue(body.get('consent_required'))
        self.api('/api/gorev', {**paid, 'consent': True})
        # Yeniden dene: ücretsiz görev ara adımsız sıraya girer.
        with atolye.database() as db:
            db.execute("UPDATE tasks SET state='Hata' WHERE id=?", (created['id'],))
        retried = self.api('/api/karar', {'id': created['id'], 'action': 'retry'})
        self.assertNotEqual(retried['id'], created['id'])
        # Ücretli modelle kayıtlı görev: yeniden çalışma onaysız gitmez.
        with atolye.database() as db:
            failed = atolye.new_task(db, 'Altyazı', 'x', 'gemini', fixed_models={'Kurgu': self.flash},
                                     assigned_role='Kurgu', work=self.work)
            db.execute("UPDATE tasks SET state='Hata' WHERE id=?", (failed,))
        body = self.refused('/api/karar', {'id': failed, 'action': 'retry'})
        self.assertTrue(body.get('consent_required'))
        self.api('/api/karar', {'id': failed, 'action': 'retry', 'consent': True})

    # --- arayüz ---------------------------------------------------------------------------------
    def test_arayuz_onay_kutusunu_yalniz_ucretlide_acar(self):
        html = (WEB / 'index.html').read_text(encoding='utf-8')
        self.assertNotIn('id="consent-label"', html)  # M17: görev formu yok
        desk = (WEB / 'atolye.js').read_text(encoding='utf-8')
        self.assertNotIn("notify('Gemini’ye metin gönderimi için onay ver.'", desk)
        self.assertEqual(desk.count('error.data?.consent_required'), 1)
        studio_js = (WEB / 'calisma.js').read_text(encoding='utf-8')
        # M17: ekip işinden ajan çalışması — ücretsizse soru yok, ücretliyse sunucu isteyince tek satır soru.
        self.assertIn("if (!error.data?.consent_required) throw error;", studio_js)
        # Tek çağrılık önizleme ücretsizde gösterilmez.
        self.assertEqual(studio_js.count('if (result.free) return execute();'), 1)
        # M3b-2: elle 'Taslağı üret' (hedef tezgâhı) kalktı; o yoldaki tek preview.free de gitti.
        self.assertEqual(studio_js.count('if (preview.free) return execute();'), 0)
        self.assertNotIn('Gönderilecek içeriği önizle', studio_js)
        self.assertNotIn('Bu metinle tek Gemini çağrısını onayla', studio_js)
        self.assertIn('consentField.hidden = true;', studio_js)


if __name__ == '__main__':
    unittest.main()
