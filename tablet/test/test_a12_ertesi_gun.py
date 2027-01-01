"""A12: üstünden gün geçmiş iş, az çok adıyla anılınca bulunur ve yazısı ajana gider; birden çok aday varsa Meczup
sorar ve öğrenir; yeni konu yeni eser açar. Hepsi sohbetten."""
import unittest

from deneme_duzeni import Atolye


class ErtesiGun(unittest.TestCase):
    def soyle(self, a, message):
        reply = a.soyle(message)
        self.assertNotIn('hata', reply, message)
        print(f'> {message}\n  < {reply["reply"][:200]}')
        return reply['reply']

    def eserler(self, a):
        return [t for t, in a.oku('SELECT title FROM works ORDER BY created')]

    def isin_eseri(self, a, goal):
        rows = a.oku("SELECT w.title FROM personal_runs p JOIN works w ON w.id=p.work "
                     "WHERE json_extract(p.contract,'$.goal')=?", goal)
        self.assertEqual(len(rows), 1, goal)
        return rows[0][0]

    def is_ver(self, a, message):
        reply, _, done = a.ver(message)
        print(f'> {message}\n  < {reply["reply"][:200]}')
        self.assertTrue(done, message + ': sonuç gelmedi')
        return reply['reply']

    def test_eski_yaziyi_bulur_ve_ajana_goturur(self):
        with Atolye() as a:
            self.is_ver(a, 'sokak kedileri üzerine kısa bir yazı yaz')
            self.soyle(a, 'teşekkürler')
            self.is_ver(a, 'deniz feneri için klip hazırla')
            self.soyle(a, 'teşekkürler')
            a.gun_gecsin(2)
            before = self.eserler(a)
            old = "Bu metin 'sokak kedileri üzerine kısa bir yazı yaz' talimatı için yazıldı"
            for goal in ('sokak kedileri yazısını İngilizceye çevir', 'kedi yazısını Almancaya çevir'):
                asked = len(a.istemler(old))
                self.assertIn('Sokak kedileri', self.is_ver(a, goal))
                self.assertEqual(self.isin_eseri(a, goal), 'Sokak kedileri üzerine kısa bir yazı')
                self.assertTrue([p for p in a.istemler(old)[asked:] if 'ajanısın' in p[:200]], 'yazı ajana gitmedi')
                self.soyle(a, 'teşekkürler')
                a.gun_gecsin(2)
            # Kapanmış klip de adıyla bulunup düzeltilir.
            for message in ('deniz feneri klibini kısalt', 'fener klibine müzik ekle'):
                self.assertIn('Deniz feneri', self.is_ver(a, message))
            self.assertEqual(self.eserler(a), before)  # boş, yeni eser açılmadı
            # Yeni konu yeni eserdir; adında "kedi" geçse de.
            a.gun_gecsin(2)
            self.is_ver(a, 'kedi maması markaları üzerine bir yazı yaz')
            self.assertEqual(len(self.eserler(a)), len(before) + 1)

    def test_iki_aday_varsa_sorar_ve_ogrenir(self):
        with Atolye(kural=True) as a:
            for subject in ('sokak kedileri', 'göçmen kuşlar', 'ev kedileri'):
                self.is_ver(a, subject + ' üzerine kısa bir yazı yaz')
                self.soyle(a, 'teşekkürler')
                a.gun_gecsin(1)
            self.assertEqual(len(self.eserler(a)), 3, self.eserler(a))
            reply = self.soyle(a, 'kedi yazısını İngilizceye çevir')
            self.assertTrue('Sokak kedileri' in reply and 'Ev kedileri' in reply and reply.rstrip().endswith('?'), reply)
            self.assertEqual(len(self.eserler(a)), 3)
            self.assertIn('Ev kedileri', self.is_ver(a, 'ev kedileri'))
            self.assertEqual(self.isin_eseri(a, 'kedi yazısını İngilizceye çevir'), 'Ev kedileri üzerine kısa bir yazı')
            self.soyle(a, 'teşekkürler')
            a.gun_gecsin(2)
            self.assertIn('Ev kedileri', self.is_ver(a, 'kedi yazısını Fransızcaya çevir'))  # ikinci kez sormaz
            self.assertEqual(len(self.eserler(a)), 3)


if __name__ == '__main__':
    unittest.main()
