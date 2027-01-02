"""ADR-083: hesabın ajanı profil ayarını okur, nedeniyle önerir; sahip onaylayınca platformda değişir, geri alınınca eskisi döner."""
import json
import unittest

import hesap_ayari
from deneme_duzeni import Atolye

ESKI = {'description': 'Kanal', 'keywords': 'müzik', 'title': 'Meczup', 'unsubscribedTrailer': 'abc', 'name': 'Meczup', 'about': '', 'biography': 'eski'}
YENI = 'Şiir, şarkı ve sahaf günlükleri. Meczup yazar, çalar, anlatır.'


class Secim(unittest.TestCase):
    H = {'platform': 'X', 'ad': '@meczup', 'kimlik': ''}

    def test_sinir_asan_ve_ayni_olan_onerilmez(self):
        cevap = json.dumps({'ayarlar': [{'ayar': 'description', 'yeni': 'a' * 161, 'neden': ''}, {'ayar': 'name', 'yeni': 'Meczup', 'neden': ''},
                                        {'ayar': 'password', 'yeni': 'x'}, {'ayar': 'url', 'yeni': 'javascript:alert(1)'}, {'ayar': 'location', 'yeni': 'İstanbul', 'neden': 'Boş.'}]})
        self.assertEqual(hesap_ayari.oneri(self.H, {'name': 'Meczup'}, 'Buyur: ' + cevap), {'location': {'yeni': 'İstanbul', 'neden': 'Boş.'}})
        self.assertEqual(hesap_ayari.oneri(self.H, {}, 'olmadı'), {})

    def test_platform_adi(self):
        self.assertEqual([hesap_ayari.platform_adi(s) for s in ('Facebook sayfası', 'twitter', 'YouTube kanalım', 'bloğum')], ['Facebook', 'X', 'YouTube', ''])


class Is(unittest.TestCase):
    def ac(self, a, *hesaplar, sayfa=''):
        a.gemini.profil = dict(ESKI)
        a.gemini.hesap_onerisi = lambda p: {k: (YENI, 'Kanalın ne olduğu anlaşılmıyor.') for k in ('description', 'about', 'biography') if f'"ayar": "{k}"' in p}
        a.hesap(*hesaplar, sayfa=sayfa)

    def satirlar(self, a, kac=1):
        al = lambda: a.oku("SELECT id,remedy,title,detail FROM owner_actions WHERE remedy LIKE 'hesap_%' AND state='open' ORDER BY title")
        self.assertTrue(a.bekle(lambda: len(al()) >= kac, 240), a.oku('SELECT * FROM hesap_ayari'))
        return al()

    def test_youtube_onayla_degisir_geri_al_doner(self):
        with Atolye(sosyal=True) as a:
            self.ac(a, 'youtube')
            (no, _, baslik, detay), = self.satirlar(a)
            print(baslik, '\n', detay)
            self.assertEqual(a.gemini.profil, ESKI)  # onaydan önce platforma dokunulmaz
            self.assertIn('Neden: Kanalın ne olduğu', detay)
            self.assertNotIn('hata', a.api('/api/model-bildirim', {'id': 'oto:' + no, 'action': 'apply'}))
            self.assertEqual(a.gemini.profil, {**ESKI, 'description': YENI})
            giden = a.gemini.gonderiler[-1][1]['brandingSettings']['channel']
            self.assertEqual((giden['keywords'], giden['unsubscribedTrailer']), ('müzik', 'abc'))  # öteki ayarlar silinmez
            self.assertNotIn('hata', a.api('/api/model-bildirim', {'id': 'oto:' + no, 'action': 'undo'}))
            self.assertEqual(a.gemini.profil['description'], 'Kanal')

    def test_facebook_izni_yoksa_nedeni_soylenir_oneri_bekler_sonraki_baglanista_istenir(self):
        with Atolye(sosyal=True) as a:
            self.ac(a, 'instagram', sayfa='777')
            a.gemini.profil_izni = False
            fb, ig = self.satirlar(a, 2)
            self.assertEqual((fb[1], ig[1]), ('hesap_ayari', 'hesap_metni'))
            self.assertIn('yeni profil metnin hazır', ig[2])
            basla = {'action': 'oauth_start', 'provider': 'instagram', 'client_id': 'x', 'client_secret': 'y'}
            self.assertNotIn('manage_metadata', a.api('/api/sosyal-hesaplar', basla)['auth_url'])
            out = a.api('/api/model-bildirim', {'id': 'oto:' + fb[0], 'action': 'apply'})
            self.assertIn('yeniden bağla', out['neden'])
            self.assertEqual(len(self.satirlar(a, 2)), 2)
            self.assertIn('manage_metadata', a.api('/api/sosyal-hesaplar', basla)['auth_url'])
            self.assertNotIn('manage_metadata', a.api('/api/sosyal-hesaplar', basla)['auth_url'])  # tanımsızsa bağlanma bozulmasın: bir kez
            a.gemini.profil_izni = True
            self.assertNotIn('hata', a.api('/api/model-bildirim', {'id': 'oto:' + fb[0], 'action': 'apply'}))
            self.assertEqual(a.gemini.profil['about'], YENI)

    def test_sohbette_istenince_bakar_ve_haber_verir(self):
        with Atolye(sosyal=True) as a:
            self.ac(a, 'x')
            no = self.satirlar(a)[0][0]
            a.gemini.hesap_onerisi = lambda p: {'description': ('Kısa: şair.', 'İstediğin gibi kısalttım.')} if 'daha kısa olsun' in p else {}
            a.gemini.sohbet = lambda soz: 'Tamam, X hesabının tanıtımına bakıyorum.\n⟦yap|ayar|X|tanıtım daha kısa olsun⟧' if 'tanıtım' in soz else ''
            out = a.soyle('X hesabındaki tanıtım daha kısa olsun')
            self.assertNotIn('⟦', out['reply'])
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM meczup_conversation WHERE answer LIKE 'X ayarlarına baktım; önerim%'"), 90), a.oku('SELECT * FROM hesap_ayari'))
            (yeni, _, _, detay), = self.satirlar(a)
            self.assertNotEqual(no, yeni)  # eski önerinin yerine geçer
            self.assertIn('Kısa: şair.', detay)
            self.assertNotIn('hata', a.api('/api/telefon-karar', {'kind': 'owner_action', 'id': 'oto:' + yeni, 'decision': 'approve'}))  # telefondan da
            self.assertEqual(a.gemini.profil['description'], 'Kısa: şair.')


if __name__ == '__main__':
    unittest.main()
