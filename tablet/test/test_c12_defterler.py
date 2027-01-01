"""C12, C4 (ADR-032): tek ortak havuz, dosya tek nüsha; ajan defterinden bulup uygular. Tek düzeltme başka eserde de geçerli,
"yalnız bunda" o eserde kalır, aynı ders iki ajanda odanın, iki odada ya da "hep böyle" denince Meczup'un defterine geçer.
Meczup'un defterini ajan açamaz: işle ilgili kuralı Meczup işin yanına koyar. Hepsi sohbetten."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import atolye
import defterler
import room_files
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye


def defter(a, konu, ajan=''):
    """O işte ajanın isteminde giden defterler."""
    asked = [p for p in a.istemler(konu) if (ajan + ' ajanısın' if ajan else 'ajanısın') in p[:200]]
    found = re.search(r'"defterler": (\{.*?\n \})', asked[-1], re.S) if asked else None
    return json.loads(found.group(1)) if found else {}


class Defterler(unittest.TestCase):
    def soyle(self, a, message):
        reply = a.soyle(message).get('reply', '')
        print(f'> {message}\n  < {reply[:300]!r}')
        return reply

    def is_ver(self, a, message, *corrections):
        self.assertTrue(a.ver(message)[2], message)
        for note in corrections:
            self.assertTrue(a.ver(note)[2], note)
        a.soyle('teşekkürler')

    def test_tek_duzeltme_baska_eserde_de_uygulanir(self):
        with Atolye() as a:
            self.is_ver(a, 'Bakırcılar üzerine kısa bir yazı yaz', 'düzelt, emoji kullanma', 'düzelt, çekiç seslerini de anlat')
            self.is_ver(a, 'Su değirmenleri üzerine kısa bir yazı yaz')
            got = defter(a, 'Su değirmenleri', 'Yazar')
            print('--- Yazar’ın defteri başka eserde:', got)
            self.assertEqual(got.get('defterin'), ['emoji kullanma (Bakırcılar üzerine kısa bir yazı)'])
            self.assertNotIn('çekiç', str(got))  # o eserin içeriği
            self.assertNotIn('bu_eserde', got)
            # Bir işte iki ajan çalıştı: ikisinin defterinde de var, ama bu "iki ajana verildi" sayılmaz.
            self.assertEqual(defter(a, 'Su değirmenleri', 'Editör').get('defterin'), got['defterin'])
            self.assertNotIn('odanin_defteri', got)
            # Aynı esere yeni iş: o eserin dersi de gelir.
            self.is_ver(a, 'bakırcılar yazısını İngilizceye çevir')
            self.assertIn('çekiç', str(defter(a, 'İngilizceye çevir').get('bu_eserde')))
            # Tersi söylenince son söz geçerlidir.
            self.is_ver(a, 'Kilim motifleri üzerine kısa bir yazı yaz', 'düzelt, emoji kullan')
            self.is_ver(a, 'Deniz fenerleri üzerine kısa bir yazı yaz')
            self.assertEqual([d.split(' (')[0] for d in defter(a, 'Deniz fenerleri', 'Yazar')['defterin']], ['emoji kullan'])
            files = [p.relative_to(a.data).as_posix() for p in a.data.rglob('DEFTER.md')]
            print('--- defter dosyaları', files)
            self.assertIn('Meczup Havuzu/Odalar/Yazı Atölyesi/Yazar/DEFTER.md', files)

    def test_ders_odaya_ve_meczupa_yukselir(self):
        with Atolye() as a:
            a.gemini.metin = lambda p: ''
            self.is_ver(a, 'Bakırcılar üzerine kısa bir yazı yaz', 'düzelt, soru işareti kullanma')
            self.is_ver(a, 'Kar üzerine bir şiir yaz', 'düzelt, soru işareti kullanma')
            rows = a.oku("SELECT kimin,room,ders FROM defter WHERE durum='gecerli'")
            print('--- aynı odada iki ajan', rows)
            self.assertEqual(rows, [('oda', 'Redaktör', 'soru işareti kullanma')])
            self.is_ver(a, 'Çay bahçesi için yağlı boya afiş tasarla', 'düzelt, soru işareti kullanma')
            rows = a.oku("SELECT kimin,ders FROM defter WHERE durum='gecerli'")
            print('--- iki ayrı odada', rows)
            self.assertEqual(rows, [('meczup', 'soru işareti kullanma')])
            self.is_ver(a, 'Çınar ağacı için yağlı boya afiş tasarla', 'düzelt, bundan sonra görsellerde kırmızı kullanma')
            self.is_ver(a, 'Eski köprüler üzerine kısa bir yazı yaz')
            got = defter(a, 'Eski köprüler', 'Yazar')
            self.assertEqual(got.get('meczup_bu_is_icin_verdi'), ['soru işareti kullanma (Çay bahçesi için yağlı boya afiş)'])
            self.assertNotIn('kırmızı', str(got))  # Meczup'un defterinde var, bu işin değil: ajana verilmez

    def test_adiyla_duzeltme_yanlis_anlama_ve_araya_giren_soz(self):
        with Atolye() as a:
            for name in ('Balık pazarı', 'Taş ocakları'):
                self.assertTrue(a.ver(f'{name} üzerine kısa bir yazı yaz')[2])
            self.assertTrue(a.ver('balık pazarı yazısını düzelt, daha uzun yaz')[2])
            rows = "SELECT DISTINCT ders FROM defter WHERE durum='gecerli'"
            self.assertEqual(a.oku(rows), [('daha uzun yaz',)])  # işin adı derse girmez
            before = a.oku('SELECT dayanak FROM defter')[0][0]
            self.soyle(a, 'onu demedim, taş ocaklarını dedim')
            self.assertEqual(a.oku('SELECT DISTINCT durum FROM defter WHERE dayanak=?', before), [('silindi',)])
            self.assertEqual(a.oku(rows), [('daha uzun yaz',)])
            self.soyle(a, 'bugün hava çok güzel')
            self.assertNotIn('bütün odalarda', self.soyle(a, 'hep böyle olsun'))  # o düzeltmeye söylenmedi

    def test_paylasim_duzeltmesi_de_deftere_yazilir(self):
        with Atolye() as a:
            made = a.api('/api/karakter-akisi', {'action': 'generate', 'topic': 'Kış bahçeleri', 'platforms': ['X'], 'use_ai': True})
            post = made['posts'][0]
            done = a.api('/api/karakter-akisi', {'action': 'decide', 'id': post['id'], 'decision': 'revise', 'note': 'emoji kullanma'})
            self.assertNotIn('hata', done, done)
            a.api('/api/karakter-akisi', {'action': 'generate', 'topic': 'Kış sporları', 'platforms': ['X'], 'use_ai': True})
            asked = a.istemler('Konu / Gündem: Kış sporları')
            print('---', asked[-1][-160:])
            self.assertIn('emoji kullanma', asked[-1])

    def test_sahip_defteri_soyleyerek_yonetir(self):
        with Atolye() as a:
            self.assertTrue(a.ver('Bakırcılar üzerine kısa bir yazı yaz')[2])
            self.assertTrue(a.ver('düzelt, daha kısa yaz')[2])
            self.assertIn('yalnız “Bakırcılar', self.soyle(a, 'yalnız bunda'))
            a.soyle('teşekkürler')
            self.is_ver(a, 'Su değirmenleri üzerine kısa bir yazı yaz')
            self.assertEqual(defter(a, 'Su değirmenleri', 'Yazar'), {})
            self.assertTrue(a.ver('Kilim motifleri üzerine kısa bir yazı yaz')[2])
            self.assertTrue(a.ver('düzelt, sade yaz')[2])
            self.assertIn('bütün odalarda', self.soyle(a, 'hep böyle olsun'))
            a.soyle('teşekkürler')
            self.is_ver(a, 'Çınar ağacı için yağlı boya afiş tasarla')
            self.assertIn('sade yaz', str(defter(a, 'Çınar ağacı').get('meczup_bu_is_icin_verdi')))
            self.assertIn('sade yaz', self.soyle(a, 'Meczup’un defterinde ne var?'))
            self.assertIn('yazdım', self.soyle(a, 'Yazar’ın defterine şunu yaz: her yazıyı bir soruyla bitir'))
            shown = self.soyle(a, 'Yazar’ın defterini göster')
            self.assertIn('bir soruyla bitir', shown)
            self.assertIn('Yalnız “Bakırcılar', shown)
            self.assertIn('sildim', self.soyle(a, 'Yazar’ın defterinden bir soruyla bitir dersini sil'))
            self.assertNotIn('bir soruyla bitir', self.soyle(a, 'Yazar’ın defterini göster'))
            self.assertIn('sildim', self.soyle(a, 'ortak defterden sade yaz dersini sil'))
            self.assertIn('geri aldım', self.soyle(a, 'geri al'))
            self.assertIn('sade yaz', self.soyle(a, 'Meczup’un defterini göster'))

    def test_dosya_tek_nusha_acilista_yeniden_yazilmaz(self):
        body = b'\x00\x01klip' * 200_000

        def copies(data):
            return [p.relative_to(data).as_posix() for p in data.rglob('*')
                    if not p.is_symlink() and p.is_file() and p.stat().st_size == len(body)]

        def tree(data):
            return {p.relative_to(data).as_posix(): p.lstat().st_mtime_ns for p in (data / 'Meczup Havuzu').rglob('*')
                    if p.is_symlink() or p.is_file()}

        with tempfile.TemporaryDirectory() as temp:
            data = Path(temp) / 'Meczup'
            with Atolye(data=data) as a:
                work = a.eser('Liman', 'Diğer', ['Kurgu', 'Redaktör'])
                a.yukle(work, 'liman.mp4', body)
                self.is_ver(a, '“Liman” eseri için kısa bir yazı yaz')
                self.is_ver(a, '“Liman” eseri için yağlı boya afiş tasarla')
                print('--- kopya sayısı', len(copies(data)))
                self.assertEqual(len(copies(data)), 1, copies(data))
                before = tree(data)
                self.assertTrue(any(k.startswith('Meczup Havuzu/Eserler/Liman/') for k in before), list(before)[:5])
                self.assertFalse((data / 'Odalar').exists())
            with Atolye(data=data):
                after = tree(data)
            self.assertEqual({k: v for k, v in after.items() if before.get(k) != v}, {})


class EksikAd(unittest.TestCase):
    """Kitabın adı eksik söylense de iş kitabın eserine gider, metni ajana ulaşır."""

    def test_kitabin_adi_eksik_soylenirse(self):
        from test_a9_kitap_korumasi import KITAP, SIIR, Deneme as Kitap
        with Atolye(kural=True) as a:
            work = Kitap.kitap(self, a)
            a.ucretli_anahtar()
            for soz in ('Bir Asıldan Arta Kalan için arka kapak yazısı yaz', 'kitabım için tanıtım metni yaz'):
                self.assertTrue(a.ver(soz)[2], soz)
                a.soyle('teşekkürler')
                self.assertEqual(a.oku('SELECT work FROM hierarchy_chains ORDER BY rowid DESC LIMIT 1')[0][0], work, soz)
            asked = [c for c in a.gemini.calls if 'ajanısın' in c['prompt'][:200]]
            self.assertTrue(asked and all(SIIR[0] in c['prompt'] and not c['ucretsiz'] for c in asked))
            self.assertEqual([r[0] for r in a.oku('SELECT title FROM works')], [KITAP])
            reply = a.soyle('Arta Kalan için kapak yazısı yaz')['reply']  # adın bir parçası: sorar
            print(reply)
            self.assertIn('yeni bir iş mi', reply)
            self.assertTrue(a.ver('yeni bir iş')[2])


class EskiDuzen(unittest.TestCase):
    """0.86'dan gelen tablette kopyalar kalkar; sahibin elle koyduğu dosyaya dokunulmaz."""

    def test_kopyalar_kalkar(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        root = atolye.asset_root()
        root.mkdir(exist_ok=True)
        identity = 'ab' * 16
        (root / identity).write_bytes(b'asil dosya')
        with atolye.database() as db:
            db.execute('INSERT INTO assets VALUES(?,?,?,?,?,?)', (identity, fx.work, 'klip.mp4', 10, None, '2026-12-01'))
        base = root.parent
        old = [base / 'Meczup Havuzu' / 'Eski Eser' / f'{identity[:8]}-klip.mp4',
               base / 'Odalar' / 'Yazı Atölyesi' / 'Yazar' / 'Kaynaklar' / identity / 'klip.mp4',
               base / 'Odalar' / 'Yazı Atölyesi' / 'Yazar' / 'Yöntemler' / 'YONTEM.md']
        keep = base / 'Odalar' / 'Yazı Atölyesi' / 'elle.txt'
        for path in [*old, keep]:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'asil dosya')
        with atolye.database() as db:
            room_files.rebuild(db, root)
        self.assertFalse([p for p in old if p.exists()])
        self.assertTrue(keep.exists())
        self.assertFalse((base / 'Meczup Havuzu' / 'Eski Eser').exists())
        self.assertEqual((root / identity).read_bytes(), b'asil dosya')
        links = [p for p in (base / 'Meczup Havuzu' / 'Eserler').rglob('*') if p.is_symlink()]
        self.assertEqual([p.read_bytes() for p in links], [b'asil dosya'])


