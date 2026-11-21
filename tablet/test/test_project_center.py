import io
import json
import hashlib
import unittest
import uuid
from urllib.parse import urlencode
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import test_phone_deliveries as phone_fixtures
import atolye
import project_center as center


class ProjectCenterTest(unittest.TestCase):
    def setUp(self):
        self.phone=phone_fixtures.PhoneDeliveriesTest();self.phone.setUp();self.addCleanup(self.phone.doCleanups)
        self.fx=self.phone.fx;self.work=self.fx.work
        self.fx.api('/api/eser',{'id':self.work,'title':'Eşik','kind':'Video','rooms':['Müzisyen','Kurgu','social','Redaktör']})

    def action(self,action,**data):return self.fx.api('/api/proje-islem',{'work':self.work,'action':action,'request_id':uuid.uuid4().hex,**data})

    def test_multi_file_bundle_changes_invalidate_old_phone_review(self):
        job,main=self.phone.pending(review=False);extra=self.fx.asset('altyazi.srt',b'1\n00:00:00,000 --> 00:00:01,000\nTest\n')
        old=self.phone.detail(job)
        files=[{'asset':main,'role':'Ana çıktı','rights':'İzinli örnek'},{'asset':extra,'role':'Altyazı','rights':'İzinli örnek'}]
        self.action('bundle',job=job,version=1,files=files)
        self.phone.rejected('/api/telefon-teslim-karar',self.phone.body(old))
        self.phone.review(job,1)
        current=self.phone.detail(job);self.assertEqual({f['asset'] for f in current['files']},{main,extra})
        self.assertEqual(self.phone.download(current,extra)[0],(atolye.asset_root()/extra).read_bytes())
        self.phone.phone('/api/telefon-teslim-karar',self.phone.body(current))
        self.fx.rejected('/api/proje-islem',{'work':self.work,'action':'bundle','request_id':uuid.uuid4().hex,'job':job,'version':1,'files':files})

    def test_changed_attachment_and_foreign_file_are_rejected(self):
        job,main=self.phone.pending(review=False);extra=self.fx.asset('extra.txt',b'abc')
        self.action('bundle',job=job,version=1,files=[{'asset':main,'role':'Ana çıktı','rights':'Kendi eserim'},{'asset':extra,'role':'Ek','rights':'Kontrol gerekiyor'}])
        (atolye.asset_root()/extra).write_bytes(b'def')
        self.phone.rejected('/api/telefon-teslim?'+urlencode({'job':job}))

    def test_reviewed_delivery_cannot_acquire_unreviewed_attachments(self):
        job,main=self.phone.pending();extra=self.fx.asset('unreviewed.txt',b'fixture')
        message=self.fx.rejected('/api/proje-islem',{'work':self.work,'action':'bundle','request_id':uuid.uuid4().hex,'job':job,'version':1,
            'files':[{'asset':main,'role':'Ana çıktı','rights':'Kendi eserim'},{'asset':extra,'role':'Ek','rights':'Kontrol gerekiyor'}]})
        self.assertIn('bağımsız denetimi tamamlandı',message)

    def test_document_versions_diff_review_and_docx_import(self):
        first=self.action('document',version=0,title='Deneme şiiri',body='Eşik sessiz.\nIşık bekler.',author='Yazar')
        with atolye.database() as db:
            db.execute('ALTER TABLE document_versions DROP COLUMN word_styles')
        atolye.initialize()
        second=self.action('document',version=1,title='Deneme şiiri',body='Eşik sessiz.\nIşık döner.',author='Editör')
        self.assertIn('-Işık bekler.',second['diff']);self.assertIn('+Işık döner.',second['diff'])
        self.fx.rejected('/api/proje-islem',{'work':self.work,'action':'document','request_id':uuid.uuid4().hex,'version':2,'approve':True,'reviewer':'Editör','note':'Kendi işim','rights':'Kendi eserim'})
        self.action('document',version=2,approve=True,reviewer='Kullanıcı',note='Üslup ve hakları kontrol ettim.',rights='Kendi eserim')
        imported=self.action('import_document',version=2,title='Belgeden devam',asset=first['files'][0]['asset'],author='Yazar')
        self.assertEqual(imported['source']['asset'],first['files'][0]['asset']);self.assertFalse(imported['source']['ocr'])
        with ZipFile(io.BytesIO((atolye.asset_root()/second['files'][0]['asset']).read_bytes())) as z:self.assertIn('Işık döner.',z.read('word/document.xml').decode())
        hub=self.fx.api('/api/proje-merkez?'+urlencode({'work':self.work}));self.assertEqual(len(hub['documents']),3)
        self.assertEqual(hub['documents'][1]['state'],'Redaksiyon onaylı')

    def test_imported_poem_keeps_word_format_after_edit_and_reopen(self):
        namespace = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
        raw = io.BytesIO()
        with ZipFile(raw, 'w') as archive:
            archive.writestr('word/document.xml', f"""
                <w:document xmlns:w="{namespace}"><w:body>
                  <w:p/>
                  <w:p><w:r><w:rPr><w:rStyle w:val="Emphasis"/></w:rPr><w:t>Birinci dize</w:t></w:r>
                    <w:r><w:br/><w:t>İkinci dize</w:t><w:tab/><w:t>Ara</w:t></w:r></w:p>
                  <w:p/><w:p><w:r><w:t>Son dize</w:t></w:r></w:p><w:p/>
                </w:body></w:document>""")
            archive.writestr('word/styles.xml', f"""
                <w:styles xmlns:w="{namespace}">
                  <w:style w:styleId="Emphasis"><w:basedOn w:val="PoemItalic"/></w:style>
                  <w:style w:styleId="PoemItalic"><w:rPr><w:i/></w:rPr></w:style>
                </w:styles>""")
        original = self.fx.asset('biçimli-şiir.docx', raw.getvalue())
        imported = self.action('import_document', version=0, title='Şiir', author='Yazar', asset=original)
        body = '\nBirinci dize\nİkinci dize\tAra\n\nSon dize\n'
        hub_url = '/api/proje-merkez?' + urlencode({'work': self.work})
        self.assertEqual(self.fx.api(hub_url)['documents'][0]['body'], body)
        atolye.initialize()
        edited_body = body.replace('Birinci', 'Başka').replace('İkinci', 'Öteki')
        edited = self.action('document', version=1, title='Şiir', author='Editör', body=edited_body)
        self.assertEqual(edited['source'], imported['source'])
        self.assertEqual(self.fx.api(hub_url)['documents'][0]['body'], edited_body)
        with ZipFile(atolye.asset_root() / edited['files'][0]['asset']) as archive:
            document = ET.fromstring(archive.read('word/document.xml'))
        w = '{' + namespace + '}'
        paragraphs = list(document.iter(w + 'p'))
        self.assertEqual(len(paragraphs), 5)
        self.assertTrue(all(not list(paragraphs[i]) for i in (0, 2, 4)))
        self.assertIsNotNone(paragraphs[1].find(f'.//{w}br'))
        self.assertIsNotNone(paragraphs[1].find(f'.//{w}tab'))
        styled = [r for r in paragraphs[1].iter(w + 'r') if r.find(f'{w}rPr/{w}i') is not None]
        self.assertEqual([r.findtext(w + 't') for r in styled], ['Başka dize'])
        preview = (atolye.asset_root() / edited['files'][1]['asset']).read_text()
        self.assertIn('<i>Başka dize</i>', preview)

    def test_turkish_text_limit_counts_characters_and_reports_invalid_encoding(self):
        text = 'a' * 99999 + 'ş'
        source = self.fx.asset('uzun-türkçe.txt', (text + 'Üç').encode('utf-8'))
        imported = self.action('import_document', version=0, title='Türkçe', author='Yazar', asset=source)
        self.assertTrue(imported['source']['partial'])
        self.assertEqual(imported['source']['read_area'], ['karakter 0–100000'])
        hub = self.fx.api('/api/proje-merkez?' + urlencode({'work': self.work}))
        self.assertEqual(hub['documents'][0]['body'], text)
        broken = self.fx.asset('bozuk.txt', b'\xff')
        error = self.fx.rejected('/api/proje-islem', {'work': self.work, 'action': 'import_document',
            'request_id': uuid.uuid4().hex, 'version': 1, 'title': 'Metin', 'author': 'Yazar', 'asset': broken})
        self.assertIn('geçerli UTF-8 değil', error)

    def test_imported_package_notes_remain_provenance_after_reimport_and_local_label(self):
        filename = 'gönderilen-kaynak.txt'
        asset = self.fx.asset(filename, b'Kaynak')
        self.action('label', asset=asset, role='Kaynak', rights='Kendi eserim', note='Gönderenin notu')
        package = self.action('package', assets=[asset], title='Birlikte çalışma')
        target = self.fx.api('/api/eser', {'title': 'Ekipte açılan', 'kind': 'Video', 'rooms': ['Kurgu']})['id']
        raw = (atolye.asset_root() / package['asset']).read_bytes()
        uploaded = self.fx.api('/api/eser-dosya?' + urlencode({'work': target, 'name': 'ekip.zip',
            'request_id': uuid.uuid4().hex}), binary=raw)['id']
        request = {'work': target, 'action': 'import_package', 'asset': uploaded}
        imported = self.fx.api('/api/proje-islem', {**request, 'request_id': uuid.uuid4().hex})
        rerun = self.fx.api('/api/proje-islem', {**request, 'request_id': uuid.uuid4().hex})
        self.assertEqual(rerun['mapping'], imported['mapping'])
        hub_url = '/api/proje-merkez?' + urlencode({'work': target})
        files = [f for f in self.fx.api(hub_url)['files'] if f['name'] == filename]
        self.assertEqual(len(files), 1)
        self.assertIsNone(files[0]['rights'])
        self.assertEqual(files[0]['package_origins'], [{'package_sha256': hashlib.sha256(raw).hexdigest(),
            'source_asset': asset, 'source_title': 'Eşik', 'role': 'Kaynak', 'rights': 'Kendi eserim',
            'notes': 'Gönderenin notu'}])
        self.fx.api('/api/proje-islem', {'work': target, 'action': 'label', 'request_id': uuid.uuid4().hex,
            'asset': imported['mapping'][asset], 'role': 'Taslak', 'rights': 'Kontrol gerekiyor', 'note': 'Hedef incelemesi'})
        atolye.initialize()
        record = next(f for f in self.fx.api(hub_url)['files'] if f['name'] == filename)
        self.assertEqual(record['rights'], 'Kontrol gerekiyor')
        self.assertEqual(record['package_origins'], files[0]['package_origins'])

    def test_same_request_and_portable_package_keep_files_without_grants(self):
        data={'work':self.work,'action':'document','request_id':'a'*32,'version':0,'title':'Metin','body':'Saklanan metin.','author':'Yazar'}
        first=self.fx.api('/api/proje-islem',data);self.assertEqual(first,self.fx.api('/api/proje-islem',data))
        identity=first['files'][0]['asset'];package=self.action('package',assets=[identity],title='Meczup paketi',rights='Yazar incelemesi gerekiyor')
        self.action('import_package',asset=package['asset'])
        self.action('import_package',asset=package['asset'])
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM assets WHERE name=?',('metin-v1.docx',)).fetchone()[0],1)

    def test_scoped_share_expires_revokes_and_cannot_be_voice_cloning_permission(self):
        identity=self.fx.asset('speech.wav',b'fixture')
        grant=self.action('share',assets=[identity],purpose='Döküm',hours=1,confirmed=True)
        with atolye.database() as db:
            record=center.asset(db,atolye.asset_root(),self.work,identity);center.require_share(db,self.work,grant['id'],'Döküm',[record])
        self.action('share',revoke=grant['id'])
        with atolye.database() as db:
            with self.assertRaises(ValueError):center.require_share(db,self.work,grant['id'],'Döküm',[record])
        self.fx.rejected('/api/proje-islem',{'work':self.work,'action':'share','request_id':uuid.uuid4().hex,'assets':[identity],'purpose':'Ses klonlama','confirmed':True})

    def test_series_cycle_comment_task_and_same_source_snapshot(self):
        second=self.fx.api('/api/eser',{'title':'Bekleyiş','kind':'Şarkı','rooms':['Kurgu']})['id']
        self.action('profile',parent=second,series='Bekleyiş / altı eser',kind='Ses ve Yankı',preferences='Sade dil.')
        self.fx.rejected('/api/proje-islem',{'work':second,'action':'profile','request_id':uuid.uuid4().hex,'parent':self.work,'series':'Döngü','kind':'seri'})
        identity=self.fx.asset('brief.txt',b'approved context')
        comment=self.action('comment',asset=identity,at_ms=3000,note='Açılış düzelsin.',make_task=True,room='Kurgu')
        self.assertTrue(comment['job']);self.assertIn(comment['source_sha256'],self.fx.details(comment['job'])['brief'])

    def test_encrypted_backup_download_is_not_added_to_project_assets(self):
        response=self.fx.api('/api/arsiv-islem',{'action':'export','password':'yalnız-deneme-parolası'})
        with atolye.database() as db:self.assertIsNone(db.execute('SELECT id FROM assets WHERE id=?',(response['asset'],)).fetchone())
        request=phone_fixtures.fixtures.Request(self.fx.address+'/api/eser-indir?'+urlencode({'id':response['asset']}),headers={'Authorization':'Bearer '+atolye.TOKEN})
        with phone_fixtures.fixtures.urlopen(request) as r:raw=r.read()
        self.assertTrue(raw.startswith(b'MECZUP-AESGCM-1'))

    def test_unlock_returns_the_same_verified_plaintext(self):
        from unittest.mock import patch
        import archive_crypto
        import backup_archive
        import local_exports
        from pathlib import Path
        from tempfile import TemporaryDirectory
        password = 'example-local-password'
        with TemporaryDirectory() as temp:
            archive = Path(temp) / 'test.zip'
            backup_archive.export_archive(atolye.DB.parent, archive)
            clear = archive.read_bytes()
        identity = self.fx.asset('sample.meczup', archive_crypto.encrypt(clear, password))
        with patch.object(archive_crypto, 'decrypt', wraps=archive_crypto.decrypt) as decrypt:
            result = self.fx.api('/api/arsiv-islem', {
                'action': 'unlock', 'work': self.work, 'asset': identity, 'password': password,
            })
            decrypt.assert_called_once()
        self.assertTrue(result['verification']['valid'])
        self.assertEqual(local_exports.get(result['asset']).read_bytes(), clear)

    def test_same_upload_request_replays_and_changed_body_is_rejected(self):
        path='/api/eser-dosya?'+urlencode({'work':self.work,'name':'kayip-yanit.txt','request_id':'b'*32})
        first=self.fx.api(path,binary=b'fixture');self.assertEqual(first['id'],self.fx.api(path,binary=b'fixture')['id'])
        with self.assertRaises(phone_fixtures.fixtures.HTTPError):self.fx.api(path,binary=b'changed')
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM assets WHERE name=?',('kayip-yanit.txt',)).fetchone()[0],1)

    def test_measurement_is_evidence_for_one_next_trial_not_fake_platform_signal(self):
        self.fx.api('/api/eser',{'id':self.work,'title':'Eşik','kind':'Video','rooms':['analysis','Kurgu']})
        import work_reporting
        with atolye.database() as db:work_reporting.save_measurement(db,self.work,'fixture-video',{'account':{'id':'fixture-account'},'start':'2026-11-01','end':'2026-11-15','title':'Örnek video','metrics':{'views':123,'averageViewDuration':4.5}})
        fields={'account':'fixture-account','video':'fixture-video','start':'2026-11-01','end':'2026-11-15','reason':'Yalnız kendi kanal ölçümü; genel trend değil.','proposed':'İlk geçişi daha erken sınayalım.'}
        first=self.action('measurement_opportunity',**fields);self.assertEqual(first,self.action('measurement_opportunity',**fields))
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM opportunities').fetchone()[0],1)
