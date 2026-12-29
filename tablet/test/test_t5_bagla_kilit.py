"""Tur 5 (32): platformun "Bağla" dönüşünde ağ beklenirken veritabanı kilitli kalmaz. Meta yerine onun kurallarını uygulayan taklit durur
(`test_t4_meta_bagla`); her ağ çağrısı anında başka bir bağlantı hemen yazmayı dener."""
import sqlite3
import unittest
from unittest import mock

import atolye
import social_accounts
import social_posts
import test_t4_meta_bagla as meta


class BaglaKilit(meta.MetaBagla):
    def setUp(self):
        super().setUp()
        self.kilitli, self.cagri = [], 0
        for owner, name in ((social_accounts, '_http_post_form'), (social_accounts, '_http_get_json'), (social_posts, 'api_json')):
            self.enterContext(mock.patch.object(owner, name, self.bakarak(getattr(owner, name))))

    def bakarak(self, asil):
        def cagir(url, *args, **kwargs):
            self.cagri += 1
            db = sqlite3.connect(atolye.DB, timeout=0)
            try:
                db.execute('BEGIN IMMEDIATE')
                db.rollback()
            except sqlite3.OperationalError:
                self.kilitli.append(url)
            finally:
                db.close()
            return asil(url, *args, **kwargs)
        return cagir

    def tearDown(self):
        self.assertEqual(self.kilitli, [], f'{self.cagri} ağ çağrısının {len(self.kilitli)} tanesinde kilit tutuluyordu')


if __name__ == '__main__':
    unittest.main()
