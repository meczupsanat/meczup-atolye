"""Atomic local storage for explicitly remembered platform credentials.

Payloads are encrypted at rest via `secret_store` (AndroidKeyStore on MatePad,
0o600 AES-GCM local vault on desktop) with transparent migration from legacy
plaintext JSON files.
"""

import json
import os
import re
import stat
from tempfile import NamedTemporaryFile

from oauth_refresh import RefreshGrant
import secret_store

ENC_PREFIX = b'MECZUP-CRED-ENC1:'


class PlatformCredentialFile:
    def __init__(self, data_dir, provider):
        self.data_dir = data_dir
        self.provider = provider
        self.directory = data_dir / 'platform-oturumlari'
        self.path = self.directory / (provider + '.json')

    @staticmethod
    def available():
        return os.name == 'posix'

    def _private_directory(self):
        if not self.available():
            raise ValueError('Bu işletim sisteminde platform oturumunu kalıcı saklama desteklenmiyor.')
        parent = self.directory.parent.stat()
        if parent.st_uid != os.geteuid() or parent.st_mode & 0o022:
            raise ValueError('Atölye veri dizinine yalnızca Atölye kullanıcısı yazabilmeli.')
        self.directory.mkdir(mode=0o700, exist_ok=True)
        info = self.directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError('Platform oturum dizini yalnızca Atölye kullanıcısına açık olmalı.')

    def read(self):
        if not self.available():
            return None
        try:
            self.directory.lstat()
        except FileNotFoundError:
            return None
        self._private_directory()
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, 'rb') as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
                raise ValueError('Platform oturum dosyası yalnızca Atölye kullanıcısına açık olmalı.')
            raw = source.read(32768)
        if raw.startswith(ENC_PREFIX):
            plain = secret_store.decrypt_bytes(self.data_dir, raw[len(ENC_PREFIX):])
            return json.loads(plain.decode('utf-8'))
        # Transparently upgrade legacy plaintext credential file to encrypted storage.
        record = json.loads(raw.decode('utf-8'))
        try:
            self.save(record)
        except Exception:
            pass
        return record

    def save(self, record):
        self._private_directory()
        plaintext = json.dumps(record, ensure_ascii=False).encode('utf-8')
        encrypted = ENC_PREFIX + secret_store.encrypt_bytes(self.data_dir, plaintext)
        staging = None
        try:
            with NamedTemporaryFile(mode='wb', dir=self.directory, delete=False) as target:
                staging = target.name
                if os.name == 'posix':
                    os.fchmod(target.fileno(), 0o600)
                target.write(encrypted)
                target.flush()
                os.fsync(target.fileno())
            os.replace(staging, self.path)
            staging = None
        finally:
            if staging is not None:
                os.unlink(staging)

    def remove(self):
        if self.available() and self.directory.exists():
            self._private_directory()
            self.path.unlink(missing_ok=True)


class SocialCredentialFile(PlatformCredentialFile):
    def __init__(self, data_dir, provider):
        super().__init__(data_dir, provider)
        self.provider = provider

    def read(self):
        record = super().read()
        if record is None:
            return None
        identity, label = (record['account'][key] for key in ('id', 'label'))
        page, token = record['page'], record['token']
        if not all(isinstance(value, str) for value in (identity, label, page, token)):
            raise ValueError('Kayıtlı platform oturumu geçersiz.')
        if not (0 < len(identity) <= 100 and label.strip() and token):
            raise ValueError('Kayıtlı platform oturumu geçersiz.')
        if self.provider == 'instagram':
            if not all(re.fullmatch(r'[0-9]{1,32}', value) for value in (page, identity)):
                raise ValueError('Kayıtlı Instagram hesabı geçersiz.')
            grant = None
        else:
            client, secret = record['client'], record['secret']
            if not isinstance(client, str) or not client or not isinstance(secret, str):
                raise ValueError('Kayıtlı OAuth oturumu geçersiz.')
            if self.provider == 'tiktok' and not secret:
                raise ValueError('Kayıtlı TikTok istemci sırrı eksik.')
            grant = RefreshGrant(self.provider, client, secret, token)
            token = ''
        return token, page, {'id': identity, 'label': label}, grant

    def remember(self, account, token, page='', grant=None):
        if grant:
            self.save({'account': account, 'page': page, 'token': grant.token,
                       'client': grant.client, 'secret': grant.secret})
        else:
            self.save({'account': account, 'page': page, 'token': token})
