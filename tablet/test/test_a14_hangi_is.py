"""A14: birden çok iş beklerken adı söylenen işe işlem yapılır; ad yoksa Meczup sorar; cevapta işin adı geçer;
sorup öğrendiğini bir daha sormaz. Hepsi sohbetten: gerçek sunucu, sahibin cümleleri."""
import sqlite3
import sys
import unittest

from deneme_duzeni import SERVER, Atolye

sys.path.insert(0, str(SERVER))
import anlama
import meczup_routing

STATES = ('SELECT w.title,c.state FROM hierarchy_chains c JOIN works w ON w.id=c.work ORDER BY c.rowid')


SUBJECTS = ('fener bekçileri', 'taş ocakları', 'balık pazarı', 'zeytin hasadı', 'eski köprüler', 'kış çayları',
            'sokak kedileri')
JOBS = [*(s + ' üzerine kısa bir yazı yaz' for s in SUBJECTS), 'deniz feneri için klip hazırla']
# (söz, anılan iş, geriye kalan istek)
NAMED = (
    ('fener yazısını paylaş', 'Fener bekçileri', 'paylaş'),
    ('fener yazisini paylas', 'Fener bekçileri', 'paylas'),
    ('Fener bekçileri üzerine kısa bir yazı eserini düzelt, tek paragraf olsun', 'Fener bekçileri',
     'düzelt, tek paragraf olsun'),
    ('taş ocakları yazısını sil', 'Taş ocakları', 'sil'),
    ('zeytin yazısını düzelt, daha kısa olsun', 'Zeytin hasadı', 'düzelt, daha kısa olsun'),
    ('köprü yazısı güzel olmuş, teşekkürler', 'Eski köprüler', 'güzel olmuş, teşekkürler'),
    ('kedi yazısını İngilizceye çevir', 'Sokak kedileri', 'İngilizceye çevir'),
    ('deniz feneri klibini kısalt', 'Deniz feneri için klip', 'kısalt'),
    ('fener klibine müzik ekle', 'Deniz feneri için klip', 'müzik ekle'),
)
UNRELATED = (
    'iklim değişikliği üzerine kısa bir yazı yaz', 'pencere önü çiçekleri hakkında yazı yaz', 'düğün konuşması yaz',
    'kahve dükkânı için afiş tasarla', 'su tasarrufu üzerine yazı yaz', 'Büyükçekmece sahilini araştır',
    'zeytinyağı markası için kapak tasarla', 'bugün kargoyu gönderdim', 'hikâyeyi kardeşime göndereceğim',
    'müzik dinlemek harika geldi', 'bugün hava çok güzel', 'listeye ekmek ekle', 'paylaşım takvimi hazırla')


ONAY_DEGIL = ('tamam kalsın', 'tamam vazgeçtim', 'evet değil', 'evet paylaşma', 'olur mu öyle', 'tamam sonra bakarız', 'tamam şimdilik dursun')


class Ad(unittest.TestCase):
    def test_kelimenin_cekimi_ayni_yapimi_baska(self):
        for a, b in (('kedi', 'kedileri'), ('köprü', 'köprüler'), ('kapak', 'kapağını'), ('klip', 'klibine'),
                     ('aşk', 'aşkın')):
            self.assertTrue(anlama.ayni(a, b), (a, b))
        for a, b in (('değişikliği', 'değiştir'), ('önü', 'onu'), ('zeytin', 'zeytinyağı'), ('göç', 'göçmen'),
                     ('konuşması', 'konuştuğumuz')):
            self.assertFalse(anlama.ayni(a, b), (a, b))

    def test_adin_parcasi_yeter_ilgisiz_soz_degmez(self):
        items = [{'title': meczup_routing.new_work_title(g), 'goal': g} for g in JOBS]
        for message, title, rest in NAMED:
            found = anlama.an(message, items)
            self.assertEqual([anlama.etiket(i['title']) for i in found['bulunan']], [title], message)
            self.assertTrue(found['belli'], message)
            self.assertEqual(found['kalan'], rest, message)
        for message in UNRELATED:
            self.assertEqual(anlama.an(message, items)['bulunan'], [], message)

    def test_emrin_kendisi_isin_adi_degildir(self):
        items = [{'title': meczup_routing.new_work_title(g), 'goal': g} for g in (
            'sokak kedileri üzerine kısa bir yazı yaz', 'paylaşım takvimi hazırla', 'ek açıklama metni hazırla')]
        for message, names in (('sokak kedileri yazısını paylaş', ['Sokak kedileri']), ('paylaş', []), ('bunu ekle', []),
                               ('paylaşım takvimini paylaş', ['Paylaşım takvimi'])):
            found = anlama.an(message, items)
            self.assertEqual([anlama.etiket(i['title']) for i in found['bulunan'] + found['diger']], names, message)


