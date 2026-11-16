import hashlib
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile,ZIP_DEFLATED

import test_workflow_operations as fixtures
import atolye
import archive_crypto
import backup_archive as archives


class ArchiveSafetyTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        self.asset=self.fx.asset('özel.txt','İzinli test metni.'.encode());self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)

    def export(self):
        p=self.root/'backup.zip';archives.export_archive(atolye.DB.parent,p);return p

    def test_manifest_probe_roundtrip_and_same_size_corruption(self):
        p=self.export();self.assertFalse(archives.inspect_archive(p)['legacy'])
        with ZipFile(p) as z:entries={i.filename:z.read(i) for i in z.infolist()}
        member='eser-dosyalari/'+self.asset;entries[member]=b'x'*len(entries[member])
        bad=self.root/'bad.zip'
        with ZipFile(bad,'w') as z:
            for name,content in entries.items():z.writestr(name,content)
        with self.assertRaisesRegex(ValueError,'özeti'):archives.import_archive(bad,self.root/'target')
        self.assertFalse((self.root/'target').exists())

    def test_legacy_archive_still_imports(self):
        p=self.export();old=self.root/'old.zip'
        with ZipFile(p) as source,ZipFile(old,'w') as target:
            for name in source.namelist():
                if name!='manifest.json':target.writestr(name,source.read(name))
        self.assertTrue(archives.inspect_archive(old)['legacy'])

    def test_encryption_authentication_wrong_password_and_tamper(self):
        p=self.export();raw=p.read_bytes();encrypted=archive_crypto.encrypt(raw,'yerel-deneme-parolası')
        self.assertNotIn(b'atolye.sqlite3',encrypted)
        self.assertEqual(archive_crypto.decrypt(encrypted,'yerel-deneme-parolası'),raw)
        for data,password in ((encrypted,'yanlış-deneme-parolası'),(encrypted[:-1]+bytes([encrypted[-1]^1]),'yerel-deneme-parolası')):
            with self.assertRaises(ValueError):archive_crypto.decrypt(data,password)
        enc=self.root/'private.meczup';enc.write_bytes(encrypted)
        self.assertTrue(archives.inspect_archive(enc,'yerel-deneme-parolası')['valid'])

    def test_restore_pauses_external_execution_and_clears_pairing(self):
        payload={'work':self.fx.work,'asset':self.asset,'platform':'YouTube','mode':'test','title':'Deneme','body':'Yerel','account':'Örnek','due':'2099-01-01T12:00:00+00:00','cadence':0}
        publication=self.fx.api('/api/yayin',payload)['id']
        with atolye.database() as db:
            db.execute("UPDATE publication SET status='Planlandı',approved='now' WHERE id=?",(publication,));db.execute("INSERT INTO phone_session VALUES ('dummy')")
        p=self.export();target=self.root/'restored';archives.import_archive(p,target)
        with sqlite3.connect(target/'atolye.sqlite3') as db:
            self.assertEqual(db.execute('SELECT status,approved FROM publication').fetchone(),('Onay bekliyor',None));self.assertEqual(db.execute('SELECT COUNT(*) FROM phone_session').fetchone()[0],0)

    def test_low_disk_and_interrupted_copy_keep_existing_data(self):
        p=self.export();before=atolye.DB.read_bytes()
        with patch.object(archives.shutil,'disk_usage',return_value=type('Space',(),{'free':0})()):
            with self.assertRaisesRegex(ValueError,'alan'):archives.import_archive(p,self.root/'restored')
        self.assertEqual(atolye.DB.read_bytes(),before)

    def test_encrypted_native_entry_restores_only_to_new_target(self):
        encrypted=self.root/'private.meczup';encrypted.write_bytes(archive_crypto.encrypt(self.export().read_bytes(),'yerel-deneme-parolası'))
        target=self.root/'native-restore'
        with self.assertRaises(ValueError):archives.import_private_archive(encrypted,target,'yanlış-deneme-parolası')
        self.assertFalse(target.exists())
        archives.import_private_archive(encrypted,target,'yerel-deneme-parolası')
        self.assertEqual((target/'eser-dosyalari'/self.asset).read_bytes(),(atolye.asset_root()/self.asset).read_bytes())
        before=(target/'atolye.sqlite3').read_bytes()
        with self.assertRaises(ValueError):archives.import_private_archive(encrypted,target,'yerel-deneme-parolası')
        self.assertEqual((target/'atolye.sqlite3').read_bytes(),before)
