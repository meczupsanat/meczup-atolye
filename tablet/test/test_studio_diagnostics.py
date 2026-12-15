"""Metadata privacy, original-file protection and actual blank-target restore."""
from datetime import datetime,timedelta,timezone
import json
import sqlite3
import unittest
from unittest.mock import patch

import atolye
import backup_archive
import studio_diagnostics as diagnostics
import workspace_tools as studio
import test_episode_package as package_fixtures
from test_gel022 import identity,wav


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.episode=package_fixtures.EpisodePackageTests();self.episode.setUp();self.addCleanup(self.episode.doCleanups)
        self.fx=self.episode.fx;self.work=self.episode.work

    def test_export_omits_private_text_credentials_raw_errors_and_cleanup_proofs(self):
        secret='PRIVATE-ARTWORK-AND-CREDENTIAL-SENTINEL'
        with atolye.database() as db:
            db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',(identity(),self.work,'','','Karar',secret,None,None,None,studio.stamp()))
        with patch.object(atolye,'API_KEY',secret):
            saved=self.fx.api('/api/tani-islem',{'work':self.work,'action':'export','request_id':identity()})
        raw=(atolye.asset_root()/saved['asset']).read_text();report=json.loads(raw)
        self.assertNotIn(secret,raw);self.assertNotIn(atolye.TOKEN,raw);self.assertNotIn('proof',raw)
        import build_info
        self.assertEqual(report['application']['version'],build_info.VERSION)
        self.assertEqual(report['application']['id'],'sanat.meczup.atolye')
        self.assertEqual(report['counts']['works'],1)

    def staged(self,eligible):
        grant=identity();upload=identity();expires=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
        with atolye.database() as db:
            db.execute('INSERT INTO remote_tool_grants VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                (grant,identity(),identity(),0,0,'[]',expires,0,'completed' if eligible else 'claimed','','',studio.stamp()))
            db.execute('INSERT INTO remote_tool_uploads VALUES(?,?,?,?,?,?,?)',(upload,grant,'interim.bin',8,'fixture-hash',8,''))
        folder=atolye.asset_root().parent/'uzak-arac-gecici';folder.mkdir(exist_ok=True)
        (folder/upload).write_bytes(b'interim!')
        return upload,folder/upload

    def test_only_selected_abandoned_upload_is_cleaned_active_and_master_preserved(self):
        old,path=self.staged(True);active,active_path=self.staged(False)
        report=self.fx.api('/api/atolye-tani');rows={row['id']:row for row in report['temporary_files']}
        self.assertTrue(rows[old]['eligible']);self.assertFalse(rows[active]['eligible'])
        self.fx.rejected('/api/tani-islem',{'work':self.work,'action':'clean','request_id':identity(),'confirmed':True,'files':[{'id':active,'proof':'fake'}]})
        body={'work':self.work,'action':'clean','request_id':identity(),'confirmed':True,'files':[{'id':old,'proof':rows[old]['proof']}]}
        result=self.fx.api('/api/tani-islem',body);self.assertEqual(result['cleaned_files'],1)
        self.assertEqual(result['cleaned_bytes'],8);self.assertFalse(path.exists());self.assertTrue(active_path.exists())
        self.assertEqual((atolye.asset_root()/self.episode.master).read_bytes(),wav(2))
        self.assertEqual(self.fx.api('/api/tani-islem',body),result)

    def test_changed_staging_bytes_or_symlink_cannot_reuse_old_cleanup_proof(self):
        old,path=self.staged(True);report=self.fx.api('/api/atolye-tani');entry=report['temporary_files'][0]
        path.write_bytes(b'changed!')
        data={'work':self.work,'action':'clean','request_id':identity(),'confirmed':True,'files':[{'id':old,'proof':entry['proof']}]}
        self.fx.rejected('/api/tani-islem',data);self.assertTrue(path.exists())
        path.unlink();path.symlink_to(atolye.asset_root()/self.episode.master)
        self.fx.rejected('/api/tani-islem',{**data,'request_id':identity()})
        self.assertTrue(path.is_symlink());self.assertEqual((atolye.asset_root()/self.episode.master).read_bytes(),wav(2))

    def test_empty_target_restore_preserves_episode_hashes_and_drops_runtime_lease(self):
        self.episode.package()
        with atolye.database() as db:db.execute('INSERT INTO local_resource_leases VALUES(?,?,?)',('heavy_media','fixture-owner','2099-01-01'))
        archive=self.fx.base/'synthetic-backup.zip';backup_archive.export_archive(atolye.DB.parent,archive)
        self.assertTrue(backup_archive.inspect_archive(archive)['valid'])
        restored=self.fx.base/'blank-restore';backup_archive.import_archive(archive,restored)
        self.assertEqual((restored/'eser-dosyalari'/self.episode.master).read_bytes(),wav(2))
        with sqlite3.connect(restored/'atolye.sqlite3') as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM local_resource_leases').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM episode_packages').fetchone()[0],1)
        self.assertEqual((atolye.asset_root()/self.episode.master).read_bytes(),wav(2))


if __name__=='__main__':unittest.main()
