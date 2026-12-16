"""L14: kabul ve küçük düzen.

Ö7: Atölye'nin kendisi bakabileceği "Gördün mü?" adımları (Başlangıç hafızası listesi, "şerit bir daha
çıkmıyor") sahibe sorulmaz, kendiliğinden geçer. Ö8: oda adları her yerde haritadakiyle aynı. Ekran
düzeni (K2 panel yerleşimi, Ö9 onay kutusu, Ö11 telefonda Gönder, Ö17 Onay kartı) tarayıcı testlerinde:
s16_kabul_browser, s9_telefon_browser, m15_sahip_bekleyen_browser.
"""
import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import atolye
import kabul_adimlari
import kabul_kendisi
import memory_seed
import room_files

WEB = Path(atolye.__file__).resolve().parent / 'web'


class SeedStepsCheckThemselves(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY=''))
        atolye.initialize()

    def check(self, step):
        with atolye.database() as db:
            return kabul_kendisi.check(db, step, {})

    def test_both_seed_steps_are_atolyes_own(self):
        self.assertEqual(kabul_kendisi.mode_of('s6-serit'), 'auto')
        self.assertEqual(kabul_kendisi.mode_of('s6-yukle'), 'auto')
        texts = {s['id']: s['do'] + ' ' + s['see'] for s in kabul_adimlari.STEPS}
        self.assertNotIn('kapatıp aç', texts['s6-yukle'])
        self.assertNotIn('yükleyebiliyorum', texts['s6-serit'])

    def test_list_is_read_from_the_seed(self):
        state, line = self.check('s6-serit')
        self.assertEqual(state, kabul_kendisi.OK)
        self.assertTrue(line.startswith(f'{len(memory_seed.SEED)} karar kapsamıyla listeleniyor'), line)
        self.assertIn('Ses ve Yankı', line)

    def test_strip_gone_is_verified_after_the_next_open(self):
        self.assertEqual(self.check('s6-yukle')[0], kabul_kendisi.WAIT)  # sahip henüz karar vermedi
        with atolye.database() as db:
            memory_seed.load(db, {'confirmed': True, 'exclude': [17]})
        state, line = self.check('s6-yukle')
        self.assertEqual(state, kabul_kendisi.WAIT, line)
        self.assertIn('16 başlangıç kararı', line)
        with atolye.database() as db:
            later = (datetime.now(timezone.utc) + timedelta(seconds=5)).isoformat(timespec='microseconds')
            db.execute('INSERT OR REPLACE INTO acceptance_meta VALUES(?,?)', ('last_boot', later))
            self.assertNotEqual(memory_seed.state(db)['state'], 'pending')  # şerit yalnız "pending"te çıkar
        state, line = self.check('s6-yukle')
        self.assertEqual(state, kabul_kendisi.OK, line)
        self.assertIn('şerit sorulmadı', line)

    def test_declined_seed_also_passes(self):
        with atolye.database() as db:
            memory_seed.decline(db)
            later = (datetime.now(timezone.utc) + timedelta(seconds=5)).isoformat(timespec='microseconds')
            db.execute('INSERT OR REPLACE INTO acceptance_meta VALUES(?,?)', ('last_boot', later))
        state, line = self.check('s6-yukle')
        self.assertEqual(state, kabul_kendisi.OK, line)
        self.assertIn('reddedildi', line)


class RoomNamesMatchTheMap(unittest.TestCase):
    def test_screen_names_are_the_map_names(self):
        source = (WEB / 'atolye.js').read_text(encoding='utf-8')
        block = source[source.index('const rooms = {') + len('const rooms = '):source.index('};') + 1]
        rooms = json.loads(block)
        for key, name in room_files.ROOM_NAMES.items():
            self.assertEqual(rooms[key]['name'], name, key)
        self.assertNotIn('graphLabels', source)  # haritanın ayrı ad listesi yok, tek kaynak

    def test_no_old_long_names_on_screen(self):
        old = re.compile(r'Sosyal Medya Odası|Reklam ve Pazarlama Odası|İş Birlikleri ve Yazışma')
        for path in [*WEB.glob('*.js'), *WEB.parent.glob('*.py')]:
            self.assertIsNone(old.search(path.read_text(encoding='utf-8')), path.name)


class LayoutRules(unittest.TestCase):
    def test_checkbox_sits_beside_its_label(self):
        css = (WEB / 'stil.css').read_text(encoding='utf-8')
        self.assertIn('label:has(> input[type=checkbox])', css)
        self.assertRegex(css, r'input\[type=checkbox\], input\[type=radio\] \{ width: auto;')

    def test_window_leaves_the_acceptance_strip_free(self):
        css = (WEB / 'stil.css').read_text(encoding='utf-8')
        self.assertIn('body.acceptance-reserve:not(.phone) #desk-dialog[open]:not(.window-positioned)', css)
        self.assertIn('function acceptanceReserve()', (WEB / 'kabul.js').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
