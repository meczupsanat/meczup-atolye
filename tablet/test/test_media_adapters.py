"""No real provider traffic: approved, single-call audio with durable recovery."""
import json
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock,patch

import test_workflow_operations as fixtures
from kurgu23_samples import subtitle_input
import atolye
import media_adapters as media
import project_center
import model_usage


class AudioAdapterTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        data,_=subtitle_input(self.fx)
        source=self.fx.details(data['source']['job'])['versions'][0]['asset']
        sharing=self.fx.api('/api/proje-islem',{'action':'share','request_id':uuid.uuid4().hex,'work':self.fx.work,'purpose':'Döküm','confirmed':True,'assets':[source]})
        self.data={'work':self.fx.work,'asset':source,'model':'gemini-3.8-flash','sharing':sharing['id'],'language':'Türkçe','request_id':uuid.uuid4().hex}
        # Bu sınıf fiyatı bilinmeyen model yolunu sınar; bilinen fiyat yolu KnownAudioTariffTest'te (yol haritası 4).
        unknown=patch.object(model_usage,'audio_tariff',return_value=None);unknown.start();self.addCleanup(unknown.stop)
        self.provider=Mock(return_value={'candidates':[{'content':{'parts':[{'text':json.dumps({'cues':[{'start_ms':0,'end_ms':500,'text':'Yalnız örnek kayıt.'}]})}]}}]})

    def approved(self):
        return {**self.data,**self.fx.api('/api/dokum-onizle',self.data),'confirmed':True}

    def run_audio(self,data):return media.run(atolye.database,atolye.asset_root(),data,atolye.TOKEN,'fake-key',self.provider)

    def test_separate_permissions_unknown_cost_and_exactly_one_provider_call(self):
        preview=self.approved();self.assertIsNone(preview['estimated_cost']);self.assertIn('bilinmiyor',preview['cost_note'])
        with self.assertRaises(ValueError):self.run_audio({**preview,'confirmed':False})
        self.provider.assert_not_called()
        first=self.run_audio(preview);self.assertEqual(first,self.run_audio(preview));self.assertEqual(self.provider.call_count,1)
        self.assertEqual(len(first['outputs']),2);self.assertIn(b' --> ',(atolye.asset_root()/first['outputs'][1]['asset']).read_bytes())
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM model_usage').fetchone()[0],'Belirsiz')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)

    def test_revoked_expired_and_changed_version_are_not_sent(self):
        data=self.approved()
        with atolye.database() as db:db.execute('UPDATE sharing_receipts SET expires=?',('2000-01-01T00:00:00+00:00',))
        with self.assertRaises(ValueError):self.run_audio(data)
        self.provider.assert_not_called()

    def test_budget_unknown_maximum_prevents_call(self):
        data=self.approved()
        with atolye.database() as db:model_usage.save_budget(db,{'work':self.fx.work,'micros':1_000_000})
        with self.assertRaises(RuntimeError):self.run_audio(data)
        self.provider.assert_not_called()
        with self.assertRaises(ValueError):self.run_audio(data)
        self.provider.assert_not_called()

    def test_registration_failure_recovers_raw_response_without_new_generation(self):
        data=self.approved()
        with patch.object(project_center,'save_file',side_effect=OSError('Disk/database fixture failure')):
            with self.assertRaises(OSError):self.run_audio(data)
        with self.assertRaises(ValueError):
            import yedekle
            yedekle.backup(atolye.DB.parent,self.fx.base/'blocked-backup')
        atolye.initialize()
        history=self.fx.api('/api/proje-merkez?work='+self.fx.work)['transcriptions']
        self.assertEqual(history[0]['id'],data['request_id']);self.assertEqual(history[0]['state'],'Belirsiz')
        result=self.run_audio(data);self.assertEqual(self.provider.call_count,1);self.assertEqual(len(result['outputs']),2)
        self.assertEqual(result,media.recover(atolye.database,atolye.asset_root(),data['request_id']))

    def test_ambiguous_timeout_and_concurrent_requests_never_generate_twice(self):
        data=self.approved();self.provider.side_effect=TimeoutError('Lost response')
        with self.assertRaises(TimeoutError):self.run_audio(data)
        with self.assertRaises(ValueError):self.run_audio(data)
        self.assertEqual(self.provider.call_count,1)
        self.data['request_id']=uuid.uuid4().hex;data=self.approved();self.provider.side_effect=None
        def attempt():
            try:return self.run_audio(data)
            except ValueError:return None
        with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(lambda _:attempt(),range(2)))
        self.assertEqual(self.provider.call_count,2)

    def test_malformed_provider_result_is_preserved_for_manual_transcription(self):
        self.provider.return_value={'candidates':[]};result=self.run_audio(self.approved())
        self.assertEqual(len(result['outputs']),1);self.assertIn('ham sonuç korundu',result['note'])

    def test_http_adapter_passes_selected_account_key_to_real_connector_contract(self):
        data=self.approved()
        with patch.object(atolye,'API_KEY','fake-account-key'),patch.object(atolye,'gemini_request',autospec=True,return_value=self.provider.return_value) as connector:
            result=self.fx.api('/api/dokum-calistir',data)
            self.assertEqual(connector.call_count,1)
            self.assertEqual(connector.call_args.args[0:2],('gemini-3.8-flash','generateContent'))
            self.assertEqual(connector.call_args.args[3],'fake-account-key')
            self.assertIn('inlineData',connector.call_args.args[2]['contents'][0]['parts'][1])
            self.assertEqual(self.fx.api('/api/dokum-calistir',data),result)
            self.assertEqual(connector.call_count,1)



