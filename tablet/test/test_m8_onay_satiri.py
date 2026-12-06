"""M8 (6 Aralık 2026): window.confirm hiçbir yerde kalmasın.

Android kabuğu (WebView, `TabletActivity`) `onJsConfirm`'ü karşılamadığı için tarayıcı onay penceresi cihazda hiç
görünmüyor, soru sorulmadan "hayır" sayılıyordu: kabulde "Baştan başla", masada not silme, hafızada "boş başla" ve
onaylı kararla çelişen işte "bilerek devam et" cihazda çalışmıyordu. Hepsi sayfa içi onay satırına (`askInline`)
döndü; kabuk da güvenlik ağı olarak `onJsConfirm`/`onJsAlert`'i yerel pencereyle karşılar.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'sunucu' / 'web'
ACTIVITY = ROOT / 'app' / 'src' / 'main' / 'java' / 'sanat' / 'meczup' / 'tablet' / 'TabletActivity.java'
# Sahibin karşısına tarayıcı penceresi çıkaran her çağrı (yorum satırları hariç). three.*.js üçüncü taraf kütüphane.
DIALOG = re.compile(r'(?<![\w.])(?:window\.)?(confirm|alert|prompt)\s*\(')


def _code_lines(path):
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith(('//', '*', '/*')):
            continue
        yield number, line


class NoBrowserDialogTests(unittest.TestCase):
    def test_no_page_script_opens_a_browser_dialog(self):
        found = []
        for path in sorted(WEB.glob('*.js')) + sorted(WEB.glob('*.html')):
            if path.name.startswith('three.'):
                continue
            for number, line in _code_lines(path):
                if DIALOG.search(line):
                    found.append(f'{path.name}:{number}: {line.strip()[:90]}')
        self.assertEqual(found, [], 'window.confirm/alert/prompt yerine askInline (sayfa içi onay satırı) kullan')

    def test_inline_confirm_helper_exists_and_is_used_at_the_old_sites(self):
        atolye = (WEB / 'atolye.js').read_text(encoding='utf-8')
        self.assertIn('function askInline(question, anchor', atolye)
        self.assertIn("memory_ack: true", atolye)
        for name, phrase in (('atolye.js', 'Bilerek devam et'), ('hafiza.js', 'Boş başla'), ('masa.js', "'Sil', 'Vazgeç'"),
                             ('kabul.js', "'Baştan başla', 'Vazgeç'")):
            self.assertIn('askInline(', (WEB / name).read_text(encoding='utf-8'), name)
            self.assertIn(phrase, (WEB / name).read_text(encoding='utf-8'), name)

    def test_android_shell_answers_js_confirm_and_alert(self):
        java = ACTIVITY.read_text(encoding='utf-8')
        for method in ('onJsConfirm', 'onJsAlert'):
            self.assertRegex(java, r'public boolean ' + method + r'\(WebView view, String url, String message, JsResult result\)')
        self.assertIn('import android.webkit.JsResult;', java)
        self.assertGreaterEqual(java.count('result.cancel()'), 3)  # vazgeç ve geri tuşu "hayır" olur


if __name__ == '__main__':
    unittest.main()
