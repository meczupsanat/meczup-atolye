"""0.87-test.6, 2. madde: işe yarayan kaybolmaz. Seçilen her bulgu, neden seçildiği ve odanın yorumuyla kasada durur; eskiyen haber
silinmez, "yeniden doğrulanmalı" diye gelir. Esin Atlası'ndakiler de kasadan bulunur; oda işe başlarken onları görür."""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import atolye
import bilgi_kasasi as kasa
import inspiration_atlas
import modelsiz
import studio_automation
import test_workflow_operations as fixtures


class KasaBase(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def haber(self, title, gun, body='', note='', deep='', keep=True):
        when = (datetime.now(timezone.utc) - timedelta(days=gun)).isoformat()
        with atolye.database() as db:
            eid = studio_automation.ingest(db, {'id': 'radar:Tasarı', 'kind': 'Gündem'}, [
                {'key': title, 'title': title, 'url': 'https://haber.example/' + str(abs(hash(title))), 'body': body, 'published': when}], now=when)[0]
            studio_automation.record_read(db, eid, True, keep, note, when)
            if keep:
                db.execute("INSERT INTO research_routes(event,rooms,targets,work,platform,score,note,deep,state,tried,created,updated) "
                           "VALUES(?,'[\"Tasarı\"]','[\"beceri\"]','','',7,?,?,'teslim','',?,?)", (eid, note, deep, when, when))
        return eid

    def tur(self):
        kasa.dizinle(atolye.database, atolye.asset_root())
        with atolye.database() as db:
            kasa.temizle(db)

    def ara(self, soru, **kw):
        with atolye.database() as db:
            return kasa.ara(db, soru, **kw)


class SecilenKalir(KasaBase):
    def test_60_gun_onceki_bulgu_yeniden_dogrulanmali_diye_gelir(self):
        self.haber('Zeytin dalından kâğıt yapan atölye', 60, 'Ayvalık atölyesi budama artığını hamura çeviriyor.')
        self.tur()
        self.tur()  # temizlik onu silmez
        found = self.ara('zeytin kâğıt', work=self.fx.work, room='Tasarı')
        self.assertEqual([(h['ad'], h['durum']) for h in found], [('Zeytin dalından kâğıt yapan atölye', 'yeniden doğrulanmalı')])

    def test_neden_secildigi_ve_oda_yorumu_da_bulunur(self):
        eid = self.haber('Budama artığı hamura dönüyor', 1, 'Ayvalık.', note='Kitap kapağında dokulu yüzey için kullanılabilir.')
        self.tur()
        self.assertEqual([h['ad'] for h in self.ara('kapak dokulu yüzey', room='Kurgu')], ['Budama artığı hamura dönüyor'])
        with atolye.database() as db:
            db.execute("UPDATE research_routes SET deep='Mürekkep emişi düşük; serigrafi baskıya yatkın.' WHERE event=?", (eid,))
        self.tur()  # sonradan yazılan oda yorumu da girer
        hit = self.ara('serigrafi mürekkep', room='Kurgu')[0]
        self.assertEqual(hit['ad'], 'Budama artığı hamura dönüyor')
        self.assertIn('not', hit['yer'])  # haberin sözü değil, Atölye'nin notu

    def test_elenen_girmez(self):
        self.haber('Zeytin dalından kâğıt yapan atölye', 1, keep=False)
        self.tur()
        self.assertEqual(self.ara('zeytin kâğıt'), [])

    def test_gundem_sorusunda_eski_haber_ve_not_bugunun_haberi_sayilmaz(self):
        self.haber('Zeytin dalından kâğıt yapan atölye', 60, 'Ayvalık atölyesi hamur yapıyor.', note='Kapakta kullanılabilir.')
        self.tur()
        with atolye.database() as db:
            self.assertNotIn('Zeytin', modelsiz.gundem(db, 'gündemde ne var?'))
            self.assertNotIn('Kapakta', modelsiz.kasadan(db, 'zeytin kâğıt kapakta kullanılabilir mi, ne oldu?'))

    def test_atolyenin_isi_ararken_gecerken_gordugu_haber_eskiyince_gelmez(self):
        eski = (datetime.now(timezone.utc) - timedelta(days=60)).isoformat()
        with atolye.database() as db:
            kasa.yaz(db, 'haber:canli-1', 'haber', [('', 'Zeytin dalından kâğıt yapılıyor')], ad='Zeytin kâğıt', created=eski)
        self.assertEqual(self.ara('zeytin kâğıt'), [])
        self.tur()
        with atolye.database() as db:
            self.assertFalse(db.execute("SELECT 1 FROM kasa_kaynak WHERE ref='haber:canli-1'").fetchone())


class EsinAtlasi(KasaBase):
    def esin(self, work, idea):
        with atolye.database() as db:
            out = inspiration_atlas.link_radar_finding(db, work, url='https://example.org/' + str(abs(hash(idea))), title='Serigrafi ustası', excerpt='Usta kalıp anlatıyor.', note=idea)
        return out['atom']

    def test_atlastaki_fikir_is_baslarken_bulunur_reddedilen_cikar(self):
        atom = self.esin(self.fx.work, 'Kapakta iki renk serigrafi kalıbı denenebilir')
        self.tur()
        found = self.ara('serigrafi kapak kalıbı', work=self.fx.work, room='Kurgu')
        self.assertEqual([h['tur'] for h in found], ['esin'])
        self.assertIn('Esin Atlası', found[0]['kaynak'])
        with atolye.database() as db:
            db.execute("UPDATE inspiration_atoms SET state='rejected' WHERE id=?", (atom,))
        self.tur()
        self.assertEqual(self.ara('serigrafi kapak kalıbı', work=self.fx.work, room='Kurgu'), [])

    def test_kitabin_esini_baska_ise_cikmaz(self):
        kitap = self.fx.api('/api/eser', {'title': 'Kapalı Kitap', 'kind': 'Kitap', 'rooms': ['Redaktör']})['id']
        self.esin(kitap, 'Kapakta iki renk serigrafi kalıbı denenebilir')
        self.tur()
        self.assertTrue(self.ara('serigrafi kapak kalıbı', work=kitap, room='Kurgu'))
        with patch('autonomy_policy.text_protected', lambda _db, work: work == kitap):
            self.assertEqual(self.ara('serigrafi kapak kalıbı', work=self.fx.work, room='Kurgu', hepsi=True), [])


if __name__ == '__main__':
    unittest.main()
