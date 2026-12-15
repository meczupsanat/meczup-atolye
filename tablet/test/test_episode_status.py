"""Factual status, cost accounting, actual package serialization and media leases."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import threading
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import atolye
import episode_package
import episode_status
import local_studio_tools as tools
import model_usage
import personal_runtime
import workspace_tools as studio
import test_episode_package as package_fixtures
from test_gel022 import identity, wav


class EpisodeStatusTests(unittest.TestCase):
    def setUp(self):
        self.episode=package_fixtures.EpisodePackageTests();self.episode.setUp();self.addCleanup(self.episode.doCleanups)
        self.fx=self.episode.fx;self.work=self.episode.work

    def test_literal_publication_states_and_local_chat_no_model_or_new_job(self):
        self.episode.ready()
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (identity(),'YouTube','fixture','Fixture','Fixture',self.work,studio.stamp(),'YouTube özel yüklendi',studio.stamp(),'manual'))
            report=episode_status.summary(db,self.work,atolye.asset_root())
            self.assertTrue(report['ready_for_local_package']);self.assertEqual(report['executing'],[])
            self.assertIn('YouTube özel yüklendi',report['message']);self.assertNotIn('kamuya yayımlandı',report['message'])
        result=self.fx.api('/api/meczup-sohbet',{'mode':'local','request_id':identity(),'message':'Eşik ne durumda?','include_shared':False})
        self.assertIn('Sıradaki adım',result['reply']);self.assertIn('özel yüklendi',result['reply'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)

    def test_planned_reserved_spent_and_other_currencies_are_separate(self):
        data=self.episode.model_data(False);shown=self.fx.api('/api/kisisel-calisma-onizle',data)
        run=self.fx.api('/api/kisisel-calisma',{**data,'approval':shown['approval'],'confirmed':True})
        maximum=shown['operations'][0]['args']['maximum_micros']
        with atolye.database() as db:
            model_usage.record(db,identity(),self.work,'fixture','fixture','fixture','Tamamlandı',100)
            model_usage.record(db,identity(),self.work,'fixture','fixture','fixture','Belirsiz',200)
            model_usage.record(db,identity(),self.work,'fixture','fixture','fixture','Belirsiz',None)
            db.execute('INSERT INTO usage_records VALUES(?,?,?,?,?,?,?,?,?,?,?)',(identity(),self.work,'native','fixture','10','3','','2','TRY','fixture',studio.stamp()))
            cost=episode_status.costs(db,self.work)
            self.assertEqual(cost['spent_micros'],100);self.assertEqual(cost['held_micros'],200)
            self.assertEqual(cost['unknown_amounts'],1);self.assertEqual(cost['planned_unreserved_micros'],maximum)
            self.assertEqual(cost['other_ledger']['TRY']['confirmed'],'2')
            request=hashlib.sha256((run['id']+':0:').encode()).hexdigest()[:32]
            db.execute('INSERT INTO paid_requests VALUES(?,?,?,?,?,?,?)',(request,'fixture','fixture','Tamamlandı','{}','',studio.stamp()))
            self.assertEqual(episode_status.costs(db,self.work)['planned_unreserved_micros'],0)

    def run_data(self,package):
        return {'work':self.work,'room':'Kurgu','agent':'Video Kurgucusu','request_id':identity(),
            'goal':'Onaylı yerel bölüm ZIP paketini hazırla.','duration_seconds':3600,
            'operations':[{'tool':'episode_package','args':{'package':package}}]}

    def begin(self,package):
        data=self.run_data(package);shown=self.fx.api('/api/kisisel-calisma-onizle',data)
        return self.fx.api('/api/kisisel-calisma',{**data,'approval':shown['approval'],'confirmed':True})

    def test_two_real_package_jobs_share_one_heavy_slot_and_wait_does_not_consume_attempt(self):
        package=self.episode.package()['package'];one=self.begin(package);two=self.begin(package)
        entered=threading.Event();release=threading.Event();calls=[];actual=tools.execute
        def execute(*args,**kwargs):
            calls.append(1)
            if len(calls)==1:entered.set();self.assertTrue(release.wait(5))
            return actual(*args,**kwargs)
        with patch.object(tools,'execute',side_effect=execute),ThreadPoolExecutor(max_workers=1) as pool:
            first=pool.submit(personal_runtime.cycle,atolye.database,atolye.asset_root(),worker='one')
            try:
                self.assertTrue(entered.wait(3))
                result=personal_runtime.cycle(atolye.database,atolye.asset_root(),worker='two')
                self.assertEqual(result['kind'],'resource_waiting');self.assertEqual(len(calls),1)
                with atolye.database() as db:self.assertEqual(personal_runtime.status(db,two['id'])['operations'][0]['attempt'],0)
            finally:release.set()
            self.assertEqual(first.result(5)['kind'],'tool_completed')
            self.assertEqual(personal_runtime.cycle(atolye.database,atolye.asset_root(),worker='two')['kind'],'tool_completed')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM local_resource_leases').fetchone()[0],0)
            outputs=[json.loads(row[0])['outputs'][0] for row in db.execute('SELECT result FROM personal_tool_operations ORDER BY run')]
        self.assertEqual(len(outputs),2)
        for output in outputs:
            with ZipFile(atolye.asset_root()/output['asset']) as zipped:self.assertIn('manifest.json',zipped.namelist())

    def test_expired_heavy_lease_is_recovered(self):
        package=self.episode.package()['package'];self.begin(package)
        with atolye.database() as db:db.execute('INSERT INTO local_resource_leases VALUES(?,?,?)',('heavy_media','crashed','2000-01-01'))
        self.assertEqual(personal_runtime.cycle(atolye.database,atolye.asset_root())['kind'],'tool_completed')

    def test_file_changed_during_zip_write_never_gets_persisted_as_valid_package(self):
        package=self.episode.package()['package'];original=ZipFile.open;changed=[]
        def open_member(zipped,name,mode='r',*args,**kwargs):
            if name=='files/'+self.episode.master and mode=='w' and not changed:
                changed.append(True);(atolye.asset_root()/self.episode.master).write_bytes(wav(1))
            return original(zipped,name,mode,*args,**kwargs)
        with patch.object(ZipFile,'open',open_member):
            error=self.fx.rejected('/api/bolum-islem',{'work':self.work,'action':'export','request_id':identity(),'package':package})
        self.assertTrue(changed);self.assertIn('ZIP yazımı sırasında değişti',error)
        with atolye.database() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM assets WHERE name='cok-dilli-bolum.zip'").fetchone()[0],0)


if __name__=='__main__':unittest.main()
