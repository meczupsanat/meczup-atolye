"""Tur 4 (20b, ADR-054): 08:00 özeti neden yazılmadı ve saati gelen iş cihazı nasıl uyandırır.

Eskiden kayıt "tablet uykudaydı ya da Atölye kapalıydı" diyordu, hangisi olduğu bilinmiyordu; tablet uyurken saati gelen işi
başlatacak bir şey de yoktu (işçilerin beklemesi uyuyan cihazda durur). Android'in saati burada yok: neyin ne zaman kurulduğu ve
bırakıldığı Java'nın kendisi küçük tutucularla çalıştırılarak, saatin hesabı ve işin kendisi Python'da denenir."""
import json
import shutil
import sqlite3
import subprocess
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import atolye
import finance_desk
import nightly_backup
import schedule_watch

TZ = timezone(timedelta(hours=3))
APP = Path(__file__).resolve().parents[1] / 'app/src/main'
JAVA = APP / 'java/sanat/meczup/tablet'


def _at(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=TZ).astimezone(timezone.utc)


class HangisiOldu(unittest.TestCase):
    """Aynı sabah üç ayrı nedenle kaçar; Meczup hangisi olduğunu söyler."""

    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)
        for part in (schedule_watch, nightly_backup, finance_desk):
            part.initialize(self.db)

    def sabah(self, sonra):
        """07:55'te uyanık, 10:30'da yeniden. ``sonra``: (süreç, cihazın açık kaldığı süre, uykusuz geçen süre)."""
        schedule_watch.beat(self.db, _at(29, 7, 55), surec='a', saat=(1000.0, 1000.0))
        surec, acik, uykusuz = sonra
        schedule_watch.beat(self.db, _at(29, 10, 30), surec=surec, saat=(1000.0 + acik, 1000.0 + uykusuz))
        said = []
        schedule_watch.check(self.db, now=_at(29, 10, 30), tz=TZ, post=lambda db, key, text: said.append(text))
        print('\n  ' + said[0])
        return said[0]

    def test_uyku(self):
        self.assertIn('yazılmadı · tablet uykudaydı.', self.sabah(('a', 9300, 120)))

    def test_kapanma(self):
        self.assertIn('yazılmadı · Atölye kapalıydı.', self.sabah(('b', 9300, 9300)))

    def test_cihaz_uyanik_surec_ayni(self):
        self.assertIn('yazılmadı · Atölye açıktı ama durmuştu.', self.sabah(('a', 9300, 9300)))

    def test_uyandi_ama_ag_yoktu(self):
        """Uyandırılıp veri alamadıysa neden uyku değildir."""
        schedule_watch.beat(self.db, _at(29, 7, 55), surec='a', saat=(0, 0))
        finance_desk._set_meta(self.db, 'last_failure', _at(29, 8, 1).isoformat())
        finance_desk._set_meta(self.db, 'last_error', 'Veri kaynaklarına ulaşılamadı.')
        self.assertIn('veri kaynaklarına ulaşılamadı', self.sabah(('a', 9300, 60)))

    def test_eski_kayit(self):
        """0.87-test.2'nin verisi: sütun sonradan gelir, nedeni bilinmeyen boşluk eskisi gibi söylenir."""
        self.db.executescript("DROP TABLE schedule_gaps; DROP TABLE schedule_heartbeat;"
                              "CREATE TABLE schedule_heartbeat(id INTEGER PRIMARY KEY CHECK(id=1), at TEXT NOT NULL, first TEXT NOT NULL);"
                              "CREATE TABLE schedule_gaps(id INTEGER PRIMARY KEY, start TEXT NOT NULL, end TEXT NOT NULL);")
        self.db.execute('INSERT INTO schedule_heartbeat VALUES(1,?,?)', (_at(29, 7, 55).isoformat(), _at(27, 1).isoformat()))
        schedule_watch.initialize(self.db)
        schedule_watch.initialize(self.db)
        schedule_watch.beat(self.db, _at(29, 10, 30))
        said = []
        schedule_watch.check(self.db, now=_at(29, 10, 30), tz=TZ, post=lambda db, key, text: said.append(text))
        self.assertIn('tablet uykudaydı ya da Atölye kapalıydı', said[0])


