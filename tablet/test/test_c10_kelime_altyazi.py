"""C10b (ADR-050): altyazıda söylenen kelime parlar; satır baştan görünür. Zamanlar tahminiyse öyle yazar, sohbetten düzelir.
İş sohbetten verilir, sözler sahibin dosyasından gelir (gerçek sunucu, taklit model)."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from deneme_duzeni import Atolye
from test_c10_ayni_kisi import getir, istekler, klip_isi
from test_cinecode_and_mcp_production import synthetic_beat_wav

PLAN = ''.join(f'FLOW → Sahne {n} · 4 sn · dikey · ses: yok · istem: {t}\n' for n, t in enumerate(('a pier at dawn', 'gulls over the harbour', 'a lamp in a window'), 1))
SOZLER = '[Giriş]\nRüzgâr eser iskelede\nAğlar kurur, gün uyanır\n\nMartılar sorar denizi\nLamba yanar pencerede\n'  # deneme için yazıldı


def plan(a):
    work, board = a.oku('SELECT work,id FROM cinecode_storyboards ORDER BY updated DESC LIMIT 1')[0]
    return a.api('/api/cinecode-islem', {'action': 'player_spec', 'work': work, 'storyboard': board})


def kelimeler(spec, sahne):
    """[(kelime, başlangıç ms)] · sahnenin kendi zamanı."""
    return [(k[0], k[1]) for satir in spec['scenes'][sahne - 1].get('altyazi') or [] for k in satir['kelime']]


def altyazili(a):
    klip_isi(a, PLAN, 'İskele türküsü için kısa bir klip hazırla')
    work = a.oku('SELECT work FROM cinecode_storyboards')[0][0]
    a.yukle(work, 'iskele-sozler.txt', SOZLER)
    return a.soyle('klibe sözleri ekle')['reply']


def klipler(a):
    for istek in istekler(a).values():
        assert getir(a, istek, istek['label'] + '.mp4')['flow_placed']


def sonuclar(a):
    return [t['answer'] for t in a.api('/api/meczup-sohbet')['turns'] if t['model'] == 'sonuc']


@unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg yok')
class KelimeAltyazisi(unittest.TestCase):
    def test_sohbetten_eklenir_tahmini_der_ve_duzelir(self):
        with Atolye() as a:
            cevap = altyazili(a)
            print(cevap)
            self.assertIn('tahmin', cevap)
            spec = plan(a)
            for n in (1, 2, 3):
                print(n, spec['scenes'][n - 1].get('altyazi'))
            soz = ' '.join(k for n in (1, 2, 3) for k, _ in kelimeler(spec, n))
            self.assertEqual(soz, 'Rüzgâr eser iskelede Ağlar kurur, gün uyanır Martılar sorar denizi Lamba yanar pencerede')  # başlık satırı girmez
            for sahne in spec['scenes']:
                zaman = [t for satir in sahne['altyazi'] for k in satir['kelime'] for t in k[1:]]
                self.assertEqual(zaman, sorted(zaman))
                self.assertTrue(0 <= zaman[0] and zaman[-1] <= sahne['duration_ms'])
                self.assertEqual(sahne['altyazi'][0]['bas'], 0)  # satır baştan görünür
            self.assertTrue(spec['soz_tahmini'])
            once = dict(kelimeler(spec, 3))
            cevap = a.soyle('üçüncü sahnede söz yarım saniye geç gelsin')['reply']
            print(cevap)
            self.assertIn('3. sahne', cevap)
            sonra = dict(kelimeler(plan(a), 3))
            ilk = next(iter(once))
            self.assertEqual(sonra[ilk] - once[ilk], 500)
            self.assertEqual(plan(a)['scenes'][2]['altyazi'][0]['bas'], 0)
            self.assertEqual(kelimeler(plan(a), 1), kelimeler(spec, 1))  # öteki sahneye dokunulmaz
            a.soyle('geri al')
            self.assertEqual(dict(kelimeler(plan(a), 3)), once)
            klipler(a)
            self.assertTrue(a.bekle(lambda: sonuclar(a), 90), 'klip kurgulanmadı')
            print(sonuclar(a)[-1])
            self.assertIn('tahmin', sonuclar(a)[-1])
            self.assertEqual(a.oku('SELECT COUNT(*) FROM hierarchy_chains'), [(1,)])  # hiçbiri yeni iş açmadı
            self.assertTrue(all('Görsel Jürisisin' in i for i in a.istemler('Martılar')))  # yerleştirme ve düzeltme modelsizdir

    def test_yapistirilan_siir_kitap_sorusunu_atlatmaz(self):
        """Kapı gevşemez: altyazı diye yapıştırılan şiir de "kitabından mı?" diye sorulur, cevaba kadar tamamı modele gitmez."""
        import kitap_metni
        siir = 'Rüzgâr eser iskelede\nAğlar kurur, gün uyanır\nMartılar sorar denizi\nLamba yanar pencerede\nBir kapı durur ardında'
        with Atolye() as a:
            klip_isi(a, PLAN, 'İskele türküsü için kısa bir klip hazırla')
            cevap = a.soyle('klibe şu sözleri ekle:\n' + siir)['reply']
            print(cevap)
            self.assertIn('5 satır', cevap)
            self.assertIn(kitap_metni.SORU, cevap)
            a.soyle('bugün hava güzel, sence yürüyüşe çıkayım mı?')
            klipler(a)
            self.assertTrue(a.bekle(lambda: sonuclar(a), 90))
            giden = [d for d in siir.splitlines() if a.istemler(d)]
            self.assertLessEqual(len(giden), 2, giden)  # ADR-080: beş dizeden biri; ilki Meczup'un kendi sorusunda geçer

    def test_mp4te_soylenen_kelime_parlar(self):
        """FFmpeg'le üretilen videoda da altyazı vardır (önceden hiç yoktu) ve yalnız söylenen kelime parlar."""
        with Atolye() as a:
            altyazili(a)
            klipler(a)
            self.assertTrue(a.bekle(lambda: sonuclar(a), 90), 'klip kurgulanmadı')
            film = a.data / 'eser-dosyalari' / a.oku('SELECT rendered_mp4_asset FROM cinecode_storyboards')[0][0]
            spec = plan(a)
            satir = spec['scenes'][2]['altyazi'][0]
            kelime, bas, son = satir['kelime'][1]
            en, boy = spec['width'], spec['height']
            x0, y0, x1, y1 = spec['caption']['box']

            def parlak(ms):
                """Altyazı kutusunda (parlak kelime rengi, düz yazı rengi) nokta sayısı."""
                ham = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{ms / 1000:.3f}', '-i', str(film), '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                     capture_output=True, check=True).stdout
                sicak = duz = 0
                for y in range(int(y0 * boy), int(y1 * boy)):
                    for x in range(int(x0 * en), int(x1 * en)):
                        r, g, b = ham[(y * en + x) * 3:(y * en + x) * 3 + 3]
                        sicak += r > 200 and g > 150 and b < 150
                        duz += r > 200 and g > 190 and b > 160
                return sicak, duz
            basi = spec['scenes'][2]['start_ms']
            soylenirken, onceden = parlak(basi + (bas + son) / 2), parlak(basi + max(10, satir['kelime'][0][1] / 2))
            print('söylenirken', soylenirken, '· söz başlamadan', onceden)
            self.assertGreater(soylenirken[0], 40)
            self.assertGreater(soylenirken[1], 40)  # satırın kalanı da görünür
            self.assertLess(onceden[0], 10)
            self.assertGreater(onceden[1], 80)


