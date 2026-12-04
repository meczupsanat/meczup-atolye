"""D6: Android (Chaquopy) şifrelemesinde bayt bayt döngü yerine tek kopya."""
import array
import os
import sys
import time
import types
import unittest
from unittest import mock

import archive_crypto
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class _SignedNoBuffer:
    """Tampon protokolü olmayan eski köprü: işaretli Java baytlarını tek tek verir."""
    def __init__(self, raw):
        self.raw = raw

    def __iter__(self):
        return (b - 256 if b > 127 else b for b in self.raw)


def _signed(raw):
    """Chaquopy 17'nin `byte[]`'ı gibi: işaretli, tampon protokollü dizi."""
    return array.array('b', raw)


def _fake_java():
    """javax.crypto.Cipher'ı cryptography ile taklit eden `java` modülü; çıktısı işaretli dizi."""
    class Cipher:
        @staticmethod
        def getInstance(name):
            assert name == 'AES/GCM/NoPadding'
            return Cipher()

        def init(self, mode, spec, params):
            self.mode, self.key, self.nonce = mode, spec.key, params.nonce

        def updateAAD(self, aad):
            self.aad = bytes(aad)

        def doFinal(self, content):
            gcm = AESGCM(self.key)
            out = (gcm.decrypt if self.mode == 2 else gcm.encrypt)(self.nonce, bytes(content), self.aad)
            return _signed(out)

    class SecretKeySpec:
        def __init__(self, key, algo):
            self.key = bytes(key)

    class GCMParameterSpec:
        def __init__(self, bits, nonce):
            self.nonce = bytes(nonce)

    classes = {'javax.crypto.Cipher': Cipher, 'javax.crypto.spec.SecretKeySpec': SecretKeySpec,
               'javax.crypto.spec.GCMParameterSpec': GCMParameterSpec}
    return types.SimpleNamespace(jclass=classes.__getitem__)


class JavaBytesTests(unittest.TestCase):
    def test_buffer_and_legacy_paths_give_unsigned_bytes(self):
        raw = bytes(range(256))
        self.assertEqual(archive_crypto.java_bytes(_signed(raw)), raw)
        self.assertEqual(archive_crypto.java_bytes(_SignedNoBuffer(raw)), raw)

    def test_android_path_roundtrips_and_matches_desktop_ciphertext(self):
        key, nonce = os.urandom(32), os.urandom(12)
        content = os.urandom(1024 * 1024)  # nightly_backup.CHUNK büyüklüğünde
        with mock.patch.dict(sys.modules, {'java': _fake_java()}):
            tick = time.monotonic()
            sealed = archive_crypto.crypt(key, nonce, content)
            opened = archive_crypto.crypt(key, nonce, sealed, decrypt=True)
            elapsed = time.monotonic() - tick
        self.assertEqual(opened, content)
        self.assertEqual(sealed, AESGCM(key).encrypt(nonce, content, archive_crypto.MAGIC))
        self.assertLess(elapsed, 1.0)  # bayt döngüsü burada saniyeler sürüyordu

    def test_password_archive_on_android_path(self):
        with mock.patch.dict(sys.modules, {'java': _fake_java()}):
            blob = archive_crypto.encrypt(b'Eser kaydi', 'uzun-bir-parola')
            self.assertEqual(archive_crypto.decrypt(blob, 'uzun-bir-parola'), b'Eser kaydi')


if __name__ == '__main__':
    unittest.main()