class Sozler(unittest.TestCase):
    def test_hangi_ders_tasinir(self):
        konu = {'bakir', 'fener', 'kuzey'}
        for beklenen, sozler in {
            'genel': ('daha kısa yaz', 'çok uzun olmuş', 'emoji kullanma', 'resmî bir dil kullan', 'İngilizce kelime kullanma',
                      'sonuna bir soru ekle', 'en çok 3 paragraf olsun', '200 kelimeyi geçmesin', 'giriş daha sade olsun',
                      'hep aynı kelimeyi kullanmışsın', 'hepsini kısalt', 'argo kullanma'),
            'eser': ('bedel 7.500 TL olsun', 'tarih yanlış, 12 Aralık olacak', 'fenerin ışığını da anlat', 'annemin adını da ekle',
                     'ikinci paragrafı çıkar', 'ilk sahne yağmurlu bir sokak olsun', 'Ahmet Usta’nın adını yaz',
                     'sadece bunda kısa olsun', 'bu seferlik uzun yaz', 'otelin adı Kuzey olacak', '“Işık” yerine “ışıltı” yaz'),
            'meczup': ('hep kısa yaz', 'bundan sonra emoji kullanma', 'bütün yazılarda sade dil kullan', 'bir daha argo kullanma'),
        }.items():
            for soz in sozler:
                self.assertEqual(defterler.kapsam(soz, konu), beklenen, soz)

    def test_ayni_ve_ters(self):
        for a in ('daha kısa yaz', 'biraz kısa tut', 'çok uzun olmuş', 'çok uzun olmuş, kısalt', 'uzun yazma'):
            self.assertTrue(defterler.ayni(a, 'kısa yaz'), a)
            self.assertTrue(defterler.ters(a, 'daha uzun yaz'), a)
        for a, b in (('daha kısa yaz', 'emoji kullanma'), ('giriş kısa olsun', 'başlık kısa olsun'), ('argo kullanma', 'emoji kullanma'),
                     ('daha kısa yaz', 'giriş daha uzun olsun'), ('sonuna bir soru ekle', 'emoji ekle')):
            self.assertFalse(defterler.ayni(a, b) or defterler.ters(a, b), (a, b))

    def test_gunluk_soz_defter_sozu_degildir(self):
        for soz in ('sadece bunu istiyorum', 'hep yoruluyorum', 'bana bir defter al', 'müşteri defterine not al: Ahmet aradı',
                    'eski defterleri karıştırdım, ne var ne yok baktım', 'Meczup bugün defter aldım', 'yazar arkadaşım defter göster dedi',
                    'bu seferlik affettim', 'her zaman böyle mi olacak', 'sadece bu akşam evdeyim', 'defterdar kim'):
            low = defterler._kat(soz)
            self.assertFalse(defterler._YALNIZ.fullmatch(low) or defterler._HEPSI.fullmatch(low), soz)
            self.assertIsNone(defterler._kimin(soz), soz)
        for soz, kimin in (('Yazar’ın defterinde ne var', ('ajan', 'Redaktör', 'Yazar')), ('Yazı Atölyesinin defterini göster', ('oda', 'Redaktör', '')),
                           ('Video Kurgucusu’nun defteri', ('ajan', 'Kurgu', 'Video Kurgucusu')), ('finans odasının defterini aç', ('oda', 'finance', '')),
                           ('Redaktör ajanının defterini göster', ('ajan', 'Redaktör', 'Redaktör')), ('senin defterinde ne yazıyor', ('meczup', '', '')),
                           ('X’in defterini göster', ('ajan', 'social', 'X'))):
            self.assertEqual(defterler._kimin(soz), kimin, soz)
        for soz in ('yalnız bunda', 'sadece bu yazıda böyle olsun', 'bu seferlik', 'bu yalnız bu iş için geçerli'):
            self.assertTrue(defterler._YALNIZ.fullmatch(defterler._kat(soz)), soz)
        for soz in ('hep böyle olsun', 'bundan sonra hep böyle yap', 'her yerde böyle olsun', 'bunu bütün odalarda uygula'):
            self.assertTrue(defterler._HEPSI.fullmatch(defterler._kat(soz)), soz)


if __name__ == '__main__':
    unittest.main()
