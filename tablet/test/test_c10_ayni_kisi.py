"""C10a (ADR-049): aynı kişi birden çok sahnedeyse her sahnenin istemine aynı tarif girer; yerleşen klibin karesi sonraki
sahneye örnek olur. İş sohbetten verilir, klip karttan yüklenir (gerçek sunucu, taklit model)."""
import json
import os
import shutil
import unittest
import urllib.parse
import urllib.request
from unittest.mock import patch

from deneme_duzeni import Atolye, Ekran
from test_flow_requests import clip_bytes

TARIF = 'a man in his sixties, weathered face, short grey beard, yellow raincoat, navy wool cap'
GENC = 'a man in his thirties, clean-shaven, yellow raincoat, navy wool cap'
SAHNELER = ('FLOW → Sahne 1 · 4 sn · dikey · ses: yok · kişi: Nuri · istem: Nuri mends a net on a quiet pier at dawn\n'
            'FLOW → Sahne 2 · 4 sn · dikey · ses: yok · istem: waves break against an empty stone pier\n'
            'FLOW → Sahne 3 · 4 sn · dikey · ses: yok · kişi: Nuri · istem: Nuri walks home along the dark shore\n')
PLAN = f'Üç sahnelik plan hazır.\nKARAKTER → Nuri · görünüş: {TARIF}\n' + SAHNELER
FFMPEG = shutil.which('ffmpeg')


def istekler(a):
    rows = a.api('/api/flow-istek')['requests']
    return {r['label']: r for r in rows}


