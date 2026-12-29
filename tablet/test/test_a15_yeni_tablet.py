"""A15: yeni tablette yedekten dönülebilir. Atölye'nin kendi yazdıkları sahibin verisi sayılmaz; sahip bir şey yapana
kadar boş kurulum yedeği kabul eder ve kendi boş gecesini yazmaz."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import atolye
import sahte_model
import backup_archive
import character_engine
import nightly_backup as nb
import workspace_tools as studio
from deneme_duzeni import Atolye
from test_s7_gece_yedegi import PASSWORD, T0, FakeDrive

OK = {'wifi': True, 'charging': True}


class YeniTabletDeneme(unittest.TestCase):
    def test_kirk_saniye_acik_kalan_bos_kurulum_yedekten_doner(self):
        """Gerçek sunucu: eski tablette iş verilir, gece yedeği alınır; yeni tablet 30. saniyedeki soruyu yaşar."""
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        shared = base / 'Meczup-Yedek'  # "Tablet içi" hedef: iki kurulum aynı klasörü görür
        with Atolye(key=False, data=base / 'eski' ) as old:
            old.soyle('Kuş evleri üzerine kısa bir yazı yaz')
            self.assertTrue(old.oku('SELECT title FROM works'))
        with patch.object(atolye, 'DB', base / 'eski' / 'atolye.sqlite3'):
            nb.set_target(atolye.database, 'tablet')
            nb.set_password(atolye.database, base / 'eski', PASSWORD)
            self.assertEqual(nb.cycle(atolye.database, base / 'eski', conditions=OK, now=T0, local_hour=2)['kind'], 'done')
        self.assertTrue(shared.is_dir())
        with Atolye(key=False, data=base / 'yeni') as new:
            asked = new.bekle(lambda: new.oku("SELECT answer FROM meczup_conversation WHERE answer LIKE 'Gece yedeği için%'"), 60)
            self.assertTrue(asked, 'Meczup parolayı sormadı')
            new.api('/api/gece-yedegi', {'action': 'target', 'target': 'tablet'})
            new.api('/api/gece-yedegi', {'action': 'password', 'password': PASSWORD, 'confirm': PASSWORD})
            found = new.api('/api/gece-yedegi', {'action': 'snapshots'})
            self.assertTrue(found['restore_here'], 'boş kurulum yedek kabul etmiyor')
            done = new.api('/api/gece-yedegi', {'action': 'restore_here', 'snapshot': found['snapshots'][0]['id']})
            self.assertNotIn('hata', done)
            self.assertIn('Kuş evleri', new.oku('SELECT title FROM works')[0][0])

MODEL = lambda _: json.dumps({'metinler': {'X': {'soz': 'takvimi', 'metin': 'Duvardaki takvim inceldi.'},
                                           'Instagram': {'soz': 'ışığı', 'metin': 'Bir pencerede ışık yanıyor.'}}, 'konu_turu': 'gün'})


class BosKurulumTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(atolye, 'API_KEY', ''))
        sahte_model.denetim_gecer(self)

    def fresh(self, name='yeni'):
        data = self.base / name / 'Meczup'
        data.parent.mkdir()
        db_patch = patch.object(atolye, 'DB', data / 'atolye.sqlite3')
        db_patch.start()
        self.addCleanup(db_patch.stop)
        atolye.initialize()
        atolye.on_launch()
        return data

    def test_atolyenin_kendi_yazdiklari_kayit_sayilmaz(self):
        data = self.fresh()
        atolye.backup_questions()
        character_engine.proactive_cycle(atolye.database, now=datetime(2026, 12, 31, 9, tzinfo=timezone.utc), model_call=MODEL,
                                         root=atolye.asset_root())
        with atolye.database() as db:
            self.assertTrue(db.execute('SELECT 1 FROM assets').fetchone(), 'özel gün kartı bekleniyordu')
        self.assertTrue(backup_archive.untouched_install(data))

    def test_sahibin_yaptigi_her_sey_kayittir(self):
        def says(db):
            db.execute("INSERT INTO meczup_conversation VALUES('t','r','merhaba','Merhaba.','local','Yerel',0,'','2026')")

        def edits_card(db):
            post = db.execute("SELECT id FROM character_posts WHERE media_asset_id!=''").fetchone()
            character_engine.decide_post(db, {'id': post['id'], 'decision': 'revise', 'note': 'kısalt'},
                                         root=atolye.asset_root())

        def own_file(db):
            db.execute("INSERT INTO assets(id,work,name,size,created) VALUES('a1','','not.txt',3,'2026')")

        def opens_work(db):
            studio.project(db, {'title': 'Fener', 'kind': 'Diğer', 'rooms': ['Redaktör']})

        for step in (says, edits_card, own_file, opens_work):
            with self.subTest(step=step.__name__):
                data = self.fresh(step.__name__)
                character_engine.proactive_cycle(atolye.database, now=datetime(2026, 12, 31, 9, tzinfo=timezone.utc), model_call=MODEL,
                                                 root=atolye.asset_root())
                self.assertTrue(backup_archive.untouched_install(data))
                with atolye.database() as db:
                    step(db)
                self.assertFalse(backup_archive.untouched_install(data))
        # Klasöre konan, Atölye'nin kaydında olmayan dosya da sahibindir.
        data = self.fresh('dosya')
        (data / 'eser-dosyalari').mkdir(exist_ok=True)
        (data / 'eser-dosyalari' / 'benim').write_text('benim')
        self.assertFalse(backup_archive.untouched_install(data))

    def test_google_baglanmadan_gecen_gece_eski_takimi_kaybettirmez(self):
        drive = FakeDrive()
        self.enterContext(patch.object(nb, '_urllib_http', drive))
        token = lambda: 'drv-token'  # noqa: E731
        old = self.fresh('eski')
        with atolye.database() as db:
            studio.project(db, {'title': 'Fener', 'kind': 'Diğer', 'rooms': ['Redaktör']})
        nb.set_password(atolye.database, old, PASSWORD)
        self.assertEqual(nb.cycle(atolye.database, old, drive_token=token, conditions=OK, now=T0, local_hour=2)['kind'], 'done')
        # Yeni tablet: parola girildi, Google henüz bağlı değil, gece geçti.
        new = self.fresh('yeni')
        atolye.backup_questions()
        nb.set_password(atolye.database, new, PASSWORD)
        night = nb.cycle(atolye.database, new, conditions=OK, now=T0 + timedelta(days=1), local_hour=2,
                         untouched=lambda: backup_archive.untouched_install(new))
        self.assertEqual(night['kind'], 'empty')
        self.assertFalse(nb.snapshots(nb.LocalStore(nb.tablet_folder(new)), '') if nb.tablet_folder(new).is_dir() else [])
        # Google bağlandı: eski gece bulunur.
        _, _, names = nb.available(atolye.database, new, token)
        self.assertEqual(len(names), 1)
        # Sahip iş verince yedek olağan başlar.
        with atolye.database() as db:
            studio.project(db, {'title': 'Yeni iş', 'kind': 'Diğer', 'rooms': ['Redaktör']})
        self.assertEqual(nb.cycle(atolye.database, new, drive_token=token, conditions=OK, now=T0 + timedelta(days=2),
                                  local_hour=2, untouched=lambda: backup_archive.untouched_install(new))['kind'], 'done')


if __name__ == '__main__':
    unittest.main()