FENER, TAS, BALIK, KEDI = 'Fener bekçileri', 'Taş ocakları', 'Balık pazarı', 'Sokak kedileri'
# Fener, taş ocakları, balık pazarı bekliyor; sokak kedileri onaylanmış. (söz, istek ya da 'sor:…', işler)
SAYINGS = (
    ('feneri paylaş', 'share', [FENER]),
    ("fener yazısını Instagram ve X'te paylaş", 'share', [FENER]),
    ('fener yazısı ile balık yazısını paylaş', 'sor:hepsi:share', [BALIK, FENER]),  # ikisi: adları sayıp bir kez sorar
    ('fener ve balık yazılarını sil', 'delete', [BALIK, FENER]),
    ('fener yazısını paylaş, balık kalsın', 'sor:share', [BALIK, FENER]),
    ('sokak kedileri yazısını paylaş', 'share', [KEDI]),
    ('en son geleni paylaş', 'share', [BALIK]),
    ('ilk yazıyı sil', 'delete', [FENER]),
    ('bunu paylaş', 'sor:share', [BALIK, FENER, TAS]),
    ('taş gibi olmuş, paylaş', 'sor:share', [TAS]),  # ad değil, benzetme: dışarı çıkmadan sorulur
    ('düzelt, fenerin ışığını da anlat', 'sor:revise', [BALIK, FENER, TAS]),  # düzeltmenin içindeki kelime ad değil
    ('taş ocaklarını beğenmedim, yeniden yaz', 'revise', [TAS]),
    ('hepsini kısalt', 'revise', [BALIK, FENER, TAS]),
    ('yazıyı göster', 'show', [BALIK]),
    ('geçen haftaki yazıyı göster', 'sor:show', [BALIK, FENER, TAS]),
    ('kitabı oku', None, []),
    ('altın fiyatını göster', None, []),
    ('fener yazısını paylaştım', None, []),
    ('bugün kargoyu gönderdim', None, []),
    ('fener yazısını paylaşma', None, []),
    ('fener yazısını paylaşalım mı?', None, []),
    ('balık yemeği tarifi hazırla', None, []),
)


