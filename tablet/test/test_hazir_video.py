"""ADR-082: hazır videoya altyazı ve dikey kesit; bilgisayar isteyen ses işlerini açık tablet ekranı alır. Kaydın kendisi ekran denemesindedir
(``ekran_istasyonu_browser.cjs``); burada ekranın yerine dosyayı yollayan bir taklit vardır."""
import base64
import hashlib
import json
import threading
import unittest
from unittest.mock import patch

import hazir_video
from deneme_duzeni import Atolye

SOZLER = [(0, 1800, 'Bugün sahafa gittim.'), (1900, 4000, 'Bir kitabın içinden bilet çıktı.')]
CEVIRI = [(0, 1800, 'I went to a used bookshop today.'), (1900, 4000, 'A ticket fell out of a book.')]


class Kaydeden:
    """Açık ekranın yerine: işi alır, küçük bir dosya yollar. ``isler``: aldığı işler."""

    def __init__(self, a, hata=''):
        self.a, self.hata, self.isler, self.dur = a, hata, [], threading.Event()

    def __enter__(self):
        self.is_ = threading.Thread(target=self._dongu, daemon=True)
        self.is_.start()
        return self

    def __exit__(self, *_):
        self.dur.set()
        self.is_.join(10)

    def _dongu(self):
        while not self.dur.wait(.3):
            out = self.a.api('/api/ekran-istasyonu', {'action': 'claim'})
            if not out.get('job'):
                continue
            self.isler.append(out['spec'])
            kim = {'job': out['job'], 'claim': out['claim']}
            if self.hata:
                self.a.api('/api/ekran-istasyonu', {**kim, 'action': 'fail', 'error': self.hata})
                continue
            tool, args = out['spec']['tool'], out['spec']['args']
            name = {'ses_cikar': 'ses.wav', 'music_process': args.get('name')}.get(tool) or f"{args['name'].rsplit('.', 1)[0]} - {args.get('dil') or 'kopya'}.mp4"
            raw = (tool + json.dumps(args, ensure_ascii=False)).encode().ljust(300_000, b'0')  # gerçek video boyu: istek sınırına takılmaz
            up = self.a.api('/api/ekran-istasyonu', {**kim, 'action': 'upload_start', 'name': name, 'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
            self.a.api('/api/ekran-istasyonu', {**kim, 'action': 'upload_chunk', 'upload': up['upload'], 'offset': 0, 'data': base64.b64encode(raw).decode()})
            bitti = self.a.api('/api/ekran-istasyonu', {**kim, 'action': 'finish', 'uploads': [up['upload']]})
            assert 'hata' not in bitti, bitti


class Istek(unittest.TestCase):
    def test_yalniz_hazir_video(self):
        for soz, beklenen in (('Bu videoya altyazı ekle', (True, False, [''], 0, 0)), ('videoyu dikey yap', (False, True, [''], 0, 0)),
                              ('videonun 0:10-0:40 arasını 9:16 kes', (False, True, [''], 10000, 40000)), ('videodan 30 saniyelik dikey kesit çıkar', (False, True, [''], 0, 30000)),
                              ('videoya İngilizce ve Arapça altyazı ekle', (True, False, ['İngilizce', 'Arapça'], 0, 0))):
            self.assertEqual(tuple(hazir_video.istek(soz).values()), beklenen, soz)
        for soz in ('altyazılı bir klip hazırla', 'klibe şu sözleri ekle', 'dikey bir afiş çiz', 'video fikri bul'):
            self.assertIsNone(hazir_video.istek(soz), soz)

    def test_bozuk_cevap_ve_ust_uste_binen_satir(self):
        self.assertEqual(hazir_video.satirlar('olmadı'), [])
        self.assertEqual(hazir_video.satirlar('{"cues":[{"start_ms":900,"end_ms":2000,"text":"iki"},{"start_ms":0,"end_ms":1000,"text":"bir"},{"start_ms":5,"text":"x"}]}'),
                         [[0, 900, 'bir'], [900, 2000, 'iki']])


@patch.dict('os.environ', {'PATH': '/nonexistent'})
class Is(unittest.TestCase):
    def video(self, a):
        work = a.eser('Sahaf günlüğü', 'Video', ('Kurgu',))
        a.yukle(work, 'sahaf.mp4', 'video')
        return work

    def ver(self, a, soz):
        out = a.soyle(soz)
        print('>', soz, '→', out.get('reply', out)[:200])
        return self.ver(a, 'evet') if 'başlatayım mı' in out.get('reply', '') else out

    def sonuc(self, a, n=1):
        self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() >= n, 90), a.oku('SELECT state,error FROM personal_runs') + a.oku('SELECT state,neden FROM hazir_video'))

    def test_sozu_dinler_yazar_ceviriyi_ekler_ve_duzeltir(self):
        with Atolye(kural=True) as a:
            a.gemini.niyet = lambda soz: 'iş' if 'altyazı ekle' in soz else 'düzelt' if soz.startswith('düzelt') else ''
            a.gemini.altyazi = lambda p: CEVIRI if 'ÇEVİRİSİ' in p else [(b, s, t.replace('sahafa', 'sahaflara')) for b, s, t in SOZLER] if 'DÜZELTMESİ' in p else SOZLER
            work = self.video(a)
            with Kaydeden(a) as ekran:
                self.ver(a, 'Sahaf günlüğü eserindeki videoya altyazı ekle')
                self.sonuc(a)
                self.assertEqual([i['tool'] for i in ekran.isler], ['ses_cikar', 'hazir_video'])
                self.assertEqual([s[2] for s in ekran.isler[1]['args']['satirlar']], [s[2] for s in SOZLER])
                adlar = [r[0] for r in a.oku('SELECT name FROM assets WHERE work=?', work)]
                self.assertIn('altyazi.srt', adlar)
                self.assertNotIn('ses.wav', adlar)  # döküm için çıkarılan ses esere girmez
                self.assertTrue(a.api('/api/meczup-sohbet').get('klipler') or 'Videoya altyazı ekledim' in json.dumps(a.api('/api/meczup-sohbet'), ensure_ascii=False))
                self.ver(a, 'düzelt, “sahafa” değil “sahaflara” dedim')
                kayit = lambda n: self.assertTrue(a.bekle(lambda: len([i for i in ekran.isler if i['tool'] == 'hazir_video']) >= n and not a.oku(
                    "SELECT 1 FROM personal_runs WHERE state!='awaiting_review'"), 60), a.oku('SELECT state,error FROM personal_runs'))
                kayit(2)
                self.assertIn('sahaflara', ekran.isler[-1]['args']['satirlar'][0][2])
                self.assertEqual(len([i for i in ekran.isler if i['tool'] == 'ses_cikar']), 1)  # ses bir kez çıkarılır
                self.ver(a, 'teşekkürler')
                self.ver(a, 'Sahaf günlüğü eserindeki videoya İngilizce altyazı ekle')
                kayit(3)
                self.assertEqual(ekran.isler[-1]['args']['satirlar'][0][2], CEVIRI[0][2])
            self.assertEqual(a.oku("SELECT COUNT(*) FROM assets WHERE name='sahaf.mp4'"), [(1,)])  # özgün video yerinde

    def test_sahibin_altyazisi_modelsiz_yakilir(self):
        with Atolye(key=False) as a:
            work = self.video(a)
            a.eser('Kayıtlar', 'Şarkı', ('Müzisyen',))  # başka eser de var: "evet" adı geçen eseri bulur, yenisini açmaz
            a.yukle(work, 'sahaf.srt', '1\n00:00:00,000 --> 00:00:01,500\nMerhaba.\n')
            with Kaydeden(a) as ekran:
                self.ver(a, 'Sahaf günlüğü eserindeki videoya altyazı ekle, dikey olsun')
                self.sonuc(a)
            self.assertEqual([(i['tool'], i['args']['dikey'], i['args']['satirlar']) for i in ekran.isler], [('hazir_video', True, [[0, 1500, 'Merhaba.']])])

    def test_kaydedilemezse_nedeni_soylenir(self):
        with Atolye(key=False) as a:
            self.video(a)
            with Kaydeden(a, hata='Video bu cihazda açılamadı.'):
                self.ver(a, 'Sahaf günlüğü eserindeki videoyu dikey yap')
                self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM personal_runs WHERE state='blocked' AND error LIKE '%Video bu cihazda açılamadı%'"), 60),
                                a.oku('SELECT state,error FROM personal_runs'))


if __name__ == '__main__':
    unittest.main()
