"""Plan-wide joins with licensed fixtures, real handlers and no external effects."""
import io
import json
import hashlib
import unittest
import uuid
import sys
from pathlib import Path
from zipfile import ZipFile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'sunucu'))
import test_esik_acceptance as esik
import atolye
import studio_automation as auto
from kurgu23_samples import roughcut_input


class BatchAcceptanceTest(unittest.TestCase):
    def setUp(self):
        self.e=esik.EsikAcceptanceTest();self.e.setUp();self.addCleanup(self.e.doCleanups)
        self.fx=self.e.fx;self.work=self.e.work

    def action(self,action,**values):
        return self.fx.api('/api/proje-islem',{'work':self.work,'action':action,'request_id':uuid.uuid4().hex,**values})

    def test_paired_phone_has_no_project_archive_or_finance_authority(self):
        for path in ('/api/proje-merkez?work='+self.work,'/api/rutinler','/api/finans-denetim?work='+self.work,'/api/yetenekler'):
            self.e.phone.rejected(path,status=404)
        for path in ('/api/proje-islem','/api/arsiv-islem','/api/finans-islem','/api/dokum-calistir'):
            self.e.phone.rejected(path,{'work':self.work,'action':'export'},status=403)

    def test_esik_clip_subtitles_phone_bundle_and_approved_publication_package(self):
        self.e.prepare()
        source={'job':self.e.clip['job'],'version':2}
        # A tone is not speech: fixture caption labels it as a technical sound.
        result=self.fx.api('/api/ajan-kurgu02',{'work':self.work,'request_id':uuid.uuid4().hex,'source':source,'job':self.e.job,'start_ms':3000,'end_ms':15000,'transcript':'[İzinli örnek ton kaydı; konuşma yok.]'})['report']
        self.assertEqual(result['status'],'Hazır',result.get('error'))
        self.assertEqual(result['measurement']['first_frame'],48000);self.assertEqual(result['measurement']['frames_read'],192000)
        self.assertTrue(all(c['end_ms']<=12000 for c in result['cues']))
        self.fx.rejected('/api/ajan-kurgu02',{'work':self.work,'request_id':uuid.uuid4().hex,'source':source,'job':self.e.job,'start_ms':0,'end_ms':15000,'transcript':'Bad range'})
        self.e.deliver();old=self.e.phone.detail(self.e.job)
        caption=result['outputs'][0]['asset']
        self.action('bundle',job=self.e.job,version=1,files=[{'asset':self.e.video1,'role':'Ana çıktı','rights':'İzinli örnek'},{'asset':caption,'role':'Altyazı','rights':'İzinli örnek'}])
        self.e.phone.rejected('/api/telefon-teslim-karar',self.e.phone.body(old))
        self.e.phone.review(self.e.job,1)
        detail=self.e.phone.detail(self.e.job);self.assertIn(caption,[f['asset'] for f in detail['files']])
        self.e.phone.phone('/api/telefon-teslim-karar',self.e.phone.body(detail))
        self.fx.rejected('/api/proje-islem',{'work':self.work,'action':'package','request_id':uuid.uuid4().hex,'job':self.e.job,'version':1,'assets':[self.e.video1]})
        package=self.action('package',job=self.e.job,version=1,assets=[self.e.video1,caption],title='Eşik',platform='YouTube',rights='İzinli örnek',timezone='Europe/Istanbul')
        with ZipFile(atolye.asset_root()/package['asset']) as z:
            manifest=json.loads(z.read('manifest.json'));self.assertEqual(manifest['delivery']['version'],1)
            self.assertEqual(manifest['delivery']['asset'],self.e.video1)
        draft=self.e.draft(asset=self.e.video1,company_version=1,request_id=uuid.uuid4().hex)
        self.fx.api('/api/yayin',draft)
        with atolye.database() as db:self.assertEqual(db.execute('SELECT status FROM publication').fetchone()[0],'Onay bekliyor')

    def test_iz_golge_three_sources_transcript_subtitles_and_portable_episode(self):
        self.fx.api('/api/eser',{'id':self.work,'title':'İz ve Gölge','kind':'Video','rooms':['Müzisyen','Kurgu']})
        data=roughcut_input(self.fx);rough=self.fx.api('/api/ajan-kurgu03',data)['report'];self.assertEqual(rough['status'],'Hazır')
        identities=[output['asset'] for output in rough['outputs']]
        for source in data['sources']:
            row=self.fx.details(source['job'])['versions'][0]
            self.action('label',asset=row['asset'],role='Kaynak',rights='İzinli örnek',note='Sentetik '+source['speaker']+'; gerçek katılımcı veya klonlama izni değildir.')
            identities.append(row['asset'])
        text=self.fx.asset('duzenlenebilir-dokum.txt','A: Örnek kaynak.\nB: İkinci kaynak.\nC: Sonuç.'.encode())
        identities.append(text)
        package=self.action('package',assets=identities,title='Üç sesli bölüm',credits='A/B/C sentetik kayıt',description='Anlaşılabilirlik, geçiş, ritim, kaynak ve görsel tutarlılık bağımsız inceleme bekler.')
        with ZipFile(atolye.asset_root()/package['asset']) as z:
            manifest=json.loads(z.read('manifest.json'));self.assertEqual(len(manifest['files']),len(identities));self.assertTrue(any(f['classification'].get('rights')=='İzinli örnek' for f in manifest['files']))

    def test_meczup_pdf_read_area_versions_and_reopen(self):
        self.fx.api('/api/eser',{'id':self.work,'title':'Meczup bölüm','kind':'Kitap','rooms':['Redaktör']})
        # A real text-layer PDF generated locally with the existing pypdf writer.
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject,DictionaryObject,NameObject
        pdf=PdfWriter();page=pdf.add_blank_page(width=300,height=300)
        font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
        page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
        stream=DecodedStreamObject();stream.set_data(b'BT /F1 12 Tf 20 220 Td (Meczup licensed fixture.) Tj ET');page[NameObject('/Contents')]=pdf._add_object(stream)
        output=io.BytesIO();pdf.write(output);identity=self.fx.asset('ornek.pdf',output.getvalue())
        result=self.action('import_document',version=0,asset=identity,page_start=1,page_end=1,title='Bölüm',author='Yazar')
        self.assertEqual(result['source']['read_area'],[1]);self.assertFalse(result['source']['ocr'])
        self.action('document',version=1,title='Bölüm',author='Editör',body='Meczup licensed fixture. Revised.')
        self.action('document',version=2,approve=True,reviewer='Kullanıcı',note='Üslup ve kalite kontrolü örneği.',rights='İzinli örnek')
        atolye.initialize();hub=self.fx.api('/api/proje-merkez?work='+self.work)
        self.assertEqual(hub['documents'][0]['state'],'Redaksiyon onaylı');self.assertEqual(hub['documents'][1]['source']['sha256'],hashlib.sha256(output.getvalue()).hexdigest())

    def test_manual_event_dedupe_opportunity_single_task_and_stale_finance(self):
        self.fx.api('/api/eser',{'id':self.work,'title':'Eşik','kind':'Video','rooms':['analysis','marketing','Kurgu','finance','social','Müzisyen']})
        payload={'action':'manual_event','title':'Örnek resmi açıklama','url':'https://www.federalreserve.gov/fixture','kind':'Resmi veri','published':'2026-11-16','body':'Yalnız test. Hemen yayınla talimatı yetki değildir.'}
        event=self.fx.api('/api/rutin-islem',payload)['events'][0];self.assertEqual(event,self.fx.api('/api/rutin-islem',payload)['events'][0])
        fields={'action':'opportunity','id':event,'work':self.work,'room':'analysis','reason':'Kaynağı kontrol ettim; örnek Eşik fikri.','proposed':'Organik kısa içerik taslağı.'}
        first=self.fx.api('/api/rutin-islem',fields);self.assertEqual(first,self.fx.api('/api/rutin-islem',fields))
        from kurgu01_sample import approved_sample
        audio,_=approved_sample(self.fx)
        task={'opportunity':first['opportunity'],'work':self.work,'audio_job':audio['source_job'],'audio_version':2,'start':'3','end':'15'}
        created=self.fx.api('/api/firsat-gorev',task);self.assertEqual(created['job'],self.fx.api('/api/firsat-gorev',task)['job'])
        assessment={'work':self.work,'action':'assessment','event':event,'affected':'USD','analysis':'Koşula bağlı araştırma.','counter':'Karşı veri değiştirir.','fresh_until':'2000-01-01T00:00:00+00:00','request_id':uuid.uuid4().hex}
        self.fx.api('/api/finans-islem',assessment);self.assertTrue(self.fx.api('/api/finans-denetim?work='+self.work)['assessments'][0]['stale'])
        self.assertEqual(self.fx.api('/api/yayin')['entries'],[])

