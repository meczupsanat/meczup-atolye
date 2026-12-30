"""C14 ve ADR-032'nin 3. kuralı (ADR-036): sohbette söylenen karar yerini bulur. "Kıyı serisinde…" serinin, "her yazıda…"
Meczup'un ortak defterinin, ötekiler eserin kararıdır. Hepsi sohbetten; gizli satırı taklit model koyar."""
import json
import unittest

import anlama
import atolye
import defterler
import karar_yeri
import memory_unify
import test_workflow_operations as fixtures
import workspace_tools as studio
from deneme_duzeni import Atolye


class KararYeri(unittest.TestCase):
    def soyle(self, a, said, cevap=None):
        a.gemini.sohbet = (lambda _: cevap) if cevap else None
        reply = a.soyle(said)
        self.assertNotIn('hata', reply, f'{said}: {reply}')
        print(f'> {said}\n  < {reply["reply"][:300]!r}')
        return reply['reply']

    def kararlar(self, a):
        return a.oku("SELECT scope_kind,scope_key,note FROM memory_decisions WHERE state='active' AND origin!='seed' ORDER BY created")

    def ortak(self, a):
        return [r[0] for r in a.oku("SELECT ders FROM defter WHERE kimin='meczup' AND durum='gecerli'")]

    def test_seriye_soyleyerek_karar(self):
        with Atolye() as a:
            a.eser('Kıyı')
            a.eser('Kıyı 2. Bölüm')
            other = a.eser('Bozkır')
            reply = self.soyle(a, 'Kıyı serisinde müzik hep piyano olsun', 'Olur. ⟦kaydet|karar|Kıyı|Müzik hep piyano olsun.⟧')
            self.assertEqual(self.kararlar(a), [('series', 'Kıyı', 'Müzik hep piyano olsun.')])
            self.assertIn('serisini açtım', reply)
            self.assertIn('Kıyı 2. Bölüm', reply)
            # Seriye bağlı eserin işine gider, ötekine gitmez.
            self.assertTrue(a.ver('Kıyı 2. Bölüm için kısa bir tanıtım yazısı yaz')[2])
            self.assertIn('Müzik hep piyano olsun.', [p for p in a.istemler('tanıtım yazısı yaz') if 'ajanısın' in p[:200]][0])
            self.soyle(a, 'teşekkürler')
            self.assertTrue(a.ver('Bozkır için kısa bir duyuru metni yaz')[2])
            self.assertNotIn('Müzik hep piyano', [p for p in a.istemler('duyuru metni yaz') if 'ajanısın' in p[:200]][0])
            self.soyle(a, 'teşekkürler')
            # Sonradan bağlanan eser de alır; model olmadan söylenen kalıp da seriyi tanır; son söz geçerlidir, geri alınır.
            self.assertIn('Kıyı', self.soyle(a, 'Bozkır da Kıyı serisinden', 'Tamam. ⟦kaydet|seri|Bozkır|Kıyı⟧'))
            self.assertEqual(a.oku('SELECT series FROM project_profiles WHERE work=?', other), [('Kıyı',)])
            self.soyle(a, 'Karar: Kıyı serisinde dublaj olsun')
            self.assertIn('eskisi kalktı', self.soyle(a, 'Karar: Kıyı serisinde dublaj olmasın'))
            self.assertIn('geri aldım', self.soyle(a, 'geri al'))
            self.assertEqual([n for _, _, n in self.kararlar(a)], ['Müzik hep piyano olsun.', 'Kıyı serisinde dublaj olsun'])

    def test_yeni_seri_sohbetten_acilir(self):
        with Atolye() as a:
            fener = a.eser('Fener')
            reply = self.soyle(a, 'Fener’i Gece Masalları serisine bağla', 'Olur. ⟦kaydet|seri|Fener|Gece Masalları⟧')
            self.assertIn('“Gece Masalları” serisini açtım', reply)
            self.assertEqual(a.oku('SELECT series FROM project_profiles WHERE work=?', fener), [('Gece Masalları',)])
            reply = self.soyle(a, 'Gece Masalları serisinde altyazı kullanılmasın', 'Tamam. ⟦kaydet|karar|Gece Masalları serisi|Altyazı kullanılmasın.⟧')
            self.assertIn('Gittiği eserler: Fener', reply)
            self.assertEqual(self.kararlar(a), [('series', 'Gece Masalları', 'Altyazı kullanılmasın.')])

    def test_her_yerde_denen_ortak_deftere(self):
        with Atolye() as a:
            a.eser('Kıyı')
            self.soyle(a, 'Karar: Kıyı eserinde altyazı beyaz olsun')  # konuşulan eser Kıyı
            reply = self.soyle(a, 'bundan sonra her yazıda kaynak belirtilsin', 'Olur. ⟦kaydet|karar||Her yazıda kaynak belirtilsin.⟧')
            self.assertNotIn('Hangi', reply)
            self.assertIn('bütün işlerde', reply)
            self.assertEqual(self.ortak(a), ['Her yazıda kaynak belirtilsin.'])
            self.assertEqual(len(self.kararlar(a)), 1)  # konuşulan esere yapışmadı
            self.assertTrue(a.ver('deniz fenerleri üzerine kısa bir yazı yaz')[2])  # başka bir eserin işine de gider
            first = [p for p in a.istemler('deniz fenerleri') if 'ajanısın' in p[:200]][0]
            self.assertIn('Her yazıda kaynak belirtilsin', first)
            self.soyle(a, 'teşekkürler')
            self.soyle(a, 'peki ya sahiller?')  # Meczup kendi kuralını bilir
            self.assertIn('Her yazıda kaynak belirtilsin', a.istemler('"yeni_mesaj":' + json.dumps('peki ya sahiller?', ensure_ascii=False))[-1])
            self.soyle(a, 'Kıyı’da hiçbir videoda dublaj olmasın', 'Olur. ⟦kaydet|karar|her yerde|Dublaj olmasın.⟧')  # eser adıyla söylendi: eserin
            self.assertEqual(self.kararlar(a)[-1][0], 'work')
            self.assertIn('bütün işlerde', self.soyle(a, 'Karar: hiçbir yazıda emoji kullanılmasın'))
            self.assertIn('geri aldım', self.soyle(a, 'geri al'))
            self.assertEqual(self.ortak(a), ['Her yazıda kaynak belirtilsin.'])

    def test_hangi_eser_sorusuna_her_yerde_ya_da_seri(self):
        with Atolye() as a:
            reply = self.soyle(a, 'Karar: başlıklar hep kısa olsun')
            self.assertIn('her yerde mi', reply)
            self.soyle(a, 'her yerde')
            self.assertEqual(self.ortak(a), ['başlıklar hep kısa olsun'])
            self.assertIn('Hangi esere', self.soyle(a, 'Karar: kapak mavi olsun'))
            self.soyle(a, 'Kıyı serisine')
            self.assertEqual(self.kararlar(a), [('series', 'Kıyı', 'kapak mavi olsun')])


