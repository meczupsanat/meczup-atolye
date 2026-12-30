"""30 Aralık tablette görülenler: kart eleme sözü iş teklifine dönmez; platform gündemi açılamıyorsa nedeni sahibe söylenir."""
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'sunucu'), str(Path(__file__).resolve().parent)]
import atolye
import meczup_intent
import platform_gundem
import sahte_model
import social_accounts

NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)


class KartElemeIsDegildir(unittest.TestCase):
    """Meczup kartların düğmesine basamaz. "Elemeyi yapar mısın?" iş açmaz, "İş olarak başlatayım mı?" diye de sorulmaz."""

    def test_eleme_ve_onay_sozleri_sohbettir(self):
        for soz in ('Sana katılıyorum. Buna göre elemeyi yapar mısın ?', 'Buna göre elemeyi yap.',
                    'Şu kartları onaylar mısın?', 'Onay bekleyenleri sen reddet.', 'Gereksiz kartları ele hazırla.'):
            with self.subTest(soz=soz):
                out = meczup_intent.classify(soz)
                self.assertEqual((out['kind'], out.get('belirsiz', False)), ('chat', False))

    def test_uretim_isi_etkilenmez(self):
        for soz, kind in (('Eşik için klip hazırla.', 'instruction'), ('Kapak yapar mısın?', 'ask'),
                          ('Onay yazısı hazırla.', 'instruction'), ('Kartvizit tasarımını hazırla.', 'instruction')):
            with self.subTest(soz=soz):
                self.assertEqual(meczup_intent.classify(soz)['kind'], kind)


class GundemNedeni(unittest.TestCase):
    def setUp(self):
        sahte_model.denetim_gecer(self)
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        self.data.mkdir()
        self.enterContext(patch.object(atolye, 'DB', self.data / 'atolye.sqlite3'))
        atolye.initialize()
        with atolye.database() as db:
            for provider, acc in (('youtube', 'UC1'), ('x', '1')):
                social_accounts.save_account(db, self.data, provider=provider, account_id=acc, label='@meczup',
                                             access_token='eski', refresh_token='r', client_id='c', expires_in=1,
                                             remember=True)

    def oku(self, hata=None, http_call=None):
        def yenile(*_, **__):
            if hata:
                raise hata
            return {'access_token': 'yeni', 'expires_in': 3600}
        with patch.object(social_accounts, '_http_post_form', yenile):
            return platform_gundem.cycle(atolye.database, self.data, http_call=http_call or (lambda url, token: {}), now=NOW, force=True)

    def test_oturum_dustuyse_yeniden_bagla_denir(self):
        out = self.oku(HTTPError('https://oauth.example', 400, 'invalid_grant', Message(), None))
        for platform in ('YouTube', 'X'):
            self.assertIn('Hesabı yeniden bağla', out[platform])

    def test_ag_yoksa_hesap_suclanmaz(self):
        out = self.oku(URLError('Name or service not known'))
        for platform in ('YouTube', 'X'):
            self.assertNotIn('yeniden bağla', out[platform])
            self.assertIn('sonra yeniden denenir', out[platform])

    def test_bilinmeyen_hata_kayda_duser(self):
        def bozuk(url, token):
            raise ValueError('garip cevap')
        out = self.oku(http_call=bozuk)
        self.assertIn('hata kaydında', out['X'])
        with atolye.database() as db:
            rows = [dict(r) for r in db.execute('SELECT * FROM app_errors')]
        self.assertTrue(any('garip cevap' in r['message'] for r in rows), rows)


if __name__ == '__main__':
    unittest.main()
