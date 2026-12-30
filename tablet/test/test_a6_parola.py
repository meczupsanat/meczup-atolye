"""A6: yedek parolası sorusu açıkken yalnız gerçekten parola gibi olan söz parola sayılır. Hepsi sohbetten."""
import unittest

from deneme_duzeni import Atolye

SOZ = ('teşekkürler', 'günaydınlar', 'başlayalım', 'hoşgeldiniz', 'anlayamadım', 'Teşekkürler!', 'ne-güzel-olmuş')
PAROLA = ('Kuyu-1907-fener', 'fenerbahce1907', 'mAviKelebekler', 'k7#Lm2!qRt9')


class Parola(unittest.TestCase):
    def test_yalniz_parola_gibi_olan(self):
        with Atolye() as a:
            asked = a.bekle(lambda: a.oku("SELECT 1 FROM run_needs WHERE kind='backup_password' AND state='waiting'")
                            if a.oku("SELECT 1 FROM sqlite_master WHERE name='run_needs'") else None, 60)
            self.assertTrue(asked, 'yedek sorusu gelmedi')
            # Sorunun hemen ardından tek düz kelime: söz mü parola mı belli değil; saklamaz, modele vermez, sorar.
            self.assertIn('Bu parola mıydı?', a.soyle('mavikelebek')['reply'])
            self.assertFalse(a.oku("SELECT 1 FROM meczup_conversation WHERE message LIKE '%mavikelebek%'"))
            self.assertFalse(a.istemler('mavikelebek'))
            for message in SOZ:
                with self.subTest(message):
                    reply = a.soyle(message)['reply']
                    print(f'> {message}\n  < {reply[:120]}')
                    self.assertNotIn('sohbetten sildim', reply)
                    self.assertTrue(a.oku('SELECT 1 FROM meczup_conversation WHERE message=?', message), 'söz silindi')
            for message in PAROLA:
                with self.subTest(message):
                    reply = a.soyle(message)['reply']
                    self.assertIn('Parolayı sohbete yazma', reply)
                    kept = [t for t, in a.oku('SELECT message||answer FROM meczup_conversation')]
                    kept += [t or '' for t, in a.oku('SELECT message FROM meczup_conversation_requests')]
                    self.assertFalse([t for t in kept if message in t], message)
                    self.assertFalse(a.istemler(message), 'parola modele gitti')
            self.assertTrue(a.oku("SELECT 1 FROM run_needs WHERE kind='backup_password' AND state='waiting'"))


if __name__ == '__main__':
    unittest.main()
