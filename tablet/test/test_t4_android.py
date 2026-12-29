"""Tur 4 (19, 20; ADR-055): geri hareketi, ekran dönmesi, beyaz parlama, kaydetme isteği. Sayfanın yaptığı `t4_geri_browser` ve
`t4_kopru_browser`'da denenir; burada Android'in payı: bildirimi ve teması kaynaktan, kararı Java'nın kendisiyle. Cihazda görülecek
olanlar (gerçek dönme, gerçek parlama) sürüm kaydında yazar."""
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

TABLET = Path(__file__).resolve().parents[1]
APP = TABLET / 'app/src/main'
JAVA = APP / 'java/sanat/meczup/tablet'
A = '{http://schemas.android.com/apk/res/android}'
DENE = '''package sanat.meczup.tablet; public class Dene { static void s(String x){System.out.println(x.isEmpty()?"kaydet":x);}
 public static void main(String[] a){ String id="0123456789abcdef0123456789abcdef";
 s(SaveGate.refusal(false,3500,"")); s(SaveGate.refusal(false,3501,"")); s(SaveGate.refusal(false,1000000,"")); s(SaveGate.refusal(false,0,id));
 s(SaveGate.refusal(false,1000001,"")); s(SaveGate.refusal(true,10,"")); s(SaveGate.refusal(false,0,"../x"));
 s(SaveGate.type("","a.csv")+" "+SaveGate.type("","a.json")+" "+SaveGate.type("","a.txt")+" "+SaveGate.type(id,"a.json")); } }'''


class Ekran(unittest.TestCase):
    def setUp(self):
        self.activity = (JAVA / 'TabletActivity.java').read_text(encoding='utf-8')
        self.app = ET.parse(APP / 'AndroidManifest.xml').getroot().find('application')

    def method(self, name):
        return self.activity.split(f'void {name}(')[1].split('\n    }\n')[0]

    def test_donunce_sayfa_yeniden_yuklenmez(self):
        handled = next(a for a in self.app.findall('activity') if a.get(A + 'name') == '.TabletActivity').get(A + 'configChanges') or ''
        for change in ('orientation', 'screenSize', 'smallestScreenSize', 'screenLayout', 'keyboard', 'keyboardHidden', 'uiMode'):
            self.assertIn(change, handled.split('|'))

    def test_acilis_zemini_sayfanin_zemini(self):
        page = re.search(r'--bg: (#[0-9a-f]{6});', (TABLET / 'sunucu/web/stil.css').read_text(encoding='utf-8')).group(1)
        self.assertEqual(self.app.get(A + 'theme'), '@style/Atolye')
        styles = ET.parse(APP / 'res/values/styles.xml').getroot()
        self.assertEqual(styles.find('color').text, page)
        self.assertEqual({i.get('name'): i.text for i in styles.find('style')}['android:windowBackground'], '@color/zemin')
        rgb = ', '.join(str(int(page[i:i + 2], 16)) for i in (1, 3, 5))
        self.assertIn(f'panel.setBackgroundColor(Color.rgb({rgb}))', self.activity)

    def test_geri_once_sayfaya_sorulur(self):
        self.assertIn('getOnBackPressedDispatcher().addCallback(', self.activity)
        self.assertIn('window.atolyeBack()', self.method('goBack'))
        self.assertNotIn('finish()', self.method('goBack'))  # kapanan ekran sayfayı da siler; arkaya giden kaldığı yerden döner

    def test_bildirimin_istegi_acilmadan_silinmez(self):
        body = self.method('deliverOpenRequest')
        self.assertNotIn('pendingOpen = null;\n        panel', body)
        self.assertRegex(body, r'"true"\.equals\(value\).*pendingOpen = null')
        self.assertIn('deliverOpenRequest();', self.method('requestDeviceAction').split('return;')[0])

    @unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'Java yok')
    def test_kaydetme_karari(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (work / 'Dene.java').write_text(DENE, encoding='utf-8')
        subprocess.run(['javac', '-encoding', 'UTF-8', '-d', str(work / 'out'), str(JAVA / 'SaveGate.java'), str(work / 'Dene.java')],
                       check=True, capture_output=True)
        out = subprocess.run(['java', '-Dstdout.encoding=UTF-8', '-Dfile.encoding=UTF-8', '-cp', str(work / 'out'), 'sanat.meczup.tablet.Dene'],
                             check=True, capture_output=True, text=True).stdout
        print('\n  ' + '\n  '.join(out.splitlines()))
        self.assertEqual(out.splitlines(), ['kaydet'] * 4 + ['Metin tek seferde kaydedilemeyecek kadar uzun.', 'Önce açık olan kaydetme ekranını bitir.',
                                                             'Dosya bulunamadı.', 'text/csv application/json text/plain application/octet-stream'])
        save = self.method('requestSave')
        self.assertIn('Toast.makeText(this, refusal', save)
        self.assertNotIn('3500', save)


if __name__ == '__main__':
    unittest.main()
