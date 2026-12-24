"""C16: iş sürerken uygulama kapanırsa, yeniden açılınca iş 15 dakika beklemeden kaldığı yerden sürer. Kapanma gerçektir (süreç
öldürülür); iş sohbetten verilir."""
import hashlib
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import atolye
import model_usage
import paid_requests
import personal_runtime
import test_workflow_operations as fixtures
import workspace_tools as studio
from deneme_duzeni import SERVER, Atolye

SURE = 25  # açılıştan sonra sonuç bu kadar saniyede gelir (eskiden en az 5 ya da 15 dakika)


class Kapaninca(unittest.TestCase):
    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'

    def yarida_oldur(self, soz, sirada, kez=1):
        """İşi verir; modele ``sirada`` geçen istem gidince süreci öldürür. ``kez``: açılıp yine o anda kapanır."""
        for n in range(kez):
            geldi = threading.Event()

            def bekle(prompt):
                if sirada in prompt:
                    geldi.set()
                    return 40
            with Atolye(data=self.data, delay=bekle) as a:
                if soz and not n:
                    a.soyle(soz)
                self.assertTrue(geldi.wait(60), f'{sirada} hiç sorulmadı ({n})')
                a.process.kill()
                a.process.wait()

    def ac_ve_olc(self):
        with Atolye(data=self.data) as a:
            start = time.monotonic()
            geldi = a.bekle(lambda: a.oku("SELECT 1 FROM meczup_conversation WHERE answer LIKE '%talimatı için yazıldı%'"), SURE)
            took = time.monotonic() - start
            print(f'  yeniden açıldı → sonuç {took:.0f} saniyede' if geldi else f'  yeniden açıldı → {SURE} saniyede sonuç yok; ekranda: '
                  f"{a.api('/api/telefon-ozet')['live']['label']}")
            self.assertTrue(geldi)
            self.assertTrue(a.bekle(lambda: not a.oku("SELECT 1 FROM meczup_package_reads WHERE state='pending'"), SURE))  # son okuma da sürdü
            self.assertEqual(a.oku('SELECT COUNT(*) FROM chain_results')[0][0], 1)  # iş iki kez yapılmadı
            self.assertEqual(a.oku("SELECT COUNT(*) FROM personal_runs WHERE owner!=''")[0][0], 0)

    def test_ajan_yazarken_kapandi(self):
        self.yarida_oldur('Kuş evleri üzerine kısa bir yazı yaz', 'ajanısın')
        self.ac_ve_olc()

    def test_meczup_son_kez_okurken_kapandi(self):
        self.yarida_oldur('Kuş evleri üzerine kısa bir yazı yaz', 'KARAR: HAZIR')
        self.ac_ve_olc()

    def test_plan_yaparken_kapandi(self):
        self.yarida_oldur('Kuş evleri üzerine kısa bir yazı yaz', 'açılmayanlar')
        self.ac_ve_olc()

    def test_ust_uste_dort_kez_kapandi(self):
        """Tablet uygulamayı sık kapatır: kapanma işin deneme hakkını yemez."""
        self.yarida_oldur('Kuş evleri üzerine kısa bir yazı yaz', 'ajanısın', kez=4)
        self.ac_ve_olc()


class Kilit(unittest.TestCase):
    """Zor durumlar: başka süreç çalışırken, uzak araç işi tutarken, istek ücretliyken."""

    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def yarim(self, micros, owner='', job='is-1'):
        """Kapanan sürecin bıraktığı kayıt (biçimi yukarıdaki gerçek kapanmadan)."""
        run, now = '0' * 31 + '1', studio.stamp()
        rid = hashlib.sha256(f'{run}:0:1'.encode()).hexdigest()[:32]
        later = '2099-01-01T00:00:00+00:00'
        with atolye.database() as db:
            db.execute("INSERT INTO personal_runs(id,goal,work,contract,state,owner,lease_until,heartbeat,error,created) VALUES(?,'g','w','{}','running',?,?,?,'',?)",
                       (run, owner, later if owner else '', now, now))
            db.execute("INSERT INTO autonomous_goal_steps(goal,position,title,room,agent,status,job) VALUES('g',0,'t','Redaktör','Yazar','assigned',?)", (job,))
            db.execute("INSERT INTO personal_tool_operations(run,position,ordinal,tool,args,state,attempt,result,error,generation) VALUES(?,0,0,'model_draft','{}','running',1,'','','1')", (run,))
            if not owner:
                db.execute('INSERT INTO personal_position_leases VALUES(?,0,?,?)', (run, 'personal-eski', later))
            db.execute("INSERT INTO paid_requests VALUES(?,'Süreli çalışma model adımı','f','Çalışıyor',NULL,'',?)", (rid, now))
            db.execute("INSERT INTO model_usage VALUES('u','w',?,'p','m','Çalışıyor',?,NULL,NULL,'',?)", (job, micros, now))
            paid_requests.initialize(db)
            model_usage.initialize(db)
            db.commit()
            personal_runtime.yeniden_acildi(db)
            return (db.execute('SELECT state,attempt FROM personal_tool_operations WHERE run=?', (run,)).fetchone()[:],
                    bool(db.execute('SELECT 1 FROM paid_requests WHERE id=?', (rid,)).fetchone()),
                    db.execute('SELECT owner FROM personal_runs WHERE id=?', (run,)).fetchone()[0])

    def test_ucretsiz_istek_yeniden_sorulur(self):
        self.assertEqual(self.yarim(0), (('pending', 0), False, ''))

    def test_ucretli_istek_belirsiz_kalir(self):
        """Çift ücret olmaz: ücretli giden isteğin işlenip işlenmediği bilinmez, karar sahibindir (M26)."""
        self.assertEqual(self.yarim(4200), (('pending', 0), True, ''))

    def test_uzak_aracin_isine_dokunulmaz(self):
        self.assertEqual(self.yarim(0, owner='remote:abc'), (('running', 1), True, 'remote:abc'))

    def test_baska_surec_calisiyorsa_kira_alinmaz(self):
        code = ("import sys,pathlib; sys.path.insert(0,sys.argv[1]); import atolye; atolye.DB=pathlib.Path(sys.argv[2]); "
                "print(atolye.surec_kilidi(),flush=True); sys.stdin.read()")
        args = [sys.executable, '-c', code, str(SERVER), str(atolye.DB)]
        first = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.assertEqual(first.stdout.readline().strip(), 'True')
        second = subprocess.run(args, input='', capture_output=True, text=True)
        self.assertEqual(second.stdout.strip(), 'False')
        first.kill()
        first.communicate()
        self.assertEqual(subprocess.run(args, input='', capture_output=True, text=True).stdout.strip(), 'True')  # ölünce kilit düşer


if __name__ == '__main__':
    unittest.main()
