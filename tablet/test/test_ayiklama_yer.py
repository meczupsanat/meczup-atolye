"""0.87-test.6, 1. madde (sahip, 30 Aralık 2026: "işe yaramayacak şey için kota dahi harcanmamalı"): kartta, öneride ya da işte yeri olmayan
bulguya model çağrılmaz; bekleyen öneri araya giren haberler yüzünden kaybolmaz. Finans aynen sürer."""
import json
import re
import unittest
from datetime import timedelta
from unittest.mock import patch

import atolye
import bir_gun
import character_engine
import owner_waiting
import studio_automation
from test_l21_tek_tarama import L21Base

ODA = 'bir kez derinleştir'


def haber(title, k, day='Wed, 16 Dec 2026 08:00:00 GMT'):
    return (f'<item><guid>{k}</guid><title>{title}</title><link>https://example.org/{k}</link><description>{title} özeti.</description>'
            f'<pubDate>{day}</pubDate></item>')


class YerBase(L21Base):
    def setUp(self):
        super().setUp()
        self.calls, self.hedef, self.oda = [], {}, {}

    def model(self, prompt):
        self.calls.append(prompt)
        if 'Bulgular:' in prompt:
            return json.dumps({'items': [{'no': int(n), 'alaka': 8, 'keep': True, 'rooms': [self.oda.get(t, 'Tasarı')], 'hedef': self.hedef.get(t, ['paylasim']),
                                          'note': 'Neden işe yarar.'} for n, t in re.findall(r'^(\d+)\. Başlık: (.+?) \|', prompt, re.M)]}, ensure_ascii=False)
        if ODA in prompt:
            return 'Odanın bakışı.'
        if '"option_a"' in prompt:
            return json.dumps({'title': 'Öneri', 'commentary': 'Bakmaya değer.', 'option_a': 'Not yaz', 'option_b': 'Beklet'}, ensure_ascii=False)
        return json.dumps({'tavir': 'Sözüm var.', 'social_copy': 'Kapısı açık kalan tek yer.'}, ensure_ascii=False)

    def tara(self, *titles, **kw):
        raw = ('<rss><channel>' + ''.join(haber(t, f'{abs(hash(t)) % 10 ** 9}') for t in titles) + '</channel></rss>').encode()
        out = character_engine.tasari_radar_cycle(atolye.database, force=True, fetcher=lambda _u: raw, free_model_call=self.model, now=self.now,
                                                  root=atolye.asset_root(), max_signals=kw.get('max_signals', 3))
        self.now += timedelta(minutes=20)
        return out

    def oda_cagrisi(self):
        return [c for c in self.calls if ODA in c]

    def oku(self, sql, *args):
        with atolye.database() as db:
            return [tuple(r) for r in db.execute(sql, args)]

    def yollar(self):
        return {t: s for t, s in self.oku('SELECT e.title,r.state FROM research_routes r JOIN source_events e ON e.id=r.event')}


class YeriOlmayan(YerBase):
    def test_uc_kart_beklerken_oda_yorumu_yazilmaz(self):
        with atolye.database() as db:
            bir_gun.dolu(db)
        self.tara('Köy okulunun damı akıyor', 'Sahaf çarşısı yeniden açılıyor')
        self.assertEqual(self.oda_cagrisi(), [])
        self.assertEqual(sum('Bulgular:' in c for c in self.calls), 1)
        self.assertEqual(set(self.yollar().values()), {'teslim'})  # gündem eskir: sonradan paylaşılmaz, ama kaydı durur
        with atolye.database() as db:
            db.execute("UPDATE character_posts SET state='rejected'")
        self.calls.clear()
        character_engine.agenda_research_cycle(atolye.database, free_model_call=self.model, now=self.now, root=atolye.asset_root())
        self.assertEqual(self.calls, [])

    def test_gunluk_kart_siniri_doluyken_de_yazilmaz(self):
        with atolye.database() as db:
            for n in range(2):
                bir_gun.kart(db, n + 1, f'Bugünün kartı {n}', 'approved')
            db.execute('UPDATE character_posts SET created=?', (self.now.isoformat(),))
        self.tara('Köy okulunun damı akıyor')
        self.assertEqual(self.oda_cagrisi(), [])

    def test_yer_varken_kart_gelir(self):
        self.tara('Köy okulunun damı akıyor')
        self.assertEqual(len(self.oda_cagrisi()), 1)
        self.assertEqual(len(self.oku("SELECT 1 FROM character_posts WHERE source_kind='gundem_otomatik'")), 1)

    def test_finans_yer_olmasa_da_surer(self):
        with atolye.database() as db:
            bir_gun.dolu(db)
        self.oda['Merkez Bankası faizi sabit tuttu'] = 'finance'
        self.tara('Merkez Bankası faizi sabit tuttu')
        self.assertEqual(len(self.oda_cagrisi()), 1)

    def test_yarisma_haberi_yer_olmasa_da_firsatlara_duser(self):
        with atolye.database() as db:
            bir_gun.dolu(db)
        self.tara('Kısa film yarışması başvuruları başladı')
        self.assertEqual(self.oda_cagrisi(), [])
        self.assertEqual(len(self.oku('SELECT 1 FROM opportunities')), 1)

    def test_eskimis_haber_yer_acilinca_kart_olmaz(self):
        self.tara('Köy okulunun damı akıyor', 'Sahaf çarşısı yeniden açılıyor', 'Deniz feneri müze oldu', max_signals=1)
        self.now += timedelta(days=5)
        self.calls.clear()
        self.tara()
        self.assertEqual(self.oda_cagrisi(), [])
        self.assertNotIn('bekliyor', self.yollar().values())