class SiradakiSaat(unittest.TestCase):
    """Cihaz yalnız saati belli iş için uyandırılır."""

    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        self.folder.mkdir()
        self.enterContext(mock.patch.object(atolye, 'DB', self.folder / 'atolye.sqlite3'))
        atolye.initialize()

    def sira(self, now, password=False):
        with atolye.database() as db:
            return schedule_watch.next_wake(db, now, TZ, password_set=password).astimezone(TZ)

    def test_saatler(self):
        ogrenme = self.sira(_at(28, 23))  # gece öğrenmesinin penceresi de saatli iştir
        self.assertLess(ogrenme, _at(29, 8))
        self.assertEqual(self.sira(_at(29, 7, 30)), _at(29, 8))
        self.assertEqual(self.sira(_at(28, 23), True), _at(29, 1))       # gece yedeği
        self.assertEqual(self.sira(_at(29, 1, 1), True), _at(29, 3))     # şarj yoktu: gece bitmeden iki kez daha
        with atolye.database() as db:
            db.execute('UPDATE nightly_backup SET last_ok=?', (_at(29, 1, 2).isoformat(),))
        self.assertNotIn(self.sira(_at(29, 1, 5), True).hour, (1, 3))    # alındı: o gece bir daha uyandırmaz

    def test_ozet_yazilamadiysa(self):
        with atolye.database() as db:
            finance_desk._set_meta(db, 'last_failure', _at(29, 8, 1).isoformat())
        self.assertEqual(self.sira(_at(29, 8, 2)), _at(29, 9, 1))        # kaynak dinlenmesi (bir saat) dolunca
        self.assertGreater(self.sira(_at(29, 10, 5)), _at(29, 20))       # bütün gün denenmez

    def test_planli_paylasim(self):
        with atolye.database() as db:
            atolye.studio.insert_publication(db, 'X', 'deneme', 'Başlık', 'Metin', '', None,
                                             _at(29, 14, 20).isoformat(timespec='microseconds'), None, 'live')
            db.execute("UPDATE publication SET status='Planlandı'")
        self.assertEqual(self.sira(_at(29, 12)), _at(29, 14, 20))
        with atolye.database() as db:
            db.execute("UPDATE publication SET status='Onay bekliyor'")  # onaysız gönderi için uyanılmaz
        self.assertNotEqual(self.sira(_at(29, 12)), _at(29, 14, 20))

    def test_uyaninca_is_yapilir(self):
        """Hizmetin çağırdığı köprü: özet o an yazılır, sıradaki saat döner; ikinci uyanış ikinci özet yazmaz."""
        import android_atolye
        mum = json.dumps([[int(time.time()) // 86400 * 86400 - i * 86400, 1, 1, 1, 100 - i, 1] for i in range(40)]).encode()

        def ag(url, *_, **__):
            if 'coinbase' not in url:
                raise OSError('kapalı')
            return mum
        with mock.patch.object(finance_desk, 'http_get', ag), mock.patch.object(finance_desk, 'REPORT_HOUR', 0), \
                mock.patch.object(atolye, 'API_KEY', ''):
            for _ in range(2):
                after = android_atolye.saati_geldi()
                self.assertGreater(after, time.time() * 1000 + 30000)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM finance_reports').fetchone()[0], 1)

    def test_ayni_anda_iki_ozet_istenmez(self):
        """Uyanınca işçinin kendi turu da denk gelebilir: modele bir kez sorulur."""
        import threading
        calls, written = [], []

        def cycle(database, **_):
            if not written:  # bugünün özeti yok: veri çekilir, modele sorulur, sonra yazılır
                calls.append(1)
                time.sleep(.2)
                written.append(1)
        with mock.patch.object(finance_desk, 'cycle', cycle):
            threads = [threading.Thread(target=atolye.finance_cycle) for _ in range(3)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(len(calls), 1)


TUTUCU = {
    'android/content/Context.java': '''package android.content; public class Context { public static final String ALARM_SERVICE="alarm", POWER_SERVICE="power";
 public static final int MODE_PRIVATE=0; public static boolean devam=true; public static RuntimeException baslamaz;
 public Object getSystemService(String n){ return n.equals("alarm")?new android.app.AlarmManager():new android.os.PowerManager(); }
 public SharedPreferences getSharedPreferences(String n,int m){ return (k,d)->devam; } public Context getApplicationContext(){return this;}
 public Object startForegroundService(Intent i){ if(baslamaz!=null) throw baslamaz; System.out.println("hizmet "+i.action); return null; }
 public Object startService(Intent i){ return startForegroundService(i); } }''',
    'android/content/SharedPreferences.java': 'package android.content; public interface SharedPreferences { boolean getBoolean(String k, boolean d); }',
    'android/content/Intent.java': 'package android.content; public class Intent { public String action=""; public Intent(Context c, Class<?> k){} public Intent setAction(String a){action=a;return this;} }',
    'android/content/BroadcastReceiver.java': 'package android.content; public abstract class BroadcastReceiver { public abstract void onReceive(Context c, Intent i); }',
    'android/app/PendingIntent.java': '''package android.app; public class PendingIntent { public static final int FLAG_IMMUTABLE=1, FLAG_UPDATE_CURRENT=2;
 public static PendingIntent getBroadcast(android.content.Context c,int r,android.content.Intent i,int f){return new PendingIntent();} }''',
    'android/app/AlarmManager.java': '''package android.app; public class AlarmManager { public static final int RTC_WAKEUP=0; public static boolean kesin=true, yalan=false;
 public boolean canScheduleExactAlarms(){return kesin;} public void cancel(PendingIntent p){System.out.println("iptal");}
 public void setExactAndAllowWhileIdle(int t,long a,PendingIntent p){ if(yalan) throw new SecurityException(); System.out.println("kesin "+a);}
 public void setAndAllowWhileIdle(int t,long a,PendingIntent p){System.out.println("yaklasik "+a);} }''',
    'android/os/Build.java': 'package android.os; public class Build { public static class VERSION { public static int SDK_INT=34; } }',
    'android/os/PowerManager.java': '''package android.os; public class PowerManager { public static final int PARTIAL_WAKE_LOCK=1;
 public WakeLock newWakeLock(int f,String n){return new WakeLock();}
 public static class WakeLock { boolean held; public void setReferenceCounted(boolean b){} public boolean isHeld(){return held;}
  public void acquire(long ms){held=true;System.out.println("uyanik en cok "+ms/60000+" dk");} public void release(){held=false;System.out.println("birakti");} } }''',
    'sanat/meczup/tablet/WorkshopService.java': 'package sanat.meczup.tablet; class WorkshopService { static final String WAKE="WAKE"; }',
    'Dene.java': '''package sanat.meczup.tablet; import android.app.AlarmManager; import android.content.*;
public class Dene { public static void main(String[] a) { Context c=new Context(); Intent i=new Intent(c,Dene.class);
 WakeReceiver.plan(c,1000); WakeReceiver.plan(c,1000); WakeReceiver.plan(c,2000);
 System.out.println("--saat geldi"); new WakeReceiver().onReceive(c,i); WakeReceiver.release(); WakeReceiver.release(); WakeReceiver.plan(c,2000);
 System.out.println("--izin yok"); AlarmManager.kesin=false; WakeReceiver.plan(c,3000); AlarmManager.kesin=true; AlarmManager.yalan=true; WakeReceiver.plan(c,4000);
 System.out.println("--sahip durdurdu"); WakeReceiver.plan(c,0); Context.devam=false; new WakeReceiver().onReceive(c,i);
 System.out.println("--android baslatmadi"); Context.devam=true; Context.baslamaz=new IllegalStateException(); new WakeReceiver().onReceive(c,i); } }''',
}


class AndroidinSaati(unittest.TestCase):
    @unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'Java yok')
    def test_kurar_uyandirir_birakir(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, body in TUTUCU.items():
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            (work / name).write_text(body, encoding='utf-8')
        subprocess.run(['javac', '-encoding', 'UTF-8', '-d', str(work / 'out'), str(JAVA / 'WakeReceiver.java'),
                        *(str(work / n) for n in TUTUCU)], check=True, capture_output=True)
        out = subprocess.run(['java', '-cp', str(work / 'out'), 'sanat.meczup.tablet.Dene'], check=True, capture_output=True, text=True).stdout
        print('\n  ' + '\n  '.join(out.splitlines()))
        self.assertEqual(out.splitlines(), [
            'kesin 1000', 'kesin 2000',                                       # aynı saat yeniden kurulmaz
            '--saat geldi', 'uyanik en cok 15 dk', 'hizmet WAKE', 'birakti', 'kesin 2000',
            '--izin yok', 'yaklasik 3000', 'yaklasik 4000',
            '--sahip durdurdu', 'iptal',                                      # durdurulan Atölye uyanmaz
            '--android baslatmadi', 'uyanik en cok 15 dk', 'birakti'])

    def test_baglantilar(self):
        name = '{http://schemas.android.com/apk/res/android}'
        root = ET.parse(APP / 'AndroidManifest.xml').getroot()
        app = root.find('application')
        receiver = next(r for r in app.findall('receiver') if r.get(name + 'name') == '.WakeReceiver')
        self.assertEqual(receiver.get(name + 'exported'), 'false')
        self.assertEqual(receiver.get(name + 'process'), app.find('service').get(name + 'process'))  # uyanıklığı hizmet bırakır
        self.assertIn('android.permission.WAKE_LOCK', {p.get(name + 'name') for p in root.findall('uses-permission')})
        service = (JAVA / 'WorkshopService.java').read_text(encoding='utf-8')
        due = service.split('private void runDue()')[1].split('\n    }\n')[0]
        self.assertIn('callAttr("saati_geldi")', due)
        self.assertIn('WakeReceiver.release()', due.split('finally')[1])
        self.assertIn('WakeReceiver.plan(this, 0)', service.split('private void finishStop()')[1].split('\n    }\n')[0])
        self.assertIn('notice.optLong("uyan"', service)


class TurdaSaat(unittest.TestCase):
    def test_bildirim_turu_saati_da_verir(self):
        import android_atolye
        import threading
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(atolye, 'DB', Path(temp) / 'Meczup/atolye.sqlite3'), \
                mock.patch.object(android_atolye, '_runtime', (None, None, threading.Event(), [], [])):
            atolye.DB.parent.mkdir()
            atolye.initialize()
            self.assertGreater(json.loads(android_atolye.owner_notice())['uyan'], time.time() * 1000)


if __name__ == '__main__':
    unittest.main()
