"""Tur 4 (22): kitabın dizini aynı anda sorulsa da bir kez kurulur. Eskiden her iş parçacığı kendi kopyasını kuruyordu: sohbet, üç
yürütücü ve gündem aynı anda sorunca kitap dosyası o kadar kez okunup dizinleniyordu."""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import atolye
import kitap_metni

SIIR = '\n'.join(f'Deneme dizesi numara {n} burada durur\nArdından gelen satır {n} yine uydurmadır\n' for n in range(40))


class KitapDizini(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        folder.mkdir()
        self.enterContext(mock.patch.object(atolye, 'DB', folder / 'atolye.sqlite3'))
        atolye.initialize()
        with atolye.database() as db:
            work, now = 'a' * 32, atolye.studio.stamp()
            db.execute('INSERT INTO works VALUES(?,?,?,?,?)', (work, 'Meczup: Bir Asıldan Arta Kalan', 'Kitap', '[]', now))
            db.execute('INSERT INTO document_versions(work,version,title,body,source,author,state,review,files,created) VALUES(?,?,?,?,?,?,?,?,?,?)',
                       (work, 1, 'Kitap', SIIR, '', 'sahip', 'taslak', '', '[]', now))
        for store in (kitap_metni._DIZIN, kitap_metni._SON, kitap_metni._OKUNAN):
            store.clear()

    def test_ayni_anda_bir_kez(self):
        made, real = [], kitap_metni.Dizin

        def slow(*args):
            made.append(1)
            time.sleep(.15)
            return real(*args)
        found, start = [], threading.Barrier(5)

        def ask():
            start.wait()
            with atolye.database() as db:
                found.append(kitap_metni.tasiyor(db, SIIR[:200]))
        with mock.patch.object(kitap_metni, 'Dizin', slow):
            threads = [threading.Thread(target=ask) for _ in range(5)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        print(f'\n  5 soru, {len(made)} kuruluş')
        self.assertEqual(found, [True] * 5)
        self.assertEqual(len(made), 1)


if __name__ == '__main__':
    unittest.main()