def getir(a, istek, ad='klip.mp4', en=360, boy=640):
    """Sahibin karttaki "Klibi getir"i."""
    istek_ = urllib.request.Request(
        f'http://127.0.0.1:{a.port}/api/eser-dosya?' + urllib.parse.urlencode({'work': istek['work'], 'name': ad, 'flow_request': istek['id']}),
        data=clip_bytes(en, boy, 4), headers={'Authorization': 'Bearer deneme-kodu', 'Content-Type': 'application/octet-stream'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(istek_, timeout=60) as cevap:
        return json.loads(cevap.read())


def ffmpegsiz():
    """Tabletteki gibi: FFmpeg yok."""
    return patch.dict(os.environ, {'PATH': os.pathsep.join(
        p for p in os.environ['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(p, 'ffmpeg')))})


def klip_isi(a, plan=PLAN, soz='Balıkçı kasabası için kısa bir klip hazırla'):
    a.gemini.metin = lambda istem: plan
    a.soyle(soz)
    return a.bekle(lambda: istekler(a), 60)


@unittest.skipUnless(FFMPEG, 'FFmpeg yok')
class AyniKisi(unittest.TestCase):
    def test_ayni_tarif_her_sahnesine_girer_ve_kare_ornek_olur(self):
        klip = clip_bytes(360, 640, 4)  # FFmpeg yolu açıkken bir kez denensin
        self.assertTrue(klip)
        with Atolye() as a:
            acik = klip_isi(a)
            self.assertEqual(sorted(acik), ['Sahne 1', 'Sahne 2', 'Sahne 3'])
            print('Sahne 3, kliplerden önce:\n' + acik['Sahne 3']['prompt'])
            self.assertIn(TARIF, acik['Sahne 1']['prompt'])
            self.assertIn(TARIF, acik['Sahne 3']['prompt'])
            self.assertNotIn(TARIF, acik['Sahne 2']['prompt'])  # o sahnede kimse yok
            self.assertTrue(acik['Sahne 3']['prompt'].startswith('Nuri walks home along the dark shore'))
            self.assertNotIn('reference', acik['Sahne 3']['prompt'])  # henüz örnek kare yok
            self.assertTrue(getir(a, acik['Sahne 1'])['flow_placed'])
            sonra = a.bekle(lambda: (istekler(a)['Sahne 3'].get('ornekler') and istekler(a)['Sahne 3']), 40)
            self.assertTrue(sonra, 'yerleşen klibin karesi sonraki sahneye gelmedi')
            print('\nSahne 3, birinci klip gelince:\n' + sonra['prompt'], sonra['ornekler'])
            self.assertIn('reference image', sonra['prompt'])
            self.assertEqual([(o['ad'], o['sahne']) for o in sonra['ornekler']], [('Nuri', 'Sahne 1')])
            ham = (a.data / 'eser-dosyalari' / sonra['ornekler'][0]['asset']).read_bytes()
            self.assertEqual(ham[:3], b'\xff\xd8\xff')
            self.assertFalse(istekler(a)['Sahne 2'].get('ornekler'))
            # sohbette ham satır görünmez
            self.assertNotIn('KARAKTER', json.dumps([t['answer'] for t in a.api('/api/meczup-sohbet')['turns']], ensure_ascii=False))

    def test_tablette_kareyi_acik_ekran_cikarir(self):
        with ffmpegsiz(), Atolye() as a:
            acik = klip_isi(a)
            with patch.dict(os.environ, {'PATH': os.path.dirname(FFMPEG) + os.pathsep + os.environ['PATH']}):
                getir(a, acik['Sahne 1'])
            with Ekran(a) as ekran:
                sonra = a.bekle(lambda: (istekler(a)['Sahne 3'].get('ornekler') and istekler(a)['Sahne 3']), 40)
            self.assertTrue(sonra, 'kare açık ekrana sorulmadı')
            [kare] = ekran.kareler
            self.assertEqual((kare['en'], kare['boy'], kare['video'], kare['an']), (360, 640, istekler(a)['Sahne 1']['asset'], 2.0))

    def test_duzeltilen_gorunus_butun_sahnelerine_gecer(self):
        """"Nuri daha genç olsun": klibi yerleşmiş sahnesi de yeniden istenir; kişinin olmadığı sahnenin klibi kalır.
        Görünüşü anmayan düzeltmede model tarifi başka sözlerle yazsa da eldeki tarif ve klipler korunur."""
        with Atolye() as a:
            acik = klip_isi(a)
            ilk = {k: getir(a, acik[k], k + '.mp4') for k in ('Sahne 1', 'Sahne 2')}
            self.assertTrue(all(v['flow_placed'] for v in ilk.values()))
            baska = PLAN.replace(TARIF, 'an old fisherman with a beard and a raincoat').replace('the dark shore', 'the moonlit shore')
            a.gemini.metin = lambda istem: baska
            print(a.soyle('klibi düzelt, üçüncü sahne ay ışığında geçsin').get('reply'))
            self.assertTrue(a.bekle(lambda: 'moonlit' in istekler(a)['Sahne 3']['prompt'], 60))
            simdi = istekler(a)
            self.assertIn(TARIF, simdi['Sahne 3']['prompt'])
            self.assertEqual((simdi['Sahne 1']['state'], simdi['Sahne 2']['state']), ('yerlesti', 'yerlesti'))
            a.gemini.metin = lambda istem: baska.replace('an old fisherman with a beard and a raincoat', GENC)
            self.assertTrue(a.bekle(lambda: a.oku('SELECT state FROM hierarchy_chains') == [('product',)]))  # klipler beklenirken plan sonuç diye gelmez
            print(a.soyle('Nuri daha genç ve sakalsız olsun').get('reply'))
            self.assertTrue(a.bekle(lambda: GENC in istekler(a)['Sahne 3']['prompt'], 60))
            simdi = istekler(a)
            print({k: (v['state'], v['prompt']) for k, v in simdi.items()})
            self.assertEqual((simdi['Sahne 1']['state'], simdi['Sahne 2']['state']), ('bekliyor', 'yerlesti'))
            self.assertIn(GENC, simdi['Sahne 1']['prompt'])
            self.assertNotIn('reference image', simdi['Sahne 3']['prompt'])  # eski kare eski görünüşü taşıyor


class SahibinSozu(unittest.TestCase):
    """Sunucusuz: sahibin kaydettiği görsel ve kararı tarifin önüne geçer; serinin öteki eserinde kişi aynıdır; ad karışmaz."""

    def setUp(self):
        import atolye
        import test_workflow_operations as duzen
        self.fx = duzen.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.addCleanup(setattr, atolye, 'API_KEY', atolye.API_KEY)
        atolye.API_KEY = ''
        self.atolye = atolye

    def ac(self, work, text, soz='', job='is'):
        import flow_requests
        with self.atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            flow_requests.from_stage(db, self.atolye.asset_root(), work, job, text, soz)
            return {r['label']: r for r in flow_requests.listing(db, work)}

    def test_gorsel_karar_ve_seri(self):
        import memory_unify
        import sahne_kisi
        from test_cinecode_and_mcp_production import synthetic_png
        self.assertIn(TARIF, self.ac(self.fx.work, PLAN)['Sahne 3']['prompt'])
        with self.atolye.database() as db:
            ikinci = self.fx.api('/api/eser', {'title': 'İkinci bölüm', 'kind': 'Video', 'rooms': ['Kurgu']})['id']
            for work in (self.fx.work, ikinci):
                memory_unify._write_series(db, work, 'Kıyı')
            self.assertEqual(sahne_kisi.kart(db, ikinci), [{'ad': 'Nuri', 'görünüş': TARIF}])  # yeni bölümün Kurgu'suna
        # Yeni bölümde model tarifi başka yazsa da aynı kişidir; tarif satırı hiç gelmese de.
        self.assertIn(TARIF, self.ac(ikinci, PLAN.replace(TARIF, 'some old man with a beard'), job='is2')['Sahne 1']['prompt'])
        with self.atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            memory_unify.save_from_chat(db, {'work': self.fx.work, 'room': '', 'note': 'Nuri hep kırmızı atkı taksın'})
            memory_unify.save_from_chat(db, {'work': self.fx.work, 'room': '', 'note': 'Nuri bölümü cuma yayınlansın'})
        gorsel = self.fx.asset('nuri.png', synthetic_png())
        self.fx.api('/api/gorsel-referans', {'work': self.fx.work, 'identity': 'nuri', 'base_version': 0, 'confirmed': True, 'kind': 'character',
                                             'asset': gorsel, 'name': 'Nuri', 'description': 'altmışında, kır sakallı, sarı yağmurluklu'})
        sahne_kisi.tur(self.atolye.database, self.atolye.asset_root())
        with self.atolye.database() as db:
            import flow_requests
            rows = {r['label']: r for r in flow_requests.listing(db, self.fx.work)}
        print(rows['Sahne 3']['prompt'])
        self.assertIn('altmışında, kır sakallı, sarı yağmurluklu. Nuri hep kırmızı atkı taksın.', rows['Sahne 3']['prompt'])
        self.assertNotIn('cuma', rows['Sahne 3']['prompt'])
        self.assertEqual(rows['Sahne 3']['ornekler'], [{'asset': gorsel, 'ad': 'Nuri', 'sahne': ''}])
        self.assertEqual(rows['Sahne 2']['prompt'], 'waves break against an empty stone pier')

    def test_ad_karismaz(self):
        from sahne_kisi import aniliyor
        self.assertTrue(aniliyor('Elif', "Elif'in elleri titriyor") and aniliyor('Yaşlı balıkçı', 'yaşlı balıkçının elleri') and aniliyor('Ali', "Ali'ye bakar"))
        self.assertFalse(aniliyor('Can', 'you can see the pier') or aniliyor('Deniz', 'denize bakar') or aniliyor('Ali', 'Aliye kapıda', ['Aliye'])
                         or aniliyor('Yaşlı balıkçı', 'genç balıkçı') or aniliyor('Su', 'a sudden wave'))


if __name__ == '__main__':
    unittest.main()
