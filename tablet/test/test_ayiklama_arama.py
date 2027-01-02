"""0.87-test.6, 5. madde: işler adıyla değil konusuyla aranır; açık arşivler de sıraya girer (0 çağrı). Metni korunan eserden dışarı söz çıkmaz."""
import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from urllib.parse import unquote_plus

import acik_veri
import atolye
import bilgi_kasasi
import character_engine as ce
from test_l21_tek_tarama import L21Base


class Konu(L21Base):
    def setUp(self):
        super().setUp()
        self.acik, self.urls = [], []
        bilgi_kasasi.AG.set()
        self.addCleanup(bilgi_kasasi.AG.clear)
        for p in (patch.object(acik_veri, 'getir', self.kapi), patch.object(acik_veri, '_SIRA', {k: [v[0], -99.0] for k, v in acik_veri._SIRA.items()}),
                  patch.object(acik_veri.time, 'sleep')):
            p.start()
            self.addCleanup(p.stop)
        with atolye.database() as db:
            db.execute('DELETE FROM works')
            db.execute('UPDATE character_agenda_feeds SET enabled=0')

    def kapi(self, url, limit=0):
        self.acik.append(unquote_plus(url))
        if 'wikipedia' in url:
            return json.dumps({'query': {'pages': [{'pageid': 7, 'index': 1, 'title': 'Arıcılık', 'fullurl': 'https://tr.wikipedia.org/wiki/Aricilik',
                                                    'extract': 'Arıcılık, arı kovanı ve bal üretimiyle uğraşan tarım dalıdır; kovan bakımı mevsime göre değişir.'}]}}).encode()
        return b'{}'

    def eser(self, title, goal='', kind='Diğer'):
        wid = self.fx.api('/api/eser', {'title': title, 'kind': kind, 'rooms': ['Redaktör']})['id']
        if goal:
            with atolye.database() as db:
                row = {c['name']: (0 if 'INT' in c['type'] else '') for c in db.execute('PRAGMA table_info(personal_runs)')}
                row.update(id=wid[::-1], work=wid, goal=wid, contract=json.dumps({'goal': goal}), created=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
                db.execute(f"INSERT INTO personal_runs({','.join(row)}) VALUES({','.join('?' * len(row))})", tuple(row.values()))
        return wid

    def tara(self):
        out = ce.tasari_radar_cycle(atolye.database, force=True, fetcher=lambda u: self.urls.append(unquote_plus(u)) or b'<rss><channel></channel></rss>',
                                    free_model_call=lambda p: self.fail('model çağrıldı'), now=self.now, root=atolye.asset_root())
        self.now += timedelta(minutes=20)
        return out

    def aranan(self):
        return [u.split('q=')[1].split('&')[0] for u in self.urls if 'news.google.com/rss/search' in u]

    def test_isin_adi_degil_konusu_aranir(self):
        self.eser('Kavşak', 'Kavşak için arı kovanı bakımını anlatan bir yazı hazırla')
        self.tara()
        self.assertEqual(len(self.aranan()), 1)
        self.assertNotIn('Kavşak', self.aranan()[0])
        self.assertIn('kovan', self.aranan()[0])

    def test_son_talimat_duzeltmeyse_konuyu_onceki_soyler(self):
        wid = self.eser('Kavşak', 'arı kovanı bakımını anlatan bir yazı hazırla')
        with atolye.database() as db:
            db.execute('CREATE TEMP TABLE t AS SELECT * FROM personal_runs')
            db.execute("UPDATE t SET goal='ikinci',id=?,created=?,contract=?", ('b' * 32, datetime.now(timezone.utc).isoformat(), json.dumps({'goal': 'İkinci bölümün girişini kısalt'})))
            db.execute('INSERT INTO personal_runs SELECT * FROM t')
        self.tara()
        self.assertIn('kovan', self.aranan()[0])
        self.assertEqual(ce._arama_sozleri('Kavşak bölüm 2 videosunu kurgula', 'Kavşak'), [])
        self.assertEqual(ce._arama_sozleri('zeytinyağı için slogan yaz', 'Zeytinyağı'), ['zeytinyağı'])
        self.assertTrue(wid)

    def test_yalniz_adi_olan_is_adiyla_aranmaz_konulu_ad_aranir(self):
        self.eser('Kavşak')
        self.tara()
        self.assertEqual(self.aranan(), [])
        self.eser('Sokak kedileri üzerine kısa bir yazı')
        self.tara()
        self.assertEqual(self.aranan(), ['Sokak kedileri'])

    def test_acik_arsiv_de_bakilir_buldugu_kasada_durur(self):
        wid = self.eser('Kavşak', 'Kavşak için arı kovanı bakımını anlatan bir yazı hazırla')
        self.tara()
        self.assertTrue([u for u in self.acik if 'wikipedia' in u])
        with atolye.database() as db:
            self.assertEqual([h['ad'] for h in bilgi_kasasi.ara(db, 'arı kovanı bakımı', work=wid, room='Redaktör')], ['Arıcılık'])
        before = len(self.acik)
        self.tara()  # aynı konu bir ay yeniden aranmaz
        self.assertEqual(len(self.acik), before)

    def test_siire_ansiklopedi_aranmaz(self):
        self.eser('Kavşak', 'arı kovanı üzerine bir şiir yaz')
        self.tara()
        self.assertEqual(self.acik, [])

    def test_korunan_eserden_disari_soz_cikmaz(self):
        self.eser('Kapalı Kitap', 'arı kovanı bölümünü genişlet')
        with patch('autonomy_policy.text_protected', return_value=True):
            self.tara()
        self.assertEqual((self.aranan(), self.acik), ([], []))
        with atolye.database() as db:  # Meczup bulguyu yine bu işe bağlayabilir
            self.assertEqual([t['title'] for t in ce.open_topics(db)], ['Kapalı Kitap'])


if __name__ == '__main__':
    unittest.main()