class HangiIs(unittest.TestCase):
    def test_zor_sozler(self):
        """Karar yalnız okunur, hiçbir şey uygulanmaz."""
        with Atolye() as a:
            self.ver(a, 'sokak kedileri üzerine kısa bir yazı yaz')
            a.soyle('teşekkürler')
            self.ver(a, *(s + ' üzerine kısa bir yazı yaz' for s in ('fener bekçileri', 'taş ocakları', 'balık pazarı')))
            db = sqlite3.connect((a.data / 'atolye.sqlite3').as_uri() + '?mode=ro', uri=True)
            self.addCleanup(db.close)
            db.row_factory = sqlite3.Row
            for message, want, names in SAYINGS:
                act = anlama.karar(db, message)
                kind = act and act['kind']
                jobs = [] if not act else act['adaylar'] if kind == 'sor' else act['isler'] if kind == 'toplu' else [act]
                kind = 'sor:' + act['istek'] if kind == 'sor' else jobs[0]['kind'] if kind == 'toplu' else kind
                self.assertEqual((kind, sorted(j['etiket'] for j in jobs)), (want, sorted(names)), message)

    def ver(self, a, *subjects):
        for subject in subjects:
            self.assertTrue(a.ver(subject)[2], subject + ': sonuç gelmedi')

    def durum(self, a, word):
        rows = [s for t, s in a.oku(STATES) if word in t.lower()]
        self.assertEqual(len(rows), 1, a.oku(STATES))
        return rows[0]

    def soyle(self, a, message):
        reply = a.soyle(message)
        self.assertNotIn('hata', reply, message)
        print(f'> {message}\n  < {reply["reply"][:200]}')
        return reply['reply']

    def test_adi_soylenen_ise_islem_yapilir(self):
        with Atolye(kural=True) as a:
            self.ver(a, *(s + ' üzerine kısa bir yazı yaz' for s in ('fener bekçileri', 'taş ocakları', 'balık pazarı')))
            # En eskisi adıyla paylaşılır; en son gelen (balık pazarı) yerinde kalır.
            reply = self.soyle(a, 'fener yazısını paylaş') + self.soyle(a, 'evet')  # B7: metin önce gösterilir
            self.assertIn('Fener bekçileri', reply)
            self.assertIn('aylaşıma verdim', reply)
            self.assertEqual(self.durum(a, 'fener'), 'approved')
            self.assertEqual(self.durum(a, 'balık'), 'awaiting_owner_approval')
            self.assertEqual({t for t, in a.oku('SELECT title FROM publication')},
                             {'Fener bekçileri üzerine kısa bir yazı'})
            # Ortancası adıyla silinir, geri gelir.
            reply = self.soyle(a, 'taş ocakları yazısını sil')
            self.assertIn('Taş ocakları', reply)
            self.assertEqual(a.oku("SELECT COUNT(*) FROM hierarchy_chains WHERE state='removed'")[0][0], 1)
            self.assertEqual(self.durum(a, 'balık'), 'awaiting_owner_approval')
            self.assertIn('Taş ocakları', self.soyle(a, 'geri al'))
            self.assertEqual(self.durum(a, 'taş'), 'awaiting_owner_approval')
            # Eserin tam adıyla düzeltme; onaylanmış olsa da adı söylenen iş düzeltilir.
            reply, _, done = a.ver('Fener bekçileri üzerine kısa bir yazı eserini düzelt, tek paragraf olsun')
            self.assertIn('Fener bekçileri', reply['reply'])
            self.assertTrue(done, 'düzeltme gelmedi')
            self.assertEqual(a.oku('SELECT c.revision_round FROM hierarchy_chains c JOIN works w ON w.id=c.work '
                                   "WHERE w.title LIKE 'Fener%'")[0][0], 2)
            self.assertEqual(a.oku('SELECT MAX(c.revision_round) FROM hierarchy_chains c JOIN works w ON w.id=c.work '
                                   "WHERE w.title NOT LIKE 'Fener%'")[0][0], 1)
            # Elimde olmayan bir ad: hiçbir şeye dokunulmaz, sorulur.
            reply = self.soyle(a, 'balina yazısını paylaş')
            self.assertIn('balina', reply)
            self.assertTrue(reply.rstrip().endswith('?'), reply)
            self.assertEqual(a.oku('SELECT COUNT(DISTINCT title) FROM publication')[0][0], 1)
            self.assertIn('dokunmadım', self.soyle(a, 'vazgeç'))

    def test_ad_yoksa_sorar_hepsi_denince_hepsi(self):
        with Atolye(kural=True) as a:
            self.ver(a, *(s + ' üzerine kısa bir yazı yaz' for s in ('zeytin hasadı', 'eski köprüler', 'kış çayları')))
            reply = self.soyle(a, 'paylaş')
            for name in ('Zeytin hasadı', 'Eski köprüler', 'Kış çayları'):
                self.assertIn(name, reply)
            self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)
            self.assertIn('Eski köprüler', self.soyle(a, 'ikincisi'))
            self.soyle(a, 'evet')
            self.assertEqual({t for t, in a.oku('SELECT title FROM publication')}, {'Eski köprüler üzerine kısa bir yazı'})
            self.assertEqual(self.durum(a, 'köprü'), 'approved')
            reply, _, done = a.ver('zeytin yazısını düzelt, daha kısa olsun')
            self.assertIn('Zeytin hasadı', reply['reply'])
            self.assertTrue(done, 'düzeltme gelmedi')
            self.assertEqual(self.durum(a, 'kış'), 'awaiting_owner_approval')
            # "Hepsini paylaş" adları sayıp bir kez sorar; "hepsine teşekkürler" hepsini kapatır.
            before = a.oku('SELECT COUNT(*) FROM publication')[0][0]
            reply = self.soyle(a, 'hepsini paylaş')
            self.assertTrue('Zeytin hasadı' in reply and 'Kış çayları' in reply and reply.rstrip().endswith('?'), reply)
            self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], before)
            self.soyle(a, 'hayır')
            reply = self.soyle(a, 'hepsine teşekkürler')
            self.assertTrue('Zeytin hasadı' in reply and 'Kış çayları' in reply, reply)
            self.assertEqual({s for _, s in a.oku(STATES)}, {'approved'})

    def test_paylasma_sorusuna_yalniz_acik_evet(self):
        """"Paylaşayım mı?" sorusuna "tamam kalsın", "evet değil", "hepsine teşekkürler" onay sayılmaz: hiçbir şey dışarı çıkmaz."""
        with Atolye(kural=True) as a:
            self.ver(a, 'fener bekçileri üzerine kısa bir yazı yaz', 'taş ocakları üzerine kısa bir yazı yaz')
            for soru, cevaplar in (('taş gibi olmuş, paylaş', ONAY_DEGIL), ('hepsini paylaş', ('tamam kalsın', 'hepsine teşekkürler'))):
                for cevap in cevaplar:
                    if not self.soyle(a, soru).rstrip().endswith('?'):
                        self.fail(soru)
                    self.soyle(a, cevap)
                    self.assertEqual(a.oku('SELECT title FROM publication'), [], cevap)
            self.assertEqual({s for _, s in a.oku(STATES)}, {'approved'})  # son söz ikisini de kapattı, paylaşmadı
            self.ver(a, 'balık pazarı üzerine kısa bir yazı yaz', 'zeytin hasadı üzerine kısa bir yazı yaz')
            self.assertTrue(self.soyle(a, 'balık gibi olmuş, paylaş').rstrip().endswith('?'))
            self.assertTrue(self.soyle(a, 'evet, paylaşabilirsin').rstrip().endswith('Böyle paylaşayım mı?'))  # B7: metin önce gösterilir
            self.assertEqual(a.oku('SELECT title FROM publication'), [])
            self.assertIn('paylaşıma verdim', self.soyle(a, 'evet, paylaşabilirsin'))
            self.assertEqual({t for t, in a.oku('SELECT title FROM publication')}, {'Balık pazarı üzerine kısa bir yazı'})

    def test_sorup_ogrendigini_bir_daha_sormaz(self):
        with Atolye(kural=True) as a:
            self.ver(a, 'fener bekçileri üzerine kısa bir yazı yaz', 'deniz feneri üzerine kısa bir yazı yaz')
            first = self.soyle(a, 'fener yazısını düzelt, daha kısa olsun')
            self.assertTrue('Fener bekçileri' in first and 'Deniz feneri' in first and first.rstrip().endswith('?'), first)
            reply, _, done = a.ver('deniz feneri')
            self.assertIn('Deniz feneri', reply['reply'])
            self.assertTrue(done, 'düzeltme gelmedi')
            reply, _, done = a.ver('fener yazısını düzelt, son cümle daha net olsun')  # aynı belirsiz söz, ikinci kez
            self.assertIn('Deniz feneri', reply['reply'])
            self.assertFalse(reply['reply'].rstrip().endswith('?'), reply['reply'])
            self.assertTrue(done, 'düzeltme gelmedi')
            rounds = dict(a.oku("SELECT json_extract(p.contract,'$.goal'),c.revision_round FROM hierarchy_chains c "
                                'JOIN personal_runs p ON p.id=c.run'))
            self.assertEqual(rounds, {'fener bekçileri üzerine kısa bir yazı yaz': 1,
                                      'deniz feneri üzerine kısa bir yazı yaz': 3})
            # Yanlış anladıysa söylenir: yaptığını geri alır, defterini düzeltir, doğrusuna yapar.
            self.assertIn('Deniz feneri', self.soyle(a, 'fener yazısını sil'))
            reply = self.soyle(a, 'onu demedim, bekçileri dedim')
            self.assertIn('“Deniz feneri” işini geri getirdim', reply)
            self.assertIn('“Fener bekçileri” işini sildim', reply)
            states = dict(a.oku("SELECT json_extract(p.contract,'$.goal'),c.state FROM hierarchy_chains c "
                                'JOIN personal_runs p ON p.id=c.run'))
            self.assertEqual(states['deniz feneri üzerine kısa bir yazı yaz'], 'awaiting_owner_approval')
            self.assertEqual(states['fener bekçileri üzerine kısa bir yazı yaz'], 'removed')


if __name__ == '__main__':
    unittest.main()
