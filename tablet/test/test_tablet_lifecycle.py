"""Exercise the embedded server and its startup recovery without an Android device."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SERVER = Path(__file__).resolve().parents[1] / 'sunucu'


class TabletLifecycleTest(unittest.TestCase):
    def run_server_script(self, script, data):
        subprocess.run([sys.executable, '-c', script, data], cwd=SERVER, check=True, timeout=10)

    def test_shutdown_finishes_current_task_without_claiming_next_task(self):
        with tempfile.TemporaryDirectory() as data:
            self.run_server_script("""
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from unittest.mock import patch

import android_atolye
import atolye

started = threading.Event()
complete = threading.Event()
process = atolye.process

def wait_for_shutdown(task):
    started.set()
    assert complete.wait(4)
    process(task)

with patch.object(atolye, 'process', wait_for_shutdown):
    info = android_atolye.start_tablet(sys.argv[1], 0, 0)
    with urlopen(info['admin_url'], timeout=2) as response:
        assert response.status == 200
    with atolye.database() as db:
        first = atolye.new_task(db, 'Birinci görev', 'Deneme', 'demo')
        second = atolye.new_task(db, 'İkinci görev', 'Deneme', 'demo')
    atolye.WAKE.set()
    assert started.wait(3)
    with ThreadPoolExecutor() as pool:
        result = pool.submit(android_atolye.stop_tablet, 4)
        assert android_atolye._runtime[2].wait(2)
        complete.set()
        assert result.result(5)
    with atolye.database() as db:
        states = dict(db.execute('SELECT id,state FROM tasks'))
        assert states == {first: 'Onay bekliyor', second: 'Kuyrukta'}, states
""", data)

    def test_restart_records_interruption_and_preserves_uncertain_publication(self):
        with tempfile.TemporaryDirectory() as data:
            self.run_server_script("""
import sys
from pathlib import Path
from unittest.mock import patch

import atolye

atolye.DB = Path(sys.argv[1]) / 'Meczup' / 'atolye.sqlite3'
atolye.initialize()
with atolye.database() as db:
    task = atolye.new_task(db, 'Kesilen görev', 'Deneme', 'demo')
    db.execute("UPDATE tasks SET state='Çalışıyor' WHERE id=?", (task,))
    db.execute('''INSERT INTO publication(id,platform,account,title,body,due,status,created,mode)
                  VALUES ('send','X','test','Deneme','İçerik',?,'Gönderiliyor',?,'live')''',
               (atolye.now(), atolye.now()))
for _ in range(2):
    atolye.initialize()
with patch.object(atolye, 'send_publication', side_effect=AssertionError('Tekrar gönderildi')):
    atolye.publication_tick()
with atolye.database() as db:
    assert db.execute('SELECT state FROM tasks WHERE id=?', (task,)).fetchone()[0] == 'Hata'
    events = db.execute('SELECT message FROM events WHERE task=? ORDER BY id', (task,)).fetchall()
    assert [event[0] for event in events] == ['Talimat alındı.', 'Görev sunucu kapanırken kesildi.']
    assert db.execute("SELECT status FROM publication WHERE id='send'").fetchone()[0] == 'Teslim durumu belirsiz'
""", data)