class Sozler(unittest.TestCase):
    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)

    def test_seri_adi_dogru_taninir(self):
        with atolye.database() as db:
            for name in ('Kıyı', 'İz ve Gölge', 'Ses ve Yankı'):
                memory_unify.save_series(db, name, 'Kısa olsun.')
            for said, want in (('Kıyı serisinde müzik piyano olsun', ('Kıyı', False)), ('kıyı serisinin kapakları mavi olsun', ('Kıyı', False)),
                               ('bundan sonra İz ve Gölge serisinde dublaj olsun', ('İz ve Gölge', False)), ('Gölge serisinde altyazı olmasın', ('İz ve Gölge', False)),
                               ('“Ses ve Yankı” serisinde sahne kısa olsun', ('Ses ve Yankı', False)), ('Bu Gece Masalları serisinde ışık az olsun', ('Gece Masalları', True)),
                               ('liman serisinde müzik olmasın', ('Liman', True)), ('Bundan sonra Taş ve Su serisinde sis olsun', ('Taş ve Su', True))):
                found = karar_yeri.seri(db, said)
                self.assertEqual((found['ad'], found['yeni']), want, said)
            for said in ('bu serisinde müzik olmasın', 'seri üretim yapalım', 'yeni bir seri açalım', 'Kıyı’da müzik olmasın', 'serin bir gün', 'serisi güzel'):
                self.assertIsNone(karar_yeri.seri(db, said), said)
            self.assertEqual(sorted(karar_yeri.seri(db, 'Ve serisinde olsun') or {}), [])

    def test_her_yerde_denen_karar_yenileri_gelince_dusmez(self):
        kurallar = ('emoji kullanılmasın', 'kaynak belirtilsin', 'argo olmasın', 'rakamlar yazıyla geçsin', 'tarih başta dursun', 'imza konulmasın', 'ünlem kullanılmasın')
        with atolye.database() as db:
            work = studio.project(db, {'title': 'Kıyı', 'kind': 'Diğer', 'rooms': ['Redaktör']})
            for note in kurallar:
                karar_yeri.kaydet(db, karar_yeri.GENEL, note)
            given = defterler.okut(db, work, 'Redaktör', 'Yazar')['meczup_bu_is_icin_verdi']
            self.assertEqual(sorted(given), sorted(kurallar))

    def test_her_yer_mi_eser_mi(self):
        with atolye.database() as db:
            studio.project(db, {'title': 'Kıyı', 'kind': 'Diğer', 'rooms': ['Redaktör']})
            for said in ('her yerde altyazı beyaz olsun', 'hiçbir videoda hazır müzik kullanmayalım', 'bütün yazılar sade olsun', 'her gönderide kaynak olsun', 'her işte önce kaynağa bak'):
                self.assertEqual((karar_yeri.bul(db, said) or {}).get('work'), karar_yeri.GENEL, said)
            for said in ('müzik hep piyano olsun', 'her bölümün sonunda şiir okunsun', 'her ay bir bülten çıksın', 'dublaj olmasın', 'Kıyı’da hiçbir videoda dublaj olmasın',
                         'her sahnede sis olsun', 'her cuma paylaşalım'):
                self.assertIsNone(karar_yeri.bul(db, said), said)
            self.assertTrue(anlama.adiyla(db, 'Kıyı’da dublaj olmasın', [{'id': 'k', 'title': 'Kıyı'}])['eserler'])


if __name__ == '__main__':
    unittest.main()