class KnownAudioTariffTest(unittest.TestCase):
    """Yol haritası 4: Atölye ses dökümü fiyatını kendisi bilir; sahibe tarife sorulmaz."""
    approved=AudioAdapterTest.approved
    run_audio=AudioAdapterTest.run_audio

    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        data,_=subtitle_input(self.fx)
        source=self.fx.details(data['source']['job'])['versions'][0]['asset']
        sharing=self.fx.api('/api/proje-islem',{'action':'share','request_id':uuid.uuid4().hex,'work':self.fx.work,'purpose':'Döküm','confirmed':True,'assets':[source]})
        self.data={'work':self.fx.work,'asset':source,'model':'gemini-3.8-flash','sharing':sharing['id'],'language':'Türkçe','request_id':uuid.uuid4().hex}
        def provider(model,method,payload):
            if method=='countTokens':return {'totalTokens':1000}
            return {'candidates':[{'content':{'parts':[{'text':json.dumps({'cues':[{'start_ms':0,'end_ms':500,'text':'Yalnız örnek kayıt.'}]})}]}}],
                    'usageMetadata':{'promptTokenCount':1000,'candidatesTokenCount':20}}
        self.provider=Mock(side_effect=provider)

    def test_known_price_reserves_budget_without_saved_tariff(self):
        preview=self.approved()
        rate=model_usage.rate_for('gemini-3.8-flash')
        self.assertEqual(preview['tariff']['input_rate'],rate[0]*10000)
        self.assertEqual(preview['tariff']['output_rate'],rate[1]*10000)
        self.assertEqual(preview['tariff']['source'],model_usage.PRICE_SOURCES.get('gemini-3.8-flash',model_usage.PRICING_SOURCE))
        self.assertIn('Bilinen model fiyatı',preview['cost_note'])
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM audio_provider_tariffs').fetchone()[0],0)
        result=self.run_audio(preview);self.assertEqual(len(result['outputs']),2)
        methods=[c.args[1] for c in self.provider.call_args_list];self.assertEqual(methods,['countTokens','generateContent'])
        with atolye.database() as db:
            state,cost=db.execute('SELECT state,micros FROM model_usage').fetchone()
        expected=(1000*rate[0]*10000+20*rate[1]*10000+999999)//1000000
        self.assertEqual((state,cost),('Tamamlandı',expected))

    def test_stale_saved_tariff_falls_back_to_known_price_instead_of_asking(self):
        with atolye.database() as db:
            db.execute('INSERT INTO audio_provider_tariffs VALUES(?,?,?,?,?)',('gemini-3.8-flash',1,1,'https://example.org/eski','2000-01-01T00:00:00+00:00'))
        preview=self.approved()
        self.assertEqual(preview['tariff']['input_rate'],model_usage.rate_for('gemini-3.8-flash')[0]*10000)

    def test_fresh_saved_tariff_still_wins(self):
        with atolye.database() as db:
            media.save_tariff(db,{'model':'gemini-3.8-flash','input_rate':2000000,'output_rate':9000000,'source':'https://example.org/ses','checked':model_usage._now().isoformat(),'confirmed':True})
        preview=self.approved();self.assertEqual(preview['tariff']['input_rate'],2000000);self.assertIn('Kayıtlı ses tarifesi',preview['cost_note'])

    def test_separate_audio_input_price_is_used_where_the_page_lists_one(self):
        tariff=model_usage.audio_tariff('gemini-3.1-flash-lite')
        self.assertEqual(tariff['input_rate'],50*10000)
        self.assertGreater(tariff['input_rate'],model_usage.rate_for('gemini-3.1-flash-lite')[0]*10000)
