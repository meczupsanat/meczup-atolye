"""Tur 5 (30): ses dökümü ve yerel model geçidi 1600 token sınırıyla gidiyordu; düşünme de bu paya dahildir. Taklitler sınıra gerçek
sağlayıcı gibi uyar (4 harf ~ 1 token): sığmayan cevap kelimenin ortasında kesilir ve kesildiği söylenir."""
import http.server
import json
import re
import threading
import unittest
from pathlib import Path

import atolye
import model_gateway
import model_usage
import test_media_adapters as ses
import test_workflow_operations as fixtures

DUSUNME = 1400  # yeni modellerin varsayılan düşünmesi


class Dokum(ses.AudioAdapterTest):
    """Ana sınıfın denemeleri de burada koşar: sınır büyürken onay ve tek çağrı kuralı değişmedi."""

    def dokum(self, satir):
        cues = json.dumps({'cues': [{'start_ms': n, 'end_ms': n + 1, 'text': f'Kıyıdaki eski fenerin bekçisi her akşam merdiveni çıkardı, {n}.'}
                                    for n in range(satir)]}, ensure_ascii=False)

        def model(_, action, payload):
            pay = max(0, payload['generationConfig']['maxOutputTokens'] - DUSUNME) * 4
            return {'candidates': [{'content': {'parts': [{'text': cues[:pay]}]}, 'finishReason': 'MAX_TOKENS' if len(cues) > pay else 'STOP'}]}
        self.provider.side_effect = model
        return self.run_audio(self.approved())

    def test_dort_dakikalik_kayit_eksiksiz_gelir(self):
        out = self.dokum(90)
        self.assertEqual([o['name'] for o in out['outputs']][1:], ['Gemini-dokum.srt'], out['note'])
        srt = (atolye.asset_root() / out['outputs'][1]['asset']).read_text(encoding='utf-8')
        self.assertEqual(srt.count(' --> '), 90)

    def test_yine_sigmazsa_yarim_kaldigini_soyler(self):
        out = self.dokum(290 * 5)
        self.assertEqual(len(out['outputs']), 1)
        self.assertIn('yarıda kesildi', out['note'])


class YerelModel(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        outer = self
        self.yazi = 'Kıyıdaki eski fenerin bekçisi her akşam merdiveni çıkardı. ' * 60

        class Ollama(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                pay = max(0, body['max_tokens'] - DUSUNME) * 4
                found = self.path == '/v1/chat/completions'
                data = json.dumps({'choices': [{'message': {'content': outer.yazi[:pay]}, 'finish_reason': 'length' if len(outer.yazi) > pay else 'stop'}]}).encode()
                self.send_response(200 if found else 404)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Ollama)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.adres = f'http://127.0.0.1:{server.server_port}/v1'

    def sor(self, **ek):
        saved = self.fx.api('/api/model-baglantilari', {'provider': 'local_openai', 'model': 'llama3.2', 'endpoint_url': self.adres,
                                                        'price_source': 'https://ollama.com', 'confirmed': True, **ek})
        return model_gateway.call(atolye.database, saved['id'], 'Fener üzerine yaz', subject='t5')

    def test_yazi_tam_gelir(self):
        self.assertEqual(self.sor().strip(), self.yazi.strip())

    def test_tam_adres_yazilirsa_da_calisir(self):
        self.adres += '/chat/completions'
        self.assertEqual(self.sor().strip(), self.yazi.strip())

    def test_kesilen_yazi_bitmis_sayilmaz(self):
        with self.assertRaisesRegex(RuntimeError, 'yarıda kesti'):
            self.sor(max_tokens=1600)

    def test_ekranin_onerdigi_sinir_ayni(self):
        page = (Path(atolye.__file__).parent / 'web' / 'personal-studio.js').read_text(encoding='utf-8')
        self.assertEqual(re.search(r"min:32,max:8192,value:'(\d+)'", page).group(1), str(model_usage.OUTPUT_LIMIT))


if __name__ == '__main__':
    unittest.main()
