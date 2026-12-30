"""C18: sahip Atölye'ye bakarken bildirim gelmez. Ekran ile arka plan hizmeti ayrı süreçtedir; "önde miyim" bilgisi eskiden ortak
sanılan bir alana yazılıyor, hizmete hiç ulaşmıyordu. Cihaz yok: sınırı aşan bilginin yolu kaynaktan, kararı Java'nın kendisiyle denenir.
Hizmetin turunda ne bildirilip ne bildirilmediği `test_m15_sahip_bekleyen`'de."""
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / 'app/src/main'
JAVA = APP / 'java/sanat/meczup/tablet'
DENE = '''package sanat.meczup.tablet;
public class Dene {
  static boolean alive = true;
  static void soyle(String ne, boolean deger) { System.out.println(ne + "=" + deger); }
  public static void main(String[] a) {
    PanelWatch w = new PanelWatch();
    PanelWatch.Panel ekran = () -> alive;
    soyle("hic acilmadi", w.visible(true));
    soyle("degisti", w.tell(true, ekran));
    soyle("tekrar", w.tell(true, ekran));
    soyle("bakiyor", w.visible(true));
    soyle("ekran kapali", w.visible(false));
    w.tell(false, ekran);
    soyle("arkada", w.visible(true));
    w.tell(true, ekran);
    alive = false;
    soyle("coktu", w.visible(true));
    alive = true;
    soyle("cokenin yerine", w.visible(true));
  }
}
'''


class SurecSiniri(unittest.TestCase):
    def test_bilgi_iletiyle_gider(self):
        name = '{http://schemas.android.com/apk/res/android}'
        app = ET.parse(APP / 'AndroidManifest.xml').getroot().find('application')
        process = {x.get(name + 'name'): x.get(name + 'process') for x in [*app.findall('service'), *app.findall('activity')]}
        self.assertNotEqual(process['.WorkshopService'], process['.TabletActivity'])  # iki ayrı süreç
        activity, service = ((JAVA / f'{c}.java').read_text(encoding='utf-8') for c in ('TabletActivity', 'WorkshopService'))
        self.assertEqual(re.findall(r'WorkshopService\.\w+\s*=[^=]', activity), [], 'öteki sürecin alanına yazılamaz')
        self.assertEqual(re.findall(r'^\s*static (?!final)[^(]*[;=]', service, re.M), [])
        body = lambda method: activity.split(f'protected void {method}()')[1].split('\n    }')[0]
        for method, value in (('onResume', 'true'), ('onPause', 'false')):
            self.assertIn(f'front = {value};\n        tellFront();', body(method))
        connected = activity.split('onServiceConnected(')[1].split('\n        }')[0]
        self.assertIn('tellFront();', connected)  # hizmet sonradan bağlanınca da öğrenir
        self.assertIn('observe(WorkshopService.PANEL, front ? 1 : 0)', activity)
        self.assertIn('panelChanged(message.arg1 == 1, message.replyTo)', service)
        self.assertIn('checkNotice(panel.visible(screenOn()))', service)

    @unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'Java yok')
    def test_karar(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (work / 'Dene.java').write_text(DENE, encoding='utf-8')
        subprocess.run(['javac', '-encoding', 'UTF-8', '-d', str(work / 'out'), str(JAVA / 'PanelWatch.java'), str(work / 'Dene.java')],
                       check=True, capture_output=True)
        out = subprocess.run(['java', '-cp', str(work / 'out'), 'sanat.meczup.tablet.Dene'], check=True, capture_output=True, text=True).stdout
        print('\n  ' + '\n  '.join(out.split('\n')))
        self.assertEqual(out.splitlines(),
                         ['hic acilmadi=false', 'degisti=true', 'tekrar=false', 'bakiyor=true', 'ekran kapali=false', 'arkada=false',
                          'coktu=false', 'cokenin yerine=false'])


if __name__ == '__main__':
    unittest.main()