class Sunucusuz(unittest.TestCase):
    def setUp(self):
        import atolye
        import test_workflow_operations as duzen
        self.fx = duzen.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.addCleanup(setattr, atolye, 'API_KEY', atolye.API_KEY)
        atolye.API_KEY = ''
        self.atolye = atolye

    def kur(self, ses=b'', srt=None, sureler=(2000, 4000), sozler='', satir=('Bir söz', 'ikinci dizede deniz')):
        from test_cinecode_and_mcp_production import synthetic_png
        import cinecode_studio
        kare = self.fx.asset('kare.png', synthetic_png())
        with self.atolye.database() as db:
            wav = self.fx.asset('ezgi.wav', ses) if ses else ''
            for ad, veri in (srt or {}).items():
                self.fx.asset(ad, veri.encode())
            if sozler:
                self.fx.asset('ezgi-sozler.txt', sozler.encode())
        return self.fx.api('/api/cinecode-islem', {'action': 'create', 'work': self.fx.work, 'title': 'Ezgi', 'aspect': '16:9', 'audio_asset': wav, 'scenes': [
            {'asset': kare, 'duration_ms': ms, 'camera': 'dolly_in', 'lyric': s, 'show_caption': bool(s)} for ms, s in zip(sureler, satir)]})

    def sohbet(self, soz, kayit=None):
        import kelime_altyazi
        return kelime_altyazi.sohbet(self.atolye.database, self.atolye.asset_root(), soz, kayit=kayit)

    def spec(self, board):
        return self.fx.api('/api/cinecode-islem', {'action': 'player_spec', 'work': self.fx.work, 'storyboard': board['id']})

    def test_vurusa_oturur_ve_form_duzeltmesi_zamani_bozmaz(self):
        from test_cinecode_and_mcp_production import synthetic_beat_wav
        board = self.kur(ses=synthetic_beat_wav(bpm=120, seconds=6))
        kelime = [k for s in self.spec(board)['scenes'][1]['altyazi'] for k in s['kelime']]
        print(kelime)
        # sahne 2. saniyede başlar, vuruşlar yarım saniyede bir: ortadaki kelimeler vuruşa oturmuş olmalı
        self.assertTrue(all(abs(bas - round(bas / 500) * 500) <= 50 for _, bas, _ in kelime[1:]), kelime)
        kayit = []
        print(self.sohbet('“deniz” kelimesi 3,5. saniyede parlasın', kayit), '|', self.sohbet('klipte sözler geç kalıyor'))
        ilk = [k for s in self.spec(board)['scenes'][1]['altyazi'] for k in s['kelime']]
        self.assertEqual(ilk[-1][:2], ['deniz', 3500])                  # sahibin verdiği yer oynamaz
        self.assertEqual(ilk[0][1], max(0, kelime[0][1] - 300))          # "geç kalıyor": erkene alınır
        sahneler = [{k: s[k] for k in ('asset', 'source_kind', 'duration_ms', 'camera', 'atmosphere', 'transition', 'lyric', 'show_caption')} for s in board['scenes']]
        self.fx.api('/api/cinecode-islem', {'action': 'update_scenes', 'work': self.fx.work, 'storyboard': board['id'], 'scenes': sahneler})
        self.assertEqual([k for s in self.spec(board)['scenes'][1]['altyazi'] for k in s['kelime']], ilk)

    def test_altyazi_dosyasi_satirin_zamanini_verir(self):
        board = self.kur(srt={'ezgi-en.srt': '1\n00:00:00,000 --> 00:00:05,000\nA line\n', 'ezgi.srt': '1\n00:00:00,500 --> 00:00:01,900\nİlk dize\n\n2\n00:00:02,400 --> 00:00:03,900\nikinci dize\n\n3\n00:00:04,000 --> 00:00:05,500\nüçüncü dize\n'},
                         satir=('', ''))
        cevap = self.sohbet('klibe altyazı ekle')
        print(cevap)
        self.assertIn('altyazı dosyandan', cevap)
        birinci, ikinci = (s['altyazi'] for s in self.spec(board)['scenes'])
        self.assertEqual([(s['metin'], s['bas'], s['son']) for s in birinci + ikinci], [('İlk dize', 500, 1900), ('ikinci dize', 400, 1900), ('üçüncü dize', 2000, 3500)])
        self.assertEqual((ikinci[0]['kelime'][0][1], ikinci[0]['kelime'][-1][2]), (400, 1900))

    def test_sigmayan_ve_bulunamayan_soz(self):
        board = self.kur(satir=('', ''))
        self.assertIn('bulamadım', self.sohbet('klibe sözleri ekle'))
        self.assertIn('hepsi sığmaz', self.sohbet('klibin altyazısı şu sözler olsun:\n' + '\n'.join(f'dize {n}' for n in range(20))))
        self.assertIn('2 satır', self.sohbet('klibin altyazısı şu sözler olsun:\nilk dize\nson dize'))
        self.assertEqual(self.sohbet('klipten altyazıyı kaldır')[-22:], 'altyazısını kaldırdım.')
        self.assertFalse(any(s['altyazi'] for s in self.spec(board)['scenes']))
        self.assertIsNone(self.sohbet('üçüncü sahnede söz yarım saniye geç gelsin'))  # altyazılı klip yok

    def test_soz_hangi_klibe(self):
        """İki klip varken: adı söylenen, yoksa en son konuşulan; altyazısı olmayan klip söylenir, ötekine dokunulmaz. Yön bilinmiyorsa sorar."""
        from test_cinecode_and_mcp_production import synthetic_png
        import kelime_altyazi
        self.kur()
        oteki = self.fx.api('/api/eser', {'title': 'Bozkır masalı', 'kind': 'Video', 'rooms': ['Kurgu']})['id']
        from urllib.parse import urlencode
        kare = self.fx.api('/api/eser-dosya?' + urlencode({'work': oteki, 'name': 'k.png'}), binary=synthetic_png())['id']
        self.fx.api('/api/cinecode-islem', {'action': 'create', 'work': oteki, 'title': 'Bozkır', 'aspect': '16:9', 'scenes': [{'asset': kare, 'duration_ms': 4000, 'camera': 'dolly_in'}]})
        self.assertEqual(self.sohbet('bozkır klibinde sözler geç kalıyor'), '“Bozkır masalı” klibinde altyazı yok.')
        self.assertIn('“Bozkır masalı”, 1. sahne', self.sohbet('Bozkır klibinin birinci sahnesinde “Toz kalkar yoldan” yazsın'))
        kayit = []
        self.assertEqual(self.sohbet('altyazı kaymış', kayit), 'Hangi klip: “Bozkır masalı”, “Eşik”?')
        self.assertEqual(kayit[0]['state'], 'soru')
        self.assertIn('“Eşik”', self.sohbet('Eşik klibinde ikinci sahnede söz geç kalıyor'))
        for soz in ('söz verdim, geç geldi', 'bu yazı bir gün sonra gelsin', 'şarkı sözleri sonra gelsin', 'videolara İngilizce altyazı ekle', 'klip için söz yaz',
                    'altyazılar hep erken gelsin', 'videolarda altyazı olmasın', 'geri al'):
            self.assertIsNone(kelime_altyazi.oku(soz), soz)
        for soz, ms in (('söz geç gelsin', 300), ('söz geç kalıyor', -300), ('altyazı yarım saniye erken geliyor', 500), ('üçüncü sahnede söz geç gelmesin', -300)):
            self.assertEqual(kelime_altyazi.oku(soz)['ms'], ms, soz)

    def test_soz_korunan_eserden_modele_gitmez_paylasimda_sayilir(self):
        import cinecode_studio
        import kelime_altyazi
        from unittest.mock import patch
        board = self.kur()
        for korunan in (True, False):
            giden = []
            with patch('autonomy_policy.text_protected', lambda *_: korunan), self.atolye.database() as db:
                cinecode_studio.auto_ai_jury_review(db, self.atolye.asset_root(), {'work': self.fx.work, 'storyboard': board['id']}, model_call=lambda p: giden.append(p))
            self.assertEqual('ikinci dizede' in giden[0], not korunan)
        with self.atolye.database() as db:
            self.assertEqual(kelime_altyazi.tum_metin(cinecode_studio.get_storyboard(db, self.fx.work, board['id'])), 'Bir söz\nikinci dizede deniz')
            import kendi_kurgu
            import yayin_plani
            kendi_kurgu._row(db, cinecode_studio.get_storyboard(db, self.fx.work, board['id']))
            db.execute("UPDATE kendi_kurgu SET run='is'")
            self.assertIn('ikinci dizede deniz', yayin_plani._ekrandaki_soz(db, 'is'))  # kitap kapısı paylaşımda bunu da sayar

    def test_mp4_altyazisi_yer_ve_renk(self):
        """Uzun satırda parlayan kelimeden sonrası da daralmış kalır; parlak renk okunur; süslü ayraç komut sayılmaz."""
        import cinecode_studio
        import kelime_altyazi
        import production_quality as pq
        board = self.kur(satir=('Bir söz', 'Çok uzun bir satır {kaçak} eskisi gibi tek satırda kalır, bölünmez, kutuya sığsın diye harfleri daralır da daralır'))
        with self.atolye.database() as db:
            full = cinecode_studio.get_storyboard(db, self.fx.work, board['id'])
        yazi = kelime_altyazi.ass(full, full['scenes'][1], 1280, 720)
        parlayan = [s for s in yazi.splitlines() if '\\r' in s]
        self.assertTrue(parlayan and all(re.search(r'\\r\\fscx\d+\}', s) for s in parlayan))
        self.assertNotIn('{kaçak}', yazi)
        self.assertGreaterEqual(pq.caption_contrast(kelime_altyazi.PARLAK), pq.MIN_CONTRAST)

    def test_istasyona_hesaplanmis_gider(self):
        import cinecode_studio
        import mp4_station
        from test_cinecode_and_mcp_production import synthetic_beat_wav
        board = self.kur(ses=synthetic_beat_wav(bpm=120, seconds=6))
        with self.atolye.database() as db:
            full = cinecode_studio.get_storyboard(db, self.fx.work, board['id'])
            job = mp4_station.enqueue_storyboard(db, self.atolye.asset_root(), self.fx.work, full)
            giden = json.loads(db.execute('SELECT spec FROM mp4_station_jobs WHERE id=?', (job,)).fetchone()[0])['board']
        self.assertNotIn('beat_grid', giden)
        self.assertEqual([s['altyazi'] for s in giden['scenes']], [s['altyazi'] for s in self.spec(board)['scenes']])


if __name__ == '__main__':
    unittest.main()
