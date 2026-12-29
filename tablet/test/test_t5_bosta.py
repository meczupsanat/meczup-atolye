"""Tur 5 (24): Atölye boştayken yoklamaz, ama iş ve saat gecikmez. İş sohbetten verilir, sunucu gerçektir."""
import json
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import atolye
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye

SAY = '''
import json, threading, time
TUR = [0]
_asil = atolye._database_connection
def _sayarak():
    TUR[0] += threading.current_thread().name != 'MainThread' and 'process_request' not in threading.current_thread().name
    return _asil()
atolye._database_connection = _sayarak
def _yaz(yol=sys.argv[4] + '/tur.json'):
    while True:
        time.sleep(.5)
        try:
            open(yol, 'w').write(json.dumps(TUR[0]))
        except OSError:
            pass
threading.Thread(target=_yaz, daemon=True).start()
'''
SONUC = "SELECT COUNT(*) FROM meczup_conversation WHERE answer LIKE '%talimatı için yazıldı%'"


class Bosta(unittest.TestCase):
    def test_onay_beklerken_yoklamaz_ve_yeni_is_hemen_baslar(self):
        a = Atolye()
        a.extra = [SAY]
        with a:
            a.soyle('Kuş evleri üzerine kısa bir yazı yaz')
            self.assertTrue(a.bekle(lambda: a.oku(SONUC)[0][0] == 1, 60))
            sayac = lambda: a.api('/api/olaylar?since=-1')['version']
            tur = lambda: json.loads((a.data / 'tur.json').read_text())
            ilk, bagli = sayac(), tur()
            time.sleep(15)
            yazma, baglanti = sayac() - ilk, tur() - bagli
            print(f'  onay beklerken 15 saniyede: {yazma} yazma, {baglanti} veritabanı bağlantısı')
            self.assertLessEqual(yazma, 40)      # eskiden 700'den çok: açık ekranlar da her seferinde yenileniyordu
            self.assertLessEqual(baglanti, 400)  # eskiden 1000'den çok
            start = time.monotonic()
            a.soyle('Yel değirmenleri üzerine kısa bir yazı yaz')
            self.assertTrue(a.bekle(lambda: any('değirmen' in p for p in a.istemler('ajanısın')), 20))
            print(f'  boştayken verilen iş ajana {time.monotonic() - start:.1f} saniyede ulaştı')
            self.assertTrue(a.bekle(lambda: a.oku(SONUC)[0][0] == 2, 60))  # onay bekleyen iş yenisinin önünü kesmez


class Bekleme(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def olc(self, yap, sonra, since=None, **ayar):
        stop, start = threading.Event(), time.monotonic()
        zaman = threading.Timer(sonra, lambda: yap(stop))
        zaman.start()
        self.addCleanup(zaman.join)
        atolye.bosta_bekle(stop, atolye.CHANGES if since is None else since, **ayar)
        return time.monotonic() - start

    def test_degisince_uyanir(self):
        def yaz(_):
            with atolye.database() as db:
                db.execute("INSERT OR REPLACE INTO atelier_prefs VALUES('t5','1','')")
        self.assertLess(self.olc(yaz, 1.5), 2.5)
        self.assertLess(self.olc(lambda _: atolye.WAKE.set(), 1.5), 2.5)  # model anahtarı ve saati gelen iş yazmadan da uyandırır
        self.assertLess(self.olc(lambda _: None, 0, since=atolye.CHANGES - 1), 1.5)  # tur sürerken olan değişiklik kaçmaz

    def test_durdurma_beklenmez(self):
        self.assertLess(self.olc(lambda stop: stop.set(), .3), .8)
        self.assertLess(self.olc(lambda stop: stop.set(), 1.5), atolye.DURDU_MU + 2)

    def test_yayin_saatinde_bakar(self):
        """Takvimdeki paylaşım, işçi boştayken de saatinde yollanır; o arada sık sık bakılmaz."""
        due = datetime.now(timezone.utc) + timedelta(seconds=7)
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,created,platform,account,title,body,due,status,mode) VALUES('t5',?,'X','42','t','m',?,'Planlandı','live')",
                       (atolye.now(), due.isoformat(timespec='microseconds')))
        bakilan, stop = [], threading.Event()

        def tur():
            bakilan.append(datetime.now(timezone.utc))
        with patch.object(atolye, 'publication_worker_cycle', side_effect=tur):
            isci = threading.Thread(target=atolye.publication_worker, args=(stop,))
            isci.start()
            time.sleep(8.5)
            stop.set()
            isci.join(8)
        self.assertFalse(isci.is_alive())
        gec = min((t - due).total_seconds() for t in bakilan if t >= due)
        print(f'  saatinden {gec:.2f} saniye sonra bakıldı, o ana kadar {len(bakilan)} tur')
        self.assertLess(gec, 1)
        self.assertLessEqual(len(bakilan), 3)


if __name__ == '__main__':
    unittest.main()
