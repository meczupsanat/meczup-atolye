"""D7 pil muafiyeti durumu ve D8 kaçan zamanlı iş bildirimi."""
import sqlite3
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import device_power
import finance_desk
import nightly_backup
import schedule_watch

TZ = timezone(timedelta(hours=3))  # İstanbul


def _at(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=TZ).astimezone(timezone.utc)


class ScheduleWatchTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        schedule_watch.initialize(self.db)
        nightly_backup.initialize(self.db)
        finance_desk.initialize(self.db)
        self.posts = []

    def tearDown(self):
        self.db.close()

    def _post(self, db, key, text):
        self.posts.append((key, text))
        return True

    def _check(self, now, password_set=True):
        return schedule_watch.check(self.db, now=now, tz=TZ, password_set=password_set, post=self._post)

    def _beat(self, t, db=None):
        schedule_watch.beat(db or self.db, t, saat=(t.timestamp(), 0))  # cihaz uyudu, süreç aynı (öteki nedenler: test_t4_saatli_is)

    def _beats(self, start, end, every=timedelta(minutes=5)):
        t = start
        while t <= end:
            self._beat(t)
            t += every

    def test_sleeping_tablet_missed_backup_is_said_once_with_reason(self):
        self._beats(_at(5, 20), _at(5, 23))           # akşam uyanık
        self._beat(_at(6, 7, 30))   # sabah uyandı: 23:00 → 07:30 boşluk
        found = self._check(_at(6, 7, 31))
        self.assertEqual([m['job'] for m in found], ['gece-yedegi'])
        self.assertEqual(self.posts[0][1], 'Dün gece yedek alınmadı · tablet uykudaydı. Bu gece yeniden denerim.')
        self.assertEqual(self._check(_at(6, 7, 40)), [])  # aynı gün ikinci kez söylenmez
        self.assertEqual(len(self.posts), 1)

    def test_waiting_for_wifi_and_charge_is_the_reason_when_awake(self):
        self._beats(_at(5, 20), _at(6, 7))
        self.db.execute("UPDATE nightly_backup SET last_wait='Wi-Fi ve şarj bekleniyor'")
        found = self._check(_at(6, 7))
        self.assertEqual(found[0]['reason'], 'Wi-Fi ve şarj yoktu')

    def test_successful_backup_or_no_password_or_first_day_is_silent(self):
        self._beats(_at(5, 20), _at(6, 7))
        self.db.execute('UPDATE nightly_backup SET last_ok=?', (_at(6, 2).isoformat(),))
        self.assertEqual(self._check(_at(6, 7)), [])
        self.db.execute("UPDATE nightly_backup SET last_ok=''")
        self.assertEqual(self._check(_at(6, 7), password_set=False), [])
        fresh = sqlite3.connect(':memory:')
        fresh.row_factory = sqlite3.Row
        for mod in (schedule_watch, nightly_backup, finance_desk):
            mod.initialize(fresh)
        schedule_watch.beat(fresh, _at(6, 6, 30))  # ilk kurulum sabahı
        self.assertEqual(schedule_watch.check(fresh, now=_at(6, 7), tz=TZ, password_set=True, post=self._post), [])

    def test_missed_finance_report_after_grace(self):
        self._beats(_at(6, 7), _at(6, 7, 30))
        self._beat(_at(6, 10, 30))
        self.db.execute('UPDATE nightly_backup SET last_ok=?', (_at(6, 2).isoformat(),))
        self.assertEqual(self._check(_at(6, 9)), [])  # 10:00'dan önce bekler
        found = self._check(_at(6, 10, 30))
        self.assertEqual(found[0]['job'], 'finans-ozeti')
        self.assertIn('08:00 piyasa özeti yazılmadı · tablet uykudaydı', self.posts[-1][1])


class DevicePowerTests(unittest.TestCase):
    def test_desktop_has_no_battery_rule(self):
        self.assertEqual(device_power.status()['android'], False)

    def test_android_reads_exemption_and_reminds_huawei_launch_manager(self):
        class Manager:
            def isIgnoringBatteryOptimizations(self, pkg):
                return pkg == 'sanat.meczup.atolye'

        class App:
            def getSystemService(self, name):
                return Manager()

            def getPackageName(self):
                return 'sanat.meczup.atolye'

        classes = {
            'com.chaquo.python.Python': types.SimpleNamespace(
                getPlatform=lambda: types.SimpleNamespace(getApplication=lambda: App())),
            'android.content.Context': types.SimpleNamespace(POWER_SERVICE='power'),
            'android.os.Build': types.SimpleNamespace(MANUFACTURER='HUAWEI'),
        }
        with mock.patch.dict(sys.modules, {'java': types.SimpleNamespace(jclass=classes.__getitem__)}):
            st = device_power.status()
        self.assertEqual((st['android'], st['exempt']), (True, True))
        self.assertIn('Uygulama başlatma', st['huawei_step'])


if __name__ == '__main__':
    unittest.main()