class BekleyenOneri(YerBase):
    ONERI = 'Küçük matbaalar için yeni bir baskı yöntemi tanıtıldı'

    def araya_haber(self, n):
        with atolye.database() as db:
            for k in range(n):
                studio_automation.ingest(db, {'id': 'agenda:x', 'kind': 'Gündem'}, [{'key': f'a{k}', 'title': f'Araya giren {k}. ayrı haber başlığı', 'url': f'https://example.org/a{k}',
                                                                                     'body': '', 'published': ''}], now=(self.now + timedelta(seconds=k)).isoformat())
                eid = db.execute("SELECT id FROM source_events WHERE event_key=?", (f'a{k}',)).fetchone()[0]
                studio_automation.record_read(db, eid, True, False, '', self.now.isoformat())

    def test_masa_doluyken_model_cagrilmaz_ve_30_haber_sonra_da_gelir(self):
        self.hedef[self.ONERI] = ['is']
        with patch.object(owner_waiting, 'oneri_dursun', return_value=True):
            self.tara(self.ONERI)
        self.assertEqual(self.oda_cagrisi(), [])
        self.araya_haber(35)
        self.tara()
        self.assertEqual([t for t, in self.oku('SELECT source_says FROM trend_project_pitches')][0].split(' — ')[0], self.ONERI)

    def test_eski_surumun_derinlesmis_bekleyeni_de_gelir(self):
        self.hedef[self.ONERI] = ['is']
        with patch.object(character_engine, 'agenda_research_cycle', return_value={}):
            self.tara(self.ONERI)  # derinleşti, teslim edilmedi
        self.assertEqual(self.yollar()[self.ONERI], 'derinlesti')
        self.araya_haber(35)
        character_engine.agenda_research_cycle(atolye.database, free_model_call=self.model, now=self.now, root=atolye.asset_root())
        self.assertEqual(len(self.oku('SELECT 1 FROM trend_project_pitches')), 1)

    def test_gunluk_oneri_siniri_doluysa_ertesi_gun_gelir(self):
        titles = [self.ONERI, 'Sahaflar için ortak katalog kuruldu', 'Taş baskı ustaları kurs açtı']
        self.hedef = {t: ['is'] for t in titles}
        self.tara(*titles)
        self.assertEqual(len(self.oku('SELECT 1 FROM trend_project_pitches')), 2)
        self.now += timedelta(days=1)
        self.tara()
        self.assertEqual(len(self.oku('SELECT 1 FROM trend_project_pitches')), 3)

    def test_bekleyen_oneri_kuyrugu_tikamaz(self):
        self.hedef = {t: ['is'] for t in ('Bir öneri konusu burada', 'İki numaralı öneri konusu', 'Üçüncü bir öneri konusu')}
        with patch.object(owner_waiting, 'oneri_dursun', return_value=True):
            self.tara(*self.hedef, max_signals=2)
            self.tara('Köy okulunun damı akıyor', max_signals=1)
        self.assertEqual(len(self.oku("SELECT 1 FROM character_posts WHERE source_kind='gundem_otomatik'")), 1)


class FedDuyurusu(YerBase):
    def test_ayni_duyuru_her_dakika_yeniden_sorulmaz(self):
        with atolye.database() as db:
            db.execute("UPDATE feed_watch SET enabled=1, items=? WHERE name='fed'",
                       (json.dumps([{'title': 'Fed staff paper on regional surveys', 'url': 'https://fed.example/1', 'date': '16 Dec'}]),))
        ilgisiz = lambda p: self.calls.append(p) or json.dumps({'alaka': 1, 'keep': False})
        for k in range(5):
            character_engine.agenda_research_cycle(atolye.database, free_model_call=ilgisiz, now=self.now + timedelta(minutes=k * 11), root=atolye.asset_root())
        self.assertLessEqual(len(self.calls), 2)


if __name__ == '__main__':
    unittest.main()
